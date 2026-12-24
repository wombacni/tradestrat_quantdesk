"""Real data of the map, as ``bench.guard`` wants it, and its check (counts and dates only).

``fetch(start, end)``: S&P 500 members from ``tests_ndx_leaders.stock_join`` (second share classes
dropped), rule R2 of ``learned_weights_v2``; SPY; T-bills; extras ``member`` and ``sector``
(a code per day and stock: company number of ``reversal_lowturn``, classification span known by
the day, before the first span the first one). Rule R1 is applied in :func:`from_panel`.
"""

from __future__ import annotations

import loaders_xasset as xa
import numpy as np
import pandas as pd
from tests_learned_weights_v2 import data as v2
from tests_learned_weights_v2 import rule as v2_rule
from tests_ndx_leaders import data as ndx_data
from tests_ndx_leaders import stock_join
from tests_reversal_lowturn import data as lowturn

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from .core import Data, Features

LAST_JOIN: dict = {}


def spans() -> pd.DataFrame:
    path = lowturn.sec_dir("ZipLime__industry-classification") / "data" / "spans"
    table = pd.read_parquet(path / "part-00000.parquet",
                            columns=["cik", "valid_from", "observations", "sector_code"])
    table = table.dropna(subset=["sector_code"])
    table["valid_from"] = pd.to_datetime(table["valid_from"])
    return table.sort_values(["valid_from", "observations"], kind="stable")


SECTORS = ("CONC", "COND", "ENER", "FINS", "FUND", "GOVT", "HLTH", "INDU", "MATR", "REAL", "SHEL",
           "TECH", "TLCM", "UNCL", "UTIL")


def sector_table(sources: pd.DataFrame, columns, days: pd.DatetimeIndex) -> pd.DataFrame:
    """Sector code number per session and column, -1 where there is none."""
    names = {row.column: {lowturn.normal(x) for x in (*str(row.labels).split(","), str(row.file))}
             for row in sources.itertuples()}
    cik = lowturn.cik_table({c: names[c] for c in columns}, days, lowturn.ticker_spans())
    cik = cik.bfill().reindex(days).ffill().bfill().to_numpy(dtype=float)
    table = spans()
    number = {code: k for k, code in enumerate(SECTORS)}
    groups = {float(c): (g["valid_from"].to_numpy(), g["sector_code"].map(number).to_numpy())
              for c, g in table.groupby("cik")}
    out = np.full(cik.shape, -1, dtype=int)
    stamps = days.to_numpy()
    for j in range(cik.shape[1]):
        for c in np.unique(cik[:, j][np.isfinite(cik[:, j])]):
            if c in groups:
                start, code = groups[c]
                at = np.maximum(np.searchsorted(start, stamps, side="right") - 1, 0)
                own = cik[:, j] == c
                out[own, j] = code[at][own]
    return pd.DataFrame(out, index=days, columns=list(columns))


def fetch(start, end) -> dict:
    end = pd.Timestamp(end)
    joined = stock_join.joined_panel("sp500", end, root=ndx_data.store_dir(),
                                     drop_labels=ndx_data.SECOND_CLASSES, with_bars=True)
    dollar = joined.close_raw * joined.bars["volume"]
    close, listed = v2.apply_r2(joined.close, dollar, joined.jumps)
    days = close.index
    prices = close.copy()
    spy = xa.load_etf_panel("adj_close", ["SPY"], end=str(end.date()))
    prices["SPY"] = spy["SPY"].reindex(days)
    rf = tbill_daily(quant_store.read_rates(ndx_data.store_dir()).loc[:end], days).rename("rf")
    rf.index.name = "date"
    sector = sector_table(joined.sources, close.columns, days)
    sector.index.name = "date"
    LAST_JOIN.clear()
    LAST_JOIN.update(sources=joined.sources, missing=joined.missing, r2=listed)
    return {"prices": prices, "rf": rf, "extra": {"member": joined.member, "sector": sector}}


def from_panel(prices: pd.DataFrame, extra: dict) -> Data:
    names = [c for c in prices.columns if c != "SPY"]
    close = prices[names].to_numpy(dtype=float)
    (seen,), _ = v2_rule.carry(close, (), v2_rule.from_delisted_set(names))
    pick = {k: extra[k].reindex(index=prices.index, columns=names).to_numpy()
            for k in ("member", "sector")}
    return Data(prices.index, names, close, seen, pick["member"].astype(bool),
                pick["sector"].astype(int), prices["SPY"].to_numpy(dtype=float))


def check(data: Data) -> dict:
    """Coverage per year and the problems that stop a run. No return leaves this function."""
    f = Features(data)
    years = {}
    ends = f.month_end | (np.arange(len(data.days)) == len(data.days) - 1)
    has = np.isfinite(data.seen)
    for year in range(2005, int(f.year.max()) + 1):
        rows = np.flatnonzero(ends & (f.year == year))
        many = [np.unique(data.sector[t][f.eligible[t]], return_counts=True)[1] for t in rows]
        years[year] = {"with_price": round(float((data.member & has)[rows].sum(axis=1).mean()), 1),
                       "eligible": round(float(f.eligible[rows].sum(axis=1).mean()), 1),
                       "sectors": int(np.median([len(m) for m in many])),
                       "smallest_sector": int(min(m.min() for m in many))}
    problems = []
    if not np.isfinite(data.spy).all():
        problems.append("SPY has a session without a close")
    if data.days.has_duplicates or not data.days.is_monotonic_increasing:
        problems.append("sessions are not unique and in order")
    if (data.close[np.isfinite(data.close)] <= 0).any():
        problems.append("a level at or below zero")
    planned = {2005: 275, 2010: 342, 2014: 408, 2018: 474}
    for year, count in planned.items():
        if year in years and abs(years[year]["eligible"] - count) > 5:
            problems.append(f"{year}: {years[year]['eligible']} eligible, the plan counted {count}")
    return {"first": str(data.days[0].date()), "last": str(data.days[-1].date()),
            "columns": len(data.names), "years": years, "problems": problems}
