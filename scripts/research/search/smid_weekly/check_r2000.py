# ruff: noqa: E501
"""Sceptic's look at the one thing seen after the fact: 12-1 winners among Russell 2000 members outside
the S&P 1500. Hindsight: one of 72 list readings. Everything here is logged as a check."""

import sys
import warnings

import numpy as np
import pandas as pd
from lib import END, STORE, Data, blocks, cagr, log, loss, nw, sharpe
from signals import by_industry, past, spread_out, top, vol

warnings.filterwarnings("ignore")
d = Data(strict="strict" in sys.argv)
Y1 = d.days.get_loc("2017-01-03")
R = d.ok & (d.group == 2)
SETS = {"R2000 rest": R, "S&P 600": d.ok & (d.group == 1), "S&P 400": d.ok & (d.group == 0)}
rf = pd.Series(d.rf, d.days)


def base(ok):
    return d.book(lambda t: ok[t].astype(float), 4, Y1)["gross"].mean(axis=1)


def show(name, pick, u, extra=None, idea="SW14", kind="check"):
    b = d.book(pick, 4, Y1)
    g, c = b["gross"].mean(axis=1), b["cost"].mean(axis=1)
    n = g - c
    a = n - u
    se = blocks(a.to_numpy(), a.index)
    m = a.mean() * 252
    y = a.groupby(a.index.year).mean() * 252
    al, t, be = nw(n - rf.reindex(n.index), (u - rf.reindex(n.index)).to_numpy()[:, None])
    fig = (f"net {cagr(n):.1%} against {cagr(u):.1%}; net active {m:+.1%} (t {m / se:.1f}), double cost {m - c.mean() * 252:+.1%}, "
           f"beta {be[0]:.2f} alpha {al:+.1%} (t {t:.1f}); names {b['names']:.0f}, turnover {b['turn']:.1f}x; loss {loss(n):.0%} against "
           f"{loss(u):.0%}; Sharpe {sharpe(n, rf.reindex(n.index)):.2f} against {sharpe(u, rf.reindex(n.index)):.2f}; years "
           + " ".join(f"{k}:{v:+.0%}" for k, v in y.items()) + f"; without 2020 {a[a.index.year != 2020].mean() * 252:+.1%}")
    log(idea, name, "2017-02 to 2021-12", fig, kind)
    return n, u, m, m / se


mom = past(d, 231, 20)
if "strict" in sys.argv:
    show("R2000 rest, best fifth 12-1, strict delisting table", top(mom, R), base(R))
    sys.exit()

uR = base(R)
n, u, *_ = show("R2000 rest, best fifth 12-1", top(mom, R), uR)
show("R2000 rest, best 40 names 12-1 (10 a week)", lambda t: (lambda w, s: np.where(s >= np.sort(s[np.isfinite(s) & R[t]])[-10], 1.0, 0.0) * R[t])(None, np.nan_to_num(mom[t], nan=-9)), uR)
rel = mom - spread_out(by_industry(mom, R, d.ind, 5, len(d.inds)), d.ind)
show("R2000 rest, 12-1 within industry", top(rel, R), uR)
hc = np.isin(d.ind, [i for i, s in enumerate(d.inds) if any(k in s for k in ("Pharma", "Biotech", "Life Sci", "Health"))])
show("R2000 rest without health care", top(mom, R & ~hc), base(R & ~hc))
for s, ok in SETS.items():
    p = np.where(ok & (mom > -9), vol(d), np.nan)
    hot = p >= np.nanmedian(p, axis=1, keepdims=True)
    show(f"{s}, 12-1 in the volatile half", top(mom, ok & hot), base(ok & hot))
# alpha beyond market, size, low volatility and the plain momentum of the S&P 400 and 600
low = d.book(top(-vol(d), R), 4, Y1)["gross"].mean(axis=1)
sp = d.book(top(mom, d.ok & (d.group < 2)), 4, Y1)["gross"].mean(axis=1)
spy, iwm = d.fund("SPY").reindex(n.index), d.fund("IWM").reindex(n.index)
f = rf.reindex(n.index)
for nm, X in (("SPY, IWM less SPY, universe, low volatility", [spy - f, iwm - spy, u - iwm, low - u]),
              ("the same and S&P 400/600 momentum", [spy - f, iwm - spy, u - iwm, low - u, sp - base(d.ok & (d.group < 2))])):
    a, t, b = nw(n - f, np.column_stack(X))
    log("SW14", f"R2000 rest 12-1, alpha after {nm}", "2017-02 to 2021-12", f"{a:+.1%} (t {t:.1f}), betas {np.round(b, 2).tolist()}", "check")
# neighbours
for s, ok in SETS.items():
    us, out = base(ok), []
    for look in (63, 126, 189, 231):
        for skip in (5, 20):
            for sh in (0.1, 0.2, 0.33):
                b = d.book(top(past(d, look, skip), ok, sh), 4, Y1)
                a = (b["gross"] - b["cost"]).mean(axis=1) - us
                out.append((a.mean() * 252, a.mean() * 252 / blocks(a.to_numpy(), a.index, 500)))
    o = np.array(out)
    log("SW14", f"{s}, 24 neighbours (4 windows, 2 skips, 3 shares)", "2017-02 to 2021-12",
        f"net active {o[:, 0].min():+.1%} to {o[:, 0].max():+.1%}, median {np.median(o[:, 0]):+.1%}; t {o[:, 1].min():.1f} to {o[:, 1].max():.1f}, median {np.median(o[:, 1]):.1f}", "check")
# published: winners among the smallest companies, long only
x = pd.read_parquet(STORE / "ext/french/clean/25_portfolios_me_prior_12_2_daily__vw_returns_daily.parquet",
                    filters=[("date", "<=", pd.Timestamp(END))])
x = x.set_index("series", append=True)["value"].unstack()
print(list(x.columns))
for k, row in (("smallest fifth", ("SMALL", "ME1")), ("second fifth", ("ME2",)), ("third fifth", ("ME3",))):
    c = [q for q in x.columns if q.startswith(row)]
    w = [q for q in c if q.endswith(("HiPRIOR", "PRIOR5"))]
    a = (x[w].mean(axis=1) - x[c].mean(axis=1)).dropna()
    parts = []
    for p, q in (("1963", "1999"), ("2000", "2009"), ("2010", "2016"), ("2017", "2021")):
        z = a[p:q]
        parts.append(f"{p}-{q} {z.mean() * 252:+.1%} (t {z.mean() * 252 / blocks(z.to_numpy(), z.index, 500):.1f})")
    log("SW14", f"published winners less all, {k}, gross", "1963 to 2021", "; ".join(parts), "check")
