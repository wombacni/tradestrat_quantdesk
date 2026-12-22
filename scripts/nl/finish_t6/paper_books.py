"""multi_premium beside the six live paper books (their committed lag-1 records, read only).

The books as a group: six equal accounts, evened out daily and without cost for that (the live
account does it rarely), on the days on which all six records exist. Idle cash is put on one
footing: a record whose idle cash earns nothing (``meanrev_etf_opt``) is credited with the T-bill
on it, so return, volatility and drawdown compare. Extra of the report, no criterion (C17.14).
"""

from __future__ import annotations

import json

import numpy as np
import pandas as pd
import yaml
from bench import stats
from finish_t4 import finish_ind_trend as records
from finish_t4 import lib

PPY, N_BOOT, SEED = 252, 2000, 0


def load() -> tuple[pd.DataFrame, pd.Series]:
    """(daily excess returns of the six books, NaN outside a record; T-bill return)."""
    names = list(yaml.safe_load((records.ROOT / "config" / "paper.yaml").read_text())["books"])
    if set(names) != set(records.BOOK_CASH):
        raise AssertionError(f"paper books changed: {names}")
    bill, calendar = records.bill_of_team_1a()
    out = {}
    for name in names:
        folder = records.ROOT / "history" / "snapshots" / records.BOOKS_RUN / name
        if json.loads((folder / "summary.json").read_text())["lag"] != 1:
            raise AssertionError(f"{name}: the record is not lag 1")
        frame = pd.read_csv(folder / "returns.csv", parse_dates=["date"]).set_index("date")
        out[name] = lib.book_excess(lib.onto_calendar(frame, calendar), bill,
                                    records.BOOK_CASH[name])
    return pd.DataFrame(out), bill


def path_numbers(excess: pd.Series, rf: pd.Series) -> dict:
    total = excess + rf
    boot = stats.bootstrap_sharpe(excess, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    return {**{k: boot[k] for k in ("sharpe", "lo", "hi")},
            "return_a_year": float((1.0 + total).prod() ** (PPY / len(total)) - 1.0),
            "vol_a_year": float(total.std(ddof=1) * np.sqrt(PPY)),
            "max_drawdown": stats.drawdown(total)["depth"]}


def compare(candidate: pd.Series, books: pd.DataFrame, rf: pd.Series, spy: pd.Series) -> dict:
    """``candidate``, ``spy``: daily excess returns. The common days of all of them."""
    table = pd.concat([candidate.rename("candidate"), spy.rename("SPY"), books,
                       rf.rename("rf")], axis=1, join="inner").dropna()
    group = table[list(books.columns)].mean(axis=1)
    x, bill = table["candidate"], table["rf"]
    gain = stats.bootstrap_sharpe_diff(x, group, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    half = 0.5 * x + 0.5 * group
    mixed = stats.bootstrap_sharpe_diff(half, group, n_boot=N_BOOT, seed=SEED, ppy=PPY)
    keep = ("diff", "lo", "hi")
    return {
        "first": str(table.index[0].date()), "last": str(table.index[-1].date()),
        "n_days": len(table), "candidate": path_numbers(x, bill),
        "six_books": path_numbers(group, bill), "SPY": path_numbers(table["SPY"], bill),
        "half_candidate_half_books": path_numbers(half, bill),
        "correlation_with_six_books": lib.correlation_row(x, group, table["SPY"]),
        "correlation_six_books_with_SPY": float(group.corr(table["SPY"])),
        "sharpe_difference_to_six_books": {k: gain[k] for k in keep},
        "sharpe_gain_of_half_and_half_over_books": {k: mixed[k] for k in keep},
        "each_book": {n: {**path_numbers(table[n], bill),
                          "correlation": float(x.corr(table[n]))} for n in books.columns}}
