"""Statistics of protocol section 4 on paths the engine produced. No new returns are made here.

Every input is a daily frame with the engine's columns; ``excess`` is net of costs minus the T-bill
return of the day. Benchmarks are total-return levels taken from the panel, so the guard has
already cut them.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from bench import registry, stats, validate

from quantdesk.validation import annual_sharpe

from . import rule, windows

N_BOOT = 2000


def flat(x: pd.Series) -> bool:
    return bool(np.ptp(x.to_numpy()) == 0)


def sharpe_stats(excess: pd.Series) -> dict:
    """Sharpe of excess returns with the 95% stationary block bootstrap interval."""
    if flat(excess):
        return {"sharpe": math.nan, "reason": "the path is flat"}
    out = stats.bootstrap_sharpe(excess, n_boot=N_BOOT, seed=0)
    return {k: out[k] for k in ("sharpe", "lo", "hi", "se", "p_le_zero", "block", "n_obs",
                                "n_boot", "seed")}


def path_summary(daily: pd.DataFrame, labels: pd.Series) -> dict:
    """One path: Sharpe with interval, also at double cost, drawdown, the Januaries."""
    excess, excess_2x = daily["excess"], daily["excess_2x"]
    return {
        "sharpe": sharpe_stats(excess),
        "sharpe_2x": annual_sharpe(excess_2x, 252),
        "mean_excess_ann": float(excess.mean() * 252),
        "vol_ann": float(excess.std(ddof=1) * math.sqrt(252)),
        "total_excess": float(np.prod(1.0 + excess.to_numpy()) - 1.0),
        "total_net": float(np.prod(1.0 + daily["net"].to_numpy()) - 1.0),
        "drawdown_net": stats.drawdown(daily["net"]),
        "drawdown_excess": stats.drawdown(excess),
        "mean_turnover_year": float(daily["turnover"].mean() * 252),
        "cost_total": float(daily["cost"].sum()),
        "borrow_total": float(daily["borrow"].sum()),
        "financing_total": float(daily["financing"].sum()),
        "january": windows.january_stats(excess, labels),
        "january_2x": windows.january_stats(excess_2x, labels),
    }


def all_paths(paths: dict[str, pd.DataFrame], skip: tuple = ()) -> tuple[dict, pd.Series]:
    """(summary of every path, window labels of the days). The Januaries in ``skip`` (years) are
    absent from the January statistics (clarification C9)."""
    labels = windows.january_labels(paths["grid_average"].index)
    labels = labels[~labels.isin([str(y) for y in skip])]
    return {name: path_summary(daily, labels) for name, daily in paths.items()}, labels


def january_table(summary: dict) -> pd.DataFrame:
    """Path x January: compounded net excess return (and at double cost)."""
    rows = {}
    for name, s in summary.items():
        rows[name, "base"] = s["january"]["returns"]
        rows[name, "double_cost"] = s["january_2x"]["returns"]
    table = pd.DataFrame(rows).T
    table.index.names = ["path", "cost"]
    return table


def benchmark_excess(level: pd.Series, rf: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    """Excess total return of a benchmark level on ``days``."""
    returns = level.pct_change(fill_method=None) - rf
    out = returns.reindex(days)
    if out.isna().any():
        raise ValueError(f"the benchmark has no return on {out[out.isna()].index[0].date()}")
    return out


def alpha_of(excess: pd.Series, bench_excess: pd.Series) -> dict:
    """Newey-West alpha of the path against one benchmark."""
    fit = stats.newey_west_alpha(excess, bench_excess.rename("benchmark"))
    return {k: fit[k] for k in ("alpha_ann", "t_alpha", "p_alpha", "betas", "t_betas", "r2",
                                "lags", "n_obs")}


def mix_stats(excess: pd.Series, base: pd.Series, weight: float) -> dict:
    """The sleeve at a fixed share of a book whose rest is SPY/T-bill, against SPY/T-bill alone:
    paired block bootstrap of the difference of the Sharpe ratios."""
    mixed = stats.mix_with_base(base, excess, rule="equal", weight=weight)["mix"]
    gain = stats.bootstrap_sharpe_diff(mixed, base, seed=0, n_boot=N_BOOT)
    return {"weight": weight, "sharpe_base": gain["sharpe_b"], "sharpe_mix": gain["sharpe_a"],
            "gain": gain["diff"], "lo": gain["lo"], "hi": gain["hi"], "block": gain["block"],
            "mix_interval": sharpe_stats(mixed)}


def deflated(excess: pd.Series, cell_sharpes: list[float], candidate: str) -> dict:
    """Deflated Sharpe on the grid's cells, on the registry's own rows and on the programme."""
    out = {"grid_cells": stats.dsr(excess, trial_sharpes=cell_sharpes,
                                   n_trials=len(cell_sharpes))}
    own, own_sharpes = registry.own_trials(candidate), registry.own_trial_sharpes(candidate)
    if own and len(own_sharpes) > 1:
        out["own_registry"] = stats.dsr(excess, trial_sharpes=own_sharpes,
                                        n_trials=max(own, len(cell_sharpes)))
    every, count = registry.trial_sharpes(), registry.count_trials()
    if len(every) > 1:
        out["programme"] = stats.dsr(excess, trial_sharpes=every, n_trials=count)
    return out


def power_of(excess: pd.Series, january: dict) -> dict:
    """Smallest effect seen with 80% power: daily Sharpe (bootstrap and Lo), and per January."""
    daily = stats.min_detectable_sharpe(excess, seed=0)
    n, returns = january["n_windows"], list(january["returns"].values())
    out = {"daily": daily}
    if n >= 2:
        factor = daily["factor"]
        sd = float(np.std(returns, ddof=1))
        out["january"] = {"n": n, "sd": sd, "smallest_mean_return": factor * sd / math.sqrt(n),
                          "smallest_yearly_sharpe": factor / math.sqrt(n)}
    return out


def concentration(daily: pd.DataFrame, contributions: pd.Series, january: dict) -> dict:
    """Best 10 days, top 5 names, largest January (criterion 7 judges the window)."""
    return {
        "best_10_days": stats.drop_best_days(daily["excess"], 10),
        "top_5_names": stats.top_names_share(contributions, 5),
        "largest_january": january.get("largest"),
        "largest_january_share": january.get("largest_share"),
        "outside_windows_log": january.get("outside_log"),
    }


def monthly(daily: pd.DataFrame) -> dict:
    """Compounded net and excess return per month, and the month-end equity index and drawdown."""
    month = daily.index.to_period("M")
    out = {c: (1.0 + daily[c]).groupby(month).prod() - 1.0 for c in ("net", "excess")}
    wealth = (1.0 + daily["net"]).cumprod()
    drawdown = wealth / wealth.cummax().clip(lower=1.0) - 1.0
    return {"month": [str(p) for p in out["net"].index],
            "net": out["net"].tolist(), "excess": out["excess"].tolist(),
            "equity_index": wealth.groupby(month).last().tolist(),
            "drawdown": drawdown.groupby(month).last().tolist()}


def selections(panel, grid: dict, start: pd.Timestamp,
               counts: dict | None = None) -> pd.DataFrame:
    """Eligible and chosen funds per January, selection and entry (names, no returns);
    ``evaluated``: the whole window lies inside the reported days. With ``counts``
    (``rule.january_counts``) a January that does not count has no trade."""
    rows = []
    for selection in grid["selection"]:
        for entry in grid["entry"]:
            for p in rule.plan(panel, selection, entry):
                counted = counts is None or counts.get(p.year, {}).get("counts", False)
                rows.append({
                    "selection": selection, "entry": entry, "january": p.year,
                    "data_day": p.data_day.date(), "f_in": p.f_in.date(), "f_out": p.f_out.date(),
                    "evaluated": bool(p.f_in >= start and p.f_out <= panel.prices.index[-1]),
                    "n_eligible": len(p.eligible), "n_without_base": len(p.without_base),
                    "n_selected": len(p.selected), "counted": counted,
                    "no_trade": not (p.selected and counted),
                    "eligible": " ".join(p.eligible), "selected": " ".join(p.selected)})
    return pd.DataFrame(rows)


def full_grid(summary: dict, grid_result) -> pd.DataFrame:
    """One row per cell, all of them."""
    rows = []
    for cell in grid_result.cells:
        s = summary[validate.qv.combo_key(cell)]
        jan = s["january"]
        rows.append({
            **cell, "sharpe": s["sharpe"].get("sharpe"), "lo": s["sharpe"].get("lo"),
            "hi": s["sharpe"].get("hi"), "sharpe_2x": s["sharpe_2x"],
            "mean_excess_ann": s["mean_excess_ann"], "vol_ann": s["vol_ann"],
            "max_drawdown": s["drawdown_net"]["depth"], "january_mean": jan["mean"],
            "january_t": jan["t"], "january_share_positive": jan.get("share_positive"),
            "january_largest_share": jan.get("largest_share"),
            "january_mean_2x": s["january_2x"]["mean"], "january_t_2x": s["january_2x"]["t"]})
    return pd.DataFrame(rows)
