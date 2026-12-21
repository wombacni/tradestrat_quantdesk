#!/usr/bin/env python
"""Cross-sectional momentum rotation: design questions, walk-forward, holdout, result records.

One command reproduces everything (about 10-20 minutes on the local store):

    .venv/bin/python scripts/research_momentum_rotation.py                    # all four strategies
    .venv/bin/python scripts/research_momentum_rotation.py --only mom_rot_ndx100

Per strategy (``config/research/momentum_rotation.yaml``):
1. Design (data cut at ``dev_end``, 2021-12-31): the questions are answered one at a time, the
   winner of each stays for the next (signal, concentration, weighting, overlay, rebalancing,
   buffer). Every variant is a trial; the ranking window is the union of the walk-forward test
   folds, and a walk-forward pick among the variants is reported next to each question.
2. Final grid around the answers, walk-forward (expanding window, 1-year test folds, plateau
   selection on the information ratio against the benchmark) on the development period.
3. Frozen parameters (plateau on the whole development period) are run on the holdout, read once.
4. Records: ``history/snapshots/<run>/<id>/`` (docs/RESULTS.md) via ``quantdesk.report``.

Contract: weights decided at the close of t earn t+1; 5 bp per unit of turnover (so 5 bp per
side) on the real trades; idle cash earns the T-bill rate (``store.read_rates``).
"""

from __future__ import annotations

import argparse
import itertools
import json
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from quantdesk import signals as sg  # noqa: E402
from quantdesk import store, universes  # noqa: E402
from quantdesk import validation as V  # noqa: E402
from quantdesk.report import write_record  # noqa: E402
from quantdesk.strategies import momentum_rotation as MR  # noqa: E402

CONFIG = ROOT / "config" / "research" / "momentum_rotation.yaml"
TD = 252
DD_WINDOWS = {"2008": ("2008-01-01", "2008-12-31"), "2020": ("2020-02-19", "2020-04-30")}
POST_FREEZE_WINDOWS = {"2022": ("2022-01-01", "2022-12-31")}
COMMAND = "python scripts/research_momentum_rotation.py"


# ------------------------------------------------------------------------------ metrics
def cagr(r: pd.Series) -> float:
    r = r.dropna()
    if len(r) < 2:
        return float("nan")
    tot = float((1 + r).prod())
    return tot ** (TD / len(r)) - 1 if tot > 0 else -1.0


def sharpe(r: pd.Series) -> float:
    return V.annual_sharpe(r.dropna())


def max_dd(r: pd.Series) -> float:
    eq = (1 + r.dropna()).cumprod()
    return float((eq / eq.cummax() - 1).min()) if len(eq) else float("nan")


def info_ratio(r: pd.Series, b: pd.Series) -> float:
    return V.annual_sharpe((r - b.reindex(r.index)).dropna())


def beta(r: pd.Series, b: pd.Series) -> float:
    b = b.reindex(r.index)
    v = float(b.var())
    return float(np.cov(r, b)[0, 1] / v) if v > 0 else float("nan")


def window_dd(r: pd.Series, lo: str, hi: str) -> float:
    w = r.loc[lo:hi]
    return max_dd(w) if len(w) > 5 else float("nan")


def perf(r: pd.Series, bench: pd.Series | None = None, ew: pd.Series | None = None) -> dict:
    out = {
        "sharpe": sharpe(r),
        "cagr": cagr(r),
        "max_dd": max_dd(r),
        "vol": float(r.std() * np.sqrt(TD)),
    }
    if bench is not None:
        b = bench.reindex(r.index)
        out.update(
            ir=info_ratio(r, b),
            bench_cagr=cagr(b),
            excess_cagr=cagr(r) - cagr(b),
            bench_sharpe=sharpe(b),
            bench_max_dd=max_dd(b),
            beta=beta(r, b),
        )
    if ew is not None:
        e = ew.reindex(r.index)
        out.update(
            ir_ew=info_ratio(r, e),
            ew_cagr=cagr(e),
            excess_cagr_ew=cagr(r) - cagr(e),
            ew_sharpe=sharpe(e),
            ew_max_dd=max_dd(e),
        )
    return out


def clean(x):
    return V.json_safe(x)


# ------------------------------------------------------------------------------- data
class Data:
    """Prices, point-in-time membership, benchmarks and rates of one strategy, cut at ``end``."""

    def __init__(self, spec: dict, cfg: dict, end: str | None):
        t0 = time.time()
        spy = store.read_daily(["SPY"], fields=("close",))["close"]["SPY"].dropna()
        idx = spy.index if end is None else spy.index[spy.index <= pd.Timestamp(end)]
        self.index = idx
        names = spec["universe"] if isinstance(spec["universe"], list) else [spec["universe"]]
        ms = [universes.membership(n, idx) for n in names]
        member = pd.concat(ms, axis=1)
        member = member.T.groupby(level=0).any().T if member.columns.duplicated().any() else member
        extra = [t for t in [spec.get("defensive")] if t]
        want = sorted(set(member.columns) | set(extra))
        close = store.read_daily(want, fields=("close",))["close"].reindex(idx)
        self.start = pd.Timestamp(spec["start"])
        member = member.reindex(
            columns=[c for c in close.columns if c in member.columns], fill_value=False
        )
        member = member.mul(
            pd.Series(member.index >= self.start, index=member.index), axis=0
        ).astype(bool)
        self.member = member
        self.close = close
        self.rets = close.pct_change(fill_method=None)
        bn = [spec["benchmark"], *spec.get("extra_benchmarks", []), "SPY"]
        bc = store.read_daily(sorted(set(bn)), fields=("close",))["close"].reindex(idx)
        self.bench_close = bc
        self.bench = {t: bc[t].pct_change(fill_method=None).fillna(0.0) for t in bc.columns}
        self.rf = MR.tbill_daily(store.read_rates(), idx)
        self.spec = spec
        self.market = bc["SPY"]
        self.trend_bench = bc[spec.get("trend_bench", spec["benchmark"])]
        names_u = spec["universe"]
        self.stock = names_u in ("ndx100", "sp500", "liquid_us") or names_u == ["ndx100"]
        self.ew = MR.ew_returns(close[member.columns], member)
        self._scores: dict = {}
        print(
            f"  data {spec['universe']}: {close.shape[1]} tickers, "
            f"{idx[0].date()}..{idx[-1].date()} ({time.time() - t0:.0f}s)",
            flush=True,
        )

    # ---- signals
    def score(self, name: str, cfg: dict) -> pd.DataFrame:
        if name in self._scores:
            return self._scores[name]
        s = cfg["signals"][name]
        c = self.close[self.member.columns]
        k = s["kind"]
        if k == "total_return":
            out = sg.total_return(c, s["lookback"], s["skip"])
        elif k == "high_proximity":
            out = sg.high_proximity(c, s["window"])
        elif k == "residual_momentum":
            out = sg.residual_momentum(c, self.market, s["lookback"], s["skip"], s["beta_window"])
        elif k == "vol_adjusted":
            out = sg.vol_adjusted(c, s["lookback"], s["skip"], s["vol_window"])
        elif k == "fip":
            pos = sg.total_return(c, s["lookback"], s["skip"]) > 0
            out = sg.fip(c, s["lookback"], s["skip"]).where(pos)
        elif k == "composite":
            parts = {p: self.score(p, cfg) for p in s["parts"]}
            out = sg.composite(parts, mask=self.member)
        else:
            raise ValueError(f"unknown signal kind {k!r}")
        out = out.reindex(columns=self.close.columns)
        self._scores[name] = out
        return out


class Runner:
    """Simulate parameter sets on one Data object; each distinct set is one trial."""

    def __init__(self, data: Data, cfg: dict):
        self.d, self.cfg = data, cfg
        self.sims: dict[str, pd.DataFrame] = {}

    def full_params(self, p: dict) -> dict:
        spec = self.d.spec
        q = {**self.cfg["base_params"], **spec["base"], **p}
        q = {**q, **(self.cfg["overlays"][q["overlay"]] if q.get("overlay") else {})}
        if "risk_set" in q:
            q["candidates"] = spec["risk_sets"][q["risk_set"]]
            q["defensive"] = spec.get("defensive")
        if q.get("abs_lookback") is None:
            q.pop("abs_lookback", None)
        return q

    @staticmethod
    def key(p: dict) -> str:
        return json.dumps(p, sort_keys=True, default=str)

    def sim(self, p: dict) -> pd.DataFrame:
        k = self.key(p)
        if k not in self.sims:
            q = self.full_params(p)
            d = self.d
            rot = MR.rotation_weights(
                d.close, d.member, d.score(q["signal"], self.cfg), q, bench=d.trend_bench, rf=d.rf
            )
            s = MR.simulate(d.rets, rot.targets, d.rf)
            self.sims[k] = s.loc[d.start :]
        return self.sims[k]

    def net(self, p: dict, cost_bps: float | None = None) -> pd.Series:
        c = self.cfg["cost_bps"] if cost_bps is None else cost_bps
        return MR.net_returns(self.sim(p), c)

    @property
    def n_trials(self) -> int:
        return len(self.sims)


def oos_mask(index: pd.DatetimeIndex, v: dict) -> pd.Series:
    """True on the days inside a walk-forward test fold."""
    m = np.zeros(len(index), bool)
    for f in V.make_folds(
        index, v["train_years"], v["test_years"], v["expanding"], v["embargo_days"]
    ):
        m[f["test_lo"] : f["test_hi"]] = True
    return pd.Series(m, index=index)


# ------------------------------------------------------------------------------ design
def design(run: Runner, cfg: dict, log: list) -> dict:
    """Answer the design questions one at a time; returns the incumbent parameters."""
    d, spec = run.d, run.d.spec
    primary = d.bench[spec["benchmark"]]
    v = cfg["validation"]
    inc = {k: spec["base"][k] for k in spec["base"]}
    inc.update({k: cfg["base_params"][k] for k in cfg["base_params"] if k not in inc})
    order = [
        q
        for q in (
            "risk_set",
            "signal",
            "top_n",
            "weighting",
            "abs_lookback",
            "overlay",
            "rebalance",
            "buffer",
        )
        if q in spec["design"]
    ]
    for q in order:
        rows, cols = [], {}
        for val in spec["design"][q]:
            p = {**inc, q: val}
            r = run.net(p)
            cols[str(val)] = r - primary.reindex(r.index)
            rows.append((val, p, r))
        idx = rows[0][2].index
        mask = oos_mask(idx, v)
        best, best_ir = None, -np.inf
        recs = []
        for val, p, r in rows:
            m = mask.reindex(r.index).fillna(False)
            ro, bo = r[m], primary.reindex(r.index)[m]
            ew = d.ew.reindex(r.index)[m] if d.stock else None
            pf = perf(ro, bo, ew)
            sim = run.sim(p)
            dd = {f"dd_{k}": window_dd(r, *w) for k, w in DD_WINDOWS.items()}
            dd.update(
                {
                    f"bench_dd_{k}": window_dd(primary.reindex(r.index), *w)
                    for k, w in DD_WINDOWS.items()
                }
            )
            rec = {
                "question": q,
                "value": val,
                "params": run.key(p),
                **pf,
                **dd,
                "is_ir": info_ratio(r, primary.reindex(r.index)),
                "turnover_py": float(sim["turnover"][m].mean() * TD),
                "n_pos": float(sim["n_pos"][m].mean()),
                "exposure": float(sim["exposure"][m].mean()),
            }
            recs.append(rec)
            if pf["ir"] > best_ir + 1e-12:
                best, best_ir = val, pf["ir"]
        # walk-forward pick among the variants (selection on the training folds only)
        mat = pd.DataFrame(cols)
        combos = [{"v": c} for c in mat.columns]
        mat.columns = [V.combo_key(c) for c in combos]
        wf = V.walk_forward(
            mat,
            combos,
            selection="best",
            expanding=v["expanding"],
            train_years=v["train_years"],
            test_years=v["test_years"],
            embargo_days=v["embargo_days"],
            switch_cost_bps=0.0,
        )
        picks = [str(p["v"]) for p in wf.folds["params"]] if len(wf.folds) else []
        wf_ir = V.annual_sharpe(wf.returns) if len(wf.returns) else float("nan")
        for rec in recs:
            rec["wf_ir_of_question"] = wf_ir
            rec["wf_pick_share"] = picks.count(str(rec["value"])) / max(1, len(picks))
            rec["chosen"] = rec["value"] == best
        log.extend(recs)
        inc[q] = best
        print(
            f"  {q:13s} -> {best!s:12s} "
            + " ".join(f"{r['value']}:{r['ir']:+.2f}" for r in recs)
            + f" | WF-picked IR {wf_ir:+.2f}",
            flush=True,
        )
    return inc


# ------------------------------------------------------------------------ final grid
def final_axes(spec: dict, inc: dict, log: list) -> dict:
    """Small grid around the answers (all axes keep the design order)."""
    names = spec.get("final_axes_names") or (
        ["signal", "top_n", "abs_lookback", "overlay"]
        if "risk_set" in spec["design"]
        else ["signal", "top_n", "overlay", "buffer"]
    )
    axes = {}
    by_q = {}
    for rec in log:
        by_q.setdefault(rec["question"], []).append(rec)
    for q in names:
        opts = spec["design"][q]
        ranked = sorted(by_q[q], key=lambda r: -r["ir"])
        if q == "top_n":
            i = opts.index(inc[q])
            axes[q] = opts[max(0, i - 1) : i + 2]
            if len(axes[q]) < 3 and len(opts) >= 3:
                axes[q] = opts[:3] if i == 0 else opts[-3:]
        elif q == "overlay":
            alt = (
                "none"
                if inc[q] != "none"
                else next(r["value"] for r in ranked if r["value"] != "none")
            )
            axes[q] = [x for x in opts if x in (inc[q], alt)]
        elif q == "buffer":
            axes[q] = list(opts)
        else:
            axes[q] = [x for x in opts if x in [r["value"] for r in ranked[:2]]]
    return axes


def grid_combos(axes: dict, inc: dict) -> list[dict]:
    keys = list(axes)
    return [
        {**dict(zip(keys, vals, strict=True))}
        for vals in itertools.product(*[axes[k] for k in keys])
    ] or [{}]


# --------------------------------------------------------------------------- final stage
def stitch(folds: pd.DataFrame, mats: dict[str, pd.DataFrame], switch_bps: float) -> pd.Series:
    """Out-of-sample path of the walk-forward choices from a return matrix per cost level."""
    out, prev = [], None
    for f in folds.itertuples():
        col = V.combo_key(f.params)
        seg = mats[col].loc[f.test_start : f.test_end].copy()
        if prev is not None and col != prev and switch_bps:
            seg.iloc[0] -= switch_bps / 1e4
        out.append(seg)
        prev = col
    return pd.concat(out)


def sub_series(folds: pd.DataFrame, sims: dict, col: str) -> pd.Series:
    return pd.concat(
        [
            sims[V.combo_key(f.params)][col].loc[f.test_start : f.test_end]
            for f in folds.itertuples()
        ]
    )


def contributors(run: Runner, params: dict, member: pd.DataFrame, top: int = 10) -> list[dict]:
    """Ten holdings that added most (arithmetic sum of weight x daily return), with holding spells
    and a check that each was a member on the decision day before the spell began."""
    d = run.d
    q = run.full_params(params)
    rot = MR.rotation_weights(
        d.close, d.member, d.score(q["signal"], run.cfg), q, bench=d.trend_bench, rf=d.rf
    )
    sim = MR.simulate(d.rets, rot.targets, d.rf, keep_weights=True)
    w = sim.attrs["weights"].loc[d.start :]
    contrib = (w * d.rets.loc[d.start :].fillna(0.0)).sum()
    total = float(contrib.sum())
    out = []
    for t in contrib.sort_values(ascending=False).index[:top]:
        held = w[t] > 1e-9
        starts = held & ~held.shift(1, fill_value=False)
        spells = []
        ok = True
        for s0 in held.index[starts.to_numpy()]:
            pos = w.index.get_loc(s0)
            dec = w.index[pos - 1] if pos > 0 else s0
            j = pos
            while j + 1 < len(w) and held.iloc[j + 1]:
                j += 1
            e0 = w.index[j]
            spells.append([s0.strftime("%Y-%m-%d"), e0.strftime("%Y-%m-%d")])
            if t in member.columns:
                ok &= bool(member.loc[dec, t]) if dec in member.index else False
            else:
                ok = False
        out.append(
            {
                "symbol": t,
                "contribution_pts": float(contrib[t]),
                "share_of_total": float(contrib[t] / total) if total else None,
                "n_spells": len(spells),
                "first_held": spells[0][0] if spells else None,
                "last_held": spells[-1][1] if spells else None,
                "spells": spells[:6],
                "member_on_decision_day": ok,
            }
        )
    return out


def verdict_for(point, lo, hi, double_ir, dsr, ew_point, strat_sharpe):
    if point is None or not np.isfinite(point):
        return "no_edge", "No result."
    if point <= 0:
        v = "loses" if (strat_sharpe is not None and strat_sharpe < 0) else "lags_benchmark"
        return v, "Does not beat its benchmark out of sample after costs."
    if lo is not None and lo > 0:
        if (
            double_ir is not None
            and double_ir > 0
            and dsr is not None
            and dsr >= 0.95
            and ew_point is not None
            and ew_point > 0
        ):
            return "pass", "Beats its benchmark out of sample after costs; passes every check."
        return "inconclusive", (
            "Interval above zero against the benchmark but it fails the "
            "double-cost, deflated-Sharpe or equal-weight check."
        )
    return "no_edge", (
        "Information ratio is positive but its 95% interval includes zero: "
        "no demonstrated edge over the benchmark."
    )


def final_stage(
    sid: str,
    spec: dict,
    cfg: dict,
    inc: dict,
    log: list,
    run_dev: Runner,
    n_design_trials: int,
    design_sharpes: list[float],
    git_sha: str,
) -> dict:
    v = cfg["validation"]
    full = Data(spec, cfg, None)  # data through the last date
    run = Runner(full, cfg)
    primary = full.bench[spec["benchmark"]]
    ew = full.ew
    dev_end, ho_start = pd.Timestamp(cfg["dev_end"]), pd.Timestamp(cfg["holdout_start"])
    axes = final_axes(spec, inc, log)
    combos = grid_combos(axes, inc)
    fixed = {k: val for k, val in inc.items() if k not in axes}
    print(f"  final grid {axes}: {len(combos)} combinations", flush=True)

    def p_of(c):
        return {**fixed, **c}

    # sanity: the design-stage (cut) simulation equals the full one before dev_end
    probe = p_of(combos[0])
    a = run_dev.net(probe).loc[:dev_end]
    b = run.net(probe).loc[:dev_end]
    assert float((a - b).abs().max()) < 1e-10, "data cut changes results: look-ahead somewhere"

    keys = [V.combo_key(c) for c in combos]
    net = pd.DataFrame({k: run.net(p_of(c)) for k, c in zip(keys, combos, strict=True)})
    net2 = pd.DataFrame(
        {k: run.net(p_of(c), 2 * cfg["cost_bps"]) for k, c in zip(keys, combos, strict=True)}
    )
    sims = {k: run.sim(p_of(c)) for k, c in zip(keys, combos, strict=True)}
    dev = net.loc[:dev_end]
    act = dev.sub(primary.reindex(dev.index), axis=0)
    act_ew = dev.sub(ew.reindex(dev.index), axis=0)
    wf = V.walk_forward(
        act,
        combos,
        grid=axes,
        train_years=v["train_years"],
        test_years=v["test_years"],
        expanding=v["expanding"],
        embargo_days=v["embargo_days"],
        selection=v["selection"],
        plateau_stat=v["plateau_stat"],
        switch_cost_bps=v["switch_cost_bps"],
    )
    folds = wf.folds
    oos = stitch(folds, {k: net[k] for k in keys}, v["switch_cost_bps"])
    oos2 = stitch(folds, {k: net2[k] for k in keys}, 2 * v["switch_cost_bps"])
    b_oos = primary.reindex(oos.index)
    ew_oos = ew.reindex(oos.index)
    n_trials = (
        n_design_trials + run.n_trials - len({run.key(p_of(c)) for c in combos} & set(run_dev.sims))
    )
    # frozen choice: plateau on the whole development period
    ir_full = np.array([V.annual_sharpe(act[k]) for k in keys])
    i_frozen, _ = V.select(ir_full, combos, v["selection"], axes, v["plateau_stat"])
    i_best = int(np.nanargmax(ir_full))
    frozen = combos[i_frozen]

    ci = V.sharpe_ci(oos - b_oos, n_boot=v["bootstrap_resamples"], seed=cfg["seed"])
    ci_s = V.sharpe_ci(oos, n_boot=v["bootstrap_resamples"], seed=cfg["seed"])
    ci_ew = V.sharpe_ci(oos - ew_oos, n_boot=v["bootstrap_resamples"], seed=cfg["seed"])
    ir2 = V.annual_sharpe(oos2 - b_oos)
    all_sh = design_sharpes + list(ir_full)
    dsr = V.deflated_sharpe(oos - b_oos, all_sh, n_trials=n_trials)
    oos_perf = perf(oos, b_oos, ew_oos)
    n_pos = sub_series(folds, sims, "n_pos")
    expo = sub_series(folds, sims, "exposure")
    turn = sub_series(folds, sims, "turnover")
    p10 = oos.index >= pd.Timestamp("2010-01-01")
    post10 = perf(oos[p10], b_oos[p10], ew_oos[p10]) if p10.any() else {}
    if p10.any():
        post10["ir_ci"] = V.sharpe_ci(
            (oos - b_oos)[p10], n_boot=v["bootstrap_resamples"], seed=cfg["seed"]
        )
    extra_b = {
        t: perf(oos, full.bench[t].reindex(oos.index)) for t in spec.get("extra_benchmarks", [])
    }
    # overfitting gap: in-sample optimum vs the walk-forward result
    is_best = {
        "params": combos[i_best],
        "is_ir": float(ir_full[i_best]),
        "is_sharpe": V.annual_sharpe(dev[keys[i_best]]),
    }

    # ---- holdout: read ONCE, for the frozen parameters
    fk = keys[i_frozen]
    ho = net[fk].loc[ho_start:]
    ho2 = net2[fk].loc[ho_start:]
    hb, he = primary.reindex(ho.index), ew.reindex(ho.index)
    ho_ci = V.sharpe_ci(ho - hb, n_boot=v["bootstrap_resamples"], seed=cfg["seed"])
    holdout = {
        "period": [ho.index[0].strftime("%Y-%m-%d"), ho.index[-1].strftime("%Y-%m-%d")],
        "params": frozen,
        "read_count": 1,
        **{f"{k}": val for k, val in perf(ho, hb, he).items()},
        "ir_ci": ho_ci,
        "ir_double_cost": V.annual_sharpe(ho2 - hb),
        "turnover_py": float(sims[fk]["turnover"].loc[ho_start:].mean() * TD),
    }
    post_freeze = {}
    for q_name in ("overlay",):
        if q_name in spec["design"]:
            for val in spec["design"][q_name]:
                r = run.net({**fixed, **frozen, q_name: val})
                post_freeze[str(val)] = {
                    k: window_dd(r, *w) for k, w in POST_FREEZE_WINDOWS.items()
                }
    post_freeze["benchmark"] = {k: window_dd(primary, *w) for k, w in POST_FREEZE_WINDOWS.items()}
    tops = contributors(run, {**fixed, **frozen}, full.member)

    # ---- returns.csv: WF out-of-sample days, frozen parameters before the first test fold and
    # on the holdout (oos = 1 on the holdout, 0 before the first test fold)
    first_test = folds["test_start"].iloc[0]
    idx = net.index
    ret = pd.Series(np.nan, index=idx)
    ret2 = ret.copy()
    gross = ret.copy()
    expo_all = ret.copy()
    npos_all = ret.copy()
    oos_flag = pd.Series(0, index=idx)
    ho_flag = pd.Series(0, index=idx)
    pre = idx < first_test
    ret[pre], ret2[pre] = net[fk][pre], net2[fk][pre]
    gross[pre] = sims[fk]["gross"][pre]
    expo_all[pre], npos_all[pre] = sims[fk]["exposure"][pre], sims[fk]["n_pos"][pre]
    ret.loc[oos.index], ret2.loc[oos2.index] = oos, oos2
    gross.loc[oos.index] = sub_series(folds, sims, "gross").to_numpy()
    expo_all.loc[oos.index], npos_all.loc[oos.index] = expo.to_numpy(), n_pos.to_numpy()
    oos_flag.loc[oos.index] = 1
    mid = (idx > oos.index[-1]) & (idx < ho_start)  # dev days after the last full test fold
    ret[mid], ret2[mid] = net[fk][mid], net2[fk][mid]
    gross[mid] = sims[fk]["gross"][mid]
    expo_all[mid], npos_all[mid] = sims[fk]["exposure"][mid], sims[fk]["n_pos"][mid]
    post = idx >= ho_start
    ret[post], ret2[post] = net[fk][post], net2[fk][post]
    gross[post] = sims[fk]["gross"][post]
    expo_all[post], npos_all[post] = sims[fk]["exposure"][post], sims[fk]["n_pos"][post]
    oos_flag[post], ho_flag[post] = 1, 1
    table = pd.DataFrame(
        {
            "ret": ret,
            "oos": oos_flag,
            "holdout": ho_flag,
            "exposure": expo_all,
            "ret_2x": ret2,
            "ret_gross": gross,
            "n_pos": npos_all,
            "bench_ew": ew.reindex(idx),
        }
    ).dropna(subset=["ret"])

    # ---- sensitivity / folds / costs
    mask_oos = oos_mask(dev.index, v)
    rows = []
    for k, c, irf in zip(keys, combos, ir_full, strict=True):
        r = net[k].loc[:dev_end]
        m = mask_oos.reindex(r.index).fillna(False)
        rows.append(
            {
                "params": c,
                "is": float(irf),
                "oos": V.annual_sharpe((r - primary.reindex(r.index))[m]),
                "cagr": cagr(r),
                "max_dd": max_dd(r),
                "trades": None,
                "turnover_per_year": float(sims[k]["turnover"].loc[:dev_end].mean() * TD),
            }
        )
    sens = {
        "metric": "information_ratio",
        "period": [dev.index[0].strftime("%Y-%m-%d"), dev_end.strftime("%Y-%m-%d")],
        "axes": axes,
        "rows": rows,
        "chosen": frozen,
        "n_trials_total": int(n_trials),
        "note": "is = information ratio vs the benchmark over the development period; oos = the "
        "same over the union of the walk-forward test folds (the variants' own paths)",
    }
    folds_out = []
    for f in folds.itertuples():
        col = V.combo_key(f.params)
        folds_out.append(
            {
                "train": [f.train_start.strftime("%Y-%m-%d"), f.train_end.strftime("%Y-%m-%d")],
                "test": [f.test_start.strftime("%Y-%m-%d"), f.test_end.strftime("%Y-%m-%d")],
                "params": f.params,
                "train_metric": float(f.train_sharpe),
                "test_metric": float(f.test_sharpe),
                "test_strategy_cagr": cagr(net[col].loc[f.test_start : f.test_end]),
                "test_benchmark_cagr": cagr(primary.loc[f.test_start : f.test_end]),
            }
        )
    costs = []
    for bps in (0, cfg["cost_bps"], 2 * cfg["cost_bps"], 4 * cfg["cost_bps"], 8 * cfg["cost_bps"]):
        mats = {k: MR.net_returns(sims[k], bps) for k in keys}
        o = stitch(folds, mats, 2 * bps if bps else 0.0)
        bo = primary.reindex(o.index)
        costs.append(
            {
                "bps_per_side": bps,
                "sharpe": sharpe(o),
                "cagr": cagr(o),
                "ir": info_ratio(o, bo),
                "excess_cagr": cagr(o) - cagr(bo),
            }
        )

    point, lo, hi = ci["sharpe"], ci["lo"], ci["hi"]
    ew_ir = oos_perf["ir_ew"]
    vd, vtext = verdict_for(point, lo, hi, ir2, dsr, ew_ir, oos_perf["sharpe"])
    first_oos, last_oos = oos.index[0], oos.index[-1]
    uni_txt = (
        "Nasdaq-100 members as of each date (2007-02 on)"
        if spec["universe"] == "ndx100"
        else "S&P 500 members as of each date"
        if spec["universe"] == "sp500"
        else "SPDR sector and industry ETFs"
        if isinstance(spec["universe"], list)
        else "Global equity, bond and real-asset ETFs"
    )
    bench_ids = {"ndx100": "ew:ndx100", "sp500": "ew:sp500"}.get(
        spec["universe"] if isinstance(spec["universe"], str) else ""
    )
    summary = {
        "id": sid,
        "name": spec["name"],
        "family": "momentum_rotation",
        "verdict": vd,
        "verdict_text": vtext,
        "metric": "information_ratio",
        "benchmark": spec["benchmark"],
        "benchmarks": [x for x in [*spec.get("extra_benchmarks", []), bench_ids] if x],
        "point": point,
        "lo": lo,
        "hi": hi,
        "double_cost": ir2,
        "deflated_sharpe": dsr,
        "n_trials": int(n_trials),
        "period": [first_oos.strftime("%Y-%m-%d"), last_oos.strftime("%Y-%m-%d")],
        "source": "Local store, Yahoo daily bars (adjusted), point-in-time membership",
        "run_date": cfg["run"].replace("local-", ""),
        "universe": uni_txt,
        "stage": "candidate" if vd == "pass" else "research",
        "holdout": {
            "period": holdout["period"],
            "point": holdout["ir"],
            "lo": ho_ci["lo"],
            "hi": ho_ci["hi"],
            "read_count": 1,
        },
        "caveats": caveats_for(spec, full),
    }
    meta = {
        "strategy_id": sid,
        "family": "momentum_rotation",
        "run_at": pd.Timestamp.now(tz="UTC").isoformat(),
        "git_sha": git_sha,
        "command": f"{COMMAND} --only {sid}",
        "config": "config/research/momentum_rotation.yaml",
        "data_source": "local store: Yahoo daily (adjusted close), T-bill DTB3 (FRED)",
        "universe": uni_txt,
        "universe_rule": universe_rule(spec),
        "date_range": [full.index[0].strftime("%Y-%m-%d"), full.index[-1].strftime("%Y-%m-%d")],
        "evaluation_start": spec["start"],
        "development_end": cfg["dev_end"],
        "holdout_start": cfg["holdout_start"],
        "execution": (
            "weights decided at the close of t earn t+1 (backtest contract); trades at "
            "the close of the decision day"
            if not cfg["base_params"].get("lag")
            else f"LAG {cfg['base_params']['lag']}: signal on data through the close of "
            f"t-{cfg['base_params']['lag']}, filled at the close of t, earns from t+1"
        ),
        "lag": int(cfg["base_params"].get("lag", 0)),
        "costs": f"{cfg['cost_bps']} bp per unit of turnover (5 bp per side), applied to the real "
        "trades (target minus drifted weight); ret_2x at double",
        "idle_cash": "earns the 3-month T-bill rate (FRED DTB3, rate known at the previous close)",
        "benchmarks": {
            "primary": spec["benchmark"],
            "equal_weight": "bench_ew in returns.csv: "
            "daily-rebalanced equal weight of the point-in-time members with prices",
        },
        "returns_csv": "ret = walk-forward out-of-sample path on test-fold days (oos=1), frozen "
        "parameters on days before the first test fold and on the holdout "
        "(holdout=1, oos=1)",
        "design_answers": inc,
        "final_grid_axes": axes,
        "frozen_params": frozen,
        "in_sample_optimum": is_best,
        "walk_forward": {
            "oos_sharpe": ci_s,
            "oos_ir_vs_benchmark": ci,
            "oos_ir_vs_equal_weight": ci_ew,
            "oos_perf": oos_perf,
            "oos_ir_double_cost": ir2,
            "n_folds": int(len(folds)),
            "n_distinct_params": int(folds["params"].map(V.combo_key).nunique()),
            "avg_n_pos": float(n_pos.mean()),
            "avg_exposure": float(expo.mean()),
            "turnover_per_year": float(turn.mean() * TD),
            "post_2010": post10,
            "other_benchmarks": extra_b,
        },
        "holdout": {
            **holdout,
            "post_freeze_overlay_drawdowns_2022": post_freeze,
            "note": "read once for the frozen parameters; the 2022 overlay table is "
            "information after the freeze, not used for any choice",
        },
        "trials": {"design": n_design_trials, "final_grid": len(combos), "total": int(n_trials)},
        "top_contributors": tops,
        "known_biases": caveats_for(spec, full),
    }
    return {
        "sid": sid,
        "summary": summary,
        "meta": meta,
        "table": table,
        "sens": sens,
        "folds": folds_out,
        "costs": costs,
        "n_trials": n_trials,
        "oos_ir": ci,
        "ew_ir": ci_ew,
        "oos_perf": oos_perf,
        "double_ir": ir2,
        "dsr": dsr,
        "holdout": holdout,
        "frozen": frozen,
        "is_best": is_best,
        "post10": post10,
        "extra_b": extra_b,
        "wf_params": folds["params"].tolist(),
        "tops": tops,
        "axes": axes,
        "inc": inc,
        "avg_n_pos": float(n_pos.mean()),
        "turnover_py": float(turn.mean() * TD),
        "post_freeze": post_freeze,
        "act_ew_ir": info_ratio(oos, ew_oos),
        "ci_s": ci_s,
        "act_ew": act_ew,
    }


def universe_rule(spec: dict) -> str:
    u = spec["universe"]
    if u == "ndx100":
        return (
            "members per meta/ndx100_membership.csv (Wikipedia change log, 2007-02-01 on) with "
            "a price in the store on the day; rank on the decision day among members only"
        )
    if u == "sp500":
        return (
            "members per meta/sp500_membership.csv (renames resolved) with a price in the "
            "store on the day"
        )
    return "ETFs with a price on the day; defensive asset " + str(spec.get("defensive"))


def caveats_for(spec: dict, data: Data) -> list[str]:
    u = spec["universe"]
    base = (
        [
            "No delisted stocks in the store: members without prices are missing from the universe "
            "and from the equal-weight benchmark alike"
        ]
        if data.stock
        else []
    )
    if u == "ndx100":
        base += [
            "No point-in-time Nasdaq-100 list before 2007-02-01, so none is used",
            "Nasdaq-100 change log from Wikipedia, patched in four places (docs/DATA.md)",
            "Members with prices: 57% in 2007, 78% in 2016, 93% in 2021 (see meta)",
        ]
    if u == "sp500":
        base += [
            "Share of S&P 500 members with prices: 47% in 2000, 62% in 2008, 92% in 2021; "
            "2010 onward is the cleaner window"
        ]
    if not data.stock:
        base += ["ETF histories differ in length; all ETF results use the ETFs alive on each day"]
    base += ["Parameters chosen on 2007/2002-2021 only; holdout 2022 onward read once"]
    return base


# ---------------------------------------------------------------------------------- main
def git_sha() -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True
        ).strip()
    except Exception:
        return "unknown"


def run_strategy(sid: str, cfg: dict, out_root: Path) -> dict:
    spec = cfg["strategies"][sid]
    print(f"\n== {sid} ==", flush=True)
    dev = Data(spec, cfg, cfg["dev_end"])
    run = Runner(dev, cfg)
    log: list = []
    inc = design(run, cfg, log)
    # trial Sharpes (information ratios on the development period) of every variant looked at
    primary = dev.bench[spec["benchmark"]]
    dsharpes = [info_ratio(run.net(json.loads(k)), primary) for k in run.sims]
    n_design = run.n_trials
    res = final_stage(sid, spec, cfg, inc, log, run, n_design, dsharpes, git_sha())
    folder = out_root / cfg["run"] / sid
    write_record(
        folder,
        res["summary"],
        res["table"],
        res["meta"],
        sensitivity=res["sens"],
        folds=res["folds"],
        costs=res["costs"],
    )
    pd.DataFrame(log).to_csv(folder / "design_trials.csv", index=False, float_format="%.5g")
    cov = universes.coverage(spec["universe"]) if isinstance(spec["universe"], str) else None
    if cov is not None:
        cov.assign(asof=cov["asof"].dt.strftime("%Y-%m-%d")).to_csv(
            folder / "coverage.csv", index=False, float_format="%.4f"
        )
    print(f"  written {folder}", flush=True)
    return res


def report(res: dict) -> None:
    s = res["summary"]
    p = res["oos_perf"]
    print(f"\n--- {res['sid']}: verdict {s['verdict']} (stage {s['stage']})")
    print(
        f"  OOS IR vs {s['benchmark']}: {s['point']:+.2f} [{s['lo']:+.2f}, {s['hi']:+.2f}]; "
        f"double cost {s['double_cost']:+.2f}; DSR {s['deflated_sharpe']}; trials {s['n_trials']}"
    )
    print(
        f"  OOS Sharpe {p['sharpe']:.2f} (bench {p['bench_sharpe']:.2f}); CAGR {p['cagr']:.1%} vs "
        f"{p['bench_cagr']:.1%} (excess {p['excess_cagr']:+.1%}); maxDD {p['max_dd']:.0%} vs "
        f"{p['bench_max_dd']:.0%}; beta {p['beta']:.2f}"
    )
    if "ir_ew" in p:
        print(
            f"  vs equal-weight universe: IR {p['ir_ew']:+.2f}, CAGR {p['ew_cagr']:.1%} "
            f"(excess {p['excess_cagr_ew']:+.1%})"
        )
    h = res["holdout"]
    print(
        f"  holdout {h['period'][0]}..: IR {h['ir']:+.2f}, "
        f"CAGR {h['cagr']:.1%} vs {h['bench_cagr']:.1%}"
    )


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", default=None, help="comma list of strategy ids")
    ap.add_argument("--config", default=str(CONFIG))
    ap.add_argument("--out", default=str(ROOT / "history" / "snapshots"))
    ap.add_argument("--lag", type=int, default=0,
                    help="execution lag in trading days (1 = signal on data through t-1, filled "
                    "at the close of t; the implementable version, docs/RESULTS.md)")
    ap.add_argument("--run", default=None, help="run folder name (default: from the config)")
    args = ap.parse_args(argv)
    cfg = yaml.safe_load(Path(args.config).read_text())
    if args.lag:
        cfg["base_params"]["lag"] = args.lag
    if args.run:
        cfg["run"] = args.run
    ids = args.only.split(",") if args.only else list(cfg["strategies"])
    allres = {}
    for sid in ids:
        res = run_strategy(sid, cfg, Path(args.out))
        report(res)
        allres[sid] = res
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
