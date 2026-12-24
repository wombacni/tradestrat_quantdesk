"""Loaders of the sets added on 24 Dec 2026 (``build_archive.py``; one sheet per set in
docs/research/next-level/data/). Curve, rate and put/call rows are dated by the observation day,
not by the day of publication."""

from __future__ import annotations

import common
import pandas as pd

CURVES = ("ust_gsw", "jgb_mof", "boe_curves", "bund_curve")


def _between(d: pd.DataFrame, start, end) -> pd.DataFrame:
    if start is not None:
        d = d[d.date >= pd.Timestamp(start)]
    if end is not None:
        d = d[d.date <= pd.Timestamp(end)]
    return d


def load_yield_curve(dataset: str, curve: str | None = None, start=None, end=None
                     ) -> pd.DataFrame:
    """Long table ``date, curve, maturity, yield_pct`` of one of ``CURVES``. Curve names: ``par``
    and ``zero`` (ust_gsw), ``jgb_compound_yield``, ``gilt_nominal_spot`` and ``ois_spot``
    (boe_curves), ``bund_zero_svensson``. Compounding differs: see the sheet."""
    d = common.read_clean(dataset, "curve")
    if curve is not None:
        d = d[d.curve == curve]
    return _between(d, start, end)


def load_bond_returns_computed(dataset: str, maturity: int, start=None, end=None
                               ) -> pd.DataFrame:
    """COMPUTED, not traded: daily total return (decimal, in the curve's currency) of a
    constant-maturity par bond of 2, 5, 10 or 30 years, indexed by ``date``."""
    d = common.read_clean(dataset, "total_return_computed")
    d = _between(d[d.maturity == maturity], start, end)
    return d.set_index("date").sort_index()


def load_policy_rates(freq: str = "daily", area: str | None = None) -> pd.DataFrame:
    """BIS central bank policy rates (percent), ``date, area, area_name, rate``."""
    d = common.read_clean("bis_policy_rates", f"policy_{freq}")
    return d if area is None else d[d.area == area]


def load_policy_differential_usd(freq: str = "daily", area: str | None = None) -> pd.DataFrame:
    """Policy rate of ``area`` minus the US rate of the same day (percentage points)."""
    d = common.read_clean("bis_policy_rates", f"differential_usd_{freq}")
    return d if area is None else d[d.area == area]


def load_commodity_prices_monthly(columns: list[str] | None = None) -> pd.DataFrame:
    """World Bank Pink Sheet, USD, monthly AVERAGE prices (not month ends), from 1960-01."""
    d = common.read_clean("worldbank_pinksheet", "monthly_wide")
    return d if columns is None else d[columns]


def load_put_call(product: str | None = None) -> pd.DataFrame:
    """Cboe put/call volume and ratio (total, equity, index, vix), 1995 to 2019-10-04."""
    d = common.read_clean("cboe_putcall", "putcall_daily")
    return d if product is None else d[d["product"] == product].set_index("date")


def load_sec_table(dataset: str, table: str, columns: list[str] | None = None, filters=None
                   ) -> pd.DataFrame:
    """A tidy table of ``sec_insider_trading``, ``sec_nport_holdings`` or ``sec_13f``. Use
    ``knowledge_date`` / ``filed_date`` as the day a row was public, never the event date."""
    path = common.dataset_dir(dataset) / "clean" / f"{table}.parquet"
    return pd.read_parquet(path, columns=columns, filters=filters)
