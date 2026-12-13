"""Design research and benchmark-relative report for the momentum pullback (``trend_pullback``).

    python scripts/research_pullback.py design [Q1_trigger]   # design questions (design window)
    python scripts/research_pullback.py report                # final report incl. held-out years

Data: the local store, point-in-time S&P 500 members (``pullback.research_data``). Design
questions are judged only on data up to ``DESIGN_END``; ``report`` is the one-off final check
that also reads the held-out years. Every backtest run here is logged as a trial in
``<out>/design_trials.csv`` (append-only), so the deflated Sharpe can count all of them.
Outputs are results only (statistics and daily strategy returns), never prices.
"""

from __future__ import annotations

import argparse
import json
import logging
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
from quantdesk.strategies import pullback as pb  # noqa: E402

log = logging.getLogger("research_pullback")
SID = "pullback_stocks_st"
OUT = ROOT / "history" / "snapshots" / "local-2026-12" / SID
DESIGN_START, DESIGN_END, HOLDOUT_START = "2001-01-01", "2021-12-31", "2022-01-01"
PERIODS = [("2001-2007", "2001-01-01", "2007-12-31"), ("2008-2009", "2008-01-01", "2009-12-31"),
           ("2010-2019", "2010-01-01", "2019-12-31"), ("2020-2021", "2020-01-01", "2021-12-31"),
           ("2010-2021", "2010-01-01", "2021-12-31"), ("2001-2021", "2001-01-01", "2021-12-31"),
           ("held-out 2022+", "2022-01-01", "2099-12-31")]
DOWNTURNS = [("2000-02 bear", "2000-03-24", "2002-10-09"),
             ("2007-09 GFC", "2007-10-09", "2009-03-09"),
             ("2011 debt ceiling", "2011-04-29", "2011-10-03"),
             ("2015-16 China/oil", "2015-07-20", "2016-02-11"),
             ("Q4 2018", "2018-09-20", "2018-12-24"),
             ("Feb-Mar 2020", "2020-02-19", "2020-03-23"),
             ("2022 bear", "2022-01-03", "2022-10-12"),
             ("Aug-Oct 2023", "2023-07-31", "2023-10-27"),
             ("Feb-Apr 2025", "2025-02-19", "2025-04-08")]


# ----------------------------------------------------------------------------- data/runs
class Lab:
    """Data plus a logged, cached backtest of any parameter set."""

    def __init__(self, base: dict, cost_bps: float, out: Path = OUT, start="2000-01-01"):
        t0 = time.time()
        self.base = base
        self.cost = cost_bps
        self.px, self.uni, self.info = pb.research_data(base, "local", start)
        self.spy = self.px["SPY"].pct_change(fill_method=None).fillna(0.0)
        self.out = out
        self.out.mkdir(parents=True, exist_ok=True)
        self.trials_file = out / "design_trials.csv"
        log.info("data %s in %.0fs", self.px.shape, time.time() - t0)

    def run(self, over: dict, *, label: str, question: str, log_trial: bool = True,
            costs=(1.0, 2.0)) -> dict:
        over = dict(over)
        delay = int(over.pop("_delay", 0))     # diagnostic: act `delay` closes after the signal
        p = {**self.base, **over}
        o = pb.run(self.px, p, universe=self.uni, detail=True)
        if delay:
            o.weights = o.weights.shift(delay).fillna(0.0)
            over["_delay"] = delay
        used = o.weights.columns[(o.weights.abs() > 0).any()]
        res = {"params": p, "over": over, "trades": pd.DataFrame(o.extras.get("all_trades", []))}
        for m in costs:
            bt = run_backtest(self.px[used], o.weights[used], self.cost * m)
            r = bt.returns.reindex(self.px.index).fillna(0.0)
            res[f"r{m:g}"] = r
            if m == costs[0]:
                g = bt.weights.abs().sum(axis=1).reindex(self.px.index).fillna(0.0)
                spy_w = (bt.weights["SPY"] if "SPY" in bt.weights else 0.0)
                res["gross"] = g
                res["stock_gross"] = (g - (spy_w.reindex(self.px.index).fillna(0.0)
                                           if not np.isscalar(spy_w) else 0.0))
                res["turnover"] = float(bt.turnover.mean() * 252)
        if log_trial:
            self._log(res, label, question)
        return res

    def _log(self, res, label, question):
        r = res["r1"].loc[DESIGN_START:DESIGN_END]
        r10 = res["r1"].loc["2010-01-01":DESIGN_END]
        tr = res["trades"]
        tr = tr[tr["entry"] <= DESIGN_END] if len(tr) else tr
        row = {"logged_at": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
               "question": question, "label": label,
               "over": json.dumps(res["over"], sort_keys=True, default=str),
               **{f"d_{k}": v for k, v in rel_stats(r, self.spy).items()},
               **{f"d10_{k}": v for k, v in rel_stats(r10, self.spy).items()},
               "d_sharpe_2x": validation.annual_sharpe(res["r2"].loc[DESIGN_START:DESIGN_END]),
               "d_exposure": float(res["stock_gross"].loc[DESIGN_START:DESIGN_END].mean()),
               **{f"d_{k}": v for k, v in trade_profile(tr).items()}}
        df = pd.DataFrame([row])
        df.to_csv(self.trials_file, mode="a", header=not self.trials_file.exists(), index=False,
                  float_format="%.6g")


# ---------------------------------------------------------------------------- statistics
def rel_stats(r: pd.Series, spy: pd.Series) -> dict:
    """Absolute and SPY-relative statistics of a daily return series."""
    r = r.dropna()
    if len(r) < 30:
        return {}
    b = spy.reindex(r.index).fillna(0.0)
    m = metrics.summary(r)
    a = r - b
    beta = float(np.cov(r, b)[0, 1] / b.var()) if b.var() > 0 else 0.0
    alpha = float((r.mean() - beta * b.mean()) * 252)
    te = float(a.std() * np.sqrt(252))
    up, dn = b > 0, b < 0
    bm = metrics.summary(b)
    return {"sharpe": m["sharpe"], "cagr": m["cagr"], "max_dd": m["max_drawdown"],
            "vol": m["vol"], "spy_cagr": bm["cagr"], "excess_cagr": m["cagr"] - bm["cagr"],
            "ir": float(a.mean() * 252 / te) if te > 0 else None, "alpha": alpha,
            "beta": beta,
            "beta_down_days": float(np.cov(r[dn], b[dn])[0, 1] / b[dn].var()) if dn.sum() > 2
            else None,
            "up_capture": float(r[up].mean() / b[up].mean()) if up.any() else None,
            "down_capture": float(r[dn].mean() / b[dn].mean()) if dn.any() else None}


def trade_profile(tr: pd.DataFrame) -> dict:
    if tr is None or not len(tr):
        return {"n_trades": 0}
    ret, days = tr["ret"].to_numpy(), tr["days"].to_numpy()
    win = ret > 0
    years = max(1.0, (pd.Timestamp(tr["entry"].max()) - pd.Timestamp(tr["entry"].min())).days
                / 365.25)
    rm = tr["r_mult"].dropna()
    am = tr["atr_mult"].dropna()
    return {"n_trades": int(len(tr)), "trades_per_year": len(tr) / years,
            "win_rate": float(win.mean()), "avg_win": float(ret[win].mean()) if win.any() else None,
            "avg_loss": float(ret[~win].mean()) if (~win).any() else None,
            "avg_ret": float(ret.mean()),
            "expectancy_r": float(rm.mean()) if len(rm) else None,
            "avg_win_atr": float(am[am > 0].mean()) if (am > 0).any() else None,
            "avg_loss_atr": float(am[am <= 0].mean()) if (am <= 0).any() else None,
            "avg_loss_r": float(rm[rm <= 0].mean()) if (rm <= 0).any() else None,
            "avg_win_r": float(rm[rm > 0].mean()) if (rm > 0).any() else None,
            "median_days": float(np.median(days)), "p90_days": float(np.quantile(days, 0.9)),
            "max_days": int(days.max()),
            "days_win": float(days[win].mean()) if win.any() else None,
            "days_loss": float(days[~win].mean()) if (~win).any() else None,
            "from_low_atr": float(tr["from_low_atr"].dropna().median())
            if tr["from_low_atr"].notna().any() else None,
            "to_high": float(tr["to_high"].dropna().median())
            if tr["to_high"].notna().any() else None}


def selection(res: dict, spy: pd.Series) -> pd.Series:
    """Active return of the book with idle capital in SPY: the stock book's net return minus
    SPY's return on the capital it occupies (SPY's own trading costs ignored)."""
    return res["r1"] - res["stock_gross"].shift(1).fillna(0.0) * spy.reindex(res["r1"].index)


def ir(a: pd.Series) -> float | None:
    a = a.dropna()
    return float(a.mean() / a.std() * np.sqrt(252)) if len(a) > 30 and a.std() > 0 else None


def yearly_sharpes(r: pd.Series) -> pd.Series:
    return r.groupby(r.index.year).apply(validation.annual_sharpe)


def compare(lab: Lab, runs: dict[str, dict], incumbent: str, metric: str = "ir") -> pd.DataFrame:
    """Design-window table for one question: full window, 2010-21, yearly wins vs incumbent,
    and a walk-forward (expanding, 'best' on the training Sharpe) choice among the variants."""
    rows = []
    b = selection(runs[incumbent], lab.spy).loc[DESIGN_START:DESIGN_END]
    for k, res in runs.items():
        r = res["r1"].loc[DESIGN_START:DESIGN_END]
        tr = res["trades"]
        tr = tr[tr["entry"] <= DESIGN_END] if len(tr) else tr
        a = selection(res, lab.spy).loc[DESIGN_START:DESIGN_END]
        ya = a.groupby(a.index.year).mean() > b.groupby(b.index.year).mean()
        y10 = ya[ya.index >= 2010]
        s, s10 = rel_stats(r, lab.spy), rel_stats(r.loc["2010":], lab.spy)
        tp = trade_profile(tr)
        rows.append({"variant": k, "sel_ir": ir(a), "sel_ir_10": ir(a.loc["2010":]),
                     "sel_ann": float(a.mean() * 252), "sel_ann_10": float(a.loc["2010":].mean()
                                                                           * 252),
                     "sharpe": s["sharpe"], "cagr": s["cagr"], "max_dd": s["max_dd"],
                     "beta": s["beta"], "sharpe_10": s10["sharpe"], "cagr_10": s10["cagr"],
                     "sharpe_2x": validation.annual_sharpe(
                         res["r2"].loc[DESIGN_START:DESIGN_END]),
                     "expo": float(res["stock_gross"].loc[DESIGN_START:DESIGN_END].mean()),
                     "yrs_beat_inc": float(ya.mean()), "yrs_beat_inc_10": float(y10.mean()),
                     **{x: tp.get(x) for x in ("n_trades", "win_rate", "avg_win", "avg_loss",
                                               "expectancy_r", "median_days", "days_win",
                                               "days_loss", "from_low_atr", "to_high")}})
    df = pd.DataFrame(rows).set_index("variant")
    if len(runs) > 1:
        mat = pd.DataFrame({k: (selection(v, lab.spy) if metric == "ir" else v["r1"]).loc[
            DESIGN_START:DESIGN_END] for k, v in runs.items()})
        combos = [{"v": k} for k in runs]
        mat.columns = [validation.combo_key(c) for c in combos]
        wf = validation.walk_forward(mat, combos, selection="best", train_years=3,
                                     expanding=True, switch_cost_bps=0)
        picks = pd.Series([f["v"] for f in wf.folds["params"]]).value_counts()
        df["wf_picked"] = picks.reindex(df.index).fillna(0).astype(int)
        df.attrs["wf_oos"] = wf.summary["oos_sharpe"]
    return df


# ------------------------------------------------------------------------- benchmarks
def momentum_hold(lab: Lab, p: dict, rebalance: str = "ME") -> pd.Series:
    """Control: hold the top-``slots`` leaders (same score and filters), equal weight,
    rebalanced monthly, no pullback timing."""
    S = pb._setup(lab.px, [c for c in lab.uni.eligible.columns if c in lab.px.columns],
                  pb._p({**p, "trigger": "none"}), lab.uni)
    cols = [c for c in lab.uni.eligible.columns if c in lab.px.columns]
    idx = lab.px.index
    W = np.zeros((len(idx), len(cols)))
    ends = set(pd.Series(idx, index=idx).groupby([idx.year, idx.month]).max())
    cur = np.zeros(len(cols))
    for t in range(len(idx)):
        if idx[t] in ends:
            ok = S["leader"][t]
            sc = np.where(ok, S["rank"][t], -np.inf)
            k = int(min(p["slots"], ok.sum()))
            cur = np.zeros(len(cols))
            if k:
                cur[np.argsort(-sc)[:k]] = 1.0 / p["slots"]
        W[t] = cur
    w = pd.DataFrame(W, index=idx, columns=cols)
    used = w.columns[(w > 0).any()]
    return run_backtest(lab.px[used], w[used], lab.cost).returns.reindex(idx).fillna(0.0)


def ew_universe(lab: Lab) -> pd.Series:
    """Equal weight of the eligible point-in-time members (daily rebalanced, no costs)."""
    r = lab.px[lab.uni.eligible.columns].pct_change(fill_method=None)
    e = lab.uni.eligible.shift(1).fillna(False).astype(bool)
    return r.where(e).mean(axis=1).fillna(0.0)


def downturn_table(r: pd.Series, spy: pd.Series, gross: pd.Series) -> list[dict]:
    rows = []
    for name, a, b in DOWNTURNS:
        x, s = r.loc[a:b], spy.loc[a:b]
        if len(x) < 5:
            continue
        rows.append({"window": name, "start": a, "end": b,
                     "strategy": float((1 + x).prod() - 1), "spy": float((1 + s).prod() - 1),
                     "strategy_max_dd": float(metrics.drawdown(x).min()),
                     "avg_exposure": float(gross.loc[a:b].mean())})
    return rows


def tail_stats(r: pd.Series, spy: pd.Series) -> dict:
    s = spy.reindex(r.index).fillna(0.0)
    worst = s.nsmallest(20).index
    m12 = (1 + s).rolling(252).apply(np.prod, raw=True) - 1
    end = m12.idxmin()
    lo = r.index[max(0, r.index.get_loc(end) - 251)]
    dd = metrics.drawdown(r)
    trough = dd.idxmin()
    peak = (1 + r).cumprod().loc[:trough].idxmax()
    mo = (1 + r).resample("ME").prod() - 1
    eq = (1 + r).cumprod()
    roll3 = (eq.shift(-756) / eq - 1) - ((1 + s).cumprod().shift(-756) / (1 + s).cumprod() - 1)
    yr = pd.DataFrame({"s": r, "b": s}).groupby(r.index.year).apply(
        lambda g: (1 + g["s"]).prod() - (1 + g["b"]).prod())
    return {"return_in_spy_worst_20_days": float((1 + r.loc[worst]).prod() - 1),
            "spy_worst_20_days": float((1 + s.loc[worst]).prod() - 1),
            "spy_worst_12m": [str(lo.date()), str(end.date()), float(m12.min())],
            "strategy_in_spy_worst_12m": float((1 + r.loc[lo:end]).prod() - 1),
            "worst_day": [str(r.idxmin().date()), float(r.min())],
            "worst_month": [str(mo.idxmin().date()), float(mo.min())],
            "max_drawdown": [str(peak.date()), str(trough.date()), float(dd.min())],
            "share_years_beat_spy": float((yr > 0).mean()),
            "share_rolling_3y_beat_spy": float((roll3.dropna() > 0).mean())}


def by_period(r: pd.Series, spy: pd.Series) -> dict:
    return {n: rel_stats(r.loc[a:b], spy) if len(r.loc[a:b]) > 60 else None
            for n, a, b in PERIODS}


def before_table(lab: Lab) -> pd.DataFrame:
    """The strategy as it was before the rebuild (commit 0770f77): its own 60-name list, the same
    rule on point-in-time members, SPY and the 60 names held equally; from 2012 (as reported on
    the dashboard) and from 2000."""
    import subprocess
    import types

    src = subprocess.check_output(["git", "show", f"{OLD_COMMIT}:quantdesk/strategies/pullback.py"],
                                  cwd=ROOT, text=True)
    old = types.ModuleType("old_pullback")
    exec(compile(src.replace("from .base import", "from quantdesk.strategies.base import"),
                 "old_pullback", "exec"), old.__dict__)
    p_old = yaml.safe_load(subprocess.check_output(
        ["git", "show", f"{OLD_COMMIT}:config/strategies.yaml"], cwd=ROOT, text=True))
    p_old = next(x for x in p_old["strategies"] if x["id"] == SID)["params"]
    names = p_old["universe"]
    members = list(lab.uni.eligible.columns)
    from quantdesk import store as st

    mem = st.read_membership()
    rows = []
    for start in ("2012-01-01", "2000-01-01"):
        px = lab.px.loc[start:].copy()
        idx = px.index
        mask = pd.DataFrame(False, index=idx, columns=members)
        for r in mem.itertuples():
            if r.ticker in mask:
                e = r.end if pd.notna(r.end) else idx[-1] + pd.Timedelta(days=1)
                mask.loc[(idx >= r.start) & (idx < e), r.ticker] = True
        for label, uni, msk in (("old rule, its 60-name list", names, None),
                                ("old rule, point-in-time S&P 500", members, mask)):
            w, taken = _old_trades(old, px, {**p_old, "universe": uni}, msk)
            bt = run_backtest(px[w.columns], w, lab.cost)
            r = bt.returns
            tr = _old_pnl(px, w, taken)
            tot = tr["contrib"].sum()
            rows.append({"name": f"{label}, from {start[:4]}", **_bench(r, lab.spy),
                         "exposure": float(bt.weights.abs().sum(axis=1).mean()),
                         "round_trips": len(tr), "still_open": int(tr["open"].sum()),
                         "trades_per_year": len(tr) / (len(r) / 252),
                         "median_days": float(tr["days"].median()),
                         "mean_days": float(tr["days"].mean()),
                         "max_days": int(tr["days"].max()),
                         "share_trades_gt_1y": float((tr["days"] > 252).mean()),
                         "share_pnl_from_gt_1y": float(tr.loc[tr["days"] > 252, "contrib"].sum()
                                                       / tot) if tot else None,
                         "win_rate": float((tr["ret"] > 0).mean())})
        sub = px[[n for n in names if n in px]]
        ew = run_backtest(sub, sub.notna().astype(float).div(sub.notna().sum(axis=1), axis=0),
                          lab.cost).returns
        rows.append({"name": f"SPY, from {start[:4]}", **_bench(lab.spy.loc[idx[1]:], lab.spy)})
        rows.append({"name": f"60 names equal weight (daily rebalanced), from {start[:4]}",
                     **_bench(ew, lab.spy)})
    return pd.DataFrame(rows)


OLD_COMMIT = "0770f77"


def _bench(r: pd.Series, spy: pd.Series) -> dict:
    s = rel_stats(r, spy)
    return {"start": str(r.index[0].date()), "end": str(r.index[-1].date()),
            **{k: s[k] for k in ("cagr", "sharpe", "max_dd", "excess_cagr", "beta")},
            "total_return": float((1 + r).prod() - 1)}


def _old_trades(old, px, params, member):
    uni = [u for u in params["universe"] if u in px and px[u].notna().sum() > 300]
    n = len(px)
    allt = []
    for a in uni:
        s = px[a]
        f = s.rolling(params["fast"]).mean().to_numpy()
        sl = s.rolling(params["slow"]).mean().to_numpy()
        for tr in old._signals_for_asset(s.to_numpy(float), f, sl, params):
            if member is None or member[a].iloc[tr["entry"]]:
                allt.append({**tr, "ticker": a})
    slots = params["max_positions"]
    w = np.zeros((n, len(uni)))
    col = {a: i for i, a in enumerate(uni)}
    busy = np.zeros(n, int)
    taken = []
    for tr in sorted(allt, key=lambda x: (x["entry"], -x["strength"])):
        s, e = tr["entry"], tr["exit"]
        if (busy[s:e] >= slots).any() or (w[s:e, col[tr["ticker"]]] > 0).any():
            continue
        w[s:e, col[tr["ticker"]]] = 1.0 / slots
        busy[s:e] += 1
        taken.append(tr)
    return pd.DataFrame(w, index=px.index, columns=uni), taken


def _old_pnl(px, w, taken) -> pd.DataFrame:
    r = px[w.columns].pct_change(fill_method=None).fillna(0.0).to_numpy()
    n = len(px)
    cols = list(w.columns)
    rows = []
    for t in taken:
        j = cols.index(t["ticker"])
        s, e = t["entry"], min(t["exit"], n - 1)
        rows.append({"days": e - s, "open": t["exit"] >= n,
                     "contrib": float((w.iloc[s:e, j].to_numpy() * r[s + 1:e + 1, j]).sum()),
                     "ret": float(px[t["ticker"]].iloc[e] / px[t["ticker"]].iloc[s] - 1)})
    return pd.DataFrame(rows)


def leaders_in_bear_phases(lab: Lab, p: dict) -> list[dict]:
    """How many stocks qualify as leaders in bear phases, their sectors, and whether they kept
    beating SPY over the next 63 trading days (equal weight, from each month end)."""
    from quantdesk import store as st

    cols = list(lab.uni.eligible.columns)
    S = pb._setup(lab.px, cols, pb._p(p), lab.uni)
    sector = st.read_universe().set_index("ticker")["sector"].to_dict()
    idx = lab.px.index
    fwd = (lab.px[cols].shift(-63) / lab.px[cols] - 1).to_numpy()
    spy_f = (lab.px["SPY"].shift(-63) / lab.px["SPY"] - 1).to_numpy()
    out = []
    for name, a, b in DOWNTURNS:
        sel = (idx >= a) & (idx <= b)
        if not sel.any():
            continue
        rows = np.nonzero(sel)[0]
        n_lead = S["leader"][rows].sum(axis=1)
        n_pull = (S["leader"] & S["pulled"])[rows].sum(axis=1)
        sec = pd.Series([sector.get(cols[j]) or "unknown" for t in rows
                         for j in np.nonzero(S["leader"][t])[0]]).value_counts(normalize=True)
        me = [t for t in rows[::21] if np.isfinite(spy_f[t])]
        ex = [np.nanmean(fwd[t][S["leader"][t]]) - spy_f[t] for t in me if S["leader"][t].any()]
        out.append({"window": name, "avg_leaders": float(n_lead.mean()),
                    "min_leaders": int(n_lead.min()),
                    "avg_leaders_in_pullback": float(n_pull.mean()),
                    "top_sectors": sec.head(4).round(3).to_dict(),
                    "leaders_next_63d_minus_spy": float(np.mean(ex)) if ex else None})
    return out


# ----------------------------------------------------------------------------- commands
def _q(_base: dict, **variants) -> dict:
    return {k: {**_base, **v} for k, v in variants.items()}


_B2 = {"trigger": "ema_10_20"}
_B3 = {**_B2, "fail_days": 5}
_B4 = {**_B3, "score": "high52", "shock_filter": False}
_B5 = {**_B4, "high_window": 20}
# The design questions as they were run (Dec 2026), in order; each logged as trials.
QUESTIONS = {
    "Q1_trigger": (_q({}, reclaim_ema10={}, ema_10_20={"trigger": "ema_10_20"},
                      ema_10_50={"trigger": "ema_10_50"}, breakout5={"trigger": "breakout"},
                      none_control={"trigger": "none"}), "reclaim_ema10"),
    "Q2_exits": (_q(_B2, base={}, fail2={"fail_days": 2}, fail5={"fail_days": 5},
                    fail_off={"fail_days": 9999}, **{"fail_atr0.5": {"fail_atr": 0.5}},
                    trail_ema20={"trail": "ema20"}, trail_cross={"trail": "cross"},
                    trail_chand={"trail": "chandelier"}, stop_atr={"stop": "atr"},
                    stop_tighter={"stop": "tighter"}, breakeven={"breakeven": True},
                    **{"work0.5": {"work_atr": 0.5}}, work2={"work_atr": 2.0}), "base"),
    "Q3_filters": (_q(_B3, base={}, shock_off={"shock_filter": False},
                      no_break_200={"no_break_200": True}, trend_none={"trend_filter": "none"},
                      depth_pct={"depth_unit": "pct", "depth_min": 0.05, "depth_max": 0.2},
                      depth_1_12atr={"depth_min": 1.0, "depth_max": 12.0},
                      beat_mkt={"beat_market": True}, score_m121={"score": "mom_12_1"},
                      score_m6={"score": "mom_6"}, score_h52={"score": "high52"},
                      guards_off={"max_abs_move": 10, "spike_guard": False},
                      top10pct={"top_pct": 0.1}, top30pct={"top_pct": 0.3},
                      delay1_diag={}), "base"),   # delay1_diag ran without the delay (a slip)
    "Q4_portfolio": (_q(_B4, base={}, delay1_diag={"_delay": 1}, slots10={"slots": 10},
                        slots30={"slots": 30}, rank_tight={"rank_by": "tightness"},
                        new2={"max_new_per_day": 2}, new20={"max_new_per_day": 20},
                        inv_vol={"sizing": "inv_vol"}, reg_sma200={"regime": "sma200"},
                        reg_sma50={"regime": "sma50"}, reg_ema1020={"regime": "ema_10_20"},
                        reg_breadth={"regime": "breadth"},
                        reg_sma50_close={"regime": "sma50", "regime_exit": "close"},
                        hw20={"high_window": 20}, fromlow20={"max_days_from_low": 20},
                        top10={"top_pct": 0.1}), "base"),
    "Q5_lag_recheck": (_q(_B5, base={}, lag1={"lag": 1},
                          lag1_ema1050={"lag": 1, "trigger": "ema_10_50"},
                          lag1_reclaim={"lag": 1, "trigger": "reclaim_ema10"},
                          lag1_breakout={"lag": 1, "trigger": "breakout"},
                          lag1_none={"lag": 1, "trigger": "none"},
                          lag1_sma200={"lag": 1, "regime": "sma200"},
                          lag1_slots30={"lag": 1, "slots": 30},
                          lag1_failoff={"lag": 1, "fail_days": 9999},
                          lag1_shock_on={"lag": 1, "shock_filter": True}), "base"),
}


def load_cfg() -> tuple[dict, float]:
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    s = next(x for x in cfg["strategies"] if x["id"] == SID)
    return s, float(cfg["backtest"]["cost_bps"])


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("command", choices=["design", "report"])
    ap.add_argument("question", nargs="?")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")
    s, cost = load_cfg()
    base = {**s["params"]}
    if args.command == "design":
        # the design ran from the module defaults (no idle asset, no lag) plus the liquidity floor
        base = {**{k: v for k, v in pb.DEFAULTS.items() if k != "universe"},
                "min_price": base.get("min_price", 5),
                "min_dollar_volume": base.get("min_dollar_volume", 1e7)}
        lab = Lab(base, cost, Path(args.out))
        for q in ([args.question] if args.question else list(QUESTIONS)):
            variants, inc = QUESTIONS[q]
            runs = {k: lab.run(v, label=k, question=q) for k, v in variants.items()}
            df = compare(lab, runs, inc)
            print(f"== {q}  walk-forward OOS selection IR {df.attrs.get('wf_oos')}")
            print(df.round(3).T.to_string())
        return 0
    report(s, cost, Path(args.out))
    return 0


def report(s: dict, cost: float, out: Path) -> dict:
    """Final evaluation of the frozen design (reads the held-out years)."""
    from quantdesk.research import _expand, _grid

    base = {**s["params"]}
    lab = Lab(base, cost, out)
    grid = s["research"]["grid"]
    combos = _grid(grid)
    n_design = len(pd.read_csv(lab.trials_file)) if lab.trials_file.exists() else 0
    mats = {1.0: {}, 2.0: {}}
    gross, act, rows = {}, {}, []
    for c in combos:
        res = lab.run(_expand(c), label="final grid", question="final", log_trial=False)
        k = validation.combo_key(c)
        for m in (1.0, 2.0):
            mats[m][k] = res[f"r{m:g}"]
        act[k] = res["r1"] - lab.spy
        gross[k] = res["gross"]
        tp = trade_profile(res["trades"])
        rows.append({"params": k, **{f"full_{x}": y for x, y in rel_stats(
            res["r1"].loc[DESIGN_START:], lab.spy).items()},
            "sharpe_2x": validation.annual_sharpe(res["r2"].loc[DESIGN_START:]),
            **{x: tp.get(x) for x in ("n_trades", "win_rate", "expectancy_r", "median_days")}})
    n_trials = n_design + len(combos)
    settings = {**validation.load_settings(), "expanding": True, "train_years": 3}
    g = pd.DataFrame(gross)
    res_v = {}
    for m in (1.0, 2.0):
        mat = pd.DataFrame(mats[m]).loc[DESIGN_START:]
        res_v[f"{cost * m:g}bp"] = validation.validate(mat, combos, grid=grid, n_trials=n_trials,
                                                       settings=settings, gross=g)
    amat = pd.DataFrame(act).loc[DESIGN_START:]
    res_v["active_vs_spy_5bp"] = validation.validate(amat, combos, grid=grid, n_trials=n_trials,
                                                     settings=settings, gross=g)
    alt = {**settings, "expanding": False, "train_years": 3}
    res_v["rolling3y_5bp"] = {k: v for k, v in validation.validate(
        pd.DataFrame(mats[1.0]).loc[DESIGN_START:], combos, grid=grid, n_trials=n_trials,
        settings=alt, gross=g).items() if k in ("walk_forward", "oos_bootstrap", "settings")}
    # walk-forward OOS path at both costs, selected on the active (IR) or plain Sharpe
    wf = {}
    for name, mat in (("oos_net_5bp", pd.DataFrame(mats[1.0])),
                      ("oos_net_10bp", pd.DataFrame(mats[2.0]))):
        w = validation.walk_forward(mat.loc[DESIGN_START:], combos, grid=grid,
                                    train_years=3, expanding=True,
                                    switch_cost_bps=settings["switch_cost_bps"], gross=g)
        wf[name] = w.returns
    chosen = {k: base[k] for k in combos[0]}
    ck = validation.combo_key(chosen)
    final = lab.run({}, label="final config", question="final", log_trial=False)
    tr = final["trades"]
    oos = wf["oos_net_5bp"]
    rep = {
        "n_trials_total": n_trials, "n_design_trials": n_design, "n_final_grid": len(combos),
        "chosen": chosen, "validate": res_v,
        "chosen_by_period_5bp": by_period(final["r1"], lab.spy),
        "chosen_by_period_10bp": by_period(final["r2"], lab.spy),
        "oos_by_period_5bp": by_period(oos, lab.spy),
        "oos_by_period_10bp": by_period(wf["oos_net_10bp"], lab.spy),
        "trade_profile": {"all": trade_profile(tr),
                          "design": trade_profile(tr[tr["entry"] <= DESIGN_END]),
                          "held_out": trade_profile(tr[tr["entry"] >= HOLDOUT_START])},
        "holding_days_quantiles": tr["days"].quantile([.1, .25, .5, .75, .9, .99]).to_dict(),
        "exit_reasons": tr["reason"].value_counts().to_dict(),
        "downturns": downturn_table(final["r1"], lab.spy, final["stock_gross"]),
        "tails_2001": tail_stats(final["r1"].loc[DESIGN_START:], lab.spy),
        "tails_2010": tail_stats(final["r1"].loc["2010-01-01":], lab.spy),
        "exposure": {"avg_stock_gross": float(final["stock_gross"].loc[DESIGN_START:].mean()),
                     "max_stock_gross": float(final["stock_gross"].max()),
                     "share_days_flat": float((final["stock_gross"].loc[DESIGN_START:] < 1e-9)
                                              .mean()),
                     "annual_turnover": final["turnover"]},
    }
    # comparisons on the same data: SPY, EW point-in-time universe, plain momentum holding,
    # the same rule without pullback timing (trigger none), and the stock book with idle cash
    comp = {"SPY": lab.spy, "EW S&P 500 members (eligible)": ew_universe(lab),
            "top momentum, monthly hold": momentum_hold(lab, pb._p(base))}
    nt = lab.run({"trigger": "none"}, label="control trigger none", question="final",
                 log_trial=False)
    comp["same leaders and exits, no pullback/trigger"] = nt["r1"]
    if base.get("idle_asset"):
        cash = lab.run({"idle_asset": None}, label="no idle", question="final", log_trial=False)
        comp["stock book only (idle in cash)"] = cash["r1"]
        rep["stock_book_only_return_per_exposure"] = float(
            cash["r1"].loc[DESIGN_START:].mean() * 252
            / max(1e-9, cash["stock_gross"].loc[DESIGN_START:].mean()))
    else:
        spy_idle = lab.run({"idle_asset": "SPY"}, label="idle SPY", question="final",
                           log_trial=False)
        comp["idle capital in SPY"] = spy_idle["r1"]
    rep["comparison"] = {k: {"2001+": rel_stats(v.loc[DESIGN_START:], lab.spy),
                             "2010+": rel_stats(v.loc["2010-01-01":], lab.spy),
                             "held_out": rel_stats(v.loc[HOLDOUT_START:], lab.spy),
                             "downturns": downturn_table(v, lab.spy, pd.Series(1.0, v.index))}
                         for k, v in comp.items()}
    reg = lab.run({"regime": "sma200"}, label="regime sma200", question="final",
                  log_trial=False)
    rep["comparison"]["same, SPY 200-day regime filter on entries"] = {
        "2001+": rel_stats(reg["r1"].loc[DESIGN_START:], lab.spy),
        "2010+": rel_stats(reg["r1"].loc["2010-01-01":], lab.spy),
        "held_out": rel_stats(reg["r1"].loc[HOLDOUT_START:], lab.spy),
        "downturns": downturn_table(reg["r1"], lab.spy, reg["stock_gross"])}
    npos = (final["stock_gross"] * base["slots"]).round().loc[DESIGN_START:]
    rep["positions"] = {"mean": float(npos.mean()), "max": int(npos.max()),
                        "share_days_0": float((npos == 0).mean()),
                        "share_days_le_2": float((npos <= 2).mean()),
                        "share_days_full": float((npos >= base["slots"]).mean())}
    rep["leaders_in_bear_phases"] = leaders_in_bear_phases(lab, base)
    before = before_table(lab)
    before.to_csv(out / "before.csv", index=False, float_format="%.6g")
    rep["active_bootstrap_chosen_2001"] = validation.sharpe_ci(
        (final["r1"] - lab.spy).loc[DESIGN_START:])
    rep["active_bootstrap_chosen_2010"] = validation.sharpe_ci(
        (final["r1"] - lab.spy).loc["2010-01-01":])
    rep["active_bootstrap_chosen_heldout"] = validation.sharpe_ci(
        (final["r1"] - lab.spy).loc[HOLDOUT_START:])
    rep["bootstrap_chosen_heldout"] = validation.sharpe_ci(final["r1"].loc[HOLDOUT_START:])
    (out / "validation.json").write_text(json.dumps(validation.json_safe(rep), indent=1))
    pd.DataFrame(rows).to_csv(out / "trials.csv", index=False, float_format="%.6g")
    ser = pd.DataFrame({**wf, "chosen_net_5bp": final["r1"], "chosen_net_10bp": final["r2"],
                        "chosen_stock_gross": final["stock_gross"]}).loc[DESIGN_START:]
    ser.index.name = "date"
    ser.to_csv(out / "series.csv", float_format="%.6g")
    meta = {"strategy_id": SID, "family": "trend_pullback",
            "data_source": "local store: Yahoo daily (adjusted closes, close_raw, volume)",
            "date_range": [str(lab.px.index[0].date()), str(lab.px.index[-1].date())],
            "evaluation_range": [DESIGN_START, str(lab.px.index[-1].date())],
            "design_window": [DESIGN_START, DESIGN_END], "held_out_from": HOLDOUT_START,
            "universe": lab.info["universe"], "n_tickers": int(lab.px.shape[1]),
            "coverage_by_year": lab.info["coverage_by_year"],
            "cost_bps": [cost, 2 * cost], "benchmark": "SPY (adjusted close, total return)",
            "validation_settings": settings, "n_trials_counted": n_trials,
            "base_params": base, "grid": grid,
            "run_date": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "known_biases": pb.KNOWN_BIASES,
            "command": "python scripts/research_pullback.py report"}
    (out / "meta.json").write_text(json.dumps(validation.json_safe(meta), indent=1))
    log.info("written to %s (chosen %s)", out, ck)
    return rep


if __name__ == "__main__":
    raise SystemExit(main())
