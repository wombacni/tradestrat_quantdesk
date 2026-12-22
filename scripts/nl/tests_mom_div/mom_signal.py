"""``mom_div``: the frozen rule (prereg/mom_div.md with clarifications C5). No tuning.

Timing: a weights row is dated F-1 (the session before the fill day F) and uses nothing after
F-1; the engine fills it at the close of F (``lag=1``). Fill days are sessions 1, 6, 11 and 16
of each month from January 2004. F-1 of session 1 is the last session of the month before: that
it is the last one comes from the planned exchange calendar (``nyse_calendar``), never from the
rows that follow; F-1 of sessions 6, 11, 16 are the 5th, 10th and 15th price row of the month.

On each fill day one of four name lists is renewed (session 1: the first list, ... 16: the
fourth), independently of the other three. The target is the sum of the lists at 1/(4n) a name;
every row carries the whole book. The module is named ``mom_signal`` because ``signal`` would
shadow the standard library.

The panel needs ``prices`` and ``extra`` of ``stockpanel.fetch``. Nothing is loaded from disk
except the constants of ``config/research/mom_div.yaml``.
"""

from __future__ import annotations

import sys
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if __package__:   # imported as tests_mom_div.mom_signal (held.py): no generic name on the path
    from . import nyse_calendar
else:
    if str(HERE) not in sys.path:
        sys.path.insert(0, str(HERE))
    import nyse_calendar

RULE = yaml.safe_load((ROOT / "config" / "research" / "mom_div.yaml").read_text())
FACTOR_ETFS = ("SPY", "IWM", "IWD", "IWF")
SIGNALS = ("raw", "raw_plus_residual")
DECIDING = "traded"    # the dollar volume of the filter that decides (clarification C11)
RESIDUAL_RANKS = ("all_eligible", "valid_only")   # how a missing residual is ranked (yaml)


@dataclass
class Market:
    """The panel as arrays (day x stock)."""

    days: pd.DatetimeIndex
    names: np.ndarray      # store tickers
    close: np.ndarray      # adjusted
    raw: np.ndarray        # as traded
    dollar: dict           # series name -> dollar volume of the day
    member: np.ndarray     # bool
    count: np.ndarray      # closes up to and including the day
    factors: np.ndarray    # day x FACTOR_ETFS, adjusted closes
    bills: np.ndarray      # cumulative T-bill growth


def market_of(panel) -> Market:
    days = panel.prices.index
    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c in member.columns]

    def table(name: str) -> np.ndarray:
        return panel.extra[name].reindex(index=days, columns=names).to_numpy(dtype=float)

    close = panel.prices[names].to_numpy(dtype=float)
    factors = panel.extra["factors"].reindex(days)[list(FACTOR_ETFS)].to_numpy(dtype=float)
    tbill = panel.extra["tbill"].reindex(days).to_numpy(dtype=float)
    return Market(
        days=days, names=np.array(names, dtype=str), close=close, raw=table("close_raw"),
        dollar={name: table(extra) for name, extra in RULE["dollar_volume_series"].items()},
        member=table("member") > 0.5,  # NaN (no row) is not a member
        count=np.cumsum(np.isfinite(close), axis=0), factors=factors,
        bills=np.cumprod(1.0 + tbill))


# ------------------------------------------------------------------------- fill days
def fill_schedule(days: pd.DatetimeIndex, first_fill=None) -> list[tuple[int, int]]:
    """``(row of F-1, list 0..3)`` for every fill day F from ``first_fill`` on.

    The session number of F is the number of rows of its month up to F-1, plus one; if the next
    planned session lies in another month, F is session 1 of that month.
    """
    first = pd.Timestamp(first_fill or RULE["first_fill"])
    sessions = RULE["fill_sessions"]
    out, month, number = [], None, 0
    for i, day in enumerate(days):
        this = (day.year, day.month)
        number = number + 1 if this == month else 1
        month = this
        following = nyse_calendar.next_session(day)
        fill_number = number + 1 if (following.year, following.month) == this else 1
        if fill_number in sessions and following >= first:
            out.append((i, sessions.index(fill_number)))
    return out


# ------------------------------------------------------------------------- the universe
def eligible(m: Market, i: int, volume: str = DECIDING) -> np.ndarray:
    """Columns of the stocks eligible with data through row ``i`` (= F-1). ``volume``: the dollar
    volume of the filter, a key of ``dollar_volume_series``."""
    longest = max(RULE["lookbacks"])
    if i < longest:
        return np.zeros(0, dtype=int)
    ok = m.member[i] & (m.count[i] >= RULE["min_closes"])
    for back in (0, RULE["skip"], *RULE["lookbacks"]):
        ok &= np.isfinite(m.close[i - back])
    with np.errstate(invalid="ignore"):
        ok &= m.raw[i] > RULE["min_close_raw"]
    cand = np.flatnonzero(ok)
    window = m.dollar[volume][i - RULE["dollar_volume_days"] + 1 : i + 1][:, cand]
    full = np.isfinite(window).all(axis=0)
    cand, window = cand[full], window[:, full]
    if not len(cand):
        return cand
    return cand[np.median(window, axis=0) > RULE["min_dollar_volume"]]


# ------------------------------------------------------------------------- the score
def raw_rank_sum(m: Market, i: int, cols: np.ndarray) -> np.ndarray:
    """Sum over L of the average ranks (1 = lowest) of P(F-1-21)/P(F-1-L) - 1 among ``cols``.
    Ranks are whole or half numbers, so the sum and its ties are exact."""
    recent = m.close[i - RULE["skip"], cols]
    return sum(rankdata(recent / m.close[i - back, cols] - 1.0) for back in RULE["lookbacks"])


def residual_momentum(m: Market, i: int, cols: np.ndarray) -> np.ndarray:
    """Sum of the residuals of blocks 2..12 over their standard deviation; NaN without 36 blocks.

    Block k (1 = latest) is the ``block_days`` sessions ending ``block_days * (k-1)`` rows before
    F-1; a stock needs a close at all 37 block ends. OLS with intercept of the block return above
    compounded bills on SPY minus bills, IWM minus SPY and IWD minus IWF.
    """
    size, blocks = RULE["block_days"], RULE["blocks"]
    out = np.full(len(cols), np.nan)
    if i < size * blocks or not len(cols):
        return out
    points = i - size * np.arange(blocks + 1)  # block ends, latest first, and the first start
    closes = m.close[np.ix_(points, cols)]
    full = np.isfinite(closes).all(axis=0)
    if not full.any():
        return out
    stock = closes[:-1, full] / closes[1:, full] - 1.0
    etf = m.factors[points]
    etf = etf[:-1] / etf[1:] - 1.0
    bills = m.bills[points]
    bills = bills[:-1] / bills[1:] - 1.0
    spy, iwm, iwd, iwf = etf.T
    x = np.column_stack([np.ones(blocks), spy - bills, iwm - spy, iwd - iwf])
    if not np.isfinite(x).all():
        return out
    y = stock - bills[:, None]
    coef = np.linalg.lstsq(x, y, rcond=None)[0]
    used = (y - x @ coef)[RULE["residual_first"] - 1 : RULE["residual_last"]]
    spread = used.std(axis=0, ddof=1)
    score = np.where(spread > 1e-12, used.sum(axis=0) / np.where(spread > 1e-12, spread, 1.0),
                     np.nan)
    out[np.flatnonzero(full)] = score
    return out


def residual_percentiles(residual: np.ndarray, residual_rank: str) -> np.ndarray:
    """Percentiles (1 = highest) of the residual scores of the eligible names; NaN = the name has
    no residual. ``all_eligible``: it takes the median of the scores there are, and all eligible
    names are ranked together (average ranks for ties) over their number. ``valid_only``: only
    the names with a score are ranked, over their number; the others get
    ``missing_residual_percentile``."""
    if residual_rank not in RESIDUAL_RANKS:
        raise ValueError(f"residual_rank must be one of {RESIDUAL_RANKS}, got {residual_rank!r}")
    count, have = len(residual), np.isfinite(residual)
    if residual_rank == "all_eligible":
        middle = np.median(residual[have]) if have.any() else 0.0
        return rankdata(np.where(have, residual, middle)) / count
    out = np.full(count, RULE["missing_residual_percentile"])
    if have.any():
        out[have] = rankdata(residual[have]) / have.sum()
    return out


def scores(m: Market, i: int, cols: np.ndarray, signal: str,
           residual_rank: str | None = None) -> np.ndarray:
    """The score of the eligible stocks ``cols`` at row ``i`` (higher is better).
    ``residual_rank``: see ``residual_percentiles``; None: the one of the yaml."""
    if signal not in SIGNALS:
        raise ValueError(f"signal must be one of {SIGNALS}, got {signal!r}")
    count = len(cols)
    total = raw_rank_sum(m, i, cols)
    if signal == "raw":
        out = total / (len(RULE["lookbacks"]) * count)
    else:
        raw_percentile = rankdata(total) / count
        residual = residual_momentum(m, i, cols)
        out = (raw_percentile + residual_percentiles(
            residual, residual_rank or RULE["residual_rank"])) / 2.0
    return np.round(out, 12)  # equal in exact arithmetic is equal here


def ranking(m: Market, i: int, cols: np.ndarray, signal: str,
            residual_rank: str | None = None) -> np.ndarray:
    """``cols`` from best to worst; ties by ticker."""
    if not len(cols):
        return cols
    score = scores(m, i, cols, signal, residual_rank)
    return cols[np.lexsort((m.names[cols], -score))]


def renew(held: list, ranked: list, n: int) -> list:
    """One list at its fill day: keep a holding while its rank is within 2n, fill the free places
    with the best-ranked stocks that are not in this list."""
    position = {name: k for k, name in enumerate(ranked, start=1)}
    limit = RULE["keep_rank_multiple"] * n
    keep = [name for name in held if position.get(name, limit + 1) <= limit]
    kept = set(keep)
    for name in ranked:
        if len(keep) >= n:
            break
        if name not in kept:
            keep.append(name)
    return keep


def walk(m: Market, signal: str, n: int, first_fill=None, volume: str = DECIDING,
         residual_rank: str | None = None
         ) -> Iterator[tuple[int, int, np.ndarray, list[list[int]]]]:
    """Per fill day: ``(row of F-1, list renewed, eligible columns, the four lists)``."""
    lists: list[list[int]] = [[] for _ in RULE["fill_sessions"]]
    for i, which in fill_schedule(m.days, first_fill):
        cols = eligible(m, i, volume)
        ranked = ranking(m, i, cols, signal, residual_rank).tolist()
        lists[which] = renew(lists[which], ranked, n)
        yield i, which, cols, lists


def frame_of(panel, rows: list[np.ndarray], at: list[int]) -> pd.DataFrame:
    index = panel.prices.index[at] if at else pd.DatetimeIndex([], name=panel.prices.index.name)
    values = np.vstack(rows) if rows else np.zeros((0, panel.prices.shape[1]))
    return pd.DataFrame(values, index=index, columns=panel.prices.columns)


def mom_weights(panel, signal: str, n: int, *, first_fill=None, volume: str = DECIDING,
                residual_rank: str | None = None) -> pd.DataFrame:
    """The weights of one grid cell: rows dated F-1, the sum of the four lists at 1/(4n)."""
    m = market_of(panel)
    column = panel.prices.columns.get_indexer(m.names)
    rows, at = [], []
    share = 1.0 / (len(RULE["fill_sessions"]) * n)
    for i, _, _, lists in walk(m, signal, n, first_fill, volume, residual_rank):
        weights = np.zeros(panel.prices.shape[1])
        for held in lists:
            weights[column[held]] += share
        rows.append(weights)
        at.append(i)
    return frame_of(panel, rows, at)
