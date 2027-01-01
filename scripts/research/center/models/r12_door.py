"""models-r12: the only door to funding and prices of coins. It refuses what must stay closed.

Everything that has a direction (funding, gap, prices) comes only for bars that END inside a
learning quarter. Trade, age and spread come as finished numbers for all days: they say nothing
about a direction. 2025 and 2026 are not in the tables at all.

Prices of a quarter are divided by the coin's own first price in it, and an empty row stands between
quarters: two levels across a closed quarter would give its return away (the skeptic's find).
Months without a file of funding are empty, not zero.

``pairs()`` joins a perpetual with the same coin on the spot market. One contract may hold 1,000
coins (1000SHIB); ``units`` brings both to the same coin.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
HALVES = ROOT / "config/research/ca_staked_hedge_halves.yaml"
DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)
STABLE = {"USDC", "BUSD", "TUSD", "FDUSD", "USDT", "DAI", "USDP", "UST", "USTC"}
INDEX = {"DEFIUSDT", "BTCDOMUSDT", "FOOTBALLUSDT", "BLUEBIRDUSDT"}  # baskets, no coins


class Closed(Exception):
    """Something the workshop must not see."""


def _own_draw():
    """``draw`` of this folder: other departments have a program of the same name."""
    here = Path(__file__).with_name("r12_halves.py")
    spec = importlib.util.spec_from_file_location("ml_r12_halves_for_door", here)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.draw


@cache
def learning() -> tuple[pd.Period, ...]:
    if not HALVES.exists():
        raise Closed("the lot has not been drawn")
    lot = yaml.safe_load(HALVES.read_text())
    if lot != _own_draw()(lot["seed"]):
        raise Closed("the file is not the draw of its seed")
    return tuple(pd.Period(q, "Q") for q in lot["quarters_learning"])


def quarter(times: pd.DatetimeIndex) -> pd.PeriodIndex:
    return (times - pd.Timedelta(seconds=1)).to_period("Q")


def mask(times: pd.DatetimeIndex) -> np.ndarray:
    """A bar that ends at 00:00 belongs to the day before."""
    return quarter(times).isin(learning())


def _tables():
    sys.path[:0] = [str(ROOT / "scripts/nl"), str(ROOT / "scripts/data")]
    from crypto_base import tables

    return tables


def _folder(market: str) -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / f"nl_results/crypto_base/dev/{market}_60"


@cache
def coins(market: str) -> pd.DataFrame:
    """One line for each row of the tables, in their order; ``name`` is unique."""
    c = pd.read_csv(_folder(market).parent / "coins.csv").query("market == @market")
    c = c.reset_index(drop=True)
    n = c.groupby("symbol").cumcount()
    c["name"] = [s if k == 0 else f"{s}#{k}" for s, k in zip(c.symbol, n, strict=True)]
    return c


def _units(symbol: str) -> int:
    for u in (1_000_000, 1000):
        if symbol.startswith(str(u)) and symbol[len(str(u))].isalpha():
            return u
    return 1


def _base(symbol: str) -> str:
    u = _units(symbol)
    return symbol[len(str(u)) :] if u > 1 else symbol


@cache
def pairs() -> pd.DataFrame:
    """Index = perpetual; ``asset``, ``spot`` (name on the spot market or None), ``units`` = coins
    of the spot quote in one contract. Joined only where asset and ticker agree."""
    um, sp = coins("um"), coins("spot")
    out = []
    for r in um.itertuples():
        if r.asset.split("#")[0] in STABLE or r.symbol in INDEX:
            continue
        s = sp[(sp.asset == r.asset) & (sp.symbol.map(_base) == _base(r.symbol))]
        spot = s.name.iloc[0] if len(s) else None
        units = _units(r.symbol) / _units(s.symbol.iloc[0]) if len(s) else np.nan
        out.append((r.name, r.asset, r.symbol, spot, units))
    return pd.DataFrame(out, columns=["perp", "asset", "symbol", "spot", "units"]).set_index("perp")


def _raw(market: str, field: str) -> tuple[np.ndarray, pd.DatetimeIndex]:
    x = np.load(_folder(market) / f"{field}.npy", mmap_mode="r")
    return x, _tables().grid(market, 60)


@cache
def _hours(market: str, field: str) -> pd.DataFrame:
    """Hourly table, rows = end of the bar, learning quarters only. Nothing closed is loaded."""
    x, t = _raw(market, field)
    k = mask(t)
    return pd.DataFrame(np.asarray(x[:, k], float).T, t[k], list(coins(market)["name"]))


def rebased(perp: pd.DataFrame, spot: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Both divided by the spot's first price in the quarter (the perpetual's own where no spot
    exists); an empty row half a second after each quarter."""
    out = ([], [])
    for _, p in perp.groupby(quarter(perp.index)):
        s = spot.loc[p.index]
        first = s.bfill().iloc[0].fillna(p.bfill().iloc[0])
        gap = pd.DataFrame(np.nan, [p.index[-1] + pd.Timedelta(milliseconds=500)], p.columns)
        out[0].extend([p / first, gap])
        out[1].extend([s / first, gap])
    return pd.concat(out[0]), pd.concat(out[1])


@cache
def prices() -> tuple[pd.DataFrame, pd.DataFrame]:
    """(perpetual, coin) at the end of each hour, columns = perpetuals, for the same coin."""
    p = pairs()
    perp = _hours("um", "close")[list(p.index)]
    spot = _hours("spot", "close").reindex(columns=p.spot.fillna("none").to_list())
    spot.columns = p.index
    return rebased(perp, spot * p.units)


@cache
def _funding_months() -> dict[str, set[pd.Period]]:
    """Months for which the archive has a file of funding, by symbol; names only, none opened."""
    files = _tables().planned("A", "fundingRate")
    return {s: {pd.Period(f["date"][:7], "M") for f in v} for (_, s), v in files.items()}


@cache
def funding() -> pd.DataFrame:
    """Rate paid by the buyer at each hour (0 between payments), empty where no file exists."""
    p, x = pairs(), _hours("um", "funding")
    x = x[list(p.index)].copy()
    month = (x.index - pd.Timedelta(seconds=1)).to_period("M")
    for name in x:
        x.loc[~month.isin(_funding_months().get(p.symbol[name], set())), name] = np.nan
    return x


@cache
def _usd(market: str) -> pd.DataFrame:
    """Dollars traded each day, all days (row = the day)."""
    x, t = _raw(market, "quote")
    day = (t - pd.Timedelta(seconds=1)).floor("D")
    first = np.flatnonzero(np.r_[True, day[1:] != day[:-1]])
    s = np.add.reduceat(np.nan_to_num(np.asarray(x, float)), first, axis=1)
    return pd.DataFrame(s.T, day[first], list(coins(market)["name"]))


@cache
def usual(market: str) -> pd.DataFrame:
    """Middle of the daily trade over 30 days, dollars, known at the end of the day."""
    usd = _usd(market)
    return usd.where(usd > 0).rolling(30, min_periods=20).median()


@cache
def listed(floor: float = 5e6, age: int = 30) -> pd.DataFrame:
    """Perpetuals with at least ``floor`` dollars of usual trade and ``age`` days, 2021 to 2024."""
    usd = _usd("um").loc[:, list(pairs().index)]
    ok = (usual("um")[usd.columns] >= floor) & ((usd > 0).cumsum() >= age) & (usd > 0)
    return ok[(ok.index >= "2021-01-01") & (ok.index < "2025-01-01")]


__all__ = ["Closed", "funding", "learning", "listed", "pairs", "prices", "quarter", "usual"]
