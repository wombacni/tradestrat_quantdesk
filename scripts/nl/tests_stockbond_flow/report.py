"""Statistics of PROTOCOL section 4 for a daily path, used by run_dev and run_locked.

Everything here is computed on a frame with the bench's columns (net, net_2x, excess, excess_2x,
rf, cost, turnover, ...). Ratios are on returns in excess of the T-bill rate.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import registry, stats

from . import rule

SPECS = {"SPY": ["SPY"], "SPY_IEF": ["SPY", "IEF"], "SPY_IEF_rev5": ["SPY", "IEF", "rev5"]}
CRISIS = (("2008-09-01", "2009-03-31"), ("2020-03-01", "2020-03-31"))


def factor_frame(panel) -> pd.DataFrame:
    """SPY and IEF excess returns over the T-bill, and
    rev5(t) = -sign(sum over t-6 .. t-2 of R_SPY - R_IEF) x (R_SPY - R_IEF)(t), gross, 0 while the
    five days are not all there."""
    px = panel.prices[[rule.column(panel, "SPY"), rule.column(panel, "IEF")]]
    px = px.loc[px.notna().all(axis=1).idxmax():]
    r = pd.DataFrame(rule.returns_of(px), index=px.index, columns=["SPY", "IEF"]).iloc[1:]
    spread = r["SPY"] - r["IEF"]
    past = spread.shift(2).rolling(5, min_periods=5).sum()
    out = r.sub(panel.rf.reindex(r.index), axis=0)
    out["rev5"] = -np.sign(past).fillna(0.0) * spread + 0.0
    out.attrs["rev5_incomplete"] = [str(d.date()) for d in past.index[past.isna()]]
    return out


def alphas(excess: pd.Series, factors: pd.DataFrame) -> dict:
    """Newey-West alpha against SPY; SPY and IEF; SPY, IEF and rev5."""
    x = factors.reindex(excess.index)
    if x.isna().to_numpy().any():
        raise ValueError("a factor is missing on a day of the path")
    return {name: stats.newey_west_alpha(excess, x[cols]) for name, cols in SPECS.items()}


def return_split(daily: pd.DataFrame) -> dict:
    """excess = price profit - T-bill on the net long exposure - T-bill not received on the short
    proceeds - financing spread above 1x long - borrow - trading cost. Mean a day x 252."""
    rf = daily["rf"]
    parts = {
        "price_profit": daily["gross"] - daily["cash_income"],
        "tbill_on_net_exposure": -(daily["long"] - daily["short"]) * rf,
        "tbill_not_received_on_short_proceeds": -daily["short"] * rf,
        "financing_spread": daily["cash_income"] - rf - daily["financing"] + daily["long"] * rf,
        "borrow": -daily["borrow"],
        "trading_cost": daily["net"] - daily["pre"],
    }
    total = sum(parts.values())
    if not np.allclose(total.to_numpy(), daily["excess"].to_numpy(), atol=1e-10):
        raise AssertionError("the split does not add up to the excess return")
    return {**{k: float(v.mean() * 252) for k, v in parts.items()},
            "excess": float(total.mean() * 252), "unit": "mean a day x 252",
            "mean_long": float(daily["long"].mean()), "mean_short": float(daily["short"].mean()),
            "mean_rf_annualised": float(rf.mean() * 252)}


def sharpe_block(daily: pd.DataFrame, seed: int = 0) -> dict:
    """Sharpe with its stationary bootstrap interval (2,000 draws), at base and double cost."""
    x = daily["excess"]
    if np.ptp(x.to_numpy()) == 0:
        return {"sharpe": None, "reason": "no return"}
    boot = stats.bootstrap_sharpe(x, seed=seed)
    return {"sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"], "block": boot["block"],
            "n_boot": boot["n_boot"], "sharpe_2x": stats.sharpe(daily["excess_2x"])["sharpe"],
            "mean_ann": float(x.mean() * 252), "vol_ann": float(x.std(ddof=1) * np.sqrt(252))}


def crisis_mask(index: pd.DatetimeIndex) -> np.ndarray:
    keep = np.ones(len(index), dtype=bool)
    for first, last in CRISIS:
        keep &= ~((index >= first) & (index <= last))
    return keep


def path_stats(daily: pd.DataFrame, factors: pd.DataFrame | None = None, seed: int = 0) -> dict:
    """All section 4 statistics of one path (deflated Sharpe apart, see :func:`dsr_block`)."""
    x, keep = daily["excess"], crisis_mask(daily.index)
    out = {
        "period": [str(daily.index[0].date()), str(daily.index[-1].date())], "n_days": len(daily),
        "sharpe": sharpe_block(daily, seed),
        "newey_west_mean": stats.mean_t(x),
        "drawdown_excess": stats.drawdown(x), "drawdown_total": stats.drawdown(daily["net"]),
        "best_10_days": stats.drop_best_days(x, 10),
        "year_table": stats.year_table(x, daily["rf"]),
        "year_share": stats.year_share(x),
        "sub_periods": stats.subperiod_table(x, k=3),
        "min_detectable_sharpe": stats.min_detectable_sharpe(x, seed=seed),
        "turnover_year": stats.turnover_year(daily),
        "cost_break_even": stats.cost_break_even(daily),
        "without_2008-09_to_2009-03_and_2020-03": {
            "n_days_dropped": int((~keep).sum()), "sharpe": sharpe_block(daily[keep], seed),
            "newey_west_mean": stats.mean_t(x[keep])},
    }
    if "cash_income" in daily:
        out["return_split"] = return_split(daily)
    if factors is not None:
        out["alpha"] = alphas(x, factors)
        out["without_2008-09_to_2009-03_and_2020-03"]["alpha"] = alphas(x[keep], factors)
        f = factors.reindex(x.index)
        out["correlation"] = {c: float(np.corrcoef(x, f[c])[0, 1]) for c in f.columns}
    return out


def dsr_block(excess: pd.Series, cell_sharpes: list[float], candidate: str) -> dict:
    """Deflated Sharpe (a) on the candidate's own registered trials, counted as the bench's tier
    check counts them, (a') on the grid cells only, (b) on all trials of the programme."""
    n_cells = len(cell_sharpes)
    own = registry.own_trials(candidate) or 0
    n_all = max(n_cells, own)
    spread = registry.own_trial_sharpes(candidate) if n_all > n_cells else cell_sharpes
    every, n_every = registry.trial_sharpes(), registry.count_trials()
    return {
        "own_trials": stats.dsr(excess, trial_sharpes=spread, n_trials=n_all),
        "grid_cells_only": stats.dsr(excess, trial_sharpes=cell_sharpes, n_trials=n_cells),
        "programme": stats.dsr(excess, trial_sharpes=every, n_trials=n_every)
        if len(every) > 1 else None,
        "pbo": f"not applicable: {n_cells} cells, below 8 (and not a gate for a grid average, A4)",
    }
