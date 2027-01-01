"""masters-r12: the only door to prices and positions. It refuses what the workshop must not see.

``returns(good)`` and ``curve(good)`` give learning years of learning units, nothing else. The first
day of each year has no return: it would need a price of the year before. ``positions(good)`` gives
the weekly report of learning units to the end of 2014 in all years, because a 52-week mean needs
them and a position is no return.
"""

from __future__ import annotations

import os
from functools import cache
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[4]
GOODS = yaml.safe_load((ROOT / "config/research/ma_positions_ground.yaml").read_text())["goods"]
HALVES = yaml.safe_load((ROOT / "config/research/ma_positions_halves.yaml").read_text())
LEARN = [g for g, s in GOODS.items() if s["unit"] in HALVES["units_learning"]]
LAST = pd.Timestamp("2014-12-31")


class Closed(Exception):
    """Something the workshop must not see."""


def is_open(good: str, year: int) -> bool:
    return GOODS[good]["unit"] in HALVES["units_learning"] and year in HALVES["years_learning"]


def _clean(name: str) -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies/clean" / f"{name}.parquet"


@cache
def _prices() -> pd.DataFrame:
    """Prices cut to open cells while loading: nothing closed is ever in memory after this line."""
    p = pd.read_parquet(_clean("carver_multiple"), filters=[("market", "in", LEARN)])
    p.index = pd.to_datetime(p.index)
    return p[p.index.year.isin(HALVES["years_learning"]) & (p.index.day_of_week < 5)]


def curve(good: str, year: int | None = None) -> pd.DataFrame:
    """Held, nearer and next contract with their months, learning cells only."""
    if GOODS[good]["unit"] not in HALVES["units_learning"]:
        raise Closed(f"{good} is withheld")
    if year is not None and not is_open(good, year):
        raise Closed(f"{good} {year}")
    p = _prices()
    d = p[p.market == good].sort_index()
    d = d[~d.index.duplicated(keep="last")]
    return d if year is None else d[d.index.year == year]


def one_contract(d: pd.DataFrame) -> pd.Series:
    """Daily return within one contract; a roll uses the day before's price of the new contract."""
    before = d.shift(1)
    same = d.price_contract == before.price_contract
    rolled = ~same & (d.price_contract == before.forward_contract)
    base = before.price.where(same, before.forward.where(rolled))
    r = d.price / base - 1
    r = r.where((base > 0) & (d.price > 0))
    return r.where(d.index.year == d.index.to_series().shift(1).dt.year)


@cache
def returns(good: str) -> pd.Series:
    return one_contract(curve(good)).rename(good)


@cache
def positions(good: str) -> pd.DataFrame:
    """Old report by the day of the count, with ``available``; contract codes joined in order."""
    if GOODS[good]["unit"] not in HALVES["units_learning"]:
        raise Closed(f"{good} is withheld")
    codes = GOODS[good]["codes"]
    c = pd.read_parquet(_clean("cot_legacy"), filters=[("market_code", "in", codes)]).reset_index()
    c["report_date"], c["available"] = pd.to_datetime(c.report_date), pd.to_datetime(c.available)
    c = c[(c.report_date <= LAST) & (c.available <= LAST)]
    start = c.groupby("market_code").report_date.min().reindex(codes)
    ends = [*start.iloc[1:], LAST + pd.Timedelta(days=1)]
    parts = [
        c[(c.market_code == k) & (c.report_date < end)] for k, end in zip(codes, ends, strict=True)
    ]
    return pd.concat(parts).set_index("report_date").sort_index()


@cache
def finer(good: str) -> pd.DataFrame:
    """Report by class since June 2006 (producers, banks, funds), same goods and last day."""
    if GOODS[good]["unit"] not in HALVES["units_learning"]:
        raise Closed(f"{good} is withheld")
    codes = GOODS[good]["codes"]
    c = pd.read_parquet(
        _clean("cot_disaggregated"), filters=[("market_code", "in", codes)]
    ).reset_index()
    c["report_date"], c["available"] = pd.to_datetime(c.report_date), pd.to_datetime(c.available)
    c = c[(c.report_date <= LAST) & (c.available <= LAST) & (c.market_code == codes[-1])]
    return c.set_index("report_date").sort_index()
