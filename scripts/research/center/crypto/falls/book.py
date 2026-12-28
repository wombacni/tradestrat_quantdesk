# ruff: noqa: E501
"""Plan `cr_fall_goes_on`: from cases to money. Fills, stop, forced closing, pauses, the end of a contract, the stress line, costs, the 18 settings.

Money is a share of one setting's money; the main form is the mean of the 18. Interval m of a case runs from 01:00 of day k + m to 01:00 of the next day and is
dated k + m, the day of the decision. A fill belongs to the interval it lies in (the entry to the one it opens, an exit at 01:00 to the one it ends).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import yaml
from cases import CFG, HOLDS, OPEN_HOURS, ROOT, SETTINGS, Cases, Market

A, S, COST = CFG["account"], CFG["stop"], CFG["costs"]
SHARE, NUMBER = A["case_share"], CFG["matched"]["number"]
LEAST_BOOK, NO_SPREAD = 36000.0, COST["no_spread_estimate_bp"] * 1e-4
NEVER = 1 << 60
UNITS = [c for c in yaml.safe_load((ROOT / "config/token_swaps.yaml").read_text())["cases"] if c["market"] == "um"]


class PricesDiffer(RuntimeError):
    """The hourly and the 5-minute table disagree at a fill: the run stops (section 2)."""


@dataclass
class Out:
    """How a short ended: bar and price of the fill, reason, and when the five are sold."""
    j: int
    px: float
    why: str
    five_at: int                                                                 # bar at whose close the five are sold
    spread: int = 1                                                              # times the half-spread
    forced: bool = False
    opened_above: bool = False                                                   # the bar of the stop opened at or above it
    note: str = ""


class Book:
    def __init__(self, M: Market, C: Cases, stress: bool = False, hedge: str = "five"):
        self.M, self.C, self.stress, self.hedge = M, C, stress, hedge
        self.end = M.T * 12 - 1                                                  # last 5-minute bar of the tables
        self.hours = np.cumsum(M.valid)
        self.live = {}
        self.crash = np.flatnonzero(np.nan_to_num(C.hours(), nan=0.0) <= -CFG["stress"]["mean_coin_falls"]) if stress else np.zeros(0, int)
        self.outs, self.legs, self.paths, self.five5 = {}, {}, {}, {}
        self.missing: list[str] = []
        self.notes: list[str] = []

    # -------------------------------------------------------------- prices
    def rows(self, i: int) -> np.ndarray:
        if i not in self.live:
            self.live[i] = np.flatnonzero(self.M.traded[:, i])
        return self.live[i]

    def entry(self, i: int, k: int) -> float:
        return float(self.M.close[24 * k, i])

    def check(self, i: int, r: int) -> None:
        """At a fill at 01:00 the two tables must agree within 0.1%."""
        a, b = self.M.close[r, i], self.M.five(i, 12 * r + 11, 12 * r + 12)[2][0]
        if not np.isfinite(b):
            self.missing.append(f"{self.M.name(i)} {self.M.t0 + pd.Timedelta(hours=r + 1)}")
        elif abs(b / a - 1) > 1e-3:
            raise PricesDiffer(f"{self.M.name(i)} at {self.M.t0 + pd.Timedelta(hours=r + 1)}: the hourly and the 5-minute close differ by {b / a - 1:+.2%}")

    def next_close(self, i: int, j: int) -> tuple[float, int]:
        """Close of the first bar from j on that has trades, in this life; the hourly close where no 5-minute bars are kept; else the last price there was."""
        c = self.M.five(i, j, min(j + 289, self.end + 1))[2]
        at = np.flatnonzero(np.isfinite(c))
        rows = self.rows(i)
        q = rows[np.searchsorted(rows, j // 12)] if np.searchsorted(rows, j // 12) < len(rows) else None      # the first hour with a trade that ends after j
        if len(at) and (q is None or (j + at[0]) // 12 <= q):
            return float(c[at[0]]), j + int(at[0])
        if q is not None:
            return float(self.M.close[q, i]), 12 * int(q) + 11
        return float(self.M.close[rows[-1], i]), 12 * int(rows[-1]) + 11

    # -------------------------------------------------------------- the end of a short
    def path(self, i: int, k: int) -> dict:
        """Everything of the longest hold that does not depend on the hold: the bars and the first stop."""
        if (i, k) in self.paths:
            return self.paths[i, k]
        M, e, E = self.M, 288 * k + 11, self.entry(i, k)
        x = min(288 * (k + max(HOLDS)) + 11, self.end)
        o, hi, cl = M.five(i, e + 1, x + 1)
        level = E * (1 + S["at_rise"]) * (1 - 1e-12)
        with np.errstate(invalid="ignore"):
            at = np.flatnonzero(hi >= level)
        stop, high, above = (int(at[0]), float(hi[at[0]]), bool(o[at[0]] >= level)) if len(at) else (NEVER, np.nan, False)
        if M.high is not None:                                                   # a hole in the 5-minute bars hides a stop: the hour's high is used there
            n = len(hi) // 12
            gone = ~np.isfinite(hi[: 12 * n]).reshape(n, 12)
            for a in np.flatnonzero(gone.any(axis=1)):
                r, first = 24 * k + 1 + a, 12 * int(a) + int(np.argmax(gone[a]))
                if first >= stop:
                    break
                seen = np.nanmax(np.r_[hi[12 * a : 12 * a + 12], -np.inf])
                if M.traded[r, i] and M.high[r, i] >= level and M.high[r, i] > seen * (1 + 1e-6):
                    stop, high, above = first, float(M.high[r, i]), False
                    self.notes.append(f"stop from the hourly high (5-minute hole): {M.name(i)} {M.day(k).date()}")
                    break
        self.paths[i, k] = p = {"E": E, "e": e, "stop": stop + e + 1 if stop < NEVER else NEVER, "high": high, "above": above, "pause": self.pause(i, k)}
        return p

    def pause(self, i: int, k: int) -> dict | None:
        """The first hole of more than an hour while held (hours without a trade in Bitcoin are none), up to five days, and what comes after it."""
        M, rows = self.M, self.rows(i)
        rows = rows[rows >= 24 * k]
        last = 24 * (k + max(HOLDS))
        for p, q in zip(rows[:-1], rows[1:], strict=True):
            if p >= last:
                return None
            if self.hours[q] - self.hours[p] > 1:
                return {"from": int(p), "to": int(q), "col": i, "unit": False}
        nxt = M.after(i)
        if nxt >= 0 and rows[-1] < last and self.rows(nxt)[0] - rows[-1] <= OPEN_HOURS:
            return {"from": int(rows[-1]), "to": int(self.rows(nxt)[0]), "col": nxt, "unit": True}
        return None

    def out(self, i: int, k: int, h: int) -> Out:
        key = (i, k, h)
        if key not in self.outs:
            self.outs[key] = self._out(i, k, h)
        return self.outs[key]

    def _out(self, i: int, k: int, h: int) -> Out:
        M, p, rows = self.M, self.path(i, k), self.rows(i)
        E = p["E"]
        r = min(24 * (k + h), M.T - 1)                                           # the hour of the exit, or the last bar allowed
        x = 12 * r + 11
        ways: list[tuple[float, Out]] = []
        s = self.crash[(self.crash > 24 * k) & (self.crash <= r)]                # hours from the first one after the fill to that of the exit
        if len(s) and rows[-1] >= s[0] - 1:                                      # closed at the hourly close before it, so ahead of any stop within the hour
            s = int(s[0])
            ways.append((12 * s - 1 + 0.4, Out(12 * s - 1, float(M.last[s - 1, i]), "stress", 12 * s + 11)))
        pause = p["pause"]
        if pause is not None and pause["from"] < r:
            j0 = 12 * pause["to"]
            o = M.five(pause["col"], j0, j0 + 12)[0]
            at = np.flatnonzero(np.isfinite(o))
            j, px = (j0 + int(at[0]), float(o[at[0]])) if len(at) else (j0 + 11, float(M.close[pause["to"], pause["col"]]))
            before = float(M.close[pause["from"], i])
            if pause["unit"]:
                listed = any(u["coin"].split("/")[0] == M.symbols[i] and abs(pd.Timestamp(u["back"]) - (M.t0 + pd.Timedelta(hours=pause["to"] + 1))) < pd.Timedelta(days=1) for u in UNITS)
                self.notes.append(f"new unit while held: {M.name(i)} {M.day(k).date()}, result of the short at the price before {1 - before / E:+.1%}, after {1 - px / E:+.1%}, {'on the list: before' if listed else 'not on the list: the worse counts'}")
                if listed or before >= px:
                    j, px = 12 * pause["from"] + 11, before
                ways.append((j - 0.5, Out(j, px, "pause, new unit", j)))
            elif not (px >= E * (1 + S["at_rise"]) and p["stop"] <= min(j, x)):          # opens above the stop: that is the stop
                ways.append((j - 0.5, Out(j, px, "pause", j)))
        if p["stop"] <= x:
            c, j = self.after_stop(i, p["stop"])
            ways.append((p["stop"], Out(j, max(p["high"], c), "stop", j, opened_above=p["above"])))
        end = rows[-1]
        ended = end < r and not (pause is not None and pause["from"] == end)
        if ended:
            ways.append((12 * end + 11.5, Out(12 * int(end) + 11, float(M.close[end, i]), "contract ended", 12 * int(end) + 11, spread=2)))
        elif end >= r:
            q = r if M.traded[r, i] else int(rows[np.searchsorted(rows, r)])
            ways.append((12 * q + 11.25, Out(12 * q + 11, float(M.close[q, i]), "time" if r == 24 * (k + h) else "end of the tables", 12 * q + 11)))
        got = min(ways, key=lambda w: w[0])[1]
        if got.why == "contract ended":
            self.new_life(i, k, int(end), E)
        if got.why in ("stop", "pause", "pause, new unit") and got.px >= E * (1 + CFG["forced_closing"]["at_rise"]) * (1 - 1e-12):
            got.forced = True
        return got

    def new_life(self, i: int, k: int, end: int, E: float) -> None:
        """For the notes only: the same symbol trades again within thirty days of the end of a contract that was held short."""
        nxt = self.M.after(i)
        if nxt >= 0 and (first := int(self.rows(nxt)[0])) - end <= 30 * 24:
            o = self.M.five(nxt, 12 * first, 12 * first + 12)[0]
            o = o[np.isfinite(o)]
            px = float(o[0]) if len(o) else float(self.M.close[first, nxt])
            self.notes.append(f"new life after the end: {self.M.name(i)} {self.M.day(k).date()}, back after {(first - end) / 24:.1f} days; result of the short at its first price {1 - px / E:+.1%} (changes no figure)")

    def after_stop(self, i: int, j: int) -> tuple[float, int]:
        """Close of the next bar with trades after the bar of the stop; none left in this life: the high alone counts."""
        rows = self.rows(i)
        if j >= self.end or not (np.isfinite(self.M.five(i, j + 1, min(j + 290, self.end + 1))[2]).any() or rows[-1] > j // 12):
            return -np.inf, j
        return self.next_close(i, j + 1)

    # -------------------------------------------------------------- a leg by day
    def leg(self, i: int, k: int, j: int, px: float) -> tuple[np.ndarray, np.ndarray]:
        """Change of the price and funding rate paid, by interval, of one unit bought at 01:00 of day k and sold at bar j for px."""
        key = (i, k, j, px)
        if key not in self.legs:
            M, E = self.M, self.entry(i, k)
            m = max((j - (288 * k + 12)) // 288, 0)
            marks = np.r_[E, [M.last[24 * (k + a + 1), i] for a in range(m)], px]
            fund = np.zeros(m + 1)
            rows = np.arange(24 * k + 1, (j - 11) // 12 + 1)                     # stamps after the fill up to the exit
            if len(rows):
                np.add.at(fund, (rows - 24 * k - 1) // 24, np.nan_to_num(M.funding[rows, i].astype(float) * M.last[rows, i] / E))
            self.legs[key] = np.diff(marks) / E, fund
        return self.legs[key]

    def sold(self, i: int, k: int, o: Out) -> tuple[float, int]:
        """Price and bar at which a matched coin is sold when the short ended as `o`."""
        M, rows = self.M, self.rows(i)
        if 12 * rows[-1] + 11 < o.five_at:                                       # its contract ended before: its last price, then the money lies idle
            return float(M.close[rows[-1], i]), 12 * int(rows[-1]) + 11
        if o.five_at % 12 == 11 and o.why in ("time", "end of the tables", "contract ended"):
            r = o.five_at // 12
            if M.traded[r, i]:
                if o.why == "time":
                    self.check(i, r)
                return float(M.close[r, i]), o.five_at
            return float(M.last[r, i]), o.five_at                                # a mere hole at the exit: the last price
        return self.next_close(i, o.five_at)

    # -------------------------------------------------------------- the 18 settings
    def run(self, first: str, last: str, series: str | None = None) -> Run:
        M, C = self.M, self.C
        a, b, z = M.k(first), M.k(last), M.k(series or last)
        T = C.table(a, b)
        cases, daily, fills, skipped = [], [], [], []
        for si, (n, d, h) in enumerate(SETTINGS):
            open_until: list[int] = []
            t = T[(T.n == n) & (T.depth == d)]
            for k, day in t.groupby("k", sort=True):
                e, new = 288 * k + 11, 0
                open_until = [j for j in open_until if j > e]                    # places are free after the exits of 01:00
                for c in day.itertuples():
                    why = None if C.fills(k)[c.i] else "no trade in the hour of the fill"
                    five = C.matched(k, c.i, n, h)[0] if why is None else []
                    if why is None and len(five) < NUMBER:
                        why = "fewer than five matched coins"
                    if why is None and new >= A["most_new_cases_a_day"]:
                        why = "more than three new cases that day"
                    if why is None and (len(open_until) + 1) * SHARE > A["most_open_share"] + 1e-9:
                        why = "60% open"
                    if why:
                        skipped.append({"setting": si, "coin": M.name(c.i), "day": M.day(k).date(), "why": why})
                        continue
                    new += 1
                    o = self.out(c.i, k, h)
                    open_until.append(o.j)
                    self.book_case(len(cases), c.i, k, five if self.hedge == "five" else [M.btc], o, a, z, daily, fills)
                    cases.append({"setting": si, "n": n, "depth": d, "hold": h, "k": k, "day": M.day(k), "i": c.i, "coin": M.name(c.i), "base": M.base[c.i], "fall": c.fall, "why": o.why, "forced": o.forced,
                                  "above": o.opened_above, "paid": o.px / self.entry(c.i, k) - 1, "days held": (o.j - e) / 288})
        return Run(M, pd.DataFrame(cases, columns=["setting", "n", "depth", "hold", "k", "day", "i", "coin", "base", "fall", "why", "forced", "above", "paid", "days held"]), daily, fills,
                   pd.DataFrame(skipped, columns=["setting", "coin", "day", "why"]), a, z, sorted(set(self.missing)), sorted(set(self.notes)))

    def book_case(self, c: int, i: int, k: int, others: list[int], o: Out, a: int, z: int, daily: list, fills: list) -> None:
        E, e = self.entry(i, k), 288 * k + 11
        last = z - a

        def unpaid(y: int, j: int) -> None:
            """A coin held while its bars come from a piece without known funding: counted as zero, and listed."""
            for u, v in self.M.pieces.get(y, ()):
                lo, hi = max(24 * k + 1, u), min(j // 12, v)
                if lo <= hi and not np.any(self.M.funding[lo : hi + 1, y]):
                    self.notes.append(f"no funding known: {self.M.name(y)} held from {self.M.day(k).date()}, {hi - lo + 1} hours in the piece under ...SETTLED")

        self.check(i, 24 * k)
        if o.why == "time" and self.M.traded[o.j // 12, i]:
            self.check(i, o.j // 12)
        unpaid(i, o.j)
        px = E * (1 + CFG["forced_closing"]["margin_share"]) if o.forced else o.px  # the whole margin is lost and no more

        def put(j_x: int, w: float, kinds: tuple[int, int], x: np.ndarray, y: np.ndarray) -> None:
            for m in range(len(x)):
                at = min(k - a + m, last)
                daily.append((c, at, kinds[0], w * x[m]))
                daily.append((c, at, kinds[1], -w * y[m]))

        def day_of(j: int) -> int:
            return min(k - a + max((j - (288 * k + 12)) // 288, 0), last)
        put(o.j, -SHARE, (0, 2), *self.leg(i, k, o.j, px))
        fills.append((c, 0, i, e, k - a, -1, SHARE, 1, False))
        fills.append((c, 0, i, o.j, day_of(o.j), 1, SHARE * px / E, o.spread, o.forced))
        for y in others:
            self.check(y, 24 * k)
            q, j = self.sold(y, k, o)
            unpaid(y, j)
            w = SHARE / len(others)
            put(j, w, (1, 3), *self.leg(y, k, j, q))
            fills.append((c, 1, y, e, k - a, 1, w, 1, False))
            fills.append((c, 1, y, j, day_of(j), -1, w * q / self.entry(y, k), 1, False))


@dataclass
class Run:
    """One run of the 18 settings: gains by case and day before costs, and every fill. Costs are laid on afterwards for any fee, spread and account."""
    M: Market
    cases: pd.DataFrame
    daily: list
    fills: list
    skipped: pd.DataFrame
    a: int
    z: int
    missing: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)

    def __post_init__(self):
        d = np.array(self.daily, float).reshape(-1, 4)
        self.dc, self.dd, self.dk, self.dv = d[:, 0].astype(int), d[:, 1].astype(int), d[:, 2].astype(int), d[:, 3]
        self.F = pd.DataFrame(self.fills, columns=["case", "leg", "i", "j", "day", "side", "money", "times", "free"])
        self.setting = self.cases.setting.to_numpy(int)
        self.days = pd.date_range(self.M.day(self.a), self.M.day(self.z), freq="D")
        f, M = self.F, self.M
        r = np.maximum(f.j.to_numpy(int) // 12 - 1, 0)                           # the last whole hour, the hour of the fill left out
        hs = M.hs[r, f.i.to_numpy(int)] if M.hs is not None and len(f) else np.full(len(f), np.nan)
        self.no_spread = int(np.isnan(hs).sum())
        self.hs = np.where(np.isfinite(hs), hs, NO_SPREAD)
        self.order = f.groupby(["i", "j", "side"]).money.transform("sum").to_numpy(float) if len(f) else np.zeros(0)
        known = {}
        for t in zip(f.i, f.j, f.side, strict=True):
            if t not in known:
                known[t] = M.book(*t) if M.book is not None else np.nan
        near = np.array([known[t] for t in zip(f.i, f.j, f.side, strict=True)], float).reshape(-1)
        self.from_book = float(np.isfinite(near).mean()) if len(near) else 0.0
        self.near = np.where(np.isfinite(near), near, LEAST_BOOK)

    def cost(self, fee: float = 5, spread: float = 1, usd: float = 100000) -> np.ndarray:
        """Of each fill, as a share of the setting's money."""
        order = self.order * usd / len(SETTINGS)                                 # all settings in one coin, side and moment together
        rate = fee * 1e-4 + self.hs * spread * self.F.times.to_numpy(float) + 0.01 * order / (2 * self.near)
        return self.F.money.to_numpy(float) * rate * ~self.F.free.to_numpy(bool)

    def money(self, fee: float = 5, spread: float = 1, usd: float = 100000, legs=(0, 1), costs: bool = True, funding: bool = True, keep: np.ndarray | None = None) -> np.ndarray:
        """Net gain by day and setting. legs: 0 the short, 1 the long. keep: a mask over the cases; the caps are not run again."""
        out = np.zeros((len(self.days), len(SETTINGS)))
        keep = np.ones(len(self.cases), bool) if keep is None else keep
        kinds = [x for x in legs] + ([x + 2 for x in legs] if funding else [])
        m = np.isin(self.dk, kinds) & keep[self.dc] if len(self.dc) else np.zeros(0, bool)
        np.add.at(out, (self.dd[m], self.setting[self.dc[m]]), self.dv[m])
        if costs and len(self.F):
            c = self.F.case.to_numpy(int)
            m = keep[c] & self.F.leg.isin(legs).to_numpy()
            np.add.at(out, (self.F.day.to_numpy(int)[m], self.setting[c[m]]), -self.cost(fee, spread, usd)[m])
        return out

    def by_case(self, fee: float = 5, spread: float = 1, usd: float = 100000, legs=(0, 1), costs: bool = True, funding: bool = True) -> np.ndarray:
        """Net gain of each case, as a share of its short money."""
        out = np.zeros(len(self.cases))
        kinds = [x for x in legs] + ([x + 2 for x in legs] if funding else [])
        m = np.isin(self.dk, kinds)
        np.add.at(out, self.dc[m], self.dv[m])
        if costs and len(self.F):
            m = self.F.leg.isin(legs).to_numpy()
            np.add.at(out, self.F.case.to_numpy(int)[m], -self.cost(fee, spread, usd)[m])
        return out / SHARE

    def falls(self) -> np.ndarray:
        """Number of the fall of each entry, for information: all entries of one coin, in all settings, that follow each other by less than nine days."""
        c = self.cases
        out = np.zeros(len(c), int)
        n = -1
        for _, g in c.groupby("i", sort=True):
            k = np.sort(g.k.unique())
            part = np.cumsum(np.r_[True, np.diff(k) >= CFG["fall_joins_entries_days"]]) + n
            out[g.index] = part[np.searchsorted(k, g.k)]
            n = part[-1]
        return out
