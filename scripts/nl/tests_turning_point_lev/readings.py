"""The registered readings of turning_point_lev as pure functions on daily return paths: losses
against a comparison row, the compound growth difference and its two parts, index returns by
state, drawdown episodes of the 1-times path, their clusters and the sign test.

Sign convention of every difference: the rule minus the comparison. Losses are negative numbers,
so a positive difference means that the rule lost less.
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd
from bench import stats
from scipy.stats import binom

from . import rule

WORST_SHARE = float(rule.CONFIG["worst_share"])
EPISODE_LOSS = float(rule.CONFIG["episode_loss"])
SIGN_TEST_P = float(rule.CONFIG["sign_test_p"])


# ---------------------------------------------------------------------------------- losses
def months(net: pd.Series) -> pd.Series:
    """Compounded return of each calendar month (the first and the last may be partial)."""
    return (1.0 + net).groupby(net.index.to_period("M")).prod() - 1.0


def worst_months_mean(monthly: pd.Series, share: float = WORST_SHARE) -> tuple[float, int]:
    """Mean of the worst ``share`` of the months (rounded up, at least one), and how many."""
    n = max(1, math.ceil(share * len(monthly)))
    return float(np.sort(monthly.to_numpy())[:n].mean()), n


def losses(net: pd.Series) -> dict:
    """Worst day, worst calendar month, mean of the worst 5% of months, largest drawdown."""
    monthly = months(net)
    tail, n = worst_months_mean(monthly)
    fall = stats.drawdown(net)
    return {"worst_day": float(net.min()), "worst_day_date": net.idxmin(),
            "worst_month": float(monthly.min()), "worst_month_date": str(monthly.idxmin()),
            "mean_worst_months": tail, "months": len(monthly), "worst_months_counted": n,
            "largest_drawdown": fall["depth"], "drawdown_peak": fall["peak"],
            "drawdown_trough": fall["trough"]}


LOSS_KEYS = ("worst_day", "worst_month", "mean_worst_months", "largest_drawdown")


def paired_losses(rule_net: pd.Series, other_net: pd.Series) -> dict:
    """The four loss readings of both paths on the same days, and rule minus comparison."""
    if not rule_net.index.equals(other_net.index):
        raise ValueError("the two paths cover different days")
    a, b = losses(rule_net), losses(other_net)
    out = {key: {"rule": a[key], "comparison": b[key], "difference": a[key] - b[key],
                 "rule_lost_less": bool(a[key] > b[key])} for key in LOSS_KEYS}
    out["months"], out["worst_months_counted"] = a["months"], a["worst_months_counted"]
    out["rule_dates"] = {k: a[k] for k in ("worst_day_date", "worst_month_date",
                                           "drawdown_peak", "drawdown_trough")}
    return out


# ---------------------------------------------------------------------------------- growth
def growth(net: pd.Series, ppy: int) -> dict:
    """Compound growth a year (log), its arithmetic mean and the variance drag between them."""
    v = net.to_numpy(dtype=float)
    log_growth = float(np.log1p(v).mean() * ppy)
    mean = float(v.mean() * ppy)
    return {"log_growth": log_growth, "mean": mean, "variance_drag": mean - log_growth,
            "cagr": math.expm1(log_growth)}


def _resample(n: int, draws: int, block: float, rng: np.random.Generator) -> np.ndarray:
    """(draws, n) indices of the stationary bootstrap (blocks of ``bench.stats.draw_blocks``)."""
    starts, lengths = stats.draw_blocks(n, draws, block, rng)
    out = np.empty((draws, n), dtype=np.int64)
    for i in range(draws):
        used = lengths[i] > 0
        ln = lengths[i][used]
        first = np.cumsum(ln) - ln
        out[i] = (np.repeat(starts[i][used] - first, ln) + np.arange(n)) % n
    return out


def paired_growth(rule_net: pd.Series, other_net: pd.Series, ppy: int, *, n_boot: int = 5000,
                  seed: int = 0, chunk: int = 250) -> dict:
    """Compound growth of the rule minus the comparison, split so that

        growth_difference = mean_part + variance_drag_part

    ``mean_part``: difference of the arithmetic means (the timing claim); ``variance_drag_part``:
    the comparison's variance drag minus the rule's. Each with a 95% interval from a paired
    stationary block bootstrap (the same blocks for both paths; block: the larger of the two
    paths' ``bench.stats.block_length``)."""
    if not rule_net.index.equals(other_net.index):
        raise ValueError("the two paths cover different days")
    a, b = rule_net.to_numpy(dtype=float), other_net.to_numpy(dtype=float)
    d_log, d_mean = np.log1p(a) - np.log1p(b), a - b
    block = max(stats.block_length(a)["block"], stats.block_length(b)["block"])
    rng = np.random.default_rng(seed)
    g_draws, m_draws = [], []
    for start in range(0, n_boot, chunk):
        idx = _resample(len(a), min(chunk, n_boot - start), block, rng)
        g_draws.append(d_log[idx].mean(axis=1) * ppy)
        m_draws.append(d_mean[idx].mean(axis=1) * ppy)
    g, m = np.concatenate(g_draws), np.concatenate(m_draws)

    def part(point: float, draws: np.ndarray) -> dict:
        lo, hi = np.quantile(draws, [0.025, 0.975])
        return {"difference": float(point), "lo": float(lo), "hi": float(hi),
                "share_of_draws_not_above_zero": float((draws <= 0).mean())}

    ga, gb = growth(rule_net, ppy), growth(other_net, ppy)
    return {
        "growth_difference": part(d_log.mean() * ppy, g),
        "mean_part": part(d_mean.mean() * ppy, m),
        "variance_drag_part": part((d_log.mean() - d_mean.mean()) * ppy, g - m),
        "cagr_difference": ga["cagr"] - gb["cagr"],
        "rule": ga, "comparison": gb, "block": float(block), "n_boot": n_boot, "seed": seed,
        "label": "the mean part is a timing claim; the sample may not decide it",
    }


# ---------------------------------------------------------------------------------- states
def state_in_force(decided: pd.DataFrame, sessions: pd.DatetimeIndex) -> pd.Series:
    """The state whose exposure is held during each session: decided at t, filled at the close
    of the next session, so in force from the session after that."""
    return decided["state"].reindex(sessions).ffill().shift(2)


def by_state_daily(index_excess: pd.Series, in_force: pd.Series, ppy: int) -> dict:
    """Mean and volatility a year of the index's daily excess return by the state in force."""
    held = in_force.reindex(index_excess.index)
    total = int(held.notna().sum())
    out = {}
    for state in rule.STATES:
        x = index_excess[(held == state).to_numpy()]
        out[state] = {"days": len(x), "share": len(x) / total if total else None,
                      "mean_excess_a_year": float(x.mean() * ppy) if len(x) else None,
                      "volatility": float(x.std(ddof=1) * math.sqrt(ppy)) if len(x) > 1
                      else None}
    return out


def by_state_monthly(levels: pd.Series, rf: pd.Series, decided: pd.DataFrame, first,
                     last) -> dict:
    """The published table's form: the index's excess return of the month after each decision
    (month-end close to month-end close, T-bill compounded), by the state of that month end.
    Months whose end lies in ``first``..``last``."""
    ends = decided.index
    level = levels.reindex(ends)
    cash = (1.0 + rf).cumprod().reindex(ends)
    excess = (level / level.shift(1) - cash / cash.shift(1)).iloc[1:]
    state = decided["state"].shift(1).iloc[1:]
    keep = (excess.index >= pd.Timestamp(first)) & (excess.index <= pd.Timestamp(last))
    excess, state = excess[keep], state[keep]
    out = {}
    for name in rule.STATES:
        x = excess[(state == name).to_numpy()]
        out[name] = {"months": len(x), "share": len(x) / len(excess) if len(excess) else None,
                     "mean_excess_a_year": float(x.mean() * 12) if len(x) else None,
                     "volatility": float(x.std(ddof=1) * math.sqrt(12)) if len(x) > 1 else None}
    return out


def state_changes_a_year(targets: pd.Series, first, last) -> float:
    """Month ends in ``first``..``last`` whose target exposure differs from the month before,
    per year."""
    changed = targets.ne(targets.shift(1)) & targets.shift(1).notna()
    inside = changed[(changed.index >= pd.Timestamp(first)) & (changed.index <= pd.Timestamp(last))]
    return float(inside.sum() / (len(inside) / 12.0)) if len(inside) else float("nan")


# -------------------------------------------------------------------------------- episodes
def episodes(index_net: pd.Series, loss: float = EPISODE_LOSS) -> list[dict]:
    """Drawdown episodes of the 1-times path: from a running high (the start of the window is
    the first) to the lowest close before that high is regained, or before the path ends; kept
    at a loss of ``loss`` or more. ``first``..``trough`` are the days whose returns make the
    fall; ``peak`` is the day of the high (None: the start of the window)."""
    days = index_net.index
    wealth = np.concatenate([[1.0], np.cumprod(1.0 + index_net.to_numpy(dtype=float))])
    out: list[dict] = []
    peak, low = 0, None

    def close(recovery: int | None) -> None:
        fall = wealth[low] / wealth[peak] - 1.0
        if fall <= -loss:
            out.append({"peak": days[peak - 1] if peak else None, "first": days[peak],
                        "trough": days[low - 1], "index_loss": float(fall),
                        "recovered": None if recovery is None else days[recovery - 1]})

    for j in range(1, len(wealth)):
        if wealth[j] >= wealth[peak]:
            if low is not None:
                close(j)
            peak, low = j, None
        elif low is None or wealth[j] < wealth[low]:
            low = j
    if low is not None:
        close(None)
    return out


def window_return(net: pd.Series, first, trough) -> float:
    """Compounded return over the days ``first``..``trough`` (both included)."""
    return float(np.prod(1.0 + net.loc[first:trough].to_numpy(dtype=float)) - 1.0)


def vote(found: list[dict], rule_net: pd.Series, other_net: pd.Series, series: str) -> list[dict]:
    """Each episode with the rule's and the comparison's return from the high to the low; the
    rule wins when it lost less."""
    out = []
    for one in found:
        a = window_return(rule_net, one["first"], one["trough"])
        b = window_return(other_net, one["first"], one["trough"])
        out.append({"series": series, **one, "rule_return": a, "comparison_return": b,
                    "rule_wins": bool(a > b)})
    return out


def clusters(voted: list[dict]) -> list[dict]:
    """Episodes that overlap in time (``first``..``trough``, ends included) form one cluster;
    a cluster votes by the majority of its episodes, a tie counts against the rule."""
    out: list[dict] = []
    for one in sorted(voted, key=lambda e: (pd.Timestamp(e["first"]), pd.Timestamp(e["trough"]))):
        first, trough = pd.Timestamp(one["first"]), pd.Timestamp(one["trough"])
        if out and first <= out[-1]["last"]:
            out[-1]["episodes"].append(one)
            out[-1]["last"] = max(out[-1]["last"], trough)
        else:
            out.append({"first": first, "last": trough, "episodes": [one]})
    for c in out:
        wins = sum(bool(e["rule_wins"]) for e in c["episodes"])
        c["wins"], c["losses"] = wins, len(c["episodes"]) - wins
        c["rule_wins"] = wins > c["losses"]
        c["series"] = sorted({e["series"] for e in c["episodes"]})
    return out


def sign_test(grouped: list[dict], level: float = SIGN_TEST_P) -> dict:
    """One-sided binomial test of the clusters' votes against one half."""
    n = len(grouped)
    wins = sum(bool(c["rule_wins"]) for c in grouped)
    p = float(binom.sf(wins - 1, n, 0.5)) if n else 1.0
    return {"clusters": n, "wins": wins, "p_one_sided": p, "level": level,
            "holds": bool(n > 0 and p <= level)}
