"""Data of slope_rank: the fetch functions that ``bench.guard`` calls, and the data check.
Nothing here computes a result, and no series from here may be written into the repository.

``fetch(start, end) -> {"prices", "rf", "extra"}``; every loader is cut at ``end`` first.

* :func:`fetch_sp500` - main test: S&P 500 members from ``tests_ndx_leaders.stock_join`` (second
  share classes dropped, with bars), rule R2 of ``tests_learned_weights_v2`` (high and low rescale
  with the close), SPY, T-bills; extras ``member``, ``high``, ``low``, ``close_raw``, ``trend``
  (^GSPC close), ``factors``.
* :func:`fetch_intl` - ``five_foreign_indices``: ndx_leaders' foreign panel plus high and low.
* :func:`fetch_industries` - ``french_49_industries_1927_1999``: levels of the 49 value-weighted
  industries and of the market (Mkt-RF plus RF); high = low = close.
"""

from __future__ import annotations

import loaders_factors
import loaders_xasset as xa
import numpy as np
import pandas as pd
from tests_learned_weights_v2 import data as v2
from tests_ndx_leaders import data as ndx_data
from tests_ndx_leaders import intl_loader, stock_join

from quantdesk import store as quant_store
from quantdesk.strategies.momentum_rotation import tbill_daily

from . import rule

BENCH = "SPY"
INDEX = "^GSPC"
store_dir = ndx_data.store_dir
LAST_JOIN: dict = {}


def fetch_sp500(start, end) -> dict:
    end = pd.Timestamp(end)
    joined = stock_join.joined_panel("sp500", end, root=store_dir(),
                                     drop_labels=ndx_data.SECOND_CLASSES, with_bars=True)
    dollar = joined.close_raw * joined.bars["volume"]
    close, listed = v2.apply_r2(joined.close, dollar, joined.jumps)
    ratio = (close / joined.close).fillna(1.0)
    days = close.index
    spy = xa.load_etf_panel("adj_close", [BENCH], end=str(end.date())).reindex(days)
    prices = close.copy()
    prices[BENCH] = spy[BENCH]
    index = xa.load_index_daily([INDEX], end=str(end.date()))["close"].rename("close")
    index.index.name = "date"
    rf = tbill_daily(quant_store.read_rates(store_dir()).loc[:end], days).rename("rf")
    rf.index.name = "date"
    LAST_JOIN.clear()
    LAST_JOIN.update(sources=joined.sources, missing=joined.missing, r2=listed)
    return {"prices": prices, "rf": rf,
            "extra": {"member": joined.member, "high": joined.bars["high"] * ratio,
                      "low": joined.bars["low"] * ratio, "close_raw": joined.close_raw,
                      "trend": index.loc[:end], "factors": ndx_data.factors(end)}}


def fetch_intl(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    out = ndx_data.fetch_intl(start, end)
    stop = str(pd.Timestamp(end).date())
    days, names = out["prices"].index, out["prices"].columns
    for field in ("high", "low"):
        parts = []
        for code in rule.CONFIG["sets"]["five_foreign_indices"]["countries"]:
            one = intl_loader.load_intl_panel(field, code, None, stop)
            parts.append(one.set_axis([f"{code}{ndx_data.SEP}{t}" for t in one.columns], axis=1))
        frame = pd.concat(parts, axis=1).reindex(index=days, columns=names)
        frame.index.name = "date"
        out["extra"][field] = frame
    return out


def industry_panel(returns: pd.DataFrame, factors: pd.DataFrame) -> dict:
    """The guard dict from daily decimal returns (industries; mkt_rf and rf)."""
    market = rule.CONFIG["sets"]["french_49_industries_1927_1999"]["market"]
    days = returns.index.intersection(factors.index)
    returns, factors = returns.loc[days], factors.loc[days]
    levels = 100.0 * (1.0 + returns.fillna(0.0)).cumprod()
    levels = levels.where(returns.notna())
    total = 100.0 * (1.0 + factors["mkt_rf"] + factors["rf"]).cumprod()
    prices = levels.copy()
    prices[market] = total
    for frame in (prices, levels):
        frame.index.name = "date"
    rf = factors["rf"].rename("rf")
    rf.index.name = "date"
    return {"prices": prices, "rf": rf,
            "extra": {"member": levels.notna(), "high": levels, "low": levels.copy(),
                      "trend": total.rename("close")}}


def fetch_industries(start, end) -> dict:
    """For ``guard.replication_panel`` only (one read, by the reader)."""
    end = pd.Timestamp(end)
    returns = loaders_factors.load_french("49_industry_portfolios_daily", "vw_returns_daily")
    factors = loaders_factors.french_us_factors("daily", "ff3")
    return industry_panel(returns.loc[:end], factors.loc[:end])


# ------------------------------------------------------------------------------ data check
def check(panel, first_fill) -> dict:
    """Counts on the member-days from the first decision on; no return leaves this function."""
    m = rule.market_of(panel, BENCH)
    f = rule.features(m)
    weeks = rule.weekly_rows(m.days, m.next_session, first_fill)
    rows = [i for i, _, _ in weeks]
    if not rows:
        return {"members": {"decisions": 0}}
    start = rows[0]
    member = m.member[start:]
    close, high, low = (a[start:] for a in m.feature)
    has = np.isfinite(close) & member
    bars = has & np.isfinite(high) & np.isfinite(low)
    with np.errstate(invalid="ignore"):
        outside = bars & ((close > high * 1.001) | (close < low * 0.999))
        crossed = bars & (high < low)
    eligible = np.isfinite(f.score[rows]).sum(axis=1)
    years = {}
    for i, n in zip(rows, eligible, strict=True):
        if m.days[i].month == 12:
            years[str(m.days[i].year)] = {"member_columns": int(m.member[i].sum()),
                                          "ranked": int(n),
                                          "disqualified": int((f.bad[i] &
                                                               np.isfinite(f.score[i])).sum())}
    size = f.size[rows]
    size = size[np.isfinite(size)]
    trend = panel.extra["trend"].dropna()
    return {
        "sessions": ndx_data.session_check(panel.prices.index),
        "members": {
            "decisions": len(rows), "first_decision": str(m.days[start].date()),
            "ranked_min": int(eligible.min()), "ranked_median": float(np.median(eligible)),
            "ranked_max": int(eligible.max()), "year_ends": years,
            "member_days_with_close": int(has.sum()),
            "member_days_without_high_low": int((has & ~bars).sum()),
            "close_outside_high_low_by_0.1_percent": int(outside.sum()),
            "high_below_low": int(crossed.sum()),
            "weight_quantiles_1_50_99": [round(float(q), 4)
                                         for q in np.quantile(size, [0.01, 0.5, 0.99])],
        },
        "index_trend": {"first": str(trend.index[0].date()), "last": str(trend.index[-1].date()),
                        "panel_days_without": int(len(panel.prices.index.difference(trend.index)))},
        "weeks_in_up_state": float(np.mean([m.up[i] for i in rows])),
        "index_fund_missing_days": int(panel.prices[BENCH].iloc[start:].isna().sum()),
        "rf_mean_a_year": float(panel.rf.mean() * 252),
        "delisted_set_agreement": ndx_data.delisted_agreement(panel),
    }


def problems(checked: dict) -> list[str]:
    """What must stop a run."""
    out = []
    m = checked["members"]
    if not m.get("decisions"):
        return ["no decision in the panel"]
    s = checked["sessions"]
    out += [f"sessions: {k} {s[k][:5]}" for k in ("planned_but_absent", "dates_outside_calendar")
            if s[k]]
    if checked["index_fund_missing_days"]:
        out.append("SPY has missing days")
    if m["ranked_min"] < 100:
        out.append(f"a decision ranks only {m['ranked_min']} names")
    if m["member_days_without_high_low"] > 0.01 * m["member_days_with_close"]:
        out.append("high or low missing on more than 1% of member days")
    if m["close_outside_high_low_by_0.1_percent"] > 0.01 * m["member_days_with_close"]:
        out.append("the close lies outside high-low on more than 1% of member days")
    share = checked["delisted_set_agreement"]["share_within"]
    if share is not None and share < 0.95:
        out.append(f"delisted set and store agree on {share:.1%} of name-days only")
    return out
