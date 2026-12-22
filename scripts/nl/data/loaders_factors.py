"""Loaders for the factor replication datasets (``french``, ``aqr``, ``osap``, ``jkp``).

Common rules: DatetimeIndex named ``date`` (end of the holding period), float64, returns in
DECIMAL, missing values NaN. All of these series are RESEARCH REPLICATION data: gross of trading
costs, built from stocks a small account mostly cannot trade or short, revised with each new data
vintage and published weeks to months after the period they describe. Never use them as a live
signal. ``available`` marks an ASSUMED first date of use (period end plus a lag); old vintages
are not available, so a true point-in-time history cannot be rebuilt.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))

from common import dataset_dir, read_clean  # noqa: E402

# assumed months between the end of a period and its publication (not stated by the provider)
FRENCH_LAG_MONTHS = 2


def add_available(df: pd.DataFrame, lag_months: int) -> pd.DataFrame:
    """Add ``available``: month end ``lag_months`` after each row's date (an assumption)."""
    out = df.copy()
    idx = pd.DatetimeIndex(out.index)
    out["available"] = idx + pd.offsets.MonthEnd(0) + pd.offsets.MonthEnd(lag_months)
    return out


def to_wide(long: pd.DataFrame, column: str = "series") -> pd.DataFrame:
    """Tidy (date index, ``column``, ``value``) to a date x series float frame, source order."""
    order = list(dict.fromkeys(long[column]))
    wide = long.pivot(columns=column, values="value").reindex(columns=order)
    wide.columns.name = None
    wide.index.name = "date"
    return wide.astype("float64")


# ---------------------------------------------------------------- french

def french_tables() -> pd.DataFrame:
    """Manifest of all French tables: name, kind (return or raw), frequency, title, range."""
    return read_clean("french", "_tables")


def load_french(file: str, table: str | None = None, *, as_of: str | None = None,
                lag_months: int = FRENCH_LAG_MONTHS) -> pd.DataFrame:
    """One French table as a wide frame.

    ``file`` is the lower-case file stem, e.g. ``"25_portfolios_5x5_daily"``; ``table`` e.g.
    ``"vw_returns_daily"`` (default: the file's first table). Return tables are decimal returns
    over the period ending on ``date``; ``n_firms``, ``avg_firm_size`` (USD millions) and ratio
    tables keep the source units. ``as_of`` keeps only rows that would have been published by
    then, assuming ``lag_months``; the values are still today's vintage.

    Daily momentum and reversal portfolios are formed with data through the previous close and
    held from that close (lag 0 in this project's terms). The authors forbid redistribution:
    never commit or publish the series.
    """
    if table is None:
        m = french_tables()
        names = m.loc[m["file"] == file, "table"]
        if names.empty:
            raise KeyError(f"no French file {file!r}")
        name = names.iloc[0]
    else:
        name = f"{file}__{table}"
    wide = to_wide(read_clean("french", name))
    if as_of is not None:
        avail = add_available(wide, lag_months)["available"]
        wide = wide[avail <= pd.Timestamp(as_of)]
    return wide


_US_FILES = {
    "ff3": "f-f_research_data_factors",
    "ff5": "f-f_research_data_5_factors_2x3",
    "mom": "f-f_momentum_factor",
    "st_rev": "f-f_st_reversal_factor",
    "lt_rev": "f-f_lt_reversal_factor",
}
_RENAME = {"Mkt-RF": "mkt_rf", "SMB": "smb", "HML": "hml", "RMW": "rmw", "CMA": "cma",
           "RF": "rf", "Mom": "mom", "WML": "mom", "ST_Rev": "st_rev", "LT_Rev": "lt_rev"}


def french_us_factors(freq: str = "daily", model: str = "ff5", **kw) -> pd.DataFrame:
    """US factors, decimal returns: ``model`` in ff3, ff5, mom, st_rev, lt_rev, or ``all``.

    ``all`` joins FF5 (from 1963-07) with momentum and the two reversal factors (outer join;
    FF5 ``smb`` differs slightly from the FF3 ``smb``). Columns: mkt_rf, smb, hml, rmw, cma,
    rf, mom, st_rev, lt_rev.
    """
    if freq not in ("daily", "monthly"):
        raise ValueError("freq must be 'daily' or 'monthly'")
    if model == "all":
        parts = [french_us_factors(freq, m, **kw) for m in ("ff5", "mom", "st_rev", "lt_rev")]
        return pd.concat(parts, axis=1, sort=True)
    file = _US_FILES[model] + ("_daily" if freq == "daily" else "")
    df = load_french(file, f"factors_{freq}", **kw)
    return df.rename(columns=_RENAME)


def french_intl_factors(region: str, freq: str = "daily", model: str = "ff5", **kw
                        ) -> pd.DataFrame:
    """International factors (USD, excess over the US T-bill), decimal returns.

    ``region``: developed, developed_ex_us, europe, japan, asia_pacific_ex_japan,
    north_america, emerging (monthly only). ``model``: ff3 (not emerging), ff5, mom.
    Markets close at different times: do not mix daily international and US rows as if
    they were simultaneous.
    """
    region = region.lower()
    name = {"ff3": "3_factors", "ff5": "5_factors", "mom": "mom_factor"}[model]
    file = f"{region}_{name}" + ("_daily" if freq == "daily" else "")
    df = load_french(file, f"factors_{freq}", **kw)
    return df.rename(columns=_RENAME)


# ---------------------------------------------------------------- aqr

AQR_LAG_MONTHS = 2  # the AQR data library states a lag of about two months


def aqr_tables() -> pd.DataFrame:
    """Manifest of all AQR tables: table name, source file and sheet, frequency, range."""
    return read_clean("aqr", "_tables")


def load_aqr(file: str, sheet: str | None = None, *, as_of: str | None = None,
             lag_months: int = AQR_LAG_MONTHS) -> pd.DataFrame:
    """One AQR sheet as a wide frame (decimal returns; ``me_t_1`` sheets are market values).

    ``file`` is the slug of the file name, e.g. ``"time_series_momentum_factors_monthly"``,
    ``sheet`` the slug of the sheet (default: the file's first sheet). Monthly dates are moved
    to calendar month end. ``me_t_1`` and ``rf`` sheets are stamped with the month they are used
    in, so they can reach beyond the last return. Hypothetical portfolios of academic papers,
    gross of costs; the whole history is restated with every update. ``as_of`` as in
    :func:`load_french`.

    Daily sheets also carry rows on US market holidays (the USA value there is minus the
    risk-free rate): restrict to an exchange calendar before using daily data.
    """
    if sheet is None:
        m = aqr_tables()
        names = m.loc[m["file"] == file, "table"]
        if names.empty:
            raise KeyError(f"no AQR file {file!r}")
        name = names.iloc[0]
    else:
        name = f"{file}__{sheet}"
    wide = to_wide(read_clean("aqr", name))
    if as_of is not None:
        avail = add_available(wide, lag_months)["available"]
        wide = wide[avail <= pd.Timestamp(as_of)]
    return wide


def aqr_tsmom(original: bool = False, **kw) -> pd.DataFrame:
    """Time-series momentum factors (monthly excess returns, decimal): TSMOM and by asset class.

    ``original`` returns the static sample of Moskowitz, Ooi and Pedersen (2012), to 2009-12.
    """
    kind = "original_paper_data" if original else "factors_monthly"
    return load_aqr(f"time_series_momentum_{kind}", "tsmom_factors", **kw)


def aqr_factor(name: str, freq: str = "monthly", region: str = "USA", **kw) -> pd.Series:
    """One AQR equity factor for one country or region (decimal returns).

    ``name``: bab, qmj, hml_devil, hml_ff, smb, umd, mkt. ``region``: a column of the sheet,
    e.g. ``"USA"``, ``"Global"``, ``"Global Ex USA"``, ``"Europe"``, ``"JPN"``.
    """
    base = "quality_minus_junk_factors" if name == "qmj" else (
        "betting_against_beta_equity_factors" if name == "bab"
        else "the_devil_in_hmls_details_factors")
    sheet = {"bab": "bab_factors", "qmj": "qmj_factors"}.get(name, name)
    return load_aqr(f"{base}_{freq}", sheet, **kw)[region].rename(name)


# ---------------------------------------------------------------- osap

# assumed lag: the October 2026 release holds returns to 2025-12 (CRSP/Compustat vintage)
OSAP_LAG_MONTHS = 10


def osap_signaldoc() -> pd.DataFrame:
    """Signal documentation: acronym, authors, publication year, sample period, class."""
    return read_clean("osap", "signaldoc")


def load_osap_ls(*, as_of: str | None = None, lag_months: int = OSAP_LAG_MONTHS
                 ) -> pd.DataFrame:
    """Original-paper long-short returns, monthly, decimal, one column per signal.

    Signs follow the original papers (long the high-expected-return side). Gross of costs,
    mostly equal weighted small stocks; ``as_of`` as in :func:`load_french`. A signal's months
    before ``SampleEndYear``/publication are in sample for the paper, not evidence.
    """
    df = read_clean("osap", "ls_op_monthly")
    if as_of is not None:
        df = df[add_available(df, lag_months)["available"] <= pd.Timestamp(as_of)]
    return df


def load_osap_ports(signal: str, *, variant: str = "op", daily: bool = False,
                    port: str | None = None, as_of: str | None = None,
                    lag_months: int = OSAP_LAG_MONTHS) -> pd.DataFrame:
    """All portfolios of one signal as a wide frame (columns ``01``.. and ``LS``), decimal.

    ``variant`` monthly: op, deciles, decilesew, decilesvw, quintiles, quintilesew,
    quintilesvw, ff93style, liqscreen_price_gt_5, liqscreen_me_gt_nyse20pct,
    liqscreen_nyseonly, liqscreen_vwforce, holdper_1/3/6/12.
    ``daily=True``: predictor, predictorvw, ctspredictordecile[vw], ctspredictorquintile[vw]
    (predictor means the original-paper implementation). Monthly dates are month ends.
    A month's return runs from the close on which the signal is dated (lag 0 in this project's
    terms). ``as_of`` as in :func:`load_french`.
    """
    if daily:
        name = "daily_" + ("predictor" if variant == "op" else variant)
    else:
        name = "ports_" + variant
    path = dataset_dir("osap") / "clean" / f"{name}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run build_factors.py osap")
    filters = [("signalname", "==", signal)]
    if port is not None:
        filters.append(("port", "==", port))
    long = pd.read_parquet(path, columns=["signalname", "port", "date", "ret"],
                           filters=filters)
    if long.empty:
        raise KeyError(f"no portfolios for {signal!r} in {name}")
    wide = long.pivot(index="date", columns="port", values="ret").astype("float64")
    wide.columns = [str(c) for c in wide.columns]
    wide.index.name = "date"
    if as_of is not None:
        wide = wide[add_available(wide, lag_months)["available"] <= pd.Timestamp(as_of)]
    return wide


# ---------------------------------------------------------------- jkp

# assumed: the files built in November 2026 end in December 2025
JKP_LAG_MONTHS = 12


def load_jkp(table: str, *, location: str | list[str] | None = None,
             name: str | list[str] | None = None, start: str | None = None,
             end: str | None = None, as_of: str | None = None,
             lag_months: int = JKP_LAG_MONTHS) -> pd.DataFrame:
    """Rows of one JKP table (tidy: location, name, weighting, ret, n_stocks ...), date index.

    ``table`` e.g. ``usa_all_factors_daily_vw_cap``, ``all_regions_all_themes_monthly_vw_cap``,
    ``all_countries_mkt_monthly_vw_cap``, ``portfolios__usa_all_factors_monthly_vw_cap``.
    Returns are decimal, in USD, excess of the US T-bill; factor signs follow the original
    papers. CC BY-NC 4.0 (non-commercial, cite Jensen, Kelly and Pedersen).
    Filter by ``location``/``name``: the all-countries daily table has 56 million rows.
    ``as_of`` as in :func:`load_french` (today's vintage, assumed lag of ``lag_months``).
    """
    path = dataset_dir("jkp") / "clean" / f"{table}.parquet"
    if not path.exists():
        raise FileNotFoundError(f"{path} is missing: run build_factors.py jkp")
    filters = []
    for col, val in (("location", location), ("name", name)):
        if val is not None:
            filters.append((col, "in", [val] if isinstance(val, str) else list(val)))
    if start is not None:
        filters.append(("date", ">=", pd.Timestamp(start)))
    if end is not None:
        filters.append(("date", "<=", pd.Timestamp(end)))
    df = pd.read_parquet(path, filters=filters or None)
    df = df.set_index("date").sort_index(kind="stable")
    if as_of is not None:
        df = df[add_available(df, lag_months)["available"] <= pd.Timestamp(as_of)]
    return df


def jkp_wide(df: pd.DataFrame, column: str = "name", value: str = "ret") -> pd.DataFrame:
    """Pivot a :func:`load_jkp` result of one location (or one name) to date x ``column``."""
    out = df.pivot(columns=column, values=value)
    out.columns.name = None
    return out.astype("float64")
