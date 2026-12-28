"""``python -m quantdesk.coin_demand.publish --private private_data --out site/data``

The one door between the private tables and the site: it takes ``coin_demand/book.json`` and nothing
else, and only if the file holds exactly what is agreed (docs/DESK_ACCOUNT.md, "The extra depot").
A key nobody has agreed on, such as a price or a quantity, stops it. Without the file, or with a
refused one, the site has no ``desk_extra.json`` and says so. The log names counts only.
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

NAME = "desk_extra.json"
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


def take(private: Path, out: Path) -> str:
    """Copy the file or say why not."""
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
    out.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return f"extra depot: {d['status']}, {len(d.get('positions', []))} positions"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.coin_demand.publish")
    ap.add_argument("--private", required=True, type=Path)
    ap.add_argument("--out", default="site/data", type=Path)
    a = ap.parse_args(argv)
    print(take(a.private, a.out))
    return 0


if __name__ == "__main__":
    sys.exit(main())
