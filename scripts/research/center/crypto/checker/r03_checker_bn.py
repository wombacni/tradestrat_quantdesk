"""Checker's own reader of Binance's raw monthly zips (funding and bars)."""

from __future__ import annotations

import io
import os
import zipfile
from pathlib import Path

import pandas as pd

STORE = Path(os.environ.get("QUANTDESK_STORE", "data/store"))
EXT = STORE / "ext"
RAW = EXT / "crypto_archive/raw/data/futures/um/monthly"
RENAMES = {"RNDR": ["RNDRUSDT", "RENDERUSDT"], "RENDER": ["RNDRUSDT", "RENDERUSDT"]}


def symbols(coin: str) -> list[str]:
    if coin in RENAMES:
        return RENAMES[coin]
    if len(coin) > 1 and coin[0] == "k" and coin[1].isupper():
        return [f"1000{coin[1:]}USDT"]
    return [f"{coin}USDT"]


def _csv(path: Path, cols: list[int]) -> pd.DataFrame:
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    skip = 0 if raw[:1].isdigit() else 1
    return pd.read_csv(io.BytesIO(raw), header=None, skiprows=skip, usecols=cols)


def monthly(sym: str, kind: str, cols: list[int], first: str, last: str) -> pd.DataFrame:
    """Rows of the files whose month lies in [first, last] (YYYY-MM)."""
    folder = RAW / ("fundingRate" if kind == "funding" else "klines") / sym
    if kind != "funding":
        folder = folder / kind
    parts = [
        _csv(f, cols) for f in sorted(folder.glob("*.zip")) if first <= f.stem[-7:] <= last
    ]
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=cols)


def stamp(ms: pd.Series) -> pd.Series:
    """Millisecond or microsecond integers to time."""
    v = ms.astype("int64")
    v = v.where(v < 10**14, v // 1000)
    return pd.to_datetime(v, unit="ms")


def funding(coin: str, first: str, last: str) -> pd.DataFrame:
    """Binance payments: day (the UTC day after whose 00:00 they fall), rate, interval."""
    parts = [monthly(s, "funding", [0, 1, 2], first, last).assign(sym=s) for s in symbols(coin)]
    d = pd.concat(parts, ignore_index=True)
    if d.empty:
        return pd.DataFrame(columns=["t", "day", "iv", "rate", "sym"])
    d["t"] = stamp(d[0]).dt.round("min")  # calc_time carries a few ms of jitter
    d["day"] = (d["t"] - pd.Timedelta(seconds=1)).dt.floor("D")
    d = d.rename(columns={1: "iv", 2: "rate"}).drop(columns=0)
    return d.drop_duplicates(["sym", "t"])


def daily(coin: str, first: str, last: str, close: bool = True) -> pd.DataFrame:
    """Binance daily bars: day, dollars traded, close (part A only)."""
    cols = [0, 4, 7] if close else [0, 7]
    parts = [monthly(s, "1d", cols, first, last).assign(sym=s) for s in symbols(coin)]
    d = pd.concat(parts, ignore_index=True)
    if d.empty:
        return pd.DataFrame(columns=["day", "usd", "close", "sym"])
    d["day"] = stamp(d[0]).dt.floor("D")
    d = d.rename(columns={4: "close", 7: "usd"}).drop(columns=0)
    return d


def full_days(f: pd.DataFrame) -> pd.DataFrame:
    """Sum a day's payments; `full` if they cover it (first by 08:00, last at 24:00, no gap > 8 h).

    The interval column is no test: on a day of change the label shows the new interval.
    """
    f = f.sort_values(["sym", "t"])
    h = (f.t - f.day) / pd.Timedelta(hours=1)
    f = f.assign(h=h, step=h - h.groupby([f.sym, f.day]).shift(fill_value=0.0))
    g = f.groupby(["sym", "day"]).agg(bn=("rate", "sum"), iv=("iv", "sum"), ivmin=("iv", "min"),
                                      n=("rate", "size"), last=("h", "max"),
                                      step=("step", "max")).reset_index()
    g["full"] = (g["last"] == 24) & (g.step <= 8)
    return g.drop(columns=["last", "step"])
