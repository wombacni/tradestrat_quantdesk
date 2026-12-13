"""Design research and final report for the Qullamaggie family (``qullamaggie``).

    python scripts/research_qullamaggie.py diag                 # survivorship, guards, spreads
    python scripts/research_qullamaggie.py design [setup] [Q]   # design questions, dev window only
    python scripts/research_qullamaggie.py report [setup]       # frozen design + held-out years
    python scripts/research_qullamaggie.py inspect [setup]      # print bars of top trades (console)

Setups: breakout (qm_breakout), ep (qm_episodic_pivot), parabolic_short (qm_parabolic_short).
Data: every common stock in the local store (``qullamaggie.research_data``), read-only.
Design questions are judged on 2001-2023 only (dev); 2024 onward is held out and read once by
``report`` after the design is frozen in config/strategies.yaml. Every design run is logged
in ``<out>/design_trials.csv`` and counted in the deflated Sharpe. Outputs hold statistics and
daily strategy returns only, never prices (``inspect`` prints bars to the console only).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
import warnings
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "scripts"))

from research_pullback import downturn_table, ir, rel_stats, tail_stats  # noqa: E402

from quantdesk import validation  # noqa: E402
from quantdesk.strategies import qullamaggie as qm  # noqa: E402

warnings.simplefilter("ignore", RuntimeWarning)
log = logging.getLogger("research_qm")
SNAP = ROOT / "history" / "snapshots" / "local-2026-12"
IDS = {"breakout": "qm_breakout", "ep": "qm_episodic_pivot",
       "parabolic_short": "qm_parabolic_short"}
DEV_START, DEV_END, HOLDOUT_START = "2001-01-01", "2023-12-31", "2024-01-01"
PERIODS = [("2001-2007", "2001-01-01", "2007-12-31"), ("2008-2009", "2008-01-01", "2009-12-31"),
           ("2010-2019", "2010-01-01", "2019-12-31"), ("2020-2023", "2020-01-01", "2023-12-31"),
           ("dev 2001-2023", DEV_START, DEV_END), ("dev 2010-2023", "2010-01-01", DEV_END),
           ("held-out 2024+", HOLDOUT_START, "2099-12-31")]


# ------------------------------------------------------------------------------- lab
class Lab:
    def __init__(self):
        t0 = time.time()
        self.panel = qm.research_data()
        spy = pd.Series(self.panel.market["SPY"], index=self.panel.index)
        self.spy = spy.pct_change(fill_method=None).fillna(0.0)
        log.info("panel %s in %.0fs", self.panel.C.shape, time.time() - t0)

    def run(self, p: dict, costs=(1.0,)) -> dict:
        out = {}
        for m in costs:
            o = qm.run(self.panel, {**p, "cost_mult": m}, detail=True)
            out[f"r{m:g}"] = o.returns
            if m == costs[0]:
                out["trades"] = pd.DataFrame(o.extras["all_trades"])
                out["gl"] = o.extras["gross_long"]
                out["gs"] = o.extras["gross_short"]
                out["npos"] = o.extras["npos"]
                out["sim"] = o.extras["sim_stats"]
        return out


def active(res: dict, spy: pd.Series, key="r1") -> pd.Series:
    """Selection return: long book minus SPY on the capital it occupies (= the idle-in-SPY
    book minus SPY); for the short book the overlay itself (SPY + shorts minus SPY)."""
    g = res["gl"].shift(1).fillna(0.0)
    return res[key] - g * spy.reindex(res[key].index)


def idle_spy(res: dict, spy: pd.Series, key="r1") -> pd.Series:
    g = (res["gl"] if res["gl"].abs().sum() > 0 else 0 * res["gl"]).shift(1).fillna(0.0)
    if res["gs"].abs().sum() > 0:           # short overlay on a full SPY position
        return res[key] + spy.reindex(res[key].index)
    return res[key] + (1 - g).clip(lower=0) * spy.reindex(res[key].index)


def trade_profile(tr: pd.DataFrame, years: float | None = None) -> dict:
    if tr is None or not len(tr):
        return {"n_trades": 0}
    r = tr["r_mult"].to_numpy(float)
    d = tr["days"].to_numpy(float)
    w = r > 0
    pnl = tr["pnl"].to_numpy(float)
    srt = np.sort(pnl)[::-1]
    tot = pnl.sum()
    k5 = max(1, int(round(0.05 * len(pnl))))
    if years is None:
        years = max(1.0, (pd.Timestamp(tr["entry"].max()) - pd.Timestamp(tr["entry"].min())).days
                    / 365.25)
    rs = np.sort(r)[::-1]
    return {"n_trades": int(len(tr)), "trades_per_year": len(tr) / years,
            "win_rate": float(w.mean()),
            "avg_win_r": float(r[w].mean()) if w.any() else None,
            "avg_loss_r": float(r[~w].mean()) if (~w).any() else None,
            "expectancy_r": float(r.mean()), "expectancy_r_gross": float(tr["r_gross"].mean()),
            "expectancy_r_without_top10": float(rs[10:].mean()) if len(rs) > 10 else None,
            "median_r": float(np.median(r)),
            "avg_ret_win": float(tr["ret"][w].mean()) if w.any() else None,
            "avg_ret_loss": float(tr["ret"][~w].mean()) if (~w).any() else None,
            "median_days": float(np.median(d)),
            "days_win": float(d[w].mean()) if w.any() else None,
            "days_loss": float(d[~w].mean()) if (~w).any() else None,
            "p90_days_win": float(np.quantile(d[w], 0.9)) if w.any() else None,
            "max_days": int(d.max()),
            "sum_pnl_eq": float(tot),
            "share_pnl_top5pct": float(srt[:k5].sum() / tot) if tot > 0 else None,
            "sum_pnl_eq_without_top10": float(srt[10:].sum()),
            "avg_stop_pct": float(tr["stop_pct"].mean()),
            "avg_weight": float(tr["weight"].mean()),
            "share_partial": float(tr["partial"].mean()),
            "exit_reasons": tr["reason"].value_counts(normalize=True).round(3).to_dict()}


def dev_row(lab: Lab, res: dict, label: str, question: str, over: dict) -> dict:
    r = res["r1"].loc[DEV_START:DEV_END]
    a = active(res, lab.spy).loc[DEV_START:DEV_END]
    tr = res["trades"]
    trd = tr[tr["entry"] <= DEV_END] if len(tr) else tr
    s = rel_stats(r, lab.spy)
    s10 = rel_stats(r.loc["2010":], lab.spy)
    tp = trade_profile(trd, 23.0)
    return {"question": question, "label": label,
            "over": json.dumps(over, sort_keys=True, default=str),
            "sharpe": s.get("sharpe"), "cagr": s.get("cagr"), "max_dd": s.get("max_dd"),
            "beta": s.get("beta"), "sharpe_10": s10.get("sharpe"),
            "sel_ir": ir(a), "sel_ir_10": ir(a.loc["2010":]), "sel_ann": float(a.mean() * 252),
            "expo": float((res["gl"] + res["gs"]).loc[DEV_START:DEV_END].mean()),
            **{k: tp.get(k) for k in ("n_trades", "trades_per_year", "win_rate", "avg_win_r",
                                      "avg_loss_r", "expectancy_r", "expectancy_r_gross",
                                      "median_days", "days_win", "days_loss",
                                      "share_pnl_top5pct")}}


# ---------------------------------------------------------------------- questions
# Pre-stated design questions (Dec 2026), answered in order on the dev window. Rule: adopt an
# alternative only if it raises the selection IR on 2001-2023 AND on 2010-2023, beats the
# incumbent's selection return in at least half of the years, raises the net expectancy per
# trade (R) and keeps at least max(100, half the incumbent's) trades. The last two conditions
# were added after a first pass (Q1-Q3 of the breakout, logged and counted) showed that the IR
# rule alone rewards trading less when the book loses: it adopted a 2-trade variant.
# Look-ahead variants ("oracle") are diagnostics and never adopted.
QUESTIONS = {
    "breakout": {
        "Q1_universe": {"base": {}, "price3": {"min_price": 3}, "price10": {"min_price": 10},
                        "dv2m": {"min_dollar_volume": 2e6}, "dv10m": {"min_dollar_volume": 1e7},
                        "dv20m": {"min_dollar_volume": 2e7}, "adr3": {"adr_min": 3},
                        "adr4": {"adr_min": 4}, "adr6": {"adr_min": 6}, "adr8": {"adr_min": 8}},
        "Q2_momentum": {"base": {}, "m1": {"mom_windows": [21]}, "m3": {"mom_windows": [63]},
                        "m6": {"mom_windows": [126]}, "top1": {"top_pct": 0.01},
                        "top5": {"top_pct": 0.05}, "top10": {"top_pct": 0.10}},
        "Q3_base": {"base": {}, "min5": {"base_min": 5}, "min20": {"base_min": 20},
                    "max20": {"base_max": 20}, "max60": {"base_max": 60},
                    "depth2": {"base_depth_adr": 2.0}, "depth4": {"base_depth_adr": 4.0},
                    "ma10": {"ma": 10}, "ma50": {"ma": 50},
                    "no_higher_lows": {"higher_lows": False},
                    "contraction": {"contraction": 0.8}, "prior50": {"prior_move": 0.5}},
        "Q4_exits": {"base": {}, "trail20": {"trail_ma": 20}, "partial_off": {"partial": False},
                     "partial5": {"partial_days": 5}, "half": {"partial_frac": 0.5},
                     "no_breakeven": {"breakeven": False}},
        "Q5_stop": {"base": {}, "adr_standin": {"entry_stop": "adr"},
                    "oracle_lookahead": {"entry_stop": "oracle"},
                    "minstop0": {"min_stop_adr": 0.0}},
        "Q6_market": {"base": {}, "qqq_10_20": {"market_filter": "qqq_10_20"}},
        "Q7_portfolio": {"base": {}, "risk025": {"risk_pct": 0.0025}, "risk1": {"risk_pct": 0.01},
                         "pos5": {"max_positions": 5}, "pos20": {"max_positions": 20}},
        "Q8_setups": {"base": {}, "both": {"mode": "both"}},
    },
    "ep": {
        "Q1_entry": {"base": {}, "next_high": {"ep_entry": "next_high"},
                     "next_open": {"ep_entry": "next_open"}},
        "Q2_event": {"base": {}, "vol2": {"ep_vol_mult": 2.0}, "vol5": {"ep_vol_mult": 5.0},
                     "gap15": {"ep_gap": 0.15}, "flat30": {"ep_flat_max": 0.3},
                     "flat0": {"ep_flat_max": 0.0}, "adr4": {"ep_adr_min": 4}},
        "Q3_universe": {"base": {}, "price3": {"min_price": 3}, "price10": {"min_price": 10},
                        "dv2m": {"min_dollar_volume": 2e6},
                        "dv20m": {"min_dollar_volume": 2e7}},
        "Q4_exits": {"base": {}, "trail20": {"trail_ma": 20}, "partial_all": {"partial": "all"},
                     "minstop0": {"min_stop_adr": 0.0}, "minstop05": {"min_stop_adr": 0.5}},
        "Q5_market": {"base": {}, "qqq_10_20": {"market_filter": "qqq_10_20"}},
        "Q6_portfolio": {"base": {}, "risk025": {"risk_pct": 0.0025}, "risk1": {"risk_pct": 0.01},
                         "pos20": {"max_positions": 20}},
    },
    "parabolic_short": {
        "Q1_setup": {"base": {}, "move1": {"ps_move_small": 1.0}, "move2": {"ps_move_small": 2.0},
                     "up5": {"ps_up_days": 5}, "win10": {"ps_window": 10},
                     "large100": {"ps_move_large": 1.0}},
        "Q2_entry": {"base": {}, "low_break": {"ps_entry": "low_break"}},
        "Q3_exit": {"base": {}, "target20": {"ps_target": 20}},
        "Q4_universe": {"base": {}, "dv2m": {"min_dollar_volume": 2e6},
                        "dv20m": {"min_dollar_volume": 2e7}, "price3": {"min_price": 3}},
    },
}
BORROW = {"borrow10": 1000.0, "borrow30": 3000.0, "borrow100": 10000.0}


def load_cfg() -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    return {s["id"]: s for s in cfg["strategies"] if s["family"] == "qullamaggie"}


def design(lab: Lab, setup: str, only: str | None) -> None:
    sid = IDS[setup]
    out = SNAP / sid
    out.mkdir(parents=True, exist_ok=True)
    f = out / "design_trials.csv"
    base = {"mode": setup}
    # replay adoptions recorded so far (questions run in order)
    adopted_file = out / "design_adopted.json"
    adopted = json.loads(adopted_file.read_text()) if adopted_file.exists() else {}
    for q, variants in QUESTIONS[setup].items():
        if q in adopted and q != only:
            base.update(adopted[q]["over"])
            continue
        if only and q != only:
            continue
        rows, runs = [], {}
        for k, v in variants.items():
            res = lab.run({**base, **v})
            runs[k] = res
            row = dev_row(lab, res, k, q, {**base, **v})
            rows.append(row)
            pd.DataFrame([{"logged_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
                           **row}]).to_csv(f, mode="a", header=not f.exists(), index=False,
                                           float_format="%.6g")
        df = pd.DataFrame(rows).set_index("label")
        inc = active(runs["base"], lab.spy).loc[DEV_START:DEV_END]
        yb = inc.groupby(inc.index.year).mean()
        df["yrs_beat_base"] = [float((active(runs[k], lab.spy).loc[DEV_START:DEV_END]
                                      .groupby(inc.index.year).mean() > yb).mean())
                               for k in df.index]
        ok = (df["sel_ir"] > df.loc["base", "sel_ir"]) & \
             (df["sel_ir_10"] > df.loc["base", "sel_ir_10"]) & (df["yrs_beat_base"] >= 0.5) & \
             (df["expectancy_r"] > df.loc["base", "expectancy_r"]) & \
             (df["n_trades"] >= max(100, 0.5 * df.loc["base", "n_trades"])) & \
             ~df.index.str.contains("oracle")
        pick = df[ok]["sel_ir"].idxmax() if ok.any() else "base"
        adopted[q] = {"pick": pick, "over": variants[pick]}
        adopted_file.write_text(json.dumps(adopted, indent=1))
        base.update(variants[pick])
        cols = ["sharpe", "cagr", "max_dd", "sel_ir", "sel_ir_10", "sel_ann", "yrs_beat_base",
                "expo", "n_trades", "win_rate", "avg_win_r", "avg_loss_r", "expectancy_r",
                "expectancy_r_gross", "median_days", "days_win", "share_pnl_top5pct"]
        print(f"== {setup} {q}: adopted {pick}")
        print(df[cols].round(3).to_string())
        if setup == "parabolic_short" and q == "Q1_setup":
            for k, b in BORROW.items():
                res = lab.run({**base, "costs": {"borrow_bps_year": b}})
                r = dev_row(lab, res, k, "borrow_sensitivity", {**base, "borrow": b})
                print(k, {x: round(r[x], 3) if isinstance(r[x], float) else r[x]
                          for x in ("sharpe", "cagr", "expectancy_r")})
    print("design base now:", base)


# ------------------------------------------------------------------------ baselines
def baselines(lab: Lab, p: dict) -> dict[str, pd.Series]:
    """EW eligible universe (daily, no costs) and top-momentum holding (10 names, monthly,
    20 bp per unit of turnover) on the same universe and ADR filter."""
    pp = qm._p(p)
    B = qm.base_features(lab.panel, pp)
    elig = B["elig"] & (np.nan_to_num(B["adr"]) >= pp["adr_min"] / 100)
    C = pd.DataFrame(B["C"], index=lab.panel.index).ffill(limit=5)
    r = C.pct_change(fill_method=None).to_numpy()
    e = np.vstack([np.zeros((1, elig.shape[1]), bool), elig[:-1]])
    with np.errstate(invalid="ignore"):
        ew = np.nanmean(np.where(e & np.isfinite(r), r, np.nan), axis=1)
    ew = pd.Series(np.nan_to_num(ew), index=lab.panel.index)
    rank = qm.momentum_ranks(lab.panel, B, pp["mom_windows"])
    idx = lab.panel.index
    ends = set(pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max())
    W = np.zeros(elig.shape)
    cur = np.zeros(elig.shape[1])
    for t in range(len(idx)):
        if idx[t] in ends:
            sc = np.where(elig[t], np.nan_to_num(rank[t], nan=-1), -1)
            top = np.argsort(-sc)[:10]
            cur = np.zeros(elig.shape[1])
            cur[top[sc[top] > 0]] = 0.1
        W[t] = cur
    held = np.vstack([np.zeros((1, W.shape[1])), W[:-1]])
    gross = np.nansum(held * np.nan_to_num(r), axis=1)
    turn = np.abs(np.diff(W, axis=0, prepend=0)).sum(axis=1)
    mom = pd.Series(gross - turn * 20 / 1e4, index=idx)
    return {"EW eligible universe (price, $vol, ADR)": ew,
            "top-10 momentum, monthly, same universe": mom}


def by_period(r: pd.Series, spy: pd.Series) -> dict:
    return {n: rel_stats(r.loc[a:b], spy) if len(r.loc[a:b]) > 60 else None
            for n, a, b in PERIODS}


def yearly(r: pd.Series, spy: pd.Series) -> list[dict]:
    df = pd.DataFrame({"s": r, "b": spy.reindex(r.index).fillna(0.0)})
    g = df.groupby(df.index.year)
    return [{"year": int(y), "strategy": float((1 + x["s"]).prod() - 1),
             "spy": float((1 + x["b"]).prod() - 1)} for y, x in g]


# --------------------------------------------------------------------------- report
def report(lab: Lab, setup: str) -> dict:
    sid = IDS[setup]
    cfg = load_cfg()[sid]
    out = SNAP / sid
    out.mkdir(parents=True, exist_ok=True)
    base = dict(cfg["params"])
    grid = cfg["local_research"]["grid"]
    from quantdesk.research import _expand, _grid

    combos = _grid(grid)
    dfile = out / "design_trials.csv"      # distinct variants run (repeats are not new trials)
    n_design = pd.read_csv(dfile)["over"].nunique() if dfile.exists() else 0
    n_trials = n_design + len(combos)
    mats = {1.0: {}, 2.0: {}}
    gross, act, rows = {}, {}, []
    for c in combos:
        res = lab.run({**base, **_expand(c)}, costs=(1.0, 2.0))
        k = validation.combo_key(c)
        for m in (1.0, 2.0):
            mats[m][k] = res[f"r{m:g}"]
        act[k] = active(res, lab.spy)
        gross[k] = res["gl"] + res["gs"]
        tr = res["trades"]
        rows.append({"params": k, **{f"dev_{x}": y for x, y in rel_stats(
            res["r1"].loc[DEV_START:DEV_END], lab.spy).items()},
            "dev_sel_ir": ir(act[k].loc[DEV_START:DEV_END]),
            "dev_sharpe_2x": validation.annual_sharpe(res["r2"].loc[DEV_START:DEV_END]),
            **{x: trade_profile(tr[tr["entry"] <= DEV_END] if len(tr) else tr, 23.0).get(x)
               for x in ("n_trades", "win_rate", "expectancy_r")}})
    settings = {**validation.load_settings(), "expanding": True, "train_years": 3}
    g = pd.DataFrame(gross)
    chosen = {k: base[k] for k in combos[0]}
    V = {}
    for name, mat, sl in (("dev_5bp_model", mats[1.0], (DEV_START, DEV_END)),
                          ("dev_double_cost", mats[2.0], (DEV_START, DEV_END)),
                          ("dev_active_vs_spy", act, (DEV_START, DEV_END)),
                          ("full_base_cost", mats[1.0], (DEV_START, None)),
                          ("full_active_vs_spy", act, (DEV_START, None))):
        m = pd.DataFrame(mat).loc[sl[0]:sl[1]]
        V[name] = validation.validate(m, combos, grid=grid, chosen=chosen, n_trials=n_trials,
                                      settings=settings, gross=g.loc[m.index])
    wf = {}
    for name, mat in (("oos_base", mats[1.0]), ("oos_double", mats[2.0]), ("oos_active", act)):
        w = validation.walk_forward(pd.DataFrame(mat).loc[DEV_START:], combos, grid=grid,
                                    train_years=3, expanding=True,
                                    switch_cost_bps=settings["switch_cost_bps"], gross=g)
        wf[name] = w.returns
    final = lab.run(base, costs=(1.0, 2.0))
    tr = final["trades"]
    r1, r2 = final["r1"], final["r2"]
    a1 = active(final, lab.spy)
    isp = idle_spy(final, lab.spy)
    hold = tr[tr["entry"] >= HOLDOUT_START] if len(tr) else tr
    dev = tr[tr["entry"] <= DEV_END] if len(tr) else tr
    rep = {"strategy_id": sid, "n_trials_total": n_trials, "n_design_trials": n_design,
           "n_final_grid": len(combos), "chosen": chosen, "validate": V,
           "walk_forward_oos": {"dev_2004_2023": {k: rel_stats(v.loc[:DEV_END], lab.spy)
                                                  for k, v in wf.items()},
                                "continued_into_holdout": {k: rel_stats(v.loc[HOLDOUT_START:],
                                                                        lab.spy)
                                                           for k, v in wf.items()},
                                "ir_bootstrap_dev": validation.sharpe_ci(
                                    wf["oos_active"].loc[:DEV_END]),
                                "sharpe_bootstrap_dev": validation.sharpe_ci(
                                    wf["oos_base"].loc[:DEV_END])},
           "chosen_by_period_base": by_period(r1, lab.spy),
           "chosen_by_period_double": by_period(r2, lab.spy),
           "chosen_idle_spy_by_period": by_period(isp, lab.spy),
           "chosen_active_ir": {n: ir(a1.loc[a:b]) for n, a, b in PERIODS},
           "chosen_active_bootstrap": {"dev": validation.sharpe_ci(a1.loc[DEV_START:DEV_END]),
                                       "2010_2023": validation.sharpe_ci(
                                           a1.loc["2010-01-01":DEV_END]),
                                       "holdout": validation.sharpe_ci(a1.loc[HOLDOUT_START:])},
           "chosen_sharpe_bootstrap": {"dev": validation.sharpe_ci(r1.loc[DEV_START:DEV_END]),
                                       "holdout": validation.sharpe_ci(r1.loc[HOLDOUT_START:])},
           "trade_profile": {"all": trade_profile(tr), "dev": trade_profile(dev, 23.0),
                             "held_out": trade_profile(hold, 2.95)},
           "exposure": {"avg_gross_dev": float((final["gl"] + final["gs"])
                                               .loc[DEV_START:DEV_END].mean()),
                        "avg_positions_dev": float(final["npos"].loc[DEV_START:DEV_END].mean()),
                        "share_days_flat_dev": float((final["npos"].loc[DEV_START:DEV_END] == 0)
                                                     .mean())},
           "sim_stats": final["sim"],
           "downturns": downturn_table(r1, lab.spy, final["gl"] + final["gs"]),
           "downturns_idle_spy": downturn_table(isp, lab.spy, pd.Series(1.0, isp.index)),
           "tails_dev": tail_stats(r1.loc[DEV_START:DEV_END], lab.spy),
           "tails_idle_spy_dev": tail_stats(isp.loc[DEV_START:DEV_END], lab.spy),
           "yearly": yearly(r1.loc[DEV_START:], lab.spy),
           "yearly_idle_spy": yearly(isp.loc[DEV_START:], lab.spy)}
    comp = {"SPY": lab.spy, **baselines(lab, base), "this setup, idle capital in SPY": isp}
    rep["comparison"] = {k: {"dev": rel_stats(v.loc[DEV_START:DEV_END], lab.spy),
                             "2010-2023": rel_stats(v.loc["2010-01-01":DEV_END], lab.spy),
                             "held_out": rel_stats(v.loc[HOLDOUT_START:], lab.spy)}
                         for k, v in comp.items()}
    pbf = SNAP / "pullback_stocks_st" / "validation.json"
    if pbf.exists():
        pv = json.loads(pbf.read_text())
        rep["comparison"]["pullback_stocks_st (its snapshot, S&P 500, 2001-2021 design)"] = {
            "chosen_by_period_5bp": pv.get("chosen_by_period_5bp")}
    sens = {}
    for k, v in ({"entry_stop_adr": {"entry_stop": "adr"},
                  "entry_stop_oracle_lookahead": {"entry_stop": "oracle"},
                  "market_filter_qqq": {"market_filter": "qqq_10_20"},
                  "no_guards": {"guards": False}} if setup != "parabolic_short" else
                 {**{b: {"costs": {"borrow_bps_year": x}} for b, x in BORROW.items()},
                  "entry_stop_oracle_lookahead": {"entry_stop": "oracle"},
                  "no_guards": {"guards": False}}).items():
        res = lab.run({**base, **v})
        t2 = res["trades"]
        sens[k] = {"dev": rel_stats(res["r1"].loc[DEV_START:DEV_END], lab.spy),
                   "held_out": rel_stats(res["r1"].loc[HOLDOUT_START:], lab.spy),
                   "dev_sel_ir": ir(active(res, lab.spy).loc[DEV_START:DEV_END]),
                   "trades": trade_profile(t2[t2["entry"] <= DEV_END] if len(t2) else t2, 23.0)}
    rep["sensitivity"] = sens
    # headline for the dashboard and the docs
    wfa = rep["walk_forward_oos"]
    rep["headline"] = {
        "source": "local store (Yahoo daily, no delisted stocks)",
        "run_date": datetime.now(UTC).strftime("%Y-%m-%d"),
        "dev": [DEV_START, DEV_END], "held_out_from": HOLDOUT_START,
        "wf_oos_sharpe": wfa["sharpe_bootstrap_dev"]["sharpe"],
        "wf_oos_sharpe_ci": [wfa["sharpe_bootstrap_dev"]["lo"], wfa["sharpe_bootstrap_dev"]["hi"]],
        "wf_oos_ir": wfa["ir_bootstrap_dev"]["sharpe"],
        "wf_oos_ir_ci": [wfa["ir_bootstrap_dev"]["lo"], wfa["ir_bootstrap_dev"]["hi"]],
        "deflated_sharpe": V["dev_5bp_model"]["deflated_sharpe"], "n_trials": n_trials,
        "holdout_sharpe": rep["chosen_sharpe_bootstrap"]["holdout"]["sharpe"],
        "holdout_cagr": (rep["chosen_by_period_base"]["held-out 2024+"] or {}).get("cagr"),
        "dev_cagr": rep["chosen_by_period_base"]["dev 2001-2023"]["cagr"],
        "dev_max_dd": rep["chosen_by_period_base"]["dev 2001-2023"]["max_dd"],
        "win_rate": rep["trade_profile"]["all"].get("win_rate"),
        "expectancy_r": rep["trade_profile"]["all"].get("expectancy_r"),
        "trades_per_year": rep["trade_profile"]["all"].get("trades_per_year")}
    (out / "validation.json").write_text(json.dumps(validation.json_safe(rep), indent=1))
    pd.DataFrame(rows).to_csv(out / "trials.csv", index=False, float_format="%.6g")
    ser = pd.DataFrame({"oos_net_base": wf["oos_base"], "oos_net_double": wf["oos_double"],
                        "chosen_net_base": r1, "chosen_net_double": r2,
                        "chosen_gross_exposure": final["gl"] + final["gs"],
                        "chosen_positions": final["npos"]}).loc[DEV_START:]
    ser.index.name = "date"
    ser.to_csv(out / "series.csv", float_format="%.6g")
    tr[["ticker", "setup", "entry", "exit", "days", "r_mult", "reason"]].to_csv(
        out / "trades.csv", index=False, float_format="%.4g")
    meta = {"strategy_id": sid, "family": "qullamaggie", "mode": setup,
            "data_source": "local store: Yahoo daily OHLCV (adjusted OHLC, close_raw, volume)",
            "date_range": [lab.panel.info["start"], lab.panel.info["end"]],
            "evaluation_range": [DEV_START, lab.panel.info["end"]],
            "design_window": [DEV_START, DEV_END], "held_out_from": HOLDOUT_START,
            "universe": lab.panel.info["universe"], "n_tickers": lab.panel.info["n_tickers"],
            "costs": {**qm._p(base)["costs"], "capital": qm._p(base)["capital"],
                      "double_cost": "all cost terms x 2 (cost_mult 2)"},
            "benchmark": "SPY (adjusted close, total return)",
            "validation_settings": settings, "n_trials_counted": n_trials,
            "base_params": base, "grid": grid,
            "run_date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "known_biases": qm.KNOWN_BIASES,
            "command": f"python scripts/research_qullamaggie.py report {setup}"}
    (out / "meta.json").write_text(json.dumps(validation.json_safe(meta), indent=1))
    log.info("written %s", out)
    return rep


# ----------------------------------------------------------------------- diagnostics
def diag(lab: Lab) -> dict:
    """Survivorship (tickers alive in year Y that are gone by Y+k), eligible counts, data
    guards' effect on signals, spread model vs Corwin-Schultz on traded names."""
    P = lab.panel
    idx = P.index
    has = np.isfinite(P.C)
    first = np.argmax(has, axis=0)
    last = len(idx) - 1 - np.argmax(has[::-1], axis=0)
    fy, ly = idx[first].year.to_numpy(), idx[last].year.to_numpy()
    end_ok = idx[last] >= idx[-1] - pd.Timedelta(days=10)
    surv = []
    p0 = qm._p({})
    B = qm.base_features(P, p0)
    eligy = pd.DataFrame(B["elig"], index=idx).groupby(idx.year).any()
    for y in range(2000, 2024):
        alive = (fy <= y) & (ly >= y)
        el = eligy.loc[y].to_numpy() if y in eligy.index else np.zeros(len(P.cols), bool)
        surv.append({"year": y, "alive": int(alive.sum()), "eligible_any_day": int(el.sum()),
                     **{f"gone_by_Y+{k}": int((alive & ~end_ok & (ly <= y + k)).sum())
                        for k in (1, 3, 5)},
                     "share_gone_5y": float((alive & ~end_ok & (ly <= y + 5)).sum()
                                            / max(1, alive.sum()))})
    # guards: signals with and without
    gd = {"n_bad_bars_dropped": B["n_bad_bars"],
          "ticker_days_locked": int(B["guard"].sum())}
    for mode in ("breakout", "ep", "parabolic_short"):
        cnt = {}
        for gflag in (True, False):
            pp = qm._p({"mode": mode, "guards": gflag})
            Bx = qm.base_features(P, pp)
            S = {"breakout": qm.breakout_signals, "ep": qm.ep_signals,
                 "parabolic_short": qm.ps_signals}[mode](P, Bx, pp)
            cnt[gflag] = int(S["mask"].sum())
        gd[mode] = {"signals_with_guards": cnt[True], "signals_without": cnt[False],
                    "removed": cnt[False] - cnt[True]}
    # Corwin & Schultz (2012) two-day spread estimate on breakout signal days vs our model
    pp = qm._p({"mode": "breakout"})
    S = qm.breakout_signals(P, B, pp)
    ts, js = np.nonzero(S["mask"])
    H, L = B["H"], B["L"]
    k = 3 - 2 * np.sqrt(2)
    est, mod = [], []
    for t, j in zip(ts, js, strict=True):
        if t < 1:
            continue
        h1, h0, l1, l0 = H[t, j], H[t - 1, j], L[t, j], L[t - 1, j]
        beta = np.log(h1 / l1) ** 2 + np.log(h0 / l0) ** 2
        gam = np.log(max(h1, h0) / min(l1, l0)) ** 2
        alpha = (np.sqrt(2 * beta) - np.sqrt(beta)) / k - np.sqrt(gam / k)
        s = 2 * (np.exp(alpha) - 1) / (1 + np.exp(alpha))
        est.append(max(s, 0.0))
        mod.append(2 * qm.half_spread(float(P.R[t, j]), float(B["dv"][t, j]), pp["costs"]))
    est, mod = np.array(est), np.array(mod)
    sp = {"n": int(len(est)), "cs_median_full_spread": float(np.nanmedian(est)),
          "cs_mean_full_spread": float(np.nanmean(est)),
          "model_median_full_spread": float(np.median(mod)),
          "model_mean_full_spread": float(np.mean(mod)),
          "note": "Corwin-Schultz is biased upward for volatile stocks (it reads intraday "
                  "volatility as spread); it is an upper-bound check."}
    res = {"survivorship": surv, "guards": gd, "spread_check": sp,
           "store_tickers": len(P.cols),
           "tickers_ending_before_store_end": int((~end_ok).sum())}
    f = SNAP / "qm_breakout" / "diagnostics.json"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(validation.json_safe(res), indent=1))
    print(pd.DataFrame(surv).to_string())
    print(json.dumps(validation.json_safe({k: v for k, v in res.items() if k != "survivorship"}),
                     indent=1))
    return res


def inspect(lab: Lab, setup: str, n: int = 12, seed: int = 1) -> None:
    """Console only: bars around a random sample of the biggest winning trades."""
    cfg = load_cfg()[IDS[setup]]
    res = lab.run(dict(cfg["params"]))
    tr = res["trades"].sort_values("r_mult", ascending=False).head(40)
    smp = tr.sample(min(n, len(tr)), random_state=seed)
    P = lab.panel
    col = {c: i for i, c in enumerate(P.cols)}
    for _, x in smp.iterrows():
        j = col[x["ticker"]]
        e = P.index.get_loc(pd.Timestamp(x["entry"]))
        xe = P.index.get_loc(pd.Timestamp(x["exit"])) if isinstance(x["exit"], str) else e + 5
        lo, hi = max(0, e - 3), min(len(P.index), xe + 2)
        df = pd.DataFrame({"O": P.O[lo:hi, j], "H": P.H[lo:hi, j], "L": P.L[lo:hi, j],
                           "C": P.C[lo:hi, j], "V": P.V[lo:hi, j], "raw": P.R[lo:hi, j]},
                          index=P.index[lo:hi].date)
        print(f"\n### {x['ticker']} {x['setup']} entry {x['entry']} exit {x['exit']} "
              f"R {x['r_mult']:.1f} days {x['days']} {x['reason']}")
        print(df.iloc[:6].round(3).to_string())
        if len(df) > 12:
            print("  ...")
        print(df.iloc[-4:].round(3).to_string() if len(df) > 6 else "")
        c = df["C"].to_numpy()
        print("  max |1-day move| in window: %.1f%%" % (100 * np.nanmax(np.abs(np.diff(c)
                                                                               / c[:-1]))))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=["diag", "design", "report", "inspect", "all"])
    ap.add_argument("setup", nargs="?")
    ap.add_argument("question", nargs="?")
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    lab = Lab()
    setups = [args.setup] if args.setup else list(IDS)
    if args.command == "diag":
        diag(lab)
    elif args.command == "design":
        for s in setups:
            design(lab, s, args.question)
    elif args.command == "inspect":
        for s in setups:
            inspect(lab, s)
    elif args.command in ("report", "all"):
        if args.command == "all":
            diag(lab)
        for s in setups:
            report(lab, s)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
