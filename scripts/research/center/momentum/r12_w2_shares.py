"""momentum-r12 workshop, second and third mechanism: share indices by night and by day, and the
last half hour of every market (learning part only, bp, before costs).

a. night (home close to home opening) against day, by index and year;
b. where in the 24 hours does the rise lie? Two-hour path in home time;
c. what does the home day do after America's evening (the night before), by sign and size?
d. does the last half hour before the close go the way of the day? Shares, oil, silver, currencies.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_lab import (
    ABROAD,
    FRA,
    LARGE,
    LDN,
    NY,
    TYO,
    by_year,
    days,
    look,
    mean_t,
    price,
    utc,
    window,
)

SYD = "Australia/Sydney"
# index: zone, half an hour after nothing: home opening, home close of the shares
SESSION = {
    "AUXAUD": (SYD, "10:10", "16:00"),
    "JPXJPY": (TYO, "09:00", "15:00"),
    "ETXEUR": (FRA, "09:00", "17:30"),
    "NSXUSD": (NY, "09:30", "16:00"),
}


def add(clock: str, minutes: int) -> str:
    return str(pd.Timedelta(clock + ":00") + pd.Timedelta(minutes=minutes))[7:12]


def words(table: pd.DataFrame) -> str:
    late = table.loc["2011 on"]
    return f"{late.bp} (t {late.t}, {int(late.days)} days) from 2011"


def night_and_day() -> None:
    night, day, early = {}, {}, {}
    for n, (zone, o, c) in SESSION.items():
        late = add(o, 5)
        night[n] = window([n], (c, zone, -1), (late, zone))[n]
        day[n] = window([n], (late, zone), (c, zone))[n]
        early[n] = window([n], (late, zone), (add(o, 65), zone))[n]
    for label, w in (("night", night), ("day", day), ("first hour", early)):
        w = pd.DataFrame(w)
        w = w[w.index.year >= 2011]
        print(f"\n== {label}")
        print(w.apply(lambda s: "{:.2f} ({:.1f}; {})".format(*mean_t(s))).to_string())
        table = by_year(w[ABROAD])
        print("three abroad\n" + table.T.to_string())
        look("shares", label, "AUX JPX ETX", words(table))


def path() -> None:
    steps = [f"{h:02d}:00" for h in range(0, 24)]
    out = {}
    d = days([2011, 2013, 2014, 2016, 2018, 2021])
    for n in SESSION:
        p = np.column_stack([price(n, utc(d, s, NY)) for s in steps])
        move = pd.DataFrame(1e4 * np.diff(p, axis=1), columns=steps[1:])
        out[n] = move.apply(lambda s: "{:.2f} ({:.1f})".format(*mean_t(s)[:2]))
    print("\n== hours ending at, New York clock")
    print(pd.DataFrame(out).to_string())
    look("shares", "hour path", "four indices", "printed on the page", 161)


def after_america() -> None:
    print("\n== the home day after the night before: day return times the sign of the night")
    rows = {}
    for n in ABROAD:
        zone, o, c = SESSION[n]
        before = window([n], (c, zone, -1), (add(o, -15), zone))[n]
        parts = {
            "opening half hour": ((add(o, 5), zone), (add(o, 35), zone)),
            "rest of day": ((add(o, 35), zone), (c, zone)),
            "whole day": ((add(o, 5), zone), (c, zone)),
        }
        for label, (a, b) in parts.items():
            y = window([n], a, b)[n]
            big = before.abs() > before.abs().median()
            for kind, mask in (("all", before.notna()), ("large nights", big)):
                for sign, s in (("up", before > 0), ("down", before < 0)):
                    rows[(label, kind, sign, n)] = "{:.1f} ({:.1f})".format(
                        *mean_t(y[mask & s])[:2]
                    )
    print(pd.Series(rows).unstack().to_string())
    look("shares", "home day after the night", "three indices", "printed on the page", 60)


CLOSES = {
    **{n: (z, c) for n, (z, _, c) in SESSION.items()},
    "BCOUSD": (NY, "14:30"),
    **{n: (LDN, "16:00") for n in LARGE},
}


def last_half_hour() -> None:
    print("\n== last half hour in the direction of the day so far")
    rows = {}
    for n, (zone, c) in CLOSES.items():
        so_far = window([n], (c, zone, -1), (add(c, -35), zone))[n]
        last = window([n], (add(c, -30), zone), (c, zone))[n]
        after = window([n], (c, zone), (add(c, 30), zone))[n]
        late = so_far.index.year >= 2011
        big = so_far.abs() > so_far[late].abs().quantile(0.8)
        rows[n] = {
            "all": mean_t((np.sign(so_far) * last)[late])[:2],
            "largest fifth": mean_t((np.sign(so_far) * last)[late & big])[:2],
            "before 2011": mean_t((np.sign(so_far) * last)[~late])[:2],
            "half hour after, largest fifth": mean_t((np.sign(so_far) * after)[late & big])[:2],
        }
    table = pd.DataFrame(rows).T.map(lambda v: f"{v[0]:.2f} ({v[1]:.1f})")
    print(table.to_string())
    look("close", "last half hour with the day", "all learning markets", "printed on the page", 64)


if __name__ == "__main__":
    for part in (night_and_day, path, after_america, last_half_hour):
        part()
