"""The depot from its own files: which positions, what they are worth, and ``book.json``.

``prices/<date>.csv`` holds the hourly bars, half-spreads and funding of the coins the rule holds or
orders on the day, written once. With the decisions and the true funding of ended months they are
all the depot needs: its course is worked out anew from them each time, so a day that was missed
gives the same figures later.
"""

from __future__ import annotations

import csv
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

from ..coin_demand.tables import unit
from . import day as dy
from . import decide, engine, months
from .frozen import rules, we
from .pull import CFG

H, DAY = dy.H, dy.DAY
SCHEMA, SHOWN_TRADES, LISTED = 2, 300, 1.0             # as the depot America
FIELDS = ("open", "high", "low", "close", "hs", "funding")
KEEP = 14 * DAY                                        # seven days held, five of silence, two spare
ENDED = 24 * dy.ARCHIVE["gap_days"]                    # hours of silence after which a coin is over
START = pd.Timestamp(CFG["start"])


def symbol_of(name: str) -> str:
    return name.split("/")[0]


def number_of(name: str) -> int:
    return int(name.rsplit("/", 1)[1]) if "/" in name else 0


# --------------------------------------------------------------------------- prices of the coins
def wanted(decisions: Path, first: pd.Timestamp, last: pd.Timestamp, there: list[str]
           ) -> list[str]:
    """Contracts picked by the decisions from ``first`` to ``last``, and other pieces of the same
    symbol: a later one says that the earlier one is over."""
    own = {symbol_of(r["perpetual"]) for t in decide.times(first, last)
           for r in decide.read(decisions, t).rows if r["side"]}
    return [n for n in there if symbol_of(n) in own]


def write_prices(folder: Path, t: dy.Day, names: list[str], before: dy.Day | None = None) -> Path:
    """24 rows a coin, and an hour 0 with nothing but the last price of the day before: a coin that
    is bought today was not kept then, and the page shows what it cost at midnight."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{t.day:%Y-%m-%d}.csv"
    if out.exists():
        raise FileExistsError(out.name)
    at, of = {n: i for i, n in enumerate(t.names["um"])}, [dy.FIELDS["um"].index(f) for f in FIELDS]
    old = {} if before is None else dict(zip(before.names["um"], pd.DataFrame(
        before.x["um"][dy.FIELDS["um"].index("close")]).ffill(axis=1).to_numpy()[:, -1],
        strict=True))
    part = out.with_suffix(".part")
    with open(part, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["coin", "hour", *FIELDS])
        for n in names:
            if np.isfinite(old.get(n, np.nan)):
                w.writerow([n, 0, *(str(old[n]) if k == "close" else "" for k in FIELDS)])
            x = t.x["um"][of, at[n]]
            for h in range(24):
                w.writerow([n, h + 1, *("" if v != v else str(v) for v in x[:, h])])
    part.replace(out)
    return out


@dataclass
class Prices:
    m: we.Market                                       # funding: true where the month is there
    estimate: np.ndarray                               # funding as it was estimated on the day
    over: np.ndarray                                   # row from which on a coin has ended


def read_prices(folder: Path, funding: Path, more: list[str]) -> Prices:
    files = sorted(folder.glob("????-??-??.csv"))
    days = [pd.Timestamp(f.stem) for f in files]
    if (days[-1] - days[0]).days != len(days) - 1:
        raise RuntimeError("a day is missing between the prices")
    kinds = {"coin": str} | dict.fromkeys(FIELDS, np.float32)
    f = pd.concat([pd.read_csv(f, dtype=kinds, encoding="utf-8", keep_default_na=False, na_values=[
        ""]).assign(at=24 * i) for i, f in enumerate(files)], ignore_index=True)
    night, f = f[f["hour"] == 0], f[f["hour"] > 0]
    names = sorted({*f["coin"], *more})
    times = pd.date_range(days[0] + H, days[-1] + DAY, freq="h")
    at = {n: i for i, n in enumerate(names)}
    col = f["coin"].map(at).to_numpy()
    row = (f["at"] + f["hour"] - 1).to_numpy()
    x = {k: np.full((len(times), len(names)), 0.0 if k == "funding" else np.nan, np.float32)
         for k in FIELDS}
    for k, v in x.items():
        v[row, col] = f[k].to_numpy()
    on = np.isfinite(x["close"])
    true = months.lay_over(x["funding"], times, [symbol_of(n) for n in names], funding)
    known, night = x["close"].copy(), night[night["at"] > 0]
    r, k = night["at"].to_numpy() - 1, night["coin"].map(at).to_numpy()
    known[r, k] = np.where(on[r, k], known[r, k], night["close"].to_numpy())
    mark = pd.DataFrame(known).ffill().to_numpy()
    m = we.Market(times, names, x["open"], x["high"], x["low"], mark, on, x["hs"], true)
    return Prices(m, x["funding"], endings(names, on))


def endings(names: list[str], on: np.ndarray) -> np.ndarray:
    """The hour in which a coin counts as ended: after five days without a trade, or as soon as its
    symbol goes on as another piece. Known in that hour."""
    n, some = len(on), on.any(axis=0)
    first = np.where(some, np.argmax(on, axis=0), engine.NEVER)
    last = np.where(some, n - 1 - np.argmax(on[::-1], axis=0), engine.NEVER)
    out = np.full(len(names), engine.NEVER)
    for i in np.flatnonzero(some):
        after = [first[j] for j, b in enumerate(names) if symbol_of(b) == symbol_of(names[i])
                 and number_of(b) > number_of(names[i])]
        out[i] = min([last[i] + ENDED + 1, *after])
    return out


# --------------------------------------------------------------------------------- the course
@dataclass
class Depot:
    p: Prices
    c: engine.Course
    est: engine.Course                                 # the same with estimated funding throughout
    start: int                                         # row of the decision at the start
    provisional: bool                                  # bought at a price that is not there yet
    again: Callable[[int], engine.Course]              # the course up to a row, once more

    @property
    def left_out(self) -> list[str]:
        return sorted({self.p.m.names[j] for j in self.c.left_out})


def orders(folder: Path, names: list[str], times: pd.DatetimeIndex, last: pd.Timestamp
           ) -> list[we.Order]:
    at, out = {n: i for i, n in enumerate(names)}, []
    for t in decide.times(decide.first_decision(), last):
        rows = decide.read(folder, t).rows
        side = {s: np.array([at[r["perpetual"]] for r in rows if r["side"] == s], dtype=int)
                for s in (1, -1)}
        out.append(we.Order(int(times.get_loc(t)), side[1], side[-1]))
    return out


def at_once(p: Prices) -> Prices:
    """The day of the start before its own prices are there: two hours that stand still at the last
    close, so that what is bought can be shown. Nothing of it is kept."""
    m = p.m
    two, on = np.repeat(m.mark[-1:], 2, axis=0), np.repeat(m.traded[-24:].any(axis=0)[None], 2, 0)
    hs = np.repeat(pd.DataFrame(m.hs).ffill().to_numpy()[-1:], 2, axis=0)
    more = we.Market(m.times.append(pd.date_range(m.times[-1] + H, periods=2, freq="h")), m.names,
                     *(np.vstack([getattr(m, k), two]) for k in ("open", "high", "low", "mark")),
                     np.vstack([m.traded, on]), np.vstack([m.hs, hs]),
                     np.vstack([m.funding, two * 0]))
    return Prices(more, np.vstack([p.estimate, two * 0]), p.over)


def work_out(folder: Path) -> Depot | None:
    """None while there is nothing to buy yet."""
    days, decisions = dy_files(folder / "prices"), folder / "decisions"
    if not days or days[-1] < START - DAY or not decide.file_of(decisions, START).exists():
        return None
    end = days[-1] + DAY
    last = max(end - 4 * H, START)
    names = sorted({r["perpetual"] for t in decide.times(decide.first_decision(), last)
                    for r in decide.read(decisions, t).rows if r["side"]})
    p = read_prices(folder / "prices", folder / "funding", names)
    provisional = end == START
    if provisional:
        p = at_once(p)
    r, o = rules(), orders(decisions, p.m.names, p.m.times, last)
    row = int(p.m.times.get_loc(START))
    first = engine.survivors(p.m, [x for x in o if x.row <= row], r, row + r.wait)

    def again(stop=None, m=p.m):
        return engine.run(m, o, r, row, stop, p.over, first)
    est = c = again()
    if any(m >= f"{START:%Y-%m}" for m in months.there(folder / "funding")):
        m = we.Market(*(getattr(p.m, k) for k in ("times", "names", "open", "high", "low", "mark",
                                                  "traded", "hs")), p.estimate)
        est = again(m=m)
    return Depot(p, c, est, row, provisional, again)


def dy_files(folder: Path) -> list[pd.Timestamp]:
    return sorted(pd.Timestamp(f.stem) for f in folder.glob("????-??-??.csv"))


# ------------------------------------------------------------------------------ what is shown
def why(t: engine.Trade) -> str:
    if t.why != "rule":
        return {"lost": "Stake lost", "ended": "Coin ended"}[t.why]
    if not t.old:
        return "New position"
    if not t.new:
        return "Position closed"
    if t.new * t.old < 0:
        return "Turned long" if t.new > 0 else "Turned short"
    size = "Larger" if abs(t.new) > abs(t.old) else "Smaller"
    return f"{size} {'long' if t.new > 0 else 'short'}"


def coin_of(name: str) -> tuple[str, float]:
    """("PEPE", 1000) for 1000PEPEUSDT/PEPE/0."""
    return unit(symbol_of(name))


def iso(t: pd.Timestamp) -> str:
    return f"{t:%Y-%m-%dT%H:%M:%SZ}"


def _r(x, digits: int = 6) -> float:
    return round(float(x), digits) + 0.0


def trades_of(d: Depot, money: float) -> tuple[list, dict, int, int]:
    """(trades of a dollar and more, by day what is smaller, number of all, number of orders below
    the exchange's smallest). A stake that is lost is no order."""
    out, small, tiny, n = [], {}, 0, 0
    least, times = CFG["smallest_order_usd"], d.p.m.times
    for t in d.c.trades:
        coin, size = coin_of(d.p.m.names[t.coin])
        units = abs(t.new - t.old) * money
        value, rule = units * t.price, t.why == "rule"
        if rule and value <= 0.005:
            continue
        # a row carries the time of its end; a fill happens at its beginning
        when = times[t.row] - (H if rule else 0 * H)
        n += 1
        tiny += rule and value < least.get(coin, least["other"])
        if rule and value < LISTED:
            s = small.setdefault(f"{when:%Y-%m-%d}", [0, 0.0, 0.0])
            s[:] = s[0] + 1, s[1] + value, s[2] + t.cost * money
            continue
        out.append({"time": iso(when), "symbol": coin, "side": "buy" if t.new > t.old else "sell",
                    "qty": _r(units * size, 8), "price": _r(t.price / size, 12),
                    "value": _r(value, 2), "cost": _r(t.cost * money, 3), "why": why(t)})
    return out, small, n, tiny


def waiting(now: pd.Timestamp) -> dict:
    return {"schema": SCHEMA, "id": "coin_rank", "name": CFG["name"], "generated": iso(now),
            "start": f"{START:%Y-%m-%d}", "initial": float(CFG["initial"]), "status": "waiting"}


def view(folder: Path, d: Depot | None, awaits: bool, now: pd.Timestamp) -> dict:
    """``book.json`` in the form of the depot America (docs/DESK_ACCOUNT.md) and the further fields
    that ``coin_demand.publish`` lets pass for this one."""
    if d is None:
        return waiting(now) | {"awaits_models": awaits}
    money, head = float(CFG["initial"]), waiting(now)
    c, m, a, x, times = d.c, d.p.m, d.start, d.c.ledger, d.p.m.times
    end = START if d.provisional else times[-1]
    price, units = m.mark[-1].astype(float), x.units[0] * money
    held, value = np.flatnonzero(units), c.equity[-1] * money
    ends = [] if d.provisional else list(range(24, len(times) - a, 24))
    values = [c.equity[i] * money for i in ends]
    before = values[-2] if len(values) > 1 else money
    opening = a if d.provisional else len(times) - 25          # row at which the last day began
    old, last = m.mark[opening].astype(float), max(t.row for t in c.trades if t.why == "rule")
    rows = []
    for j in held:
        q, p, e, (coin, size) = units[j], price[j], x.entry[0, j], coin_of(m.names[j])
        side, base = 1 if q > 0 else -1, e if c.begun[j] > opening else old[j]
        night = old[j] if np.isfinite(old[j]) else base        # first traded in the last day
        rows.append({
            "symbol": coin, "kind": "coin", "side": "long" if q > 0 else "short",
            "qty": _r(abs(q) * size, 8), "entry": _r(e / size, 12),
            "entry_date": f"{times[c.begun[j]] - H:%Y-%m-%d}", "price": _r(p / size, 12),
            "before": _r(night / size, 12), "value": _r(q * p, 2), "weight": _r(q * p / value),
            "share": _r(x.units[0, j] * m.mark[last, j] / c.equity[last - a]),
            "today": _r(side * (p / base - 1)), "today_usd": _r(q * (p - base), 2),
            "pnl": _r(side * (p / e - 1)), "pnl_usd": _r(q * (p - e), 2)})
    rows.sort(key=lambda r: -abs(r["value"]))
    at, known = units[held] * price[held], months.there(folder / "funding")
    month = times[a:].strftime("%Y-%m").to_numpy()
    paid, estimate = c.funding * money, d.est.funding * money
    opened = float((units[held] * (price[held] - x.entry[0, held])).sum())
    parts = c.realised * money + opened + paid.sum() - c.cost.sum() * money
    if abs(value - money - parts) > 1e-6 * money:
        raise RuntimeError("gains, funding and costs do not add up to the value")
    trades, small, n, tiny = trades_of(d, money)
    since = trades[-SHOWN_TRADES]["time"][:10] if len(trades) > SHOWN_TRADES else head["start"]
    note = next(z for z in (decide.read(folder / "decisions", t).note for t in reversed(
        decide.times(decide.first_decision(), max(end - 4 * H, START)))) if "ranked" in z)
    return {**head, "status": "running", "through": f"{end - DAY:%Y-%m-%d}", "asof": iso(end),
            "filled": iso(times[last] - H), "equity": _r(value, 2), "ret": _r(value / money - 1),
            "before": _r(before, 2), "today": _r(value / before - 1),
            "today_usd": _r(value - before, 2), "cash": _r(value - at.sum(), 2),
            "long": _r(at[at > 0].sum(), 2), "short_": _r(at[at < 0].sum(), 2),
            "daily": [[f"{START - DAY:%Y-%m-%d}", money], *(
                [f"{times[a + i] - DAY:%Y-%m-%d}", _r(v, 2)]
                for i, v in zip(ends, values, strict=True))],
            "costs": _r(c.cost.sum() * money, 2), "funding": _r(paid.sum(), 2),
            "funding_provisional": _r(paid[~np.isin(month, known)].sum(), 2),
            "corrections": [[k, _r((paid - estimate)[month == k].sum(), 2)]
                            for k in known if (month == k).any()],
            "realised": _r(c.realised * money, 2), "open_result": _r(opened, 2), "n_trades": n,
            "positions": rows, "trades": trades[-SHOWN_TRADES:][::-1],
            "small": [[k, v[0], _r(v[1], 2), _r(v[2], 3)] for k, v in sorted(small.items())
                      if k >= since],
            "coins_ranked": note["ranked"], "stakes_lost": len(c.lost),
            "below_minimum": _r(tiny / n if n else 0.0, 4), "models": note["models_known_until"],
            "awaits_models": awaits}
