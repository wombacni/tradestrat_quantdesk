"""Data of pre_announce: the panel of earn_reaction (same series, identity, continuation and
delisting rules; ``tests_earn_reaction.data.build``) with a longer history, plus the item 2.02
filings that have no calendar row (a report, not an input of the rule), and the data check.

``fetch(start, end) -> {"prices", "rf", "extra"}``. The same history (from 2010-06-01) for
development, the locked read and the replication read: the four-year concentration window needs
share volume from April 2011.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_earn_reaction import data as base

from . import rule

FUNDS = base.FUNDS


def store_dir():
    return base.store_dir()


def unrowed_filings(events: pd.DataFrame, end) -> pd.DataFrame:
    """Item 2.02 rows (date, cik) filed up to ``end`` whose accession has no calendar row."""
    filed = base._filings_all()
    filed = filed[(filed["item"] == base.CONFIG["events"]["item"])
                  & (filed["date"] <= pd.Timestamp(end))
                  & (filed["date"] >= pd.Timestamp(rule.CONFIG["history"]))]
    filed = filed[~filed["accession"].isin(set(events["accession"]))]
    return filed[["date", "cik"]].drop_duplicates().reset_index(drop=True)


def _fetch(start, end, probe: bool) -> dict:
    out = base.build(rule.CONFIG["history"], end, probe=probe)
    out["extra"]["unrowed"] = unrowed_filings(out["extra"]["events"], end)
    return base._slice(out, start)


def fetch(start, end) -> dict:
    return _fetch(start, end, False)


def fetch_probe(start, end) -> dict:
    return _fetch(start, end, True)


def tbill_rates(end) -> pd.Series:
    return base.tbill_rates(end)


def check(panel, sched: pd.DataFrame | None = None) -> dict:
    """Coverage and the checks of protocol section 7. Counts only. ``sched``: the month table of
    :func:`rule.schedule` (members, regular, expected per month)."""
    prices, extra = panel.prices, panel.extra
    index = prices.index
    stock = [c for c in prices.columns if c not in FUNDS]
    level = prices[stock].to_numpy(float)
    with np.errstate(divide="ignore", invalid="ignore"):
        move = level[1:] / level[:-1] - 1.0
    in_set = np.array([c.startswith(base.PREFIX) for c in stock])
    table = extra["events"]
    out = {
        "window": [str(index[0].date()), str(index[-1].date())], "sessions": len(index),
        "session_dates_unique_and_sorted": bool(index.is_unique and index.is_monotonic_increasing),
        "index_fund_days_missing": int(prices[[c for c in prices.columns
                                               if c.endswith(("SPY", "IWM"))]]
                                       .isna().to_numpy().sum()),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
        "series": {"store": int((~in_set).sum()), "set": int(in_set.sum())},
        "calendar": {"rows": len(table),
                     "duplicate_accessions": int(table["accession"].duplicated().sum()),
                     "without_ticker": int(table["ticker"].isna().sum())},
        "day_moves": {"above_100_percent": int((move > 1.0).sum()),
                      "below_minus_50_percent": int((move < -0.5).sum())},
        "stitches": len(extra["stitches"]) if "stitches" in extra else 0,
        "delisting": extra["delisting"]["reason"].value_counts().to_dict(),
        "build": dict(base.NOTES),
    }
    if sched is not None:
        year = pd.PeriodIndex(sched["month"]).year
        by = sched.assign(year=year).groupby(["year", "month"]).agg(
            members=("col", "size"), regular=("regular", "sum"), expected=("expected", "sum"),
            with_c1=("c1", "count"), with_c4=("c4", "count"), priced=("priced", "sum"))
        out["per_month_by_year"] = {int(y): {k: round(float(v), 1) for k, v in g.mean().items()}
                                    for y, g in by.groupby(level="year")}
        out["months"] = int(sched["month"].nunique())
        out["months_without_expected"] = int((by["expected"] == 0).sum())
    return out


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    if not checked["session_dates_unique_and_sorted"]:
        out.append("session dates are not unique and sorted")
    if checked["index_fund_days_missing"]:
        out.append(f"{checked['index_fund_days_missing']} missing days in SPY or IWM")
    if checked["calendar"]["duplicate_accessions"]:
        out.append("duplicate accessions in the calendar")
    if not checked["rf_mean_a_year"] >= 0:
        out.append("the T-bill rate is negative on average")
    if checked.get("months_without_expected"):
        out.append(f"{checked['months_without_expected']} months without an expected announcer")
    return out
