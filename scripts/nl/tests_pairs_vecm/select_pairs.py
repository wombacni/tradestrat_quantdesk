"""Which pairs are selected on which refresh day (steps 1 to 5 of the frozen rule).

Refresh day R = F = the first session of a month; everything is decided with data through F-1.
Rows are positions in the panel's calendar. Row ``n`` (one past the data) stands for the next
planned session: a refresh day that the data does not reach yet is selected from the same rows
it would be selected from later. Whether a session is the last of its month comes from the
planned exchange calendar there, never from rows that follow.

Selections are kept twice: in memory per refresh day, keyed by exactly the inputs of that day
(so that the twelve cells, and the unchanged past in the look-ahead probe, are computed once),
and on disk for runs on real panels, keyed by code, parameters and data.
"""

from __future__ import annotations

import hashlib
import json
from collections import Counter
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
from tests_mom_div import nyse_calendar, stockpanel

from tests_pairs_vecm import rule as decide
from tests_pairs_vecm import vecstats
from tests_pairs_vecm.rule import RULE

HERE = Path(__file__).resolve().parent
CANDIDATE = "pairs_vecm"
FUNNEL = ("members", "eligible", "pairs", "after_adf", "after_rank", "after_vecm", "selected")


def fund_rule() -> dict:
    """The rule of the replication set: the stock rule with the changes of Q14."""
    return {**RULE, **RULE["funds"]}


def results_root() -> Path:
    return stockpanel.store_root() / "nl_results" / CANDIDATE


# ------------------------------------------------------------------ the panel as arrays
@dataclass
class Stocks:
    """The panel as arrays (day x name), names in alphabetical order."""

    days: pd.DatetimeIndex
    names: np.ndarray
    close: np.ndarray    # total-return level
    raw: np.ndarray      # as traded
    dollar: np.ndarray   # dollar volume as a trader saw it
    member: np.ndarray   # bool
    sector: np.ndarray   # today's label (funds: the frozen group), "" = none


def stocks_of(panel) -> Stocks:
    days = panel.prices.index
    member = panel.extra["member"]
    names = sorted(c for c in panel.prices.columns if c in member.columns)

    def table(key: str) -> np.ndarray:
        return panel.extra[key].reindex(index=days, columns=names).to_numpy(dtype=float)

    return Stocks(
        days=days, names=np.array(names, dtype=str),
        close=panel.prices[names].to_numpy(dtype=float), raw=table("close_raw"),
        dollar=table("dollar_volume_traded"),
        member=table("member") > 0.5,   # no row is not a member
        sector=panel.extra["sector"].reindex(names).fillna("").to_numpy(dtype=str))


# ------------------------------------------------------------------ the calendar
def extended_days(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The data's sessions and the next two planned ones."""
    one = nyse_calendar.next_session(days[-1])
    return days.append(pd.DatetimeIndex([one, nyse_calendar.next_session(one)]))


def month_number(days: pd.DatetimeIndex) -> np.ndarray:
    return (days.year * 12 + days.month).to_numpy()


def refresh_rows(days: pd.DatetimeIndex) -> np.ndarray:
    """Rows that are the first of their month (not the first row of the data)."""
    return np.flatnonzero(np.diff(month_number(days)) != 0) + 1


def cohort_rows(days: pd.DatetimeIndex, eval_start, months: int | None = None) -> list[tuple]:
    """``(F, L)`` of every cohort, in rows. The first cohort is the one with which ``months``
    cohorts run on the first reported day (Q7). ``L`` is the last session before the refresh day
    ``months`` months later, None where that lies beyond the next planned session. F or L may be
    ``len(days)``, the next planned session."""
    months = months or RULE["cohort_months"]
    n = len(days)
    month = month_number(extended_days(days))
    refresh = np.flatnonzero(np.diff(month[: n + 1]) != 0) + 1
    before = refresh[refresh <= days.searchsorted(pd.Timestamp(eval_start))]
    if not len(before):
        return []
    last_of_month = np.flatnonzero(np.diff(month[: n + 2]) != 0)    # rows 0 .. n
    out = []
    for f in refresh[refresh >= before[-min(months, len(before))]]:
        ends = last_of_month[month[last_of_month] == month[f] + months - 1]
        out.append((int(f), int(ends[0]) if len(ends) else None))
    return out


# ------------------------------------------------------------------ eligibility
def eligible(s: Stocks, f: int, rule: dict | None = None) -> np.ndarray:
    """Columns eligible on refresh row ``f``, with data through f-1: member on f-1, a sector
    label, a close on every one of the last ``closes_needed`` sessions, raw close above the floor
    (where there is one), median dollar volume of the last sessions (all present) above the
    floor."""
    rule = rule or RULE
    closes, liquid = rule["closes_needed"], rule["dollar_volume_days"]
    if f < closes:
        return np.zeros(0, dtype=int)
    ok = s.member[f - 1] & (s.sector != "")
    if rule["min_close_raw"] is not None:
        with np.errstate(invalid="ignore"):
            ok = ok & (s.raw[f - 1] > rule["min_close_raw"])
    cand = np.flatnonzero(ok)
    cand = cand[np.isfinite(s.close[f - closes : f][:, cand]).all(axis=0)]
    window = s.dollar[f - liquid : f][:, cand]
    full = np.isfinite(window).all(axis=0)
    cand, window = cand[full], window[:, full]
    if not len(cand):
        return cand
    return cand[np.median(window, axis=0) > rule["min_dollar_volume"]]


def sector_groups(s: Stocks, cols: np.ndarray) -> dict[str, np.ndarray]:
    """Sector -> its columns (in alphabetical order, as ``cols``), sectors with a pair only."""
    out = {}
    for label in np.unique(s.sector[cols]):
        group = cols[s.sector[cols] == label]
        if len(group) > 1:
            out[str(label)] = group
    return out


def all_pairs(n: int) -> np.ndarray:
    """Every pair (i < j) of n series, so x is the alphabetically first."""
    return np.stack(np.triu_indices(n, k=1), axis=1)


def log_window(s: Stocks, f: int, cols: np.ndarray, rule: dict | None = None) -> np.ndarray:
    """Log adjusted closes of the formation window f-formation_days .. f-1."""
    rule = rule or RULE
    return np.log(s.close[f - rule["formation_days"] : f][:, cols])


# ------------------------------------------------------------------ the five steps
def survivors_of_group(window: np.ndarray, rule: dict) -> tuple[list[dict], dict]:
    """Steps 1 to 4 for one sector: ``window`` = log prices (days x names, alphabetical).
    Returns the surviving pairs (``i``, ``j`` = columns of the window) and the funnel counts."""
    pairs = all_pairs(window.shape[1])
    counts = {"pairs": len(pairs), "after_adf": 0, "after_rank": 0, "after_vecm": 0}
    # 1. both price series look like unit roots
    unit = vecstats.adf(window, rule["adf_maxlag"])["pvalue"]
    with np.errstate(invalid="ignore"):
        pairs = pairs[(unit[pairs] > rule["adf_level"]).all(axis=1)]
    counts["after_adf"] = len(pairs)
    if not len(pairs):
        return [], counts
    # 2. VAR order by BIC; 3. rank exactly one
    bic = vecstats.var_bic(window, pairs, rule["var_max_order"])
    order = vecstats.var_order(bic, rule["var_min_order"])
    fit = vecstats.reduced_rank(window, pairs, order - 1, constant=True)
    one = decide.rank_exactly_one(fit["trace"], rule["trace_crit"])
    counts["after_rank"] = int(one.sum())
    # 4. the error-correction filters
    flags = decide.vecm_filters(fit["beta2"], fit["alpha"], fit["p_alpha"], rule)
    keep = one & flags["keep"]
    counts["after_vecm"] = int(keep.sum())
    out = []
    for k in np.flatnonzero(keep):
        i, j = int(pairs[k, 0]), int(pairs[k, 1])
        beta = float(flags["beta"][k])
        spread = window[:, i] - beta * window[:, j]
        out.append({
            "i": i, "j": j, "beta": beta, "mean": float(spread.mean()),
            "sd": float(spread.std(ddof=1)), "alpha_x": float(fit["alpha"][k, 0]),
            "alpha_y": float(fit["alpha"][k, 1]), "p_x": float(fit["p_alpha"][k, 0]),
            "p_y": float(fit["p_alpha"][k, 1]), "kappa": float(flags["kappa"][k]),
            "half_life": float(flags["half_life"][k]), "trace": float(fit["trace"][k, 0]),
            "order": int(order[k]), "adf_p_x": float(unit[i]), "adf_p_y": float(unit[j])})
    return out, counts


def capped(ranked: list[dict], max_pairs: int, max_per_stock: int) -> list[dict]:
    """From the top: each name at most ``max_per_stock`` times, at most ``max_pairs`` pairs."""
    out, used = [], Counter()
    for pair in ranked:
        if len(out) == max_pairs:
            break
        if used[pair["x"]] >= max_per_stock or used[pair["y"]] >= max_per_stock:
            continue
        out.append(pair)
        used.update((pair["x"], pair["y"]))
    return out


def select(s: Stocks, f: int, rule: dict | None = None) -> tuple[list[dict], dict]:
    """``(selected pairs in rank order, funnel counts)`` of the refresh row ``f``."""
    rule = rule or RULE
    cols = eligible(s, f, rule)
    funnel = dict.fromkeys(FUNNEL, 0)
    funnel["members"] = int(s.member[f - 1].sum()) if f > 0 else 0
    funnel["eligible"] = len(cols)
    found = []
    for sector, group in sector_groups(s, cols).items():
        kept, counts = survivors_of_group(log_window(s, f, group, rule), rule)
        for key, value in counts.items():
            funnel[key] += value
        for pair in kept:
            i, j = pair.pop("i"), pair.pop("j")
            found.append({"x": str(s.names[group[i]]), "y": str(s.names[group[j]]),
                          "sector": sector, **pair})
    # 5. rank by the trace statistic, ties by ticker
    ranked = sorted(found, key=lambda p: (-p["trace"], p["x"], p["y"]))
    chosen = capped(ranked, rule["max_pairs"], rule["max_per_stock"])
    funnel["selected"] = len(chosen)
    return [{"rank": n + 1, **pair} for n, pair in enumerate(chosen)], funnel


# ------------------------------------------------------------------ all refresh days, cached
_MEMO: dict[str, tuple] = {}


def _digest(*parts) -> str:
    out = hashlib.sha256()
    for part in parts:
        if isinstance(part, np.ndarray):
            out.update(str(part.shape).encode())
            out.update(np.ascontiguousarray(part).tobytes())
        else:
            out.update(str(part).encode())
    return out.hexdigest()


def day_key(s: Stocks, f: int, rule: dict) -> str:
    """A hash of exactly what ``select`` reads for row ``f``."""
    closes = max(rule["closes_needed"], rule["formation_days"])
    lo = max(f - closes, 0)
    return _digest(
        json.dumps(rule, sort_keys=True, default=str), "|".join(s.names), "|".join(s.sector),
        s.member[f - 1], s.raw[f - 1] if rule["min_close_raw"] is not None else "",
        s.close[lo:f], s.dollar[max(f - rule["dollar_volume_days"], 0) : f])


def code_key() -> str:
    return _digest(*[(HERE / name).read_text()
                     for name in ("vecstats.py", "rule.py", "select_pairs.py")])


def _file_key(s: Stocks, rows: list[int], rule: dict) -> str:
    last = max(rows)
    return _digest(
        code_key(), json.dumps(rule, sort_keys=True, default=str), rows, "|".join(s.names),
        "|".join(s.sector), s.days[:last].asi8, s.member[:last], s.raw[:last], s.close[:last],
        s.dollar[:last])


def select_all(s: Stocks, rows: list[int], rule: dict | None = None,
               cache: Path | None = None) -> dict[int, tuple[list[dict], dict]]:
    """``{f: (pairs, funnel)}``. ``cache``: folder for the disk copy (real panels only)."""
    rule = rule or RULE
    path = None
    if cache is not None and rows:
        path = Path(cache) / f"selection_{_file_key(s, rows, rule)[:20]}.json"
        if path.exists():
            saved = json.loads(path.read_text())
            return {int(f): (v["pairs"], v["funnel"]) for f, v in saved.items()}
    out = {}
    for f in rows:
        key = day_key(s, f, rule)
        if key not in _MEMO:
            _MEMO[key] = select(s, f, rule)
        out[f] = _MEMO[key]
    if path is not None:
        path.parent.mkdir(parents=True, exist_ok=True)
        part = path.with_suffix(".tmp")
        part.write_text(json.dumps({str(f): {"pairs": p, "funnel": n}
                                    for f, (p, n) in out.items()}))
        part.replace(path)
    return out


# ------------------------------------------------------------------ tables
def tables(s: Stocks, selections: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(pair list, funnel table)``, one row per cohort and pair / per cohort."""
    ext = extended_days(s.days)
    pairs = [{"cohort": ext[f], **pair} for f, (chosen, _) in selections.items()
             for pair in chosen]
    funnel = [{"cohort": ext[f], **counts} for f, (_, counts) in selections.items()]
    return pd.DataFrame(pairs), pd.DataFrame(funnel)
