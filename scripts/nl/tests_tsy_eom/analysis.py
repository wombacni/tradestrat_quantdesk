"""Statistics of tsy_eom that the development and the locked run share. All returns are daily
decimals; "excess" is net of the T-bill rate. Nothing here runs a strategy or writes a row."""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import engine, stats

from tests_tsy_eom import rule

N_BOOT = 2000
SEED = 0


def path_summary(daily: pd.DataFrame, ppy: int = 252) -> dict:
    """Numbers of one engine path (one cell or the grid average)."""
    excess, net = daily["excess"], daily["net"]
    boot = stats.bootstrap_sharpe(excess, n_boot=N_BOOT, seed=SEED, ppy=ppy)
    double = stats.bootstrap_sharpe(daily["excess_2x"], n_boot=N_BOOT, seed=SEED, ppy=ppy)
    total = float(np.prod(1.0 + net.to_numpy()))
    return {
        "first": str(daily.index[0].date()), "last": str(daily.index[-1].date()),
        "days": len(daily),
        "sharpe": boot["sharpe"], "lo": boot["lo"], "hi": boot["hi"],
        "p_sharpe_le_zero": boot["p_le_zero"], "block": boot["block"],
        "sharpe_double_cost": double["sharpe"], "lo_double_cost": double["lo"],
        "hi_double_cost": double["hi"],
        "mean_excess_ann": float(excess.mean() * ppy),
        "vol_ann": float(excess.std(ddof=1) * np.sqrt(ppy)),
        "mean_t": stats.mean_t(excess, ppy=ppy),
        "cagr_net": total ** (ppy / len(daily)) - 1.0, "total_net": total - 1.0,
        "max_drawdown": stats.drawdown(net, ppy), "max_drawdown_excess": stats.drawdown(excess),
        "mean_exposure": float(daily["exposure"].mean()),
        "share_days_in_market": float((daily["exposure"] > 0).mean()),
        "turnover_year": float(daily["turnover"].mean() * ppy),
        "cost_year": float(daily["cost"].mean() * ppy),
    }


def month_windows(excess: pd.Series, days: pd.DatetimeIndex, k_max: int) -> pd.Series:
    """Month labels on the union of the windows (tau-k_max .. tau, the buy day included) of the
    months whose window lies wholly in the days of ``excess``."""
    labels = rule.window_labels(days, k_max, excess.index[0], excess.index[-1])
    return labels.reindex(excess.index)


def window_stats(excess: pd.Series, days: pd.DatetimeIndex, k_max: int) -> dict:
    """One bet a month: compounded excess return over the union of the windows of every month."""
    return stats.window_table(excess, month_windows(excess, days, k_max))


def window_frame(excess: pd.DataFrame, days: pd.DatetimeIndex, k_max: int) -> pd.DataFrame:
    """Month x column: the compounded excess return of each column over the month's union window."""
    labels = month_windows(excess.iloc[:, 0], days, k_max)
    out = np.expm1(np.log1p(excess).groupby(labels).sum())
    out.index.name = "month"
    return out


def etf_window_test(prices: pd.DataFrame, first: pd.Timestamp, last: pd.Timestamp,
                    ks: list[int]) -> dict:
    """Per ETF, mean daily total return on the days of the window (tau-k+1 .. tau) against the
    other sessions of ``first`` .. ``last``, with the Newey-West t of the difference per k. The
    falsifier number is the average over k of the window mean against that of the others."""
    returns = prices.pct_change(fill_method=None)
    out = {}
    for etf in prices.columns:
        per_k = {}
        for k in ks:
            inside = rule.window_days(prices.index, k).loc[first:last]
            x = returns[etf].loc[first:last]
            per_k[str(k)] = stats.window_against_rest(x, inside)
        mean_in = float(np.mean([r["mean_inside"] for r in per_k.values()]))
        mean_out = float(np.mean([r["mean_outside"] for r in per_k.values()]))
        out[etf] = {
            "per_k": per_k, "mean_inside_avg_k": mean_in, "mean_outside_avg_k": mean_out,
            "difference_avg_k": mean_in - mean_out, "falsified": bool(not mean_in > mean_out),
        }
    return out


def alpha_against(excess: pd.Series, benchmark_excess: pd.Series, name: str) -> dict:
    """Newey-West alpha and beta of the path against one benchmark, both in excess of T-bills."""
    out = stats.newey_west_alpha(excess, benchmark_excess.rename(name))
    out["correlation"] = float(np.corrcoef(excess, benchmark_excess)[0, 1])
    return out


def mix_gain(rule_name: str, base: pd.Series, cand: pd.Series) -> dict:
    """Sharpe of the inverse-volatility mix of ``base`` and ``cand`` minus Sharpe of ``base``,
    paired bootstrap, from the first day the mix weights come from the rule (as bench.tier)."""
    mixed = stats.mix_with_base(base, cand, rule=rule_name)
    start = mixed["n_warmup"]
    gain = stats.bootstrap_sharpe_diff(mixed["mix"].iloc[start:], base.iloc[start:], seed=SEED,
                                       n_boot=N_BOOT)
    return {"sharpe_base": gain["sharpe_b"], "sharpe_mix": gain["sharpe_a"],
            "gain": gain["diff"], "lo": gain["lo"], "hi": gain["hi"],
            "days": int(len(base) - start), "days_warmup": int(start),
            "mean_share_of_candidate": float(mixed["weights"]["cand"].iloc[start:].mean()),
            "correlation": float(np.corrcoef(base, cand)[0, 1])}


def at_ief_bps(grid: engine.GridResult, bps: float, base_bps: float) -> pd.Series:
    """Daily net of the grid average with IEF trading at ``bps`` a side instead of ``base_bps``
    (same trades, via ``Result.at_cost``; the TLT cells are unchanged)."""
    paths = [result.at_cost(bps / base_bps if cell["etf"] == "IEF" else 1.0)
             for cell, result in zip(grid.cells, grid.results, strict=True)]
    return pd.concat(paths, axis=1).mean(axis=1).rename("net")


def monthly_table(daily: pd.DataFrame) -> pd.DataFrame:
    """Month x net and excess (compounded), equity index of net (start 100) and its drawdown."""
    month = daily.index.to_period("M")
    out = pd.DataFrame({name: np.expm1(np.log1p(daily[name]).groupby(month).sum())
                        for name in ("net", "excess", "net_2x")})
    wealth = 100.0 * (1.0 + out["net"]).cumprod()
    out["equity"] = wealth
    out["drawdown"] = wealth / np.maximum(wealth.cummax(), 100.0) - 1.0
    out.index = out.index.astype(str)
    out.index.name = "month"
    return out
