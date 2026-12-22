"""Corrected records of the 18 VIX and volatility overlays (<base>__ov_o1..o3).

    python scripts/corrections/overlays.py             # history/snapshots/local-2026-12-22/
    python scripts/corrections/overlays.py --dry DIR   # writes into DIR, registers nothing

Run after the six base records have been written by this machine's correction run: the bases come
from ``evidence.load_path`` (walk-forward plus frozen holdout path, next-close fills), not from
the same-close records of 14 Dec. Rules, grids, the first test year, the one choice pooled over
five books and the settings frozen for the years from 2022 are those of
``scripts/research_vix.py`` with ``config/research/vix.yaml`` and ``vix_frozen.json``.

The multiplier m is known from data up to the previous day, traded at the close, and scales the
whole base book: positions, exposure and cost by m, plus 5 bp on every change of m (the config
charges "|change in m|"; with bases that are never above fully invested this is at least as much
as charging it on the base's exposure). Money not used earns the T-bill rate.

Step 1 of every run reproduces the published figures from the 14 Dec bases and the old code.
"""

from __future__ import annotations

import argparse
import contextlib
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import research_vix as rv  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk import vix_signals as vs  # noqa: E402

CFG = rv.CFG
RULES = ("o1", "o2", "o3")
TARGETS, POOL = CFG["targets"], CFG["pool"]
DEV_END, HOLD_START = rv.DEV_END, rv.HOLD_START
FIRST = pd.Timestamp("2010-01-01")
OV = rv.OV_COST / 1e4
SNAP = ROOT / "history" / "snapshots"
OLD_BASES = SNAP / CFG["base_run"]                  # 14 Dec, same-close
OLD_RUN = SNAP / CFG["run"]                         # 21 Dec, the published overlay records
NEW_RUN = SNAP / ev.RUN_DATE.join(["local-", ""])
WHAT = {"o1": "holds less when near-term fear is high",
        "o2": "holds less when the VIX is unusually high",
        "o3": "holds less when its own swings grow"}
SHORT = {"mom_rot_ndx100": "Nasdaq-100 momentum rotation",
         "mom_rot_sp500": "S&P 500 momentum rotation",
         "mom_rot_sectors": "Sector fund rotation", "dual_momentum_etf": "Dual momentum funds",
         "meanrev_etf_opt": "Index fund dip buying", "portfolio_core": "Core book"}
HOW = {"o1": "the ratio of the one-month to the three-month VIX",
       "o2": "how high the VIX is against its own past",
       "o3": "how much the book itself has moved lately"}


# ------------------------------------------------------------------------------ data
@contextlib.contextmanager
def stored_prices():
    """``vs.load_panel`` without the price corrections (to reproduce the old figures)."""
    real = vs.st.read_daily
    vs.st.read_daily = lambda *a, **k: real(*a, **{**k, "corrected": False})
    try:
        yield
    finally:
        vs.st.read_daily = real


def load_bases() -> dict[str, tuple[ev.BookPath, pd.Series, pd.Series]]:
    return {sid: ev.load_path(sid) for sid in TARGETS}


# ------------------------------------------------------------------------------ overlay
def multiplier(rule: str, params: dict, panel: pd.DataFrame | None, base_ret: pd.Series,
               lag: int = 1) -> pd.Series:
    """The share of the base book held DURING each day of ``base_ret``: decided at the previous
    close from data up to ``lag`` days before that."""
    cfg = CFG["overlays"][rule]
    if rule == "o3":
        return vs.held(vs.decided(rule, None, params, lag, ret=base_ret, cfg=cfg))
    h = vs.held(vs.decided(rule, panel, params, lag, cfg=cfg))
    return h.reindex(base_ret.index, method="ffill").fillna(1.0)


def scaled(base: ev.BookPath, m: pd.Series) -> ev.BookPath:
    """The base book held at the share ``m``."""
    m = m.reindex(base.index).astype(float)
    if m.isna().any():
        raise ValueError("multiplier has gaps")
    change = m.diff().abs().fillna(0.0)
    return ev.BookPath(base.gross * m, base.cost * m + OV * change, base.long * m,
                       base.exposure * m, base.n_pos.where(m > 0, 0.0), base.reveals)


# ------------------------------------------------------------------------- pooled choice
def pooled_choice(rule: str, rets: dict[str, dict[str, pd.Series]]) -> dict:
    """The original choice: the plateau rule on the equal-weight average of the pool books'
    overlay returns, per test year on earlier days only, and once on all development days.
    ``rets[combo key][book]``: overlay return of every book."""
    oc = CFG["overlays"][rule]
    combos = rv.grid_combos(oc["grid"])
    keys = [va.combo_key(c) for c in combos]
    pooled = pd.DataFrame({k: pd.concat([rets[k][s] for s in POOL], axis=1).mean(axis=1)
                           for k in keys}).sort_index()
    folds = []
    for f in rv.window_bounds(pooled.index, oc["first_test_year"], DEV_END, CFG["embargo_days"]):
        i, train = rv.choose(pooled, combos, oc["grid"], f["train_end"])
        folds.append({**f, "params": combos[i], "key": keys[i], "train_sharpe": train})
    now, _ = rv.choose(pooled, combos, oc["grid"], DEV_END)
    return {"combos": combos, "keys": keys, "folds": folds, "now": combos[now],
            "pooled": pooled}


def stitch(m: dict[str, pd.Series], folds: list[dict], frozen_key: str) -> pd.Series:
    """Yearly chosen multipliers, then the frozen one from the holdout start."""
    parts = [m[f["key"]].loc[f["start"]:f["end"] - pd.Timedelta(days=1)] for f in folds]
    parts.append(m[frozen_key].loc[HOLD_START:])
    return pd.concat(parts)


def frozen_params(rule: str) -> dict:
    return rv.load_frozen()[rule]["params"]


def version(rule: str, panel: pd.DataFrame, base_rets: dict[str, pd.Series], combine) -> dict:
    """Multipliers, returns, choices and stitched paths for one way of building the overlay.
    ``combine(sid, m) -> daily return`` of the base of ``sid`` held at the share ``m``."""
    combos = rv.grid_combos(CFG["overlays"][rule]["grid"])
    m = {va.combo_key(c): {s: multiplier(rule, c, panel, base_rets[s]) for s in TARGETS}
         for c in combos}
    rets = {k: {s: combine(s, m[k][s]) for s in TARGETS} for k in m}
    ch = pooled_choice(rule, rets)
    fk = va.combo_key(frozen_params(rule))
    stitched = {s: stitch({k: m[k][s] for k in m}, ch["folds"], fk) for s in TARGETS}
    return {**ch, "m": m, "rets": rets, "stitched": stitched}


def window_stats(r: pd.Series, rf: pd.Series | None, days: dict) -> dict:
    """Sharpe ratio (above ``rf`` when given) per window."""
    x = r if rf is None else r - rf.reindex(r.index)
    return {tag: va.annual_sharpe(x.reindex(d).dropna()) for tag, d in days.items()}


def windows(sid: str, bases: dict) -> dict:
    """The original development and holdout days of one base."""
    path, oos, hold = bases[sid]
    ix = path.index
    dev = ix[(oos == 1) & (hold == 0) & (ix >= FIRST) & (ix <= DEV_END)]
    return {"dev": dev, "holdout": ix[hold == 1]}


# ------------------------------------------------------------------------------ old figures
def old_versions(rule: str) -> dict:
    """The published construction: 14 Dec returns, BIL (SHY) on the unused share, stored
    prices. Returns per book the stitched overlay and the base, and their old windows."""
    base = rv.load_base(OLD_BASES, TARGETS, None)
    with stored_prices():
        panel, cash = vs.load_panel()
    rets = {s: base[s]["ret"] for s in TARGETS}

    def combine(sid, m):
        return vs.path_returns(rets[sid], cash, m, rv.OV_COST, 1.0)["ret"]

    v = version(rule, panel, rets, combine)
    out = {}
    for s in TARGETS:
        b = base[s]
        days = {"dev": b.index[(b["oos"] == 1) & (b["holdout"] == 0) & (b.index >= FIRST)
                               & (b.index <= DEV_END)],
                "holdout": b.index[b["holdout"] == 1]}
        r = combine(s, v["stitched"][s])
        out[s] = {"over": window_stats(r, None, days), "base": window_stats(rets[s], None, days)}
    out["choices"] = [f["params"] for f in v["folds"]]
    return out


def reproduce(rule: str, old: dict) -> None:
    frozen = rv.load_frozen()[rule]
    want = [f["params"] for f in frozen["folds"]]
    if old["choices"] != want:
        raise SystemExit(f"{rule}: old yearly choices not reproduced: {old['choices']}")
    for s in TARGETS:
        rec = json.loads((OLD_RUN / f"{s}__ov_{rule}" / "summary.json").read_text())
        for tag, value in (("dev", rec["point"]), ("holdout", rec["holdout"]["point"])):
            if abs(old[s]["over"][tag] - value) > 0.01:
                raise SystemExit(f"{s}__ov_{rule} {tag}: published {value:.4f} not reproduced "
                                 f"({old[s]['over'][tag]:.4f})")


# ------------------------------------------------------------------------------ one record
def compare_to_base(path: ev.BookPath, base: ev.BookPath, days: pd.DatetimeIndex) -> dict:
    """Overlay against the unchanged book on the same days; Sharpe ratios above T-bills."""
    a, b = path.ret().reindex(days), base.ret().reindex(days)
    rf = ev.tbill(path.index).reindex(days)
    ci = vs.paired_sharpe_ci(a - rf, b - rf, CFG["n_boot"], CFG["boot_block"], seed=CFG["seed"])
    return {"start": str(days[0].date()), "end": str(days[-1].date()), "n_days": len(days),
            "sharpe": va.annual_sharpe(a - rf), "base_sharpe": va.annual_sharpe(b - rf),
            "diff": ci["diff"], "diff_lo": ci["lo"], "diff_hi": ci["hi"],
            "max_drawdown": vs.max_drawdown(a), "base_max_drawdown": vs.max_drawdown(b),
            "cagr": vs.cagr(a), "base_cagr": vs.cagr(b)}


def caveats(rule: str, sid: str, cmp: dict, acted: str | None) -> list[str]:
    d, h = cmp["dev"], cmp["holdout"]
    out = [
        f"Against the unchanged strategy on the same days: Sharpe {d['sharpe']:.2f} against "
        f"{d['base_sharpe']:.2f} before 2022 and {h['sharpe']:.2f} against "
        f"{h['base_sharpe']:.2f} since.",
        f"The difference before 2022 is {d['diff']:+.2f} (95% range {d['diff_lo']:+.2f} to "
        f"{d['diff_hi']:+.2f}); since 2022 {h['diff']:+.2f} ({h['diff_lo']:+.2f} to "
        f"{h['diff_hi']:+.2f}).",
        f"Largest fall before 2022: {d['max_drawdown']:.0%} against {d['base_max_drawdown']:.0%} "
        f"unchanged; since 2022: {h['max_drawdown']:.0%} against {h['base_max_drawdown']:.0%}.",
        "One setting is chosen for all books from five of them together; it is not fitted to "
        "this one.",
    ]
    if rule == "o3":
        out.append("This rule needs about a year of the strategy's own results before it can "
                   f"act; here it first cut back on {acted}." if acted else
                   "This rule never cut back on this book.")
    out.append("A deflated Sharpe near 1 says nothing about this rule: it comes from the base "
               "strategy, and the settings tried are very alike.")
    out.append("Everything said about the unchanged strategy applies here too.")
    return out


def record(rule: str, sid: str, bases: dict, v: dict, facts: dict, out: Path | None,
           log: bool) -> dict:
    oid = f"{sid}__ov_{rule}"
    base, oos_b, hold_b = bases[sid]
    days = windows(sid, bases)
    m = v["stitched"][sid]
    full = scaled(base.loc(m.index[0], None), m)
    start = days["dev"][0]
    path = full.loc(start, None)
    keep = days["dev"].append(days["holdout"])
    if not path.index.equals(keep):
        raise SystemExit(f"{oid}: record days are not one block")
    idx = path.index
    oos = pd.Series(1, index=idx)
    holdout = hold_b.reindex(idx).astype(int)
    rf = ev.tbill(base.index)

    trials = []
    for c, k in zip(v["combos"], v["keys"], strict=True):
        p = scaled(base, v["m"][k][sid])
        trials.append({"params": c,
                       "sharpe": va.annual_sharpe((p.ret() - rf).reindex(days["dev"]))})
    cmp = {tag: compare_to_base(path, base, d) for tag, d in days.items()}
    cut = m.loc[start:]
    acted = cut[cut < 1 - 1e-9]
    acted = str(acted.index[0].date()) if len(acted) else None
    held = {"average_share": float(cut.mean()), "days_below_full": float((cut < 1).mean()),
            "first_cut": acted, "changes_per_year": float((cut.diff().abs() > 0).mean() * 252),
            "share_change_per_year": float(cut.diff().abs().sum() / len(cut) * 252)}
    base_record = json.loads((NEW_RUN / sid / "summary.json").read_text())
    f = facts[oid]
    old_rec = ev.previous(oid)["summary"]
    steps = [
        {"step": "old published (same-close base)", "dev": old_rec["point"],
         "holdout": old_rec["holdout"]["point"], "base_dev": f["old"]["base"]["dev"],
         "base_holdout": f["old"]["base"]["holdout"], "basis": "total return"},
        {"step": "corrected next-close base and data, unused share still in BIL",
         "dev": f["bil"]["over"]["dev"], "holdout": f["bil"]["over"]["holdout"],
         "base_dev": f["bil"]["base"]["dev"], "base_holdout": f["bil"]["base"]["holdout"],
         "basis": "total return"},
        {"step": "unused share at the T-bill rate", "dev": f["total"]["over"]["dev"],
         "holdout": f["total"]["over"]["holdout"], "base_dev": f["total"]["base"]["dev"],
         "base_holdout": f["total"]["base"]["holdout"], "basis": "total return"},
        {"step": "Sharpe above the T-bill (final)", "dev": cmp["dev"]["sharpe"],
         "holdout": cmp["holdout"]["sharpe"], "base_dev": cmp["dev"]["base_sharpe"],
         "base_holdout": cmp["holdout"]["base_sharpe"], "basis": "excess return"},
    ]
    n_trials = rv.N_POOLED
    compare = {"against_unchanged": cmp, "steps": steps, "multiplier": held,
               "yearly_choices": [{"year": x["year"], "params": x["params"]} for x in v["folds"]],
               "old_yearly_choices": facts["old_choices"][rule],
               "frozen_choice_used_from_2022": frozen_params(rule),
               "choice_on_all_development_years_now": v["now"]}
    what = WHAT[rule]
    spec = ev.Spec(
        id=oid, name=f"{SHORT[sid]} that {what}", family="vix_overlay",
        universe=f"The book of '{base_record['name']}', held in full or in part",
        metric="sharpe", benchmark=None, selection="walk_forward", parent=sid,
        out_of_sample=("The setting was re-chosen every year from earlier years only; the years "
                       "since 2022 have been read before."),
        execution=(f"The share held is set from {HOW[rule]} up to the previous day and traded "
                   "at the close."),
        n_trials=n_trials,
        correction=("The base used a same-close fill that cannot be traded; the rule now runs "
                    "on the corrected base, unused money earns T-bills, Sharpe is measured "
                    "above them."),
        command="python scripts/corrections/overlays.py",
        caveats=caveats(rule, sid, cmp, acted),
        base={"id": sid,
              **{k: cmp["dev"][k] for k in ("base_sharpe", "diff", "diff_lo", "diff_hi")},
              "holdout_base_sharpe": cmp["holdout"]["base_sharpe"],
              "holdout_diff": cmp["holdout"]["diff"]},
        data_source=("Corrected path of the base strategy; SPY, VIX and three-month VIX from the "
                     "local store; T-bill rate FRED DTB3"),
    )
    folds = []
    for x in v["folds"]:
        r = (scaled(base, v["m"][x["key"]][sid]).ret() - rf)
        train = r.loc[:x["train_end"]]
        test = (path.ret() - rf.reindex(idx)).loc[x["start"]:x["end"] - pd.Timedelta(days=1)]
        if len(test) < 21 or len(train) < 60:
            continue
        folds.append({"train": [str(train.index[0].date()), str(train.index[-1].date())],
                      "test": [str(test.index[0].date()), str(test.index[-1].date())],
                      "params": x["params"], "train_metric": va.annual_sharpe(train),
                      "test_metric": va.annual_sharpe(test), "metric": "sharpe"})
    sensitivity = {
        "metric": "sharpe", "period": [str(start.date()), CFG["dev_end"]],
        "axes": CFG["overlays"][rule]["grid"], "chosen": frozen_params(rule),
        "n_trials_total": n_trials,
        "rows": [{"params": t["params"],
                  "is": va.annual_sharpe((scaled(base, v["m"][k][sid]).ret() - rf)
                                         .loc[:DEV_END]),
                  "oos": t["sharpe"], "cagr": None, "max_dd": None, "trades": None}
                 for t, k in zip(trials, v["keys"], strict=True)]}
    meta = {
        "config": "config/research/vix.yaml",
        "costs": ("the base book's cost times the share held, plus 5 bp on every change of the "
                  "share (double cost: both doubled)"),
        "base_record": sid, "frozen_params": frozen_params(rule),
        "selection_note": ("the yearly choice uses the plateau rule on the average total return "
                           "of five books with the overlay; fold figures shown are this book's, "
                           "above the T-bill"),
        "approximation": "the share is applied to the daily return of the base book",
    }
    summary = ev.write(spec, path, oos=oos, holdout=holdout, trials=trials, folds=folds,
                       sensitivity=sensitivity, meta=meta, compare=compare, out=out, log=log)
    if log:
        ev.register([{"candidate": oid, "params": {"against": sid}, "period": p,
                      "result_sharpe": cmp[t]["base_sharpe"],
                      "note": "[sharpe] unchanged base on the same days"}
                     for t, p in (("dev", "dev"), ("holdout", "holdout (read before)"))])
    return {"summary": summary, "compare": compare}


# ------------------------------------------------------------------------------ main
def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    a = ap.parse_args()
    bases = load_bases()
    panel, bil = vs.load_panel()
    days_ok = ev.nyse_days()
    if not panel.index.isin(days_ok).all():
        raise SystemExit("VIX panel holds days that are no NYSE sessions")
    base_rets = {s: bases[s][0].ret() for s in TARGETS}
    wins = {s: windows(s, bases) for s in TARGETS}
    results = []
    for rule in RULES:
        old = old_versions(rule)
        reproduce(rule, old)
        print(rule, "old figures reproduced", flush=True)

        def with_bil(sid, m):
            return vs.path_returns(base_rets[sid], bil, m, rv.OV_COST, 1.0)["ret"]

        def with_tbill(sid, m):
            return scaled(bases[sid][0], m).ret()

        vb = version(rule, panel, base_rets, with_bil)
        v = version(rule, panel, base_rets, with_tbill)
        facts: dict = {"old_choices": {rule: old["choices"]}}
        for sid in TARGETS:
            rf = ev.tbill(bases[sid][0].index)
            rb = with_bil(sid, vb["stitched"][sid])
            rt = with_tbill_path(bases[sid][0], v["stitched"][sid])
            facts[f"{sid}__ov_{rule}"] = {
                "old": old[sid],
                "bil": {"over": window_stats(rb, None, wins[sid]),
                        "base": window_stats(base_rets[sid], None, wins[sid])},
                "total": {"over": window_stats(rt, None, wins[sid]),
                          "base": window_stats(base_rets[sid], None, wins[sid])},
                "excess": {"over": window_stats(rt, rf, wins[sid])}}
        print(rule, "yearly choices", [x["params"] for x in v["folds"]], "now", v["now"],
              "frozen", frozen_params(rule), flush=True)
        for sid in TARGETS:
            r = record(rule, sid, bases, v, facts, a.dry, log=a.dry is None)
            results.append(r)
            report(r)
    down = sum(r["compare"]["against_unchanged"]["holdout"]["diff"] < 0 for r in results)
    dev_down = sum(r["compare"]["against_unchanged"]["dev"]["diff"] < 0 for r in results)
    print(f"below the unchanged book: since 2022 {down} of {len(results)}, "
          f"before 2022 {dev_down} of {len(results)}")


def with_tbill_path(base: ev.BookPath, m: pd.Series) -> pd.Series:
    """Return of the stitched overlay with the unused share at the T-bill rate."""
    return scaled(base.loc(m.index[0], None), m).ret()


def report(r: dict) -> None:
    s, c = r["summary"], r["compare"]
    h = s["holdout"]
    u = c["against_unchanged"]
    print(f"{s['id']}: {s['point']:.3f} [{s['lo']:.2f},{s['hi']:.2f}] 2x {s['double_cost']:.3f} "
          f"holdout {h['point']:.3f} [{h['lo']:.2f},{h['hi']:.2f}] dsr "
          f"{s['deflated_sharpe']:.3f} total {s['total_sharpe']:.3f} {s['verdict']} "
          f"daily {s['daily_file']} | base {u['dev']['base_sharpe']:.3f}/"
          f"{u['holdout']['base_sharpe']:.3f} diff {u['dev']['diff']:+.3f}/"
          f"{u['holdout']['diff']:+.3f} dd {u['dev']['max_drawdown']:.3f}/"
          f"{u['dev']['base_max_drawdown']:.3f} {u['holdout']['max_drawdown']:.3f}/"
          f"{u['holdout']['base_max_drawdown']:.3f}")
    print("   " + " | ".join(f"{x['dev']:.3f}/{x['holdout']:.3f}" for x in c["steps"]),
          c["multiplier"]["first_cut"], round(c["multiplier"]["average_share"], 3))


if __name__ == "__main__":
    main()
