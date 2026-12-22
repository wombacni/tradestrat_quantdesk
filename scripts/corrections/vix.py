"""Corrected records of the three VIX rules (vix_term_regime, vix_spike_spy, vix_vrp_spy).

    python scripts/corrections/vix.py             # history/snapshots/local-2026-12-22/
    python scripts/corrections/vix.py --dry DIR   # writes into DIR, registers nothing

Rules, grids, folds, plateau choice and the frozen choice for the years from 2022 are those of
``scripts/research_vix.py`` with ``config/research/vix.yaml`` (imported, not copied). What changes:
money that is not in SPY is idle cash that earns the T-bill rate (the one convention of the
project) instead of sitting in a T-bill fund (BIL, SHY before it), the Sharpe ratio is measured
above the T-bill, and prices carry the current data corrections. The switching cost of both legs
(5 bp SPY + 1 bp cash fund) stays.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import research_vix as rv  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk import vix_signals as vs  # noqa: E402

RULES = ("s1", "s2", "s3")
SIDE_COST = rv.SA_COST / 1e4  # per unit of weight changed, both legs (5 + 1 bp)
HOLD_START = rv.HOLD_START
DEV_END = rv.DEV_END

TEXT = {
    "s1": {
        "name": "S&P 500 or cash, by the VIX term structure",
        "what": "In the S&P 500 while short-dated option volatility is below longer-dated, "
                "otherwise in cash",
    },
    "s2": {
        "name": "Buy the S&P 500 after a VIX spike",
        "what": "In the S&P 500 for a few days after the VIX jumps to an unusually high level, "
                "otherwise in cash",
    },
    "s3": {
        "name": "S&P 500 or cash, by the volatility premium",
        "what": "In the S&P 500 in months when option prices stand well above recent swings, "
                "otherwise in cash",
    },
}


# ------------------------------------------------------------------------------ data
def load(corrected: bool = True) -> tuple[pd.DataFrame, pd.Series]:
    """Panel (SPY, VIX, VIX3M) and the cash-fund return, as research_vix.py loads them.
    ``corrected=False`` reads the stored numbers, for the reproduction of the old figures."""
    if corrected:
        panel, fund = vs.load_panel()
    else:
        raw = vs.st.read_daily
        vs.st.read_daily = lambda *a, **k: raw(*a, **{**k, "corrected": False})
        try:
            panel, fund = vs.load_panel()
        finally:
            vs.st.read_daily = raw
    days = ev.nyse_days(panel.index[0], panel.index[-1])
    if not panel.index.equals(days):
        raise SystemExit("VIX panel is not on the NYSE calendar")
    return panel, fund


# ------------------------------------------------------------------------------ positions
def setup(rule: str) -> dict:
    sc = rv.CFG["standalone"][rule]
    combos = rv.grid_combos(sc["grid"])
    frozen = rv.load_frozen()[rule]
    fi = frozen["frozen_index"]
    if combos[fi] != frozen["params"]:
        raise SystemExit(f"{rule}: frozen index and frozen parameters disagree")
    return {"sc": sc, "grid": sc["grid"], "combos": combos,
            "keys": [va.combo_key(c) for c in combos],
            "extra": {k: v for k, v in sc.items() if k == "min_hist"},
            "frozen": frozen, "fi": fi}


def weights(rule: str, s: dict, panel: pd.DataFrame, lag: int) -> dict[str, pd.Series]:
    """Per parameter set the SPY weight held DURING each day, decided at the close before it."""
    return {k: vs.held(vs.decided(rule, panel, c, lag, cfg=s["extra"]), fill=0.0)
            for k, c in zip(s["keys"], s["combos"], strict=True)}


def live_date(rule: str, s: dict, panel: pd.DataFrame) -> pd.Timestamp:
    """First day on which every grid point has a signal (as in research_vix.py, lag 1)."""
    firsts = [vs.signal(rule, panel, c, cfg=s["extra"]).first_valid_index() for c in s["combos"]]
    return max(firsts) + pd.Timedelta(days=rv.CFG["lag"] + 3)


def book(w: pd.Series, spy: pd.Series) -> ev.BookPath:
    """SPY position ``w``; the rest is idle cash (its interest is added by ``evidence``)."""
    cost = w.diff().abs().fillna(0.0) * SIDE_COST
    return ev.BookPath.from_weights(pd.DataFrame({"SPY": w}), w * spy.reindex(w.index), cost)


def fund_return(w: pd.Series, spy: pd.Series, fund: pd.Series) -> pd.Series:
    """The old convention: the rest sits in the T-bill fund (BIL, SHY before), same cost."""
    gross = w * spy.reindex(w.index) + (1.0 - w) * fund.reindex(w.index).fillna(0.0)
    return gross - w.diff().abs().fillna(0.0) * SIDE_COST


def choose_folds(s: dict, w: dict[str, pd.Series], ret_of, live: pd.Timestamp):
    """Walk-forward choice per calendar year with the original rule: plateau choice on the
    Sharpe ratio of the daily net return of the earlier years, ``embargo`` days dropped."""
    mat = pd.DataFrame({k: ret_of(w[k]) for k in s["keys"]}).loc[live:]
    folds = rv.window_bounds(mat.index, s["sc"]["first_test_year"], DEV_END,
                             rv.CFG["embargo_days"])
    for f in folds:
        i, tr = rv.choose(mat, s["combos"], s["grid"], f["train_end"])
        f.update(i=i, params=s["combos"][i], train_sharpe=tr)
    return mat, folds


def stitch(s: dict, w: dict[str, pd.Series], folds: list) -> pd.Series:
    """Test years with that year's choice, then from 2022 the frozen choice."""
    parts = [w[s["keys"][f["i"]]].loc[f["start"]: f["end"] - pd.Timedelta(days=1)] for f in folds]
    parts.append(w[s["keys"][s["fi"]]].loc[HOLD_START:])
    return pd.concat(parts)


# ------------------------------------------------------------------------------ figures
def sharpes(r: pd.Series) -> dict:
    """Total and excess (above the T-bill) Sharpe ratio, development and from 2022."""
    rf = ev.tbill(r.index)
    out = {}
    for tag, sel in (("dev", r.index <= DEV_END), ("holdout", r.index >= HOLD_START)):
        out[tag] = {"total": va.annual_sharpe(r[sel]), "excess": va.annual_sharpe((r - rf)[sel])}
    return out


def variant(rule: str, s: dict, panel, fund, mode: str, lag: int = 1) -> dict:
    """One convention end to end: choice per year and path. ``mode``: fund | tbill."""
    spy = panel["spy"].pct_change().fillna(0.0)
    live = live_date(rule, s, panel)
    w = weights(rule, s, panel, lag)
    if mode == "fund":
        ret_of = lambda x: fund_return(x, spy, fund)  # noqa: E731
    else:
        ret_of = lambda x: book(x, spy).ret()  # noqa: E731
    mat, folds = choose_folds(s, w, ret_of, live)
    path = stitch(s, w, folds)
    return {"spy": spy, "live": live, "w": w, "mat": mat, "folds": folds, "path": path,
            "ret": ret_of(path)}


def old_headline(rule: str, v: dict, old: dict) -> dict:
    """The old published numbers from the old settings and the uncorrected data."""
    got = sharpes(v["ret"])
    out = {"dev": {"published": old["point"], "reproduced": got["dev"]["total"]},
           "holdout": {"published": old["holdout"]["point"],
                       "reproduced": got["holdout"]["total"]}}
    for k, x in out.items():
        if abs(x["published"] - x["reproduced"]) > 0.01:
            raise SystemExit(f"{rule} {k}: old figure not reproduced {x}")
    return out


def fold_changes(folds: list, frozen: dict) -> list[dict]:
    old = {f["year"]: f["params"] for f in frozen["folds"]}
    return [{"year": f["year"], "old": old.get(f["year"]), "new": f["params"]}
            for f in folds if old.get(f["year"]) != f["params"]]


def run(rule: str, out: Path | None, log: bool) -> dict:
    s = setup(rule)
    sid, sc = s["sc"]["id"], s["sc"]
    old = ev.previous(sid)["summary"]

    raw_panel, raw_fund = load(corrected=False)
    v_old = variant(rule, s, raw_panel, raw_fund, "fund")
    reproduced = old_headline(rule, v_old, old)
    panel, fund = load()
    v_data = variant(rule, s, panel, fund, "fund")
    v = variant(rule, s, panel, fund, "tbill")

    w, spy = v["path"], v["spy"]
    path = book(w, spy)
    idx = path.index
    rf = ev.tbill(idx)
    oos = pd.Series(1, index=idx)
    holdout = pd.Series((idx >= HOLD_START).astype(int), index=idx)
    ret, ex = path.ret(), path.ret() - rf
    dev = idx[idx <= DEV_END]

    # every grid point on the headline window, same lag and conventions
    trials = []
    for k, c in zip(s["keys"], s["combos"], strict=True):
        b = book(v["w"][k].loc[dev[0]:dev[-1]], spy)
        trials.append({"params": c, "sharpe": va.annual_sharpe(b.ret() - ev.tbill(b.index))})

    # same-close fill (cannot be traded): same years, same choices, signal of day t
    w0 = stitch(s, weights(rule, s, panel, 0), v["folds"])
    b0 = book(w0, spy)
    same = sharpes(b0.ret())

    # against simply holding SPY, and SPY's own score in the same test
    comp = {}
    for tag, sel in (("dev", idx <= DEV_END), ("holdout", idx >= HOLD_START)):
        d = idx[sel]
        m = ev.tearsheet.align_benchmark(ev.benchmark("SPY"), idx)[d] - rf[d]
        ci = vs.paired_sharpe_ci(ex[d], m, rv.CFG["n_boot"], rv.CFG["boot_block"],
                                 seed=rv.CFG["seed"])
        comp[tag] = {"sharpe": va.annual_sharpe(ex[d]), "spy_sharpe": va.annual_sharpe(m),
                     "diff": ci["diff"], "diff_lo": ci["lo"], "diff_hi": ci["hi"],
                     "max_drawdown": float(ev.tearsheet.drawdown_series(ret[d]).min()),
                     "spy_max_drawdown": float(ev.tearsheet.drawdown_series(m + rf[d]).min()),
                     "avg_exposure": float(path.exposure[d].mean()),
                     "days_in_market": float((path.exposure[d] > 0).mean())}
    n_trials = rv.N_POOLED
    sh = [t["sharpe"] for t in trials]
    spy_dev = ev.tearsheet.align_benchmark(ev.benchmark("SPY"), dev) - rf[dev]
    spy_dsr = va.deflated_sharpe(spy_dev, sh, n_trials=n_trials)

    ret_old_convention = sharpes(v_data["ret"])
    new = sharpes(ret)
    # idle cash at the T-bill rate but with the yearly choices of the old research, to separate
    # the effect of the cash rate itself from a choice that flips because of it
    old_params = {f["year"]: f["params"] for f in s["frozen"]["folds"]}
    same_choices = [{**f, "i": s["combos"].index(old_params[f["year"]])} for f in v["folds"]]
    kept = sharpes(book(stitch(s, v["w"], same_choices), spy).ret())
    steps = [
        {"step": "old published", "dev": old["point"], "holdout": old["holdout"]["point"],
         "basis": "total return, rest in BIL/SHY, stored prices"},
        {"step": "current data corrections", "dev": ret_old_convention["dev"]["total"],
         "holdout": ret_old_convention["holdout"]["total"], "basis": "total return, BIL/SHY"},
        {"step": "rest is idle cash at the T-bill rate, old yearly choices",
         "dev": kept["dev"]["total"], "holdout": kept["holdout"]["total"],
         "basis": "total return"},
        {"step": "yearly choices redone on that series", "dev": new["dev"]["total"],
         "holdout": new["holdout"]["total"], "basis": "total return"},
        {"step": "Sharpe above the T-bill (final)", "dev": new["dev"]["excess"],
         "holdout": new["holdout"]["excess"], "basis": "excess return"},
    ]

    dsr_note = ("A deflated Sharpe near 1 here does not mean skill: it" if rule == "s1"
                else "The deflated Sharpe")
    caveats = [
        f"{dsr_note} only tests against zero, not against the market; simply holding SPY scores "
        f"{spy_dsr:.2f} in the same test.",
        f"Against simply holding SPY: Sharpe {comp['dev']['sharpe']:.2f} against "
        f"{comp['dev']['spy_sharpe']:.2f} in the test years and {comp['holdout']['sharpe']:.2f} "
        f"against {comp['holdout']['spy_sharpe']:.2f} since 2022.",
    ]
    if rule == "s1":
        caveats += [
            f"Since 2022 its worst fall was {-comp['holdout']['max_drawdown']:.0%} against "
            f"{-comp['holdout']['spy_max_drawdown']:.0%} for SPY.",
            "It reads the VIX index levels, not VIX futures prices.",
        ]
    if rule == "s2":
        caveats += [
            f"In the market on only {comp['dev']['days_in_market']:.0%} of the test days, after a "
            "small number of separate panics, so the ranges are wide.",
            f"Its worst fall in the test years was {-comp['dev']['max_drawdown']:.0%}.",
        ]
    if rule == "s3":
        caveats += [
            f"On average {comp['dev']['avg_exposure']:.0%} of the money is in the S&P 500, so most "
            "of its return is the market's own.",
            "One yearly choice weighs a lot: with the old T-bill fund as cash the test-year "
            f"Sharpe is {ret_old_convention['dev']['excess']:.2f}, because the choice for 2009 "
            "was then different.",
        ]
    caveats.append("Few separate crises lie in the data.")

    correction = ("Uninvested money now earns the T-bill rate instead of sitting in a T-bill "
                  "fund, and Sharpe is now measured above T-bills. No daily file is published.")
    if fold_changes(v["folds"], s["frozen"]):
        correction = ("Idle money now earns the T-bill rate, not a T-bill fund, which changes one "
                      "yearly choice; Sharpe is measured above T-bills. No daily file is "
                      "published.")
    spec = ev.Spec(
        id=sid, name=TEXT[rule]["name"], family=sc["family"],
        universe=f"{TEXT[rule]['what']}. SPY and cash only, long only, no borrowing",
        metric="sharpe", benchmark="SPY", selection="walk_forward",
        out_of_sample=(
            "Settings were re-chosen every year from earlier years only. The rule and its short "
            "list of settings were written by someone who knew the market history, and the years "
            "since 2022 have been read before."),
        execution=(
            "Uses S&P 500 and VIX values up to the previous day's close and trades SPY at the "
            "close of the decision day, one day after the signal."),
        n_trials=n_trials, correction=correction,
        command="python scripts/corrections/vix.py", caveats=caveats,
        data_source=("Local store: Yahoo daily bars (SPY, ^VIX, ^VIX3M, adjusted, corrected), "
                     "T-bill rate FRED DTB3"),
    )

    folds = []
    for f in v["folds"]:
        k = s["keys"][f["i"]]
        tr = v["mat"].loc[:f["train_end"]].index
        te = ex.loc[f["start"]: f["end"] - pd.Timedelta(days=1)]
        b = book(v["w"][k].loc[tr[0]:tr[-1]], spy)
        folds.append({
            "train": [str(tr[0].date()), str(tr[-1].date())],
            "test": [str(te.index[0].date()), str(te.index[-1].date())],
            "params": f["params"],
            "train_metric": va.annual_sharpe(b.ret() - ev.tbill(b.index)),
            "test_metric": va.annual_sharpe(te), "metric": "sharpe"})
    sensitivity = {
        "metric": "sharpe", "period": [str(dev[0].date()), str(dev[-1].date())],
        "axes": s["grid"], "chosen": s["frozen"]["params"], "n_trials_total": n_trials,
        "rows": [{"params": t["params"], "is": t["sharpe"], "oos": None, "cagr": None,
                  "max_dd": None, "trades": None} for t in trials]}

    recomputed_i, _ = rv.choose(v["mat"], s["combos"], s["grid"], DEV_END)
    compare = {
        "steps": steps,
        "old_figures_reproduced": reproduced,
        "bil_fund_version": {"note": "same rule with the rest in the T-bill fund (BIL, SHY "
                             "before), choices made on that series", **ret_old_convention},
        "idle_cash_version": new,
        "fold_choices_changed": fold_changes(v["folds"], s["frozen"]),
        "frozen_choice_used_from_2022": s["frozen"]["params"],
        "choice_on_all_development_years_now": s["combos"][recomputed_i],
        "same_close": same,
        "against_spy": comp,
        "spy_deflated_sharpe_same_test": spy_dsr,
    }
    meta = {
        "config": "config/research/vix.yaml, config/research/vix_frozen.json",
        "costs": "6 bp per unit of weight changed (5 bp SPY plus 1 bp for the cash leg), as in "
                 "the original research; costs.json shows multiples of that",
        "selection_note": "the yearly choice uses the plateau rule on the Sharpe ratio of the "
                          "net daily return (with interest), as in the original research; the "
                          "figures shown for it are measured above the T-bill",
    }
    summary = ev.write(
        spec, path, oos=oos, holdout=holdout, trials=trials,
        upper_bound={"point": same["dev"]["excess"], "metric": "sharpe", "basis": "excess",
                     "holdout": same["holdout"]["excess"],
                     "label": "same-close fill, cannot be traded"},
        folds=folds, sensitivity=sensitivity, meta=meta, compare=compare,
        out=out, log=log)
    if log:
        note = "[sharpe] comparison run"
        base = {"candidate": sid, "params": {"cash": "BIL/SHY fund", "lag": 1}}
        ev.register([
            {**base, "period": "dev", "result_sharpe": ret_old_convention["dev"]["excess"],
             "note": note},
            {**base, "period": "holdout (read before)",
             "result_sharpe": ret_old_convention["holdout"]["excess"], "note": note},
            {"candidate": sid, "params": {"lag": 0}, "period": "holdout (read before)",
             "result_sharpe": same["holdout"]["excess"],
             "note": "[sharpe] same-close upper bound, not tradable"},
        ])
    return {"summary": summary, "compare": compare,
            "check": float(np.abs(ret - (path.gross + path.interest() - path.cost)).max())}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    a = ap.parse_args()
    for rule in RULES:
        r = run(rule, a.dry, log=a.dry is None)
        s, c = r["summary"], r["compare"]
        h = s["holdout"]
        u = s["upper_bound"]
        print(f"{s['id']}: {s['point']:.3f} [{s['lo']:.2f},{s['hi']:.2f}] "
              f"2x {s['double_cost']:.3f} holdout {h['point']:.3f} [{h['lo']:.2f},{h['hi']:.2f}] "
              f"dsr {s['deflated_sharpe']:.3f} total {s['total_sharpe']:.3f} "
              f"verdict {s['verdict']} same-close {u['point']:.3f}/{u['holdout']:.3f} "
              f"daily_file {s['daily_file']} alpha_t {s['alpha_t']:.2f} beta {s['beta']:.2f}")
        for st in c["steps"]:
            print(f"   {st['step']:40s} dev {st['dev']:.4f} holdout {st['holdout']:.4f}")
        print("   fold choices changed:", c["fold_choices_changed"])
        print("   dev choice now:", c["choice_on_all_development_years_now"],
              "frozen:", c["frozen_choice_used_from_2022"])
        for k, x in c["against_spy"].items():
            print(f"   {k}: " + " ".join(f"{n}={val:.3f}" for n, val in x.items()))


if __name__ == "__main__":
    main()
