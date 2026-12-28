# ruff: noqa: E501
"""models-r02: the 24-hour ranking traded part of the way each day. Turnover is measured; the edge is ARITHMETIC from published
figures (spread on perpetuals of models.csv; share of the edge left after one day from recheck/probes.csv). No return is computed."""
import numpy as np
import pandas as pd
from r02_arithmetic import S, fifths, flat, partial, rk

T = np.load(S / "center/ml_coin_rank_ls/tables.npz", allow_pickle=True)
f = np.load(S / "crypto_models/run/forecasts.npz")
days, have, hs = pd.DatetimeIndex(T["days"]), T["have"], T["hs"]
times, m, i = pd.DatetimeIndex(f["times"]), f["m"], f["i"]
at = np.full(len(times), -1)
at[times.get_indexer(days)] = np.arange(len(days))
k = at[m] >= 0
z = {}
for mod in ("M0", "M1", "M2"):
    a = np.full(have.shape, np.nan)
    a[at[m][k], i[k]] = f[f"monthly {mod}"][k][:, 1]
    z[mod] = a
z["M3"] = np.mean([rk(z[q]) for q in z], 0)
# published: spread on perpetuals, bp a day; spot spread 2024 over all three years; book before costs fresh and with a forecast one day old
PUB = {"M1": (29.98, 25.78 / 37.70, 17.5, -2.3 + 17.5 - 7.6), "M3": (28.72, 21.23 / 35.42, 14.7, 0.0 + 14.7 - 7.4)}
rows = []
for mod, (edge, late, fresh, old) in PUB.items():
    w = fifths(flat(np.where(have, z[mod], np.nan), T["vol"], T["beta"]))
    keep = old / fresh                                            # left after one day, then taken as geometric
    for a in (1, .75, .5, 1 / 3, .25, 1 / 7):
        x = partial(w, a)
        tr = np.abs(np.diff(x, axis=0))
        cost = 1e4 * (tr * (5e-4 + np.nan_to_num(hs[1:], nan=20e-4))).sum(1).mean()
        e = edge * a / (1 - (1 - a) * keep)
        rows.append({"model": mod, "way": a, "left after a day": keep, "gross exposure": np.abs(x).sum(1).mean(), "traded a day": tr.sum(1).mean(),
                     "cost bp": cost, "edge bp": e, "net bp": e - cost, "edge 2024": e * late, "net 2024": e * late - cost, "edge over cost 2024": e * late / cost})
t = pd.DataFrame(rows)
t.to_csv(S / "center/ml_coin_rank_ls/speeds.csv", index=False)
print(t.round(2).to_string(index=False))
