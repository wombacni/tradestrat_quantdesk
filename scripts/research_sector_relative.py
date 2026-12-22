"""Sector-relative research (docs/research/sector-relative-plan.md, amended 21 Dec: lag 1).

    python scripts/research_sector_relative.py dev b2 b1 a1      # development phase, one or more
    python scripts/research_sector_relative.py holdout b2 b1 a1  # read the 2022+ holdout once

Rules are frozen in the plan and in ``config/research/sector_relative.yaml``. The dev phase uses
data to 2021-12-31 for every printed or written number, writes the contract files of
docs/RESULTS.md (without the holdout) and ``frozen.json``. The holdout phase reads ``frozen.json``
and appends the 2022+ rows once. Headline timing is lag 1 (signal on data to the close of t-1,
filled at the close of t); lag 0 is reported as a non-implementable upper bound.
Reuses the universe, floors, gap screen, cost and bootstrap code of ``research_meanrev.py``.
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import pickle
import sys
import tempfile
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import research_meanrev as rm  # noqa: E402

from quantdesk import store as st  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.strategies import residual_reversal as rr  # noqa: E402
from quantdesk.strategies import sector_relative as sr  # noqa: E402

log = logging.getLogger("research_sector_relative")
CFG = yaml.safe_load((ROOT / "config" / "research" / "sector_relative.yaml").read_text())
OUT = ROOT / "history" / "snapshots" / CFG["run"]
CACHE = Path(os.environ.get("SR_CACHE", Path(tempfile.gettempdir()) / "quantdesk_sr_cache"))
TD = 252
DEV_END = pd.Timestamp(CFG["dev_end"])
HOLD_START = pd.Timestamp(CFG["holdout_start"])
BASE = float(CFG["cost_bps"])
COST_LEVELS = [0.0, BASE, 2 * BASE, 4 * BASE]
RUN_COMMAND = "python scripts/research_sector_relative.py"
SIZE = {"b2": 6, "b1": 4, "a1": 4, "a2": 6, "a3": 3}


# ----------------------------------------------------------------------------- data
class Ctx:
    """Point-in-time panel (arrays), sector labels, gap flags and cached signals."""

    def __init__(self):
        t0 = time.time()
        CACHE.mkdir(parents=True, exist_ok=True)
        f = CACHE / "panel_traded_dollars.pkl"      # older caches hold another volume measure
        if f.exists():
            d = pickle.loads(f.read_bytes())
        else:
            rrp = {**rr.DEFAULTS, **next(s for s in yaml.safe_load(
                (ROOT / "config" / "strategies.yaml").read_text())["strategies"]
                if s["id"] == "resid_reversal_sp500")["params"]}
            close, open_, cols, elig, info = rm.b_data(rrp)
            fac = close[[c for c in [rrp["market"], *rrp["sector_etfs"]] if c in close.columns]]
            prep = rr.prepare(close[cols], fac, rrp, open_.reindex(columns=cols))
            vol = st.read_daily(cols, fields=("close", "close_raw", "volume"))
            dv = st.dollar_volume(vol["close"], vol["close_raw"], vol["volume"])
            dv = dv.reindex(index=close.index, columns=cols)
            dv = dv.rolling(60, min_periods=40).median().to_numpy()
            d = {"close": close, "cols": cols, "elig": elig, "info": info, "dv": dv,
                 "gap": prep["gap"], "choice": prep["choice"], "etf_secs": prep["sectors"],
                 "params": rrp}
            f.write_bytes(pickle.dumps(d))
        self.close_df, self.cols, self.elig = d["close"], d["cols"], d["elig"]
        self.info, self.dv, self.gap, self.choice = d["info"], d["dv"], d["gap"], d["choice"]
        self.etf_secs, self.rrp = d["etf_secs"], d["params"]
        self.idx = self.close_df.index
        self.mk = self.rrp["market"]
        C0 = self.close_df[self.cols].to_numpy(dtype=float)
        self.C = np.where(C0 > 0, C0, np.nan)
        self.spy = self.close_df[self.mk].to_numpy(dtype=float)
        self.T, self.N = self.C.shape
        uni = pd.read_csv(st.meta_dir() / "universe.csv").set_index("ticker")["sector"]
        names = sorted(s for s in uni.dropna().unique() if s != "Other")
        self.sector_names = names
        lab = np.array([names.index(uni.get(c)) if uni.get(c) in names else -1
                        for c in self.cols])
        self.labels = lab                                        # static (today's) labels
        self.labels_r2 = np.where(self.choice >= 0, self.choice, -1)   # R2-chosen ETF, dated
        px = self.close_df[[*self.cols, self.mk]]
        self.rets = px.where(px > 0).pct_change(fill_method=None)
        self.rets_cols = [*self.cols, self.mk]
        self.etfs = [e for e in self.etf_secs if e in self.close_df.columns]
        ex = self.close_df[self.etfs]
        self.E = ex.where(ex > 0).to_numpy(dtype=float)
        self.rets_all = pd.concat([self.rets, ex.where(ex > 0).pct_change(fill_method=None)],
                                  axis=1)
        self.etf_idx_static = np.array([
            self.etfs.index(sr.SECTOR_ETF[self.sector_names[g]])
            if g >= 0 and sr.SECTOR_ETF[self.sector_names[g]] in self.etfs else -1
            for g in lab])
        self.etf_idx_r2 = np.where(self.choice >= 0, self.choice, -1)
        self.rows = sr.month_end_rows(self.idx)
        self._panel: dict = {}
        self._sig: dict = {}
        log.info("ctx: %d names, %d days, %d labelled of %d (%.0fs)", self.N, self.T,
                 (lab >= 0).sum(), self.N, time.time() - t0)

    def labels_for(self, variant: str) -> np.ndarray:
        return self.labels if variant == "static" else self.labels_r2

    def panel(self, variant: str = "static") -> dict:
        if variant not in self._panel:
            self._panel[variant] = sr.sector_panel(
                self.C, self.elig, self.labels_for(variant), CFG["common"]["min_history"],
                CFG["common"]["min_sector"])
        return self._panel[variant]

    def b2_z(self, variant: str = "static") -> np.ndarray:
        key = ("b2z", variant)
        if key not in self._sig:
            pan = self.panel(variant)
            self._sig[key] = sr.b2_signal(self.C, pan["ok"], pan["base"],
                                          self.labels_for(variant), self.rows, {})
        return self._sig[key]


# ----------------------------------------------------------------------------- targets
def ext(tg: np.ndarray) -> np.ndarray:
    """Append the market (hedge) column of zeros."""
    return np.hstack([tg, np.zeros((len(tg), 1))])


def targets_for(c: Ctx, cand: str, p: dict, variant: str = "static"):
    """Target weights (rows x (N+1), last column = SPY hedge) at the month-end signal rows."""
    pan = c.panel(variant)
    lab = c.labels_for(variant)
    ok = pan["ok"]
    cm = CFG["common"]
    base = {"gap_screen": cm["gap_screen"]}
    if cand == "b2":
        tg = sr.b2_targets(c.b2_z(variant), ok, c.gap, c.rows, {**base, **p})
        return c.rows, ext(tg)
    if cand == "b1":
        tg = sr.b1_targets(c.C, ok, lab, c.gap, c.rows, {**base, **p})
        out = ext(tg)
        if p.get("hedge"):
            b = sr.basket_beta(c.C, c.spy, c.rows, tg, int(p["beta_window"]))
            out[:, -1] = -tg.sum(axis=1) * b
        return c.rows, out
    if cand == "a1":
        return c.rows, ext(sr.a1_targets(c.C, ok, lab, c.gap, c.rows, {**base, **p}))
    if cand == "a3":
        tr = sr.relative_vol_turnover(c.C, c.dv, ok, lab, c.rows, p["cond"])
        return c.rows, ext(sr.a1_targets(c.C, ok, lab, c.gap, c.rows, {**base, **p},
                                         tradable=tr))
    if cand == "base_a":
        return c.rows, ext(sr.baseline_reversal_targets(c.C, c.elig, pan["hist"], c.gap, c.rows,
                                                        {**base, **p}))
    if cand == "base_b":
        return c.rows, ext(sr.baseline_momentum_targets(c.C, c.elig, pan["hist"], c.gap, c.rows,
                                                        {**base, **p}))
    raise ValueError(cand)


def simulate(c: Ctx, W: np.ndarray, borrow: float, rets: pd.DataFrame | None = None) -> dict:
    """Backtest of a weight matrix (T x columns of ``rets``, default stocks + SPY) at every
    cost level; borrow on shorts. ``n_pos`` counts stock positions only."""
    rets = c.rets if rets is None else rets
    Wd = pd.DataFrame(W, index=c.idx, columns=rets.columns)
    out = {"net": {}, "borrow": borrow}
    for bp in COST_LEVELS:
        b = rm.backtest(Wd, rets, bp, borrow)
        out["net"][bp] = b["net"]
        if bp == BASE:
            out["gross"] = b["gross"] - b["borrow"]
            out["costs"], out["turnover"] = b["costs"], b["turnover"]
            out["exposure"] = b["exposure"]
            out["n_pos"] = (Wd.shift(1).fillna(0.0).iloc[:, :c.N].abs() > 1e-9).sum(axis=1)
            out["gross_exposure_held"] = b["exposure"]
            out["long"], out["short"] = b["long"], b["exposure"] - b["long"]
    stress = rm.backtest(Wd, rets, BASE, float(CFG["borrow_stress_bps_year"]))
    out["net_borrow_stress"] = stress["net"]
    return out


def run_combo(c: Ctx, cand: str, params: dict, lag: int, variant: str = "static") -> dict:
    if cand == "a2":
        return run_a2(c, params, lag, variant)
    rows, tg = targets_for(c, cand, params, variant)
    Cx = np.hstack([c.C, c.spy.reshape(-1, 1)])
    W = sr.hold_weights(Cx, rows, tg, lag)
    return simulate(c, W, float(CFG["borrow_bps_year"]))


def run_a2(c: Ctx, params: dict, lag: int, variant: str) -> dict:
    pan = c.panel(variant)
    lab = c.labels_for(variant)
    key = ("a2", variant)
    if key not in c._sig:
        c._sig[key] = sr.a2_signals(c.C, pan["ok"], lab, params)
    z, crash = c._sig[key]
    eidx = c.etf_idx_static if variant == "static" else c.etf_idx_r2
    gap = c.gap if CFG["common"]["gap_screen"] else np.zeros_like(c.gap)
    Wa = sr.a2_simulate(c.C, c.E, z, crash, gap, pan["ok"], eidx, params, lag)
    W = np.hstack([Wa[:, :c.N], np.zeros((c.T, 1)), Wa[:, c.N:]])
    return simulate(c, W, float(CFG["borrow_bps_year"]), c.rets_all)


def combos_of(grid: dict) -> list[dict]:
    keys = list(grid)
    out = [{}]
    for k in keys:
        out = [{**o, k: v} for o in out for v in grid[k]]
    return out


# ----------------------------------------------------------------------------- stats
def sl(x, a, b):
    return x.loc[pd.Timestamp(a):pd.Timestamp(b)]


def stitch(folds: pd.DataFrame, mats: dict[str, pd.Series | pd.DataFrame], key=None) -> pd.Series:
    """Concatenate, per fold, the chosen combination's series from ``mats`` (key -> Series)."""
    parts = [mats[va.combo_key(f.params)].loc[f.test_start:f.test_end]
             for f in folds.itertuples()]
    return pd.concat(parts)


def pick(series_by_key: dict, **kw):
    return series_by_key


def metrics_block(r: pd.Series) -> dict:
    r = r.dropna()
    return {"sharpe": rm.sharpe(r), "cagr": rm.cagr(r), "max_dd": rm.max_dd(r),
            "n_days": int(len(r))}


def verdict_for(point, lo, hi, dsr30, all_pass, sh_bench):
    if point is None or point <= 0:
        return "loses"
    if lo is not None and lo > 0 and all_pass:
        return "pass"
    if sh_bench is not None and point < sh_bench:
        return "lags_benchmark"
    if lo is not None and lo > 0:
        return "inconclusive"
    return "no_edge"


def bench_ew(c: Ctx) -> pd.Series:
    """Daily return of the equal-weight holding of the point-in-time universe (eligibility at
    the previous close), a basket that reveals no single price."""
    r = c.rets[c.cols].to_numpy()
    e = np.vstack([np.zeros((1, c.N), dtype=bool), c.elig[:-1]]) & np.isfinite(r)
    with np.errstate(invalid="ignore"):
        m = np.where(e, r, 0.0).sum(axis=1) / np.maximum(e.sum(axis=1), 1)
    return pd.Series(np.where(e.sum(axis=1) > 0, m, 0.0), index=c.idx)


def sector_ew(c: Ctx, variant: str = "static") -> pd.Series:
    """Sector-neutral equal weight of the universe (equal capital per active sector)."""
    pan = c.panel(variant)
    ok = np.vstack([np.zeros((1, c.N), dtype=bool), pan["ok"][:-1]])
    lab = c.labels_for(variant)
    r = c.rets[c.cols].to_numpy()
    out = np.zeros(c.T)
    for t in range(c.T):
        lt = sr.lab_at(lab, t)
        m = ok[t] & np.isfinite(r[t])
        vals = [r[t, m & (lt == g)].mean() for g in np.unique(lt[m]) if (m & (lt == g)).any()]
        out[t] = np.mean(vals) if vals else 0.0
    return pd.Series(out, index=c.idx)


def mom_rot_returns() -> pd.Series | None:
    p = ROOT / "history" / "snapshots" / "local-2026-12-14" / "mom_rot_sp500" / "returns.csv"
    if not p.exists():
        return None
    return pd.read_csv(p, index_col=0, parse_dates=True)["ret"]


# ----------------------------------------------------------------------------- dev phase
def dev(c: Ctx, cand: str) -> dict:
    t0 = time.time()
    spec = CFG["candidates"][cand]
    grid = spec["grid"]
    combos = [{**cb} for cb in combos_of(grid)]
    keys = [va.combo_key(cb) for cb in combos]
    vcfg = CFG["validation"]
    ms, de = CFG["matrix_start"], CFG["dev_end"]
    res = {1: {}, 0: {}}
    for lag in (1, 0):
        for cb, k in zip(combos, keys, strict=True):
            res[lag][k] = run_combo(c, cand, {**spec["fixed"], **cb}, lag)
        log.info("%s lag %d: %d combos simulated (%.0fs)", cand, lag, len(keys), time.time() - t0)

    def mat(lag, field, bp=None):
        if bp is None:
            return pd.DataFrame({k: res[lag][k][field] for k in keys})
        return pd.DataFrame({k: res[lag][k]["net"][bp] for k in keys})

    out = {}
    for lag in (1, 0):
        M = sl(mat(lag, "net", BASE), ms, de)
        G = sl(mat(lag, "exposure"), ms, de)
        wf = va.walk_forward(M, combos, grid=grid, train_years=vcfg["train_years"],
                             test_years=vcfg["test_years"], expanding=vcfg["expanding"],
                             embargo_days=vcfg["embargo_days"], selection=vcfg["selection"],
                             plateau_stat=vcfg["plateau_stat"],
                             switch_cost_bps=vcfg["switch_cost_bps"], gross=G)
        oos = wf.returns
        folds = wf.folds
        sw = stitch(folds, {k: M[k] for k in keys}) - oos         # switch cost paid (>= 0)
        # frozen design: plateau choice on the whole development period
        full_tr = va._col_sharpes(M.iloc[:-int(vcfg["embargo_days"])].to_numpy(), TD)
        fi, fscore = va.select(full_tr, combos, vcfg["selection"], grid, vcfg["plateau_stat"])
        best_i = int(np.argmax(full_tr))
        out[lag] = {"M": M, "G": G, "wf": wf, "oos": oos, "folds": folds, "switch": sw,
                    "frozen": combos[fi], "frozen_score": fscore, "frozen_i": fi,
                    "is_best": combos[best_i], "is_best_sharpe": float(full_tr[best_i]),
                    "train_sharpes": full_tr}
    o1, o0 = out[1], out[0]
    oos, folds = o1["oos"], o1["folds"]
    w0, w1 = oos.index[0], oos.index[-1]
    k_frozen = va.combo_key(o1["frozen"])

    # costs: stitched with the lag-1 fold choices, switch cost scaled with the level
    costs = []
    for bp in COST_LEVELS:
        m = pd.DataFrame({k: res[1][k]["net"][bp] for k in keys})
        s = stitch(folds, {k: sl(m[k], ms, de) for k in keys}) - o1["switch"] * (bp / BASE)
        costs.append({"bps_per_side": bp, "sharpe": rm.sharpe(s), "cagr": rm.cagr(s)})
    net1 = stitch(folds, {k: sl(res[1][k]["net"][BASE], ms, de) for k in keys}) - o1["switch"]
    net2 = stitch(folds, {k: sl(res[1][k]["net"][2 * BASE], ms, de) for k in keys}) \
        - o1["switch"] * 2
    gross = stitch(folds, {k: sl(res[1][k]["gross"], ms, de) for k in keys})
    expo = stitch(folds, {k: sl(res[1][k]["exposure"], ms, de) for k in keys})
    npos = stitch(folds, {k: sl(res[1][k]["n_pos"], ms, de) for k in keys})
    stress = stitch(folds, {k: sl(res[1][k]["net_borrow_stress"], ms, de) for k in keys}) \
        - o1["switch"]
    oos_chk = (net1 - oos).abs().max()
    assert oos_chk < 1e-9, oos_chk

    hd = rm.ci(oos)
    ci2 = rm.ci(net2)
    ex2020 = rm.sharpe(oos[oos.index.year != 2020])
    # trial sharpes: every grid combination's own path over the walk-forward window
    trial_sr = [rm.sharpe(sl(o1["M"][k], w0, w1)) for k in keys]
    dsr_own = va.deflated_sharpe(oos, trial_sr, n_trials=len(keys))
    dsr30 = va.deflated_sharpe(oos, trial_sr, n_trials=int(CFG["programme_trials"]))

    # frozen path for the since-2010 / full-period check
    fz = res[1][k_frozen]["net"][BASE]
    s2010 = rm.sharpe(sl(fz, "2010-01-01", de))
    sfull = rm.sharpe(sl(fz, CFG["series_start"], de))
    s0509 = rm.sharpe(sl(fz, "2005-01-01", "2009-12-31"))
    drop_ok = s2010 is not None and sfull is not None and (
        s2010 >= 0.7 * sfull if sfull > 0 else s2010 >= sfull)

    # benchmarks and baselines on the same window
    ew = bench_ew(c)
    spy_r = c.rets[c.mk]
    sec_ew = sector_ew(c)
    base_key = "base_a" if cand.startswith("a") else "base_b"
    bparams = CFG["baselines"]["a" if cand.startswith("a") else "b"]
    bres = run_combo(c, base_key, {k: v for k, v in bparams.items() if k != "name"}, 1)
    bnet = sl(bres["net"][BASE], w0, w1)
    pd_diff = rm.paired_sharpe_diff(oos, bnet)
    # label robustness (R2-chosen ETF labels) with the frozen parameters
    rob = run_combo(c, cand, {**spec["fixed"], **o1["frozen"]}, 1, variant="r2")
    rob_sh = rm.sharpe(sl(rob["net"][BASE], w0, w1))
    frz_sh = rm.sharpe(sl(fz, w0, w1))

    reg_spy = {**rm.nw_alpha(oos, sl(spy_r, w0, w1)), **rm.boot_alpha(oos, sl(spy_r, w0, w1))}
    mom = mom_rot_returns()
    reg_mom = {**rm.nw_alpha(oos, sl(mom, w0, w1))} if mom is not None and cand[0] == "b" else None

    # lag-0 upper bound
    oos0 = o0["oos"]
    ci0 = rm.ci(oos0)

    crit = {
        "sharpe_5bp_ge_0.5": {"value": hd["sharpe"], "pass": (hd["sharpe"] or -9) >= 0.5},
        "sharpe_10bp_gt_0": {"value": ci2["sharpe"], "pass": (ci2["sharpe"] or -9) > 0},
        "bootstrap_lo_gt_0": {"value": hd["lo"], "pass": (hd["lo"] or -9) > 0},
        "deflated_sharpe_30_ge_0.95": {"value": dsr30, "pass": (dsr30 or 0) >= 0.95},
        "sharpe_ex_2020_ge_0.3": {"value": ex2020, "pass": (ex2020 or -9) >= 0.3},
        "beats_baseline_ci_excludes_0": {"value": [pd_diff["diff"], pd_diff["lo"], pd_diff["hi"]],
                                         "pass": pd_diff["lo"] > 0},
        "since_2010_not_30pct_below_full": {"value": [s2010, sfull], "pass": bool(drop_ok)},
    }
    if reg_mom:
        crit["alpha_vs_mom_rot_sp500_t_gt_2"] = {
            "value": reg_mom.get("alpha_t_nw"), "pass": (reg_mom.get("alpha_t_nw") or -9) > 2.0}
    all_pass = all(v["pass"] for v in crit.values())
    sh_ew = rm.sharpe(sl(ew, w0, w1))
    sh_spy = rm.sharpe(sl(spy_r, w0, w1))
    # long-only candidates must also beat the buy-and-hold of their universe (SPY, equal weight)
    bench_sh = max(sh_ew, sh_spy) if cand[0] == "b" else None
    vd = verdict_for(hd["sharpe"], hd["lo"], hd["hi"], dsr30, all_pass, bench_sh)

    sens_rows = []
    for cb, k in zip(combos, keys, strict=True):
        mm = res[1][k]["net"][BASE]
        sens_rows.append({"params": cb, "is": rm.sharpe(sl(mm, "2010-01-01", de)),
                          "oos": rm.sharpe(sl(mm, w0, w1)), "cagr": rm.cagr(sl(mm, w0, w1)),
                          "max_dd": rm.max_dd(sl(mm, w0, w1)), "trades": None})
    validation = {
        "strategy_id": f"{cand}", "headline_lag": 1, "outcome": "PASS" if all_pass else "FAIL",
        "criteria_outcome": crit, "verdict": vd,
        "headline": {"oos_period": [w0, w1], "sharpe": hd, "sharpe_2x": ci2["sharpe"],
                     "sharpe_ex_2020": ex2020, "cagr": rm.cagr(oos), "max_dd": rm.max_dd(oos),
                     "exposure": float(expo.mean()), "n_pos": float(npos.mean()),
                     "net_5bp_by_year": {int(y): float(v) for y, v in
                                         oos.groupby(oos.index.year).sum().items()},
                     "sharpe_borrow_150bp": rm.sharpe(stress)},
        "deflated_sharpe_own_grid": dsr_own, "deflated_sharpe_30_trials": dsr30,
        "n_trials_grid": len(keys), "trial_sharpes": dict(zip(keys, trial_sr, strict=True)),
        "frozen": o1["frozen"], "is_best": o1["is_best"], "is_best_sharpe": o1["is_best_sharpe"],
        "frozen_dev_sharpe": float(o1["train_sharpes"][o1["frozen_i"]]),
        "walk_forward": o1["wf"].summary,
        "baseline": {"name": bparams["name"], "sharpe": rm.sharpe(bnet), "paired_diff": pd_diff},
        "benchmarks": {"spy": rm.sharpe(sl(spy_r, w0, w1)), "ew_universe": sh_ew,
                       "ew_sector_neutral": rm.sharpe(sl(sec_ew, w0, w1))},
        "alpha_vs_spy": reg_spy, "alpha_vs_mom_rot_sp500": reg_mom,
        "label_robustness": {"r2_labels_sharpe": rob_sh, "static_labels_sharpe": frz_sh},
        "sharpe_2005_2009_flagged": s0509, "sharpe_2010_2021": s2010,
        "sharpe_2001_2021": sfull,
        "lag0_upper_bound": {"oos_sharpe": ci0, "frozen": o0["frozen"],
                             "cagr": rm.cagr(oos0), "max_dd": rm.max_dd(oos0)},
        "costs": costs,
        "break_even": _break_even(res[1][k_frozen], w0, w1),
        "runtime_s": time.time() - t0,
    }
    # write the contract files (no holdout yet)
    n_bench = pd.concat([oos, sl(ew, w0, w1)], axis=1)
    ret = pd.DataFrame({"ret": oos, "oos": 1, "holdout": 0, "exposure": expo,
                        "ret_2x": net2, "ret_gross": gross, "n_pos": npos,
                        "bench_ew": sl(ew, w0, w1)}).loc[w0:w1]
    del n_bench
    d = OUT / spec_id(cand)
    d.mkdir(parents=True, exist_ok=True)
    ret.to_csv(d / "returns.csv", float_format="%.8g", index_label="date")
    (d / "sensitivity.json").write_text(json.dumps(va.json_safe({
        "metric": "sharpe", "period": [ms, de], "axes": grid, "rows": sens_rows,
        "chosen": o1["frozen"], "n_trials_total": int(CFG["programme_trials"]),
        "note": "is = net Sharpe 2010-2021 at lag 1; oos = same over the walk-forward window"}),
        indent=1))
    (d / "folds.json").write_text(json.dumps(va.json_safe([
        {"train": [f.train_start, f.train_end], "test": [f.test_start, f.test_end],
         "params": f.params, "train_metric": f.train_sharpe, "test_metric": f.test_sharpe}
        for f in folds.itertuples()]), indent=1))
    (d / "costs.json").write_text(json.dumps(va.json_safe(costs), indent=1))
    (d / "validation.json").write_text(json.dumps(va.json_safe(validation), indent=1))
    (d / "frozen.json").write_text(json.dumps(va.json_safe({
        "candidate": cand, "params": {**spec["fixed"], **o1["frozen"]}, "lag": 1,
        "frozen_at": pd.Timestamp.now(tz="UTC").isoformat(), "git_sha": rm._git("rev-parse",
                                                                              "--short", "HEAD"),
        "lag0_params": {**spec["fixed"], **o0["frozen"]}}), indent=1))
    write_summary(cand, spec, validation, ret, hold=None)
    write_meta(cand, spec, validation, c)
    log.info("%s dev done (%.0fs): sharpe %.3f [%.3f, %.3f] verdict %s", cand, time.time() - t0,
             hd["sharpe"], hd["lo"], hd["hi"], vd)
    return validation


def _break_even(r: dict, w0, w1) -> dict:
    g = sl(r["gross"], w0, w1).mean()
    t = sl(r["turnover"], w0, w1).mean()
    return {"gross_mean_ann": float(g * TD), "turnover_per_year": float(t * TD),
            "break_even_bps_per_side": float(g / t * 1e4) if t > 0 else None}


def spec_id(cand: str) -> str:
    return {"b2": "sector_rel_resid_mom", "b1": "sector_rel_high_leaders",
            "a1": "sector_rel_reversal_monthly", "a2": "sector_rel_reversal_event",
            "a3": "sector_rel_reversal_conditioned"}[cand]


def write_summary(cand, spec, v, ret, hold):
    h = v["headline"]
    s = h["sharpe"]
    crit = v["criteria_outcome"]
    failed = [k for k, x in crit.items() if not x["pass"]]
    short = {"b2": "residual momentum", "b1": "52-week-high leaders", "a1": "monthly reversal",
             "a2": "event reversal", "a3": "conditioned reversal"}[cand]
    if v["verdict"] == "pass":
        text = "Meets every pass criterion fixed in advance at lag 1 (development period)."
    else:
        text = (f"Sector-relative {short}, lag 1: net Sharpe {s['sharpe']:.2f} "
                f"(95% interval {s['lo']:.2f} to {s['hi']:.2f}); fails {len(failed)} of "
                f"{len(crit)} pre-registered criteria.")
    summary = {
        "id": spec_id(cand), "name": spec["name"], "family": "sector_relative",
        "verdict": v["verdict"], "verdict_text": text, "metric": "sharpe",
        "benchmark": "SPY", "benchmarks": ["ew:sp500"],
        "point": s["sharpe"], "lo": s["lo"], "hi": s["hi"], "double_cost": h["sharpe_2x"],
        "deflated_sharpe": v["deflated_sharpe_30_trials"], "n_trials": int(CFG["programme_trials"]),
        "period": v["headline"]["oos_period"],
        "source": "Local store, Yahoo daily bars (adjusted), point-in-time membership",
        "run_date": CFG["run"].replace("local-", ""),
        "universe": "S&P 500 members as of each date, sector-relative within iShares sectors",
        "stage": "research",
        "caveats": [
            "Lag 1: signal on data to the close of t-1, filled at the close of t (realism rule)",
            "Sector labels are today's, not point-in-time; 15% of priced members have no label",
            "No delisted stocks in the store; 2001-2009 flagged, 2010 onward is the cleaner window",
            "No earnings calendar: the gap screen is a crude stand-in",
            "Short legs assume 50 bp a year borrow and no hard-to-borrow names",
        ],
    }
    if hold is not None:
        summary["holdout"] = hold
        summary["caveats"].append("Parameters frozen before the holdout (2022 onward), read once")
    d = OUT / spec_id(cand)
    (d / "summary.json").write_text(json.dumps(va.json_safe(summary), indent=1))


def write_meta(cand, spec, v, c: Ctx):
    meta = {
        "strategy_id": spec_id(cand), "family": "sector_relative", "candidate": cand,
        "run_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "git_sha": rm._git("rev-parse", "--short", "HEAD"),
        "command": f"{RUN_COMMAND} dev {cand}", "config": "config/research/sector_relative.yaml",
        "plan": "docs/research/sector-relative-plan.md (amended 21 Dec: lag 1 headline)",
        "data_source": "local store: Yahoo daily (adjusted open/close, close_raw, volume), "
                       "point-in-time S&P 500 membership, iShares sector labels",
        "date_range": [c.idx[0], c.idx[-1]], "development_end": CFG["dev_end"],
        "holdout_start": CFG["holdout_start"],
        "execution": "lag 1: signals use data to the close of t-1, orders filled at the close of "
                     "t, earning from t+1; lag 0 (same-close) reported only as an upper bound",
        "costs": f"{BASE:g} bp per side on all turnover (ret_2x at {2 * BASE:g}); "
                 f"{CFG['borrow_bps_year']} bp a year on shorts (stress "
                 f"{CFG['borrow_stress_bps_year']}); idle cash earns nothing",
        "universe": "point-in-time S&P 500 members, raw close > $5, 60-day median dollar volume "
                    "> $20M, 252 days of history, labelled, sector-date with >= 15 names",
        "universe_info": c.info, "frozen_params": v["frozen"],
        "returns_csv": "ret = walk-forward out-of-sample path (oos=1), plateau choice per fold; "
                       "holdout rows (holdout=1) use the parameters frozen on the development "
                       "period",
        "criteria_outcome": {k: x["pass"] for k, x in v["criteria_outcome"].items()},
        "known_biases": [
            "Survivorship: no delisted stocks; 2001-2009 flagged, 2010 onward reported",
            "Sector labels are today's (reclassified names mislabelled in the past)",
            "No earnings calendar or analyst data; gap screen is a weak proxy",
            "Short legs optimistic: borrow, recalls and hard-to-borrow names not modelled",
        ],
    }
    (OUT / spec_id(cand) / "meta.json").write_text(json.dumps(va.json_safe(meta), indent=1))


# ----------------------------------------------------------------------------- holdout
def holdout(c: Ctx, cand: str) -> dict:
    d = OUT / spec_id(cand)
    fz = json.loads((d / "frozen.json").read_text())
    summ = json.loads((d / "summary.json").read_text())
    if summ.get("holdout"):
        raise SystemExit(f"{cand}: holdout already read (read_count 1); refusing a second read")
    p = fz["params"]
    r1 = run_combo(c, cand, p, 1)
    p0 = fz["lag0_params"]
    r0 = run_combo(c, cand, p0, 0)
    net = sl(r1["net"][BASE], HOLD_START, c.idx[-1])
    ci1 = rm.ci(net)
    ci0 = rm.ci(sl(r0["net"][BASE], HOLD_START, c.idx[-1]))
    spy = sl(c.rets[c.mk], HOLD_START, c.idx[-1])
    ew = sl(bench_ew(c), HOLD_START, c.idx[-1])
    ret = pd.read_csv(d / "returns.csv", index_col=0, parse_dates=True)
    h = pd.DataFrame({"ret": net, "oos": 1, "holdout": 1,
                      "exposure": sl(r1["exposure"], HOLD_START, c.idx[-1]),
                      "ret_2x": sl(r1["net"][2 * BASE], HOLD_START, c.idx[-1]),
                      "ret_gross": sl(r1["gross"], HOLD_START, c.idx[-1]),
                      "n_pos": sl(r1["n_pos"], HOLD_START, c.idx[-1]), "bench_ew": ew})
    pd.concat([ret, h]).to_csv(d / "returns.csv", float_format="%.8g", index_label="date")
    hold = {"period": [net.index[0], net.index[-1]], "point": ci1["sharpe"], "lo": ci1["lo"],
            "hi": ci1["hi"], "read_count": 1}
    extra = {"sharpe_2x": rm.sharpe(sl(r1["net"][2 * BASE], HOLD_START, c.idx[-1])),
             "cagr": rm.cagr(net), "max_dd": rm.max_dd(net), "spy_sharpe": rm.sharpe(spy),
             "ew_sharpe": rm.sharpe(ew), "lag0_upper_bound_sharpe": ci0["sharpe"],
             "borrow_150bp_sharpe": rm.sharpe(sl(r1["net_borrow_stress"], HOLD_START,
                                                 c.idx[-1]))}
    val = json.loads((d / "validation.json").read_text())
    val["holdout"] = {**hold, **extra}
    if val["verdict"] == "pass" and (hold["point"] or 0) <= 0:
        val["verdict"] = "inconclusive"
    (d / "validation.json").write_text(json.dumps(va.json_safe(val), indent=1))
    summ["holdout"] = va.json_safe(hold)
    summ["verdict"] = val["verdict"]
    summ["caveats"].append("Parameters frozen before the holdout (2022 onward), read once")
    (d / "summary.json").write_text(json.dumps(summ, indent=1))
    log.info("%s holdout: sharpe %.3f [%.3f, %.3f]", cand, hold["point"], hold["lo"], hold["hi"])
    return val["holdout"]


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("phase", choices=["dev", "holdout"])
    ap.add_argument("cands", nargs="+", choices=list(SIZE))
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    c = Ctx()
    for cand in a.cands:
        v = dev(c, cand) if a.phase == "dev" else holdout(c, cand)
        print(json.dumps({"cand": cand, "phase": a.phase,
                          "verdict": v.get("verdict") if a.phase == "dev" else None}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
