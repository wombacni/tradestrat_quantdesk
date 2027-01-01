"""momentum-r12 workshop, first mechanism: the dollar's day, link by link (learning part only).

Foreign currency against the dollar, bp, before costs. Links:
a. does the dollar rise towards the reference rates and fall after them, by currency and year?
b. is the turn at the reference rate itself? Half-hour path in the clocks of Tokyo and London, and
   the same when America and Europe are an hour nearer to each other (the turn must go with London);
c. is the turn larger when the move towards the rate was larger?
d. do high-rate currencies fall by night and rise by day (interest booked at 17:00 New York)?
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import STORE
from r12_lab import (
    FRA,
    LARGE,
    LDN,
    NY,
    TYO,
    against_dollar,
    by_year,
    days,
    look,
    mean_t,
    price,
    utc,
    window,
)

LEGS = {
    "until Tokyo": (("19:00", NY, -1), ("09:55", TYO)),
    "Tokyo to Europe": (("09:55", TYO), ("08:00", FRA)),
    "morning to 14:15": (("08:00", FRA), ("14:15", FRA)),
    "14:15 to London": (("14:15", FRA), ("16:00", LDN)),
    "after London": (("16:00", LDN), ("16:45", NY)),
}
BASKET = LARGE
RATES = dict(
    EURUSD="XM",
    USDCHF="CH",
    AUDUSD="AU",
    USDCAD="CA",
    USDTRY="TR",
    USDJPY="JP",
)


def words(table: pd.DataFrame) -> str:
    late, whole = table.loc["2011 on"], table.loc["all"]
    return f"{late.bp} (t {late.t}) from 2011, {whole.bp} (t {whole.t}) all"


def legs() -> None:
    names = [*LARGE, "USDTRY", "USDJPY"]
    for label, (a, b) in LEGS.items():
        w = against_dollar(window(names, a, b))
        print(f"\n== {label}, by currency, 2011 on | before")
        late = w[w.index.year >= 2011]
        row = {n: "{:.2f} ({:.1f})".format(*mean_t(late[n])[:2]) for n in names}
        old = {n: "{:.2f} ({:.1f})".format(*mean_t(w[n][w.index.year < 2011])[:2]) for n in names}
        print(pd.DataFrame([row, old], index=["2011 on", "before"]).to_string())
        table = by_year(w[BASKET])
        print(table.T.to_string())
        look(
            "dollar's day",
            label,
            "four large currencies against the dollar",
            words(table),
        )


def path(zone: str, first: int, last: int, pick: np.ndarray | None = None) -> pd.Series:
    d = days()
    d = d[d.year >= 2011] if pick is None else d[pick]
    steps = [f"{h:02d}:{m:02d}" for h in range(first, last) for m in (0, 30)]
    px = {}
    for n in BASKET:
        p = np.column_stack([price(n, utc(d, s, zone)) for s in steps])
        px[n] = -p if n.startswith("USD") else p
    move = 1e4 * np.nanmean([np.diff(p, axis=1) for p in px.values()], axis=0)
    out = pd.DataFrame(move, columns=steps[1:], index=d)
    return out.apply(lambda s: "{:.2f} ({:.1f})".format(*mean_t(s)[:2]))


def turns() -> None:
    print("\n== half hours ending at, London clock, 2011 on")
    print(path(LDN, 0, 22).to_string())
    print("\n== Tokyo clock, 2011 on")
    print(path(TYO, 8, 16).to_string())
    look(
        "dollar's day",
        "half-hour path in two clocks",
        "four large currencies",
        "printed on the page",
        60,
    )


def after_move() -> None:
    print("\n== turn after the move towards the rate: by third of the size and sign of the move")
    for label, before, after in (
        ("Tokyo", (("08:00", TYO), ("09:55", TYO)), (("10:00", TYO), ("13:00", TYO))),
        ("Frankfurt", (("10:00", FRA), ("14:15", FRA)), (("14:20", FRA), ("16:30", FRA))),
        ("London", (("14:00", LDN), ("16:00", LDN)), (("16:05", LDN), ("18:00", LDN))),
    ):
        x = against_dollar(window(BASKET, *before))
        y = against_dollar(window(BASKET, *after))
        late = x.index.year >= 2011
        rows = {}
        for k, mask in {"2011 on": late, "before": ~late}.items():
            xx, yy = x[mask], y[mask]
            rank = xx.rank(pct=True)
            back = -np.sign(xx) * yy
            big = (rank - 0.5).abs() > 0.4
            rows[k] = {
                "against any move": mean_t(back.mean(axis=1))[:2],
                "against the largest fifth": mean_t(back.where(big).mean(axis=1))[:2],
                "after a rise of the dollar": mean_t(yy.where(xx < 0).mean(axis=1))[:2],
                "after a fall": mean_t(-yy.where(xx > 0).mean(axis=1))[:2],
            }
        table = pd.DataFrame(rows).map(lambda v: f"{v[0]:.2f} ({v[1]:.1f})")
        print(label + "\n" + table.to_string())
        look(
            "dollar's day",
            f"turn after the move, {label}",
            "four large currencies",
            str(rows["2011 on"]),
            4,
        )


def interest() -> None:
    print("\n== high-rate currencies by night (19:00 to 7:00 New York) and by day (7:00 to 16:45)")
    r = pd.read_parquet(STORE / "bis_policy_rates/clean/policy_monthly.parquet")
    r = r[r.area.isin([*RATES.values(), "US"])].pivot_table(
        index="date", columns="area", values="rate"
    )
    d = days()
    at = r.shift(1).reindex(r.index.union(d)).ffill().reindex(d)  # last month's rate only
    names = list(RATES)
    lead = pd.DataFrame({n: at[RATES[n]] - at["US"] for n in names}, index=d)
    night = against_dollar(window(names, ("19:00", NY, -1), ("07:00", NY)))
    day = against_dollar(window(names, ("07:00", NY), ("16:45", NY)))
    print("interest lead a day in bp, 2011 on:")
    print((lead[lead.index.year >= 2011].mean() * 100 / 250).round(2).to_string())
    for label, w in (("night", night), ("day", day)):
        big = w.drop(columns="USDJPY")
        weight = lead[big.columns].sub(lead[big.columns].mean(axis=1), axis=0)
        weight = weight.where(big.notna())
        weight = weight.div(weight.abs().sum(axis=1), axis=0) * 2
        book = (weight * big).sum(axis=1, min_count=3)
        g10 = [n for n in big.columns if n in BASKET]
        w10 = lead[g10].sub(lead[g10].mean(axis=1), axis=0)
        w10 = w10.div(w10.abs().sum(axis=1), axis=0) * 2
        for what, b in (("all", book), ("large four", (w10 * big[g10]).sum(axis=1, min_count=3))):
            table = by_year(b.to_frame())
            print(f"\nhigh against low, {label}, {what}\n{table.T.to_string()}")
            look(
                "dollar's day",
                f"high against low rates by {label}, {what}",
                "currencies",
                words(table),
            )
        each = big[big.index.year >= 2011].apply(lambda s: "{:.2f} ({:.1f})".format(*mean_t(s)[:2]))
        print(each.to_string())


if __name__ == "__main__":
    for part in (legs, turns, after_move, interest):
        part()
