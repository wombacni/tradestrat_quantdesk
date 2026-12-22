"""Data of stockbond_flow: readers cut at ``end``, the trading calendars, the fetch functions.

Every reader filters on ``date <= end`` inside the parquet read, so nothing dated later reaches
pandas. The four ``_read_*`` / ``futures_specs`` functions are the only places that touch files;
``synthetic.sandbox`` replaces them for tests.
"""

from __future__ import annotations

import sys
from datetime import date, timedelta
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import common  # noqa: E402  (scripts/nl/data/common.py)
from loaders_xasset import roll_safe_returns  # noqa: E402

from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402

ETFS = ("SPY", "IEF", "TLT")
#: replication sets of the pre-registration: country -> (stock future, bond future)
SETS = {"uk": {"UK": ("FTSE100", "GILT")},
        "germany_and_japan": {"DE": ("DAX", "BUND"), "JP": ("TOPIX", "JGB")}}

#: NYSE closures that the holiday rules do not know (not announced long in advance). The list the
#: task gave plus 1994-04-27 (mourning for President Nixon), found by the assertion against SPY.
UNPLANNED_CLOSURES = tuple(pd.Timestamp(d) for d in (
    "1994-04-27", "2001-09-11", "2001-09-12", "2001-09-13", "2001-09-14", "2004-06-11",
    "2007-01-02", "2012-10-29", "2012-10-30", "2018-12-05", "2025-01-09"))


# ------------------------------------------------------------------- planned NYSE calendar
def _easter(year: int) -> date:
    """Gregorian Easter Sunday (anonymous algorithm)."""
    a, b, c = year % 19, year // 100, year % 100
    d, e = divmod(b, 4)
    g = (8 * b + 13) // 25
    h = (19 * a + b - d - g + 15) % 30
    i, k = divmod(c, 4)
    el = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 19 * el) // 433
    month = (h + el - 7 * m + 90) // 25
    day = (h + el - 7 * m + 33 * month + 19) % 32
    return date(year, month, day)


def _nth_weekday(year: int, month: int, weekday: int, n: int) -> date:
    first = date(year, month, 1)
    return first + timedelta(days=(weekday - first.weekday()) % 7 + 7 * (n - 1))


def _last_weekday(year: int, month: int, weekday: int) -> date:
    end = date(year + (month == 12), month % 12 + 1, 1) - timedelta(days=1)
    return end - timedelta(days=(end.weekday() - weekday) % 7)


def _observed(day: date) -> date:
    """Saturday holidays are taken on Friday, Sunday holidays on Monday."""
    return day - timedelta(days=1) if day.weekday() == 5 else \
        day + timedelta(days=1) if day.weekday() == 6 else day


def planned_holidays(year: int) -> set[date]:
    """NYSE full holidays of ``year`` by the standing rules (early closes are sessions)."""
    out: set[date] = set()
    new_year = date(year, 1, 1)
    if new_year.weekday() == 6:
        out.add(date(year, 1, 2))
    elif new_year.weekday() != 5:  # on a Saturday: no holiday, 31 December stays open
        out.add(new_year)
    if year >= 1998:
        out.add(_nth_weekday(year, 1, 0, 3))  # Martin Luther King Jr. Day
    out.add(_nth_weekday(year, 2, 0, 3))      # Washington's Birthday
    out.add(_easter(year) - timedelta(days=2))  # Good Friday
    out.add(_last_weekday(year, 5, 0))        # Memorial Day
    if year >= 2022:
        out.add(_observed(date(year, 6, 19)))  # Juneteenth
    out.add(_observed(date(year, 7, 4)))
    out.add(_nth_weekday(year, 9, 0, 1))      # Labor Day
    out.add(_nth_weekday(year, 11, 3, 4))     # Thanksgiving
    out.add(_observed(date(year, 12, 25)))
    return out


@lru_cache(maxsize=16)
def planned_sessions(first_year: int, last_year: int) -> pd.DatetimeIndex:
    """Planned NYSE sessions of the years ``first_year`` to ``last_year``, known in advance."""
    days = pd.date_range(f"{first_year}-01-01", f"{last_year}-12-31", freq="B")
    years = range(first_year, last_year + 1)
    closed = [pd.Timestamp(d) for y in years for d in planned_holidays(y)]
    return days[~days.isin(closed)]


def _positions(dates: pd.DatetimeIndex, calendar: pd.DatetimeIndex, lag: int
               ) -> tuple[np.ndarray, np.ndarray]:
    """For every decision date, about the fill day F: ``(sessions after F in its month, F is the
    first session of its month)``. F is the next ``calendar`` session after the date (lag 1) or
    the date itself (lag 0, upper bound)."""
    if lag not in (0, 1):
        raise ValueError("lag is 0 or 1")
    month = calendar.year * 12 + calendar.month
    keys = pd.Series(month)
    after = keys.groupby(keys).cumcount(ascending=False).to_numpy()
    first_of = (keys.groupby(keys).cumcount() == 0).to_numpy()
    at = calendar.searchsorted(dates, side="right" if lag == 1 else "left")
    if at.max() >= len(calendar):
        raise ValueError("the calendar ends before the fill day of the last date")
    first = first_of[at].copy()
    if lag == 0:  # F is an actual day: first session = the month changed since the day before
        actual = dates.year * 12 + dates.month
        first[1:] = actual[1:] != actual[:-1]
    return after[at], first


def nyse_positions(dates: pd.DatetimeIndex, lag: int) -> tuple[np.ndarray, np.ndarray]:
    """:func:`_positions` on the planned NYSE calendar. It never looks at where ``dates`` end."""
    return _positions(dates, planned_sessions(dates[0].year, dates[-1].year + 1), lag)


def futures_positions(dates: pd.DatetimeIndex, lag: int) -> tuple[np.ndarray, np.ndarray]:
    """:func:`_positions` for a futures pair (C6: tau = last common weekday of the month). Its
    calendar is the common dates; after the last one every weekday counts as a session, so that
    the end of the data is never taken for a month end."""
    last = dates[-1]
    stop = (last + pd.offsets.MonthEnd(0)) + pd.offsets.MonthEnd(1)
    ahead = pd.date_range(last + pd.Timedelta(days=1), stop, freq="B")
    return _positions(dates, dates.append(ahead), lag)


# ------------------------------------------------------------------------ ETF readers
def _read_parquet(dataset: str, name: str, end, columns: list[str], filters: list) -> pd.DataFrame:
    """``clean/<name>.parquet`` of ``dataset`` with only the rows dated on or before ``end``."""
    end = pd.Timestamp(end)
    path = common.dataset_dir(dataset) / "clean" / f"{name}.parquet"
    d = pd.read_parquet(path, columns=columns, filters=[("date", "<=", end), *filters])
    if "date" in d.columns:
        d = d.set_index("date")
    d = d.sort_index(kind="stable")
    if len(d) and d.index.max() > end:
        raise RuntimeError(f"{path}: a row after {end.date()} came through the filter")
    return d


def _read_etf(end, columns: list[str]) -> pd.DataFrame:
    """Long table (index date) of the three ETFs."""
    return _read_parquet("etf_daily", "daily", end, ["date", "ticker", *columns],
                         [("ticker", "in", list(ETFS))])


def _read_tbill(end) -> pd.Series:
    """DTB3, percent a year, by observation date."""
    d = _read_parquet("fx_rates", "fred", end, ["date", "series", "value"],
                      [("series", "==", "DTB3")])
    s = d["value"].dropna()
    return s[~s.index.duplicated(keep="last")]


def etf_wide(end, field: str) -> pd.DataFrame:
    """date x (SPY, IEF, TLT) of one field, on SPY's sessions; NaN before an ETF's first bar."""
    d = _read_etf(end, [field])
    wide = d.assign(ticker=d["ticker"].astype(str)).pivot(columns="ticker", values=field)
    wide = wide.reindex(columns=list(ETFS)).sort_index()
    wide.columns.name = None
    return wide[wide["SPY"].notna()]


def fetch_etf(start, end) -> dict:
    """``fetch`` of guard.dev_panel / locked_panel: all history up to ``end``."""
    prices = etf_wide(end, "adj_close")
    return {"prices": prices, "rf": tbill_daily(_read_tbill(end), prices.index)}


def etf_traded(end) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(close as traded, dividends per share) for the whole-share run. The source's close is split
    adjusted; a split in these ETFs would make it differ from the traded price and stops here."""
    split = etf_wide(end, "split").fillna(0.0)
    if (~split.isin([0.0, 1.0])).to_numpy().any():
        raise RuntimeError("a split in SPY, IEF or TLT: close is not the price as traded")
    return etf_wide(end, "close"), etf_wide(end, "dividend")


def spy_session_dates() -> pd.DatetimeIndex:
    """Every date with a SPY bar. Reads the date column only, no price (calendar assertion)."""
    path = common.dataset_dir("etf_daily") / "clean" / "daily.parquet"
    d = pd.read_parquet(path, columns=["date"], filters=[("ticker", "==", "SPY")])
    idx = d.index if "date" not in d.columns else d["date"]
    return pd.DatetimeIndex(idx).sort_values()


# --------------------------------------------------------------------- futures readers
def _read_futures(market: str, end) -> pd.DataFrame:
    """One market of carver_multiple: price, price_contract, forward, forward_contract."""
    d = _read_parquet("futures_proxies", "carver_multiple", end,
                      ["date", "market", "price", "price_contract", "forward",
                       "forward_contract"], [("market", "==", market)])
    if d.empty:
        raise KeyError(f"not in the dataset: {market}")
    return d.drop(columns="market")


def futures_specs(markets) -> dict[str, dict]:
    """Contract terms from the Carver config: Pointsize, SpreadCost (1 x as tick), PerBlock."""
    folder = common.dataset_dir("futures_proxies") / "raw" / "carver" / "csvconfig"
    spread = pd.read_csv(folder / "spreadcosts.csv").set_index("Instrument")["SpreadCost"]
    config = pd.read_csv(folder / "instrumentconfig.csv").set_index("Instrument")
    out = {}
    for m in markets:
        row = config.loc[m]
        if float(row["Percentage"]) != 0 or float(row["PerTrade"]) != 0:
            raise ValueError(f"{m}: percentage or per-trade fees are not modelled")
        out[m] = {"multiplier": float(row["Pointsize"]), "tick_size": float(spread.loc[m]),
                  "fee": float(row["PerBlock"])}
    return out


def common_weekdays(a: pd.DataFrame, b: pd.DataFrame) -> pd.DatetimeIndex:
    """Weekday dates that both files have (C6 / C2.7)."""
    days = a.index.intersection(b.index).sort_values()
    return days[days.day_of_week < 5]


def market_table(f: pd.DataFrame, days: pd.DatetimeIndex) -> pd.DataFrame:
    """One market on the common dates ``days``.

    ``r``: same-contract return since the previous common date; every file row in between is
    compounded, so a move on a dropped date is booked on the next common date; an unlinkable roll
    counts 0 and is flagged in ``unlinkable``. ``price``: the contract held into that close.
    ``roll_to``: the next contract's price if the source rolls at that very close, else NaN.
    ``gap_rolls``: rolls on dropped dates since the previous common date (costs only).
    """
    if not (f.index.is_unique and f.index.is_monotonic_increasing):
        raise ValueError("file dates must be sorted and unique")
    r = roll_safe_returns(f)
    following = f["price_contract"].shift(-1)
    rolls = following.notna() & (following != f["price_contract"])
    # price of the new contract at the roll close; the next row's price only if that is missing
    linked = f["forward_contract"] == following
    opened = f["forward"].where(linked & (f["forward"] > 0), f["price"].shift(-1)).where(rolls)
    bucket = days.searchsorted(f.index, side="left")  # first common date on or after the row
    rows = pd.DataFrame({"bucket": bucket, "growth": 1.0 + r.fillna(0.0).to_numpy(),
                         "unlinkable": r.isna().to_numpy().astype(float),
                         "gap": (rolls.to_numpy() & ~f.index.isin(days)).astype(float)},
                        index=f.index)
    rows = rows[(rows["bucket"] > 0) & (rows["bucket"] < len(days))]
    per = rows.groupby("bucket").agg(growth=("growth", "prod"), unlinkable=("unlinkable", "max"),
                                     gap=("gap", "sum"))
    per = per.reindex(range(len(days))).fillna({"growth": 1.0, "unlinkable": 0.0, "gap": 0.0})
    out = pd.DataFrame({"r": per["growth"].to_numpy() - 1.0,
                        "price": f["price"].reindex(days).to_numpy(),
                        "roll_to": opened.reindex(days).to_numpy(),
                        "gap_rolls": per["gap"].to_numpy(),
                        "unlinkable": per["unlinkable"].to_numpy()}, index=days)
    out.index.name = "date"
    if not (out["price"] > 0).all():
        raise ValueError("a price at or below zero: costs per unit of notional are undefined")
    return out


def fetch_futures(set_name: str):
    """``fetch`` of guard.replication_panel for one set: per market the excess-return level on its
    pair's common dates (``prices``), rf = 0, and the table for costs and rolls (``extra``)."""
    countries = SETS[set_name]

    def fetch(start, end) -> dict:
        levels, extra = {}, {}
        for stock, bond in countries.values():
            files = {m: _read_futures(m, end) for m in (stock, bond)}
            days = common_weekdays(files[stock], files[bond])
            for market, f in files.items():
                t = market_table(f, days)
                levels[market] = 100.0 * (1.0 + t["r"]).cumprod()
                extra[f"fut_{market}"] = t.drop(columns="r").assign(available=days)
        prices = pd.DataFrame(levels).sort_index()
        return {"prices": prices, "rf": pd.Series(0.0, index=prices.index), "extra": extra}

    return fetch
