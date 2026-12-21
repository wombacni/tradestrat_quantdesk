#!/usr/bin/env python
"""Realism rerun (docs/WORKPLAN.md, docs/RESULTS.md "Execution lag"): the six paper-book records
at lag 1, with the FROZEN parameters of the 14 Dec records and no re-tuning.

    QUANTDESK_STORE=data/store python scripts/realism_lag1.py [--only mom_rot_ndx100,...]

Lag 1: the signal uses data through the close of t-1, the order is filled at the close of t (it
must be in by 15:50 ET), the position earns from t+1. Lag 0 (signal and fill at the same close)
is run beside it as a labelled, non-implementable upper bound, on the same frozen parameters and
the same days, so the two columns differ in nothing but the lag.

Per record the output is ``history/snapshots/local-2026-12-21-lag1/<id>/`` (docs/RESULTS.md):
``summary.json``, ``returns.csv`` (same dates and oos/holdout flags as the 14 Dec record),
``meta.json``, ``costs.json``; plus ``lag_comparison.json`` (lag 0 against lag 1, headline and
holdout) and, for meanrev_etf_opt, ``intraday_1540.json`` / ``returns_1540.csv``. Results only.

Headline = days with oos = 1 and holdout = 0 of the 14 Dec record, holdout = holdout = 1 days.
The 14 Dec headline is a walk-forward path (parameters re-chosen per fold); here the frozen
parameters run through every day, so "lag 0" differs slightly from the old record; the old
record's numbers are shown too. Nothing here re-selects a parameter.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

import research_meanrev as rm  # noqa: E402
import research_meanrev_ext as ext  # noqa: E402
import research_momentum_rotation as RM  # noqa: E402

from quantdesk import portfolio as pf  # noqa: E402
from quantdesk import store  # noqa: E402
from quantdesk import validation as V  # noqa: E402
from quantdesk.report import read_record, write_record  # noqa: E402
from quantdesk.strategies import meanrev_index as mi  # noqa: E402
from quantdesk.strategies import momentum_rotation as MR  # noqa: E402

OLD = ROOT / "history" / "snapshots" / "local-2026-12-14"
RUN = "local-2026-12-21-lag1"
RUN_DATE = "2026-12-21"
OUT = ROOT / "history" / "snapshots" / RUN
CFG = yaml.safe_load((ROOT / "config" / "research" / "momentum_rotation.yaml").read_text())
MOM = ["mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf"]
TD = 252
N_BOOT = 2000
FROZEN_MEANREV = {"ibs_entry": 0.15, "exit": "ibs_gt_0.5", "regime": "none"}
CUTOFF_MIN = 15 * 60 + 40   # 15:40 ET, minutes since midnight


def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "unknown"


# ----------------------------------------------------------------------------- statistics
def stats(r: pd.Series, bench: pd.Series | None = None, trial_sh=None, n_trials=None,
          dsr_on_excess: bool = False) -> dict:
    r = r.dropna()
    ci = V.sharpe_ci(r, n_boot=N_BOOT, seed=0)
    out = {"n": int(len(r)), "cagr": RM.cagr(r), "sharpe": ci["sharpe"], "sharpe_lo": ci["lo"],
           "sharpe_hi": ci["hi"], "max_dd": RM.max_dd(r), "vol": float(r.std() * np.sqrt(TD))}
    series = r
    if bench is not None:
        b = bench.reindex(r.index).fillna(0.0)
        ex = r - b
        c2 = V.sharpe_ci(ex, n_boot=N_BOOT, seed=0)
        out.update(ir=c2["sharpe"], ir_lo=c2["lo"], ir_hi=c2["hi"], bench_cagr=RM.cagr(b),
                   bench_sharpe=RM.sharpe(b), bench_max_dd=RM.max_dd(b))
        if dsr_on_excess:
            series = ex
    out["dsr"] = (V.deflated_sharpe(series, trial_sh, n_trials=n_trials)
                  if n_trials else None)
    return out


def masks(old: pd.DataFrame) -> tuple[pd.Series, pd.Series]:
    head = (old["oos"] == 1) & (old["holdout"] == 0)
    hold = old["holdout"] == 1
    return head, hold


def trial_sharpes(rid: str, ir_col: bool) -> list[float]:
    d = OLD / rid
    out = []
    sens = d / "sensitivity.json"
    if sens.exists():
        out += [x["is"] for x in json.loads(sens.read_text())["rows"] if x.get("is") is not None]
    dt = d / "design_trials.csv"
    if dt.exists() and ir_col:
        out += pd.read_csv(dt)["is_ir"].dropna().tolist()
    return out


def verdict_ir(point, lo, double, dsr, ew_point, strat_sharpe):
    return RM.verdict_for(point, lo, None, double, dsr, ew_point, strat_sharpe)


def verdict_sharpe(h: dict, double_sharpe, dsr):
    if h["sharpe"] <= 0:
        return "loses", "Net Sharpe is not positive."
    if h["sharpe_lo"] > 0 and (double_sharpe or 0) > 0 and (dsr or 0) >= 0.95:
        return "pass", "Sharpe interval above zero, survives double cost, deflated Sharpe >= 0.95."
    if h["sharpe_lo"] > 0:
        return "inconclusive", "Sharpe interval above zero but a further check fails."
    return "no_edge", "Sharpe is positive but its 95% interval includes zero."


_CACHE: dict = {}


# ------------------------------------------------------------------------------- momentum
def run_momentum(sid: str) -> dict:
    spec = CFG["strategies"][sid]
    old_meta = json.loads((OLD / sid / "meta.json").read_text())
    old_sum = json.loads((OLD / sid / "summary.json").read_text())
    old = read_record(OLD / sid)["returns"]
    params = {**old_meta["design_answers"], **old_meta["frozen_params"]}
    print(f"\n== {sid}: frozen {old_meta['frozen_params']} ==", flush=True)
    data = RM.Data(spec, CFG, None)
    run = RM.Runner(data, CFG)
    bench = data.bench[spec["benchmark"]]
    ew = data.ew
    idx = old.index
    head, hold = masks(old)
    trials = trial_sharpes(sid, True)
    n_trials = int(old_sum["n_trials"])
    res, series = {}, {}
    for lag in (0, 1):
        p = {**params, "lag": lag}
        sim = run.sim(p).reindex(idx)
        net = MR.net_returns(sim, CFG["cost_bps"])
        net2 = MR.net_returns(sim, 2 * CFG["cost_bps"])
        series[lag] = {"net": net, "net2": net2, "sim": sim}
        row = {}
        for nm, m in (("headline", head), ("holdout", hold)):
            r = net[m]
            s = stats(r, bench, trials, n_trials, dsr_on_excess=True)
            s["ir_double_cost"] = V.annual_sharpe(net2[m] - bench.reindex(r.index))
            s["ir_ew"] = RM.info_ratio(r, ew.reindex(r.index))
            s["turnover_py"] = float(sim["turnover"][m].mean() * TD)
            row[nm] = s
        res[f"lag{lag}"] = row
    # sanity: the frozen lag-0 holdout equals the 14 Dec holdout (same frozen parameters)
    h0 = res["lag0"]["holdout"]
    old_h = json.loads((OLD / sid / "meta.json").read_text())["holdout"]
    print(f"  lag0 holdout Sharpe {h0['sharpe']:.4f} (14 Dec record {old_h['sharpe']:.4f})",
          flush=True)
    res["record_14dec"] = {
        "headline": stats(old["ret"][head], bench, trials, n_trials, dsr_on_excess=True),
        "holdout": {"sharpe": old_h["sharpe"], "cagr": old_h["cagr"], "max_dd": old_h["max_dd"],
                    "ir": old_h["ir"]},
    }
    head_, _ = masks(old)
    _CACHE[sid] = {f"series{k}": series[k]["net"] for k in (0, 1)}
    _CACHE[sid].update({f"series{k}_2x": series[k]["net2"] for k in (0, 1)})
    _CACHE[sid]["lag1_headline_sharpe"] = RM.sharpe(series[1]["net"][head_])
    s1 = series[1]
    write_lag1_record(sid, spec, old, old_sum, old_meta, s1, res, bench, ew, "information_ratio",
                      params, n_trials, data)
    return res


def returns_table(old: pd.DataFrame, s1: dict, ew: pd.Series | None) -> pd.DataFrame:
    sim = s1["sim"]
    out = pd.DataFrame({"ret": s1["net"], "oos": old["oos"].astype(int),
                        "holdout": old["holdout"].astype(int), "exposure": sim["exposure"],
                        "ret_2x": s1["net2"], "ret_gross": sim["gross"], "n_pos": sim["n_pos"]})
    if ew is not None:
        out["bench_ew"] = ew.reindex(out.index).fillna(0.0)
    return out


def write_lag1_record(sid, spec, old, old_sum, old_meta, s1, res, bench, ew, metric, params,
                      n_trials, data) -> None:
    head, hold = masks(old)
    h1, ho1 = res["lag1"]["headline"], res["lag1"]["holdout"]
    h0 = res["lag0"]["headline"]
    vd, vtext = verdict_ir(h1["ir"], h1["ir_lo"], h1["ir_double_cost"], h1["dsr"], h1["ir_ew"],
                           h1["sharpe"])
    vtext += (" Lag 1: signal on data through t-1, filled at the close of t (frozen parameters; "
              f"lag 0 on the same days: IR {h0['ir']:+.2f}).")
    table = returns_table(old, s1, ew)
    idx = old.index
    summary = {
        "id": sid, "name": old_sum["name"] + " (lag 1)", "family": old_sum.get("family"),
        "verdict": vd, "verdict_text": vtext, "metric": metric,
        "benchmark": spec["benchmark"], "benchmarks": old_sum.get("benchmarks", []),
        "point": h1["ir"], "lo": h1["ir_lo"], "hi": h1["ir_hi"],
        "double_cost": h1["ir_double_cost"],
        "deflated_sharpe": h1["dsr"], "n_trials": n_trials,
        "period": [str(idx[head.to_numpy()][0].date()), str(idx[head.to_numpy()][-1].date())],
        "source": old_sum.get("source"), "run_date": RUN_DATE, "universe": old_sum.get("universe"),
        "stage": "research", "lag": 1,
        "holdout": {"period": [str(idx[hold.to_numpy()][0].date()),
                               str(idx[hold.to_numpy()][-1].date())],
                    "point": ho1["ir"], "lo": ho1["ir_lo"], "hi": ho1["ir_hi"], "read_count": 2},
        "caveats": ["LAG 1: signal on data through the close of t-1, filled at the close of t; "
                    "frozen parameters of the 14 Dec record, no re-tuning, the walk-forward path "
                    "is replaced by the frozen parameters on every day",
                    "Holdout read a second time (lag 1 rerun of the same frozen parameters)",
                    *old_sum.get("caveats", [])],
    }
    meta = {
        "strategy_id": sid, "family": old_sum.get("family"), "run_date": RUN_DATE,
        "git_sha": git_sha(), "lag": 1,
        "command": f"python scripts/realism_lag1.py --only {sid}",
        "data_source": old_meta.get("data_source"), "universe": old_meta.get("universe"),
        "universe_rule": old_meta.get("universe_rule"),
        "execution": "LAG 1: the signal uses data through the close of t-1, the trade is filled "
                     "at the close of t (market-on-close order, in by 15:50 ET), earns from t+1",
        "costs": old_meta.get("costs"), "idle_cash": old_meta.get("idle_cash"),
        "frozen_params": old_meta.get("frozen_params"), "composed_params": params,
        "returns_csv": "ret = frozen parameters, lag 1, on every day; oos and holdout flags "
                       "copied from the 14 Dec record (history/snapshots/local-2026-12-14/"
                       f"{sid}); headline = oos 1 and holdout 0",
        "lag_comparison": {"lag0": res["lag0"], "lag1": res["lag1"],
                           "record_14dec_walk_forward": res["record_14dec"]},
        "known_biases": old_meta.get("known_biases", []),
    }
    costs = []
    for bps in (0, 5, 10, 20, 40):
        net = MR.net_returns(s1["sim"], bps)[head]
        costs.append({"bps_per_side": float(bps), "sharpe": RM.sharpe(net), "cagr": RM.cagr(net)})
    write_record(OUT / sid, summary, table, V.json_safe(meta), costs=costs)
    (OUT / sid / "lag_comparison.json").write_text(
        json.dumps(V.json_safe({"lag0": res["lag0"], "lag1": res["lag1"],
                                "record_14dec": res["record_14dec"]}), indent=1) + "\n")
    print(f"  written {OUT / sid} (verdict {vd})", flush=True)


# ------------------------------------------------------------------------------- meanrev
def intraday_frames(cols: list[str], index: pd.DatetimeIndex) -> dict:
    """Price at 15:40 ET, high and low of the day up to 15:40, from the 1-minute bars (adjusted
    like the daily bars); early-close days use 20 minutes before the close. A day whose last bar
    before the cutoff is more than 2 minutes early is NaN (data hole)."""
    raw = store.read_daily(cols, start="2015-01-01", fields=("close", "close_raw"))
    px, hi, lo = {}, {}, {}
    for t in cols:
        b = store.read_intraday_1min(t, start="2016-01-01")
        day = b.index.normalize()
        minute = b.index.hour * 60 + b.index.minute
        end = pd.Series(minute, index=b.index).groupby(day).transform("max") + 1
        cut = np.minimum(CUTOFF_MIN, end - 20)
        pre = b[minute < cut.to_numpy()]
        pday = pre.index.normalize()
        pmin = pre.index.hour * 60 + pre.index.minute
        pcut = cut[minute < cut.to_numpy()]
        last_min = pd.Series(pmin, index=pre.index).groupby(pday).max()
        cutd = pcut.groupby(pday).first()
        ok = (cutd - last_min) <= 2
        g = pre.groupby(pday)
        f = (raw["close"][t] / raw["close_raw"][t])
        for store_d, val in ((px, g["close"].last()), (hi, g["high"].max()), (lo, g["low"].min())):
            v = (val * f.reindex(val.index)).where(ok.reindex(val.index))
            store_d[t] = v
    return {k: pd.DataFrame(v).reindex(index) for k, v in (("px", px), ("hi", hi), ("lo", lo))}


def run_meanrev() -> dict:
    sid = "meanrev_etf_opt"
    old_sum = json.loads((OLD / sid / "summary.json").read_text())
    old_meta = json.loads((OLD / sid / "meta.json").read_text())
    old = read_record(OLD / sid)["returns"]
    head, hold = masks(old)
    print(f"\n== {sid}: frozen {FROZEN_MEANREV} ==", flush=True)
    d = ext.load(ext.ORIG)
    G = ext.gates(d)
    rets = d["rets"][ext.ORIG]
    costs = pd.Series(ext.ORIG_COSTS, dtype=float)[ext.ORIG]
    spy = d["rets"]["SPY"]
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)
    ext.LAG = 0
    pos0 = ext.combo_positions(d, ext.ORIG, FROZEN_MEANREV, G)
    W0 = ext.slot_weights(pos0)
    W1 = W0.shift(1).fillna(0.0)
    idx = old.index
    trials = trial_sharpes(sid, False)
    n_trials = int(old_sum["n_trials"])
    res, bt = {}, {}
    for lag, W in ((0, W0), (1, W1)):
        b1, b2 = rm.backtest(W, rets, costs), rm.backtest(W, rets, costs * 2)
        bt[lag] = (b1, b2, W)
        row = {}
        for nm, m in (("headline", head), ("holdout", hold)):
            ix = idx[m.to_numpy()]
            s = stats(b1["net"].reindex(ix), spy, trials, n_trials)
            s["sharpe_double_cost"] = RM.sharpe(b2["net"].reindex(ix))
            s["turnover_py"] = float(b1["turnover"].reindex(ix).mean() * TD)
            row[nm] = s
        res[f"lag{lag}"] = row
    old_h = old_sum["holdout"]
    print(f"  lag0 frozen holdout Sharpe {res['lag0']['holdout']['sharpe']:.4f} "
          f"(14 Dec fixed plateau choice {old_h['fixed_plateau_choice_sharpe']:.4f})", flush=True)
    res["record_14dec"] = {"headline": stats(old["ret"][head], spy, trials, n_trials),
                           "holdout": {"sharpe": old_h["point"], "lo": old_h["lo"],
                                       "hi": old_h["hi"]}}

    # ---- the 15:40 ET intraday variant on SPY and QQQ from 2016 (the live paper book's rule)
    cols = ["SPY", "QQQ"]
    iday = intraday_frames(cols, d["close"].index)
    ph = d["high"][cols].shift(1)
    valid = iday["px"].notna() & iday["hi"].notna() & iday["lo"].notna()
    pl = mi.ibs_positions(iday["px"], iday["hi"], iday["lo"], ph, FROZEN_MEANREV["ibs_entry"],
                          FROZEN_MEANREV["exit"], None, valid) * 0.25
    s16 = slice(pd.Timestamp("2016-01-04"), None)
    cr = d["close"][cols].pct_change(fill_method=None)
    c2 = costs[cols]
    variants = {"lag0_same_close": pos0[cols] * 0.25, "lag1_daily": (pos0[cols] * 0.25).shift(1),
                "intraday_1540": pl}
    iv = {}
    dev_end, ho0 = pd.Timestamp("2021-12-31"), pd.Timestamp("2022-01-01")
    iret = {}
    for nm, W in variants.items():
        W = W.fillna(0.0).loc[s16]
        b = rm.backtest(W, cr.loc[s16], c2)
        bb = rm.backtest(W, cr.loc[s16], c2 * 2)
        iret[nm] = (b["net"], bb["net"], b)
        iv[nm] = {}
        for wn, ix in (("dev_2016_2021", b["net"].index[b["net"].index <= dev_end]),
                       ("holdout_2022_on", b["net"].index[b["net"].index >= ho0])):
            s = stats(b["net"].loc[ix], spy, None, None)
            s["sharpe_double_cost"] = RM.sharpe(bb["net"].loc[ix])
            s["turnover_py"] = float(b["turnover"].loc[ix].mean() * TD)
            s["exposure"] = float(b["exposure"].loc[ix].mean())
            iv[nm][wn] = s
    agree = float(((pl.loc[s16] > 0) == (variants["lag0_same_close"].loc[s16] > 0))
                  .where(valid.loc[s16]).stack().mean())
    iv["position_agreement_1540_vs_close"] = agree
    iv["days_with_1540_data"] = int(valid.loc[s16].all(axis=1).sum())
    print(f"  intraday: agreement with close-based position {agree:.3f}", flush=True)
    res["intraday_spy_qqq"] = iv

    # ---- lag-1 record (daily, four ETFs, frozen)
    b1, b2, W = bt[1]
    table = pd.DataFrame({
        "ret": b1["net"].reindex(idx), "oos": old["oos"].astype(int),
        "holdout": old["holdout"].astype(int), "exposure": b1["exposure"].reindex(idx),
        "ret_2x": b2["net"].reindex(idx), "ret_gross": b1["gross"].reindex(idx),
        "n_pos": (W.shift(1).fillna(0.0) != 0).sum(axis=1).reindex(idx),
        "bench_ew": ew.reindex(idx)})
    h1, ho1 = res["lag1"]["headline"], res["lag1"]["holdout"]
    vd, vtext = verdict_sharpe(h1, h1["sharpe_double_cost"], h1["dsr"])
    vtext += (" Lag 1 (IBS of the previous day's bar, filled at the close of t; frozen "
              f"IBS < 0.15 / exit above 0.5); lag 0 on the same days: Sharpe "
              f"{res['lag0']['headline']['sharpe']:.2f}.")
    summary = {
        "id": sid, "name": old_sum["name"] + " (lag 1)", "family": "mean_reversion",
        "parent": "meanrev_index_etf", "stage": "research", "verdict": vd, "verdict_text": vtext,
        "metric": "sharpe", "benchmark": "SPY", "universe": old_sum["universe"],
        "point": h1["sharpe"], "lo": h1["sharpe_lo"], "hi": h1["sharpe_hi"],
        "double_cost": h1["sharpe_double_cost"], "deflated_sharpe": h1["dsr"],
        "n_trials": n_trials, "run_date": RUN_DATE, "lag": 1, "period": [
            str(idx[head.to_numpy()][0].date()), str(idx[head.to_numpy()][-1].date())],
        "holdout": {"period": [str(idx[hold.to_numpy()][0].date()),
                               str(idx[hold.to_numpy()][-1].date())],
                    "point": ho1["sharpe"], "lo": ho1["sharpe_lo"], "hi": ho1["sharpe_hi"],
                    "read_count": 2},
        "source": "Local store, Yahoo daily bars; 1-minute SPY/QQQ for the 15:40 variant",
        "caveats": ["LAG 1: IBS of the previous day's bar, filled at the close of t; frozen "
                    "parameters, no re-tuning; the walk-forward path is replaced by the frozen "
                    "choice on every day", "Holdout read a second time",
                    "The rule's own information (the day's close) is what carries the edge; see "
                    "intraday_1540.json for the variant that trades the live way",
                    *old_sum.get("caveats", [])],
    }
    meta = {
        "source": old_meta["source"], "run_date": RUN_DATE, "git_sha": git_sha(), "lag": 1,
        "command": "python scripts/realism_lag1.py --only meanrev_etf_opt",
        "universe": ext.ORIG, "costs_bps_per_side": costs.to_dict(), "cost_levels": [1, 2],
        "cash": old_meta["cash"], "frozen_params": FROZEN_MEANREV,
        "execution": "LAG 1: position at the close of t from the IBS of day t-1's bar; the "
                     "same-close version (lag 0) uses today's high, low and close and cannot "
                     "be traded; see intraday_1540.json",
        "returns_csv": "ret = frozen parameters, lag 1, no interest on idle cash; oos/holdout "
                       "flags copied from the 14 Dec record",
        "lag_comparison": {"lag0": res["lag0"], "lag1": res["lag1"],
                           "record_14dec_walk_forward": res["record_14dec"]},
        "known_biases": old_meta.get("known_biases", []),
    }
    costs_out = []
    for bps in (0, 2, 4, 8, 13):
        b = rm.backtest(W, rets, pd.Series(float(bps), index=W.columns))
        nb = b["net"].reindex(idx)[head]
        costs_out.append({"bps_per_side": float(bps), "sharpe": RM.sharpe(nb),
                          "cagr": RM.cagr(nb),
                          "note": "uniform cost on every ETF"})
    write_record(OUT / sid, summary, table, V.json_safe(meta), costs=costs_out)
    (OUT / sid / "lag_comparison.json").write_text(json.dumps(V.json_safe(
        {"lag0": res["lag0"], "lag1": res["lag1"], "record_14dec": res["record_14dec"]}),
        indent=1) + "\n")
    (OUT / sid / "intraday_1540.json").write_text(json.dumps(V.json_safe({
        "note": "SPY and QQQ only (slot 0.25 each), 2016-01-04 on: IBS from the 1-minute bars "
                "up to 15:40 ET (high and low of the day so far, last price at 15:40), order "
                "filled at the official close; compared with the same two ETFs at lag 0 "
                "(same-close) and lag 1 (daily)", **iv}), indent=1) + "\n")
    out = pd.DataFrame({"ret": iret["intraday_1540"][0], "ret_lag0": iret["lag0_same_close"][0],
                        "ret_lag1": iret["lag1_daily"][0]})
    out.index = out.index.strftime("%Y-%m-%d")
    out.to_csv(OUT / sid / "returns_1540.csv", index_label="date", float_format="%.8g")
    print(f"  written {OUT / sid} (verdict {vd})", flush=True)
    res["_lag1_returns"] = (b1["net"].reindex(idx), b2["net"].reindex(idx))
    return res


# ------------------------------------------------------------------------------ portfolio
def run_portfolio(parts: dict) -> dict:
    """P3 (inverse volatility of mom_ndx, mom_sp, etf_rev), the same code as
    scripts/research_portfolio.py (quantdesk.portfolio), on the lag-1 and the lag-0 frozen
    component paths; the oos flags are those of the 14 Dec components."""
    sid = "portfolio_core"
    old_sum = json.loads((OLD / sid / "summary.json").read_text())
    old_meta = json.loads((OLD / sid / "meta.json").read_text())
    old_ret = read_record(OLD / sid)["returns"]
    comp = {"mom_ndx": "mom_rot_ndx100", "mom_sp": "mom_rot_sp500", "etf_rev": "meanrev_etf_opt"}
    flags = {k: read_record(OLD / v)["returns"]["oos"] for k, v in comp.items()}
    px = store.read_daily(["SPY"], fields=["close"])["close"]["SPY"].pct_change().dropna()
    out, books = {}, {}
    for lag in (0, 1):
        rets = {k: parts[v][f"series{lag}"] for k, v in comp.items()}
        rets2 = {k: parts[v][f"series{lag}_2x"] for k, v in comp.items()}
        R = pf.component_matrix(rets, flags)
        R2 = pf.component_matrix(rets2, flags)
        t = pf.target_weights(R, "inverse_vol", list(comp))
        bk = pf.run_book(R, t, 5.0)
        bk2 = pf.run_book(R2, t, 10.0)
        books[lag] = (R, bk, bk2)
    # the windows are those of the 14 Dec book (a_start: first day with >= 3 components)
    a_start = old_ret.index[(old_ret["oos"] == 1).to_numpy()][0]
    dev_end, ho0 = pd.Timestamp("2021-12-31"), pd.Timestamp("2022-01-01")
    bench = px
    trials = []
    for lag in (0, 1):
        R, bk, bk2 = books[lag]
        act = bk["active"]
        row = {}
        for nm, (a, b) in (("headline", (a_start, dev_end)), ("holdout", (ho0, R.index[-1]))):
            sel = (R.index >= a) & (R.index <= b) & act.to_numpy()
            ix = R.index[sel]
            s = stats(bk["ret"].reindex(ix), bench, trials, 554)
            s["sharpe_double_cost"] = RM.sharpe(bk2["ret"].reindex(ix))
            s["ir_double_cost"] = V.annual_sharpe(bk2["ret"].reindex(ix) - bench.reindex(ix))
            s["dsr"] = None   # only the headline has a (component-trial based) deflated Sharpe
            row[nm] = s
        out[f"lag{lag}"] = row
    # trial Sharpes for the deflated Sharpe: the three schemes' scale is not recomputed; use the
    # component headline Sharpes of the lag-1 run and the same 554-trial count as 14 Dec
    comp_sh = [parts[v]["lag1_headline_sharpe"] for v in comp.values()]
    for lag in (0, 1):
        R, bk, _ = books[lag]
        a, b = a_start, dev_end
        ix = R.index[(R.index >= a) & (R.index <= b) & bk["active"].to_numpy()]
        out[f"lag{lag}"]["headline"]["dsr"] = V.deflated_sharpe(
            bk["ret"].reindex(ix), comp_sh + [out[f"lag{lag}"]["headline"]["sharpe"]],
            n_trials=554)
    old_head = (old_ret["oos"] == 1) & (old_ret["holdout"] == 0)
    out["record_14dec"] = {"headline": stats(old_ret["ret"][old_head], bench, None, None)}
    R, bk, bk2 = books[1]
    sel = R.index >= a_start
    table = pd.DataFrame({"ret": bk["ret"], "oos": sel.astype(int),
                          "holdout": (R.index >= ho0).astype(int),
                          "exposure": bk["weights"].abs().sum(axis=1), "ret_2x": bk2["ret"],
                          "n_pos": (bk["weights"] > 0).sum(axis=1)})
    first = bk["active"][bk["active"]].index[0]
    table = table.loc[first:]
    h1, ho1 = out["lag1"]["headline"], out["lag1"]["holdout"]
    if h1["ir"] <= 0:
        vd = "lags_benchmark"
    elif h1["ir_lo"] > 0:
        vd = "inconclusive"
    else:
        vd = "no_edge"
    vtext = (f"P3 inverse-volatility book of the three LAG-1 component paths (frozen parameters). "
             f"Headline {a_start.date()} to 2021-12-31: Sharpe {h1['sharpe']:.2f} "
             f"[{h1['sharpe_lo']:.2f}, {h1['sharpe_hi']:.2f}] against SPY "
             f"{h1['bench_sharpe']:.2f}; "
             f"IR vs SPY {h1['ir']:+.2f} [{h1['ir_lo']:+.2f}, {h1['ir_hi']:+.2f}]. Holdout 2022 "
             f"onward: Sharpe {ho1['sharpe']:.2f}. Lag 0 on the same days: Sharpe "
             f"{out['lag0']['headline']['sharpe']:.2f}.")
    summary = {
        "id": sid, "name": old_sum["name"] + " (lag 1)", "family": "portfolio",
        "stage": "research", "verdict": vd, "verdict_text": vtext, "metric": "sharpe",
        "benchmark": "SPY", "benchmarks": ["QQQ"], "universe": old_sum["universe"],
        "point": h1["sharpe"], "lo": h1["sharpe_lo"], "hi": h1["sharpe_hi"],
        "double_cost": h1["sharpe_double_cost"], "deflated_sharpe": h1["dsr"], "n_trials": 554,
        "period": [str(a_start.date()), str(dev_end.date())], "run_date": RUN_DATE, "lag": 1,
        "source": "Lag-1 component records in this run folder; SPY from the local store",
        "holdout": {"period": [str(ho0.date()), str(R.index[-1].date())], "point": ho1["sharpe"],
                    "lo": ho1["sharpe_lo"], "hi": ho1["sharpe_hi"], "read_count": 2,
                    "information_ratio": ho1["ir"], "ir_lo": ho1["ir_lo"], "ir_hi": ho1["ir_hi"]},
        "caveats": ["LAG 1 components (frozen parameters, no re-tuning); the components were "
                    "chosen after their results were seen, so the combination is optimistic",
                    "Components' walk-forward paths replaced by frozen-parameter paths; oos "
                    "flags of the 14 Dec records"],
    }
    meta = {"command": "python scripts/realism_lag1.py (portfolio_core)", "run_date": RUN_DATE,
            "git_sha": git_sha(), "lag": 1,
            "design": "config/research/portfolio.yaml, scheme P3, code quantdesk/portfolio.py "
                      "(same as scripts/research_portfolio.py) on the lag-1 component paths",
            "returns_source": "P3 unlevered, net of component costs and 5 bp per unit of weight "
                              "traded between components",
            "components": {k: {"record": f"{RUN}/{v}"} for k, v in comp.items()},
            "lag_comparison": {"lag0": out["lag0"], "lag1": out["lag1"]},
            "known_biases": old_meta.get("known_biases", [])}
    write_record(OUT / sid, summary, table, V.json_safe(meta))
    (OUT / sid / "lag_comparison.json").write_text(json.dumps(V.json_safe(out), indent=1) + "\n")
    print(f"  written {OUT / sid} (verdict {vd})", flush=True)
    return out


# ------------------------------------------------------------------------------------ main
def fmt(s: dict, ir: bool) -> str:
    base = (f"CAGR {s['cagr']:.1%}, Sharpe {s['sharpe']:.2f} [{s['sharpe_lo']:.2f}, "
            f"{s['sharpe_hi']:.2f}], maxDD {s['max_dd']:.0%}")
    if ir:
        base += f", IR {s['ir']:+.2f} [{s['ir_lo']:+.2f}, {s['ir_hi']:+.2f}]"
    base += f", DSR {s['dsr']:.2f}" if s.get("dsr") is not None else ""
    return base


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", default=None)
    args = ap.parse_args(argv)
    ids = args.only.split(",") if args.only else [*MOM, "meanrev_etf_opt", "portfolio_core"]
    allres, parts = {}, {}
    for sid in [i for i in ids if i in MOM]:
        allres[sid] = run_momentum(sid)
    if "meanrev_etf_opt" in ids or "portfolio_core" in ids:
        r = run_meanrev()
        allres["meanrev_etf_opt"] = {k: v for k, v in r.items() if k != "_lag1_returns"}
    if "portfolio_core" in ids:
        # components need their lag-0/lag-1 frozen paths: rebuild from records is not possible
        # for lag 0, so the runs above must have been part of this call
        for sid in ("mom_rot_ndx100", "mom_rot_sp500"):
            parts[sid] = _component_paths(sid)
        parts["meanrev_etf_opt"] = _meanrev_paths()
        allres["portfolio_core"] = run_portfolio(parts)
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "realism_summary.json").write_text(
        json.dumps(V.json_safe(allres), indent=1) + "\n")
    print("\n===== lag 0 (same close, not tradable) vs lag 1 =====")
    for sid, r in allres.items():
        for w in ("headline", "holdout"):
            for lag in (0, 1):
                x = r[f"lag{lag}"][w]
                print(f"{sid:18s} {w:8s} lag{lag}: {fmt(x, 'ir' in x)}")
    return 0


def _component_paths(sid: str) -> dict:
    """Frozen-parameter lag-0 and lag-1 net returns (1x and 2x cost) on the 14 Dec index."""
    if sid in _CACHE:
        return _CACHE[sid]
    spec = CFG["strategies"][sid]
    meta = json.loads((OLD / sid / "meta.json").read_text())
    old = read_record(OLD / sid)["returns"]
    params = {**meta["design_answers"], **meta["frozen_params"]}
    data = RM.Data(spec, CFG, None)
    run = RM.Runner(data, CFG)
    out = {}
    for lag in (0, 1):
        sim = run.sim({**params, "lag": lag}).reindex(old.index)
        out[f"series{lag}"] = MR.net_returns(sim, CFG["cost_bps"])
        out[f"series{lag}_2x"] = MR.net_returns(sim, 2 * CFG["cost_bps"])
    head, _ = masks(old)
    out["lag1_headline_sharpe"] = RM.sharpe(out["series1"][head])
    _CACHE[sid] = out
    return out


def _meanrev_paths() -> dict:
    sid = "meanrev_etf_opt"
    old = read_record(OLD / sid)["returns"]
    d = ext.load(ext.ORIG)
    G = ext.gates(d)
    rets = d["rets"][ext.ORIG]
    costs = pd.Series(ext.ORIG_COSTS, dtype=float)[ext.ORIG]
    ext.LAG = 0
    W0 = ext.slot_weights(ext.combo_positions(d, ext.ORIG, FROZEN_MEANREV, G))
    out = {}
    for lag, W in ((0, W0), (1, W0.shift(1).fillna(0.0))):
        out[f"series{lag}"] = rm.backtest(W, rets, costs)["net"].reindex(old.index)
        out[f"series{lag}_2x"] = rm.backtest(W, rets, costs * 2)["net"].reindex(old.index)
    head, _ = masks(old)
    out["lag1_headline_sharpe"] = RM.sharpe(out["series1"][head])
    return out


if __name__ == "__main__":
    raise SystemExit(main())
