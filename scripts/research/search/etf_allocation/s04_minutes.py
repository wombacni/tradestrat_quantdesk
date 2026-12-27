# ruff: noqa: E501
"""EA08 V3 (nights with a sale at 09:31 or 09:35 from minute bars) and EA09 (country funds faded at 15:40)."""
import numpy as np
import pandas as pd
from lib import alpha_t, bill, prices, report, trial

m = pd.read_parquet("/private/tmp/claude-501/s/458681496549/scratchpad/search/etf_allocation/minutes.parquet")
W = {c: m.pivot_table(index="date", columns="ticker", values=c) for c in ("open", "p0931", "p0935", "p1540", "pclose")}
idx = W["pclose"].index
assert idx.max() <= pd.Timestamp("2021-12-31")
rf = bill(idx)
c = W["pclose"]
opx = prices(list(c.columns), "adj_open", "2016-01-01").reindex(idx) / prices(list(c.columns), "adj_close", "2016-01-01").reindex(idx).shift(1) - 1
print("night a year, gross, 2016 to 2021 (daily bar open, 09:31, 09:35)")
print(pd.DataFrame({"daily open": opx.mean() * 252, **{k: (W[k] / c.shift(1) - 1).mean() * 252 for k in ("open", "p0931", "p0935")},
                    "whole day": (c / c.shift(1) - 1).mean() * 252}).loc[["GLD", "SLV", "GDX", "TLT", "EEM", "IWM", "SPY", "QQQ"]].round(3).to_string())
five = ["GLD", "SLV", "GDX", "EEM", "TLT"]
x = (W["p0931"] / c.shift(1) - 1)[five].mean(axis=1).iloc[1:]
b = (c / c.shift(1) - 1)[five].mean(axis=1)
o = report("V3 five funds, night, sold 09:31, 2bp", x - 4e-4, rf, b, x2=x - 8e-4)
trial("EA08", "V3 five funds, night, sold 09:31", o, "minute bars 2016 to 2021, 2 bp a side")

k = ["EWJ", "EWG", "EWU", "EWA", "EWH", "EWY", "EWT", "EWQ", "EWI", "FXI"]
intr = W["p1540"] / W["open"] - 1
beta = intr[k].rolling(60).cov(intr["SPY"]).div(intr["SPY"].rolling(60).var(), axis=0).shift(1)
res = intr[k] - beta.mul(intr["SPY"], axis=0)
tot = prices(k + ["SPY"], start="2016-01-01").pct_change(fill_method=None).reindex(idx)
pick = (res.rank(axis=1) <= 2).astype(float).where(res.notna().all(axis=1), 0) / 2
for nm, hold in [("V1 two weakest, one session", 1), ("V2 two weakest, five sessions", 5)]:
    w = sum(pick.shift(i) for i in range(1, hold + 1)) / hold   # bought at the close of t (seen 15:40), earns t+1
    tr = w.shift(-1).fillna(0).sub(w.fillna(0)).abs().sum(axis=1)
    g = (w * tot[k]).sum(axis=1)
    x, x2 = (g - tr * 5e-4).iloc[70:], (g - tr * 1e-3).iloc[70:]
    ew = tot[k].mean(axis=1)
    o = report(nm, x, rf, ew, tr.iloc[70:], x2)
    print("   gross minus equal weight a year", round(float((g - ew).iloc[70:].mean() * 252), 4), "t", round(alpha_t(g.iloc[70:], ew, rf)[1], 2))
    trial("EA09", nm, o, "against the ten funds held, 5 bp a side")
ic = pd.concat([res.stack(), tot[k].shift(-1).stack()], axis=1).dropna()
print("rank correlation of the residual with the next session", round(float(res.rank(axis=1).corrwith(tot[k].shift(-1).rank(axis=1), axis=1).mean()), 4))
s = np.sign(intr["SPY"])
print("next-session return of ten funds minus SPY after SPY up / down days (bp)",
      ((tot[k].mean(axis=1) - tot["SPY"]).shift(-1).groupby(s).mean() * 1e4).round(1).to_dict())
