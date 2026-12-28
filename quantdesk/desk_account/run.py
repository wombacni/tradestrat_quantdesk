"""``python -m quantdesk.desk_account.run --out site/data [--record]``: the desk account's run.

Loads the last state, brings the books to now, writes ``desk_account.json`` for the site and keeps
the state in ``data/desk_account``; ``--record`` (the close run) also writes it to
``history/desk/``, which is committed, without prices (the repository is public). After a lost
cache the next run makes up what is missing from the record; own trades since then are booked
again at the price of that run. Simulated money: no broker is called with an order. The log names
counts only.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import re
import sys
from pathlib import Path

import pandas as pd
import yaml

from .. import paper
from .engine import Engine, State, cutoff, iso, month_sessions
from .ledger import TRADE_FIELDS
from .prices import Coins, Stocks, utc

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "desk_account.yaml"
RECORD = ROOT / "history" / "desk"
CACHE = ROOT / "data" / "desk_account" / "state"     # not in git, kept by GitHub's own cache
COIN_BARS = ROOT / "data" / "desk_account" / "coins"
ORDER_FIELDS = ("id", "time", "symbol", "kind", "side", "usd")
SHOWN_TRADES = 300


# ------------------------------------------------------------------ files
def load_state(places=(CACHE, RECORD)) -> State | None:
    """The newest state of the given folders; the trades lie beside it as a table."""
    best = None
    for folder in places:
        f = folder / "state.json"
        if f.exists():
            d = json.loads(f.read_text())
            if best is None or d["updated"] > best[0]["updated"]:
                best = (d, folder)
    if best is None:
        return None
    d, folder = best
    with open(folder / "trades.csv", newline="") as fh:
        d["trades"] = [{**t, **{k: float(t[k]) for k in ("qty", "price", "value", "cost")}}
                       for t in csv.DictReader(fh)]
    return State.load(d)


def save_state(state: State, folder: Path, public: bool = False) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    d = state.dump()
    if public:
        d |= {"prices": {}, "course": {}, "refs": {}, "last": {}}
    trades = d.pop("trades")
    with open(folder / "trades.csv", "w", newline="") as fh:
        w = csv.writer(fh, lineterminator="\n")
        w.writerow(TRADE_FIELDS)
        for t in trades:
            w.writerow([f"{t[k]:.10g}" if isinstance(t[k], float) else t[k]
                        for k in TRADE_FIELDS])
    paper.jdump(folder / "state.json", d)


def load_orders(folder: Path = RECORD) -> list[dict]:
    f = folder / "own_orders.csv"
    if not f.exists():
        return []
    with open(f, newline="") as fh:
        return [o for o in csv.DictReader(fh)]


def parse_order(text: str, number: str, time: str) -> dict:
    """An own trade from the text of an issue (four ``key: value`` lines). Raises ValueError with
    a plain reason; nothing of the text but the checked values is used."""
    got = dict(re.findall(r"^\s*(symbol|kind|side|usd)\s*:\s*(\S+)\s*$", text or "", re.M | re.I))
    got = {k.lower(): v for k, v in got.items()}
    symbol = got.get("symbol", "").upper()
    kind, side, usd = (got.get(k, "").lower() for k in ("kind", "side", "usd"))
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9.\-]{0,14}", symbol):
        raise ValueError("the symbol is missing or not a ticker")
    if kind == "stock":
        symbol = paper.from_alpaca(symbol)                 # BRK.B and BRK-B are one share
    if kind not in ("stock", "coin"):
        raise ValueError("kind must be stock or coin")
    if side not in ("buy", "sell", "close"):
        raise ValueError("side must be buy, sell or close")
    if side == "close":
        amount = "all"
    else:
        if not re.fullmatch(r"\d{1,7}(\.\d{1,2})?", usd) or not 1 <= float(usd) <= 1_000_000:
            raise ValueError("usd must be an amount from 1 to 1000000")
        amount = usd
    if not re.fullmatch(r"\d+", str(number)):
        raise ValueError("no number")
    return {"id": str(number), "time": iso(time), "symbol": symbol, "kind": kind, "side": side,
            "usd": amount}


def add_order(order: dict, folder: Path = RECORD) -> bool:
    rows = load_orders(folder)
    if any(o["id"] == order["id"] for o in rows):
        return False
    folder.mkdir(parents=True, exist_ok=True)
    f = folder / "own_orders.csv"
    new = not f.exists()
    with open(f, "a", newline="") as fh:
        w = csv.DictWriter(fh, ORDER_FIELDS, lineterminator="\n")
        if new:
            w.writeheader()
        w.writerow(order)
    return True


# ------------------------------------------------------------------ the file of the site
def _r(x, d=6):
    return None if x is None or pd.isna(x) else round(float(x), d)


def next_step(b: dict, done: str, now: pd.Timestamp) -> dict | None:
    if b["type"] == "best_three":
        signal, fill = month_sessions(pd.Period(done, "M") + 1)
        return {"date": str(fill.date()),
                "what": f"One of six parts is chosen anew, ranked at the close of {signal:%d %b}"}
    if b["type"] == "coin_trend":
        at = (now + pd.Timedelta(hours=5, minutes=59)).floor("6h") + pd.Timedelta(hours=1)
        return {"date": str(at.date()), "at": iso(at),
                "what": "A quarter of the book is decided anew, every six hours"}
    return None


def view_book(e: Engine, k: str) -> dict:
    cfg, b, st = e.cfg["books"][k], e.book(k), e.state
    prices = {s: e.latest(k, s) for s in b.net()}
    equity, daily = b.value(prices), st.daily[k]
    before, initial = daily[-1][1], float(cfg["initial"])
    rows = []
    for s, q in b.net().items():
        side, p = (1 if q > 0 else -1), prices[s]
        old, entry = e.price(k, s, cutoff(daily[-1][0])), b.entry[s]
        opened = utc(entry["time"]) > cutoff(daily[-1][0])
        base = entry["price"] if opened or not old else old
        groups = [g for g, x in b.parts.items() if s in x]
        rows.append({
            "symbol": s.removesuffix("USDT"), "name": None,
            "kind": "coin" if s.endswith("USDT") else "stock",
            "side": "long" if q > 0 else "short", "qty": _r(abs(q), 8),
            "entry": _r(entry["price"], 10),
            "entry_date": entry["date"], "price": _r(p, 10), "before": _r(old, 10),
            "value": _r(q * p, 2), "weight": _r(q * p / equity), "today": _r(side * (p / base - 1)),
            "today_usd": _r(q * (p - base), 2), "pnl": _r(side * (p / entry["price"] - 1)),
            "pnl_usd": _r(q * (p - entry["price"]), 2),
            "group": f"{len(groups)} of 6 parts" if cfg["type"] == "best_three" else None,
            "course": [[t, _r(x, 10)] for t, x in st.prices.get(s, [])[-60:]]})
    rows.sort(key=lambda r: -abs(r["value"]))
    trades = [t for t in st.trades if t["book"] == k]
    shown = [{"time": t["time"], "symbol": t["symbol"].removesuffix("USDT"), "name": None,
              "side": t["side"], "qty": _r(t["qty"], 8), "price": _r(t["price"], 10),
              "value": _r(t["value"], 2), "cost": _r(t["cost"], 3), "why": t["why"]}
             for t in trades[-SHOWN_TRADES:]][::-1]
    base = e.bench(k, None)
    bench = initial * base / st.bench0[k] if base else None
    is_open = e.stocks.is_open() if cfg["kind"] == "stocks" else True
    return {
        "id": k, "name": cfg["name"], "short": cfg["short"], "kind": cfg["kind"],
        "rule": " ".join(cfg["rule"].split()), "benchmark": cfg["benchmark"],
        "market": "open" if is_open else "closed", "asof": iso(e.now), "initial": initial,
        "equity": _r(equity, 2), "ret": _r(equity / initial - 1), "before": _r(before, 2),
        "today": _r(equity / before - 1), "today_usd": _r(equity - before, 2),
        "cash": _r(b.cash, 2), "long": _r(sum(r["value"] for r in rows if r["value"] > 0), 2),
        "short_": _r(sum(r["value"] for r in rows if r["value"] < 0), 2),
        "bench_ret": _r(bench / initial - 1) if bench else None,
        "daily": [[d, _r(v, 2)] for d, v, _ in daily],
        "bench": [[d, _r(x, 2)] for d, _, x in daily if x is not None],
        "course": st.course.get(k, []),
        "next": next_step(cfg, st.done.get(k, ""), e.now),
        "costs": _r(b.costs, 2), "funding": _r(b.funding, 2), "n_trades": b.n_trades,
        "positions": rows, "trades": shown,
        "waiting": e.waiting if cfg["type"] == "own" else [],
        # own trades this run has dealt with, booked or refused: what the list on GitHub holds
        # beyond them is still on its way (site/assets/desk-account-sent.js)
        **({"orders_done": sorted(filter(None, st.done.get(k, "").split(",")))}
           if cfg["type"] == "own" else {})}


def refusals(state: State, now: pd.Timestamp) -> list[str]:
    """Own trades that could not be booked, for a day at most and only until a later one was: then
    the owner has seen it and gone on."""
    booked = max((utc(t["time"]) for t in state.trades if t["why"] == "own trade"), default=None)
    return [f"Own trade in {x['symbol']} not booked: {x['why']}." for x in state.refused
            if now - utc(x["time"]) < pd.Timedelta(days=1)
            and (booked is None or booked <= utc(x["time"]))]


def view(e: Engine) -> dict:
    books = []
    for k in e.on:
        try:
            books.append(view_book(e, k))
        except Exception as exc:
            log.warning("book %s not shown: %s", k, exc)
            e.notes.append(f"{e.on[k]['short']}: no figures in this run.")
    total = {f: round(sum(b[f] for b in books), 2)
             for f in ("equity", "initial", "before", "today_usd", "cash")}
    days = sorted({d for b in books for d, _ in b["daily"]})
    by = [dict(map(tuple, b["daily"])) for b in books]
    daily = [[d, round(sum(x[d] for x in by), 2)] for d in days if all(d in x for x in by)]
    e.notes += refusals(e.state, e.now)
    times = sorted(set.intersection(*(set(t for t, _ in b["course"]) for b in books))
                   if books else set())
    now = [dict(map(tuple, b["course"])) for b in books]
    return {"schema": 1, "generated": iso(e.now), "start": e.cfg["start"],
            "every_minutes": e.cfg["every_minutes"], **total,
            "ret": _r(total["equity"] / total["initial"] - 1) if books else None,
            "today": _r(total["equity"] / total["before"] - 1) if books else None,
            "daily": daily, "course": [[t, round(sum(x[t] for x in now), 2)] for t in times],
            "books": books, "notes": sorted(set(e.notes))}


# ------------------------------------------------------------------ command
def sp500() -> list[str]:
    members, _ = paper.fetch_sp500(paper.load_state())
    if len(members) < 400:
        raise ValueError("no member list of the S&P 500")
    return paper.clean_members(members, set())


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.desk_account.run",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="site/data")
    ap.add_argument("--record", action="store_true", help="also write history/desk/ (committed)")
    ap.add_argument("--fresh", action="store_true", help="ignore the kept state, start again")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = yaml.safe_load(CONFIG.read_text())
    now = utc(paper.now_utc())
    if now < cutoff(cfg["start"]):
        print("the desk account has not begun")
        return 0
    e = Engine(cfg, None if args.fresh else load_state(), Stocks(now=now),
               Coins(cache=COIN_BARS, now=now), orders=load_orders(), members=sp500, now=now)
    state = e.run()
    save_state(state, CACHE)                               # first of all: what was booked is kept
    if args.record:
        save_state(state, RECORD, public=True)
    data = view(e)
    if not data["books"]:
        print("::warning::desk account: no book could be brought to now")
        return 1
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    paper.jdump(out / "desk_account.json", data)
    print("desk account: " + ", ".join(f"{b['short']} {len(b['positions'])} positions, "
                                       f"{b['n_trades']} trades" for b in data["books"])
          + "".join(f"; {n}" for n in data["notes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
