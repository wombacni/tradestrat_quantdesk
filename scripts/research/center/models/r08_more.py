# ruff: noqa: E501
"""models-r08: endings, young funds, changes of symbol, sides by floor, chances. Counts only; the last days of ended funds are
looked at one by one for faults, never averaged into a rule.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_more.py ends|young|chances
"""
from __future__ import annotations

import sys
from math import erf, sqrt

import numpy as np
import pandas as pd
from r08_base import RAW
from r08_lot import sets
from r08_set import load, weekly


def phi(z):
    return 0.5 * (1 + erf(z / sqrt(2)))


def ends(li, x):
    k = li[li.ended & (li.kind == "in")]
    print("kept names that ended", len(k), "| ended, by year", k.groupby(k["last"].dt.year).size().to_dict())
    y = x[x.ticker.isin(k.ticker)].copy()
    y["left"] = y.groupby("ticker").cumcount(ascending=False)
    fin = y[y.left == 0].set_index("ticker")
    print("last day: moves beyond 5%", int((fin.ret.abs() > .05).sum()), "beyond 20%", int((fin.ret.abs() > .2).sum()), "| no trade on the last day", int((fin.volume <= 0).sum()),
          "| quarters of the last day's size of move %", (100 * fin.ret.abs()).quantile([.25, .5, .75, .95]).round(2).to_list())
    w5 = y[y.left < 5].groupby("ticker").ret.apply(lambda r: r.abs().max())
    print("largest move in the last five days beyond 10%:", int((w5 > .1).sum()), "of", len(w5))
    was = y[(y.med >= 5e6)].groupby("ticker").date.max()
    gap = (k.set_index("ticker")["last"] - was).dropna()
    print("ever above the floor and ended:", len(gap), "| days between the last day above it and the end, quarters", gap.dt.days.quantile([0, .25, .5, .75, 1]).astype(int).to_list(), "| ended within 60 days of it", int((gap.dt.days <= 60).sum()))
    a = pd.read_parquet(RAW / "actions.parquet", columns=["date", "action", "ticker", "value"])
    a = a[(pd.to_datetime(a.date) <= "2021-12-31")]
    d = a[(a.action == "delisted") & a.ticker.isin(k.ticker)]
    j = d.merge(k[["ticker", "last"]], on="ticker")
    g = (pd.to_datetime(j.date) - j["last"]).dt.days
    print("a delisting on record:", d.ticker.nunique(), "| days after the last price, quarters", g.quantile([0, .25, .5, .75, 1]).astype(int).to_list())
    c = a[a.action.isin(["tickerchangefrom", "tickerchangeto"])]
    ever = set(x.ticker[(x.med >= 5e6) & x.ok])
    print("funds ever in the set with a change of symbol on record to 2021:", len(ever & set(c.ticker)), "of", len(ever))


def young(li, x):
    w = np.log(weekly(x[x.ok])).diff()
    st = sets(x, w, 5e6, 0.10)
    rows = []
    for s in st:
        a, u = s["age"], s["usd"]
        rows.append(dict(day=s["day"], buy=len(a), short=int((u >= 2e7).sum()), y3=int((a <= 756).sum()), y5=int((a <= 1260).sum()), y5_short=int(((a <= 1260) & (u >= 2e7)).sum()), groups=len(set(s["group"])),
                         short_groups=len(set(s["group"][u >= 2e7]))))
    t = pd.DataFrame(rows).set_index("day")
    print(t.groupby(t.index.year).median().astype(int).to_string())
    seen = {}
    for s in st:
        for f, a in zip(s["funds"], s["age"], strict=False):
            if a <= 1260:
                seen.setdefault(f, s["day"])
    print("different funds that are in the set before their fifth year:", len(seen), "| by first year in it", pd.Series([d.year for d in seen.values()]).value_counts().sort_index().to_dict())


def chances():
    print("chance in 100 (one-sided 5%) by true ratio after costs and years; and chance that the measured ratio is 0.75 or more")
    for true in (0, .375, .5, .75, 1.0):
        print(f"  {true:5.3f}", {n: (round(100 * (1 - phi(1.645 - true * sqrt(t)))), round(100 * (1 - phi((.75 - true) * sqrt(t))))) for n, t in (("2008-2014", 7), ("2015-2021", 7), ("2008-2021", 14), ("2022-2026", 5))})


if __name__ == "__main__":
    if sys.argv[1] == "chances":
        chances()
    else:
        li, x = load()
        x["ok"] = x.ticker.map(li.set_index("ticker").kind).eq("in").to_numpy()
        {"ends": ends, "young": young}[sys.argv[1]](li, x)
