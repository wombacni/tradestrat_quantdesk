"""Data of path_shape: the panel of ``tests_learned_weights_v2.data`` (joined S&P 500 members with
the split rule R2) with the seven pre-registered factors, the foreign set of the parent, the
French 49 industries, and the data check. Nothing here computes a result, and no series from here
may be written into the repository."""

from __future__ import annotations

import loaders_factors
import numpy as np
import pandas as pd
from tests_learned_weights import data as base
from tests_learned_weights_v2 import data as v2
from tests_learned_weights_v2 import rule as v2_rule

from . import rule

FACTORS = ("mkt_rf", "smb", "hml", "rmw", "cma", "mom", "st_rev")
store_dir, fetch_intl = base.store_dir, base.fetch_intl
INDUSTRIES = rule.CONFIG["industries"]


def LAST_JOIN() -> dict:
    """What the last :func:`fetch` knew about its join and the listed day moves."""
    return dict(v2.LAST_JOIN)


def factors(end) -> pd.DataFrame:
    table = loaders_factors.french_us_factors("daily", "all")[list(FACTORS)]
    return table.loc[:pd.Timestamp(end)].dropna()


def fetch(start, end) -> dict:
    """The guard dict of the main test (development or locked period)."""
    raw = v2.fetch(start, end)
    return {**raw, "extra": {**raw["extra"], "factors": factors(end)}}


def industry_frame(returns: pd.DataFrame) -> dict:
    """Monthly industry returns as a guard dict: levels as prices (NaN without a return), the
    returns themselves in ``extra``; rf is zero (rank correlations only)."""
    returns = returns.sort_index()
    prices = (1.0 + returns.fillna(0.0)).cumprod().where(returns.notna()) * 100.0
    prices.index.name = returns.index.name = "date"
    return {"prices": prices, "rf": pd.Series(0.0, index=prices.index, name="rf"),
            "extra": {"returns": returns}}


def fetch_industries(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    wide = loaders_factors.load_french(INDUSTRIES["file"], INDUSTRIES["table"])
    return industry_frame(wide.loc[:pd.Timestamp(end)])


# ------------------------------------------------------------------------------ data check
def check(panel, join: dict | None = None, bench: str = rule.BENCH) -> dict:
    """Coverage, counts and the lists of rules R1 and R2. No price or return."""
    market = v2_rule.us_market(panel, bench)
    crosses = rule.cross_sections(market)
    close = market.close
    has = np.isfinite(close)
    dl = v2_rule.from_delisted_set(market.names)
    months = [c for c in crosses if market.days[c.row] >= rule.FIRST_TRAINING]
    counts = [len(c.cols) for c in months]
    years = {}
    for c in months:
        day = market.days[c.row]
        if day.month == 12:
            members = market.member[c.row]
            years[str(day.year)] = {
                "member_columns": int(members.sum()),
                "with_close": int((members & has[c.row]).sum()),
                "eligible": len(c.cols), "eligible_from_delisted_set": int(dl[c.cols].sum())}
    out = {
        "sessions": base.session_check(panel.prices.index),
        "decision_months_from_first_training": len(months),
        "first_month_with_stocks": str(market.days[crosses[0].row].date()) if crosses else None,
        "eligible_min": int(min(counts)) if counts else 0,
        "eligible_median": float(np.median(counts)) if counts else 0.0,
        "eligible_max": int(max(counts)) if counts else 0,
        "eligible_median_2001_2011_store_row": float(np.median(
            [len(c.cols) for c in crosses
             if rule.STORE_TRAINING <= market.days[c.row] < rule.FIRST_TRAINING] or [0])),
        "year_ends": years,
        "non_positive_prices": int((close <= 0).sum()),
        "bench_missing_days": int((~np.isfinite(market.bench)).sum()),
        "rule_r1": v2.carries(panel, bench),
    }
    if join and "r2" in join:
        out["rule_r2"] = [{"column": j["column"], "date": str(j["date"].date()),
                           "raw_move": round(j["raw_move"], 3), "n": j["n"], "class": j["class"]}
                          for j in join["r2"]]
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
    if not checked["decision_months_from_first_training"]:
        return [*out, "no decision month in the panel"]
    if checked["bench_missing_days"]:
        out.append(f"the index fund has no price on {checked['bench_missing_days']} days")
    if checked["non_positive_prices"]:
        out.append(f"{checked['non_positive_prices']} prices are zero or negative")
    if checked["eligible_min"] < rule.BOOK["keep"]:
        out.append(f"a decision month has only {checked['eligible_min']} eligible names")
    return out
