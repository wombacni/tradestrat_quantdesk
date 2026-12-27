# ruff: noqa: E501
"""SL3, after the look: both periods in one line (modelled fund to 2010, real fund from 2011), and what the model says of 2008."""

import sys

import numpy as np
import pandas as pd
from sl import SEARCH, log

sys.path.insert(0, str(SEARCH / "volatility"))
import lib as v  # noqa: E402
import sl3_cover as s  # noqa: E402

fund = s.model.where(s.r.VIXY.isna(), s.r.VIXY)
q = s.r[["SPY"]].assign(VIXY=fund)
one = pd.Series(1.0, q.index)
w = v.held(pd.DataFrame({"SPY": 0.9 * one, "VIXY": 0.1 * s.inv.fillna(0)}))
a = "2006-08-01"
for mult in (1, 2):
    net = v.run(w, q, s.cash, mult, start=a)
    spy, cash = q.SPY.loc[a:], s.cash.loc[a:]
    al, be, t = v.nw_alpha(net - cash, spy - cash)
    x = net - cash - be * (spy - cash)
    yr = x.groupby(x.index.year).sum()
    m = x.groupby(x.index.to_period("M")).sum().sort_values()
    f = v.stats(net, cash)
    k = (net - cash).std() / (spy - cash).std()
    less = v.stats(cash + k * (spy - cash), cash)
    log("VO03", f"SL3 pooled 2006 to 2021, cost x{mult}", "2006-08 to 2021-12",
        f"{f['cagr']:.1%} SR {f['sr']:.2f} loss {f['dd']:.0%}; same volatility {less['cagr']:.1%} SR {less['sr']:.2f} loss {less['dd']:.0%}; SPY {v.stats(spy, cash)['cagr']:.1%}, {v.stats(spy, cash)['dd']:.0%}; alpha {al:+.1%} (t {t:.1f}), residual vol {x.std() * 252**0.5:.1%}; "
        f"without the best year {yr.drop(yr.idxmax()).sum() / (len(x) / 252 - 1):+.1%} (best {yr.idxmax()}), without the three best months {m[:-3].sum() / (len(x) / 252):+.1%}; years above zero {(yr > 0).sum()} of {len(yr)}")
print("alpha by year", yr.round(3).to_dict(), "| best months", m[-4:].round(3).to_dict())
on = s.inv.shift(2)
print("spells", int(((on == 1) & (on.shift() != 1)).loc[a:].sum()), "| model fund 2008", round(float(np.prod(1 + s.model.loc["2008"]) - 1), 2))
c = [s.fit(s.ok & (s.ok.index < s.mid)), s.fit(s.ok & (s.ok.index >= s.mid))]
for n, k in zip(("coefficients of 2011-16", "coefficients of 2016-21"), c, strict=True):
    mm = pd.Series(s.F.to_numpy() @ k, s.r.index).clip(lower=-0.9)
    net = v.run(w, q.assign(VIXY=mm), s.cash, start=a).loc[:"2010"]
    ca, sp = s.cash.loc[a:"2010"], q.SPY.loc[a:"2010"]
    al, _, t = v.nw_alpha(net - ca, sp - ca)
    log("VO03", f"SL3 unseen years with {n}", "2006-08 to 2010-12", f"{v.stats(net, ca)['cagr']:.1%} SR {v.stats(net, ca)['sr']:.2f} loss {v.stats(net, ca)['dd']:.0%}, alpha {al:+.1%} (t {t:.1f})")
