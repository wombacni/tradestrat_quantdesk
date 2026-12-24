"""Execution log of the paper book (department review 2026-12, team C, finding 8).

Eight fields to compare the paper account with the model, in two NEW sets of files beside the
ones the jobs already write (no existing file or column changes):

- ``gen<N>/trade_log/<day>-<time>.json``, by a trade run that changed the day's files (orders,
  signals or intents; a skipped run writes nothing): quotes, target against whole-share weight,
  submit and accept times. No request of its own.
- ``gen<N>/exec_log/<day>.json``, by the close job: consolidated tape, closing auction, next open,
  how each order ended and its gaps to those prices, dividends and modelled fees, missed-window
  flag, the model book's return of the same trade.

Both hold the prices of the instruments the account trades that day, and of no others (owner,
24 Dec 2026). What is not known is ``null`` with a short reason code; later close jobs fill it in
and never overwrite a value. Nothing here decides or changes an order, and nothing here may stop a
job.
"""

from __future__ import annotations

import json
import logging
import math
import time
from pathlib import Path

import pandas as pd

from . import paper as P
from . import paper_ledger as L

log = logging.getLogger("quantdesk.paper")

RETRY_SESSIONS = 10                 # how long the close job tries to fill in a missing value
TIMEOUT, BUDGET = 8, 60             # seconds: one request, and all requests of one close job
FINAL = {"filled", "rejected_at_submission", "canceled", "expired", "rejected"}
RETRY = {"timeout", "time_budget", "bad_response", "error", "next_session_not_closed", "no_bar",
         "no_bars", "no_print", "working", "not_booked"}          # and every http_<status>


def _now() -> str:
    return P.now_utc().isoformat()


def _num(x) -> float | None:
    """A positive finite number, else None (the broker sends 0 for "no quote")."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) and v > 0 else None


def _bp(x, ref, sign: int = 1) -> float | None:
    """``sign * (x / ref - 1)`` in basis points."""
    x, ref = _num(x), _num(ref)
    return None if x is None or ref is None else round(sign * (x / ref - 1.0) * 1e4, 4)


def reason_code(exc: Exception) -> str:
    if isinstance(exc, P.AlpacaError):
        return f"http_{exc.status}"
    if isinstance(exc, TimeoutError) or "Timeout" in type(exc).__name__:
        return "time_budget" if "budget" in str(exc) else "timeout"
    if isinstance(exc, (KeyError, TypeError, ValueError, AttributeError, IndexError)):
        return "bad_response"
    return "error"


def reject_reason(exc: Exception) -> str:
    """HTTP status and Alpaca's numeric code of a refused order, nothing else from the answer."""
    if not isinstance(exc, P.AlpacaError):
        return reason_code(exc)
    return f"http_{exc.status}" + (f" code_{exc.code}" if exc.code else "")


# ----------------------------------------------------------------------------- trade job
def quote_map(snaps) -> dict:
    try:
        return {s: v.get("latestQuote") for s, v in snaps.items()}
    except Exception:
        return {}


def quote_row(q, feed: str) -> dict:
    """Bid, ask (USD a share) and time of the quote in the decision snapshot; half the spread."""
    row = {"bid": None, "ask": None, "half_spread_bp": None, "quote_time": None,
           "source": f"alpaca snapshot, {feed}"}
    try:
        row["bid"], row["ask"] = _num(q.get("bp")), _num(q.get("ap"))
        t = q.get("t")
        row["quote_time"] = t if isinstance(t, str) else None
        if row["bid"] and row["ask"]:
            mid = (row["bid"] + row["ask"]) / 2
            row["half_spread_bp"] = round((row["ask"] - row["bid"]) / 2 / mid * 1e4, 4)
    except Exception:
        row["reason"] = "bad_response" if q is not None else "no_quote"
        return row
    if row["half_spread_bp"] is None:
        row["reason"] = "no_quote"
    return row


class TradeLog:
    """What one trade run knows; ``write`` saves it."""

    def __init__(self, cfg: dict, execute: bool):
        self.cfg, self.execute = cfg, execute
        self.today = self.decision_time = None
        self.mode, self.in_window, self.skipped = "rule", False, False
        self.had: tuple = (True, True)
        self.quotes: dict = {}
        self.prices: dict = {}
        self.targets: list = []
        self.orders: list = []
        self.symbols: set = set()

    def printer(self, out):
        """``out``, noting that the run ended without doing anything."""
        def say(line, *a):
            if str(line).startswith(("skipped:", "refused:")):
                self.skipped = True
            out(line, *a)
        return say

    def _files(self) -> tuple:
        return tuple(p(self.cfg, self.today).exists() for p in (P.signals_path, P.intents_path))

    def clock(self, cfg: dict, ts: pd.Timestamp, today: str, in_window: bool,
              missing_only: bool) -> None:
        try:
            self.today, self.decision_time = today, ts.isoformat()
            self.mode = "missing_only" if missing_only else "rule"
            self.in_window = bool(in_window and not missing_only)
            self.had = self._files()
        except Exception as exc:
            log.warning("execution log: clock not kept (%s)", type(exc).__name__)

    def target(self, unit: str, tgt: dict, equity: float, pos: dict, orders: list,
               prices: dict) -> None:
        """Target weight against the weight whole shares give, per symbol of one unit."""
        try:
            planned = {o.symbol: o.qty if o.side == "buy" else -o.qty for o in orders}
            for s in sorted(set(tgt) | {s for s, q in pos.items() if q}):
                w, px = float(tgt.get(s, 0.0)), _num(prices.get(s))
                row = {"unit": unit, "symbol": s, "target_weight": w, "price": px,
                       "target_shares": None, "whole_shares": None, "whole_weight": None,
                       "planned_shares": float(pos.get(s, 0.0)) + planned.get(s, 0),
                       "planned_weight": None}
                if px is None or not equity > 0:
                    row["reason"] = "no_price" if px is None else "no_capital"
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
            self.orders.append({
                "client_order_id": o.client_order_id, "symbol": o.symbol, "side": o.side,
                "qty": o.qty, "sent_at": sent_at, "accepted_at": None if error else _now(),
                "broker_submitted_at": r.get("submitted_at"),
                "response_status": r.get("status"),
                "reject_reason": reject_reason(error) if error else None})
        except Exception as exc:
            log.warning("execution log: order %s not kept (%s)", o.symbol, type(exc).__name__)

    def write(self) -> None:
        """Only an executing run that already changed the day's files, so that the log never adds a
        commit of its own."""
        if not self.execute or self.skipped or self.today is None:
            return
        try:
            if self.today < str(self.cfg["start"]) or not (
                    self.orders or any(now and not had
                                       for had, now in zip(self.had, self._files(), strict=True))):
                return
            feed = self.cfg["alpaca"]["intraday_feed"]
            syms = set(self.symbols) | {o["symbol"] for o in self.orders}    # traded today
            targets = [t if t["symbol"] in syms else
                       {k: v for k, v in t.items() if k not in ("price", "target_shares")}
                       for t in self.targets]
            doc = {"version": 1, "generation": self.cfg["generation"], "date": self.today,
                   "decision_time": self.decision_time, "mode": self.mode,
                   "in_window": self.in_window,
                   "quotes": {s: quote_row(self.quotes.get(s), feed) for s in sorted(syms)},
                   "targets": targets, "orders": self.orders}
            text = json.dumps(P._finite(doc), indent=1, allow_nan=False) + "\n"
            d = P.gen_dir(self.cfg) / "trade_log"
            d.mkdir(parents=True, exist_ok=True)
            stamp = P.now_utc().strftime("%H%M%S%f")    # one file per run: no merge conflicts
            with (d / f"{self.today}-{stamp}.json").open("x") as fh:
                fh.write(text)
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


def _fetch(deadline: float, parse, call) -> tuple:
    """``(parse(call()), None)``, or ``(None, reason code)`` whatever goes wrong."""
    if time.monotonic() >= deadline:
        return None, "time_budget"
    try:
        return parse(call()), None
    except Exception as exc:
        return None, reason_code(exc)


def _tape_bars(got: dict, at: str) -> dict:
    """``{symbol: (high, low, last)}`` from the minute bars completed by the decision time."""
    end, out = pd.Timestamp(at), {}
    for s, bars in got.items():
        done = [b for b in bars if pd.Timestamp(b["t"]) + pd.Timedelta(minutes=1) <= end]
        if done:
            out[s] = (max(float(b["h"]) for b in done), min(float(b["l"]) for b in done),
                      float(done[-1]["c"]))
    return out


def _auction_prints(got: dict, day: str) -> dict:
    """``{symbol: (price, size, time, exchange)}``: the closing trade (condition ``6``), else the
    official close print (``M``), which carries no auction size."""
    out = {}
    for s, days in got.items():
        prints = [p for a in days if a.get("d") == day for p in a.get("c") or []]
        trade = [p for p in prints if p.get("c") == "6"]
        best = max(trade, key=lambda p: p.get("s", 0)) if trade \
            else next((p for p in prints if p.get("c") == "M"), None)
        if best is not None and _num(best.get("p")):
            out[s] = (float(best["p"]), _num(best.get("s")) if trade else None, str(best["t"]),
                      best.get("x"))
    return out


def _day_opens(got: dict, day: str) -> dict:
    return {s: o for s, bars in got.items() for b in bars
            if str(b["t"]).startswith(day) and (o := _num(b["o"]))}


def _market(client, syms: list, day: str, nxt: str | None, at: str | None, feed: str, now,
            deadline: float) -> dict:
    """Prices of the day: ``{"tape"|"auction"|"open": (by symbol, reason)}``."""
    out = {"tape": ({}, "no_decision_time"), "auction": ({}, None),
           "open": ({}, "next_session_not_closed")}
    if not syms:
        return out
    if at is not None:
        end = min(pd.Timestamp(at).tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ"),
                  _stop(day, now))
        out["tape"] = _fetch(deadline, lambda g: _tape_bars(g, at), lambda: client.bars(
            syms, "1Min", _start(day, "09:30"), end, feed))
    out["auction"] = _fetch(deadline, lambda g: _auction_prints(g, day), lambda: client.auctions(
        syms, _start(day), _stop(day, now), feed))
    if nxt is not None:
        out["open"] = _fetch(deadline, lambda g: _day_opens(g, nxt), lambda: client.bars(
            syms, "1Day", _start(nxt), _stop(nxt, now), feed))
    return out


def _feed_values(intents: dict, signals: dict, s: str) -> tuple:
    """(high, low, last) the job itself decided on, from the files already committed."""
    v = (signals.get("symbols") or {}).get(s) or {}
    return v.get("high"), v.get("low"), v.get("last") or (intents.get("ref_prices") or {}).get(s)


def _symbol_row(s: str, market: dict, intents: dict, signals: dict, at, nxt, feed: str) -> dict:
    tape, why = market["tape"]
    row = {"tape": {"high": None, "low": None, "last": None, "ibs": None,
                    "feed_vs_tape_high_bp": None, "feed_vs_tape_low_bp": None,
                    "feed_vs_tape_last_bp": None, "at": at,
                    "source": f"alpaca 1-minute bars, {feed}"},
           "auction": {"price": None, "size": None, "time": None, "exchange": None,
                       "source": f"alpaca closing auction, {feed}"},
           "next_open": {"price": None, "date": nxt, "source": f"alpaca daily bar, {feed}"}}
    hlc = (tape or {}).get(s)
    if hlc:
        t = row["tape"]
        t["high"], t["low"], t["last"] = hlc
        t["ibs"] = P.ibs_value(hlc[2], hlc[0], hlc[1])
        for k, a, b in zip(("high", "low", "last"), _feed_values(intents, signals, s), hlc,
                           strict=True):
            t[f"feed_vs_tape_{k}_bp"] = _bp(a, b)
        if None in t.values():
            t["reason"] = "no_feed_value"
    else:
        row["tape"]["reason"] = why or "no_bars"
    prints, why = market["auction"]
    hit = (prints or {}).get(s)
    if hit:
        a = row["auction"]
        a["price"], a["size"], a["time"], a["exchange"] = hit
        if a["size"] is None:
            a["reason"] = "no_auction_size"
    else:
        row["auction"]["reason"] = why or "no_print"
    opens, why = market["open"]
    row["next_open"]["price"] = (opens or {}).get(s)
    if row["next_open"]["price"] is None:
        row["next_open"]["reason"] = why or "no_bar"
    return row


GAPS = ("fill_vs_tape_last_bp", "fill_vs_auction_bp", "next_open_vs_fill_bp", "mid_to_fill_bp",
        "fill_share_of_auction")


def _order_gaps(o: dict, fill: float | None, market: dict, mid: float | None) -> None:
    """Add the fill's gaps to one order row; positive = worse for the account, except
    ``next_open_vs_fill_bp`` where positive = the price then moved the account's way."""
    s, sign = o["symbol"], 1 if o["side"] == "buy" else -1
    o.update(dict.fromkeys(GAPS))
    why = o["gap_reasons"] = {}
    if fill is None or not o["filled_qty"]:
        why.update(dict.fromkeys(GAPS, "no_fill"))
        return
    tape, auc, opn = ((market[k][0] or {}).get(s) for k in ("tape", "auction", "open"))
    o["fill_vs_tape_last_bp"] = _bp(fill, tape[2], sign) if tape else None
    o["fill_vs_auction_bp"] = _bp(fill, auc[0], sign) if auc else None
    o["next_open_vs_fill_bp"] = _bp(opn, fill, sign) if opn else None
    o["mid_to_fill_bp"] = _bp(fill, mid, sign) if mid else None
    o["fill_share_of_auction"] = o["filled_qty"] / auc[1] if auc and auc[1] else None
    missing = {"fill_vs_tape_last_bp": market["tape"][1] or "no_bars",
               "fill_vs_auction_bp": market["auction"][1] or "no_print",
               "next_open_vs_fill_bp": market["open"][1] or "no_bar",
               "mid_to_fill_bp": "no_quote",
               "fill_share_of_auction": market["auction"][1]
               or ("no_auction_size" if auc else "no_print")}
    why.update({k: v for k, v in missing.items() if o[k] is None})


def _sent(logs: list) -> tuple[dict, dict]:
    """``({order id: submit record}, {order id: mid at the decision})`` from the trade logs."""
    sent, mids = {}, {}
    for doc in logs:
        for o in doc.get("orders", []):
            old = sent.get(o["client_order_id"])
            if old is None or old.get("accepted_at") is None:
                sent[o["client_order_id"]] = o
                q = (doc.get("quotes") or {}).get(o["symbol"]) or {}
                if q.get("bid") and q.get("ask"):
                    mids[o["client_order_id"]] = (q["bid"] + q["ask"]) / 2
    return sent, mids


def _orders(client, day: str, logs: list, market: dict) -> list[dict]:
    """How each order of the day was submitted and ended, with its gaps."""
    sent, mids = _sent(logs)
    got = client.day_orders(pd.Timestamp(day, tz=P.ET).isoformat(),
                            (pd.Timestamp(day, tz=P.ET) + pd.Timedelta(days=1)).isoformat())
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
        fill = None
        if o:
            status = str(o.get("status", "")).lower()
            qty, filled = float(o.get("qty") or 0), float(o.get("filled_qty") or 0)
            fill = _num(o.get("filled_avg_price"))
            row.update(status=status, ordered_qty=qty, filled_qty=filled,
                       submitted_at=o.get("submitted_at") or row["submitted_at"],
                       accepted_at=row["accepted_at"] or o.get("created_at"))
            if status in FINAL:
                row["final_at"] = o.get({"filled": "filled_at", "expired": "expired_at",
                                         "canceled": "canceled_at",
                                         "rejected": "failed_at"}[status])
                row["expired_qty"] = qty - filled if status == "expired" else 0.0
                if status == "rejected" and not row["reject_reason"]:
                    row["reason"] = "broker_gives_no_reject_reason"
            else:
                row["reason"] = "working"
        elif row["reject_reason"]:
            row.update(status="rejected_at_submission", ordered_qty=t.get("qty"), filled_qty=0.0,
                       expired_qty=0.0, final_at=t.get("sent_at"))
        else:
            row["ordered_qty"] = t.get("qty")
            row["reason"] = "not_listed_by_broker"
        _order_gaps(row, fill, market, mids.get(cid))
        rows.append(row)
    return rows


def _window(gd: Path, day: str, logs: list) -> dict:
    """Did a trade run reach the 15:38 window? A skipped run leaves no file, so the reason is only
    that none is on record."""
    topped_up = any(d.get("mode") == "missing_only" for d in logs)
    ran = any(d.get("in_window") for d in logs) \
        or (gd / "signals" / f"{day}.json").exists() \
        or (not topped_up and (gd / "intents" / f"{day}.json").exists())
    return {"missed": not ran, "reason": None if ran else "no_run_in_window"}


def _dividends(client, cfg: dict, gd: Path, day: str, deadline: float) -> tuple:
    """Cash dividends going ex on ``day`` for the shares a book held at the close before, as
    amounts of the account. The paper account does not pay them; nothing is booked."""
    held = {}
    for b in P.book_ids(cfg):
        df = P.read_rows(gd / f"alpaca_{b}.csv", P.ALPACA_COLS)
        df = df[df["date"].astype(str) < day] if len(df) else df
        if len(df):
            held[b] = P.parse_holdings(df["holdings"].iloc[-1])
    syms = sorted({s for h in held.values() for s in h})
    if not syms:
        return [], None

    def parse(got):
        rows = []
        for d in got:
            if d.get("ex_date") != day:
                continue
            for b, h in held.items():
                q, rate = h.get(d.get("symbol"), 0.0), _num(d.get("rate"))
                if q and rate:
                    rows.append({"book": b, "symbol": d["symbol"], "qty": q,
                                 "amount_usd": q * rate, "payable_date": d.get("payable_date")})
        return rows

    return _fetch(deadline, parse, lambda: client.cash_dividends(syms, day))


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
                row["reason"] = "no_close"
            else:
                row["gross_ret"] = z / a - 1.0
                row["net_ret"] = row["gross_ret"] - 2 * row["cost_bps_per_side"] / 1e4
            out.append(row)
            seen.add((b, s))
    for b, s in sorted(sells - seen):
        out.append({"book": b, "symbol": s, "entry_date": None, "exit_date": day,
                    "gross_ret": None, "cost_bps_per_side": _cost_bps(cfg, b, s),
                    "net_ret": None,
                    "reason": "no_model_exit"})
    return out


def build_day(cfg: dict, client, gd: Path, day: str, nxt: str | None, frames: dict, asof,
              now, deadline: float) -> dict:
    logs = trade_logs(gd, day)
    intents = _read_json(gd / "intents" / f"{day}.json") or {}
    signals = _read_json(gd / "signals" / f"{day}.json") or {}
    syms = sorted({s for d in (intents.get("intents") or {}).values() for s in d}
                  | set(_sent_symbols(logs)))              # traded that day, nothing else
    at = next((d["decision_time"] for d in logs if d.get("in_window")),
              signals.get("timestamp") or next((d.get("decision_time") for d in logs
                                                if d.get("orders")), None))
    feed = cfg["alpaca"]["history_feed"]
    market = _market(client, syms, day, nxt, at, feed, now, deadline)
    doc = {"version": 1, "generation": cfg["generation"], "date": day, "decision_time": at,
           "window": _window(gd, day, logs), "symbols": {}, "orders": None, "dividends": None,
           "fees": None, "backtest_trades": None}
    for s in syms:
        try:
            doc["symbols"][s] = _symbol_row(s, market, intents, signals, at, nxt, feed)
        except Exception as exc:
            doc["symbols"][s] = {k: {"reason": reason_code(exc)}
                                 for k in ("tape", "auction", "next_open")}
    booked = asof is not None and str(asof) >= day

    def alloc():
        df = P.read_rows(gd / "allocations.csv", P.ALLOC_COLS)
        return df[df["date"].astype(str) == day].to_dict("records") if len(df) else []

    parts = {"orders": _fetch(deadline, lambda r: r,
                              lambda: _orders(client, day, logs, market)),
             "dividends": _dividends(client, cfg, gd, day, deadline),
             "fees": (None, "not_booked"), "backtest_trades": (None, "not_booked")}
    if booked:                      # local files only: no time budget
        parts["fees"] = _fetch(math.inf, lambda r: _fees(cfg, r), alloc)
        parts["backtest_trades"] = _fetch(math.inf, lambda r: _backtest_trades(
            cfg, gd, day, frames["close"],
            {(x["book"], x["symbol"]) for x in r if x["side"] == "sell"}), alloc)
    for key, (value, why) in parts.items():
        doc[key] = value
        if why:
            doc[f"{key}_reason"] = why
    return P._finite(doc)


def _sent_symbols(logs: list) -> list[str]:
    return [o["symbol"] for o in _sent(logs)[0].values()]


def pending(doc) -> bool:
    """Is there a ``null`` a later run may still fill?"""
    if isinstance(doc, list):
        return any(map(pending, doc))
    if not isinstance(doc, dict):
        return False
    for k, v in doc.items():
        codes = list(v.values()) if k == "gap_reasons" \
            else [v] if k.endswith("reason") and k != "reject_reason" else []
        if any(c in RETRY or str(c).startswith("http_") for c in codes):
            return True
    return any(map(pending, doc.values()))


def _fill_block(old: dict, new: dict) -> dict:
    """Fields of ``old`` that are ``null`` from ``new``; reasons follow what is still ``null``."""
    out = {k: old[k] if old.get(k) is not None else new.get(k) for k in {**new, **old}
           if k not in ("reason", "gap_reasons")}
    why = new.get("reason") or old.get("reason")
    if why and any(v is None for k, v in out.items() if k != "reject_reason"):
        out["reason"] = why
    if "gap_reasons" in old or "gap_reasons" in new:
        a, b = old.get("gap_reasons", {}), new.get("gap_reasons", {})
        out["gap_reasons"] = {k: b.get(k) or a.get(k) for k in GAPS if out.get(k) is None}
    return out


def merge(old: dict, new: dict) -> dict:
    """``new`` where ``old`` had nothing; a value once written stays."""
    out = dict(old)
    out["symbols"] = dict(old["symbols"])
    for s, blocks in new["symbols"].items():
        cur = out["symbols"].get(s)
        out["symbols"][s] = {k: _fill_block(cur[k], v) for k, v in blocks.items()} if cur \
            else blocks
    if new.get("orders") is not None:
        have = {o["client_order_id"]: o for o in old.get("orders") or []}
        for o in new["orders"]:
            cur = have.get(o["client_order_id"])
            have[o["client_order_id"]] = _fill_block(cur, o) \
                if cur and cur.get("status") in FINAL else o
        out["orders"] = [have[k] for k in sorted(have)]
        out.pop("orders_reason", None)
    for key in ("dividends", "fees", "backtest_trades"):
        if out.get(key) is None and new.get(key) is not None:
            out[key] = new[key]
            out.pop(f"{key}_reason", None)
    for key in ("orders", "dividends", "fees", "backtest_trades"):
        if out.get(key) is None and new.get(f"{key}_reason"):
            out[f"{key}_reason"] = new[f"{key}_reason"]
    return out


def write_exec_logs(cfg: dict, client, day: pd.Timestamp, frames: dict, hist: Path,
                    now=None) -> list[str]:
    """Write the log of every session since the last one on file (the first time: of ``day``
    only) and fill in what was still missing in the recent ones. Returns the days written. All
    requests together get ``BUDGET`` seconds, each one ``TIMEOUT``."""
    gd = P.gen_dir(cfg, hist)
    folder = gd / "exec_log"
    sessions = [d.strftime("%Y-%m-%d") for d in frames["raw"].index
                if pd.Timestamp(cfg["start"]) <= d <= day]
    have = sorted(p.stem for p in folder.glob("*.json"))
    new = [d for d in sessions if d > have[-1]] if have else sessions[-1:]
    old = [d for d in sessions[-RETRY_SESSIONS:] if d in have]
    led = P.load_ledger(cfg, hist)
    asof = led.get("asof") if led else None
    deadline = time.monotonic() + BUDGET
    mine = {k: client.__dict__[k] for k in ("timeout", "deadline") if k in client.__dict__}
    client.timeout, client.deadline = TIMEOUT, deadline
    written = []
    try:
        for d in old + new:
            path = folder / f"{d}.json"
            before = _read_json(path) if path.exists() else None
            if path.exists() and (before is None or not pending(before)):
                continue
            nxt = next((x for x in sessions if x > d), None)
            doc = build_day(cfg, client, gd, d, nxt, frames, asof, now, deadline)
            if before is not None:
                doc = merge(before, doc)
            if doc != before:
                P.jdump(path, doc)
                written.append(d)
    finally:
        del client.timeout, client.deadline
        client.__dict__.update(mine)
    return written
