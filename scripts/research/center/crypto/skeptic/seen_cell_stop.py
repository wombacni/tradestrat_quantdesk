# ruff: noqa: E501
"""Skeptic: the SEEN cell only (placebo.py: more than 26% below the median coin in two days, 2022 to 2024, four days on). fall_card.py counts a stopped case with the
matched coins' gain of all four days; the plan sells them at the stop. How much does that change? No new cell."""
import os
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"])
PAN, DEV = S / "nl_results/coin_neutral/panel/h00", S / "nl_results/crypto_base/dev"
r = pd.read_pickle(Path(os.environ["TMPDIR"]) / "placebo.pkl")
r = r[r.fall < -.3]
c, q, f = (pd.read_parquet(PAN / f"{k}.parquet").loc[:"2024-12-31"] for k in ("close", "quote", "fill_last"))
lr = np.log(c).diff()
vol, med, two = np.log(lr.rolling(30, min_periods=25).std().shift(2)), q.rolling(30, min_periods=25).median().shift(2), np.log(c / c.shift(2))
ok = (c.notna().cumsum() >= 60) & (med >= 1e6) & vol.notna() & two.notna() & (q > 0) & c.notna()
ok[["BTCUSDT", "ETHUSDT"]] = False
nm = pd.read_csv(DEV / "coins.csv").query("market=='um'").symbol.tolist()
hi, cl = (np.load(DEV / f"um_60/{k}.npy", mmap_mode="r") for k in ("high", "close"))
T0, out, gone = pd.Timestamp("2020-01-01"), [], 0


def row(x, t, a):
    for i, n in enumerate(nm):
        if n == x.split("#")[0] and np.isfinite(cl[i, a]) and abs(cl[i, a] / f.at[t, x] - 1) < 1e-3:
            return i
    return None


for x in r.itertuples():
    a = int((x.day - T0) / pd.Timedelta(hours=1))
    cols = [k for k in c.columns if ok.at[x.day, k]]
    X = np.column_stack([np.log(med.loc[x.day, cols]), two.loc[x.day, cols], vol.loc[x.day, cols]]).astype(float)
    if x.coin not in cols:
        gone += 1
        continue
    d = (((X - X[cols.index(x.coin)]) / X.std(axis=0, ddof=1)) ** 2).sum(axis=1)
    d[cols.index(x.coin)] = np.inf
    m5 = [cols[k] for k in np.argsort(d)[:5]]
    i, js = row(x.coin, x.day, a), [row(k, x.day, a) for k in m5]
    if i is None or None in js:
        gone += 1
        continue
    H = np.asarray(hi[i, a + 1: a + 97]) / f.at[x.day, x.coin] - 1
    s = np.flatnonzero(H >= .2)
    five = np.nanmean([pd.Series(np.asarray(cl[j, a: a + 97])).ffill().to_numpy() / cl[j, a] - 1 for j in js], axis=0)
    out.append((x.day, x.coin, len(s) > 0, five[s[0] + 1] if len(s) else five[-1], five[-1], -H[s[0]] if len(s) else -pd.Series(np.asarray(cl[i, a: a + 97])).ffill().iloc[-1] / cl[i, a] + 1))
o = pd.DataFrame(out, columns=["day", "coin", "stopped", "five at the end of the case", "five after four days", "short"])
print("cases", len(o), "left out", gone, "stopped", int(o.stopped.sum()))
g = o[o.stopped]
print("stopped cases: the five made", round(g["five at the end of the case"].mean(), 3), "to the stop and", round(g["five after four days"].mean(), 3), "in four days")
for n, k in (("all", o), ("without the five collapses", o[~o.coin.str.contains("LUNA|FTT|SRM|ANC|RAY")])):
    print(n, len(k), "mean of days, stop at 20% (hourly highs): five sold at the stop", round((k.short + k["five at the end of the case"]).groupby(k.day).mean().mean(), 3), "| five held on, as in the card", round((k.short + k["five after four days"]).groupby(k.day).mean().mean(), 3))
