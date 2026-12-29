# ruff: noqa: E501
"""Plan `cr_new_perp_short`: the market in memory, who is a case, the ten, the same coin four weeks later, old coins on a like day.

Times: hour row r ends at t0 + (r + 1) hours; 5-minute bar j ends at t0 + (j + 1) x 5 minutes; day k begins at t0 + k days. A decision at 00:00 of day k is filled at the
close of hour row 24k (01:00) and left at the close of row 24k + 168. "Traded" means volume above zero. Nothing later than 00:00 of the decision decides about a case or its ten.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
PLAN = "cr_new_perp_short"
CFG = yaml.safe_load((ROOT / f"config/research/{PLAN}.yaml").read_text())
HOLD, FILL = CFG["case"]["hold_hours"], CFG["case"]["fill_hours_after"]
LEAST_USD, WITHIN = CFG["case"]["least_usd_first_full_day"], CFG["case"]["full_day_at_most_after_days"]
TEN, MEDIAN_DAYS, LEAST_DAYS = CFG["hedge"]["coins"], CFG["hedge"]["median_days"], CFG["hedge"]["least_days"]
THREE = CFG["hole"]["of_the_ten_missing"]
FIVE_DAYS = 24 * CFG["end_without_trade_days"]
LATER, OLD = CFG["comparison"]["same_coin_days_later"], CFG["comparison"]["old_coin"]
DAY = pd.Timedelta(days=1)
assert FILL == 1 and HOLD == 168 and OLD["both_sides"] and OLD["traded_hours"] == 24, "the program is written for these"


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def not_a_coin() -> set[str]:
    return set(yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())["identity"]["not_a_coin"])


@dataclass
class Period:
    """`first`, `last`: days of decision; `end`: last day whose prices count (its 24:00 included); `tables`: first day of the tables."""
    name: str
    first: str
    last: str
    end: str
    tables: str


def period(name: str) -> Period:
    """The exit lies at 01:00 seven days after the decision and must not lie after 24:00 of the last day."""
    a, b = CFG["periods"]["development" if name == "dev" else "locked"]
    last = pd.Timestamp(b) + DAY - pd.Timedelta(hours=HOLD + FILL)
    return Period(name, a, f"{last.normalize():%Y-%m-%d}", b, f"{pd.Timestamp(a) - pd.Timedelta(days=61):%Y-%m-%d}")


class Market:
    """Hourly tables, row x contract; contracts in the order of the alphabet; a price is nan where nothing traded.

    `age0`: days with trades before the tables begin; `first`: end of the first hour with a trade ever; `known`: a spot month before the first month of the perpetual;
    `candidate`: in names.csv; `five_`: contract -> list of (first bar, close, high, gap); `stamp`: whether a funding stamp lies in that hour; `no_file(i, a, b)`: a funding file is missing."""

    def __init__(self, t0, symbols, close, high, quote, funding, *, age0=None, first=None, candidate=None, known=None, late=None, windows=None, stamp=None, no_file=None, book=None, real: str = ""):
        self.t0, self.symbols = pd.Timestamp(t0), list(symbols)
        assert self.symbols == sorted(self.symbols), "contracts must stand in the order of the alphabet: ties are broken by it"
        self.close, self.high, self.quote, self.funding = close, high, quote, funding
        self.real, self.allowed = real, False                                                  # 'dev' or 'read': prices of the archive; outcomes only after `report.Run` has asked the gate
        self.T, self.N = close.shape
        self.K = self.T // 24
        self.traded = np.isfinite(close)
        self.btc = self.symbols.index("BTCUSDT")
        n = self.N
        self.age0 = np.zeros(n, int) if age0 is None else np.asarray(age0, int)
        rows = np.where(self.traded.any(axis=0), self.traded.argmax(axis=0), self.T)
        self.first = pd.DatetimeIndex([self.t0 + pd.Timedelta(hours=int(r) + 1) for r in rows]) if first is None else pd.DatetimeIndex(first)
        self.candidate = np.zeros(n, bool) if candidate is None else np.asarray(candidate, bool)
        self.known = np.zeros(n, bool) if known is None else np.asarray(known, bool)
        self.late = np.zeros(n, bool) if late is None else np.asarray(late, bool)              # first seen in December 2025 or later
        self.windows, self.stamp, self.no_file = windows or {}, stamp, no_file
        self.book = book or (lambda i, r, side: np.nan)
        self._rows: dict[int, np.ndarray] = {}
        self._days()

    def _days(self) -> None:
        K, N = self.K, self.N
        t = self.traded[: 24 * K].reshape(K, 24, N)
        self.usd = np.where(self.traded[: 24 * K], self.quote[: 24 * K], 0.0).reshape(K, 24, N).sum(axis=1, dtype=np.float64)
        n = t.sum(axis=1)
        self.any, self.full = n > 0, n == 24
        self.age = self.age0 + np.cumsum(self.any, axis=0)                                     # days with trades up to and with day k
        at = 23 - t[:, ::-1].argmax(axis=1)                                                    # last traded hour of the day
        c = np.take_along_axis(self.close[: 24 * K].reshape(K, 24, N), at[:, None, :], axis=1)[:, 0]
        self.day_close = np.where(self.any, c, np.nan)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.move = np.vstack([np.full((1, N), np.nan), self.day_close[1:] / self.day_close[:-1] - 1])

    # ---------------------------------------------------------------- prices
    def rows(self, i: int) -> np.ndarray:
        if i not in self._rows:
            self._rows[i] = np.flatnonzero(self.traded[:, i])
        return self._rows[i]

    def last(self, i: int, r) -> np.ndarray:
        """Close of the last hour with a trade up to row r (nan before the first one)."""
        x = self.rows(i)
        at = np.searchsorted(x, r, "right") - 1
        return np.where(at >= 0, self.close[x[np.maximum(at, 0)], i], np.nan) if len(x) else np.full(np.shape(r), np.nan)

    def next_row(self, i: int, r: int) -> int | None:
        """First row from r on in which the contract trades."""
        x = self.rows(i)
        at = np.searchsorted(x, r)
        return int(x[at]) if at < len(x) else None

    def five(self, i: int, a: int, b: int) -> np.ndarray:
        """Close, high and gap of the 5-minute bars a to b - 1; nan where nothing traded or nothing is kept."""
        out = np.full((3, max(b - a, 0)), np.nan)
        for s, *x in self.windows.get(i, ()):
            u, v = max(a, s), min(b, s + len(x[0]))
            if u < v:
                for q, y in enumerate(x):
                    out[q, u - a : v - a] = y[u - s : v - s]
        return out

    # ---------------------------------------------------------------- names and days
    def day(self, k: int) -> pd.Timestamp:
        return self.t0 + k * DAY

    def k(self, day) -> int:
        return int((pd.Timestamp(day) - self.t0) / DAY)

    def hole(self, ten: np.ndarray, a: int, b: int) -> np.ndarray:
        """Rows a to b - 1: no trade in Bitcoin, or in three or more of the ten."""
        return ~self.traded[a:b, self.btc] | ((~self.traded[a:b][:, ten]).sum(axis=1) >= THREE)


# ------------------------------------------------------------------ the ten

def the_ten(M: Market, k: int, i: int) -> np.ndarray:
    """The ten contracts with the largest median dollars of the 30 days that end at 00:00 of day k; traded on each, 60 days with trades, not contract i."""
    if k < MEDIAN_DAYS:
        raise ValueError("the tables begin too late for the ten")
    ok = M.any[k - MEDIAN_DAYS : k].all(axis=0) & (M.age[k - 1] >= LEAST_DAYS)
    ok[i] = False
    at = np.flatnonzero(ok)
    med = np.median(M.usd[k - MEDIAN_DAYS : k][:, at], axis=0)
    ten = at[np.argsort(-med, kind="stable")[:TEN]]
    if len(ten) < TEN:
        raise ValueError(f"only {len(ten)} contracts for the ten on {M.day(k).date()}")
    return ten


def can_fill(M: Market, i: int, k: int, ten: np.ndarray) -> str:
    """'' if the contract trades in the hour of the fill; 'hole' if nobody does (the last price stands); 'none' if it alone is silent: no order can be filled."""
    r = 24 * k
    return "" if M.traded[r, i] else "hole" if M.hole(ten, r, r + 1)[0] else "none"


# ------------------------------------------------------------------ cases and comparisons

@dataclass
class Case:
    i: int
    k: int                                                                                     # day of the decision, the day after the first full day
    usd: float                                                                                 # dollars of the first full day
    move: float
    ten: np.ndarray
    fill: str = ""


@dataclass
class Found:
    cases: list[Case]
    later: dict[int, Case] = field(default_factory=dict)                                       # number of the case -> the same coin four weeks later
    like: dict[int, Case] = field(default_factory=dict)                                        # number of the case -> an old coin on a like day
    left: list[tuple[str, str, str]] = field(default_factory=list)                             # contract, day, why it is no case or has no comparison
    out: list[tuple[str, str, str]] = field(default_factory=list)                              # names of the list that are no case


def first_full_day(M: Market, i: int) -> tuple[int | None, str]:
    """The first day with a trade in each of its 24 hours, at most three days after the first bar."""
    begin = M.first[i] - pd.Timedelta(hours=1)
    if begin < M.t0:
        return None, "first bar before the tables"
    d = M.k(begin.normalize())
    for k in range(d if begin == begin.normalize() else d + 1, min(d + WITHIN + 1, M.K)):
        if M.full[k, i]:
            return k, ""
    return None, "no full day within three days"


def find_cases(M: Market, P: Period) -> Found:
    a, b = M.k(P.first), M.k(P.last)
    got, out = [], []
    for i in np.flatnonzero(M.candidate):
        if M.first[i] > M.t0 + M.T * pd.Timedelta(hours=1) or not len(M.rows(i)):
            continue
        d, why = first_full_day(M, i)
        if d is not None and not a <= d + 1 <= b:
            why = "decision outside the period"
        elif d is not None and M.usd[d, i] < LEAST_USD:
            why = "below 10 million dollars"
        if why:
            out.append((M.symbols[i], f"{M.first[i]:%Y-%m-%d}", why))
            continue
        got.append((d + 1, i, d))
    F = Found([], out=out)
    for k, i, d in sorted(got):
        ten = the_ten(M, k, i)
        F.cases.append(Case(int(i), int(k), float(M.usd[d, i]), float(M.move[d, i]), ten, can_fill(M, i, k, ten)))
    return F


def compare_later(M: Market, F: Found, P: Period) -> None:
    """The same coin, decision 28 days on, ten chosen anew; the seven days must end inside the period."""
    b = M.k(P.last)
    for n, c in enumerate(F.cases):
        k = c.k + LATER
        if k > b:
            F.left.append((M.symbols[c.i], str(M.day(c.k).date()), "four weeks later: ends after the period"))
            continue
        ten = the_ten(M, k, c.i)
        how = can_fill(M, c.i, k, ten)
        if how == "none" or not M.any[c.k : k, c.i].any():
            F.left.append((M.symbols[c.i], str(M.day(c.k).date()), "four weeks later: no trade at the fill"))
            continue
        F.later[n] = Case(c.i, k, float(M.usd[k - 1, c.i]), float(M.move[k - 1, c.i]), ten, how)


def compare_like(M: Market, F: Found, P: Period, pool: np.ndarray | None = None) -> None:
    """For each case, in order of decision and symbol, the nearest free day of an old coin."""
    a, b = M.k(P.first) - 1, M.k(P.last) - 1                                                   # the day that stands for the first full day
    taken = np.zeros((M.K, M.N), bool)
    can = M.full & (M.age >= OLD["least_days"]) & np.isfinite(M.move)
    if pool is not None:
        can &= pool
    with np.errstate(divide="ignore"):
        size = np.where(M.usd > 0, np.log2(M.usd), np.nan)
    for n, c in enumerate(F.cases):
        d = c.k - 1
        s, e = max(d - OLD["days_away"], a, 0), min(d + OLD["days_away"], b, M.K - 1) + 1
        found = False
        if np.isfinite(c.move) and s < e:
            with np.errstate(invalid="ignore"):
                x, y = np.abs(size[s:e] - np.log2(c.usd)), np.abs(M.move[s:e] - c.move)
                ok = can[s:e] & ~taken[s:e] & (x <= np.log2(OLD["volume_factor"]) + 1e-12) & (y <= OLD["move_points"] + 1e-12)
            ok[:, c.i] = False
            if ok.any():
                far = np.where(ok, x + y / OLD["move_points"], np.inf)
                q, i = np.unravel_index(int(np.argmin(far)), far.shape)                        # the first one: earlier day, then symbol
                k = int(q + s + 1)
                taken[k - 1, i] = True
                ten = the_ten(M, k, i)
                how = can_fill(M, i, k, ten)
                found = True
                if how == "none":
                    F.left.append((M.symbols[c.i], str(M.day(c.k).date()), f"like day: {M.symbols[i]} has no trade at the fill"))
                else:
                    F.like[n] = Case(int(i), k, float(M.usd[k - 1, i]), float(M.move[k - 1, i]), ten, how)
        if not found:
            F.left.append((M.symbols[c.i], str(M.day(c.k).date()), "like day: none"))


def find(M: Market, P: Period) -> Found:
    F = find_cases(M, P)
    compare_later(M, F, P)
    compare_like(M, F, P)
    return F

