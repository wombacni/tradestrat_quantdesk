"""Fetch (scheduled runs) and assemble (every build) the market overview data.

    python -m quantdesk.feeds.run --mode intraday|close|cache-only [--cache DIR]

``refresh`` fetches only what the planner says is stale and open, within the credit budget, and
writes the cache. ``market_frames`` turns the cache into the frames ``pipeline`` expects. A build
never fetches: opening the site, or building it, costs zero credits.
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from dataclasses import dataclass
from datetime import timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from .. import private_overlay
from . import calendar, consensus, planner, validate
from . import config as cfgmod
from .adapters.finnhub import Finnhub
from .adapters.official import Official
from .adapters.twelvedata import TwelveData, merge_daily
from .adapters.yahoo import Yahoo, parse_daily
from .budget import DailyLedger, TokenBucket
from .cache import Cache
from .config import Asset, Sources
from .http import HttpError, install_log_redaction, redact
from .schema import Quote, Resolved

log = logging.getLogger("quantdesk.feeds")
SOURCES = ("twelvedata", "yahoo", "finnhub")
FLAGGED = ("disputed", "stale", "unconfirmed", "fallback", "resolved", "suspected_distribution",
           "roll_suspected", "adjustment_mismatch")


@dataclass
class Adapters:
    td: TwelveData
    yahoo: Yahoo
    finnhub: Finnhub
    official: Official

    def available(self) -> dict[str, bool]:
        return {"twelvedata": self.td.available, "yahoo": True, "finnhub": self.finnhub.available}


def build_adapters(src: Sources, env=None) -> Adapters:
    env = os.environ if env is None else env
    return Adapters(
        td=TwelveData(env, bucket=TokenBucket(src.td["bucket_per_min"])),
        yahoo=Yahoo(env),
        finnhub=Finnhub(env, bucket=TokenBucket(src["finnhub"]["bucket_per_min"])),
        official=Official(env))


def _utc(now) -> pd.Timestamp:
    now = pd.Timestamp(now)
    return now.tz_localize("UTC") if now.tzinfo is None else now.tz_convert("UTC")


def _iso(ts) -> str:
    return _utc(ts).strftime("%Y-%m-%dT%H:%M:%SZ")


def mark_final(q: Quote, mic: str, now: pd.Timestamp) -> Quote:
    """A quote fetched 10+ minutes after its session closed is the official close."""
    last = calendar.last_session(mic, now)
    s = calendar.session(mic, last)
    if s is not None and q.session_date == str(last) and now >= s[1] + pd.Timedelta(minutes=10):
        q.is_final = True
    return q


# ===================================================================== refresh
def refresh(src: Sources, cache: Cache, ad: Adapters, now, mode: str,
            ledger: DailyLedger | None = None) -> planner.Plan:
    now = _utc(now)
    if mode == "cache-only":                 # zero adapter calls, zero credits
        return planner.Plan(mode=mode, now=now)
    td_cfg = src.td
    ledger = ledger or DailyLedger(cache.root / "budget.json", td_cfg["daily_cap"],
                                   td_cfg["reserve"], today=str(now.date()))
    # the build step has no secrets: it learns from the cache which sources the last run could use
    cache.state["available"] = {**ad.available(), "fred": ad.official.has_fred}
    plan = planner.plan(src, cache, now, mode, ledger, ad.available())
    log.info("plan %s: td credits %d (final %d, quotes %d, backfill %d), yahoo %d, finnhub %d, "
             "official %d, dropped %d", mode, plan.td_credits, len(plan.td_final),
             len(plan.td_quotes), len(plan.td_backfill), len(plan.yahoo_live), len(plan.finnhub),
             len(plan.official), len(plan.dropped))
    if plan.noop:
        return plan
    brk = (src["breaker"]["fails"], src["breaker"]["hours"])
    start = (now - pd.DateOffset(years=6)).strftime("%Y-%m-%d")

    # ---- Twelve Data ------------------------------------------------------------------
    td = ad.td
    try:
        for chunk_name, assets in (("final", plan.td_final), ("backfill", plan.td_backfill)):
            for a in assets:
                outputsize = 5 if chunk_name == "final" else 1600
                tgt = plan.final_target.get(planner.mic_of(a)) or planner.last_closed_session(
                    planner.mic_of(a), now)
                final_before = str(tgt + timedelta(days=1))
                raw = td.time_series([a.spec("twelvedata")], outputsize, "none").get(a.id)
                adj = td.time_series([a.spec("twelvedata")], outputsize, "all").get(a.id) \
                    if a.cls == "etf" else None
                ledger.spend(1 + (a.cls == "etf"), note=f"{chunk_name}:{a.id}")
                if raw is None:
                    continue
                df = merge_daily(raw, adj, final_before)
                _, refactored = cache.merge_daily("twelvedata", a.id, df)
                it = cache.item("twelvedata", a.id)
                it["backfill"] = bool(refactored and chunk_name == "final")
        if plan.td_quotes:
            specs = [a.spec("twelvedata") for a in plan.td_quotes]
            got = td.quotes(specs, now)
            ledger.spend(len(specs), note="quotes")
            by_id = {a.id: a for a in plan.td_quotes}
            got = {k: mark_final(v, planner.mic_of(by_id[k]), now) for k, v in got.items()}
            cache.merge_quotes("twelvedata", got)
        if td.available and (plan.td_final or plan.td_quotes or plan.td_backfill):
            cache.note_ok("twelvedata", now)
    except HttpError as e:
        cache.note_fail("twelvedata", now, e, breaker=brk)
        log.warning("twelvedata failed: %s", redact(e))
    except Exception as e:  # noqa: BLE001 - a source failing must not stop the others
        cache.note_fail("twelvedata", now, e, breaker=brk)
        log.warning("twelvedata error: %s", redact(f"{type(e).__name__}: {e}"))
    cache.state["not_on_plan"] = sorted(set(cache.state["not_on_plan"]) | td.not_on_plan)
    ledger.save()

    # ---- Finnhub ------------------------------------------------------------------------
    if plan.finnhub:
        try:
            got = ad.finnhub.quotes([a.spec("finnhub") for a in plan.finnhub], now)
            by_id = {a.id: a for a in plan.finnhub}
            cache.merge_quotes("finnhub", {k: mark_final(v, planner.mic_of(by_id[k]), now)
                                           for k, v in got.items()})
            cache.note_ok("finnhub", now)
        except Exception as e:  # noqa: BLE001
            cache.note_fail("finnhub", now, e, breaker=brk)

    # ---- Yahoo --------------------------------------------------------------------------
    if plan.yahoo_live:
        try:
            got = ad.yahoo.quotes([a.spec("yahoo") for a in plan.yahoo_live], now)
            by_id = {a.id: a for a in plan.yahoo_live}
            cache.merge_quotes("yahoo", {k: mark_final(v, planner.mic_of(by_id[k]), now)
                                         for k, v in got.items()})
            for k, v in got.items():
                if v.contract_prev and v.session_date:
                    known = cache.state.setdefault("contract_prev", {}).setdefault(k, {})
                    known[v.session_date] = v.contract_prev
                    for old in sorted(known)[:-400]:
                        del known[old]
            tail = ad.yahoo.last_daily
            if tail is not None:
                for a in plan.yahoo_live:
                    if a.cls == "yield":
                        continue
                    fb = str(planner.last_closed_session(planner.mic_of(a), now)
                             + timedelta(days=1))
                    try:
                        df = parse_daily(tail, a.id, fb)
                    except KeyError:
                        continue
                    if len(df):
                        cache.merge_daily("yahoo", a.id, df)
            cache.note_ok("yahoo", now) if got else cache.note_fail("yahoo", now, "empty frame",
                                                                    breaker=brk)
        except Exception as e:  # noqa: BLE001
            cache.note_fail("yahoo", now, e, breaker=brk)
            log.warning("yahoo failed: %s", redact(f"{type(e).__name__}: {e}"))
    if plan.yahoo_daily_full:
        try:
            frames = ad.yahoo.daily_many([a.id for a in plan.yahoo_daily_full], start=start)
            for a in plan.yahoo_daily_full:
                if a.id in frames:
                    f = frames[a.id]
                    fb = pd.Timestamp(planner.last_closed_session(planner.mic_of(a), now)
                                      + timedelta(days=1))
                    f["final"] = f.index < fb
                    cache.merge_daily("yahoo", a.id, f)
        except Exception as e:  # noqa: BLE001
            cache.note_fail("yahoo", now, e, id_="daily", breaker=brk)

    # ---- official feeds -----------------------------------------------------------------
    for key in plan.official:
        y = src.yields[key]
        for spec in [y["history"], *y.get("checks", [])]:
            kind, _, ref = spec.partition(":")
            name = planner._official_name(spec)
            try:
                if kind == "treasury":
                    s = ad.official.fetch_treasury(ref, start)
                elif kind == "bundesbank":
                    s = ad.official.fetch_bundesbank(ref)
                elif kind == "fred":
                    s = ad.official.fetch_fred(ref, start)
                elif kind == "ecb":
                    flow, _, k = ref.partition("/")
                    s = ad.official.fetch_ecb(flow, k, 60)
                else:
                    continue
                if len(s):
                    old = cache.read_official(name)
                    cache.write_official(name, pd.concat([old, s]) if len(old) else s)
                cache.note_ok("official", now, name)
            except Exception as e:  # noqa: BLE001
                cache.note_fail("official", now, e, id_=name, breaker=brk)
                log.warning("official %s failed: %s", name, redact(f"{type(e).__name__}: {e}"))

    # ---- checks and deviations log --------------------------------------------------------
    resolved, rows = resolve_all(src, cache, now)
    rows += daily_checks(src, cache, now)
    cache.append_deviations(str(now.date()), rows)
    cache.save_state()
    return plan


# ===================================================================== consensus over the cache
def _sigma_daily(cache: Cache, a: Asset, memo: dict) -> float | None:
    if a.id in memo:
        return memo[a.id]
    from .. import market as mkt
    out = None
    for source in ("twelvedata", "yahoo"):
        df = cache.read_daily(source, a.id)
        if len(df) > 40:
            px = (df["close_adj"].fillna(df["close_raw"])).dropna()
            lr = np.log(px).diff().dropna()
            out = float(mkt.ewma_sigma(lr, 0.94).iloc[-1])
            break
    memo[a.id] = out
    return out


def _tolerance(src: Sources, a: Asset, cands: list[Quote]) -> float:
    t = src["tolerance"]
    if a.cls == "fx":
        return t["fx_live_bp"]
    if a.cls == "etf":
        return t["etf_final_bp"] if all(c.is_final for c in cands) else t["etf_live_bp"]
    if a.cls == "yield":
        return t["yield_tnx_bp"]
    return t["etf_live_bp"]


def resolve_all(src: Sources, cache: Cache, now) -> tuple[dict[str, Resolved], list[dict]]:
    """Select one quote per asset from the cached candidates; collect deviation rows and flags."""
    now = _utc(now)
    quotes = {s: cache.read_quotes(s) for s in SOURCES}
    ttl = src["ttl_min"]
    grace = src["stale_grace_min"]
    display = private_overlay.displayable(src.td["display"])
    sig: dict = {}
    out: dict[str, Resolved] = {}
    rows: list[dict] = []
    for a in [*src.assets.values(), *src.yield_live()]:
        mic = planner.mic_of(a)
        cands, outliers = [], set()
        for source in a.live:
            q = quotes.get(source, {}).get(a.id)
            if q is None:
                continue
            q = Quote.from_json(q.to_json())
            q.flags = []
            if not validate.sane(q):
                q.flags.append("invalid")
            elif validate.is_stale(q, now, ttl.get(source, 25), mic, grace):
                q.flags.append("stale")
            z = validate.zscore(q, _sigma_daily(cache, a, sig))
            if validate.is_outlier(z):
                outliers.add(source)
            cands.append(q)
        kind = "yield" if a.cls == "yield" else "level"
        res, r = consensus.resolve(a.id, cands, a.live, _tolerance(src, a, cands), now,
                                   td_display=display, outliers=outliers, kind=kind)
        if res is None:
            continue
        out[a.id] = res
        rows += r
        if "stale" in res.quote.flags:
            res.extra_flags.append("stale")
    _distribution_and_roll(src, cache, out, now, sig)
    return out, rows


def _adjusted_on(h: pd.DataFrame, day: str, tol: float = 5e-4) -> bool:
    """Whether the history already carries a dividend adjustment for ``day``: the adjustment
    factor (adjusted / raw close) steps between the previous bar and that day. Vendors add it
    hours after the close, so a final quote alone does not mean the return is adjusted."""
    d = pd.Timestamp(day) if day else None
    if d is None or d not in h.index:
        return False
    f = (h["close_adj"] / h["close_raw"]).loc[:d].dropna()
    return len(f) >= 2 and abs(f.iloc[-1] / f.iloc[-2] - 1) > tol


def _distribution_and_roll(src, cache, out: dict[str, Resolved], now, sig: dict) -> None:
    for a in src.assets.values():
        res = out.get(a.id)
        pr = out.get(a.proxy) if a.proxy else None
        if res is None or pr is None or res.quote.change_pct is None:
            continue
        fund_ret, proxy_ret = res.quote.change_pct, pr.quote.change_pct
        if proxy_ret is None:
            continue
        if a.roll_check and validate.roll_suspected(fund_ret, proxy_ret):
            res.extra_flags.append("roll_suspected")
        if a.cls != "etf":
            continue
        h = cache.read_daily("twelvedata", a.id)
        h = cache.read_daily("yahoo", a.id) if h.empty else \
            with_recent_payouts(h, cache.read_daily("yahoo", a.id))
        hp = cache.read_daily("yahoo", a.proxy)
        if len(h) > 60 and len(hp) > 60:
            beta, rs = validate.ols_beta(h["close_adj"].pct_change(), hp["close_adj"].pct_change())
        else:
            beta, rs = 1.0, 0.005
        z = validate.zscore(res.quote, _sigma_daily(cache, a, sig))
        d = validate.distribution_check(res.quote.price, res.quote.prev_close or 0, proxy_ret,
                                        beta, rs, now.month, a.distribution_months, z) \
            if res.quote.prev_close else None
        if d and not _adjusted_on(h, res.quote.session_date):
            res.extra_flags += ["suspected_distribution", f"est_distribution:{d['est_amount']:.2f}"]


def daily_checks(src: Sources, cache: Cache, now) -> list[dict]:
    """Final-close comparisons between vendors and official series (local data, no requests)."""
    rows: list[dict] = []
    tol = src["tolerance"]
    ts = _iso(now)

    def add(id_, a, b, kind, dev, tolv):
        rows.append({"ts": ts, "id": id_, "a": a, "b": b, "kind": kind, "dev_bp": round(dev, 3),
                     "tol_bp": tolv, "ok": dev <= tolv, "flag": "ok" if dev <= tolv else "breach"})

    for a in src.assets.values():
        if a.cls != "etf":
            continue
        t, y = cache.read_daily("twelvedata", a.id), cache.read_daily("yahoo", a.id)
        if t.empty or y.empty:
            continue
        common = t.index[t["final"].astype(bool)].intersection(y.index[y["final"].astype(bool)])
        if len(common):
            d = common[-1]
            add(a.id, "twelvedata", "yahoo", "level",
                validate.dev_bp(t.loc[d, "close_raw"], y.loc[d, "close_raw"]), tol["etf_final_bp"])
            win = common[-30:]
            ft = (t.loc[win, "close_adj"] / t.loc[win, "close_raw"]).iloc[-1]
            fy = (y.loc[win, "close_adj"] / y.loc[win, "close_raw"]).iloc[-1]
            if validate.adjustment_mismatch(ft, fy):
                cache.item("flags", a.id)["adjustment_mismatch"] = str(d.date())
    for key, y in src.yields.items():
        h = cache.read_official(planner._official_name(y["history"]))
        for spec in y.get("checks", []):
            c = cache.read_official(planner._official_name(spec))
            both = h.index.intersection(c.index)
            if len(both):
                d = both[-1]
                big = 40 if spec.startswith("ecb") else tol["yield_official_bp"]
                add(key, y["history"].split(":")[0], spec.split(":")[0], "yield",
                    validate.dev_bp(h[d], c[d], "yield"), big)
    return rows


# ===================================================================== frames for the build
def with_recent_payouts(h: pd.DataFrame, other: pd.DataFrame, sessions: int = 10,
                        tol: float = 5e-4, most: float = 0.1) -> pd.DataFrame:
    """``h`` with payouts of the last sessions that only the other vendor has recorded so far.

    Twelve Data records a fund's payout days after the ex-date; until then the drop in price looks
    like a market move (21 Dec 2026: XLP -2.1 % instead of -1.1 %). A step in the other vendor's
    adjustment factor on a day where ``h`` has none is applied to all earlier bars. Steps above
    ``most`` are left alone: that is no ordinary payout."""
    if h.empty or other.empty:
        return h
    days = h.index[h["final"].astype(bool)].intersection(other.index)[-sessions - 1:]
    f, g = ((x["close_adj"] / x["close_raw"]).reindex(days) for x in (h, other))
    out = h.copy()
    for prev, d in zip(days[:-1], days[1:], strict=True):
        own, theirs = f[d] / f[prev] - 1, g[d] / g[prev] - 1
        if abs(own) <= tol and tol < theirs <= most:
            out.loc[out.index < d, "close_adj"] /= 1 + theirs
    return out


def join_contracts(px: pd.Series, prevs: dict[str, float], tol: float = 0.003,
                   most: float = 0.15) -> pd.Series:
    """Continuous future without the jump between two delivery months.

    ``prevs``: per session date the previous settlement of the contract that traded on that day
    (``Quote.contract_prev``). Where it differs from the close stored for the session before, the
    contract changed: all earlier closes are scaled so that the day's return is that of one
    contract. The latest prices stay as quoted; differences within ``tol`` are rounding."""
    px = px.copy()
    for day in sorted(prevs):
        d = pd.Timestamp(day)
        before = px.index[px.index < d]
        if d not in px.index or not len(before):
            continue
        step = prevs[day] / px[before[-1]]
        if tol < abs(step - 1) <= most:
            px.loc[before] *= step
    return px


def _hist(cache: Cache, a: Asset) -> tuple[pd.DataFrame, str | None]:
    best, label = pd.DataFrame(), None
    for source in a.daily:
        df = cache.read_daily(source, a.id)
        if source == "twelvedata" and len(df):
            df = with_recent_payouts(df, cache.read_daily("yahoo", a.id))
        if len(df) >= 250:
            return df, source
        if len(df) > len(best):
            best, label = df, source
    return best, label


def _overlay(s: pd.Series, final: pd.Series, res: Resolved | None) -> pd.Series:
    if res is None or not res.quote.session_date:
        return s
    d = pd.Timestamp(res.quote.session_date)
    if s.empty or d > s.index[-1]:
        return pd.concat([s, pd.Series([res.quote.price], index=[d])])
    if d == s.index[-1] and not bool(final.get(d, False)):
        s = s.copy()
        s.loc[d] = res.quote.price
    return s


def market_frames(market_cfg: dict, src: Sources, cache: Cache, now=None) -> dict:
    """Frames in the shape ``pipeline.build_market_data`` uses, plus provenance and quality.

    Returns {"daily": {"close", "volume"}, "world_close", "yields": {key: (series, label)},
    "src": {id: src dict}, "data_quality": {...}}. Empty cache: every frame is empty."""
    now = _utc(now) if now is not None else pd.Timestamp.now(tz="UTC")
    resolved, _ = resolve_all(src, cache, now)
    tickers = [t for g in market_cfg["groups"].values() for t in g]
    wcfg = market_cfg.get("world", {})
    priced = [t for items in wcfg.values() for t, m in items.items() if "yield" not in m]
    close, volume, srcs, used = {}, {}, {}, set()
    for t in dict.fromkeys([*tickers, *priced]):
        a = src.assets.get(t)
        if a is None:
            continue
        df, label = _hist(cache, a)
        if df.empty:
            continue
        px = df["close_adj"].fillna(df["close_raw"]).dropna()
        px = _overlay(px, df["final"], resolved.get(t))
        if a.cls == "future":
            px = join_contracts(px, cache.state.get("contract_prev", {}).get(t, {}))
        close[t] = px
        vdf = cache.read_daily("yahoo", t)
        v = vdf["volume"] if not vdf.empty else df["volume"]
        volume[t] = v.where(v > 0)
        res = resolved.get(t)
        srcs[t] = res.src() if res else {"id": label, "asof": str(df.index[-1].date()),
                                         "final": True, "vs": [], "dev_bp": None,
                                         "flag": "stale", "n": 1, "flags": []}
        if res:
            used.add(res.quote.source)
        if label:
            srcs[t]["history"] = label
    fx = {t: srcs[t] for t in srcs}
    closes = pd.DataFrame(close).sort_index()
    vols = pd.DataFrame(volume).sort_index() if volume else pd.DataFrame()
    daily = {"close": closes[[t for t in tickers if t in closes]],
             "volume": vols.reindex(columns=[t for t in tickers if t in closes])}
    world_close = closes[[t for t in priced if t in closes]]

    yields: dict = {}
    for key, y in src.yields.items():
        kind, _, _ = y["history"].partition(":")
        s = cache.read_official(planner._official_name(y["history"]))
        if s.empty:
            continue
        live = resolved.get(key)
        label = kind
        if live is not None and live.quote.session_date and \
                pd.Timestamp(live.quote.session_date) > s.index[-1]:
            s = pd.concat([s, pd.Series([live.quote.price], index=[pd.Timestamp(
                live.quote.session_date)])])
            label = "yahoo"
        yields[key] = (s, label)
        used.add(kind)
        vs = [c.split(":")[0] for c in y.get("checks", [])
              if not cache.read_official(planner._official_name(c)).empty]
        fx[key] = {"id": kind, "asof": str(s.index[-1].date()), "final": label == kind, "vs": vs,
                   "dev_bp": None, "flag": "ok" if vs else "single_source",
                   "n": 1 + len(vs), "flags": []}
    return {"daily": daily, "world_close": world_close, "yields": yields, "src": fx,
            "data_quality": data_quality(src, cache, resolved, fx, used, now)}


def data_quality(src: Sources, cache: Cache, resolved: dict, srcs: dict, used: set,
                 now: pd.Timestamp) -> dict:
    td = src.td
    ledger = DailyLedger(cache.root / "budget.json", td["daily_cap"], td["reserve"],
                         today=str(now.date()))
    can = cache.state.get("available") or {
        "twelvedata": bool(os.environ.get("TWELVEDATA_API_KEY")),
        "finnhub": bool(os.environ.get("FINNHUB_API_KEY")),
        "fred": bool(os.environ.get("FRED_API_KEY"))}
    inactive: dict[str, str] = {}
    if not can.get("twelvedata"):
        inactive["twelvedata"] = "no key"
    elif cache.breaker_open("twelvedata", now):
        inactive["twelvedata"] = "circuit breaker"
    if not can.get("finnhub"):
        inactive["finnhub"] = "no key"
    if not can.get("fred"):
        inactive["fred"] = "no key"
    shown = [r.quote for r in resolved.values()]
    live_sources = sorted({q.source for q in shown})
    stamps = sorted(q.ts_utc for q in shown if q.ts_utc)
    counts: dict[str, int] = {}
    checked = ok = 0
    for s in srcs.values():
        flags = [s.get("flag"), *s.get("flags", [])]
        if s.get("n", 1) > 1:
            checked += 1
            ok += s.get("flag") == "ok"
        for f in flags:
            f = str(f).split(":")[0]
            if f in FLAGGED or f == "single_source":
                counts[f] = counts.get(f, 0) + 1
    td_shown = any(q.source == "twelvedata" for q in shown)
    if "twelvedata" in inactive:
        td_status = inactive["twelvedata"]
    elif cache.state.get("items", {}).get("twelvedata:*", {}).get("fails", 0) >= 1:
        err = cache.item("twelvedata").get("last_error", "")
        td_status = "key rejected" if "401" in err else "error"
    elif ledger.used() >= td["daily_cap"]:
        td_status = "over budget"
    else:
        td_status = "ok"
    return {"primary": "twelvedata" if td_shown else "yahoo",
            "live": sorted({*live_sources, *(u for u in used if u not in live_sources)}),
            "inactive": inactive, "asof_oldest_live": stamps[0] if stamps else None,
            "asof_newest": stamps[-1] if stamps else None, "checked": checked, "ok": ok,
            "flagged": counts, "td_credits_today": ledger.used(), "td_status": td_status,
            "display": private_overlay.displayable(td["display"])}


# ===================================================================== deviation reporting
HISTORY_CSV = "history/data_quality/deviations.csv"


def close_rollup(cache: Cache, date: str, csv_path: str = HISTORY_CSV) -> int:
    """Aggregate the day's comparisons into one row per (date, id, pair) on main (close run)."""
    day = cache.read_deviations(date)
    if day.empty:
        return 0
    new = consensus.rollup(day, date)
    p = Path(csv_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(p) if p.exists() else pd.DataFrame(columns=new.columns)
    old = old[old["date"] != date]
    pd.concat([old, new], ignore_index=True).sort_values(["date", "id", "pair"]).to_csv(
        p, index=False, float_format="%.3f")
    return len(new)


def quality_json(cache: Cache, now, days: int = 30, review_rate: float = 0.10) -> dict:
    """Last ``days`` of comparisons per source pair: median deviation and breach rate."""
    now = _utc(now)
    frames = []
    for d in pd.date_range(end=now.normalize().tz_localize(None), periods=days):
        df = cache.read_deviations(str(d.date()))
        if not df.empty:
            frames.append(df)
    pairs = []
    if frames:
        df = pd.concat(frames)
        df["pair"] = df["a"] + "~" + df["b"] + " " + df["kind"]
        for pair, g in df.groupby("pair"):
            pairs.append({"pair": pair, "n": int(len(g)), "median_bp": round(float(
                g["dev_bp"].median()), 3), "breach_rate": round(float((~g["ok"]).mean()), 4)})
            if len(g) >= 20 and (~g["ok"]).mean() > review_rate:
                log.warning("data quality: %s breach rate %.0f%% over %d comparisons; review",
                            pair, 100 * (~g["ok"]).mean(), len(g))
    return {"generated_at": _iso(now), "days": days, "pairs": pairs}


# ===================================================================== command line
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=planner.MODES, default="intraday")
    ap.add_argument("--config", default=cfgmod.DEFAULT_PATH)
    ap.add_argument("--cache", default=None, help="cache dir (default from the config)")
    ap.add_argument("--github-output", default=os.environ.get("GITHUB_OUTPUT"),
                    help="file that receives noop=true|false")
    ap.add_argument("--always", action="store_true",
                    help="never report noop: something else in this run is due")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s %(message)s")
    install_log_redaction()
    src = cfgmod.load(args.config)
    cache = Cache(args.cache or src["cache"]["dir"])
    plan = refresh(src, cache, build_adapters(src), pd.Timestamp.now(tz="UTC"), args.mode)
    noop = plan.noop and args.mode == "intraday" and not args.always
    print(f"mode={args.mode} noop={str(noop).lower()} td_credits={plan.td_credits}")
    if args.github_output:
        with open(args.github_output, "a") as fh:
            fh.write(f"noop={str(noop).lower()}\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
