"""Loaders for the dataset ``ext/crypto`` (Bitstamp and Kraken bars, listing, fees).

The Binance download was cancelled unfinished on 2026-12-22: there are no Binance tables, its
raw files are unchecked, and the Binance loaders (bars, funding) raise.

Timing, the point that matters. All three exchanges stamp a bar with its OPENING time (UTC).
The daily loader returns rows dated by the UTC day that has ENDED: row d covers 00:00 to 24:00
UTC of day d, its close is the last trade before 00:00 UTC of d+1 (column ``available``). A rule
that uses row d may trade at the earliest at the close of row d+1 (``lag=1``) or at a price seen
after ``available``. Never merge row d with anything timed before d+1 00:00 UTC, which includes
the US stock close of day d (20:00 or 21:00 UTC).

No source is spliced with another: one call returns one exchange. Days without any trade are
absent (never forward-filled here). See docs/research/next-level/data/crypto.md.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import read_clean  # noqa: E402

DS = "crypto"
SOURCES = ("bitstamp", "kraken", "binance")
NY = "America/New_York"
KRAKEN_CODE = {"BTC": "XBT", "DOGE": "XDG"}
_DAILY = ["open", "high", "low", "close", "volume", "dollar_volume", "hours_traded", "bar_end",
          "available"]


def _check(source: str) -> None:
    if source not in SOURCES:
        raise ValueError(f"source must be one of {SOURCES}")


def _binance_table(name: str) -> pd.DataFrame:
    try:
        return read_clean(DS, name)
    except FileNotFoundError as exc:
        raise FileNotFoundError(
            f"no Binance table clean/{name}.parquet: the Binance download was cancelled on "
            "2026-12-22, its partial raw files are unchecked and must not be used; see "
            "docs/research/next-level/data/crypto.md") from exc


def load_crypto_daily(coin: str, source: str = "bitstamp", *, keep_empty: bool = False
                      ) -> pd.DataFrame:
    """Daily bars of ``coin`` against USD (Binance: against USDT, not dollars).

    Index ``date``: the UTC day the bar covers (tz-naive). Prices are quote units per coin,
    ``volume`` is in coins, ``dollar_volume`` in quote units (Bitstamp and Kraken: sum over the
    hours of volume times typical price, an approximation). ``available`` (UTC) is 00:00 of the
    next day: nothing in the row may be used before it. ``keep_empty`` keeps Bitstamp's
    zero-volume bars (they repeat the previous close).
    """
    _check(source)
    coin = coin.upper()
    if source == "binance":
        d = _binance_table("binance_daily")
        d = d[d["coin"] == coin].rename(columns={"quote_volume": "dollar_volume"})
        d["hours_traded"] = np.nan
    else:
        d = read_clean(DS, f"{source}_daily")
        d = d[d["coin"] == coin]
    if d.empty:
        raise KeyError(f"no {source} daily bars for {coin}")
    if not keep_empty:
        d = d[d["volume"] > 0]
    out = d.set_index("date")[_DAILY].sort_index()
    out.index = pd.DatetimeIndex(out.index, name="date")
    return out


def load_crypto_hourly(coin: str, source: str = "bitstamp", *, keep_empty: bool = False
                       ) -> pd.DataFrame:
    """Hourly bars, indexed by ``bar_end`` (UTC), the moment the close is known.

    Columns ``bar_start open high low close volume``. Kraken: the hourly history has no bars
    from 2026-10-01 until about 30 days before retrieval (the public API keeps only 720 bars
    and the archive ends with the third quarter).
    """
    _check(source)
    coin = coin.upper()
    if source == "binance":
        d = _binance_table(f"binance_hourly/{coin}USDT")
    elif source == "kraken":
        d = read_clean(DS, f"kraken_hourly/{KRAKEN_CODE.get(coin, coin)}USD")
    else:
        d = read_clean(DS, "bitstamp_hourly")
        d = d[d["coin"] == coin]
    if d.empty:
        raise KeyError(f"no {source} hourly bars for {coin}")
    if not keep_empty:
        d = d[d["volume"] > 0]
    cols = ["bar_start", "open", "high", "low", "close", "volume"]
    return d.set_index("bar_end")[cols].sort_index()


def price_at_ny_close(hourly: pd.DataFrame, start=None, end=None, max_age_hours: float = 6.0
                      ) -> pd.DataFrame:
    """Price at 16:00 New York time from bars indexed by ``bar_end`` (UTC), traded bars only.

    For each calendar date d (weekends included): ``time`` = 16:00 New York on d in UTC (20:00
    in summer, 21:00 in winter), ``price`` = close of the last traded hour that ended by then,
    ``age_hours`` = how old that hour is. Older than ``max_age_hours`` gives NaN.
    """
    h = hourly[hourly["volume"] > 0].sort_index()
    ends = h.index.tz_convert("UTC")
    first = pd.Timestamp(start) if start is not None else ends[0].tz_convert(NY).tz_localize(None)
    last = pd.Timestamp(end) if end is not None else ends[-1].tz_convert(NY).tz_localize(None)
    days = pd.date_range(first.normalize(), last.normalize(), freq="D", name="date")
    target = (days + pd.Timedelta(hours=16)).tz_localize(NY).tz_convert("UTC")
    pos = ends.searchsorted(target, side="right") - 1
    ok = pos >= 0
    age = np.full(len(days), np.nan)
    age[ok] = (target[ok] - ends[pos[ok]]).total_seconds() / 3600
    price = np.where(ok, h["close"].to_numpy("float64")[np.clip(pos, 0, None)], np.nan)
    price[~(age <= max_age_hours)] = np.nan
    out = pd.DataFrame({"price": price, "time": target, "age_hours": age}, index=days)
    # a date whose 16:00 lies after the last bar has not been observed
    return out[out["time"] <= ends[-1]]


def ny_close(coin: str, source: str = "bitstamp", start=None, end=None,
             max_age_hours: float = 6.0) -> pd.DataFrame:
    """:func:`price_at_ny_close` for one coin and source. This is the live fill time.

    A signal from daily row d is known at d+1 00:00 UTC (19:00 or 20:00 New York on day d), so
    the first New York close after it is the one of date d+1.
    """
    return price_at_ny_close(load_crypto_hourly(coin, source), start, end, max_age_hours)


def load_crypto_listing(exchange: str | None = None, kind: str | None = "coin") -> pd.DataFrame:
    """First and last daily bar of every USD (Binance: USDT) pair, with a ``delisted`` flag.

    ``delisted``: Binance, no bar on 2026-11-30 (last complete monthly file); Kraken and
    Bitstamp, no trade in the 14 days before 2026-12-22. ``status_now`` (Kraken only): online,
    cancel_only, post_only or not listed. ``kind``: coin, stablecoin, fiat, leveraged_token,
    tokenized (Binance tickers ending in B first listed from June 2026: tokens on shares and
    funds, told apart by name only); None returns all. The Binance rows are a listing only,
    unchecked, from the cancelled download: do not use them for research. A delisted flag says
    nothing about why, and a symbol can have been reused (see the data sheet).
    """
    t = read_clean(DS, "listing")
    if exchange:
        t = t[t["exchange"] == exchange]
    if kind:
        t = t[t["kind"] == kind]
    return t.reset_index(drop=True)


def load_funding(symbol: str) -> pd.DataFrame:
    """Funding rates of a Binance USD-M perpetual, e.g. ``BTCUSDT``.

    Index ``time`` (UTC): when the rate was charged; it may not be used before that. ``rate`` is
    a decimal per interval of ``interval_hours`` hours (longs pay shorts when positive). The
    interval differs between symbols and changes over time, so do not annualise with a constant.
    """
    d = _binance_table("funding")
    d = d[d["symbol"] == symbol.upper()]
    if d.empty:
        raise KeyError(f"no funding rates for {symbol}")
    return d.set_index("time")[["rate", "interval_hours"]].sort_index()


# Alpaca, read on 2026-12-22 from docs.alpaca.markets and alpaca.markets/support (no account).
ALPACA_FEE_TIERS = [  # 30-day crypto volume from (USD), maker, taker
    (0, 0.0015, 0.0025), (100_000, 0.0012, 0.0022), (500_000, 0.0010, 0.0020),
    (1_000_000, 0.0008, 0.0018), (10_000_000, 0.0005, 0.0015), (25_000_000, 0.0002, 0.0013),
    (50_000_000, 0.0002, 0.0012), (100_000_000, 0.0, 0.0010)]
ALPACA_USD_PAIRS = [  # "What cryptocurrencies does Alpaca currently support?", dated March 2026
    "AAVE", "ADA", "ARB", "AVAX", "BAT", "BCH", "BONK", "BTC", "CRV", "DOGE", "DOT", "ETH",
    "FIL", "GRT", "HYPE", "LDO", "LINK", "LTC", "ONDO", "PAXG", "PEPE", "POL", "RENDER", "SHIB",
    "SKY", "SOL", "SUSHI", "TRUMP", "UNI", "USDC", "USDG", "USDT", "WIF", "XRP", "XTZ", "YFI"]


def alpaca_crypto_fees() -> pd.DataFrame:
    """Alpaca spot crypto fee tiers (decimals per side), as published on 2026-12-22.

    Not a history: do not treat it as what was charged in earlier years. ``attrs`` holds the
    minimum order (USD), the per-order maximum (USD), order types and the listed USD pairs.
    The spread is not included.
    """
    t = pd.DataFrame(ALPACA_FEE_TIERS, columns=["min_30d_volume_usd", "maker", "taker"])
    t.index = pd.Index(range(1, len(t) + 1), name="tier")
    t.attrs = {"retrieved": "2026-12-22", "min_order_usd": 10.0, "max_order_usd": 200_000.0,
               "order_types": ["market", "limit", "stop_limit"], "time_in_force": ["gtc", "ioc"],
               "hours": "24/7", "margin": False, "shorting": False,
               "usd_pairs": list(ALPACA_USD_PAIRS)}
    return t
