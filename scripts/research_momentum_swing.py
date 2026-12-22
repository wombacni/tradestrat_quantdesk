"""Research driver for momentum swing trading on point-in-time index leaders (``quantdesk.swing``).

    python scripts/research_momentum_swing.py design ndx100   # design questions, dev period only
    python scripts/research_momentum_swing.py final ndx100    # grid, walk-forward, holdout
    python scripts/research_momentum_swing.py final ndx100 --dry  # no holdout read
    python scripts/research_momentum_swing.py inspect ndx100  # bars of top winners (console)

Universes: ``ndx100`` (benchmark QQQ) and ``sp500`` (benchmark SPY), point-in-time members from the
local store. ``design`` reads data up to ``dev_end`` (2021-12-31) only; ``final`` runs the grid
and the walk-forward on the same development data, freezes the choice, and only then runs the
frozen parameters on all data (the holdout is read once, there). Every variant run is a trial;
all trials are logged in ``design_trials.csv`` and counted in the deflated Sharpe. Outputs hold
statistics and daily strategy returns only, never prices (``inspect`` prints bars to the console).
"""

from __future__ import annotations

import argparse
import itertools
import json
import logging
import sys
import time
import warnings
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import metrics, store, swing, validation  # noqa: E402
from quantdesk.report import write_record  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
log = logging.getLogger("research_swing")
RUN = "local-2026-12-14"
SNAP = ROOT / "history" / "snapshots" / RUN
CFG = swing.load_config()
DEV_END, HOLDOUT_START = CFG["dev_end"], CFG["holdout_start"]
BENCH = {u: v["benchmark"] for u, v in CFG["universes"].items()}
PERIODS = [("2004-2009", "2004-01-01", "2009-12-31"), ("2010-2021", "2010-01-01", DEV_END),
           ("2010-onward", "2010-01-01", "2099-12-31"), ("held-out 2022+", HOLDOUT_START,
                                                          "2099-12-31")]


# ----------------------------------------------------------------------------- context
class Ctx:
    """Bars, membership, benchmark and rates of one universe, up to ``end``."""

    def __init__(self, universe: str, end: str | None):
        t0 = time.time()
        mem = membership(universe)
        tk = sorted(set(mem["ticker"]) & set(store.list_daily()))
        bn = BENCH[universe]
        fr: dict[str, dict] = {f: {} for f in ("open", "high", "low", "close", "volume",
                                               "close_raw", "dollar_volume")}
        for t in dict.fromkeys([*tk, bn, "SPY", "QQQ"]):
            df = store.read_daily_one(t)
            df.index = pd.DatetimeIndex(df.index)
            # on the full history: a split after ``end`` also rescales the volume before it
            df["dollar_volume"] = store.dollar_volume(df["close"], df["close_raw"], df["volume"])
            df = df[df.index >= pd.Timestamp(CFG["store_start"])]
            if end:
                df = df[df.index <= pd.Timestamp(end)]
            if not len(df):
                continue
            for f in fr:
                fr[f][t] = df[f]
        fr = {f: pd.DataFrame(v).sort_index() for f, v in fr.items()}
        idx = fr["close"].index
        idx = idx[idx.day_of_week < 5]
        fr = {f: v.reindex(idx) for f, v in fr.items()}
        self.universe, self.bench_name = universe, bn
        self.bench_px = fr["close"][bn].to_numpy(float)
        self.bench_ret = pd.Series(np.nan_to_num(np.r_[0.0, self.bench_px[1:]
                                                       / self.bench_px[:-1] - 1]), idx)
        tk = [t for t in tk if t in fr["close"].columns]
        cl, lock = swing.clean_bars({k: v[tk] for k, v in fr.items()})
        self.b = swing.Bars.from_frames(cl, lock)
        self.members = swing.members_mask(mem, self.b.index, self.b.cols)
        self.rates = store.read_rates()
        self.ew = swing.equal_weight(self.b, self.members)
        # first day a trade is possible: the first member day, and 260 bars of history
        first_member = int(np.flatnonzero(self.members.any(1))[0])
        self.t0 = self.b.index[max(first_member, 260)]
        self.n_tickers, self.n_members = len(tk), float(self.members.sum(1).mean())
        self.mem_start = str(self.b.index[np.flatnonzero(self.members.any(1))[0]].date())
        log.info("%s: %d tickers with prices, %.0f members/day, %s..%s in %.0fs", universe,
                 len(tk), self.n_members, idx[0].date(), idx[-1].date(), time.time() - t0)

    def sel(self, res: dict) -> pd.Series:
        """Selection return: the book with idle cash in the benchmark, minus the benchmark."""
        return res["ret_bench_idle"] - self.bench_ret.reindex(res["ret_bench_idle"].index)

    def run(self, over: dict | None = None, base: dict | None = None) -> dict:
        p = swing.load_params({**(base or {}), **(over or {})})
        res = swing.run_swing(self.b, self.members, self.bench_px, p, self.rates)
        res["p"] = p
        for k in ("ret", "ret_cash0", "ret_bench_idle", "exposure", "n_pos"):
            res[k] = res[k].loc[self.t0:]
        tr = res["trades"]
        res["trades"] = tr[tr["entry_date"] >= self.t0.strftime("%Y-%m-%d")].reset_index(drop=True)
        return res


def membership(universe: str) -> pd.DataFrame:
    """Point-in-time membership intervals ``ticker, start, end`` (end exclusive, NaT = open).

    Uses ``quantdesk.universes.intervals`` (shared module); the S&P 500 falls back to the store's
    own membership file if that module is missing. Nasdaq-100 intervals start on 2007-02-01 (no
    free point-in-time list exists before that), so its development period is 2007-2021."""
    try:
        from quantdesk import universes
    except ImportError:
        if universe == "sp500":
            return store.read_membership()[["ticker", "start", "end"]]
        raise
    return universes.intervals(universe)


# ------------------------------------------------------------------------- statistics
def active_stats(r: pd.Series, bench: pd.Series) -> dict:
    """Absolute and benchmark-relative statistics of a daily return series."""
    r = r.dropna()
    if len(r) < 30:
        return {}
    b = bench.reindex(r.index).fillna(0.0)
    m, bm = metrics.summary(r), metrics.summary(b)
    a = r - b
    te = a.std() * np.sqrt(252)
    beta = float(np.cov(r, b)[0, 1] / b.var()) if b.var() > 0 else 0.0
    return {"sharpe": m["sharpe"], "cagr": m["cagr"], "max_dd": m["max_drawdown"],
            "vol": m["vol"], "bench_cagr": bm["cagr"], "bench_sharpe": bm["sharpe"],
            "bench_max_dd": bm["max_drawdown"], "excess_cagr": m["cagr"] - bm["cagr"],
            "ir": float(a.mean() * 252 / te) if te > 0 else None, "beta": beta,
            "alpha": float((r.mean() - beta * b.mean()) * 252), "n": int(len(r))}


def ir(a: pd.Series) -> float | None:
    a = a.dropna()
    return float(a.mean() / a.std() * np.sqrt(252)) if len(a) > 30 and a.std() > 0 else None


def trade_profile(tr: pd.DataFrame) -> dict:
    """Trade statistics; ``pnl`` of a trade is its net return times its starting weight."""
    if tr is None or not len(tr):
        return {"n_trades": 0}
    r, d = tr["r_multiple"].to_numpy(), tr["days"].to_numpy()
    pnl = (tr["ret"] * tr["weight"]).to_numpy()
    w = r > 0
    srt = np.sort(pnl)[::-1]
    k5 = max(1, int(round(0.05 * len(pnl))))
    first, last = pd.Timestamp(tr["entry_date"].min()), pd.Timestamp(tr["entry_date"].max())
    years = max(1.0, (last - first).days / 365.25)
    return {"n_trades": int(len(tr)), "trades_per_year": float(len(tr) / years),
            "win_rate": float(w.mean()),
            "avg_win_r": float(r[w].mean()) if w.any() else None,
            "avg_loss_r": float(r[~w].mean()) if (~w).any() else None,
            "avg_win_pct": float(tr["ret"][w].mean()) if w.any() else None,
            "avg_loss_pct": float(tr["ret"][~w].mean()) if (~w).any() else None,
            "expectancy_r": float(r.mean()), "median_days": float(np.median(d)),
            "days_win": float(d[w].mean()) if w.any() else None,
            "days_loss": float(d[~w].mean()) if (~w).any() else None,
            "share_pnl_top5pct": float(srt[:k5].sum() / pnl.sum()) if pnl.sum() > 0 else None,
            "pnl_total": float(pnl.sum()), "pnl_without_top10": float(srt[10:].sum()),
            "expectancy_r_without_top10": float(np.sort(r)[::-1][10:].mean())
            if len(r) > 10 else None,
            "exit_reasons": tr["exit_reason"].value_counts().to_dict(),
            "setups": tr["setup"].value_counts().to_dict()}


def dev_row(ctx: Ctx, res: dict) -> dict:
    """Metrics of a design variant on the development period."""
    bn = ctx.bench_ret
    sel = ctx.sel(res)
    st = active_stats(res["ret"], bn)
    row = {"d_ir_sel": ir(sel), "d10_ir_sel": ir(sel.loc["2010-01-01":]),
           "d_sharpe": st.get("sharpe"), "d_cagr": st.get("cagr"),
           "d_excess_cagr": st.get("excess_cagr"), "d_ir_headline": st.get("ir"),
           "d_max_dd": st.get("max_dd"), "d_exposure": float(res["exposure"].mean()),
           "d_sharpe_2x": None}
    tp = trade_profile(res["trades"])
    row.update({f"d_{k}": v for k, v in tp.items() if not isinstance(v, dict)})
    return row


def yearly_win_share(a: pd.Series, b: pd.Series) -> float:
    d = (a - b.reindex(a.index)).groupby(a.index.year).sum()
    return float((d > 0).mean())


# ---------------------------------------------------------------------------- design
def out_dir(universe: str) -> Path:
    d = SNAP / f"swing_{universe}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def design(universe: str) -> None:
    ctx = Ctx(universe, DEV_END)
    out = out_dir(universe)
    trials_file = out / "design_trials.csv"
    if trials_file.exists():
        trials_file.unlink()
    rows: list[dict] = []
    decisions: list[dict] = []

    def log_trial(question, label, over, res):
        row = {"universe": universe, "question": question, "label": label,
               "over": json.dumps(over, sort_keys=True, default=str), **dev_row(ctx, res)}
        r2 = ctx.run({**over, "cost_mult": 2.0})
        row["d_sharpe_2x"] = validation.annual_sharpe(r2["ret"])
        rows.append(row)
        pd.DataFrame(rows).to_csv(trials_file, index=False, float_format="%.6g")
        return row

    inc: dict = {}
    res = ctx.run(inc)
    inc_row = log_trial("baseline", "baseline", {}, res)
    inc_res = res
    log.info("baseline: IR_sel %.3f IR_sel_2010 %.3f sharpe %.2f trades %d", inc_row["d_ir_sel"],
             inc_row["d10_ir_sel"], inc_row["d_sharpe"], inc_row["d_n_trades"])
    for q, variants in CFG["design"].items():
        best = None
        for label, over in variants.items():
            trial = {**inc, **over}
            res = ctx.run(trial)
            row = log_trial(q, label, trial, res)
            ok = (row["d_ir_sel"] is not None and inc_row["d_ir_sel"] is not None
                  and row["d_ir_sel"] > inc_row["d_ir_sel"]
                  and (row["d10_ir_sel"] or -9) > (inc_row["d10_ir_sel"] or -9)
                  and row["d_expectancy_r"] > inc_row["d_expectancy_r"]
                  and row["d_n_trades"] >= 100
                  and yearly_win_share(ctx.sel(res), ctx.sel(inc_res)) >= 0.5)
            log.info("  %-10s %-16s IR_sel %.3f IR2010 %.3f sharpe %.2f trades %d %s", q, label,
                     row["d_ir_sel"] or np.nan, row["d10_ir_sel"] or np.nan, row["d_sharpe"],
                     row["d_n_trades"], "ADOPTABLE" if ok else "")
            if ok and (best is None or row["d_ir_sel"] > best[1]["d_ir_sel"]):
                best = (label, row, trial, res)
        dec = {"question": q, "incumbent_ir_sel": inc_row["d_ir_sel"],
               "adopted": best[0] if best else None}
        decisions.append(dec)
        if best:
            _, inc_row, inc, inc_res = best
        log.info("-> %s adopted: %s", q, dec["adopted"])
    ctrl = controls(ctx)
    adopted = {k: v for k, v in inc.items()}
    (out / "design_adopted.json").write_text(json.dumps(
        {"universe": universe, "adopted": adopted, "decisions": decisions,
         "n_design_trials": len(rows), "controls_dev": ctrl}, indent=1, default=str) + "\n")
    log.info("design trials: %d; adopted params: %s", len(rows), adopted)


def control_features(ctx: Ctx) -> dict:
    """Leader definition of the controls: the default (top 20%, trend and relative strength)."""
    return swing.features(ctx.b, ctx.members, ctx.bench_px, swing.load_params())


def controls(ctx: Ctx) -> dict:
    F = control_features(ctx)
    out = {}
    for k in CFG["control"]["slots"]:
        for lo in (False, True):
            r = swing.momentum_hold(ctx.b, F, k, ctx.rates, leaders_only=lo)["ret"]
            out[f"top{k}_{'leaders' if lo else 'all'}"] = active_stats(
                r.loc[ctx.t0:], ctx.bench_ret)
    log.info("controls (dev): %s", {k: (round(v['sharpe'], 2), round(v['cagr'], 3))
                                    for k, v in out.items()})
    return out


# ------------------------------------------------------------------------------ final
def grid_for(adopted: dict) -> dict:
    """Final grid axes from the config; setup-specific axes only if that setup is traded."""
    setups = adopted.get("setups", ["S1"])
    return {k: v["values"] for k, v in CFG["grid_axes"].items()
            if v.get("needs") is None or v["needs"] in setups}


def combos_of(grid: dict) -> list[dict]:
    keys = list(grid)
    return [dict(zip(keys, v, strict=True)) for v in itertools.product(*grid.values())]


def stitch_matrix(m: pd.DataFrame, g: pd.DataFrame, folds: pd.DataFrame, switch_bps: float,
                  mult: float) -> pd.Series:
    pieces, prev = [], None
    for _, f in folds.iterrows():
        k = validation.combo_key(f["params"])
        win = m.loc[f["test_start"]:f["test_end"], k].copy()
        if prev is not None and k != prev and switch_bps:
            lo = m.index.get_loc(win.index[0])
            turn = g[prev].iloc[lo - 1] + g[k].iloc[lo]
            win.iloc[0] -= mult * switch_bps / 2 / 1e4 * turn
        pieces.append(win)
        prev = k
    return pd.concat(pieces)


def final(universe: str, dry: bool = False) -> None:
    t0 = time.time()
    out = out_dir(universe)
    adopted = json.loads((out / "design_adopted.json").read_text())
    base = adopted["adopted"]
    n_design = adopted["n_design_trials"]
    ctx = Ctx(universe, DEV_END)
    grid = grid_for(base)
    combos = combos_of(grid)
    log.info("grid %s: %d combos", grid, len(combos))
    mats = {k: {} for k in ("ret", "ret_2x", "ret_gross", "sel", "sel_2x", "gross")}
    trades: dict[str, pd.DataFrame] = {}
    rows = []
    for c in combos:
        key = validation.combo_key(c)
        res = ctx.run({**base, **c})
        mats["ret"][key] = res["ret"]
        mats["sel"][key] = ctx.sel(res)
        mats["gross"][key] = res["exposure"]
        r2 = ctx.run({**base, **c, "cost_mult": 2.0})
        mats["ret_2x"][key] = r2["ret"]
        mats["sel_2x"][key] = ctx.sel(r2)
        mats["ret_gross"][key] = ctx.run({**base, **c, "cost_mult": 0.0})["ret"]
        trades[key] = res["trades"]
        rows.append({"params": c, "key": key, **dev_row(ctx, res)})
        log.info("  %s IR_sel %.3f sharpe %.2f trades %d", c, rows[-1]["d_ir_sel"] or np.nan,
                 rows[-1]["d_sharpe"], rows[-1]["d_n_trades"])
    M = {k: pd.DataFrame(v).sort_index().fillna(0.0) for k, v in mats.items()}
    cfgv = validation.load_settings()
    kw = dict(train_years=3.0, test_years=1.0, expanding=True, embargo_days=5,
              selection="plateau", plateau_stat="mean", switch_cost_bps=cfgv["switch_cost_bps"],
              min_train_obs=126, min_test_obs=21)
    wf = validation.walk_forward(M["sel"], combos, grid=grid, gross=M["gross"], **kw)
    folds = wf.folds
    sw = kw["switch_cost_bps"]
    oos = {k: stitch_matrix(M[k], M["gross"], folds, sw, m)
           for k, m in (("ret", 1.0), ("ret_2x", 2.0), ("ret_gross", 0.0))}
    oos_sel = wf.returns                                # selection return, bench idle - bench
    oos_sel2 = stitch_matrix(M["sel_2x"], M["gross"], folds, sw, 2.0)
    oos_idx = oos["ret"].index
    bn = ctx.bench_ret
    ew = ctx.ew
    stats = {k: active_stats(v, bn) for k, v in oos.items()}
    ew_stats = active_stats(oos["ret"], ew)
    nb = CFG["bootstrap_resamples"]
    boot_ir = validation.sharpe_ci(oos["ret"] - bn.reindex(oos_idx), n_boot=nb)
    boot_sel2 = validation.sharpe_ci(oos_sel2, n_boot=nb)
    boot_ir2 = validation.sharpe_ci(oos["ret_2x"] - bn.reindex(oos_idx),
                                    n_boot=CFG["bootstrap_resamples"])
    boot_sh = validation.sharpe_ci(oos["ret"], n_boot=CFG["bootstrap_resamples"])
    boot_sel = validation.sharpe_ci(oos_sel, n_boot=CFG["bootstrap_resamples"])
    boot_ew = validation.sharpe_ci(oos["ret"] - ew.reindex(oos_idx),
                                   n_boot=CFG["bootstrap_resamples"])

    # selection and in-sample optimum on the full development period
    full = validation._col_sharpes(M["sel"].to_numpy(float), 252)
    i_plat, _ = validation.select(full, combos, "plateau", grid, "mean")
    i_best = int(np.argmax(full))
    frozen = {**base, **combos[i_plat]}
    log.info("frozen: %s (full-dev plateau); in-sample best %s IR %.3f", combos[i_plat],
             combos[i_best], full[i_best])

    # trials: design variants + the grid (distinct); deflated Sharpe of the OOS active return
    trial_irs = [r["d_ir_sel"] for r in pd.read_csv(out / "design_trials.csv").to_dict("records")
                 if r["d_ir_sel"] == r["d_ir_sel"]] + list(full)
    n_trials = n_design + len(combos)
    dsr = validation.deflated_sharpe(oos["ret"] - bn.reindex(oos_idx), trial_irs,
                                     n_trials=n_trials)

    # controls over the same out-of-sample days
    F = control_features(ctx)
    oos_bi = oos_sel + bn.reindex(oos_idx)          # book with idle cash in the benchmark
    ctrl = {}
    for k in CFG["control"]["slots"]:
        for lo in (False, True):
            r = swing.momentum_hold(ctx.b, F, k, ctx.rates, leaders_only=lo)["ret"]
            r = r.reindex(oos_idx).fillna(0.0)
            nm = f"top{k}_{'leaders' if lo else 'all'}"
            ctrl[nm] = {**active_stats(r, bn),
                        "swing_bi_minus_control": validation.sharpe_ci(
                            oos_bi - r, n_boot=CFG["bootstrap_resamples"]),
                        "swing_bi_excess_cagr_vs_control":
                        active_stats(oos_bi, r).get("excess_cagr"),
                        "swing_headline_minus_control": validation.sharpe_ci(
                            oos["ret"] - r, n_boot=CFG["bootstrap_resamples"])}

    # OOS trades
    tr_parts = []
    for _, f in folds.iterrows():
        t = trades[validation.combo_key(f["params"])]
        m = (t["entry_date"] >= f["test_start"].strftime("%Y-%m-%d")) & \
            (t["entry_date"] <= f["test_end"].strftime("%Y-%m-%d"))
        tr_parts.append(t[m])
    oos_trades = pd.concat(tr_parts)
    prof = trade_profile(oos_trades)

    if dry:
        log.info("dry run: OOS selection IR %.3f [%.3f, %.3f], DSR %s, frozen %s", boot_sel
                 ["sharpe"], boot_sel["lo"], boot_sel["hi"], dsr, frozen)
        return
    # ---- freeze, then read the holdout once (frozen parameters on all data)
    (out / "frozen.json").write_text(json.dumps(
        {"frozen": frozen, "frozen_at": datetime.now(UTC).isoformat(timespec="seconds"),
         "n_trials": n_trials}, indent=1, default=str) + "\n")
    log.info("frozen written; reading the holdout")
    full_ctx = Ctx(universe, None)
    fres = full_ctx.run(frozen)
    f2 = full_ctx.run({**frozen, "cost_mult": 2.0})
    f0 = full_ctx.run({**frozen, "cost_mult": 0.0})
    cost_levels = []
    for bps in (0, 5, 10, 20, 40):
        rr = full_ctx.run({**frozen, "cost_mult": bps / 5.0})["ret"]
        s = metrics.summary(rr.loc[:DEV_END])
        cost_levels.append({"bps_per_side": bps, "sharpe": s["sharpe"], "cagr": s["cagr"]})
    ho = slice(HOLDOUT_START, None)
    ho_ret, ho_2x = fres["ret"].loc[ho], f2["ret"].loc[ho]
    ho_bn, ho_ew = full_ctx.bench_ret.loc[ho], full_ctx.ew.loc[ho]
    ho_stats = active_stats(ho_ret, ho_bn)
    ho_boot_ir = validation.sharpe_ci(ho_ret - ho_bn, n_boot=CFG["bootstrap_resamples"])
    ho_boot_sh = validation.sharpe_ci(ho_ret, n_boot=CFG["bootstrap_resamples"])
    ho_tr = fres["trades"][fres["trades"]["entry_date"] >= HOLDOUT_START]
    ho_sel = full_ctx.sel(fres).loc[ho]
    ho_boot_sel = validation.sharpe_ci(ho_sel, n_boot=CFG["bootstrap_resamples"])
    ho_sel2 = full_ctx.sel(f2).loc[ho]
    ho_ctrl = {}
    for k in CFG["control"]["slots"]:
        r = swing.momentum_hold(full_ctx.b, control_features(full_ctx), k,
                                full_ctx.rates)["ret"].loc[ho]
        ho_ctrl[f"top{k}_all"] = active_stats(r, ho_bn)
        ho_ctrl[f"top{k}_all"]["swing_bi_minus_control"] = validation.sharpe_ci(
            ho_sel + ho_bn - r, n_boot=CFG["bootstrap_resamples"])

    # ---- assemble the record
    full_trades = fres["trades"]
    full_trades = pd.concat([oos_trades, ho_tr]).drop(columns=["weight", "id"]).reset_index(
        drop=True)
    full_trades.insert(0, "id", np.arange(1, len(full_trades) + 1))
    ret = pd.concat([oos["ret"], ho_ret])
    ret2 = pd.concat([oos["ret_2x"], ho_2x])
    retg = pd.concat([oos["ret_gross"], f0["ret"].loc[ho]])
    expo = pd.concat([pd.concat([M["gross"][validation.combo_key(f["params"])]
                                 .loc[f["test_start"]:f["test_end"]]
                                 for _, f in folds.iterrows()]), fres["exposure"].loc[ho]])
    rec = pd.DataFrame({"ret": ret, "ret_2x": ret2, "ret_gross": retg, "exposure": expo})
    rec["oos"] = 1
    rec["holdout"] = (rec.index >= pd.Timestamp(HOLDOUT_START)).astype(int)
    ewall = full_ctx.ew
    rec["bench_ew"] = ewall.reindex(rec.index).fillna(0.0)
    # n_pos: from the per-fold chosen combination's run (cheap re-run of the distinct params)
    npos_map = {}
    for _, f in folds.iterrows():
        key = validation.combo_key(f["params"])
        if key not in npos_map:
            npos_map[key] = ctx.run({**base, **f["params"]})["n_pos"]
    n_oos = pd.concat([npos_map[validation.combo_key(f["params"])]
                       .loc[f["test_start"]:f["test_end"]] for _, f in folds.iterrows()])
    rec["n_pos"] = pd.concat([n_oos, fres["n_pos"].loc[ho]]).reindex(rec.index).fillna(0) \
        .astype(int)
    rec = rec[["ret", "oos", "holdout", "exposure", "ret_2x", "ret_gross", "n_pos", "bench_ew"]]

    by_period = {}
    allb = full_ctx.bench_ret
    for name, a, z in PERIODS:
        s = rec.loc[a:z]
        if len(s) > 60:
            by_period[name] = {**active_stats(s["ret"], allb), "excess_cagr_vs_ew":
                               active_stats(s["ret"], ewall).get("excess_cagr")}
    ew_oos = active_stats(ewall.reindex(oos_idx), bn)
    bi_stats = active_stats(oos_bi, bn)
    bi_vs_ew = {**active_stats(oos_bi, ewall),
                "ir_ci": validation.sharpe_ci(oos_bi - ewall.reindex(oos_idx),
                                              n_boot=CFG["bootstrap_resamples"])}
    summary = verdict_summary(universe, ctx, boot_ir, boot_ir2, dsr, n_trials, oos_idx, stats,
                              ho_boot_ir, boot_sel, boot_sel2, rec)
    sens = {"metric": "information_ratio_selection", "period": [str(M["sel"].index[0].date()),
                                                                DEV_END],
            "axes": grid,
            "rows": [{"params": r["params"], "is": float(full[i]), "oos": None,
                      "cagr": r["d_cagr"], "max_dd": r["d_max_dd"], "trades": r["d_n_trades"]}
                     for i, r in enumerate(rows)],
            "chosen": {k: frozen[k] for k in grid}, "n_trials_total": n_trials,
            "note": "metric = information ratio of the book with idle cash in the benchmark, "
                    "minus the benchmark (the selection return); the headline is the T-bill "
                    "version. oos is null per row: out-of-sample values exist only for the "
                    "stitched walk-forward path (folds.json)."}
    fl = [{"train": [str(r["train_start"].date()), str(r["train_end"].date())],
           "test": [str(r["test_start"].date()), str(r["test_end"].date())],
           "params": r["params"], "train_metric": r["train_sharpe"],
           "test_metric": r["test_sharpe"]} for _, r in folds.iterrows()]
    meta = {
        "source": "Local store (Yahoo daily bars, no delisted stocks); S&P 500 membership file "
                  "(fja05680) / Nasdaq-100 membership (see universe note)",
        "universe": CFG["universes"][universe]["name"], "benchmark": ctx.bench_name,
        "benchmarks": ["ew:" + universe], "dates": {"first_oos": str(oos_idx[0].date()),
                                                   "dev_end": DEV_END,
                                                   "holdout": [HOLDOUT_START,
                                                               str(rec.index[-1].date())]},
        "costs": f"{CFG['defaults']['cost_bps']} bp per side plus "
                 f"{CFG['defaults']['slip_stop_bps']} bp slippage on stop entries and stop exits; "
                 "double cost in ret_2x",
        "idle_cash": "T-bill rate (FRED DTB3) in ret; the variant with idle cash in the "
                     "benchmark is reported in the docs and summary, not in returns.csv",
        "run_date": "2026-12-14", "family": "momentum_swing",
        "command": f"python scripts/research_momentum_swing.py design {universe} && "
                   f"python scripts/research_momentum_swing.py final {universe}",
        "frozen_params": frozen, "n_trials": n_trials, "n_design_trials": n_design,
        "n_grid": len(combos),
        "costs_note": "costs.json: the frozen parameters over the development period "
                      "(in sample), cost per side in bp with the stop slippage scaled alike",
        "returns_note": "ret = stitched walk-forward out-of-sample path 2004 to 2021 (each "
                        "year from parameters chosen on earlier years only), then the frozen "
                        "parameters on the holdout (holdout=1). exposure and n_pos as of the "
                        "end of the day.",
        "known_biases": ["no delisted stocks in the store (members that were later acquired or "
                         "delisted are missing): long results are flattered, mostly before 2010",
                         "membership file ticker reuse and renames",
                         "daily bars: entry-day stop uses the setup low/ATR, not the intraday "
                         "path; a bar touching trigger and stop counts as stopped",
                         "costs are flat bps, not a measured spread"]}
    costs = [{"bps_per_side": c["bps_per_side"], "sharpe": c["sharpe"], "cagr": c["cagr"]}
             for c in cost_levels]
    write_record(out, summary, rec, meta, trades=full_trades, sensitivity=sens, folds=fl,
                 costs=costs)
    extra = {
        "oos": {"bench_idle_stats": bi_stats, "bench_idle_vs_ew": bi_vs_ew, "stats": stats,
                "ew_stats": ew_stats, "ew_oos_stats": ew_oos, "ir_ci": boot_ir,
                "ir_ci_2x": boot_ir2, "sharpe_ci": boot_sh, "sel_ci": boot_sel,
                "sel_ci_2x": boot_sel2, "ir_vs_ew_ci": boot_ew, "dsr": dsr, "profile": prof,
                "by_period": by_period},
        "controls_oos": ctrl,
        "holdout": {"stats": ho_stats, "ir_ci": ho_boot_ir, "sharpe_ci": ho_boot_sh,
                    "profile": trade_profile(ho_tr), "ew": active_stats(ho_ret, ho_ew),
                    "ir_sel": ir(ho_sel), "sel_ci": ho_boot_sel, "ir_sel_2x": ir(ho_sel2),
                    "controls": ho_ctrl,
                    "double_cost": active_stats(ho_2x, ho_bn),
                    "bench_ew": active_stats(ho_ew, ho_bn)},
        "overfit": {"train_ir_mean": float(folds["train_sharpe"].mean()),
                    "test_ir_mean": float(folds["test_sharpe"].mean()),
                    "in_sample_best": {"params": combos[i_best], "ir_sel": float(full[i_best])},
                    "frozen_ir_sel_dev": float(full[i_plat]),
                    "oos_ir_sel": boot_sel["sharpe"], "n_folds": len(folds),
                    "distinct_params": int(wf.summary["n_distinct_params"])},
        "frozen": frozen, "n_trials": n_trials, "grid": grid,
        "exposure": {"oos_mean": float(expo.loc[:DEV_END].mean()),
                     "holdout_mean": float(expo.loc[HOLDOUT_START:].mean())},
    }
    (out / "report.json").write_text(json.dumps(validation.json_safe(extra), indent=1) + "\n")
    log.info("done in %.0fs; %s", time.time() - t0, out)
    log.info("VERDICT %s", summary["verdict"])


def verdict_summary(universe, ctx, boot_ir, boot_ir2, dsr, n_trials, oos_idx, stats,
                    ho_boot_ir, boot_sel, boot_sel2, rec) -> dict:
    """Verdict on the information ratio of ``ret`` (the T-bill-funded book) against the
    benchmark, on the walk-forward days (oos == 1, holdout == 0); the holdout is separate.
    The selection IR (idle cash in the benchmark) is reported in the text and caveats."""
    point, lo, hi = boot_ir["sharpe"], boot_ir["lo"], boot_ir["hi"]
    dbl = boot_ir2["sharpe"]
    if point is None or point <= 0:
        verdict = "lags_benchmark"
    elif lo is not None and lo > 0 and dbl is not None and dbl > 0 and dsr is not None \
            and dsr >= 0.95:
        verdict = "pass"
    elif lo is not None and lo > 0:
        verdict = "inconclusive"
    else:
        verdict = "no_edge"
    bn = ctx.bench_name
    st = stats["ret"]
    text = (f"Out-of-sample information ratio of the book against {bn}: {point:+.2f} (95% "
            f"interval {lo:+.2f} to {hi:+.2f}); it earned {st['cagr']:.1%} a year against "
            f"{st['bench_cagr']:.1%} for {bn} because it is invested about "
            f"{rec['exposure'].loc[:DEV_END].mean():.0%} of the time. With idle cash in {bn} "
            f"(selection return) the ratio is {boot_sel['sharpe']:+.2f} (interval "
            f"{boot_sel['lo']:+.2f} to {boot_sel['hi']:+.2f}); "
            f"{'passes' if verdict == 'pass' else 'does not pass'} the tests fixed in advance.")
    dev = rec.loc[:DEV_END]
    return {
        "id": f"swing_{universe}", "name": f"Momentum swing, {CFG['universes'][universe]['name']}",
        "family": "momentum_swing", "stage": "candidate" if verdict == "pass" else "research",
        "verdict": verdict, "verdict_text": text, "metric": "information_ratio",
        "benchmark": bn, "benchmarks": [f"ew:{universe}"], "universe": CFG["universes"]
        [universe]["name"], "point": point, "lo": lo, "hi": hi, "double_cost": dbl,
        "deflated_sharpe": dsr, "n_trials": n_trials,
        "period": [str(dev.index[0].date()), str(dev.index[-1].date())],
        "source": "Local store, Yahoo daily bars", "run_date": "2026-12-14",
        "holdout": {"period": [HOLDOUT_START, str(rec.index[-1].date())],
                    "point": ho_boot_ir["sharpe"], "lo": ho_boot_ir["lo"],
                    "hi": ho_boot_ir["hi"], "read_count": 1},
        "caveats": ["No delisted stocks in the data: long results are flattered, mostly "
                    "before 2010", "Daily bars: the intraday path after a fill is not known",
                    "Information ratio of ret (idle cash at the T-bill rate) minus the "
                    "benchmark; the book is mostly in cash, so it lags in CAGR by construction",
                    f"With idle cash in the benchmark: {boot_sel['sharpe']:+.2f}, at double "
                    f"cost {boot_sel2['sharpe']:+.2f}"],
    }


# ---------------------------------------------------------------------------- inspect
def inspect(universe: str, n: int = 5) -> None:
    ctx = Ctx(universe, None)
    frozen = json.loads((out_dir(universe) / "frozen.json").read_text())["frozen"]
    res = ctx.run(frozen)
    tr = res["trades"].sort_values("r_multiple", ascending=False).head(n)
    uni = store.read_universe().set_index("ticker")["name"].to_dict()
    for _, t in tr.iterrows():
        sym = t["symbol"]
        df = store.read_daily_one(sym)
        a = pd.Timestamp(t["entry_date"]) - pd.Timedelta(days=6)
        z = pd.Timestamp(t["exit_date"]) + pd.Timedelta(days=3)
        w = df.loc[a:z, ["open", "high", "low", "close", "close_raw", "volume"]].round(2)
        j = ctx.b.cols.index(sym)
        i = ctx.b.index.get_loc(pd.Timestamp(t["entry_date"]))
        print(f"\n== {sym} ({uni.get(sym, '?')}) {t['setup']} entry {t['entry_date']} exit "
              f"{t['exit_date']} {t['exit_reason']} R {t['r_multiple']:.1f} ret "
              f"{t['ret']:.1%} member_on_entry={bool(ctx.members[i - 1, j])}")
        print(w.to_string())


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("cmd", choices=["design", "final", "inspect"])
    ap.add_argument("universe", choices=list(BENCH))
    ap.add_argument("--dry", action="store_true",
                    help="final: stop after the walk-forward, do not read the holdout")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    if a.cmd == "final":
        final(a.universe, a.dry)
    else:
        {"design": design, "inspect": inspect}[a.cmd](a.universe)
    return 0


if __name__ == "__main__":
    sys.exit(main())
