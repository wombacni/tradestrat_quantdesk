"""Forward paper-trading book for two frozen research results (config/paper.yaml).

Two books, each run in two layers:

- ``mom_rot_ndx100``: Nasdaq-100 momentum rotation (6-1 month return, top 5, equal weight, monthly
  rebalance on the last trading day of the month), benchmark QQQ. 50% of the account.
- ``meanrev_etf_opt``: next-day reversal in SPY, QQQ, IWM, DIA (long at the close when
  IBS < 0.15, sell at the close when IBS > 0.5), benchmark SPY. 50% of the account.

Layers: the MODEL book applies the rules exactly at daily closes from free data (what the backtests
assume, no execution risk; ``record``). The ALPACA book sends the same signals as market-on-close
orders to an Alpaca PAPER account (``trade``) and is measured from its fills (``record``). The
difference between the two is the implementation shortfall. ``build`` writes
``site/data/paper.json`` from the committed ``history/paper/`` files.

Safety: only the Alpaca paper API is ever used; ``trade --dry-run`` cannot reach the order
endpoint; orders are whole-share, long-only, market-on-close, only in the symbols of the two
books; keys come from ``ALPACA_API_KEY`` / ``ALPACA_SECRET_KEY`` and are never logged or written.

CLI: ``python -m quantdesk.paper signals | trade --dry-run|--execute | record | build``.
"""

from __future__ import annotations

import argparse
import json
import logging
import math
import os
import sys
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import numpy as np
import pandas as pd
import yaml

from . import signals as sig

log = logging.getLogger("quantdesk.paper")

ROOT = Path(__file__).resolve().parent.parent
CONFIG_PATH = ROOT / "config" / "paper.yaml"
HISTORY = ROOT / "history" / "paper"
ET = ZoneInfo("America/New_York")
MOM, ETF = "mom_rot_ndx100", "meanrev_etf_opt"
BOOKS = (MOM, ETF)
SCHEMA_VERSION = 1
CID_PREFIX = "qd"
FAILED_STATES = {"canceled", "expired", "rejected"}

MODEL_COLS = ["date", "ret", "nav", "gross_ret", "cost", "turnover", "exposure", "n_pos",
              "holdings"]
ALPACA_COLS = ["date", "sleeve_equity", "ret", "nav", "pnl", "exposure", "n_pos",
               "account_equity", "holdings"]
FILL_COLS = ["date", "sleeve", "symbol", "side", "qty", "fill_price", "fill_time", "ref_close",
             "slippage_bp"]


def load_config(path: Path | None = None) -> dict:
    return yaml.safe_load(Path(path or CONFIG_PATH).read_text())


# ----------------------------------------------------------------------------- Alpaca REST
class ReadOnlyError(RuntimeError):
    """Raised when a read-only client is asked to write (dry run)."""


class Alpaca:
    """Minimal Alpaca REST client (paper trading API and market data) on ``requests``.

    ``read_only`` clients refuse every non-GET call, so a dry run cannot reach the order
    endpoint. Keys are only held in request headers and never logged.
    """

    def __init__(self, key: str, secret: str, cfg: dict, read_only: bool = True, http=None):
        import requests

        self.base = cfg["alpaca"]["paper_base_url"].rstrip("/")
        if "paper-api.alpaca.markets" not in self.base:
            raise ValueError("only the Alpaca paper API may be used")
        self.data = cfg["alpaca"]["data_url"].rstrip("/")
        self.read_only = read_only
        self.http = http or requests.Session()
        self.headers = {"APCA-API-KEY-ID": key, "APCA-API-SECRET-KEY": secret}

    @classmethod
    def from_env(cls, cfg: dict, read_only: bool = True, http=None):
        key, secret = os.environ.get("ALPACA_API_KEY"), os.environ.get("ALPACA_SECRET_KEY")
        if not (key and secret):
            return None
        return cls(key, secret, cfg, read_only=read_only, http=http)

    def _req(self, method: str, url: str, **kw):
        if method != "GET" and self.read_only:
            raise ReadOnlyError(f"read-only client refused {method} {url.split('/v2/')[-1]}")
        r = self.http.request(method, url, headers=self.headers, timeout=30, **kw)
        if r.status_code >= 400:
            raise RuntimeError(f"alpaca {method} {url.split('/v2/')[-1]} -> {r.status_code}: "
                               f"{r.text[:200]}")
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
        return self.get("/v2/positions")

    def orders(self, after: str, until: str | None = None, status: str = "all") -> list[dict]:
        p = {"status": status, "after": after, "limit": 500, "direction": "asc"}
        if until:
            p["until"] = until
        return self.get("/v2/orders", **p)

    def submit(self, o: Order) -> dict:
        body = {"symbol": o.symbol, "qty": str(o.qty), "side": o.side, "type": "market",
                "time_in_force": "cls", "client_order_id": o.client_order_id}
        return self._req("POST", f"{self.base}/v2/orders", json=body)

    def snapshots(self, symbols: list[str], feed: str) -> dict:
        out: dict = {}
        for i in range(0, len(symbols), 100):
            out.update(self.get_data("/v2/stocks/snapshots", symbols=",".join(symbols[i:i + 100]),
                                     feed=feed))
        return out

    def daily_bars(self, symbols: list[str], start: str, end: str, feed: str) -> pd.DataFrame:
        """Split- and dividend-adjusted daily bars, columns (field, symbol)."""
        rows = []
        for i in range(0, len(symbols), 100):
            tok = None
            while True:
                p = {"symbols": ",".join(symbols[i:i + 100]), "timeframe": "1Day", "start": start,
                     "end": end, "adjustment": "all", "feed": feed, "limit": 10000}
                if tok:
                    p["page_token"] = tok
                d = self.get_data("/v2/stocks/bars", **p)
                for s, bars in (d.get("bars") or {}).items():
                    rows += [(s, b["t"], b["o"], b["h"], b["l"], b["c"]) for b in bars]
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
    """Weekdays after ``day`` in its month (holidays unknown): the fallback without a calendar."""
    d = pd.Timestamp(day)
    rng = pd.bdate_range(d + pd.Timedelta(days=1), d + pd.offsets.MonthEnd(0))
    return list(rng)


def next_month_end_session(day: pd.Timestamp) -> pd.Timestamp:
    """Approximate next rebalance day (last weekday of the month; holidays not known)."""
    d = pd.Timestamp(day).normalize()
    last = d + pd.offsets.BMonthEnd(0)
    return last if last > d else (d + pd.offsets.BMonthEnd(1))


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

    def describe(self) -> str:
        return (f"{self.side.upper():4s} {self.qty:>5d} {self.symbol:<6s} market-on-close "
                f"(ref {self.ref_price:,.2f}, about USD {self.qty * self.ref_price:,.0f}; "
                f"{self.sleeve}; {self.reason})")


def client_order_id(day: str, sleeve: str, symbol: str, attempt: int = 0) -> str:
    base = f"{CID_PREFIX}-{day}-{'m' if sleeve == MOM else 'e'}-{symbol}"
    return base if attempt == 0 else f"{base}-r{attempt}"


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
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(new)[cols]
    df.to_csv(path, mode="a", header=not path.exists() or path.stat().st_size == 0,
              index=False, float_format="%.8g")
    return len(new)


def replay_model(book: str, cfg: dict, frames: dict, members: list[str], model_rows: pd.DataFrame,
                 later_sessions) -> list[dict]:
    """Rows to append to ``model_<book>.csv``: every close from the start date (or the day after
    the last recorded row) to the last bar in ``frames``.

    ``frames``: ``{"close","high","low"}`` frames (adjusted, dates x tickers). ``later_sessions``:
    ``f(day) -> sessions after day in its month`` (used only on the last bar).
    """
    bcfg = cfg["books"][book]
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
        if book == ETF:
            x = {}
            for s in bcfg["universe"]:
                if s in close.columns:
                    x[s] = ibs_value(float(close.iloc[i][s]), float(frames["high"].iloc[i][s]),
                                     float(frames["low"].iloc[i][s]))
            t = etf_targets(x, set(held), bcfg)
            target = {s: v["weight"] for s, v in t.items() if v["weight"] > 0}
            cost = lambda s: float(bcfg["cost_bps"][s])  # noqa: E731
        else:
            if i < len(idx) - 1:
                month_end = idx[i + 1].month != d.month
            else:
                month_end = is_last_session_of_month(d, later_sessions(d))
            if month_end or (first_ever and bcfg.get("initial_rebalance")):
                table = momentum_table(close.iloc[:i + 1], members, bcfg)
                target = momentum_targets(table, bcfg)
            cost = float(bcfg["cost_bps"])
        st = model_step(held, r, target, cost)
        held = st["new"]
        first_ever = False
        nav *= 1 + st["ret"]
        out.append({"date": d.strftime("%Y-%m-%d"), "ret": st["ret"], "nav": nav,
                    "gross_ret": st["gross"], "cost": st["cost"], "turnover": st["turnover"],
                    "exposure": sum(held.values()), "n_pos": len(held),
                    "holdings": fmt_holdings(held)})
    return out


# ------------------------------------------------------------------------------- data I/O
def clean_members(tickers: list[str], etfs: set) -> list[str]:
    return sorted({t for t in tickers if t and t not in etfs})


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
    """Drop today's bar while the session may still be running (before 16:20 ET)."""
    now_et = pd.Timestamp(now or datetime.now(UTC)).tz_convert(ET)
    out = {}
    for k, f in frames.items():
        minute = now_et.hour * 60 + now_et.minute
        if len(f) and f.index[-1].date() == now_et.date() and minute < 980:
            f = f.iloc[:-1]
        out[k] = f
    return out


def history_start(days: int = 440) -> str:
    return (pd.Timestamp.now() - pd.Timedelta(days=days)).strftime("%Y-%m-%d")


def load_state() -> dict | None:
    p = HISTORY / "state.json"
    return json.loads(p.read_text()) if p.exists() else None


def jdump(path: Path, obj) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(obj, indent=1, default=_json_default) + "\n")


def _json_default(o):
    if isinstance(o, (np.floating, np.integer)):
        return o.item()
    if isinstance(o, (pd.Timestamp, datetime)):
        return o.isoformat()
    raise TypeError(type(o))


def _f(x):
    return None if x is None or (isinstance(x, float) and not math.isfinite(x)) else float(x)


# ------------------------------------------------------------------------ signals command
def compute_signals(cfg: dict, frames: dict, members: list[str], held_etf: set,
                    later_sessions, force_rebalance: bool = False) -> dict:
    """Signals from the last complete bar of ``frames`` (what ``signals`` prints, what ``record``
    stores in state.json)."""
    close = frames["close"]
    d = close.index[-1]
    mc, ec = cfg["books"][MOM], cfg["books"][ETF]
    table = momentum_table(close, members, mc)
    reb = force_rebalance or is_last_session_of_month(d, later_sessions(d))
    mom_t = momentum_targets(table, mc)
    leaders = [{"rank": i + 1, "symbol": s, "score_6_1": _f(r.score), "high_52w": _f(r.high52),
                "in_book": s in mom_t}
               for i, (s, r) in enumerate(table.head(mc["leaders"]).iterrows())]
    x = {s: ibs_value(float(close[s].iloc[-1]), float(frames["high"][s].iloc[-1]),
                      float(frames["low"][s].iloc[-1])) for s in ec["universe"]
         if s in close.columns}
    et = etf_targets(x, held_etf, ec)
    return {
        "asof": d.strftime("%Y-%m-%d"),
        MOM: {"rebalance_today": bool(reb), "next_rebalance": str(next_month_end_session(d).date()),
              "target": [{"symbol": s, "weight": w} for s, w in mom_t.items()],
              "universe_size": int(table.shape[0])},
        ETF: {"signals": [{"symbol": s, **v} for s, v in et.items()]},
        "leaders": leaders,
    }


def cmd_signals(cfg: dict, args) -> int:
    state = load_state()
    members, src = fetch_members(state)
    etfs = set(cfg["books"][ETF]["universe"])
    members = clean_members(members, etfs)
    if not members:
        print("no Nasdaq-100 member list available; momentum signals skipped")
    frames, errors = load_yahoo(members + sorted(etfs), history_start())
    if frames["close"].empty:
        print("no price data")
        return 1
    held = set()
    mr = read_rows(HISTORY / f"model_{ETF}.csv", MODEL_COLS)
    if len(mr):
        held = set(parse_holdings(mr["holdings"].iloc[-1]))
    out = compute_signals(cfg, frames, members, held, approx_later_sessions)
    print(f"signals as of the close of {out['asof']} (Yahoo daily bars; members: {src}, "
          f"{len(members)} names, {len(errors)} without data)")
    m = out[MOM]
    print(f"\n{MOM}: rebalance day: {m['rebalance_today']} (next about {m['next_rebalance']}); "
          f"initial build on the start date: {cfg['books'][MOM]['initial_rebalance']}")
    print("  top 5 (target 20% of the sleeve each):", ", ".join(t["symbol"] for t in m["target"]))
    print("  leaders: rank symbol 6-1 return, 52-week-high proximity")
    for r in out["leaders"]:
        print(f"   {r['rank']:>2d} {r['symbol']:<6s} {r['score_6_1']:+7.1%}  {r['high_52w']:6.1%}"
              f"{'  <- in book' if r['in_book'] else ''}")
    print(f"\n{ETF}: IBS entry < {cfg['books'][ETF]['ibs_entry']}, exit > "
          f"{cfg['books'][ETF]['ibs_exit']} (held now, per the model book: "
          f"{sorted(held) or 'none'})")
    for r in out[ETF]["signals"]:
        ibs = "n/a" if r["ibs"] is None else f"{r['ibs']:.3f}"
        print(f"   {r['symbol']:<4s} IBS {ibs}  entry={r['entry']}  held={r['hold']}  "
              f"target weight in sleeve {r['weight']:.2f}")
    return 0


# ---------------------------------------------------------------------------- trade command
def now_utc() -> datetime:
    return datetime.now(UTC)


def cmd_trade(cfg: dict, args, client=None, out=print) -> int:
    """Send (or, with ``--dry-run``, print) the market-on-close orders of today."""
    execute = bool(args.execute)
    if execute and (args.ignore_window or args.now):
        out("refused: --ignore-window and --now are for dry runs only")
        return 2
    client = client or Alpaca.from_env(cfg, read_only=not execute)
    if client is None:
        out("skipped: no Alpaca keys (ALPACA_API_KEY / ALPACA_SECRET_KEY); nothing to do")
        return 0
    if execute and client.read_only:
        out("refused: --execute needs a client that may write")
        return 2
    acfg = cfg["alpaca"]
    clock = client.clock()
    now = pd.Timestamp(args.now) if args.now else None
    ok, minutes, why = window_ok(clock, *acfg["window_minutes"], now=now)
    if not ok and not args.ignore_window:
        out(f"skipped: outside window ({why}; need the market open with "
            f"{acfg['window_minutes'][0]} to {acfg['window_minutes'][1]} minutes to the close)")
        return 0
    if not ok:
        out(f"note: window check overridden for this dry run ({why})")
    mode = "EXECUTE" if execute else "DRY RUN"
    ts = pd.Timestamp(clock["timestamp"]).tz_convert(ET)
    today = ts.strftime("%Y-%m-%d")
    if args.ignore_window and not clock.get("is_open"):
        today = pd.Timestamp(clock["next_open"]).tz_convert(ET).strftime("%Y-%m-%d")
    out(f"[{mode}] clock {ts:%Y-%m-%d %H:%M} ET, market open: {clock.get('is_open')}, "
        f"minutes to close: {minutes if minutes is None else round(minutes, 1)}")
    if (minutes is not None and minutes < acfg["moc_cutoff_minutes"]) and ok:
        out(f"warning: only {minutes:.1f} min to the close; Alpaca's MOC cutoff is 15:50 ET")
    etfs = set(cfg["books"][ETF]["universe"])
    state = load_state()
    members, src = fetch_members(state)
    members = clean_members(members, etfs)
    prev_members = set((state or {}).get("members", []))
    mom_ok = len(members) >= 90
    if not mom_ok:
        out("warning: no usable Nasdaq-100 member list; the momentum sleeve is not traded")
    allowed = etfs | (set(members) | prev_members if mom_ok else set())
    mom_syms = (set(members) | prev_members) - etfs if mom_ok else set()

    acct = client.account()
    if str(acct.get("status")).upper() != "ACTIVE" or acct.get("trading_blocked"):
        out("skipped: account not active or trading blocked")
        return 0
    equity = float(acct["equity"])
    positions = {p["symbol"]: float(p["qty"]) for p in client.positions()}
    foreign = sorted(set(positions) - allowed)
    if foreign:
        out(f"note: positions outside the two books are left alone: {', '.join(foreign)}")
    day0 = pd.Timestamp(today, tz=ET)
    orders_today = client.orders(after=day0.isoformat())
    open_orders = client.orders(after=(day0 - pd.Timedelta(days=5)).isoformat(), status="open")
    blocked, attempts = blocked_symbols(orders_today, open_orders)

    # prices: intraday snapshot (IEX), history from consolidated daily bars
    feed = acfg["intraday_feed"]
    symbols = sorted(etfs | (set(members) if mom_ok else set()))
    snaps = client.snapshots(symbols, feed)
    last, hi, lo = {}, {}, {}
    for s, v in snaps.items():
        try:
            last[s] = float(v["latestTrade"]["p"])
            db = v.get("dailyBar") or {}
            hi[s], lo[s] = float(db["h"]), float(db["l"])
        except (KeyError, TypeError):
            continue
    mc, ec = cfg["books"][MOM], cfg["books"][ETF]
    all_orders: list[Order] = []
    notes: list[str] = []

    # --- ETF sleeve
    held = {s for s in etfs if positions.get(s, 0) > 0}
    ibs = {s: ibs_value(last.get(s), hi.get(s), lo.get(s)) if s in last and s in hi else None
           for s in etfs}
    et = etf_targets(ibs, held, ec)
    out(f"\n{ETF}: IBS from today's {feed.upper()} bars so far (feed {feed}; IEX high/low can "
        f"differ from the consolidated tape)")
    for s, v in et.items():
        ibs_s = "n/a" if v["ibs"] is None else f"{v['ibs']:.3f}"
        out(f"  {s:<4s} IBS {ibs_s}  entry={v['entry']}  held={v['hold']}  "
            f"target {v['weight'] * ec['sleeve']:.3%} of the account")
    o, n = plan_sleeve_orders(
        ETF, {s: v["weight"] for s, v in et.items() if v["weight"] > 0}, etfs, allowed, equity,
        ec["sleeve"], positions, last, ec["trade_tolerance"], blocked, attempts, today,
        "IBS rule")
    all_orders += o
    notes += n

    # --- momentum sleeve
    if mom_ok:
        sessions_later = [pd.Timestamp(c["date"]) for c in client.calendar(
            today, (pd.Timestamp(today) + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d"))]
        reb = is_last_session_of_month(pd.Timestamp(today), sessions_later)
        mom_hist = read_rows(HISTORY / f"alpaca_{MOM}.csv", ALPACA_COLS)
        sleeve_pos = {s: q for s, q in positions.items() if s in mom_syms}
        initial = bool(mc.get("initial_rebalance")) and not sleeve_pos and not len(mom_hist) \
            and not any(o_["symbol"] in mom_syms for o_ in orders_today)
        out(f"\n{MOM}: last trading day of the month: {reb}; initial build (empty sleeve, no "
            f"history): {initial}")
        if reb or initial:
            prev_day = (pd.Timestamp(today) - pd.Timedelta(days=1)).strftime("%Y-%m-%d")
            bars = client.daily_bars(sorted(members), history_start(), prev_day,
                                     acfg["history_feed"])
            close = bars["close"].copy()
            close.loc[pd.Timestamp(today)] = pd.Series(last)
            table = momentum_table(close.sort_index(), members, mc)
            tgt = momentum_targets(table, mc)
            out(f"  history {acfg['history_feed']} daily bars to the previous close, today's price "
                f"= last trade ({feed}) as the close proxy; {len(table)} scored names")
            for i, (s, r) in enumerate(table.head(8).iterrows(), 1):
                out(f"   {i:>2d} {s:<6s} 6-1 {r.score:+7.1%} 52w-high {r.high52:6.1%}"
                    f"{'  <- target' if s in tgt else ''}")
            o, n = plan_sleeve_orders(MOM, tgt, mom_syms, allowed, equity, mc["sleeve"],
                                      positions, last, mc["trade_tolerance"], blocked, attempts,
                                      today, "rebalance" if reb else "initial build")
            all_orders += o
            notes += n
        else:
            out("  no rebalance today")
    for n in notes:
        out(f"  note: {n}")

    # --- orders
    bad = [o_ for o_ in all_orders if o_.symbol not in allowed or o_.qty <= 0
           or o_.side not in ("buy", "sell")]
    if bad:
        out(f"refused: invalid orders {bad}")
        return 2
    out(f"\n{len(all_orders)} order(s) {'to send' if execute else 'it would send'} "
        f"(account equity {equity:,.0f} USD, sleeves {mc['sleeve']:.0%}/{ec['sleeve']:.0%}):")
    for o_ in all_orders:
        out("  " + o_.describe())
    if not execute or not all_orders:
        return 0
    failures = 0
    for o_ in all_orders:
        try:
            r = client.submit(o_)
            out(f"  submitted {o_.side} {o_.qty} {o_.symbol} -> {r.get('status')}")
        except Exception as exc:       # logged, never silent; the exit code turns the job red
            failures += 1
            out(f"  FAILED {o_.side} {o_.qty} {o_.symbol}: {exc}")
    return 1 if failures else 0


# --------------------------------------------------------------------------- record command
@dataclass
class RecordResult:
    model_rows: dict = field(default_factory=dict)
    alpaca_rows: dict = field(default_factory=dict)
    fills: int = 0
    notes: list = field(default_factory=list)


def alpaca_in_sync(day: pd.Timestamp, now: datetime | None = None) -> bool:
    """Do the account's positions still describe the close of ``day``? True until the next
    weekday's open (holidays ignored)."""
    now_et = pd.Timestamp(now or datetime.now(UTC)).tz_convert(ET)
    nxt = pd.Timestamp(day) + pd.offsets.BDay(1)
    return now_et.tz_localize(None) < nxt.normalize() + pd.Timedelta(hours=9, minutes=30)


def fills_from_orders(orders: list[dict], sleeve_of: dict, raw_close: pd.DataFrame) -> list[dict]:
    """Fill rows (one per order with filled shares; a partial fill is recorded as filled)."""
    rows = []
    for o in orders:
        q = float(o.get("filled_qty") or 0)
        s = o.get("symbol")
        if q <= 0 or s not in sleeve_of or not o.get("filled_at"):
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
        rows.append({"date": d, "sleeve": sleeve_of[s], "symbol": s, "side": o["side"],
                     "qty": q, "fill_price": p,
                     "fill_time": t.strftime("%H:%M:%S"), "ref_close": ref,
                     "slippage_bp": slip})
    return rows


def alpaca_sleeve_row(book: str, cfg: dict, day: pd.Timestamp, prev: pd.Series | None,
                      fills: list[dict], positions: dict, raw_close: pd.DataFrame,
                      account: dict) -> tuple[dict | None, list[str]]:
    """One row of ``alpaca_<book>.csv`` from the fills, the positions and the official closes.

    P&L of the sleeve since its last row = sum over held shares of (close_t - close_last) plus,
    for each fill, shares x (close_t - fill price) (a buy above the close loses the difference).
    """
    notes = []
    share = cfg["books"][book]["sleeve"]
    c_now = raw_close.loc[day]
    if prev is not None:
        prev_day = pd.Timestamp(prev["date"])
        prev_q = parse_holdings(prev["holdings"])
        base_eq, base_nav = float(prev["sleeve_equity"]), float(prev["nav"])
        c_prev = raw_close.loc[prev_day] if prev_day in raw_close.index else None
        if c_prev is None and prev_q:
            return None, [f"{book}: no close for {prev_day.date()}, row skipped"]
    else:
        prev_q, c_prev = {}, None
        base_eq, base_nav = share * float(account["last_equity"]), 100.0
    pnl = 0.0
    for s, q in prev_q.items():
        pnl += q * (float(c_now[s]) - float(c_prev[s]))
    net = dict(prev_q)
    for f in fills:
        sign = 1 if f["side"] == "buy" else -1
        pnl += sign * f["qty"] * (float(c_now[f["symbol"]]) - f["fill_price"])
        net[f["symbol"]] = net.get(f["symbol"], 0.0) + sign * f["qty"]
    held = {s: q for s, q in positions.items() if q}
    mism = {s for s in set(held) | {k for k, v in net.items() if abs(v) > 1e-9}
            if abs(held.get(s, 0.0) - net.get(s, 0.0)) > 1e-6}
    if mism:
        notes.append(f"{book}: positions differ from previous holdings plus fills in "
                     f"{sorted(mism)}; P&L may miss manual trades")
    ret = pnl / base_eq if base_eq else 0.0
    eq = base_eq + pnl
    mv = sum(q * float(c_now[s]) for s, q in held.items())
    return {"date": day.strftime("%Y-%m-%d"), "sleeve_equity": eq, "ret": ret,
            "nav": base_nav * (1 + ret), "pnl": pnl,
            "exposure": mv / eq if eq else 0.0, "n_pos": len(held),
            "account_equity": float(account["equity"]),
            "holdings": fmt_holdings(held, nd=0)}, notes


def run_record(cfg: dict, client=None, now: datetime | None = None, frames: dict | None = None,
               members: list[str] | None = None, hist: Path | None = None) -> RecordResult:
    hist = Path(hist or HISTORY)
    res = RecordResult()
    etfs = set(cfg["books"][ETF]["universe"])
    state = load_state() if hist == HISTORY else (
        json.loads((hist / "state.json").read_text()) if (hist / "state.json").exists() else None)
    src = "given"
    if members is None:
        members, src = fetch_members(state)
    members = clean_members(members, etfs)
    if len(members) < 90:
        res.notes.append("no usable Nasdaq-100 member list: momentum book not recorded")
        members = []
    if frames is None:
        frames, errors = load_yahoo(members + sorted(etfs), history_start())
        if errors:
            res.notes.append(f"{len(errors)} tickers without Yahoo data")
    frames = drop_incomplete(frames, now)
    if frames["close"].empty or frames["close"].index[-1] < pd.Timestamp(cfg["start"]):
        res.notes.append("no completed close on or after the start date yet")
        return res
    day = frames["close"].index[-1]

    def later(d):
        if client is not None:
            try:
                return [pd.Timestamp(c["date"]) for c in client.calendar(
                    d.strftime("%Y-%m-%d"), (d + pd.offsets.MonthEnd(0)).strftime("%Y-%m-%d"))
                    if pd.Timestamp(c["date"]) > d]
            except Exception as exc:
                res.notes.append(f"calendar unavailable ({exc}); month end approximated")
        return approx_later_sessions(d)

    held_etf = set()
    for book in BOOKS:
        if book == MOM and not members:
            continue
        path = hist / f"model_{book}.csv"
        old = read_rows(path, MODEL_COLS)
        sub = {k: (v[[c for c in v.columns if c in (members if book == MOM else etfs)]])
               for k, v in frames.items() if k in ("close", "high", "low")}
        rows = replay_model(book, cfg, sub, members, old, later)
        res.model_rows[book] = append_rows(path, rows, MODEL_COLS, ["date"])
        if book == ETF:
            cur = read_rows(path, MODEL_COLS)
            held_etf = set(parse_holdings(cur["holdings"].iloc[-1])) if len(cur) else set()
    # state.json: holdings and today's signals
    sigs = compute_signals(cfg, {k: frames[k] for k in ("close", "high", "low")},
                           members or [], held_etf, later) if members else None
    mstate = {}
    for book in BOOKS:
        mr = read_rows(hist / f"model_{book}.csv", MODEL_COLS)
        if len(mr):
            h = parse_holdings(mr["holdings"].iloc[-1])
            mstate[book] = {"asof": mr["date"].iloc[-1], "nav": float(mr["nav"].iloc[-1]),
                            "holdings": [{"symbol": s, "weight": w} for s, w in h.items()]}
    astate = {}
    # Alpaca book
    if client is None:
        res.notes.append("no Alpaca keys: the Alpaca book is skipped, the model book is recorded")
    elif not alpaca_in_sync(day, now):
        res.notes.append("account no longer describes the close of that day: Alpaca book skipped")
    else:
        try:
            astate = _record_alpaca(cfg, client, day, frames, members, hist, res)
        except Exception as exc:
            res.notes.append(f"Alpaca record failed: {exc}")
    prev = state or {}
    new_state = {
        "version": SCHEMA_VERSION, "updated": (now or now_utc()).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "asof": day.strftime("%Y-%m-%d"), "start": cfg["start"], "members": members or
        prev.get("members", []), "members_source": src,
        "signals": {k: v for k, v in (sigs or prev.get("signals") or {}).items()
                    if k != "leaders"},
        "leaders": (sigs or {}).get("leaders", prev.get("leaders", [])),
        "model": mstate, "alpaca": astate or prev.get("alpaca", {}),
    }
    jdump(hist / "state.json", new_state)
    return res


def _record_alpaca(cfg: dict, client, day: pd.Timestamp, frames: dict, members: list[str],
                   hist: Path, res: RecordResult) -> dict:
    etfs = set(cfg["books"][ETF]["universe"])
    sleeve_of = {s: ETF for s in etfs} | {s: MOM for s in members}
    acct = client.account()
    positions = {p["symbol"]: float(p["qty"]) for p in client.positions()}
    raw = frames["raw"]
    last_rows = {b: read_rows(hist / f"alpaca_{b}.csv", ALPACA_COLS) for b in BOOKS}
    done = [pd.Timestamp(r["date"].iloc[-1]) for r in last_rows.values() if len(r)]
    after = (max(done) if done else pd.Timestamp(cfg["start"])) - pd.Timedelta(days=1)
    orders = client.orders(after=pd.Timestamp(after, tz=ET).isoformat())
    fills = fills_from_orders([o for o in orders if o.get("status") != "canceled"
                               or float(o.get("filled_qty") or 0) > 0], sleeve_of, raw)
    fills = [f for f in fills if pd.Timestamp(f["date"]) >= pd.Timestamp(cfg["start"])]
    res.fills = append_rows(hist / "alpaca_fills.csv", fills, FILL_COLS,
                            ["date", "sleeve", "symbol", "side", "qty", "fill_time"])
    book_state = {}
    for book in BOOKS:
        old = last_rows[book]
        if len(old) and pd.Timestamp(old["date"].iloc[-1]) >= day:
            continue
        mine = {s for s, b in sleeve_of.items() if b == book}
        if not len(old) and not any(f["sleeve"] == book for f in fills) \
                and not any(s in mine for s in positions):
            res.notes.append(f"{book}: no Alpaca activity yet")
            continue
        bf = [f for f in fills if f["sleeve"] == book
              and (not len(old) or pd.Timestamp(f["date"]) > pd.Timestamp(old["date"].iloc[-1]))]
        row, notes = alpaca_sleeve_row(book, cfg, day, old.iloc[-1] if len(old) else None, bf,
                                       {s: q for s, q in positions.items() if s in mine},
                                       raw, acct)
        res.notes += notes
        if row:
            res.alpaca_rows[book] = append_rows(hist / f"alpaca_{book}.csv", [row], ALPACA_COLS,
                                                ["date"])
    for book in BOOKS:
        cur = read_rows(hist / f"alpaca_{book}.csv", ALPACA_COLS)
        if len(cur):
            r = cur.iloc[-1]
            h = parse_holdings(r["holdings"])
            px = raw.loc[pd.Timestamp(r["date"])] if pd.Timestamp(r["date"]) in raw.index else None
            book_state[book] = {
                "asof": r["date"], "nav": float(r["nav"]),
                "sleeve_equity": float(r["sleeve_equity"]),
                "holdings": [{"symbol": s, "qty": q,
                              "weight": (q * float(px[s]) / float(r["sleeve_equity"]))
                              if px is not None and s in px.index else None}
                             for s, q in h.items()]}
    return book_state


def cmd_record(cfg: dict, args) -> int:
    client = Alpaca.from_env(cfg, read_only=True)
    res = run_record(cfg, client=client)
    print(f"model rows appended: {res.model_rows}; alpaca rows: {res.alpaca_rows}; "
          f"fills: {res.fills}")
    for n in res.notes:
        print("note:", n)
    return 0


# ----------------------------------------------------------------------------- build command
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


def build_paper(cfg: dict, hist: Path | None = None, bench: dict | None = None,
                now: datetime | None = None) -> dict:
    hist = Path(hist or HISTORY)
    state = json.loads((hist / "state.json").read_text()) if (hist / "state.json").exists() \
        else {}
    fills = read_rows(hist / "alpaca_fills.csv", FILL_COLS)
    if bench is None:
        bench = fetch_benchmarks(sorted({b["benchmark"] for b in cfg["books"].values()}),
                                 (pd.Timestamp(cfg["start"]) - pd.Timedelta(days=10))
                                 .strftime("%Y-%m-%d"))
    books = []
    for bid in BOOKS:
        bc = cfg["books"][bid]
        mr = read_rows(hist / f"model_{bid}.csv", MODEL_COLS)
        ar = read_rows(hist / f"alpaca_{bid}.csv", ALPACA_COLS)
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
                fb = fills[fills["sleeve"] == bid] if len(fills) else fills
                slip = [float(x) for x in fb["slippage_bp"] if pd.notna(x)] if len(fb) else []
                short = {"since": common[0], "cumulative": series[-1]["diff"], "series": series,
                         "avg_slippage_bp": float(np.mean(slip)) if slip else None,
                         "n_fills_with_reference": len(slip),
                         "per_trade": [{"date": r.date, "symbol": r.symbol, "side": r.side,
                                        "slippage_bp": _f(r.slippage_bp)} for r in fb.itertuples()]}
        st_m = (state.get("model") or {}).get(bid) or {}
        st_a = (state.get("alpaca") or {}).get(bid) or {}
        sig_ = (state.get("signals") or {}).get(bid)
        trades_a = [{"date": r.date, "symbol": r.symbol, "side": r.side, "qty": float(r.qty),
                     "fill_price": float(r.fill_price), "fill_time": r.fill_time,
                     "ref_close": _f(r.ref_close), "slippage_bp": _f(r.slippage_bp)}
                    for r in (fills[fills["sleeve"] == bid].itertuples() if len(fills) else [])]
        books.append({
            "id": bid, "name": bc["name"], "benchmark": bc["benchmark"], "sleeve": bc["sleeve"],
            "record": bc["record"],
            "start": mr["date"].iloc[0] if len(mr) else None,
            "alpaca_start": ar["date"].iloc[0] if len(ar) else None,
            "status": "running" if len(mr) else "waiting for the first close",
            "model": {"nav": _nav_series(mr), "holdings": st_m.get("holdings", []),
                      "trades": model_trades(mr, bid), "cost_bps": bc["cost_bps"]},
            "alpaca": ({"nav": _nav_series(ar), "holdings": st_a.get("holdings", []),
                        "sleeve_equity": st_a.get("sleeve_equity"),
                        "account_equity": float(ar["account_equity"].iloc[-1]),
                        "fills": trades_a} if len(ar) else None),
            "benchmark_nav": bnav,
            "return_since_start": since,
            "signals": sig_,
            "implementation_shortfall": short,
            "leaders": state.get("leaders", []) if bid == MOM else None,
        })
    return {"version": SCHEMA_VERSION,
            "generated": (now or now_utc()).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "start": cfg["start"], "asof": state.get("asof"),
            "members_source": state.get("members_source"),
            "alpaca_feed": {"intraday": cfg["alpaca"]["intraday_feed"],
                            "history": cfg["alpaca"]["history_feed"]},
            "notes": ["Model book: rules applied at daily closes, costs 5 bp per side on stocks "
                      "and 2 bp (IWM 4 bp) on ETFs, no execution risk.",
                      "Alpaca book: market-on-close orders in a paper account; the intraday "
                      "signal uses IEX bars, whose high and low can differ from the "
                      "consolidated tape.",
                      "Implementation shortfall = Alpaca NAV minus model NAV (both 100 at the "
                      "first common close)."],
            "books": books}


def cmd_build(cfg: dict, args) -> int:
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    data = build_paper(cfg)
    jdump(out / "paper.json", data)
    print(f"wrote {out / 'paper.json'} ({len(data['books'])} books, as of {data['asof']})")
    return 0


# --------------------------------------------------------------------------------- CLI
def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.paper",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--config", default=str(CONFIG_PATH))
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("signals", help="print today's signals of both strategies (Yahoo daily bars)")
    t = sub.add_parser("trade", help="market-on-close orders for today (Alpaca paper)")
    g = t.add_mutually_exclusive_group(required=True)
    g.add_argument("--dry-run", action="store_true", help="print the orders, send nothing")
    g.add_argument("--execute", action="store_true", help="send the orders")
    t.add_argument("--ignore-window", action="store_true",
                   help="dry run only: skip the clock window check")
    t.add_argument("--now", default=None, help="dry run only: ISO time to use for the window")
    sub.add_parser("record", help="after the close: append model and Alpaca rows to history/paper/")
    b = sub.add_parser("build", help="write paper.json from history/paper/")
    b.add_argument("--out", default="site/data")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    cfg = load_config(args.config)
    return {"signals": cmd_signals, "trade": cmd_trade, "record": cmd_record,
            "build": cmd_build}[args.cmd](cfg, args)


if __name__ == "__main__":
    sys.exit(main())
