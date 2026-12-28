# ruff: noqa: E501
"""Skeptic of models-r02: does the "rest" ranking (the mean of the eight signals taken out) still carry the eight signals?

Compares rankings with rankings, 00:00 UTC, 2022 to 2024. No return after a decision is used, except inside the fits of the sister's
own trees (as in r02_overlap.py), of which only the forecasts are compared. Arguments: folder of steps.npz, daily panel of crypto_panel.py.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT), str(ROOT / "scripts/research/neutral")]
import crypto_signals as cs  # noqa: E402
import crypto_tree as ct  # noqa: E402
from crypto_base import readings as rd  # noqa: E402
from tests_crypto_models import evaluate as ev  # noqa: E402
from tests_crypto_models.features import ranks  # noqa: E402


def corr(a, b):
    k = np.isfinite(a) & np.isfinite(b)
    x, y = ranks(a, k), ranks(b, k)
    with np.errstate(all="ignore"):
        x, y = x - np.nanmean(x, 1, keepdims=True), y - np.nanmean(y, 1, keepdims=True)
        return np.nansum(x * y, 1) / np.sqrt(np.nansum(x * x, 1) * np.nansum(y * y, 1))


def share(y, xs, k):
    """R2 of a pooled regression by decision of the score on ranks of xs, over the coins k (each decision its own), adjusted."""
    out = []
    for t in range(len(y)):
        g = k[t] & np.isfinite(y[t])
        a = np.column_stack([np.ones(g.sum()), *(np.nan_to_num(x[t, g]) for x in xs)])
        e = y[t, g] - a @ np.linalg.lstsq(a, y[t, g], rcond=None)[0]
        n, p = a.shape
        out.append(1 - (e @ e / (n - p)) / (y[t, g].var(ddof=1)))
    return np.array(out)


def main():
    q = np.load(Path(sys.argv[1]) / "steps.npz")
    T = pd.DatetimeIndex(q["T"])
    k = (T.hour == 0) & (T >= "2022-01-01") & (T <= "2024-12-30")
    T = T[k]
    use, step4, pick, mix, vol, beta, top, low = (q[n][k] for n in ("use", "step4", "pick", "mix", "vol", "beta", "top", "low"))
    P = cs.load(sys.argv[2], "2024-12-30")
    F, Y, ok, v60, b60, eq60, _ = ct.inputs(P)
    days = P["close"].index
    pred = np.full(Y.shape, np.nan)
    jobs = [np.where(days.to_period("M") == m)[0] for m in pd.period_range("2022-01", "2024-12", freq="M")]
    with ProcessPoolExecutor(2, initializer=ct._start, initargs=(F, Y, days.get_loc("2020-10-01"))) as pool:
        for te, f in pool.map(ct.fit, jobs):
            pred[te] = f
    tree = pd.DataFrame(pred, days, ok.columns).where(ok)
    cs.U.update(top=10**6, least_usd_day=0, least_days=30)                          # every coin of step 4, not the 60 largest
    s8, _, _, _, _ = cs.signals(P)
    B = pd.read_csv(Path(__import__("os").environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev/coins.csv", dtype=str, keep_default_na=False)
    um = B[B.market == "um"].coin.to_numpy()
    r, c = np.nonzero(step4)

    def onto(frame):
        a = frame.reindex(index=T, columns=um).to_numpy()
        out = np.full(step4.shape, np.nan)
        out[r, c] = a[r, pick[r, c]]
        return out
    X = {n: ranks(onto(x), step4) for n, x in s8.items()}
    E = np.mean([np.nan_to_num(x) for x in X.values()], axis=0)
    E = np.where(step4, E, np.nan)
    W, OK60 = onto(tree), np.nan_to_num(onto(ok.astype(float))) > 0
    print("60 largest of the sister: coins a day with our forecast", round((step4 & OK60).sum(1).mean(), 1), "of", round(ok.reindex(T).sum(1).mean(), 1),
          "| by year", pd.Series((step4 & OK60).sum(1)).groupby(T.year).mean().round(1).to_dict())
    print("missing share of each signal in step 4", {n: round(float(np.isnan(x[step4]).mean()), 3) for n, x in X.items()})
    v = ranks(vol, use)
    base = [v, v * v, ranks(beta, use)]
    main_, rest = ev.neutral(mix, use, base), ev.neutral(mix, use, [*base, ranks(E, use)])
    all8 = ev.neutral(mix, use, [*base, *X.values()])
    flat = {n: ev.neutral(x, step4, base) for n, x in X.items()}                    # each signal net of volatility and beta
    fE, fW = ev.neutral(E, step4, base), ev.neutral(W, step4 & np.isfinite(W), base)
    rows = {}
    for n, z in (("main", main_), ("rest (as planned)", rest), ("all eight taken out one by one", all8)):
        z = np.where(step4, z, np.nan)
        line = {"mean of the eight": corr(z, fE), **{m: corr(z, x) for m, x in flat.items()}, "sister's trees": corr(z, fW)}
        rows[n] = {a: np.nanmean(b) for a, b in line.items()} | {"share explained by the eight ranks (adjusted R2)": np.nanmean(share(z, [*base, *X.values()], step4))}
        t, w = rd.outer(z, step4)
        rows[n] |= {"share of main's best fifth": (t & top).sum() / top.sum(), "share of main's worst fifth": (w & low).sum() / low.sum()}
        rows[n] |= {f"with the eight, {y}": np.nanmean(line["mean of the eight"][T.year == y]) for y in (2022, 2023, 2024)}
    print(pd.DataFrame(rows).round(3).to_string())
    a, b = ev.ordered(mix, use), ev.ordered(np.repeat(mix, 2, 0), np.repeat(use, 2, 0))[::2]
    d = np.isfinite(a) & (np.abs(a - b) > 1e-4)
    print("mix: coins whose order changes with the size of the random table", int(d.sum()))


if __name__ == "__main__":
    main()
