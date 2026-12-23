"""The frozen rule of ath_trend (docs/research/next-level/prereg/ath_trend.md).

All of it works on a :class:`Market` of day x instrument arrays, so that the US panel and each
foreign country run the same code. Timing: everything dated t uses data through the close of t;
an order decided at t is filled on the next row (close, or open in the registered open-fill row).

* :func:`prepare`  true range, 42-session ATR, running high, eligibility, signal, 12-1 return
* :func:`stop_exit`  the first close below the ratcheting stop that starts on a signal day
* :func:`walk`  the slot book, through the day loop of ``bench.events`` with the entries made on
  the day (the engine has no rule "a stock that is held is not bought again", and here the next
  signal depends on what is held); it gives the orders taken, which ``bench.events.run_events``
  then runs again with a registry row
* :func:`no_slot_states`, :func:`simulate_targets`  the rule without slots (monthly), and the
  monthly comparison books where the bench engine cannot be used (foreign calendars)
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from bench import engine, events
from tests_learned_weights_v2.rule import carry, from_delisted_set  # rule R1, imported

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "ath_trend.yaml").read_text())
BENCH = CONFIG["bench"]
SLOTS = int(CONFIG["book"]["slots"])
SIGNAL = CONFIG["signal"]


@dataclass
class Market:
    """Day x instrument arrays on one calendar. ``close``: total-return level; ``high``, ``low``,
    ``open`` on the same basis; ``raw``: close as traded (None: no price floor); ``member``:
    index member of the day and first share class; ``carried``: columns under rule R1."""

    days: pd.DatetimeIndex
    names: list
    close: np.ndarray
    high: np.ndarray
    low: np.ndarray
    open: np.ndarray
    raw: np.ndarray | None
    member: np.ndarray
    carried: np.ndarray


@dataclass
class Prep:
    market: Market
    has: np.ndarray        # a close of the day itself
    counts: np.ndarray     # closes through the day (short holes carried by R1 count)
    atr_rel: np.ndarray    # ATR(t) / P(t)
    top: np.ndarray        # A(t): highest close through t
    eligible: np.ndarray   # member, close, price floor, history
    drawable: np.ndarray   # eligible and a stop can be set (ATR present): the placebo's pool
    signal: np.ndarray     # drawable and P(t) >= A(t-1)
    mom: np.ndarray        # P(t-21) / P(t-252) - 1


def fund(columns, name: str = BENCH) -> str:
    """The index fund's column (``SYN`` + name on made-up data)."""
    for label in (name, f"SYN{name}"):
        if label in columns:
            return label
    raise KeyError(f"no column for {name}")


def us_market(panel) -> Market:
    """The S&P 500 market of a guard panel (``data.fetch``): every column of ``panel.prices``,
    the index fund included (never a member), so that positions index the panel's columns."""
    cols = panel.prices.columns
    frame = lambda key: panel.extra[key].reindex(  # noqa: E731
        index=panel.prices.index, columns=cols).to_numpy(float)
    member = panel.extra["member"].reindex(index=panel.prices.index, columns=cols,
                                           fill_value=False).astype(bool)
    return Market(days=panel.prices.index, names=list(cols), close=panel.prices.to_numpy(float),
                  high=frame("high"), low=frame("low"), open=frame("open"),
                  raw=frame("close_raw"),
                  member=member.to_numpy(bool), carried=from_delisted_set(cols))


def _shift(table: np.ndarray, k: int, fill=np.nan) -> np.ndarray:
    out = np.full(table.shape, fill, dtype=table.dtype if fill is not np.nan else float)
    if k < len(table):
        out[k:] = table[: len(table) - k]
    return out


def prepare(market: Market, *, min_closes: int = SIGNAL["min_closes"],
            min_raw: float | None = SIGNAL["min_close_raw"], window: int = SIGNAL["atr_window"],
            atr_min: int = SIGNAL["atr_min"], back: int = CONFIG["r1_max_sessions_back"],
            lookback: int = SIGNAL["momentum"]["lookback"],
            skip: int = SIGNAL["momentum"]["skip"]) -> Prep:
    """Everything the rule reads, each row from data through that row only."""
    p = market.close
    has = np.isfinite(p) & (p > 0)
    p = np.where(has, p, np.nan)
    (level,), carried = carry(p, (), market.carried, back)
    counts = np.cumsum(has | carried, axis=0)
    at = np.arange(len(p))[:, None]
    last = np.maximum.accumulate(np.where(has, at, -1), axis=0)
    filled = np.where(last >= 0, np.take_along_axis(p, np.maximum(last, 0), axis=0), np.nan)
    prev = _shift(filled, 1)
    with np.errstate(invalid="ignore", divide="ignore"):
        tr = np.maximum(market.high, prev) - np.minimum(market.low, prev)
        valid = has & np.isfinite(tr)
        total = np.cumsum(np.where(valid, tr, 0.0), axis=0)
        number = np.cumsum(valid, axis=0)
        total = total - _shift(total, window, 0.0)
        number = number - _shift(number, window, 0)
        atr = np.where(number >= atr_min, total / np.maximum(number, 1), np.nan)
        atr_rel = np.where(has, atr / p, np.nan)
        top = np.fmax.accumulate(p, axis=0)
        mom = _shift(level, skip) / _shift(level, lookback) - 1.0
        new_high = p >= _shift(top, 1)
    floor = np.ones(p.shape, bool) if market.raw is None or min_raw is None \
        else np.nan_to_num(market.raw, nan=0.0) > min_raw
    eligible = market.member & has & floor & (counts >= min_closes)
    drawable = eligible & np.isfinite(atr_rel)
    return Prep(market=market, has=has, counts=counts, atr_rel=atr_rel, top=top,
                eligible=eligible, drawable=drawable, signal=drawable & new_high, mom=mom)


def stop_path(prep: Prep, j: int, s: int, m: float, since_draw: bool = False) -> np.ndarray:
    """S(t) for t = s .. end of a stop started on day ``s``: max over s..t of
    A(u) x (1 - ATR(u) / P(u)) ^ m. ``since_draw``: the highest close since ``s`` in place of A
    (the placebo; the same thing when ``s`` is a signal day)."""
    p = prep.market.close[s:, j]
    high = np.fmax.accumulate(np.where(prep.has[s:, j], p, np.nan)) if since_draw \
        else prep.top[s:, j]
    with np.errstate(invalid="ignore"):
        level = high * np.clip(1.0 - prep.atr_rel[s:, j], 0.0, None) ** m
    return np.fmax.accumulate(level)


def stop_exit(prep: Prep, j: int, s: int, m: float, since_draw: bool = False
              ) -> tuple[int | None, float]:
    """(the first day after ``s`` whose close is below the stop, or None; the stop of day s)."""
    stop = stop_path(prep, j, s, m, since_draw)
    with np.errstate(invalid="ignore"):
        breach = prep.has[s:, j] & (prep.market.close[s:, j] < stop)
    breach[0] = False
    hit = np.flatnonzero(breach)
    return (int(s + hit[0]) if len(hit) else None), float(stop[0])


def priority_order(prep: Prep, t: int, cols) -> list[int]:
    """Several signals: the highest 12-1 return first (none: last), ties by ticker."""
    def key(j):
        value = prep.mom[t, j]
        return (0, -value, str(prep.market.names[j])) if np.isfinite(value) \
            else (1, 0.0, str(prep.market.names[j]))
    return sorted((int(j) for j in cols), key=key)


# ------------------------------------------------------------------------------- the slot book
class _RuleBook(events._Book):
    """The engine's book with the entries decided on the day: the signals of the row before
    (``mode="rule"``) or random eligible names (``mode="placebo"``), never a name that is held."""

    def configure(self, prep: Prep, m: float, slots: int, fill_open: bool, mode: str,
                  rng, quota) -> None:
        self.prep, self.m, self.slots, self.fill_open, self.mode = prep, m, slots, fill_open, mode
        self.rng, self.quota = rng, quota
        self.taken: list[dict] = []
        self.candidates = np.zeros(len(self.calendar), dtype=int)
        self.lapsed = 0
        self.at_close: set = set()

    def new_day(self, i: int, nav: float) -> None:
        super().new_day(i, nav)
        # held at the close of the signal day: a name sold today was still held when its new
        # signal came, so it is not bought back on the day of its sale
        self.at_close = {p.order.j for p in self.positions}

    def _order(self, j: int, t: int, rank: int):
        hit, first = stop_exit(self.prep, j, t, self.m, since_draw=self.mode == "placebo")
        leave = None if hit is None or hit + 1 >= len(self.calendar) else hit + 1
        name = self.names[j]
        order = events._Order(
            row=len(self.taken), oid=f"{name}|{self.calendar[self.i]:%Y%m%d}", symbol=name, j=j,
            sign=1, weight=1.0 / self.slots, priority=float(rank), signal=t,
            entry_date=self.calendar[self.i], entry=self.i, entry_open=self.fill_open,
            exit=leave, exit_open=self.fill_open, entry_price=np.nan, exit_price=np.nan,
            setup=str(name), reason="stop", bad="")
        return order, first, hit

    def entries(self, orders, at_open, max_gross, max_positions):
        if at_open != self.fill_open or self.i == 0:
            return
        t = self.i - 1
        held = {p.order.j for p in self.positions} | self.at_close
        if self.mode == "rule":
            found = [j for j in np.flatnonzero(self.prep.signal[t]) if j not in held]
            self.candidates[self.i] = len(found)
            found = priority_order(self.prep, t, found)
        else:
            want = min(self.slots - len(self.positions), int(self.quota[self.i]))
            pool = [j for j in np.flatnonzero(self.prep.drawable[t]) if j not in held]
            if want <= 0 or not pool:
                return
            pick = self.rng.choice(len(pool), size=min(want, len(pool)), replace=False)
            found = [int(pool[k]) for k in pick]
        for rank, j in enumerate(found):
            if len(self.positions) >= self.slots:
                self.lapsed += len(found) - rank
                break
            order, first, hit = self._order(j, t, rank)
            before = len(self.positions)
            super().entries([order], at_open, max_gross, max_positions)
            if len(self.positions) > before:
                self.taken.append({"order": order, "first_stop": first, "breach": hit})


@dataclass
class Walk:
    daily: pd.DataFrame       # the engine's daily columns, evaluation days
    trades: pd.DataFrame      # round trips (bench trade table)
    orders: pd.DataFrame      # the orders taken, in the form ``bench.events.run_events`` reads
    detail: pd.DataFrame      # per order: signal day, first stop, entry price, breach day
    candidates: pd.Series     # per fill day: signals of names not held
    lapsed: int               # signals that found no slot
    rejected: pd.DataFrame    # orders the engine refused (no price, no cash)


def walk(prep: Prep, m: float, *, rf: np.ndarray, bps, start: int, end: int,
         slots: int = SLOTS, max_gross: float = CONFIG["book"]["max_gross"], tbill: bool = True,
         fill_open: bool = False, mode: str = "rule", seed: int | None = None,
         quota: np.ndarray | None = None, delisting: dict | None = None,
         spread_day: float = 0.0) -> Walk:
    """The slot book from row 0 to ``end``; results count from ``start``.

    An entry is made at the fill of the row after the signal if, after that day's sales, fewer
    than ``slots`` positions are open and the positions (marked at the previous close) plus
    1/slots do not exceed the account. ``mode="placebo"``: on a day with ``quota`` signals of the
    rule's book, min(free slots, quota) names are drawn from the eligible ones not held.
    ``spread_day``: the engine's financing spread per day; it only matters for the overdraft of
    a few basis points that the cost of an entry into the last free cash can leave.
    """
    if mode not in ("rule", "placebo"):
        raise ValueError(mode)
    if mode == "placebo" and (seed is None or quota is None):
        raise ValueError("the placebo needs a seed and the rule's signals per day")
    market = prep.market
    names, days = list(market.names), market.days
    n = len(names)
    cost = np.full(n, float(bps)) if np.isscalar(bps) else np.asarray(bps, dtype=float)
    delist_day, delist_ret = engine.delisting_table(market.close, names, delisting)
    bars = {"open": market.open, "high": market.high, "low": market.low, "close": market.close}
    book = _RuleBook(days, names, market.close, bars, cost, "hold", start)
    book.configure(prep, m, slots, fill_open, mode,
                   None if seed is None else np.random.default_rng(seed), quota)
    cols, _, _ = events._walk(book, [], np.asarray(rf, dtype=float), np.zeros(n), spread_day, tbill,
                              delist_day, delist_ret, max_gross, slots, end)
    window = days[start : end + 1]
    daily = pd.DataFrame(engine.finish_columns({k: v[start:] for k, v in cols.items()}),
                         index=window)
    side = "open" if fill_open else "close"
    rows, detail = [], []
    for one in book.taken:
        o = one["order"]
        rows.append({"id": o.oid, "symbol": o.symbol, "side": "long", "weight": o.weight,
                     "priority": o.priority, "signal_date": days[o.signal],
                     "entry_date": days[o.entry], "entry_at": side, "exit_at": side,
                     "exit_date": pd.NaT if o.exit is None else days[o.exit],
                     "setup": o.setup, "exit_reason": "stop"})
        price = (market.open if fill_open else market.close)[o.entry, o.j]
        detail.append({"id": o.oid, "symbol": o.symbol, "signal_date": days[o.signal],
                       "entry_date": days[o.entry], "entry_price": float(price),
                       "first_stop": one["first_stop"],
                       "breach_date": pd.NaT if one["breach"] is None else days[one["breach"]],
                       "raw_at_signal": np.nan if market.raw is None
                       else float(market.raw[o.signal, o.j])})
    columns = ["id", "symbol", "side", "weight", "priority", "signal_date", "entry_date",
               "entry_at", "exit_at", "exit_date", "setup", "exit_reason"]
    return Walk(
        daily=daily, trades=pd.DataFrame(book.trades, columns=events.TRADE_COLUMNS),
        orders=pd.DataFrame(rows, columns=columns),
        detail=pd.DataFrame(detail, columns=["id", "symbol", "signal_date", "entry_date",
                                             "entry_price", "first_stop", "breach_date",
                                             "raw_at_signal"]),
        candidates=pd.Series(book.candidates, index=days), lapsed=int(book.lapsed),
        rejected=pd.DataFrame(book.rejected, columns=["id", "symbol", "entry_date", "reason"]))


# ----------------------------------------------------------------- the rule without slots
def no_slot_states(prep: Prep, m: float) -> list[tuple[int, int, int | None]]:
    """Every (column, signal day, breach day or None) of the rule with no limit on positions:
    a stock is "between a signal and its stop" from the signal day to the day before the breach;
    the next signal counts only after the breach."""
    out = []
    for j in np.flatnonzero(prep.signal.any(axis=0)):
        days = np.flatnonzero(prep.signal[:, j])
        after = -1
        for s in days:
            if s <= after:
                continue
            hit, _ = stop_exit(prep, int(j), int(s), m)
            out.append((int(j), int(s), hit))
            if hit is None:
                break
            after = hit
    return out


def state_frame(prep: Prep, m: float) -> np.ndarray:
    """day x column: the stop level over the close while between a signal and its stop, else 0;
    on the breach day -1 (the sale is decided). For the probe and the tests."""
    out = np.zeros(prep.market.close.shape)
    for j, s, hit in no_slot_states(prep, m):
        last = len(out) if hit is None else hit
        stop = stop_path(prep, j, s, m)[: last - s]
        with np.errstate(invalid="ignore", divide="ignore"):
            out[s:last, j] = np.nan_to_num(stop / prep.market.close[s:last, j])
        if hit is not None:
            out[hit, j] = -1.0
    return out


def month_end_rows(days: pd.DatetimeIndex, full_calendar: pd.DatetimeIndex) -> np.ndarray:
    """Rows of ``days`` that are the last session of their month in the exchange's planned
    calendar (which a trader knows in advance, and which runs past the data)."""
    full = pd.DatetimeIndex(full_calendar).sort_values()
    last = pd.Series(full, index=full).groupby([full.year, full.month]).max().to_numpy()
    last = pd.DatetimeIndex(last)
    if len(full) and last[-1] == full[-1]:
        last = last[:-1]          # the calendar's own last month may be unfinished
    return np.flatnonzero(days.isin(last))


def equal_targets(prep: Prep, rows) -> dict[int, dict[int, float]]:
    """Month-end row -> {column: 1 / N} over all eligible members."""
    out = {}
    for t in rows:
        cols = np.flatnonzero(prep.eligible[t])
        if len(cols):
            out[int(t)] = dict.fromkeys(cols.tolist(), 1.0 / len(cols))
    return out


def momentum_targets(prep: Prep, rows, n: int) -> dict[int, dict[int, float]]:
    """Month-end row -> the ``n`` eligible members with the highest 12-1 return, 1 / n each."""
    out = {}
    for t in rows:
        cols = [j for j in np.flatnonzero(prep.eligible[t]) if np.isfinite(prep.mom[t, j])]
        best = priority_order(prep, int(t), cols)[:n]
        if best:
            out[int(t)] = dict.fromkeys(best, 1.0 / n)
    return out


def no_slot_targets(prep: Prep, m: float, rows, floor: int
                    ) -> tuple[dict[int, dict[int, float]], dict[int, list[int]]]:
    """(month-end row -> {column: 1 / max(floor, N)} over the stocks between a signal and its
    stop; breach row -> columns to sell at the next close)."""
    states = no_slot_states(prep, m)
    live = np.zeros(prep.market.close.shape, dtype=bool)
    sells: dict[int, list[int]] = {}
    for j, s, hit in states:
        live[s : len(live) if hit is None else hit, j] = True
        if hit is not None:
            sells.setdefault(hit, []).append(j)
    targets = {}
    for t in rows:
        cols = np.flatnonzero(live[t] & prep.has[t])
        if len(cols):
            targets[int(t)] = dict.fromkeys(cols.tolist(), 1.0 / max(floor, len(cols)))
    return targets, sells


def frame_of(targets: dict[int, dict[int, float]], market: Market) -> pd.DataFrame:
    """Targets as the weights frame of ``bench.engine.run_weights`` (decision date x name)."""
    out = pd.DataFrame(0.0, index=market.days[sorted(targets)], columns=market.names)
    for t, row in targets.items():
        out.loc[market.days[t], [market.names[j] for j in row]] = list(row.values())
    out.index.name = "date"
    return out


def simulate_targets(market: Market, targets: dict[int, dict[int, float]], *, rf: np.ndarray,
                     bps: float, start: int, end: int, sells: dict[int, list[int]] | None = None,
                     delisting: float | None = None) -> pd.DataFrame:
    """A weights book with partial trades, day by day (the bench engine resets every weight on a
    fill; here a sale of one name leaves the others alone).

    Decided at row t, filled at the close of t + 1: ``targets[t]`` resets every weight (a name
    without a close that day keeps its weight), ``sells[t]`` sells those names. Between fills
    the weights drift; the rest earns ``rf``. A held series that ends takes ``delisting`` on the
    day after its last close. Columns: pre (before cost), cost, turnover, exposure, n_pos, rf.
    """
    p = market.close
    n_days, n = p.shape
    has = np.isfinite(p)
    final = np.where(has.any(axis=0), n_days - 1 - np.argmax(has[::-1], axis=0), -1)
    w = np.zeros(n)
    mark = np.full(n, np.nan)
    out = {k: np.zeros(n_days) for k in ("pre", "cost", "turnover", "exposure", "n_pos")}
    sells = sells or {}
    pending: set = set()
    for i in range(end + 1):
        out["exposure"][i], out["n_pos"][i] = w.sum(), (w > 0).sum()
        r = np.zeros(n)
        held = np.flatnonzero(w > 0)
        for j in held:
            if has[i, j]:
                r[j] = p[i, j] / mark[j] - 1.0
            elif i == final[j] + 1:
                if delisting is None:
                    raise engine.MissingPrice(f"{market.names[j]} ends while held")
                r[j] = delisting
        gross = float(w @ r) + (1.0 - w.sum()) * rf[i]
        w = w * (1.0 + r) / (1.0 + gross)
        gone = [j for j in held if not has[i, j] and i == final[j] + 1]
        w[gone] = 0.0
        mark = np.where(has[i], p[i], mark)
        traded = 0.0
        due = set(sells.get(i - 1, ())) | pending
        if i - 1 in targets:
            want = np.zeros(n)
            for j, value in targets[i - 1].items():
                want[j] = value
            want[list(due)] = 0.0             # a stop decided the same day wins
            can = has[i]
            traded = float(np.abs(want[can] - w[can]).sum())
            w = np.where(can, want, w)
        else:
            for j in due:
                if has[i, j]:
                    traded += float(w[j])
                    w[j] = 0.0
        pending = {j for j in due if not has[i, j] and w[j] > 0}   # no close: the sale waits
        cost = traded * bps / 1e4
        out["pre"][i], out["cost"][i], out["turnover"][i] = gross, cost, traded
    frame = pd.DataFrame({k: v[start : end + 1] for k, v in out.items()},
                         index=market.days[start : end + 1])
    frame["rf"] = np.asarray(rf, dtype=float)[start : end + 1]
    frame["net"] = (1.0 + frame["pre"]) * (1.0 - frame["cost"]) - 1.0
    frame["net_2x"] = (1.0 + frame["pre"]) * (1.0 - 2.0 * frame["cost"]) - 1.0
    frame["excess"] = frame["net"] - frame["rf"]
    frame["excess_2x"] = frame["net_2x"] - frame["rf"]
    return frame


def at_exposure(ret: pd.Series, share: float, rf: pd.Series) -> pd.Series:
    """``ret`` held at the constant share ``share``, the rest in T-bills (total return)."""
    if ret.isna().any():
        raise ValueError("the comparison has no return on a day of the book")
    share = min(float(share), 1.0)
    return share * ret + (1.0 - share) * rf.reindex(ret.index)


# ----------------------------------------------------------------------------------- probe
def signal(panel, what: str = "signal", stop_atr: float = 10.0) -> pd.DataFrame:
    """For the look-ahead probe: what the rule decides at each close, as a date x name frame.
    ``signal``: 1 on a signal day; ``priority``: the 12-1 return on signal days; ``stop``: the
    stop over the close while between a signal and its stop (rule without slots), -1 on the day
    the sale is decided; ``eligible``: 1 where a member can be drawn or ranked."""
    market = us_market(panel)
    prep = prepare(market)
    if what == "signal":
        table = prep.signal.astype(float)
    elif what == "priority":
        table = np.where(prep.signal, np.nan_to_num(prep.mom), 0.0)
    elif what == "stop":
        table = state_frame(prep, stop_atr)
    elif what == "eligible":
        table = prep.drawable.astype(float)
    else:
        raise ValueError(what)
    out = pd.DataFrame(table, index=market.days, columns=market.names)
    out.index.name = "date"
    return out
