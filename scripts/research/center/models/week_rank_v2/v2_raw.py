"""Hourly tables of a span of days, cut from the raw files as ``crypto_base/tables.py`` cut those to
2024: the same functions, another span.

    python scripts/research_center.py run -- <python> .../v2_raw.py --prove [--processes 2]

``--prove`` rebuilds 1 October to 31 December 2024 and compares every column with the stored tables.

THE LOCK. A ``Span`` has a limit, midnight after its last day. A limit after 1 January 2025 can only
be made under the entered read (``v2_settings.require_read``). No file whose name says a day on or
after the limit is ever opened, looked at or hashed; the list of names that the download left is
all that is read about it.

A coin is a piece of a symbol. A silence of more than five days starts a new piece, and before 2025
the checked list of token swaps does; both as in the stored tables, from which the pieces before the
span are taken. From 2025 on the plan's rule for jumps cuts further: ``v2_tables.py``, after the
holes are filled.
"""

from __future__ import annotations

import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import v2_settings as v2  # noqa: E402
import wr_inputs as wi  # noqa: E402
import wr_settings as st  # noqa: E402
from crypto_base import costs, tables  # noqa: E402
from crypto_base.settings import CONFIG as BASE  # noqa: E402
from crypto_base.settings import LockedDates  # noqa: E402
from crypto_base.world import day_of  # noqa: E402

ca, swaps = tables.ca, tables.swaps
HOUR, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
WARM = 32                                    # days before a span: the half-spread takes 30
PRICES = ("open", "high", "low", "close")
KEPT = {"spot": (*tables.FIELDS, "hs", "first5_buy", "first5_quote"),
        "um": (*tables.FIELDS, "hs", "funding", *tables.METRICS)}


# ------------------------------------------------------------------------------------ the lock
@dataclass(frozen=True)
class Span:
    """Bars that end after ``since`` and up to ``limit``, both midnights."""

    since: pd.Timestamp
    limit: pd.Timestamp

    def __post_init__(self):
        for x in (self.since, self.limit):
            if x != x.normalize():
                raise ValueError("a span begins and ends at midnight")
        if self.limit > st.LAST:
            v2.require_read()

    def grid(self, minutes: int, warm: int = 0) -> pd.DatetimeIndex:
        return pd.date_range(self.since - warm * DAY + pd.Timedelta(minutes=minutes), self.limit,
                             freq=f"{minutes}min")

    def bytes(self, key: str) -> bytes:
        """A raw file; refuses by its name, before it is touched."""
        if tables.file_day(Path(key).name) >= self.limit:
            raise LockedDates(f"{Path(key).name} lies at or after {self.limit.date()}: not opened")
        return (tables.archive() / "raw" / key).read_bytes()

    def files(self, tier: str, kind: str, interval: str = "", warm: int = 0) -> dict:
        """(market, symbol) -> keys of the files that hold bars of the span, oldest first."""
        first, out = self.since - warm * DAY, {}
        for f in ca.read_files(tables.archive(), tier, [kind]):
            if f["interval"] != interval:
                continue
            a = pd.Timestamp(f["date"] + "-01" if len(f["date"]) == 7 else f["date"])
            z = a + (pd.offsets.MonthBegin(1) if len(f["date"]) == 7 else DAY)
            if a < self.limit and z > first:
                out.setdefault((f["market"], f["symbol"]), []).append((a, f["key"]))
        return {k: [key for _, key in sorted(v)] for k, v in sorted(out.items())}

    def there(self, keys: list[str]) -> list[str]:
        """Of the files before the limit those that lie on the disk."""
        return [k for k in keys if (tables.archive() / "raw" / k).exists()]


def absent(span: Span) -> list[str]:
    """Files of the download's list that hold bars of the span and are not on the disk. A missing
    file would silently end a coin."""
    want = [("A", "klines", "1h", 0), ("A", "fundingRate", "", 0), ("A", "metrics", "", 0),
            ("B", "klines", "5m", WARM)]
    keys = [k for w in want for own in span.files(*w).values() for k in own]
    have = set(span.there(keys))
    return [k for k in keys if k not in have]


# ----------------------------------------------------------------------- what was there before
@dataclass
class Before:
    """The last piece of a symbol in the tables that end at ``since``."""

    name: str
    asset: str
    last: pd.Timestamp                  # end of its last bar with a trade
    close: float


def before(market: str, since: pd.Timestamp) -> tuple[pd.DataFrame, dict[str, Before]]:
    """(stored coins of the market, symbol -> its piece that traded last before ``since``)."""
    c, n = wi.coins(market), int(tables.grid(market, 60).searchsorted(since, side="right"))
    on, close = np.asarray(wi.table(market, "trades")[:, :n]) > 0, wi.table(market, "close")
    out = {}
    for i in np.flatnonzero(on.any(axis=1)):
        last = n - 1 - int(np.argmax(on[i][::-1]))
        r = c.iloc[i]
        old = out.get(r["symbol"])
        when = tables.grid(market, 60)[last]
        if old is None or when > old.last:
            out[r["symbol"]] = Before(r["coin"], r["asset"], when, float(close[i, last]))
    return c, out


def number(name: str) -> int:
    """The number of a piece; 0 for a checked join, whose name is that of the coin alone."""
    return int(name.rsplit("/", 1)[1]) if "/" in name else 0


# ------------------------------------------------------------------------------- hourly bars
def pieces(f: pd.DataFrame, old: Before | None, cases: list[dict], cfg: dict
           ) -> list[tuple[str, str, pd.DataFrame]]:
    """[(coin, asset, its bars)] of one symbol's series ``f`` inside the span. Numbers go on from
    the piece before."""
    f = f[f["trades"] > 0].sort_values("bar_end")
    when = f["bar_end"].reset_index(drop=True)
    last = when.shift(1)
    if old is not None:
        last[0] = old.last
    cut = (when - last) > cfg["gap_days"] * DAY
    for c in cases:
        cut |= when == pd.Timestamp(c["back"])
    seg = cut.cumsum() + (0 if old is None else number(old.name))
    symbol, out = str(f["symbol"].iloc[0]), []
    base = f["asset"].str.split("#").str[0].to_numpy()
    for (asset, s), g in f.groupby([base, seg.to_numpy()], sort=False):
        name = tables.coin_name(symbol, asset, int(s), cfg)
        if "/" not in name:
            g = g.assign(**{c: g[c] / g["units_per_asset"] for c in PRICES})
        out.append((name, asset, g))
    return out


def one_symbol(job) -> list:
    span, market, symbol, keys, old, cases, cfg = job
    keys = span.there(keys)
    if not keys:
        return []
    f = ca.build_series([span.bytes(k) for k in keys], market, symbol, "1h", cfg)
    if f.empty:
        return []
    f = f[(f["bar_end"] > span.since) & (f["bar_end"] <= span.limit)]
    if not (f["trades"] > 0).any():
        return []
    times = span.grid(60)
    return [(n, a, symbol, str(g["bar_end"].iloc[0]), tables.bar_rows(g, times))
            for n, a, g in pieces(f, old, cases, cfg)]


@dataclass
class Tables:
    """Hourly tables of a span, coin x hour. ``coins``: coin, asset, symbol, first bar."""

    span: Span
    market: str
    coins: pd.DataFrame
    data: dict = field(default_factory=dict)

    def rows(self, names) -> np.ndarray:
        return pd.Series(np.arange(len(self.coins)), self.coins["coin"])[list(names)].to_numpy()


def bars(span: Span, market: str, processes: int) -> Tables:
    """Bars and, for perpetuals, funding. All stored coins stay in the table, also silent ones."""
    cfg, (stored, last) = ca.load_config(), before(market, span.since)
    cases = [c for c in swaps.config()["cases"] if c["market"] == market]
    files = {s: k for (m, s), k in span.files("A", "klines", "1h").items() if m == market}
    jobs = [(span, market, s, k, last.get(s), [c for c in cases if last.get(s) is not None
                                               and c["coin"] == last[s].name], cfg)
            for s, k in files.items()]
    rows = {}
    for got in work(one_symbol, jobs, processes):
        for name, asset, symbol, first, t in got:
            if name in rows:                                  # the later symbol of a checked join
                live = t["trades"] > 0
                for k, v in t.items():
                    rows[name][3][k][live] = v[live]
            else:
                rows[name] = (asset, symbol, first, t)
    rows = {k: v for k, v in tables.without_copies(rows).items()
            if v[0] not in tables.NOT_COINS}
    known = stored.set_index("coin")
    new = [{"market": market, "coin": n, "asset": a, "symbol": s, "first": f}
           for n, (a, s, f, _) in sorted(rows.items()) if n not in known.index]
    coins = pd.concat([stored, pd.DataFrame(new, columns=stored.columns)], ignore_index=True)
    out = Tables(span, market, coins)
    hours = len(span.grid(60))
    for k in tables.FIELDS:
        x = np.full((len(coins), hours), np.nan if k in PRICES else 0.0, dtype=np.float32)
        for i, n in enumerate(coins["coin"]):
            if n in rows:
                x[i] = rows[n][3][k]
        out.data[k] = x
    if market == "um":
        out.data["funding"] = funding(span, coins, out.data["trades"], len(stored))
    return out


def funding(span: Span, coins: pd.DataFrame, trades: np.ndarray, stored: int) -> np.ndarray:
    """The rate of a symbol at its stamps, for each of its pieces; nothing before a new one's first
    trade (a stored one had its first trade before)."""
    files, times = span.files("A", "fundingRate"), span.grid(60)
    out, had = np.zeros(trades.shape, dtype=np.float32), wi.table("um", "trades")
    n = int(tables.grid("um", 60).searchsorted(span.since, side="right"))
    for i, symbol in enumerate(coins["symbol"]):
        keys = span.there(files.get(("um", symbol), []))
        if keys:
            t = pd.concat([ca.read_zip_csv(span.bytes(k)) for k in keys], ignore_index=True)
            stamp = ca.to_utc(t["calc_time"]).dt.round("1h")
            rate = t["last_funding_rate"].groupby(stamp.to_numpy()).last()
            out[i] = tables.place(times, rate.index, rate.to_numpy(), 0.0)
        if i >= stored or not (np.asarray(had[i, :n]) > 0).any():
            on = trades[i] > 0
            out[i, : int(np.argmax(on)) if on.any() else len(on)] = 0.0
    return out


# --------------------------------------------------------------- from the bars of five minutes
def five_minutes(job) -> list[tuple]:
    """For each wanted piece of a symbol: half-spread by hour, dollars of the first five minutes of
    each quarter of an hour (bought by takers, all), and whether a bar traded."""
    span, market, symbol, keys, lives, cfg = job
    keys = span.there(keys)
    if not keys:
        return []
    f = ca.build_series([span.bytes(k) for k in keys], market, symbol, "5m", cfg)
    times, out, cut = span.grid(5, WARM), [], WARM * 24
    for name, first, last in lives:
        g = f[(f["bar_end"] > first) & (f["bar_end"] <= last)]
        t = tables.bar_rows(g, times)
        live = g[g["trades"] > 0]
        gap = costs.bar_gap(*(live[k].to_numpy() for k in (
            "volume", "quote_volume", "taker_buy_base", "taker_buy_quote", "close")))
        gap = tables.place(times, live["bar_end"], gap, np.nan)
        day = costs.day_values(gap, *(t[k] for k in PRICES)).astype(np.float32)
        recent = costs.last_bars(gap[:, None])[11::12]
        hs = costs.charged(day[:, None], recent, day_of(np.arange(len(times) // 12), 60))[:, 0]
        first5 = [t[k].reshape(-1, 12)[:, ::3].sum(axis=1)[cut:] for k in ("buy", "quote")]
        out.append((name, hs[cut:], *first5, t["trades"][12 * cut:] > 0))
    return out


def lives(t: Tables, names) -> dict[str, list]:
    """symbol -> [(coin, hour before its first bar, its last bar)], also bars before the span."""
    n = int(tables.grid(t.market, 60).searchsorted(t.span.since, side="right"))
    old, grid = wi.table(t.market, "trades"), tables.grid(t.market, 60)[:n].append(t.span.grid(60))
    out = {}
    for name, i in zip(names, t.rows(names), strict=True):
        own = np.asarray(old[i, :n]) > 0 if i < len(old) else np.zeros(n, dtype=bool)
        on = np.flatnonzero(np.r_[own, t.data["trades"][i] > 0])
        if len(on):
            out.setdefault(t.coins["symbol"][i], []).append(
                (name, grid[on[0]] - HOUR, grid[on[-1]]))
    return out


def fine(t: Tables, names, processes: int) -> None:
    """Half-spreads and, for spot, the first five minutes of the quarters. ``names``: the coins that
    get them; the others have no spread and are never eligible."""
    cfg = ca.load_config()
    files = {s: k for (m, s), k in t.span.files("B", "klines", "5m", WARM).items()
             if m == t.market}
    jobs = [(t.span, t.market, s, files.get(s, []), v, cfg) for s, v in sorted(
        lives(t, names).items())]
    shape = t.data["close"].shape
    # the stored tables have the floor, and no gap, where a coin with 5-minute bars has no estimate
    # (it did not trade for a month); no coin that trades is touched by it
    floor = np.float32(costs.HS["floor_bps"] / 1e4)
    hs = np.full(shape, np.nan, dtype=np.float32)
    hs[t.rows(names)] = floor
    first5 = [np.zeros(shape, dtype=np.float32) for _ in range(2)]
    bitcoin = None
    for got in work(five_minutes, jobs, processes):
        for name, h, buy, quote, on in got:
            i = int(t.rows([name])[0])
            hs[i] = np.where(np.isfinite(h), h, floor)
            first5[0][i], first5[1][i] = buy, quote
            if t.coins["asset"][i] == BASE["bitcoin"]:
                bitcoin = on if bitcoin is None else bitcoin | on
    t.data["hs"] = hs
    if t.market == "spot":
        t.data["first5_buy"], t.data["first5_quote"] = first5
        still = tables.standstill(bitcoin)                    # the exchange stood still
        t.data["still"] = still.reshape(-1, 12).any(axis=1)


# ------------------------------------------------------------------------------- positioning
def positions(job) -> tuple:
    span, i, keys = job
    keys = span.there(keys)
    if not keys:
        return i, None
    t = pd.concat([ca.read_zip_csv(span.bytes(k)) for k in keys], ignore_index=True)
    t = t.assign(stamp=pd.to_datetime(t["create_time"])).drop_duplicates("stamp").sort_values(
        "stamp")
    times = span.grid(5, 1)
    return i, {n: tables.held(times, t["stamp"], pd.to_numeric(
        t[c], errors="coerce").to_numpy())[11::12][24:] for n, c in tables.METRICS.items()}


def positioning(t: Tables, names, processes: int) -> None:
    files, shape = t.span.files("A", "metrics", "", 2), t.data["close"].shape
    for k in tables.METRICS:
        t.data[k] = np.full(shape, np.nan, dtype=np.float32)
    jobs = [(t.span, int(i), files.get(("um", t.coins["symbol"][i]), [])) for i in t.rows(names)]
    for i, got in work(positions, jobs, processes):
        for k, v in (got or {}).items():
            t.data[k][i] = v


def work(make, jobs: list, processes: int):
    if processes < 2:
        yield from map(make, jobs)
        return
    with ProcessPoolExecutor(processes) as pool:
        yield from pool.map(make, jobs, chunksize=2)


# --------------------------------------------------------------------------------- the proof
def cut(since, limit, processes: int = 2, names=None, say=print, between=None
        ) -> dict[str, Tables]:
    """All tables of a span. ``names(market, tables)``: the coins that get 5-minute values.
    ``between(tables)``: what is done to the hourly bars before (holes, jumps)."""
    span, names = Span(pd.Timestamp(since), pd.Timestamp(limit)), names or stored_names
    out = {}
    for market in ("spot", "um"):
        out[market] = bars(span, market, processes)
        say(f"{market}: hourly bars, {len(out[market].coins)} coins")
    if between is not None:
        between(out)
    own = names(out)
    for market, t in out.items():
        fine(t, own[market], processes)
        say(f"{market}: bars of five minutes, {len(own[market])} coins")
    positioning(out["um"], own["um"], processes)
    say("um: positioning")
    return out


def stored_names(_) -> dict[str, list[str]]:
    """The coins that have 5-minute bars in the stored tables."""
    return {m: tables.fine_coins(m) for m in ("spot", "um")}


def stored_columns(market: str, a: int, z: int, names=None) -> dict[str, np.ndarray]:
    """The stored tables of the hours a to z - 1, in the columns of :class:`Tables`. ``names``: only
    these."""
    names = (*KEPT[market], *(("still",) if market == "spot" else ())) if names is None else names
    n, own = len(wi.coins(market)), {c: i for i, c in enumerate(wi.coins(market)["coin"])}
    at, keep = [own[c] for c in tables.fine_coins(market)], {}

    def of(name):
        return np.load(wi.folder() / f"{market}_5" / f"{name}.npy", mmap_mode="r")
    for k in names:
        if k in tables.METRICS:
            keep[k] = np.full((n, z - a), np.nan, dtype=np.float32)
            keep[k][at] = of(k)[:, 12 * a + 11:12 * z:12]
        elif k.startswith("first5_"):
            keep[k] = np.zeros((n, z - a), dtype=np.float32)
            for b in range(a, z, 24 * 90):                    # in pieces, for the memory
                e = min(b + 24 * 90, z)
                bars_ = np.nan_to_num(of(k[7:])[:, 12 * b:12 * e]).reshape(len(at), -1, 12)
                keep[k][at, b - a:e - a] = bars_[:, :, ::3].sum(axis=2)
        elif k == "still":
            keep[k] = np.array(of("still")[12 * a:12 * z]).reshape(-1, 12).any(axis=1)
        else:
            keep[k] = np.array(wi.table(market, k)[:, a:z])
    return keep


def compare(got: dict[str, Tables]) -> pd.DataFrame:
    """Cells of each column that are not equal, to the last bit, to the stored tables."""
    out = []
    for market, t in got.items():
        grid = tables.grid(market, 60)
        a, z = (int(grid.searchsorted(x, side="right")) for x in (t.span.since, t.span.limit))
        old = stored_columns(market, a, z)
        more = len(t.coins) - len(wi.coins(market))
        for k, x in t.data.items():
            y = old[k]
            x = x if x.ndim == 1 else x[: len(y)]
            same = (x == y) | ((x != x) & (y != y))
            out.append({"market": market, "column": k, "cells": y.size,
                        "with_a_value": int((np.nan_to_num(y) != 0).sum()),
                        "different": int((~same).sum()), "coins_not_stored": more})
    return pd.DataFrame(out)


def prove(processes: int, say) -> pd.DataFrame:
    a, z = v2.config()["read"]["rebuild_first"]
    got = cut(a, pd.Timestamp(z) + DAY, processes, say=say)
    return compare(got)


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--prove", action="store_true", required=True)
    ap.add_argument("--processes", type=int, default=2)
    a, began = ap.parse_args(), time.time()
    st.quiet()

    def say(text):
        print(f"{time.time() - began:5.0f} s  {st.memory()[1]:.1f} GB  {text}", flush=True)
    t = prove(a.processes, say)
    print(t.to_string(index=False))
    bad = int(t["different"].sum() + t["coins_not_stored"].sum())
    print("every column equals the stored tables" if not bad else f"{bad} DIFFERENT")
    sys.exit(int(bad > 0))


if __name__ == "__main__":
    st.give_memory_back()
    main()
