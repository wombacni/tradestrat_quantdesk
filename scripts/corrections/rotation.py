"""Corrected records of the four rotation books (mom_rot_ndx100, mom_rot_sp500, mom_rot_sectors,
dual_momentum_etf).

    python scripts/corrections/rotation.py                    # history/snapshots/local-2026-12-22/
    python scripts/corrections/rotation.py --only mom_rot_ndx100
    python scripts/corrections/rotation.py --dry DIR          # writes into DIR, registers nothing

Rules, signals, grids, folds and the plateau rule are those of
``scripts/research_momentum_rotation.py`` with ``config/research/momentum_rotation.yaml``
(imported, not copied). What changes:

- Headline: walk-forward over the record's own 14 Dec final grid, with the trade one day after the
  signal (lag 1) in training and in test. The file starts at the first test day.
- From 2022: the 14 Dec frozen settings (what the paper account trades), lag 1. Read before.
- Data: current price corrections and ticker map.
- Also computed, never a headline: the same walk-forward with the same-close fill (cannot be
  traded), the frozen settings over the development years (the 21 Dec figure, in sample) and a
  nested walk-forward that redoes the whole design procedure inside every fold.

The old figures are reproduced first, with the stored prices and the ticker map of commit c1ee3cb.
"""

from __future__ import annotations

import argparse
import contextlib
import functools
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import research_momentum_rotation as RM  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import refdata, store  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.strategies import momentum_rotation as MR  # noqa: E402

SIDS = ("mom_rot_ndx100", "mom_rot_sp500", "mom_rot_sectors", "dual_momentum_etf")
OLD_14 = ROOT / "history" / "snapshots" / "local-2026-12-14"
OLD_21 = ROOT / "history" / "snapshots" / "local-2026-12-21-lag1"
OLD_COMMIT = "c1ee3cb"      # ticker map before the 22 Dec data corrections
QUESTIONS = ("risk_set", "signal", "top_n", "weighting", "abs_lookback", "overlay", "rebalance",
             "buffer")     # the order of research_momentum_rotation.design
METRIC = "information_ratio"
PAPER_DATES = ("2026-11-30", "2026-12-11")
STOCKS = ("mom_rot_ndx100", "mom_rot_sp500")

NAMES = {
    "mom_rot_ndx100": ("Momentum rotation, Nasdaq-100 members as of each date",
                       "Nasdaq-100 members as of each date (2007-02 on)"),
    "mom_rot_sp500": ("Momentum rotation, S&P 500 members as of each date",
                      "S&P 500 members as of each date"),
    "mom_rot_sectors": ("Sector and industry ETF rotation", "SPDR sector and industry ETFs"),
    "dual_momentum_etf": ("Dual momentum, global equity ETFs with a bond switch",
                          "Global equity, bond and real-asset ETFs"),
}


# ------------------------------------------------------------------------------ old records
def load_config() -> dict:
    return yaml.safe_load(RM.CONFIG.read_text())


def old_record(sid: str) -> dict:
    d = OLD_14 / sid
    meta = json.loads((d / "meta.json").read_text())
    return {"summary": json.loads((d / "summary.json").read_text()), "meta": meta,
            "axes": json.loads((d / "sensitivity.json").read_text())["axes"],
            "design": [json.loads(p) for p in pd.read_csv(d / "design_trials.csv")["params"]],
            "lag1": json.loads((OLD_21 / sid / "summary.json").read_text()),
            "answers": meta["design_answers"],
            "frozen": {**meta["design_answers"], **meta["frozen_params"]}}


@contextlib.contextmanager
def old_store():
    """Read the store as the 14 and 21 Dec runs did: stored prices, ticker map of OLD_COMMIT."""
    text = subprocess.check_output(["git", "show", f"{OLD_COMMIT}:config/ticker_changes.yaml"],
                                   cwd=ROOT, text=True)
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "ticker_changes.yaml"
        path.write_text(text)
        new_path, new_read = refdata.TICKER_CHANGES_PATH, store.read_daily
        refdata.TICKER_CHANGES_PATH = path
        store.read_daily = functools.partial(new_read, corrected=False)
        try:
            yield
        finally:
            refdata.TICKER_CHANGES_PATH, store.read_daily = new_path, new_read


def load_data(sid: str, cfg: dict) -> RM.Data:
    data = RM.Data(cfg["strategies"][sid], cfg, None)
    days = ev.nyse_days(data.index[0], data.index[-1])
    if not data.index.equals(days):
        raise SystemExit(f"{sid}: the panel is not on the NYSE calendar")
    return data


# ------------------------------------------------------------------------------ simulation
class LagRunner(RM.Runner):
    """``research_momentum_rotation.Runner`` at a fixed execution lag; the parameter keys stay
    free of the lag. ``held`` returns the weights held during each day (for the record)."""

    def __init__(self, data, cfg: dict, lag: int):
        super().__init__(data, cfg)
        self.lag = lag
        self._held: dict[str, pd.DataFrame] = {}

    def full_params(self, p: dict) -> dict:
        return {**super().full_params(p), "lag": self.lag}

    def rotation(self, p: dict) -> MR.Rotation:
        q, d = self.full_params(p), self.d
        return MR.rotation_weights(d.close, d.member, d.score(q["signal"], self.cfg), q,
                                   bench=d.trend_bench, rf=d.rf)

    def held(self, p: dict) -> pd.DataFrame:
        k = self.key(p)
        if k not in self._held:
            sim = MR.simulate(self.d.rets, self.rotation(p).targets, self.d.rf, keep_weights=True)
            w = sim.attrs["weights"].loc[self.d.start:]
            self._held[k] = w.loc[:, (w != 0).any()]
        return self._held[k]


def book(run: LagRunner, p: dict, a=None, b=None) -> ev.BookPath:
    """One parameter set on [a, b]. ``MR.simulate`` puts T-bill interest on idle cash into its
    ``gross``; it is taken out here because ``evidence`` adds it back."""
    sim = run.sim(p).loc[a:b]
    gross = sim["gross"] - (1.0 - sim["exposure"]) * run.d.rf.reindex(sim.index)
    cost = sim["turnover"] * run.cfg["cost_bps"] / 1e4
    return ev.BookPath.from_weights(run.held(p).loc[sim.index], gross, cost)


def grid(axes: dict, answers: dict) -> tuple[list[dict], dict]:
    combos = RM.grid_combos(axes, answers)
    return combos, {k: v for k, v in answers.items() if k not in axes}


def walk_forward(run: LagRunner, axes: dict, answers: dict, bench: pd.Series) -> dict:
    """The walk-forward of ``research_momentum_rotation.final_stage`` on the development period."""
    cfg, v = run.cfg, run.cfg["validation"]
    combos, fixed = grid(axes, answers)
    keys = [va.combo_key(c) for c in combos]
    net = pd.DataFrame({k: run.net({**fixed, **c}) for k, c in zip(keys, combos, strict=True)})
    dev = net.loc[:pd.Timestamp(cfg["dev_end"])]
    act = dev.sub(bench.reindex(dev.index), axis=0)
    folds = va.walk_forward(
        act, combos, grid=axes, train_years=v["train_years"], test_years=v["test_years"],
        expanding=v["expanding"], embargo_days=v["embargo_days"], selection=v["selection"],
        plateau_stat=v["plateau_stat"], switch_cost_bps=v["switch_cost_bps"]).folds
    return {"combos": combos, "fixed": fixed, "keys": keys, "net": net, "act": act,
            "folds": folds}


def stitch(run: LagRunner, pieces: list[tuple[dict, pd.Timestamp, pd.Timestamp]],
           charged: list[bool] | None = None) -> ev.BookPath:
    """Join ``(params, first day, last day)`` pieces; a change of parameters costs
    ``switch_cost_bps`` on the first day of the new piece (``charged[i]`` False: never)."""
    switch = run.cfg["validation"]["switch_cost_bps"] / 1e4
    costs, prev = [], None
    for i, (p, _, _) in enumerate(pieces):
        k = run.key(p)
        change = prev is not None and k != prev and (charged is None or charged[i])
        costs.append(switch if change else 0.0)
        prev = k
    return ev.concat([book(run, p, a, b) for p, a, b in pieces], costs)


def fold_pieces(wf: dict) -> list[tuple[dict, pd.Timestamp, pd.Timestamp]]:
    return [({**wf["fixed"], **f.params}, f.test_start, f.test_end)
            for f in wf["folds"].itertuples()]


def record_path(run: LagRunner, wf: dict, frozen: dict) -> tuple[ev.BookPath, pd.Series]:
    """Walk-forward test years, then the frozen settings from the holdout start (as in the
    original run no switch cost is booked at that boundary). Returns the path and holdout flags."""
    ho = pd.Timestamp(run.cfg["holdout_start"])
    pieces = fold_pieces(wf) + [(frozen, ho, run.d.index[-1])]
    path = stitch(run, pieces, [True] * len(wf["folds"]) + [False])
    return path, pd.Series((path.index >= ho).astype(int), index=path.index)


def check_against_simulator(run: LagRunner, wf: dict, frozen: dict, path: ev.BookPath) -> float:
    """``evidence``'s return must equal ``MR.net_returns`` (stitched as the research does it)."""
    ref = RM.stitch(wf["folds"], {k: wf["net"][k] for k in wf["keys"]},
                    run.cfg["validation"]["switch_cost_bps"])
    ref = pd.concat([ref, run.net(frozen).loc[pd.Timestamp(run.cfg["holdout_start"]):]])
    if not ref.index.equals(path.index):
        raise SystemExit("record path and simulator path cover different days")
    gap = float((path.ret() - ref).abs().max())
    if gap > 1e-6:
        raise SystemExit(f"record path differs from the simulator by {gap:.2e} on a day")
    return gap


# ------------------------------------------------------------------------------ design
def design_in_window(run: LagRunner, bench: pd.Series, lo, hi) -> tuple[dict, list[dict]]:
    """``research_momentum_rotation.design`` with every question ranked on [lo, hi] only."""
    cfg, spec = run.cfg, run.d.spec
    inc = dict(spec["base"])
    inc.update({k: v for k, v in cfg["base_params"].items() if k not in inc})
    log: list[dict] = []
    for q in [q for q in QUESTIONS if q in spec["design"]]:
        best, best_ir = None, -np.inf
        for val in spec["design"][q]:
            x = RM.info_ratio(run.net({**inc, q: val}).loc[lo:hi], bench)
            log.append({"question": q, "value": val, "ir": x})
            if x > best_ir + 1e-12:
                best, best_ir = val, x
        inc[q] = best
    return inc, log


def nested_walk_forward(run: LagRunner, bench: pd.Series, probe: dict) -> dict:
    """The whole design procedure inside every fold, with data up to the fold's training end."""
    cfg, v, spec = run.cfg, run.cfg["validation"], run.d.spec
    dev = run.net(probe).loc[:pd.Timestamp(cfg["dev_end"])].index
    folds = []
    for f in va.make_folds(dev, v["train_years"], v["test_years"], v["expanding"],
                           v["embargo_days"]):
        lo, hi = dev[f["train_lo"]], dev[f["train_hi"] - 1]
        inc, log = design_in_window(run, bench, lo, hi)
        axes = RM.final_axes(spec, inc, log)
        combos, fixed = grid(axes, inc)
        irs = np.array([RM.info_ratio(run.net({**fixed, **c}).loc[lo:hi], bench)
                        for c in combos])
        i, _ = va.select(irs, combos, v["selection"], axes, v["plateau_stat"])
        folds.append({"train": [lo, hi], "test": [dev[f["test_lo"]], dev[f["test_hi"] - 1]],
                      "params": {**fixed, **combos[i]}, "axes": axes,
                      "train_metric": float(irs[i])})
    path = stitch(run, [(f["params"], *f["test"]) for f in folds])
    return {"folds": folds, "path": path}


# ------------------------------------------------------------------------------ figures
def figures(path: ev.BookPath, bid: str) -> dict:
    b = ev.block(path, METRIC, ev.benchmark(bid), bid)
    keep = ("start", "end", "n_days", "point", "lo", "hi", "double_cost", "excess_sharpe",
            "total_sharpe", "cagr", "benchmark_cagr", "max_drawdown", "avg_exposure",
            "alpha_ann", "alpha_t", "beta")
    return {k: b[k] for k in keep}


def step_row(step: str, path: ev.BookPath, holdout: pd.Series, bid: str) -> dict:
    head, ho = path.index[holdout == 0], path.index[holdout == 1]
    a, b = figures(path.loc(head[0], head[-1]), bid), figures(path.loc(ho[0], ho[-1]), bid)
    return {"step": step, "ir": a["point"], "excess_sharpe": a["excess_sharpe"],
            "total_sharpe": a["total_sharpe"], "holdout_ir": b["point"],
            "holdout_excess_sharpe": b["excess_sharpe"]}


def holdings(run: LagRunner, p: dict) -> dict:
    """Names held during, and targets decided at the close of, the two paper-account dates."""
    w, t = run.held(p), run.rotation(p).targets
    out = {}
    for d in PAPER_DATES:
        d = pd.Timestamp(d)
        row = t.loc[d]
        out[str(d.date())] = {
            "held_during_day": sorted(w.columns[w.loc[d] > 1e-9]),
            "targets_decided": None if row.isna().all() else sorted(row.index[row > 1e-9])}
    return out


def fold_results(wf: dict, path: ev.BookPath) -> list[dict]:
    """Choice and return of every test year."""
    r = path.ret()
    return [{"year": f.test_start.year, "params": f.params,
             "ret": float((1 + r.loc[f.test_start:f.test_end]).prod() - 1)}
            for f in wf["folds"].itertuples()]


def data_note(old: list[dict], new: list[dict], ir_old: float, ir_new: float) -> list[str]:
    """A caveat when the data corrections moved the figure through a different yearly choice."""
    if abs(ir_new - ir_old) <= 0.03:
        return []
    a, b = max(zip(old, new, strict=True), key=lambda x: abs(x[1]["ret"] - x[0]["ret"]))
    if a["params"] == b["params"]:
        return [f"With the old, faulty price files the same test gave {ir_old:.2f}, so the "
                "figure is sensitive to the price data."]
    return [f"With the old price files the same test gave {ir_old:.2f}. The corrections changed "
            f"the setting picked for {b['year']}, and that year alone moves the result a lot."]


# ------------------------------------------------------------------------------ old figures
def reproduce_old(sid: str, cfg: dict, rec: dict) -> dict:
    """14 Dec (walk-forward, same close) and 21 Dec (frozen settings, lag 1) from the old data."""
    bid = cfg["strategies"][sid]["benchmark"]
    with old_store():
        data = load_data(sid, cfg)
        bench = data.bench[bid]
        out: dict = {"steps": [], "holdings": {}}
        for lag in (0, 1):
            run = LagRunner(data, cfg, lag)
            wf = walk_forward(run, rec["axes"], rec["answers"], bench)
            path, ho = record_path(run, wf, rec["frozen"])
            check_against_simulator(run, wf, rec["frozen"], path)
            label = ("old data, same-close fill (14 Dec method)" if lag == 0
                     else "old data, trade a day after the signal")
            out["steps"].append(step_row(label, path, ho, bid))
            if sid in STOCKS:
                out["holdings"][lag] = holdings(run, rec["frozen"])
            if lag == 1:
                out["folds_lag1"] = fold_results(wf, path)
                head = ho.index[ho == 0]
                frozen = figures(book(run, rec["frozen"], head[0], head[-1]), bid)
                out["frozen_lag1"] = frozen
    old, new = rec["summary"], out["steps"][0]
    pairs = {"14 Dec headline": (old["point"], new["ir"]),
             "14 Dec holdout": (old["holdout"]["point"], new["holdout_ir"]),
             "21 Dec headline": (rec["lag1"]["point"], out["frozen_lag1"]["point"])}
    out["reproduction"] = {k: {"published": a, "reproduced": b} for k, (a, b) in pairs.items()}
    for k, (a, b) in pairs.items():
        print(f"  reproduce {k}: published {a:+.4f}, rebuilt {b:+.4f}", flush=True)
        if abs(a - b) > 0.01:
            raise SystemExit(f"{sid} {k}: old figure not reproduced")
    return out


# ------------------------------------------------------------------------------ record texts
def git_sha() -> str:
    try:
        return subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT,
                                       text=True).strip()
    except Exception:
        return "unknown"


def correction_text(sid: str, rec: dict) -> str:
    old = rec["lag1"]["point"]
    extra = " Wrong or missing price series fixed." if sid in STOCKS else ""
    return (f"The 21 Dec figure ({old:.2f}) used settings chosen on the years it was judged on. "
            f"Settings are now re-chosen each year from earlier years only.{extra}")


def caveat_list(sid: str, nested_ir: float, head_ir: float) -> list[str]:
    out = [f"If the whole design (which signal, how many positions, which filter) is also redone "
           f"each year from earlier years only, the information ratio is {nested_ir:.2f} instead "
           f"of {head_ir:.2f}."]
    if sid in STOCKS:
        out += ["Only a handful of shares are held, so a few names decide much of the result and "
                "the swings are large."]
        out += ["Delisted shares are missing from the price data, which makes the past look "
                "better than it was."]
    elif sid == "mom_rot_sectors":
        out += ["The fund list was put together knowing which funds exist and trade well today."]
    else:
        out += ["The book holds one fund at a time, so no daily return file is published."]
    out += ["The result depends on which day of the month the book trades; only the month end "
            "is used here.",
            "The years from 2022 had already been looked at twice before this run."]
    return out


def bias_list(sid: str) -> list[str]:
    if sid == "mom_rot_ndx100":
        return ["Nasdaq-100 member lists start in February 2007 (from Wikipedia's change log).",
                "Members with prices: 57% in 2007, 78% in 2016, 93% in 2021."]
    if sid == "mom_rot_sp500":
        return ["S&P 500 members with prices: about 47% in 2000, 62% in 2008, 92% in 2021; "
                "2010 onward is the cleaner window."]
    return ["Fund histories differ in length; each day uses only the funds that existed then."]


# ------------------------------------------------------------------------------ one strategy
def run_strategy(sid: str, cfg: dict, out: Path | None) -> dict:
    print(f"\n== {sid} ==", flush=True)
    spec, rec = cfg["strategies"][sid], old_record(sid)
    bid = spec["benchmark"]
    old = reproduce_old(sid, cfg, rec)

    data = load_data(sid, cfg)
    bench = data.bench[bid]
    run, run0 = LagRunner(data, cfg, 1), LagRunner(data, cfg, 0)
    frozen = rec["frozen"]
    wf = walk_forward(run, rec["axes"], rec["answers"], bench)
    path, ho = record_path(run, wf, frozen)
    gap = check_against_simulator(run, wf, frozen, path)
    first, dev_end = wf["folds"]["test_start"].iloc[0], pd.Timestamp(cfg["dev_end"])
    head = path.index[ho == 0]
    last_head = head[-1]
    head_ir = figures(path.loc(head[0], last_head), bid)["point"]
    print(f"  walk-forward lag 1: IR {head_ir:+.3f}; path matches simulator within {gap:.1e}",
          flush=True)

    # same-close fill (cannot be traded): the same walk-forward at lag 0 on the same data
    wf0 = walk_forward(run0, rec["axes"], rec["answers"], bench)
    path0, ho0 = record_path(run0, wf0, frozen)
    check_against_simulator(run0, wf0, frozen, path0)
    same = step_row("same-close fill (cannot be traded)", path0, ho0, bid)
    upper = {"point": same["ir"], "metric": METRIC, "basis": "excess",
             "holdout": same["holdout_ir"], "label": "same-close fill, cannot be traded"}

    # trials: the 14 Dec design variants and the final grid at lag 1 on the headline window
    combos, fixed = wf["combos"], wf["fixed"]
    sets = {run.key(p): p for p in [*rec["design"], *({**fixed, **c} for c in combos)]}
    trials = [{"params": p, "sharpe": RM.info_ratio(run.net(p).loc[first:dev_end], bench)}
              for p in sets.values()]
    counted = int(rec["summary"]["n_trials"])
    n_trials = len(sets)
    if n_trials != counted:
        print(f"  trial count: the 14 Dec record says {counted}, distinct sets {n_trials}",
              flush=True)

    # sensitivity (grid points at lag 1) and the plateau choice on the whole development period
    ir_dev = np.array([va.annual_sharpe(wf["act"][k]) for k in wf["keys"]])
    i_plat, _ = va.select(ir_dev, combos, cfg["validation"]["selection"], rec["axes"],
                          cfg["validation"]["plateau_stat"])
    plateau = {**fixed, **combos[i_plat]}
    same_as_frozen = run.key(plateau) == run.key(frozen)
    rows = []
    for k, c, irf in zip(wf["keys"], combos, ir_dev, strict=True):
        r = wf["net"][k].loc[:dev_end]
        rows.append({"params": c, "is": float(irf),
                     "oos": RM.info_ratio(wf["net"][k].loc[first:dev_end], bench),
                     "cagr": RM.cagr(r), "max_dd": RM.max_dd(r), "trades": None,
                     "turnover_per_year":
                         float(run.sim({**fixed, **c})["turnover"].loc[:dev_end].mean() * 252)})
    sensitivity = {
        "metric": METRIC, "period": [str(wf["act"].index[0].date()), str(dev_end.date())],
        "axes": rec["axes"], "rows": rows, "chosen": rec["meta"]["frozen_params"],
        "n_trials_total": n_trials,
        "note": "Trade one day after the signal. is = information ratio over the whole "
                "development period, oos = over the walk-forward test years (each setting's own "
                "path). chosen = the 14 Dec frozen settings, which run from 2022."}
    folds = [{"train": [str(f.train_start.date()), str(f.train_end.date())],
              "test": [str(f.test_start.date()), str(f.test_end.date())], "params": f.params,
              "metric": METRIC, "train_metric": float(f.train_sharpe),
              "test_metric": float(f.test_sharpe)} for f in wf["folds"].itertuples()]

    # comparisons
    frozen_is = figures(book(run, frozen, first, last_head), bid)
    nested = nested_walk_forward(run, bench, {**fixed, **combos[0]})
    nest = figures(nested["path"], bid)
    if not nested["path"].index.equals(head):
        raise SystemExit("nested walk-forward covers other days than the headline")
    print(f"  frozen settings lag 1 (in sample) IR {frozen_is['point']:+.3f}; nested IR "
          f"{nest['point']:+.3f}; plateau choice equals frozen set: {same_as_frozen}", flush=True)

    hold = {str(k): v for k, v in old["holdings"].items()}
    paper_check = None
    if sid in STOCKS:
        new_hold = {"0": holdings(run0, frozen), "1": holdings(run, frozen)}
        paper_check = {"old_data": hold, "new_data": new_hold, "same": hold == new_hold}
        print(f"  paper-account dates: same names under old and new data: {hold == new_hold}",
              flush=True)

    steps = [
        {"step": "old published (14 Dec)", "ir": rec["summary"]["point"],
         "holdout_ir": rec["summary"]["holdout"]["point"]},
        old["steps"][0], old["steps"][1],
        step_row("corrected data, trade a day after the signal", path, ho, bid),
    ]
    steps.append({**steps[-1], "step": "idle cash interest and excess convention (final)"})
    compare = {
        "same_close_fill": same,
        "frozen_settings_lag1_development": {**frozen_is, "label": "in sample: settings chosen "
                                             "on these years (the 21 Dec method)"},
        "plateau_choice_lag1_development": {
            "params": plateau, "ir": float(ir_dev[i_plat]), "equals_frozen_set": same_as_frozen,
            "used": "no: the frozen 14 Dec set runs from 2022"},
        "nested_walk_forward_lag1": {
            **nest, "folds": [{"train": [str(x.date()) for x in f["train"]],
                               "test": [str(x.date()) for x in f["test"]],
                               "params": f["params"], "train_metric": f["train_metric"]}
                              for f in nested["folds"]]},
        "steps": steps, "old_reproduction": old["reproduction"], "paper_dates": paper_check,
    }
    meta = {
        "config": "config/research/momentum_rotation.yaml", "git_sha": git_sha(),
        "design_answers": rec["answers"], "final_grid_axes": rec["axes"],
        "frozen_params": rec["meta"]["frozen_params"],
        "universe_rule": rec["meta"].get("universe_rule"),
        "trial_count": f"{n_trials} distinct parameter sets (design variants and final grid); "
                       f"the 14 Dec record counted {counted}",
        "costs": f"{cfg['cost_bps']} bp per unit of turnover on the real trades; a change of "
                 f"settings between test years costs another "
                 f"{cfg['validation']['switch_cost_bps']:.0f} bp; ret_2x doubles both",
        "returns_csv": "walk-forward test years (settings from earlier years only), then from "
                       "2022 the frozen 14 Dec settings; trade one day after the signal",
    }
    overlay = any(f["params"].get("overlay", "none") != "none" for f in folds)
    execution = ("Decides on prices up to the previous day's close and trades at the close on "
                 "the last trading day of each month (order in by 15:50 ET).")
    if overlay:
        execution += " In years where a market trend filter was chosen it is checked daily."
    name, universe = NAMES[sid]
    s = ev.Spec(
        id=sid, name=name, family="momentum_rotation", universe=universe, metric=METRIC,
        benchmark=bid, selection="walk_forward",
        out_of_sample="Settings were re-chosen every year from earlier years only. The short "
                      "list of settings was drawn up after seeing all years to 2021, so this is "
                      "only partly unseen.",
        execution=execution, n_trials=n_trials, correction=correction_text(sid, rec),
        command=f"python scripts/corrections/rotation.py --only {sid}", lag=1,
        caveats=caveat_list(sid, nest["point"], head_ir)
        + data_note(old["folds_lag1"], fold_results(wf, path.loc(None, last_head)),
                    old["steps"][1]["ir"], head_ir),
        known_biases=bias_list(sid),
        holdout_reads=3,
    )
    if len(s.correction) > 200:
        raise SystemExit(f"{sid}: correction text has {len(s.correction)} characters")
    summary = ev.write(s, path, oos=pd.Series(1, index=path.index), holdout=ho, trials=trials,
                       upper_bound=upper, bench_ew=data.ew, sensitivity=sensitivity,
                       folds=folds, meta=meta, compare=compare, out=out, log=out is None)
    if out is None:
        reg = [("14 Dec walk-forward rebuilt, old data", {"lag": 0}, "dev", old["steps"][0]["ir"]),
               ("walk-forward, old data", {"lag": 1}, "dev", old["steps"][1]["ir"]),
               ("frozen settings, old data (21 Dec rebuilt)", {"lag": 1, **frozen}, "dev",
                old["frozen_lag1"]["point"]),
               ("frozen settings over development years, in sample", {"lag": 1, **frozen},
                "dev", frozen_is["point"]),
               ("plateau choice on the development matrix, not used", {"lag": 1, **plateau},
                "dev", float(ir_dev[i_plat])),
               ("nested walk-forward (design redone per fold)", {"lag": 1, "nested": True},
                "dev", nest["point"])]
        ev.register([{"candidate": sid, "params": p, "period": per, "result_sharpe": x,
                      "note": f"[{METRIC}] {what}"} for what, p, per, x in reg])
    res = {
        "summary": {k: summary[k] for k in ("point", "lo", "hi", "double_cost", "deflated_sharpe",
                                            "deflated_sharpe_null_variance", "n_trials",
                                            "verdict", "verdict_text", "excess_sharpe",
                                            "total_sharpe", "alpha_ann", "alpha_t", "beta",
                                            "daily_file", "holdout", "period")},
        "upper_bound": upper, "steps": steps, "reproduction": old["reproduction"],
        "frozen_is": frozen_is, "nested": compare["nested_walk_forward_lag1"],
        "plateau": compare["plateau_choice_lag1_development"], "trials_distinct": len(sets),
        "n_trials": n_trials, "folds": folds, "paper_dates": paper_check, "caveats": s.caveats,
        "disclosure": ev.disclosure(path), "simulator_gap": gap,
        "avg_n_pos": float(path.n_pos.mean()),
    }
    print(f"  verdict {summary['verdict']}: IR {summary['point']:+.3f} "
          f"[{summary['lo']:+.2f}, {summary['hi']:+.2f}], holdout "
          f"{summary['holdout']['point']:+.3f}, distinct trials {len(sets)}/{n_trials}",
          flush=True)
    return res


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--only", default=None, help="comma list of strategy ids")
    ap.add_argument("--dry", default=None, help="write into this folder and register nothing")
    ap.add_argument("--report", default=None, help="also write all figures to this JSON file")
    args = ap.parse_args(argv)
    cfg = load_config()
    out = None if args.dry is None else Path(args.dry)
    results = {}
    for sid in args.only.split(",") if args.only else SIDS:
        results[sid] = run_strategy(sid, cfg, out)
        if args.report:
            Path(args.report).write_text(json.dumps(va.json_safe(results), indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
