"""mom_fill: the rankings, the fill prices and the simulator that fills a month-end rebalance at a
price inside the day or at its close. Pure functions of their inputs; no data is loaded here."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from bench import stats

from quantdesk import signals as sg
from quantdesk.strategies import momentum_rotation as MR

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "mom_fill.yaml").read_text())
PARENT = yaml.safe_load((ROOT / "config" / "research" / "momentum_rotation.yaml").read_text())
SIGNAL = PARENT["signals"][CONFIG["signal"]]
TD = 252


# -------------------------------------------------------------------------------- rankings
def schedule(days: pd.DatetimeIndex, first=None, last=None) -> pd.DatetimeIndex:
    """Month-end rebalance days between ``first`` and ``last`` (the last month of the data is
    not complete and is cut off by ``last``)."""
    first = pd.Timestamp(first or CONFIG["first_rebalance"])
    last = pd.Timestamp(last or CONFIG["last_rebalance"])
    reb = MR.rebalance_dates(days, "monthly")
    return reb[(reb >= first) & (reb <= last)]


def schedule_of(days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The rebalance days of a panel: never its last day (form c trades on t+1)."""
    return schedule(days, last=min(pd.Timestamp(CONFIG["last_rebalance"]), days[-2]))


def score_of(close: pd.DataFrame) -> pd.DataFrame:
    return sg.total_return(close, SIGNAL["lookback"], SIGNAL["skip"])


def picks(close: pd.DataFrame, member: pd.DataFrame, reb: pd.DatetimeIndex, shift: int,
          top_n: int | None = None) -> dict[pd.Timestamp, pd.Series]:
    """Target weights on each rebalance day t from score and membership of t - ``shift``
    sessions (``shift`` 0: form b and c; 1: form a)."""
    top_n = top_n or CONFIG["top_n"]
    score = score_of(close)
    cols = list(close.columns)
    cand = pd.Series(True, index=cols)
    params = {"top_n": top_n, "weighting": "equal", "buffer": 1.0}
    out = {}
    for day in reb:
        k = close.index[close.index.get_loc(day) - shift]
        weights, _ = MR.decision_weights(score.loc[k], member.loc[k], cand, [], params, cols)
        out[day] = weights
    return out


def names_of(weights: pd.Series) -> frozenset:
    return frozenset(weights.index[weights > 0])


# ------------------------------------------------------------------------------ fill prices
def ratio_fill(level: pd.DataFrame, raw_close: pd.DataFrame, price: pd.DataFrame,
               limit: float | None = None) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``price`` (as traded, of the same day) on the total-return basis of ``level``:
    level x price / raw close. Where there is none, or it is further than ``limit`` from the raw
    close, the fill is ``level`` (the store's close) and flagged."""
    ratio = (price / raw_close).where(price > 0)
    if limit is not None:
        ratio = ratio.where((ratio - 1.0).abs() <= limit)
    replaced = ratio.isna()
    return level * ratio.fillna(1.0), replaced


def open_fill(level: pd.DataFrame, raw_close: pd.DataFrame, cross: pd.DataFrame,
              first_bar: pd.DataFrame, store_open: pd.DataFrame
              ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Opening cross, else the open of the first regular bar, else the store's open (already on
    the basis of ``level``), else the close. Flagged wherever it is not the cross."""
    fill = level * (cross / raw_close).where(cross > 0)
    replaced = fill.isna()
    fill = fill.fillna(level * (first_bar / raw_close).where(first_bar > 0))
    return fill.fillna(store_open.where(store_open > 0)).fillna(level), replaced


# -------------------------------------------------------------------------------- simulator
def simulate(level: np.ndarray, fill: np.ndarray, targets: dict[int, np.ndarray],
             rf: np.ndarray, bps: float) -> dict:
    """``level``: total-return closes (T x N, forward filled). ``fill``: price of a trade on that
    day on the same basis (used on trade days only). ``targets``: row -> weights traded on that
    row. A trade day has two legs: previous close to fill with the old book (the T-bill on idle
    cash accrues there), then fill to close with the new one. Cost = ``bps`` x sum of |trade|.

    Returns ``net`` (daily), ``turnover``, ``traded`` (row -> bool vector of names traded)."""
    n_days, n = level.shape
    net, turnover = np.zeros(n_days), np.zeros(n_days)
    traded: dict[int, np.ndarray] = {}
    held = np.zeros(n)
    for t in range(n_days):
        before = level[t - 1] if t else level[t]
        cash = 1.0 - held.sum()
        if t not in targets:
            move = np.nan_to_num(level[t] / before - 1.0)
            gross = float(held @ move) + cash * rf[t]
            net[t] = gross
            held = held * (1.0 + move) / (1.0 + gross)
            continue
        first = np.nan_to_num(fill[t] / before - 1.0)
        one = float(held @ first) + cash * rf[t]
        drifted = held * (1.0 + first) / (1.0 + one)
        target = targets[t]
        trade = np.abs(target - drifted)
        turnover[t] = trade.sum()
        traded[t] = trade > 1e-12
        second = np.nan_to_num(level[t] / fill[t] - 1.0)
        two = float(target @ second)
        net[t] = (1.0 + one) * (1.0 - turnover[t] * bps / 1e4) * (1.0 + two) - 1.0
        held = target * (1.0 + second) / (1.0 + two)
    return {"net": net, "turnover": turnover, "traded": traded}


def run_form(level: pd.DataFrame, fill: pd.DataFrame, replaced: pd.DataFrame,
             weights: dict[pd.Timestamp, pd.Series], rf: pd.Series, bps: float,
             delay: int = 0) -> dict:
    """One form from the first rebalance day to the end of ``level``, starting from cash.
    ``delay`` 1: the decision of day t is traded on t+1 (form c)."""
    days = level.index
    cols = level.columns
    start = days.get_loc(min(weights))
    targets = {days.get_loc(d) + delay - start: w.reindex(cols).fillna(0.0).to_numpy()
               for d, w in weights.items()}
    lv = level.iloc[start:].to_numpy(float)
    out = simulate(lv, fill.iloc[start:].to_numpy(float), targets,
                   rf.iloc[start:].to_numpy(float), bps)
    flags = replaced.iloc[start:].to_numpy(bool)
    fills = sum(int(m.sum()) for m in out["traded"].values())
    swapped = sum(int((m & flags[t]).sum()) for t, m in out["traded"].items())
    idx = days[start:]
    return {"net": pd.Series(out["net"], idx), "turnover": pd.Series(out["turnover"], idx),
            "fills": fills, "replaced_fills": swapped,
            "traded": {idx[t]: list(cols[m]) for t, m in out["traded"].items()}}


# -------------------------------------------------------------------------------- readings
def cagr(r: pd.Series) -> float:
    return float(np.exp(np.log1p(r.to_numpy()).mean() * TD) - 1.0)


def cagr_diff(x: pd.Series, y: pd.Series, draws: int | None = None, mean_block: float | None = None,
              seed: int | None = None) -> dict:
    """Compound return a year of x minus that of y with a 95% interval: paired stationary block
    bootstrap (the same blocks of days for both)."""
    boot = CONFIG["bootstrap"]
    draws = draws or boot["draws"]
    n = len(x)
    starts, lengths = stats.draw_blocks(n, draws, mean_block or boot["mean_block"],
                                        np.random.default_rng(boot["seed"] if seed is None
                                                              else seed))
    means = []
    for r in (x, y):
        logs = np.log1p(r.to_numpy())
        total = np.r_[0.0, np.cumsum(np.r_[logs, logs])]
        means.append((total[starts + lengths] - total[starts]).sum(axis=1) / n)
    diff = np.exp(means[0] * TD) - np.exp(means[1] * TD)
    lo, hi = np.percentile(diff, [2.5, 97.5])
    return {"diff": cagr(x) - cagr(y), "lo": float(lo), "hi": float(hi), "n_days": n}


def outcome(d: dict, material: float | None = None) -> str:
    """The pre-registered three outcomes."""
    material = CONFIG["material"] if material is None else material
    if abs(d["diff"]) >= material and (d["lo"] > 0 or d["hi"] < 0):
        return "difference"
    if d["lo"] > -material and d["hi"] < material:
        return "no difference"
    return "not decided"
