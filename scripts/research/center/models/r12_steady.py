"""models-r12, link 4: does reward plus funding clear the bill quarter after quarter? No price.

Plan: round page, section 11. ``all``: every payer with a rate, held equally. ``best``: the fourth
of them with the highest reward plus funding in the first 30 days of the quarter, held from day 32.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
import r12_door as door
import r12_reward as r

BILL = {"2021": 8.5, "2022": 12.4, "2023": 18.5, "2024": 18.3}  # section 9, one round trip a year
MORE_TRIPS = 3 * 0.38
LOOK, WAIT, NEED = 30, 1, 5


def earned(f: pd.DataFrame) -> pd.Series:
    """Funding received by the short, % a year; empty where payments are missing."""
    there = pd.Series({n: r.payments(f[n].dropna())[1] >= 0.95 for n in f})
    return (f.mean() * 24 * r.YEAR * 100).where(there)


def quarters(form: str, only: dict | None = None) -> pd.DataFrame:
    reward, p, funding, listed = r.rates(), door.pairs(), door.funding(), door.listed()
    out = []
    for q in door.learning():
        n = listed.loc[q.start_time : q.end_time].sum()
        who = [
            x for x in n.index[n >= r.LEAST_DAYS] if r.classes.kind(p.asset[x], str(q)) == "pays"
        ]
        rate = pd.Series({x: r.known_rate(reward, p.asset[x], str(q)) for x in who})
        rate = rate[rate > 0]
        if only is not None:
            rate = rate[[p.asset[x] in only for x in rate.index]]
        f = funding.loc[door.quarter(funding.index) == q, rate.index]
        bill = BILL[str(q)[:4]]
        if form == "best":
            cut = q.start_time + LOOK * door.DAY
            first = (rate + earned(f[f.index <= cut])).dropna()
            rate = rate[first.nlargest(int(np.ceil(len(first) / 4))).index]
            f = f.loc[f.index > cut + WAIT * door.DAY, rate.index]
            bill += MORE_TRIPS
        both = (rate + earned(f)).dropna()
        names = " ".join(p.asset[x] for x in both.index)
        out.append((str(q), len(both), rate[both.index].mean(), both.mean(), bill, names))
    t = pd.DataFrame(out, columns=["quarter", "coins", "reward", "together", "bill", "names"])
    return t.assign(over=t.together - t.bill)


if __name__ == "__main__" and sys.argv[1] in ("all", "best"):
    t = quarters(sys.argv[1])
    print(t.round(1).to_string(index=False))
    k = int((t.over > 0).sum())
    word = "PASS" if k >= NEED else "MISS"
    print(f"{sys.argv[1]}: clears the bill in {k} of {len(t)}, {NEED} asked -> {word}")
    print(f"worst quarter {t.over.min():+.1f} points")
    # the account, points a year above bills: half the coin's surplus over the bill, plus the 4
    part = 1.0 if sys.argv[1] == "all" else 1 - (LOOK + WAIT + 1) / 91
    trips = 0.38 if sys.argv[1] == "all" else 4 * 0.38
    held = t.together - (t.bill - 8 - (0.38 if sys.argv[1] == "all" else 4 * 0.38))
    print("account above bills, points a year, whole quarter, after cost:")
    print(dict(zip(t.quarter, ((held * part - trips) / 2).round(1), strict=True)))
