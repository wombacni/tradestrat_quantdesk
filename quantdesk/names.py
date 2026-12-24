"""``site/data/names.json``: what every ticker the site prints stands for.

See docs/DASHBOARD.md, "Ticker names". Sources, in this order: ``config/instruments.yaml`` (every
non-stock symbol, by hand) and, for stocks, ``config/names.yaml``, the sector radar's members
(``<out>/radar/index.json``), ``config/member_names.yaml`` (index members) and the exchanges' symbol
directory that the radar build keeps in its cache (``directory.json``). Names only, no prices, no
network. A symbol without a name is listed with its kind alone; the page says "No name on file".
"""

from __future__ import annotations

import csv
import json
import logging
from pathlib import Path

import yaml

from . import private_overlay

log = logging.getLogger(__name__)

ROOT = Path(__file__).resolve().parent.parent
DIRECTORY = ROOT / "history" / "market_cache" / "radar" / "directory.json"
KINDS = ("stock", "etf", "index", "fx", "crypto", "future", "other")


def _read_yaml(path: Path) -> dict:
    return (yaml.safe_load(path.read_text(encoding="utf-8")) or {}) if path.exists() else {}


def _read_json(path: Path) -> dict:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _column(path: Path, column: str = "symbol") -> set[str]:
    if not path.is_file():
        return set()
    with path.open(newline="", encoding="utf-8") as fh:
        return {row[column] for row in csv.DictReader(fh) if row.get(column)}


def _split(values) -> set[str]:
    """Pair logs write "KO/PEP": both legs."""
    return {part.strip() for v in values for part in str(v).split("/") if part.strip()}


def config_symbols(root: Path = ROOT) -> set[str]:
    """Symbols written in the strategy, paper and market configs."""
    out: set[str] = set()
    cfg = _read_yaml(root / "config" / "strategies.yaml")
    for s in cfg.get("strategies", []):
        p = s.get("params", {})
        out.update(p.get("universe") or [], p.get("sector_etfs") or [])
        for pair in (p.get("pairs") or []) + (p.get("explicit_pairs") or []):
            out.update(pair)
        out.update(t for members in (p.get("groups") or {}).values() for t in members)
        if p.get("ticker"):
            out.add(p["ticker"])
    for book in _read_yaml(root / "config" / "paper.yaml").get("books", {}).values():
        universe = book.get("universe")
        out.update(universe if isinstance(universe, list) else (universe or {}).get("symbols", []))
        out.update(book.get("candidates", []))
        out.update(x for x in (book.get("defensive"), book.get("benchmark")) if x)
    market = _read_yaml(root / "config" / "market.yaml")
    out.update(t for group in market.get("groups", {}).values() for t in group)
    out.update(t for group in market.get("world", {}).values() for t in group)
    return {str(t) for t in out}


def paper_symbols(root: Path = ROOT) -> set[str]:
    """Symbols of the committed paper files: fills, orders, intents, holdings."""
    out: set[str] = set()
    paper = root / "history" / "paper"
    for name in ("alpaca_fills.csv", "orders.csv", "allocations.csv"):
        out |= _column(paper / "gen2" / name)
    for path in paper.glob("**/model_*.csv"):
        with path.open(newline="", encoding="utf-8") as fh:
            for row in csv.DictReader(fh):
                out.update(x.split(":")[0] for x in (row.get("holdings") or "").split("|") if x)
    for unit in _read_json(paper / "gen2" / "ledger.json").get("units", {}).values():
        out.update(unit.get("pos", {}))
    for path in (paper / "gen2" / "intents").glob("*.json"):
        day = _read_json(path)
        for book in day.get("intents", {}).values():
            out.update(book)
        out.update(o["symbol"] for o in day.get("orders", []))
    return _split(out)


def history_symbols(root: Path = ROOT) -> set[str]:
    """Symbols of the committed trade logs and paper files (and of a private build's trade logs)."""
    out: set[str] = set()
    for path in (root / "history" / "snapshots").glob("*/*/trades.csv"):
        out |= _column(path)
    private = private_overlay.root()
    if private is not None:
        for path in private.glob("records/*/*/trades.csv"):
            out |= _column(path)
    return _split(out) | paper_symbols(root)


def _market_pages(root: Path) -> set[str]:
    market = _read_yaml(root / "config" / "market.yaml")
    parts = (market.get(part, {}) for part in ("groups", "world"))
    return {str(t) for part in parts for group in part.values() for t in group}


def build_names(out: str | Path, *, root: Path = ROOT, directory: str | Path = DIRECTORY) -> dict:
    """The lookup: ``{"schema": 1, "names": {symbol: {name?, kind, about?, page?, listed?}}}``.

    ``page`` is the site's own detail page; ``listed`` marks a name taken from today's symbol
    directory, which may not be the company an old trade was in."""
    instruments = _read_yaml(root / "config" / "instruments.yaml")
    given = _read_yaml(root / "config" / "names.yaml")
    index = _read_yaml(root / "config" / "member_names.yaml")
    radar = _read_json(Path(out) / "radar" / "index.json")
    stocks = radar.get("stocks", {})
    members = {} if radar.get("synthetic") else dict(zip(stocks.get("t", []), stocks.get("n", []),
                                                         strict=False))
    radar_pages = set(stocks.get("t", []))
    listed = _read_json(Path(directory))
    reused = {r.get("ticker") for r in
              _read_yaml(root / "config" / "ticker_changes.yaml").get("symbol_reuse", []) or []}
    pages = _market_pages(root)

    members = {**index, **members}
    symbols = config_symbols(root) | history_symbols(root) | {str(k) for k in instruments} \
        | {str(k) for k in given} | {str(k) for k in index} | radar_pages
    names = {}
    for sym in sorted(symbols):
        entry: dict = {}
        if sym in instruments:
            entry.update(instruments[sym])
        else:
            other = listed.get(sym) or []
            name = given.get(sym) or members.get(sym) or (other[0] if other else None)
            entry["kind"] = "etf" if len(other) > 1 and other[1] == "etf" else "stock"
            if sym.startswith("^"):
                entry["kind"] = "index"
            if name:
                entry["name"] = str(name)
                if sym in reused or not (sym in given or sym in members):
                    entry["listed"] = True
        if sym in pages:
            entry["page"] = f"#/markets/{sym}"
        elif sym in radar_pages:
            entry["page"] = f"#/markets/stock/{sym}"
        names[sym] = entry
    return {"schema": 1, "names": names}


def write_names(out: str | Path) -> int:
    """Write ``<out>/names.json``; returns how many symbols have a name. Logs counts only."""
    data = build_names(out)
    Path(out).mkdir(parents=True, exist_ok=True)
    (Path(out) / "names.json").write_text(
        json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    named = sum(1 for e in data["names"].values() if e.get("name"))
    log.info("ticker names: %d of %d symbols named", named, len(data["names"]))
    return named
