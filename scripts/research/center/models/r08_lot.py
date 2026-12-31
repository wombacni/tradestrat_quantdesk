# ruff: noqa: E501
"""models-r08: how much a neutral book of funds swings when its picks are dealt by lot, and what it pays. No signal, no mean.

Set of each month end from r08_ways.at. Every fund carries a lot that fades with a half-life of `life` weeks (as a slow signal
does); 0.7 of the score's variance is the lot of its group's most traded fund, so the book leans on themes as a real one would.
The slopes on the four broad funds are taken out of the score. Decided every fourth week, filled a day later is not modelled (no
bearing on the swing). `n` stakes long and `n` short, half the money each side, at most two relatives a side; a stake stays while
its rank is inside the first 2n. Prints standard deviations, traded money, spread and loan fee only.

    QUANTDESK_STORE=... python scripts/research/center/models/r08_lot.py [draws]
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from r08_set import load, weekly
from r08_ways import at, corr, ways
from scipy.cluster.hierarchy import fcluster, linkage
from scipy.spatial.distance import squareform

SPANS = {"2008-2014": ("2008", "2014"), "2015-2021": ("2015", "2021")}


def fee(usd: np.ndarray, age: np.ndarray) -> np.ndarray:
    """Loan fee a year, by dollars traded a day; 1.5 points more in the first three years. Sources on the page."""
    f = np.select([usd >= 1e8, usd >= 2e7], [0.010, 0.020], 0.035)
    return f + 0.015 * (age <= 756)


def spread(usd: np.ndarray, year: int) -> np.ndarray:
    """Cost a side, share of the money traded: 5 bp from 20 million dollars a day, 8 below; twice that in 2008 and 2009."""
    return np.where(usd >= 2e7, 5e-4, 8e-4) * (2 if year in (2008, 2009) else 1)


def sets(x, w, floor, own_least):
    ends = x.groupby(x.date.dt.to_period("M")).date.max()
    out = []
    for m, d in ends.items():
        if not (pd.Period("2007-12", "M") <= m <= pd.Period("2021-11", "M")):
            continue
        fri = w.index[w.index <= d][-1]           # last week's end not after the month's end
        e, kept, o, own, r, s, usd = at(fri, x, w, floor)
        big = list(own.index[own >= own_least])
        c = corr(o[big])
        g = fcluster(linkage(squareform(np.clip(1 - c.to_numpy(), 0, 2), checks=False), "average"), 0.5, "distance")
        age = e.set_index("ticker").age[big].to_numpy()
        out.append(dict(day=fri, funds=big, group=g, slope=s.loc[big].to_numpy(), usd=usd[big].to_numpy(), age=age, ways=ways(c.to_numpy()), own=own[big].to_numpy()))
    return out


def pick(score, group, n, cap, held=frozenset()):
    """Those held that still rank inside the first 2n, then the first of the order; at most `cap` of one group."""
    order = np.argsort(-score, kind="stable")
    seen, out = {}, []
    for i in [i for i in order[:2 * n] if i in held] + list(order):
        if len(out) == n:
            break
        if score[i] > -np.inf and i not in out and seen.get(group[i], 0) < cap:
            seen[group[i]] = seen.get(group[i], 0) + 1
            out.append(i)
    return out


def deal(st, ret, n, life, rng, cap=2, themes=0.7, short_from=0.0):
    """One dealt book by week: long and short half, traded money, spread, fee."""
    dates, cols = ret.index, {t: i for i, t in enumerate(ret.columns)}
    r, m = ret.to_numpy(), ret.shape[1]
    lot, fade = rng.standard_normal(m), 0.5 ** (4 / life)
    side = {1: np.zeros(m), -1: np.zeros(m)}
    out, k, fees = [], 0, np.zeros(m)
    start = dates.get_loc(st[0]["day"])
    for i in range(start, len(dates) - 1):
        while k + 1 < len(st) and st[k + 1]["day"] <= dates[i]:
            k += 1
        t = sp = 0.0
        if (i - start) % 4 == 0:
            lot = fade * lot + np.sqrt(1 - fade ** 2) * rng.standard_normal(m)
            b = st[k]
            ix = np.array([cols[f] for f in b["funds"]])
            lead = {g: ix[b["group"] == g][np.argmax(b["usd"][b["group"] == g])] for g in set(b["group"])}
            z = np.sqrt(1 - themes) * lot[ix] + np.sqrt(themes) * lot[[lead[g] for g in b["group"]]]
            a = np.column_stack([np.ones(len(ix)), b["slope"]])
            z = z - a @ np.linalg.lstsq(a, z, rcond=None)[0]
            fees[ix] = fee(b["usd"], b["age"])
            price = np.full(m, 8e-4 * (2 if dates[i].year in (2008, 2009) else 1))
            price[ix] = spread(b["usd"], dates[i].year)
            for s in (1, -1):
                held = {j for j, c in enumerate(ix) if side[s][c] > 0}
                new = np.zeros(m)
                may = s * z if s > 0 else np.where(b["usd"] >= short_from, -z, -np.inf)
                new[ix[pick(may, b["group"], n, cap, held)]] = 0.5 / n
                d = np.abs(new - side[s])
                t, sp, side[s] = t + d.sum(), sp + (d * price).sum(), new
        out.append((dates[i + 1], np.nansum(side[1] * r[i + 1]), np.nansum(side[-1] * r[i + 1]), t, sp, (side[-1] * fees).sum() / 52))
    return pd.DataFrame(out, columns=["date", "long", "short", "traded", "spread", "fee"]).set_index("date")


def by_year(day, v):
    return pd.Series(v, day).groupby(day.year).median()


if __name__ == "__main__":
    draws = int(sys.argv[1]) if len(sys.argv) > 1 else 40
    li, x = load()
    x["ok"] = x.ticker.map(li.set_index("ticker").kind).eq("in").to_numpy()
    p = weekly(x[x.ok])
    w = np.log(p).diff()
    ret = p.ffill(limit=1).pct_change(fill_method=None)
    for floor in (5e6, 2e7):
        for own_least in (0.05, 0.10, 0.15):
            st = sets(x, w, floor, own_least)
            day = pd.DatetimeIndex([s["day"] for s in st])
            print(f"== floor {floor / 1e6:.0f} m a day, own swing from {100 * own_least:.0f}% | funds", by_year(day, [len(s["funds"]) for s in st]).astype(int).to_dict())
            print("   ways", by_year(day, [s["ways"] for s in st]).round(0).astype(int).to_dict(), "| fee of the set, middle year %", round(100 * float(np.mean([fee(s["usd"], s["age"]).mean() for s in st])), 2))
            least = min(len(s["funds"]) for s in st)
            for n, life in ((10, 13), (15, 13), (15, 4), (15, 52)):
                if least < 4 * n and n > 10:
                    continue
                v = {a: [] for a in SPANS}
                alone, pay = [], []
                for j in range(draws):
                    b = deal(st, ret, n, life, np.random.default_rng(1000 + j))
                    for a, (u, o) in SPANS.items():
                        v[a].append((b.long - b.short).loc[u:o].std() * np.sqrt(52))
                    y = b.loc["2008":"2021"]
                    spy = ret.SPY.reindex(y.index)
                    alone.append((2 * y.long - spy).std() * np.sqrt(52))
                    pay.append((y.traded.mean() * 52, y.spread.mean() * 52, y.fee.mean() * 52))
                q = np.mean(pay, 0)
                print(f"   {n:2d} a side, half-life {life:2d} weeks: swing %", {a: f"{100 * np.mean(z):.2f} ({100 * np.min(z):.2f}-{100 * np.max(z):.2f})" for a, z in v.items()},
                      f"| traded {q[0]:.1f}, spread {100 * q[1]:.2f}, fee {100 * q[2]:.2f}, both {100 * (q[1] + q[2]):.2f} | pays, in swings {(q[1] + q[2]) / np.mean([np.mean(z) for z in v.values()]):.2f} | long half alone against SPY {100 * np.mean(alone):.1f}")
