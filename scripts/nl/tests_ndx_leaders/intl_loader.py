# Copied unchanged on 23 Dec 2026 from the local branch research/technical,
# scripts/nl/data/loaders_intl_stocks.py (git show research/technical:<path>), because that
# loader is not in this worktree. Used only by the replication set large_stocks_five_countries.
# ruff: noqa
"""Loaders for ``ext/intl_stocks``: members of five non-US indices and their daily bars.

FTSE 100 (GB), DAX (DE), CAC 40 (FR), Nikkei 225 (JP), S&P/TSX 60 (CA), in local currency
(London in pence). Build with ``scripts/tech/data/intl_*.py``; read
``docs/research/next-level/data/intl_stocks.md`` first. Yahoo served no delisted company, so the
panel holds survivors only.

Adjustment: ``open``, ``high``, ``low``, ``close`` are multiplied by Yahoo's own factor
``adj_close / close`` as of the retrieval day (2026-12-22). That factor is built backwards from
all later dividends, so levels depend on the future while ratios between two dates do not. It is
the only way a row after ``end`` enters a result. ``close_raw`` is Yahoo's split-adjusted close,
not the traded price. A bar of date t is known at the LOCAL close of t.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import common  # noqa: E402

DS = "intl_stocks"
INTL_COUNTRIES = {"GB": "ftse100", "DE": "dax", "FR": "cac40", "JP": "n225", "CA": "tsx60"}
INTL_FIELDS = ("open", "high", "low", "close", "close_raw", "volume")
# FRED overnight call money series and day-count basis; France uses the German (euro) series
INTL_CASH = {"GB": ("IRSTCI01GBM156N", 365), "DE": ("IRSTCI01DEM156N", 360),
             "FR": ("IRSTCI01DEM156N", 360), "JP": ("IRSTCI01JPM156N", 365),
             "CA": ("IRSTCI01CAM156N", 365)}


def _check(country: str) -> str:
    if country not in INTL_COUNTRIES:
        raise ValueError(f"country must be one of {tuple(INTL_COUNTRIES)}")
    return country


def load_intl_membership(country: str | None = None) -> pd.DataFrame:
    """Membership spells: index, country, name, ticker, start, end, source_revision.

    ``start`` is the first day the spell may be used (the date of the page revision, or the
    effective date for DAX and CAC), ``end`` the first day out (NaT: still a member). ``ticker``
    is empty where Yahoo has no series for the member. ``candidates`` lists the symbols tried.
    """
    m = common.read_clean(DS, "membership")
    return m if country is None else m[m["country"] == _check(country)].reset_index(drop=True)


def load_intl_exclusions() -> pd.DataFrame:
    """The fixed exclusion list: ticker, start, end (inclusive), fields (``all`` or ``volume``),
    reason. Reached with hindsight: a data filter, never a signal."""
    x = pd.read_csv(common.dataset_dir(DS) / "clean" / "exclusions.csv", keep_default_na=False)
    return x.assign(start=pd.to_datetime(x["start"]), end=pd.to_datetime(x["end"]))


def load_intl_calendar(country: str, start: str | None = None,
                       end: str | None = None) -> pd.DatetimeIndex:
    """Trading days of the country's exchange, taken from the majority of the member series."""
    c = common.read_clean(DS, "calendar")
    days = pd.DatetimeIndex(c.loc[c["country"] == _check(country), "date"]).sort_values()
    if start is not None:
        days = days[days >= pd.Timestamp(start)]
    if end is not None:
        days = days[days <= pd.Timestamp(end)]
    return days


def load_intl_holes(country: str | None = None) -> pd.DataFrame:
    """Holes of more than 20 sessions and early ends of the series, 2008 on (rulings M1, M2).

    Columns: ticker, country, last_bar (NaT: nothing before), first_bar (NaT: the series does not
    come back), class, reason, source. The hole begins on the first session after ``last_bar``.
    A held position then loses 100% (``failure``), nothing (``data``, ``relisting``,
    ``renaming``, ``takeover``) or 30% (``unknown``). Classes are hindsight.
    """
    h = pd.read_csv(common.dataset_dir(DS) / "clean" / "holes.csv", keep_default_na=False)
    for col in ("last_bar", "first_bar"):
        h[col] = pd.to_datetime(h[col].replace("", None))
    return h if country is None else h[h["country"] == _check(country)].reset_index(drop=True)


def members_of(table: pd.DataFrame, date) -> list[str]:
    """Pure part of :func:`intl_members_on`: tickers with ``start <= date < end``."""
    d = pd.Timestamp(date)
    live = table[(table["start"] <= d) & (table["end"].isna() | (table["end"] > d))]
    return sorted(set(live["ticker"]) - {""})


def intl_members_on(date, country: str) -> list[str]:
    """Tickers of the members on ``date`` that have a price series.

    Members without one are left out; count them with :func:`load_intl_membership`. A name may
    still have no bar on ``date`` (excluded range, late listing): check the panel.
    """
    return members_of(load_intl_membership(country), date)


def panel_from(prices: pd.DataFrame, members: pd.DataFrame, exclusions: pd.DataFrame,
               days: pd.DatetimeIndex, field: str) -> pd.DataFrame:
    """Pure part of :func:`load_intl_panel`; ``days`` are the rows wanted, already cut."""
    if field not in INTL_FIELDS:
        raise ValueError(f"field must be one of {INTL_FIELDS}")
    if not len(days):
        return pd.DataFrame(index=days)
    low, high = days[0], days[-1]
    live = members[(members["ticker"] != "") & (members["start"] <= high)
                   & (members["end"].isna() | (members["end"] > low))]
    names = sorted(set(live["ticker"]))
    d = prices[prices["ticker"].isin(names) & (prices["date"] >= low) & (prices["date"] <= high)]
    if field == "volume":
        value = d["volume"]
    elif field == "close_raw":
        value = d["close"]
    elif field == "close":
        value = d["adj_close"]
    else:
        value = d[field] * d["adj_close"] / d["close"]
    out = d.assign(value=value).pivot(index="date", columns="ticker", values="value")
    out = out.reindex(index=days, columns=names)
    for x in exclusions.itertuples():
        if x.ticker in out.columns and (x.fields == "all" or field == "volume"):
            out.loc[(out.index >= x.start) & (out.index <= x.end), x.ticker] = float("nan")
    out.index.name, out.columns.name = "date", "ticker"
    return out


def load_intl_panel(field: str = "close", country: str = "GB", start: str | None = None,
                    end: str | None = None, apply_exclusions: bool = True) -> pd.DataFrame:
    """Wide table (date x ticker) of one field on the country's trading days, NaN where absent.

    Fields: ``open``, ``high``, ``low``, ``close`` (total-return adjusted), ``close_raw``,
    ``volume`` (shares; NaN where Yahoo gave none). Columns are the names that were members at
    some time between ``start`` and ``end``, so a later entrant never appears; rows before a
    name joined are kept as history. Rank only the names of :func:`intl_members_on` of the day.
    Never fill gaps across excluded ranges (use ``pct_change(fill_method=None)``).
    """
    prices = common.read_clean(DS, "prices")
    prices = prices[prices["country"] == _check(country)]
    excl = load_intl_exclusions()
    return panel_from(prices, load_intl_membership(country),
                      excl if apply_exclusions else excl.iloc[0:0],
                      load_intl_calendar(country, start, end), field)


def cash_from(rates: pd.DataFrame, days: pd.DatetimeIndex, basis: int) -> pd.Series:
    """Pure part of :func:`load_intl_cash`. ``rates``: columns value (percent a year), available."""
    r = rates.dropna(subset=["value"]).sort_values("available")
    r = pd.Series(r["value"].to_numpy(), index=pd.DatetimeIndex(r["available"]))
    r = r[~r.index.duplicated(keep="last")]
    before = days[:-1]
    held = (days[1:] - before).days
    rate = r.reindex(r.index.union(before)).ffill().reindex(before).to_numpy()
    return pd.Series([float("nan"), *(rate / 100.0 * held / basis)], index=days, name="cash")


def load_intl_cash(country: str, start: str | None = None, end: str | None = None) -> pd.Series:
    """Daily cash return (decimal) on the country's trading days.

    FRED ``IRSTCI01`` monthly call money rate (GB, DE for Germany and France, JP, CA). The
    return of day t is the last rate usable on the previous trading day (its ``available`` date,
    about two months after the month), carried forward, times calendar days over 360 (DE, FR) or
    365 (GB, JP, CA). Vintage of December 2026.
    """
    series, basis = INTL_CASH[_check(country)]
    f = common.read_clean("fx_rates", "fred")
    out = cash_from(f[f["series"] == series], load_intl_calendar(country, None, end), basis)
    if start is not None:
        out = out[out.index >= pd.Timestamp(start)]
    return out
