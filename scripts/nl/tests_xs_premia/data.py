"""Data of candidate xs_premia: the loaders that bench.guard calls, and the reference series.

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader cuts at ``end`` itself, before
anything is chained or computed. Nothing here computes performance, and no series from here may be
written into the repository (licence).

* :func:`fetch_etf` - the 40 ETFs: ``adj_close`` as total return; split-adjusted ``close`` and
  ``dividend`` per share (same split basis) as extras; T-bill (tbill_daily on DTB3). Development
  and locked period.
* :func:`etf_as_traded` - price, dividend and split ratio as traded, for the whole-share run.

The futures replication set is loaded by ``futures_rule.FuturesData``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT / "scripts" / "nl" / "data", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import common  # noqa: E402  (scripts/nl/data)
import loaders_factors  # noqa: E402
import loaders_xasset  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402
from tests_xs_premia import rule, sessions  # noqa: E402

ETFS = tuple(rule.names_of(rule.ETF_BUCKETS))
BASE = "SPY"                      # alpha base and the calendar of the ETF dataset
FIELDS = ("adj_close", "close", "dividend")
FACTORS = ("mkt_rf", "smb", "hml", "mom")


def store_root() -> Path:
    env = os.environ.get("QUANTDESK_STORE")
    return Path(env) if env else common.ext_root().parent


def rates(end=None) -> pd.Series:
    """DTB3 in percent a year by observation date (the repository's rate store)."""
    out = store.read_rates(store_root())
    if out.empty:
        raise ValueError(f"no rates under {store_root()}: set QUANTDESK_STORE")
    return out if end is None else out.loc[: pd.Timestamp(end)]


def tbill(index: pd.DatetimeIndex) -> pd.Series:
    """T-bill return of each date of ``index`` (rates cut at the last of them)."""
    return tbill_daily(rates(index[-1]), index).rename("rf")


def etf_wide(names, fields, end=None) -> dict:
    """{field: date x ticker} up to ``end``; raises if a ticker has no row at all."""
    last = None if end is None else str(pd.Timestamp(end).date())
    long = loaders_xasset.load_etf_daily(list(names), end=last)
    absent = [n for n in names if n not in set(long["ticker"])]
    if absent:
        raise ValueError(f"no ETF rows up to {last} for {absent}")
    return {f: long.pivot(columns="ticker", values=f).sort_index().reindex(columns=list(names))
            for f in fields}


def etf_dict(wide: dict, start=None) -> dict:
    """The fetch result from the wide tables of :func:`etf_wide` (``FIELDS``)."""
    prices = wide["adj_close"]
    out = {"prices": prices, "rf": tbill(prices.index),
           "extra": {"close": wide["close"], "dividend": wide["dividend"]}}
    if start is None:
        return out
    day = pd.Timestamp(start)
    return {"prices": out["prices"].loc[day:], "rf": out["rf"].loc[day:],
            "extra": {k: v.loc[day:] for k, v in out["extra"].items()}}


def fetch_etf(start, end) -> dict:
    """The panel of the ETF form. Funds that do not yet trade have NaN."""
    return etf_dict(etf_wide(ETFS, FIELDS, end), start)


def as_traded(close: pd.DataFrame, dividend: pd.DataFrame, split: pd.DataFrame) -> dict:
    """Undo the source's split adjustment. All three tables are on the split basis of the last
    row of ``split`` (which may run past the others): price and dividend of day t are multiplied
    by the ratios of all splits with an ex-date after t. ``splits``: the ratio on its ex-date."""
    ratio = split.where(split > 0).fillna(1.0)
    later = ratio.iloc[::-1].cumprod().iloc[::-1].shift(-1).fillna(1.0)
    factor = later.reindex(close.index)
    if factor.isna().to_numpy().any():
        raise ValueError("the split table misses dates of the prices")
    return {"close": close * factor, "dividends": dividend * factor,
            "splits": ratio.reindex(close.index)}


def etf_as_traded(end) -> dict:
    """``close``, ``dividends``, ``splits`` as traded up to ``end``. Uses the split events (dates
    and ratios only) after ``end``, because the source's close is adjusted for them."""
    wide = etf_wide(ETFS, ("close", "dividend"), end)
    split = etf_wide(ETFS, ("split",))["split"]
    return as_traded(wide["close"], wide["dividend"].fillna(0.0), split)


# ------------------------------------------------------------- reference series (statistics only)
def spy_excess(end) -> pd.Series:
    """Daily total return of SPY minus the T-bill, on SPY's dates."""
    level = etf_wide((BASE,), ("adj_close",), end)["adj_close"][BASE].dropna()
    total = level.pct_change(fill_method=None)
    return (total - tbill(level.index)).iloc[1:].rename("spy")


def us_factors(end) -> pd.DataFrame:
    """French daily mkt_rf, smb, hml and mom (decimal) up to ``end`` or the end of the library."""
    three = loaders_factors.french_us_factors("daily", "ff3")
    mom = loaders_factors.french_us_factors("daily", "mom")
    out = pd.concat([three, mom], axis=1)[list(FACTORS)].dropna()
    return out.loc[: pd.Timestamp(end)]


# ------------------------------------------------------------- shape checks before a read
def check_calendar() -> dict:
    """Dates only: every date of SPY is a planned NYSE session, and the planned sessions without
    a date are the unplanned closures of the config."""
    last = loaders_xasset.load_etf_daily([BASE]).index.sort_values()
    planned = sessions.etf_calendar(last)
    inside = planned[(planned >= last[0]) & (planned <= last[-1])]
    absent = inside.difference(last)
    known = sessions.unplanned_closures()
    known = known[(known >= last[0]) & (known <= last[-1])]
    if not absent.equals(known):
        raise ValueError(f"planned sessions without a price: {[str(d.date()) for d in absent]}")
    return {"first": str(last[0].date()), "last": str(last[-1].date()),
            "unplanned_closures": int(len(known))}


def check_sources(cut="2008-12-31", rates_needed=None) -> dict:
    """Load every ETF source with a cut before any period (no number of any period is touched;
    by then every fund trades) and check shapes, so that a missing file, fund or column stops the
    run BEFORE a one-time read."""
    out = {"calendar": check_calendar()}
    got = fetch_etf(None, cut)
    prices = got["prices"]
    if list(prices.columns) != list(ETFS) or prices.index[-1] > pd.Timestamp(cut):
        raise ValueError(f"ETF panel: unexpected shape or dates {prices.shape}")
    for name, frame in got["extra"].items():
        if not frame.index.equals(prices.index) or list(frame.columns) != list(ETFS):
            raise ValueError(f"ETF extra {name}: not on the price dates")
    if not np.isfinite(got["rf"]).all():
        raise ValueError("rf does not cover the price dates")
    out["etf"] = {"rows": int(len(prices)), "columns": int(prices.shape[1])}
    for name, series in (("spy", spy_excess(cut)), ("factors", us_factors(cut))):
        if series.empty:
            raise ValueError(f"no {name} series")
    last_rate = rates().index[-1]
    if rates_needed is not None and (pd.Timestamp(rates_needed) - last_rate).days > 20:
        raise ValueError(f"the rates end on {last_rate.date()}, too early for {rates_needed}")
    out["rates_last"] = str(last_rate.date())
    return out
