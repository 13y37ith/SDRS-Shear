from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.special import expit

ROOT = Path(__file__).resolve().parent
MODELS = ["XGBoost", "RF", "CatBoost"]


def lower_tail(q, threshold):
    count = (q < threshold[:, None]).sum(axis=1)
    i, j = np.arange(len(q)), count.clip(1, 98)
    low, high = q[i, j - 1], q[i, j]
    fraction = (threshold - low) / np.where(high > low, high - low, 1)
    return np.where(count == 0, 0, np.where(count == 99, 1, (j + fraction) / 100))


def calibrate(x, event):
    def loss(beta):
        logits = x @ beta
        penalty = np.r_[0., beta[1:]]
        value = np.logaddexp(0, logits).sum() - event @ logits + penalty @ penalty / 2
        return value, x.T @ (expit(logits) - event) + penalty

    bounds = [(None, None)] + [(0, None)] * 2 + [(None, 0)] * 7
    fit = minimize(loss, np.zeros(x.shape[1]), jac=True, bounds=bounds,
                   method="L-BFGS-B", options={"ftol": 1e-11, "maxiter": 500})
    if not fit.success:
        raise RuntimeError(fit.message)
    return fit.x


def screen(beams, pred, q, n):
    fields = "bw d a_d fc fyw rho_w rho_l E_f".split()
    z = beams[fields].fillna(beams[fields].iloc[:n].median()).astype(np.float32)
    logs = ["bw", "d", "fc", "rho_l", "E_f"]
    z[logs] = np.log(z[logs])
    z["a_d"] = z["a_d"].astype(float) ** -2

    support = z[["rho_l", "E_f"]]
    minima = support.iloc[:n].groupby(beams.cluster.iloc[:n]).min().to_numpy()
    query = support.iloc[n:].to_numpy()
    k = (query[:, None, :] >= minima).sum(axis=1).min(axis=1)

    threshold = pred / 1.2
    raw = np.c_[lower_tail(q, threshold), np.log(threshold), z.iloc[:, :7]]
    x = np.c_[np.ones(len(raw)), (raw - raw[:n].mean(0)) / raw[:n].std(0)]
    event = (pred[:n] > 1.2 * beams.V_kN.iloc[:n].to_numpy()).astype(float)
    risk = expit(x[n:] @ calibrate(x[:n], event))
    return event.mean() + k / (1 + k) * (risk - event.mean())


def rank(beams, data):
    rows = []
    for key in sorted(name[:-3] for name in data if name.endswith("_id")):
        seed, fold = map(int, key.split("_"))
        block = beams.loc[data[key + "_id"]]
        n = (data[key + "_inner"] >= 0).sum()
        q = np.exp(data[key + "_logq"].astype(float))
        for model, pred in zip(MODELS, data[key + "_pred"].T):
            scores = screen(block, pred, q, n)
            rows.append(pd.DataFrame(dict(seed=seed, fold=fold, model=model,
                                          row_id=block.index[n:], pred=pred[n:], score=scores)))
    table = pd.concat(rows, ignore_index=True)
    order = ["seed", "model", "score", "row_id"]
    table = table.sort_values(order, ascending=[True, True, False, True])
    lists = table.groupby(["seed", "model"])
    table["rank"] = lists.cumcount() + 1
    table["review"] = table["rank"] <= lists.row_id.transform("size") // 5
    return table


if __name__ == "__main__":
    beams = pd.concat(pd.read_csv(ROOT / f, index_col="row_id", float_precision="round_trip")
                      for f in ["beams.csv", "external.csv"])
    with np.load(ROOT / "forecasts.npz", allow_pickle=False) as data:
        results = rank(beams, data)
    results.to_csv("screening.csv", index=False)
    for label, group in results.groupby(np.where(results.seed == 0, "External", "Grouped")):
        severe = group.pred > 1.2 * group.row_id.map(beams.V_kN)
        hits = (group.review & severe).sum()
        print(f"{label}: {hits}/{severe.sum()} captured ({hits / severe.sum():.2%})")
