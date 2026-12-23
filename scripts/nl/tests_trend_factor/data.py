"""Data of trend_factor. The fetch functions of the US panel and of the five foreign indices are
those of learned_weights_v2 and its parent (joined member panel with rule R2 applied; rule R1 is
applied by the rule), imported unchanged. Written here: the OSAP portfolios of the paper's own
signal and the data check. Nothing here computes a result of a forecast or book; no series from
here may be written into the repository.
"""

from __future__ import annotations

import loaders_factors
import numpy as np
import pandas as pd
from tests_learned_weights import data as parent
from tests_learned_weights_v2 import data as v2

from . import rule

fetch, fetch_intl, store_dir = v2.fetch, parent.fetch_intl, v2.store_dir
OSAP = rule.CONFIG["osap"]


def last_join() -> dict:
    return dict(v2.LAST_JOIN)


# --------------------------------------------------------------------------------- OSAP
def osap_returns(top: pd.DataFrame, screened: pd.DataFrame) -> pd.DataFrame:
    """Monthly returns: ``top`` = best decile (value weighted), ``mean10`` = mean of the ten;
    ``q5`` and ``mean5`` = the same of the quintiles screened at NYSE size 20%. Months on which
    every portfolio has a return."""
    deciles = [f"{i:02d}" for i in range(1, 11)]
    fifths = [f"{i:02d}" for i in range(1, 6)]
    return pd.DataFrame({"top": top["10"], "mean10": top[deciles].mean(axis=1, skipna=False),
                         "q5": screened["05"],
                         "mean5": screened[fifths].mean(axis=1, skipna=False)}).dropna()


def fetch_osap(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader). rf is zero: each reading
    is a difference of two portfolios of one sort."""
    end = pd.Timestamp(end)
    tables = [loaders_factors.load_osap_ports(OSAP["signal"], variant=OSAP[key]).loc[:end]
              for key in ("top_table", "screened_table")]
    prices = parent.osap_levels(osap_returns(*tables))
    return {"prices": prices, "rf": pd.Series(0.0, index=prices.index, name="rf"), "extra": {}}


# --------------------------------------------------------------------------------- data check
def check(panel, join: dict | None = None, bench: str = rule.BENCH) -> dict:
    """Sessions, the columns, the eligible stocks at every decision day from the first
    regression, the spread of the signals (no return), rules R1 and R2."""
    market = rule.us_market(panel, bench)
    crosses = rule.cross_sections(market)
    close, member = market.close, market.member
    has = np.isfinite(close)
    dl = v2.rule.from_delisted_set(market.names)
    used = [c for c in crosses if len(c.cols)]
    counts = np.array([len(c.cols) for c in used])
    years: dict[str, dict] = {}
    for c in crosses:
        day = market.days[c.row]
        if day.month == 12:
            years[str(day.year)] = {
                "decision_day": str(day.date()), "member_columns": int(member[c.row].sum()),
                "passes_price_and_liquidity": int(c.base_ok),
                "eligible": len(c.cols), "eligible_from_delisted_set": int(dl[c.cols].sum())}
    signals = np.vstack([c.a for c in used]) if used else np.zeros((0, len(rule.LAGS)))
    spread = {str(L): {"median": float(np.median(signals[:, k])),
                       "q001": float(np.quantile(signals[:, k], 0.001)),
                       "q999": float(np.quantile(signals[:, k], 0.999)),
                       "max": float(signals[:, k].max())}
              for k, L in enumerate(rule.LAGS)} if len(signals) else {}
    out = {
        "sessions": parent.session_check(panel.prices.index),
        "columns": {"store": int((~dl).sum()), "delisted_set": int(dl.sum())},
        "decision_days_with_eligible_names": len(used),
        "first_decision_day": str(market.days[used[0].row].date()) if used else None,
        "eligible_min": int(counts.min()) if len(counts) else 0,
        "eligible_median": float(np.median(counts)) if len(counts) else 0.0,
        "eligible_max": int(counts.max()) if len(counts) else 0,
        "year_ends": years, "signal_spread": spread,
        "member_days_with_close": int((member & has).sum()),
        "member_days_without_close": int((member & ~has).sum()),
        "non_positive_prices": int((close <= 0).sum()),
        "bench_missing_days": int((~np.isfinite(market.bench)).sum()),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
    }
    if bench == rule.BENCH:
        out["rule_r1"] = v2.carries(panel)
    if join and "r2" in join:
        out["rule_r2"] = [{"column": j["column"], "date": str(j["date"].date()),
                           "raw_move": round(float(j["raw_move"]), 2), "n": j["n"],
                           "class": j["class"]} for j in join["r2"]]
        out["member_labels_without_series"] = int(join["missing"]["label"].nunique())
    return out


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    s = checked["sessions"]
    for key in ("planned_but_absent", "dates_outside_calendar"):
        if s[key]:
            out.append(f"sessions: {key} {s[key][:5]}")
    if s["duplicates"]:
        out.append("duplicate dates")
    if not checked["decision_days_with_eligible_names"]:
        return [*out, "no decision day with eligible names"]
    if checked["bench_missing_days"]:
        out.append(f"the index fund has no price on {checked['bench_missing_days']} days")
    if checked["non_positive_prices"]:
        out.append(f"{checked['non_positive_prices']} prices are zero or negative")
    if checked["eligible_min"] < rule.NAMES_HELD:
        out.append(f"a decision day has only {checked['eligible_min']} eligible names")
    return out
