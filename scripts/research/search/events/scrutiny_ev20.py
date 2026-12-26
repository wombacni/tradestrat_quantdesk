# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Sceptic's checks of ev20 (second pass, fixed before the run). Rule A unchanged: TLT from the close of the 30-year auction
day to the last close of the month, else T-bills, 5 bp a side.
1 Were the auction days known? Announcement against auction date; auctions whose day was known less than 2 sessions ahead.
2 Two separate books: auction close to the sixth-last close of the month (auction part), and the last five sessions
  (= tsy_eom's window, not new). 3 Rule A against 'session 11 to month end': t of the daily difference.
4 Dependence on the first year: Sharpe and alpha of A for start years 2009 to 2016, and calendar years left out in turn.
5 Falsification on the 20-year auctions (monthly since May 2020): TLT five sessions to and after the auction. (10-year
  auctions with IEF were run by the first pass and are not repeated.)
6 Rough deflation of 1.05 for the number of looks."""
import evlib as e
import numpy as np
import pandas as pd
from batch3 import etf, tb
from bondauction import T
from bondauction import a as AU
from scipy.stats import norm

r = etf("TLT")["adj_close"].pct_change().dropna()
r = r[r.index >= "2009"]
ix = r.index; t = tb(ix); x = r - t
me = pd.Series(range(len(ix)), index=ix).groupby(pd.PeriodIndex(ix, freq="M")).max()
P = pd.DataFrame(0.0, index=ix, columns=["A", "auction", "last5", "plain", "outside"])
sess = []
for d in T("30-Year")[T("30-Year") >= "2009"]:
    i = ix.searchsorted(d); z = me[pd.Period(ix[i], "M")]
    P.iloc[i + 1:z + 1, 0] = 1; P.iloc[i + 1:max(z - 4, i + 1), 1] = 1
    sess.append(i - me[pd.Period(ix[i], "M") - 1] if pd.Period(ix[i], "M") - 1 in me else i + 1)
q = pd.Series(ix, index=ix).groupby(pd.PeriodIndex(ix, freq="M"))
P["last5"] = (q.rank(ascending=False) <= 5).astype(float); P["plain"] = (q.rank() >= 11).astype(float)
P["outside"] = 1 - P["A"]


def net(p, c=5):
    return p * x - p.diff().abs().fillna(0) * c / 1e4


def line(p, lo="2009", hi="2021", log=None):
    n, n2 = net(p)[lo:hi], net(p, 10)[lo:hi]
    al, ta, b = e.ols_alpha(n.to_numpy(), x[lo:hi].to_numpy()[:, None]); eq = (1 + n + t[lo:hi]).cumprod()
    s = f"exposure {p[lo:hi].mean():.2f}; net excess {n.mean()*25200:.1f}%/y Sharpe {n.mean()/n.std()*252**.5:.2f} (2x cost {n2.mean()/n2.std()*252**.5:.2f}) dd {(eq/eq.cummax()-1).min()*100:.0f}; alpha {al*100:.1f}% t {ta:.2f}"
    if log:
        e.log("ev20", log, f"{lo}-{hi}", s)
    return s


z = AU[AU["original_term"].astype(str).str.startswith("30-Year") & (AU["auction_date"] >= "2009")].drop_duplicates("auction_date")
an = pd.to_datetime(z["announcement_date"]); k = ix.searchsorted(z["auction_date"]) - ix.searchsorted(an)
print("30y auctions", len(z), "calendar days known ahead min/median", (z["auction_date"] - an).dt.days.min(), (z["auction_date"] - an).dt.days.median(), "sessions ahead min", k.min(),
      "| year count", z["auction_date"].dt.year.value_counts().sort_index().to_dict(), "| session of month", pd.Series(sess).value_counts().sort_index().to_dict())
print("closing time types", z["closing_ts"].dt.strftime("%H:%M").value_counts().to_dict())
print("offering bn by year", (z.groupby(z["auction_date"].dt.year)["offering_amount"].sum() / 1e9).round(0).to_dict())
for c, nm in (("A", None), ("plain", None), ("auction", "scrutiny: auction close to sixth-last close (own book)"), ("last5", "scrutiny: last five sessions only (tsy_eom window)")):
    print(c, line(P[c], log=nm))
    for lo, hi in (("2009", "2014"), ("2015", "2021")):
        print("    ", lo, hi, line(P[c], lo, hi, nm))
d = net(P["A"]) - net(P["plain"]); print("A minus plain %/y", d.mean() * 25200, "t", e.tstat(d, 20))
e.log("ev20", "scrutiny: rule A minus session 11 to month end", "2009-2021", f"{d.mean()*25200:.1f}%/y t {e.tstat(d,20):.2f}")
s = {y: line(P["A"], str(y)) for y in range(2009, 2017)}
for y, v in s.items():
    print(y, v)
n = net(P["A"]); yrs = {y: round(n[n.index.year != y].mean() / n[n.index.year != y].std() * 252 ** .5, 2) for y in range(2009, 2022)}
print("leave one year out", yrs); e.log("ev20", "scrutiny: start years 2009..2016 and one year left out", "2009-2021", f"Sharpe by start {[v.split('Sharpe ')[1][:4] for v in s.values()]}; leave-one-out {min(yrs.values())} to {max(yrs.values())}")
# 20-year
tw = T("20-Year"); tw = tw[tw >= "2020-05"]; L = []
for d_ in tw:
    i = ix.searchsorted(d_)
    if i + 5 < len(ix):
        L.append((r.iloc[i - 4:i + 1].sum(), r.iloc[i + 1:i + 6].sum()))
L = pd.DataFrame(L, columns=["pre", "post"]) * 1e4; w = L["post"] - L["pre"]
s = f"n {len(L)}; five sessions to the auction {L.pre.mean():.0f} bp (t {L.pre.mean()/L.pre.std()*len(L)**.5:.1f}), after {L.post.mean():.0f} (t {L.post.mean()/L.post.std()*len(L)**.5:.1f}); after minus before {w.mean():.0f} (t {w.mean()/w.std()*len(L)**.5:.1f})"
# same months, 30-year
print("20y:", s); e.log("ev20", "scrutiny falsification: 20-year auctions, TLT", "2020-05..2021", s)
yrs_ = len(n) / 252; sr = n.mean() / n.std() * 252 ** .5
sk, ku = n.skew(), n.kurt() + 3; sd = sr / 252 ** .5
se = np.sqrt((1 - sk * sd + (ku - 1) / 4 * sd ** 2) / len(n)) * 252 ** .5
print("se of Sharpe", se, "years", yrs_)
for N in (20, 42, 245):   # own looks of the first pass; with ev17 and this pass; the whole area
    g = .5772; m0 = se * ((1 - g) * norm.ppf(1 - 1 / N) + g * norm.ppf(1 - 1 / (N * np.e)))
    p = min(1, 2 * (1 - norm.cdf(sr / se)) * N); h = norm.ppf(1 - p / 2) * se
    print(f"N {N}: best of N lucky rules {m0:.2f}; Sharpe minus that {sr-m0:.2f}; deflated probability {norm.cdf((sr-m0)/se):.3f}; Bonferroni-equivalent Sharpe {h:.2f}")
