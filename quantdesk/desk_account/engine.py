"""Run the books of the desk account from their last state to now (docs/DESK_ACCOUNT.md).

A run may come late: everything a rule decided meanwhile is made up in the order it happened and at
the prices of its own time. Coins: decided at 00, 06, 12, 18 UTC on bars that ended by then, filled
at the close of the hour after. Stocks: ranked at the last close of a month, filled at the next
close. Nothing decided once is computed again, so a record never changes when data are restated.
"""

from __future__ import annotations

import copy
import logging
from dataclasses import dataclass, field

import pandas as pd

from ..feeds import calendar
from . import coin_rule
from .ledger import Book
from .prices import ET, utc

log = logging.getLogger(__name__)
DAY, HOUR = pd.Timedelta(days=1), pd.Timedelta(hours=1)


def iso(t) -> str:
    return utc(t).strftime("%Y-%m-%dT%H:%M:%SZ")


def cutoff(day) -> pd.Timestamp:
    """When a day's value is taken: the NYSE close, 16:00 New York on days without a session."""
    day = pd.Timestamp(day).date()
    s = calendar.session("XNYS", day)
    return s[1] if s else pd.Timestamp(f"{day} 16:00", tz=ET).tz_convert("UTC")


def coin(symbol: str) -> str:
    return symbol if symbol.endswith("USDT") else f"{symbol}USDT"


@dataclass
class State:
    """What is kept between runs; ``trades`` and ``daily`` only grow."""

    start: str
    books: dict[str, Book] = field(default_factory=dict)
    done: dict[str, str] = field(default_factory=dict)      # book -> last decision or event
    daily: dict[str, list] = field(default_factory=dict)    # book -> [[date, value, benchmark]]
    course: dict[str, list] = field(default_factory=dict)   # book -> today's [[time, value]]
    prices: dict[str, list] = field(default_factory=dict)   # symbol -> today's [[time, price]]
    refs: dict[str, list] = field(default_factory=dict)     # stock -> [session, adjusted close]
    bench0: dict[str, float] = field(default_factory=dict)
    trades: list[dict] = field(default_factory=list)
    refused: list[dict] = field(default_factory=list)       # own trades that could not be booked
    updated: str = ""

    def dump(self) -> dict:
        d = {k: v for k, v in self.__dict__.items() if k != "books"}
        return {"schema": 1, **d, "books": {k: b.dump() for k, b in self.books.items()}}

    @classmethod
    def load(cls, d: dict) -> State:
        d = {k: v for k, v in d.items() if k != "schema"}
        d["books"] = {k: Book.load(k, b) for k, b in d["books"].items()}
        return cls(**d)


class Engine:
    def __init__(self, cfg: dict, state: State | None, stocks, coins, orders=(), members=None,
                 now=None):
        self.cfg, self.stocks, self.coins = cfg, stocks, coins
        self.now = utc(now or stocks.now)
        self.start = cutoff(cfg["start"])
        self.state = state or State(cfg["start"])
        self.orders = list(orders)
        self.members = members                         # () -> list of S&P 500 members
        self.closes = pd.DataFrame()
        self.notes: list[str] = []
        self.on = {k: b for k, b in cfg["books"].items() if b["active"]}

    # ------------------------------------------------------------------ prices of stocks
    def stock_close(self, symbol: str, at: pd.Timestamp) -> float:
        """Close of the last session that had ended by ``at``."""
        c = self.closes[symbol].dropna()
        local = at.tz_convert(ET)
        days = [d for d in c.index if d.date() < local.date()
                or (d.date() == local.date() and cutoff(d) <= at)]
        if not days:
            raise KeyError(f"no close of {symbol} by {at}")
        return float(c.loc[days[-1]])

    def load_closes(self, symbols: set[str]) -> None:
        first = (self.start - 12 * DAY).tz_convert(ET).strftime("%Y-%m-%d")
        self.closes = self.stocks.daily(sorted(symbols), first)
        for s in sorted(symbols):
            if s not in self.closes or self.closes[s].dropna().empty:
                self.notes.append(f"No price for {s} in this run.")

    def follow_dividends(self) -> None:
        """Splits and dividends restate old closes; the books follow (Book.rescale)."""
        for s, (day, value) in list(self.state.refs.items()):
            c = self.closes[s].dropna() if s in self.closes else pd.Series(dtype=float)
            now = c.get(pd.Timestamp(day))
            if now is not None and abs(now / value - 1) > 1e-6:
                for k, b in self.state.books.items():
                    if self.on.get(k, {}).get("kind") != "coins":
                        b.rescale(s, now / value)
        for s in {s for k, b in self.state.books.items() for s in b.net()
                  if self.on.get(k, {}).get("kind") != "coins" and s in self.closes}:
            c = self.closes[s].dropna()
            if len(c):
                self.state.refs[s] = [str(c.index[-1].date()), float(c.iloc[-1])]

    # ------------------------------------------------------------------ the books
    def book(self, k: str) -> Book:
        if k not in self.state.books:
            self.state.books[k] = Book(k, float(self.cfg["books"][k]["initial"]))
        return self.state.books[k]

    def log_trades(self, rows: list[dict]) -> None:
        self.state.trades += rows

    def price(self, k: str, symbol: str, at: pd.Timestamp) -> float:
        kind = self.cfg["books"][k]["kind"]
        if kind == "coins" or (kind == "own" and symbol.endswith("USDT")):
            p = self.coins.price_at(symbol, at.floor("h"), self.start)
            if p is None:
                raise KeyError(f"no price of {symbol} at {at}")
            return p
        return self.stock_close(symbol, at)

    def value_at(self, k: str, at: pd.Timestamp) -> float:
        b = self.book(k)
        return b.value({s: self.price(k, s, at) for s in b.net()})

    # best three stocks of the past half year, six parts
    def best_three(self, k: str, until: pd.Timestamp) -> None:
        cfg, b = self.cfg["books"][k], self.book(k)
        rate = cfg["cost_bp"] / 1e4
        if k not in self.state.done:
            each = b.cash / len(cfg["first_picks"]) * (1 - rate)
            prices = {s: self.stock_close(s, self.start)
                      for p in cfg["first_picks"].values() for s in p}
            targets = {part: {s: each / len(names) / prices[s] for s in names}
                       for part, names in cfg["first_picks"].items()}
            self.log_trades(b.rebalance(targets, prices, iso(self.start), rate, "start"))
            self.state.done[k] = max(cfg["first_picks"])
        while True:
            month = pd.Period(self.state.done[k], "M") + 1
            signal, fill = month_sessions(month)
            if cutoff(fill) > until:
                return
            names = self.rank(signal, cfg)
            part, old = str(month), str(month - cfg["hold_months"])
            prices = {s: self.stock_close(s, cutoff(fill)) for s in {*names, *b.parts.get(old, {})}}
            money = sum(q * prices[s] for s, q in b.parts.get(old, {}).items())
            new = {s: money * (1 - 2 * rate) / len(names) / prices[s] for s in names}
            self.log_trades(b.rebalance({old: {}, part: new}, prices, iso(cutoff(fill)), rate,
                                        f"part of {month - cfg['hold_months']} chosen anew"))
            b.parts.pop(old, None)
            self.state.done[k] = part

    def rank(self, signal: pd.Timestamp, cfg: dict) -> list[str]:
        """The best members by return over the watch time; both ends are month-end closes."""
        base, _ = month_sessions(pd.Period(signal, "M") - cfg["watch_months"])
        members = self.members()
        c = self.stocks.daily(members, (base - 7 * DAY).strftime("%Y-%m-%d"))
        have = c.reindex(columns=members)
        r = (have.loc[signal] / have.loc[base] - 1).dropna()
        if len(r) < 0.95 * len(members):
            raise ValueError(f"only {len(r)} of {len(members)} members have both closes")
        names = list(r.sort_values(ascending=False, kind="stable").index[: cfg["names"]])
        extra = self.stocks.daily(names, (self.start - 12 * DAY).strftime("%Y-%m-%d"))
        self.closes = self.closes.drop(columns=names, errors="ignore").join(extra, how="outer")
        return names

    # coin trend, four parts, six hours apart
    def coin_trend(self, k: str, until: pd.Timestamp) -> None:
        cfg, b = self.cfg["books"][k], self.book(k)
        rate = (cfg["cost_bp"] + cfg["half_spread_bp"]) / 1e4
        first = k not in self.state.done
        if first:
            at = (self.start - HOUR).floor("6h")
            todo = [at - 6 * HOUR * i for i in range(4)][::-1]
        else:
            last = utc(self.state.done[k])
            todo = list(pd.date_range(last + 6 * HOUR, until - HOUR, freq="6h"))
        if not todo:
            return self._pay_funding(k, until)
        ranked = sorted(self.coins.tickers().items(), key=lambda x: -x[1]["usd"])
        symbols = [s for s, _ in ranked if s not in cfg["not_coins"]][: cfg["candidates"]]
        symbols = sorted({*symbols, *b.net()})
        need = coin_rule.history_days(cfg) + 2
        close, usd = self.coins.six_hours(symbols, todo[0].normalize() - need * DAY)
        if first:
            shares = {f"h{t.hour:02d}": coin_rule.decide(close, usd, t, cfg) for t in todo}
            self._to(k, shares, self.start, rate, "start", b.cash)
            self.state.done[k] = iso(todo[-1])
            return self._pay_funding(k, until)
        for t in todo:
            self._pay_funding(k, t + HOUR)
            share = {f"h{t.hour:02d}": coin_rule.decide(close, usd, t, cfg)}
            self._to(k, share, t + HOUR, rate, f"decision of {t:%d %b %H:%M} UTC", None)
            self.state.done[k] = iso(t)
        self._pay_funding(k, until)

    def _to(self, k: str, shares: dict, at: pd.Timestamp, rate: float, why: str,
            money: float | None) -> None:
        cfg, b = self.cfg["books"][k], self.book(k)
        held = {s for p in shares for s in b.parts.get(p, {})}
        prices = {s: self.price(k, s, at)
                  for s in {*b.net(), *held, *(s for x in shares.values() for s in x)}}
        money = b.value(prices) if money is None else money
        targets = {p: {s: w * money / 4 / prices[s] for s, w in x.items()}
                   for p, x in shares.items()}
        self.log_trades(b.rebalance(targets, prices, iso(at), rate, why, cfg["least_trade_usd"]))

    def _pay_funding(self, k: str, until: pd.Timestamp) -> None:
        """Funding of the held coins paid after the last booking and up to ``until``."""
        b, key = self.book(k), f"{k}:funding"
        since = utc(self.state.done.get(key, iso(self.start)))
        due = []
        for s in b.net():
            if s.endswith("USDT"):
                f = self.coins.funding(s)
                due += [(t, s, r) for t, r in f[(f.index > since) & (f.index <= until)].items()]
        for t, s, r in sorted(due):
            b.pay_funding(s, r, self.price(k, s, t))
        self.state.done[key] = iso(max(until, since))

    # the owner's own trades
    def own(self, k: str) -> None:
        cfg, b = self.cfg["books"][k], self.book(k)
        seen = set(filter(None, self.state.done.get(k, "").split(",")))
        self.waiting = []
        for o in self.orders:
            if o["id"] in seen:
                continue
            is_coin = o["kind"] == "coin"
            symbol = coin(o["symbol"]) if is_coin else o["symbol"]
            try:
                quote = self._own_price(symbol, is_coin, o["side"], b.net().get(symbol, 0.0))
            except KeyError:
                quote = None
                if is_coin or self.stocks.is_open():
                    seen.add(o["id"])
                    self._refuse(o, "no price for this symbol")
                    continue
            if quote is None:
                self.waiting.append({"time": o["time"], "symbol": o["symbol"], "side": o["side"],
                                     "usd": o["usd"], "why": "waits for the market to open"})
                continue
            seen.add(o["id"])
            self._book_own(k, cfg, b, o, symbol, quote, is_coin)
        self.state.done[k] = ",".join(sorted(seen))

    def _own_price(self, symbol: str, is_coin: bool, side: str, have: float) -> float | None:
        if is_coin:
            x = self.coins.tickers()[symbol]
            buys = side == "buy" or (side == "close" and have < 0)
            return x["ask"] if buys else x["bid"]
        if not self.stocks.is_open():
            return None
        return self.stocks.live([symbol])[symbol]

    def _book_own(self, k, cfg, b, o, symbol, price, is_coin) -> None:
        have = b.net().get(symbol, 0.0)
        if o["side"] == "close":
            want = 0.0
            if not have:
                return self._refuse(o, "no open position")
        else:
            want = have + (1 if o["side"] == "buy" else -1) * float(o["usd"]) / price
        prices = {s: self.latest(k, s) for s in b.net()} | {symbol: price}
        gross = sum(abs(q) * prices[s] for s, q in b.net().items() if s != symbol)
        after = gross + abs(want) * price
        if abs(want) > abs(have) and after > cfg["most_gross"] * b.value(prices) + 0.01:
            return self._refuse(o, "more than the money of the book")
        rate = (cfg["coin_cost_bp"] if is_coin else cfg["cost_bp"]) / 1e4
        part = dict(b.parts.get("own", {})) | {symbol: want}
        self.log_trades(b.rebalance({"own": part}, prices, iso(self.now), rate, "own trade"))

    def _refuse(self, o: dict, why: str) -> None:
        self.state.refused.append({"time": o["time"], "symbol": o["symbol"], "why": why})
        self.notes.append(f"Own trade in {o['symbol']} not booked: {why}.")

    # ------------------------------------------------------------------ values
    def latest(self, k: str, symbol: str) -> float:
        if symbol.endswith("USDT") and self.cfg["books"][k]["kind"] != "stocks":
            x = self.coins.tickers().get(symbol)
            return x["last"] if x else self.price(k, symbol, self.now)
        return self._live.get(symbol) or self.stock_close(symbol, self.now)

    def bench(self, k: str, at: pd.Timestamp | None) -> float | None:
        name = self.cfg["books"][k]["benchmark"]
        if name is None:
            return None
        if name == "BTC":
            if at is None:
                return self.coins.tickers()["BTCUSDT"]["last"]
            return self.coins.price_at("BTCUSDT", at.floor("h"), self.start)
        return (self._live.get(name) if at is None else None) or self.stock_close(
            name, at or self.now)

    def record_days(self, k: str) -> None:
        """One row for each cutoff that has passed since the last row."""
        rows = self.state.daily.setdefault(k, [])
        initial = float(self.cfg["books"][k]["initial"])
        if not rows:
            self.state.bench0[k] = self.bench(k, self.start)
            rows.append([self.cfg["start"], initial, initial if self.state.bench0[k] else None])
        day = pd.Timestamp(rows[-1][0]) + DAY
        while cutoff(day) <= self.now:
            self.advance(k, cutoff(day))
            base = self.bench(k, cutoff(day))
            rows.append([str(day.date()), round(self.value_at(k, cutoff(day)), 4),
                         round(initial * base / self.state.bench0[k], 4) if base else None])
            self.state.course[k] = []
            for s in self.book(k).net():
                self.state.prices[s] = []
            day += DAY
        self.advance(k, self.now)

    def advance(self, k: str, until: pd.Timestamp) -> None:
        kind = self.cfg["books"][k]["type"]
        if kind == "own":
            if self.book(k).net():
                self._pay_funding(k, until)
        else:
            getattr(self, kind)(k, until)

    def run(self) -> State:
        """Bring every book to ``now``. A book that fails keeps its state and says so."""
        picks = {s for b in self.on.values() for p in b.get("first_picks", {}).values() for s in p}
        held = {s for k, b in self.state.books.items() for s in b.net() if not s.endswith("USDT")}
        own = {o["symbol"] for o in self.orders if o["kind"] == "stock"}
        want = {"SPY", *held, *own, *(picks if "best_three" not in self.state.done else ())}
        self.load_closes(want)
        self._live = self.stocks.live(sorted(want)) if self.stocks.is_open() else {}
        self.waiting: list[dict] = []
        self.follow_dividends()
        for k in self.on:
            kept = copy.deepcopy(self.state) if k in self.state.books else None
            try:
                self.advance(k, self.start)
                self.record_days(k)
                if self.on[k]["type"] == "own":
                    self.own(k)
                self._note_now(k)
            except Exception as exc:
                log.warning("book %s not brought to now: %s", k, exc)
                self.notes.append(f"{self.on[k]['short']}: not updated in this run.")
                self._undo(k, kept)
        self.follow_dividends()
        self.state.updated = iso(self.now)
        return self.state

    def _undo(self, k: str, kept: State | None) -> None:
        new = self.state
        new.trades = [t for t in new.trades if t["book"] != k] + (
            [t for t in kept.trades if t["book"] == k] if kept else [])
        for name in ("books", "daily", "course", "bench0"):
            getattr(new, name).pop(k, None)
            if kept and k in getattr(kept, name):
                getattr(new, name)[k] = getattr(kept, name)[k]
        for key in (k, f"{k}:funding"):
            new.done.pop(key, None)
            if kept and key in kept.done:
                new.done[key] = kept.done[key]

    def _note_now(self, k: str) -> None:
        b, t = self.book(k), iso(self.now)
        prices = {s: self.latest(k, s) for s in b.net()}
        course = self.state.course.setdefault(k, [])
        if not course or course[-1][0] != t:
            course.append([t, round(b.value(prices), 2)])
        for s, p in prices.items():
            rows = self.state.prices.setdefault(s, [])
            if not rows or rows[-1][0] != t:
                rows.append([t, p])


def month_sessions(month: pd.Period) -> tuple[pd.Timestamp, pd.Timestamp]:
    """(last session of the month, first session after it)."""
    d = month.end_time.normalize()
    while not calendar.is_session("XNYS", d.date()):
        d -= DAY
    n = d + DAY
    while not calendar.is_session("XNYS", n.date()):
        n += DAY
    return d, n
