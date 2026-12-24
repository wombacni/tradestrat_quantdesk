"""Execution log of the paper book (department review 2026-12, team C, finding 8).

Eight fields to compare the paper account with the model, in two NEW sets of files beside the
ones the jobs already write (no existing file or column changes):

- ``gen<N>/trade_log/<day>-<time>.json``, one per executing trade run, written at its end: quotes
  at the decision, target against whole-share weight, submit and accept times, why nothing was
  done.
- ``gen<N>/exec_log/<day>.json``, written by the close job: consolidated-tape high, low and last at
  the decision time, closing auction, next open, how each order ended, dividends and modelled
  fees, missed-window flag, the model book's return of the same trade. What is not known yet is
  ``null`` with a ``reason``; later runs fill it in and never overwrite a value.

Nothing here decides or changes an order, and nothing here may stop a job: every failure becomes a
``null`` with a reason. No account value, key or broker message body is written to the log output.
"""

from __future__ import annotations

import json
import logging
import math
import re
from pathlib import Path

import pandas as pd

from . import paper as P
from . import paper_ledger as L

log = logging.getLogger("quantdesk.paper")

RETRY_SESSIONS = 10                 # how long the close job tries to fill in a missing value
FINAL = {"filled", "rejected at submission", "canceled", "expired", "rejected"}


def _now() -> str:
    return P.now_utc().isoformat()


def _num(x) -> float | None:
    """A positive finite number, else None (the broker sends 0 for "no quote")."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v > 0 else None


def _why(exc: Exception) -> str:
    """A short reason without the broker's response body."""
    m = re.search(r"-> (\d{3})", str(exc))
    return f"request failed (HTTP {m[1]})" if m else f"request failed ({type(exc).__name__})"


def reject_reason(exc: Exception) -> str:
    """HTTP status, Alpaca code and message of a refused order; amounts are blanked."""
    text = str(exc)
    status = re.search(r"-> (\d{3})", text)
    code = re.search(r'"code"\s*:\s*(\d+)', text)
    msg = re.search(r'"message"\s*:\s*"([^"]*)', text)
    parts = [f"HTTP {status[1]}" if status else type(exc).__name__]
    if code:
        parts.append(f"code {code[1]}")
    if msg:
        parts.append(re.sub(r"\$?\d[\d,]*\.\d+|\$?\d{4,}", "#", msg[1]))
    return ", ".join(parts)


# ----------------------------------------------------------------------------- trade job
def quote_map(snaps) -> dict:
    try:
        return {s: v.get("latestQuote") for s, v in snaps.items()}
    except AttributeError:
        return {}


def quote_row(q: dict | None, feed: str) -> dict:
    q = q if isinstance(q, dict) else {}
    bid, ask = _num(q.get("bp")), _num(q.get("ap"))
    row = {"bid": bid, "ask": ask, "quote_time": q.get("t"), "feed": feed}
    if bid is None or ask is None:
        row["reason"] = "no two-sided quote in the decision snapshot"
    return row


class TradeLog:
    """What one trade run knows; ``write`` saves it (executing runs only)."""

    def __init__(self, cfg: dict, execute: bool):
        self.cfg, self.execute = cfg, execute
        self.today = self.decision_time = self.skipped = None
        self.mode, self.in_window = "rule", False
        self.quotes: dict = {}
        self.targets: list = []
        self.orders: list = []
        self.symbols: set = set()

    def printer(self, out):
        """``out``, remembering the line that says why the run did nothing."""
        def say(line, *a):
            if str(line).startswith(("skipped:", "refused:")):
                self.skipped = str(line)
            out(line, *a)
        return say

    def clock(self, ts: pd.Timestamp, today: str, in_window: bool, missing_only: bool) -> None:
        self.today, self.decision_time = today, ts.isoformat()
        self.mode = "missing_only" if missing_only else "rule"
        self.in_window = bool(in_window and not missing_only)

    def target(self, unit: str, tgt: dict, equity: float, pos: dict, orders: list,
               prices: dict) -> None:
        """Target weight against the weight whole shares give, per symbol of one unit."""
        try:
            planned = {o.symbol: o.qty if o.side == "buy" else -o.qty for o in orders}
            for s in sorted(set(tgt) | {s for s, q in pos.items() if q}):
                w, px = float(tgt.get(s, 0.0)), _num(prices.get(s))
                held = float(pos.get(s, 0.0))
                row = {"unit": unit, "symbol": s, "target_weight": w, "price": px,
                       "target_shares": None, "whole_shares": None, "whole_weight": None,
                       "planned_shares": held + planned.get(s, 0), "planned_weight": None}
                if px is None or not equity > 0:
                    row["reason"] = "no price" if px is None else "the unit has no capital"
                else:
                    row["target_shares"] = w * equity / px
                    row["whole_shares"] = math.floor(w * equity / px)
                    row["whole_weight"] = row["whole_shares"] * px / equity
                    row["planned_weight"] = row["planned_shares"] * px / equity
                self.targets.append(row)
        except Exception as exc:        # logging must not stop trading
            log.warning("execution log: target of %s not kept (%s)", unit, type(exc).__name__)

    def submitted(self, o, sent_at: str, response=None, error: Exception | None = None) -> None:
        try:
            r = response if isinstance(response, dict) else {}
            row = {"client_order_id": o.client_order_id, "symbol": o.symbol, "side": o.side,
                   "qty": o.qty, "sent_at": sent_at,
                   "accepted_at": None if error else _now(),
                   "broker_submitted_at": r.get("submitted_at"),
                   "response_status": r.get("status"),
                   "reject_reason": reject_reason(error) if error else None}
            self.orders.append(row)
        except Exception as exc:
            log.warning("execution log: order %s not kept (%s)", o.symbol, type(exc).__name__)

    def write(self, failed: str | None = None) -> None:
        if not self.execute or self.today is None or self.today < str(self.cfg["start"]):
            return
        try:
            feed = self.cfg["alpaca"]["intraday_feed"]
            syms = set(self.symbols) | {o["symbol"] for o in self.orders}
            if self.in_window:
                syms |= set(P.reversal_universe(self.cfg))
            outcome = "failed" if failed else "skipped" if self.skipped else "completed"
            doc = {"version": 1, "generation": self.cfg["generation"], "date": self.today,
                   "decision_time": self.decision_time, "mode": self.mode,
                   "in_window": self.in_window, "outcome": outcome,
                   "reason": failed or self.skipped,
                   "quotes": {s: quote_row(self.quotes.get(s), feed) for s in sorted(syms)},
                   "targets": self.targets, "orders": self.orders}
            d = P.gen_dir(self.cfg) / "trade_log"
            d.mkdir(parents=True, exist_ok=True)
            stamp = P.now_utc().strftime("%H%M%S%f")    # one file per run: no merge conflicts
            with (d / f"{self.today}-{stamp}.json").open("x") as fh:
                json.dump(P._finite(doc), fh, indent=1, allow_nan=False)
                fh.write("\n")
        except Exception as exc:
            log.warning("execution log of the trade run not written (%s)", type(exc).__name__)


# ----------------------------------------------------------------------------- close job
def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return None


def trade_logs(gd: Path, day: str) -> list[dict]:
    return [d for d in map(_read_json, sorted((gd / "trade_log").glob(f"{day}-*.json"))) if d]


def _stop(day: str, now) -> str:
    """End of a data request for ``day``: the free plan refuses the last 15 minutes."""
    stop = min(pd.Timestamp(day, tz=P.ET) + pd.Timedelta(hours=23, minutes=59),
               pd.Timestamp(now or P.now_utc()).tz_convert(P.ET) - pd.Timedelta(minutes=16))
    return stop.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _start(day: str, hhmm: str = "00:00") -> str:
    return pd.Timestamp(f"{day} {hhmm}", tz=P.ET).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")


def _consolidated(client, syms: list, day: str, at: str | None, feed: str, now) -> dict:
    """High, low and last of the consolidated tape from 09:30 ET to the decision time, from the
    minute bars completed by then."""
    empty = {"high": None, "low": None, "last": None, "at": at, "feed": feed}
    if at is None:
        return {s: {**empty, "reason": "no decision time on file"} for s in syms}
    end = pd.Timestamp(at)
    try:
        bars = client.bars(syms, "1Min", _start(day, "09:30"),
                           min(end.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                               _stop(day, now)), feed)
    except Exception as exc:
        return {s: {**empty, "reason": _why(exc)} for s in syms}
    out = {}
    for s in syms:
        done = [b for b in bars.get(s, [])
                if pd.Timestamp(b["t"]) + pd.Timedelta(minutes=1) <= end]
        out[s] = {**empty, "high": max(b["h"] for b in done), "low": min(b["l"] for b in done),
                  "last": done[-1]["c"]} if done \
            else {**empty, "reason": "no minute bar before the decision time"}
    return out


def _auction(client, syms: list, day: str, feed: str, now) -> dict:
    """Official closing auction: the closing trade (condition ``6``), else the official close
    print (``M``), which carries no auction size."""
    empty = {"price": None, "size": None, "time": None, "exchange": None}
    try:
        got = client.auctions(syms, _start(day), _stop(day, now), feed)
    except Exception as exc:
        return {s: {**empty, "reason": _why(exc)} for s in syms}
    out = {}
    for s in syms:
        prints = [p for a in got.get(s, []) if a.get("d") == day for p in a.get("c") or []]
        trade = [p for p in prints if p.get("c") == "6"]
        best = max(trade, key=lambda p: p.get("s", 0)) if trade \
            else next((p for p in prints if p.get("c") == "M"), None)
        if best is None:
            out[s] = {**empty, "reason": "no closing auction print for the day"}
            continue
        out[s] = {"price": best.get("p"), "size": best.get("s") if trade else None,
                  "time": best.get("t"), "exchange": best.get("x")}
        if not trade:
            out[s]["reason"] = "official close print only, no auction size"
    return out


def _next_open(client, syms: list, nxt: str | None, feed: str, now) -> dict:
    if nxt is None:
        return {s: {"price": None, "date": None,
                    "reason": "not known yet: the next session has not closed"} for s in syms}
    try:
        bars = client.bars(syms, "1Day", _start(nxt), _stop(nxt, now), feed)
    except Exception as exc:
        return {s: {"price": None, "date": nxt, "reason": _why(exc)} for s in syms}
    out = {}
    for s in syms:
        o = next((_num(b.get("o")) for b in bars.get(s, []) if b.get("t", "").startswith(nxt)),
                 None)
        out[s] = {"price": o, "date": nxt}
        if o is None:
            out[s]["reason"] = "no daily bar of the next session"
    return out


def _orders(client, day: str, logs: list) -> tuple[list | None, str | None]:
    """How each order of the day was submitted and ended."""
    sent: dict = {}
    for doc in logs:
        for o in doc.get("orders", []):
            old = sent.get(o["client_order_id"])
            if old is None or old.get("accepted_at") is None:
                sent[o["client_order_id"]] = o
    try:
        got = client.orders(after=pd.Timestamp(day, tz=P.ET).isoformat(),
                            until=(pd.Timestamp(day, tz=P.ET) + pd.Timedelta(days=1)).isoformat())
    except Exception as exc:
        return None, _why(exc)
    prefix = f"{P.CID_PREFIX}-{day}-"
    broker = {o["client_order_id"]: o for o in got
              if str(o.get("client_order_id", "")).startswith(prefix)}
    rows = []
    for cid in sorted(set(broker) | set(sent)):
        o, t = broker.get(cid), sent.get(cid, {})
        row = {"client_order_id": cid, "symbol": (o or t).get("symbol"),
               "side": (o or t).get("side"), "status": None,
               "submitted_at": t.get("sent_at"), "accepted_at": t.get("accepted_at"),
               "final_at": None, "ordered_qty": None, "filled_qty": None, "expired_qty": None,
               "reject_reason": t.get("reject_reason")}
        why = []
        if o:
            status = str(o.get("status", "")).lower()
            qty, filled = float(o.get("qty") or 0), float(o.get("filled_qty") or 0)
            row.update(status=status, ordered_qty=qty, filled_qty=filled,
                       submitted_at=o.get("submitted_at") or row["submitted_at"],
                       accepted_at=row["accepted_at"] or o.get("created_at"))
            if status in FINAL:
                row["final_at"] = o.get({"filled": "filled_at", "expired": "expired_at",
                                         "canceled": "canceled_at",
                                         "rejected": "failed_at"}[status])
                row["expired_qty"] = qty - filled if status == "expired" else 0.0
            else:
                why.append("the order is still working")
            if status == "rejected" and not row["reject_reason"]:
                why.append("the broker's order record gives no reject reason")
        elif row["reject_reason"]:
            row.update(status="rejected at submission", ordered_qty=t.get("qty"), filled_qty=0.0,
                       expired_qty=0.0, final_at=t.get("sent_at"))
        else:
            row["ordered_qty"] = t.get("qty")
            why.append("the broker did not list the order")
        for k in ("submitted_at", "accepted_at", "final_at"):
            if row[k] is None:
                why.append(f"{k} not on record")
        if why:
            row["reason"] = "; ".join(why)
        rows.append(row)
    return rows, None


def _window(gd: Path, day: str, logs: list) -> dict:
    """Was the 15:38 window missed, and if the run was there but did nothing, why."""
    topped_up = any(d.get("mode") == "missing_only" for d in logs)
    in_window = any(d.get("in_window") for d in logs) \
        or (gd / "signals" / f"{day}.json").exists() \
        or (not topped_up and (gd / "intents" / f"{day}.json").exists())
    done = any(d.get("in_window") and d.get("outcome") == "completed" for d in logs)
    why = "; ".join(dict.fromkeys(d["reason"] for d in logs if d.get("reason")))
    if not in_window:
        return {"missed": True, "reason": why or "no trade job run on file for this session",
                "not_traded_reason": None}
    return {"missed": False, "reason": None, "not_traded_reason": (why or None) if not done
            else None}


def _dividends(client, cfg: dict, gd: Path, day: str) -> tuple[list | None, str | None]:
    """Cash dividends going ex on ``day`` for the shares a book held at the close before. The
    paper account does not pay them; nothing is booked."""
    held = {}
    for b in P.book_ids(cfg):
        df = P.read_rows(gd / f"alpaca_{b}.csv", P.ALPACA_COLS)
        df = df[df["date"].astype(str) < day] if len(df) else df
        if len(df):
            held[b] = P.parse_holdings(df["holdings"].iloc[-1])
    syms = sorted({s for h in held.values() for s in h})
    if not syms:
        return [], None
    try:
        got = client.cash_dividends(syms, day)
    except Exception as exc:
        return None, _why(exc)
    rows = []
    for d in got:
        if d.get("ex_date") != day:
            continue
        for b, h in held.items():
            q, rate = h.get(d.get("symbol"), 0.0), _num(d.get("rate"))
            if q and rate:
                rows.append({"book": b, "symbol": d["symbol"], "qty": q, "per_share": rate,
                             "amount_usd": q * rate, "payable_date": d.get("payable_date")})
    return rows, None


def _cost_bps(cfg: dict, unit: str, sym: str) -> float | None:
    """The cost per side the model book charges for this unit (``config/paper.yaml``)."""
    c = cfg["books"].get(unit.split(L.SEP)[-1], {}).get("cost_bps")
    c = c.get(sym) if isinstance(c, dict) else c
    return None if c is None else float(c)


def _fees(cfg: dict, rows: list) -> list[dict]:
    """Modelled cost of each booking (a cross inside the ledger never reaches the market)."""
    out = []
    for r in rows:
        bp = 0.0 if r["kind"] == "cross" else _cost_bps(cfg, r["unit"], r["symbol"])
        out.append({"unit": r["unit"], "symbol": r["symbol"], "side": r["side"],
                    "qty": float(r["qty"]), "kind": r["kind"], "fee_bp": bp,
                    "fee_usd": None if bp is None else float(r["qty"]) * float(r["price"]) * bp
                    / 1e4})
    return out


def _backtest_trades(cfg: dict, gd: Path, day: str, close: pd.DataFrame,
                     sells: set) -> list[dict]:
    """Round trips the model book closed on ``day`` (entry and exit at the official close, cost on
    both sides). A sale of the paper book without such a trade is listed with ``null``."""
    out, seen = [], set()
    for b in P.book_ids(cfg):
        df = P.read_rows(gd / f"model_{b}.csv", P.MODEL_COLS)
        dates = [str(x) for x in df["date"]] if len(df) else []
        if day not in dates:
            continue
        i = dates.index(day)
        held = [P.parse_holdings(h) for h in df["holdings"].iloc[: i + 1]]
        for s in sorted(set(held[i - 1]) - set(held[i])) if i else []:
            j = i - 1
            while j > 0 and s in held[j - 1]:
                j -= 1
            row = {"book": b, "symbol": s, "entry_date": dates[j], "exit_date": day,
                   "gross_ret": None, "cost_bps_per_side": _cost_bps(cfg, b, s), "net_ret": None}
            a, z = (_num(close[s].get(pd.Timestamp(d))) if s in close.columns else None
                    for d in (dates[j], day))
            if a is None or z is None or row["cost_bps_per_side"] is None:
                row["reason"] = "no close or cost for the entry or exit day"
            else:
                row["gross_ret"] = z / a - 1.0
                row["net_ret"] = row["gross_ret"] - 2 * row["cost_bps_per_side"] / 1e4
            out.append(row)
            seen.add((b, s))
    for b, s in sorted(sells - seen):
        out.append({"book": b, "symbol": s, "entry_date": None, "exit_date": day,
                    "gross_ret": None, "cost_bps_per_side": _cost_bps(cfg, b, s),
                    "net_ret": None,
                    "reason": "the model book did not close a position in this symbol that day"})
    return out


def build_day(cfg: dict, client, gd: Path, day: str, nxt: str | None, frames: dict, asof,
              now) -> dict:
    logs = trade_logs(gd, day)
    intents = _read_json(gd / "intents" / f"{day}.json") or {}
    signals = _read_json(gd / "signals" / f"{day}.json") or {}
    syms = sorted({s for d in (intents.get("intents") or {}).values() for s in d}
                  | set(signals.get("symbols") or {}))
    at = next((d["decision_time"] for d in logs if d.get("in_window")),
              signals.get("timestamp") or next((d.get("decision_time") for d in logs
                                                if d.get("orders")), None))
    feed = cfg["alpaca"]["history_feed"]
    cons = _consolidated(client, syms, day, at, feed, now) if syms else {}
    auc = _auction(client, syms, day, feed, now) if syms else {}
    opens = _next_open(client, syms, nxt, feed, now) if syms else {}
    orders, orders_why = _orders(client, day, logs)
    divs, divs_why = _dividends(client, cfg, gd, day)
    booked = asof is not None and str(asof) >= day
    fees = trades = None
    if booked:
        alloc = P.read_rows(gd / "allocations.csv", P.ALLOC_COLS)
        rows = alloc[alloc["date"].astype(str) == day].to_dict("records") if len(alloc) else []
        fees = _fees(cfg, rows)
        trades = _backtest_trades(cfg, gd, day, frames["close"],
                                  {(r["book"], r["symbol"]) for r in rows if r["side"] == "sell"})
    doc = {"version": 1, "generation": cfg["generation"], "date": day, "decision_time": at,
           "window": _window(gd, day, logs),
           "symbols": {s: {"consolidated": cons[s], "auction": auc[s], "next_open": opens[s]}
                       for s in syms},
           "orders": orders, "dividends": divs, "fees": fees, "backtest_trades": trades}
    for key, why in (("orders", orders_why), ("dividends", divs_why),
                     ("fees", None if booked else "the day is not booked in the ledger yet"),
                     ("backtest_trades",
                      None if booked else "the day is not booked in the ledger yet")):
        if why:
            doc[f"{key}_reason"] = why
    return P._finite(doc)


def _done(orders) -> bool:
    return orders is not None and all(o.get("status") in FINAL for o in orders)


def pending(doc: dict) -> bool:
    parts = [("consolidated", "last"), ("auction", "price"), ("next_open", "price")]
    return any(v[p][k] is None for v in doc["symbols"].values() for p, k in parts) \
        or not _done(doc.get("orders")) or doc.get("dividends") is None or doc.get("fees") is None


def merge(old: dict, new: dict) -> dict:
    """``new`` where ``old`` had nothing; a value once written stays."""
    out = dict(old)
    for s, parts in new["symbols"].items():
        cur = out["symbols"].setdefault(s, parts)
        for part, key in (("consolidated", "last"), ("auction", "price"), ("next_open", "price")):
            if cur[part][key] is None:
                cur[part] = parts[part]
    for key in ("orders", "dividends", "fees", "backtest_trades"):
        stale = out.get(key) is None or (key == "orders" and not _done(out.get(key)))
        if stale and new.get(key) is not None:
            out[key] = new[key]
            out.pop(f"{key}_reason", None)
    return out


def write_exec_logs(cfg: dict, client, day: pd.Timestamp, frames: dict, hist: Path,
                    now=None) -> list[str]:
    """Write the log of every session since the last one on file (the first time: of ``day``
    only) and fill in what was still missing in the recent ones. Returns the days written."""
    gd = P.gen_dir(cfg, hist)
    folder = gd / "exec_log"
    sessions = [d.strftime("%Y-%m-%d") for d in frames["raw"].index
                if pd.Timestamp(cfg["start"]) <= d <= day]
    have = sorted(p.stem for p in folder.glob("*.json"))
    new = [d for d in sessions if d > have[-1]] if have else sessions[-1:]
    old = [d for d in sessions[-RETRY_SESSIONS:] if d in have]
    led = P.load_ledger(cfg, hist)
    asof = led.get("asof") if led else None
    written = []
    for d in old + new:
        path = folder / f"{d}.json"
        before = _read_json(path) if path.exists() else None
        if path.exists() and (before is None or not pending(before)):
            continue
        nxt = next((x for x in sessions if x > d), None)
        doc = build_day(cfg, client, gd, d, nxt, frames, asof, now)
        if before is not None:
            doc = merge(json.loads(json.dumps(before)), doc)
        if doc != before:
            P.jdump(path, doc)
            written.append(d)
    return written
