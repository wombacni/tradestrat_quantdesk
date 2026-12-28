"""The paper account during the day: value, positions and their course, read from Alpaca.

``python -m quantdesk.paper_live --out site/data`` writes ``paper_live.json`` (docs/DASHBOARD.md,
"Paper account during the day"). It only reads: the client refuses every order. It decides
nothing, writes nothing to ``history/`` and prints no value of the account (the logs are public).
Runs with every build of the private site, about every 30 minutes (pages.yml).
"""

from __future__ import annotations

import argparse
import logging
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd

from quantdesk import paper

ET = paper.ET
BAR = "30Min"
SCHEMA = 1


def _num(x) -> float | None:
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if pd.notna(v) else None


def _iso(t) -> str:
    return pd.Timestamp(t).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def account_course(raw: dict, last: float | None) -> list[list]:
    """``[[time, value]]`` from Alpaca's portfolio history; empty points are left out."""
    rows = []
    for t, v in zip(raw.get("timestamp") or [], raw.get("equity") or [], strict=False):
        value = _num(v)
        if value:                                   # Alpaca answers 0 or null before the open
            rows.append([_iso(pd.Timestamp(int(t), unit="s", tz="UTC")), round(value, 2)])
    if last and rows and abs(rows[0][1] / last - 1) > 0.5:
        return []                                   # another account's or a reset account's history
    return rows


def symbol_courses(bars: dict, day: str) -> dict[str, list[list]]:
    """``{symbol: [[time, price]]}`` of the session ``day``: the end of each bar and its close."""
    out = {}
    for s, rows in bars.items():
        course = []
        for b in rows:
            start = pd.Timestamp(b["t"])
            local = start.tz_convert(ET)
            minutes = local.hour * 60 + local.minute
            if str(local.date()) == day and 570 <= minutes < 960:       # 9:30 to 16:00
                course.append([_iso(start + pd.Timedelta(BAR)), _num(b["c"])])
        if course:
            out[s] = course
    return out


def position_row(p: dict) -> dict:
    qty, price, before = _num(p.get("qty")), _num(p.get("current_price")), _num(
        p.get("lastday_price"))
    return {"symbol": p["symbol"], "qty": qty, "price": price, "before": before,
            "value": _num(p.get("market_value")), "today": _num(p.get("change_today")),
            "today_usd": _num(p.get("unrealized_intraday_pl")),
            "since_entry": _num(p.get("unrealized_plpc")),
            "since_entry_usd": _num(p.get("unrealized_pl"))}


def build(client, cfg: dict, now: datetime | None = None) -> dict:
    """The content of ``paper_live.json``. Account and positions are required, the courses not."""
    now = pd.Timestamp(now or paper.now_utc())
    clock, account = client.clock(), client.account()
    rows = [position_row(p) for p in client.positions()]
    rows.sort(key=lambda r: -abs(r["value"] or 0))
    equity, before = _num(account.get("equity")), _num(account.get("last_equity"))
    out = {"schema": SCHEMA, "generated": _iso(now), "open": bool(clock.get("is_open")),
           "feed": cfg["alpaca"]["intraday_feed"], "every_minutes": 30,
           "equity": equity, "before": before, "cash": _num(account.get("cash")),
           "today": equity / before - 1 if equity and before else None,
           "today_usd": round(equity - before, 2) if equity and before else None,
           "positions": rows, "session": None, "course": [], "notes": []}
    try:
        course = account_course(client.get("/v2/account/portfolio/history", period="1D",
                                           timeframe="15Min",
                                           intraday_reporting="market_hours"), before)
    except Exception as exc:                        # the figures above still stand
        course = []
        out["notes"].append(f"no course of the account: {paper.safe_error(exc)}")
    out["course"] = course
    day = (str(pd.Timestamp(course[-1][0]).tz_convert(ET).date()) if course
           else str(now.tz_convert(ET).date()))
    out["session"] = day
    symbols = [r["symbol"] for r in rows]
    if symbols:
        try:
            start = pd.Timestamp(f"{day} 09:30", tz=ET)
            end = min(start + pd.Timedelta(hours=6, minutes=30), now)
            got = client.bars(symbols, BAR, _iso(start), _iso(end),
                              out["feed"]) if end > start else {}
            courses = symbol_courses(got, day)
        except Exception as exc:
            courses = {}
            out["notes"].append(f"no course of the positions: {paper.safe_error(exc)}")
        for r in rows:
            r["course"] = courses.get(r["symbol"], [])
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.paper_live",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--out", default="site/data")
    ap.add_argument("--config", default=str(paper.CONFIG_PATH))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = paper.load_config(args.config)
    target = Path(args.out) / "paper_live.json"
    client = paper.Alpaca.from_env(cfg, read_only=True)
    if client is None:
        print("no Alpaca keys: the paper page shows the last close only")
        return 0
    try:
        data = build(client, cfg)
    except Exception as exc:
        print(f"::warning::paper account not read: {paper.safe_error(exc)}")
        return 1
    target.parent.mkdir(parents=True, exist_ok=True)
    paper.jdump(target, data)
    print(f"wrote {target.name}: {len(data['positions'])} positions, "
          f"{len(data['course'])} points of the account, session {data['session']}"
          + "".join(f"; {n}" for n in data["notes"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
