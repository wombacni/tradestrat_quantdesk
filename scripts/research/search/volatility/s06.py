"""Halves, crises and years of the rules that stood out, against constant exposure."""

import numpy as np
import pandas as pd
from lib import funds, held, indices, nw_alpha, rf, run, stats, svxy_const, without

r = funds()
x = indices(r.index)
cash = rf(r.index)
days = r.index


def compare(name, w, rr, start):
    net = run(w, rr, cash, start=start)
    mean = w.loc[start:].fillna(0).mean()
    const = run(
        held(pd.DataFrame({c: float(mean[c]) for c in w}, index=days)), rr, cash, start=start
    )
    diff = net - const
    half = net.index[len(net) // 2]
    t = nw_alpha(diff, pd.Series(np.zeros(len(diff)), diff.index) + (diff.index >= half))[2]
    print(
        name,
        "| diff a year",
        round(diff.mean() * 252, 4),
        "halves",
        round(diff[diff.index < half].mean() * 252, 4),
        round(diff[diff.index >= half].mean() * 252, 4),
        "| t of mean",
        round(diff.mean() / diff.std() * np.sqrt(len(diff)), 2),
        "| sr",
        round(stats(net, cash)["sr"], 3),
        "const",
        round(stats(const, cash)["sr"], 3),
    )
    y = diff.resample("YE").sum()
    best = y.idxmax()
    print(
        "   years ahead",
        int((y > 0).sum()),
        "of",
        len(y),
        "| best",
        best.year,
        round(y.max(), 3),
        "| without best year, a year",
        round(diff[diff.index.year != best.year].mean() * 252, 4),
    )
    q = without(without(diff, "2018-02"), "2020-03")
    print("   without Feb 2018 and Mar 2020", round(q.mean() * 252, 4), "half-split t", round(t, 2))


vv = x.VVIX.ffill(limit=3)
p = vv.rolling(252).rank(pct=True)
for cut in (0.8, 0.9):
    compare(
        f"VO04 out above {cut}", held((~(p > cut)).astype(float).to_frame("SPY")), r, "2007-10-01"
    )
rise = vv - vv.shift(5)
compare(
    "VO04 v3 spike",
    held((~(rise > 2 * rise.rolling(252).std())).astype(float).to_frame("SPY")),
    r,
    "2007-10-01",
)


def third_friday(y, m):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(4 - d.day_of_week) % 7 + 14)


settle = pd.Series(False, days)
for d in [third_friday(y, m) for y in range(2011, 2023) for m in range(1, 13)][1:133]:
    i = days.searchsorted(d - pd.Timedelta(days=30), side="right")
    settle.iloc[max(i - 5, 0) : i] = True
w = settle.astype(float).to_frame("SVXY")
compare("VO08 v3 as traded", w, r, "2011-10-07")
compare("VO08 v3 -0.5x", w, r.assign(SVXY=svxy_const(r.SVXY, 0.5)), "2011-10-07")

inv = (x.VIX / x.VIX3M > 1).astype(float)
S = "2011-01-07"
net = run(held(pd.DataFrame({"SPY": 0.9 + 0 * inv, "VIXY": 0.1 * inv})), r, cash, start=S)
k = (net - cash.loc[S:]).std() / (r.SPY - cash).loc[S:].std()
less = run(held(pd.DataFrame({"SPY": k}, index=days)), r, cash, start=S)
half = net.index[len(net) // 2]
for n, s in (("cover", net), ("less stock", less)):
    print(
        "VO03",
        n,
        "sr halves",
        round(stats(s[s.index < half], cash)["sr"], 3),
        round(stats(s[s.index >= half], cash)["sr"], 3),
    )
diff = net - less
print(
    "VO03 t of mean diff",
    round(diff.mean() / diff.std() * np.sqrt(len(diff)), 2),
    "share of days with cover",
    round(inv.loc[S:].mean(), 3),
)
