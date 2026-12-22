"""The rule of prereg/xs_premia.md with CLARIFICATIONS C7, as pure functions.

Timing. A weights row is dated d = F-1, the session before a fill day F, and uses data through the
close of d; the bench's lag 1 fills it at the close of F. "Close of session F-k" is k-1 sessions
before d. Rows exist on those dates only (the sessions before sessions 1, 6, 11 and 16 of a month).

One bucket on one row date:
  every signal is ranked over the members that have it: q = 2 (rank - 1)/(n - 1) - 1, ties
  averaged, n < 2 = signal missing; ``blend`` ranks three horizons, averages and ranks again;
  z = mean of the member's q (no q: the member is out of the bucket that day);
  fewer than 3 members with a z, or all z equal: no weight;
  u = (z - k)/s with s the sample sd of the last 63 or 252 daily returns and
  k = sum(z/s)/sum(1/s), so that u sums to 0;
  b = u / sqrt(u' C u), C the sample covariance of the members' last 252 daily returns, so every
  bucket has the same expected volatility.
One tranche target: the b of all buckets divided by sum |b|. Book target of a fill day: the mean
of the four latest tranche targets, not rescaled.

The same code runs the ETF form (:func:`signal`) and, with other inputs, the futures replication
(``futures_rule.py``).
"""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata

from tests_xs_premia import sessions

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "xs_premia.yaml").read_text())
RULE = CONFIG["rule"]
MOMENTUM = tuple(RULE["momentum_starts"])
VOLS = tuple(RULE["vol_windows"])
SIGNAL_SETS = ("with_yield", "without_yield")
SIGNAL_NAMES = ("momentum", "value", "yield")


@dataclass(frozen=True)
class Bucket:
    name: str
    signals: tuple[str, ...]
    members: tuple[str, ...]


def buckets_of(table: Mapping) -> tuple[Bucket, ...]:
    out = tuple(Bucket(name, tuple(row["signals"]), tuple(row["members"]))
                for name, row in table.items())
    for bucket in out:
        if not set(bucket.signals) <= set(SIGNAL_NAMES) or "momentum" not in bucket.signals:
            raise ValueError(f"bucket {bucket.name}: signals {bucket.signals}")
    members = names_of(out)
    if len(set(members)) != len(members):
        raise ValueError("an instrument is in two buckets")
    return out


def names_of(buckets) -> list[str]:
    return [m for bucket in buckets for m in bucket.members]


ETF_BUCKETS = buckets_of(CONFIG["etf_buckets"])
FUTURES_BUCKETS = buckets_of(CONFIG["futures"]["buckets"])


# ------------------------------------------------------------------------------- the inputs
def carried(frame: pd.DataFrame) -> np.ndarray:
    """Levels with a day without a price carried from the one before (NaN before the first)."""
    return frame.ffill().to_numpy(dtype=float)


def daily_returns(levels: np.ndarray) -> np.ndarray:
    out = np.full_like(levels, np.nan)
    out[1:] = levels[1:] / levels[:-1] - 1.0
    return out


@dataclass
class Inputs:
    """What one book is built from, on the panel's dates (rows) and instruments (columns).

    ``levels``: total-return levels (momentum, volatility, covariance); ``value``: the price of the
    value signal; ``yields(i)``: the yield of every instrument known at the close of row i.
    ``returns`` and ``count`` (daily returns through each day) follow from ``levels``."""

    index: pd.DatetimeIndex
    names: list[str]
    levels: np.ndarray
    value: np.ndarray
    yields: Callable[[int], np.ndarray]
    returns: np.ndarray = None
    count: np.ndarray = None

    def __post_init__(self):
        self.returns = daily_returns(self.levels)
        self.count = np.isfinite(self.returns).cumsum(axis=0)


def etf_inputs(panel, params: Mapping = RULE) -> Inputs:
    """Total return from the panel's prices; split-adjusted ``close`` and ``dividend`` per share
    (the source's, on the same split basis) from the panel's extras. Yield = dividends with ex-date
    in the last ``yield_window`` sessions over the close."""
    index, names = panel.prices.index, list(panel.prices.columns)
    close = carried(panel.extra["close"].reindex(index=index, columns=names))
    paid = panel.extra["dividend"].reindex(index=index, columns=names).to_numpy(dtype=float)
    window = params["yield_window"]

    def yields(i: int) -> np.ndarray:
        if i + 1 < window:
            return np.full(len(names), np.nan)
        with np.errstate(divide="ignore", invalid="ignore"):
            out = np.nansum(paid[i + 1 - window : i + 1], axis=0) / close[i]
        return np.where(np.isfinite(out), out, np.nan)

    return Inputs(index, names, carried(panel.prices), close, yields)


# ------------------------------------------------------------------------------- the signals
def rank_scores(values: np.ndarray, min_ranked: int = RULE["min_ranked"]) -> np.ndarray:
    """q = 2 (rank - 1)/(n - 1) - 1 over the finite values, ties averaged; all NaN if fewer than
    ``min_ranked`` are finite."""
    out = np.full(len(values), np.nan)
    have = np.isfinite(values)
    n = int(have.sum())
    if n >= min_ranked:
        out[have] = 2.0 * (rankdata(values[have]) - 1.0) / (n - 1) - 1.0
    return out


def momentum_scores(returns: np.ndarray, min_ranked: int = RULE["min_ranked"]) -> np.ndarray:
    """``returns``: horizon x member. One horizon: its rank score. Several: the mean of the
    ascending ranks, ranked again; a member needs all of them."""
    if len(returns) == 1:
        return rank_scores(returns[0], min_ranked)
    have = np.isfinite(returns).all(axis=0)
    mean = np.full(returns.shape[1], np.nan)
    if have.sum() >= min_ranked:
        mean[have] = np.mean([rankdata(row[have]) for row in returns], axis=0)
    return rank_scores(mean, min_ranked)


def raw_signals(inputs: Inputs, i: int, momentum: str, params: Mapping = RULE) -> dict:
    """The unranked signals of every instrument at row i: ``momentum`` (horizon x instrument),
    ``value`` and ``yield``. NaN where an instrument does not have the signal."""
    n = len(inputs.names)
    levels, price = inputs.levels, inputs.value
    end = params["momentum_end"]
    joined = inputs.count[i] >= params["min_returns"]
    gains = []
    for start in params["momentum_starts"][momentum]:
        if i >= start:
            gains.append(np.where(joined, levels[i - end] / levels[i - start] - 1.0, np.nan))
        else:
            gains.append(np.full(n, np.nan))
    start = params["value_start"]
    value = np.full(n, np.nan)
    if i >= start:
        old = inputs.count[i] >= params["min_returns_value"]
        with np.errstate(divide="ignore", invalid="ignore"):
            value = np.where(old, -(price[i - end] / price[i - start] - 1.0), np.nan)
    paid = np.where(joined, inputs.yields(i), np.nan)
    return {"momentum": np.array(gains), "value": value, "yield": paid}


def bucket_weights(scores: np.ndarray, sd: np.ndarray, window: np.ndarray,
                   min_bucket: int = RULE["min_bucket"], tie: float = RULE["tie"]):
    """b of one bucket (unit expected volatility), or None if it gets no weight.

    ``scores``: signal x member rank scores (NaN = missing), ``sd``: s of each member,
    ``window``: days x members, the returns of the covariance."""
    have = np.isfinite(scores)
    count = have.sum(axis=0)
    z = np.where(count > 0, np.where(have, scores, 0.0).sum(axis=0) / np.maximum(count, 1),
                 np.nan)
    use = np.isfinite(z) & np.isfinite(sd) & (np.nan_to_num(sd) > 0)
    if use.sum() < min_bucket or np.ptp(z[use]) <= tie:
        return None
    z, sd = z[use], sd[use]
    k = np.sum(z / sd) / np.sum(1.0 / sd)
    u = (z - k) / sd
    variance = float(u @ np.cov(window[:, use], rowvar=False) @ u)
    if not variance > 0:
        return None
    out = np.zeros(len(use))
    out[use] = u / np.sqrt(variance)
    return out


def tranche_target(inputs: Inputs, i: int, buckets, momentum: str, vol: str, signals: str,
                   params: Mapping = RULE) -> tuple[np.ndarray, list[bool]]:
    """(target weights of one tranche at row i, per bucket whether it has weight)."""
    raw = raw_signals(inputs, i, momentum, params)
    s_days, c_days = params["vol_windows"][vol], params["cov_window"]
    book = np.zeros(len(inputs.names))
    weighted = []
    for bucket in buckets:
        cols = [inputs.names.index(m) for m in bucket.members]
        joined = inputs.count[i][cols] >= params["min_returns"]
        scores = []
        for name in bucket.signals:
            if name == "momentum":
                scores.append(momentum_scores(raw[name][:, cols], params["min_ranked"]))
            elif name == "value" or signals == "with_yield":
                scores.append(rank_scores(raw[name][cols], params["min_ranked"]))
        got = None
        if joined.sum() >= params["min_bucket"]:
            sd = np.full(len(cols), np.nan)
            sd[joined] = inputs.returns[i + 1 - s_days : i + 1][:, np.array(cols)[joined]].std(
                axis=0, ddof=1)
            window = inputs.returns[i + 1 - c_days : i + 1][:, cols]
            got = bucket_weights(np.array(scores), sd, window, params["min_bucket"],
                                 params["tie"])
        weighted.append(got is not None)
        if got is not None:
            book[cols] = got
    total = np.abs(book).sum()
    return (book / total if total > 0 else book), weighted


def tranche_average(targets: np.ndarray, tranches: int) -> np.ndarray:
    """Book target of each fill day: the mean of the latest ``tranches`` tranche targets. The
    first row sets all of them; every later row replaces the oldest."""
    slots = np.repeat(targets[:1], tranches, axis=0)
    out = np.empty_like(targets)
    for k in range(len(targets)):
        if k:
            slots[k % tranches] = targets[k]
        out[k] = slots.mean(axis=0)
    return out


# ------------------------------------------------------------------------------- the book
@dataclass
class Book:
    """``weights``: the order rows (book targets); ``tranches``: the tranche target of each row;
    ``weighted``: per row and bucket, whether the tranche gave the bucket weight."""

    weights: pd.DataFrame
    tranches: pd.DataFrame
    weighted: pd.DataFrame


def build(inputs: Inputs, rows: np.ndarray, buckets, momentum: str, vol: str, signals: str,
          params: Mapping = RULE) -> Book:
    """``rows``: mask of the row dates. Rows start at the first of them on which
    ``min_instruments`` instruments of the buckets have joined."""
    if momentum not in params["momentum_starts"] or vol not in params["vol_windows"] \
            or signals not in SIGNAL_SETS:
        raise ValueError(f"unknown cell: momentum={momentum!r} vol={vol!r} signals={signals!r}")
    absent = [m for m in names_of(buckets) if m not in inputs.names]
    if absent:
        raise ValueError(f"bucket members without prices: {absent}")
    cols = [inputs.names.index(m) for m in names_of(buckets)]
    dates, targets, flags = [], [], []
    for i in np.flatnonzero(rows):
        joined = int((inputs.count[i][cols] >= params["min_returns"]).sum())
        if not dates and joined < params["min_instruments"]:
            continue
        target, weighted = tranche_target(inputs, i, buckets, momentum, vol, signals, params)
        dates.append(inputs.index[i])
        targets.append(target)
        flags.append(weighted)
    index = pd.DatetimeIndex(dates, name=inputs.index.name)
    table = np.array(targets).reshape(len(dates), len(inputs.names))
    book = tranche_average(table, params["tranches"]) if dates else table
    return Book(
        weights=pd.DataFrame(book, index=index, columns=inputs.names),
        tranches=pd.DataFrame(table, index=index, columns=inputs.names),
        weighted=pd.DataFrame(np.array(flags, dtype=bool).reshape(len(dates), len(buckets)),
                              index=index, columns=[b.name for b in buckets]))


def etf_book(panel, momentum: str, vol: str, signals: str, buckets=ETF_BUCKETS,
             params: Mapping = RULE) -> Book:
    inputs = etf_inputs(panel, params)
    calendar = sessions.etf_calendar(inputs.index)
    rows = sessions.fill_rows(inputs.index, calendar, params["fill_sessions"])
    return build(inputs, rows, buckets, momentum, vol, signals, params)


def signal(panel, momentum: str, vol: str, signals: str, buckets=ETF_BUCKETS,
           params: Mapping = RULE) -> pd.DataFrame:
    """The order rows of one cell of the ETF form (what the bench engine and probe call)."""
    return etf_book(panel, momentum, vol, signals, buckets, params).weights
