# ruff: noqa: E501
"""Added after parts 1 to 5 were seen (marked so in the area file): the one modest form in detail, gate against constant leverage of the
same average size, what the gate may cost before the advantage is gone, and how long a proof would take. Writes s6_extra.csv."""
import numpy as np
import pandas as pd
import rb
from rb import lib
from s4_forward import decades, grow, moved

B = pd.read_pickle(rb.SCRATCH / "books.pkl")
P = rb.C["forward"]["market_premium"]
rows = []


def put(what, period, value, note=""):
    rows.append({"what": what, "period": period, "value": value, "note": note})
    print(f"{what} | {period} | {value} | {note}")


d = B["index_mix"]
for a in ("1928", "1963", "2000", "2013"):
    x = d.loc[a:]
    u = x.assign(net=x.bench, expo=1.0)
    for k in (1.5, 2.0):
        g, c = rb.at(x, k), rb.at(u, k * x.expo.mean())
        q = rb.growth_interval(g, c, 6)
        put(f"mix {k}x against index at {k * x.expo.mean():.2f}x (same average size)", f"{a}-2021", f"{rb.cagr(g):.1%}, {lib.max_dd(g):.0%} against {rb.cagr(c):.1%}, {lib.max_dd(c):.0%}", f"difference {q[0]:+.2f} ({q[1]:+.2f} to {q[2]:+.2f})")
for a in ("1928", "1963"):
    x = d.loc[a:]
    i = moved(x.assign(net=x.bench, expo=1.0), P)
    m = moved(x, P * x.expo.mean())
    gi = grow(i, 1)
    for k in (1.25, 1.5, 2.0):
        for s in (1.5, 2.45):
            v = (rb.cagr(rb.at(m, k, s)) - rb.cagr(m.rf)) * 100
            put(f"expected growth of mix {k}x minus the index, loan at bill + {s}", f"{a}-2021", round(v - gi, 2), f"gate may cost {(v - gi) / k:+.2f} points a year at scale 1 before nothing is left")
    t = (rb.at(d.loc[a:], 1.5) - d.bench.loc[a:])
    te = t.std() * 252**.5 * 100
    put("tracking difference to the index, mix 1.5x, points a year", f"{a}-2021", round(te, 1), f"years for t 2 at 0.6 points: {(2 * te / .6)**2:.0f}; at 1.7 points: {(2 * te / 1.7)**2:.0f}")
e = d.expo
ch = e.diff().abs() > 1e-9
put("sessions with a gate order a year; share moved a year", "1963-2021", f"{ch.loc['1963':].sum() / (len(e.loc['1963':]) / 252):.1f}; {e.diff().abs().loc['1963':].sum() / (len(e.loc['1963':]) / 252):.2f}")
A = moved(B["portfolio_a"], 4.83)
S = moved(B["portfolio_a"].assign(net=B["portfolio_a"].bench, expo=1.0), P)
L, _ = decades(A, [1.0, 1.25, 1.5, 1.75], 2000, 12)
H, _ = decades(S, [1.0], 2000, 12)
for j, k in enumerate((1.0, 1.25, 1.5, 1.75)):
    put(f"portfolio A {k}x at the expected figures: growth above bills, middle and bad decade's largest loss", "2008-2021", f"{grow(A, k):.2f}; {np.median(L[:, j]):.0%}, {np.percentile(L[:, j], 5):.0%}", f"SPY {grow(S, 1):.2f}; {np.median(H):.0%}, {np.percentile(H, 5):.0%}")
I = moved(d.assign(net=d.bench, expo=1.0), P)  # noqa: E741
M = moved(d, P * d.expo.mean())
L, _ = decades(M, [1.0, 1.25, 1.5], 2000, 12)
H, _ = decades(I, [1.0], 2000, 12)
for j, k in enumerate((1.0, 1.25, 1.5)):
    put(f"mix {k}x at the expected figures: middle and bad decade's largest loss", "1928-2021", f"{np.median(L[:, j]):.0%}, {np.percentile(L[:, j], 5):.0%}", f"index {np.median(H):.0%}, {np.percentile(H, 5):.0%}")
w = B["winners_turn"].loc["2000":]
kw = rb.scale_for_loss(w, lib.max_dd(w.bench))
g = rb.growth_interval(rb.at(w, kw), w.bench, 6)
put("winners filtered at equal loss since 2000", "2000-2021", f"scale {kw:.2f}", f"minus index {g[0]:+.2f} ({g[1]:+.2f} to {g[2]:+.2f})")
pd.DataFrame(rows).to_csv(rb.HERE / "s6_extra.csv", index=False)
rb.log([{"idea": "rb_extra", "variant": r["what"], "book": "see variant", "period": r["period"], "figure": f"{r['value']} | {r['note']}"} for r in rows])
