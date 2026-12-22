"""Data of index_reversal_live: fetch functions for guard.dev_panel / locked_panel /
replication_panel, the scheduled-close calendars and the traded prices of the whole-share run.

``fetch(start, end)`` reads nothing dated after ``end``: parquet files are read with a date
filter, minute bars only through ``quantdesk.store.read_intraday_1min`` (which opens no year file
after ``end``'s and cuts at ``end``). The T-bill CSV is one file; it is cut before it is used.
``start`` is ignored: the guard always asks for the whole history.

Needs QUANTDESK_STORE; the external sets follow scripts/nl/data/common.ext_root().
"""

from __future__ import annotations

import _paths  # noqa: F401
import common
import pandas as pd
import pyarrow.parquet as pq
import rule

from quantdesk import store
from quantdesk.strategies.momentum_rotation import tbill_daily

ID = "index_reversal_live"
US = ("SPY", "QQQ")
FUNDS = ("MDY", "IJR", "RSP", "VTI")
DAX = "^GDAXI"
VIX = "^VIX"
#: the one wrong close of the store's ^VIX file (C12): 20.37 there, 17.76 in FRED VIXCLS
VIX_CORRECTIONS = {pd.Timestamp("2026-02-06"): 17.76}
VIX_SOURCE = ("data/store ^VIX closes with one correction: 2026-02-06 = 17.76 (FRED VIXCLS) "
              "instead of 20.37 (ruling C12)")
FRED_VIX = "VIXCLS"
FRED_VIX_SOURCE = ("FRED VIXCLS by observation date (ext/fx_rates/clean/fred.parquet): "
                   "registered robustness, decides nothing")
CALL_MONEY = "IRSTCI01DEM156N"  # German call money, monthly (C6.10)
MINUTE_FIELDS = ["open", "high", "low", "close"]
DAX_NOT_A_SESSION = pd.Timestamp("2014-08-01")  # C6.9

#: NYSE 13:00 closes as verified against the exchange's notices (STATUS-T5.md)
US_VERIFIED = ("2016-01-01", "2026-12-11")
US_EARLY_VERIFIED = pd.DatetimeIndex("""
2016-11-25 2017-07-03 2017-11-24 2018-07-03 2018-11-23 2018-12-24 2019-07-03 2019-11-29
2019-12-24 2020-11-27 2020-12-24 2021-11-26 2022-11-25 2023-07-03 2023-11-24 2024-07-03
2024-11-29 2024-12-24 2025-07-03 2025-11-28 2025-12-24 2026-11-27""".split())
#: Xetra 14:00 closes: the last trading day of a year (STATUS-T5.md)
DAX_VERIFIED = ("2013-01-01", "2025-12-31")
DAX_SHORT_VERIFIED = pd.DatetimeIndex("""
2013-12-30 2014-12-30 2015-12-30 2016-12-30 2017-12-29 2018-12-28 2019-12-30 2020-12-30
2021-12-30 2022-12-30 2023-12-29 2024-12-30 2025-12-30""".split())

#: facts the last fetch of each kind noticed (counts only), for the run's diagnostics
NOTES: dict[str, dict] = {}


# ------------------------------------------------------------------------------ calendars
def _verified(got: pd.DatetimeIndex, want: pd.DatetimeIndex, first, last, span, what: str) -> None:
    lo = max(pd.Timestamp(first), pd.Timestamp(span[0]))
    hi = min(pd.Timestamp(last), pd.Timestamp(span[1]))
    a, b = got[(got >= lo) & (got <= hi)], want[(want >= lo) & (want <= hi)]
    if not a.equals(b):
        raise AssertionError(f"{what}: the calendar function and the verified list differ: "
                             f"{sorted(set(a) ^ set(b))}")


def us_early_closes(first, last) -> pd.DatetimeIndex:
    """NYSE 13:00 closes from ``first`` to ``last``, checked against the verified list."""
    first, last = pd.Timestamp(first), pd.Timestamp(last)
    days = pd.DatetimeIndex(sorted(store.us_early_closes(range(first.year, last.year + 1))))
    days = days[(days >= first) & (days <= last)]
    _verified(days, US_EARLY_VERIFIED, first, last, US_VERIFIED, "NYSE early closes")
    return days


def dax_short_days(first, last) -> pd.DatetimeIndex:
    """The last Xetra trading day of each year (close 14:00), checked against the verified list."""
    first, last = pd.Timestamp(first), pd.Timestamp(last)
    out = []
    for year in range(first.year, last.year + 1):
        closed, day = store.xetra_holidays([year]), pd.Timestamp(year, 12, 31)
        while day.day_of_week >= 5 or day in closed:
            day -= pd.Timedelta(days=1)
        out.append(day)
    days = pd.DatetimeIndex(out)
    days = days[(days >= first) & (days <= last)]
    _verified(days, DAX_SHORT_VERIFIED, first, last, DAX_VERIFIED, "Xetra short days")
    return days


def _closes(days: pd.DatetimeIndex, short: pd.DatetimeIndex, normal: str,
            early: str) -> pd.Series:
    days = pd.DatetimeIndex(days).as_unit("ns")
    out = pd.Series(days + pd.Timedelta(normal), index=days, name="close")
    out[days.isin(short)] = days[days.isin(short)] + pd.Timedelta(early)
    return out


def us_closes(days: pd.DatetimeIndex) -> pd.Series:
    """Scheduled close of each day: 16:00, or 13:00 on the early closes."""
    return _closes(days, us_early_closes(days.min(), days.max()), "16h", "13h")


def dax_closes(days: pd.DatetimeIndex) -> pd.Series:
    """Scheduled Xetra close of each day: 17:30, or 14:00 on the year's last trading day."""
    return _closes(days, dax_short_days(days.min(), days.max()), "17h30min", "14h")


# ------------------------------------------------------------------------------ reading
def ext_file(dataset: str, name: str):
    return common.dataset_dir(dataset) / "clean" / f"{name}.parquet"


def read_until(path, end, filters: tuple = ()) -> pd.DataFrame:
    """A parquet table with a ``date`` column, rows up to ``end`` only (filtered in the read)."""
    out = pd.read_parquet(path, engine="pyarrow",
                          filters=[*filters, ("date", "<=", pd.Timestamp(end))])
    out.index = pd.DatetimeIndex(out.index).as_unit("ns")
    out.index.name = "date"
    return out


def daily(ticker: str, end) -> pd.DataFrame:
    """data/store/daily of one ticker up to ``end`` (adjusted OHLC and ``close_raw``)."""
    return read_until(store.daily_path(ticker), end).astype("float64").sort_index()


def tbill(end, sessions: pd.DatetimeIndex) -> pd.Series:
    rates = store.read_rates()
    rates.index = pd.DatetimeIndex(rates.index).as_unit("ns")
    rates = rates[rates.index <= pd.Timestamp(end)].dropna()
    if rates.empty:
        raise ValueError("no T-bill rates")
    return tbill_daily(rates, sessions)


def vix_on(sessions: pd.DatetimeIndex, end) -> pd.Series:
    """The store's VIX closes (:data:`VIX_SOURCE`) on SPY sessions only. The correction is applied
    to what the date-filtered read returned, so it cannot appear before its date."""
    close = daily(VIX, end)["close"].copy()
    for day, value in VIX_CORRECTIONS.items():
        if day in close.index:
            close.loc[day] = value
    return close.reindex(sessions).dropna().rename("vix")


def fred_vix_on(sessions: pd.DatetimeIndex, end) -> pd.Series:
    """FRED VIXCLS on SPY sessions only, dated by OBSERVATION day (the rule takes it strictly
    before the day, as the store series; ``available`` is not used: no second lag)."""
    table = read_until(ext_file("fx_rates", "fred"), end, (("series", "==", FRED_VIX),))
    value = table["value"].astype("float64").dropna().sort_index()
    return value.reindex(sessions).dropna().rename("vix_fred")


def minute_bars(symbols, end) -> pd.DataFrame:
    """1-minute bars as one frame (symbol, time), regular session, stamped at their start."""
    parts = {}
    for symbol in symbols:
        x = store.read_intraday_1min(symbol, end=end)
        if x.empty:
            raise ValueError(f"no minute bars for {symbol}")
        x = x[MINUTE_FIELDS]
        x.index = pd.DatetimeIndex(x.index).as_unit("ns")
        parts[symbol] = x
    return pd.concat(parts, names=["symbol", "time"]).sort_index()


def _days_of(bars: pd.DataFrame) -> pd.DatetimeIndex:
    return bars.index.get_level_values("time").normalize().unique().sort_values()


# ------------------------------------------------------------------------------ fetch: US
def fetch_us(start, end) -> dict:
    """SPY and QQQ: daily total-return closes, minute bars, VIX, T-bill (dev and locked)."""
    end = pd.Timestamp(end)
    own = {s: daily(s, end) for s in US}
    sessions = own["SPY"].index  # a session is a date with a SPY price
    wide = {f: pd.DataFrame({s: own[s][f].reindex(sessions) for s in US}, index=sessions)
            for f in ("high", "low", "close")}
    bars = minute_bars(US, end)
    bar_days = _days_of(bars)
    days = sessions[sessions >= bar_days[0]].union(bar_days)
    NOTES["us"] = {"other_symbol_days_not_in_spy": int(len(own["QQQ"].index.difference(sessions)))}
    return {"prices": wide["close"], "rf": tbill(end, sessions),
            "extra": {"bars": bars, "closes": us_closes(days), "vix": vix_on(sessions, end),
                      "vix_fred": fred_vix_on(sessions, end), "high": wide["high"],
                      "low": wide["low"], "close": wide["close"].copy()}}


# ------------------------------------------------------------------------------ fetch: funds
def fetch_funds(start, end) -> dict:
    """MDY, IJR, RSP, VTI from ext/etf_daily: ``adj_close`` for returns; high, low and close
    (all split- but not dividend-adjusted, so consistent within a day) for the IBS. Sessions are
    the SPY dates of data/store (which also carries the VIX): the set ends where they end."""
    end = pd.Timestamp(end)
    table = read_until(ext_file("etf_daily", "daily"), end, (("ticker", "in", list(FUNDS)),))
    table["ticker"] = table["ticker"].astype(str)
    if set(table["ticker"]) != set(FUNDS):
        raise ValueError(f"etf_daily lacks {sorted(set(FUNDS) - set(table['ticker']))}")
    sessions = daily("SPY", end).index
    sessions = sessions[sessions >= table.index.min()]
    wide = {f: table.pivot(columns="ticker", values=f).reindex(index=sessions, columns=list(FUNDS))
            for f in ("high", "low", "close", "adj_close")}
    for frame in wide.values():
        frame.columns.name = None
    dates = pd.DatetimeIndex(table.index.unique())
    NOTES["funds"] = {
        "fund_dates_not_in_sessions": int(len(dates[dates >= sessions[0]].difference(sessions))),
        "last_session": str(sessions[-1].date()), "last_fund_date": str(dates.max().date())}
    return {"prices": wide["adj_close"], "rf": tbill(end, sessions),
            "extra": {"high": wide["high"], "low": wide["low"], "close": wide["close"],
                      "vix": vix_on(sessions, end), "vix_fred": fred_vix_on(sessions, end)}}


# ------------------------------------------------------------------------------ fetch: DAX
def call_money(end, sessions: pd.DatetimeIndex) -> pd.Series:
    """Daily return of German call money: the PREVIOUS month's average (C6.10), actual/360 over
    the calendar days since the previous session. A month without a value takes the latest one."""
    table = read_until(ext_file("fx_rates", "fred"), end, (("series", "==", CALL_MONEY),))
    monthly = pd.Series(table["value"].to_numpy(dtype=float),
                        index=table.index.to_period("M")).dropna().sort_index()
    wanted = sessions.to_period("M") - 1
    rate = monthly.reindex(monthly.index.union(wanted.unique())).ffill().reindex(wanted)
    if rate.isna().any():
        raise ValueError("no German call money rate for the first months")
    days = pd.Series(sessions, index=sessions).diff().dt.days.fillna(1.0)
    NOTES["dax_rate"] = {"sessions_with_an_older_rate": int((~wanted.isin(monthly.index)).sum())}
    return pd.Series(rate.to_numpy() / 100.0 * days.to_numpy() / 360.0, index=sessions)


def official_dax(end) -> pd.Series:
    """Official ^GDAXI daily closes (ext/index_daily), for the volatility filter."""
    table = read_until(ext_file("index_daily", "daily"), end, (("symbol", "==", DAX),))
    return table["close"].astype("float64").dropna().sort_index().rename("official")


def fetch_dax(start, end) -> dict:
    """^GDAXI: the price of a session is the close of its last 1-minute bar inside the session."""
    end = pd.Timestamp(end)
    bars = minute_bars((DAX,), end)
    bars = bars[bars.index.get_level_values("time").normalize() != DAX_NOT_A_SESSION]
    closes = dax_closes(_days_of(bars))
    last = rule.session_bars(bars, closes)["last"].xs(DAX, level="symbol")
    prices = pd.DataFrame({DAX: last.to_numpy()}, index=pd.DatetimeIndex(last.index, name="date"))
    return {"prices": prices, "rf": call_money(end, prices.index),
            "extra": {"bars": bars, "closes": closes, "official": official_dax(end)}}


# ------------------------------------------------------------------------------ whole shares
def fetch_traded(end, index: pd.DatetimeIndex) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(close as traded, dividends per share, split ratios) of SPY and QQQ on ``index``.

    Traded closes: ``close_raw`` of data/store. Dividends and splits: ext/etf_daily.
    """
    end = pd.Timestamp(end)
    close = pd.DataFrame({s: daily(s, end)["close_raw"].reindex(index) for s in US}, index=index)
    table = read_until(ext_file("etf_daily", "daily"), end, (("ticker", "in", list(US)),))
    table["ticker"] = table["ticker"].astype(str)
    out = []
    for field in ("dividend", "split"):
        wide = table.pivot(columns="ticker", values=field).reindex(columns=list(US)).fillna(0.0)
        wide.columns.name = None
        inside = wide[(wide.index >= index[0]) & (wide.index <= index[-1])]
        lost = inside.index[(inside != 0).any(axis=1)].difference(index)
        if len(lost):
            raise ValueError(f"{field} on a day without a session: {lost[0].date()}")
        out.append(wide.reindex(index).fillna(0.0))
    return close, out[0], out[1]


# ------------------------------------------------------------------------------ preflight
def preflight(sets) -> None:
    """Before a one-time read: every file of the chosen sets exists, has its columns and takes the
    date filter. Reads schemas and EMPTY selections only, no data row."""
    nothing = pd.Timestamp("1800-01-01")
    us_daily = {"high", "low", "close", "close_raw", "date"}
    need: list[tuple] = [(store.daily_path(t), us_daily, ()) for t in ("SPY", VIX)]
    bars: list[tuple] = []
    if "locked" in sets or "mid_and_small_caps_lag1" in sets:
        need.append((ext_file("fx_rates", "fred"), {"series", "value", "date"},
                     (("series", "==", FRED_VIX),)))
    if "locked" in sets:
        need.append((store.daily_path("QQQ"), us_daily, ()))
        bars += [(s, range(2016, 2027)) for s in US]
    if "mid_and_small_caps_lag1" in sets:
        need.append((ext_file("etf_daily", "daily"),
                     {"high", "low", "close", "adj_close", "ticker", "date"},
                     (("ticker", "in", list(FUNDS)),)))
    if "dax_minute_bars" in sets:
        need.append((ext_file("index_daily", "daily"), {"close", "symbol", "date"},
                     (("symbol", "==", DAX),)))
        need.append((ext_file("fx_rates", "fred"), {"series", "value", "date"},
                     (("series", "==", CALL_MONEY),)))
        bars.append((DAX, range(2013, 2027)))
    for path, columns, filters in need:
        missing = columns - set(pq.read_schema(path).names)
        if missing:
            raise ValueError(f"{path} lacks {sorted(missing)}")
        if len(read_until(path, nothing, filters)):
            raise AssertionError(f"{path}: the date filter does not filter")
    for symbol, years in bars:
        for year in years:
            path = store.intraday_dir(symbol) / f"{year}.parquet"
            missing = {*MINUTE_FIELDS, "dt"} - set(pq.read_schema(path).names)
            if missing:
                raise ValueError(f"{path} lacks {sorted(missing)}")
    if not (store.meta_dir() / "rates.csv").exists():
        raise ValueError("no T-bill rates file")
