"""Forward paper-trading book for frozen research results (config/paper.yaml).

Six books, each run in two layers (generation 2, from 2026-12-22, equal sleeves of 1/6):

- ``mom_rot_ndx100``: Nasdaq-100 momentum rotation (6-1 month return, top 5, equal weight).
- ``mom_rot_sp500``: S&P 500 momentum rotation (6-1, top 5, inverse volatility).
- ``mom_rot_sectors``: SPDR sector and industry ETF rotation (6 month return, top 3, buffer 2).
- ``dual_momentum_etf``: SPY or EFA by vol-adjusted 12 month momentum; AGG if it fails the
  T-bill test.
- ``meanrev_etf_opt``: next-day reversal in SPY, QQQ, IWM, DIA (IBS < 0.15 in, > 0.5 out).
- ``portfolio_core``: inverse-volatility mix of ``mom_rot_ndx100``, ``mom_rot_sp500`` and
  ``meanrev_etf_opt`` (scheme P3 of the portfolio research), run as three sub-sleeves.

Layers: the MODEL book applies the rules exactly at daily closes from free data (what the backtests
assume, no execution risk; ``record``). One exception: the ETF reversal cannot trade on the
official close, so its model book (and the core book's reversal leg) decides on the 15:38 ET
inputs that ``trade`` records in ``gen<N>/signals/<day>.json`` and fills at the close; a day without
that file is a day without a decision. ``record`` also logs those IBS values against the official
daily bar (``gen<N>/ibs_check.csv``). The ALPACA book sends the same signals as market orders at
about 15:38 ET (``alpaca.order_time_in_force``) to ONE Alpaca PAPER account (``trade``): every book
decides its own share changes, the orders are NETTED per symbol, and a virtual ledger
(``paper_ledger``) gives each book its shares and cash, crossing shares that two books swap at the
official close and listing every difference to the broker as unallocated. Shares that were not
filled stay ``open`` in the ledger and are sent again by the next trade job until the book is
complete or decides anew. A book whose config version and hash are not in
``history/paper/approved.json`` is PENDING: modelled, but no orders (docs/PAPER_WORKFLOW.md).
``build`` writes ``site/data/paper.json`` from the committed ``history/paper/`` files.

Safety: only the Alpaca paper API is ever used; ``trade --dry-run`` cannot reach the order
endpoint; orders are whole-share, long-only market orders, only in the symbols of the books;
keys come from ``ALPACA_API_KEY`` / ``ALPACA_SECRET_KEY`` and are never logged or written.

CLI: ``python -m quantdesk.paper signals | trade --dry-run|--execute | record | build | approve``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import re
import sys
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yaml

from . import exchange_holidays as XH
from . import paper_books as PB
from . import paper_ledger as L
from . import paper_log as PL
from . import private_overlay
from . import signals as sig

log = logging.getLogger("quantdesk.paper")

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "paper.yaml"
HISTORY = ROOT / "history" / "paper"
ET = ZoneInfo("America/New_York")
MOM, ETF = "mom_rot_ndx100", "meanrev_etf_opt"
SCHEMA_VERSION = 2
CID_PREFIX = "qd"
FAILED_STATES = {"canceled", "expired", "rejected"}

MODEL_COLS = ["date", "ret", "nav", "gross_ret", "cost", "turnover", "exposure", "n_pos",
              "holdings", "sub", "generation", "version", "signal_src"]
IBS_CHECK_COLS = ["date", "symbol", "feed", "ibs_snapshot", "ibs_daily", "snapshot_entry",
                  "snapshot_exit", "daily_entry", "daily_exit"]
ALPACA_COLS = ["date", "sleeve_equity", "ret", "nav", "pnl", "exposure", "n_pos",
               "account_equity", "holdings", "generation", "version"]
FILL_COLS = ["date", "sleeve", "symbol", "side", "qty", "fill_price", "fill_time", "ref_close",
             "slippage_bp"]
ALLOC_COLS = ["date", "unit", "book", "symbol", "side", "qty", "price", "kind", "slippage_bp"]
ORDER_COLS = ["date", "symbol", "side", "qty", "filled_qty", "status", "time_in_force",
              "client_order_id"]
ORDER_WORDS = {"day": "market", "cls": "market-on-close"}      # Alpaca time_in_force
RECON_COLS = ["date", "symbol", "ledger_qty", "broker_qty", "residual"]


def client_order_id(day: str, sleeve: str, symbol: str, attempt: int = 0) -> str:
    """One id per day and symbol (orders are netted across books); a retry after a failed order
    gets the suffix ``-r<n>``."""
    tag = {MOM: "m", ETF: "e"}.get(sleeve, "n")
    base = f"{CID_PREFIX}-{day}-{tag}-{symbol}"
    return base if attempt == 0 else f"{base}-r{attempt}"


def load_config(path: Path | None = None) -> dict:
    return yaml.safe_load(Path(path or CONFIG_PATH).read_text())


# ----------------------------------------------------------------------------- Alpaca REST
PAPER_URL = "https://paper-api.alpaca.markets"   # the only address orders may go to


class ReadOnlyError(RuntimeError):
    """Raised when a read-only client is asked to write (dry run)."""


def to_alpaca(symbol: str) -> str:
    """Share classes: Yahoo and the member lists write BF-B, Alpaca BF.B."""
    return symbol.replace("-", ".")


def from_alpaca(symbol: str) -> str:
    return symbol.replace(".", "-")


class AlpacaError(RuntimeError):
    """A refused request. Its text holds the HTTP status and Alpaca's numeric error code only: the
    logs are public and the response body can carry account values. ``body`` is never printed."""

    def __init__(self, what: str, status: int, body: str):
        m = re.search(r'"code"\s*:\s*"?(\d{1,10})\b', body)
        self.status, self.code, self.body = status, m[1] if m else None, body
        super().__init__(f"{what} -> {status}" + (f" (code {self.code})" if m else ""))


def safe_error(exc: Exception) -> str:
    """What may be printed about a failed request."""
    return str(exc) if isinstance(exc, AlpacaError) else type(exc).__name__


class Alpaca:
    """Minimal Alpaca REST client (paper trading API and market data) on ``requests``.

    ``read_only`` clients refuse every non-GET call, so a dry run cannot reach the order
    endpoint. Keys are only held in request headers and never logged.
    """

    def __init__(self, key: str, secret: str, cfg: dict, read_only: bool = True, http=None):
        import requests

        self.base = cfg["alpaca"]["paper_base_url"].rstrip("/")
        if self.base != PAPER_URL:          # the whole address: a substring could hide another host
            raise ValueError("only the Alpaca paper API may be used")
        self.data = cfg["alpaca"]["data_url"].rstrip("/")
        self.tif = cfg["alpaca"].get("order_time_in_force", "cls")
        if self.tif not in ORDER_WORDS:
            raise ValueError(f"order_time_in_force must be one of {sorted(ORDER_WORDS)}")
        self.read_only = read_only
        self.http = http or requests.Session()
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}

    @classmethod
    def from_env(cls, cfg: dict, read_only: bool = True, http=None):
        key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
        if not (key and secret):
            return None
        return cls(key, secret, cfg, read_only=read_only, http=http)

    timeout, deadline = 30, None          # shortened while the execution log is written

    def _req(self, method: str, url: str, **kw):
        if method != "GET" and self.read_only:
            raise ReadOnlyError(f"read-only client refused {method} {url.split('/v2/')[-1]}")
        if self.deadline is not None and time.monotonic() > self.deadline:
            raise TimeoutError("time budget of the execution log used up")
        r = self.http.request(method, url, headers=self.headers, timeout=self.timeout, **kw)
        if r.status_code >= 400:
            raise AlpacaError(f"alpaca {method} {url.split('/v2/')[-1]}", r.status_code,
                              str(r.text))
        return r.json()

    def get(self, path: str, **params):
        return self._req("GET", f"{self.base}{path}", params=params)

    def get_data(self, path: str, **params):
        return self._req("GET", f"{self.data}{path}", params=params)

    def clock(self) -> dict:
        return self.get("/v2/clock")

    def calendar(self, start: str, end: str) -> list[dict]:
        return self.get("/v2/calendar", start=start, end=end)

    def account(self) -> dict:
        return self.get("/v2/account")

    def positions(self) -> list[dict]:
        return [{**p, "symbol": from_alpaca(p["symbol"])} for p in self.get("/v2/positions")]

    def orders(self, after: str, until: str | None = None, status: str = "all") -> list[dict]:
        p = {"status": status, "after": after, "limit": 500, "direction": "asc"}
        if until:
            p["until"] = until
        return [{**o, "symbol": from_alpaca(o["symbol"])} if o.get("symbol") else o
                for o in self.get("/v2/orders", **p)]

    def day_orders(self, after: str, until: str) -> list[dict]:
        """One day's orders (execution log)."""
        return self.orders(after=after, until=until)

    def bars(self, symbols: list[str], timeframe: str, start: str, end: str, feed: str) -> dict:
        """Unadjusted bars, ``{symbol: [bar]}`` (execution log)."""
        return self._pages("/v2/stocks/bars", "bars", symbols, timeframe=timeframe, start=start,
                           end=end, adjustment="raw", feed=feed)

    def auctions(self, symbols: list[str], start: str, end: str, feed: str) -> dict:
        """Opening and closing auction prints, ``{symbol: [day]}`` (execution log)."""
        return self._pages("/v2/stocks/auctions", "auctions", symbols, start=start, end=end,
                           feed=feed)

    def _pages(self, path: str, key: str, symbols: list[str], **params) -> dict:
        out: dict = {}
        for i in range(0, len(symbols), 100):
            tok = None
            while True:
                p = {**params, "limit": 10000, **({"page_token": tok} if tok else {})}
                d = self._get_symbols(path, symbols[i:i + 100], **p)
                for s, rows in (d.get(key) or {}).items():
                    out.setdefault(from_alpaca(s), []).extend(rows)
                tok = d.get("next_page_token")
                if not tok:
                    break
        return out

    def cash_dividends(self, symbols: list[str], day: str) -> list[dict]:
        """Cash dividends of ``symbols`` with their date on ``day`` (execution log)."""
        out, tok = [], None
        while True:
            p = {"symbols": ",".join(to_alpaca(s) for s in symbols), "types": "cash_dividend",
                 "start": day, "end": day, "limit": 1000, **({"page_token": tok} if tok else {})}
            d = self._req("GET", f"{self.data}/v1/corporate-actions", params=p)
            out += [{**x, "symbol": from_alpaca(x["symbol"])}
                    for x in (d.get("corporate_actions") or {}).get("cash_dividends") or []]
            tok = d.get("next_page_token")
            if not tok:
                return out

    def submit(self, o: Order) -> dict:
        body = {"symbol": to_alpaca(o.symbol), "qty": str(o.qty), "side": o.side, "type": "market",
                "time_in_force": self.tif, "client_order_id": o.client_order_id}
        return self._req("POST", f"{self.base}/v2/orders", json=body)

    def _get_symbols(self, path: str, symbols: list[str], **params):
        """GET for a batch of symbols. Alpaca answers 400 for the whole batch when it does not
        know one of them: that one is left out and logged, the others are still served."""
        left = [to_alpaca(s) for s in symbols]
        while left:
            try:
                return self.get_data(path, symbols=",".join(left), **params)
            except RuntimeError as exc:
                m = re.search(r"invalid symbol: ([A-Za-z0-9.\-/]+)", getattr(exc, "body", ""))
                if not m or m[1] not in left:
                    raise
                log.warning("alpaca does not know %s; left out", m[1])
                left.remove(m[1])
        return {}

    def snapshots(self, symbols: list[str], feed: str) -> dict:
        out: dict = {}
        for i in range(0, len(symbols), 100):
            got = self._get_symbols("/v2/stocks/snapshots", symbols[i:i + 100], feed=feed)
            out.update({from_alpaca(s): v for s, v in got.items()})
        return out

    def daily_bars(self, symbols: list[str], start: str, end: str, feed: str) -> pd.DataFrame:
        """Split- and dividend-adjusted daily bars to the session ``end`` (included), columns
        (field, symbol). The free plan refuses consolidated data of the last 15 minutes, also when
        only the end of the range reaches into them, so the range stops 16 minutes ago."""
        stop = min(pd.Timestamp(end, tz=ET) + pd.Timedelta(hours=23, minutes=59),
                   pd.Timestamp(now_utc()).tz_convert(ET) - pd.Timedelta(minutes=16))
        end = stop.tz_convert("UTC").strftime("%Y-%m-%dT%H:%M:%SZ")
        rows = []
        for i in range(0, len(symbols), 100):
            tok = None
            while True:
                p = {"timeframe": "1Day", "start": start, "end": end,
                     "adjustment": "all", "feed": feed, "limit": 10000}
                if tok:
                    p["page_token"] = tok
                d = self._get_symbols("/v2/stocks/bars", symbols[i:i + 100], **p)
                for s, bars in (d.get("bars") or {}).items():
                    rows += [(from_alpaca(s), b["t"], b["o"], b["h"], b["l"], b["c"]) for b in bars]
                tok = d.get("next_page_token")
                if not tok:
                    break
        df = pd.DataFrame(rows, columns=["symbol", "t", "open", "high", "low", "close"])
        if df.empty:
            return pd.DataFrame()
        df["date"] = pd.to_datetime(df["t"], utc=True).dt.tz_convert(ET).dt.tz_localize(None)
        df["date"] = df["date"].dt.normalize()
        return df.pivot(index="date", columns="symbol", values=["open", "high", "low", "close"])


# --------------------------------------------------------------------------- time / calendar
def window_ok(clock: dict, lo: float = 8, hi: float = 25, now: datetime | None = None):
    """Is the market open with the close ``lo`` to ``hi`` minutes away? -> (ok, minutes, why)."""
    if not clock.get("is_open"):
        return False, None, "market closed"
    now_ = pd.Timestamp(now if now is not None else clock["timestamp"])
    close = pd.Timestamp(clock["next_close"])
    minutes = (close - now_).total_seconds() / 60.0
    if lo <= minutes <= hi:
        return True, minutes, "inside window"
    return False, minutes, f"{minutes:.1f} min to close"


def is_last_session_of_month(day: pd.Timestamp, later_sessions: list) -> bool:
    """True if no trading session of the same month follows ``day``."""
    d = pd.Timestamp(day)
    return not any(pd.Timestamp(s).month == d.month and pd.Timestamp(s) > d
                   for s in later_sessions)


def approx_later_sessions(day: pd.Timestamp) -> list:
    """NYSE sessions after ``day`` in its month from the committed holiday calendar (the standing
    rules outside it): the fallback without the broker's calendar."""
    d = pd.Timestamp(day).date()
    return [pd.Timestamp(x) for x in XH.nyse_month_sessions_after(d)]


def next_month_end_session(day: pd.Timestamp) -> pd.Timestamp:
    """The next rebalance day: the last NYSE session of this month, or of the next one."""
    d = pd.Timestamp(day).normalize()
    later = approx_later_sessions(d)
    if later:
        return later[-1]
    return approx_later_sessions(d + pd.offsets.MonthBegin(1))[-1]


# ------------------------------------------------------------------------------- signals
def ibs_value(close: float, high: float, low: float) -> float | None:
    """Internal bar strength (close - low) / (high - low); None for a bar without range."""
    if any(x is None or not math.isfinite(x) for x in (close, high, low)) or high <= low:
        return None
    return float(min(1.0, max(0.0, (close - low) / (high - low))))


def etf_targets(ibs: dict, held: set, bcfg: dict) -> dict:
    """Walk-forward choice of ``meanrev_etf_opt`` at one close.

    Entry (or keep, restarting the hold) when IBS < ``ibs_entry``; a held ETF stays until IBS is
    above ``ibs_exit``. Returns ``{symbol: {"ibs", "entry", "hold", "weight"}}`` where weight is
    the share of the SLEEVE (0 or the slot). No regime filter (``regime: none``).
    """
    out = {}
    for s in bcfg["universe"]:
        x = ibs.get(s)
        entry = x is not None and x < bcfg["ibs_entry"]
        stay = s in held and x is not None and x <= bcfg["ibs_exit"]
        out[s] = {"ibs": x, "entry": bool(entry), "hold": bool(s in held),
                  "weight": float(bcfg["slot"]) if (entry or stay) else 0.0}
    return out


def momentum_table(close: pd.DataFrame, members: list[str], bcfg: dict) -> pd.DataFrame:
    """Score table at the last row of ``close`` (adjusted closes, dates x tickers).

    ``score`` = total return from t-126 to t-21 (6-1), ``high52`` = close / 52-week high; rows are
    members with a score, sorted best first (ties by ticker). Uses data up to the last row only.
    """
    cols = [c for c in members if c in close.columns]
    c = close[cols]
    score = sig.total_return(c, bcfg["lookback"], bcfg["skip"]).iloc[-1]
    prox = sig.high_proximity(c, bcfg["high_window"]).iloc[-1]
    t = pd.DataFrame({"score": score, "high52": prox}).dropna(subset=["score"])
    t = t.assign(_s=t.index).sort_values(["score", "_s"], ascending=[False, True],
                                         kind="mergesort").drop(columns="_s")
    return t


def momentum_targets(table: pd.DataFrame, bcfg: dict) -> dict:
    """Top ``top_n`` equal weight, as shares of the sleeve."""
    n = int(bcfg["top_n"])
    top = list(table.index[:n])
    return {s: 1.0 / n for s in top}


# --------------------------------------------------------------------------------- orders
@dataclass
class Order:
    sleeve: str
    symbol: str
    side: str
    qty: int
    ref_price: float
    client_order_id: str
    reason: str = ""

    def describe(self, kind: str = "market") -> str:
        return (f"{self.side.upper():4s} {self.qty:>5d} {self.symbol:<6s} {kind} "
                f"(ref {self.ref_price:,.2f}, about USD {self.qty * self.ref_price:,.0f}; "
                f"{self.sleeve}; {self.reason})")


def blocked_symbols(orders_today: list[dict], open_orders: list[dict]) -> tuple[set, dict]:
    """Symbols that must not get a new order: an open order of any kind, or an order of ours
    created today that is not in a failed state (so a rerun never doubles). Also returns the
    number of failed attempts per symbol (for a new client order id)."""
    blocked, attempts = set(), {}
    for o in open_orders:
        blocked.add(o["symbol"])
    for o in orders_today:
        if not str(o.get("client_order_id", "")).startswith(CID_PREFIX + "-"):
            continue
        if str(o.get("status", "")).lower() in FAILED_STATES:
            attempts[o["symbol"]] = attempts.get(o["symbol"], 0) + 1
        else:
            blocked.add(o["symbol"])
    return blocked, attempts


def plan_sleeve_orders(sleeve: str, targets: dict, sleeve_symbols: set, allowed: set,
                       equity: float, sleeve_share: float, positions: dict, prices: dict,
                       tolerance: float, blocked: set, attempts: dict, day: str,
                       reason: str = "") -> tuple[list[Order], list[str]]:
    """Orders that move a sleeve to its targets.

    ``targets``: ``{symbol: share of the SLEEVE}``; the dollar target of a name is
    ``share * sleeve_share * equity`` (never more than the sleeve, no margin). Whole shares,
    long only; sells come first. A held name is resized only if it is off by ``tolerance`` of its
    target value. Symbols outside ``allowed`` or ``sleeve_symbols`` are never touched.
    """
    orders, notes = [], []
    for s in sorted(set(targets) | {p for p in positions if p in sleeve_symbols}):
        if s not in sleeve_symbols or s not in allowed:
            notes.append(f"{s}: not a symbol of {sleeve}, not touched")
            continue
        cur = float(positions.get(s, 0.0))
        if cur < 0:
            notes.append(f"{s}: short position {cur:g} found, not touched (the book is long only)")
            continue
        px = prices.get(s)
        if s in blocked:
            notes.append(f"{s}: an order exists today, skipped (idempotent)")
            continue
        w = float(targets.get(s, 0.0))
        value = w * sleeve_share * equity
        if w > 0:
            if not px or not math.isfinite(px) or px <= 0:
                notes.append(f"{s}: no price, skipped")
                continue
            tq = int(math.floor(value / px))
        else:
            tq = 0
        curq = int(math.floor(cur)) if cur >= 0 else 0
        diff = tq - curq
        if diff == 0:
            continue
        if tq > 0 and curq > 0 and px and abs(diff) * px < tolerance * value:
            continue                                    # small drift: no trade
        if not px or px <= 0:
            notes.append(f"{s}: no price for a sell, skipped")
            continue
        side = "buy" if diff > 0 else "sell"
        orders.append(Order(sleeve, s, side, abs(diff), float(px),
                            client_order_id(day, sleeve, s, attempts.get(s, 0)), reason))
    orders.sort(key=lambda o: (o.side != "sell", o.symbol))
    return orders, notes


# -------------------------------------------------------------------------- model book
def model_step(held: dict, rets: dict, target: dict | None, cost_bps) -> dict:
    """One day of a model sleeve. ``held``: weights (share of sleeve NAV) held through the day
    (decided at the previous close); ``rets``: that day's returns; ``target``: weights decided at
    this close (None = no trade, the book drifts). Cost per side in bp per unit of turnover,
    charged on the day of the trade, as in the research simulation."""
    gross = sum(w * rets.get(s, 0.0) for s, w in held.items())
    pre = {s: w * (1 + rets.get(s, 0.0)) / (1 + gross) for s, w in held.items()}
    if target is None:
        return {"gross": gross, "cost": 0.0, "turnover": 0.0, "new": pre,
                "ret": gross}
    turn, cost = 0.0, 0.0
    for s in set(pre) | set(target):
        d = abs(target.get(s, 0.0) - pre.get(s, 0.0))
        turn += d
        cost += d * (cost_bps(s) if callable(cost_bps) else float(cost_bps)) / 1e4
    new = {s: w for s, w in target.items() if w > 1e-12}
    return {"gross": gross, "cost": cost, "turnover": turn, "new": new, "ret": gross - cost}


def fmt_holdings(h: dict, nd: int = 4) -> str:
    return "|".join(f"{s}:{v:.{nd}f}" if nd else f"{s}:{int(v)}" for s, v in sorted(h.items())
                    if v)


def parse_holdings(text) -> dict:
    if not isinstance(text, str) or not text:
        return {}
    return {a: float(b) for a, b in (p.split(":") for p in text.split("|"))}


def read_rows(path: Path, cols: list[str]) -> pd.DataFrame:
    if Path(path).exists():
        return pd.read_csv(path, dtype={"date": str})
    return pd.DataFrame(columns=cols)


def append_rows(path: Path, rows: list[dict], cols: list[str], key: list[str]) -> int:
    """Append rows whose key is not in the file yet (idempotent, never rewrites old rows)."""
    path = Path(path)
    old = read_rows(path, cols)
    have = set(map(tuple, old[key].astype(str).to_numpy())) if len(old) else set()
    new = [r for r in rows if tuple(str(r[k]) for k in key) not in have]
    if not new:
        return 0
    if len(old.columns) < len(cols) and list(old.columns) == cols[:len(old.columns)] \
            and path.exists():
        _add_columns(path, cols)
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(new)[cols]
    df.to_csv(path, mode="a", header=not path.exists() or path.stat().st_size == 0,
              index=False, float_format="%.8g")
    return len(new)


def _add_columns(path: Path, cols: list[str]) -> None:
    """Extend a file written before ``cols`` grew: new header, empty trailing fields, the old
    values untouched."""
    head, *body = path.read_text().splitlines()
    pad = "," * (len(cols) - len(head.split(",")))
    path.write_text("\n".join([",".join(cols)] + [ln + pad for ln in body]) + "\n")


# ------------------------------------------------------------------- 15:38 signal inputs
def reversal_universe(cfg: dict) -> list[str]:
    return list(dict.fromkeys(s for b in cfg["books"].values() if b["type"] == "etf_reversal"
                              for s in b["universe"]))


def signals_path(cfg: dict, day: str, hist: Path | None = None) -> Path:
    return gen_dir(cfg, hist) / "signals" / f"{day}.json"


def load_signals(cfg: dict, hist: Path | None = None) -> dict:
    """``{day: recorded inputs}``; an unreadable file counts as missing."""
    out = {}
    for p in sorted((gen_dir(cfg, hist) / "signals").glob("*.json")):
        try:
            out[p.stem] = json.loads(p.read_text())
        except (OSError, ValueError) as exc:
            log.warning("unreadable signal file %s: %s", p.name, exc)
    return out


def snapshot_ibs(doc: dict | None, symbols) -> dict:
    """``{symbol: IBS}`` of the symbols the day's file has a value for."""
    got = (doc or {}).get("symbols") or {}
    return {s: float(got[s]["ibs"]) for s in symbols
            if s in got and got[s].get("ibs") is not None}


def record_signals(cfg: dict, client, ts: pd.Timestamp, out=print,
                   quotes: dict | None = None) -> dict:
    """Write the reversal universe's 15:38 inputs of today, once (never overwritten). Returns the
    fetched inputs so the trade decides on the same numbers. A failure is logged, never raised."""
    today = ts.strftime("%Y-%m-%d")
    rows: dict = {}
    try:
        feed = cfg["alpaca"]["intraday_feed"]
        syms = reversal_universe(cfg)
        snaps = client.snapshots(syms, feed)
        if quotes is not None:
            quotes.update(PL.quote_map(snaps))
        for s in syms:
            try:
                trade, bar = snaps[s]["latestTrade"], snaps[s]["dailyBar"]
                stale = any("t" in x and pd.Timestamp(x["t"]).tz_convert(ET).strftime("%Y-%m-%d")
                            != today for x in (trade, bar))
                last, high, low = float(trade["p"]), float(bar["h"]), float(bar["l"])
            except (KeyError, TypeError, ValueError):
                continue
            x = None if stale else ibs_value(last, high, low)
            if x is not None:
                rows[s] = {"last": last, "high": high, "low": low, "ibs": x}
        if not rows:
            out("  warning: no usable 15:38 snapshot; signal inputs not recorded")
            return rows
        p = signals_path(cfg, today)
        if p.exists():
            out(f"  signal inputs of {today} already recorded, kept")
            return rows
        p.parent.mkdir(parents=True, exist_ok=True)
        with p.open("x") as fh:
            json.dump({"date": today, "generation": cfg["generation"],
                       "timestamp": ts.isoformat(), "feed": feed, "symbols": rows}, fh, indent=1)
            fh.write("\n")
        missing = [s for s in syms if s not in rows]
        out(f"  signal inputs recorded ({len(rows)} symbols"
            + (f"; missing {', '.join(missing)}" if missing else "") + ")")
    except Exception as exc:          # recording must not stop trading
        out(f"  warning: signal inputs not recorded: {exc}")
    return rows


def ibs_check_rows(cfg: dict, frames: dict, signals: dict) -> list[dict]:
    """Recorded 15:38 IBS against the IBS of the official daily bar, per day and symbol."""
    bc = next((b for b in cfg["books"].values() if b["type"] == "etf_reversal"), None)
    out = []
    for day, doc in signals.items():
        d = pd.Timestamp(day)
        if bc is None or d not in frames["close"].index:
            continue
        for s, x in snapshot_ibs(doc, reversal_universe(cfg)).items():
            if s not in frames["close"].columns:
                continue
            y = ibs_value(*(float(frames[k].at[d, s]) for k in ("close", "high", "low")))
            if y is None:             # no official bar yet: try again at the next run
                continue
            out.append({"date": day, "symbol": s, "feed": doc.get("feed"), "ibs_snapshot": x,
                        "ibs_daily": y, "snapshot_entry": x < bc["ibs_entry"],
                        "snapshot_exit": x > bc["ibs_exit"], "daily_entry": y < bc["ibs_entry"],
                        "daily_exit": y > bc["ibs_exit"]})
    return out


# ------------------------------------------------------------------------------- data I/O
def clean_members(tickers: list[str], etfs: set) -> list[str]:
    return sorted({t for t in tickers if t and t not in etfs})


def load_yahoo(tickers: list[str], start: str) -> tuple[dict, dict]:
    """Adjusted OHLC frames and raw closes from Yahoo (yfinance) -> (frames, errors)."""
    from .providers.yahoo import YahooProvider

    prov = YahooProvider()
    cl, hi, lo, raw = {}, {}, {}, {}
    for t, df in prov.daily(list(dict.fromkeys(tickers)), start):
        cl[t], hi[t], lo[t], raw[t] = df["close"], df["high"], df["low"], df["close_raw"]
    mk = lambda d: pd.DataFrame(d).sort_index()  # noqa: E731
    return {"close": mk(cl), "high": mk(hi), "low": mk(lo), "raw": mk(raw)}, dict(prov.errors)


def drop_incomplete(frames: dict, now: datetime | None = None) -> dict:
    """Drop today's bar while the session may still be running: until 20 minutes after the NYSE
    close, which is 13:00 ET on early-close days."""
    now_et = pd.Timestamp(now or datetime.now(UTC)).tz_convert(ET)
    close = XH.nyse_close(now_et.date())
    final = close.hour * 60 + close.minute + 20
    out = {}
    for k, f in frames.items():
        minute = now_et.hour * 60 + now_et.minute
        if len(f) and f.index[-1].date() == now_et.date() and minute < final:
            f = f.iloc[:-1]
        out[k] = f
    return out


def history_start(days: int = 440) -> str:
    return (pd.Timestamp.now() - pd.Timedelta(days=days)).strftime("%Y-%m-%d")


def load_state(cfg: dict | None = None, hist: Path | None = None) -> dict | None:
    p = (gen_dir(cfg, hist) if cfg else Path(hist or HISTORY)) / "state.json"
    return json.loads(p.read_text()) if p.exists() else None


def jdump(path: Path, obj) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    # NaN and Infinity are not JSON: a browser rejects the whole file. Written as null.
    Path(path).write_text(json.dumps(_finite(obj), indent=1, default=_json_default,
                                     allow_nan=False) + "\n")


def _finite(o):
    if isinstance(o, dict):
        return {k: _finite(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_finite(v) for v in o]
    if isinstance(o, (float, np.floating)) and not math.isfinite(o):
        return None
    return o


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.isoformat()
    raise TypeError(type(o))


def _f(x):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else float(x)


# --------------------------------------------------------------------------- record command
def alpaca_in_sync(day: pd.Timestamp, now: datetime | None = None) -> bool:
    """Do the account's positions still describe the close of ``day``? True until the open of
    the next NYSE session (the committed holiday calendar; a weekday outside it counts as one)."""
    now_et = pd.Timestamp(now or datetime.now(UTC)).tz_convert(ET)
    nxt = pd.Timestamp(day).normalize() + pd.Timedelta(days=1)
    for _ in range(10):                       # no closure of the exchange lasts ten days
        if XH.nyse_is_session(nxt.date()):
            break
        nxt += pd.Timedelta(days=1)
    return now_et.tz_localize(None) < nxt + pd.Timedelta(hours=9, minutes=30)


def fills_from_orders(orders: list[dict], sleeve_of: dict | None,
                      raw_close: pd.DataFrame) -> list[dict]:
    """Fill rows (one per order with filled shares; a partial fill is recorded as filled)."""
    rows = []
    for o in orders:
        q = float(o.get("filled_qty") or 0)
        s = o.get("symbol")
        if q <= 0 or (sleeve_of is not None and s not in sleeve_of) or not o.get("filled_at"):
            continue
        t = pd.Timestamp(o["filled_at"]).tz_convert(ET)
        d = t.strftime("%Y-%m-%d")
        p = float(o["filled_avg_price"])
        ref = None
        if pd.Timestamp(d) in raw_close.index and s in raw_close.columns:
            v = raw_close.at[pd.Timestamp(d), s]
            ref = float(v) if np.isfinite(v) else None
        sign = 1 if o["side"] == "buy" else -1
        slip = None if not ref else sign * (p - ref) / ref * 1e4
        rows.append({"date": d, "sleeve": sleeve_of[s] if sleeve_of else "net", "symbol": s,
                     "side": o["side"],
                     "qty": q, "fill_price": p,
                     "fill_time": t.strftime("%H:%M:%S"), "ref_close": ref,
                     "slippage_bp": slip})
    return rows


# ----------------------------------------------------------------------------- build command
def order_rows(orders: list[dict]) -> list[dict]:
    """How each of our orders ended (``filled``, ``expired``, ``canceled``, ...), so that a missed
    fill can be explained. Orders that are still working are left for the next run."""
    rows = []
    for o in orders:
        cid, status = str(o["client_order_id"]), str(o.get("status", "")).lower()
        day = re.match(rf"{CID_PREFIX}-(\d{{4}}-\d{{2}}-\d{{2}})-", cid)
        if not day or status not in {"filled", *FAILED_STATES}:
            continue
        rows.append({"date": day.group(1), "symbol": o.get("symbol"), "side": o.get("side"),
                     "qty": _f(o.get("qty")), "filled_qty": _f(o.get("filled_qty") or 0),
                     "status": status, "time_in_force": o.get("time_in_force"),
                     "client_order_id": cid})
    return rows


def fetch_benchmarks(symbols: list[str], start: str) -> dict:
    """Daily closes of the benchmarks from Yahoo (never committed); {} on failure."""
    try:
        from .providers.yahoo import YahooProvider

        return {t: df["close_raw"].where(df["close_raw"].notna(), df["close"])
                for t, df in YahooProvider().daily(symbols, start)}
    except Exception as exc:
        log.warning("benchmark fetch failed: %s", exc)
        return {}


def model_trades(rows: pd.DataFrame, sleeve: str) -> list[dict]:
    """Trades of the model book from the change in holdings between rows (weights of the sleeve)."""
    out, prev = [], {}
    for r in rows.itertuples():
        cur = parse_holdings(r.holdings)
        for s in sorted(set(cur) | set(prev)):
            d = cur.get(s, 0.0) - prev.get(s, 0.0)
            if abs(d) > 0.02 * max(cur.get(s, 0.0), prev.get(s, 0.0), 1e-9) and abs(d) > 1e-3:
                out.append({"date": r.date, "symbol": s, "side": "buy" if d > 0 else "sell",
                            "weight_change": round(d, 4), "sleeve": sleeve})
        prev = cur
    return out


def _nav_series(df: pd.DataFrame) -> list[dict]:
    return [{"date": r.date, "nav": round(float(r.nav), 4), "ret": float(r.ret)}
            for r in df.itertuples()]





# =========================================================================== books, approval
def book_ids(cfg: dict) -> list[str]:
    return list(cfg["books"])


def btype(cfg: dict, book: str) -> str:
    return cfg["books"][book]["type"]


def gen_dir(cfg: dict, hist: Path | None = None) -> Path:
    """Committed files of this generation (``history/paper/gen<N>/``); the files of the 14 Dec
    generation stay in ``history/paper/`` itself, untouched."""
    return Path(hist or HISTORY) / f"gen{cfg['generation']}"


def canonical_hash(obj) -> str:
    """SHA-256 of the JSON form with sorted keys: the config hash of a book block."""
    txt = json.dumps(obj, sort_keys=True, separators=(",", ":"), default=str)
    return hashlib.sha256(txt.encode()).hexdigest()


def book_hash(cfg: dict, book: str) -> str:
    """Config hash of a book. The core book's hash also covers the blocks of its components,
    because a change to a component changes what the core trades."""
    block = cfg["books"][book]
    if block.get("type") == "portfolio":
        return canonical_hash({"block": block, "components": {
            c: canonical_hash(cfg["books"][c]) for c in block["components"]}})
    return canonical_hash(block)


def load_approved(hist: Path | None = None) -> dict:
    p = Path(hist or HISTORY) / "approved.json"
    return json.loads(p.read_text()) if p.exists() else {}


def book_status(cfg: dict, approved: dict) -> dict:
    """``{book: {version, hash, active, status, approved_at, approved_by}}``. A book is ACTIVE
    only when approved.json holds exactly its current version and hash; otherwise PENDING."""
    out = {}
    for b in book_ids(cfg):
        h, v = book_hash(cfg, b), int(cfg["books"][b]["version"])
        a = approved.get(b) or {}
        ok = a.get("hash") == h and int(a.get("version", -1)) == v
        out[b] = {"version": v, "hash": h, "active": ok,
                  "status": "active" if ok else "awaiting approval",
                  "approved_at": a.get("approved_at") if ok else None,
                  "approved_by": a.get("approved_by") if ok else None,
                  "approved_version": a.get("version")}
    return out


VERSION_COLS = ["approved_at", "book", "version", "hash", "approved_by", "git_sha", "record",
                "generation"]


def approve(cfg: dict, books: list[str], by: str, sha: str, hist: Path | None = None,
            now: datetime | None = None) -> list[dict]:
    """Write the CURRENT version and hash of ``books`` into approved.json and append them to
    versions.csv. Run once the owner has agreed in chat (docs/PAPER_WORKFLOW.md)."""
    hist = Path(hist or HISTORY)
    when = (now or now_utc()).strftime("%Y-%m-%dT%H:%M:%SZ")
    approved = load_approved(hist)
    rows = []
    for b in books:
        if b not in cfg["books"]:
            raise SystemExit(f"unknown book {b!r}")
        entry = {"version": int(cfg["books"][b]["version"]), "hash": book_hash(cfg, b),
                 "approved_at": when, "approved_by": by, "git_sha": sha}
        approved[b] = entry
        rows.append({"approved_at": when, "book": b, "version": entry["version"],
                     "hash": entry["hash"], "approved_by": by, "git_sha": sha,
                     "record": cfg["books"][b]["record"], "generation": cfg["generation"]})
    jdump(hist / "approved.json", dict(sorted(approved.items())))
    append_rows(hist / "versions.csv", rows, VERSION_COLS, ["book", "version", "hash"])
    return rows


# ============================================================================ universes
def universe_of(cfg: dict, book: str, ndx: list[str], sp: list[str]) -> list[str]:
    """Tickers a book may rank or hold: its member list or its fixed ETF list."""
    b = cfg["books"][book]
    t = b["type"]
    if t == "ndx_momentum":
        return list(ndx)
    if t == "etf_reversal":
        return list(b["universe"])
    if t == "rotation":
        u = b["universe"]
        return list(sp) if u["kind"] == "sp500" else list(u["symbols"])
    return []


def etf_symbols(cfg: dict) -> set:
    """Fixed ETF tickers of all books (never ranked as stocks in a stock book)."""
    out: set = set()
    for b in cfg["books"].values():
        if b["type"] == "etf_reversal":
            out |= set(b["universe"])
        elif b["type"] == "rotation" and b["universe"]["kind"] == "etfs":
            out |= set(b["universe"]["symbols"])
    return out


def universes(cfg: dict, ndx: list[str], sp: list[str]) -> dict:
    return {b: universe_of(cfg, b, ndx, sp) for b in book_ids(cfg)}


def needs_rates(cfg: dict) -> bool:
    return any(b.get("abs_lookback") for b in cfg["books"].values())


def components_of(cfg: dict, book: str) -> list[str]:
    return list(cfg["books"][book].get("components") or [])


def units_of(cfg: dict, book: str) -> list[str]:
    """Ledger units of a book: itself, plus one sub-ledger per component for the core book."""
    return [book] + [f"{book}{L.SEP}{c}" for c in components_of(cfg, book)]


# ================================================================================ model book
def is_month_end_at(idx: pd.DatetimeIndex, i: int, later_sessions) -> bool:
    d = idx[i]
    if i < len(idx) - 1:
        return idx[i + 1].month != d.month
    return is_last_session_of_month(d, later_sessions(d))


def rule_target(cfg: dict, book: str, close: pd.DataFrame, members: list[str], held: dict,
                rates: pd.Series | None, first: bool = False) -> dict:
    """Target weights (shares of the sleeve) that a momentum-type book decides at the last row of
    ``close``: the single place the model replay, the signals and the trade job share."""
    bcfg = cfg["books"][book]
    if bcfg["type"] == "ndx_momentum":
        return momentum_targets(momentum_table(close, members, bcfg), bcfg)
    cols = [c for c in members if c in close.columns]
    sub = close[cols]
    names = [s for s in held if s != bcfg.get("defensive")]
    prev = PB.seed_prev(sub, bcfg, rates, members) if first else names
    return PB.rotation_decision(sub, bcfg, prev, rates, members)[0]


def replay_model(book: str, cfg: dict, frames: dict, members: list[str], model_rows: pd.DataFrame,
                 later_sessions, rates: pd.Series | None = None, notes: list | None = None,
                 signals: dict | None = None) -> list[dict]:
    """Rows to append to ``model_<book>.csv``: every close from the start date (or the day after
    the last recorded row) to the last bar in ``frames``.

    ``frames``: ``{"close","high","low"}`` frames (adjusted, dates x tickers). ``members``:
    the tickers the book may use (for a stock book today's member list). ``later_sessions``:
    ``f(day) -> sessions after day in its month`` (used only on the last bar). ``signals``:
    the recorded 15:38 inputs (``load_signals``). The ETF reversal decides ONLY on those, never
    on the official bar, and fills at the official close; a symbol or day without them is held
    unchanged.
    """
    bcfg = cfg["books"][book]
    typ = bcfg["type"]
    close = frames["close"]
    start = pd.Timestamp(cfg["start"])
    last = pd.Timestamp(model_rows["date"].iloc[-1]) if len(model_rows) else None
    idx = close.index
    todo = [d for d in idx if d >= start and (last is None or d > last)]
    if not todo:
        return []
    if len(model_rows):
        held = parse_holdings(model_rows["holdings"].iloc[-1])
        nav = float(model_rows["nav"].iloc[-1])
    else:
        held, nav = {}, 100.0
    first_ever = not len(model_rows)
    rets = close.pct_change(fill_method=None)
    out = []
    for d in todo:
        i = idx.get_loc(d)
        r = {s: float(rets.iloc[i][s]) for s in held if s in rets.columns
             and np.isfinite(rets.iloc[i][s])} if i > 0 else {}
        target = None
        src = "daily"
        if typ == "etf_reversal":
            x = snapshot_ibs((signals or {}).get(d.strftime("%Y-%m-%d")), bcfg["universe"])
            src = "snapshot" if x else "none"
            if x:
                t = etf_targets(x, set(held), bcfg)
                target = {s: v["weight"] for s, v in t.items() if v["weight"] > 0}
                gross = sum(w * r.get(s, 0.0) for s, w in held.items())
                target.update({s: w * (1 + r.get(s, 0.0)) / (1 + gross)
                               for s, w in held.items() if s not in x})
            cost = lambda s: float(bcfg["cost_bps"][s])  # noqa: E731
        else:
            if is_month_end_at(idx, i, later_sessions) or (first_ever
                                                            and bcfg.get("initial_rebalance")):
                try:
                    target = rule_target(cfg, book, close.iloc[:i + 1], members, held, rates,
                                         first_ever)
                except ValueError as exc:
                    if notes is not None:
                        notes.append(f"{book}: no decision on {d.date()} ({exc})")
            cost = float(bcfg["cost_bps"])
        st = model_step(held, r, target, cost)
        held = st["new"]
        first_ever = False
        nav *= 1 + st["ret"]
        out.append({"date": d.strftime("%Y-%m-%d"), "ret": st["ret"], "nav": nav,
                    "gross_ret": st["gross"], "cost": st["cost"], "turnover": st["turnover"],
                    "exposure": sum(held.values()), "n_pos": len(held),
                    "holdings": fmt_holdings(held), "sub": "",
                    "generation": cfg["generation"], "version": bcfg["version"],
                    "signal_src": src})
    return out


def replay_core(book: str, cfg: dict, comp_rows: dict, model_rows: pd.DataFrame, later_sessions,
                root: Path | None = None) -> list[dict]:
    """Rows of the core book's model file. Its capital sits in sub-sleeves, one per component;
    the shares drift with the components' returns (``comp_rows``: the component books' own model
    rows) and are reset to inverse-volatility weights at the month ends (and once at the start);
    the symbol holdings are the shares times each component's holdings."""
    bcfg = cfg["books"][book]
    comps = bcfg["components"]
    start = pd.Timestamp(cfg["start"])
    cr = {c: comp_rows[c].set_index("date") for c in comps if len(comp_rows.get(c, []))}
    if len(cr) < len(comps):
        return []
    dates = sorted(set.intersection(*[set(r.index) for r in cr.values()]))
    last = model_rows["date"].iloc[-1] if len(model_rows) else None
    todo = [d for d in dates if pd.Timestamp(d) >= start and (last is None or d > last)]
    if not todo:
        return []
    mret = {c: pd.Series({pd.Timestamp(d): float(v) for d, v in cr[c]["ret"].items()})
            for c in comps}
    idx = pd.DatetimeIndex([pd.Timestamp(d) for d in dates])
    if len(model_rows):
        held = {k: float(v) for k, v in
                (p.split(":") for p in str(model_rows["sub"].iloc[-1]).split("|") if p)}
        nav = float(model_rows["nav"].iloc[-1])
    else:
        held, nav = {}, 100.0
    first_ever = not len(model_rows)
    out = []
    reversal = [c for c in comps if cfg["books"][c]["type"] == "etf_reversal"]
    for d in todo:
        i = idx.get_loc(pd.Timestamp(d))
        r = {c: float(cr[c].at[d, "ret"]) for c in comps}
        srcs = [cr[c].at[d, "signal_src"] for c in reversal if "signal_src" in cr[c].columns]
        src = ("none" if "none" in srcs else "snapshot") if reversal else "daily"
        target = None
        if is_month_end_at(idx, i, later_sessions) or (first_ever
                                                        and bcfg.get("initial_rebalance")):
            R = PB.core_matrix(bcfg, cfg["start"], {c: s[s.index <= pd.Timestamp(d)]
                                                    for c, s in mret.items()}, root)
            target = PB.core_weights(R, bcfg) or None
        st = model_step(held, r, target, float(bcfg["cost_bps"]))
        held = st["new"]
        first_ever = False
        nav *= 1 + st["ret"]
        sym: dict = {}
        for c, sh in held.items():
            for s, w in parse_holdings(cr[c].at[d, "holdings"]).items():
                sym[s] = sym.get(s, 0.0) + sh * w
        out.append({"date": d, "ret": st["ret"], "nav": nav, "gross_ret": st["gross"],
                    "cost": st["cost"], "turnover": st["turnover"], "exposure": sum(sym.values()),
                    "n_pos": len(sym), "holdings": fmt_holdings(sym),
                    "sub": fmt_holdings(held), "generation": cfg["generation"],
                    "version": bcfg["version"], "signal_src": src})
    return out


# ================================================================================ data / state
def fetch_members(state: dict | None) -> tuple[list[str], str]:
    """Today's Nasdaq-100 members from Wikipedia (the builder in ``refdata``); on failure the
    list of the last committed state, labelled as such."""
    from . import refdata

    try:
        cur = refdata.parse_ndx_current(json.loads(refdata.wikipedia_get(
            refdata.NDX_CURRENT_URL))["parse"]["wikitext"])
        if len(cur) >= 90:
            return cur, "wikipedia"
        log.warning("wikipedia member list too short (%d)", len(cur))
    except Exception as exc:
        log.warning("could not fetch Nasdaq-100 members: %s", exc)
    if state and state.get("members"):
        return list(state["members"]), f"state.json of {state.get('asof')}"
    return [], "unavailable"


def fetch_sp500(state: dict | None) -> tuple[list[str], str]:
    cur, src = PB.fetch_sp500_members()
    if cur:
        return cur, src
    if state and state.get("members_sp500"):
        return list(state["members_sp500"]), f"state.json of {state.get('asof')}"
    return [], "unavailable"


def load_members(cfg: dict, state: dict | None) -> tuple[dict, dict]:
    """(``{"ndx": [...], "sp500": [...]}``, sources). Only the lists the config needs."""
    types = {(b["type"], b["universe"]["kind"] if b["type"] == "rotation" else None)
             for b in cfg["books"].values()}
    etfs = etf_symbols(cfg)
    ndx, sp, src = [], [], {}
    if any(t == "ndx_momentum" for t, _ in types):
        ndx, src["ndx"] = fetch_members(state)
        ndx = clean_members(ndx, etfs)
    if ("rotation", "sp500") in types:
        sp, src["sp500"] = fetch_sp500(state)
        sp = clean_members(sp, etfs)
    return {"ndx": ndx, "sp500": sp}, src


def rates_cache(cfg: dict, hist: Path | None = None) -> Path:
    return gen_dir(cfg, hist) / "rates_dtb3.csv"


def load_rates(cfg: dict, hist: Path | None = None, given: pd.Series | None = None,
               fetch=None) -> tuple[pd.Series | None, str]:
    """T-bill series (FRED DTB3, % p.a.) for the books with an absolute-momentum switch: fetched,
    cached in the generation folder, the cache used if FRED is unreachable."""
    if not needs_rates(cfg):
        return None, "not needed"
    p = rates_cache(cfg, hist)
    if given is not None:
        return given, "given"
    try:
        s = (fetch or PB.fetch_dtb3)()
        s = s[s.index >= pd.Timestamp(cfg["start"]) - pd.Timedelta(days=900)]
        p.parent.mkdir(parents=True, exist_ok=True)
        s.rename("dtb3").rename_axis("date").to_csv(p)
        return s, "FRED DTB3"
    except Exception as exc:
        log.warning("T-bill series unavailable: %s", exc)
    if p.exists():
        df = pd.read_csv(p, parse_dates=["date"])
        return df.set_index("date")["dtb3"], "cache"
    return None, "unavailable"


def load_ledger(cfg: dict, hist: Path | None = None) -> dict | None:
    p = gen_dir(cfg, hist) / "ledger.json"
    if not p.exists():
        return None
    led = json.loads(p.read_text())
    if any("open" not in st for st in led["units"].values()):
        # written before unfilled shares were kept: derive them from the last booked day
        q = intents_path(cfg, str(led.get("asof")), hist)
        rows = read_rows(gen_dir(cfg, hist) / "allocations.csv", ALLOC_COLS)
        rows = rows[rows["date"].astype(str) == str(led.get("asof"))].to_dict("records")
        miss = L.missing_shares(json.loads(q.read_text()), rows) if q.exists() else {}
        for u, st in led["units"].items():
            st.setdefault("open", miss.get(u, {}))
    return led


def save_ledger(cfg: dict, led: dict, hist: Path | None = None) -> None:
    jdump(gen_dir(cfg, hist) / "ledger.json", led)


def intents_path(cfg: dict, day: str, hist: Path | None = None) -> Path:
    return gen_dir(cfg, hist) / "intents" / f"{day}.json"


def load_intents(cfg: dict, hist: Path | None = None) -> dict:
    d = gen_dir(cfg, hist) / "intents"
    return {p.stem: json.loads(p.read_text()) for p in sorted(d.glob("*.json"))} \
        if d.exists() else {}


# ================================================================================ signals command
def next_rebalance_str(d: pd.Timestamp) -> str:
    return str(next_month_end_session(d).date())


def compute_signals(cfg: dict, frames: dict, ctx: dict, held: dict, later_sessions,
                    force_rebalance: bool = False, core_now: dict | None = None) -> dict:
    """Signals from the last complete bar of ``frames`` (what ``signals`` prints, what ``record``
    stores in state.json). ``held``: model holdings per book (share of the sleeve)."""
    close = frames["close"]
    d = close.index[-1]
    reb = force_rebalance or is_last_session_of_month(d, later_sessions(d))
    out: dict = {"asof": d.strftime("%Y-%m-%d"), "leaders": {}}
    for b in book_ids(cfg):
        bc = cfg["books"][b]
        t = bc["type"]
        if t == "etf_reversal":
            if "snapshots" in ctx:          # record: the 15:38 inputs, as the books decided
                got = snapshot_ibs(ctx["snapshots"].get(out["asof"]), bc["universe"])
                x = {s: got.get(s) for s in bc["universe"]}
                source = "snapshot" if got else "none"
            else:                           # `signals` preview from daily bars
                x = {s: ibs_value(float(close[s].iloc[-1]), float(frames["high"][s].iloc[-1]),
                                  float(frames["low"][s].iloc[-1])) for s in bc["universe"]
                     if s in close.columns}
                source = "daily"
            et = etf_targets(x, set(held.get(b, {})), bc)
            for v in et.values():
                if source != "daily" and v["ibs"] is None and v["hold"]:
                    v["weight"] = float(bc["slot"])        # no decision: still held
            out[b] = {"source": source, "signals": [{"symbol": s, **v} for s, v in et.items()]}
        elif t in ("ndx_momentum", "rotation"):
            mem = ctx["members"].get(b) or []
            try:
                tgt = rule_target(cfg, b, close, mem, held.get(b, {}),
                                  ctx.get("rates")) if mem else {}
            except ValueError:
                tgt = {}
            cols = [c for c in mem if c in close.columns]
            out[b] = {"rebalance_today": bool(reb), "next_rebalance": next_rebalance_str(d),
                      "target": [{"symbol": s, "weight": w} for s, w in tgt.items()],
                      "universe_size": len(cols)}
            if bc.get("leaders") and cols:
                sc = PB.signal_score(bc.get("signal_def") or {"kind": "total_return",
                                                              "lookback": bc["lookback"],
                                                              "skip": bc["skip"]},
                                     close[cols]).iloc[-1].dropna()
                sc = sc.to_frame("score").assign(_s=sc.index).sort_values(
                    ["score", "_s"], ascending=[False, True], kind="mergesort")
                prox = sig.high_proximity(close[cols], 252).iloc[-1]
                out["leaders"][b] = [{"rank": i + 1, "symbol": s, "score": _f(r.score),
                                      "high_52w": _f(prox.get(s)), "in_book": s in tgt}
                                     for i, (s, r) in enumerate(sc.head(bc["leaders"]).iterrows())]
        elif t == "portfolio":
            w = core_now or {}
            out[b] = {"rebalance_today": bool(reb), "next_rebalance": next_rebalance_str(d),
                      "weights": [{"component": c, "weight": v} for c, v in w.items()]}
    return out


def cmd_signals(cfg: dict, args) -> int:
    state = load_state(cfg)
    members, src = load_members(cfg, state)
    syms = sorted({s for u in universes(cfg, members["ndx"], members["sp500"]).values()
                   for s in u})
    frames, errors = load_yahoo(syms, history_start())
    if frames["close"].empty:
        print("no price data")
        return 1
    rates, rsrc = load_rates(cfg)
    held = {}
    for b in book_ids(cfg):
        mr = read_rows(gen_dir(cfg) / f"model_{b}.csv", MODEL_COLS)
        held[b] = parse_holdings(mr["holdings"].iloc[-1]) if len(mr) else {}
    ctx = {"members": universes(cfg, members["ndx"], members["sp500"]), "rates": rates}
    out = compute_signals(cfg, frames, ctx, held, approx_later_sessions)
    print(f"signals as of the close of {out['asof']} (Yahoo daily bars; members: {src}; "
          f"T-bill: {rsrc}; {len(errors)} tickers without data)")
    for b in book_ids(cfg):
        o = out.get(b) or {}
        print(f"\n{b} (version {cfg['books'][b]['version']}):")
        if "target" in o:
            print("  target:", ", ".join(f"{t['symbol']} {t['weight']:.0%}" for t in o["target"])
                  or "cash", f"| rebalance today: {o['rebalance_today']} "
                  f"(next about {o['next_rebalance']})")
        for r in o.get("signals", []):
            ibs = "n/a" if r["ibs"] is None else f"{r['ibs']:.3f}"
            print(f"   {r['symbol']:<4s} IBS {ibs}  entry={r['entry']}  held={r['hold']}")
        for w in o.get("weights", []):
            print(f"   {w['component']:<18s} {w['weight']:.1%}")
    return 0


# ================================================================================ trade command
def now_utc() -> datetime:
    return datetime.now(UTC)


class TradeEnv:
    """Prices and rule inputs of one trade run (intraday snapshots, daily history, calendar)."""

    def __init__(self, cfg, client, today, last, hi, lo, reb, ctx_members, rates):
        self.cfg, self.client, self.today = cfg, client, today
        self.last, self.hi, self.lo, self.reb = last, hi, lo, reb
        self.members, self.rates = ctx_members, rates
        self._close: dict = {}

    def close(self, symbols) -> pd.DataFrame:
        key = tuple(sorted(symbols))
        if key not in self._close:
            a = self.cfg["alpaca"]
            prev_day = (pd.Timestamp(self.today) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            bars = self.client.daily_bars(list(key), history_start(), prev_day, a["history_feed"])
            c = bars["close"].copy()
            c.loc[pd.Timestamp(self.today)] = pd.Series(self.last)
            self._close[key] = c.sort_index()
        return self._close[key]


def unit_rule_target(env: TradeEnv, book: str, pos: dict, force: bool
                     ) -> tuple[dict | None, list[str]]:
    """What a book's rule asks for today, as weights of the sleeve; None = no decision today."""
    cfg = env.cfg
    bc = cfg["books"][book]
    lines: list[str] = []
    if bc["type"] == "etf_reversal":
        etfs = bc["universe"]
        held = {s for s in etfs if pos.get(s, 0) > 0}
        ibs = {s: ibs_value(env.last.get(s), env.hi.get(s), env.lo.get(s))
               if s in env.last and s in env.hi else None for s in etfs}
        et = etf_targets(ibs, held, bc)
        for s, v in et.items():
            ibs_s = "n/a" if v["ibs"] is None else f"{v['ibs']:.3f}"
            lines.append(f"  {s:<4s} IBS {ibs_s}  entry={v['entry']}  held={v['hold']}  "
                         f"target {v['weight']:.0%} of the sleeve")
        return {s: v["weight"] for s, v in et.items() if v["weight"] > 0}, lines
    if not (env.reb or force):
        return None, ["  no rebalance today"]
    mem = env.members[book]
    u = bc.get("universe") or {}
    # an ETF book needs its whole configured list (dual momentum has three), a stock book an index
    if len(mem) < (len(u["symbols"]) if isinstance(u, dict) and u.get("kind") == "etfs" else 90):
        return None, [f"  warning: no usable member list ({len(mem)} names); not traded"]
    try:
        close = env.close(mem)
        held_w = {s: 1.0 for s in pos if pos[s] > 0}
        tgt = rule_target(cfg, book, close, mem, held_w, env.rates, first=force and not pos)
    except ValueError as exc:
        return None, [f"  no decision: {exc}"]
    lines.append(f"  {'initial build' if force and not env.reb else 'rebalance'}; target: "
                 + (", ".join(f"{s} {w:.0%}" for s, w in sorted(tgt.items(),
                                                                key=lambda x: -x[1])) or "cash"))
    return tgt, lines


def retry_orders(unit: str, st: dict, prices: dict, blocked: set, attempts: dict, day: str
                 ) -> tuple[list[Order], list[str]]:
    """The shares the last decision of a unit asked for and did not get (``open``), once more.

    Sells never exceed the shares held; buys never exceed the unit's cash plus today's repeated
    sells, so a price that rose since the decision trims the last buy instead of overdrawing."""
    orders, notes = [], []
    budget = float(st["cash"])
    for s, q in sorted((st.get("open") or {}).items(), key=lambda x: (x[1] > 0, x[0])):
        px = prices.get(s)
        if s in blocked:
            notes.append(f"{s}: an order exists today, skipped (idempotent)")
            continue
        if not px or not math.isfinite(px) or px <= 0:
            notes.append(f"{s}: no price, {abs(q):g} missing shares stay open")
            continue
        if q < 0:
            n = int(min(-q, math.floor(float(st["pos"].get(s, 0.0)))))
            budget += n * px
        else:
            n = int(min(q, max(0, math.floor(budget / px))))
            budget -= n * px
            if n < q:
                notes.append(f"{s}: {q - n:g} of {q:g} missing shares no longer fit the cash")
        if n > 0:
            cid = client_order_id(day, unit, s, attempts.get(s, 0))
            orders.append(Order(unit, s, "buy" if q > 0 else "sell", n, float(px), cid,
                                "missing shares"))
    return orders, notes


def net_orders(intents: dict, today: str, attempts: dict, positions: dict, prices: dict
               ) -> tuple[list[Order], list[str]]:
    """One market order per symbol from the books' signed share intents."""
    per: dict = {}
    for d in intents.values():
        for s, q in d.items():
            per[s] = per.get(s, 0) + int(q)
    orders, notes = [], []
    for s, n in sorted(per.items()):
        if n == 0:
            notes.append(f"{s}: intents cancel between books, no order (crossed at the close)")
            continue
        qty = abs(n)
        if n < 0 and qty > float(positions.get(s, 0.0)):
            notes.append(f"{s}: net sell {qty} exceeds the account position "
                         f"{positions.get(s, 0):g}; reduced")
            qty = int(max(0, math.floor(float(positions.get(s, 0.0)))))
            if qty == 0:
                continue
        orders.append(Order("net", s, "buy" if n > 0 else "sell", qty, float(prices.get(s) or 0.0),
                            client_order_id(today, "net", s, attempts.get(s, 0)), "net of books"))
    orders.sort(key=lambda o: (o.side != "sell", o.symbol))
    return orders, notes


def plan_core(env: TradeEnv, led: dict, book: str, allowed: set, blocked: set, attempts: dict,
              px: dict, status_ok: bool, out, tlog: PL.TradeLog | None = None
              ) -> tuple[dict, dict, list[str]]:
    """Intents and cash transfers of the core book's sub-sleeves for today, and the sub-sleeves
    that decided (the others only repeat what is still open)."""
    cfg = env.cfg
    bc = cfg["books"][book]
    comps = bc["components"]
    subs = {c: f"{book}{L.SEP}{c}" for c in comps}
    eq = {c: L.unit_equity(led, u, px) for c, u in subs.items()}
    total = L.unit_equity(led, book, px) + sum(eq.values())
    flat = all(not led["units"][u]["pos"] and not led["units"][u]["ever_traded"]
               and not led["units"][u].get("open") for u in subs.values())
    core_reb = env.reb or (bool(bc.get("initial_rebalance")) and flat)
    weights = None
    if core_reb:
        mr_rows = {c: read_rows(gen_dir(cfg) / f"model_{c}.csv", MODEL_COLS) for c in comps}
        mrets = {c: pd.Series({pd.Timestamp(r.date): float(r.ret) for r in df.itertuples()})
                 for c, df in mr_rows.items()}
        R = PB.core_matrix(bc, cfg["start"], mrets)
        weights = PB.core_weights(R, bc) or None
        out(f"  core weights (inverse volatility to {R.index[-1].date()}): "
            + (", ".join(f"{c} {w:.1%}" for c, w in (weights or {}).items()) or "none yet"))
    intents: dict = {}
    transfers: dict = {}
    decided: list[str] = []
    if not status_ok:
        return intents, transfers, decided
    for c, u in subs.items():
        cbc = cfg["books"][c]
        st = led["units"][u]
        pos, want = st["pos"], L.intended_positions(st)
        force = bool(cbc.get("initial_rebalance")) and not want and not st["ever_traded"]
        tgt, lines = unit_rule_target(env, c, want, force)
        for ln in lines:
            out(f"  [{c}] {ln.strip()}")
        equity = eq[c]
        if core_reb and weights and c in weights:
            equity = weights[c] * total
            transfers[u] = equity - eq[c]
        elif core_reb and weights is not None and c not in weights:
            equity = 0.0
            transfers[u] = -eq[c]
        if tgt is None and core_reb and want and eq[c] > 0:   # resize to the new share
            tgt = {s: q * px.get(s, 0.0) / eq[c] for s, q in want.items()}
        if tgt is None:
            o, n = retry_orders(u, st, env.last, blocked, attempts, env.today)
        else:
            decided.append(u)
            syms = set(env.members.get(c) or universe_of(cfg, c, [], [])) | set(pos) | set(want)
            o, n = plan_sleeve_orders(u, tgt, syms, allowed, equity, 1.0, pos, env.last,
                                      cbc["trade_tolerance"], blocked, attempts, env.today,
                                      "core rebalance" if core_reb else "component rule")
            if tlog:
                tlog.target(u, tgt, equity, pos, o, env.last)
        for x in o:
            intents.setdefault(u, {})[x.symbol] = x.qty if x.side == "buy" else -x.qty
        for m in n:
            out(f"  note: {m}")
    if transfers:
        transfers[book] = -sum(transfers.values())
    return intents, transfers, decided


def cmd_trade(cfg: dict, args, client=None, out=print) -> int:
    """Send (or, with ``--dry-run``, print) the netted market orders of today. An executing run
    that changes the day's files also leaves its execution log (``paper_log``)."""
    tlog = PL.TradeLog(cfg, bool(args.execute))
    try:
        return _trade_run(cfg, args, client, tlog.printer(out), tlog)
    finally:
        tlog.write()


def _trade_run(cfg: dict, args, client, out, tlog: PL.TradeLog) -> int:
    execute = bool(args.execute)
    if execute and (args.ignore_window or args.now):
        out("refused: --ignore-window and --now are for dry runs only")
        return 2
    missing_only = bool(getattr(args, "missing_only", False))
    if missing_only and cfg["alpaca"]["paper_base_url"].rstrip("/") != PAPER_URL:
        out("refused: --missing-only works with the Alpaca paper address only")
        return 2
    client = client or Alpaca.from_env(cfg, read_only=not execute)
    if client is None:
        out("skipped: no Alpaca keys (ALPACA_API_KEY / ALPACA_SECRET_KEY); nothing to do")
        return 0
    if execute and client.read_only:
        out("refused: --execute needs a client that may write")
        return 2
    if missing_only and getattr(client, "base", None) != PAPER_URL:
        out("refused: --missing-only works with the Alpaca paper address only")
        return 2
    acfg = cfg["alpaca"]
    tif = "day" if missing_only else acfg.get("order_time_in_force", "cls")
    clock = client.clock()
    if missing_only:
        if not clock.get("is_open"):
            out("refused: --missing-only needs an open US market, and it is closed; nothing sent")
            return 2
        if client.tif != "day":
            out("refused: --missing-only sends day market orders only (order_time_in_force)")
            return 2
    now = pd.Timestamp(args.now) if args.now else None
    ok, minutes, why = window_ok(clock, *acfg["window_minutes"], now=now)
    if not ok and not args.ignore_window and not missing_only:
        out(f"skipped: outside window ({why}; need the market open with "
            f"{acfg['window_minutes'][0]} to {acfg['window_minutes'][1]} minutes to the close)")
        return 0
    if not ok and not missing_only:
        out(f"note: window check overridden for this dry run ({why})")
    mode = "EXECUTE" if execute else "DRY RUN"
    ts = pd.Timestamp(clock["timestamp"]).tz_convert(ET)
    today = ts.strftime("%Y-%m-%d")
    tlog.clock(cfg, ts, today, ok, missing_only)
    if missing_only:
        out("missing shares only: no rule is run and no signal is recorded")
    if args.ignore_window and not clock.get("is_open"):
        today = pd.Timestamp(clock["next_open"]).tz_convert(ET).strftime("%Y-%m-%d")
    out(f"[{mode}] clock {ts:%Y-%m-%d %H:%M} ET, market open: {clock.get('is_open')}, "
        f"minutes to close: {minutes if minutes is None else round(minutes, 1)}")
    if tif == "cls" and (minutes is not None and minutes < acfg["moc_cutoff_minutes"]) and ok:
        out(f"warning: only {minutes:.1f} min to the close; Alpaca's MOC cutoff is 15:50 ET")
    if pd.Timestamp(today) < pd.Timestamp(cfg["start"]):
        out(f"skipped: generation {cfg['generation']} starts {cfg['start']}")
        return 0

    # before any early exit: the model book needs the inputs whatever the account or approval says
    quotes: dict = {}                      # of the snapshot the reversal decides on
    recorded = record_signals(cfg, client, ts, out, quotes) \
        if execute and ok and not missing_only else {}
    tlog.quotes.update(quotes)

    approved = load_approved()
    status = book_status(cfg, approved)
    for b in book_ids(cfg):
        out(f"  {b}: version {status[b]['version']}, {status[b]['status']}"
            + ("" if status[b]["active"] else "  -> PENDING: recorded as a shadow, no orders"))
    acct = client.account()
    if str(acct.get("status")).upper() != "ACTIVE" or acct.get("trading_blocked"):
        out("skipped: account not active or trading blocked")
        return 0
    equity = float(acct["equity"])
    positions = {p["symbol"]: float(p["qty"]) for p in client.positions()}
    day0 = pd.Timestamp(today, tz=ET)
    orders_today = client.orders(after=day0.isoformat())
    open_orders = client.orders(after=(day0 - pd.Timedelta(days=5)).isoformat(), status="open")
    blocked, attempts = blocked_symbols(orders_today, open_orders)

    # ledger: the last committed one, or a fresh one in a flat account
    led = load_ledger(cfg)
    init = None
    sess = [pd.Timestamp(c["date"]) for c in client.calendar(
        (pd.Timestamp(today) - pd.Timedelta(days=10)).strftime("%Y-%m-%d"), today)]
    prev_sessions = [s for s in sess if s < pd.Timestamp(today)]
    if led is None and missing_only:
        out("skipped: no ledger yet, so nothing is missing")
        return 0
    if led is None:
        if any(abs(q) > 1e-9 for q in positions.values()) or open_orders:
            out("skipped: generation 2 needs a flat Alpaca paper account to start (no ledger yet "
                "and the account holds positions or open orders). Reset the paper account "
                "(docs/PAPER_WORKFLOW.md, one-time setup).")
            return 0
        cash = {}
        for b in book_ids(cfg):
            cash[b] = float(cfg["books"][b]["sleeve"]) * equity
        units = [u for b in book_ids(cfg) for u in units_of(cfg, b)]
        led = L.new_ledger(units, {u: cash.get(u, 0.0) for u in units}, cfg["generation"],
                           today, equity)
        led["asof"] = None
        init = {"equity": equity, "cash": {u: led["units"][u]["cash"] for u in units}}
        out(f"new ledger: account equity {equity:,.0f} USD split into "
            f"{len(book_ids(cfg))} sleeves of {1 / len(book_ids(cfg)):.2%}")
    elif prev_sessions and (led.get("asof") is None
                            or pd.Timestamp(led["asof"]) < max(prev_sessions)):
        # the intents of the last sessions may not be booked yet (the close job did not run)
        pend = [d for d in load_intents(cfg) if d < today
                and (led.get("asof") is None or d > led["asof"])]
        if pend:
            out(f"skipped: the ledger is booked to {led.get('asof')} but intents of "
                f"{', '.join(pend)} are not booked yet; run the close job (record) first")
            return 0

    # data for the rules (none of it is needed to repeat what is missing)
    umap, reb, rates, rsrc = {b: [] for b in book_ids(cfg)}, False, None, "not used"
    if not missing_only:
        state = load_state(cfg)
        members, _src = load_members(cfg, state)
        umap = universes(cfg, members["ndx"], members["sp500"])
        sessions_later = [pd.Timestamp(c["date"]) for c in client.calendar(
            today, (pd.Timestamp(today) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d"))]
        reb = is_last_session_of_month(pd.Timestamp(today), sessions_later)
        rates, rsrc = load_rates(cfg)
    held_syms = {s for st in led["units"].values() for s in [*st["pos"], *(st.get("open") or {})]}
    first_flat = [b for b in book_ids(cfg) if cfg["books"][b].get("initial_rebalance")
                  and not any(led["units"][u]["ever_traded"] or led["units"][u]["pos"]
                              or led["units"][u].get("open") for u in units_of(cfg, b))]
    need_all = not missing_only and (reb or bool(first_flat))
    syms = set(held_syms) if missing_only else set(held_syms) | etf_symbols(cfg)
    if need_all:
        for b in book_ids(cfg):
            syms |= set(umap[b])
    feed = acfg["intraday_feed"]
    snaps = client.snapshots(sorted(syms), feed)
    last, hi, lo = {}, {}, {}
    for s, v in snaps.items():
        try:
            last[s] = float(v["latestTrade"]["p"])
            db = v.get("dailyBar") or {}
            hi[s], lo[s] = float(db["h"]), float(db["l"])
        except (KeyError, TypeError):
            continue
    tlog.quotes.update(PL.quote_map(snaps))
    tlog.quotes.update({s: quotes[s] for s in recorded if s in quotes})
    for s, v in recorded.items():          # trade on exactly the numbers that were recorded
        last[s], hi[s], lo[s] = v["last"], v["high"], v["low"]
    env = TradeEnv(cfg, client, today, last, hi, lo, reb, umap, rates)
    tlog.prices = dict(last)
    allowed = set(syms) | held_syms
    out(f"\nlast trading day of the month: {reb}; T-bill series: {rsrc}")

    intents: dict = {}
    transfers: dict = {}
    decided: list[str] = []
    for b in book_ids(cfg):
        bc = cfg["books"][b]
        out(f"\n{b}:")
        if missing_only:
            for u in units_of(cfg, b) if status[b]["active"] else []:
                o, n = retry_orders(u, led["units"][u], last, blocked, attempts, today)
                for x in o:
                    intents.setdefault(u, {})[x.symbol] = x.qty if x.side == "buy" else -x.qty
                    out(f"  missing: {x.side} {x.qty} {x.symbol} ({u})")
                for m in n:
                    out(f"  note: {m}")
            continue
        if bc["type"] == "portfolio":
            i2, t2, d2 = plan_core(env, led, b, allowed, blocked, attempts, led["px"] | last,
                               status[b]["active"], out, tlog)
            intents.update(i2)
            transfers.update(t2)
            decided += d2
            continue
        st = led["units"][b]
        pos, want = st["pos"], L.intended_positions(st)
        force = bool(bc.get("initial_rebalance")) and not want and not st["ever_traded"]
        tgt, lines = unit_rule_target(env, b, want, force)
        for ln in lines:
            out(ln)
        if not status[b]["active"]:
            continue
        if tgt is None:                 # no decision today: complete the last one
            o, n = retry_orders(b, st, last, blocked, attempts, today)
            if o:
                out("  missing shares of the last decision: "
                    + ", ".join(f"{x.side} {x.qty} {x.symbol}" for x in o))
        else:
            decided.append(b)
            eq = L.unit_equity(led, b, led["px"] | last)
            syms_b = set(umap[b]) | set(pos)
            o, n = plan_sleeve_orders(b, tgt, syms_b, allowed, eq, 1.0, pos, last,
                                      bc["trade_tolerance"], blocked, attempts, today,
                                      "rebalance" if reb else "rule")
            tlog.target(b, tgt, eq, pos, o, last)
        for x in o:
            intents.setdefault(b, {})[x.symbol] = x.qty if x.side == "buy" else -x.qty
        for m in n:
            out(f"  note: {m}")

    all_orders, notes = net_orders(intents, today, attempts, positions, last)
    tlog.symbols = {s for d in intents.values() for s in d}
    for m in notes:
        out(f"  note: {m}")
    bad = [o_ for o_ in all_orders if o_.symbol not in allowed or o_.qty <= 0
           or o_.side not in ("buy", "sell")]
    if bad:
        out(f"refused: invalid orders {bad}")
        return 2
    gross = sum(abs(q) for d in intents.values() for q in d.values())
    out(f"\n{len(all_orders)} net order(s) {'to send' if execute else 'it would send'} from "
        f"{gross} gross intended shares in {sum(len(d) for d in intents.values())} book lines "
        f"(account equity {equity:,.0f} USD):")
    for o_ in all_orders:
        out("  " + o_.describe(ORDER_WORDS[tif]))
    if not execute:
        return 0
    doc = {"version": 1, "generation": cfg["generation"], "date": today, "init": init,
           "books": {b: {"version": status[b]["version"], "hash": status[b]["hash"],
                         "active": status[b]["active"]} for b in book_ids(cfg)},
           "decided": decided, "time_in_force": tif,
           "intents": intents, "cash_transfers": transfers,
           "ref_prices": {s: last[s] for d in intents.values() for s in d if s in last},
           "orders": [{"symbol": o_.symbol, "side": o_.side, "qty": o_.qty,
                       "client_order_id": o_.client_order_id} for o_ in all_orders]}
    p = intents_path(cfg, today)
    if p.exists():                      # a rerun keeps the first run's intents (symbols with an
        old = json.loads(p.read_text())  # order today are blocked and not planned again)
        for u, d in old.get("intents", {}).items():
            doc["intents"].setdefault(u, {}).update({s: q for s, q in d.items()
                                                     if s not in doc["intents"].get(u, {})})
        doc["init"] = old.get("init") or doc["init"]
        doc["decided"] = sorted({*old.get("decided", []), *decided})
        doc["cash_transfers"] = {**old.get("cash_transfers", {}), **doc["cash_transfers"]}
        doc["ref_prices"] = {**old.get("ref_prices", {}), **doc["ref_prices"]}
        doc["orders"] = old.get("orders", []) + doc["orders"]
    # a decision that needs no order still has to replace what was open
    replaced = any(led["units"][u].get("open") for u in decided)
    if doc["intents"] or doc["init"] or doc["cash_transfers"] or replaced:
        jdump(p, doc)
    failures = 0
    for o_ in all_orders:
        sent = now_utc().isoformat()
        try:
            r = client.submit(o_)
            out(f"  submitted {o_.side} {o_.qty} {o_.symbol} -> {r.get('status')}")
        except Exception as exc:       # logged, never silent; the exit code turns the job red
            failures += 1
            out(f"  FAILED {o_.side} {o_.qty} {o_.symbol}: {safe_error(exc)}")
            tlog.submitted(o_, sent, error=exc)
        else:
            tlog.submitted(o_, sent, response=r)
    return 1 if failures else 0


# ================================================================================ record command
@dataclass
class RecordResult:
    model_rows: dict = field(default_factory=dict)
    alpaca_rows: dict = field(default_factory=dict)
    fills: int = 0
    allocations: int = 0
    residual: dict = field(default_factory=dict)
    notes: list = field(default_factory=list)


def fills_by_day(rows: list[dict]) -> dict:
    """``{date: {symbol: (signed shares, average price)}}`` from fill rows."""
    acc: dict = {}
    for r in rows:
        sign = 1 if r["side"] == "buy" else -1
        a = acc.setdefault(r["date"], {}).setdefault(r["symbol"], [0.0, 0.0])
        a[0] += sign * float(r["qty"])
        a[1] += float(r["qty"]) * float(r["fill_price"])
    return {d: {s: (q, (v / abs(q) if q else 0.0)) for s, (q, v) in m.items()}
            for d, m in acc.items()}


def _sym_ok(x) -> bool:
    return x is not None and np.isfinite(x) and x > 0


def update_ledger(cfg: dict, client, day: pd.Timestamp, frames: dict, hist: Path,
                  res: RecordResult, now: datetime | None) -> dict:
    """Book the trade jobs' intents and the broker's fills into the virtual ledger (netting,
    crossing, reconciliation: ``paper_ledger``), write the per-book rows of the Alpaca layer.
    Returns the per-book state for state.json."""
    gd = gen_dir(cfg, hist)
    intents = load_intents(cfg, hist)
    led = load_ledger(cfg, hist)
    raw = frames["raw"]
    if led is None:
        first = next((d for d, doc in intents.items() if doc.get("init")), None)
        if first is None:
            res.notes.append("no ledger yet: the trade job has not started this generation")
            return {}
        init = intents[first]["init"]
        led = L.new_ledger(list(init["cash"]), init["cash"], cfg["generation"], None,
                           init["equity"])
        led["initial"] = {b: sum(v for u, v in init["cash"].items() if L.unit_book(u) == b)
                          for b in book_ids(cfg)}
        start_from = pd.Timestamp(first)
    else:
        start_from = pd.Timestamp(led["asof"]) + pd.Timedelta(days=1)
    dates = [d for d in raw.index if start_from <= d <= day]
    if not dates:
        return _alpaca_state(cfg, gd, raw, led)
    after = pd.Timestamp(dates[0] - pd.Timedelta(days=1), tz=ET).isoformat()
    ours = [o for o in client.orders(after=after)
            if str(o.get("client_order_id", "")).startswith(CID_PREFIX + "-")]
    append_rows(gd / "orders.csv", order_rows(ours), ORDER_COLS, ["client_order_id"])
    orders = [o for o in ours
              if (o.get("status") != "canceled" or float(o.get("filled_qty") or 0) > 0)]
    frows = [f for f in fills_from_orders(orders, None, raw)
             if pd.Timestamp(f["date"]) >= pd.Timestamp(cfg["start"])]
    res.fills = append_rows(gd / "alpaca_fills.csv", frows, FILL_COLS,
                            ["date", "sleeve", "symbol", "side", "qty", "fill_time"])
    fb = fills_by_day(frows)
    slip = {(f["date"], f["symbol"]): f["slippage_bp"] for f in frows}
    acct = client.account()
    for d in dates:
        ds = d.strftime("%Y-%m-%d")
        close_px = {s: float(v) for s, v in raw.loc[d].items() if _sym_ok(v)}
        doc = intents.get(ds)
        if doc:
            arows, notes = L.apply_day(led, ds, doc, fb.get(ds, {}), close_px)
            res.notes += [f"{ds} {n}" for n in notes]
            for r in arows:
                r["slippage_bp"] = 0.0 if r["kind"] == "cross" else _f(slip.get((ds, r["symbol"])))
            res.allocations += append_rows(gd / "allocations.csv", arows, ALLOC_COLS,
                                           ["date", "unit", "symbol", "side", "kind"])
        elif fb.get(ds):
            res.notes.append(f"{ds}: fills without intents of the trade job; they are residual")
        led["px"].update(close_px)
        led["asof"] = ds
        for b in book_ids(cfg):
            old = read_rows(gd / f"alpaca_{b}.csv", ALPACA_COLS)
            eq = L.book_equity(led, b, close_px)
            pos = L.book_positions(led, b)
            if len(old):
                base, nav0 = float(old["sleeve_equity"].iloc[-1]), float(old["nav"].iloc[-1])
            else:
                base, nav0 = float(led["initial"].get(b) or led["initial_equity"]
                                   * cfg["books"][b]["sleeve"]), 100.0
            ret = eq / base - 1.0 if base else 0.0
            mv = sum(q * float(close_px.get(s, led["px"].get(s, 0.0))) for s, q in pos.items())
            row = {"date": ds, "sleeve_equity": eq, "ret": ret, "nav": nav0 * (1 + ret),
                   "pnl": eq - base, "exposure": mv / eq if eq else 0.0, "n_pos": len(pos),
                   "account_equity": float(acct["equity"]) if d == day else None,
                   "holdings": fmt_holdings(pos, nd=0), "generation": cfg["generation"],
                   "version": cfg["books"][b]["version"]}
            res.alpaca_rows[b] = res.alpaca_rows.get(b, 0) + append_rows(
                gd / f"alpaca_{b}.csv", [row], ALPACA_COLS, ["date"])
    if alpaca_in_sync(day, now):
        broker = {p["symbol"]: float(p["qty"]) for p in client.positions()}
        resid = L.reconcile(led, broker)
        led["unallocated"] = resid
        res.residual = resid
        tot = L.ledger_totals(led)
        append_rows(gd / "reconcile.csv",
                    [{"date": led["asof"], "symbol": s, "ledger_qty": tot.get(s, 0.0),
                      "broker_qty": broker.get(s, 0.0), "residual": q} for s, q in resid.items()],
                    RECON_COLS, ["date", "symbol"])
        if resid:
            res.notes.append("unallocated shares (broker minus books): "
                             + ", ".join(f"{s} {q:+g}" for s, q in resid.items()))
    else:
        res.notes.append("account no longer describes the close of that day: no reconciliation")
    save_ledger(cfg, led, hist)
    return _alpaca_state(cfg, gd, raw, led)


def _alpaca_state(cfg: dict, gd: Path, raw: pd.DataFrame, led: dict) -> dict:
    out = {}
    for b in book_ids(cfg):
        cur = read_rows(gd / f"alpaca_{b}.csv", ALPACA_COLS)
        if not len(cur):
            continue
        r = cur.iloc[-1]
        h = parse_holdings(r["holdings"])
        eq = float(r["sleeve_equity"])
        day = pd.Timestamp(r["date"])
        px = raw.loc[day].to_dict() if day in raw.index else {}
        # Yahoo can return a day without a price for a symbol it had before: the ledger's close
        # of the same day (the one the book's equity is valued at) is used then
        if r["date"] == led.get("asof"):
            px = {**led.get("px", {}), **{s: v for s, v in px.items() if _sym_ok(v)}}
        out[b] = {"asof": r["date"], "nav": float(r["nav"]), "sleeve_equity": eq,
                  "holdings": [{"symbol": s, "qty": q,
                                "weight": q * float(px[s]) / eq
                                if _sym_ok(px.get(s)) and eq else None}
                               for s, q in h.items()]}
    return out


def run_record(cfg: dict, client=None, now: datetime | None = None, frames: dict | None = None,
               members=None, hist: Path | None = None, rates: pd.Series | None = None
               ) -> RecordResult:
    hist = Path(hist or HISTORY)
    gd = gen_dir(cfg, hist)
    res = RecordResult()
    today = pd.Timestamp(now or now_utc()).tz_convert(ET).strftime("%Y-%m-%d")
    if today < str(cfg["start"]):          # nothing to record yet: no downloads either
        res.notes.append(f"generation {cfg['generation']} starts {cfg['start']}")
        return res
    sp = gd / "state.json"
    state = json.loads(sp.read_text()) if sp.exists() else None
    src = {}
    if members is None:
        members, src = load_members(cfg, state)
    elif isinstance(members, (list, tuple)):
        members = {"ndx": list(members), "sp500": []}
    etfs = etf_symbols(cfg)
    members = {k: clean_members(v, etfs) for k, v in members.items()}
    umap = universes(cfg, members.get("ndx", []), members.get("sp500", []))
    skip = set()
    for b in book_ids(cfg):
        t = btype(cfg, b)
        stock = t == "ndx_momentum" or (t == "rotation"
                                        and cfg["books"][b]["universe"]["kind"] == "sp500")
        if stock and len(umap[b]) < 90:
            res.notes.append(f"{b}: no usable member list, book not recorded")
            skip.add(b)
    syms = sorted({s for b in book_ids(cfg) if b not in skip for s in umap[b]})
    if frames is None:
        frames, errors = load_yahoo(syms, history_start())
        if errors:
            res.notes.append(f"{len(errors)} tickers without Yahoo data")
    frames = drop_incomplete(frames, now)
    if frames["close"].empty or frames["close"].index[-1] < pd.Timestamp(cfg["start"]):
        res.notes.append("no completed close on or after the start date yet")
        return res
    day = frames["close"].index[-1]
    rates, rsrc = load_rates(cfg, hist, given=rates)
    if rates is None and needs_rates(cfg):
        res.notes.append("no T-bill series: books with an absolute-momentum switch not recorded")
        skip |= {b for b in book_ids(cfg) if cfg["books"][b].get("abs_lookback")}

    def later(d):
        if client is not None:
            try:
                return [pd.Timestamp(c["date"]) for c in client.calendar(
                    d.strftime("%Y-%m-%d"), (d + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d"))
                    if pd.Timestamp(c["date"]) > d]
            except Exception as exc:
                res.notes.append(f"calendar unavailable ({exc}); month end approximated")
        return approx_later_sessions(d)

    signals = load_signals(cfg, hist)
    order = [b for b in book_ids(cfg) if btype(cfg, b) != "portfolio"] + \
        [b for b in book_ids(cfg) if btype(cfg, b) == "portfolio"]
    for book in order:
        if book in skip:
            continue
        path = gd / f"model_{book}.csv"
        old = read_rows(path, MODEL_COLS)
        if btype(cfg, book) == "portfolio":
            comp = {c: read_rows(gd / f"model_{c}.csv", MODEL_COLS)
                    for c in cfg["books"][book]["components"]}
            rows = replay_core(book, cfg, comp, old, later)
        else:
            cols = [c for c in umap[book] if c in frames["close"].columns]
            sub = {k: v[[c for c in cols if c in v.columns]]
                   for k, v in frames.items() if k in ("close", "high", "low")}
            rows = replay_model(book, cfg, sub, umap[book], old, later, rates, res.notes,
                                signals)
        res.model_rows[book] = append_rows(path, rows, MODEL_COLS, ["date"])
    held, mstate = {}, {}
    for book in book_ids(cfg):
        mr = read_rows(gd / f"model_{book}.csv", MODEL_COLS)
        held[book] = parse_holdings(mr["holdings"].iloc[-1]) if len(mr) else {}
        if len(mr):
            mstate[book] = {"asof": mr["date"].iloc[-1], "nav": float(mr["nav"].iloc[-1]),
                            "holdings": [{"symbol": s, "weight": w}
                                         for s, w in held[book].items()]}
    core_now = None
    for b in book_ids(cfg):
        if btype(cfg, b) == "portfolio" and len(read_rows(gd / f"model_{b}.csv", MODEL_COLS)):
            mr = read_rows(gd / f"model_{b}.csv", MODEL_COLS)
            core_now = {k: float(v) for k, v in
                        (p.split(":") for p in str(mr["sub"].iloc[-1]).split("|") if p)}
    append_rows(gd / "ibs_check.csv",
                ibs_check_rows(cfg, frames, {k: v for k, v in signals.items()
                                             if k >= str(cfg["start"])}),
                IBS_CHECK_COLS, ["date", "symbol"])
    ctx = {"members": umap, "rates": rates, "snapshots": signals}
    sigs = compute_signals(cfg, {k: frames[k] for k in ("close", "high", "low")}, ctx, held,
                           later, core_now=core_now)
    astate = {}
    if client is None:
        res.notes.append("no Alpaca keys: the Alpaca book is skipped, the model book is recorded")
    else:
        try:
            astate = update_ledger(cfg, client, day, frames, hist, res, now)
        except Exception as exc:
            res.notes.append(f"Alpaca record failed: {exc}")
        try:                           # reads only; after the ledger, so it cannot affect it
            PL.write_exec_logs(cfg, client, day, frames, hist, now)
        except Exception as exc:
            res.notes.append(f"execution log not written ({type(exc).__name__})")
    prev = state or {}
    new_state = {
        "version": SCHEMA_VERSION, "updated": (now or now_utc()).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "asof": day.strftime("%Y-%m-%d"), "start": cfg["start"], "generation": cfg["generation"],
        "members": members.get("ndx") or prev.get("members", []),
        "members_sp500": members.get("sp500") or prev.get("members_sp500", []),
        "members_source": src.get("ndx", prev.get("members_source", "given")),
        "rates_source": rsrc,
        "signals": {k: v for k, v in sigs.items() if k not in ("leaders", "asof")},
        "leaders": sigs.get("leaders", {}),
        "model": mstate, "alpaca": astate or prev.get("alpaca", {}),
    }
    jdump(sp, new_state)
    return res


def cmd_record(cfg: dict, args) -> int:
    client = Alpaca.from_env(cfg, read_only=True)
    res = run_record(cfg, client=client)
    print(f"model rows appended: {res.model_rows}; alpaca rows: {res.alpaca_rows}; "
          f"fills: {res.fills}; allocations: {res.allocations}")
    for n in res.notes:
        print("note:", n)
    return 0


def cmd_approve(cfg: dict, args) -> int:
    books = book_ids(cfg) if args.books.strip().lower() == "all" else \
        [b.strip() for b in args.books.split(",") if b.strip()]
    rows = approve(cfg, books, args.by, args.sha)
    for r in rows:
        print(f"approved {r['book']} version {r['version']} hash {r['hash'][:12]} "
              f"by {r['approved_by']}")
    return 0




def archive_gen1(hist: Path) -> dict | None:
    """The 14 Dec generation, read from the files that stayed in ``history/paper/`` (it ran two
    books at 50% each). Not part of generation 2."""
    out = []
    for b in (MOM, ETF):
        p = Path(hist) / f"model_{b}.csv"
        if p.exists():
            df = read_rows(p, MODEL_COLS[:9])
            if len(df):
                out.append({"id": b, "first": df["date"].iloc[0], "last": df["date"].iloc[-1],
                            "rows": len(df), "return": float(df["nav"].iloc[-1] / 100.0 - 1)})
    return {"generation": 1, "note": "Two books at 50% each from 2026-12-14, ended when "
            "generation 2 started; kept unchanged in history/paper/.", "books": out} if out \
        else None


def account_view(cfg: dict, gd: Path, books_state: dict, led: dict | None) -> dict:
    """The NET view of the shared account: what the books want together, where they overlap."""
    exp: dict = {}
    for bid, st in books_state.items():
        for h in st.get("holdings", []):
            exp.setdefault(h["symbol"], {})[bid] = h["weight"] * float(cfg["books"][bid]["sleeve"])
    overlap = [{"symbol": s, "total": sum(v.values()), "books": v}
               for s, v in exp.items() if len(v) > 1]
    overlap.sort(key=lambda x: -x["total"])
    net = sorted(({"symbol": s, "total": sum(v.values()), "books": v} for s, v in exp.items()),
                 key=lambda x: -x["total"])
    intents = load_intents(cfg, gd.parent)
    cross = []
    if intents:
        day, doc = sorted(intents.items())[-1]
        per: dict = {}
        for u, d in (doc.get("intents") or {}).items():
            for s, q in d.items():
                per.setdefault(s, []).append((L.unit_book(u), q))
        for s, lst in per.items():
            b = sum(q for _, q in lst if q > 0)
            sl = -sum(q for _, q in lst if q < 0)
            if b and sl:
                cross.append({"date": day, "symbol": s, "buy": b, "sell": sl,
                              "crossed": min(b, sl), "net": b - sl})
    out = {"net": net, "overlap": overlap, "crossing_last_run": cross,
           "unallocated": [], "ledger_asof": None, "equity": None}
    if led:
        out["ledger_asof"] = led.get("asof")
        out["initial_equity"] = led.get("initial_equity")
        out["unallocated"] = [{"symbol": s, "qty": q}
                              for s, q in led.get("unallocated", {}).items()]
        px = led.get("px", {})
        out["unallocated_value"] = sum(abs(q) * float(px.get(s, 0.0))
                                       for s, q in led.get("unallocated", {}).items())
        out["equity"] = sum(L.unit_equity(led, u, px) for u in led["units"])
        out["positions"] = [{"symbol": s, "qty": q,
                             "books": {b: L.book_positions(led, b).get(s, 0.0)
                                       for b in book_ids(cfg)
                                       if L.book_positions(led, b).get(s)}}
                            for s, q in sorted(L.ledger_totals(led).items())]
    return out


def held_view(cfg: dict, gd: Path, led: dict) -> dict:
    """What the account holds according to the broker record (fills booked into the ledger, plus
    the unallocated difference of the last reconciliation), valued at the ledger's closes of
    ``asof``. The books' targets (model) are a different thing: ``account.net``."""
    px, loose = led.get("px", {}), led.get("unallocated", {})
    totals = L.ledger_totals(led)
    equity = sum(L.unit_equity(led, u, px) for u in led["units"])
    rows = []
    for s in sorted({*totals, *loose}):
        qty = totals.get(s, 0.0) + loose.get(s, 0.0)
        if abs(qty) < 1e-9:
            continue
        price = float(px[s]) if _sym_ok(px.get(s)) else None
        value = None if price is None else qty * price
        books = {b: L.book_positions(led, b).get(s, 0.0) for b in book_ids(cfg)}
        rows.append({"symbol": s, "qty": qty, "price": price, "value": value,
                     "weight": value / equity if value is not None and equity else None,
                     "books": {b: q for b, q in books.items() if q}})
    rows.sort(key=lambda r: -(r["value"] or 0.0))
    # invested and cash are the books' own, adding up to `equity`; unallocated shares are not in it
    invested = sum(q * float(px.get(s, 0.0)) for s, q in totals.items())
    reported = None
    for b in book_ids(cfg):
        ar = read_rows(gd / f"alpaca_{b}.csv", ALPACA_COLS)
        if len(ar) and ar["date"].iloc[-1] == led.get("asof"):
            reported = _f(ar["account_equity"].iloc[-1])
            if reported is not None:
                break
    return {"asof": led.get("asof"), "rows": rows, "equity": equity, "invested": invested,
            "cash": equity - invested, "broker_equity": reported}


def holding_weights(led: dict, book: str, st: dict, asof: str | None) -> list[dict]:
    """A book's account holdings with their share of the book. A share that was not recorded (a
    close run with a missing price) is taken from the ledger's close of the same day."""
    hold = st.get("holdings", [])
    if not led or asof != led.get("asof"):
        return hold
    px = led.get("px", {})
    eq = L.book_equity(led, book, px)
    return [h if _f(h.get("weight")) is not None or not (eq and _sym_ok(px.get(h["symbol"])))
            else {**h, "weight": h["qty"] * float(px[h["symbol"]]) / eq} for h in hold]


def open_view(cfg: dict, led: dict | None) -> dict | None:
    """Shares the books asked for and did not get; None when every book is complete."""
    if not led:
        return None
    books: dict = {}
    for u, st in led["units"].items():
        d = books.setdefault(L.unit_book(u), {})
        for s, q in (st.get("open") or {}).items():
            d[s] = d.get(s, 0) + q
    books = {b: {s: q for s, q in d.items() if q} for b, d in books.items()}
    books = {b: d for b, d in books.items() if d}
    if not books:
        return None
    return {"asof": led.get("asof"), "books": books,
            "shares": sum(abs(q) for d in books.values() for q in d.values())}


def open_note(op: dict) -> str:
    n, k = f"{op['shares']:,.0f}", len(op["books"])
    return (f"Orders not filled: after the close of {op['asof']} the books are {n} shares away "
            f"from what they ordered ({k} {'book' if k == 1 else 'books'}). The missing shares are "
            f"ordered again in the next session, at that day's price.")


def build_paper(cfg: dict, hist: Path | None = None, bench: dict | None = None,
                now: datetime | None = None) -> dict:
    hist = Path(hist or HISTORY)
    gd = gen_dir(cfg, hist)
    state = json.loads((gd / "state.json").read_text()) if (gd / "state.json").exists() else {}
    alloc = read_rows(gd / "allocations.csv", ALLOC_COLS)
    status = book_status(cfg, load_approved(hist))
    led = load_ledger(cfg, hist)
    started = pd.Timestamp(now or now_utc()).tz_convert(ET).strftime("%Y-%m-%d") \
        >= str(cfg["start"])
    if bench is None and not started:      # nothing to compare with yet
        bench = {}
    if bench is None:
        bench = fetch_benchmarks(sorted({b["benchmark"] for b in cfg["books"].values()}),
                                 (pd.Timestamp(cfg["start"]) - pd.Timedelta(days=10))
                                 .strftime("%Y-%m-%d"))
    books = []
    for bid in book_ids(cfg):
        bc = cfg["books"][bid]
        mr = read_rows(gd / f"model_{bid}.csv", MODEL_COLS)
        ar = read_rows(gd / f"alpaca_{bid}.csv", ALPACA_COLS)
        b = bench.get(bc["benchmark"])
        since = {"model": None, "alpaca": None, "benchmark": None}
        bnav = []
        if len(mr):
            first = pd.Timestamp(mr["date"].iloc[0])
            since["model"] = float(mr["nav"].iloc[-1] / 100.0 - 1)
            if b is not None and len(b):
                s = b.dropna()
                if first in s.index:
                    rb = s[s.index >= first] / float(s.loc[first])
                    bnav = [{"date": d.strftime("%Y-%m-%d"), "nav": round(100 * v, 4)}
                            for d, v in rb.items() if d.strftime("%Y-%m-%d") <= mr["date"].iloc[-1]]
                    since["benchmark"] = float(rb.loc[:pd.Timestamp(mr["date"].iloc[-1])].iloc[-1]
                                               - 1)
        if len(ar):
            since["alpaca"] = float(ar["nav"].iloc[-1] / 100.0 - 1)
        ba = alloc[alloc["book"] == bid] if len(alloc) else alloc
        short = None
        if len(mr) and len(ar):
            m = mr.set_index("date")["nav"]
            a = ar.set_index("date")["nav"]
            common = [d for d in a.index if d in m.index]
            if common:
                m0, a0 = float(m[common[0]]), float(a[common[0]])
                series = [{"date": d, "model_nav": round(float(m[d]) / m0 * 100, 4),
                           "alpaca_nav": round(float(a[d]) / a0 * 100, 4),
                           "diff": round(float(a[d]) / a0 - float(m[d]) / m0, 6)}
                          for d in common]
                slip = [float(x) for x in ba["slippage_bp"] if pd.notna(x)] if len(ba) else []
                short = {"since": common[0], "cumulative": series[-1]["diff"], "series": series,
                         "avg_slippage_bp": float(np.mean(slip)) if slip else None,
                         "n_fills_with_reference": len(slip),
                         "per_trade": [{"date": r.date, "symbol": r.symbol, "side": r.side,
                                        "slippage_bp": _f(r.slippage_bp)}
                                       for r in ba.itertuples()]}
        st_m = (state.get("model") or {}).get(bid) or {}
        st_a = (state.get("alpaca") or {}).get(bid) or {}
        sig_ = (state.get("signals") or {}).get(bid)
        trades_a = [{"date": r.date, "symbol": r.symbol, "side": r.side, "qty": float(r.qty),
                     "fill_price": float(r.price), "kind": r.kind, "fill_time": None,
                     "ref_close": None, "slippage_bp": _f(r.slippage_bp)}
                    for r in ba.itertuples()]
        sub = None
        if bc["type"] == "portfolio" and len(mr):
            sub = [{"component": k, "weight": float(v)} for k, v in
                   parse_holdings(mr["sub"].iloc[-1]).items()]
        stt = status[bid]
        source = None
        if any(btype(cfg, c) == "etf_reversal" for c in [bid, *components_of(cfg, bid)]):
            src = mr["signal_src"] if "signal_src" in mr.columns else pd.Series(dtype=object)
            source = {"time": "15:38 ET", "feed": cfg["alpaca"]["intraday_feed"],
                      "days_without": int((src == "none").sum())}
        books.append({
            "id": bid, "name": bc["name"], "type": bc["type"], "benchmark": bc["benchmark"],
            "sleeve": bc["sleeve"], "record": bc["record"], "version": stt["version"],
            "hash": stt["hash"][:12], "approval": stt["status"],
            "approved_at": stt["approved_at"], "approved_by": stt["approved_by"],
            "start": mr["date"].iloc[0] if len(mr) else None,
            "alpaca_start": ar["date"].iloc[0] if len(ar) else None,
            "status": "running" if len(mr) else "waiting for the first close",
            "model": {"nav": _nav_series(mr), "holdings": st_m.get("holdings", []),
                      "trades": model_trades(mr, bid), "cost_bps": bc["cost_bps"]},
            "alpaca": ({"nav": _nav_series(ar),
                        "holdings": holding_weights(led, bid, st_a, ar["date"].iloc[-1]),
                        "sleeve_equity": st_a.get("sleeve_equity"),
                        "account_equity": _f(ar["account_equity"].dropna().iloc[-1])
                        if ar["account_equity"].notna().any() else None,
                        "fills": trades_a} if len(ar) else None),
            "benchmark_nav": bnav,
            "return_since_start": since,
            "signals": sig_,
            "signal_source": source,
            "sub_sleeves": sub,
            "implementation_shortfall": short,
            "leaders": (state.get("leaders") or {}).get(bid),
        })
    bstate = {b["id"]: {"holdings": b["model"]["holdings"]} for b in books}
    missing = open_view(cfg, led)
    return {"version": SCHEMA_VERSION, "generation": cfg["generation"],
            "generated": (now or now_utc()).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "start": cfg["start"], "asof": state.get("asof"),
            "members_source": state.get("members_source"),
            "alpaca_feed": {"intraday": cfg["alpaca"]["intraday_feed"],
                            "history": cfg["alpaca"]["history_feed"]},
            "approval": {"approved_books": sum(1 for s in status.values() if s["active"]),
                         "books": len(status)},
            "account": {**account_view(cfg, gd, bstate, led), "open": missing,
                        "held": held_view(cfg, gd, led) if led else None},
            "archive": archive_gen1(hist),
            "notes": [*([open_note(missing)] if missing else []),
                      "Six books share ONE Alpaca paper account, each with an equal sleeve at the "
                      "start (1/6). Orders are netted per symbol; a virtual ledger gives every "
                      "book its own shares and cash.",
                      "Model book: rules applied at daily closes, 5 bp per side on stocks and "
                      "ETF rotation, 2 bp (IWM 4 bp) on the reversal ETFs, no execution risk. "
                      "The reversal decides on the 15:38 ET snapshot and fills at the close.",
                      "Alpaca book: market orders at about 15:38 ET in a paper account, so fills "
                      "are about 20 minutes before the close; shares that are not filled are "
                      "ordered again in the next session. The intraday signal uses IEX bars, "
                      "whose high and low can differ from the consolidated tape. A book awaiting "
                      "approval is recorded as a model shadow and sends no orders.",
                      "Implementation shortfall = Alpaca NAV minus model NAV (both 100 at the "
                      "first common close). Shares that two books swap on the same day cross "
                      "inside the ledger at the official close, without slippage."],
            "books": books}


def full_records(cfg: dict, hist: Path | None = None) -> dict:
    """For the private site: every broker fill with its time and the official close it is measured
    against, every order with how it ended, and what each model book paid per day. Newest first."""
    gd = gen_dir(cfg, Path(hist or HISTORY))

    def rows(df: pd.DataFrame, cols: list[str]) -> list[dict]:
        t = df[[c for c in cols if c in df.columns]].iloc[::-1]
        return [{k: None if pd.isna(v) else v for k, v in r.items()} for r in t.to_dict("records")]

    fills = read_rows(gd / "alpaca_fills.csv", FILL_COLS)
    if len(fills):      # the same fill can be on file twice, first without its reference price
        fills = fills.sort_values("ref_close", na_position="last", kind="stable").drop_duplicates(
            ["date", "sleeve", "symbol", "side", "qty", "fill_time"]).sort_index()
    costs = []
    for b in book_ids(cfg):
        m = read_rows(gd / f"model_{b}.csv", MODEL_COLS)
        if len(m):
            costs.append(m.assign(book=b))
    costs = pd.concat(costs).sort_values("date", kind="stable") if costs else pd.DataFrame()
    return {"fills": rows(fills, FILL_COLS),
            "orders": rows(read_rows(gd / "orders.csv", ORDER_COLS), ORDER_COLS),
            "model_costs": rows(costs, ["date", "book", "turnover", "gross_ret", "cost", "ret",
                                        "exposure"])}


def cmd_build(cfg: dict, args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = build_paper(cfg)
    if private_overlay.site_is_private(out):
        data["full"] = full_records(cfg)
    jdump(out / "paper.json", data)
    print(f"wrote {out / 'paper.json'} ({len(data['books'])} books, as of {data['asof']})")
    return 0


# --------------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.paper",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(CONFIG_PATH))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("signals", help="print today's signals of all books (Yahoo daily bars)")
    t = sub.add_parser("trade", help="netted market orders for today (Alpaca paper)")
    g = t.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true", help="print the orders, send nothing")
    g.add_argument("--execute", action="store_true", help="send the orders")
    t.add_argument("--ignore-window", action="store_true",
                   help="dry run only: skip the clock window check")
    t.add_argument("--now", default=None, help="dry run only: ISO time to use for the window")
    t.add_argument("--missing-only", action="store_true",
                   help="while the market is open: send only the shares ordered and not filled")
    sub.add_parser("record", help="after the close: append model rows, book the ledger")
    b = sub.add_parser("build", help="write paper.json from history/paper/")
    b.add_argument("--out", default="site/data")
    a = sub.add_parser("approve", help="write approved.json after the owner agreed in chat")
    a.add_argument("--books", required=True, help='comma-separated book ids or "all"')
    a.add_argument("--by", required=True)
    a.add_argument("--sha", required=True)
    h = sub.add_parser("hashes", help="print version and config hash of every book")
    h.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = load_config(args.config)
    if args.cmd == "hashes":
        st = book_status(cfg, load_approved())
        for k, v in st.items():
            print(f"{k:<20s} v{v['version']} {v['hash'][:16]} {v['status']}")
        return 0
    return {"signals": cmd_signals, "trade": cmd_trade, "record": cmd_record,
            "build": cmd_build, "approve": cmd_approve}[args.cmd](cfg, args)


if __name__ == "__main__":
    sys.exit(main())
