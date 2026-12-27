# ruff: noqa: E501
"""Second look at what passed the first screen (cf01 c level, cf01 b z monthly, cf11 a NAV momentum).
Run after
screens.py. Every line is a look and goes to trials.csv."""

import lib
import numpy as np
import pandas as pd

d = lib.load()
cal, disc, elig, cls = d["cal"], d["disc"], d["elig"], d["cls"]
M = lib.rebal_days(cal, "M")
r = disc.rolling(252, min_periods=189)
z252 = (disc - r.mean()) / r.std()
lnav = np.log1p(d["navret"].fillna(0)).cumsum().where(d["nav"].ffill(limit=3).notna())
SCORES = {"cf01c": disc, "cf01b": z252, "cf11a": -(lnav - lnav.shift(126))}


def ew(mask, **kw):
    t = {}
    for day in M:
        k = mask.loc[day]
        k = k[k].index
        t[day] = pd.Series(1.0 / len(k), index=k) if len(k) else pd.Series(dtype=float)
    return lib.run(d, t, **kw)[0]


def report(idea, var, score, mask, **kw):
    t = lib.quantile_weights(d, score, M, elig=mask)
    out, n = lib.run(d, t, **kw)
    base = ew(mask, **kw)
    x = out.net - base.net
    s, sb = lib.stats(d, out.net), lib.stats(d, base.net)
    xx = x[~x.index.year.isin([2008, 2009])]
    txt = (
        f"ret {s['ret']:.1%} SR {s['sr']:.2f} DD {s['dd']:.0%} | EW {sb['ret']:.1%} SR {sb['sr']:.2f} | vsEW "
        f"{x.mean() * 252:+.1%} (t {lib.nw_t(x):.1f}) | without 2008-09 {xx.mean() * 252:+.1%} "
        f"(t {lib.nw_t(xx):.1f}) | 2016-21 {x.loc['2016':].mean() * 252:+.1%} | names {n:.0f}"
    )
    print(idea, var, txt, flush=True)
    lib.log(idea, var, "2003-2021", txt)
    return out, t


for k, sc in SCORES.items():
    out, t = report(k, "check_base", sc, elig)
    report(k, "check_lag5", sc, elig, lag=5)
    report(k, "check_municipal_only", sc, elig & (cls == "municipal"))
    report(k, "check_without_municipal", sc, elig & (cls != "municipal"))
    report(k, "check_adv_from_1m", sc, elig & (d["adv"] >= 1_000_000))
    y = (1 + out.net).groupby(out.index.year).prod() - 1
    b = (1 + out.bench).groupby(out.index.year).prod() - 1
    e = (1 + ew(elig).net).groupby(out.index.year).prod() - 1
    print(pd.DataFrame({"book": y, "ew": e, "index": b}).mul(100).round(1).to_string())
    days = [day for day in sorted(t) if day >= lib.START]
    orders = [
        len(set(t[a].index) ^ set(t[b_].index)) for a, b_ in zip(days, days[1:], strict=False)
    ]
    print(k, "names that change a month: median", np.median(orders), "mean", np.mean(orders))

# pre-2021 worst: March 2020
o = lib.run(d, lib.quantile_weights(d, disc, M))[0]
for a, z in (("2008-01-01", "2008-12-31"), ("2020-02-19", "2020-03-18")):
    print(
        a,
        ((1 + o.net.loc[a:z]).prod() - 1).round(3),
        ((1 + ew(elig).net.loc[a:z]).prod() - 1).round(3),
        ((1 + o.bench.loc[a:z]).prod() - 1).round(3),
    )
med = disc.where(elig).median(axis=1).loc[lib.START :]
print("median discount by year", med.groupby(med.index.year).mean().round(3).to_dict())
