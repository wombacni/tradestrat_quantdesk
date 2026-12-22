"""Corrected records of the two momentum swing books (swing_ndx100, swing_sp500).

    python scripts/corrections/swing.py             # history/snapshots/local-2026-12-22/
    python scripts/corrections/swing.py --dry DIR   # writes into DIR, registers nothing

Trade rules, grid, folds, plateau choice, switch cost and the settings frozen for the years from
2022 are those of ``scripts/research_momentum_swing.py`` with
``config/research/momentum_swing.yaml`` and the records of 14 Dec (imported, not copied). The
books buy with resting stop orders after the signal day, so their timing was already tradable.
What changes: cost is booked day by day on the tested path (so double cost and the cost table
describe that path, not the frozen settings), idle cash follows the common T-bill rule, the
deflated Sharpe uses trial values on the same basis as the headline, and the data carry the
current corrections on NYSE sessions, and the size filter uses the dollars traded at the time
(``store.dollar_volume``), not adjusted close x volume, which shrinks with every later dividend.

Step 1 of every run reproduces the published figures with the old code and the old data handling.
"""

from __future__ import annotations

import argparse
import contextlib
import gc
import json
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import research_momentum_swing as ms  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import refdata, swing, universes  # noqa: E402
from quantdesk import store as st  # noqa: E402
from quantdesk import validation as va  # noqa: E402

OLD_COMMIT = "c1ee3cb"
OLD_RUN = ROOT / "history" / "snapshots" / "local-2026-12-14"
UNIVERSES = ("ndx100", "sp500")
CFG = ms.CFG
DEV_END, HOLD_START = ms.DEV_END, ms.HOLDOUT_START
NAMES = {"ndx100": "Short swing trades in strong Nasdaq-100 stocks after a price jump",
         "sp500": "Short swing trades in strong S&P 500 stocks after a price jump"}
INDEX_NAME = {"ndx100": "Nasdaq-100", "sp500": "S&P 500"}


# ------------------------------------------------------------------------------ data modes
@contextlib.contextmanager
def data_mode(old: bool, nyse: bool, traded: bool = True):
    """``old``: stored prices without corrections and the ticker changes of ``OLD_COMMIT``.
    ``nyse``: rows on NYSE sessions only.
    ``traded=False``: the earlier dollar volume, adjusted close x volume (only to show the steps
    that lead from the published figures)."""
    days = ev.nyse_days()
    read_one, intervals = st.read_daily_one, universes.intervals
    dollar_volume = st.dollar_volume

    def one(*a, **k):
        if old:
            k["corrected"] = False
        df = read_one(*a, **k)
        return df[pd.DatetimeIndex(df.index).isin(days)] if nyse and len(df) else df

    if old:
        text = subprocess.run(["git", "show", f"{OLD_COMMIT}:config/ticker_changes.yaml"],
                              cwd=ROOT, capture_output=True, text=True, check=True).stdout
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "ticker_changes.yaml"
            p.write_text(text)
            changes, reuse = refdata.load_ticker_changes(p)

        def old_intervals(name, store=None):
            if name == "sp500":
                m = st.read_membership(store, raw=True).drop(columns="orig")
            else:
                m = pd.read_csv(st.meta_dir(store) / "ndx100_membership.csv",
                                dtype={"ticker": str}, keep_default_na=False)
                m["start"] = pd.to_datetime(m["start"])
                m["end"] = pd.to_datetime(m["end"].replace("", None))
            return refdata.apply_ticker_changes(m, changes, reuse)[["ticker", "start", "end"]]

        universes.intervals = old_intervals
    st.read_daily_one = one
    if not traded:
        st.dollar_volume = lambda close, close_raw, volume: close * volume
    try:
        yield
    finally:
        st.read_daily_one, universes.intervals = read_one, intervals
        st.dollar_volume = dollar_volume


def context(universe: str, end: str | None, old: bool = False, nyse: bool = True,
            traded: bool = True) -> ms.Ctx:
    with data_mode(old, nyse, traded):
        return ms.Ctx(universe, end)


# ------------------------------------------------------------------------------ one config
def run_config(b: swing.Bars, members: np.ndarray, bench: np.ndarray, over: dict,
               rates: pd.Series | None = None) -> dict:
    """``swing.run_swing`` with the same parts, plus what a record needs: trading cost per day,
    the positions held overnight and, per day, which names had money in them."""
    p = swing.load_params(over)
    feats = swing.features(b, members, bench, p)
    sim = swing.simulate(b, p, swing.build_orders(b, feats, bench, p))
    T = len(b.index)
    idx = b.index
    r0 = sim["ret"]
    equity = np.cumprod(1.0 + r0)
    eq_prev = np.r_[1.0, equity[:-1]]
    on_end = sim["gross"]                               # exposure at each close
    on = np.r_[0.0, on_end[:-1]]                        # held overnight into the day
    br = np.nan_to_num(np.r_[0.0, bench[1:] / bench[:-1] - 1])
    cw = 1.0 - on
    out = {
        "cash0": pd.Series(r0, idx), "held": pd.Series(on, idx),
        "exposure_end": pd.Series(on_end, idx),
        "n_pos": pd.Series(np.r_[0, sim["npos"][:-1]], idx),
        "sel": pd.Series(r0 + cw * br - br, idx),       # the original selection series
        "ret_old": pd.Series(r0 + cw * swing.daily_rf(rates, idx), idx),
        "trades": swing.trade_table(sim, b),
    }
    if p["partial"]:                                    # only a design variant; no cost split
        return out
    c_in = p["cost_mult"] * (p["cost_bps"] + p["slip_stop_bps"]) / 1e4
    cost = np.zeros(T)
    active: dict[int, np.ndarray] = {}
    for q in sim["trades"] + sim["open"]:
        e, x, j = q["entry"], T - 1 if q["exit"] is None else q["exit"], q["j"]
        entry_cost = q["notional0"] * c_in
        cost[e] += entry_cost / eq_prev[e]
        if q["exit"] is not None:
            cost[x] += (q["costs"] - entry_cost) / eq_prev[x]
        w = active.setdefault(j, np.zeros(T))
        w[e] += q["notional0"] / q["eq0"]
        if x > e:
            w[e + 1:x + 1] += q["shares0"] * sim["lastc"][e:x, j] / eq_prev[e + 1:x + 1]
    matrix = pd.DataFrame({b.cols[j]: w for j, w in active.items()}, index=idx)
    out["cost"] = pd.Series(cost, idx)
    out["reveals"] = ev.dominant(matrix) if len(active) else pd.Series("", idx)
    out["active"] = matrix
    return out


def config_on(ctx: ms.Ctx, over: dict) -> dict:
    """``run_config`` on a research context, cut at its first trading day."""
    out = run_config(ctx.b, ctx.members, ctx.bench_px, over, ctx.rates)
    out = {k: v.loc[ctx.t0:] for k, v in out.items() if k != "trades"} | {"trades": out["trades"]}
    t = out["trades"]
    out["trades"] = t[t["entry_date"] >= ctx.t0.strftime("%Y-%m-%d")].reset_index(drop=True)
    return out


def path_of(res: dict) -> ev.BookPath:
    return ev.BookPath(res["cash0"] + res["cost"], res["cost"], res["held"], res["held"],
                       res["n_pos"], res["reveals"])


def plain_path(res: dict) -> ev.BookPath:
    """Return series only (cost already inside), for trial values."""
    zero = pd.Series(0.0, res["cash0"].index)
    return ev.BookPath(res["cash0"], zero, res["held"], res["held"], res["n_pos"])


# ------------------------------------------------------------------------------ walk-forward
def adopted(universe: str) -> dict:
    return json.loads((OLD_RUN / f"swing_{universe}" / "design_adopted.json").read_text())


def frozen(universe: str) -> dict:
    return json.loads((OLD_RUN / f"swing_{universe}" / "frozen.json").read_text())["frozen"]


def walk(ctx: ms.Ctx, universe: str) -> dict:
    """The walk-forward of ``research_momentum_swing.final`` on ``ctx`` (development data)."""
    base = adopted(universe)["adopted"]
    grid = ms.grid_for(base)
    combos = ms.combos_of(grid)
    keys = [va.combo_key(c) for c in combos]
    runs = {k: config_on(ctx, {**base, **c}) for k, c in zip(keys, combos, strict=True)}

    def matrix(name):
        return pd.DataFrame({k: runs[k][name] for k in keys}).sort_index().fillna(0.0)

    sel, gross = matrix("sel"), matrix("exposure_end")
    switch_bps = va.load_settings()["switch_cost_bps"]
    wf = va.walk_forward(sel, combos, grid=grid, gross=gross, train_years=3.0, test_years=1.0,
                         expanding=True, embargo_days=5, selection="plateau",
                         plateau_stat="mean", switch_cost_bps=switch_bps, min_train_obs=126,
                         min_test_obs=21)
    fees, prev = [], None
    for _, f in wf.folds.iterrows():
        k = va.combo_key(f["params"])
        fee = 0.0
        if prev is not None and k != prev:
            lo = sel.index.get_loc(sel.loc[f["test_start"]:f["test_end"]].index[0])
            fee = switch_bps / 2 / 1e4 * (gross[prev].iloc[lo - 1] + gross[k].iloc[lo])
        fees.append(float(fee))
        prev = k
    if not np.allclose(ms.stitch_matrix(sel, gross, wf.folds, switch_bps, 1.0), wf.returns):
        raise SystemExit(f"{universe}: stitched selection series differs from the walk-forward")
    full = va._col_sharpes(sel.to_numpy(float), 252)
    now_i, _ = va.select(full, combos, "plateau", grid, "mean")
    return {"base": base, "grid": grid, "combos": combos, "runs": runs, "folds": wf.folds,
            "fees": fees, "sel": sel, "gross": gross, "switch_bps": switch_bps,
            "full_sel": full, "choice_now": combos[now_i]}


def stitched(w: dict, name: str) -> pd.Series:
    """A return series of the walk-forward path, switch cost included."""
    m = pd.DataFrame({k: r[name] for k, r in w["runs"].items()}).sort_index().fillna(0.0)
    return ms.stitch_matrix(m, w["gross"], w["folds"], w["switch_bps"], 1.0)


def fold_slices(w: dict) -> list[tuple[dict, str, str]]:
    return [(w["runs"][va.combo_key(f["params"])], f["test_start"], f["test_end"])
            for _, f in w["folds"].iterrows()]


def original(dev: ms.Ctx, full: ms.Ctx, universe: str) -> dict:
    """The published construction (cash at the same day's rate / 252) on the given data."""
    w = walk(dev, universe)
    r = stitched(w, "ret_old")
    hold = config_on(full, frozen(universe))["ret_old"].loc[HOLD_START:]
    bench = full.bench_ret
    rf = ev.tbill(r.index.append(hold.index))
    return {"dev": va.annual_sharpe(r - bench.reindex(r.index)),
            "holdout": va.annual_sharpe(hold - bench.reindex(hold.index)),
            "dev_excess": va.annual_sharpe(r - rf[r.index]),
            "holdout_excess": va.annual_sharpe(hold - rf[hold.index]),
            "choices": [dict(p) for p in w["folds"]["params"]]}


# ------------------------------------------------------------------------------ facts
def member_coverage(ctx: ms.Ctx, universe: str, year: int) -> dict:
    """Index members in the middle of ``year`` and how many of them have prices."""
    d = ctx.b.index[ctx.b.index.year == year]
    mid = d[len(d) // 2]
    iv = universes.intervals(universe)
    live = iv[(iv["start"] <= mid) & (iv["end"].isna() | (iv["end"] > mid))]
    i = ctx.b.index.get_loc(mid)
    priced = int((ctx.members[i] & np.isfinite(ctx.b.C[i])).sum())
    return {"year": year, "members": int(live["ticker"].nunique()), "with_price": priced}


PERIODS = (("before 2010", None, "2009-12-31"), ("2010-2019", "2010-01-01", "2019-12-31"),
           ("2020 on", "2020-01-01", None))


def eligible(ctx: ms.Ctx, universe: str) -> pd.DataFrame:
    """Member-days the adopted design may trade (price, size, history, data guard)."""
    p = swing.load_params(adopted(universe)["adopted"])
    elig = swing.features(ctx.b, ctx.members, ctx.bench_px, p)["elig"]
    return pd.DataFrame(elig, index=ctx.b.index, columns=ctx.b.cols).loc[ctx.t0:]


def eligibility_change(before: pd.DataFrame, after: pd.DataFrame) -> dict:
    """Eligible member-days per period before and after a change."""
    if not (before.index.equals(after.index) and before.columns.equals(after.columns)):
        raise SystemExit("the two panels differ in days or names")
    out = {}
    for tag, a, b in PERIODS:
        x, y = before.loc[a:b].to_numpy(), after.loc[a:b].to_numpy()
        out[tag] = {"before": int(x.sum()), "after": int(y.sum()),
                    "become_eligible": int((y & ~x).sum()), "drop_out": int((x & ~y).sum())}
    return out


def tested_path(universe: str, dev: ms.Ctx, full: ms.Ctx) -> tuple[dict, dict, ev.BookPath]:
    """The walk-forward, the frozen run from 2022 and the path the record describes."""
    w = walk(dev, universe)
    hold_res = config_on(full, frozen(universe))
    parts = [path_of(res).loc(a, b) for res, a, b in fold_slices(w)]
    hold = path_of(hold_res).loc(HOLD_START, None)
    return w, hold_res, ev.concat([*parts, hold], [*w["fees"], 0.0])


def path_figures(path: ev.BookPath, universe: str) -> dict:
    """Information ratio and Sharpe above the T-bill, development years and from 2022."""
    ret = path.ret()
    bench = ev.tearsheet.align_benchmark(ev.benchmark(ms.BENCH[universe]), ret.index)
    rf = ev.tbill(ret.index)
    return {"dev": va.annual_sharpe((ret - bench).loc[:DEV_END]),
            "holdout": va.annual_sharpe((ret - bench).loc[HOLD_START:]),
            "dev_excess": va.annual_sharpe((ret - rf).loc[:DEV_END]),
            "holdout_excess": va.annual_sharpe((ret - rf).loc[HOLD_START:])}


# ------------------------------------------------------------------------------ one record
def record(universe: str, facts: dict, dev: ms.Ctx, full: ms.Ctx, out: Path | None,
           log: bool) -> dict:
    sid = f"swing_{universe}"
    bn = ms.BENCH[universe]
    old = ev.previous(sid)["summary"]
    fz = frozen(universe)
    w, hold_res, path = tested_path(universe, dev, full)
    idx = path.index
    head = idx[idx <= DEV_END]
    oos = pd.Series(1, index=idx)
    holdout = pd.Series((idx >= HOLD_START).astype(int), index=idx)
    ret = path.ret()
    rf = ev.tbill(idx)
    bench = ev.tearsheet.align_benchmark(ev.benchmark(bn), idx)

    def info_ratio(p: ev.BookPath, a=head[0], b=head[-1]) -> float:
        r = p.ret().loc[a:b]
        return va.annual_sharpe(r - bench.reindex(r.index))

    trials = [{"params": c, "sharpe": info_ratio(plain_path(res))}
              for c, res in zip(w["combos"], w["runs"].values(), strict=True)]
    design = pd.read_csv(OLD_RUN / sid / "design_trials.csv")
    for row in design.itertuples():
        over = json.loads(row.over)
        res = config_on(dev, over)
        trials.append({"params": {"design": row.question, "variant": row.label, **over},
                       "sharpe": info_ratio(plain_path(res))})
    n_trials = len(trials)
    if n_trials != old["n_trials"]:
        raise SystemExit(f"{sid}: {n_trials} trials, the old record counted {old['n_trials']}")

    # idle money in the index instead of T-bills (the original selection measure), same path
    trades_cost = path.gross - path.cost
    br = dev.bench_ret.reindex(idx).where(idx <= DEV_END, full.bench_ret.reindex(idx))
    cash_in_index = trades_cost - path.long * br
    in_index = {"dev": va.annual_sharpe(cash_in_index.loc[:DEV_END]),
                "holdout": va.annual_sharpe(cash_in_index.loc[HOLD_START:])}

    ew = full.ew.reindex(idx).fillna(0.0)
    controls = {}
    feats = ms.control_features(full)
    for k in CFG["control"]["slots"]:
        r = swing.momentum_hold(full.b, feats, k, full.rates)["ret"].reindex(idx).fillna(0.0)
        controls[f"hold_top{k}_monthly"] = r
    controls |= {"equal_weight_members": ew, bn: bench}
    against = {name: {tag: {"excess_sharpe": va.annual_sharpe((r - rf).loc[a:b]),
                            "information_ratio": va.annual_sharpe((r - bench).loc[a:b])}
                      for tag, a, b in (("dev", head[0], head[-1]),
                                        ("holdout", HOLD_START, idx[-1]))}
               for name, r in {"this book": ret, **controls}.items()}

    old_folds = json.loads((OLD_RUN / sid / "folds.json").read_text())
    changed = [{"year": int(f["test_start"].year), "old": o["params"], "new": dict(f["params"])}
               for (_, f), o in zip(w["folds"].iterrows(), old_folds, strict=True)
               if o["params"] != f["params"]]
    s = facts["steps"]
    ex = ret - rf
    steps = [
        {"step": "old published", "dev": old["point"], "holdout": old["holdout"]["point"],
         "dev_excess": s["old"]["dev_excess"], "holdout_excess": s["old"]["holdout_excess"]},
        {"step": "current price corrections and ticker changes",
         **{k: s["data"][k] for k in ("dev", "holdout", "dev_excess", "holdout_excess")}},
        {"step": "NYSE sessions only",
         **{k: s["calendar"][k] for k in ("dev", "holdout", "dev_excess", "holdout_excess")}},
        {"step": "T-bill on idle cash by the common rule", **s["cash"]},
        {"step": "size measured in the dollars traded at the time (final)",
         "dev": info_ratio(path), "holdout": info_ratio(path, HOLD_START, idx[-1]),
         "dev_excess": va.annual_sharpe(ex.loc[:DEV_END]),
         "holdout_excess": va.annual_sharpe(ex.loc[HOLD_START:])},
    ]
    cov = facts["coverage"]
    compare = {
        "steps": steps, "old_folds_reproduced": s["old"]["choices"],
        "eligible_member_days": facts["eligibility"],
        "fold_choices_changed": changed, "frozen_choice_used_from_2022": fz,
        "choice_on_all_development_years_now": w["choice_now"],
        "idle_money_in_the_index_instead": in_index, "against": against,
        "member_coverage": cov,
    }
    name = INDEX_NAME[universe]
    a, b = cov[0], cov[-1]
    exposure = float(path.long.loc[:DEV_END].mean())
    caveats = [
        f"On average only {exposure:.0%} of the money is in stocks, so the book falls far "
        f"behind the {name} by construction; this figure is measured against the {name}.",
        f"With the unused money in the {name} instead of T-bills the figure would be "
        f"{in_index['dev']:+.2f} (since 2022: {in_index['holdout']:+.2f}).",
        "The trade rules were picked on data up to 2021, which contains all the test years "
        "before 2022.",
        f"Stocks that later left the market are largely missing (prices for {a['with_price']} "
        f"of {a['members']} members in {a['year']}, {b['with_price']} of {b['members']} in "
        f"{b['year']}), which flatters results.",
        "Only the day's open, high, low and close are known: a day that touched both the buy "
        "price and the stop counts as stopped out. Costs are a flat charge, not a measured "
        "spread.",
    ]
    if universe == "ndx100":
        caveats.append("No free list of Nasdaq-100 members exists before February 2007.")
    spec = ev.Spec(
        id=sid, name=NAMES[universe], family="momentum_swing",
        universe=f"{name} members at each date; the strongest ones after an unusual one-day jump",
        metric="information_ratio", benchmark=bn, selection="walk_forward",
        out_of_sample=("Each year's settings were chosen from earlier years only, but the trade "
                       "rules were picked on data that include those years, and the years since "
                       "2022 have been read before."),
        execution=("After the close it places a buy order above the jump day's high for the next "
                   "days; stops and exits fill during the day or at the next open."),
        n_trials=n_trials,
        correction=("Costs and luck-adjusted score now describe the tested path, cash follows "
                    "the common T-bill rule, and data errors and a size filter that saw later "
                    "dividends are fixed."),
        command="python scripts/corrections/swing.py",
        caveats=caveats,
        data_source=("Local store: Yahoo daily bars (adjusted, corrected), point-in-time index "
                     "membership, T-bill rate FRED DTB3"),
    )
    folds = [{"train": [str(f["train_start"].date()), str(f["train_end"].date())],
              "test": [str(f["test_start"].date()), str(f["test_end"].date())],
              "params": dict(f["params"]),
              "train_metric": info_ratio(plain_path(res), f["train_start"], f["train_end"]),
              "test_metric": info_ratio(path, f["test_start"], f["test_end"]),
              "metric": "information_ratio"}
             for (_, f), (res, _, _) in zip(w["folds"].iterrows(), fold_slices(w), strict=True)]
    sensitivity = {
        "metric": "information_ratio", "period": [str(w["sel"].index[0].date()), DEV_END],
        "axes": w["grid"], "chosen": {k: fz[k] for k in w["grid"]}, "n_trials_total": n_trials,
        "rows": [{"params": c,
                  "is": info_ratio(plain_path(res), w["sel"].index[0], DEV_END),
                  "oos": info_ratio(plain_path(res)), "cagr": None, "max_dd": None,
                  "trades": int(len(res["trades"]))}
                 for c, res in zip(w["combos"], w["runs"].values(), strict=True)]}
    meta = {
        "config": "config/research/momentum_swing.yaml",
        "costs": (f"{CFG['defaults']['cost_bps']:.0f} bp per side plus "
                  f"{CFG['defaults']['slip_stop_bps']:.0f} bp extra on stop orders, booked on "
                  "the day of the trade; a change of settings pays 5 bp on each book exchanged"),
        "frozen_params": fz,
        "selection_note": ("the yearly choice uses, as before, the plateau rule on the return "
                           "with idle money in the index minus the index; the headline figure "
                           "has idle money at the T-bill rate"),
        "trades_scope": "trades opened in each test year by that year's settings, then from 2022 "
                        "by the frozen settings; same path as the returns",
        "exposure_note": "exposure and n_pos are what was held overnight into the day",
    }
    trades = []
    for res, a_, b_ in fold_slices(w):
        t = res["trades"]
        trades.append(t[(t["entry_date"] >= a_.strftime("%Y-%m-%d"))
                        & (t["entry_date"] <= b_.strftime("%Y-%m-%d"))])
    t = hold_res["trades"]
    trades.append(t[t["entry_date"] >= HOLD_START])
    trades = pd.concat(trades).drop(columns=["weight", "id"]).reset_index(drop=True)
    trades.insert(0, "id", np.arange(1, len(trades) + 1))
    summary = ev.write(spec, path, oos=oos, holdout=holdout, trials=trials, bench_ew=ew,
                       trades=trades, sensitivity=sensitivity, folds=folds, meta=meta,
                       compare=compare, out=out, log=log)
    if log:
        ev.register([{"candidate": sid, "params": {"idle_cash": "index"}, "period": p,
                      "result_sharpe": in_index[t_],
                      "note": "[information_ratio] same path, idle money in the index"}
                     for t_, p in (("dev", "dev"), ("holdout", "holdout (read before)"))])
    return {"summary": summary, "compare": compare}


# ------------------------------------------------------------------------------ main
def reproduce(got: dict, universe: str) -> None:
    old = ev.previous(f"swing_{universe}")["summary"]
    for k, want in (("dev", old["point"]), ("holdout", old["holdout"]["point"])):
        if abs(got[k] - want) > 0.01:
            raise SystemExit(f"{universe} {k}: old figure {want:.4f} not reproduced "
                             f"({got[k]:.4f})")
    for o, n in zip(json.loads((OLD_RUN / f"swing_{universe}" / "folds.json").read_text()),
                    got["choices"], strict=True):
        if o["params"] != n:
            raise SystemExit(f"{universe}: old yearly choices not reproduced ({o['params']} {n})")


def check_parts(ctx: ms.Ctx, universe: str) -> None:
    """``run_config`` returns what the research code returns, and its cost split adds up."""
    over = {**adopted(universe)["adopted"], **{k: v for k, v in frozen(universe).items()}}
    theirs, ours = ctx.run(over), config_on(ctx, over)
    if not np.allclose(theirs["ret_cash0"], ours["cash0"], atol=1e-15):
        raise SystemExit("run_config differs from swing.run_swing")
    if not np.allclose(theirs["exposure"], ours["exposure_end"], atol=1e-15):
        raise SystemExit("run_config exposure differs from swing.run_swing")
    active = ours["active"]
    overnight = ours["held"]
    if (active.sum(axis=1) - overnight).min() < -1e-9:
        raise SystemExit("positions rebuilt from the trade list miss held money")
    free = config_on(ctx, {**over, "cost_mult": 0.0})["cash0"]
    gap = (ours["cash0"] + ours["cost"] - free).abs().max()
    print(f"   cost split against a zero-cost run: largest daily gap {gap:.2e}", flush=True)
    if gap > 1e-4:
        raise SystemExit("cost per day does not explain the zero-cost run")


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    ap.add_argument("--only", nargs="+", choices=UNIVERSES, default=list(UNIVERSES))
    a = ap.parse_args()
    for universe in a.only:
        facts: dict = {"steps": {}}
        for mode, old, nyse in (("old", True, False), ("data", False, False),
                                ("calendar", False, True)):
            dev = full = None
            gc.collect()                                  # one pair of panels at a time
            dev = context(universe, DEV_END, old, nyse, traded=False)
            full = context(universe, None, old, nyse, traded=False)
            with data_mode(old, nyse):
                facts["steps"][mode] = got = original(dev, full, universe)
            if mode == "old":
                reproduce(got, universe)
            print(mode, universe, {k: round(v, 4) for k, v in got.items() if k != "choices"},
                  len(full.b.index), flush=True)
        facts["steps"]["cash"] = path_figures(tested_path(universe, dev, full)[2], universe)
        before = eligible(full, universe)
        dev = full = None
        gc.collect()
        dev, full = context(universe, DEV_END), context(universe, None)
        facts["eligibility"] = eligibility_change(before, eligible(full, universe))
        print("eligible member-days", universe, json.dumps(facts["eligibility"]), flush=True)
        check_parts(dev, universe)
        first = int(dev.t0.year) + 3
        facts["coverage"] = [member_coverage(full, universe, y) for y in (first, 2021)]
        report(record(universe, facts, dev, full, a.dry, log=a.dry is None))


def report(r: dict) -> None:
    s, c = r["summary"], r["compare"]
    h = s["holdout"]
    print(f"{s['id']}: IR {s['point']:.3f} [{s['lo']:.2f},{s['hi']:.2f}] 2x "
          f"{s['double_cost']:.3f} holdout {h['point']:.3f} [{h['lo']:.2f},{h['hi']:.2f}] dsr "
          f"{s['deflated_sharpe']:.2g} excess {s['excess_sharpe']:.3f} holdout excess "
          f"{h['excess_sharpe']:.3f} total {s['total_sharpe']:.3f} verdict {s['verdict']} "
          f"daily_file {s['daily_file']} alpha {s['alpha_ann']:.4f} t {s['alpha_t']:.2f} beta "
          f"{s['beta']:.2f} period {s['period']}")
    for st_ in c["steps"]:
        print(f"   {st_['step']:50s} dev {st_['dev']:.4f} holdout {st_['holdout']:.4f} excess "
              f"{st_['dev_excess']:.4f} / {st_['holdout_excess']:.4f}")
    print("   choices changed:", c["fold_choices_changed"])
    print("   now:", c["choice_on_all_development_years_now"])
    print("   idle in index:", c["idle_money_in_the_index_instead"])
    print("   against:", json.dumps({n: {t: {m: round(v, 3) for m, v in y.items()}
                                         for t, y in x.items()}
                                     for n, x in c["against"].items()}))


if __name__ == "__main__":
    main()
