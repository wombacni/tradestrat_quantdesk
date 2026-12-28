"""Steps 0 to 5 of the plan: which perpetuals each decision buys and sells.

The stored tables are coin x hour. They are opened as maps of the file and only the columns that a
step needs are copied. Volatility, beta and eligibility come from ``make_grid`` of ``crypto_models``
on a world without highs, lows and taker volume, which that function never reads. No figure about
what happened after a decision is made here; the outcomes of the plan's checks are in wr_figures.py.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
import wr_settings as st
from crypto_base import readings as rd
from crypto_base import tables
from crypto_base.settings import CONFIG as BASE
from crypto_base.world import Bars, World
from tests_crypto_models import evaluate as ev
from tests_crypto_models import features as ft
from wr_engine import Market, Order

HOUR = pd.Timedelta(hours=1)
UM = ("open", "high", "low", "close", "quote", "trades", "hs", "funding")
FILLED = ("open", "high", "low", "close", "trades", "hs")
# far enough back for the longest window before 2022: 90 days of classes, and 60 of beta over coins
# that need 30 to be eligible
SINCE = pd.Timestamp("2021-06-01")


# ------------------------------------------------------------------------------- the tables
def folder():
    return st.store() / st.config()["tables"]


def coins(market: str) -> pd.DataFrame:
    c = tables.coin_table()
    return c[c["market"] == market].reset_index(drop=True)


def table(market: str, name: str, mode: str = "r") -> np.ndarray:
    """Coin x hour. Mode "c": changes stay in memory and never reach the file."""
    x = np.load(folder() / f"{market}_60" / f"{name}.npy", mmap_mode=mode)
    times = tables.grid(market, 60)
    if x.shape[1] != len(times):
        raise st.LateRow(f"{market} {name}: {x.shape[1]} hours, the grid has {len(times)}")
    st.refuse_late(times[-1:], f"{market} {name}")
    return x


@dataclass
class Hole:
    """One span without bars: its rows in the perpetual tables, the contracts, their spot coins."""

    rows: slice
    contracts: np.ndarray
    mates: np.ndarray                   # rows of the spot tables
    shift: int                          # hours by which the spot tables start earlier


def holes(cfg: dict) -> list[Hole]:
    """Contracts silent through a whole span of the settings that traded in the hour before it,
    while the coin traded on spot in every hour."""
    um, spot = coins("um"), coins("spot")
    t, on, on_spot = tables.grid("um", 60), table("um", "trades"), table("spot", "trades")
    shift = on_spot.shape[1] - on.shape[1]
    out = []
    for h in cfg["holes"]:
        a = t.get_loc(pd.Timestamp(h["start"]))
        s = slice(a, a + h["hours"])
        now = np.nan_to_num(on[:, a - 1:s.stop])
        silent = (now[:, 0] > 0) & ~(now[:, 1:] > 0).any(axis=1)
        whole = (np.nan_to_num(on_spot[:, shift + a - 1:shift + s.stop]) > 0).all(axis=1)
        pairs = [(k, j[0]) for k in np.flatnonzero(silent)
                 if len(j := np.flatnonzero(whole & (spot["asset"] == um["asset"][k]).to_numpy()))]
        k, j = np.array(pairs, dtype=int).reshape(-1, 2).T
        out.append(Hole(s, k, j, shift))
    return out


def filled(cfg: dict) -> dict[str, np.ndarray]:
    """The perpetual tables with step 0: prices of the spot bar times the ratio of the last common
    hour, the last half-spread, and the hours count as traded. Volume and funding stay."""
    out = {k: table("um", k, "c" if k in FILLED else "r") for k in UM}
    spot = {k: table("spot", k) for k in ("open", "high", "low", "close")}
    for h in holes(cfg):
        a, z = h.rows.start, h.rows.stop
        ratio = out["close"][h.contracts, a - 1].astype(float) / spot["close"][
            h.mates, h.shift + a - 1]
        for k, x in spot.items():
            out[k][h.contracts, a:z] = x[h.mates, h.shift + a:h.shift + z] * ratio[:, None]
        out["trades"][h.contracts, a:z] = 1
        out["hs"][h.contracts, a:z] = out["hs"][h.contracts, a - 1][:, None]
    return out


def unfilled() -> dict[str, np.ndarray]:
    return {k: table("um", k) for k in UM}


def market(t: dict[str, np.ndarray], start) -> Market:
    """What the engine reads, from ``start`` on. The mark carries the last close; a coin that is
    silent for a month before ``start`` has none."""
    times = tables.grid("um", 60)
    at, back = int(times.searchsorted(pd.Timestamp(start))), 720
    from_ = max(at - back, 0)

    def cut(k):
        return np.ascontiguousarray(t[k][:, at:].T)
    close = pd.DataFrame(np.asarray(t["close"][:, from_:]).T)
    mark = close.ffill().to_numpy()[at - from_:].copy()
    return Market(times[at:], list(coins("um")["coin"]), cut("open"), cut("high"), cut("low"), mark,
                  np.nan_to_num(cut("trades")) > 0, cut("hs"), np.nan_to_num(cut("funding")))


# ------------------------------------------------------------------- the world of crypto_models
def bars(name: str, t: dict, rows: np.ndarray | None, codes: dict) -> Bars:
    """Hourly bars from ``SINCE`` with the columns ``make_grid`` reads; highs, lows and taker volume
    are empty."""
    c, times = coins(name), tables.grid(name, 60)
    rows = np.arange(len(c)) if rows is None else rows
    c, at = c.iloc[rows], int(times.searchsorted(SINCE, side="right"))

    def cut(k):
        return np.ascontiguousarray(t[k][:, at:][rows].T)
    own = {k: cut(k) for k in ("open", "close", "quote", "trades", "hs")}
    empty = np.broadcast_to(np.float32(np.nan), own["close"].shape)
    zero = np.broadcast_to(np.float32(0), own["close"].shape)
    return Bars(name, 60, times[at:], list(c["coin"]), np.array(
        [codes[a] for a in c["asset"]]), high=empty, low=empty, buy=zero, **own,
        funding=cut("funding") if "funding" in t else None)


def world(names: list, um: dict) -> World:
    """``names``: the spot coins of the forecast file, in its order. ``um``: perpetual tables."""
    c = tables.coin_table()
    assets = sorted(c["asset"].unique())
    codes = {a: i for i, a in enumerate(assets)}
    at = pd.Series(np.arange(len(coins("spot"))), index=coins("spot")["coin"])
    spot = bars("spot", {k: table("spot", k) for k in ("open", "close", "quote", "trades", "hs")},
                at[list(names)].to_numpy(), codes)
    still = np.load(folder() / "spot_5" / "still.npy", mmap_mode="r")
    spot.outage = np.array(still).reshape(-1, 12).any(axis=1)[-len(spot.times):]
    return World(spot, bars("um", um, None, codes), assets, made_up=False)


# -------------------------------------------------------------------------------- steps 1 to 4
@dataclass
class Steps:
    """Decisions x spot coins, all decisions of the six hours that the forecast file has.

    ``use``: step 1. ``rank[schedule][model]``: ranks of the forecasts. ``pick``: number of the
    perpetual, -1 without one. ``step4``: coins that may be traded. ``cls``: size class."""

    times: pd.DatetimeIndex
    rows: np.ndarray                    # of the perpetual tables, the bar that ends at the decision
    names: list
    use: np.ndarray
    rank: dict
    grid: ft.Grid
    pick: np.ndarray
    step4: np.ndarray
    cls: np.ndarray
    volume: np.ndarray                  # median daily dollar volume of the perpetual, 30 days

    def mix(self, schedule: str, models=("M0", "M1", "M2")) -> np.ndarray:
        """Step 2: the mean of the ranks."""
        return np.mean([self.rank[schedule][m] for m in models], axis=0)

    def usual(self, use: np.ndarray) -> list[np.ndarray]:
        return ev.usual_takes(self.grid, np.arange(len(self.times)), use)

    def score(self, z: np.ndarray, use: np.ndarray | None = None, more=()) -> np.ndarray:
        """Step 3 over the coins ``use`` (step 1 unless said): one table of all decisions."""
        use = self.use if use is None else use
        return ev.neutral(z, use, [*self.usual(use), *more]).astype(np.float32)

    def largest(self, n: int) -> np.ndarray:
        """Of the coins of step 4 the ``n`` with the highest dollar volume of the perpetual."""
        v = np.where(self.step4, self.volume, -1.0)
        order = np.argsort(np.argsort(-v, axis=1, kind="stable"), axis=1, kind="stable")
        return self.step4 & (order < n)


def forecasts(cfg: dict) -> tuple[dict, pd.DatetimeIndex, list]:
    """(schedule -> model -> decisions x coins, 168 hours; the decisions; the coins)."""
    f = np.load(st.store() / cfg["forecasts"])
    times = st.refuse_late(f["times"], "forecasts")
    first = int(times.searchsorted(pd.Timestamp("2022-01-01")))
    keep = f["m"] >= first
    m, i = f["m"][keep] - first, f["i"][keep]
    out = {}
    for schedule in cfg["fits"].values():
        for model in cfg["models"]:
            z = np.full((len(times) - first, len(f["names"])), np.nan, dtype=np.float32)
            z[m, i] = f[f"{schedule} {model}"][keep][:, 2]
            out.setdefault(schedule, {})[model] = z
    return out, times[first:], [str(x) for x in f["names"]]


def picked(w: World, rows: np.ndarray) -> np.ndarray:
    """Number of the perpetual of each coin at each decision: the first in the table that traded in
    the 24 hours before; -1 without one."""
    p = ft.Perp(w, rows)
    own = p.at(lambda r: np.broadcast_to(np.arange(p.b.n, dtype=float), (len(r), p.b.n)))
    return np.where(np.isfinite(own), own, -1).astype(int)


def at_pick(x: np.ndarray, pick: np.ndarray, rows: np.ndarray | None = None) -> np.ndarray:
    """Values of the picked perpetuals. ``x``: coin x hour with ``rows``, else decision x coin."""
    out = np.full(pick.shape, np.nan)
    d, j = np.nonzero(pick >= 0)
    out[d, j] = x[pick[d, j], rows[d]] if rows is not None else x[d, pick[d, j]]
    return out


def median_volume(quote: np.ndarray, rows: np.ndarray, days: int = 30) -> np.ndarray:
    """Decision x perpetual: median over the last ``days`` spans of 24 hours that end at the
    decision; a span without trades counts as zero."""
    total = np.cumsum(np.nan_to_num(quote), axis=1, dtype=float)
    out = np.empty((len(rows), len(total)), dtype=np.float32)
    for a in range(0, len(rows), 256):                       # in pieces, for the memory
        r = rows[a:a + 256]
        ends = r[:, None] - 24 * np.arange(days + 1)
        out[a:a + 256] = np.median(-np.diff(total[:, ends], axis=2), axis=2).T
    return out


def steps(cfg: dict, um: dict, until=None) -> Steps:
    """Steps 1, 2 and 4 on the given perpetual tables. The coins with a forecast must be those the
    tables call eligible. ``until``: for the look-ahead test, only up to this moment."""
    z, times, names = forecasts(cfg)
    w = world(names, um)
    g = ft.make_grid(w, start="2022-01-01", end="2024-12-31")
    if not g.times.equals(times):
        raise RuntimeError("the decisions of the forecast file are not those of the tables")
    first = next(iter(z.values()))
    use = np.logical_and.reduce([np.isfinite(v) for own in z.values() for v in own.values()])
    some = np.logical_or.reduce([np.isfinite(v) for v in first.values()])
    n = len(times) if until is None else int(times.searchsorted(pd.Timestamp(until), side="right"))
    if not (np.array_equal(use, some) and np.array_equal(use[:n], g.use[:n])):
        raise RuntimeError(f"eligibility of the forecast file ({int(use.sum())}) is not that of "
                           f"the tables ({int(g.use.sum())})")
    rank = {s: {m: ft.ranks(v, use) for m, v in own.items()} for s, own in z.items()}
    rows = g.rows + len(tables.grid("um", 60)) - len(w.um.times)       # in the stored tables
    pick = np.where(use, picked(w, g.rows), -1)
    spread = at_pick(um["hs"], pick, rows)
    step4 = use & (pick >= 0) & np.isfinite(spread)
    volume = at_pick(median_volume(um["quote"], rows), pick)
    for x in (g.f, g.e1, g.eb, g.e_vol, w.spot._cache, w.um._cache):       # not needed again
        x.clear()
    return Steps(times, rows, names, use, rank, g, pick, step4, g.cls, volume)


# -------------------------------------------------------------------------------------- step 5
def fifths(score: np.ndarray, use: np.ndarray, cfg: dict) -> tuple[np.ndarray, np.ndarray]:
    """(best, worst) fifth of the coins ``use``; nothing with fewer than 20."""
    if (cfg["groups"], cfg["least_coins"]) != (BASE["groups"]["share"], BASE["groups"]["least"]):
        raise ValueError("the settings of the plan are not those of crypto_base")
    return rd.outer(np.where(use, score, np.nan), use)


def orders(s: Steps, top: np.ndarray, low: np.ndarray, m: Market, hours) -> list[Order]:
    """One order for each decision of the ``hours``, on rows of ``m``."""
    shift = int(tables.grid("um", 60).searchsorted(m.times[0]))
    keep = np.isin(s.times.hour, list(hours))
    out = []
    for d in np.flatnonzero(keep):
        a, b = s.pick[d, top[d]], s.pick[d, low[d]]
        if len(np.unique(np.r_[a, b])) != len(a) + len(b):
            raise RuntimeError(f"one perpetual twice at {s.times[d]}")
        out.append(Order(int(s.rows[d]) - shift, a, b))
    return out


def counts(s: Steps, top: np.ndarray, low: np.ndarray) -> pd.DataFrame:
    """Numbers of coins by year; nothing here is a return."""
    y = s.times.year
    twice = [int((np.bincount(p[u]) > 1).sum()) if u.any() else 0
             for p, u in zip(s.pick, s.step4, strict=True)]
    t = pd.DataFrame({"decisions": 1, "step 1": s.use.sum(1), "step 4": s.step4.sum(1),
                      "a side": top.sum(1), "empty": top.sum(1) == 0, "same perpetual twice": twice,
                      "largest 60": s.largest(60).sum(1)})
    return t.groupby(np.asarray(y)).agg({"decisions": "sum", "step 1": ["mean", "min"],
                                         "step 4": ["mean", "min"], "a side": ["mean", "min"],
                                         "empty": "sum", "same perpetual twice": "sum",
                                         "largest 60": "mean"})
