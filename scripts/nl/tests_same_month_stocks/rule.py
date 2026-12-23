"""The frozen rule of same_month_stocks (docs/research/next-level/prereg/same_month_stocks.md).

Timing. D is the last session of a calendar month. A weights row is dated D-1, the session
before, and uses nothing after it; the engine fills it at the close of D (``lag=1``). The holding
month m of year y is the calendar month after D. That a month has ended is known for past months
from the price rows; where the data ends inside a month, D comes from the planned exchange
calendar (``nyse_calendar`` of ``mom_div``), so that a row does not depend on where the data
ends. One case differs: when the planned session before D was closed without notice (30 October
2012), the row is dated with the real session before D, which a trader knew on the morning of D.

Every signal is a function ``signal(panel, ...) -> weights`` (decision date x instrument). The
panel needs ``prices`` (total-return closes, the benchmark among them) and the extras ``member``,
``close_raw`` and ``dollar_volume_traded`` of ``stockpanel.fetch``; ``bad_move`` (the run with the
delisted set) marks days whose month has no return. Columns named ``DL:<label>`` are series of
the delisted set: every book leaves them out unless it is called with ``delisted=True`` (the
registered robustness run). Nothing is loaded from disk except the constants of
``config/research/same_month_stocks.yaml``.

The long-history sets are monthly returns of portfolios: :func:`month_sort` applies rule A (and
the off-season sort, and the paper's own sort) to a frame of monthly returns.
"""

from __future__ import annotations

import weakref
from dataclasses import dataclass, field
from datetime import timedelta
from pathlib import Path

import numpy as np
import nyse_calendar
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "same_month_stocks.yaml").read_text())
BENCHMARK = CONFIG["benchmark"]
YEARS = (5, 10)          # the windows of the two cells; rule B uses the longer one
DELISTED_PREFIX = "DL:"  # columns that come from ext/us_stocks_delisted
SYNTHETIC_PREFIX = "SYN_"  # made-up panels: SYN_<name>, SYN_DL:<label>, SYN_SPY


def is_delisted_column(name) -> bool:
    return str(name).removeprefix(SYNTHETIC_PREFIX).startswith(DELISTED_PREFIX)


def benchmark_name(panel) -> str:
    """The benchmark's column: ``BENCHMARK``, or its made-up twin in a made-up panel."""
    if BENCHMARK in panel.prices.columns:
        return BENCHMARK
    twin = SYNTHETIC_PREFIX + BENCHMARK
    if panel.kind in ("synthetic", "probe") and twin in panel.prices.columns:
        return twin
    raise KeyError(f"the panel has no column {BENCHMARK}")
SCORE_DIGITS = 12        # equal in exact arithmetic is equal here


# ------------------------------------------------------------------------------ calendar
def previous_planned_session(day) -> pd.Timestamp:
    d = pd.Timestamp(day).date() - timedelta(days=1)
    while not nyse_calendar.is_planned_session(d):
        d -= timedelta(days=1)
    return pd.Timestamp(d)


@dataclass(frozen=True)
class Months:
    """The calendar months of a session index. ``first[k]`` and ``last[k]`` are the rows of the
    first and last session of month k; ``complete[k]`` says that the month has ended in the data
    (a later month has rows, or the last row is the planned last session)."""

    code: np.ndarray       # year * 12 + month - 1 of every row
    first: np.ndarray
    last: np.ndarray
    complete: np.ndarray

    @property
    def base(self) -> int:
        return int(self.code[self.first[0]])

    def period(self, k: int) -> pd.Period:
        code = self.base + k
        return pd.Period(year=code // 12, month=code % 12 + 1, freq="M")


def months_of(days: pd.DatetimeIndex) -> Months:
    if not len(days):
        raise ValueError("no sessions")
    code = days.year.to_numpy() * 12 + days.month.to_numpy() - 1
    change = np.flatnonzero(np.diff(code)) + 1
    first = np.concatenate([[0], change])
    last = np.concatenate([change - 1, [len(days) - 1]])
    if (np.diff(code[first]) != 1).any():
        raise ValueError("a calendar month without a session")
    complete = np.ones(len(first), dtype=bool)
    complete[-1] = days[-1] >= nyse_calendar.last_session_of_month(days[-1])
    return Months(code, first, last, complete)


def decision_rows(days: pd.DatetimeIndex, first_fill=None) -> list[tuple[int, int]]:
    """``(row of D-1, k)`` for every month k whose last session D is a fill day from
    ``first_fill`` on. See the module text for the month in which the data ends."""
    first = pd.Timestamp(first_fill or CONFIG["first_fill"])
    months = months_of(days)
    out = []
    for k in range(len(months.first)):
        planned = nyse_calendar.last_session_of_month(days[months.first[k]])
        if planned < first:
            continue
        if months.complete[k]:
            row = int(months.last[k]) - 1
            if row >= 0:
                out.append((row, k))
        elif days[-1] == previous_planned_session(planned):
            out.append((len(days) - 1, k))
    return out


# ------------------------------------------------------------------------------ the market
@dataclass
class Market:
    """The panel as arrays (day x stock), stocks in the order of their tickers."""

    days: pd.DatetimeIndex
    names: np.ndarray        # tickers
    columns: np.ndarray      # their positions in panel.prices
    close: np.ndarray
    raw: np.ndarray
    dollar: np.ndarray
    member: np.ndarray
    count: np.ndarray        # closes up to and including the day
    packed: np.ndarray       # stock x k: the k-th close of the stock (NaN after its last)
    months: Months
    month_return: np.ndarray  # month x stock: r(i, month); NaN where a month-end close is missing
    decisions: list = field(default_factory=list)


def month_returns(close: np.ndarray, months: Months, bad: np.ndarray | None = None) -> np.ndarray:
    """r(i, month) = close on the month's last session / close on the last session of the month
    before - 1, for complete months; NaN if either close is missing, for the first month, and
    for a month with a marked day (``bad``: day x stock)."""
    ends = close[months.last]
    out = np.full(ends.shape, np.nan)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[1:] = ends[1:] / ends[:-1] - 1.0
    out[~months.complete] = np.nan
    if bad is not None and bad.any():
        marked = np.logical_or.reduceat(bad, months.first, axis=0)
        out[marked] = np.nan
    return out


def market_of(panel, delisted: bool = False) -> Market:
    """Arrays of the panel; the stocks are the columns of ``member`` that have prices, without
    the series of the delisted set unless ``delisted``."""
    days = panel.prices.index
    member = panel.extra["member"]
    names = sorted(c for c in panel.prices.columns if c in member.columns
                   and (delisted or not is_delisted_column(c)))
    if not names:
        raise ValueError("no stock of the member table has a price column")

    def table(name: str) -> np.ndarray:
        return panel.extra[name].reindex(index=days, columns=names).to_numpy(dtype=float)

    close = panel.prices[names].to_numpy(dtype=float)
    has = np.isfinite(close)
    count = np.cumsum(has, axis=0)
    packed = np.full((len(names), max(int(count[-1].max()), 1)), np.nan)
    for j in range(len(names)):
        packed[j, : count[-1, j]] = close[has[:, j], j]
    months = months_of(days)
    bad = None
    if delisted and "bad_move" in panel.extra:
        bad = panel.extra["bad_move"].astype(bool).reindex(index=days, columns=names,
                                                           fill_value=False).to_numpy()
    return Market(
        days=days, names=np.array(names, dtype=str),
        columns=panel.prices.columns.get_indexer(names), close=close, raw=table("close_raw"),
        dollar=table("dollar_volume_traded"), member=table("member") > 0.5, count=count,
        packed=packed, months=months, month_return=month_returns(close, months, bad))


# ------------------------------------------------------------------------------ one decision
@dataclass
class Decision:
    """What is known at D-1 for the holding month. ``stocks`` are the columns (of the market)
    of the eligible set E in ticker order; the signals are aligned with them."""

    row: int                 # D-1
    month: pd.Period         # the holding month
    stocks: np.ndarray
    same: dict               # years -> S_N
    off: dict                # years -> O_N (-inf: under the minimum number of values)
    momentum: np.ndarray     # R


def eligible(m: Market, row: int, holding: int) -> np.ndarray:
    """Columns of the set E with data through ``row`` (= D-1); ``holding``: the month index of
    the holding month."""
    rule = CONFIG["eligibility"]
    window = rule["dollar_volume_days"]
    lags = [holding - 12 * k for k in range(1, rule["years_required"] + 1)]
    if row + 1 < window or min(lags) < 1:
        return np.zeros(0, dtype=int)
    ok = m.member[row] & np.isfinite(m.close[row]) & (m.count[row] >= rule["min_closes"])
    with np.errstate(invalid="ignore"):
        ok &= m.raw[row] > rule["min_close_raw"]
    ok &= np.isfinite(m.month_return[lags]).all(axis=0)
    cand = np.flatnonzero(ok)
    traded = m.dollar[row - window + 1 : row + 1][:, cand]
    full = np.isfinite(traded).all(axis=0)
    cand, traded = cand[full], traded[:, full]
    if not len(cand):
        return cand
    return cand[np.median(traded, axis=0) > rule["min_dollar_volume"]]


def demeaned(m: Market, month: int, stocks: np.ndarray) -> np.ndarray:
    """x(i, month): r minus its mean over the stocks of this decision's E that have it."""
    r = m.month_return[month, stocks]
    have = np.isfinite(r)
    return r - r[have].mean() if have.any() else r


def same_month(m: Market, holding: int, stocks: np.ndarray, years: int) -> np.ndarray:
    """S_N: mean of x in the holding month's calendar month of the years y-1 to y-N, over the
    values present."""
    lags = [holding - 12 * k for k in range(1, years + 1) if holding - 12 * k >= 1]
    x = np.vstack([demeaned(m, month, stocks) for month in lags])
    return _mean_present(x)[0]


def off_season(m: Market, holding: int, stocks: np.ndarray, years: int) -> np.ndarray:
    """O_N: mean of x over the months 13 to 12N-1 months before the holding month whose distance
    is not a multiple of 12; -inf with fewer than the minimum number of values."""
    lags = [holding - back for back in range(13, 12 * years) if back % 12 and holding - back >= 1]
    if not lags:
        return np.full(len(stocks), -np.inf)
    x = np.vstack([demeaned(m, month, stocks) for month in lags])
    mean, n = _mean_present(x)
    return np.where(n >= CONFIG["off_season"]["min_values"], mean, -np.inf)


def _mean_present(x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    have = np.isfinite(x)
    n = have.sum(axis=0)
    total = np.where(have, x, 0.0).sum(axis=0)
    return np.where(n > 0, total / np.maximum(n, 1), np.nan), n


def momentum_of(m: Market, row: int, stocks: np.ndarray) -> np.ndarray:
    """R = P(skip) / P(lookback) - 1, P(k) = the stock's close k closes before ``row``."""
    rule = CONFIG["momentum"]
    last = m.count[row, stocks] - 1
    return m.packed[stocks, last - rule["skip"]] / m.packed[stocks, last - rule["lookback"]] - 1.0


def decisions_of(m: Market, first_fill=None) -> list[Decision]:
    out = []
    for row, k in decision_rows(m.days, first_fill):
        holding = k + 1
        stocks = eligible(m, row, holding)
        out.append(Decision(
            row=row, month=m.months.period(holding), stocks=stocks,
            same={n: same_month(m, holding, stocks, n) for n in YEARS} if len(stocks) else
            {n: np.zeros(0) for n in YEARS},
            off={n: off_season(m, holding, stocks, n) for n in YEARS} if len(stocks) else
            {n: np.zeros(0) for n in YEARS},
            momentum=momentum_of(m, row, stocks) if len(stocks) else np.zeros(0)))
    return out


_CACHE: list = []   # (weak reference to the panel, delisted, its market)


def prepared(panel, delisted: bool = False) -> Market:
    """The market of ``panel`` with every decision from the first fill of the rule, computed
    once per panel object (the books of a run share it)."""
    for ref, flag, market in _CACHE:
        if ref() is panel and flag == bool(delisted):
            return market
    market = market_of(panel, delisted)
    market.decisions = decisions_of(market)
    _CACHE[:] = [entry for entry in _CACHE if entry[0]() is not None]
    _CACHE.append((weakref.ref(panel), bool(delisted), market))
    return market


def best(m: Market, stocks: np.ndarray, score: np.ndarray, n: int) -> np.ndarray:
    """The ``n`` stocks with the highest score; ties by ticker."""
    order = np.lexsort((m.names[stocks], -np.round(score, SCORE_DIGITS)))
    return stocks[order[:n]]


# ------------------------------------------------------------------------------ the books
def _frame(panel, m: Market, picks: list[tuple[int, np.ndarray, float]]) -> pd.DataFrame:
    """Rows ``(row, stocks, weight of each)`` as a weights frame over all instruments."""
    values = np.zeros((len(picks), panel.prices.shape[1]))
    for i, (_, stocks, weight) in enumerate(picks):
        values[i, m.columns[stocks]] = weight
    index = panel.prices.index[[row for row, _, _ in picks]]
    return pd.DataFrame(values, index=index, columns=panel.prices.columns)


def _from(m: Market, first_fill) -> list[Decision]:
    """The decisions whose fill day is on or after ``first_fill`` (None: all)."""
    if first_fill is None:
        return m.decisions
    rows = {row for row, _ in decision_rows(m.days, first_fill)}
    return [d for d in m.decisions if d.row in rows]


def _book(panel, choose, n: int, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    m = prepared(panel, delisted)
    return _frame(panel, m, [(d.row, choose(m, d), 1.0 / n) for d in _from(m, first_fill)])


def shortlist(m: Market, d: Decision) -> np.ndarray:
    """Rule B's shortlist: the stocks of E with the highest momentum, best first."""
    return best(m, d.stocks, d.momentum, CONFIG["rule_b"]["shortlist"])


def _position(d: Decision, stocks: np.ndarray) -> np.ndarray:
    """Where ``stocks`` sit in the decision's eligible set."""
    return np.searchsorted(d.stocks, stocks)


def rule_b_names(m: Market, d: Decision) -> np.ndarray:
    short = shortlist(m, d)
    signal = d.same[CONFIG["rule_b"]["years"]][_position(d, short)]
    return best(m, short, signal, CONFIG["rule_b"]["names"])


def rule_a(panel, years: int, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """Rule A, cell ``years``: the stocks of E with the highest S_N, 1/n each."""
    n = CONFIG["rule_a"]["names"]
    return _book(panel, lambda m, d: best(m, d.stocks, d.same[years], n), n, first_fill,
                 delisted)


def rule_b(panel, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """Rule B: of the momentum shortlist, the stocks with the highest S_10, 1/n each."""
    return _book(panel, rule_b_names, CONFIG["rule_b"]["names"], first_fill, delisted)


def off_season_book(panel, years: int, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """C4: the stocks of E with the highest O_N, 1/n each."""
    n = CONFIG["rule_a"]["names"]
    return _book(panel, lambda m, d: best(m, d.stocks, d.off[years], n), n, first_fill,
                 delisted)


def momentum_book(panel, n: int, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """C3: the ``n`` stocks of E with the highest R, 1/n each."""
    return _book(panel, lambda m, d: best(m, d.stocks, d.momentum, n), n, first_fill, delisted)


def shortlist_rest(panel, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """C5: the stocks of rule B's shortlist that rule B leaves out, at rule B's weight."""
    def rest(m, d):
        return np.setdiff1d(shortlist(m, d), rule_b_names(m, d))
    return _book(panel, rest, CONFIG["rule_b"]["names"], first_fill, delisted)


def shortlist_all(panel, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """C5: the whole shortlist at equal weight."""
    return _book(panel, shortlist, CONFIG["rule_b"]["shortlist"], first_fill, delisted)


def equal_weight(panel, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """C2: every stock of E at 1/len(E), reset at each fill."""
    m = prepared(panel, delisted)
    return _frame(panel, m, [(d.row, d.stocks, 1.0 / max(len(d.stocks), 1))
                             for d in _from(m, first_fill)])


def benchmark(panel, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """C1: the benchmark fund, bought at the first fill and held."""
    m = prepared(panel, delisted)
    rows = [d.row for d in _from(m, first_fill)][:1]
    out = pd.DataFrame(0.0, index=panel.prices.index[rows], columns=panel.prices.columns)
    out[benchmark_name(panel)] = 1.0
    return out


# ------------------------------------------------------------------------------ rank correlation
def _average_ranks(x: np.ndarray) -> np.ndarray:
    order = np.argsort(x, kind="stable")
    ranks = np.empty(len(x))
    ranks[order] = np.arange(1, len(x) + 1)
    values, inverse, counts = np.unique(x, return_inverse=True, return_counts=True)
    sums = np.zeros(len(values))
    np.add.at(sums, inverse, ranks)
    return (sums / counts)[inverse]


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    """Rank correlation with average ranks for ties; NaN with fewer than three pairs or no
    variation."""
    if len(a) < 3:
        return float("nan")
    ra, rb = _average_ranks(a), _average_ranks(b)
    if np.ptp(ra) == 0 or np.ptp(rb) == 0:
        return float("nan")
    return float(np.corrcoef(ra, rb)[0, 1])


def rank_correlations(panel, first_fill=None, delisted: bool = False) -> pd.DataFrame:
    """Per fill day D that has a next one in the data: the rank correlation over E between each
    signal and the return from the close of D to the close of the next D. A STATISTIC, not a
    signal: it reads the prices after the decision. Index: D; columns ``same_5, same_10, off_5,
    off_10``, ``n`` (stocks with both closes) and ``month`` (the holding month, "YYYY-MM")."""
    m = prepared(panel, delisted)
    decisions = _from(m, first_fill)
    rows = []
    for d, following in zip(decisions[:-1], decisions[1:], strict=True):
        start, end = d.row + 1, following.row + 1
        if end >= len(m.days) or not len(d.stocks):
            continue
        with np.errstate(invalid="ignore"):
            ahead = m.close[end, d.stocks] / m.close[start, d.stocks] - 1.0
        have = np.isfinite(ahead)
        row = {"date": m.days[start], "month": str(d.month), "n": int(have.sum())}
        for years in YEARS:
            row[f"same_{years}"] = spearman(d.same[years][have], ahead[have])
            ranked = have & np.isfinite(d.off[years])
            row[f"off_{years}"] = spearman(d.off[years][ranked], ahead[ranked])
        rows.append(row)
    columns = ["month", "n", *(f"{kind}_{n}" for kind in ("same", "off") for n in YEARS)]
    if not rows:
        return pd.DataFrame(columns=columns, index=pd.DatetimeIndex([], name="date"))
    return pd.DataFrame(rows).set_index("date")[columns]


# ------------------------------------------------------------------------------ long history
def month_sort(returns: pd.DataFrame, years: int, top: int, *, kind: str = "same",
               bottom: int = 0, years_required: int | None = None) -> pd.DataFrame:
    """Rule A on a frame of monthly returns (month ends x portfolios), as the published
    portfolios allow it: the sort for month t uses returns up to month t-12 and is entered at the
    close of month t-1 (lag 0; amendment A5).

    Eligible in month t: portfolios with a return in the same calendar month of each of the
    ``years_required`` years before. x = return minus the mean over the eligible portfolios that
    have it. ``kind="same"``: S_N as in :func:`same_month`; ``"off"``: O_N as in
    :func:`off_season`. Columns: ``top`` (mean return in t of the ``top`` highest), ``all`` (mean
    of all eligible), ``bottom`` (mean of the ``bottom`` lowest; NaN if 0), ``n`` (eligible).
    Rows without ``top`` eligible portfolios are NaN.
    """
    need = CONFIG["eligibility"]["years_required"] if years_required is None else years_required
    r = returns.to_numpy(dtype=float)
    names = np.array([str(c) for c in returns.columns])
    order = np.argsort(names, kind="stable")
    r, names = r[:, order], names[order]
    months = returns.index.year.to_numpy() * 12 + returns.index.month.to_numpy()
    if (np.diff(months) != 1).any():
        raise ValueError("the monthly returns have a hole or are not sorted")
    out = np.full((len(r), 4), np.nan)
    for t in range(len(r)):
        own = [t - 12 * k for k in range(1, years + 1) if t - 12 * k >= 0]
        if len(own) < need:
            continue
        ok = np.isfinite(r[own[:need]]).all(axis=0) & np.isfinite(r[t])
        cols = np.flatnonzero(ok)
        out[t, 3] = len(cols)
        if len(cols) < max(top + bottom, 1):
            continue
        if kind == "same":
            lags = own
        elif kind == "off":
            lags = [t - back for back in range(13, 12 * years) if back % 12 and t - back >= 0]
        else:
            raise ValueError('kind is "same" or "off"')
        if not lags:
            continue
        x = r[np.ix_(lags, cols)]
        have = np.isfinite(x)
        row_mean = np.where(have, x, 0.0).sum(axis=1) / np.maximum(have.sum(axis=1), 1)
        score, n = _mean_present(x - row_mean[:, None])
        if kind == "off":
            score = np.where(n >= min(CONFIG["off_season"]["min_values"], len(lags)), score,
                             -np.inf)
        ranked = np.lexsort((names[cols], -np.round(score, SCORE_DIGITS)))
        now = r[t, cols]
        out[t, 0] = now[ranked[:top]].mean()
        out[t, 1] = now.mean()
        if bottom:
            out[t, 2] = now[ranked[-bottom:]].mean()
    return pd.DataFrame(out, index=returns.index, columns=["top", "all", "bottom", "n"])
