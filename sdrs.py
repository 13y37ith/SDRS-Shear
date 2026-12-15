"""Recompute review priorities and evaluate held-out shear resistance estimates."""

import csv
import gzip
from bisect import bisect_left
from collections import defaultdict
from hashlib import sha256
from math import isclose, isfinite, log, sqrt
from pathlib import Path
from statistics import fmean, stdev


ROOT = Path(__file__).resolve().parent
MODELS = ("RF", "XGBoost", "CatBoost")
CONTROLS = ("QRF", "QRF_scaled", "NGBoost", "NGBoost_scaled",
            "RF_classifier", "XGBoost_classifier")
HASHES = {
    "beams.csv": "d04cc615d0b176a6ae4f225ed9b37abf229859b1fae48aba8950d3fe0814022b",
    "external.csv": "439e8339c0447d447f4c093348688c818dddc2c34f42eda2363fe47434e8e03f",
    "predictions.csv": "2d382faf8ae71ba2f21eea3b8b709dc584852abf7fe66cd2d458e873681055ef",
    "quantiles.csv.gz": "80fcaa9eec5005ca8391913e588944c6afe2a29d3b039f83260395b5b4c92fee",
}


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as f:
        yield from csv.DictReader(f)


def distributions():
    views = defaultdict(dict)
    with gzip.open(ROOT / "quantiles.csv.gz", "rt", encoding="utf-8", newline="") as f:
        rows = csv.reader(f)
        next(rows)
        for partition, beam, view, scale, *values in rows:
            q = tuple(map(float, values))
            assert len(q) == 99 and all(map(isfinite, q)) and q == tuple(sorted(q))
            views[partition, beam][view] = q
            views[partition, beam]["s"] = float(scale)
    return views


def cdf(q, t):
    k = bisect_left(q, t)
    if k == 0 or k == len(q):
        return float(k > 0)
    return (k + (t - q[k-1]) / (q[k] - q[k-1])) / 100


def scores(rows, views, programmes, external):
    groups = defaultdict(list)
    out = defaultdict(dict)
    for r in rows:
        i = r["row_id"]
        q = views[r["partition"], i]
        t = float(r["h"]) / 1.2
        B = float(r["B"])
        I = cdf(q["full"], t)
        u = log(t) - log(q["s"])
        L = cdf(q["scaled_log"], u)
        D = L - cdf(q["scaled_log"], u - B)
        out["Native"][i] = I
        groups[programmes[i]].append((i, I, L, D, r))
        if not external:
            out["scaled"][i] = (L + cdf(q["scaled"], t / q["s"])) / 2
            out["raw"][i] = (cdf(q["raw"], t) + cdf(q["log"], log(t))) / 2
            for name in CONTROLS:
                out[name][i] = float(r[name])

    for group in groups.values():
        n = len(group)
        ids, full, capped, changes, records = zip(*group)
        Ibar, A, Dbar = map(fmean, (full, capped, changes))
        w, eta, delta_E, gamma, pi = (float(records[0][k]) for k in
                                      ("w", "eta", "delta_E", "gamma", "pi"))
        H = pi + eta * (min(A, Ibar) - pi)
        G = w * A * (1 - A) * delta_E
        if not external:
            penalty = 0.10 * log(n / 5)
            raw = fmean(out["raw"][i] for i in ids)
            scaled = fmean(out["scaled"][i] for i in ids)
        for i, I, L, D, r in group:
            W = (I - Ibar + D - Dbar) / 2
            R = H + w * (A - H) + gamma * G + W
            assert isclose(R, float(r["R"]), abs_tol=1e-11, rel_tol=0), i
            out["SDRS"][i] = R
            if not external:
                out["SizeOnly"][i] = I - penalty
                out["Matched"][i] = Ibar + float(r["B"]) - penalty
                local = (2 * (out["raw"][i] - raw) + I - Ibar) / 3
                out["Pooled"][i] = (n * scaled + 2 * Ibar) / (n + 2) + local - penalty
    methods = ["SDRS", "Native"]
    if not external:
        methods += ["SizeOnly", "Matched", "Pooled", *CONTROLS]
    return {name: out[name] for name in methods}


def regression(rows, beams):
    y, pred, error = [], [], {}
    for r in rows:
        i, h = r["row_id"], float(r["h"])
        b = beams[i]
        area = float(b["bw"]) * float(b["d"]) / 1000
        y.append(float(b["V_kN"]))
        pred.append(h * area)
        assert isclose(y[-1], float(b["y"]) * area, rel_tol=1e-12)
        error[i] = h / float(b["y"]) - 1
    ratio = [p / v for p, v in zip(pred, y)]
    residual = [p - v for p, v in zip(pred, y)]
    mean_y = fmean(y)
    mse = fmean(x*x for x in residual)
    r2 = 1 - mse / fmean((v - mean_y)**2 for v in y)
    return error, (r2, sqrt(mse), fmean(map(abs, residual)), fmean(ratio),
                   stdev(ratio) / fmean(ratio))


def screen(order, error):
    n = len(order)
    k = n // 5
    hits = sum(error[i] > 0.20 for i in order[:k])
    events = sum(x > 0.20 for x in error.values())
    positive = [max(error[i], 0) for i in order]
    retained = fmean(positive[k:])
    total, area = sum(positive), 0
    for j in range(int(0.30 * n) + 1):
        area += min(1 / n, 0.30 - j / n) * total / (n - j)
        total -= positive[j]
    return events, hits, hits / events, hits / k, retained, area / 0.30


def report(external, views, runs):
    name, count, groups = ("external.csv", 35, 6) if external else ("beams.csv", 487, 83)
    beams = {b["row_id"]: b for b in read(name)}
    programmes = {i: b["study_id"] for i, b in beams.items()}
    assert len(beams) == count and len(set(programmes.values())) == groups
    accuracy, performance = defaultdict(list), defaultdict(list)
    print(f"\n{name}   {count} tests   {count // 5} reviews per list")
    for model in MODELS:
        for part in (["0"] if external else list(map(str, range(51215, 51220)))):
            rows = runs[part, model]
            assert len(rows) == count and {r["row_id"] for r in rows} == set(beams)
            assert len({(programmes[r["row_id"]], r["fold"]) for r in rows}) == groups
            values = scores(rows, views, programmes, external)
            orders = {m: sorted(s, key=lambda i: (-s[i], i)) for m, s in values.items()}
            errors, metrics = regression(rows, beams)
            accuracy[model].append(metrics)
            for method, order in orders.items():
                performance[method].append(screen(order, errors))
    print("Model       R2      SD     RMSE     MAE   Ratio     COV   Events   Hits   Capture")
    for j, model in enumerate(MODELS):
        data = accuracy[model]
        r2, rmse, mae, ratio, cov = map(fmean, zip(*data))
        sd = f"{stdev(x[0] for x in data):.3f}" if len(data) > 1 else "-"
        start = j * len(data)
        subset = performance["SDRS"][start:start + len(data)]
        events, hits, capture, *_ = map(fmean, zip(*subset))
        print(f"{model:9} {r2:.3f} {sd:>7} {rmse:8.2f} {mae:7.2f} {ratio:7.3f} {cov:7.3f}"
              f" {events:8.1f} {hits:6.1f} {capture:9.2%}")
    print("Method                Hits   Capture    Yield    Hkeep     AURC   Gain (pp)")
    reference = fmean(x[2] for x in performance["SDRS"])
    for method, data in performance.items():
        _, hits, capture, precision, retained, area = map(fmean, zip(*data))
        gain = "-" if method == "SDRS" else f"{100 * (reference - capture):.2f}"
        print(f"{method:19} {hits:6.1f} {capture:9.2%} {precision:8.2%} {retained:8.2%}"
              f" {area:8.4f} {gain:>11}")


if __name__ == "__main__":
    for name, digest in HASHES.items():
        data = (ROOT / name).read_bytes()
        if name.endswith(".csv"):
            data = data.replace(b"\r\n", b"\n")
        assert sha256(data).hexdigest() == digest, name
    runs = defaultdict(list)
    for r in read("predictions.csv"):
        runs[r["partition"], r["model"]].append(r)
    views = distributions()
    for external in (False, True):
        report(external, views, runs)
