"""momentum-r06: arithmetic on published figures and a count of days. No return of a rule here.

1. Chance in 100 that an unseen stretch shows a rule of a given true Sharpe ratio (one-sided 5%).
2. The gas report trade at the size its source gives, carried over to the fund UNG.
3. How many Thursdays UNG has minute bars at entry and exit, and what one cent is in basis points.
"""
from __future__ import annotations

import os
from pathlib import Path
from statistics import NormalDist

import pandas as pd

CDF = NormalDist().cdf


def chance(ratio: float, years: float) -> int:
    return round(100 * CDF(ratio * years**0.5 - 1.645))


def currency_hours() -> None:
    print("Euro sold in Europe's hours, bought in America's: ratio after 0.3 bp a side")
    print("ratio | seen in Jan 2020 to Nov 2026 | Mar 2024 to Nov 2026 (after the source's record)")
    for s in (0.20, 0.35, 0.61, 1.0):
        print(f"{s:5.2f} | {chance(s, 6.9):3d} | {chance(s, 2.75):3d}")


def gas_report() -> None:
    # bp a case, from 12% a year and a ratio of 1.76
    gross, swing = 12 / 52 * 100, 12 / 1.76 / 52**0.5 * 100
    print("\nGas report, 52 cases a year, UNG")
    print("size against the source | round trip bp | % a year | ratio | seen in 10.9 years")
    for f in (1, 0.5, 0.25):
        for c in (5, 10, 14):
            net = gross * f - c
            s = net / swing * 52**0.5
            print(f"{f:4.2f} | {c:2d} | {net * 0.52:5.1f} | {s:5.2f} | {chance(s, 10.9):3d}")


def ung_days() -> None:
    root = Path(os.environ["QUANTDESK_STORE"]) / "ext/alpaca_minutes/bars/UNG"
    print("\nyear | Thursdays with a bar 8:55-9:05 | 10:55-11:05 | middle price | one cent in bp")
    for y in range(2016, 2027):
        d = pd.read_parquet(root / f"{y}.parquet", columns=["ts", "close"])
        t = pd.to_datetime(d["ts"])
        thu = t.dt.day_name() == "Thursday"
        d, t = d[thu], t[thu]
        m = t.dt.hour * 60 + t.dt.minute
        a, b = (t[(m >= lo) & (m <= lo + 10)].dt.date.nunique() for lo in (535, 655))
        p = d["close"].median()
        print(f"{y} | {a} | {b} | {p:.2f} | {100 / p:.1f}")


if __name__ == "__main__":
    currency_hours()
    gas_report()
    ung_days()
