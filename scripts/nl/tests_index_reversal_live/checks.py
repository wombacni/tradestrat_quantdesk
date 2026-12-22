"""Data checks on a panel: counts and dates only, no return of the rule or of an instrument."""

from __future__ import annotations

import _paths  # noqa: F401
import data
import numpy as np
import pandas as pd
import rule
from bench import intraday


def _window(panel) -> pd.DatetimeIndex:
    days = panel.prices.index
    return days[(days >= panel.eval_start) & (days <= panel.eval_end)]


def _minute(panel) -> dict:
    """Visible bars per symbol and session: gaps, late last bars, flat ranges, early closes."""
    days = _window(panel)
    bars, closes = panel.extra["bars"], panel.extra["closes"]
    day = intraday.day_so_far(bars, closes, stamp="start")
    cut = intraday.cutoffs(closes)
    times = bars.index.get_level_values("time")
    by_day = pd.Series(times, index=times.normalize()).groupby(level=0).max()
    scheduled = closes.loc[by_day.index]
    clock = scheduled - scheduled.index
    early = scheduled.index[(clock < clock.mode().iloc[0]).to_numpy()]
    ends_early = by_day.index[(scheduled - (by_day + pd.Timedelta(minutes=1)))
                              > pd.Timedelta(hours=1)]
    runs_on = by_day.index[(by_day + pd.Timedelta(minutes=1)) > scheduled]
    def inside(found) -> list[str]:
        return [str(d.date()) for d in found if d in days]

    out = {
        "sessions": len(days), "first": str(days[0].date()), "last": str(days[-1].date()),
        "bar_days": len(by_day),
        "bar_days_not_sessions": [str(d.date())
                                  for d in by_day.index.difference(panel.prices.index)],
        "early_closes_scheduled": inside(early),
        "days_whose_bars_end_over_1h_before_close": inside(ends_early),
        "days_whose_bars_run_past_close": inside(runs_on),
        "symbols": {},
    }
    total = bars.groupby([bars.index.get_level_values("symbol"), times.normalize()]).size()
    for symbol in panel.prices.columns:
        one = day.xs(symbol, level="symbol").reindex(days)
        behind = (cut.reindex(days) - (one["last_time"] + pd.Timedelta(minutes=1)))
        counts = total.xs(symbol).reindex(days)
        out["symbols"][symbol] = {
            "sessions_without_a_visible_bar": int(one["last"].isna().sum()),
            "last_visible_bar_ends_before_cutoff": int((behind > pd.Timedelta(0)).sum()),
            "by_5_minutes_or_more": int((behind >= pd.Timedelta(minutes=5)).sum()),
            "by_30_minutes_or_more": [str(d.date()) for d in
                                      days[np.asarray(behind >= pd.Timedelta(minutes=30))]],
            "flat_range_at_cutoff": int((one["high"] == one["low"]).sum()),
            "bars_per_day_min": int(counts.min()), "bars_per_day_median": float(counts.median()),
        }
    return out


def _daily_bars(panel) -> dict:
    days = _window(panel)
    high, low, close = (panel.extra[k].reindex(days) for k in ("high", "low", "close"))
    have = high.notna() & low.notna() & close.notna()
    return {s: {"sessions_without_a_bar": int((~have[s]).sum()),
                "sessions_without_a_price": int(panel.prices[s].reindex(days).isna().sum()),
                "flat_range": int((high[s] == low[s]).sum()),
                "close_outside_high_low": int(((close[s] > high[s] * (1 + 1e-6))
                                               | (close[s] < low[s] * (1 - 1e-6))).sum())}
            for s in panel.prices.columns}


def _vix(panel) -> dict:
    vix = panel.extra["vix"]
    days = panel.prices.index
    from_first = days[days >= vix.index[0]]
    missing = from_first.difference(vix.index)
    inside = _window(panel)
    store, fred = vix.reindex(inside), panel.extra["vix_fred"].reindex(inside)
    apart = inside[np.asarray((store / fred - 1.0).abs() > 0.005)]
    return {"sessions_without_vix_in_window": [str(d.date()) for d in missing if d >= inside[0]],
            "sessions_without_vix_in_the_252_before": int(
                len(days[days < inside[0]][-rule.MEDIAN_WINDOW:].difference(vix.index))),
            "sessions_without_fred_vix_in_window": int(fred.isna().sum()),
            "used_and_fred_vix_differ_by_over_0.5pct": {
                str(d.date()): [round(float(store[d]), 2), round(float(fred[d]), 2)]
                for d in apart}}


def us_checks(panel) -> dict:
    return {"minute": _minute(panel), "daily_bars": _daily_bars(panel), "vix": _vix(panel),
            "notes": data.NOTES.get("us", {})}


def fund_checks(panel) -> dict:
    return {"daily_bars": _daily_bars(panel), "vix": _vix(panel),
            "notes": data.NOTES.get("funds", {})}


def dax_checks(panel) -> dict:
    official = panel.extra["official"].index
    days = _window(panel)
    since = official[(official >= days[0]) & (official <= days[-1])]
    return {"minute": _minute(panel),
            "cfd_sessions_without_official_close": [str(d.date()) for d in days.difference(since)],
            "official_dates_without_cfd_session": [str(d.date()) for d in since.difference(days)],
            "official_history_before_first_session": int((official < days[0]).sum()),
            "notes": data.NOTES.get("dax_rate", {})}
