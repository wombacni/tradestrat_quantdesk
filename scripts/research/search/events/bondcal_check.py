# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""ev20 comparison with the plain version of the idea, and the natural placebo (years without a monthly 30-year auction).
Honest order of events: the TLT profile around auctions (bondprofile.py) had been seen before ev20 A was written."""
import evlib as e
import pandas as pd
from batch3 import etf, timing
from bondauction import T, c30, g


def part(ix, lo, hi=None):
    q = pd.Series(ix, index=ix).groupby(pd.PeriodIndex(ix, freq="M"))
    k = q.rank()
    return (k >= lo) & ((k <= hi) if hi else True)


r = etf("TLT")["adj_close"].pct_change().dropna()
q = g[c30].dropna()[:"2002-07-29"]
timing("ev20", "plain: TLT from session 11 to month end, 2009-2021", r["2009":], part(r.index, 11)["2009":])
timing("ev20", "placebo years: TLT session 11 to month end, 2002-2008 (6 auctions)", r[:"2008"], part(r.index, 11)[:"2008"])
timing("ev20", "computed 30y session 11 to month end, 1985-2002", q, part(q.index, 11))

# TLT 2009-2021: where in the month the return is earned
x = r["2009":]
ix = x.index
s = ix.searchsorted(T("30-Year")["2009":] if False else T("30-Year")[T("30-Year") >= "2009"])
lab = pd.Series("start of month to auction week", index=ix)
me = pd.Series(range(len(ix)), index=ix).groupby(pd.PeriodIndex(ix, freq="M")).max()
for i in s:
    if i >= len(ix):
        continue
    end = me[pd.Period(ix[i], "M")]
    lab.iloc[i + 1:end + 1] = "after auction, before last 5"
    lab.iloc[max(end - 4, i + 1):end + 1] = "last 5 of month"
    lab.iloc[max(i - 4, 0):i + 1] = "auction week (5 sessions to auction)"
for half, z in (("2009-2021", x), ("2009-2014", x[:"2014"]), ("2015-2021", x["2015":])):
    y = z.groupby(lab.reindex(z.index)).agg(["mean", "std", "count"])
    txt = "; ".join(f"{k}: {v['mean']*1e4:.1f} bp/day t {v['mean']/v['std']*v['count']**.5:.1f} n {int(v['count'])}" for k, v in y.iterrows())
    print("\n", half, txt)
    e.log("ev20", "diagnostic: TLT by part of the month", half, txt)

# month-level t and dependence on the best months
p = lab.isin(["after auction, before last 5", "last 5 of month"])
m = (x.where(p, 0)).groupby(pd.PeriodIndex(ix, freq="M")).sum()
o = (x.where(~p, 0)).groupby(pd.PeriodIndex(ix, freq="M")).sum()
print("\n months", len(m), "mean in-window", round(m.mean() * 1e4), "bp t", round(m.mean() / m.std() * len(m) ** .5, 2), "; out", round(o.mean() * 1e4),
      "bp t", round(o.mean() / o.std() * len(o) ** .5, 2), "; without best 10 months", round(m.sort_values()[:-10].mean() * 1e4))
