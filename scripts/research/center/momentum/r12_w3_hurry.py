"""momentum-r12 workshop, fourth and fifth mechanism: month-end, hurried orders, thin hours.

a. after a large move: does the price go on or turn back, by length of the move and hour of the day?
   A general map: move over h, five minutes' wait, then the next h (bid bars, hence the wait);
b. the gap over the weekend and what follows by Monday evening and by Friday;
c. month-end: the currency of the market that led over the month, before and after the last London
   rate; the turn back until the next noon.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import HALVES
from r12_lab import ABROAD, LARGE, LDN, NY, by_year, days, look, marks, mean_t, price, utc

GROUPS = {
    "currencies": LARGE,
    "shares abroad": ABROAD,
    "oil": ["BCOUSD"],
}
HORIZONS = {"15m": 3, "30m": 6, "1h": 12, "2h": 24, "4h": 48, "8h": 96, "24h": 288}


def after_moves(name: str, steps: int) -> pd.DataFrame:
    """Non-overlapping moves of ``steps`` marks, their size against the usual, and what follows."""
    c = marks(name).c
    ny = c.index.tz_localize("UTC").tz_convert(NY)
    past = c.diff(steps)
    nxt = c.shift(-steps - 1) - c.shift(-1)
    # both stretches must be unbroken: no weekend, no closed year between two learning years
    at = c.index.to_series()
    whole = (at.shift(-steps - 1) - at == pd.Timedelta(minutes=5 * (steps + 1))) & (
        at - at.shift(steps) == pd.Timedelta(minutes=5 * steps)
    )
    usual = past.abs().rolling(288 * 20, min_periods=288 * 5).mean().shift(1)
    t = pd.DataFrame({"x": 1e4 * past, "y": 1e4 * nxt, "size": past.abs() / usual, "hour": ny.hour})
    minute = np.asarray(c.index.hour * 60 + c.index.minute)
    hour = np.asarray(ny.hour)
    pick = whole.to_numpy() & (minute % (5 * steps) == 0) & ~np.isin(hour, (16, 17, 18))
    t = t[pick].dropna()
    t["with"] = np.sign(t.x) * t.y
    t["day"] = t.index.normalize()
    return t


def map_of_moves() -> None:
    for group, names in GROUPS.items():
        rows = {}
        for label, steps in HORIZONS.items():
            t = pd.concat([after_moves(n, steps) for n in names])
            late = t.index.year >= 2011
            for size, mask in {
                "all": t["size"] > 0,
                "over 2": t["size"] > 2,
                "over 4": t["size"] > 4,
            }.items():
                s = t["with"][late & mask]
                rows[(label, size)] = (*mean_t(s.groupby(t.day[late & mask]).mean())[:2], len(s))
        table = pd.Series({k: "{:.2f} ({:.1f}; {})".format(*v) for k, v in rows.items()}).unstack()
        print(f"\n== {group}: next move in the direction of the last, bp (t; cases), 2011 on")
        print(table.loc[list(HORIZONS), ["all", "over 2", "over 4"]].to_string())
        look("hurry", f"map of moves, {group}", ", ".join(names), "printed on the page", 21)


def by_hour() -> None:
    print("\n== moves of an hour over twice the usual, next hour, by New York hour, 2011 on")
    out = {}
    for group, names in GROUPS.items():
        t = pd.concat([after_moves(n, 12) for n in names])
        t = t[(t.index.year >= 2011) & (t["size"] > 2)]
        out[group] = t.groupby("hour").apply(
            lambda g: "{:.1f} ({:.1f}; {})".format(*mean_t(g["with"].groupby(g.day).mean()))
        )
    print(pd.DataFrame(out).to_string())
    look("hurry", "hour after a large hour, by hour", "three groups", "printed on the page", 63)


def weekend() -> None:
    print("\n== the gap over the weekend, turned against, from Sunday 19:00 New York")
    d = days()
    d = d[d.day_of_week == 0]
    rows = {}
    for group, names in GROUPS.items():
        for n in names:
            friday, sunday = price(n, utc(d, "16:30", NY, -3)), price(n, utc(d, "19:00", NY, -1))
            gap = 1e4 * (sunday - friday)
            for label, when in {
                "Monday 16:00 London": utc(d, "16:00", LDN),
                "Friday 16:00 London": utc(d, "16:00", LDN, 4),
            }.items():
                back = pd.Series(-np.sign(gap) * 1e4 * (price(n, when) - sunday), index=d)
                big = np.abs(gap) > np.nanquantile(np.abs(gap), 0.75)
                for size, mask in (("all", np.isfinite(gap)), ("largest quarter", big)):
                    rows.setdefault((group, label, size), []).append(back.where(mask))
    for k, v in rows.items():
        print(k, by_year(pd.concat(v, axis=1)).loc[["2011 on", "all"]].to_numpy().tolist())
    look("hurry", "weekend gap turned against", "three groups", "printed on the page", 12)


MARKET = {"EURUSD": "ETXEUR", "AUDUSD": "AUXAUD", "USDJPY": "JPXJPY"}


def month_end() -> None:
    print("\n== month-end: sell the currency of the market that led (Nasdaq as America)")
    rows = []
    for year in [y for y in HALVES["years_learning"] if y >= 2011]:
        for month in range(1, 13):
            b = pd.bdate_range(f"{year}-{month:02d}-01", periods=1).union(
                pd.bdate_range(
                    end=pd.Timestamp(year, month, 1) + pd.offsets.BMonthEnd(0), periods=1
                )
            )
            first, last = b[:1], b[-1:]
            for n, m in MARKET.items():
                sign = -1 if n.startswith("USD") else 1

                def at(name: str, day: pd.DatetimeIndex, clock: str, plus: int = 0) -> float:
                    return float(price(name, utc(day, clock, LDN, plus))[0])

                lead = (at(m, last, "14:00") - at(m, first, "15:00")) - (
                    at("NSXUSD", last, "14:30") - at("NSXUSD", first, "15:00")
                )
                before = sign * (at(n, last, "16:00") - at(n, last, "15:00"))
                plus = 3 if last[0].day_of_week == 4 else 1
                after = sign * (at(n, last, "12:00", plus) - at(n, last, "16:05"))
                rows.append((last[0], n, 1e4 * lead, 1e4 * before, 1e4 * after))
    t = pd.DataFrame(rows, columns=["day", "name", "lead", "before", "after"]).dropna()
    daily = pd.DataFrame(
        {
            "before, against the lead": -np.sign(t.lead) * t.before,
            "after, against the hour before": -np.sign(t.before) * t.after,
        }
    )
    for c in daily:
        print(c, [round(v, 2) for v in mean_t(daily[c].groupby(t.day).mean())])
    print("slope of the hour before on the lead:", np.polyfit(t.lead, t.before, 1)[0].round(4))
    look("month-end", "hour before and night after", "EUR AUD JPY", "printed on the page", 2)


if __name__ == "__main__":
    for part in (map_of_moves, by_hour, weekend, month_end):
        part()
