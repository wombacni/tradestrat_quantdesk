"""events_flow-r11: which clock do the files keep?

Month by month, at which file minute do the US figures (8:30 New York) and the Tokyo fixing jump?

Sizes of one-minute moves only, no signs.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r11_bars import FOLDER, bars, price_at, read_year

CODES = {"USDJPY": "DEXJPUS", "EURUSD": "DEXUSEU", "GBPUSD": "DEXUSUK", "AUDUSD": "DEXUSAL"}


def jumps(pair: str, years: range) -> pd.DataFrame:
    rows = []
    for year in years:
        s = read_year(pair, year)
        size = np.log(s).diff().abs() * 1e4
        size = size[(pd.Series(s.index).diff() == pd.Timedelta("1min")).to_numpy()].clip(upper=30)
        minute = size.index.hour * 60 + size.index.minute
        for month in range(1, 13):
            pick = size.index.month == month
            if pick.sum() < 5000:
                rows.append((year, month, None, None, None, None))
                continue
            prof = size[pick].groupby(np.asarray(minute)[pick]).mean()
            base = prof.rolling(31, center=True, min_periods=10).median()
            rel = prof / base
            us = {h: rel.get(h * 60 + 30, np.nan) for h in (6, 7, 8, 9)}
            fix = {h: rel.loc[h * 60 + 53 : h * 60 + 56].max() for h in (17, 18, 19, 20, 21)}
            rows.append(
                (
                    year,
                    month,
                    max(us, key=us.get),
                    round(max(us.values()), 1),
                    max(fix, key=fix.get),
                    round(max(fix.values()), 1),
                )
            )
    return pd.DataFrame(
        rows, columns=["year", "month", "us_hour", "us_size", "fix_hour", "fix_size"]
    )


def against_noon(pair: str, first: int, last: int) -> pd.DataFrame:
    """Middle size of the gap to the Federal Reserve's noon rate under both clocks."""
    fred = pd.read_parquet(FOLDER.parent / "fx_rates" / "clean" / "fred.parquet")
    f = fred[fred.series == CODES[pair]].value
    f.index = pd.DatetimeIndex(f.index)
    f = f[(f.index.year >= first) & (f.index.year <= last)].dropna()
    noon = (f.index + pd.Timedelta(hours=12)).tz_localize("America/New_York")
    tokyo = noon.tz_convert("Asia/Tokyo").tz_localize(None)
    summer = pd.Series([t.dst() != pd.Timedelta(0) for t in noon], index=f.index)
    europe = (f.index + pd.Timedelta(hours=12)).tz_localize("Europe/Berlin")
    mixed = summer != pd.Series([t.dst() != pd.Timedelta(0) for t in europe], index=f.index)
    season = (
        pd.Series("winter", index=f.index)
        .mask(summer, "summer")
        .mask(mixed, "weeks between the changes")
    )
    out = {}
    for clock in ("new_york", "est"):
        size = pd.Series(
            np.abs(1e4 * np.log(price_at(bars(pair, first, last, clock), tokyo) / f.to_numpy())),
            index=f.index,
        )
        out[clock] = size.groupby([f.index.year, season]).median().unstack()
    return pd.concat(out, axis=1).round(1)


if __name__ == "__main__":
    table = jumps(sys.argv[1], range(int(sys.argv[2]), int(sys.argv[3]) + 1))
    for col in ("us_hour", "us_size", "fix_hour", "fix_size"):
        print(
            col,
            "(file clock; 8:30 New York is 8 in winter, 7 in summer if it stands still; fixing 19)",
        )
        print(table.pivot(index="year", columns="month", values=col).to_string())
    print("middle size of the gap to the Federal Reserve's noon rate, hundredths of a per cent")
    print(against_noon(sys.argv[1], int(sys.argv[2]), int(sys.argv[3])).to_string())
