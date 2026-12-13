"""Validate one strategy out of sample and write a compact result snapshot.

    python scripts/run_validation.py pairs_coint --source local
    python scripts/run_validation.py pairs_coint --source synthetic --out /tmp/snap

For the strategy's ``research.grid`` every combination is run once over the full history and
backtested at the configured cost and at ``--cost-mult`` times it; ``quantdesk.validation``
then gives the walk-forward out-of-sample path, its block-bootstrap Sharpe interval, the
deflated Sharpe and the plateau report. Written to ``<out>/<strategy_id>/``:

- ``validation.json``  ``validate()`` per cost level, sub-period stats, comparison runs,
                       variants and the family's own report (trade statistics ...)
- ``trials.csv``       one row per grid combination (full-sample stats per cost, trades)
- ``series.csv``       daily net returns of the walk-forward OOS path and of the chosen
                       full-sample combination per cost level, equity at the primary cost
                       (strategy returns only, nothing from which prices could be rebuilt)
- ``formations.csv``   (families that report it) per formation date counts
- ``meta.json``        data source, dates, universe, tickers, costs, commit, run date, biases

A family can provide ``research_data(params, source, start) -> (prices, universe, info)``
(its run then gets ``universe=``) and ``KNOWN_BIASES``; otherwise prices are the family's
``tickers(params)`` from ``quantdesk.data.load_prices``. Nothing is written to
``history/metrics.csv`` or ``history/research/``.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import metrics, validation  # noqa: E402
from quantdesk.backtest import run_backtest  # noqa: E402
from quantdesk.data import load_prices  # noqa: E402
from quantdesk.research import _expand, _grid  # noqa: E402
from quantdesk.strategies import REGISTRY  # noqa: E402

log = logging.getLogger("run_validation")

PERIODS = [("2001-2007", "2001-01-01", "2007-12-31"), ("2008-2009", "2008-01-01", "2009-12-31"),
           ("2010-2019", "2010-01-01", "2019-12-31"), ("2020-2026", "2020-01-01", "2026-12-31")]
GENERIC_BIASES = {
    "local": ["Yahoo daily data (adjusted closes); survivorship: delisted securities are "
              "missing from the store."],
}


def _git_sha() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       stderr=subprocess.DEVNULL, text=True).strip()
    except Exception:
        return None


def _git_dirty() -> bool | None:
    try:
        out = subprocess.check_output(["git", "status", "--porcelain", "--", "quantdesk",
                                       "config", "scripts"], cwd=ROOT, text=True)
        return bool(out.strip())
    except Exception:
        return None


def stats(r: pd.Series, weights: pd.DataFrame | None = None) -> dict:
    r = r.dropna()
    if len(r) < 2:
        return {"n_obs": int(len(r))}
    m = metrics.summary(r)
    out = {k: m.get(k) for k in ("start", "end", "total_return", "cagr", "vol", "sharpe",
                                  "max_drawdown")}
    out["n_obs"] = int(len(r))
    if weights is not None:
        g = weights.abs().sum(axis=1).reindex(r.index).fillna(0)
        out["avg_gross"] = float(g.mean())
    return out


def by_period(r: pd.Series) -> dict:
    out = {}
    for name, a, b in PERIODS:
        x = r[(r.index >= a) & (r.index <= b)]
        out[name] = stats(x) if len(x) >= 21 else None
    return out


def backtest(prices: pd.DataFrame, weights: pd.DataFrame, cost_bps: float):
    used = weights.columns[(weights.abs() > 0).any()]
    if len(used) == 0:
        used = weights.columns[:1]
    return run_backtest(prices[used], weights[used], cost_bps)


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("strategy_id")
    ap.add_argument("--config", default=str(ROOT / "config" / "strategies.yaml"))
    ap.add_argument("--source", default="local", choices=["local", "synthetic", "yahoo"])
    ap.add_argument("--start", default="2000-01-01")
    ap.add_argument("--out", default=str(ROOT / "history" / "snapshots" / "local-2026-12"))
    ap.add_argument("--cost-mult", type=float, nargs="*", default=[1.0, 2.0],
                    help="cost levels as multiples of backtest.cost_bps (first = primary)")
    ap.add_argument("--expanding", action="store_true",
                    help="expanding training window (train_years = initial burn-in)")
    ap.add_argument("--train-years", type=float, default=None)
    ap.add_argument("--alt-window", action="store_true",
                    help="also report the walk-forward with the other training window "
                         "(rolling <-> expanding) as a sensitivity")
    ap.add_argument("--extra-trials", type=int, default=0,
                    help="trials tried outside this grid (variants, earlier grids), for DSR")
    ap.add_argument("--compare", nargs="*", default=[],
                    help="other strategy ids to run on the same data and OOS period")
    ap.add_argument("--variant", action="append", default=[],
                    help="name:key=value,key=value  overrides on the chosen combination "
                         "(reported separately, counted as extra trials); _delay=1 trades one "
                         "day after each signal (bid-ask bounce check)")
    ap.add_argument("-v", "--verbose", action="store_true")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if args.verbose else logging.INFO,
                        format="%(asctime)s %(levelname)s %(message)s", datefmt="%H:%M:%S")

    cfg = yaml.safe_load(Path(args.config).read_text())
    by_id = {s["id"]: s for s in cfg["strategies"]}
    strat = by_id[args.strategy_id]
    mod = REGISTRY[strat["family"]]
    params = strat["params"]
    base_cost = float(cfg["backtest"]["cost_bps"])
    costs = [base_cost * m for m in args.cost_mult]
    settings = validation.load_settings(args.config)
    if args.expanding:
        settings["expanding"] = True
    if args.train_years is not None:
        settings["train_years"] = args.train_years

    t_start = time.time()
    hook = getattr(mod, "research_data", None)
    if hook is not None:
        prices, universe, info = hook(params, args.source, args.start)

        def run_fn(px, p, detail=False):
            kw = {"detail": True} if detail else {}
            return mod.run(px, p, universe=universe, **kw)
    else:
        prices = load_prices(mod.tickers(params), args.start, source=args.source).ffill(limit=5)
        info = {"universe": "strategy tickers", "n_tickers": int(prices.shape[1])}

        def run_fn(px, p, detail=False):
            return mod.run(px, p)
    log.info("data: %d tickers, %s to %s (%.0fs)", prices.shape[1], prices.index[0].date(),
             prices.index[-1].date(), time.time() - t_start)

    grid = strat["research"]["grid"]
    combos = _grid(grid)
    keys = [validation.combo_key(c) for c in combos]
    rets = {c: {} for c in costs}
    gross = {}
    rows, timings = [], []
    for combo, key in zip(combos, keys, strict=True):
        t0 = time.time()
        p = {**params, **_expand(combo)}
        out = run_fn(prices, p)
        row = {"params": json.dumps(combo, sort_keys=True),
               "n_trades": (out.extras or {}).get("n_trades")}
        st = (out.extras or {}).get("stats") or {}
        row.update({"win_rate": st.get("win_rate"), "avg_days": st.get("avg_days")})
        for c in costs:
            bt = backtest(prices, out.weights, c)
            rets[c][key] = bt.returns
            gross[key] = bt.weights.abs().sum(axis=1)
            s = stats(bt.returns, bt.weights)
            tag = f"{c:g}bp"
            row.update({f"sharpe_{tag}": s.get("sharpe"), f"cagr_{tag}": s.get("cagr"),
                        f"max_dd_{tag}": s.get("max_drawdown")})
        row["avg_gross"] = s.get("avg_gross")
        rows.append(row)
        timings.append(time.time() - t0)
        log.info("%s  trades %s  Sharpe %.2f  (%.1fs)", key, row["n_trades"],
                 row[f"sharpe_{costs[0]:g}bp"] or float("nan"), timings[-1])

    mats = {}
    for c in costs:
        m = pd.DataFrame(rets[c]).sort_index().fillna(0.0)
        active = m.abs().sum(axis=1) > 0
        mats[c] = m.loc[active.idxmax():] if active.any() else m
    gmat = pd.DataFrame(gross).sort_index().fillna(0.0)
    n_trials = len(combos) + args.extra_trials + len(args.variant)
    results = {}
    for c in costs:
        results[f"{c:g}bp"] = validation.validate(mats[c], combos, grid=grid, n_trials=n_trials,
                                                  settings=settings, gross=gmat)
    primary = results[f"{costs[0]:g}bp"]
    alt = {}
    if args.alt_window:
        other = {**settings, "expanding": not settings["expanding"]}
        for c in costs:
            v = validation.validate(mats[c], combos, grid=grid, n_trials=n_trials,
                                    settings=other, gross=gmat)
            alt[f"{c:g}bp"] = {k: v[k] for k in ("walk_forward", "oos_bootstrap", "oos_psr",
                                                 "folds", "settings")}
    chosen = primary["chosen"]
    chosen_key = validation.combo_key(chosen)

    # walk-forward OOS paths per cost (same selection rule, recomputed per cost)
    series, sub = {}, {}
    for c in costs:
        wf = validation.walk_forward(
            mats[c], combos, grid=grid, train_years=settings["train_years"],
            test_years=settings["test_years"], expanding=settings["expanding"],
            embargo_days=settings["embargo_days"], selection=settings["selection"],
            plateau_stat=settings["plateau_stat"], switch_cost_bps=settings["switch_cost_bps"],
            min_train_obs=settings["min_train_obs"], min_test_obs=settings["min_test_obs"],
            gross=gmat)
        tag = f"{c:g}bp"
        series[f"oos_net_{tag}"] = wf.returns
        series[f"chosen_net_{tag}"] = mats[c][chosen_key]
        sub[tag] = {"oos": by_period(wf.returns),
                    "chosen_full_sample": by_period(mats[c][chosen_key])}
    oos = series[f"oos_net_{costs[0]:g}bp"]
    oos_start, oos_end = (oos.index[0], oos.index[-1]) if len(oos) else (None, None)

    # chosen combination in detail (family report)
    p_chosen = {**params, **_expand(chosen)}
    out = run_fn(prices, p_chosen, detail=True)
    bt = backtest(prices, out.weights, costs[0])
    report = {"chosen_full_sample": stats(bt.returns, bt.weights)}
    if oos_start is not None:
        report["chosen_on_oos_period"] = stats(bt.returns.loc[oos_start:oos_end])
    family_report = getattr(mod, "validation_report", None)
    formations = None
    if family_report is not None:
        rep = family_report(out, bt, cost_bps=costs[0])
        formations = rep.pop("formations_table", None)
        report.update(rep)

    # comparison strategies on the same data
    compare = {}
    for sid in args.compare:
        s2 = by_id[sid]
        m2 = REGISTRY[s2["family"]]
        tick = [t for t in m2.tickers(s2["params"]) if t in prices.columns]
        px2 = prices[tick] if len(tick) == len(m2.tickers(s2["params"])) else \
            load_prices(m2.tickers(s2["params"]), args.start, source=args.source).ffill(limit=5)
        o2 = m2.run(px2, s2["params"])
        entry = {"params": s2["params"], "n_trades": (o2.extras or {}).get("n_trades")}
        for c in costs:
            b2 = run_backtest(px2, o2.weights, c)
            tag = f"{c:g}bp"
            entry[tag] = {"full_sample": stats(b2.returns, b2.weights),
                          "on_oos_period": stats(b2.returns.loc[oos_start:oos_end])
                          if oos_start is not None else None,
                          "by_period": by_period(b2.returns)}
        compare[sid] = entry

    # variants of the chosen combination (sensitivities; counted in n_trials)
    variants = {}
    for spec in args.variant:
        name, _, kv = spec.partition(":")
        over = {}
        for item in filter(None, kv.split(",")):
            k, _, v = item.partition("=")
            over[k.strip()] = yaml.safe_load(v)
        delay = int(over.pop("_delay", 0))       # execution lag test: act `delay` days later
        o3 = run_fn(prices, {**p_chosen, **over}, detail=True)
        if delay:
            o3.weights = o3.weights.shift(delay).fillna(0.0)
            over["_delay"] = delay
        entry = {"overrides": over}
        for c in costs:
            b3 = backtest(prices, o3.weights, c)
            tag = f"{c:g}bp"
            entry[tag] = {"full_sample": stats(b3.returns, b3.weights),
                          "on_oos_period": stats(b3.returns.loc[oos_start:oos_end])
                          if oos_start is not None else None,
                          "by_period": by_period(b3.returns)}
        if family_report is not None and not delay:   # trade log is not shifted: skip
            rep = family_report(o3, backtest(prices, o3.weights, costs[0]), cost_bps=costs[0])
            rep.pop("formations_table", None)
            entry["report"] = {k: rep[k] for k in ("trades", "formations") if k in rep}
        variants[name] = entry

    out_dir = Path(args.out) / args.strategy_id
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = {"strategy_id": args.strategy_id, "validate": results, "alt_window": alt,
           "by_period": sub,
           "chosen_detail": report, "compare": compare, "variants": variants,
           "runtime_seconds_per_combination": {"mean": float(np.mean(timings)),
                                               "max": float(np.max(timings)),
                                               "first": float(timings[0])}}
    (out_dir / "validation.json").write_text(json.dumps(validation.json_safe(doc), indent=1))
    pd.DataFrame(rows).to_csv(out_dir / "trials.csv", index=False, float_format="%.6g")
    s = pd.DataFrame(series).sort_index()
    for col in (f"oos_net_{costs[0]:g}bp", f"chosen_net_{costs[0]:g}bp"):   # primary cost
        s[col.replace("_net_", "_equity_")] = (1 + s[col].fillna(0)).cumprod().where(
            s[col].notna())
    s.index.name = "date"
    s.to_csv(out_dir / "series.csv", float_format="%.6g")
    if formations is not None:
        pd.DataFrame(formations).to_csv(out_dir / "formations.csv", index=False)
    meta = {
        "strategy_id": args.strategy_id, "family": strat["family"],
        "data_source": "local store: Yahoo daily" if args.source == "local" else args.source,
        "date_range": [str(prices.index[0].date()), str(prices.index[-1].date())],
        "returns_range": [str(mats[costs[0]].index[0].date()),
                          str(mats[costs[0]].index[-1].date())],
        "oos_range": [str(oos_start.date()), str(oos_end.date())] if oos_start is not None
        else None,
        "universe": info.get("universe"), "universe_info": info,
        "n_tickers": int(prices.shape[1]),
        "cost_bps": costs, "cost_note": "engine cost per unit of turnover (one way); "
                                        "first entry is the primary level",
        "validation_settings": {k: settings[k] for k in validation.DEFAULTS},
        "n_grid": len(combos), "n_trials_counted": n_trials,
        "base_params": params, "grid": grid,
        "git_commit": _git_sha(), "git_dirty_code": _git_dirty(),
        "run_date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "runtime_seconds_total": round(time.time() - t_start, 1),
        "known_biases": GENERIC_BIASES.get(args.source, []) + list(getattr(mod, "KNOWN_BIASES",
                                                                           [])),
        "command": " ".join(["scripts/run_validation.py", *(argv or sys.argv[1:])]),
    }
    (out_dir / "meta.json").write_text(json.dumps(validation.json_safe(meta), indent=1))
    b = primary["oos_bootstrap"]
    log.info("OOS Sharpe %.2f [%.2f, %.2f] P(<=0) %.3f  DSR %s  -> %s", b["sharpe"] or 0,
             b["lo"] or 0, b["hi"] or 0, b["p_le_zero"] or 0, primary["deflated_sharpe"], out_dir)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
