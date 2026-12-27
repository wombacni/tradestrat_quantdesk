# ruff: noqa: E501
"""LT34, the auction part of ev20 only, frozen as in events/scrutiny_ev20.py: TLT from the close of the 30-year auction day to the
sixth-last close of the month, else T-bills, 5 bp a side (10 beside). Split fixed in advance: 2009-2014 and 2015-2021. No variant.
The events area's data code is used (evlib, batch3.etf, batch3.tb, bondauction.T); nothing is written to that area."""

import sys

import lib
import numpy as np
import pandas as pd

sys.path.insert(0, str(lib.REPO / "scripts/research/search/events"))
import evlib as e  # noqa: E402

e.log = lambda *a, **k: None  # the other area's trials.csv is not touched
from batch3 import etf, tb  # noqa: E402
from bondauction import T  # noqa: E402

r = etf("TLT")["adj_close"].pct_change().dropna().loc["2009":]
assert r.index[-1] <= pd.Timestamp("2021-12-31")
ix = r.index
x = r - tb(ix)
per = pd.PeriodIndex(ix, freq="M")
me = pd.Series(range(len(ix)), index=ix).groupby(per).max()
p, ev = pd.Series(0.0, ix), []
for d in T("30-Year")[T("30-Year") >= "2009"]:
    i = ix.searchsorted(d)
    z = max(me[pd.Period(ix[i], "M")] - 4, i + 1)
    p.iloc[i + 1:z] = 1
    if z > i + 1:
        ev.append((ix[i], x.iloc[i + 1:z].sum() * 1e4, z - i - 1))
ev = pd.DataFrame(ev, columns=["auction", "bp", "days"]).set_index("auction")
rng = np.random.default_rng(34)


def month_boot(lo, hi, n=20000):
    """Months drawn with replacement: excess return a year, Sharpe, alpha to TLT, bp per auction."""
    q = pd.DataFrame({"n": net(5).loc[lo:hi], "x": x.loc[lo:hi]})
    g = q.groupby(q.index.to_period("M"))
    S = np.column_stack([g.size(), g.n.sum(), (q.n**2).groupby(q.index.to_period("M")).sum(), g.x.sum(), (q.x**2).groupby(q.index.to_period("M")).sum(), (q.n * q.x).groupby(q.index.to_period("M")).sum()])
    k = rng.integers(0, len(S), (n, len(S)))
    N, a, aa, b, bb, ab = S[k].sum(1).T
    beta = (ab / N - a * b / N**2) / (bb / N - (b / N)**2)
    return {"excess": a / N * 25200, "sharpe": a / N / np.sqrt(aa / N - (a / N)**2) * 252**.5, "alpha": (a - beta * b) / N * 25200}


def net(c):
    return p * x - p.diff().abs().fillna(0) * c / 1e4


rows, B = [], {}
for lo, hi in (("2009", "2021"), ("2009", "2014"), ("2015", "2021")):
    n, m = net(5).loc[lo:hi], net(10).loc[lo:hi]
    al, ta, _ = e.ols_alpha(n.to_numpy(), x.loc[lo:hi].to_numpy()[:, None])
    B[lo + hi] = month_boot(lo, hi)
    ci = {k: np.quantile(v, [.025, .975]) for k, v in B[lo + hi].items()}
    w = ev.bp.loc[lo:hi]
    s = (f"excess {n.mean() * 25200:.1f}%/y ({ci['excess'][0]:.1f} to {ci['excess'][1]:.1f}); Sharpe {n.mean() / n.std() * 252**.5:.2f} ({ci['sharpe'][0]:.2f} to {ci['sharpe'][1]:.2f}), double cost {m.mean() / m.std() * 252**.5:.2f}; "
         f"alpha {al * 100:.1f}% ({ci['alpha'][0]:.1f} to {ci['alpha'][1]:.1f}), t {ta:.1f}; per auction {w.mean():.0f} bp gross (se {w.std() / len(w)**.5:.0f}, n {len(w)}, median {w.median():.0f}, up {(w > 0).mean():.0%})")
    print(lo, hi, s)
    rows.append({"idea": "pf_lt34", "variant": "ev20 auction part, frozen", "book": "TLT", "period": f"{lo}-{hi}", "figure": s})
for k in ("excess", "sharpe", "alpha"):
    d = B["20152021"][k] - B["20092014"][k]
    print("later minus earlier", k, np.round([np.median(d), *np.quantile(d, [.025, .975])], 2), "share below zero", round((d < 0).mean(), 2))
    rows.append({"idea": "pf_lt34", "variant": f"later minus earlier, {k}", "book": "TLT", "period": "2009-2021", "figure": f"{np.median(d):.2f} ({np.quantile(d, .025):.2f} to {np.quantile(d, .975):.2f})"})
a, b = ev.bp.loc[:"2014"], ev.bp.loc["2015":]
print("per auction later minus earlier", round(b.mean() - a.mean()), "se", round((a.var() / len(a) + b.var() / len(b))**.5))
lib.log_trial(rows)
