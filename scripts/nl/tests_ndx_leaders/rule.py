"""ndx_leaders, the frozen rule and its comparison books as pure functions
(docs/research/next-level/prereg/ndx_leaders.md).

Timing. A weights row is dated d = F-1, the session before the fill day F, and uses nothing after
d; the engine fills it at the close of F (lag 1). F is session 1, 6, 11 or 16 of a month. That d
is the last session of a month comes from the planned exchange calendar, never from the rows that
follow; sessions inside a month are counted from the price rows.

Score at d, per stock, on the sessions where it has a close (the last 505 of them, inside the
last 510 sessions): y = log return between consecutive adjusted closes, x = the index fund's log
return over the same span. For h = 126 and 252: beta and s are slope and residual standard
deviation (n - 2) of y on x over the 252 values before the last h; z_h = (sum of the last h y -
beta * sum of the last h x) / (s * sqrt(h)). Score = mean of the two z.

Books return a weights frame (decision date x instrument of the panel, fractions of NAV) and,
where wanted, the decisions behind it. Nothing here loads data except the constants of
config/research/ndx_leaders.yaml.
"""

from __future__ import annotations

from collections.abc import Callable, Iterator
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_mom_div import nyse_calendar

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "ndx_leaders.yaml")
    .read_text())
SCORE, LISTS, FORMS = CONFIG["score"], CONFIG["lists"], CONFIG["forms"]
HORIZONS = tuple(int(h) for h in SCORE["horizons"])
BETA_WINDOW = int(SCORE["beta_window"])
MIN_CLOSES, WINDOW = int(SCORE["min_closes"]), int(SCORE["window_sessions"])
PLAIN, PARENT = CONFIG["comparisons"]["plain"], CONFIG["comparisons"]["parent"]
BETA = CONFIG["beta_reading"]
TINY = 1e-300

NextSession = Callable[[pd.Timestamp], pd.Timestamp]

if max(HORIZONS) + BETA_WINDOW + 1 != MIN_CLOSES:
    raise ValueError("min_closes must be the longest horizon plus the beta window plus one")


# ------------------------------------------------------------------------------- calendar
def nyse_next(day) -> pd.Timestamp:
    """The first planned NYSE session after ``day``."""
    return nyse_calendar.next_session(day)


def calendar_next(sessions: pd.DatetimeIndex) -> NextSession:
    """The next day of ``sessions`` (an exchange's own trading days, which are planned ahead);
    after the last of them the next weekday."""
    sessions = pd.DatetimeIndex(sessions)

    def following(day) -> pd.Timestamp:
        k = int(sessions.searchsorted(pd.Timestamp(day), side="right"))
        if k < len(sessions):
            return sessions[k]
        return pd.Timestamp(np.busday_offset(pd.Timestamp(day).date(), 1, roll="backward"))

    return following


_FILLS: dict = {}


def fill_sessions(days: pd.DatetimeIndex, next_session: NextSession) -> tuple:
    """Per row d: (the planned session after d, the number that session has in its month)."""
    key = (id(next_session), len(days), days[0], days[-1])
    if key not in _FILLS:
        following, number = [], np.zeros(len(days), dtype=int)
        month, count = None, 0
        for i, day in enumerate(days):
            this = (day.year, day.month)
            count = count + 1 if this == month else 1
            month = this
            nxt = next_session(day)
            following.append(nxt)
            number[i] = count + 1 if (nxt.year, nxt.month) == this else 1
        if len(_FILLS) > 64:
            _FILLS.clear()
        _FILLS[key] = (pd.DatetimeIndex(following), number, next_session)
    return _FILLS[key][:2]


def fill_rows(days: pd.DatetimeIndex, session: int, next_session: NextSession,
              first_fill) -> list[int]:
    """Rows d = F-1 of the fill days F that are session ``session`` of their month, from
    ``first_fill`` on."""
    following, number = fill_sessions(days, next_session)
    return np.flatnonzero((number == session) & (following >= pd.Timestamp(first_fill))).tolist()


def schedule(days: pd.DatetimeIndex, session: int, next_session: NextSession,
             first_fill) -> list[int]:
    """The decision rows of a book that fills on ``session``: the first session-1 decision from
    ``first_fill`` on (every sub-account buys its first list that day), then its own days."""
    first = fill_rows(days, 1, next_session, first_fill)
    if not first:
        return []
    if session == 1:
        return first
    return [first[0], *(i for i in fill_rows(days, session, next_session, first_fill)
                        if i > first[0])]


# -------------------------------------------------------------------------------- the market
@dataclass
class Market:
    """A panel as arrays (day x stock)."""

    days: pd.DatetimeIndex
    names: np.ndarray               # the stocks that can be ranked
    column: np.ndarray              # their positions among the panel's instruments
    instruments: pd.Index           # all instruments of the panel
    logp: np.ndarray                # log adjusted close, NaN where there is none
    member: np.ndarray              # bool
    bench: np.ndarray               # log level of the index fund (or of the members' basket)
    next_session: NextSession
    raw: np.ndarray | None = None   # close as traded (price floor); None: no floor
    quiet: np.ndarray | None = None  # bool: too many sessions without volume (foreign sets)
    bench_column: int | None = None
    filled: np.ndarray = field(init=False)   # logp carried over gaps of up to 5 sessions

    def __post_init__(self):
        self.filled = pd.DataFrame(self.logp).ffill(limit=WINDOW - MIN_CLOSES).to_numpy()


def basket_log(logp: np.ndarray, member: np.ndarray) -> np.ndarray:
    """Log level of the equal-weight basket: each day the mean simple return of the names that
    were members the day before and have a close on both days (0 where there are none)."""
    with np.errstate(invalid="ignore", over="ignore"):
        step = np.expm1(np.diff(logp, axis=0))
    step = np.where(member[:-1], step, np.nan)
    count = np.isfinite(step).sum(axis=1)
    mean = np.where(count > 0, np.nansum(step, axis=1) / np.maximum(count, 1), 0.0)
    return np.concatenate([[0.0], np.cumsum(np.log1p(mean))])


def make_market(prices: pd.DataFrame, member: pd.DataFrame, *, bench: str | None,
                next_session: NextSession = nyse_next, raw: pd.DataFrame | None = None,
                volume: pd.DataFrame | None = None, zero_volume: dict | None = None) -> Market:
    """``prices``: date x instrument, adjusted. ``member``: date x stock. ``bench``: the column
    of the index fund; None: the equal-weight basket of the members. ``raw``: as-traded closes
    for the price floor. ``volume`` with ``zero_volume`` {days, max_share}: a name is out while
    more than that share of its last sessions has no or zero volume."""
    days = prices.index
    names = [c for c in prices.columns if c in member.columns and c != bench]
    with np.errstate(invalid="ignore", divide="ignore"):
        logp = np.log(prices[names].to_numpy(dtype=float))
    flags = member.reindex(index=days, columns=names).to_numpy(dtype=float) > 0.5
    if bench is None:
        index_log, where = basket_log(logp, flags), None
    else:
        index_log = np.log(prices[bench].to_numpy(dtype=float))
        where = int(prices.columns.get_loc(bench))
    quiet = None
    if volume is not None:
        v = volume.reindex(index=days, columns=names).to_numpy(dtype=float)
        none = pd.DataFrame((np.isnan(v) | (v == 0)).astype(float))
        share = none.rolling(int(zero_volume["days"]), min_periods=1).mean().to_numpy()
        quiet = share > float(zero_volume["max_share"]) + 1e-12
    table = None if raw is None else raw.reindex(index=days, columns=names).to_numpy(dtype=float)
    return Market(days=days, names=np.array(names, dtype=str),
                  column=prices.columns.get_indexer(names), instruments=prices.columns,
                  logp=logp, member=flags, bench=index_log, next_session=next_session, raw=table,
                  quiet=quiet, bench_column=where)


def market_of(panel, bench: str | None, next_session: NextSession = nyse_next) -> Market:
    """The market of a US panel of ``data.fetch_us``: members, as-traded closes, the fund."""
    return make_market(panel.prices, panel.extra["member"], bench=bench,
                       next_session=next_session, raw=panel.extra["close_raw"])


# --------------------------------------------------------------------------------- the score
def own_move(y: np.ndarray, x: np.ndarray) -> np.ndarray:
    """The score of each column: ``y`` (values x stocks) and ``x`` (values x stocks, or values x
    1) hold the last 504 own-row log returns, oldest first. NaN where the index did not move in
    an estimation window or the fit has no residual."""
    values = y.shape[0]
    if values != max(HORIZONS) + BETA_WINDOW:
        raise ValueError(f"{max(HORIZONS) + BETA_WINDOW} values are needed, got {values}")
    total = np.zeros(y.shape[1])
    for h in HORIZONS:
        before, last = slice(values - h - BETA_WINDOW, values - h), slice(values - h, values)
        xm = x[before] - x[before].mean(axis=0)
        ym = y[before] - y[before].mean(axis=0)
        sxx = (xm * xm).sum(axis=0) * np.ones(y.shape[1])
        with np.errstate(invalid="ignore", divide="ignore"):
            beta = (xm * ym).sum(axis=0) / sxx
            resid = ym - beta * xm
            s = np.sqrt((resid * resid).sum(axis=0) / (BETA_WINDOW - 2))
            z = (y[last].sum(axis=0) - beta * x[last].sum(axis=0)) / (s * np.sqrt(h))
        total += np.where((sxx > TINY) & (s > TINY), z, np.nan)
    return total / len(HORIZONS)


def _own_rows(m: Market, i: int) -> tuple[int, np.ndarray, np.ndarray]:
    """(first row of the window, log closes of the window, where stock and index both exist)."""
    lo = max(0, i - WINDOW + 1)
    block = m.logp[lo : i + 1]
    valid = np.isfinite(block) & np.isfinite(m.bench[lo : i + 1])[:, None]
    return lo, block, valid


def eligible_scores(m: Market, i: int, floor: float | None = None
                    ) -> tuple[np.ndarray, np.ndarray]:
    """``(stocks, scores)`` at row i (= d): members on d with a close on d, 505 closes in the
    last 510 sessions, an as-traded close above the floor (where the market has one) and a score.
    """
    empty = np.zeros(0, dtype=int), np.zeros(0)
    if i + 1 < MIN_CLOSES:
        return empty
    lo, block, valid = _own_rows(m, i)
    ok = m.member[i] & valid[-1] & (valid.sum(axis=0) >= MIN_CLOSES)
    if m.raw is not None:
        with np.errstate(invalid="ignore"):
            ok &= m.raw[i] > (SCORE["min_close_raw"] if floor is None else floor)
    if m.quiet is not None:
        ok &= ~m.quiet[i]
    cols = np.flatnonzero(ok)
    if not len(cols):
        return empty
    score = np.full(len(cols), np.nan)
    full = valid[-MIN_CLOSES:][:, cols].all(axis=0)
    if full.any():
        y = np.diff(block[-MIN_CLOSES:][:, cols[full]], axis=0)
        x = np.diff(m.bench[i - MIN_CLOSES + 1 : i + 1])[:, None]
        score[full] = own_move(y, x)
    index = m.bench[lo : i + 1]
    for k in np.flatnonzero(~full):
        rows = np.flatnonzero(valid[:, cols[k]])[-MIN_CLOSES:]
        score[k] = own_move(np.diff(block[rows, cols[k]])[:, None],
                            np.diff(index[rows])[:, None])[0]
    keep = np.isfinite(score)
    return cols[keep], np.round(score[keep], 12)


def by_score(m: Market, cols: np.ndarray, score: np.ndarray) -> list[int]:
    """``cols`` from best to worst; ties by ticker."""
    return cols[np.lexsort((m.names[cols], -score))].tolist()


def trailing_return(m: Market, i: int, cols: np.ndarray, lookback: int, skip: int,
                    carried: bool = True) -> np.ndarray:
    """P(d - skip) / P(d - lookback) - 1; ``carried``: the last close on or before each of the
    two sessions (gaps of up to 5 sessions), else NaN where a close is missing there."""
    table = m.filled if carried else m.logp
    if i < lookback:
        return np.full(len(cols), np.nan)
    with np.errstate(invalid="ignore", over="ignore"):
        return np.expm1(table[i - skip, cols] - table[i - lookback, cols])


def holding_beta(m: Market, i: int, cols) -> float:
    """The forecast beta of a book that holds ``cols`` equally: the mean over the names of
    own_weight * b + (1 - own_weight), b the slope of the stock on the index over its last 252
    own-row values to d. NaN without holdings; a name without 253 closes in the window counts
    with b = 1."""
    if not len(cols):
        return float("nan")
    lo, block, valid = _own_rows(m, i)
    index = m.bench[lo : i + 1]
    need = int(BETA["window"]) + 1
    slopes = []
    for c in cols:
        rows = np.flatnonzero(valid[:, c])[-need:]
        b = 1.0
        if len(rows) == need:
            y, x = np.diff(block[rows, c]), np.diff(index[rows])
            xm = x - x.mean()
            sxx = float(xm @ xm)
            if sxx > TINY:
                b = float(xm @ (y - y.mean())) / sxx
        slopes.append(b)
    w = float(BETA["own_weight"])
    return float(np.mean([w * b + (1.0 - w) for b in slopes]))


# ----------------------------------------------------------------------------------- the lists
def renew(held: list[int], ranked: list[int], n: int, watch: int) -> list[int]:
    """One decision: a held name stays while it is ranked within ``watch``; the free places up to
    ``n`` go to the best-ranked names that are not held (``momentum_rotation.select_holdings``
    with ``buffer = watch / n``)."""
    position = {c: k for k, c in enumerate(ranked, start=1)}
    keep = sorted((c for c in held if position.get(c, watch + 1) <= watch),
                  key=position.__getitem__)[:n]
    kept = set(keep)
    for c in ranked:
        if len(keep) >= n:
            break
        if c not in kept:
            keep.append(c)
    return keep


@dataclass
class Decision:
    row: int
    eligible: int
    ranked: list[int]
    held: list[int]
    forecast_beta: float


def walk(m: Market, session: int, first_fill, *, kind: str = "board", n: int | None = None,
         watch: int | None = None, floor: float | None = None) -> Iterator[Decision]:
    """The decisions of one book that fills on ``session``.

    ``kind``: "board" (the rule: ranked by the score, kept within ``watch``) or "plain" (ranked
    by P(d-21)/P(d-252) - 1 among the same eligible names, no band)."""
    if kind == "board":
        n = int(LISTS["held"]) if n is None else n
        watch = int(LISTS["watch"]) if watch is None else watch
    elif kind == "plain":
        n = int(PLAIN["held"]) if n is None else n
        watch = n
    else:
        raise ValueError(f"kind must be board or plain, got {kind!r}")
    held: list[int] = []
    for i in schedule(m.days, session, m.next_session, first_fill):
        cols, score = eligible_scores(m, i, floor)
        if kind == "plain":
            score = np.round(trailing_return(m, i, cols, int(PLAIN["lookback"]),
                                             int(PLAIN["skip"])), 12)
            cols, score = cols[np.isfinite(score)], score[np.isfinite(score)]
        ranked = by_score(m, cols, score)
        held = renew(held, ranked, n, watch)
        yield Decision(i, len(cols), ranked, list(held), holding_beta(m, i, held))


def frame_of(m: Market, rows: list[tuple[int, dict[int, float]]]) -> pd.DataFrame:
    """Weights frame on all instruments of the panel from ``(row, {stock: weight})``."""
    values = np.zeros((len(rows), len(m.instruments)))
    for r, (_, target) in enumerate(rows):
        for c, w in target.items():
            values[r, c] = w
    index = m.days[[i for i, _ in rows]] if rows else pd.DatetimeIndex([], name=m.days.name)
    return pd.DataFrame(values, index=index, columns=m.instruments)


def book(m: Market, session: int, first_fill, *, kind: str = "board", n: int | None = None,
         watch: int | None = None, floor: float | None = None
         ) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(weights, decisions)`` of one book: every held name at 1/n at each decision (fewer than
    n eligible names: the rest stays in T-bills). ``decisions``: per decision date the fill day
    (the next row of the panel), the number of eligible names, the held names, the watch list
    and the forecast beta."""
    rows, notes = [], []
    size = None
    for one in walk(m, session, first_fill, kind=kind, n=n, watch=watch, floor=floor):
        size = size or (int(LISTS["held"] if kind == "board" else PLAIN["held"])
                        if n is None else n)
        rows.append((one.row, {int(m.column[c]): 1.0 / size for c in one.held}))
        notes.append({"date": m.days[one.row],
                      "fill": m.days[one.row + 1] if one.row + 1 < len(m.days) else pd.NaT,
                      "eligible": one.eligible,
                      "held": ",".join(m.names[one.held]),
                      "watch": ",".join(m.names[one.ranked[: int(LISTS["watch"])]])
                      if kind == "board" else "",
                      "forecast_beta": one.forecast_beta})
    decisions = pd.DataFrame(notes, columns=["date", "fill", "eligible", "held", "watch",
                                             "forecast_beta"]).set_index("date")
    return frame_of(m, rows), decisions


def equal_weights(m: Market, first_fill, floor: float | None = None) -> pd.DataFrame:
    """Comparison 5: all eligible names at equal weight, reset on session 1."""
    rows = []
    for i in schedule(m.days, 1, m.next_session, first_fill):
        cols, _ = eligible_scores(m, i, floor)
        rows.append((i, {int(m.column[c]): 1.0 / len(cols) for c in cols}))
    return frame_of(m, rows)


def index_weights(m: Market, first_fill, exposure: float = 1.0) -> pd.DataFrame:
    """Comparisons 1 and 2: ``exposure`` in the index fund, reset on session 1 (the rest in
    T-bills; above 1 the engine charges the financing)."""
    if m.bench_column is None:
        raise ValueError("the market has no index fund")
    if not np.isfinite(exposure) or exposure <= 0:
        raise ValueError(f"exposure must be a positive number, got {exposure!r}")
    return frame_of(m, [(i, {m.bench_column: float(exposure)})
                        for i in schedule(m.days, 1, m.next_session, first_fill)])


def parent_weights(m: Market, first_fill) -> pd.DataFrame:
    """Comparison 4, the frozen parent (config/paper.yaml, book mom_rot_ndx100 version 1): on
    the session before the last session of a month, the five members with the highest
    P(d-21)/P(d-126) - 1 (closes on exactly those sessions), equal weight; filled at the month's
    last close. Its own eligibility: member with that return. Starts with the month end before
    ``first_fill``, so that it is invested from the first day of the window."""
    first = fill_rows(m.days, 1, m.next_session, first_fill)
    if not first:
        return frame_of(m, [])
    following, _ = fill_sessions(m.days, m.next_session)
    n = int(PARENT["held"])
    rows = []
    for i in range(len(m.days)):
        fill = following[i]
        if fill < m.days[first[0]] or (fill.year, fill.month) != (m.days[i].year, m.days[i].month):
            continue
        after = m.next_session(fill)
        if (after.year, after.month) == (fill.year, fill.month):
            continue                         # the fill day is not the last session of its month
        cols = np.flatnonzero(m.member[i])
        score = trailing_return(m, i, cols, int(PARENT["lookback"]), int(PARENT["skip"]),
                                carried=False)
        keep = np.isfinite(score)
        best = by_score(m, cols[keep], score[keep])[:n]
        rows.append((i, {int(m.column[c]): 1.0 / n for c in best}))
    return frame_of(m, rows)


# ------------------------------------------------------------------------ signals for the bench
def signal(panel, *, book_kind: str = "board", session: int = 1, first_fill, bench: str | None,
           exposure: float = 1.0, next_session: NextSession = nyse_next) -> pd.DataFrame:
    """The weights of one book on a panel of ``data.fetch_us`` (for the engine and the probe).

    ``book_kind``: board, plain, parent, equal or index."""
    m = market_of(panel, bench, next_session)
    if book_kind in ("board", "plain"):
        return book(m, session, first_fill, kind=book_kind)[0]
    if book_kind == "parent":
        return parent_weights(m, first_fill)
    if book_kind == "equal":
        return equal_weights(m, first_fill)
    if book_kind == "index":
        return index_weights(m, first_fill, exposure)
    raise ValueError(f"unknown book {book_kind!r}")
