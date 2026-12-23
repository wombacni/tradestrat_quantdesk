"""Loaders of ``ext/long_history`` (sheet: docs/research/next-level/data/long_history.md).

Every function returns a frame indexed by ``date``. Monthly rows are dated by the month end they
describe, not by the day the value was published; add a publication lag before using one as a
signal.
"""

from __future__ import annotations

import common
import pandas as pd

DS = "long_history"


def _load(name: str, start=None, end=None) -> pd.DataFrame:
    return common.read_clean(DS, name).loc[start:end]


def load_gold_daily(start=None, end=None) -> pd.DataFrame:
    """Frankfurt gold fixing in USD per troy ounce, 1968-06-18 to 1998-12-30 (computed from the
    DM per kg fixing and the Frankfurt DM/USD fixing). Not the London fixing; no later data."""
    return _load("gold_daily_frankfurt", start, end)


def load_gold_monthly(start=None, end=None) -> pd.DataFrame:
    """World Bank gold price, USD per troy ounce, from 1960-01. Monthly AVERAGE of daily prices,
    not a month-end price. Fixed official price regime until 1968."""
    return _load("gold_monthly_worldbank", start, end)


def load_shiller_monthly(start=None, end=None) -> pd.DataFrame:
    """Shiller's US data from 1871-01. ``price`` is the monthly AVERAGE of daily S&P closes;
    ``dividend`` and ``earnings`` are annual rates, interpolated; ``ret_total`` (decimal) and
    ``tr_index`` are computed here as (P[t] + D[t]/12) / P[t-1] - 1. Averaged prices create
    spurious autocorrelation: do not test timing or momentum rules on them."""
    return _load("shiller_monthly", start, end)


def load_germany_share_price_monthly(start=None, end=None) -> pd.DataFrame:
    """OECD share price index for Germany (FRED SPASTT01DEM661N), 2015 = 100, from 1960-01.
    Price index (no dividends), monthly average."""
    return _load("germany_share_price_monthly", start, end)


def load_ndx_total_return(start=None, end=None) -> pd.DataFrame:
    """Nasdaq-100 total return index XNDX, daily close, from 1999-03-04 (FRED NASDAQXNDX)."""
    return _load("ndx_total_return", start, end)


def load_sp500_realestate_index(start=None, end=None) -> pd.DataFrame:
    """S&P 500 real estate sector PRICE index (Yahoo ^SP500-60), daily from 2001-10-09."""
    return _load("sp500_realestate_index", start, end)


def load_ust10_computed(start=None, end=None) -> pd.DataFrame:
    """COMPUTED, not observed: daily total return (decimal) of a 10-year par bond from the FRED
    constant maturity yield DGS10, from 1962-01-03. ``yield_pct`` is the input yield."""
    return _load("ust10_return_from_yield", start, end)


def load_jst_annual(iso: str | None = None) -> pd.DataFrame:
    """Jorda-Schularick-Taylor Macrohistory R6, annual 1870-2020, 18 countries. Returns
    (``eq_tr``, ``bond_tr``, ``bill_rate``) are decimals in local currency, nominal.
    Licence: non-commercial, attribution, share alike."""
    df = common.read_clean(DS, "jst_annual")
    if iso is not None:
        df = df[df.iso == iso]
    df = df.assign(date=pd.to_datetime(df.year.astype(str) + "-12-31"))
    return df.set_index("date").sort_values(["iso", "year"])
