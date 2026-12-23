"""Data of learned_weights_v2: the parent's fetch functions (``tests_learned_weights.data``) and
rule R2, which repairs unrecorded splits in delisted-set series before anything is computed.
Nothing here computes a result, and no series from here may be written into the repository.

**Rule R2.** The joined panel lists every raw day move beyond 40% without a split row in a
delisted-set series and sets it to zero only within 1% of a whole split ratio. Here a listed move
that the join left is taken as a split when

(a) the price ratio, multiplied or divided by the nearest whole n from 2 to 50, lies within 10%
    of 1, and
(b) the day's traded dollar volume is below 3 times the median of the 60 sessions before (at
    least 20 of them with a value).

The total-return level is then multiplied by n from that day on (divided for a reverse split), so
the day's return becomes n x ratio - 1 (ratio / n - 1), dividends of the day included. Only data
up to the day decide. What the rule leaves stays a real move. The as-traded close and the traded
dollar volume are not changed.

``fetch(start, end)`` = the parent's panel with R2 applied to ``prices``; ``fetch_intl`` and
``fetch_osap`` are the parent's (no delisted-set series there).
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_learned_weights import data as base

from . import rule

R2 = rule.CONFIG["r2"]
fetch_intl, fetch_osap = base.fetch_intl, base.fetch_osap
store_dir, problems = base.store_dir, base.problems
OSAP, FOREIGN = base.OSAP, base.FOREIGN
#: what the last call of :func:`fetch` knew: the parent's join and the class of every listed move
LAST_JOIN: dict = {}


# ------------------------------------------------------------------------------------ rule R2
def split_number(ratio: float) -> tuple[int, float] | None:
    """``(n, scaled)`` if the price ratio is a split n:1 (``n`` > 0, scaled = ratio x n) or a
    reverse split 1:n (``n`` < 0, scaled = ratio / n) within the tolerance; None otherwise."""
    low, high = (int(v) for v in R2["ratios"])
    if not np.isfinite(ratio) or ratio <= 0:
        return None
    n = int(round(1.0 / ratio)) if ratio < 1 else int(round(ratio))
    if not low <= n <= high:
        return None
    scaled = ratio * n if ratio < 1 else ratio / n
    if abs(scaled - 1.0) > float(R2["tolerance"]):
        return None
    return (n if ratio < 1 else -n), float(scaled)


def volume_multiple(dollar: pd.Series, day) -> tuple[float | None, int]:
    """The day's traded dollar volume over the median of the sessions before, and how many of
    those sessions have a value. None without a value on the day or with too few before."""
    at = dollar.index.get_loc(pd.Timestamp(day))
    before = dollar.iloc[max(0, at - int(R2["volume_sessions"])) : at].dropna()
    today = dollar.iloc[at]
    if not np.isfinite(today) or len(before) < int(R2["min_sessions"]):
        return None, int(len(before))
    median = float(before.median())
    return (float(today) / median if median > 0 else None), int(len(before))


def classify(jump, dollar: pd.Series) -> dict:
    """The class of one listed move (a row of the join's ``jumps``)."""
    ratio = 1.0 + float(jump.raw_move)
    out = {"column": jump.column, "date": pd.Timestamp(jump.date), "raw_move": float(jump.raw_move),
           "n": None, "scaled_ratio": None, "volume_multiple": None, "sessions_before": None}
    if bool(jump.set_to_zero):
        return out | {"class": "set to zero by the joined panel (within 1% of a split ratio)",
                      "repaired": False}
    found = split_number(ratio)
    if found is None:
        return out | {"class": "left as a real move: no whole split ratio within 10%",
                      "repaired": False}
    out["n"], out["scaled_ratio"] = found
    multiple, sessions = volume_multiple(dollar, jump.date)
    out["volume_multiple"], out["sessions_before"] = multiple, sessions
    if multiple is None:
        return out | {"class": "left as a real move: no dollar volume to judge by",
                      "repaired": False}
    if multiple >= float(R2["volume_multiple"]):
        return out | {"class": "left as a real move: dollar volume 3 times the median or more",
                      "repaired": False}
    return out | {"class": "unrecorded split (rule R2): level rescaled", "repaired": True}


def apply_r2(prices: pd.DataFrame, dollar_volume: pd.DataFrame, jumps: pd.DataFrame
             ) -> tuple[pd.DataFrame, list[dict]]:
    """``prices`` with rule R2 applied, and the class of every listed move."""
    prices = prices.copy()
    listed = []
    for jump in jumps.sort_values(["column", "date"]).itertuples():
        if jump.column not in prices.columns or pd.Timestamp(jump.date) not in prices.index:
            continue
        one = classify(jump, dollar_volume[jump.column])
        if one["repaired"]:
            factor = float(one["n"]) if one["n"] > 0 else 1.0 / abs(one["n"])
            prices.loc[one["date"]:, jump.column] *= factor
        listed.append(one)
    return prices, listed


def fetch(start, end) -> dict:
    """The guard dict of the main test (development or locked period): the parent's, R2 applied."""
    raw = base.fetch(start, end)
    join = dict(base.LAST_JOIN)
    prices, listed = apply_r2(raw["prices"], raw["extra"]["dollar_volume"], join["jumps"])
    LAST_JOIN.clear()
    LAST_JOIN.update(join, r2=listed)
    return {**raw, "prices": prices}


# --------------------------------------------------------------------------------- data check
def carries(panel, bench: str = rule.BENCH) -> dict:
    """Rule R1 as counts and dates: the cells it carries on member days, and the holes of
    delisted-set series it leaves. No price or return."""
    market = rule.us_market(panel, bench)
    dl = rule.from_delisted_set(market.names)
    has = np.isfinite(market.close)
    first = np.where(has.any(axis=0), has.argmax(axis=0), len(has))
    last = np.where(has.any(axis=0), len(has) - 1 - has[::-1].argmax(axis=0), -1)
    at = np.arange(len(has))[:, None]
    hole = ~has & (at > first) & (at < last) & dl
    left = hole & ~market.carried
    on_member = market.carried & market.member
    per_day = on_member.sum(axis=1)
    month_end = np.zeros(len(has), dtype=bool)
    month_end[market.decisions] = True
    fill = np.zeros(len(has), dtype=bool)
    fill[market.decisions[market.decisions + 1 < len(has)] + 1] = True
    text = lambda rows: {str(market.days[i].date()): int(per_day[i]) for i in rows}  # noqa: E731
    runs: dict[int, int] = {}
    for j in np.flatnonzero(hole.any(axis=0)):
        at_j = np.flatnonzero(hole[:, j])
        for piece in np.split(at_j, np.flatnonzero(np.diff(at_j) > 1) + 1):
            runs[len(piece)] = runs.get(len(piece), 0) + 1
    return {
        "delisted_set_columns": int(dl.sum()),
        "hole_runs_by_length_in_sessions": {str(k): runs[k] for k in sorted(runs)},
        "holes_inside_a_series": int(hole.sum()),
        "holes_carried": int((hole & market.carried).sum()),
        "holes_left_longer_than_two_sessions": int(left.sum()),
        "columns_with_a_hole_left": int(left.any(axis=0).sum()),
        "member_days_carried": int(on_member.sum()),
        "dates_with_ten_or_more_members_carried": text(np.flatnonzero(per_day >= 10)),
        "month_ends_with_members_carried": text(np.flatnonzero((per_day > 0) & month_end)),
        "fill_days_without_a_close_for_members": {
            str(market.days[i].date()): int((~has[i] & market.member[i] & dl).sum())
            for i in np.flatnonzero(fill & (~has & market.member & dl).any(axis=1))},
        "store_holes_inside_a_series": int((~has & (at > first) & (at < last) & ~dl).sum()),
        "cells_carried_after_a_series_ended": int((market.carried & (at > last)).sum()),
        "member_days_carried_after_a_series_ended": int((on_member & (at > last)).sum()),
    }


def check(panel, join: dict | None = None) -> dict:
    """The parent's data check on the market of this version (eligibility after R1), with the
    lists of rule R1 and rule R2."""
    out = base.check(panel, join)
    market = rule.us_market(panel)
    months = [c for c in rule.cross_sections(market)
              if market.days[c.row] >= rule.base.FIRST_TRAINING]
    dl = rule.from_delisted_set(market.names)
    counts = [len(c.cols) for c in months]
    from_dl = [int(dl[c.cols].sum()) for c in months]
    out["members"].update({
        "eligible_min": int(min(counts)) if counts else 0,
        "eligible_median": float(np.median(counts)) if counts else 0.0,
        "eligible_max": int(max(counts)) if counts else 0,
        "months_with_names_from_the_delisted_set": int(sum(n > 0 for n in from_dl)),
        "most_names_from_the_delisted_set": int(max(from_dl)) if from_dl else 0})
    for c in months:
        day = market.days[c.row]
        if day.month == 12 and str(day.year) in out["members"]["year_ends"]:
            out["members"]["year_ends"][str(day.year)].update(
                eligible=len(c.cols), eligible_from_delisted_set=int(dl[c.cols].sum()))
    out["rule_r1"] = carries(panel)
    if join and "r2" in join:
        out["rule_r2"] = [{**one, "date": str(one["date"].date())} for one in join["r2"]]
    return out
