# ruff: noqa: E501
"""models-r08: the form of the card, dealt by lot: buys from 5 million dollars a day, shorts from 20, own swing from 10% a year,
ten a side, at most two relatives. What it pays by span with the interest a small account misses, and the largest loss to expect.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_form.py [draws]
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from r08_base import S
from r08_lot import deal, sets
from r08_set import load, weekly

SPANS = {"2008-2014": ("2008", "2014"), "2015-2021": ("2015", "2021")}


def bills() -> pd.Series:
    d = pd.read_csv(S / "ext/fx_rates/raw/fred/DTB3.csv")
    day, val = d.columns[:2]
    s = pd.Series(pd.to_numeric(d[val], errors="coerce").to_numpy(), pd.to_datetime(d[day])).dropna() / 100
    return s[:"2026-11-30"]


def loss(ratio, swing, years, draws=4000, seed=5):
    r = np.random.default_rng(seed).normal(ratio * swing / 52, swing / np.sqrt(52), (draws, 52 * years))
    c = np.cumsum(r, 1)
    d = (np.maximum(np.maximum.accumulate(c, 1), 0) - c).max(1)
    return np.quantile(d, [.5, .95])


if __name__ == "__main__":
    draws = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    b = bills()
    rf = {"2008-2014": b["2008":"2014"].mean(), "2015-2021": b["2015":"2021"].mean(), "2022-2026": b["2022":"2026"].mean()}
    print("T-bill %", {k: round(float(100 * v), 2) for k, v in rf.items()}, "| missed on the short half", {k: round(float(50 * v), 2) for k, v in rf.items()})
    li, x = load()
    x["ok"] = x.ticker.map(li.set_index("ticker").kind).eq("in").to_numpy()
    p = weekly(x[x.ok])
    w = np.log(p).diff()
    ret = p.ffill(limit=1).pct_change(fill_method=None)
    st = sets(x, w, 5e6, 0.10)
    even = pd.Series(np.nan, ret.index)           # the average of all that may be bought, renewed each month
    for a, z in zip(st, st[1:] + [None], strict=False):
        span = ret.index[(ret.index > a["day"]) & ((ret.index <= z["day"]) if z else True)]
        even[span] = ret.loc[span, a["funds"]].mean(axis=1)
    for name, sf in (("shorts from 5 m", 5e6), ("shorts from 20 m", 2e7)):
        for life in (4, 13, 52):
            v, lo, pay, lpay = {a: [] for a in SPANS}, {a: [] for a in SPANS}, {a: [] for a in SPANS}, []
            for j in range(draws):
                d = deal(st, ret, 10, life, np.random.default_rng(1000 + j), short_from=sf)
                for a, (u, o) in SPANS.items():
                    y = d.loc[u:o]
                    v[a].append((y.long - y.short).std() * np.sqrt(52))
                    lo[a].append((2 * y.long - even.reindex(y.index)).std() * np.sqrt(52))
                    pay[a].append((52 * y.traded.mean(), 52 * y.spread.mean(), 52 * y.fee.mean()))
            out = []
            for a in SPANS:
                q = np.mean(pay[a], 0)
                s, m = np.mean(v[a]), rf[a] / 2
                all_in = q[1] + q[2] + m
                out.append(f"{a}: swing {100 * s:.2f}, traded {q[0]:.1f}, spread {100 * q[1]:.2f}, fee {100 * q[2]:.2f}, interest {100 * m:.2f}, all {100 * all_in:.2f} (twice spread and fee {100 * (2 * q[1] + 2 * q[2] + m):.2f}); before costs {100 * (.75 * s + all_in):.1f} a year = ratio {.75 + all_in / s:.2f} for 0.75 after; long half on all the money against the set's average: swing {100 * np.mean(lo[a]):.1f}, spread {100 * q[1]:.2f}")
            print(f"-- {name}, half-life {life} weeks\n   " + "\n   ".join(out))
    for s in (0.048,):
        for r in (0.75, 0.375, 0):
            for yrs in (7, 14):
                m, h = loss(r, s, yrs)
                print(f"largest loss at ratio {r}, swing {100 * s:.1f}%, {yrs} years: middle {100 * m:.0f}%, one in twenty {100 * h:.0f}%")
