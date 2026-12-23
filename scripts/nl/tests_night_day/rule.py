"""The night_day rule and its two-fill simulator (pre-registration night_day, "Exact rule").

:class:`Market` holds date x name arrays. Prices are split-adjusted and NOT dividend-adjusted;
``g[t]`` is the factor by which a position held from the close of t-1 to the open of t gains from
a dividend or a distribution (1 without one). ``o_in``/``o_out``: price at which an opening order
buys / a held position is sold; ``c_in``/``c_out`` the same at the close; ``kc``: last price known
when the closing order is sent. The opening order knows the last close before the day.
``ended[t]``: the series has no price from t on, or the ticker is another company.

A day's return runs from the close of t-1 to the close of t. The cost of a purchase at a close is
booked with the night that follows it.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_mom_div import nyse_calendar

ROOT = Path(__file__).resolve().parents[3]
CONFIG = yaml.safe_load((ROOT / "config" / "research" / "night_day.yaml").read_text())
RANK = CONFIG["rank"]
FORMS = ("night", "session")
FIELDS = ("o_in", "o_out", "c_in", "c_out", "kc", "g", "sf", "ended")


@dataclass
class Market:
    days: pd.DatetimeIndex
    names: list[str]
    close: np.ndarray          # total-return closes, for the ranking only
    raw: np.ndarray            # as-traded closes, for the price floor only
    member: np.ndarray
    o_in: np.ndarray
    o_out: np.ndarray
    c_in: np.ndarray
    c_out: np.ndarray
    kc: np.ndarray
    g: np.ndarray
    sf: np.ndarray
    ended: np.ndarray

    def known_open(self, t: int) -> np.ndarray:
        """Last close before day t (what an opening order is sized on)."""
        return self._last_close[t]

    def __post_init__(self):
        last = pd.DataFrame(self.c_out).ffill().shift(1).to_numpy()
        self._last_close = last


def market_of(panel) -> Market:
    names = list(panel.extra["member"].columns)
    days = panel.prices.index
    x = {f: panel.extra[f].reindex(index=days, columns=names).to_numpy(
        dtype=bool if f == "ended" else float) for f in FIELDS}
    return Market(days=days, names=names, close=panel.prices[names].to_numpy(dtype=float),
                  raw=panel.extra["close_raw"].reindex(index=days, columns=names).to_numpy(float),
                  member=panel.extra["member"].to_numpy(dtype=bool), **x)


# --------------------------------------------------------------------------------- the lists
def fill_days(days: pd.DatetimeIndex) -> np.ndarray:
    """Positions of F, the last planned session of a month, in ``days``."""
    last = [nyse_calendar.last_session_of_month(d) for d in days]
    return np.flatnonzero(np.asarray(days == pd.DatetimeIndex(last)))


def ranked(m: Market, fill: int) -> list[int]:
    """Eligible names on d = fill - 1, best first; uses closes through d only."""
    d = fill - 1
    lo = d - RANK["window_sessions"] + 1
    if lo < 0:
        raise ValueError("not enough history to rank")
    scored = []
    for k in np.flatnonzero(m.member[d] & np.isfinite(m.close[d]) & ~m.ended[d]):
        own = m.close[lo : d + 1, k]
        own = own[np.isfinite(own)]
        if len(own) < RANK["closes"] or not m.raw[d, k] > RANK["min_close_raw"]:
            continue
        score = own[-1 - RANK["skip"]] / own[-1 - RANK["lookback"]] - 1.0
        scored.append((-score, m.names[k], int(k)))
    return [k for _, _, k in sorted(scored)]


def rankings(m: Market, start, end) -> dict[int, list[int]]:
    """F -> ranked eligible names, from the last F before ``start`` to ``end``."""
    fills = fill_days(m.days)
    first = m.days.searchsorted(pd.Timestamp(start))
    before = fills[fills < first]
    if not len(before):
        raise ValueError("no month end before the start")
    use = [f for f in fills if f >= before[-1] and m.days[f] <= pd.Timestamp(end)]
    return {int(f): ranked(m, int(f)) for f in use}


def top(lists: dict[int, list[int]], n: int) -> dict[int, tuple[list[int], int]]:
    return {f: (names[:n], n) for f, names in lists.items()}


def everyone(lists: dict) -> dict:
    return {f: (names, len(names)) for f, names in lists.items()}


def group(lists: dict, number: int, of: int) -> dict:
    out = {}
    for f, names in lists.items():
        part = [int(k) for k in np.array_split(np.asarray(names), of)[number]]
        out[f] = (part, len(part))
    return out


# ----------------------------------------------------------------------------- the simulator
@dataclass(frozen=True)
class Account:
    """Whole shares of a real account; cost of an order = max(min_ticket, rate x value)."""

    equity: float
    rate: float
    min_ticket: float
    rf: np.ndarray | None = None      # credited overnight where the form is in cash


def _shares(equity: float, slots: int, known, sf, whole: bool):
    s = equity / slots / known
    return np.floor(s / sf + 1e-9) * sf if whole else s


def simulate(m: Market, book: dict[int, tuple[list[int], int]], form: str, *,
             delist: float = CONFIG["delisting"]["headline"], account: Account | None = None,
             stop: int | None = None) -> tuple[pd.DataFrame, list]:
    """``book``: F -> (names, slots). Returns (days after the first F, orders).

    days: ``gross`` (before cost; no interest), ``traded`` (value of all fills / equity),
    ``ended`` (positions that met the end of their series), ``late`` (positions that had to wait
    for a price) and, for an account, ``net``. orders: (t, "open" | "close", name, shares)."""
    if form not in FORMS:
        raise ValueError(form)
    first = min(book)
    last = len(m.days) - 1 if stop is None else min(stop, len(m.days) - 1)
    k = np.array(sorted({i for names, _ in book.values() for i in names}), dtype=int)
    at = {name: j for j, name in enumerate(k)}
    o_in, o_out, c_in, c_out, kc, g, sf = (getattr(m, f)[:, k] for f in FIELDS[:-1])
    ended, before = m.ended[:, k], m._last_close[:, k]
    whole = account is not None
    equity = float(account.equity) if whole else 1.0
    shares, mark = np.zeros(len(k)), np.zeros(len(k))
    active, slots = np.zeros(len(k), bool), 1
    pending_value = pending_cost = 0.0
    sizing = equity
    rows, orders = [], []

    def fee(values: np.ndarray) -> float:
        v = values[values > 0]
        return float(np.maximum(account.min_ticket, account.rate * v).sum()) if whole else 0.0

    for t in range(first, last + 1):
        base, traded, cost, pnl = equity, pending_value, pending_cost, 0.0
        pending_value = pending_cost = 0.0
        n_ended = n_late = 0
        if t > first:
            if whole and account.rf is not None and form == "session":
                pnl += base * account.rf[t]
            held = shares > 0
            if held.any():                                       # carried through the night
                dead = held & ended[t]
                if dead.any():
                    pnl += float((shares * mark)[dead].sum()) * delist
                    n_ended = int(dead.sum())
                    shares[dead] = 0.0
                live = held & ~dead
                shares[live] *= g[t][live]
                out = live & np.isfinite(o_out[t])
                pnl += float((shares * (o_out[t] - mark / g[t]))[out].sum())
                value = np.where(out, shares / g[t] * o_out[t], 0.0)
                traded += float(value.sum())
                cost += fee(value)
                shares[out] = 0.0
                n_late = int((live & ~out).sum())
                mark[live & ~out] /= g[t][live & ~out]
            active &= ~ended[t]
            if form == "session":
                want = active & (shares == 0) & np.isfinite(before[t])
                size = np.zeros(len(k))
                size[want] = _shares(equity + pnl - cost, slots, before[t][want], sf[t][want],
                                     whole)
                orders += [(t, "open", int(k[j]), float(size[j])) for j in np.flatnonzero(want)]
                size[~np.isfinite(o_in[t])] = 0.0
                bought = size > 0
                value = np.where(bought, size * np.nan_to_num(o_in[t]), 0.0)
                traded += float(value.sum())
                cost += fee(value)
                shares[bought], mark[bought] = size[bought], o_in[t][bought]
            sizing = base + pnl - cost                           # known before the close
            held = shares > 0                                    # sold at the close
            out = held & np.isfinite(c_out[t])
            pnl += float((shares * (c_out[t] - mark))[out].sum())
            value = np.where(out, shares * np.nan_to_num(c_out[t]), 0.0)
            traded += float(value.sum())
            cost += fee(value)
            shares[out] = 0.0
            equity = base + pnl - cost
            rows.append((m.days[t], pnl / base, traded / base, equity / base - 1.0, n_ended,
                         n_late))
        if t in book:
            names, slots = book[t]
            active = np.zeros(len(k), bool)
            active[[at[i] for i in names]] = True
        if form == "night" and (t < last or stop is not None):
            want = active & (shares == 0) & ~ended[t] & np.isfinite(kc[t])
            size = np.zeros(len(k))
            size[want] = _shares(sizing, slots, kc[t][want], sf[t][want], whole)
            orders += [(t, "close", int(k[j]), float(size[j])) for j in np.flatnonzero(want)]
            size[~np.isfinite(c_in[t])] = 0.0
            bought = size > 0
            value = np.where(bought, size * np.nan_to_num(c_in[t]), 0.0)
            pending_value, pending_cost = float(value.sum()), fee(value)
            shares[bought], mark[bought] = size[bought], c_in[t][bought]
    frame = pd.DataFrame(rows, columns=["date", "gross", "traded", "net", "ended", "late"])
    return frame.set_index("date"), orders


def hold(m: Market, book: dict[int, tuple[list[int], int]], *,
         delist: float = CONFIG["delisting"]["headline"]) -> pd.DataFrame:
    """The same lists held all day: set to equal slots at the closing cross of F, drifting until
    the next F. ``cash``: share of equity not invested at the start of the day."""
    first, last = min(book), len(m.days) - 1
    k = np.array(sorted({i for names, _ in book.values() for i in names}), dtype=int)
    at = {name: j for j, name in enumerate(k)}
    c_in, c_out, kc, g = (getattr(m, f)[:, k] for f in ("c_in", "c_out", "kc", "g"))
    ended = m.ended[:, k]
    shares, mark = np.zeros(len(k)), np.ones(len(k))
    cash, pending, rows = 1.0, 0.0, []
    leaving = np.zeros(len(k), bool)
    for t in range(first, last + 1):
        if t > first:
            base = cash + float((shares * mark).sum())
            idle = cash / base
            traded, pending = pending, 0.0
            held = shares > 0
            dead = held & ended[t]
            cash += float((shares * mark)[dead].sum()) * (1.0 + delist)
            shares[dead] = 0.0
            live = held & ~dead
            shares[live] *= g[t][live]
            mark[live] /= g[t][live]
            seen = live & np.isfinite(c_out[t])
            mark[seen] = c_out[t][seen]
            late = leaving & seen
            if late.any():                       # wanted out earlier, no price then
                value = float((shares * mark)[late].sum())
                cash, pending = cash + value, pending + value
                shares[late] = 0.0
            leaving &= shares > 0
            now = cash + float((shares * mark).sum())
            rows.append((m.days[t], now / base - 1.0, traded / base, idle, int(dead.sum())))
        if t in book and t < last:
            names, slots = book[t]
            target = np.zeros(len(k))
            known = np.where(np.isfinite(kc[t]), kc[t], mark)
            size = cash + float((shares * known).sum())
            for i in names:
                j = at[i]
                if np.isfinite(kc[t][j]) and np.isfinite(c_in[t][j]) and not ended[t][j]:
                    target[j] = size / slots / kc[t][j]
            can = np.isfinite(c_out[t])
            leaving = (shares > 0) & (target == 0) & ~can
            step = np.where(can, target - shares, 0.0)
            value = step * np.nan_to_num(c_out[t])
            pending += float(np.abs(value).sum())
            cash -= float(value.sum())
            shares = shares + step
            mark[can] = c_out[t][can]
    frame = pd.DataFrame(rows, columns=["date", "gross", "traded", "cash", "ended"])
    return frame.set_index("date")
