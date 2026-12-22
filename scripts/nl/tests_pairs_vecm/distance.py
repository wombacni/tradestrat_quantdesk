"""Extra 2 (Q16): the distance method of Gatev, Goetzmann and Rouwenhorst (2006) on the same
universe, cohorts, costs and lag, through the same ledger. A comparison, never the headline.

Selection: total-return indices that start at 1 on the first day of the formation window; the 20
pairs of one sector with the smallest sum of squared differences, a name as often as it comes.
Trading: the indices restart at 1 on F-1; a pair opens when their difference is more than 2
standard deviations (those of the formation window) and closes when the difference has crossed
zero; equal dollars in both legs, no stop.
"""

from __future__ import annotations

import numpy as np
from bench import engine

from tests_pairs_vecm import select_pairs, simulate
from tests_pairs_vecm.rule import RULE

_MEMO: dict[str, tuple] = {}


def cell(rule: dict | None = None) -> simulate.Cell:
    rule = rule or RULE
    return simulate.Cell(entry=rule["distance"]["entry"], exit="zero", stop="none")


def select(s: select_pairs.Stocks, f: int, rule: dict | None = None) -> tuple[list[dict], dict]:
    """``(the closest pairs, funnel counts)`` of refresh row ``f``; ties by ticker."""
    rule = rule or RULE
    cols = select_pairs.eligible(s, f, rule)
    funnel = {"members": int(s.member[f - 1].sum()) if f > 0 else 0, "eligible": len(cols),
              "pairs": 0, "selected": 0}
    found = []
    for sector, group in select_pairs.sector_groups(s, cols).items():
        window = s.close[f - rule["formation_days"] : f][:, group]
        index = window / window[0]
        pairs = select_pairs.all_pairs(len(group))
        gap = index[:, pairs[:, 0]] - index[:, pairs[:, 1]]
        ssd, sd = (gap**2).sum(axis=0), gap.std(axis=0, ddof=1)
        funnel["pairs"] += len(pairs)
        # only a sector's own closest can be among the closest of all
        for k in np.argsort(ssd, kind="stable")[: rule["distance"]["pairs"]]:
            if sd[k] > 0:
                i, j = pairs[k]
                found.append({"x": str(s.names[group[i]]), "y": str(s.names[group[j]]),
                              "sector": sector, "ssd": float(ssd[k]), "sd": float(sd[k])})
    chosen = sorted(found, key=lambda p: (p["ssd"], p["x"], p["y"]))[: rule["distance"]["pairs"]]
    funnel["selected"] = len(chosen)
    return [{"rank": n + 1, **p} for n, p in enumerate(chosen)], funnel


def select_all(s: select_pairs.Stocks, rows: list[int], rule: dict | None = None) -> dict:
    rule = rule or RULE
    out = {}
    for f in rows:
        key = select_pairs.day_key(s, f, rule)
        if key not in _MEMO:
            _MEMO[key] = select(s, f, rule)
        out[f] = _MEMO[key]
    return out


def _pair(s: select_pairs.Stocks, at: dict, column: dict, f: int, last: int | None,
          chosen: dict) -> simulate.Pair:
    n = len(s.days)
    lo, hi = f - 1, n if last is None else min(last + 1, n)
    i, j = at[chosen["x"]], at[chosen["y"]]
    gap = s.close[lo:hi, i] / s.close[lo, i] - s.close[lo:hi, j] / s.close[lo, j]
    return simulate.Pair(x=column[chosen["x"]], y=column[chosen["y"]], offset=lo,
                         z=gap / chosen["sd"], weights=(0.5, 0.5), info=dict(chosen))


def prepare(panel, rule: dict | None = None) -> tuple:
    """``(stocks, cohort rows, selections, cohorts)``, as ``simulate.prepare``."""
    rule = rule or RULE
    s = select_pairs.stocks_of(panel)
    rows = select_pairs.cohort_rows(s.days, panel.eval_start, rule["cohort_months"])
    selections = select_all(s, [f for f, _ in rows], rule)
    at = {name: k for k, name in enumerate(s.names)}
    column = {name: k for k, name in enumerate(panel.prices.columns)}
    cohorts = [simulate.Cohort(f, last, tuple(
        _pair(s, at, column, f, last, p) for p in selections[f][0])) for f, last in rows]
    return s, rows, selections, cohorts


def weights(panel, rule: dict | None = None):
    """The order intent as a weights frame, for the look-ahead probe (no result)."""
    from bench import prereg

    rule = rule or RULE
    costs = engine.Costs(**prereg.load(select_pairs.CANDIDATE).costs)
    cohorts = prepare(panel, rule)[3]
    return simulate.book(panel, cohorts, cell(rule), costs, intent=True, rule=rule).intent
