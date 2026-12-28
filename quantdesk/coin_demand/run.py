"""``python -m quantdesk.coin_demand.run --folder coin_demand [--no-pull]``: the extra depot's run.

It works on a folder of the owner's PRIVATE repository: pulls the days that are missing, works the
depot out anew and writes ``book.json`` (the only file the site takes, and only the private site)
and ``state.json``. Safe to start as often as one likes: without a new day it changes nothing. The
log names counts only.
"""

from __future__ import annotations

import argparse
import csv
import json
import logging
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import book, rule
from .fetch import Archive, Coinbase, NotYet, Stop, day_rows, new_symbols, true_funding
from .tables import DAY, H, Tables, days_there, plain, read_days, unit, write_day

log = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
CONFIG = ROOT / "config" / "coin_demand.yaml"
UNIVERSE = ROOT / "config" / "crypto_archive.yaml"
SCHEMA = 2
SHOWN_TRADES = 300


def now_utc() -> pd.Timestamp:
    return pd.Timestamp.now("UTC").tz_localize(None)


def iso(t: pd.Timestamp) -> str:
    return f"{t:%Y-%m-%dT%H:%M:%SZ}"


def jdump(path: Path, data) -> None:
    part = path.with_suffix(".part")
    part.write_text(json.dumps(data, ensure_ascii=False, allow_nan=False, indent=1) + "\n",
                    encoding="utf-8")
    part.rename(path)


def load(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


# ---------------------------------------------------------------- true funding by the month
def write_funding(folder: Path, month: str, got: dict) -> None:
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / f"{month}.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(["symbol", "every", "paid"])
        for s, (every, rates) in sorted(got.items()):
            w.writerow([s, every, " ".join(f"{t:%dT%H}:{r:.7g}" for t, r in rates.items())])


def read_funding(folder: Path) -> dict[str, dict[str, dict]]:
    """{month: {symbol: {time: rate}}}"""
    out = {}
    for f in sorted(folder.glob("????-??.csv")):
        with open(f, newline="", encoding="utf-8") as fh:
            out[f.stem] = {
                r["symbol"]: {pd.Timestamp(f"{f.stem}-{x[:2]}") + int(x[3:5]) * H: float(x[6:])
                              for x in r["paid"].split()} for r in csv.DictReader(fh)}
    return out


# ---------------------------------------------------------------- pull
def pull(folder: Path, cfg: dict, archive: Archive, coinbase: Coinbase, now: pd.Timestamp) -> int:
    """The days that are missing, oldest first, each kept as soon as it is there."""
    state = load(folder / "state.json")
    days = days_there(folder / "days")
    if not days or not state.get("symbols"):
        raise SystemExit("no tables to go on from: lay the seed into the folder first")
    if state["through"] != f"{days[-1]:%Y-%m-%d}":
        raise SystemExit("state.json and the tables end on different days")
    n, todo = 0, pd.date_range(days[-1] + DAY, now.normalize() - DAY, freq="D")
    if len(todo):
        try:
            new = new_symbols(archive, state, cfg, yaml.safe_load(UNIVERSE.read_text()))
            log.info("new coins on the list: %d", new)
        except (Stop, RuntimeError) as exc:
            log.warning("the list of coins could not be read (%s); the known ones go on", exc)
        T = cfg["tables"]
        rows = read_days(folder / "days", T["spread_days"] + T["wide_keeps_days"])
        dollars = rows.pivot(index="day", columns="coin", values="usd")
    for day in todo[:cfg["fetch"]["most_days"]]:
        try:
            made, known = day_rows(day, state, dollars, archive, coinbase, cfg, now)
        except NotYet as exc:
            log.info("%s", exc)
            break
        except (Stop, RuntimeError) as exc:            # what is there is kept; a later run goes on
            log.warning("::warning::%s not taken: %s", f"{day:%Y-%m-%d}", exc)
            break
        q = pd.Series({r["coin"]: r["usd"] for r in made})
        dollars = pd.concat([dollars, q.to_frame(day).T])
        write_day(folder / "days", day, made)
        state["symbols"] |= known
        state["through"] = f"{day:%Y-%m-%d}"
        jdump(folder / "state.json", state)
        log.info("%s: %d coins, %d of them large, %d with Coinbase", state["through"], len(made),
                 sum(np.isfinite(r.get("spread", np.nan)) for r in made),
                 sum("us_close" in r for r in made))
        n += 1
    try:
        months(folder, cfg, state, archive, now)
    except (Stop, RuntimeError) as exc:
        log.warning("::warning::true funding not taken: %s", exc)
    jdump(folder / "state.json", state)
    return n


def months(folder: Path, cfg: dict, state: dict, archive: Archive, now: pd.Timestamp) -> None:
    """The true funding of ended months since the start, once the archive has it: kept for the coins
    the rule could hold; of all large coins the hours between two payments are noted."""
    if not cfg["start"]:
        return
    for m in pd.period_range(cfg["start"], now.to_period("M") - 1, freq="M"):
        if (folder / "funding" / f"{m}.csv").exists():
            continue
        rows = read_days(folder / "days")
        T = Tables(rows, cfg["tables"])
        able = rule.eligible(T.close, T.usd, T.spread, cfg["rule"])
        near = (T.days.to_period("M") == m) | (able.index.to_period("M") == m)
        able = {plain(c) for c in able.columns[able[near].any()]}
        rows = rows[(rows.day.dt.to_period("M") == m) & rows.spread.notna()]
        got = true_funding(str(m), sorted({plain(c) for c in rows.coin} | able), archive,
                           late=now > m.end_time + pd.Timedelta(days=20))
        if got is None:
            log.info("true funding of %s is not out yet", m)
            continue
        write_funding(folder / "funding", str(m), {s: g for s, g in got.items() if s in able})
        for s, (every, _) in got.items():
            if every:
                state["symbols"][s]["every"] = every
        log.info("true funding of %s: %d coins", m, len(got))


# ---------------------------------------------------------------- the depot
def positions_by_day(folder: Path, cfg: dict, state: dict) -> tuple[Tables, pd.DataFrame]:
    """(tables, position held by decision) from the seed on. Stops when the past comes out
    differently from the run before: a rule that is being watched may not change behind."""
    T = Tables(read_days(folder / "days"), cfg["tables"])
    seed = state["seed"]
    after = pd.Timestamp(seed["day"])
    own = pd.Series({pd.Timestamp(d): np.nan if v is None else v for d, v in seed["own"]},
                    dtype=float)
    target, ok, _ = rule.targets(T, cfg["rule"], own)
    held = rule.path(target, ok, cfg["rule"], seed["held"], after)
    old = state.get("check")
    if old:
        then = pd.Series(old["held"], dtype=float)
        gap = held.loc[pd.Timestamp(old["day"])].sub(then, fill_value=0).abs().max()
        if not gap < 1e-6:
            raise SystemExit("the positions of an earlier day came out differently: the tables or "
                             "the rule have changed. Nothing was written.")
    last = held.iloc[-1]
    state["check"] = {"day": f"{held.index[-1]:%Y-%m-%d}",
                      "held": {s: round(float(w), 10) for s, w in last[last != 0].items()}}
    return T, held


def _r(x, digits: int = 6):
    return round(float(x), digits)


def view(T: Tables, held: pd.DataFrame, true: dict, cfg: dict, now: pd.Timestamp) -> dict:
    """``book.json``, in the form of a book of the desk account (docs/DESK_ACCOUNT.md): the depot at
    the end of the last day, with every position's price, entry and profit, and the latest trades.
    It holds prices of Binance: only the private site may show it. Prices and quantities are those
    of one coin, also where the contract is for a thousand. On the day of the start, before its
    table is there, ``through`` lies before it and the entries are provisional (book.first)."""
    start, end = pd.Timestamp(cfg["start"]) if cfg["start"] else None, T.days[-1] + DAY
    money = float(cfg["initial"])
    head = {"schema": SCHEMA, "id": "america", "name": cfg["name"], "generated": iso(now),
            "start": f"{start:%Y-%m-%d}" if start is not None else None, "initial": money}
    if start is None or start > end:
        return {**head, "status": "waiting"}
    last, day = T.prices.loc[end], T.days[-1]
    if start == end:
        c = book.first(T, held, start, money, cfg["rule"])
        value = c.cash + float((c.qty * last).sum())
    else:
        c = book.run(T, held, start, money, true, cfg["rule"])
        value = c.daily[-1][1]
    before = c.daily[-2][1] if len(c.daily) > 1 else money
    old, rows, decided = T.prices.loc[day], [], held.loc[max(start, day)]
    for s in c.qty.index[c.qty != 0]:
        q, p, e, (coin, size) = c.qty[s], last[s], c.entry[s], unit(s)
        side = 1 if q > 0 else -1
        base = e["price"] if pd.Timestamp(e["time"][:-1]) > day else old[s]
        rows.append({
            "symbol": coin, "kind": "coin", "side": "long" if q > 0 else "short",
            "qty": _r(abs(q) * size, 8), "entry": _r(e["price"] / size, 12),
            "entry_date": e["date"], "price": _r(p / size, 12), "before": _r(old[s] / size, 12),
            "value": _r(q * p, 2), "weight": _r(q * p / value), "share": _r(decided[s]),
            "today": _r(side * (p / base - 1)), "today_usd": _r(q * (p - base), 2),
            "pnl": _r(side * (p / e["price"] - 1)), "pnl_usd": _r(q * (p - e["price"]), 2)})
    rows.sort(key=lambda r: -abs(r["value"]))
    trades = [{"time": t["time"], "symbol": unit(t["symbol"])[0], "side": t["side"],
               "qty": _r(t["qty"] * unit(t["symbol"])[1], 8),
               "price": _r(t["price"] / unit(t["symbol"])[1], 12), "value": _r(t["value"], 2),
               "cost": _r(t["cost"], 3), "why": t["why"]} for t in c.trades[-SHOWN_TRADES:]][::-1]
    shown = trades[-1]["time"][:10] if len(c.trades) > SHOWN_TRADES else head["start"]
    at_end = c.qty * last
    return {**head, "status": "running", "through": f"{day:%Y-%m-%d}", "asof": iso(end),
            "filled": iso(c.filled), "equity": _r(value, 2), "ret": _r(value / money - 1),
            "before": _r(before, 2), "today": _r(value / before - 1),
            "today_usd": _r(value - before, 2), "cash": _r(c.cash, 2),
            "long": _r(at_end[at_end > 0].sum(), 2), "short_": _r(at_end[at_end < 0].sum(), 2),
            "daily": [[f"{start - DAY:%Y-%m-%d}", money], *([d, _r(v, 2)] for d, v in c.daily)],
            "costs": _r(c.costs, 2), "funding": _r(c.funding, 2),
            "funding_provisional": _r(c.provisional, 2),
            "corrections": [[m, _r(v, 2)] for m, v in sorted(c.correction.items())],
            "realised": _r(c.realised, 2),
            "open_result": _r(sum(c.qty[s] * (last[s] - c.entry[s]["price"])
                                  for s in c.qty.index[c.qty != 0]), 2),
            "n_trades": c.n_trades, "positions": rows, "trades": trades,
            # by day: number, dollars and cost of the trades that are not listed
            "small": [[d, n, _r(v, 2), _r(k, 3)] for d, (n, v, k) in sorted(c.small.items())
                      if d >= shown]}


def note_start(state: dict, start: str | None) -> None:
    """The start is noted by the first run that sees it. It may not lie before the tables' last day
    (that would fill in a past) and may not be changed once the depot has begun."""
    old, last = state.get("start"), state["through"]
    if old == start:
        return
    if old and old <= last:
        raise SystemExit("the depot has begun: its start may not be changed")
    if start and start < last:
        raise SystemExit(f"start lies before {last}, the last day of the tables: nothing of the "
                         "past is filled in. Set the day of today.")
    state["start"] = start


def compute(folder: Path, cfg: dict, now: pd.Timestamp) -> dict:
    state = load(folder / "state.json")
    note_start(state, cfg["start"] and str(cfg["start"]))
    T, held = positions_by_day(folder, cfg, state)
    shown = view(T, held, read_funding(folder / "funding"), cfg, now)
    old = load(folder / "book.json")
    if {**old, "generated": 0} != {**shown, "generated": 0}:     # nothing new, nothing to commit
        jdump(folder / "book.json", shown)
    (folder / "positions.json").unlink(missing_ok=True)          # of an earlier form of this code
    jdump(folder / "state.json", state)
    return shown


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.coin_demand.run",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--folder", required=True, type=Path, help="coin_demand/ of the private clone")
    ap.add_argument("--no-pull", action="store_true", help="work out only, fetch nothing")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if a.folder.resolve().is_relative_to(ROOT):
        raise SystemExit("this folder lies in the public repository: the tables may not go there")
    cfg, now = yaml.safe_load(CONFIG.read_text()), now_utc()
    if not a.no_pull:
        n = pull(a.folder, cfg, Archive(cfg["fetch"]), Coinbase(cfg["fetch"]), now)
        print(f"days taken: {n}")
    b = compute(a.folder, cfg, now)
    print(f"extra depot: {b['status']}" + (f", through {b['through']}, {len(b['positions'])} "
                                           "positions" if b["status"] == "running" else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
