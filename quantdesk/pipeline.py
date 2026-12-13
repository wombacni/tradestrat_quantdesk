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
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import market as mkt
from . import metrics, world
from .backtest import run_backtest
from .data import load_intraday, load_ohlcv, load_prices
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
def build(config_path: str, out_dir: str, source: str, history_file: str | None) -> dict:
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
    out = Path(out_dir)
    (out / "strategies").mkdir(parents=True, exist_ok=True)
    now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    sha = git_sha()
    summaries, all_returns = [], {}

    for s in strategies:
        mod = REGISTRY[s["family"]]
        log.info("running %s", s["id"])
        res = mod.run(prices, s["params"])
        bt_res = run_backtest(prices, res.weights, bt["cost_bps"])
        r = bt_res.returns
        b = bench_ret.reindex(r.index).fillna(0.0)
        stats = metrics.summary(r, bt_res.weights, bt_res.turnover, b)
        bench_stats = metrics.summary(b)
        all_returns[s["id"]] = r
        idx = r.index

        extras = dict(res.extras)
        # strategy-specific series go on the same date axis
        if extras.get("kind") == "pairs":
            for p in extras["pairs"]:
                p["series"] = series_payload(p["series"], idx)
        elif "series" in extras:
            extras["series"] = series_payload(extras["series"], idx)

        held = bt_res.weights.iloc[-1]
        positions = [{"ticker": t, "weight": float(w)}
                     for t, w in held[held.abs() > 1e-6].sort_values().items()]

        detail = {
            "id": s["id"], "name": s["name"], "family": s["family"],
            "status": s.get("status", "research"),
            "added": str(s["added"]) if s.get("added") else None,
            "params": s["params"], "config_hash": config_hash(s),
            "generated_at": now, "git_sha": sha, "data_source": source,
            "benchmark": bt["benchmark"], "cost_bps": bt["cost_bps"],
            "metrics": stats, "benchmark_metrics": bench_stats,
            "series": series_payload({
                "equity": bt_res.equity,
                "benchmark": (1 + b).cumprod(),
                "drawdown": metrics.drawdown(r),
                "rolling_sharpe": metrics.rolling_sharpe(r),
                "gross_exposure": bt_res.weights.abs().sum(axis=1),
            }, idx),
            "monthly": metrics.monthly_returns(r),
            "positions": positions,
            "extras": extras,
        }
        (out / "strategies" / f"{s['id']}.json").write_text(json.dumps(_clean(detail)))

        weekly = bt_res.equity.resample("W-FRI").last()
        summaries.append({
            "id": s["id"], "name": s["name"], "family": s["family"],
            "status": s.get("status", "research"),
            "config_hash": config_hash(s), "metrics": stats,
            "spark": [round(float(v), 4) for v in weekly.iloc[-104:].values],
        })

    rets = pd.DataFrame(all_returns).dropna(how="all").fillna(0.0)
    corr = rets.corr().round(3)
    combined = rets.mean(axis=1)  # equal-weight portfolio of all strategies
    manifest = {
        "generated_at": now, "git_sha": sha, "data_source": source,
        "synthetic": source == "synthetic",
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
            }, combined.index[::5]),   # weekly sampling keeps the overview light
        },
    }
    (out / "manifest.json").write_text(json.dumps(_clean(manifest)))

    if history_file:
        record_history(history_file, prices.index[-1], summaries, sha)
    write_history_json(history_file or "history/metrics.csv", out / "history.json")
    return manifest


# ------------------------------------------------------------------------ market
def safe_name(ticker: str) -> str:
    return ticker.replace("^", "_").replace("/", "_")


def build_market_data(config_path: str, out_dir: str, source: str) -> dict:
    cfg = yaml.safe_load(Path(config_path).read_text())
    tickers = [t for g in cfg["groups"].values() for t in g]
    start = (pd.Timestamp.today() - pd.DateOffset(years=cfg["history_years"])).strftime("%Y-%m-%d")
    daily = load_ohlcv(tickers, start, source=source)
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
    try:
        wclose = load_ohlcv(priced, start, source=source)["close"] if priced else wclose
    except Exception as exc:
        log.warning("world prices unavailable: %s", exc)
    yields = {}
    for items in wcfg.values():
        for k, m in items.items():
            if "yield" in m:
                yields[k] = ((world.synthetic_yield(k, start), "synthetic") if source == "synthetic"
                             else world.load_yield(m["yield"], start))
    board, wrows, wcharts = world.build_world(cfg, wclose, yields, cfg["volatility"])
    payload["world"] = board
    payload["assets"] = [*wrows.values(), *payload["assets"]]
    payload["groups"] = [*(c for c in wcfg if any(r["group"] == c for r in wrows.values())),
                         *payload["groups"]]
    charts.update(wcharts)
    payload["generated_at"] = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    payload["synthetic"] = source == "synthetic"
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
    ap.add_argument("--source", default="yahoo", choices=["yahoo", "synthetic"])
    ap.add_argument("--market-config", default="config/market.yaml")
    ap.add_argument("--skip-market", action="store_true")
    ap.add_argument("--skip-strategies", action="store_true",
                    help="refresh only the market overview (used by intraday runs)")
    ap.add_argument("--record-history", metavar="CSV", default=None,
                    help="append headline metrics to this CSV (used by the daily job)")
    args = ap.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    if args.source == "synthetic" and args.record_history:
        ap.error("refusing to record history from synthetic data")
    if not args.skip_market:
        try:
            mk = build_market_data(args.market_config, args.out, args.source)
            log.info("market overview: %d assets, %d notes", len(mk["assets"]), len(mk["notes"]))
        except Exception as exc:  # the strategies must still publish if market data fails
            log.error("market overview failed: %s", exc)
            if args.skip_strategies:
                raise
    if args.skip_strategies:
        return
    m = build(args.config, args.out, args.source, args.record_history)
    for s in m["strategies"]:
        mt = s["metrics"]
        log.info("%-24s CAGR %6.1f%%  Sharpe %5.2f  MaxDD %6.1f%%", s["id"],
                 100 * (mt.get("cagr") or 0), mt.get("sharpe") or 0,
                 100 * (mt.get("max_drawdown") or 0))


if __name__ == "__main__":
    main()
