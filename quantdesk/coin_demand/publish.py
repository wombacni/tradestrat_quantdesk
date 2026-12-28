"""``python -m quantdesk.coin_demand.publish --private private_data --out site/data``

The one door between the private tables and the site: it takes ``coin_demand/book.json`` and nothing
else, and only if the file holds exactly what is agreed (docs/DESK_ACCOUNT.md, "The extra depot").
A key nobody has agreed on, such as a price or a quantity, stops it. Without the file, or with a
refused one, the site has no ``desk_extra.json`` and says so. The log names counts only.

Between two days of the archive it adds ``estimate``: what the depot is worth about now, with the
positions of the last day at the spot prices of Binance's public address for market data. Coins
without a spot pair stay at their last price. An estimate only: nothing is decided or booked from
it, and the next day of the archive replaces it. No price leaves this module.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from datetime import UTC, datetime
from pathlib import Path

NAME = "desk_extra.json"
SPOT = "https://data-api.binance.vision/api/v3/ticker/price"   # Binance's own, market data only
TEXT = {"id", "name", "generated", "start", "status", "through", "asof", "filled"}
MONEY = {"schema", "initial", "equity", "ret", "before", "last_day", "last_day_usd", "long",
         "short_", "costs", "funding", "funding_provisional", "n_trades"}
PAIRS = {"daily": r"\d{4}-\d\d-\d\d", "corrections": r"\d{4}-\d\d"}      # [day or month, dollars]
POSITION = {"symbol": str, "side": str, "weight": float, "value": float, "change": float}
RUNNING = TEXT | MONEY | set(PAIRS) | {"positions"}
WAITING = {"schema", "id", "name", "generated", "start", "initial", "status"}


def _number(x) -> bool:
    return isinstance(x, (int, float)) and not isinstance(x, bool)


def problem(d) -> str | None:
    """What is wrong with the file, in words without any value of it; None when it may pass."""
    if not isinstance(d, dict) or d.get("schema") != 1:
        return "another form of the file"
    want = {"waiting": WAITING, "running": RUNNING}.get(d.get("status"))
    if want is None or set(d) != want:
        return "keys that are not agreed, or missing ones"
    if any(not (isinstance(d[k], str) or (k == "start" and d[k] is None)) for k in TEXT & want):
        return "a text that is none"
    if any(not _number(d[k]) for k in MONEY & want):
        return "a number that is none"
    if d["status"] == "waiting":
        return None
    for k, day in PAIRS.items():
        if any(not (isinstance(r, list) and len(r) == 2 and re.fullmatch(day, str(r[0]))
                    and _number(r[1])) for r in d[k]):
            return f"a row of {k} in another form"
    for p in d["positions"]:
        if set(p) != set(POSITION) or p["side"] not in ("long", "short") or any(
                not (_number(p[k]) if t is float else isinstance(p[k], str))
                for k, t in POSITION.items()):
            return "a position in another form"
    return None


def spot_prices() -> dict[str, float]:
    ask = urllib.request.Request(SPOT, headers={"User-Agent": "quantdesk"})
    with urllib.request.urlopen(ask, timeout=20) as r:
        return {x["symbol"]: float(x["price"]) for x in json.load(r)}


def estimate(book: dict, held: dict, prices, now: datetime) -> dict | None:
    """``{equity, ret, time, live}``, ``live`` the share of the money in coins with a price of now.
    None when the positions are of another day than the book, or less than half can be valued."""
    if book.get("status") != "running" or held.get("asof") != book["asof"]:
        return None
    spot = prices()
    gain = live = gross = 0.0
    for p in held["positions"]:
        there, value = spot.get(f"{p['base']}USDT", 0.0) * p["unit"], p["qty"] * p["price"]
        gross += abs(value)
        # far off the last price: another coin of the same name, or a new unit of the price
        if there > 0 and 1 / 3 < there / p["price"] < 3:
            live += abs(value)
            gain += p["qty"] * (there - p["price"])
    if not gross or live < gross / 2:
        return None
    equity = book["equity"] + gain
    return {"equity": round(equity, 2), "ret": round(equity / book["initial"] - 1, 6),
            "time": f"{now:%Y-%m-%dT%H:%M:%SZ}", "live": round(live / gross, 2)}


def with_estimate(d: dict, private: Path, prices=spot_prices) -> dict:
    f = private / "coin_demand" / "positions.json"
    if d["status"] != "running" or not f.is_file():
        return d
    try:
        e = estimate(d, json.loads(f.read_text(encoding="utf-8")), prices, datetime.now(UTC))
    except (OSError, ValueError, KeyError, TypeError):      # without it the last day stands
        return d
    return d | {"estimate": e} if e else d


def take(private: Path, out: Path, prices=spot_prices) -> str:
    """Copy the file, with an estimate of now, or say why not."""
    target = out / NAME
    target.unlink(missing_ok=True)                   # never the file of an earlier build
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
    d = with_estimate(d, private, prices)
    out.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return (f"extra depot: {d['status']}, {len(d.get('positions', []))} positions, "
            f"{'with' if 'estimate' in d else 'without'} an estimate of now")


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.coin_demand.publish")
    ap.add_argument("--private", required=True, type=Path)
    ap.add_argument("--out", default="site/data", type=Path)
    a = ap.parse_args(argv)
    print(take(a.private, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
