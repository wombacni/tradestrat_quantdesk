"""Data: the sister map's daily panel plus open, high, low and volume; half-hour bars with highs and
lows; S&P 500 members 2005 to 2016 for the pre-training.

``fetch(None, end)`` is what ``bench.guard.dev_panel`` calls, ``fetch_large`` what
``bench.guard.side_panel`` calls. All loaders refuse a locked date before a file is opened: small
and mid caps after 2021, the S&P 500 after 2016. Every price is on the total-return level of the
panel, so ratios inside a window hold no split; the level's height is never used.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from tests_x_rs_short_map import data as sister
from tests_x_rs_short_map import measures as ms

from quantdesk import data_version, minute_store, us_panel
from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from .settings import CONFIG, ID

K = sister.K
LockedDates = sister.LockedDates
OHLV = ("open", "high", "low")


def refuse_locked(end, last: str | None = None) -> pd.Timestamp:
    end = sister.refuse_locked(end)
    last = pd.Timestamp(last or CONFIG["dev_end"])
    if end > last:
        raise LockedDates(f"{end.date()} lies after {last.date()}")
    return end


@dataclass
class Bars:
    """Day x stock. ``open`` .. ``close`` on the total-return level, ``volume`` in shares of that
    level (traded dollars over the level: free of splits). ``raw``: the close as traded.
    Half-hours, day x stock x K, on the same level, NaN / 0 where not covered: ``h_close``,
    ``h_high``, ``h_low``, ``h_volume`` (``h_first``: the session's
    first price); ``covered``: the session has enough of them."""

    days: pd.DatetimeIndex
    open: np.ndarray
    high: np.ndarray
    low: np.ndarray
    close: np.ndarray
    volume: np.ndarray
    raw: np.ndarray
    h_first: np.ndarray | None = None
    h_close: np.ndarray | None = None
    h_high: np.ndarray | None = None
    h_low: np.ndarray | None = None
    h_volume: np.ndarray | None = None
    covered: np.ndarray | None = None
    notes: dict = field(default_factory=dict)


def tidy(o, h, lo, c):
    """High and low widened to hold open and close (a replaced close can lie outside); a day
    without a close has no bar; a missing open, high or low takes the close."""
    o, h, lo = (np.where(np.isfinite(x) & (x > 0), x, c) for x in (o, h, lo))
    return o, np.maximum.reduce([o, h, c]), np.minimum.reduce([o, lo, c])


def bars_of(panel: sister.Panel, extra: dict, minutes: dict | None = None) -> Bars:
    pick = {k: extra[k].reindex(index=panel.days, columns=panel.names).to_numpy(dtype=float)
            for k in OHLV}
    c = panel.close
    o, h, lo = tidy(pick["open"], pick["high"], pick["low"], c)
    with np.errstate(invalid="ignore", divide="ignore"):
        volume = np.where(np.isfinite(panel.dollars) & (c > 0), panel.dollars / c, 0.0)
    b = Bars(panel.days, o, h, lo, c, volume, panel.raw)
    return b if minutes is None else with_half_hours(b, panel.names, minutes)


def with_half_hours(b: Bars, names: list, m: dict) -> Bars:
    """Half-hour prices from the scale of the trades to the panel's level: each session times that
    day's level over that day's traded close, so only returns inside a session come from them."""
    rows = pd.DatetimeIndex(m["days"]).get_indexer(b.days)
    cols = pd.Index(m["names"]).get_indexer(names)
    r, c = np.flatnonzero(rows >= 0), np.flatnonzero(cols >= 0)
    shape = (*b.close.shape, K)

    def placed(x, fill):
        out = np.full(shape, fill, dtype=np.float32)
        out[np.ix_(r, c)] = x[np.ix_(rows[r], cols[c])]
        return out

    ends = placed(m["hp"][:, :, 1:], np.nan)
    count = np.zeros(b.close.shape, dtype=int)
    count[np.ix_(r, c)] = m["hn"][np.ix_(rows[r], cols[c])]
    with np.errstate(invalid="ignore", divide="ignore"):
        ratio = ends[:, :, -1] / b.raw
        ok = (ratio >= 0.5) & (ratio <= 2) & (count >= CONFIG["half_hours"]["covered_session"])
        scale = np.where(ok, b.close / b.raw, np.nan)[:, :, None]
    b.covered = ok & np.isfinite(b.close)
    first = np.full(b.close.shape, np.nan)
    first[np.ix_(r, c)] = m["hp"][:, :, 0][np.ix_(rows[r], cols[c])]
    b.h_first = first * scale[:, :, 0]
    b.h_close = (ends * scale).astype(np.float32)
    b.h_high = (placed(m["hh"], np.nan) * scale).astype(np.float32)
    b.h_low = (placed(m["hl"], np.nan) * scale).astype(np.float32)
    # shares of the level, as the daily volume
    with np.errstate(invalid="ignore", divide="ignore"):
        b.h_volume = np.nan_to_num(placed(m["hv"], 0.0) / scale).astype(np.float32)
    return b


# ------------------------------------------------------------------------- small and mid caps
def fetch(start, end) -> dict:
    end = refuse_locked(end)
    for code in CONFIG["data_versions"].values():
        data_version.require(code)
    got = sister.fetch(start, end)
    names = [c for c in got["prices"].columns if c != sister.MARKET]
    p = us_panel.load(sister.CONFIG["universe"], CONFIG["first_signal"], str(end.date()),
                      sister.CONFIG["lookback"], fields=OHLV, verify=False)
    for k in OHLV:
        got["extra"][k] = p.more[k][names].rename_axis("date")
    return got


def cache_dir() -> Path:
    return quant_store.root() / "nl_results" / ID


def cut_highs_lows(bars: pd.DataFrame, days: pd.DatetimeIndex, hp: np.ndarray):
    """(highs, lows), day x K. A half-hour without a bar takes the price carried into it."""
    hh, hl = hp[:, 1:].copy(), hp[:, 1:].copy()
    if bars.empty:
        return hh, hl
    ts = bars.index
    ts = ts.tz_convert("America/New_York") if ts.tz is not None else ts
    minute = ts.hour * 60 + ts.minute - 570
    day = days.get_indexer(ts.tz_localize(None).normalize())
    ok = (minute >= 0) & (minute < 30 * K) & (day >= 0)
    g = pd.DataFrame({"d": day[ok], "k": (minute[ok] // 30).astype(int),
                      "high": bars["high"].to_numpy()[ok], "low": bars["low"].to_numpy()[ok]})
    g = g.groupby(["d", "k"]).agg(high=("high", "max"), low=("low", "min"))
    d, k = (g.index.get_level_values(j).to_numpy() for j in (0, 1))
    hh[d, k], hl[d, k] = g["high"].to_numpy(), g["low"].to_numpy()
    return hh, hl


def build_half_hours(names: list, days: pd.DatetimeIndex, end, say=print) -> None:
    """Cut every stock's minute bars once; the arrays stay in the store (never in git)."""
    end = refuse_locked(end)
    if days[-1] > end:
        raise LockedDates("a day after the end asked for")
    have = set(minute_store.tickers(source="alpaca"))
    shape = (len(days), len(names))
    hp = np.full((*shape, K + 1), np.nan, dtype=np.float32)
    hh, hl = (np.full((*shape, K), np.nan, dtype=np.float32) for _ in range(2))
    hv, hn = np.zeros((*shape, K), dtype=np.float32), np.zeros(shape, dtype=np.int8)
    missing = [n for n in names if n not in have]
    for i, name in enumerate(names):
        if name not in have:
            continue
        bars = minute_store.read_bars(name, str(days[0].date()), str(end.date()),
                                      session="regular", adjusted=False, source="alpaca")
        hp[:, i], hv[:, i], hn[:, i] = sister.cut_half_hours(bars, days)
        hh[:, i], hl[:, i] = cut_highs_lows(bars, days, hp[:, i])
        if i % 200 == 0:
            say(f"  half-hours {i}/{len(names)}")
    cache_dir().mkdir(parents=True, exist_ok=True)
    np.savez(cache_dir() / "half_hours.npz", hp=hp, hv=hv, hn=hn, hh=hh, hl=hl,
             names=np.array(names, dtype=str), days=days.to_numpy(),
             missing=np.array(missing, dtype=str), version=str(CONFIG["minute_version"]))
    say(f"half-hours stored; without minute bars: {len(missing)} of {len(names)}")


def half_hours(end) -> dict:
    end = refuse_locked(end)
    z = np.load(cache_dir() / "half_hours.npz")
    if pd.DatetimeIndex(z["days"])[-1] > end:
        raise LockedDates("the stored half-hours reach past the end asked for")
    if str(z["version"]) != str(CONFIG["minute_version"]):
        raise data_version.DataChanged("the half-hours were cut from another state of the minute "
                                       "archive: run --stage half_hours again")
    return {k: z[k] for k in z.files}


# ------------------------------------------------------------------ S&P 500, 2005 to 2016
def fetch_large(start, end) -> dict:
    """Members of the S&P 500 with a series in the daily store. The companies that disappeared
    are mostly missing there, so nothing is ever measured on this set: it only pre-trains."""
    c = CONFIG["pretrain"]
    end = refuse_locked(end, c["end"])
    data_version.require(CONFIG["data_versions"]["daily"])
    m = quant_store.read_membership()
    m["end"] = pd.to_datetime(m["end"])
    first = pd.Timestamp(c["start"])
    m = m[(m["start"] <= end) & (m["end"].isna() | (m["end"] > first))]
    got = quant_store.read_daily(sorted(set(m["ticker"])), start=str(first - pd.Timedelta(days=200))
                                 [:10], fields=["close", "close_raw", "volume", *OHLV])
    got = {k: v[v.index <= end] for k, v in got.items()}
    days, names = got["close"].index, list(got["close"].columns)
    member = np.zeros(got["close"].shape, dtype=bool)
    at = {n: j for j, n in enumerate(names)}
    for r in m.itertuples():
        if r.ticker in at:
            stop = len(days) if pd.isna(r.end) else days.searchsorted(r.end)
            member[days.searchsorted(r.start): stop, at[r.ticker]] = True
    member = pd.DataFrame(member, index=days, columns=names)
    prices = got.pop("close").rename_axis("date")
    rf = tbill_daily(quant_store.read_rates().loc[:end], days).rename("rf")
    rf.index.name = "date"
    extra = {k: v.reindex(columns=names).rename_axis("date") for k, v in got.items()}
    return {"prices": prices, "rf": rf, "extra": extra | {"member": member.rename_axis("date")}}


def large_of(prices: pd.DataFrame, extra: dict) -> tuple[Bars, np.ndarray]:
    """(bars, eligible) of the pre-training set: member, 63 closes in 64 sessions, traded close of
    the day before at least 5 USD, volume on the day."""
    c = prices.to_numpy(dtype=float)
    pick = {k: extra[k].reindex(index=prices.index, columns=prices.columns).to_numpy()
            for k in (*OHLV, "volume", "close_raw", "member")}
    o, h, lo = tidy(*(pick[k].astype(float) for k in OHLV), c)
    volume = np.nan_to_num(pick["volume"].astype(float))
    e = sister.CONFIG["eligible"]
    enough = (pd.DataFrame(np.isfinite(c)).rolling(e["window"], min_periods=1).sum().to_numpy()
              >= e["closes"])
    raw = pick["close_raw"].astype(float)
    with np.errstate(invalid="ignore"):
        ok = (pick["member"].astype(bool) & enough & np.isfinite(c) & (volume > 0)
              & (ms.lagged(raw, 1) >= CONFIG["pretrain"]["least_price"]))
    ok[: int(prices.index.searchsorted(pd.Timestamp(CONFIG["pretrain"]["start"])))] = False
    return Bars(prices.index, o, h, lo, c, volume, raw), ok


def large_outcome(b: Bars, horizon: int) -> np.ndarray:
    """Close of t+1 to close of t+1+horizon; no value where either is missing."""
    out = np.full(b.close.shape, np.nan)
    n = len(out) - 1 - horizon
    with np.errstate(invalid="ignore", divide="ignore"):
        out[:n] = b.close[1 + horizon:] / b.close[1: n + 1] - 1
    return out
