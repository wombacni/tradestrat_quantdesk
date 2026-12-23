"""The frozen rule of trend_factor (docs/research/next-level/prereg/trend_factor.md).

Decision day t = the second-to-last session of a month on the planned calendar. Signals
``A(L,t)`` = mean of the total-return close over the L sessions ending at t, over the close at t,
L = 3 ... 1000. Eligible: S&P 500 member, close as traded above 5 USD, 60-session median traded
dollar volume above 20M USD, a series that starts at or before t-999, at least 95% of the closes
in every window (rule R1 of learned_weights_v2 applied first; R2 is in ``data.fetch``).

Cell ``smoothed_ols``: each month the return from the previous decision day s to t is regressed
on an intercept and the eleven A(L,s); the coefficients of the last 12 regressions (the latest
ends at t) are averaged; forecast = A(L,t) times them, no intercept.
Cell ``ridge``: per regression month A standardised across stocks (z) and the return demeaned
(y); S, g = means over all M months to date of z'z/N and z'y/N; w = (S + (60/M) I)^-1 g;
forecast z(t)'w.

Book: the 50 best forecasts (ties by ticker), 1/50 each, weights row dated t, filled by the
engine at the next close, the last session of the month (lag 1). No buffer.

Nothing here reads a file except the constants; every function works on the panel it is given.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_learned_weights import rule as parent
from tests_learned_weights.data import UNFORESEEN
from tests_learned_weights_v2 import rule as v2
from tests_mom_div import nyse_calendar

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "trend_factor.yaml")
    .read_text())
LAGS = tuple(int(v) for v in CONFIG["lags"])
K = len(LAGS)
HISTORY = int(CONFIG["history_sessions"])
SHARE = float(CONFIG["window_share"])
SMOOTH = int(CONFIG["smooth_regressions"])
RIDGE_M = float(CONFIG["ridge_m"])
MIN_NAMES = int(CONFIG["min_regression_names"])
NAMES_HELD = int(CONFIG["names"])
BENCH, FOREIGN = parent.BENCH, parent.FOREIGN
OLS, RIDGE, MOM, EQUAL, INDEX = "smoothed_ols", "ridge", "mom", "equal_weight", "bench"
CELLS = (OLS, RIDGE)


# ------------------------------------------------------------------------------- calendar
CLOSED = frozenset(pd.Timestamp(d) for d in UNFORESEEN)


def _next_held(day: pd.Timestamp) -> pd.Timestamp:
    """The next planned session, leaving out the unforeseen closures."""
    day = nyse_calendar.next_session(day)
    while day in CLOSED:
        day = nyse_calendar.next_session(day)
    return day


def second_to_last_rows(days: pd.DatetimeIndex) -> np.ndarray:
    """Rows of the second-to-last session held in each month. Sessions come from the planned
    calendar without the unforeseen closures (in October 2012 that is the 26th: the 29th and
    30th stayed closed, and the order of the 31st uses data through the 26th)."""
    out = []
    for i, day in enumerate(days):
        if day.day < 20:
            continue
        one = _next_held(day)
        if one.month != day.month:
            continue
        two = _next_held(one)
        if two.month != day.month:
            out.append(i)
    return np.array(out, dtype=int)


# ------------------------------------------------------------------------------- signals
def signals(level: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """decision x stock x lag: A(L,t), NaN where the history or a window is too short or the
    close of t is missing. Uses rows up to t only."""
    has = np.isfinite(level)
    zero = np.zeros((1, level.shape[1]))
    total = np.vstack([zero, np.cumsum(np.where(has, level, 0.0), axis=0)])
    count = np.vstack([zero, np.cumsum(has, axis=0)])
    first = np.where(has.any(axis=0), has.argmax(axis=0), len(level))
    out = np.full((len(rows), level.shape[1], K), np.nan)
    for d, i in enumerate(rows):
        old = first <= i - (HISTORY - 1)
        if not old.any():
            continue
        for k, lag in enumerate(LAGS):
            if i + 1 < lag:
                continue
            n = count[i + 1] - count[i + 1 - lag]
            with np.errstate(invalid="ignore", divide="ignore"):
                value = (total[i + 1] - total[i + 1 - lag]) / n / level[i]
            good = old & (n >= math.ceil(SHARE * lag - 1e-9)) & np.isfinite(value)
            out[d, good, k] = value[good]
    return out


def momentum_values(level: np.ndarray, rows: np.ndarray, skip: int, back: int) -> np.ndarray:
    """decision x stock: level(t-skip)/level(t-back) - 1 (NaN before the history is there)."""
    out = np.full((len(rows), level.shape[1]), np.nan)
    for d, i in enumerate(rows):
        if i >= back:
            out[d] = level[i - skip] / level[i - back] - 1.0
    return out


# ------------------------------------------------------------------------------- market
@dataclass
class Market:
    days: pd.DatetimeIndex
    names: np.ndarray
    close: np.ndarray          # total-return levels as the data has them (returns, fills)
    feature: np.ndarray        # after rule R1: what the signals read
    bench: np.ndarray
    decisions: np.ndarray      # rows of the decision days
    ok: np.ndarray             # decision x stock: member, price, liquidity
    member: np.ndarray


@dataclass
class Cross:
    """One decision day: its row, the eligible columns, their signals, momentum and two more
    descriptions of what a book buys (1-month return, price over its 1000-day mean)."""

    row: int
    cols: np.ndarray
    a: np.ndarray
    mom: np.ndarray
    month: np.ndarray
    far: np.ndarray
    base_ok: int = 0


def us_market(panel, bench: str = BENCH) -> Market:
    days = panel.prices.index
    members = panel.extra["member"]
    names = [c for c in panel.prices.columns if c != bench and c in members.columns]
    table = lambda key: panel.extra[key].reindex(index=days, columns=names) \
        .to_numpy(dtype=float)                                              # noqa: E731
    close = panel.prices[names].to_numpy(dtype=float)
    (feature, raw, dollar), _ = v2.carry(close, (table("close_raw"), table("dollar_volume")),
                                         v2.from_delisted_set(names))
    member = table("member") > 0.5
    limits = parent.CONFIG["eligibility"]
    span = int(limits["dollar_volume_days"])
    decisions = second_to_last_rows(days)
    ok = np.zeros((len(decisions), len(names)), dtype=bool)
    for d, i in enumerate(decisions):
        if i + 1 < span:
            continue
        window = dollar[i - span + 1 : i + 1]
        full = np.isfinite(window).all(axis=0)
        median = np.full(len(names), np.nan)
        if full.any():
            median[full] = np.median(window[:, full], axis=0)
        with np.errstate(invalid="ignore"):
            ok[d] = (member[i] & (raw[i] > float(limits["min_close_raw"]))
                     & (median > float(limits["min_dollar_volume"])))
    return Market(days=days, names=np.array(names, dtype=str), close=close, feature=feature,
                  bench=panel.prices[bench].to_numpy(dtype=float), decisions=decisions, ok=ok,
                  member=member)


def cross_sections(market: Market) -> list[Cross]:
    """Every decision day with its eligible stocks (possibly none, in the first years)."""
    a = signals(market.feature, market.decisions)
    spec = CONFIG["momentum"]
    mom = momentum_values(market.feature, market.decisions, int(spec["skip"]),
                          int(spec["lookback"]))
    month = momentum_values(market.feature, market.decisions, 0, int(spec["skip"]))
    out = []
    for d, i in enumerate(market.decisions):
        cols = np.flatnonzero(market.ok[d] & np.isfinite(a[d]).all(axis=1)
                              & np.isfinite(mom[d]))
        with np.errstate(divide="ignore"):    # only on the probe's scrambled prices
            far = 1.0 / a[d][cols, -1]
        out.append(Cross(row=int(i), cols=cols, a=a[d][cols], mom=mom[d][cols],
                         month=month[d][cols], far=far, base_ok=int(market.ok[d].sum())))
    return out


# ------------------------------------------------------------------------------- the fits
def standardise(a: np.ndarray) -> np.ndarray:
    """Each column minus its mean over its standard deviation across stocks (0 without spread)."""
    spread = a.std(axis=0)
    return (a - a.mean(axis=0)) / np.where(spread > 0, spread, 1.0)


def regression(a: np.ndarray, ret: np.ndarray) -> dict:
    """The two parts of one month from signals at s and returns s to t: the least-squares
    coefficients (intercept first) and the moments of the ridge cell."""
    x = np.column_stack([np.ones(len(ret)), a])
    beta, *_ = np.linalg.lstsq(x, ret, rcond=None)
    z, y = standardise(a), ret - ret.mean()
    return {"beta": beta, "s": z.T @ z / len(ret), "g": z.T @ y / len(ret), "n": len(ret),
            "sd": a.std(axis=0)}


def regressions(market: Market, crosses: list[Cross]) -> list[dict]:
    """One per pair of consecutive decision days (s, t), dated t: stocks eligible at s with a
    close at s; the return ends at the close of t (or the series' last close before)."""
    last = parent.filled(market.close)
    out = []
    for before, now in zip(crosses[:-1], crosses[1:], strict=True):
        if len(before.cols) < MIN_NAMES:
            continue
        ret = parent.forward_return(market.close, last, before.row, now.row, before.cols)
        have = np.isfinite(ret)
        if have.sum() < MIN_NAMES:
            continue
        out.append({"row": now.row, "from_row": before.row,
                    **regression(before.a[have], ret[have])})
    return out


def coefficients(fitted: list[dict], rows) -> dict[int, dict]:
    """Per decision row with at least 12 regressions ending on or before it: the averaged
    coefficients of the last 12 (without the intercept) and the ridge weights on all of them."""
    out: dict[int, dict] = {}
    s, g, count, at = np.zeros((K, K)), np.zeros(K), 0, 0
    for row in rows:
        while at < len(fitted) and fitted[at]["row"] <= row:
            s, g, count, at = s + fitted[at]["s"], g + fitted[at]["g"], count + 1, at + 1
        if count < SMOOTH:
            continue
        last = fitted[at - SMOOTH : at]
        out[int(row)] = {
            OLS: np.mean([f["beta"][1:] for f in last], axis=0),
            RIDGE: np.linalg.solve(s / count + (RIDGE_M / count) * np.eye(K), g / count),
            "months": count, "latest_end_row": last[-1]["row"],
        }
    return out


def forecast(cross: Cross, coef: dict) -> dict[str, np.ndarray]:
    """The forecasts of one decision day (aligned with ``cross.cols``), momentum alone."""
    return {OLS: cross.a @ coef[OLS], RIDGE: standardise(cross.a) @ coef[RIDGE],
            MOM: cross.mom.copy()}


# ------------------------------------------------------------------------------- the books
def top(names: np.ndarray, cols: np.ndarray, score: np.ndarray) -> list[int]:
    """The best ``NAMES_HELD`` columns by score, ties by ticker."""
    return [int(c) for c in parent.ranking(names, cols, score)[:NAMES_HELD]]


def us_model(panel, bench: str = BENCH) -> dict:
    market = us_market(panel, bench)
    crosses = cross_sections(market)
    fitted = regressions(market, crosses)
    coef = coefficients(fitted, [c.row for c in crosses])
    scored = [(c, forecast(c, coef[c.row])) for c in crosses if c.row in coef and len(c.cols)]
    held = {name: [(c.row, top(market.names, c.cols, s[name])) for c, s in scored]
            for name in (*CELLS, MOM)}
    return {"market": market, "crosses": crosses, "regressions": fitted, "coef": coef,
            "scored": scored, "held": held}


def us_books(panel, bench: str = BENCH) -> tuple[dict[str, pd.DataFrame], dict]:
    """Every book as a weights frame (rows dated the decision day) and the parts the readings
    need."""
    model = us_model(panel, bench)
    market, scored = model["market"], model["scored"]
    columns = panel.prices.columns
    at = columns.get_indexer(market.names)
    index = market.days[[c.row for c, _ in scored]]
    books: dict[str, pd.DataFrame] = {}
    for name, lists in model["held"].items():
        rows = []
        for _, cols in lists:
            w = np.zeros(len(columns))
            w[at[cols]] = 1.0 / NAMES_HELD
            rows.append(w)
        books[name] = parent.frame_of(index, columns, rows)
    rows = []
    for c, _ in scored:
        w = np.zeros(len(columns))
        w[at[c.cols]] = 1.0 / len(c.cols)
        rows.append(w)
    books[EQUAL] = parent.frame_of(index, columns, rows)
    only = np.zeros(len(columns))
    only[columns.get_loc(bench)] = 1.0
    books[INDEX] = parent.frame_of(index[:1], columns, [only] if len(index) else [])
    return books, model


def forecast_frames(model: dict, columns: pd.Index) -> dict[str, pd.DataFrame]:
    market, scored = model["market"], model["scored"]
    at = columns.get_indexer(market.names)
    index = market.days[[c.row for c, _ in scored]]
    out = {}
    for name in CELLS:
        rows = []
        for c, s in scored:
            w = np.zeros(len(columns))
            w[at[c.cols]] = s[name]
            rows.append(w)
        out[f"forecast_{name}"] = parent.frame_of(index, columns, rows)
    return out


def probe_signal(panel, bench: str = BENCH) -> pd.DataFrame:
    """What the look-ahead probe compares: every book and every forecast value."""
    books, model = us_books(panel, bench)
    return parent.side_by_side({**books, **forecast_frames(model, panel.prices.columns)})


# ------------------------------------------------------------------------------- abroad
def foreign_markets(panel) -> dict[str, Market]:
    """The five markets on their own sessions. Decision day: the session before the last one of
    the month (the flag of the full exchange calendar). Eligible: the parent's rule abroad."""
    base = parent.foreign_markets(panel)
    limits = FOREIGN["zero_volume"]
    span, share = int(limits["days"]), float(limits["max_share"])
    out = {}
    for code, m in base.items():
        ends = panel.extra["month_end"][code].reindex(m.days).to_numpy(dtype=float) > 0.5
        decisions = np.flatnonzero(ends)
        decisions = decisions[decisions > 0] - 1
        volume = panel.extra["volume"].reindex(index=m.days, columns=m.names) \
            .to_numpy(dtype=float)
        ok = np.zeros((len(decisions), len(m.names)), dtype=bool)
        for d, i in enumerate(decisions):
            if i + 1 < span:
                continue
            with np.errstate(invalid="ignore"):
                traded = volume[i - span + 1 : i + 1] > 0
            ok[d] = (m.member[i] & np.isfinite(m.close[i])
                     & ((~traded).mean(axis=0) <= share))
        market = Market(days=m.days, names=m.names, close=m.close, feature=m.close,
                        bench=m.bench, decisions=decisions, ok=ok, member=m.member)
        market.rows = m.rows
        out[code] = market
    return out


def foreign_model(panel, coef_table: pd.DataFrame) -> dict:
    """Abroad with the US coefficients of the same month (``coef_table``: index US decision day,
    columns (cell, lag)): signals on each exchange's sessions, one pooled ranking, top 50; the
    fill is the first day after the latest of the five decision days on which every exchange is
    open. Returns months, forecasts, held lists and the pooled returns fill to fill."""
    markets = foreign_markets(panel)
    fills = parent.common_fill_rows(panel, markets)
    crosses = {code: {c.row: c for c in cross_sections(m)} for code, m in markets.items()}
    us = {(d.year, d.month): row for d, row in coef_table.iterrows()}
    columns = panel.prices.columns
    months, scored = [], []
    for rows, fill in fills:
        day = markets["GB"].days[rows["GB"]] if "GB" in rows else None
        row = us.get((day.year, day.month))
        if row is None:
            continue
        parts = [(code, crosses[code][rows[code]]) for code in markets]
        cols = np.concatenate([columns.get_indexer(markets[code].names[c.cols])
                               for code, c in parts])
        if not len(cols):
            continue
        a = np.vstack([c.a for _, c in parts])
        mom = np.concatenate([c.mom for _, c in parts])
        country = np.concatenate([np.full(len(c.cols), code) for code, c in parts])
        order = {cell: row[cell].reindex(LAGS).to_numpy(dtype=float) for cell in CELLS}
        score = {OLS: a @ order[OLS], RIDGE: standardise(a) @ order[RIDGE], MOM: mom}
        months.append((day, fill))
        scored.append({"cols": cols, "score": score, "country": country})
    names = np.array(columns, dtype=str)
    held = {name: [top(names, m["cols"], m["score"][name]) for m in scored]
            for name in (*CELLS, MOM)}
    held[EQUAL] = [[int(c) for c in m["cols"]] for m in scored]
    close = panel.prices.to_numpy(dtype=float)
    last = parent.filled(close)
    realised = [parent.forward_return(close, last, months[k][1], months[k + 1][1],
                                      scored[k]["cols"]) for k in range(len(months) - 1)]
    return {"months": months, "scored": scored, "held": held, "realised": realised}


def foreign_books(panel, model: dict) -> dict[str, pd.DataFrame]:
    """Weights frames: the row is dated the panel day before the common fill day (lag 1)."""
    columns = panel.prices.columns
    index = panel.prices.index[[fill - 1 for _, fill in model["months"]]]
    books = {}
    for name, lists in model["held"].items():
        size = None if name == EQUAL else NAMES_HELD
        rows = []
        for cols in lists:
            w = np.zeros(len(columns))
            w[cols] = 1.0 / (size or len(cols))
            rows.append(w)
        books[name] = parent.frame_of(index, columns, rows)
    return books
