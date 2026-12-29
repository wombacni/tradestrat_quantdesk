"""The last days as the world that the research functions read, and the inputs of the decisions.

Nothing here computes an input: ``crypto_models.features.build`` does, on 165 days instead of all
years. What needs a year (five market columns, scaled by their own past year) gets that year from
``market.csv``, one row every four hours, written once when its day was new.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from . import day as dy
from . import months
from .frozen import ft, instead, tables, unlocked, vt, world
from .pull import CFG, U

H, DAY = dy.H, dy.DAY
YEARLY = ("market_24h", "market_168h", "market_672h", "breadth", "market_funding")
MONTH_DAYS = 125                               # for the eligible coins on every day of a month
RESEARCH = pd.Timestamp("2025-01-01")          # the stored tables end here: their coins come first


@dataclass
class Side:
    """One market: names, their symbols and coins, first trades, field -> coin x hour."""

    names: list
    symbols: list
    assets: list
    first: list
    x: dict


def life(known: dict) -> dict:
    """name -> (symbol, asset, first trade) of the piece each symbol is in now."""
    return {k["name"]: (s, k["asset"], pd.Timestamp(k["first"])) for s, k in known.items()
            if k.get("name")}


class Window:
    """Hours of the days ``last`` - n + 1 to ``last``."""

    def __init__(self, folder: Path, funding: Path, last: pd.Timestamp, n: int | None = None,
                 true: list[str] | None = None):
        """``true``: months of true funding; without it those that could be used on the day."""
        n = n or CFG["tables"]["window_days"]
        true = months.usable(funding, last) if true is None else true
        days = pd.date_range(last - (n - 1) * DAY, last)
        self.last, self.times = last, pd.date_range(days[0] + H, last + DAY, freq="h")
        self.still = np.zeros(len(self.times), dtype=bool)
        parts, lives = [], {m: {} for m in dy.FIELDS}
        for i, d in enumerate(days):
            t = dy.read(folder, d)
            self.still[24 * i:24 * i + 24] = t.still
            for m in dy.FIELDS:                        # the later day knows of a renamed piece too
                lives[m] |= life(t.known[m])
            parts.append(t)
        # which perpetuals count, by what is known on the last day
        spot = {k["asset"] for k in parts[-1].known["spot"].values() if k.get("name")}
        named, late = set(U["um_coins_without_spot"]), pd.Timestamp(CFG["tables"]["shares_from"])
        self.sides = {}
        for m, fields in dy.FIELDS.items():
            # a piece that began and ended within one day is in no ``known``: too short to matter
            names = {n for t in parts for n in t.names[m]} & set(lives[m])
            if m == "um":
                names = {n for n in names if lives[m][n][1] in spot | named
                         or lives[m][n][2] < late}
            names = sorted(names, key=lambda n, m=m: (lives[m][n][2] > RESEARCH, n))
            at = {n: i for i, n in enumerate(names)}
            none = [np.nan if f in (*dy.raw.PRICES, "hs", *dy.METRICS) else 0.0 for f in fields]
            x = np.empty((len(fields), len(names), len(self.times)), dtype=np.float32)
            x[:] = np.array(none, np.float32)[:, None, None]
            for i, t in enumerate(parts):
                own = [k for k, n in enumerate(t.names[m]) if n in at]
                x[:, [at[t.names[m][k]] for k in own], 24 * i:24 * i + 24] = t.x[m][:, own]
            self.sides[m] = Side(names, *([lives[m][n][k] for n in names] for k in range(3)),
                                 {f: x[k].T for k, f in enumerate(fields)})
        self.known = parts[-1].known
        um = self.sides["um"]
        um.x["funding"] = months.lay_over(um.x["funding"], self.times, um.symbols, funding, true)
        row = self.row(um)
        um.x["funding"][np.arange(len(self.times))[:, None] < row[None, :]] = 0.0

    def row(self, side: Side) -> np.ndarray:
        """Row of the first trade of every coin; below zero before the window."""
        return np.array([int((t - self.times[0]) / H) for t in side.first], dtype=int)

    def world(self) -> world.World:
        """As ``v2_tables.world`` makes it from the joined tables."""
        assets = sorted({a for s in self.sides.values() for a in s.assets})
        code, out = {a: i for i, a in enumerate(assets)}, {}
        for m, s in self.sides.items():
            x = {k: np.ascontiguousarray(v) for k, v in s.x.items()}
            nothing = np.broadcast_to(np.float32(np.nan), x["close"].shape)
            of = {k: x[k] if m == "spot" else nothing for k in ("open", "high", "low")}
            b = world.Bars(m, 60, self.times, s.names, np.array([code[a] for a in s.assets]),
                           **of, **{k: x[k] for k in ("close", "quote", "buy", "trades", "hs")},
                           funding=x.get("funding"))
            b._cache["first"] = self.row(s)
            if m == "spot":
                b.outage = self.still
            else:
                b.more = {k: x[k] for k in tables.METRICS}
            out[m] = b
        w = world.World(out["spot"], out["um"], assets, made_up=False)
        w.fine_spot = vt.First5(*(np.ascontiguousarray(self.sides["spot"].x[k]) for k in (
            "first5_buy", "first5_quote")))
        return w


class Year:
    """Stands in for ``features._own_year``: the raw series of the window's last day behind those of
    the year before, then the function itself. Keeps the raw values for ``market.csv``."""

    def __init__(self, before: pd.DataFrame, times: pd.DatetimeIndex, last: pd.Timestamp):
        self.scale, self.before, self.times, self.raw = ft._own_year, before, times, {}
        self.new = times > last                          # rows of the day that is new
        if not len(before) or before.index[-1] != last or before.index[0] > times[0]:
            raise RuntimeError("the past year of the market columns does not reach the day")

    def __call__(self, x: np.ndarray) -> np.ndarray:
        name = YEARLY[len(self.raw)]
        self.raw[name] = x[self.new]
        whole = np.r_[self.before[name].to_numpy(), x[self.new]]
        return self.scale(whole)[-len(x):]


def read_market(file: Path, true: list[str] = ()) -> pd.DataFrame:
    """The raw market series. ``true``: months whose ``market_funding`` is taken from
    ``market_true.csv`` beside it, where it was worked out again from the true payments."""
    f, more = pd.read_csv(file, index_col=0, parse_dates=True), file.with_name("market_true.csv")
    if more.exists() and len(true):
        x = pd.read_csv(more, index_col=0, parse_dates=True)["market_funding"]
        x = x[x.index.strftime("%Y-%m").isin(list(true)) & x.index.isin(f.index)]
        f.loc[x.index, "market_funding"] = x
    if list(f.columns) != list(YEARLY) or not (f.index[1:] - f.index[:-1] == 4 * H).all():
        raise RuntimeError("market.csv has a hole or other columns")
    return f


def write_market(file: Path, f: pd.DataFrame) -> None:
    part = file.with_suffix(".part")
    f.to_csv(part, index_label="time", date_format="%Y-%m-%dT%H:%M", lineterminator="\n")
    part.replace(file)


@dataclass
class Inputs:
    g: ft.Grid
    t: ft.Table
    w: world.World
    market: pd.DataFrame                               # the raw market series of the new day


def inputs(win: Window, market: pd.DataFrame, start: pd.Timestamp | None = None) -> Inputs:
    """Inputs of the decisions of the window's last day: 04:00 to 24:00 (from ``start`` on)."""
    w, day = win.world(), win.last
    with unlocked(day + 2 * DAY):
        g = ft.make_grid(w, start=max(start or day + 4 * H, day + 4 * H), end=day + DAY)
        grid = win.times[np.arange(3, len(win.times), 4)]
        year = Year(market[:day], grid, day)
        with instead(ft, "_own_year", year):
            t = ft.build(g)
    return Inputs(g, t, w, pd.DataFrame(year.raw, index=grid[year.new]))


def funding_again(folder: Path, funding: Path, month: str) -> pd.Series:
    """The raw series ``market_funding`` of an ended month, once its true payments are there."""
    a, z = pd.Timestamp(month), pd.Timestamp(month) + pd.offsets.MonthBegin(1)
    win = Window(folder, funding, z - DAY, MONTH_DAYS, months.there(funding))
    grid, raw = win.times[np.arange(3, len(win.times), 4)], {}

    def keep(x):
        raw[YEARLY[len(raw)]] = x
        return x
    w = win.world()
    with instead(ft, "_own_year", keep):
        ft.market_columns(w, world.universe(w)["spot"], np.array([len(win.times) - 1]))
    s = pd.Series(raw["market_funding"], grid)
    return s[(s.index >= a) & (s.index < z)]
