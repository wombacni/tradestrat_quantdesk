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
    last: dict[str, list] = field(default_factory=dict)     # held symbol -> [time, last price]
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
        self.waiting: list[dict] = []
        self._live: dict[str, float] = {}
        done = {k: d[-1][0] for k, d in self.state.daily.items() if d}
        self.since = min((cutoff(done[k]) if k in done else self.begin(k) for k in self.on),
                         default=self.start)               # prices are needed from here on

    def begin(self, k: str) -> pd.Timestamp:
        """A book added later has a ``start`` of its own in the settings."""
        return cutoff(self.cfg["books"][k].get("start", self.cfg["start"]))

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

    def has_close(self, day) -> bool:
        """Is the close of ``day`` there? The daily bar comes some 20 minutes after the bell; a
        day is not booked before. A session that never got a bar holds nothing up for long."""
        day = pd.Timestamp(day)
        if not calendar.is_session("XNYS", day.date()) or self.now > cutoff(day) + 3 * DAY:
            return True
        c = self.closes["SPY"].dropna() if "SPY" in self.closes else pd.Series(dtype=float)
        return day in c.index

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
                    if self.cfg["books"][k]["benchmark"] == s and self.state.bench0.get(k):
                        self.state.bench0[k] *= now / value
        self.keep_refs()

    def keep_refs(self) -> None:
        """The closes to compare with next time: of what is held now, and of the benchmark. The
        ones of a stock that was sold go, or its next position would be restated by old news."""
        held = {s for k, b in self.state.books.items() for s in b.net()
                if self.on.get(k, {}).get("kind") != "coins" and not s.endswith("USDT")}
        new = {}
        for s in {"SPY", *held}:
            c = self.closes[s].dropna() if s in self.closes else pd.Series(dtype=float)
            if len(c):
                new[s] = [str(c.index[-1].date()), float(c.iloc[-1])]
            elif s in self.state.refs:
                new[s] = self.state.refs[s]
        self.state.refs = new

    # ------------------------------------------------------------------ the books
    def book(self, k: str) -> Book:
        if k not in self.state.books:
            self.state.books[k] = Book(k, float(self.cfg["books"][k]["initial"]))
        return self.state.books[k]

    def log_trades(self, rows: list[dict]) -> None:
        self.state.trades += rows

    def price(self, k: str, symbol: str, at: pd.Timestamp) -> float:
        """The price at a time. What is held but no longer quoted keeps its last known price."""
        if symbol.endswith("USDT"):
            p = self.coins.price_at(symbol, at.floor("h"), self.since)
        else:
            try:
                p = self.stock_close(symbol, at)
            except KeyError:
                p = None
        if p is None and symbol in self.book(k).net() and (
                symbol.endswith("USDT") or "SPY" in self.closes):
            p = (self.state.last.get(symbol) or [None, self.book(k).entry[symbol]["price"]])[1]
        if p is None:
            raise KeyError(f"no price of {symbol} at {at}")
        return p

    def retire(self, k: str) -> None:
        """A holding without a price for five days is closed at its last one (delisted, merged)."""
        b = self.book(k)
        for s in b.net():
            if s.endswith("USDT"):
                quoted = s in self.coins.tickers()
            else:
                quoted = "SPY" not in self.closes or (
                    s in self.closes and self.closes[s].dropna().size > 0
                    and self.closes[s].dropna().index[-1] >= self.closes["SPY"].dropna().index[-1])
            known = self.state.last.get(s)
            if quoted or not known or self.now - utc(known[0]) < 5 * DAY:
                continue
            targets = {p: {x: q for x, q in part.items() if x != s}
                       for p, part in b.parts.items() if s in part}
            self.log_trades(b.rebalance(targets, {**{x: self.latest(k, x) for x in b.net()},
                                                  s: known[1]}, iso(self.now), 0.0,
                                        "no longer traded, closed at the last price"))

    def value_at(self, k: str, at: pd.Timestamp) -> float:
        b = self.book(k)
        return b.value({s: self.price(k, s, at) for s in b.net()})

    # best three stocks of the past half year, six parts
    def best_three(self, k: str, until: pd.Timestamp) -> None:
        cfg, b = self.cfg["books"][k], self.book(k)
        rate = cfg["cost_bp"] / 1e4
        if k not in self.state.done:
            each = b.cash / len(cfg["first_picks"]) * (1 - rate)
            prices = {s: self.stock_close(s, self.begin(k))
                      for p in cfg["first_picks"].values() for s in p}
            targets = {part: {s: each / len(names) / prices[s] for s in names}
                       for part, names in cfg["first_picks"].items()}
            self.log_trades(b.rebalance(targets, prices, iso(self.begin(k)), rate, "start"))
            self.state.done[k] = max(cfg["first_picks"])
        while True:
            month = pd.Period(self.state.done[k], "M") + 1
            signal, fill = month_sessions(month)
            if cutoff(fill) > until or not self.has_close(fill):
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
            at = (self.begin(k) - HOUR).floor("6h")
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
            self._to(k, shares, self.begin(k), rate, "start", b.cash)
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
        prices = {}
        for s in {*b.net(), *(s for p in shares for s in b.parts.get(p, {})),
                  *(s for x in shares.values() for s in x)}:
            try:
                prices[s] = self.price(k, s, at)
            except KeyError:                    # a new coin without an hourly price: left out
                shares = {p: {c: w for c, w in x.items() if c != s} for p, x in shares.items()}
        money = b.value(prices) if money is None else money
        targets = {p: {s: w * money / 4 / prices[s] for s, w in x.items()}
                   for p, x in shares.items()}
        self.log_trades(b.rebalance(targets, prices, iso(at), rate, why, cfg["least_trade_usd"]))

    def _pay_funding(self, k: str, until: pd.Timestamp) -> None:
        """Funding of the held coins paid after the last booking and up to ``until``."""
        b, key = self.book(k), f"{k}:funding"
        since = utc(self.state.done.get(key, iso(self.begin(k))))
        due = []
        for s in b.net():
            if s.endswith("USDT"):
                f = self.coins.funding(s, since)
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
                kept = ("id", "time", "symbol", "kind", "side", "usd")
                self.waiting.append({**{f: o[f] for f in kept},
                                     "why": "waits for the market to open"})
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
        self.state.refused.append({"time": iso(self.now), "symbol": o["symbol"], "why": why})

    # ------------------------------------------------------------------ values
    def latest(self, k: str, symbol: str) -> float:
        if symbol.endswith("USDT") and self.cfg["books"][k]["kind"] != "stocks":
            x = self.coins.tickers().get(symbol)
            return x["last"] if x else self.price(k, symbol, self.now)
        return self._live.get(symbol) or self.price(k, symbol, self.now)

    def bench(self, k: str, at: pd.Timestamp | None) -> float | None:
        name = self.cfg["books"][k]["benchmark"]
        if name is None:
            return None
        if name == "BTC":
            if at is None:
                return self.coins.tickers()["BTCUSDT"]["last"]
            return self.coins.price_at("BTCUSDT", at.floor("h"), self.since)
        return (self._live.get(name) if at is None else None) or self.stock_close(
            name, at or self.now)

    def record_days(self, k: str) -> None:
        """One row for each cutoff that has passed since the last row."""
        rows = self.state.daily.setdefault(k, [])
        initial = float(self.cfg["books"][k]["initial"])
        if not rows:
            self.state.bench0[k] = self.bench(k, self.begin(k))
            rows.append([self.cfg["books"][k].get("start", self.cfg["start"]), initial,
                         initial if self.state.bench0[k] else None])
        day = pd.Timestamp(rows[-1][0]) + DAY
        stocks = self.cfg["books"][k]["kind"] != "coins"
        while cutoff(day) <= self.now and not (stocks and not self.has_close(day)):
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
            self._pay_funding(k, until)         # also when empty: the clock must move on
        else:
            getattr(self, kind)(k, until)

    def load_stocks(self) -> None:
        """All stock prices of the run. When the source fails the stock books wait, not the rest."""
        picks = {s for b in self.on.values() for p in b.get("first_picks", {}).values() for s in p}
        held = {s for b in self.state.books.values() for s in b.net() if not s.endswith("USDT")}
        seen = set(self.state.done.get("own", "").split(","))
        own = {o["symbol"] for o in self.orders if o["kind"] == "stock" and o["id"] not in seen}
        want = {"SPY", *held, *own, *(picks if "best_three" not in self.state.done else ())}
        try:
            self.load_closes(want)
            self._live = self.stocks.live(sorted(want)) if self.stocks.is_open() else {}
        except Exception as exc:
            log.warning("no stock prices: %s", type(exc).__name__)
            self.closes = pd.DataFrame()
            self.notes.append("Stock prices could not be read in this run.")

    def run(self) -> State:
        """Bring every book to ``now``. A book that fails keeps its state and says so."""
        self.load_stocks()
        self.follow_dividends()
        for k in self.on:
            kept = copy.deepcopy(self.state)
            try:
                self.advance(k, self.begin(k))
                self.record_days(k)
                if self.on[k]["type"] == "own":
                    self.own(k)
                self.retire(k)
                self._note_now(k)
            except Exception as exc:
                log.warning("book %s not brought to now: %s", k, exc)
                self.notes.append(f"{self.on[k]['short']}: not updated in this run.")
                self._undo(k, kept)
        self.keep_refs()
        self.state.updated = iso(self.now)
        return self.state

    def _undo(self, k: str, kept: State) -> None:
        new = self.state
        new.trades, new.refused = kept.trades, kept.refused       # books run one after the other
        for name in ("books", "daily", "course", "bench0"):
            getattr(new, name).pop(k, None)
            if k in getattr(kept, name):
                getattr(new, name)[k] = getattr(kept, name)[k]
        for key in (k, f"{k}:funding"):
            new.done.pop(key, None)
            if key in kept.done:
                new.done[key] = kept.done[key]

    def _note_now(self, k: str) -> None:
        b, t = self.book(k), iso(self.now)
        prices = {s: self.latest(k, s) for s in b.net()}
        course = self.state.course.setdefault(k, [])
        if not course or course[-1][0] != t:
            course.append([t, round(b.value(prices), 2)])
        for s, p in prices.items():
            if s in self.coins.tickers() if s.endswith("USDT") else s in self.closes:
                self.state.last[s] = [t, p]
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
