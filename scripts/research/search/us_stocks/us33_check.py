# ruff: noqa: E501
"""US33 b (cash profit without the third that grows its assets most): does the exclusion add anything to plain cash
profit, does it to a random exclusion, by year; and what published portfolios say about both legs."""

import sys
import warnings

import numpy as np
import pandas as pd
from us23_compare_lib import scores
from us23_scrutiny import month, ols
from v2_batch import Large, log
from v2_core import NOT, OUT, Panel, line, pick, run

warnings.filterwarnings("ignore")
sys.path[:0] = ["scripts/nl/data"]
import loaders_factors as lf  # noqa: E402


def book(p, mode, seed=0):
    rng = np.random.default_rng(seed)
    key = rng.random(len(p.names))
    out, held = {}, set()
    sec = []
    for t in p.signals:
        x = scores(p, t)
        x = x[~x["sector"].isin(NOT) & x["cash"].notna()].copy()
        ag = x["total_assets"] / x["total_assets_ago"] - 1
        if mode == "random":
            key = 0.92 * key + 0.08 * rng.random(len(key))
            ag = pd.Series(key[x.index], index=x.index)
        n = ag.groupby(x["sector"]).transform("count")
        low = 1 - ((ag.groupby(x["sector"]).rank() - 0.5) / n).where(n >= 8)
        h = pick(x["q"].where(low >= 1 / 3).dropna(), held)
        held = set(h)
        out[t] = {j: 1 / len(h) for j in h}
        sec.append(
            x.loc[h, "sector"].value_counts(normalize=True)
            - x["sector"].value_counts(normalize=True)
        )
    return out, pd.concat(sec, axis=1).fillna(0).mean(axis=1)


for tag in "LSR":
    p = Large() if tag == "L" else Panel(tag)
    b = pd.read_parquet(OUT / f"base_{tag}.parquet")
    bk, sec = book(p, "low")
    r = run(p, bk)
    m = month(b.assign(x=r).dropna())
    d = m["x"] - m["prof"]
    e = m.sub(m["rf"], axis=0)
    a = ols(e["x"], e[["prof"]])
    rnd = [line(run(p, book(p, "random", s)[0]))["ret"] for s in range(20 if tag == "L" else 40)]
    y = (1 + m[["x", "prof", "ewnf", "spy"]]).groupby(m.index.year).prod() - 1
    fig = (
        f"{line(r)['ret']:.1%} against cash profit alone {line(b['prof'].reindex(r.index))['ret']:.1%}: {d.mean() * 12:+.1%} (t {d.mean() / d.std() * len(d) ** 0.5:.1f}), alpha {a[0]:+.1%} "
        f"[{a[3]:+.1%}, {a[4]:+.1%}] (t {a[1]:.1f}); random third left out: {np.percentile(rnd, 5):.1%} to {np.percentile(rnd, 95):.1%}, {np.mean(np.array(rnd) >= line(r)['ret']):.0%} as good"
    )
    print(tag, fig)
    print("   sector weights less the universe's", (sec * 100).round(1).to_dict())
    print((y * 100).round(1).T.to_string())
    log(
        "US33",
        "b check: against cash profit alone and a random exclusion",
        f"{tag} to 2021-12-31",
        "2nd agent engine: " + fig,
    )

f = lf.french_us_factors("monthly", "ff5").loc[:"2021-12-31"]
f.index = f.index + pd.offsets.MonthEnd(0)
w = {}
for s in ("CBOperProf", "AssetGrowth"):
    q = lf.load_osap_ports(s, variant="quintilesvw").loc[:"2021-12-31"].dropna(how="all")
    q.index = pd.DatetimeIndex(q.index) + pd.offsets.MonthEnd(0)
    w[s] = q[[c for c in q.columns if str(c).upper() != "LS"]]
mkt = f["mkt_rf"] + f["rf"]
c, g = w["CBOperProf"], w["AssetGrowth"]
sets = {
    "cash profit, top fifth": c[max(c.columns)],
    "asset growth, lowest fifth": g[max(g.columns)],
    "asset growth, highest fifth": g[min(g.columns)],
    "half each": (c[max(c.columns)] + g[max(g.columns)]) / 2,
}
for k, v in sets.items():
    d = (v - mkt).dropna()
    txt = "; ".join(
        f"{a}-{b}: {d.loc[a:b].mean() * 12:+.1%} (t {d.loc[a:b].mean() / d.loc[a:b].std() * len(d.loc[a:b]) ** 0.5:.1f})"
        for a, b in (("1965", "1989"), ("1990", "2004"), ("2005", "2021"))
    )
    print(k, "less market", txt)
    log("US33", f"published fifths by value: {k} less market", "to 2021-12-31", txt)
