"""The statistics of PROTOCOL.md section 4, one function for every stage: :func:`analyse`.

Sharpe ratios are on excess returns, annualised; intervals are 95% stationary block bootstraps
with 2,000 draws. "stock" is the stock leg (SPY, the French market or the FTSE100 future) bought
and held; alpha and the diversifier mix are measured against it. Nothing is chosen here: every
cell and the grid average are shown.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd
from bench import registry, stats, validate

from quantdesk.validation import annual_sharpe

from .stages import CANDIDATE, EXTRA_NOTE, BookPath, Books

N_BOOT = 2000
SEED = 0
PBO_MIN_CELLS = 8  # protocol section 4
BEST_DAYS = 10
REGIMES = {"1978-81": ("1978-01-01", "1981-12-31"), "1982-2001": ("1982-01-01", "2001-12-31"),
           "2022-23": ("2022-01-01", "2023-12-31")}
DIFFERENCES = ("bench_60_40", "bench_60_bills")


@dataclass(frozen=True)
class Trials:
    """Registered trials, for the deflated Sharpe ratio."""

    own_n: int | None
    own_sharpes: list[float]
    all_sharpes: list[float]
    all_n: int


def registry_trials(candidate: str = CANDIDATE) -> Trials:
    return Trials(registry.own_trials(candidate), registry.own_trial_sharpes(candidate),
                  registry.trial_sharpes(), registry.count_trials())


def interval(x: pd.Series, ppy: int) -> dict:
    boot = stats.bootstrap_sharpe(x, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    return {name: boot[name] for name in ("sharpe", "lo", "hi", "p_le_zero", "block")}


def regime_table(x: pd.Series, rf: pd.Series, ppy: int) -> dict:
    """The pre-registered regimes, as far as the period holds them."""
    out = {}
    for name, (start, end) in REGIMES.items():
        part = x.loc[start:end]
        if len(part) < 2:
            continue
        total = part + rf.loc[part.index]
        out[name] = {
            "first": str(part.index[0].date()), "last": str(part.index[-1].date()),
            "days": len(part), "sharpe": stats.sharpe(part, ppy)["sharpe"],
            "mean_excess_ann": float(part.mean() * ppy),
            "excess_compounded": float(np.prod(1.0 + part) - 1.0),
            "max_drawdown": stats.drawdown(total)["depth"],
        }
    return out


def metrics(path: BookPath, references: Mapping[str, pd.Series], ppy: int) -> dict:
    """One path. ``references``: name to excess returns of the same days, for Newey-West alpha
    (all) and the paired bootstrap difference (the two benchmarks)."""
    daily = path.daily
    x, rf = daily["excess"], daily["rf"]
    out = {
        **interval(x, ppy),
        "double_cost": interval(daily["excess_2x"], ppy),
        "mean_excess_ann": float(x.mean() * ppy),
        "vol_ann": float(x.std(ddof=1) * np.sqrt(ppy)),
        "excess_compounded": float(np.prod(1.0 + x) - 1.0),
        "net_compounded": float(np.prod(1.0 + daily["net"]) - 1.0),
        "turnover_year": stats.turnover_year(daily, ppy)["turnover_year"],
        "max_exposure": float(daily["exposure"].max()),
        "drawdown": stats.drawdown(daily["net"], ppy),
        "best_days": stats.drop_best_days(x, BEST_DAYS),
        "year_share": stats.year_share(x),
        "min_detectable_sharpe": stats.min_detectable_sharpe(x, seed=SEED, ppy=ppy,
                                                             n_boot=N_BOOT),
        "year_table": stats.year_table(x, rf, ppy),
        "subperiods": stats.subperiod_table(x, k=3, ppy=ppy),
        "regimes": regime_table(x, rf, ppy),
        "contributions": {str(k): float(v) for k, v in path.contributions.items()},
        "alpha": {name: stats.newey_west_alpha(x, other.rename(name), ppy=ppy)
                  for name, other in references.items()},
        "difference": {name: stats.bootstrap_sharpe_diff(x, references[name], n_boot=N_BOOT,
                                                         seed=SEED, ppy=ppy)
                       for name in DIFFERENCES if name in references},
    }
    if daily["cost"].sum() > 0:
        out["cost_break_even_multiple"] = stats.cost_break_even(daily, ppy=ppy)["multiple"]
    return out


def mix_gain(base: pd.Series, candidate: pd.Series, rule: str, ppy: int) -> dict:
    """Sharpe of the mix (weights by ``rule``, set monthly with data through the day before)
    minus the base's, paired bootstrap; the same calculation as ``bench.tier``."""
    mixed = stats.mix_with_base(base, candidate, rule=rule)
    start = mixed["n_warmup"]
    gain = stats.bootstrap_sharpe_diff(mixed["mix"].iloc[start:], base.iloc[start:],
                                       n_boot=N_BOOT, seed=SEED, ppy=ppy)
    return {"sharpe_mix": gain["sharpe_a"], "sharpe_base": gain["sharpe_b"], "gain": gain["diff"],
            "lo": gain["lo"], "hi": gain["hi"], "days_of_warmup": start}


def deflated(x: pd.Series, cell_sharpes: list[float], trials: Trials, ppy: int) -> dict:
    """Deflated Sharpe on the candidate's own trials and on all trials of the programme, counted
    as ``bench.tier.from_results`` counts them."""
    n_own = max(len(cell_sharpes), trials.own_n or 0)
    # more was tried than the grid: take the spread of the registered trials
    spread = cell_sharpes if n_own == len(cell_sharpes) else trials.own_sharpes
    own = stats.dsr(x, trial_sharpes=spread, n_trials=n_own, ppy=ppy) \
        if len(spread) > 1 or n_own == 1 else None
    programme = stats.dsr(x, trial_sharpes=trials.all_sharpes, n_trials=trials.all_n, ppy=ppy) \
        if len(trials.all_sharpes) > 1 else None
    return {"own": own, "programme": programme}


def analyse(books: Books, *, trials: Trials, mix_rule: str, ppy: int) -> dict:
    """Every statistic of a stage. ``mix_rule``: the pre-registration's diversifier mix."""
    single = {name: books[name]["single"] for name in (*DIFFERENCES, "stock")}
    references = {name: path.daily["excess"] for name, path in single.items()}
    rule_paths = books["rule"]
    average = rule_paths["average"]
    days = average.daily.index
    cells = [k for k in rule_paths if k != "average"]
    cell_sharpes = [annual_sharpe(rule_paths[k].daily["excess"], ppy) for k in cells]
    out = {
        "period": {"first": str(days[0].date()), "last": str(days[-1].date()), "days": len(days)},
        "rule": {k: metrics(p, references, ppy) for k, p in rule_paths.items()},
        "no_gold": {"label": EXTRA_NOTE,
                    **{k: metrics(p, references, ppy) for k, p in books["no_gold"].items()}},
        "benchmarks": {
            "label": EXTRA_NOTE,
            "bench_60_40": metrics(single["bench_60_40"], {"stock": references["stock"]}, ppy),
            "bench_60_bills": metrics(single["bench_60_bills"], {"stock": references["stock"]},
                                      ppy),
            "stock": metrics(single["stock"], {}, ppy),
        },
        "plateau_share": validate.plateau_share(cell_sharpes),
        "mix_with_stock": mix_gain(references["stock"], average.daily["excess"], mix_rule, ppy),
        "deflated_sharpe": deflated(average.daily["excess"], cell_sharpes, trials, ppy),
        "rule_above_60_40": annual_sharpe(average.daily["excess"], ppy)
        > annual_sharpe(references["bench_60_40"], ppy),
    }
    if len(cells) > 1:
        frame = pd.DataFrame({k: rule_paths[k].daily["excess"] for k in cells})
        out["pbo"] = {**stats.cscv_pbo(frame, ppy=ppy), "applies": len(cells) >= PBO_MIN_CELLS}
    return out


def joined(dev: BookPath, locked: BookPath, ppy: int) -> dict:
    """The falsifier "interval in development plus locked includes zero", and the two Sharpes of
    criterion 5, for one book and cell."""
    if dev.daily.index[-1] >= locked.daily.index[0]:
        raise ValueError("the locked period must start after the development period")
    x = pd.concat([dev.daily["excess"], locked.daily["excess"]])
    out = interval(x, ppy)
    return {**out, "includes_zero": bool(out["lo"] <= 0 <= out["hi"]),
            "sharpe_development": annual_sharpe(dev.daily["excess"], ppy),
            "sharpe_locked": annual_sharpe(locked.daily["excess"], ppy)}
