"""A day of the exchange as tables: hourly rows of every coin, spot and perpetual, cut from the raw
files of that day alone and from what the day before left (``known``).

The same functions cut the tables of the read (``v2_raw``, ``crypto_base``); here they see one day.
What the read decided with later days in its hands is decided on the day: a silence of more than
five days, or a price more than threefold away after a pause of at least one hour, starts a new
coin; every coin gets its half-spread, not only those that grow large one day.

File ``<date>.npz``, written once: for each market the names, the hourly table (field x coin x
hour, float32) and the half-spread of the day; standstills; and ``known`` for the next day. It holds
prices of Binance: private repository only.
"""

from __future__ import annotations

import io
import json
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

from .frozen import ca, costs, raw, tables, v2

H, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
FIELDS = {"spot": ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "first5_buy",
                   "first5_quote"),
          "um": ("open", "high", "low", "close", "quote", "buy", "trades", "hs", "funding", "oi",
                 "ls_all", "ls_top")}
BARS = tables.FIELDS
METRICS = tuple(tables.METRICS)
PAST = 31                                              # days of half-spreads before today
FLOOR = np.float32(costs.HS["floor_bps"] / 1e4)
ARCHIVE = ca.load_config()
JUMP = v2.config()["read"]["jump"]
NONE = pd.DataFrame({"bar_end": pd.DatetimeIndex([]), **{k: np.zeros(0) for k in (
    *raw.PRICES, "volume", "quote_volume", "trades", "taker_buy_base", "taker_buy_quote")}})


@dataclass
class Got:
    """What the archive has for one symbol and day: frames as ``crypto_archive.read_klines`` and
    ``read_zip_csv`` give them, ``rates``: hour -> funding rate."""

    hour: pd.DataFrame | None = None
    five: pd.DataFrame | None = None
    metrics: pd.DataFrame | None = None
    rates: dict = field(default_factory=dict)


@dataclass
class Row:
    name: str
    x: np.ndarray                                      # field x 24 hours
    hs_day: float


def clean(f: pd.DataFrame | None, day: pd.Timestamp) -> pd.DataFrame | None:
    """Bars with trades that end within the day, oldest first."""
    if f is None:
        return None
    f = f.drop_duplicates("bar_end").sort_values("bar_end")
    return f[(f["trades"] > 0) & (f["bar_end"] > day) & (f["bar_end"] <= day + DAY)]


def pieces(symbol: str, market: str, f: pd.DataFrame, k: dict, day: pd.Timestamp
           ) -> list[tuple[str, str, pd.DataFrame]]:
    """[(coin, asset, its bars)] of the day. Numbers go on from the piece before."""
    if not len(f):
        return []
    when, last, price = f["bar_end"], f["bar_end"].shift(1), f["close"].shift(1)
    if k.get("name"):
        last.iloc[0], price.iloc[0] = pd.Timestamp(k["last"]), k["close"]
    ratio = f["open"] / price
    far = (ratio > JUMP["times"]) | (ratio < 1 / JUMP["times"])
    cut = (when - last > ARCHIVE["gap_days"] * DAY) | (
        far & (when - last > JUMP["pause_hours"] * H))
    asset, units = ca.identity(symbol, market, day.date(), ARCHIVE)
    asset, out = asset.split("#")[0], []
    seg = cut.cumsum() + (raw.number(k["name"]) if k.get("name") else 0)
    for n, g in f.groupby(seg.to_numpy()):
        name = tables.coin_name(symbol, asset, int(n), ARCHIVE)
        if "/" not in name:
            g = g.assign(**{c: g[c] / units for c in raw.PRICES})
        out.append((name, asset, g))
    return out


def spread(g: pd.DataFrame, t: dict, past: np.ndarray) -> tuple[np.ndarray, float]:
    """(half-spread charged after each hour, that of the day) from the bars of five minutes."""
    grid = t["times"]
    gap = costs.bar_gap(*(g[k].to_numpy() for k in (
        "volume", "quote_volume", "taker_buy_base", "taker_buy_quote", "close")))
    gap = tables.place(grid, g["bar_end"], gap, np.nan)
    day = costs.day_values(gap, *(t[k] for k in raw.PRICES)).astype(np.float32)
    recent = costs.last_bars(gap[:, None])[11::12]
    at = np.r_[np.full(23, PAST - 1), PAST]                # the last ended day of each hour
    hs = costs.charged(np.r_[past, day].astype(np.float32)[:, None], recent, at)[:, 0]
    return np.where(np.isfinite(hs), hs, FLOOR), float(day[0])


def positioning(m: pd.DataFrame | None, day: pd.Timestamp, fresh: list) -> tuple[dict, list]:
    """(open interest and ratios at each hour, their values of the last five minutes)."""
    grid = pd.date_range(day, day + DAY, freq="5min")
    stamp = pd.Series([day - tables.DELAY])
    if m is not None and len(m):
        m = m.assign(stamp=pd.to_datetime(m["create_time"])).drop_duplicates("stamp").sort_values(
            "stamp")
        stamp = pd.concat([stamp, m["stamp"]], ignore_index=True)
    out, left = {}, []
    for i, (n, c) in enumerate(tables.METRICS.items()):
        v = np.r_[np.nan if fresh[i] is None else fresh[i], pd.to_numeric(
            m[c], errors="coerce").to_numpy() if m is not None and len(m) else []]
        out[n] = tables.held(grid, stamp, v)[12::12]
        x = float(tables.held(grid, stamp, v, 0)[-1])
        left.append(x if np.isfinite(x) else None)
    return out, left


def one(symbol: str, market: str, day: pd.Timestamp, got: Got, k: dict, past: dict, silent: int
        ) -> tuple[list[Row], dict]:
    """(rows of the day, what the next day has to know) of a symbol. ``past``: coin -> its
    half-spreads of the days before."""
    hour, five = clean(got.hour, day), clean(got.five, day)
    parts = [] if hour is None else pieces(symbol, market, hour, k, day)
    old, k, out = k.get("name"), dict(k), []
    if old and (not parts or parts[0][0] != old) and pd.Timestamp(k["last"]) > day - silent * DAY:
        parts.insert(0, (old, k["asset"], None))           # silent today, but not forgotten
    if not parts:
        return [], k
    grid, fine = pd.date_range(day + H, day + DAY, freq="h"), pd.date_range(
        day + pd.Timedelta(minutes=5), day + DAY, freq="5min")
    if market == "um":
        held, k["fresh"] = positioning(got.metrics, day, k.get("fresh") or [None] * 3)
    starts = [g["bar_end"].iloc[0] - H if g is not None else day for _, _, g in parts]
    for i, (name, asset, g) in enumerate(parts):
        new = name != old
        x = tables.bar_rows(NONE if g is None else g, grid)
        f = NONE if five is None else five
        a = starts[i] if new else day
        z = starts[i + 1] if i + 1 < len(parts) else day + DAY
        f = f[(f["bar_end"] > a) & (f["bar_end"] <= z)]
        t = tables.bar_rows(f, fine) | {"times": fine}
        x["hs"], hs_day = spread(f, t, past.get(name, np.full(PAST, np.nan)))
        if market == "spot":
            for n, c in (("first5_buy", "buy"), ("first5_quote", "quote")):
                x[n] = t[c].reshape(-1, 12)[:, ::3].sum(axis=1)
        else:
            x |= held
            x["funding"] = np.zeros(24, dtype=np.float32)
            for h, r in got.rates.items():
                x["funding"][h - 1] = r
            if new:
                x["funding"][:int(np.argmax(x["trades"] > 0))] = 0.0
        out.append(Row(name, np.array([x[f] for f in FIELDS[market]], np.float32), hs_day))
        if g is not None:
            k |= {"name": name, "asset": asset, "last": str(g["bar_end"].iloc[-1]),
                  "close": float(g["close"].iloc[-1])}
            if new:
                k["first"] = str(g["bar_end"].iloc[0])
    return out, k


# ---------------------------------------------------------------------------- the whole day
@dataclass
class Day:
    day: pd.Timestamp
    names: dict                                        # market -> names
    x: dict                                            # market -> field x coin x hour
    hs_day: dict                                       # market -> one value a coin
    still: np.ndarray                                  # hours in which the exchange stood still
    last_on: bool                                      # Bitcoin traded in the last five minutes
    known: dict                                        # market -> symbol -> what is known of it


def standstill(five: pd.DataFrame | None, day: pd.Timestamp, before: bool) -> tuple[np.ndarray,
                                                                                   bool]:
    grid = pd.date_range(day + pd.Timedelta(minutes=5), day + DAY, freq="5min")
    f = clean(five, day)
    on = np.zeros(288, dtype=bool) if f is None else grid.isin(f["bar_end"])
    x = tables.standstill(np.r_[True, before, on])[2:]
    return x.reshape(-1, 12).any(axis=1), bool(on[-1])


def assemble(day: pd.Timestamp, rows: dict[str, list[Row]], known: dict, still: np.ndarray,
             last_on: bool) -> Day:
    names, x, hs = {}, {}, {}
    for m, own in rows.items():
        own = sorted(own, key=lambda r: r.name)
        names[m], hs[m] = [r.name for r in own], np.array([r.hs_day for r in own], np.float32)
        if len(set(names[m])) < len(own):
            raise RuntimeError("one coin twice in a day")
        x[m] = np.array([r.x for r in own], np.float32).reshape(
            len(own), len(FIELDS[m]), 24).swapaxes(0, 1)
    return Day(day, names, x, hs, still, last_on, known)


def planes(x: np.ndarray) -> np.ndarray:
    """The four bytes of the numbers apart: zip then finds more in them."""
    return np.moveaxis(np.ascontiguousarray(x).view(np.uint8).reshape(*x.shape, 4), -1, 0)


def write(folder: Path, d: Day) -> Path:
    """Written once: a day that is there is never replaced."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{d.day:%Y-%m-%d}.npz"
    if out.exists():
        raise FileExistsError(out.name)
    b = io.BytesIO()
    np.savez_compressed(b, still=d.still, last_on=d.last_on, known=json.dumps(
        d.known, ensure_ascii=False, separators=(",", ":")), **{
        f"{m}_{k}": v for m in FIELDS for k, v in (
            ("names", np.array(d.names[m], dtype=str)), ("x", planes(d.x[m])),
            ("hs_day", d.hs_day[m]))})
    part = out.with_suffix(".part")
    part.write_bytes(b.getvalue())
    part.rename(out)
    return out


def read(folder: Path, day: pd.Timestamp, known: bool = True) -> Day:
    with np.load(folder / f"{day:%Y-%m-%d}.npz", allow_pickle=False) as f:
        def table(m):
            x = np.ascontiguousarray(np.moveaxis(f[f"{m}_x"], 0, -1))
            return x.view(np.float32)[..., 0]
        return Day(day, {m: [str(n) for n in f[f"{m}_names"]] for m in FIELDS},
                   {m: table(m) for m in FIELDS}, {m: f[f"{m}_hs_day"] for m in FIELDS},
                   f["still"], bool(f["last_on"]), json.loads(str(f["known"])) if known else {})


def days_there(folder: Path) -> list[pd.Timestamp]:
    return sorted(pd.Timestamp(f.stem) for f in folder.glob("????-??-??.npz"))


def past_spreads(folder: Path, day: pd.Timestamp) -> dict[str, dict[str, np.ndarray]]:
    """market -> coin -> half-spreads of the 31 days before ``day``, NaN where there is none."""
    out = {m: {} for m in FIELDS}
    for i, d in enumerate(pd.date_range(day - PAST * DAY, day - DAY)):
        if not (folder / f"{d:%Y-%m-%d}.npz").exists():
            continue
        with np.load(folder / f"{d:%Y-%m-%d}.npz", allow_pickle=False) as f:
            for m in FIELDS:
                for n, v in zip(f[f"{m}_names"], f[f"{m}_hs_day"], strict=True):
                    out[m].setdefault(str(n), np.full(PAST, np.nan))[i] = v
    return out


def holes(d: Day, before: Day, least: int) -> list[str]:
    """Hours in which at least ``least`` perpetuals are silent that traded in the day before them,
    while their coin trades on spot. The read fills such an hour from spot when the contracts trade
    again later; on the day nobody knows that, so here it is only named."""
    on = {}
    for m in FIELDS:
        have = [{n: t.x[m][FIELDS[m].index("trades"), i] > 0 for i, n in enumerate(t.names[m])}
                for t in (before, d)]
        on[m] = {n: np.r_[have[0].get(n, np.zeros(24, bool)), x] for n, x in have[1].items()}
    spot = {}
    for v in d.known["spot"].values():
        if v.get("name") in on["spot"]:
            spot[v["asset"]] = on["spot"][v["name"]]
    count = np.zeros(24, dtype=int)
    for v in d.known["um"].values():
        x, y = on["um"].get(v.get("name")), spot.get(v.get("asset"))
        if x is not None and y is not None:
            count += [not x[24 + h] and x[h:24 + h].any() and y[24 + h] for h in range(24)]
    return [f"{d.day + h * H:%Y-%m-%dT%H}" for h in np.flatnonzero(count >= least)]
