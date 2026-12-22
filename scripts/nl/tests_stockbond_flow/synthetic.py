"""Made-up data with the shape of the real files, and a sandbox that swaps it in.

``with sandbox():`` points the bench's registry, lock log and pre-registration at a temporary
folder (a copy of the frozen file and of its frozen.csv row), makes the real data folder
unreachable and replaces the readers of :mod:`data`. The run scripts can then be executed end to
end, guard included, without touching one real number.
"""

from __future__ import annotations

import os
import shutil
import tempfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
from bench import registry

from . import data

LAST = pd.Timestamp("2026-12-21")
FUTURES_END = pd.Timestamp("2024-03-28")
STARTS = {"FTSE100": "1984-05-21", "GILT": "1984-05-21", "DAX": "2006-12-01",
          "BUND": "2006-12-01", "TOPIX": "2010-03-11", "JGB": "2010-03-11"}


def etf_table(seed: int = 0) -> pd.DataFrame:
    """Long table like etf_daily: adj_close, close, dividend, split for SPY, IEF, TLT."""
    rng = np.random.default_rng(seed)
    days = data.planned_sessions(1993, 2026)
    days = days[(days >= "1993-01-29") & (days <= LAST)].difference(
        pd.DatetimeIndex(data.UNPLANNED_CLOSURES))
    spy = rng.normal(0.0003, 0.011, len(days))
    ief = rng.normal(0.00012, 0.004, len(days)) - 0.1 * spy
    tlt = 1.8 * ief + rng.normal(0.0, 0.003, len(days))
    out = []
    for ticker, r, first, every, paid in (("SPY", spy, "1993-01-29", 63, 0.004),
                                          ("IEF", ief, "2002-07-30", 21, 0.0025),
                                          ("TLT", tlt, "2002-07-30", 21, 0.003)):
        keep = days >= first
        idx, ret = days[keep], r[keep].copy()
        ret[0] = 0.0
        ex = np.arange(len(idx)) % every == every - 1
        price = np.empty(len(idx))
        dividend = np.zeros(len(idx))
        price[0] = 100.0
        for i in range(1, len(idx)):
            dividend[i] = paid * price[i - 1] if ex[i] else 0.0
            price[i] = price[i - 1] * (1 + ret[i]) - dividend[i]
        out.append(pd.DataFrame({"ticker": ticker, "adj_close": 100 * np.cumprod(1 + ret),
                                 "close": price, "dividend": dividend, "split": 0.0},
                                index=pd.DatetimeIndex(idx, name="date")))
    return pd.concat(out).sort_index(kind="stable")


def tbill(seed: int = 1) -> pd.Series:
    days = pd.bdate_range("1960-01-01", LAST, name="date")
    return pd.Series(2.0 + np.random.default_rng(seed).normal(0, 0.05, len(days)), index=days)


def futures_table(market: str, seed: int = 0, holidays: float = 0.03) -> pd.DataFrame:
    """One market like carver_multiple: quarterly contracts, a roll about the 10th of the third
    month, some holidays, weekend rows for Japan, one roll that cannot be linked."""
    rng = np.random.default_rng([seed, sum(map(ord, market))])
    days = pd.bdate_range(STARTS[market], FUTURES_END)
    days = days[rng.random(len(days)) > holidays]
    if market in ("TOPIX", "JGB"):
        days = days.union(pd.date_range(days[5], days[-5], freq="W-SAT"))
    n = len(days)
    bond = market in ("GILT", "BUND", "JGB")
    level = 130.0 if bond else {"FTSE100": 5000.0, "DAX": 9000.0, "TOPIX": 1500.0}[market]
    under = level * np.cumprod(1 + rng.normal(0.0001, 0.004 if bond else 0.011, n))
    quarter = (days.year * 4 + (days.month - 1) // 3 + ((days.month % 3 == 0) & (days.day > 10)))
    labels = [f"{q // 4}{3 * (q % 4) + 3:02d}00" for q in quarter]
    following = [f"{(q + 1) // 4}{3 * ((q + 1) % 4) + 3:02d}00" for q in quarter]
    spread = {q: 1.0 - 0.004 * ((q % 4) + 1) / 4 for q in range(quarter.min(), quarter.max() + 2)}
    price = under * np.array([spread[q] for q in quarter])
    forward = under * np.array([spread[q + 1] for q in quarter])
    out = pd.DataFrame({"price": price, "price_contract": labels, "forward": forward,
                        "forward_contract": following}, index=pd.DatetimeIndex(days, name="date"))
    changes = np.flatnonzero(out["price_contract"].to_numpy()[1:]
                             != out["price_contract"].to_numpy()[:-1])
    out.iloc[changes[len(changes) // 2], out.columns.get_loc("forward_contract")] = "unlinked"
    return out


def specs(markets) -> dict:
    return {m: {"multiplier": 10.0, "tick_size": 0.01 if m in ("GILT", "BUND", "JGB") else 0.5,
                "fee": 1.0} for m in markets}


@contextmanager
def sandbox(seed: int = 0):
    """See the module text. Yields the temporary project root."""
    real = registry.research_dir() / "prereg"
    etfs, rates = etf_table(seed), tbill(seed + 1)
    markets = {m: futures_table(m, seed) for m in STARTS}

    def read_etf(end, columns):
        return etfs.loc[etfs.index <= pd.Timestamp(end), ["ticker", *columns]].copy()

    patches = {
        "_read_etf": read_etf,
        "_read_tbill": lambda end: rates.loc[:pd.Timestamp(end)].copy(),
        "_read_futures": lambda market, end: markets[market].loc[:pd.Timestamp(end)].copy(),
        "futures_specs": specs,
        "spy_session_dates": lambda: etfs.index[etfs["ticker"] == "SPY"],
    }
    saved = {name: getattr(data, name) for name in patches}
    env = {name: os.environ.get(name) for name in ("QUANTDESK_NL_ROOT", "QUANTDESK_EXT")}
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder) / "root"
        target = root / "docs" / "research" / "next-level" / "prereg"
        target.mkdir(parents=True)
        shutil.copy(real / "stockbond_flow.md", target)
        rows = (real / "frozen.csv").read_text().splitlines()
        kept = [rows[0], *(r for r in rows[1:] if r.startswith("stockbond_flow,"))]
        (target / "frozen.csv").write_text("\n".join(kept) + "\n")
        try:
            os.environ["QUANTDESK_NL_ROOT"] = str(root)
            os.environ["QUANTDESK_EXT"] = str(Path(folder) / "no_data_here")
            for name, fn in patches.items():
                setattr(data, name, fn)
            yield root
        finally:
            for name, fn in saved.items():
                setattr(data, name, fn)
            for name, value in env.items():
                if value is None:
                    os.environ.pop(name, None)
                else:
                    os.environ[name] = value
