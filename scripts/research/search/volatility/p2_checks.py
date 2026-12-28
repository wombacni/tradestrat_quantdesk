# ruff: noqa: E501
"""Luck measures of p2_plan.yaml, the fund in place of the futures, the years before the three-month index."""

import numpy as np
import p2_lib as p
import pandas as pd
from p2_main import ONE, A, b, fmt, g, on

LESS = b(0.9 * ONE, 0 * ONE)
SPAN = "2006-08 to 2021-12"


def show(tag, r, base=LESS, span=SPAN):
    m = p.month_boot(r, base.loc[r.index])
    x = p.line(r)
    fig = f"{fmt(x)}; against less {m['diff']:+.2%} [{m['lo']:+.2%}, {m['hi']:+.2%}] t {m['t']:.2f}"
    print(f"{tag}: {fig}")
    p.log(tag, span, fig)


print("NEIGHBOURS")
show("line 0.95", b(0.9 * ONE, 0.1 * p.signal(0.95)))
show("line 1.05", b(0.9 * ONE, 0.1 * p.signal(1.05)))
show("one more day of lag", b(0.9 * ONE, 0.1 * p.signal(delay=1)))
show("cover 5% (95% stocks), base 95/5", b(0.95 * ONE, 0.05 * on), b(0.95 * ONE, 0 * ONE))
show("cover 15% (85% stocks), base 85/15", b(0.85 * ONE, 0.15 * on), b(0.85 * ONE, 0 * ONE))
show("bought once a spell, no reset", b(0.9 * ONE, 0.1 * on, reset=False))
show("stocks halved on the same days, no cover", b(0.9 * (1 - 0.5 * on), 0 * ONE))
show("pair, cover scaled by the gate", b(0.9 * g, 0.1 * on * g), b(0.9 * g, 0 * ONE))
show("pair, one more day of lag", b(0.9 * g, 0.1 * p.signal(delay=1)), b(0.9 * g, 0 * ONE))

print("\nFUND against FUTURES, 2011-01-07 on")
s0 = "2011-01-07"
fund = p.fund_book(0.1 * on, s0)
fut = b(0.9 * ONE, 0.1 * on, start=s0)
l11 = b(0.9 * ONE, 0 * ONE, start=s0)
show("VIXY in place of the futures", fund, l11, "2011-01 to 2021-12")
show("futures, the same days", fut, l11, "2011-01 to 2021-12")
show("SPY, the same days", p.SPY.loc[s0:], l11, "2011-01 to 2021-12")
d = pd.DataFrame({"fund": np.log1p(fund) - np.log1p(l11), "fut": np.log1p(fut) - np.log1p(l11)})
print((d.groupby(d.index.year).sum()).round(4).T.to_string())
h = on.shift().loc[s0:]
rows = []
for a, e in p.spells(h, 1):
    i, j = d.index.get_loc(a), d.index.get_loc(e)
    rows.append((a.date(), e.date(), *d.iloc[max(i - 1, 0) : j + 1].sum()))
z = pd.DataFrame(rows, columns=["from", "to", "fund", "fut"]).assign(gap=lambda t: t.fund - t.fut)
print(
    z.reindex(z.gap.abs().sort_values(ascending=False).index)
    .head(8)
    .round(4)
    .to_string(index=False)
)
q = z.gap
print(
    f"spells {len(z)}; mean gap {q.mean():.4f}, t {q.mean() / q.std() * len(q) ** 0.5:.2f}, without Feb 2018 sum {q.sum() - q[z['from'].astype(str) == '2018-02-06'].sum():.4f} of {q.sum():.4f}; median {q.median():.4f}"
)

print("\nCOVER by year (futures only, log)")
c = np.log1p(p.COVER.loc[A:])
print(c.groupby(c.index.year).sum().map(lambda t: f"{np.expm1(t):+.0%}").to_dict())
hh = on.shift().loc[A:].fillna(0) > 0
print(
    "cover mean a day held",
    f"{p.COVER.loc[A:][hh].mean():.4f}",
    "not held",
    f"{p.COVER.loc[A:][~hh].mean():.4f}",
    "SPY on held days",
    f"{p.SPY.loc[A:][hh].mean():.5f}",
)
bt = np.polyfit(p.SPY.loc[A:][hh], p.COVER.loc[A:][hh], 1)
print("on held days: beta to SPY", round(bt[0], 2), "intercept a day", round(bt[1], 5))

print("\nROTATION of the signal in time")
rng = np.random.default_rng(1)
i0 = p.DAYS.searchsorted(pd.Timestamp(A)) - 1
base = on.iloc[i0:].to_numpy()
cv, sp, rf = (
    p.COVER.iloc[i0:].fillna(0).to_numpy(),
    p.SPY.iloc[i0:].to_numpy(),
    p.RF.iloc[i0:].to_numpy(),
)


def quick(w):  # gross of the roll; 26 bp a side on switches
    w = np.r_[0, w[:-1]]
    r = 0.9 * sp + 0.1 * rf + 0.1 * w * cv - np.abs(np.diff(w, prepend=0)) * 2.6e-4
    x = np.cumsum(np.log1p(r))
    return x[-1] / len(x) * 252, np.exp(x - np.maximum.accumulate(np.maximum(x, 0))).min() - 1


me = quick(base)
nul = np.array([quick(np.roll(base, k)) for k in rng.integers(60, len(base) - 60, 1000)])
fig = f"rule {me[0]:.4f}, loss {me[1]:.3f}; share of rotations with at least that growth {(nul[:, 0] >= me[0]).mean():.3f}, with that loss or less {(nul[:, 1] >= me[1]).mean():.3f}, both {((nul[:, 0] >= me[0]) & (nul[:, 1] >= me[1])).mean():.3f}; median {np.median(nul[:, 0]):.4f}"
print(fig)
p.log("1000 rotations of the signal", SPAN, fig)

print("\nAPART: 2004-04 to 2006-07, first settle above the second")
sf = p.signal_futures()
a, z = "2004-04-01", "2006-07-31"
r = p.book(0.9 * ONE, 0.1 * sf, a, z)[0]
l04 = p.book(0.9 * ONE, 0 * ONE, a, z)[0]
heldf = sf.shift().loc[a:z]
print(
    "days",
    len(r),
    "held",
    int(heldf.sum()),
    "missing among them",
    int(p.COVER.loc[a:z][heldf > 0].isna().sum()),
    "missing all",
    int(p.COVER.loc[a:z].isna().sum()),
    "spells",
    len(p.spells(heldf)),
)
show("apart: 2004-04 to 2006-07 on the futures ratio", r, l04, "2004-04 to 2006-07")
x = p.month_boot(r, l04)
sf6 = (sf.shift().loc[A:] > 0) & p.F.m2.shift(2).loc[A:].notna()
print(
    "agreement of the two signals from 2006-08",
    round(float((sf6 == hh).mean()), 3),
    "futures ratio on",
    round(float(sf6.mean()), 3),
)

print("\nexpected t of five years")
dd = np.log1p(b(0.9 * ONE, 0.1 * on)) - np.log1p(LESS)
mo = dd.groupby(dd.index.to_period("M")).sum()
print(
    "monthly mean, sd",
    mo.mean(),
    mo.std(),
    "t in 5 years",
    round(mo.mean() / mo.std() * 60**0.5, 2),
    "detectable a year at t 2",
    round(2 * mo.std() * 60**0.5 / 5, 4),
)
