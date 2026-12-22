"""Loaders for etf_daily, index_daily, fx_rates and futures_proxies.

Build the files first with ``build_xasset.py``. Every frame has a DatetimeIndex and float64
values; prices are in the currency of the listing, returns (where any) are decimals, rates are
percent a year as published. A daily bar of date t is known at the close of t: a lag-1 rule
computes its signal from data through t-1 and fills at the close of t.
"""

from __future__ import annotations

import sys
from collections.abc import Sequence
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

ETF_FIELDS = ("open", "high", "low", "close", "adj_close", "adj_open", "adj_high", "adj_low",
              "volume", "dividend", "split", "capital_gain", "factor")


def _window(d: pd.DataFrame, start: str | None, end: str | None) -> pd.DataFrame:
    if start is not None:
        d = d[d.index >= pd.Timestamp(start)]
    if end is not None:
        d = d[d.index <= pd.Timestamp(end)]
    return d


def _pick(d: pd.DataFrame, col: str, wanted: Sequence[str] | None) -> pd.DataFrame:
    if wanted is None:
        return d
    missing = sorted(set(wanted) - set(d[col].astype(str)))
    if missing:
        raise KeyError(f"not in the dataset: {missing}")
    return d[d[col].isin(list(wanted))]


def load_etf_meta(listed_only: bool = False, in_panel_only: bool = True) -> pd.DataFrame:
    """One row per ETF of the clean panel (class, leverage, first and last date, dollar volume).

    ``in_panel_only=False`` adds every screened symbol that is not in ``load_etf_daily``.
    ``listed`` and ``median_dollar_volume_1y`` are as of the retrieval date (2026-12-21): using
    them to choose a universe in the past is look-ahead. Use a trailing dollar volume instead.
    """
    m = common.read_clean("etf_daily", "meta")
    if in_panel_only:
        m = m[m["in_clean"]]
    if listed_only:
        m = m[m["listed"]]
    return m.reset_index(drop=True)


def load_etf_daily(tickers: Sequence[str] | None = None, start: str | None = None,
                   end: str | None = None) -> pd.DataFrame:
    """Long table, index ``date``, column ``ticker`` plus ``ETF_FIELDS``.

    ``close`` is split-adjusted (not dividend-adjusted); ``adj_*`` are Yahoo back-adjusted
    levels: use them for returns only, never as a price level (they change with later payouts).
    Known from the close of ``date``. Bars listed in ``clean/suspect_bars.csv`` are NOT removed.
    """
    d = _pick(common.read_clean("etf_daily", "daily"), "ticker", tickers)
    d = d.assign(ticker=d["ticker"].astype(str))
    return _window(d, start, end)


def load_etf_panel(field: str = "adj_close", tickers: Sequence[str] | None = None,
                   start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """Wide table (date x ticker) of one field; NaN before inception and on missing days."""
    if field not in ETF_FIELDS:
        raise ValueError(f"field must be one of {ETF_FIELDS}")
    d = load_etf_daily(tickers, start, end)
    return d.pivot(columns="ticker", values=field).sort_index()


def load_index_meta() -> pd.DataFrame:
    """Per index: currency, time zone, close time (local and New York), return type, ETF pairs,
    and ``ohlc_real_from`` (first year from which open, high and low pass the tests)."""
    return common.read_clean("index_daily", "meta")


def load_index_daily(symbols: Sequence[str] | None = None, start: str | None = None,
                     end: str | None = None, real_ohlc_only: bool = False) -> pd.DataFrame:
    """Long table ``date, symbol, open, high, low, close, volume``.

    The close of date t is known only at the LOCAL close (see ``close_ny`` in the metadata):
    Asian closes precede the New York session of t, European closes are 11:30 New York, so a
    New York decision at 15:40 may use them. With ``real_ohlc_only`` rows before the year from
    which high and low are genuine are removed (indices that never pass are removed).
    """
    d = _pick(common.read_clean("index_daily", "daily"), "symbol", symbols)
    d = d.assign(symbol=d["symbol"].astype(str))
    if real_ohlc_only:
        first = load_index_meta().set_index("symbol")["hl_real_from"]
        year = d["symbol"].map(first)
        d = d[(year.notna()) & (d.index.year >= year.fillna(9999))]
    return _window(d, start, end)


def load_index_etfs(symbols: Sequence[str] | None = None, start: str | None = None,
                    end: str | None = None) -> pd.DataFrame:
    """Locally listed and US listed ETFs paired with the indices (same columns as the ETFs)."""
    d = _pick(common.read_clean("index_daily", "paired_etfs"), "ticker", symbols)
    d = d.assign(ticker=d["ticker"].astype(str))
    return _window(d, start, end)


def load_ecb_fx(start: str | None = None, end: str | None = None) -> pd.DataFrame:
    """ECB euro reference rates, units of currency per 1 EUR, date x currency.

    Published about 16:00 central European time on the date (10:00 or 11:00 New York)."""
    return _window(common.read_clean("fx_rates", "ecb_eur"), start, end)


def load_fred(series: str | Sequence[str], start: str | None = None, end: str | None = None,
              as_of_available: bool = True) -> pd.DataFrame:
    """FRED series as date x series (percent a year, index points or currency units).

    With ``as_of_available`` (default) each value is indexed by the first date on which it may
    be used (assumed publication lag, see the data sheet), not by the observation date. The
    values are today's vintage: revised series (NFCI, STLFSI4, USREC) are not point-in-time.
    """
    names = [series] if isinstance(series, str) else list(series)
    d = common.read_clean("fx_rates", "fred")
    d = _pick(d, "series", names)
    key = "available" if as_of_available else None
    cols = {}
    for n in names:
        x = d[d["series"] == n]
        s = pd.Series(x["value"].to_numpy(), index=pd.DatetimeIndex(x[key] if key else x.index))
        cols[n] = s[~s.index.duplicated(keep="last")].sort_index()
    out = pd.DataFrame(cols).sort_index()
    out.index.name = "date"
    return _window(out, start, end)


def load_futures_contracts(market: str) -> pd.DataFrame:
    """Contract level daily prices of one market from the pysystemtrade files.

    Columns ``price, price_contract, carry, carry_contract, forward, forward_contract``
    (contract as YYYYMM00 text). Returns must be computed within ``price_contract``; on a
    roll row the previous price of the NEW contract is the earlier ``forward``. Daily values are
    the last intraday sample of the day, not exchange settlement prices.
    """
    d = common.read_clean("futures_proxies", "carver_multiple")
    d = _pick(d, "market", [market])
    return d.drop(columns="market")


def load_futures_returns(market: str) -> pd.Series:
    """Daily decimal return of holding the front contract used by the source, rolls explicit.

    On each day the return is taken within one contract (see ``roll_safe_returns``); days where
    the old and new contract cannot be linked are NaN.
    """
    return roll_safe_returns(load_futures_contracts(market))


def roll_safe_returns(d: pd.DataFrame) -> pd.Series:
    """Return from the same contract, from columns price, price_contract, forward(_contract).

    Same contract as the day before: ``p[t] / p[t-1] - 1``. Contract changed: the new contract's
    previous price is the previous row's ``forward`` if that row's ``forward_contract`` equals
    today's ``price_contract``. Otherwise, or when a price is not positive, NaN.
    """
    prev = d.shift(1)
    same = d["price_contract"] == prev["price_contract"]
    rolled = ~same & (d["price_contract"] == prev["forward_contract"])
    base = prev["price"].where(same, prev["forward"].where(rolled))
    out = d["price"] / base - 1.0
    out = out.where((base > 0) & (d["price"] > 0))
    out.name = "return"
    return out


def load_cot(report: str = "legacy", market_code: str | None = None) -> pd.DataFrame:
    """CFTC positions (futures only), index ``report_date`` (Tuesday), with ``available``.

    ``available`` is the release date (normally the Friday, 15:30 New York; later in holiday
    weeks and after government shutdowns). Values may only be used after 15:30 on ``available``,
    that is at the close of that day for a lag-0 rule and the next session for a lag-1 rule.
    ``available_basis`` says whether the date is from a CFTC notice or assumed.
    """
    if report not in ("legacy", "disaggregated", "financial"):
        raise ValueError("report must be legacy, disaggregated or financial")
    d = common.read_clean("futures_proxies", f"cot_{report}")
    if market_code is not None:
        d = d[d["market_code"] == market_code]
    return d


def load_eia_futures() -> pd.DataFrame:
    """EIA daily NYMEX energy futures, contracts 1 to 4 (position, not a fixed contract).

    Column ``series`` (EIA code), ``value``. Contract 1 changes identity at expiry, so
    consecutive differences across an expiry are not returns. Publication stopped in 2024.
    """
    return common.read_clean("futures_proxies", "eia_futures")
