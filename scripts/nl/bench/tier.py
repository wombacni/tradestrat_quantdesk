"""The bar of protocol section 6: nine criteria, then tier A, B or C.

:func:`check` only compares numbers computed elsewhere with the fixed thresholds. ``None`` means
the evidence is missing and never counts as passed. A: all nine hold. B: 1, 2, 5, 7 and 8 hold,
and 3 or 6. C: everything else.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np
import pandas as pd

from quantdesk.validation import annual_sharpe, combo_key

from . import registry, stats
from .engine import FINANCING_FLOOR
from .prereg import locked_reads
from .validate import Headline, from_result, grid_cells, onto_sessions, plateau_share

ALPHA_T = 2.0                # criterion 3 with published evidence
ALPHA_T_NO_EVIDENCE = 3.0    # and without
DSR_MIN = 0.95               # 4
PBO_MAX = 0.20               # 4
PBO_MIN_CELLS = 8            # below this the overfitting probability does not apply
LOCKED_SHARE = 0.5           # 5: locked Sharpe over development Sharpe
REPLICATION_T = 1.5          # 6
PLATEAU_MIN = 0.70           # 7
YEAR_SHARE_MAX = 0.5         # 7
BEST_DAYS = 10               # 7
BEST_MONTHS = 3              # 7, monthly data (amendment A7)
REIMPL_CORRELATION = 0.99    # 9
REIMPL_SHARPE_GAP = 0.05     # 9

NAMES = {
    1: "economic reason and prior evidence", 2: "net Sharpe interval above zero",
    3: "adds something", 4: "survives the trial count", 5: "locked period", 6: "replication",
    7: "plateau and concentration", 8: "tradable", 9: "independent re-implementation",
}


@dataclass(frozen=True)
class Replicated:
    """One replication set run with the frozen rule: excess Sharpe and Newey-West t of the mean."""

    name: str
    sharpe: float | None
    t: float | None
    counts: bool = True   # False: a sort that used the fill's own price, an upper bound (A5)


@dataclass(frozen=True, kw_only=True)
class TierInputs:
    """Every number the bar needs; None = not (yet) measured. Sharpes are on excess returns."""

    candidate: str
    role: str                              # alpha | diversifier
    has_published_evidence: bool           # raises the alpha hurdle to 3.0 if False
    needs_factors: bool                    # the factor alpha is a gate too (A6: only if named)
    n_cells: int                           # cells of the pre-registered grid
    prior_confirmed: bool | None = None    # 1: a person's judgement
    lag: int | None = None                 # 2
    execution: str | None = None           # "intraday_1540": lag 0 on prices seen before 15:40
    intraday_probe: bool | None = None     # the look-ahead probe on the minute bars passed
    sharpe: float | None = None            # headline, development period
    sharpe_lo: float | None = None
    sharpe_hi: float | None = None
    sharpe_2x: float | None = None
    alpha_t_benchmark: float | None = None  # 3
    alpha_t_factors: float | None = None
    mix_gain: float | None = None          # 3, diversifier: Sharpe(mix) - Sharpe(base)
    mix_gain_lo: float | None = None
    mix_gain_hi: float | None = None
    mix_base: str | None = None            # where several bases are given: the weakest one
    alpha_t_needed: float | None = None    # a higher hurdle set by the pre-registration
    dsr: float | None = None               # 4: on the candidate's own trials (I5)
    n_trials: int | None = None            # the count behind it: registered, at least the grid
    dsr_programme: float | None = None     # reported only: with all trials of the programme
    n_trials_programme: int | None = None
    pbo: float | None = None
    pbo_gate: bool = True                  # False for a grid-average headline (amendment A4)
    locked_sharpe: float | None = None     # 5
    locked_reads: int | None = None
    replications: tuple[Replicated, ...] = ()  # 6
    plateau_share: float | None = None     # 7
    total_excess: float | None = None      # compounded excess return of the headline path
    year_share: float | None = None        # largest year's share of the log excess growth
    total_without_best: float | None = None  # compounded without the best 10 days
    best_dropped: str = "10 days"
    unit: str = "year"                     # or "window": year_share is then the largest window's
    tradable_declared: bool | None = None  # 8
    whole_share_sharpe: float | None = None
    reimpl_correlation: float | None = None  # 9: daily returns
    reimpl_sharpe_gap: float | None = None   # absolute difference of the Sharpes
    max_tier: str | None = None            # a cap the pre-registration sets
    conditions: tuple[tuple[str, bool | None], ...] = ()  # its further conditions for A and B


# ------------------------------------------------------------------------- three values
def _num(x):
    """A finite float or None."""
    if x is None:
        return None
    x = float(x)
    return x if math.isfinite(x) else None


def _cmp(x, op: str, limit) -> bool | None:
    x, limit = _num(x), _num(limit)
    if x is None or limit is None:
        return None
    return {">=": x >= limit, "<=": x <= limit, ">": x > limit}[op]


def _all(*parts) -> bool | None:
    if any(p is False for p in parts):
        return False
    return None if any(p is None for p in parts) else True


def _any(*parts) -> bool | None:
    if any(p is True for p in parts):
        return True
    return None if any(p is None for p in parts) else False


def _said(x, spec: str = ".2f") -> str:
    x = _num(x)
    return "missing" if x is None else format(x, spec)


def _criterion(number: int, passed, numbers: dict, threshold: str, sentence: str) -> dict:
    word = {True: "Passed", False: "Failed", None: "Not shown (evidence missing)"}[passed]
    return {"name": NAMES[number], "passed": passed, "numbers": numbers, "threshold": threshold,
            "sentence": f"{word}: {sentence}"}


# ------------------------------------------------------------------------- the criteria
def _c1(i: TierInputs) -> dict:
    passed = None if i.prior_confirmed is None else bool(i.prior_confirmed)
    listed = "listed" if i.has_published_evidence else "none listed"
    return _criterion(1, passed, {"prior_confirmed": i.prior_confirmed,
                                  "has_published_evidence": i.has_published_evidence},
                      "economic reason and evidence older than the test, or an equal prior",
                      f"published evidence {listed}, judgement: {i.prior_confirmed}.")


def _c2(i: TierInputs) -> dict:
    lag_ok = None if i.lag is None else i.lag >= 1
    if i.lag == 0 and i.execution == "intraday_1540":
        lag_ok = i.intraday_probe  # None: not probed, not shown
    passed = _all(lag_ok, _cmp(i.sharpe_lo, ">", 0), _cmp(i.sharpe_2x, ">", 0))
    return _criterion(
        2, passed, {"sharpe": _num(i.sharpe), "lo": _num(i.sharpe_lo), "hi": _num(i.sharpe_hi),
                    "sharpe_double_cost": _num(i.sharpe_2x), "lag": i.lag,
                    "execution": i.execution, "intraday_probe": i.intraday_probe},
        "lag 1 (or a probed price from before 15:40), 95% interval above 0 and Sharpe at double "
        "cost above 0",
        f"Sharpe {_said(i.sharpe)} (95% {_said(i.sharpe_lo)} to {_said(i.sharpe_hi)}), at double "
        f"cost {_said(i.sharpe_2x)}, lag {i.lag}"
        + (f" ({i.execution}, probe passed: {i.intraday_probe})." if i.execution else "."))


def _c3(i: TierInputs) -> dict:
    hurdle = ALPHA_T if i.has_published_evidence else ALPHA_T_NO_EVIDENCE
    hurdle = max(hurdle, i.alpha_t_needed or 0.0)
    alpha = _all(_cmp(i.alpha_t_benchmark, ">=", hurdle),
                 _cmp(i.alpha_t_factors, ">=", hurdle) if i.needs_factors else True)
    passed = alpha
    text = f"alpha t {_said(i.alpha_t_benchmark)} against the benchmark"
    if i.needs_factors:
        text += f" and {_said(i.alpha_t_factors)} against the factors"
    text += f" (needed {hurdle:.1f})"
    if not i.needs_factors and _num(i.alpha_t_factors) is not None:
        text += f"; reported only: {_said(i.alpha_t_factors)} against the factors"
    if i.role == "diversifier":
        passed = _any(alpha, _cmp(i.mix_gain_lo, ">", 0))
        text += (f"; adding it to {i.mix_base or 'the base'} moves the Sharpe by "
                 f"{_said(i.mix_gain)} (interval from "
                 f"{_said(i.mix_gain_lo)}, needed above 0)")
    return _criterion(
        3, passed, {"alpha_t_benchmark": _num(i.alpha_t_benchmark),
                    "alpha_t_factors": _num(i.alpha_t_factors), "mix_gain": _num(i.mix_gain),
                    "mix_gain_lo": _num(i.mix_gain_lo), "mix_gain_hi": _num(i.mix_gain_hi),
                    "mix_base": i.mix_base},
        f"Newey-West alpha t >= {hurdle:.1f}" + (
            ", or a Sharpe gain for the base portfolio with an interval above 0"
            if i.role == "diversifier" else ""), text + ".")


def _c4(i: TierInputs) -> dict:
    applies = i.n_cells >= PBO_MIN_CELLS
    dsr_ok = _cmp(i.dsr, ">=", DSR_MIN)
    with_gate = _all(dsr_ok, _cmp(i.pbo, "<=", PBO_MAX) if applies else True)
    passed = with_gate if i.pbo_gate else dsr_ok
    text = f"deflated Sharpe {_said(i.dsr)} on {i.n_trials} own trials (needed {DSR_MIN})"
    limit = f"at most {PBO_MAX}" if i.pbo_gate else (
        f"reported only, the headline picks no cell; the gate of {PBO_MAX} would "
        + ("pass" if with_gate else "fail"))
    text += (f", overfitting probability {_said(i.pbo)} ({limit})" if applies else
             f", overfitting probability not applicable below {PBO_MIN_CELLS} cells")
    programme = _num(i.dsr_programme)
    if programme is not None:
        text += (f"; for information, with all {i.n_trials_programme} trials of the programme the "
                 f"deflated Sharpe is {programme:.2f}")
    return _criterion(
        4, passed, {"dsr": _num(i.dsr), "n_trials": i.n_trials, "dsr_programme": programme,
                    "n_trials_programme": i.n_trials_programme,
                    "n_cells": i.n_cells, "pbo": _num(i.pbo), "pbo_applies": applies,
                    "pbo_gate": i.pbo_gate, "passed_with_pbo_gate": with_gate},
        f"deflated Sharpe >= {DSR_MIN}" + (
            f" and, from {PBO_MIN_CELLS} cells, PBO <= {PBO_MAX}" if i.pbo_gate else ""),
        text + ".")


def _c5(i: TierInputs) -> dict:
    dev, locked = _num(i.sharpe), _num(i.locked_sharpe)
    needed = None if dev is None else LOCKED_SHARE * dev
    passed = _all(_cmp(dev, ">", 0), _cmp(locked, ">", 0), _cmp(locked, ">=", needed))
    return _criterion(
        5, passed, {"locked_sharpe": locked, "development_sharpe": dev,
                    "locked_reads": i.locked_reads},
        f"same (positive) sign and at least {LOCKED_SHARE} of the development Sharpe",
        f"locked Sharpe {_said(locked)} against {_said(dev)} in development.")


def _c6(i: TierInputs) -> dict:
    positive = _cmp(i.sharpe, ">", 0)
    each = [_all(positive, _cmp(r.sharpe, ">", 0), _cmp(r.t, ">=", REPLICATION_T))
            for r in i.replications]
    each = [p if r.counts or p is False else None
            for p, r in zip(each, i.replications, strict=True)]
    passed = _any(*each) if each else None
    sets = ", ".join(f"{r.name} (Sharpe {_said(r.sharpe)}, t {_said(r.t)}"
                     + (")" if r.counts else ", lag 0: an upper bound, not counted)")
                     for r in i.replications) or "no replication set run"
    return _criterion(
        6, passed, {"sets": [{"name": r.name, "sharpe": _num(r.sharpe), "t": _num(r.t),
                              "passed": p} for r, p in zip(i.replications, each, strict=True)]},
        f"at least one unused dataset with the same sign and t >= {REPLICATION_T}",
        f"{sum(p is True for p in each)} of {len(each)} replicate: {sets}.")


def _c7(i: TierInputs) -> dict:
    total = _cmp(i.total_excess, ">", 0)
    year = False if total is False else _cmp(i.year_share, "<=", YEAR_SHARE_MAX)
    passed = _all(_cmp(i.plateau_share, ">=", PLATEAU_MIN), total, year,
                  _cmp(i.total_without_best, ">", 0))
    return _criterion(
        7, passed, {"plateau_share": _num(i.plateau_share), "year_share": _num(i.year_share),
                    "total_excess": _num(i.total_excess),
                    "total_without_best_days": _num(i.total_without_best), "unit": i.unit},
        f"plateau >= {PLATEAU_MIN:.0%}, largest {i.unit} <= {YEAR_SHARE_MAX:.0%} of the total, "
        f"positive without the best {i.best_dropped}",
        f"{_said(i.plateau_share, '.0%')} of the grid positive, largest {i.unit} "
        f"{_said(i.year_share, '.0%')} of the total excess growth, without the best "
        f"{i.best_dropped} {_said(i.total_without_best, '+.1%')}.")


def _c8(i: TierInputs) -> dict:
    declared = None if i.tradable_declared is None else bool(i.tradable_declared)
    passed = _all(declared, _cmp(i.whole_share_sharpe, ">", 0))
    return _criterion(
        8, passed, {"declared": declared, "whole_share_sharpe": _num(i.whole_share_sharpe)},
        "declared tradable on Alpaca, and positive with whole shares on 100,000 USD",
        f"declared: {declared}, whole-share Sharpe {_said(i.whole_share_sharpe)}.")


def _c9(i: TierInputs) -> dict:
    gap = None if _num(i.reimpl_sharpe_gap) is None else abs(i.reimpl_sharpe_gap)
    passed = _all(_cmp(i.reimpl_correlation, ">=", REIMPL_CORRELATION),
                  _cmp(gap, "<=", REIMPL_SHARPE_GAP))
    return _criterion(
        9, passed, {"correlation": _num(i.reimpl_correlation), "sharpe_gap": gap},
        f"daily correlation >= {REIMPL_CORRELATION} and Sharpe within {REIMPL_SHARPE_GAP}",
        f"correlation {_said(i.reimpl_correlation, '.4f')}, Sharpe gap {_said(gap, '.3f')}.")


def check(inputs: TierInputs) -> dict:
    """``{candidate, tier, tier_with_pbo_gate, criteria: {1..9: {name, passed, numbers, threshold,
    sentence}}, failed, missing, conditions, max_tier}``. ``tier`` is the verdict under the
    protocol as amended (A4); ``tier_with_pbo_gate`` the one before that amendment."""
    if inputs.role not in ("alpha", "diversifier"):
        raise ValueError(f"role must be alpha or diversifier, got {inputs.role!r}")
    criteria = {n: f(inputs) for n, f in enumerate(
        (_c1, _c2, _c3, _c4, _c5, _c6, _c7, _c8, _c9), start=1)}
    holds = {n: c["passed"] is True for n, c in criteria.items()}
    conditions = {name: held for name, held in inputs.conditions}
    extra = all(held is True for held in conditions.values())

    def verdict(holds: dict) -> str:
        if all(holds.values()) and extra and inputs.max_tier is None:
            return "A"
        if all(holds[n] for n in (1, 2, 5, 7, 8)) and (holds[3] or holds[6]) and extra \
                and inputs.max_tier != "C":
            return "B"
        return "C"

    tier = verdict(holds)
    gated = verdict({**holds, 4: criteria[4]["numbers"]["passed_with_pbo_gate"] is True})
    return {
        "candidate": inputs.candidate, "tier": tier, "tier_with_pbo_gate": gated,
        "criteria": criteria,
        "failed": [n for n, c in criteria.items() if c["passed"] is False],
        "missing": [n for n, c in criteria.items() if c["passed"] is None],
        "conditions": conditions, "max_tier": inputs.max_tier,
    }


# ------------------------------------------------------------------ from engine results
def _path(obj, kind: str, prereg, *, terms=None, real: bool = False) -> Headline:
    """``obj`` as a path; on real data it must be this candidate's, from a panel of that kind (and
    dataset), at the pre-registered lag, costs and cash. ``terms``: the replication set, or None
    for the main test; ``real``: the headline is on real data."""
    path = obj if isinstance(obj, Headline) else from_result(obj)
    terms = prereg if terms is None else terms
    if real and path.dataset == "synthetic":
        raise ValueError(f"the {kind} evidence is synthetic, the headline is not")
    lag, execution = getattr(terms, "lag", 1), getattr(terms, "execution", None)
    if path.lag != lag and path.lag < 1:
        raise ValueError(f"the {kind} evidence was run at lag {path.lag}: a bound, not a result")
    if path.dataset == "synthetic":
        return path
    if path.settings.get("kind") != kind:
        raise ValueError(f"the {kind} evidence must come from a {kind} panel, not "
                         f"{path.settings.get('kind')!r}")
    if path.dataset != terms.dataset:
        raise ValueError(f"pre-registered dataset {terms.dataset!r}, got {path.dataset!r}")
    if path.candidate != prereg.id:
        raise ValueError(f"the {kind} evidence belongs to {path.candidate!r}, not {prereg.id!r}")
    wrong = []
    if terms.costs != "text":
        floor = {"financing_spread": max(FINANCING_FLOOR,
                                         terms.costs.get("financing_spread", 0.0))}
        wrong = [k for k, v in {**terms.costs, **floor}.items()
                 if k in path.settings and path.settings[k] != v]
    if terms.cash != "text" and path.settings.get("cash") != terms.cash:
        wrong.append("cash")
    if path.lag != lag or path.settings.get("execution") != execution:
        wrong.append("lag or execution")
    if wrong:
        raise ValueError(f"the {kind} run differs from the pre-registration in {wrong}")
    return path


def _whole_grid(path: Headline, kind: str, n_cells: int) -> None:
    """Beside a grid-average headline, the other evidence is the average of the same grid."""
    if n_cells > 1 and path.kind == "single" and path.settings.get("cells", 1) != n_cells:
        raise ValueError(f"the {kind} path is one cell, the headline is the average of {n_cells}")


def _on(series, index: pd.DatetimeIndex, what: str):
    """``series`` or frame on exactly ``index``; a day without a value is an error, not a zero."""
    out = series.reindex(index)
    if np.any(out.isna().to_numpy()):
        raise ValueError(f"{what}: no value for every day of the headline path")
    return out


def _mix(prereg, excess: pd.Series, base: pd.Series, ppy: int, seed: int) -> dict:
    rule = prereg.mix["rule"]
    mixed = stats.mix_with_base(base, excess, rule="equal" if rule == "fixed" else rule,
                                weight=prereg.mix.get("weight"))
    start = mixed["n_warmup"]  # before it the weights are not the rule's
    gain = stats.bootstrap_sharpe_diff(mixed["mix"].iloc[start:], base.iloc[start:], seed=seed,
                                       ppy=ppy)
    return {"mix_gain": gain["diff"], "mix_gain_lo": gain["lo"], "mix_gain_hi": gain["hi"]}


def _mixes(prereg, head: Headline, base, seed: int) -> dict:
    """The gain over ``base``; with several bases ({name: series}) all must gain, so the one with
    the lowest interval counts. A path on calendar days is first compounded onto the sessions."""
    several = base if isinstance(base, dict) else {None: base}
    out = []
    for name, series in several.items():
        path = head if head.ppy == 252 or head.daily.index.equals(series.index) \
            else onto_sessions(head, series.index)
        excess = path.daily["excess"]
        out.append({**_mix(prereg, excess, _on(series, excess.index, "base"), path.ppy, seed),
                    "mix_base": name})
    return min(out, key=lambda m: m["mix_gain_lo"])


def from_results(prereg, head: Headline, grid_result, *, benchmark,
                 prior_confirmed: bool | None, tradable_declared: bool | None,
                 factors: pd.DataFrame | None = None, base=None,
                 locked=None, replications: dict | None = None, shares=None,
                 reimplementation=None, n_trials_own: int | None = None,
                 windows: pd.Series | None = None, intraday_probe=None,
                 conditions: dict | None = None, seed: int = 0) -> TierInputs:
    """Compute :class:`TierInputs` from the bench's results; what is not given stays missing.

    ``head``: the development headline path; ``grid_result``: the development grid.
    ``benchmark``: daily **total** returns of the pre-registered benchmark, SPY where the file says
    "none" (the T-bill rate is subtracted here); ``{name: series}`` where the file names several:
    the lowest alpha t then counts. ``factors``: daily factor returns (excess or long-short),
    exactly the pre-registered ones. ``base``: daily **excess** returns of the portfolio a
    diversifier joins, or ``{name: series}`` where the gain is needed over each of several.
    ``locked``: the locked path; ``replications``: {set name: path}; ``shares``: the whole-share
    run; ``reimplementation``: the independent path on the same days. A path is a
    ``validate.Headline`` or an engine ``Result``. ``n_trials_own`` defaults to the registry.
    ``windows``: the window of each day (see ``stats.window_table``) where the pre-registered unit
    is the window. ``intraday_probe``: the result of ``intraday.probe`` (its ``ok`` counts:
    passed, and the signal reacts to the bars). ``conditions``: {name: held}
    for the further conditions of the pre-registration.
    """
    cells = {combo_key(c) for c in grid_cells(prereg.grid)}
    if cells != {combo_key(c) for c in grid_result.cells}:
        raise ValueError("grid_result is not the pre-registered grid")
    if head.kind != prereg.headline and not (head.kind == "single" and len(cells) == 1):
        raise ValueError(f"the pre-registered headline is {prereg.headline}, not {head.kind}")
    intraday_probe = getattr(intraday_probe, "ok", intraday_probe)
    _path(head, "dev", prereg)
    real = head.dataset != "synthetic"
    ppy, daily = head.ppy, head.daily
    excess, index = daily["excess"], daily.index
    interval = stats.bootstrap_sharpe(excess, seed=seed, ppy=ppy)
    by_cell = [annual_sharpe(grid_result.excess[c], ppy) for c in grid_result.excess.columns]
    n_cells = len(by_cell)
    own = registry.own_trials(prereg.id) if n_trials_own is None else n_trials_own
    n_all = max(n_cells, own or 0)
    # a single cell has no spread of its own: take the registered trials' Sharpes
    spread = by_cell if n_cells > 1 or n_all == 1 else registry.own_trial_sharpes(prereg.id)
    if n_trials_own is None and n_all > n_cells:  # more was tried than the grid: use its spread
        spread = registry.own_trial_sharpes(prereg.id)
    every, n_every = registry.trial_sharpes(), registry.count_trials()
    out = {
        "candidate": prereg.id, "role": prereg.role,
        "has_published_evidence": bool(prereg.published_evidence),
        "needs_factors": bool(getattr(prereg, "factor_gate", False)), "n_cells": n_cells,
        "pbo_gate": head.kind != "grid_average",
        "prior_confirmed": prior_confirmed, "tradable_declared": tradable_declared,
        "lag": head.lag, "sharpe": interval["sharpe"], "sharpe_lo": interval["lo"],
        "sharpe_hi": interval["hi"], "sharpe_2x": annual_sharpe(daily["excess_2x"], ppy),
        "dsr": stats.dsr(excess, trial_sharpes=spread, n_trials=n_all, ppy=ppy)["dsr"]
        if len(spread) > 1 or n_all == 1 else None,
        "n_trials": n_all,
        "dsr_programme": stats.dsr(excess, trial_sharpes=every, n_trials=n_every, ppy=ppy)["dsr"]
        if len(every) > 1 else None,
        "n_trials_programme": n_every or None,
        "plateau_share": plateau_share(by_cell),
        "total_excess": float(np.prod(1.0 + excess.to_numpy()) - 1.0),
        "year_share": stats.year_share(excess)["year_share"],
        "total_without_best": stats.drop_best_days(
            excess, BEST_MONTHS if ppy == 12 else BEST_DAYS)["total_without"],
        "best_dropped": f"{BEST_MONTHS} months" if ppy == 12 else f"{BEST_DAYS} days",
        "execution": head.settings.get("execution"), "intraday_probe": intraday_probe,
        "alpha_t_needed": getattr(prereg, "alpha_t", None),
        "max_tier": getattr(prereg, "max_tier", None),
    }
    if getattr(prereg, "unit", None) == "window":
        out["unit"] = "window"
        out["year_share"] = None if windows is None \
            else stats.window_table(excess, windows)["largest_share"]
    needed, held = tuple(getattr(prereg, "conditions", ())), dict(conditions or {})
    if set(held) - set(needed):
        raise ValueError(f"conditions that are not pre-registered: {set(held) - set(needed)}")
    out["conditions"] = tuple((name, held.get(name)) for name in needed)
    if n_cells >= PBO_MIN_CELLS:
        out["pbo"] = stats.cscv_pbo(grid_result.excess, ppy=ppy)["pbo"]
    several = benchmark if isinstance(benchmark, dict) else {"benchmark": benchmark}
    out["alpha_t_benchmark"] = min(
        stats.newey_west_alpha(excess, _on(b, index, name) - daily["rf"], ppy=ppy)["t_alpha"]
        for name, b in several.items())
    if factors is not None:
        if sorted(factors.columns) != sorted(prereg.factors):
            raise ValueError(f"factors must be the pre-registered ones: {prereg.factors}")
        out["alpha_t_factors"] = stats.newey_west_alpha(
            excess, _on(factors, index, "factors"), ppy=ppy)["t_alpha"]
    if base is not None and prereg.role == "diversifier":
        out.update(_mixes(prereg, head, base, seed))
    if locked is not None:
        path = _path(locked, "locked", prereg, real=real)
        if head.kind == "grid_average":
            _whole_grid(path, "locked", n_cells)
        if path.daily.index[0] <= index[-1]:
            raise ValueError("the locked path must start after the development path ends")
        out["locked_sharpe"] = annual_sharpe(path.daily["excess"], ppy)
        out["locked_reads"] = sum(r["kind"] == "locked" for r in locked_reads(prereg.id))
        if real and not out["locked_reads"]:
            raise ValueError("locked_reads.csv has no read for this candidate")
    by_name = {r.name: r for r in prereg.replication}
    given = dict(replications or {})
    unknown = sorted(set(given) - set(by_name))
    if unknown:
        raise ValueError(f"not pre-registered replication set(s): {unknown}")
    sets = []
    for name, one in by_name.items():  # a set not run stays missing evidence
        if name not in given:
            sets.append(Replicated(name, None, None))
            continue
        path = _path(given[name], "replication", prereg, terms=one, real=real)
        own_grid = getattr(one, "grid", None)
        if head.kind == "grid_average":
            _whole_grid(path, name, n_cells if own_grid is None else len(grid_cells(own_grid)))
        x = path.daily["excess"]
        probed = path.settings.get("execution") == "intraday_1540" and intraday_probe is True
        sets.append(Replicated(name, annual_sharpe(x, path.ppy),
                               stats.mean_t(x, ppy=path.ppy)["t"],
                               path.lag >= 1 or probed or getattr(one, "skips_month", False)))
    out["replications"] = tuple(sets)
    if shares is not None:
        if not hasattr(shares, "comparison"):
            raise ValueError("shares must be the result of run_shares")
        _path(shares, "dev", prereg, real=real)
        out["whole_share_sharpe"] = annual_sharpe(shares.daily["excess"], shares.ppy)
    if reimplementation is not None:
        if reimplementation is head or reimplementation is grid_result.average:
            raise ValueError("the headline cannot be its own re-implementation")
        other = _path(reimplementation, "dev", prereg, real=real).daily["excess"]
        if not other.index.equals(index):
            raise ValueError("the re-implementation must cover exactly the days of the headline")
        out["reimpl_correlation"] = float(np.corrcoef(excess, other)[0, 1])
        out["reimpl_sharpe_gap"] = abs(annual_sharpe(other, ppy) - annual_sharpe(excess, ppy))
    return TierInputs(**out)
