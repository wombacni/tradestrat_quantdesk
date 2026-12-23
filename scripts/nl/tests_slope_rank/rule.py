"""slope_rank, the frozen rule and its comparison books as pure functions
(docs/research/next-level/prereg/slope_rank.md). The book itself (Clenow 2015) was not read.

Timing. A weights row is dated d, the session before the fill day F, and uses nothing after d; the
engine fills it at the close of F (lag 1). F is the week's Wednesday or the next session.

Features of a stock at d come from its own closes up to d (rule R1: in a delisted-set series a
hole of at most two sessions carries the last high, low and close). Fills use the closes as the
data has them.

The book keeps the weights it last asked for and lets them drift with the closes from the fill day
to d. A row is written only in a week with a trade. The engine wants a weight for every name, so a
name that is not traded that week is written at its weight of d's close: the engine trades back its
move of the one day to F. ``decisions["intended"]`` holds the turnover the rule itself asks for.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from numpy.lib.stride_tricks import sliding_window_view
from tests_learned_weights_v2.rule import carry, from_delisted_set
from tests_ndx_leaders import rule as ndx

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "slope_rank.yaml").read_text())
WINDOW, YEAR = int(CONFIG["score"]["window"]), int(CONFIG["score"]["year"])
AVERAGE = int(CONFIG["filters"]["average"])
GAP, GAP_WINDOW = float(CONFIG["filters"]["gap"]), int(CONFIG["filters"]["gap_window"])
CLOSES, SPAN = int(CONFIG["eligible"]["closes"]), int(CONFIG["eligible"]["window"])
ATR, RISK = int(CONFIG["atr"]), float(CONFIG["risk"])
TOP, INDEX_AVERAGE = float(CONFIG["top_share"]), int(CONFIG["index_average"])
ANCHOR = pd.Timestamp(CONFIG["week_anchor"])
DEAD_AFTER = int(CONFIG["dead_after"])
WRITE_OFF = float(CONFIG["delisting"]["headline"])
PLAIN = CONFIG["plain"]

NextSession = Callable[[pd.Timestamp], pd.Timestamp]


# --------------------------------------------------------------------------------- calendar
def fill_week(day: pd.Timestamp, fill: pd.Timestamp) -> int | None:
    """The number of the week (from the anchor) if ``fill``, the session after ``day``, is a
    weekly fill day: the first session on or after a Wednesday. None otherwise."""
    wednesday = fill - pd.Timedelta(days=(fill.weekday() - 2) % 7)
    if not day < wednesday <= fill:
        return None
    return int((wednesday - ANCHOR).days // 7)


def weekly_rows(days: pd.DatetimeIndex, next_session: NextSession, first_fill
                ) -> list[tuple[int, int, pd.Timestamp]]:
    """(row of d, week number, F) of every weekly decision with F on or after ``first_fill``."""
    first, out = pd.Timestamp(first_fill), []
    for i, day in enumerate(days):
        fill = next_session(day)
        week = fill_week(day, fill)
        if week is not None and fill >= first:
            out.append((i, week, fill))
    return out


# ----------------------------------------------------------------------------------- market
@dataclass
class Market:
    """A panel as arrays (day x stock)."""

    days: pd.DatetimeIndex
    names: np.ndarray
    column: np.ndarray               # position of each stock among the panel's instruments
    instruments: pd.Index
    close: np.ndarray                # as the data has it (fills, drift)
    feature: tuple                   # close, high, low after rule R1
    member: np.ndarray
    up: np.ndarray                   # bool: the index closes above its 200-day mean
    next_session: NextSession
    bench_column: int | None = None


def trend_up(series: pd.Series, days: pd.DatetimeIndex) -> np.ndarray:
    """Per panel day: the index's last close above the mean of its last 200 closes."""
    s = series.dropna()
    up = (s > s.rolling(INDEX_AVERAGE).mean()).astype(float)
    return up.reindex(up.index.union(days)).ffill().reindex(days).fillna(0.0).to_numpy() > 0.5


def make_market(prices: pd.DataFrame, high: pd.DataFrame, low: pd.DataFrame,
                member: pd.DataFrame, trend: pd.Series, *, bench: str | None,
                next_session: NextSession = ndx.nyse_next) -> Market:
    days = prices.index
    names = [c for c in prices.columns if c in member.columns and c != bench]
    table = lambda f: f.reindex(index=days, columns=names).to_numpy(dtype=float)  # noqa: E731
    close = prices[names].to_numpy(dtype=float)
    (fclose, fhigh, flow), _ = carry(close, (table(high), table(low)), from_delisted_set(names))
    flags = member.reindex(index=days, columns=names).to_numpy(dtype=float) > 0.5
    return Market(days=days, names=np.array(names, dtype=str),
                  column=prices.columns.get_indexer(names), instruments=prices.columns,
                  close=close, feature=(fclose, fhigh, flow), member=flags,
                  up=trend_up(trend, days), next_session=next_session,
                  bench_column=None if bench is None else int(prices.columns.get_loc(bench)))


def market_of(panel, bench: str | None, next_session: NextSession = ndx.nyse_next) -> Market:
    x = panel.extra
    return make_market(panel.prices, x["high"], x["low"], x["member"], x["trend"], bench=bench,
                       next_session=next_session)


# --------------------------------------------------------------------------------- features
def score_of(closes: np.ndarray) -> np.ndarray:
    """(exp(252 b) - 1) x R-squared per full window of 90 closes (the first at index 89)."""
    y = sliding_window_view(np.log(closes), WINDOW)
    t = np.arange(WINDOW) - (WINDOW - 1) / 2.0
    ym = y - y.mean(axis=1, keepdims=True)
    sxy, sxx, syy = ym @ t, float(t @ t), (ym * ym).sum(axis=1)
    slope = sxy / sxx
    with np.errstate(invalid="ignore", divide="ignore"):
        r2 = np.where(syy > 1e-20, sxy * sxy / (sxx * syy), 0.0)
    return (np.exp(YEAR * slope) - 1.0) * r2


def true_range(high: np.ndarray, low: np.ndarray, close: np.ndarray) -> np.ndarray:
    """From the second close on; a missing high or low leaves the terms that exist."""
    before = close[:-1]
    out = np.abs(close[1:] - before)     # holds when high = low = close (industry sets)
    for term in (high[1:] - low[1:], np.abs(high[1:] - before), np.abs(low[1:] - before)):
        out = np.fmax(out, term)
    return out


@dataclass
class Features:
    """Day x stock. ``score`` NaN: not ranked. ``bad``: disqualified. ``size``: the weight
    0.001 x close / ATR20. ``momentum``: P(d-21) / P(d-252) - 1 (NaN: not eligible for it)."""

    score: np.ndarray
    bad: np.ndarray
    below: np.ndarray
    size: np.ndarray
    momentum: np.ndarray


def features(m: Market) -> Features:
    close, high, low = m.feature
    shape = close.shape
    score, size, momentum = (np.full(shape, np.nan) for _ in range(3))
    bad, below = np.zeros(shape, bool), np.zeros(shape, bool)
    has = np.isfinite(close) & (close > 0)
    recent = pd.DataFrame(has.astype(float)).rolling(SPAN, min_periods=1).sum().to_numpy()
    skip, back = int(PLAIN["skip"]), int(PLAIN["lookback"])
    for j in range(shape[1]):
        rows = np.flatnonzero(has[:, j])
        n = len(rows)
        if n < CLOSES:
            continue
        c = close[rows, j]
        at = rows[CLOSES - 1:]                              # own index 99 on
        mean = sliding_window_view(c, AVERAGE).mean(axis=1)
        moves = np.abs(np.diff(c) / c[:-1])
        gap = sliding_window_view(moves, GAP_WINDOW).max(axis=1)
        atr = sliding_window_view(true_range(high[rows, j], low[rows, j], c), ATR).mean(axis=1)
        value = score_of(c)[CLOSES - WINDOW:]
        under = c[CLOSES - 1:] < mean[CLOSES - AVERAGE:]
        with np.errstate(invalid="ignore", divide="ignore"):
            weight = RISK * c[CLOSES - 1:] / atr[CLOSES - 1 - ATR:]
        ok = (recent[at, j] >= CLOSES) & m.member[at, j] & np.isfinite(value) & \
            np.isfinite(weight) & (weight > 0)
        score[at[ok], j] = value[ok]
        size[at[ok], j] = weight[ok]
        below[at, j] = under
        bad[at, j] = under | (gap[CLOSES - 1 - GAP_WINDOW:] > GAP)
        if n >= int(PLAIN["closes"]):
            late = rows[back:]
            keep = m.member[late, j]
            momentum[late[keep], j] = (c[back - skip:n - skip] / c[:n - back] - 1.0)[keep]
    return Features(score, bad, below, size, momentum)


def ranking(m: Market, value: np.ndarray) -> np.ndarray:
    """Columns with a value, best first, ties by ticker."""
    cols = np.flatnonzero(np.isfinite(value))
    return cols[np.lexsort((m.names[cols], -value[cols]))]


# ------------------------------------------------------------------------------------- book
def frame_of(m: Market, rows: list[tuple[int, dict[int, float]]]) -> pd.DataFrame:
    """Weights on all instruments of the panel from ``(row, {instrument position: weight})``."""
    values = np.zeros((len(rows), len(m.instruments)))
    for r, (_, target) in enumerate(rows):
        for c, w in target.items():
            values[r, c] = w
    index = m.days[[i for i, _ in rows]] if rows else pd.DatetimeIndex([], name=m.days.name)
    return pd.DataFrame(values, index=index, columns=m.instruments)


def drifted(m: Market, held: dict[int, float], new: set[int], fill: int, i: int
            ) -> dict[int, float]:
    """The weights at the close of ``i`` of positions asked for at the fill row ``fill``. A new
    position without a close on the fill day was not bought; one without a close for more than
    ``DEAD_AFTER`` sessions is written off at -30% into cash."""
    cash = 1.0 - sum(held.values())
    values = {}
    for j, w in held.items():
        start = m.close[fill, j]
        if not np.isfinite(start):
            if j in new:
                cash += w
                continue
            before = np.flatnonzero(np.isfinite(m.close[:fill, j]))
            start = m.close[before[-1], j]
        seen = np.flatnonzero(np.isfinite(m.close[fill:i + 1, j]))
        now = m.close[fill + seen[-1], j] if len(seen) else start
        value = w * now / start
        if not np.isfinite(m.close[max(0, i - DEAD_AFTER):i + 1, j]).any():
            cash += value * (1.0 + WRITE_OFF)
        else:
            values[j] = value
    total = cash + sum(values.values())
    return {j: v / total for j, v in values.items()}


def walk(m: Market, f: Features, phase: int, first_fill, *, use_filter: bool = True
         ) -> tuple[pd.DataFrame, list[dict]]:
    """``(weights, decisions)`` of the rule for one resize phase (0 or 1)."""
    held: dict[int, float] = {}
    new: set[int] = set()
    fill = None
    rows, notes = [], []
    for i, week, day_f in weekly_rows(m.days, m.next_session, first_fill):
        now = drifted(m, held, new, fill, i) if fill is not None and fill <= i else dict(held)
        order = ranking(m, f.score[i])
        k = int(np.floor(TOP * len(order) + 1e-9))
        top = set(order[:k].tolist())
        traded = np.isfinite(m.close[i])
        # (1) sales
        kept = {j: w for j, w in now.items()
                if not traded[j] or (j in top and not f.below[i, j] and m.member[i, j])}
        sold = len(now) - len(kept)
        # (2) resize weeks
        resize = week % 2 == phase
        if resize:
            free = [j for j in kept if traded[j] and np.isfinite(f.size[i, j])]
            want = {j: float(f.size[i, j]) for j in free}
            room = 1.0 - sum(w for j, w in kept.items() if j not in want)
            total = sum(want.values())
            if total > room:
                want = {j: v * max(room, 0.0) / total for j, v in want.items()}
            kept.update(want)
        # (3) buys, only above the index mean
        bought = set()
        if m.up[i] or not use_filter:
            cash = 1.0 - sum(kept.values())
            for j in order[:k].tolist():
                if j in kept or f.bad[i, j] or not traded[j]:
                    continue
                w = float(f.size[i, j])
                if w > cash + 1e-12:
                    break
                kept[j] = w
                bought.add(j)
                cash -= w
        trade = bool(sold or bought or (resize and kept))
        intended = sum(abs(kept.get(j, 0.0) - now.get(j, 0.0)) for j in set(kept) | set(now))
        if trade:
            rows.append((i, {int(m.column[j]): w for j, w in kept.items()}))
            held, new, fill = dict(kept), bought, i + 1
        notes.append({"row": i, "date": m.days[i], "fill": day_f, "week": week,
                      "eligible": len(order), "top": k, "up": bool(m.up[i]), "resize": resize,
                      "sold": sold, "bought": len(bought), "names": len(kept),
                      "gross": float(sum(kept.values())), "intended": float(intended),
                      "weights": dict(kept)})
    return frame_of(m, rows), notes


def decisions_table(m: Market, notes: list[dict]) -> pd.DataFrame:
    """The decisions without the row number, holdings as text (saved, never committed)."""
    out = [{**{k: v for k, v in n.items() if k not in ("row", "weights")},
            "held": ",".join(f"{m.names[j]}:{w:.5f}" for j, w in n["weights"].items())}
           for n in notes]
    return pd.DataFrame(out).set_index("date")


def month_starts(notes: list[dict]) -> set[int]:
    """Rows of the first weekly decision of each month (by the month of the fill day)."""
    out, month = set(), None
    for n in notes:
        this = (n["fill"].year, n["fill"].month)
        if this != month:
            out.add(n["row"])
            month = this
    return out


def equal_weights_book(m: Market, notes: list[dict]) -> pd.DataFrame:
    """Comparison 3: the headline's names each week at equal weights with the same sum."""
    rows = []
    for n in notes:
        names = [j for j in n["weights"] if np.isfinite(m.close[n["row"], j])]
        rows.append((n["row"], {int(m.column[j]): n["gross"] / len(names) for j in names}))
    return frame_of(m, rows)


def plain_book(m: Market, f: Features, notes: list[dict]) -> pd.DataFrame:
    """Comparison 5: at each month's first decision the best names by 12-1 momentum, as many as
    the headline then holds; each week equal weights with the headline's sum."""
    starts, chosen, rows = month_starts(notes), [], []
    for n in notes:
        i = n["row"]
        if i in starts:
            value = np.where(np.isfinite(m.close[i]), f.momentum[i], np.nan)
            chosen = ranking(m, value)[:n["names"]].tolist()
        names = [j for j in chosen if np.isfinite(m.close[i, j])]
        rows.append((i, {int(m.column[j]): n["gross"] / len(names) for j in names}))
    return frame_of(m, rows)


def market_book(m: Market, notes: list[dict], exposure: float) -> pd.DataFrame:
    """Comparisons 1 and 2: ``exposure`` in the index instrument, reset monthly."""
    if m.bench_column is None:
        raise ValueError("the market has no index instrument")
    starts = month_starts(notes)
    return frame_of(m, [(n["row"], {m.bench_column: float(exposure)}) for n in notes
                        if n["row"] in starts])


def all_names_book(m: Market, f: Features, notes: list[dict], exposure: float = 1.0
                   ) -> pd.DataFrame:
    """The market of a set without an index instrument: all ranked names at equal weight,
    ``exposure`` in sum, reset monthly."""
    starts, rows = month_starts(notes), []
    for n in notes:
        if n["row"] in starts:
            names = np.flatnonzero(np.isfinite(f.score[n["row"]]))
            rows.append((n["row"], {int(m.column[j]): exposure / len(names) for j in names}))
    return frame_of(m, rows)


# ---------------------------------------------------------------------- signals for the bench
def signal(panel, *, kind: str = "rule", resize_phase: int = 0, first_fill, bench: str | None,
           exposure: float = 1.0, next_session: NextSession = ndx.nyse_next) -> pd.DataFrame:
    """The weights of one book on a panel (for the engine and the look-ahead probe).
    ``kind``: rule, no_filter, equal, plain, market."""
    m = market_of(panel, bench, next_session)
    f = features(m)
    weights, notes = walk(m, f, resize_phase, first_fill, use_filter=kind != "no_filter")
    if kind in ("rule", "no_filter"):
        return weights
    if kind == "equal":
        return equal_weights_book(m, notes)
    if kind == "plain":
        return plain_book(m, f, notes)
    if kind == "market":
        return market_book(m, notes, exposure)
    raise ValueError(f"unknown book {kind!r}")
