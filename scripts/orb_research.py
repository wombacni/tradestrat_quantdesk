"""Opening range breakout research on the 1-minute store, judged out of sample.

    python scripts/orb_research.py dev   [--out DIR]   # development sample only (< holdout)
    python scripts/orb_research.py final [--out DIR]   # needs research.local.frozen; reads the
                                                       # holdout once and writes the snapshots

Per strategy (``open_us_orb`` on QQQ with SPY as a robustness check, ``open_eu_orb`` on the
DAX CFD) and the ``research.local`` block of config/strategies.yaml:

1. Replication of Zarattini & Aziz (2023) on QQQ over the paper's own period and after it.
2. Every combination of ``local.grid`` is simulated once on 1-minute bars (fills on 1-minute
   bars, range = the 5/15/30-minute candle). Walk-forward (rolling 3-year train, 1-year test,
   plateau selection, ``quantdesk.validation``) on the development sample, for unlevered and
   risk-sized returns, at the base cost and at double cost.
3. Research questions: walk-forward restricted to each value of one grid axis; filters and the
   long / short side as on-off switches on the chosen design (two-column walk-forward).
4. ``final``: the frozen design (``local.frozen``) on the held-out period, once.

The bars are read with ``end`` = the day before ``holdout_start`` in ``dev``, so nothing from the
holdout can leak into it. Written to ``<out>/<strategy_id>/``: validation.json, trials.csv,
series.csv (daily strategy returns only) and meta.json. Nothing is written to the store,
``history/metrics.csv`` or ``history/research/``.
"""

from __future__ import annotations

import argparse
import json
import logging
import subprocess
import sys
import tempfile
import time
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import metrics, store, validation  # noqa: E402
from quantdesk.research import _grid  # noqa: E402
from quantdesk.strategies import opening as orb  # noqa: E402

log = logging.getLogger("orb_research")
STRATS = ["open_us_orb", "open_eu_orb"]
SIZINGS = ("unit", "risk")
COSTS = {"base": 1.0, "double": 2.0}
# Cost scenarios for the DAX (index points per side, same fields as ``params.costs``). ``cfd`` =
# the config as it is (Germany 40 CFD, about 3 points a round trip). The futures scenarios price
# the FDXM Mini-DAX future (tick = 1 point = EUR 5; Eurex fee about EUR 0.2-0.3 per contract and
# side, a retail broker adds roughly EUR 0.5-1; 0.25 point is about EUR 1.25): ``futures`` = one
# tick of spread (half crossed on each fill), no extra slippage, 0.25 point commission, about
# 1.5 points a round trip; ``futures_slip`` adds half a tick of slippage on stop orders.
COST_SCENARIOS = {
    "cfd": None,
    "futures": {"spread": 1.0, "slip_market": 0.0, "slip_stop": 0.0, "commission": 0.25},
    "futures_slip": {"spread": 1.0, "slip_market": 0.0, "slip_stop": 0.5, "commission": 0.25},
}


def apply_cost_scenario(base: dict, scenario: str | None) -> dict:
    """``base`` params with the scenario's costs (``cfd``/None: unchanged)."""
    if scenario in (None, "cfd"):
        return dict(base)
    if scenario not in COST_SCENARIOS:
        raise ValueError(f"unknown cost scenario {scenario!r}; choose from {list(COST_SCENARIOS)}")
    return {**base, "costs": {**(base.get("costs") or {}), **COST_SCENARIOS[scenario]}}


# ------------------------------------------------------------------------- helpers
def _sha() -> str | None:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       text=True, stderr=subprocess.DEVNULL).strip()
    except Exception:
        return None


def returns_from_log(lg: pd.DataFrame, sizing: str, mult: float) -> pd.Series:
    """Daily net return at ``mult`` x the simulated (base) cost."""
    r = lg["gross_unit"] - mult * lg["cost_unit"]
    return (lg["lev"] * r if sizing == "risk" else r).rename("ret")


def series_stats(r: pd.Series, boot: bool = True, settings: dict | None = None) -> dict:
    r = r.dropna()
    if len(r) < 20:
        return {"n_obs": int(len(r))}
    m = metrics.summary(r)
    out = {k: m.get(k) for k in ("start", "end", "total_return", "cagr", "vol", "sharpe",
                                  "max_drawdown")}
    out["n_obs"] = int(len(r))
    if boot:
        s = settings or {}
        b = validation.sharpe_ci(r, n_boot=int(s.get("bootstrap_resamples", 2000)),
                                 block_length=s.get("block_length", "auto"),
                                 seed=int(s.get("seed", 0)))
        out.update(ci_lo=b["lo"], ci_hi=b["hi"], p_le_zero=b["p_le_zero"],
                   block_length=b["block_length"])
    return out


def trade_block(lg: pd.DataFrame, mult: float) -> dict:
    """Trade statistics at a cost multiple (R units use the initial risk)."""
    t = lg[lg["side"] != 0]
    n = len(t)
    if n == 0:
        return {"trades": 0}
    rn = t["r_gross"] - mult * t["r_cost"]
    ru = t["gross_unit"] - mult * t["cost_unit"]
    years = len(lg) / 252
    gm, cm = t["gross_unit"].mean(), t["cost_unit"].mean()
    return {
        "trades": int(n), "trades_per_year": n / years,
        "long_share": float((t["side"] > 0).mean()),
        "win_rate": float((ru > 0).mean()),
        "avg_win_r": float(rn[rn > 0].mean()) if (rn > 0).any() else None,
        "avg_loss_r": float(rn[rn <= 0].mean()) if (rn <= 0).any() else None,
        "avg_r_gross": float(t["r_gross"].mean()), "avg_r_net": float(rn.mean()),
        "avg_cost_r": float(mult * t["r_cost"].mean()),
        "median_cost_r": float(mult * t["r_cost"].median()),
        "avg_risk_bps": float((t["risk"] / t["entry"]).mean() * 1e4),
        "avg_gross_bps": float(gm * 1e4), "avg_cost_bps": float(mult * cm * 1e4),
        "avg_cost_price": float(mult * t["cost"].mean()),
        "avg_gross_price": float(t["gross"].mean()),
        "breakeven_cost_mult": float(gm / cm) if cm > 0 else None,
        "breakeven_cost_price": float(t["gross"].mean()),   # round trip, price units
        "breakeven_cost_bps": float(gm * 1e4),
        "avg_leverage": float(t["lev"].mean()),
        "exit_reasons": {k: int(v) for k, v in t["reason"].value_counts().items()},
    }


def by_year(lg: pd.DataFrame, r: pd.Series) -> list[dict]:
    out = []
    for y, x in r.groupby(r.index.year):
        t = lg.loc[x.index]
        t = t[t["side"] != 0]
        out.append({"year": int(y), "return": float((1 + x).prod() - 1),
                    "sharpe": validation.annual_sharpe(x), "trades": int(len(t)),
                    "avg_r_gross": float(t["r_gross"].mean()) if len(t) else None,
                    "hit_rate": float((x[t.index] > 0).mean()) if len(t) else None})
    return out


def long_short(lg: pd.DataFrame, sizing: str, mult: float) -> dict:
    out = {}
    r = returns_from_log(lg, sizing, mult)
    for name, sgn in (("long", 1), ("short", -1)):
        x = r.where(lg["side"] == sgn, 0.0)
        t = lg[lg["side"] == sgn]
        out[name] = {"sharpe": validation.annual_sharpe(x), "trades": int(len(t)),
                     "total_return": float((1 + x).prod() - 1),
                     "avg_r_gross": float(t["r_gross"].mean()) if len(t) else None,
                     "avg_r_net": float((t["r_gross"] - mult * t["r_cost"]).mean())
                     if len(t) else None}
    return out


def wf_settings() -> dict:
    s = validation.load_settings()
    # flat every night: changing the parameter set at a fold boundary costs nothing
    s["switch_cost_bps"] = 0.0
    return s


def run_wf(mat: pd.DataFrame, combos: list[dict], grid: dict, s: dict):
    return validation.walk_forward(
        mat, combos, grid=grid, train_years=s["train_years"], test_years=s["test_years"],
        expanding=s["expanding"], embargo_days=s["embargo_days"], selection=s["selection"],
        plateau_stat=s["plateau_stat"], switch_cost_bps=s["switch_cost_bps"],
        min_train_obs=s["min_train_obs"], min_test_obs=s["min_test_obs"])


def oos_log(wf, logs: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """Trade log of the walk-forward path: each fold's chosen combination in its test window."""
    parts = []
    for _, f in wf.folds.iterrows():
        lg = logs[validation.combo_key(f["params"])]
        parts.append(lg.loc[f["test_start"]:f["test_end"]])
    return pd.concat(parts) if parts else pd.DataFrame()


# ---------------------------------------------------------------------- instrument
class Instrument:
    def __init__(self, ticker: str, market: str, base: dict, end: str | None):
        t0 = time.time()
        bars = store.read_intraday_1min(ticker, end=end)
        self.ticker, self.market = ticker, market
        self.base = {**base, "ticker": ticker, "market": market, "cost_mult": 1.0}
        self.g = orb.build_grid(bars, market)
        self.days = self.g.days
        log.info("%s: %d sessions %s to %s, %d skipped (%.1fs)", ticker, len(self.days),
                 self.days[0].date(), self.days[-1].date(), int((~self.g.valid).sum()),
                 time.time() - t0)

    def skipped(self) -> dict:
        r = pd.Series(self.g.skip_reason[~self.g.valid], index=self.days[~self.g.valid])
        return {"count": int(len(r)), "by_reason": r.value_counts().to_dict(),
                "dates": [d.strftime("%Y-%m-%d") for d in r.index]}

    def sim(self, params: dict) -> pd.DataFrame:
        return orb.simulate(self.g, {**self.base, **params})

    def grid_logs(self, combos: list[dict], extra: dict | None = None) -> dict:
        return {validation.combo_key(c): self.sim({**c, **(extra or {})}) for c in combos}


def matrices(logs: dict, keys: list[str]) -> dict:
    return {(sz, cn): pd.DataFrame({k: returns_from_log(logs[k], sz, m) for k in keys})
            for sz in SIZINGS for cn, m in COSTS.items()}


# ----------------------------------------------------------------------- analyses
def replication(inst: Instrument, paper: dict, holdout: str | None, s: dict) -> dict:
    """The published rule at the paper's costs, our base costs and double, per period."""
    a, b = paper["period"]
    out = {"rule": paper["rule"], "paper_period": [a, b]}
    runs = {"paper_costs": inst.sim({**paper["rule"], "costs": paper["costs"]}),
            "our_costs": inst.sim(paper["rule"])}
    periods = {"paper_period": (a, b),
               "after_paper": (pd.Timestamp(b) + pd.Timedelta(days=1), holdout)}
    for name, lg in runs.items():
        res = {}
        mults = {"x1": 1.0} if name == "paper_costs" else COSTS
        for pn, (lo, hi) in periods.items():
            hi_ = pd.Timestamp(hi) - pd.Timedelta(days=1) if hi else None
            x = lg.loc[lo:hi_]
            if len(x) < 20:
                continue
            res[pn] = {}
            for cn, m in mults.items():
                res[pn][cn] = {sz: series_stats(returns_from_log(x, sz, m), True, s)
                               for sz in SIZINGS}
                res[pn][cn]["trades"] = trade_block(x, m)
        out[name] = res
    return out


def development(inst: Instrument, grid: dict, filters: dict, n_trials: int, s: dict,
                frozen: dict | None = None) -> tuple[dict, dict]:
    combos = _grid(grid)
    keys = [validation.combo_key(c) for c in combos]
    extra = (frozen or {}).get("filters") or {}
    logs = inst.grid_logs(combos, extra)
    mats = matrices(logs, keys)
    res = {"grid": grid, "n_combos": len(combos), "n_trials": n_trials,
           "filters_in_design": extra, "validate": {}, "oos": {}}
    for (sz, cn), m in mats.items():
        v = validation.validate(m, combos, grid=grid, n_trials=n_trials, settings=s)
        # second deflation: variance of Sharpe estimates under the null of no skill (1/T per
        # day) instead of the cross-trial variance, which systematic losers (0.05 ATR stops
        # drowned by costs) inflate
        v["deflated_sharpe_null_var"] = validation.deflated_sharpe(
            m[validation.combo_key(v["chosen"])], n_trials=n_trials,
            trial_sharpe_var=validation.TRADING_DAYS / len(m))
        res["validate"][f"{sz}_{cn}"] = v
    # walk-forward OOS path in detail (unit and risk, base cost; double cost re-selects)
    paths = {}
    for (sz, cn), m in mats.items():
        wf = run_wf(m, combos, grid, s)
        ol = oos_log(wf, logs)
        paths[(sz, cn)] = wf.returns
        mult = COSTS[cn]
        res["oos"][f"{sz}_{cn}"] = {
            "stats": series_stats(wf.returns, True, s),
            "trades": trade_block(ol, mult),
            "by_year": by_year(ol, wf.returns),
            "long_short": long_short(ol, sz, mult),
            "fold_params": [validation.json_safe(p) for p in wf.folds["params"]],
        }
    chosen = res["validate"]["unit_base"]["chosen"]
    ck = validation.combo_key(chosen)
    lg = logs[ck]
    res["chosen"] = chosen
    res["chosen_detail"] = {
        f"{sz}_{cn}": {"stats": series_stats(returns_from_log(lg, sz, m), True, s),
                       "trades": trade_block(lg, m),
                       "long_short": long_short(lg, sz, m)}
        for sz in SIZINGS for cn, m in COSTS.items()}
    res["chosen_detail"]["by_year_unit_base"] = by_year(lg, returns_from_log(lg, "unit", 1.0))
    res["chosen_risk"] = res["validate"]["risk_base"]["chosen"]

    # Q1-Q4: walk-forward restricted to one value of one axis
    qs = {}
    for axis, values in grid.items():
        qs[axis] = {}
        for v in values:
            sub = [c for c in combos if json.dumps(c[axis]) == json.dumps(v)]
            sg = {**grid, axis: [v]}
            sk = [validation.combo_key(c) for c in sub]
            row = {}
            for sz in SIZINGS:
                for cn in COSTS:
                    m = mats[(sz, cn)][sk]
                    wf = run_wf(m, sub, sg, s)
                    b = validation.sharpe_ci(wf.returns, n_boot=1000, seed=0)
                    row[f"{sz}_{cn}"] = {"oos_sharpe": b["sharpe"], "lo": b["lo"],
                                         "hi": b["hi"], "p_le_zero": b["p_le_zero"],
                                         "full_mean_sharpe": float(np.nanmean(
                                             [validation.annual_sharpe(m[k]) for k in sk]))}
            qs[axis][json.dumps(v)] = row
    res["questions"] = qs

    # Q5-Q6: switches on the chosen design (two-column walk-forward: off / on)
    sw = {}
    oos_start = paths[("unit", "base")].index[0]
    switches = {k: {k: v} for k, v in filters.items()}
    switches.update({"long_only": {"side": "long"}, "short_only": {"side": "short"}})
    for name, over in switches.items():
        lg_on = inst.sim({**chosen, **extra, **over})
        row = {}
        for sz in SIZINGS:
            for cn, mult in COSTS.items():
                off = returns_from_log(lg, sz, mult)
                on = returns_from_log(lg_on, sz, mult)
                two = [{"switch": False}, {"switch": True}]
                m = pd.DataFrame({validation.combo_key(two[0]): off,
                                  validation.combo_key(two[1]): on})
                wf = run_wf(m, two, None, {**s, "selection": "best"})
                b = validation.sharpe_ci(wf.returns, n_boot=1000, seed=0)
                row[f"{sz}_{cn}"] = {
                    "wf_oos_sharpe": b["sharpe"], "wf_lo": b["lo"], "wf_hi": b["hi"],
                    "share_folds_on": float(np.mean([p["switch"] for p in wf.folds["params"]])),
                    "fixed_off_oos_period": validation.annual_sharpe(off.loc[oos_start:]),
                    "fixed_on_oos_period": validation.annual_sharpe(on.loc[oos_start:]),
                    "fixed_on_full": validation.annual_sharpe(on),
                    "fixed_off_full": validation.annual_sharpe(off)}
        row["trades_on"] = int((lg_on["side"] != 0).sum())
        sw[name] = {"overrides": over, **row}
    res["switches"] = sw
    trials = []
    for c, k in zip(combos, keys, strict=True):
        lg_k = logs[k]
        tb = trade_block(lg_k, 1.0)
        trials.append({"params": json.dumps(c, sort_keys=True), "trades": tb.get("trades"),
                       "win_rate": tb.get("win_rate"), "avg_r_gross": tb.get("avg_r_gross"),
                       "avg_cost_r": tb.get("avg_cost_r"), "avg_r_net": tb.get("avg_r_net"),
                       **{f"sharpe_{sz}_{cn}": validation.annual_sharpe(mats[(sz, cn)][k])
                          for sz in SIZINGS for cn in COSTS}})
    return res, {"paths": paths, "logs": logs, "mats": mats, "combos": combos,
                 "trials": pd.DataFrame(trials)}


def holdout_eval(inst: Instrument, dev: dict, art: dict, grid: dict, start: str,
                 s: dict, paper: dict | None) -> tuple[dict, dict]:
    """The frozen design on the held-out period: the fixed chosen set and the walk-forward
    procedure continued (each fold trained only on data before its test window)."""
    out, series = {}, {}
    chosen = dev["chosen"]
    lg = art["logs"][validation.combo_key(chosen)]
    for sz in SIZINGS:
        for cn, mult in COSTS.items():
            tag = f"{sz}_{cn}"
            r = returns_from_log(lg, sz, mult)
            h = r.loc[start:]
            wf = run_wf(art["mats"][(sz, cn)], art["combos"], grid, s)
            wh = wf.returns.loc[start:]
            ol = oos_log(wf, art["logs"]).loc[start:]
            out[tag] = {"fixed_chosen": {"stats": series_stats(h, True, s),
                                         "trades": trade_block(lg.loc[start:], mult),
                                         "long_short": long_short(lg.loc[start:], sz, mult),
                                         "by_year": by_year(lg.loc[start:], h)},
                        "walk_forward": {"stats": series_stats(wh, True, s),
                                         "trades": trade_block(ol, mult),
                                         "by_year": by_year(ol, wh),
                                         "fold_params": [
                                             validation.json_safe(f["params"])
                                             for _, f in wf.folds.iterrows()
                                             if f["test_end"] >= pd.Timestamp(start)]}}
            series[f"oos_{tag}"] = wf.returns
            series[f"chosen_{tag}"] = r
    if paper:
        plg = inst.sim(paper["rule"])
        out["paper_rule"] = {
            f"{sz}_{cn}": {"stats": series_stats(returns_from_log(plg, sz, m).loc[start:],
                                                 True, s),
                           "trades": trade_block(plg.loc[start:], m)}
            for sz in SIZINGS for cn, m in COSTS.items()}
        pc = inst.sim({**paper["rule"], "costs": paper["costs"]})
        out["paper_rule"]["paper_costs_risk"] = series_stats(
            returns_from_log(pc, "risk", 1.0).loc[start:], True, s)
        series["paper_rule_risk_base"] = returns_from_log(plg, "risk", 1.0)
    return out, series


# ---------------------------------------------------------------------------- main
def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("stage", choices=["dev", "final"])
    ap.add_argument("--config", default=str(ROOT / "config" / "strategies.yaml"))
    ap.add_argument("--out", default=None)
    ap.add_argument("--only", nargs="*", default=STRATS)
    ap.add_argument("--cost-scenario", default="cfd", choices=list(COST_SCENARIOS),
                    help="cost model for the run (default: the config's own costs)")
    ap.add_argument("--record-id", default=None,
                    help="write to <out>/<record-id> instead of <strategy_id> (one --only id)")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s",
                        datefmt="%H:%M:%S")
    cfg = yaml.safe_load(Path(args.config).read_text())
    by_id = {x["id"]: x for x in cfg["strategies"]}
    s = wf_settings()
    default = (ROOT / "history" / "snapshots" / "local-2026-12" if args.stage == "final"
               else Path(tempfile.gettempdir()) / "orb_dev")
    out_root = Path(args.out or default)
    t_all = time.time()
    for sid in args.only:
        st = by_id[sid]
        loc = st["research"]["local"]
        hold = loc["holdout_start"]
        frozen = loc.get("frozen")
        if args.stage == "final" and not frozen:
            raise SystemExit(f"{sid}: set research.local.frozen before reading the holdout")
        end = None if args.stage == "final" else str(
            (pd.Timestamp(hold) - pd.Timedelta(days=1)).date())
        base = apply_cost_scenario({k: v for k, v in st["params"].items()}, args.cost_scenario)
        grid = loc["grid"]
        filters = {k: v for k, v in (loc.get("filters") or {}).items()
                   if not (k == "rvol_min" and st["params"]["market"] != "US")}
        n_trials = len(_grid(grid)) + len(filters) + 2          # + long-only, short-only
        tickers = [st["params"]["ticker"], *(loc.get("robustness") or [])]
        doc = {"strategy_id": sid, "stage": args.stage, "holdout_start": hold,
               "frozen": frozen, "settings": {k: s[k] for k in validation.DEFAULTS},
               "instruments": {}}
        all_series, trials_rows, meta_inst = {}, [], {}
        for tk in tickers:
            inst = Instrument(tk, st["params"]["market"], base, end)
            sec = {"skipped_days": inst.skipped()}
            paper = loc.get("paper") if tk == "QQQ" else None
            if paper:
                sec["replication"] = replication(inst, paper, hold, s)
            fz = (frozen or {}).get(tk) if frozen else None
            dev, art = development(inst, grid, filters, n_trials, s, fz)
            # the development part of every result ends before the holdout
            if args.stage == "final":
                dev_end = pd.Timestamp(hold) - pd.Timedelta(days=1)
                inst_dev = Instrument.__new__(Instrument)
                inst_dev.__dict__.update(inst.__dict__)
                # recompute development statistics on the development rows only
                g = inst.g
                cut = g.days <= dev_end
                inst_dev.g = orb.Grid(days=g.days[cut], step=g.step, Op=g.Op[cut],
                                      H=g.H[cut], L=g.L[cut], C=g.C[cut], V=g.V[cut],
                                      n_expected=g.n_expected[cut], valid=g.valid[cut],
                                      skip_reason=g.skip_reason[cut], feats=g.feats[cut])
                inst_dev.days = inst_dev.g.days
                dev, art_dev = development(inst_dev, grid, filters, n_trials, s, fz)
                ho, ser = holdout_eval(inst, dev, art, grid, hold, s, paper)
                sec["holdout"] = ho
                for k, v in ser.items():
                    all_series[f"{tk}_{k}"] = v
            else:
                for k, v in art["paths"].items():
                    all_series[f"{tk}_oos_{k[0]}_{k[1]}"] = v
            sec["development"] = dev
            doc["instruments"][tk] = sec
            # trial statistics over the development period only (never the holdout)
            tr = (art_dev if args.stage == "final" else art)["trials"].assign(ticker=tk)
            trials_rows.append(tr)
            meta_inst[tk] = {"sessions": int(len(inst.days)),
                             "first": str(inst.days[0].date()),
                             "last": str(inst.days[-1].date()),
                             "bar_minutes": inst.g.step,
                             "skipped_days": sec["skipped_days"]["count"]}
            if tk != tickers[0]:   # robustness: the primary instrument's chosen set as is
                prim = doc["instruments"][tickers[0]]["development"]["chosen"]
                lgp = inst.sim({**prim, **((fz or {}).get("filters") or {})})
                sec["primary_chosen_applied"] = {
                    "params": prim,
                    **{f"{sz}_{cn}": series_stats(
                        returns_from_log(lgp, sz, m).loc[:pd.Timestamp(hold)
                                                         - pd.Timedelta(days=1)], True, s)
                       for sz in SIZINGS for cn, m in COSTS.items()}}
                if args.stage == "final":
                    for sz in SIZINGS:
                        sec["primary_chosen_applied"][f"holdout_{sz}_base"] = series_stats(
                            returns_from_log(lgp, sz, 1.0).loc[hold:], True, s)
        d = out_root / (args.record_id or sid)
        d.mkdir(parents=True, exist_ok=True)
        (d / "validation.json").write_text(json.dumps(validation.json_safe(doc), indent=1))
        pd.concat(trials_rows).to_csv(d / "trials.csv", index=False, float_format="%.6g")
        ser = pd.DataFrame(all_series).sort_index()
        ser.index.name = "date"
        ser.to_csv(d / "series.csv", float_format="%.6g")
        meta = {
            "strategy_id": sid, "family": "opening", "stage": args.stage,
            "data_source": ("local store: Alpaca SIP 1-minute bars (split-adjusted, regular "
                            "session)" if st["params"]["market"] == "US" else
                            "local store: Dukascopy Germany 40 CFD 1-minute bid quotes"),
            "instruments": meta_inst, "holdout_start": hold,
            "holdout_read": args.stage == "final",
            "cost_model": {"scenario": args.cost_scenario, "per_side": base["costs"],
                           "units": "dollars per share" if st["params"]["market"] == "US"
                           else "index points",
                           "levels": COSTS,
                           "paper_costs": (loc.get("paper") or {}).get("costs")},
            "sizing": {"unit": "one unlevered position, notional = equity",
                       "risk": f"{base.get('risk_pct', 0.01):.0%} of equity to the stop, "
                               f"max {base.get('max_leverage', 4)}x"},
            "validation_settings": {k: s[k] for k in validation.DEFAULTS},
            "grid": grid, "filters": filters, "n_trials_counted": n_trials,
            "base_params": base, "git_commit": _sha(),
            "run_date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "runtime_seconds": round(time.time() - t_all, 1),
            "known_biases": orb.KNOWN_BIASES,
            "command": " ".join(["scripts/orb_research.py", *(argv or sys.argv[1:])]),
        }
        (d / "meta.json").write_text(json.dumps(validation.json_safe(meta), indent=1))
        log.info("%s -> %s", sid, d)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
