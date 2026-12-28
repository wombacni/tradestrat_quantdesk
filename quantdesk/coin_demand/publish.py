"""``python -m quantdesk.coin_demand.publish --private private_data --out site/data``

The one door between the private tables and the site: it takes ``coin_demand/book.json`` and nothing
else, only if the file holds exactly what is agreed (docs/DESK_ACCOUNT.md, "The extra depot"), and
only for the private site: the file holds prices of Binance, which may not be passed on. Unless
``PUBLIC_SITE`` is ``off`` everything is refused. Without the file, or with a refused one, the site
has no ``desk_extra.json`` and says so. The log names counts only.

Between two days of the archive it adds ``estimate``: what the depot and each position are worth
about now, with the positions of the last day at the spot prices of Binance's public address for
market data. Coins without a spot pair stay at their last price. An estimate only: nothing is
decided or booked from it, and the next day of the archive replaces it.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

NAME = "desk_extra.json"
SPOT = "https://data-api.binance.vision/api/v3/ticker/price"   # Binance's own, market data only
WAITING = {"schema": int, "id": str, "name": str, "generated": str, "start": str, "initial": float,
           "status": str}
MONEY = ("equity", "ret", "before", "today", "today_usd", "cash", "long", "short_", "costs",
         "funding", "funding_provisional", "realised", "open_result", "n_trades")
DAY, MONTH = re.compile(r"\d{4}-\d\d-\d\d"), re.compile(r"\d{4}-\d\d")
ROWS = {"daily": (DAY, 1), "corrections": (MONTH, 1), "small": (DAY, 3)}  # [date, numbers ...]
POSITION = {"symbol": str, "kind": str, "side": ("long", "short"), "qty": float, "entry": float,
            "entry_date": DAY, "price": float, "before": float, "value": float, "weight": float,
            "share": float, "today": float, "today_usd": float, "pnl": float, "pnl_usd": float}
TRADE = {"time": str, "symbol": str, "side": ("buy", "sell"), "qty": float, "price": float,
         "value": float, "cost": float, "why": str}
LISTS = {"positions": POSITION, "trades": TRADE}
RUNNING = {**WAITING, "through": DAY, "asof": str, "filled": str, **dict.fromkeys(MONEY, float)}


def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def _fits(x, kind) -> bool:
    if kind in (int, float):
        return _number(x)
    if isinstance(kind, tuple):
        return x in kind
    return isinstance(x, str) and (kind is str or bool(kind.fullmatch(x)))


def problem(d) -> str | None:
    """What is wrong with the file, in words without any value of it; None when it may pass."""
    if not isinstance(d, dict) or d.get("status") not in ("waiting", "running"):
        return "another form of the file"
    run = d["status"] == "running"
    if d.get("schema") not in ((2,) if run else (1, 2)):       # before the start both forms agree
        return "another form of the file"
    want = RUNNING if run else WAITING
    if set(d) != set(want) | (set(ROWS) | set(LISTS) if run else set()):
        return "keys that are not agreed, or missing ones"
    if any(not _fits(d[k], t) for k, t in want.items() if k != "start" or d[k] is not None):
        return "a figure or text in another form"
    if not run:
        return None
    for k, (day, n) in ROWS.items():
        if any(not (isinstance(r, list) and len(r) == n + 1 and _fits(r[0], day)
                    and all(map(_number, r[1:]))) for r in d[k]):
            return f"a row of {k} in another form"
    for k, form in LISTS.items():
        if any(not isinstance(p, dict) or set(p) != set(form)
               or any(not _fits(p[f], t) for f, t in form.items()) for p in d[k]):
            return f"one of the {k} in another form"
    return None


def spot_prices() -> dict[str, float]:
    ask = urllib.request.Request(SPOT, headers={"User-Agent": "quantdesk"})
    with urllib.request.urlopen(ask, timeout=20) as r:
        return {x["symbol"]: float(x["price"]) for x in json.load(r)}


def estimate(book: dict, prices, now: datetime) -> dict | None:
    """The depot at the prices of now: ``{time, live, equity, ret, today, today_usd, long, short_,
    positions}``. ``live``: the share of the money in coins with a price of now. ``positions``: in
    the order of the book, null for a coin that keeps its last price; ``today`` is since the end of
    the last day. None when less than half of the money can be valued."""
    if book.get("status") != "running" or not book["positions"]:
        return None
    spot, rows, live, gross = prices(), [], 0.0, 0.0
    for p in book["positions"]:
        there, side = spot.get(f"{p['symbol']}USDT", 0.0), 1 if p["side"] == "long" else -1
        gross += abs(p["value"])
        # far off the last price: another coin of the same name, or a new unit of the price
        if not (there > 0 and 1 / 3 < there / p["price"] < 3):
            rows.append(None)
            continue
        live += abs(p["value"])
        q = side * p["qty"]
        rows.append({"price": there, "value": round(q * there, 2),
                     "today": round(side * (there / p["price"] - 1), 6),
                     "today_usd": round(q * (there - p["price"]), 2),
                     "pnl": round(side * (there / p["entry"] - 1), 6),
                     "pnl_usd": round(q * (there - p["entry"]), 2)})
    if live < gross / 2:
        return None
    gain = sum(r["today_usd"] for r in rows if r)
    values = [(r or p)["value"] for r, p in zip(rows, book["positions"], strict=True)]
    equity = book["equity"] + gain
    return {"time": f"{now:%Y-%m-%dT%H:%M:%SZ}", "live": round(live / gross, 2),
            "equity": round(equity, 2), "ret": round(equity / book["initial"] - 1, 6),
            "today": round(gain / book["equity"], 6), "today_usd": round(gain, 2),
            "long": round(sum(v for v in values if v > 0), 2),
            "short_": round(sum(v for v in values if v < 0), 2), "positions": rows}


def with_estimate(d: dict, prices=spot_prices) -> dict:
    try:
        e = estimate(d, prices, datetime.now(UTC))
    except (OSError, ValueError, KeyError, TypeError, ZeroDivisionError):
        return d                                            # without it the last day stands
    return d | {"estimate": e} if e else d


def take(private: Path, out: Path, prices=spot_prices, public: bool = False) -> str:
    """Copy the file, with an estimate of now, or say why not."""
    target = out / NAME
    target.unlink(missing_ok=True)                   # never the file of an earlier build
    if public:
        return "::warning::extra depot refused: this build may be published"
    f = private / "coin_demand" / "book.json"
    if not f.is_file():
        return "::warning::extra depot: no file in the private repository; the page says so"
    try:
        d = json.loads(f.read_text(encoding="utf-8"))
    except ValueError:
        return "::warning::extra depot refused: not a JSON file"
    wrong = problem(d)
    if wrong:
        return f"::warning::extra depot refused: {wrong}"
    d = with_estimate(d, prices)
    out.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return (f"extra depot: {d['status']}, {len(d.get('positions', []))} positions, "
            f"{'with' if 'estimate' in d else 'without'} an estimate of now")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.coin_demand.publish")
    ap.add_argument("--private", required=True, type=Path)
    ap.add_argument("--out", default="site/data", type=Path)
    a = ap.parse_args(argv)
    print(take(a.private, a.out, public=os.environ.get("PUBLIC_SITE") != "off"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
