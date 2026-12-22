"""The statistics of PROTOCOL section 4 for one stage: one function for all stages.

Sharpe ratios are on excess returns (net minus T-bill; futures: net), annualised with ``ppy``.
"base" is SPY (futures: the SP500 future). Drawdowns are on net (total) returns.
"""

from __future__ import annotations

from collections.abc import Mapping

import pandas as pd
from bench import registry, stats, validate

from quantdesk.validation import annual_sharpe, json_safe

from .stages import Stage

PBO_CELLS = 8          # below this the overfitting probability does not apply
BEST_DAYS = 10
SUBPERIODS = 3
TOP_NAMES = 5
FALSIFIER_CELLS = 9    # of 12, falsifier 3


def mean_daily(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """Equal sub-accounts: the mean of the daily columns."""
    return sum(frames) / len(frames)


# ------------------------------------------------------------------------- building blocks
def sharpe_block(daily: pd.DataFrame, ppy: int, n_boot: int, seed: int) -> dict:
    boot = stats.bootstrap_sharpe(daily["excess"], n_boot=n_boot, seed=seed, ppy=ppy)
    full = stats.sharpe(daily["excess"], ppy)
    return {"sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
            "sharpe_2x": annual_sharpe(daily["excess_2x"], ppy),
            "mean_excess_ann": full["mean_ann"], "vol_ann": full["vol_ann"],
            "mean_exposure": float(daily["exposure"].mean()), "n_obs": full["n_obs"]}


def alpha_block(excess: pd.Series, other: pd.Series, ppy: int) -> dict:
    """Newey-West alpha of ``excess`` against ``other`` (both excess returns)."""
    fit = stats.newey_west_alpha(excess, other.rename("x"), ppy=ppy)
    return {"alpha_ann": fit["alpha_ann"], "t_alpha": fit["t_alpha"], "p_alpha": fit["p_alpha"],
            "beta": fit["betas"]["x"], "lags": fit["lags"]}


def diff_block(excess: pd.Series, other: pd.Series, ppy: int, n_boot: int, seed: int) -> dict:
    """Paired block bootstrap of Sharpe(excess) - Sharpe(other)."""
    got = stats.bootstrap_sharpe_diff(excess, other, n_boot=n_boot, seed=seed, ppy=ppy)
    return {"diff": got["diff"], "lo": got["lo"], "hi": got["hi"], "p_le_zero": got["p_le_zero"],
            "sharpe_other": got["sharpe_b"]}


def mix_block(excess: pd.Series, base: pd.Series, rule: str, ppy: int, n_boot: int,
              seed: int) -> dict:
    """Gain of mixing the candidate into the base (inverse volatility), as ``bench.tier`` does
    it: the days before the rule sets the weights are left out."""
    mixed = stats.mix_with_base(base, excess, rule=rule)
    start = mixed["n_warmup"]
    got = stats.bootstrap_sharpe_diff(mixed["mix"].iloc[start:], base.iloc[start:], n_boot=n_boot,
                                      seed=seed, ppy=ppy)
    return {"diff": got["diff"], "lo": got["lo"], "hi": got["hi"], "p_le_zero": got["p_le_zero"],
            "sharpe_mix": got["sharpe_a"], "sharpe_base": got["sharpe_b"],
            "warmup_days": start}


def path_block(daily: pd.DataFrame, ppy: int) -> dict:
    """Turnover, cost break-even and drawdown with time under water (net returns)."""
    return {"turnover": stats.turnover_year(daily, ppy),
            "break_even": stats.cost_break_even(daily, ppy=ppy),
            "drawdown": stats.drawdown(daily["net"], ppy)}


def periods_block(daily: pd.DataFrame, ppy: int) -> dict:
    excess = daily["excess"]
    return {"years": stats.year_table(excess, daily["rf"], ppy),
            "subperiods": stats.subperiod_table(excess, k=SUBPERIODS, ppy=ppy),
            "year_share": stats.year_share(excess, ppy),
            "best_days": stats.drop_best_days(excess, BEST_DAYS, ppy)}


def by_class(contributions: pd.Series, classes: Mapping[str, str]) -> dict:
    """Sum of the instruments' contributions per asset class; every instrument needs one."""
    groups = contributions.index.map(classes)
    if groups.isna().any():
        raise ValueError(f"no class for {list(contributions.index[groups.isna()])}")
    return contributions.groupby(groups).sum().to_dict()


# ------------------------------------------------------------------------------- reports
class Context:
    """What every report of a stage needs."""

    def __init__(self, stage: Stage, mix_rule: str, n_boot: int, seed: int):
        self.stage, self.mix_rule, self.n_boot, self.seed = stage, mix_rule, n_boot, seed
        self.base = stage.base_excess
        self.sixty = stage.daily["60_40"]["excess"]

    def sharpe(self, daily):
        return sharpe_block(daily, self.stage.ppy, self.n_boot, self.seed)

    def against_static(self, daily, static: str):
        other = self.stage.daily[static]["excess"]
        return {"alpha": alpha_block(daily["excess"], other, self.stage.ppy),
                "diff": diff_block(daily["excess"], other, self.stage.ppy, self.n_boot,
                                   self.seed)}

    def against_base(self, daily):
        excess = daily["excess"]
        return {"alpha": alpha_block(excess, self.base, self.stage.ppy),
                "mix_gain": mix_block(excess, self.base, self.mix_rule, self.stage.ppy,
                                      self.n_boot, self.seed)}

    def against_sixty_forty(self, daily):
        return {"diff": diff_block(daily["excess"], self.sixty, self.stage.ppy, self.n_boot,
                                   self.seed)}


def strategy_report(ctx: Context, daily: pd.DataFrame, static: str, contributions) -> dict:
    """The full report of a trend book: against its static mix, the base and 60/40."""
    ppy = ctx.stage.ppy
    return {**ctx.sharpe(daily), "vs_static": ctx.against_static(daily, static),
            "vs_base": ctx.against_base(daily), "vs_60_40": ctx.against_sixty_forty(daily),
            **path_block(daily, ppy), **periods_block(daily, ppy),
            "top_names": stats.top_names_share(contributions, TOP_NAMES),
            "min_detectable_sharpe": stats.min_detectable_sharpe(
                daily["excess"], ppy=ppy, n_boot=ctx.n_boot, seed=ctx.seed)}


def benchmark_report(ctx: Context, series: str) -> dict:
    """A book that is a benchmark: level, drawdown, years, contributions."""
    daily, ppy = ctx.stage.daily[series], ctx.stage.ppy
    return {**ctx.sharpe(daily), **path_block(daily, ppy), **periods_block(daily, ppy),
            "top_names": stats.top_names_share(ctx.stage.contributions[series], TOP_NAMES)}


def cell_report(ctx: Context, daily: pd.DataFrame, static: str) -> dict:
    excess = daily["excess"]
    return {**ctx.sharpe(daily), "vs_static": ctx.against_static(daily, static),
            "vs_base": {"alpha": alpha_block(excess, ctx.base, ctx.stage.ppy)},
            "vs_60_40": ctx.against_sixty_forty(daily),
            "turnover": stats.turnover_year(daily, ctx.stage.ppy)["turnover_year"],
            "max_drawdown": stats.drawdown(daily["net"])["depth"]}


def group_reports(ctx: Context) -> dict:
    """Equal-weight averages of the cells that share a value of one parameter."""
    stage, out = ctx.stage, {}
    for name, values in stage.grid.items():
        out[name] = {}
        for value in values:
            cells = [s for s, p in stage.cells.items() if p[name] == value]
            static = stage.static_of[cells[0]] if name == "universe" else "static"
            daily = mean_daily([stage.daily[s] for s in cells])
            out[name][str(value)] = {
                **ctx.sharpe(daily), "n_cells": len(cells), "static": static,
                "vs_static": ctx.against_static(daily, static),
                "max_drawdown": stats.drawdown(daily["net"])["depth"]}
    return out


def registry_trials(candidate: str, cell_sharpes: list[float]) -> dict:
    """The trial counts and Sharpe spreads of the deflated Sharpe, as ``bench.tier`` takes them:
    own = registered development and robustness configurations (at least the grid), spread of the
    cells unless more was tried."""
    n_cells = len(cell_sharpes)
    n_own = max(n_cells, registry.own_trials(candidate) or 0)
    spread = registry.own_trial_sharpes(candidate) if n_own > n_cells else cell_sharpes
    return {"own_n": n_own, "own_sharpes": spread, "programme_n": registry.count_trials(),
            "programme_sharpes": registry.trial_sharpes()}


def dsr_block(excess: pd.Series, candidate: str, cell_sharpes: list[float], ppy: int) -> dict:
    """The deflated Sharpe on the registered trials of the candidate ("own", as the bench takes
    it), on the grid's cells alone ("grid_only") and on all trials of the programme."""
    trials = registry_trials(candidate, cell_sharpes)
    own = stats.dsr(excess, trial_sharpes=trials["own_sharpes"], n_trials=trials["own_n"],
                    ppy=ppy)
    cells = stats.dsr(excess, trial_sharpes=cell_sharpes, n_trials=len(cell_sharpes), ppy=ppy)
    every = stats.dsr(excess, trial_sharpes=trials["programme_sharpes"],
                      n_trials=trials["programme_n"], ppy=ppy)
    return {"own": own, "grid_only": cells, "programme": every}


def analyse(stage: Stage, *, mix_rule: str, classes: Mapping[str, str], n_boot: int, seed: int,
            dsr_candidate: str | None) -> dict:
    """Every number of section 4 for one stage. ``classes``: instrument -> asset class.
    ``dsr_candidate``: the registry id whose trials deflate the Sharpe (development); None leaves
    the deflated Sharpe out."""
    ctx = Context(stage, mix_rule, n_boot, seed)
    daily = stage.daily["average"]
    cells = list(stage.cells)
    cell_sharpes = [annual_sharpe(stage.daily[s]["excess"], stage.ppy) for s in cells]
    out = {
        "stage": stage.name, "ppy": stage.ppy, "base": stage.base_name,
        "first_day": daily.index[0], "last_day": daily.index[-1], "n_days": len(daily),
        "average": strategy_report(ctx, daily, "static", stage.contributions["average"]),
        "static": benchmark_report(ctx, "static"),
        "static_universes": {s.split(":", 1)[1]: benchmark_report(ctx, s)
                             for s in stage.daily if s.startswith("static:")},
        "benchmarks": {s: benchmark_report(ctx, s) for s in ("60_40", "base_tbill")},
        "cells": {s.split(":", 1)[1]: cell_report(ctx, stage.daily[s], stage.static_of[s])
                  for s in cells},
        "long_short": {
            "average": cell_report(ctx, stage.daily["ls_average"], "static"),
            "cells": {s.split(":", 1)[1]: ctx.sharpe(stage.daily[s])
                      for s in stage.daily if s.startswith("ls:")}},
        "groups": group_reports(ctx),
        "n_cells": len(cells), "cells_positive": sum(x > 0 for x in cell_sharpes),
        "plateau_share": validate.plateau_share(cell_sharpes),
        "pbo": ({"pbo": None, "reason": f"fewer than {PBO_CELLS} cells"}
                if len(cells) < PBO_CELLS else
                stats.cscv_pbo(pd.DataFrame({s: stage.daily[s]["excess"] for s in cells}),
                               ppy=stage.ppy)),
    }
    for name in ("average", "static"):
        out[name]["contributions_by_class"] = by_class(stage.contributions[name], classes)
    if dsr_candidate is not None:
        out["dsr"] = dsr_block(daily["excess"], dsr_candidate, cell_sharpes, stage.ppy)
    return json_safe(out)


# ----------------------------------------------------------------------------- falsifiers
def falsifiers(development: dict | None, first_set: dict | None,
               second_set: dict | None) -> dict:
    """The three falsifiers of the pre-registration (C2.6 reads the second one strictly).
    Each summary is :func:`analyse`'s output; a falsifier stays None while one is missing."""

    def static_gain(summary):
        return summary["average"]["vs_static"]["diff"]["diff"]

    def base_gain(summary):
        return summary["average"]["vs_base"]["mix_gain"]["diff"]

    one = two = three = None
    if first_set and second_set:
        mean = (static_gain(first_set) + static_gain(second_set)) / 2
        one = {"falsified": mean <= 0, "mean_difference": mean,
               "differences": [static_gain(first_set), static_gain(second_set)]}
    if development and first_set:
        gains = [base_gain(development), base_gain(first_set)]
        two = {"falsified": not all(g > 0 for g in gains), "mix_gains": gains}
    if development:
        positive = development["cells_positive"]
        three = {"falsified": positive < FALSIFIER_CELLS, "cells_positive": positive}
    return {"1_not_above_static_in_futures": one, "2_no_gain_for_spy_tbill": two,
            "3_fewer_than_9_of_12_positive": three}
