"""events_flow-r11: read the minute bars and bring them to Tokyo time."""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

LAST_YEAR = 2021
FOLDER = Path(os.environ.get("QUANTDESK_STORE", "data/store")) / "ext" / "ef_fx_minutes"


def read_year(pair: str, year: int, column: str = "c") -> pd.Series:
    """Closes (or another column) of one-minute bars, indexed by the start in the file's clock."""
    if year > LAST_YEAR:
        raise ValueError("2022 and later are closed")
    with zipfile.ZipFile(FOLDER / "raw" / f"{pair}_M1_{year}.zip") as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        data = z.read(name)
    table = pd.read_csv(
        io.BytesIO(data), sep=";", header=None, names=["t", "o", "h", "l", "c", "v"]
    )
    stamp = pd.to_datetime(table.t, format="%Y%m%d %H%M%S")
    out = pd.Series(table[column].to_numpy(float), index=stamp, name=pair)
    middle = out.median()  # a few bars carry nonsense (1965 or below zero for the euro in 2001)
    return out[(out > middle / 2) & (out < middle * 2)]


def bars(pair: str, first: int, last: int, clock: str = "new_york", column: str = "c") -> pd.Series:
    """Closes indexed by the END of the bar, in Tokyo time.

    The site says "EST without daylight saving". The data say New York time with daylight saving
    (r11_clock.py), changed on Europe's dates from 2019 on, so that is the clock used.
    ``clock="est"`` is the site's word, kept for the check.
    """
    parts = [
        read_year(pair, y, column)
        for y in range(first, last + 1)
        if (FOLDER / "raw" / f"{pair}_M1_{y}.zip").exists()
    ]
    whole = pd.concat(parts)
    whole = whole[~whole.index.duplicated()].sort_index()
    if clock == "est":
        whole.index = whole.index + pd.Timedelta(hours=14, minutes=1)
        return whole
    there = whole.index.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    utc = there.tz_convert("UTC").tz_localize(None)
    # from 2019 on the files change their clock on Europe's dates: five hours behind London
    london = (whole.index + pd.Timedelta(hours=5)).tz_localize(
        "Europe/London", ambiguous="NaT", nonexistent="NaT"
    )
    late = whole.index.year >= 2019
    utc = utc.where(~late, london.tz_convert("UTC").tz_localize(None))
    whole = whole[~utc.isna()]
    whole.index = utc[~utc.isna()] + pd.Timedelta(hours=9, minutes=1)
    return whole.sort_index()


def price_at(series: pd.Series, moments: pd.DatetimeIndex, stale: str = "5min") -> np.ndarray:
    """Last close at or before each moment, none if older than ``stale``."""
    at = series.index.searchsorted(moments, side="right") - 1
    good = at >= 0
    stamp = series.index[np.maximum(at, 0)]
    good &= (moments - stamp) <= pd.Timedelta(stale)
    return np.where(good, series.to_numpy()[np.maximum(at, 0)], np.nan)
