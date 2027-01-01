"""momentum-r12: the only door to the minute bars of the round.

``stamps`` gives the times of the bars, of any file (holes and clock need no price). ``bars`` gives
prices, but only of learning instruments in learning years (config/research/mo_minutes_ground.yaml).
Everything else raises ``Closed``. Nothing of 2022 or later is in the store folder, and no door
leads to it.
"""

from __future__ import annotations

import io
import os
import zipfile
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data/store")) / "ext"
HALVES = yaml.safe_load((ROOT / "config/research/mo_minutes_ground.yaml").read_text())["halves"]
INDICES = {"SPXUSD", "NSXUSD", "GRXEUR", "FRXEUR", "ETXEUR", "UKXGBP", "JPXJPY", "HKXHKD", "AUXAUD"}
OIL = {"WTIUSD", "BCOUSD"}
# from 17 December 2018 on the file ETXEUR holds another index: 1.001 times Spain's IBEX 35,
# three times the Euro Stoxx (found in the learning part by the jump of the level)
LAST_GOOD = {"ETXEUR": pd.Timestamp("2018-12-14 23:59")}


class Closed(Exception):
    """A price that the workshop must not see."""


def units(name: str) -> tuple[str, ...]:
    """What moves an instrument: an index alone, oil alone, else its two legs without the dollar."""
    if name in INDICES:
        return (name[:3],)
    if name in OIL:
        return ("OIL",)
    return tuple(leg for leg in (name[:3], name[3:]) if leg != "USD")


def is_open(name: str, year: int) -> bool:
    return year in HALVES["years_learning"] and all(
        u in HALVES["units_learning"] for u in units(name)
    )


def path(name: str, year: int) -> Path:
    folder = "ef_fx_minutes" if name in ("USDJPY", "EURUSD", "GBPUSD") else "mo_minutes_ground"
    if year > 2021:
        raise Closed("2022 and later")
    return STORE / folder / "raw" / f"{name}_M1_{year}.zip"


def files() -> list[tuple[str, int]]:
    out = []
    for folder in ("ef_fx_minutes", "mo_minutes_ground"):
        for f in (STORE / folder / "raw").glob("*_M1_*.zip"):
            name, _, year = f.stem.split("_")
            out.append((name, int(year)))
    return sorted(out)


def _read(name: str, year: int, names: list[str]) -> pd.DataFrame:
    with zipfile.ZipFile(path(name, year)) as z:
        inner = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        raw = io.BytesIO(z.read(inner))
    return pd.read_csv(
        raw, sep=";", header=None, usecols=range(len(names)), names=names, dtype={"t": str}
    )


def stamps(name: str, year: int) -> pd.DatetimeIndex:
    """Starts of the bars in the file's own clock, as they stand in the file. No price is parsed."""
    t = _read(name, year, ["t"]).t
    return pd.DatetimeIndex(pd.to_datetime(t, format="%Y%m%d %H%M%S"))


def to_utc(stamp: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """New York time with its daylight saving; from 2019 on London less five hours."""
    new_york = stamp.tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT")
    london = (stamp + pd.Timedelta("5h")).tz_localize(
        "Europe/London", ambiguous="NaT", nonexistent="NaT"
    )
    utc = new_york.tz_convert("UTC").tz_localize(None)
    return utc.where(stamp.year < 2019, london.tz_convert("UTC").tz_localize(None))


def _bars(name: str, year: int) -> pd.DataFrame:
    """Prices without the lock. Called by ``bars`` and, once, by the frozen test of the round."""
    table = _read(name, year, ["t", "o", "h", "l", "c"])
    stamp = pd.DatetimeIndex(pd.to_datetime(table.pop("t"), format="%Y%m%d %H%M%S"))
    table.index = to_utc(stamp) + pd.Timedelta("1min")
    table = table[table.index.notna()]
    table = table[table.index <= LAST_GOOD.get(name, pd.Timestamp.max)]
    # a minute that stands twice: the first copy counts
    table = table[~table.index.duplicated(keep="first")].sort_index()
    middle = table.c.rolling(1001, center=True, min_periods=1).median().to_numpy()[:, None]
    good = (table > 0.5 * middle) & (table < 2 * middle)
    return table[good.all(axis=1)].astype(np.float64)


@cache
def bars(name: str, year: int) -> pd.DataFrame:
    """Open, high, low, close of the bid, indexed by the END of the bar in UTC."""
    if not is_open(name, year):
        raise Closed(f"{name} {year} is not for learning")
    return _bars(name, year)
