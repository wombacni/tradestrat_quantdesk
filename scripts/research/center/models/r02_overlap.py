# ruff: noqa: E501
"""models-r02: how much of the stored week-ahead ranking is the score of coin_neutral (eight signals, and its own trees)?

Compares forecasts with forecasts; no book and no return after a decision is reported. The trees of coin_neutral are fitted
again exactly as in scripts/research/neutral/crypto_tree.py (they learn from earlier returns), to compare their ranking only.
Panel: scripts/research/neutral/crypto_panel.py OUT, development tables, ends 31 December 2024.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve()
sys.path[:0] = [str(HERE.parents[2] / "neutral"), str(HERE.parent)]
import crypto_tree as ct  # noqa: E402
from crypto_signals import load, z  # noqa: E402
from r02_arithmetic import S, corr, flat, rk  # noqa: E402


def main():
    P = load(sys.argv[1], "2024-12-30")
    F, Y, ok, vol, beta, eq, _ = ct.inputs(P)
    days = P["close"].index
    pred = np.full(Y.shape, np.nan)
    jobs = [np.where(days.to_period("M") == m)[0] for m in pd.period_range("2022-01", "2024-12", freq="M")]
    with ProcessPoolExecutor(2, initializer=ct._start, initargs=(F, Y, days.get_loc("2020-10-01"))) as pool:
        for te, f in pool.map(ct.fit, jobs):
            pred[te] = f
    tree = pd.DataFrame(pred, days, ok.columns).where(ok)
    both = z(eq) + z(tree)
    T = np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True)
    um = pd.read_csv(S / "crypto_base/dev/coins.csv", dtype=str, keep_default_na=False).query("market=='um'").reset_index(drop=True)
    d = pd.DatetimeIndex(T["days"])
    d = d[d <= days[-1]]
    n = len(d)
    pick = T["pick"][:n]
    col = pd.Series(np.arange(ok.shape[1]), index=ok.columns)[um.coin].to_numpy()

    def onto(frame):
        a, out = frame.reindex(d).to_numpy(), np.full(pick.shape, np.nan)
        r, c = np.nonzero(T["have"][:n])
        out[r, c] = a[r, col[pick[r, c]]]
        return out
    E, W, H = onto(eq.where(ok)), onto(tree), onto(both)
    f = np.load(S / "crypto_models/run/forecasts.npz")
    times, m, i = pd.DatetimeIndex(f["times"]), f["m"], f["i"]
    at = np.full(len(times), -1)
    at[times.get_indexer(d)] = np.arange(n)
    k = at[m] >= 0
    vol, beta = T["vol"][:n], T["beta"][:n]
    rows = []
    for sch in ("monthly", "yearly"):
        for h, c in ((24, 1), (168, 2)):
            zz = {}
            for mod in ("M0", "M1", "M2"):
                a = np.full(pick.shape, np.nan)
                a[at[m][k], i[k]] = f[f"{sch} {mod}"][k][:, c]
                zz[mod] = a
            zz["M3"] = np.mean([rk(zz[q]) for q in zz], 0)
            for mod, a in zz.items():
                both_there = np.isfinite(a) & np.isfinite(E) & np.isfinite(W)
                q = [flat(np.where(both_there, x, np.nan), vol, beta) for x in (a, E, W, H)]
                rows.append({"fits": sch, "h": h, "model": mod, "coins": both_there.sum(1).mean(),
                             "eight signals, raw": corr(np.where(both_there, a, np.nan), E), "eight signals": corr(q[0], q[1]),
                             "coin_neutral trees": corr(q[0], q[2]), "half and half": corr(q[0], q[3])})
    q = [flat(np.where(both_there, x, np.nan), vol, beta) for x in (E, W)]
    print("eight signals with the trees of coin_neutral, neutral to volatility and beta:", round(corr(*q), 2))
    t = pd.DataFrame(rows)
    t.to_csv(S / "center/ml_coin_rank_ls/overlap.csv", index=False)
    print(t.round(2).to_string(index=False))


if __name__ == "__main__":
    main()
