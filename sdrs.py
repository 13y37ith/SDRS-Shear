import csv
from collections import defaultdict
from math import log
from pathlib import Path
from statistics import mean


def read(name):
    with Path(__file__).with_name(name).open(encoding="utf-8") as f:
        yield from csv.DictReader(f)


def priority(rows, estimator):
    groups = defaultdict(list)
    scores = {}
    for r in rows:
        groups[r["study_id"]].append(r)
    for group in groups.values():
        n = len(group)
        L = mean(float(r[estimator + "_L"]) for r in group)
        I = mean(float(r[estimator + "_I"]) for r in group)
        A = (n * L + I) / (n + 1) - 0.1 * log(n / 5)
        for r in group:
            pi, w, B = map(float, (r["pi"], r["w"], r["B"]))
            J = float(r[estimator + "_I"]) - I
            scores[r["row_id"]] = pi + w * (A - pi) + B + J
    return scores


def evaluate(scores, errors):
    order = sorted(scores, key=lambda i: (-scores[i], i))
    k = len(order) // 5
    hits = sum(errors[i] > 0.20 for i in order[:k])
    capture = hits / sum(e > 0.20 for e in errors.values())
    retained = mean(max(0, errors[i]) for i in order[k:])
    return capture, retained


if __name__ == "__main__":
    beams = {r["row_id"]: r for r in read("beams.csv")}
    runs = defaultdict(list)
    for r in read("predictions.csv"):
        r["study_id"] = beams[r["row_id"]]["study_id"]
        runs[r["seed"], r["model"]].append(r)

    print("Estimator     Direct     SDRS    Retained error")
    for method in ("TabICLv2", "QRF", "NGBoost"):
        results = []
        for rows in runs.values():
            scores = priority(rows, method)
            direct = {r["row_id"]: float(r[method + "_I"]) for r in rows}
            error = {r["row_id"]: float(r["h"]) / float(beams[r["row_id"]]["y"]) - 1
                     for r in rows}
            results.append((evaluate(direct, error)[0], *evaluate(scores, error)))
        base, capture, retained = map(mean, zip(*results))
        print(f"{method:<11} {base:8.2%} {capture:8.2%} {retained:13.2%}")
