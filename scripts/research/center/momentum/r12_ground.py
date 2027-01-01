"""momentum-r12: level, clock by price and swing of the learning part. Sizes only, no rule.

For every learning instrument and year:
- level: middle size (and sign) of the gap to an official daily figure at its own minute: Federal
  Reserve noon rate, else the ECB reference rate (14:15 Frankfurt), index close, oil and silver to
  the day's close of a continuous future (a contract of its own, so only roughly level);
- the same gap if the bar an hour earlier or later is taken: the right clock has the smallest;
- opening: the home minute of an index with the largest one-minute moves against the minutes around;
- swing: middle size of a day (high less low, 17:00 to 17:00 New York) and of its change, in bp.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r12_bars import INDICES, STORE, bars, files, is_open

FED = {
    "USDJPY": "DEXJPUS", "EURUSD": "DEXUSEU", "USDCAD": "DEXCAUS", "USDCHF": "DEXSZUS",
    "AUDUSD": "DEXUSAL", "USDSEK": "DEXSDUS", "USDMXN": "DEXMXUS", "USDSGD": "DEXSIUS",
}  # fmt: skip
HOME = {
    "SPXUSD": ("^GSPC", "America/New_York", "16:00", "09:30"),
    "NSXUSD": ("^NDX", "America/New_York", "16:00", "09:30"),
    "GRXEUR": ("^GDAXI", "Europe/Berlin", "17:35", "09:00"),
    "ETXEUR": ("^STOXX50E", "Europe/Berlin", "17:30", "09:00"),
    "UKXGBP": ("^FTSE", "Europe/London", "16:30", "08:00"),
    "JPXJPY": ("^N225", "Asia/Tokyo", "15:00", "09:00"),
    "AUXAUD": ("^AXJO", "Australia/Sydney", "16:00", "10:00"),
}
FUTURE = {"WTIUSD": "CL=F", "BCOUSD": "BZ=F", "XAGUSD": "SI=F"}


def last_price(close: pd.Series, when: pd.DatetimeIndex, stale: str = "10min") -> np.ndarray:
    """Last close at or before each moment (UTC), none if older than ``stale``."""
    at = close.index.searchsorted(when, side="right") - 1
    stamp = close.index[np.maximum(at, 0)]
    good = (at >= 0) & ((when - stamp) <= pd.Timedelta(stale))
    return np.where(good, close.to_numpy()[np.maximum(at, 0)], np.nan)


def moments(days: pd.DatetimeIndex, clock: str, zone: str) -> pd.DatetimeIndex:
    local = (days + pd.Timedelta(clock + ":00")).tz_localize(zone, ambiguous="NaT")
    return local.tz_convert("UTC").tz_localize(None)


def official(name: str) -> tuple[pd.Series, str, str] | None:
    if name in FED:
        f = pd.read_parquet(STORE / "fx_rates/clean/fred.parquet")
        return f[f.series == FED[name]].value.dropna(), "12:00", "America/New_York"
    if name in HOME:
        symbol, zone, close, _ = HOME[name]
        d = pd.read_parquet(STORE / "index_daily/clean/daily.parquet")
        return d[d.symbol == symbol].close.dropna(), close, zone
    if name in FUTURE:
        d = pd.read_parquet(STORE / "futures_proxies/clean/yahoo_continuous_close.parquet")
        return (
            d[FUTURE[name]].dropna(),
            "14:30" if name != "XAGUSD" else "13:25",
            "America/New_York",
        )
    e = pd.read_parquet(STORE / "fx_rates/clean/ecb_eur.parquet").assign(EUR=1.0)
    if name[:3] in e and name[3:] in e:
        return (e[name[3:]] / e[name[:3]]).dropna(), "14:15", "Europe/Berlin"
    return None


def opening(name: str, close: pd.Series) -> str:
    _, zone, _, expected = HOME[name]
    move = np.log(close).diff().abs()
    move = move[(close.index.to_series().diff() == pd.Timedelta("1min")).to_numpy()]
    local = move.index.tz_localize("UTC").tz_convert(zone)
    minute = local.hour * 60 + local.minute
    out = []
    for summer in (False, True):
        pick = np.array([t.dst() != pd.Timedelta(0) for t in local[::500]]).repeat(500)[
            : len(local)
        ]
        pick = pick == summer
        if pick.sum() < 20000:
            continue
        prof = move.to_numpy()[pick]
        by = pd.Series(prof).groupby(minute[pick]).mean()
        rel = by / by.rolling(41, center=True, min_periods=10).median()
        want = int(expected[:2]) * 60 + int(expected[3:])
        near = rel[(rel.index >= want - 90) & (rel.index <= want + 90)]
        top = int(near.idxmax()) - 1  # bars are named by their end
        out.append(f"{top // 60:02d}:{top % 60:02d} x{near.max():.1f}")
    return " | ".join(out)


def main() -> None:
    rows = []
    for name, year in files():
        if not is_open(name, year):
            continue
        b = bars(name, year)
        row = {"name": name, "year": year, "bars": len(b)}
        ref = official(name)
        if ref:
            value, clock, zone = ref
            value.index = pd.DatetimeIndex(value.index).normalize()
            value = value[value.index.year == year]
            when = moments(value.index, clock, zone)
            for shift in (-60, 0, 60):
                px = last_price(b.c, when + pd.Timedelta(minutes=shift))
                gap = 1e4 * np.log(px / value.to_numpy(float))
                row[f"gap_{shift}"] = round(float(np.nanmedian(np.abs(gap))), 1)
                if shift == 0:
                    row["sign"] = round(float(np.nanmedian(gap)), 1)
                    row["seen"] = int(np.isfinite(gap).sum())
                    row["far"] = int((np.abs(gap) > 100).sum())
        if name in INDICES:
            row["opening"] = opening(name, b.c)
        local = b.index.tz_localize("UTC").tz_convert("America/New_York") + pd.Timedelta("7h")
        day = local.tz_localize(None).normalize()
        g = b.groupby(day)
        full = g.c.size() > 300
        row["swing"] = round(float((1e4 * np.log(g.h.max() / g.l.min()))[full].median()), 0)
        row["change"] = round(float((1e4 * np.log(g.c.last()[full]).diff().abs()).median()), 0)
        rows.append(row)
    table = pd.DataFrame(rows)
    table.to_csv(sys.argv[1], index=False)
    print(table.to_string())


if __name__ == "__main__":
    main()
