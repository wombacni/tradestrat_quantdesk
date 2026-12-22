"""Data of candidate ind_trend: the loaders that bench.guard calls, and the benchmark series.

``fetch(start, end) -> {"prices", "rf", "extra": {"market": level}}``; every loader cuts at
``end`` itself, before anything is chained or computed. Nothing here computes performance, and no
series from here may be written into the repository (licence).

* :func:`fetch_us` - French 48 industries, value weighted, chained; rf of the French daily ff3
  table; market = mkt_rf + rf. Development, locked period and us_1946_1999.
* :func:`fetch_countries` - 24 country indices on SPY sessions, last known close; 0.025/252 added
  to every session's return of the price indices; US T-bill (tbill_daily on DTB3); market = daily
  equal-weight mean of the countries that have a return.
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
from bench import series  # noqa: E402

from quantdesk import store  # noqa: E402
from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402
from tests_ind_trend import rule  # noqa: E402

FRENCH_FILE, FRENCH_TABLE = "48_industry_portfolios_daily", "vw_returns_daily"

# one per country, in the order of the frozen text (config/research/ind_trend.yaml)
COUNTRIES = tuple(rule.CONFIG["country_set"]["symbols"])
TOTAL_RETURN = tuple(rule.CONFIG["country_set"]["total_return"])
DIVIDEND_ADD = rule.CONFIG["country_set"]["dividend_year"] / 252   # per session, price indices


def chain(returns: pd.DataFrame) -> pd.DataFrame:
    """Total-return levels from daily returns (``bench.series.levels``).

    A missing return inside a series is a day without a price: the level is NaN there, and the
    next return continues from the last level."""
    started = returns.notna().cumsum() > 0
    holes = returns.isna() & started
    return series.levels(returns.mask(holes, 0.0)).mask(holes)


def _slice(data: dict, start) -> dict:
    if start is None:
        return data
    day = pd.Timestamp(start)
    return {"prices": data["prices"].loc[day:], "rf": data["rf"].loc[day:],
            "extra": {k: v.loc[day:] for k, v in data["extra"].items()}}


# ------------------------------------------------------------------ United States (French)
def french48(end) -> pd.DataFrame:
    wide = loaders_factors.load_french(FRENCH_FILE, FRENCH_TABLE)
    return wide.loc[:pd.Timestamp(end)]


def french_ff3(end) -> pd.DataFrame:
    """Columns mkt_rf, smb, hml, rf: decimal daily returns."""
    return loaders_factors.french_us_factors("daily", "ff3").loc[:pd.Timestamp(end)]


def fetch_us(start, end) -> dict:
    returns = french48(end)
    factors = french_ff3(end).reindex(returns.index)
    if factors[["mkt_rf", "rf"]].isna().to_numpy().any():
        raise ValueError("the ff3 table misses dates of the industry table")
    prices = chain(returns)
    market = chain((factors["mkt_rf"] + factors["rf"]).to_frame("market"))["market"]
    return _slice({"prices": prices, "rf": factors["rf"].rename("rf"),
                   "extra": {"market": market}}, start)


# ------------------------------------------------------------------------- country indices
def store_root() -> Path:
    env = os.environ.get("QUANTDESK_STORE")
    return Path(env) if env else common.ext_root().parent


def rates(end) -> pd.Series:
    """DTB3 in percent a year by observation date (the repository's rate store)."""
    out = store.read_rates(store_root())
    if out.empty:
        raise ValueError(f"no rates under {store_root()}: set QUANTDESK_STORE")
    return out.loc[:pd.Timestamp(end)]


def spy_table(end) -> pd.Series:
    """SPY ``adj_close`` on every session up to ``end``: the calendar of the country set."""
    d = loaders_xasset.load_etf_daily(["SPY"], end=str(pd.Timestamp(end).date()))
    return d["adj_close"].dropna().sort_index()


def index_closes(end) -> pd.DataFrame:
    """Local closes of the 24 indices (date x symbol), NaN on days a market has none."""
    d = loaders_xasset.load_index_daily(list(COUNTRIES), end=str(pd.Timestamp(end).date()))
    return d.pivot(columns="symbol", values="close").sort_index().reindex(columns=list(COUNTRIES))


def country_returns(closes: pd.DataFrame, sessions: pd.DatetimeIndex) -> pd.DataFrame:
    """Return of every country on every session: last known close (dated on or before the
    session), plus DIVIDEND_ADD for price indices. NaN up to and including the first session
    with a known close."""
    known = closes.reindex(closes.index.union(sessions)).ffill().reindex(sessions)
    out = known / known.shift(1) - 1.0
    add = pd.Series({c: 0.0 if c in TOTAL_RETURN else DIVIDEND_ADD for c in out.columns})
    return out + add


def basket(returns: pd.DataFrame) -> pd.Series:
    """Equal-weight mean over all countries that have a return that session (B2)."""
    return returns.mean(axis=1).rename("market")


def fetch_countries(start, end) -> dict:
    sessions = spy_table(end).index
    returns = country_returns(index_closes(end), sessions)
    prices = chain(returns)
    market = chain(basket(returns).to_frame())["market"]
    rf = tbill_daily(rates(end), sessions).rename("rf")
    return _slice({"prices": prices, "rf": rf, "extra": {"market": market}}, start)


# ------------------------------------------------------------------ benchmarks (statistics only)
def spy_total(end) -> pd.Series:
    """Daily total return of SPY."""
    return spy_table(end).pct_change(fill_method=None).iloc[1:].rename("spy")


def us_mkt_rf(end) -> pd.Series:
    """The French market factor (excess of the T-bill)."""
    return french_ff3(end)["mkt_rf"].rename("mkt_rf")


# ------------------------------------------------------------- shape checks before a read
def check_sources(country_end) -> dict:
    """Load every source with a cut before any period (no number of any period is touched)
    and check shapes, so that a missing file or column stops the run BEFORE a one-time read.

    ``country_end``: the last day the country set needs, to check that the rates reach it."""
    out = {}
    for name, fetch, end, columns in (("us", fetch_us, "1945-12-31", 48),
                                      ("countries", fetch_countries, "1994-12-30",
                                       len(COUNTRIES))):
        got = fetch(None, pd.Timestamp(end))
        prices = got["prices"]
        if prices.shape[1] != columns or prices.index[-1] > pd.Timestamp(end):
            raise ValueError(f"{name}: unexpected shape or dates {prices.shape}")
        if not prices.index.difference(got["rf"].index).empty or not np.isfinite(got["rf"]).all():
            raise ValueError(f"{name}: rf does not cover the price dates")
        out[name] = {"rows": int(len(prices)), "columns": int(prices.shape[1])}
    last_rate = store.read_rates(store_root()).index[-1]
    if (pd.Timestamp(country_end) - last_rate).days > 20:
        raise ValueError(f"the rates end on {last_rate.date()}, too early for {country_end}")
    out["rates_last"] = str(last_rate.date())
    for name, got in (("spy", spy_total("1994-12-30")), ("mkt_rf", us_mkt_rf("1945-12-31"))):
        if got.empty:
            raise ValueError(f"no {name} series")
    return out
