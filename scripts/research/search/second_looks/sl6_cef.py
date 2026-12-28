# ruff: noqa: E501
"""SL6, cf01 c: what the missing funds would have to have done, and the sort among funds that look like them."""

import sys

import numpy as np
import pandas as pd
from sl import EXT, SEARCH, log

sys.path.insert(0, str(SEARCH / "closed_end_funds"))
import lib as c  # noqa: E402

# (i) share missing by year. Gone funds are dated by the directory snapshots only; first sight 2009 = existed then.
g = pd.read_csv(EXT / "cef_universe/gone.csv", parse_dates=["first_list_seen", "last_list_seen"])
u = pd.read_csv(EXT / "cef_universe/living.csv", parse_dates=["yahoo_price_first"])
named = g[g["ticker_match"] == "name_match"]
for y in (2009, 2010, 2012, 2015, 2018, 2021):
    t = pd.Timestamp(f"{y}-12-31")
    live = (u["yahoo_price_first"] <= t).sum()
    for lab, z in (("all gone", g), ("gone, ticker matched by name", named)):
        dead = ((z["first_list_seen"] <= t + pd.Timedelta(days=200)) & (z["last_list_seen"] >= t - pd.Timedelta(days=200))).sum()
        print(y, lab, "living then and now", live, "gone since", dead, f"missing {dead / (dead + live):.0%}")
E27 = 2.7
print("\nshortfall of dead WIDE funds against the average dead fund (points a year) that makes the true gain zero, dead spread evenly:")
print({m: round(-E27 * (1 - m) / m, 1) for m in (0.3, 0.4, 0.5, 0.6)})
print("dead funds trail living ones by x points a year in every fifth and are over-represented in the wide fifth (book share q, universe share m): x that erases it")
for m in (0.3, 0.4, 0.5, 0.6):
    print(m, {f"{k:.2f} times": round(E27 / (min(k * m, 0.95) - m), 1) for k in (1.1, 1.25, 1.5)})

# (ii) the sort among look-alikes
d = c.load()
cal, disc, elig, cls = d["cal"], d["disc"], d["elig"], d["cls"]
M = c.rebal_days(cal, "M")
nav = np.log1p(d["navret"].fillna(0)).cumsum().where(d["nav"].ffill(limit=3).notna())
three = nav - nav.shift(756)
three = three.where(elig)
rank = three.T.groupby(cls).rank(pct=True).T
poor = elig & (rank <= 0.5)
good = elig & (rank > 0.5)


def ew(mask):
    out = {}
    for t in M:
        k = mask.loc[t]
        k = k[k].index
        out[t] = pd.Series(1.0 / len(k), index=k) if len(k) else pd.Series(dtype=float)
    return out


for tag, mask in (("weak three-year NAV (look like the dead)", poor), ("the other half", good)):
    base, n0 = c.run(d, ew(mask))
    o, n = c.run(d, c.quantile_weights(d, disc, M, elig=mask))
    o2, _ = c.run(d, c.quantile_weights(d, disc, M, elig=mask), cost_mult=2)
    x = o.net - base.net
    s, b = c.stats(d, o.net), c.stats(d, base.net)
    sub = [round(float(x.loc[f"{p}":f"{q}"].mean() * 252), 3) for p, q in ((2003, 2009), (2010, 2015), (2016, 2021))]
    log("cf01 c", f"SL6 sort among funds with {tag}", "2003 to 2021",
        f"{s['ret']:.1%} SR {s['sr']:.2f} loss {s['dd']:.0%}, {n:.0f} of {n0:.0f} names; equal weight of the same funds {b['ret']:.1%} SR {b['sr']:.2f}; "
        f"difference {x.mean() * 252:+.1%} (t {c.nw_t(x):.1f}), double cost {(o2.net - base.net).mean() * 252:+.1%}, periods {sub}")
