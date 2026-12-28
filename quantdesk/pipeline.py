"""End-to-end build: config -> prices -> strategies -> backtests -> JSON for the site.

Run ``python -m quantdesk.pipeline --help``.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import math
import os
import subprocess
from datetime import UTC, datetime, timedelta
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import (
    exchange_holidays,
    findings,
    full_data,
    lab,
    metrics,
    private_overlay,
    radar,
    research,
    stats_cache,
    world,
)
from . import market as mkt
from . import names as ticker_names
from .backtest import run_backtest
from .data import (
    CACHE_DIR,
    load_intraday,
    load_intraday_store,
    load_ohlcv,
    load_panel,
    load_prices,
    synthetic_prices,
)
from .store import manifest_summary
from .strategies import REGISTRY

log = logging.getLogger("quantdesk")


# ------------------------------------------------------------------ serialisation
def _clean(x):
    if isinstance(x, float):
        return None if not math.isfinite(x) else round(x, 6)
    if isinstance(x, (np.floating,)):
        return _clean(float(x))
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, dict):
        return {k: _clean(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_clean(v) for v in x]
    return x


def series_payload(series: dict[str, pd.Series], index: pd.DatetimeIndex) -> dict:
    """Align several series on one date axis: {"dates": [...], "<name>": [...]}."""
    out = {"dates": [d.strftime("%Y-%m-%d") for d in index]}
    for name, s in series.items():
        out[name] = [None if pd.isna(v) else round(float(v), 5) for v in s.reindex(index).values]
    return out


def _names(path: Path) -> dict:
    """Ticker -> display name map for the dashboard (optional file)."""
    return yaml.safe_load(path.read_text()) if path.exists() else {}


def config_hash(cfg: dict) -> str:
    """Version id of a strategy: changes only when its logic family or parameters change."""
    key = {"family": cfg["family"], "params": cfg["params"]}
    return hashlib.sha1(json.dumps(key, sort_keys=True, default=str).encode()).hexdigest()[:10]


def git_sha() -> str | None:
    sha = os.environ.get("GITHUB_SHA")
    if sha:
        return sha[:7]
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"],
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


# ----------------------------------------------------------------------- building
def _meta(mod, params: dict) -> dict:
    """Plain-language description, trigger parameters and literature for the app."""
    summ = getattr(mod, "SUMMARY", "")
    if isinstance(summ, dict):
        summ = summ.get(params.get("mode"), "")
    return {"summary": summ, "rules": mod.rules(params) if hasattr(mod, "rules") else [],
            "references": getattr(mod, "REFERENCES", [])}


def build(config_path: str, out_dir: str, source: str, history_file: str | None,
          research_dir: str | None = None, run_research: bool = False) -> dict:
    cfg = yaml.safe_load(Path(config_path).read_text())
    bt = cfg["backtest"]
    strategies = [s for s in cfg["strategies"] if s.get("enabled", True)]

    tickers = {bt["benchmark"]}
    for s in strategies:
        tickers.update(REGISTRY[s["family"]].tickers(s["params"]))
    log.info("loading %d tickers from %s", len(tickers), source)
    prices = load_prices(tickers, bt["start"], source=source)
    prices = prices.ffill(limit=5)

    bench_ret = prices[bt["benchmark"]].pct_change(fill_method=None).fillna(0.0)
    # local store: record which provider / coverage produced these numbers
    store_info = manifest_summary() if source == "local" else None
    out = Path(out_dir)
    (out / "strategies").mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    sha = git_sha()
    summaries, all_returns = [], {}
    full = private_overlay.is_private()          # the private site: nothing is left out

    for s in strategies:
        mod = REGISTRY[s["family"]]
        log.info("running %s", s["id"])
        intraday = getattr(mod, "INTRADAY", False)
        if intraday:
            p = s["params"]
            bars = load_intraday_store(p["ticker"], p["market"], source=source,
                                       save=history_file is not None)
            if bars.empty:
                log.warning("no intraday bars for %s; skipped", s["id"])
                continue
            res = mod.run_intraday(bars, p, **(full_data.runs_with_detail(mod.run_intraday)
                                               if full else {}))
            r = res.returns
            if r is None or r.empty:
                log.warning("no sessions for %s; skipped", s["id"])
                continue
            exposure = (r != 0).astype(float)
            bt_res = None
        else:
            data = prices
            if getattr(mod, "PANEL", False):     # needs daily OHLCV (qullamaggie)
                data = _load_panel_safe(mod.tickers(s["params"]), bt["start"], source, prices)
            res = mod.run(data, s["params"], **(full_data.runs_with_detail(mod.run)
                                                if full else {}))
            if res.returns is not None:          # own fill simulation on daily bars
                r = res.returns
                bt_res = None
                exposure = res.weights.abs().sum(axis=1).reindex(r.index).fillna(0.0)
            else:
                bt_res = run_backtest(prices, res.weights, bt["cost_bps"])
                r = bt_res.returns
                exposure = bt_res.weights.abs().sum(axis=1)
        b = bench_ret.reindex(r.index).fillna(0.0)
        stats = (metrics.summary(r, bt_res.weights, bt_res.turnover, b) if bt_res is not None
                 else {**metrics.summary(r, benchmark=b),
                       "time_in_market": float((r != 0).mean())})
        bench_stats = metrics.summary(b)
        if not res.extras.get("local_only"):     # flat placeholder, not a strategy result
            all_returns[s["id"]] = r
        idx = r.index

        extras = dict(res.extras)
        pages = None
        if full:
            details = full_data.take_details(extras)
            pages = full_data.strategy_pages(
                out, s["id"], s["family"], res.weights, prices, bt["cost_bps"], details, extras,
                own_fills=bt_res is None)
        # strategy-specific series go on the same date axis
        if extras.get("kind") == "pairs":
            for p in extras["pairs"]:
                p["series"] = series_payload(p["series"], idx)
        elif "series" in extras:
            extras["series"] = series_payload(extras["series"], idx)

        positions = []
        if bt_res is not None or (not intraday and len(res.weights)):
            held = (bt_res.weights if bt_res is not None else res.weights).iloc[-1]
            positions = [{"ticker": t, "weight": float(w)}
                         for t, w in held[held.abs() > 1e-6].sort_values().items()]

        rs = None
        if s.get("research") and research_dir:
            rdir = Path(research_dir)
            if run_research:
                log.info("research grid for %s", s["id"])
                fn = mod.run_intraday if intraday else mod.run
                data = bars if intraday else prices
                rs = research.run_research(s, fn, data, bt["cost_bps"], daily=not intraday)
                if source != "synthetic":
                    research.save_research(rdir, s["id"], rs, config_hash(s))
            else:
                rs = research.load_research(rdir, s["id"])
            if rs is not None:
                rs["current"] = {k: s["params"].get(k) for k in
                                 research._expand({k: None for k in s["research"]["grid"]})}
                rs["grid"] = s["research"]["grid"]

        detail = {
            "id": s["id"], "name": s["name"], "family": s["family"], **_meta(mod, s["params"]),
            "intraday": intraday, "research": rs,
            "status": s.get("status", "research"),
            "added": str(s["added"]) if s.get("added") else None,
            "params": s["params"], "config_hash": config_hash(s),
            "generated_at": now, "git_sha": sha, "data_source": source,
            **({"data_store": _store_for(store_info, s, intraday)} if store_info else {}),
            "benchmark": bt["benchmark"],
            # intraday: the strategy's own average cost per side (bps of notional)
            "cost_bps": (extras.get("cost_bps") or s["params"].get("cost_bps", bt["cost_bps"]))
            if intraday else bt["cost_bps"],
            "metrics": stats, "benchmark_metrics": bench_stats,
            "series": series_payload({
                "equity": (1 + r).cumprod(),
                "benchmark": (1 + b).cumprod(),
                "drawdown": metrics.drawdown(r),
                "rolling_sharpe": metrics.rolling_sharpe(r),
                "gross_exposure": exposure,
            }, idx),
            "monthly": metrics.monthly_returns(r),
            "positions": positions,
            "extras": extras,
            **({"full": pages} if full else {}),
        }
        (out / "strategies" / f"{s['id']}.json").write_text(json.dumps(_clean(detail)))

        weekly = (1 + r).cumprod().resample("W-FRI").last()
        summaries.append({
            "id": s["id"], "name": s["name"], "family": s["family"],
            "summary": _meta(mod, s["params"])["summary"], "intraday": intraday,
            "status": s.get("status", "research"),
            "config_hash": config_hash(s), "metrics": stats,
            "spark": [round(float(v), 4) for v in weekly.iloc[-104:].values],
        })

    raw = pd.DataFrame(all_returns).sort_index().dropna(how="all")
    corr = raw.corr(min_periods=20).round(3).fillna(0.0)
    # equal weight across the strategies that exist on each day (intraday ones start later)
    combined = raw.mean(axis=1, skipna=True).fillna(0.0)
    rets = raw.fillna(0.0)
    manifest = {
        "generated_at": now, "git_sha": sha, "data_source": source,
        "synthetic": source == "synthetic",
        **({"data_store": store_info} if store_info else {}),
        "benchmark": bt["benchmark"], "cost_bps": bt["cost_bps"],
        "data_end": prices.index[-1].strftime("%Y-%m-%d"),
        "strategies": summaries,
        "names": _names(Path(config_path).with_name("names.yaml")),
        "correlation": {"ids": list(corr.columns), "matrix": corr.values.tolist()},
        "portfolio": {
            "metrics": metrics.summary(combined, benchmark=bench_ret),
            "series": series_payload({
                "equity": (1 + combined).cumprod(),
                "benchmark": (1 + bench_ret.reindex(combined.index).fillna(0)).cumprod(),
                **{k: (1 + v).cumprod() for k, v in rets.items()},
                # every 5th day keeps the public overview light; the private one has every day
            }, combined.index if full else combined.index[::5]),
        },
    }
    (out / "manifest.json").write_text(json.dumps(_clean(manifest)))

    if history_file:
        record_history(history_file, prices.index[-1], summaries, sha)
    write_history_json(history_file or "history/metrics.csv", out / "history.json")
    return manifest


def _load_panel_safe(tickers, start: str, source: str, prices: pd.DataFrame):
    """Daily OHLCV for a PANEL family; on any failure its closes (the family then reports
    itself as local data only)."""
    try:
        return load_panel(tickers, start, source=source) if tickers else prices
    except Exception as exc:
        log.warning("OHLCV panel unavailable (%s); closes only", exc)
        return prices


def _store_for(info: dict, s: dict, intraday: bool) -> dict:
    """The part of the store summary a strategy used (its intraday symbol or the daily set)."""
    ds = info.get("datasets", {})
    key = f"intraday/{s['params']['ticker']}" if intraday else "daily"
    return {"root": info.get("root"), "updated_at": info.get("updated_at"),
            "dataset": key, **ds.get(key, {})}


# ------------------------------------------------------------------------ market
def safe_name(ticker: str) -> str:
    return ticker.replace("^", "_").replace("/", "_")


def _feeds_frames(cfg: dict, source: str, sources_path: str = "config/data_sources.yaml"):
    """Frames from the multi-source cache (docs/DATA_LAYER.md), or None to use the legacy path.

    Only for the live source: ``synthetic`` and ``local`` never touch the feeds layer. A missing
    or empty cache (local development, first run) also returns None."""
    if source != "yahoo":
        return None
    try:
        from .feeds import config as fcfg
        from .feeds.cache import Cache
        from .feeds.run import market_frames

        src = fcfg.load(sources_path)
        cache = Cache(src["cache"]["dir"])
        if cache.is_empty():
            return None
        fr = market_frames(cfg, src, cache)
        if fr["daily"]["close"].empty:
            return None
        return fr
    except Exception as exc:
        log.warning("feeds layer unavailable, using the direct Yahoo path: %s", exc)
        return None


def cfgmod_cache_dir(sources_path: str) -> str:
    from .feeds import config as fcfg

    return fcfg.load(sources_path)["cache"]["dir"]


def _legacy_quality(source: str, wyields: dict) -> dict:
    live = [source] + sorted({s for _, s in wyields.values() if s and s != source})
    return {"primary": source, "live": live, "inactive": {}, "legacy": True, "checked": 0, "ok": 0,
            "flagged": {}, "asof_newest": None, "asof_oldest_live": None,
            "td_credits_today": 0, "td_status": "not used" if source != "synthetic" else "n/a"}


def build_market_data(config_path: str, out_dir: str, source: str,
                      sources_path: str = "config/data_sources.yaml") -> dict:
    cfg = yaml.safe_load(Path(config_path).read_text())
    tickers = [t for g in cfg["groups"].values() for t in g]
    start = (pd.Timestamp.today() - pd.DateOffset(years=cfg["history_years"])).strftime("%Y-%m-%d")
    fr = _feeds_frames(cfg, source, sources_path)
    daily = fr["daily"] if fr else load_ohlcv(tickers, start, source=source)
    intra = None
    try:
        ic = cfg["intraday"]
        intra = load_intraday([*cfg["sectors"], cfg["benchmark"]], ic["interval"], ic["period"],
                              source=source)
    except Exception as exc:
        log.warning("intraday data unavailable: %s", exc)
    payload, charts = mkt.build_market(cfg, daily, intra)

    # world board: loaded separately so foreign holidays never leave gaps in the US frames
    wcfg = cfg.get("world", {})
    priced = [t for items in wcfg.values() for t, m in items.items() if "yield" not in m]
    wclose = pd.DataFrame()
    if fr and not fr["world_close"].empty:
        wclose = fr["world_close"]
    else:
        try:
            wclose = load_ohlcv(priced, start, source=source)["close"] if priced else wclose
        except Exception as exc:
            log.warning("world prices unavailable: %s", exc)
    yields = {}
    for items in wcfg.values():
        for k, m in items.items():
            if "yield" in m:
                if fr and k in fr["yields"]:
                    yields[k] = fr["yields"][k]
                elif source == "synthetic":
                    yields[k] = (world.synthetic_yield(k, start), "synthetic")
                elif source == "local":      # yields are not part of the local store
                    yields[k] = (pd.Series(dtype=float), None)
                else:
                    yields[k] = world.load_yield(m["yield"], start)
    board, wrows, wcharts = world.build_world(cfg, wclose, yields, cfg["volatility"])
    payload["world"] = board
    payload["assets"] = [*wrows.values(), *payload["assets"]]
    payload["groups"] = [*(c for c in wcfg if any(r["group"] == c for r in wrows.values())),
                         *payload["groups"]]
    charts.update(wcharts)
    srcmap = fr["src"] if fr else {}
    for row in payload["assets"]:
        s = srcmap.get(row["ticker"])
        if s:
            row["src"] = s
            if "suspected_distribution" in s.get("flags", []):
                row["sigma_move"] = None      # the reported move is mostly a distribution
    for cat in payload["world"]:
        for item in cat["items"]:
            s = srcmap.get(item.get("ticker") or item.get("key"))
            if s and not item.get("missing"):
                item["src"] = s
                if "suspected_distribution" in s.get("flags", []):
                    item["sigma_move"] = None
    payload["data_quality"] = fr["data_quality"] if fr else _legacy_quality(source, yields)
    if fr:
        try:
            from .feeds.cache import Cache
            from .feeds.run import quality_json

            qj = quality_json(Cache(cfgmod_cache_dir(sources_path)), pd.Timestamp.now(tz="UTC"))
            Path(out_dir).mkdir(parents=True, exist_ok=True)
            (Path(out_dir) / "data_quality.json").write_text(json.dumps(_clean(qj)))
        except Exception as exc:
            log.warning("data_quality.json failed: %s", exc)
    payload["generated_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload["synthetic"] = source == "synthetic"
    payload["data_source"] = source
    out = Path(out_dir)
    (out / "market").mkdir(parents=True, exist_ok=True)
    for sp in payload["spreads"]:
        sp["series"] = series_payload({"value": sp["series"]}, sp["series"].index)
    for t, ch in charts.items():
        doc = {"ticker": t, "series": series_payload(ch["series"], ch["index"]),
               "cone": ch["cone"], "vol_cone": ch["vol_cone"]}
        (out / "market" / f"{safe_name(t)}.json").write_text(json.dumps(_clean(doc)))
    (out / "market.json").write_text(json.dumps(_clean(payload)))
    return payload


# ------------------------------------------------------------------ lab benchmarks
LAB_BENCH_TICKERS = ("SPY", "QQQ")
LAB_BENCH_START = "1999-01-01"      # the research results start in 2000; the live build only 2012


def _lab_bench_yahoo(cache_file: Path) -> pd.DataFrame:
    """SPY and QQQ total-return closes from 1999 on: one small yfinance call, cached in
    ``data/cache``; a fresh enough cache (last date within 4 days) needs no call."""
    import yfinance as yf

    cached = pd.read_csv(cache_file, index_col=0, parse_dates=True) if cache_file.exists() \
        else pd.DataFrame()
    if len(cached) and cached.index[-1] >= pd.Timestamp.today().normalize() - pd.Timedelta(days=4):
        return cached
    try:
        raw = yf.download(list(LAB_BENCH_TICKERS), start=LAB_BENCH_START, auto_adjust=True,
                          progress=False, group_by="column", threads=True)
        close = raw["Close"] if raw is not None and not raw.empty else pd.DataFrame()
        close.index = pd.to_datetime(close.index).tz_localize(None)
        close = close.dropna(how="all", axis=1)
    except Exception as exc:
        log.warning("benchmark download failed: %s", exc)
        return cached
    if close.empty:
        return cached
    merged = close.combine_first(cached) if len(cached) else close
    merged = merged.sort_index()
    cache_file.parent.mkdir(parents=True, exist_ok=True)
    merged.to_csv(cache_file)
    return merged


def load_lab_benchmarks(source: str) -> dict:
    """Daily total-return series of SPY and QQQ for the research tearsheets, from 1999 on.

    Returns ``{"series": {"SPY": returns, ...}, "source": source, "synthetic": bool}``. These are
    fetched at build time and never committed. An unavailable source gives an empty ``series``
    (the tearsheets then say why their relative block is null).
    """
    try:
        if source == "synthetic":
            close = synthetic_prices(LAB_BENCH_TICKERS, LAB_BENCH_START)
        elif source == "local":
            from . import store

            close = store.read_daily(list(LAB_BENCH_TICKERS), start=LAB_BENCH_START,
                                     fields=("close",))["close"]
        else:
            close = _lab_bench_yahoo(CACHE_DIR / "lab_benchmarks.csv")
    except Exception as exc:
        log.warning("lab benchmarks unavailable: %s", exc)
        close = pd.DataFrame()
    series = {t: close[t].dropna().pct_change(fill_method=None).dropna()
              for t in LAB_BENCH_TICKERS if t in close.columns and close[t].notna().sum() > 250}
    return {"series": series, "source": source, "synthetic": source == "synthetic"}


# ------------------------------------------------------------------------ history
HISTORY_COLS = ["date", "strategy_id", "config_hash", "git_sha",
                "total_return", "cagr", "sharpe", "max_drawdown", "ytd"]


def record_history(path: str, asof: pd.Timestamp, summaries: list[dict], sha: str | None):
    """Append today's headline metrics so the dashboard can show how they evolve."""
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    old = pd.read_csv(p) if p.exists() else pd.DataFrame(columns=HISTORY_COLS)
    rows = [{"date": asof.strftime("%Y-%m-%d"), "strategy_id": s["id"],
             "config_hash": s["config_hash"], "git_sha": sha,
             **{k: s["metrics"].get(k) for k in HISTORY_COLS[4:]}} for s in summaries]
    new = pd.concat([old, pd.DataFrame(rows)], ignore_index=True)
    new = new.drop_duplicates(["date", "strategy_id"], keep="last")
    new.sort_values(["date", "strategy_id"]).to_csv(p, index=False, float_format="%.6f")


def write_history_json(csv_path: str, out_file: Path):
    p = Path(csv_path)
    rows = pd.read_csv(p).to_dict("records") if p.exists() else []
    out_file.write_text(json.dumps(_clean(rows)))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--config", default="config/strategies.yaml")
    ap.add_argument("--out", default="site/data")
    ap.add_argument("--source", default="yahoo", choices=["yahoo", "synthetic", "local"],
                    help="local = the Parquet store from scripts/fetch_data.py "
                         "($QUANTDESK_STORE or data/store)")
    ap.add_argument("--market-config", default="config/market.yaml")
    ap.add_argument("--skip-market", action="store_true")
    ap.add_argument("--skip-strategies", action="store_true",
                    help="refresh only the market overview (used by intraday runs)")
    ap.add_argument("--record-history", metavar="CSV", default=None,
                    help="append headline metrics to this CSV (used by the daily job)")
    ap.add_argument("--research", action="store_true",
                    help="re-run the parameter grids and append results to --research-dir")
    ap.add_argument("--research-dir", default="history/research")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    from .feeds.http import install_log_redaction

    install_log_redaction()               # a key can never reach a log line
    if args.source == "synthetic" and args.record_history:
        ap.error("refusing to record history from synthetic data")
    stats_cache.use(CACHE_DIR / "stats" / "sharpe_ci.json")   # intervals of the last build
    if private_overlay.begin_site(args.out):
        log.info("private build: nothing is left out")
    try:  # exchange holidays (config/exchange_holidays.yaml) for the trading hours
        exchange_holidays.write_json(args.out)
    except Exception as exc:  # never stops the site: the page says "not yet published"
        log.error("exchange holidays failed: %s", exc)
    try:  # committed research results only (history/): works for every source and on Pages
        t0 = datetime.now(UTC)
        n_lab = len(lab.write_lab_json(args.out, benchmarks=load_lab_benchmarks(args.source))
                    ["strategies"])
        log.info("research results: %d strategies in %.0fs", n_lab,
                 (datetime.now(UTC) - t0).total_seconds())
    except Exception as exc:
        log.error("lab.json failed: %s", exc)
    try:  # every test of the knowledge base, the strategy search and the pages under docs/
        log.info("findings: %d entries", len(findings.write_json(args.out)["tests"]))
    except Exception as exc:  # never stops the site: the views say that the data is missing
        log.error("findings.json failed: %s", exc)
    if args.record_history and args.source == "yahoo":
        try:                      # close run: roll the day's source comparisons up into main
            from .feeds.cache import Cache
            from .feeds.run import close_rollup

            # a close run may start after midnight UTC: roll up yesterday's comparisons as well
            cache, today = Cache(cfgmod_cache_dir("config/data_sources.yaml")), datetime.now(UTC)
            n = sum(close_rollup(cache, d.strftime("%Y-%m-%d"))
                    for d in (today - timedelta(days=1), today))
            log.info("data quality: %d deviation rows rolled up", n)
        except Exception as exc:
            log.warning("deviation roll-up skipped: %s", exc)
    if not args.skip_market:
        try:
            mk = build_market_data(args.market_config, args.out, args.source)
            log.info("market overview: %d assets, %d notes", len(mk["assets"]), len(mk["notes"]))
        except Exception as exc:  # the strategies must still publish if market data fails
            log.error("market overview failed: %s", exc)
            if args.skip_strategies:
                raise
    try:  # sector radar (quantdesk/radar.py): synthetic build, else copy of the cached one
        radar.for_site(args.out, args.source)
    except Exception as exc:  # never stops the site
        log.error("sector radar failed: %s", exc)
    try:  # ticker names (quantdesk/names.py), after the radar: it has stock names
        ticker_names.write_names(args.out)
    except Exception as exc:  # never stops the site
        log.error("ticker names failed: %s", exc)
    if args.skip_strategies:
        stats_cache.save()
        return
    m = build(args.config, args.out, args.source, args.record_history,
              research_dir=args.research_dir, run_research=args.research)
    log.info("bootstrap intervals: %d of %d taken from the last build", *stats_cache.save())
    for s in m["strategies"]:
        mt = s["metrics"]
        log.info("%-24s CAGR %6.1f%%  Sharpe %5.2f  MaxDD %6.1f%%", s["id"],
                 100 * (mt.get("cagr") or 0), mt.get("sharpe") or 0,
                 100 * (mt.get("max_drawdown") or 0))


if __name__ == "__main__":
    main()
