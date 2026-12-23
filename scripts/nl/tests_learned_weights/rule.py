"""The frozen rule of learned_weights (docs/research/next-level/prereg/learned_weights.md).

At each month end t (the last planned NYSE session of a month; abroad the last session of the
exchange's calendar) the eligible stocks are ranked on five signed metrics of
``quantdesk/risk_metrics.py``, computed from total-return closes through t on the session calendar
with full windows:

    MOM    P(t-21) / P(t-252) - 1                       +
    HIGH   drawdown_now(P, 252)                         +
    MA200  distance_to_ma(P, 200)                       +
    RES    excess_z(r, r_market, h=126, window=252)     +
    VOL    realised_vol(r, 252)                         -

``z(i,t,k) = sqrt(12) ((rank - 0.5) / N(t) - 0.5)`` of sign x metric among the N(t) eligible
stocks (average ranks for ties). The target ``y(i,t)`` is the same transform of
``P(t+64) / P(t+1) - 1`` (a series without a close on t+64: its last close before).

Fit dated F (the last session of a year, from 30 Dec 2005): over the M month ends from 31 July
2001 whose session t+64 is on or before F, ``S`` = mean of (1/N) sum z z', ``g`` = mean of
(1/N) sum z y, ``b0 = 1'g / 1'S1``, ``w0 = b0 1`` and

    w(m) = argmin over w >= 0 of  w'Sw - 2 g'w + (m / M) |w - w0|^2

taken as the feasible solution with the lowest value among the 32 sets of zero weights; if
``b0 <= 0``, ``w = 1``. The forecast of a month is ``z'w(m)`` with the latest fit dated on or
before t; the composite is ``z'1``.

Book: rank by forecast (ties by name); keep a holding while it is eligible and inside the best 90;
fill up to 30 with the best not held; all at 1/30. The weights row is dated t, the engine fills it
at the close of the next session (lag 1).

Nothing here reads a file except the constants; every function works on the panel it is given.
"""

from __future__ import annotations

import itertools
import math
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy.stats import rankdata
from tests_mom_div import nyse_calendar

from quantdesk import risk_metrics as rm

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "learned_weights.yaml")
    .read_text())
NAMES = tuple(CONFIG["features"]["names"])
SIGNS = np.array(CONFIG["features"]["signs"], dtype=float)
K = len(NAMES)
HORIZON = int(CONFIG["target_sessions"])
FIRST_TRAINING = pd.Timestamp(CONFIG["first_training_month_end"])
FIRST_FIT = pd.Timestamp(CONFIG["first_fit"])
BOOK = CONFIG["book"]
BENCH = CONFIG["bench"]
FOREIGN = CONFIG["foreign"]
SEP = ":"
#: the books that are not grid cells
COMPOSITE, MOM_ONLY, EQUAL, INDEX = "composite", "mom", "equal_weight", "bench"


def cell_name(prior_months) -> str:
    return f"prior_{int(prior_months)}"


# ------------------------------------------------------------------------------- the market
@dataclass
class Market:
    """One market as arrays on its own sessions.

    ``close``: total-return levels (day x stock). ``bench``: price level of the market the
    residual move is measured against. ``decisions``: rows of the month ends. ``ok``: per
    decision, the stocks that pass every filter but the features (member, price, liquidity).
    ``rows``: position of each of this market's days in the panel it came from."""

    days: pd.DatetimeIndex
    names: np.ndarray
    close: np.ndarray
    bench: np.ndarray
    decisions: np.ndarray
    ok: np.ndarray
    member: np.ndarray
    rows: np.ndarray = field(default_factory=lambda: np.zeros(0, dtype=int))


def month_end_rows(days: pd.DatetimeIndex) -> np.ndarray:
    """Rows whose next planned NYSE session lies in another month (the planned calendar decides,
    not the rows that follow)."""
    out = []
    for i, day in enumerate(days):
        if day.day < 24:
            continue
        following = nyse_calendar.next_session(day)
        if (following.year, following.month) != (day.year, day.month):
            out.append(i)
    return np.array(out, dtype=int)


def _table(panel, name: str, days, names) -> np.ndarray:
    return panel.extra[name].reindex(index=days, columns=names).to_numpy(dtype=float)


def us_market(panel, bench: str = BENCH) -> Market:
    """The S&P 500 panel of ``data.fetch``: eligibility as ``mom_div`` (member, close as traded
    above 5 USD, 60-session median traded dollar volume above 20M USD with a full window).
    ``bench``: the column of the index fund (made-up panels name it differently)."""
    days = panel.prices.index
    member_table = panel.extra["member"]
    names = [c for c in panel.prices.columns if c != bench and c in member_table.columns]
    close = panel.prices[names].to_numpy(dtype=float)
    member = _table(panel, "member", days, names) > 0.5      # NaN (no row) is not a member
    raw = _table(panel, "close_raw", days, names)
    dollar = _table(panel, "dollar_volume", days, names)
    rule = CONFIG["eligibility"]
    span = int(rule["dollar_volume_days"])
    decisions = month_end_rows(days)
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
            ok[d] = (member[i] & (raw[i] > float(rule["min_close_raw"]))
                     & (median > float(rule["min_dollar_volume"])))
    return Market(days=days, names=np.array(names, dtype=str), close=close,
                  bench=panel.prices[bench].to_numpy(dtype=float), decisions=decisions, ok=ok,
                  member=member, rows=np.arange(len(days)))


def basket_level(close: np.ndarray, member: np.ndarray) -> np.ndarray:
    """Level of the equal-weight basket of the day's members: each day the mean simple return of
    the members that have a close on the day and on the day before."""
    with np.errstate(invalid="ignore", divide="ignore"):
        step = close[1:] / close[:-1] - 1.0
    use = member[1:] & np.isfinite(step)
    count = use.sum(axis=1)
    mean = np.where(count > 0, np.where(use, step, 0.0).sum(axis=1) / np.maximum(count, 1), 0.0)
    return np.r_[100.0, 100.0 * np.cumprod(1.0 + mean)]


def foreign_markets(panel) -> dict[str, Market]:
    """The five markets of ``data.fetch_intl``, each on its own sessions. Eligible: member with a
    price, at most 10% of the last 60 sessions without volume. The market of RES is the
    equal-weight basket of the day's members."""
    country = panel.extra["country"]
    open_, last = panel.extra["open"], panel.extra["month_end"]
    rule = FOREIGN["zero_volume"]
    span, share = int(rule["days"]), float(rule["max_share"])
    first = pd.Timestamp(FOREIGN["first_decision"])
    out = {}
    for code in FOREIGN["countries"]:
        names = [c for c in panel.prices.columns if country.get(c) == code]
        rows = np.flatnonzero(open_[code].reindex(panel.prices.index).to_numpy(dtype=float) > 0.5)
        days = panel.prices.index[rows]
        close = panel.prices[names].to_numpy(dtype=float)[rows]
        member = _table(panel, "member", days, names) > 0.5
        volume = _table(panel, "volume", days, names)
        ends = last[code].reindex(days).to_numpy(dtype=float) > 0.5
        decisions = np.flatnonzero(ends & (days >= first))
        ok = np.zeros((len(decisions), len(names)), dtype=bool)
        for d, i in enumerate(decisions):
            if i + 1 < span:
                continue
            with np.errstate(invalid="ignore"):
                traded = volume[i - span + 1 : i + 1] > 0
            ok[d] = member[i] & np.isfinite(close[i]) & ((~traded).mean(axis=0) <= share)
        out[code] = Market(days=days, names=np.array(names, dtype=str), close=close,
                           bench=basket_level(close, member), decisions=decisions, ok=ok,
                           member=member, rows=rows)
    return out


# ----------------------------------------------------------------------------- the features
def feature_values(market: Market) -> np.ndarray:
    """decision x stock x feature: sign x metric, NaN where a window is not full."""
    spec = CONFIG["features"]
    prices = pd.DataFrame(market.close, index=market.days)
    returns = rm.log_returns(prices)
    bench = rm.log_returns(pd.Series(market.bench, index=market.days))
    skip, back = int(spec["mom"]["skip"]), int(spec["mom"]["lookback"])
    frames = (
        rm.period_return(prices, back - skip).shift(skip),
        rm.drawdown_now(prices, int(spec["high_window"])),
        rm.distance_to_ma(prices, int(spec["ma_window"])),
        rm.excess_z(returns, bench, int(spec["res"]["h"]), int(spec["res"]["window"])),
        rm.realised_vol(returns, int(spec["vol_window"])),
    )
    at = market.decisions
    out = np.stack([f.to_numpy(dtype=float)[at] for f in frames], axis=2)
    out = np.where(np.isfinite(out), out, np.nan)
    return out * SIGNS


def unit_rank(values: np.ndarray) -> np.ndarray:
    """sqrt(12) ((rank - 0.5) / N - 0.5) per column, average ranks for ties."""
    values = np.asarray(values, dtype=float)
    if not len(values):
        return values.copy()
    ranks = rankdata(values, method="average", axis=0)
    return math.sqrt(12.0) * ((ranks - 0.5) / len(values) - 0.5)


@dataclass
class Cross:
    """One month end: its row in the market, the eligible stocks (column positions) and their
    ranked features (stock x feature)."""

    row: int
    cols: np.ndarray
    z: np.ndarray


def cross_sections(market: Market) -> list[Cross]:
    """Every month end with its eligible stocks: ``ok`` and all five features present."""
    values = feature_values(market)
    out = []
    for d, i in enumerate(market.decisions):
        cols = np.flatnonzero(market.ok[d] & np.isfinite(values[d]).all(axis=1))
        out.append(Cross(row=int(i), cols=cols, z=unit_rank(values[d][cols])))
    return out


# ---------------------------------------------------------------------------------- the fit
def filled(close: np.ndarray) -> np.ndarray:
    """Each stock's last close on or before the day."""
    return pd.DataFrame(close).ffill().to_numpy(dtype=float)


def forward_return(close: np.ndarray, last: np.ndarray, start: int, stop: int,
                   cols: np.ndarray) -> np.ndarray:
    """Return from the close of row ``start`` to the last close on or before row ``stop``; NaN
    without a close on ``start``."""
    with np.errstate(invalid="ignore", divide="ignore"):
        return last[stop, cols] / close[start, cols] - 1.0


def moments(market: Market, crosses: list[Cross]) -> list[tuple[int, np.ndarray, np.ndarray]]:
    """Per training month ``(row, S_t, g_t)``: months from the first training month end whose
    session t+64 exists in the data."""
    last = filled(market.close)
    out = []
    for c in crosses:
        stop = c.row + HORIZON + 1
        if market.days[c.row] < FIRST_TRAINING or stop >= len(market.days) or not len(c.cols):
            continue
        ret = forward_return(market.close, last, c.row + 1, stop, c.cols)
        have = np.isfinite(ret)
        if have.sum() < 2:
            continue
        z, y = c.z[have], unit_rank(ret[have])
        out.append((c.row, z.T @ z / len(y), z.T @ y / len(y)))
    return out


def objective(w: np.ndarray, s: np.ndarray, g: np.ndarray, lam: float, w0: np.ndarray) -> float:
    return float(w @ s @ w - 2.0 * g @ w + lam * np.sum((w - w0) ** 2))


def solve(s: np.ndarray, g: np.ndarray, lam: float) -> dict:
    """The weights of one fit: see the module text. ``lam`` = m / M."""
    ones = np.ones(len(g))
    b0 = float(ones @ g) / float(ones @ s @ ones)
    if not b0 > 0:
        return {"w": ones.copy(), "b0": b0, "fallback": True}
    w0 = b0 * ones
    best, value = np.zeros(len(g)), objective(np.zeros(len(g)), s, g, lam, w0)
    for size in range(1, len(g) + 1):
        for free in itertools.combinations(range(len(g)), size):
            a = list(free)
            part = np.linalg.solve(s[np.ix_(a, a)] + lam * np.eye(size), g[a] + lam * w0[a])
            if (part < 0).any():
                continue
            w = np.zeros(len(g))
            w[a] = part
            now = objective(w, s, g, lam, w0)
            if now < value:
                best, value = w, now
    return {"w": best, "b0": b0, "fallback": False}


def fits(market: Market, crosses: list[Cross], priors) -> list[dict]:
    """One entry per fit date: ``{"row", "date", "months", "b0", "weights": {m: w}}``. A fit is
    dated the last session of a year, from the first fit date on; it uses the training months
    whose session t+64 is on or before it."""
    table = moments(market, crosses)
    out = []
    for c in crosses:
        day = market.days[c.row]
        if day.month != 12 or day < FIRST_FIT:
            continue
        use = [(s, g) for row, s, g in table if row + HORIZON + 1 <= c.row]
        if not use:
            continue
        s = np.mean([u[0] for u in use], axis=0)
        g = np.mean([u[1] for u in use], axis=0)
        solved = {m: solve(s, g, float(m) / len(use)) for m in priors}
        out.append({"row": c.row, "date": day, "months": len(use),
                    "b0": next(iter(solved.values()))["b0"],
                    "fallback": any(v["fallback"] for v in solved.values()),
                    "mean_rank_correlation": dict(zip(NAMES, g.tolist(), strict=True)),
                    "weights": {m: v["w"] for m, v in solved.items()}})
    return out


def weights_table(fitted: list[dict]) -> pd.DataFrame:
    """The fits as a table: index fit date, columns (prior months, feature)."""
    rows = {f["date"]: {(m, name): w[k] for m, w in f["weights"].items()
                        for k, name in enumerate(NAMES)} for f in fitted}
    out = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["prior_months", "feature"])
    return out


def latest_weights(table: pd.DataFrame, day) -> pd.Series | None:
    """The row of the latest fit dated on or before ``day`` (None before the first fit)."""
    at = table.index.searchsorted(pd.Timestamp(day), side="right") - 1
    return None if at < 0 else table.iloc[at]


# ---------------------------------------------------------------------------- the forecasts
def forecasts(market: Market, crosses: list[Cross], table: pd.DataFrame,
              priors) -> list[tuple[Cross, dict]]:
    """Per month end from the first fit on: the cross-section and its forecasts (one array per
    name, aligned with ``cross.cols``): the cells, the composite and momentum alone."""
    out = []
    for c in crosses:
        row = latest_weights(table, market.days[c.row]) if len(table) else None
        if row is None:
            continue
        scores = {cell_name(m): c.z @ row[m].reindex(NAMES).to_numpy(dtype=float) for m in priors}
        scores[COMPOSITE] = c.z.sum(axis=1)
        scores[MOM_ONLY] = c.z[:, 0].copy()
        out.append((c, scores))
    return out


# -------------------------------------------------------------------------------- the books
def ranking(names: np.ndarray, cols: np.ndarray, score: np.ndarray) -> np.ndarray:
    """Columns from best to worst forecast, ties by name."""
    return cols[np.lexsort((names[cols], -score))]


def renew(held: list[int], ranked: np.ndarray, enter: int, keep: int) -> list[int]:
    """Keep a holding while it is inside the best ``keep`` of the ranked (eligible) stocks; fill
    up to ``enter`` with the best not held."""
    place = {int(c): k for k, c in enumerate(ranked, start=1)}
    out = [c for c in held if place.get(c, keep + 1) <= keep]
    have = set(out)
    for c in ranked:
        if len(out) >= enter:
            break
        if int(c) not in have:
            out.append(int(c))
    return out


def lists(market: Market, scored: list[tuple[Cross, dict]], name: str, enter=None,
          keep=None) -> list[tuple[int, list[int]]]:
    """``(row, held columns)`` per month end for one forecast. ``enter``, ``keep``: numbers, or
    functions of the number of eligible stocks (the foreign sets)."""
    held: list[int] = []
    out = []
    for c, scores in scored:
        n = len(c.cols)
        size = BOOK["names"] if enter is None else enter(n) if callable(enter) else enter
        limit = BOOK["keep"] if keep is None else keep(n) if callable(keep) else keep
        held = renew(held, ranking(market.names, c.cols, scores[name]), int(size), int(limit))
        out.append((c.row, list(held)))
    return out


def frame_of(index: pd.DatetimeIndex, columns: pd.Index, rows: list[np.ndarray]) -> pd.DataFrame:
    values = np.vstack(rows) if rows else np.zeros((0, len(columns)))
    return pd.DataFrame(values, index=index, columns=columns)


def us_books(panel, priors, bench: str = BENCH) -> tuple[dict[str, pd.DataFrame], dict]:
    """Every book of the US test as a weights frame (rows dated the month end), and the parts the
    readings need (market, cross-sections, fits, forecasts)."""
    market = us_market(panel, bench)
    crosses = cross_sections(market)
    fitted = fits(market, crosses, priors)
    table = weights_table(fitted) if fitted else pd.DataFrame()
    scored = forecasts(market, crosses, table, priors)
    columns = panel.prices.columns
    at = columns.get_indexer(market.names)
    books: dict[str, pd.DataFrame] = {}
    index = market.days[[c.row for c, _ in scored]]
    share = 1.0 / BOOK["names"]
    for name in (*[cell_name(m) for m in priors], COMPOSITE, MOM_ONLY):
        rows = []
        for _, held in lists(market, scored, name):
            w = np.zeros(len(columns))
            w[at[held]] = share
            rows.append(w)
        books[name] = frame_of(index, columns, rows)
    rows = []
    for c, _ in scored:
        w = np.zeros(len(columns))
        if len(c.cols):
            w[at[c.cols]] = 1.0 / len(c.cols)
        rows.append(w)
    books[EQUAL] = frame_of(index, columns, rows)
    only = np.zeros(len(columns))
    only[columns.get_loc(bench)] = 1.0
    books[INDEX] = frame_of(index[:1], columns, [only] if len(index) else [])
    return books, {"market": market, "crosses": crosses, "fits": fitted, "table": table,
                   "scored": scored}


def side_by_side(books: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """All books in one frame (columns ``book|instrument``), for the look-ahead probe: a change in
    any past row of any book shows."""
    parts = [frame.add_prefix(f"{name}|") for name, frame in books.items()]
    return pd.concat(parts, axis=1).fillna(0.0)


def forecast_frames(model: dict, columns: pd.Index) -> dict[str, pd.DataFrame]:
    """The forecasts themselves as frames (month end x instrument, 0 where not eligible)."""
    market, scored = model["market"], model["scored"]
    at = columns.get_indexer(market.names)
    index = market.days[[c.row for c, _ in scored]]
    out = {}
    for name in (scored[0][1] if scored else {}):
        rows = []
        for c, scores in scored:
            w = np.zeros(len(columns))
            w[at[c.cols]] = scores[name]
            rows.append(w)
        out[f"forecast_{name}"] = frame_of(index, columns, rows)
    return out


def probe_signal(panel, priors=(60, 240, 960), bench: str = BENCH) -> pd.DataFrame:
    """What the look-ahead probe compares: every book and, beside them, every forecast value (a
    leak in a fit moves the forecasts even where the lists of 30 names stay as they were)."""
    books, model = us_books(panel, tuple(priors), bench)
    return side_by_side({**books, **forecast_frames(model, panel.prices.columns)})


# ------------------------------------------------------------------------------ the readings
def spearman(a: np.ndarray, b: np.ndarray) -> float:
    """Rank correlation over the entries where both are finite (NaN below three, or no spread)."""
    use = np.isfinite(a) & np.isfinite(b)
    if use.sum() < 3:
        return float("nan")
    ra, rb = rankdata(a[use]), rankdata(b[use])
    if np.ptp(ra) == 0 or np.ptp(rb) == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def without(score: np.ndarray, other: np.ndarray) -> np.ndarray:
    """Residual of the cross-sectional regression (with a constant) of ``score`` on ``other``."""
    x = np.column_stack([np.ones(len(other)), other])
    beta, *_ = np.linalg.lstsq(x, score, rcond=None)
    return score - x @ beta


def forecast_correlations(market: Market, scored: list[tuple[Cross, dict]], priors) -> pd.DataFrame:
    """Per month end: the cross-sectional rank correlation of each cell's forecast with the
    equal-weight composite. No return enters."""
    rows = {market.days[c.row]: {cell_name(m): spearman(s[cell_name(m)], s[COMPOSITE])
                                 for m in priors} for c, s in scored}
    return pd.DataFrame.from_dict(rows, orient="index")


def fill_rows_of(scored: list[tuple[Cross, dict]]) -> list[int]:
    """The fill row of each month: the session after the month end."""
    return [c.row + 1 for c, _ in scored]


def return_days(market: Market, scored: list[tuple[Cross, dict]], fill_rows=None) -> list:
    """Per month end the day its realised return ends (the next month's fill day), None where
    that day or the month's own fill day is not in the data. Dates only."""
    n = len(market.days)
    fills = fill_rows_of(scored) if fill_rows is None else list(fill_rows)
    return [market.days[fills[k + 1]]
            if k + 1 < len(scored) and fills[k + 1] < n and fills[k] < n else None
            for k in range(len(scored))]


def realised_returns(market: Market, scored: list[tuple[Cross, dict]], fill_rows=None
                     ) -> list[tuple[pd.Timestamp, np.ndarray] | None]:
    """Per month end: ``(day the return ends, return per eligible stock)`` from the close of the
    fill day to the close of the next month's fill day (a series that ends in between: its last
    close; no close on the fill day: NaN). None where the next fill day is not in the data.
    ``fill_rows``: the fill row of each month (default: the session after the month end)."""
    last = filled(market.close)
    fills = fill_rows_of(scored) if fill_rows is None else list(fill_rows)
    out: list = []
    for k, day in enumerate(return_days(market, scored, fills)):
        if day is None:
            out.append(None)
            continue
        ret = forward_return(market.close, last, fills[k], fills[k + 1], scored[k][0].cols)
        out.append((day, ret))
    return out


def rank_correlations(scored: list[tuple[Cross, dict]], realised: list, priors) -> pd.DataFrame:
    """Per month (indexed by the day its return ends): the rank correlation with the realised
    return of every cell, their mean (``learned``), the composite and momentum alone; the same
    after the month's regression on z(MOM) is taken out (``..._ex_mom``); ``n``: stocks."""
    cells = [cell_name(m) for m in priors]
    rows = {}
    for (c, scores), got in zip(scored, realised, strict=True):
        if got is None:
            continue
        day, ret = got
        mom = scores[MOM_ONLY]
        row = {"decision": c.row, "n": int(np.isfinite(ret).sum())}
        for name in (*cells, COMPOSITE, MOM_ONLY):
            row[name] = spearman(scores[name], ret)
            if name != MOM_ONLY:
                row[f"{name}_ex_mom"] = spearman(without(scores[name], mom), ret) \
                    if len(mom) > 2 else float("nan")
        row["learned"] = float(np.mean([row[n] for n in cells]))
        row["learned_ex_mom"] = float(np.mean([row[f"{n}_ex_mom"] for n in cells]))
        rows[day] = row
    return pd.DataFrame.from_dict(rows, orient="index")


def feature_correlations(scored: list[tuple[Cross, dict]], realised: list) -> pd.DataFrame:
    """Per month (indexed by the day its return ends): the rank correlation of each signed
    feature alone with the realised return (the sign check)."""
    rows = {}
    for (c, _), got in zip(scored, realised, strict=True):
        if got is None:
            continue
        day, ret = got
        rows[day] = {name: spearman(c.z[:, k], ret) for k, name in enumerate(NAMES)}
    return pd.DataFrame.from_dict(rows, orient="index")


# ------------------------------------------------------------------------- the foreign books
def share_of(part: float):
    """Number of names for a share of the eligible stocks, rounded up (at least one)."""
    return lambda n: max(1, math.ceil(part * n - 1e-9))


def common_fill_rows(panel, markets: dict[str, Market]) -> list[tuple[dict[str, int], int]]:
    """Per month: each market's decision row (own sessions) and the panel row of the common fill
    day: the first day after the last of the five month ends on which every exchange is open.
    Months in which a market has no decision are left out."""
    open_all = (panel.extra["open"].reindex(panel.prices.index).to_numpy(dtype=float) > 0.5
                ).all(axis=1)
    months: dict[tuple, dict[str, int]] = {}
    for code, market in markets.items():
        for i in market.decisions:
            day = market.days[i]
            months.setdefault((day.year, day.month), {})[code] = int(i)
    out = []
    for key in sorted(months):
        rows = months[key]
        if len(rows) < len(markets):
            continue
        latest = max(markets[code].rows[i] for code, i in rows.items())
        after = np.flatnonzero(open_all[latest + 1 :])
        if not len(after):
            continue
        out.append((rows, int(latest + 1 + after[0])))
    return out


def foreign_scored(panel, table: pd.DataFrame, priors) -> dict:
    """Markets, months and forecasts of the foreign set with the US weights of ``table`` (the
    latest fit dated on or before each market's month end; nothing is fitted abroad)."""
    markets = foreign_markets(panel)
    months = common_fill_rows(panel, markets)
    scored = {}
    for code, market in markets.items():
        wanted = {rows[code] for rows, _ in months}
        crosses = [c for c in cross_sections(market) if c.row in wanted]
        scored[code] = forecasts(market, crosses, table, priors)
    keep = [k for k, (rows, _) in enumerate(months)
            if all(any(c.row == rows[code] for c, _ in scored[code]) for code in markets)]
    months = [months[k] for k in keep]
    for code in markets:
        wanted = {rows[code] for rows, _ in months}
        scored[code] = [(c, s) for c, s in scored[code] if c.row in wanted]
    return {"markets": markets, "months": months, "scored": scored}


def foreign_books(panel, table: pd.DataFrame, priors) -> tuple[dict[str, pd.DataFrame], dict]:
    """The foreign books: per country a tenth of the eligible names (rounded up), kept inside the
    best three tenths, equal weights inside a country, each country one fifth. The weights row is
    dated the panel day before the common fill day, so that lag 1 fills every country at a close
    of its own exchange."""
    parts = foreign_scored(panel, table, priors)
    markets, months, scored = parts["markets"], parts["months"], parts["scored"]
    columns = panel.prices.columns
    index = panel.prices.index[[fill - 1 for _, fill in months]]
    enter, keep = share_of(float(FOREIGN["enter_share"])), share_of(float(FOREIGN["keep_share"]))
    slice_ = 1.0 / len(markets)
    books = {}
    for name in (*[cell_name(m) for m in priors], COMPOSITE, MOM_ONLY, EQUAL):
        rows = [np.zeros(len(columns)) for _ in months]
        for code, market in markets.items():
            at = columns.get_indexer(market.names)
            if name == EQUAL:
                held = [(c.row, list(c.cols)) for c, _ in scored[code]]
            else:
                held = lists(market, scored[code], name, enter, keep)
            for k, (_, cols) in enumerate(held):
                if cols:
                    rows[k][at[cols]] = slice_ / len(cols)
        books[name] = frame_of(index, columns, rows)
    return books, parts


def foreign_tables(panel, parts: dict, priors) -> dict:
    """The monthly readings of the foreign set: per country the rank correlations of the
    forecasts and of each feature with the return from one common fill day to the next (local
    currency); ``pooled``: per month the equal mean of the five countries."""
    markets, months, scored = parts["markets"], parts["months"], parts["scored"]
    ends = panel.prices.index[[fill for _, fill in months]]
    by_country, features = {}, {}
    for code, market in markets.items():
        own = np.searchsorted(market.rows, [fill for _, fill in months])
        realised = realised_returns(market, scored[code], fill_rows=own)
        ranks = rank_correlations(scored[code], realised, priors)
        signs = feature_correlations(scored[code], realised)
        at = {market.days[own[k + 1]]: ends[k + 1] for k in range(len(months) - 1)}
        by_country[code] = ranks.rename(index=at)      # dated by the panel's common fill day
        features[code] = signs.rename(index=at)
    common = sorted(set.intersection(*[set(t.index) for t in by_country.values()]))
    pooled = sum(by_country[c].loc[common] for c in markets) / len(markets)
    pooled_features = sum(features[c].loc[common] for c in markets) / len(markets)
    return {"by_country": by_country, "pooled": pooled, "features": features,
            "pooled_features": pooled_features}
