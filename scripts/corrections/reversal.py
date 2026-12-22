"""Corrected records of the ETF and stock reversal rules (22 Dec 2026).

    python scripts/corrections/reversal.py                     # all six records
    python scripts/corrections/reversal.py opt opt_1540        # some of them
    python scripts/corrections/reversal.py --dry DIR           # writes into DIR, registers nothing

Rules, grids, folds and settings are those of ``scripts/research_meanrev.py``,
``scripts/research_meanrev_ext.py`` and ``config/research/meanrev_ext.yaml``, imported and not
copied. What changes: a signal read from a daily bar is traded at the NEXT close (the 15:40
record reads 1-minute bars up to 15:40 and trades at that day's close), uninvested money earns
the T-bill rate and Sharpe ratios are measured above it, prices carry the data corrections and
market holidays are no trading days. Every record first reproduces the old published number from
the stored prices with the old calendar (and, for the stock rule, the old ticker map).
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from contextlib import contextmanager, nullcontext
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import realism_lag1 as rl  # noqa: E402
import research_meanrev as rm  # noqa: E402
import research_meanrev_ext as ext  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import refdata, store, tearsheet  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.strategies import meanrev_index as mi  # noqa: E402
from quantdesk.strategies import residual_reversal as rr  # noqa: E402

SNAP = ROOT / "history" / "snapshots"
OLD_TICKER_MAP = "c1ee3cb:config/ticker_changes.yaml"
COMMAND = "python scripts/corrections/reversal.py"
DEV_END, HOLD = pd.Timestamp("2021-12-31"), pd.Timestamp("2022-01-01")
COSTS4 = pd.Series(ext.ORIG_COSTS, dtype=float)[ext.ORIG]
PAIR = ["SPY", "QQQ"]
FROZEN = dict(rl.FROZEN_MEANREV)                 # 0.15 / exit above 0.5 / no filter
NEXT_CLOSE = "It reads a day's high, low and close and trades at the close of the next trading day."
DAILY_SOURCE = "Local store: Yahoo daily bars (adjusted, corrected), T-bill rate FRED DTB3"
OHLC_BIAS = ("Yahoo adjusted daily open, high, low and close; highs and lows are the least exact "
             "of these fields.")
COST_BIAS = "Costs are a flat charge per trade and side; no price impact."
SPLIT = {"dev": (None, DEV_END), "holdout": (HOLD, None)}


# ------------------------------------------------------------------------------ data
@contextmanager
def stored(old: bool = False):
    """What the reading functions of the original research code return: corrected prices on NYSE
    sessions, or, with ``old``, the stored prices on the union of all files' dates and the ticker
    map of the old run (to reproduce the old figures)."""
    read_daily, read_members = store.read_daily, store.read_membership
    cal = ev.nyse_days()                                   # before the readers are replaced
    changes = None
    if old:
        text = subprocess.check_output(["git", "show", OLD_TICKER_MAP], cwd=ROOT)
        with tempfile.NamedTemporaryFile("wb", suffix=".yaml") as f:
            f.write(text)
            f.flush()
            changes = refdata.load_ticker_changes(f.name)

    def daily(tickers=None, start=None, fields=("close",), *a, **k):
        out = read_daily(tickers, start, fields, *a, **{**k, "corrected": not old})
        if old:
            return out
        idx = next(iter(out.values())).index
        days = cal[(cal >= idx[0]) & (cal <= idx[-1])]
        return {f: v.reindex(days) for f, v in out.items()}

    def members(s=None, raw=False):
        m = read_members(s, raw=True)
        return m if raw else refdata.apply_ticker_changes(m, *changes)

    store.read_daily = daily
    if old:
        store.read_membership = members
    try:
        yield
    finally:
        store.read_daily, store.read_membership = read_daily, read_members


@lru_cache(maxsize=8)
def _load(tickers: tuple, old: bool) -> dict:
    with stored(old):
        return ext.load(list(tickers))


def load(tickers, old: bool = False) -> dict:
    """``research_meanrev_ext.load``: close (filled up to 5 days), high, low, VIX, returns."""
    return _load(tuple(sorted(set(tickers))), old)


def old_summary(run: str, sid: str) -> dict:
    return json.loads((SNAP / run / sid / "summary.json").read_text())


# ------------------------------------------------------------------------------ paths
def delayed(w: pd.DataFrame, lag: int) -> pd.DataFrame:
    """Target of day t decided from the data of t - lag (and filled at the close of t)."""
    return w.shift(lag).fillna(0.0) if lag else w


def book(w: pd.DataFrame, rets: pd.DataFrame, costs, borrow_bps_year: float = 0.0) -> ev.BookPath:
    """``w``: target weights at each close, held from the next day (``rm.backtest``). The borrow
    charge on short positions is part of ``gross``: cost multiples only change trading costs."""
    b = rm.backtest(w, rets, costs, borrow_bps_year)
    held = w.fillna(0.0).shift(1).fillna(0.0)
    return ev.BookPath.from_weights(held, b["gross"] - b["borrow"], b["costs"])


def excess(path: ev.BookPath) -> float | None:
    return va.annual_sharpe(path.ret() - ev.tbill(path.index))


def figures(path: ev.BookPath, windows: dict) -> dict:
    """Per window the Sharpe of price returns only (the old convention), of the total return
    with T-bill interest, and above the T-bill."""
    out = {}
    for name, (a, b) in windows.items():
        p = path.loc(a, b)
        out[name] = {"price_only": va.annual_sharpe(p.gross - p.cost),
                     "total": va.annual_sharpe(p.ret()), "excess": excess(p)}
    return out


def check_reproduced(sid: str, got: dict, published: dict) -> dict:
    out = {w: {"published": v, "reproduced": got[w]["price_only"]} for w, v in published.items()}
    for w, x in out.items():
        if abs(x["published"] - x["reproduced"]) > 0.01:
            raise SystemExit(f"{sid} {w}: old figure not reproduced {x}")
    return out


def step_table(published: dict, rows: list[tuple]) -> list[dict]:
    """``rows``: (label, figures, which Sharpe); one change at a time."""
    return [{"step": "old published", **published}] + [
        {"step": label, **{w: f[w][key] for w in f}} for label, f, key in rows]


def index_weights(d: dict) -> tuple[dict, pd.Series]:
    """The four pre-specified rules A1-A4 of ``research_meanrev`` (same-close targets)."""
    cfg = rm.load_cfg(rm.A_SID)
    params = {**mi.DEFAULTS, **cfg["params"]}
    uni = params["universe"]
    c, h, lo = d["close"][uni], d["high"][uni], d["low"][uni]
    w = {n: rm.a_weights(c, h, lo, d["vix"], params, v) for n, v in rm.A_VARIANTS.items()}
    return w, pd.Series(cfg["research_local"]["cost_bps"], dtype=float)[uni]


def index_trials(window: tuple) -> list[dict]:
    """A1-A4 one day late on the four index ETFs: the trials of the first study."""
    d = load(ext.ORIG)
    w, costs = index_weights(d)
    rets = d["rets"][list(costs.index)]
    return [{"params": {"variant": n, "rule": rm.A_VARIANTS[n], "universe": "4 index ETFs"},
             "sharpe": excess(book(delayed(w[n], 1), rets, costs).loc(*window))} for n in w]


def emit(spec: ev.Spec, path: ev.BookPath, compare: dict, dry: Path | None,
         rows: list | None = None, **kw) -> dict:
    """Write the record; register the comparison figures; print what changed."""
    s = ev.write(spec, path, compare=compare, out=dry, log=dry is None, **kw)
    if dry is None and rows:
        ev.register([{"candidate": spec.id, **r} for r in rows])
    h, u = s["holdout"], s["upper_bound"]
    keys = ("point", "lo", "hi", "double_cost", "total_sharpe", "alpha_ann", "alpha_t")
    print(f"\n== {spec.id}: " + " ".join(f"{k}={s[k]:.4f}" for k in keys))
    print(f"   dsr={s['deflated_sharpe']:.3f} beta={s['beta']:.2f} verdict={s['verdict']} "
          f"daily_file={s['daily_file']} period={s['period']}")
    if h:
        print("   holdout " + " ".join(f"{k}={h[k]:.4f}" for k in keys))
    print(f"   same close {u['point']:.4f} / {u.get('holdout')}")
    for st in compare.get("steps", []):
        print("   " + f"{st['step']:62s}" + " ".join(
            f"{k}={v:.4f}" for k, v in st.items() if k != "step" and v is not None))
    return s


def rows_for(params: dict, figs: dict, note: str) -> list[dict]:
    """Register rows of one comparison run (Sharpe above the T-bill per window)."""
    name = {"holdout": "holdout (read before)", "from_2022": "2022-2026 (diagnostic)",
            "to_2021": "to 2021 (diagnostic)"}
    return [{"params": params, "period": name.get(w, w), "result_sharpe": f["excess"],
             "note": note} for w, f in figs.items()]


def upper(path: ev.BookPath, windows: dict) -> dict:
    f = figures(path, windows)
    first, *_ = f
    out = {"point": f[first]["excess"], "metric": "sharpe", "basis": "excess",
           "label": "same-close fill, cannot be traded"}
    if "holdout" in f:
        out["holdout"] = f["holdout"]["excess"]
    return out


# ================================================================== walk-forward (14 Dec grid)
def walk(d: dict, lag: int) -> dict:
    """The 14 Dec walk-forward over 60 settings, ``lag`` days late in training and test."""
    o = ext.CFG["optimisation"]
    grid, wfc, start = o["grid"], o["walk_forward"], o["development"][0]
    combos = ext.combos_of(grid)
    keys = [va.combo_key(c) for c in combos]
    gates = ext.gates(d)
    rets = d["rets"][ext.ORIG]
    w = {k: delayed(ext.slot_weights(ext.combo_positions(d, ext.ORIG, c, gates)), lag)
         for c, k in zip(combos, keys, strict=True)}
    bt = {k: rm.backtest(w[k], rets, COSTS4) for k in keys}
    net = pd.DataFrame({k: bt[k]["net"] for k in keys}).loc[start:]
    wf = va.walk_forward(
        net, combos, grid=grid, train_years=wfc["train_years"], test_years=wfc["test_years"],
        expanding=wfc["expanding"], embargo_days=wfc["embargo_days"], selection=wfc["selection"],
        plateau_stat=wfc["plateau_stat"], switch_cost_bps=wfc["switch_cost_bps"],
        gross=pd.DataFrame({k: bt[k]["exposure"] for k in keys}).loc[start:])
    stitched = pd.concat([w[va.combo_key(f["params"])].loc[f["test_start"]:f["test_end"]]
                          for _, f in wf.folds.iterrows()])
    return {"grid": grid, "combos": combos, "keys": keys, "w": w, "net": net, "rets": rets,
            "folds": wf.folds, "summary": wf.summary, "stitched": stitched,
            "path": book(stitched, rets, COSTS4)}


def fold_params(r: dict) -> dict:
    return {int(f["test_start"].year): f["params"] for _, f in r["folds"].iterrows()}


def run_opt(dry: Path | None) -> dict:
    sid = "meanrev_etf_opt"
    old = old_summary("local-2026-12-14", sid)
    d_old, d = load(ext.ORIG, old=True), load(ext.ORIG)
    old0, old1 = walk(d_old, 0), walk(d_old, 1)
    new1, new0 = walk(d, 1), walk(d, 0)
    published = {"dev": old["point"], "holdout": old["holdout"]["point"]}
    f_old0, f_old1 = figures(old0["path"], SPLIT), figures(old1["path"], SPLIT)
    f_new1, f_new0 = figures(new1["path"], SPLIT), figures(new0["path"], SPLIT)
    reproduced = check_reproduced(sid, f_old0, published)
    steps = step_table(published, [
        ("reproduced: stored prices, old calendar, same close, price only", f_old0, "price_only"),
        ("traded one day later, settings re-chosen at that timing", f_old1, "price_only"),
        ("corrected prices, NYSE days only", f_new1, "price_only"),
        ("T-bill interest on uninvested money (total return)", f_new1, "total"),
        ("Sharpe above the T-bill (final)", f_new1, "excess")])

    path, rets, w = new1["path"], new1["rets"], new1["w"]
    idx = path.index
    dev = (idx[0], DEV_END)
    oos = pd.Series(1, index=idx)
    holdout = pd.Series((idx >= HOLD).astype(int), index=idx)

    full = {k: book(w[k], rets, COSTS4) for k in new1["keys"]}
    trials = [{"params": c, "sharpe": excess(full[k].loc(*dev))}
              for c, k in zip(new1["combos"], new1["keys"], strict=True)]

    # sensitivity: every setting held fixed; the plateau choice on 2008-2021 as in the old record
    start = ext.CFG["optimisation"]["development"][0]
    sel = np.array([va.annual_sharpe(new1["net"][k].loc[start:DEV_END]) for k in new1["keys"]])
    i_plateau, _ = va.select(sel, new1["combos"], "plateau", new1["grid"])
    rows = []
    for c, k in zip(new1["combos"], new1["keys"], strict=True):
        a, b = full[k].loc(start, DEV_END), full[k].loc(HOLD, None)
        n = sum(1 for t in mi.trade_list(w[k], rets)
                if not t["open"] and pd.Timestamp(start) <= t["entry"] <= DEV_END)
        rows.append({"params": c, "is": excess(a), "oos": excess(b),
                     "cagr": tearsheet.cagr(a.ret()),
                     "max_dd": float(tearsheet.drawdown_series(a.ret()).min()), "trades": n})
    sensitivity = {
        "metric": "sharpe", "period": [start, str(DEV_END.date())], "axes": new1["grid"],
        "rows": rows, "chosen": new1["combos"][i_plateau], "n_trials_total": 72,
        "note": "is = Sharpe above the T-bill 2008-2021 of that setting held fixed, traded one "
                "day later; oos = the same from 2022, shown for information only"}
    folds = []
    for _, f in new1["folds"].iterrows():
        k = va.combo_key(f["params"])
        folds.append({"train": [str(f["train_start"].date()), str(f["train_end"].date())],
                      "test": [str(f["test_start"].date()), str(f["test_end"].date())],
                      "params": f["params"], "metric": "sharpe",
                      "train_metric": excess(full[k].loc(f["train_start"], f["train_end"])),
                      "test_metric": excess(path.loc(f["test_start"], f["test_end"])),
                      "holdout": bool(f["test_start"] >= HOLD)})

    fo = new1["folds"]

    def lookup(col):
        def f(dt):
            r = fo[(fo["test_start"] <= dt) & (fo["test_end"] >= dt)]
            return col(r.iloc[0]["params"]) if len(r) else ""
        return f
    st = new1["stitched"]
    trades = ext.trade_table(st, rets.reindex(st.index), COSTS4,
                             lookup(lambda p: f"IBS<{p['ibs_entry']:g}, regime {p['regime']}"),
                             lookup(lambda p: p["exit"]))

    gates = ext.gates(d)

    def fixed(c, lag=1):
        wc = delayed(ext.slot_weights(ext.combo_positions(d, ext.ORIG, c, gates)), lag)
        return book(wc, rets, COSTS4).loc(idx[0], None)
    frozen = figures(fixed(FROZEN), SPLIT)
    plateau = figures(fixed(new1["combos"][i_plateau]), SPLIT)
    a1 = figures(fixed(A1), SPLIT)
    n_changes = int(fo["switched"].sum())
    compare = {
        "steps": steps, "old_figures_reproduced": reproduced,
        "frozen_0.15_0.5_none_one_day_late": {
            "note": "the 21 Dec headline; the setting was picked with same-close fills on these "
                    "years, so it is in sample before 2022", **frozen},
        "fixed_plateau_choice_2008_2021_one_day_late": {"params": new1["combos"][i_plateau],
                                                        **plateau},
        "first_rule_A1_one_day_late_same_days": a1,
        "same_close_walk_forward": f_new0,
        "settings_per_test_year": {"one_day_late": fold_params(new1),
                                   "same_close": fold_params(new0),
                                   "old_14_dec": fold_params(old0)},
        "mean_over_60_settings_above_t_bill": {
            "dev": float(np.mean([r["is"] for r in rows])),
            "holdout": float(np.mean([r["oos"] for r in rows]))},
    }
    spec = ev.Spec(
        id=sid, name="Index ETF reversal, settings re-chosen every year", family="mean_reversion",
        universe="SPY, QQQ, IWM and DIA (four large US index funds), a quarter of the money each "
                 "when a fund closes near the day's low; otherwise cash",
        metric="sharpe", benchmark="SPY", selection="walk_forward",
        out_of_sample="Settings were re-chosen every year from earlier years only. The list of 60 "
                      "settings was drawn up after an earlier test on the same years, and the "
                      "years since 2022 had been read before.",
        execution=NEXT_CLOSE, n_trials=72,
        correction="The 21 Dec figure (0.44) used one setting picked on the years it was judged on."
                   " Settings are now re-chosen each year from earlier years only; Sharpe is above "
                   "T-bills.",
        command=COMMAND, parent="meanrev_index_etf", holdout_reads=3, data_source=DAILY_SOURCE,
        caveats=[
            "The paper account does not trade this version: it reads prices shortly before the "
            "close and trades the same day (see the record decided at 15:40).",
            f"The yearly choice changed {n_changes} times in {len(fo)} years.",
            "Which settings are used matters a lot: the old fixed one, also traded a day late, "
            f"gives {frozen['dev']['excess']:.2f} before 2022 and "
            f"{frozen['holdout']['excess']:.2f} since.",
            "Costs are 2 basis points a side (4 for IWM)."],
        known_biases=[OHLC_BIAS, COST_BIAS])
    rows_cmp = [
        *rows_for({**FROZEN, "lag": 1}, frozen, "[sharpe] frozen settings, comparison"),
        *rows_for({**new1["combos"][i_plateau], "lag": 1, "fixed": "plateau 2008-2021"}, plateau,
                  "[sharpe] fixed plateau choice, comparison"),
        *rows_for({"walk_forward": True, "lag": 0}, f_new0, "[sharpe] same close, not tradable"),
        *[{"params": {**r["params"], "lag": 1}, "period": "holdout (sensitivity, read before)",
           "result_sharpe": r["oos"], "note": "[sharpe] setting held fixed, information only"}
          for r in rows]]
    meta = {"config": "config/research/meanrev_ext.yaml (optimisation)",
            "costs": "2 bp per side, IWM 4 bp, on every unit of weight traded",
            "selection_note": "yearly plateau choice on the Sharpe ratio of the net price return "
                              "(no interest) of all earlier years, 5 days left out, as in the "
                              "original run; figures shown are measured above the T-bill",
            "walk_forward": new1["summary"]}
    return emit(spec, path, compare, dry, rows_cmp, oos=oos, holdout=holdout, trials=trials,
                upper_bound=upper(new0["path"], SPLIT), folds=folds, sensitivity=sensitivity,
                trades=trades, meta=meta)


# ================================================================================ 15:40 rule
def decided_1540(d: dict, old: bool = False) -> tuple[pd.DataFrame, pd.DataFrame]:
    """``(weights, has_price)`` of the paper rule on SPY and QQQ: price, high and low up to 15:40
    from 1-minute bars, yesterday's official high; a quarter of the money per fund."""
    with stored(old):
        iday = rl.intraday_frames(PAIR, d["close"].index)
    valid = iday["px"].notna() & iday["hi"].notna() & iday["lo"].notna()
    pos = mi.ibs_positions(iday["px"], iday["hi"], iday["lo"], d["high"][PAIR].shift(1),
                           FROZEN["ibs_entry"], FROZEN["exit"], None, valid)
    return pos * 0.25, valid


def best_days(path: ev.BookPath, a, b, n: int = 10) -> dict:
    """How much of the return above the T-bill, and of the alpha against SPY, the n best days
    supply."""
    p = path.loc(a, b)
    x = p.ret() - ev.tbill(p.index)
    spy = tearsheet.align_benchmark(ev.benchmark("SPY"), x.index) - ev.tbill(x.index)
    beta = ev.nw_alpha(x, spy)["beta"]
    abn = x - beta * spy
    top, top_a = x.nlargest(n).index, abn.nlargest(n).index
    return {"days": len(x), "share_of_return_above_t_bill": float(x[top].sum() / x.sum()),
            "share_of_alpha": float(abn[top_a].sum() / abn.sum()),
            "sharpe_without_best_days": va.annual_sharpe(x.drop(top)),
            "alpha_without_best_alpha_days": ev.nw_alpha(x.drop(top_a), spy.drop(top_a))}


def run_opt_1540(dry: Path | None) -> dict:
    sid = "meanrev_etf_opt_1540"
    d_old, d = load(ext.ORIG, old=True), load(ext.ORIG)
    s16 = pd.Timestamp("2016-01-04")
    costs = COSTS4[PAIR]

    ref = json.loads((SNAP / "local-2026-12-21-lag1" / "meanrev_etf_opt" /
                      "intraday_1540.json").read_text())
    published = {"dev": 0.82, "holdout": 0.83}
    w_old, _ = decided_1540(d_old, old=True)
    p_old = book(w_old.loc[s16:], d_old["rets"][PAIR], costs)
    f_old = figures(p_old, SPLIT)
    reproduced = check_reproduced(sid, f_old, published)

    w, valid = decided_1540(d)
    rets = d["rets"][PAIR]
    path = book(w.loc[s16:], rets, costs)
    idx = path.index
    f_new = figures(path, SPLIT)
    steps = step_table(published, [
        ("reproduced: stored prices, old calendar, price only", f_old, "price_only"),
        ("corrected prices, NYSE days only", f_new, "price_only"),
        ("T-bill interest on uninvested money (total return)", f_new, "total"),
        ("Sharpe above the T-bill (final)", f_new, "excess")])

    # is the frozen rule the walk-forward path? Re-derive the 14 Dec choice on corrected data
    chosen = fold_params(walk(d, 0))
    same = all(chosen[y] == FROZEN for y in range(2016, 2022))
    selection = "walk_forward" if same else "frozen_in_sample"
    oos = pd.Series(int(same), index=idx)
    holdout = pd.Series((idx >= HOLD).astype(int), index=idx)

    gates = ext.gates(d)
    o = ext.CFG["optimisation"]
    trials = []
    for c in ext.combos_of(o["grid"]):
        wc = ext.combo_positions(d, PAIR, c, gates) * 0.25
        trials.append({"params": {**c, "basis": "SPY and QQQ, daily bars, same-close fill: the "
                                               "spread of settings only, not run at 15:40"},
                       "sharpe": excess(book(wc, rets, costs).loc(s16, DEV_END))})

    pos = ext.positions(d, PAIR, FROZEN["ibs_entry"], FROZEN["exit"]) * 0.25
    daily = {lag: book(delayed(pos, lag).loc[s16:], rets, costs) for lag in (0, 1)}
    f0, f1 = figures(daily[0], SPLIT), figures(daily[1], SPLIT)
    conc = {"all": best_days(path, None, None), "dev": best_days(path, None, DEV_END),
            "holdout": best_days(path, HOLD, None)}
    agree = float(((w.loc[s16:] > 0) == (pos.loc[s16:] > 0)).where(valid.loc[s16:])
                  .stack().mean())
    holes = int((~valid.loc[s16:]).any(axis=1).sum())
    compare = {
        "steps": steps, "old_figures_reproduced": reproduced,
        "same_two_funds_daily_bars_same_close": f0,
        "same_two_funds_daily_bars_one_day_late": f1,
        "best_10_days": conc,
        "same_position_as_the_same_close_rule": agree,
        "days_with_a_data_hole": holes,
        "settings_chosen_on_earlier_years_at_same_close": chosen,
        "old_21_dec_file": {k: ref["intraday_1540"][k]["sharpe"]
                            for k in ("dev_2016_2021", "holdout_2022_on")},
    }
    b = conc["all"]
    spec = ev.Spec(
        id=sid, name="Index ETF reversal, decided at 15:40 (SPY and QQQ)",
        family="mean_reversion",
        universe="SPY and QQQ only, a quarter of the money each, otherwise cash. The paper "
                 "account also trades IWM and DIA and reads prices from the IEX exchange only; "
                 "neither could be tested.",
        metric="sharpe", benchmark="SPY", selection=selection,
        out_of_sample=(
            "The settings are those chosen on earlier years with daily closing data, but the "
            "15:40 form was first tested after all these years had been seen. Tested on SPY and "
            "QQQ only; the paper rule also covers IWM and DIA, uses the IEX feed and decides at "
            "15:38."
            if same else
            "The settings were chosen on years that include the test years. Tested on SPY and "
            "QQQ only; the paper rule also covers IWM and DIA, uses the IEX feed and decides at "
            "15:38."),
        execution="At 15:40 New York time it reads each fund's price, high and low of the day so "
                  "far and trades at that day's official close (20 minutes before the close on "
                  "short days).",
        n_trials=72, lag=0, tradable=True, parent="meanrev_etf_opt", holdout_reads=3,
        correction="The 15:40 form that the paper account trades now has its own record; spare "
                   "cash earns T-bills and Sharpe is measured above T-bills.",
        command=COMMAND,
        data_source="Local store: Yahoo daily bars (adjusted, corrected), 1-minute bars of all "
                    "US exchanges for SPY and QQQ from 2016, T-bill rate FRED DTB3",
        caveats=[
            "Tested on SPY and QQQ only; the paper account also trades IWM and DIA, which could "
            "not be tested.",
            "The paper account reads the IEX exchange feed, whose high and low of the day can "
            "differ from the whole market; that could not be tested. Live it decides at 15:38.",
            f"Its 10 best days out of {b['days']:,} supply {b['share_of_alpha']:.0%} of its "
            "return beyond the market.",
            "Costs are 2 basis points a side."],
        known_biases=["1-minute trade prices, not quotes; the official close stands in for the "
                      "closing auction fill.", OHLC_BIAS, COST_BIAS])
    two = {**FROZEN, "etfs": "SPY+QQQ"}
    rows = [*rows_for({**two, "lag": 0}, f0, "[sharpe] daily bars, same close"),
            *rows_for({**two, "lag": 1}, f1, "[sharpe] daily bars, next close")]
    meta = {"costs": "2 bp per side on every unit of weight traded",
            "selection_note": "the walk-forward choice of 14 Dec (daily bars, same close, earlier "
                              "years only), re-derived on corrected data for every test year "
                              "2016-2021: " + ("the same setting in each" if same else
                                               "not the same setting in each")}
    return emit(spec, path, compare, dry, rows, oos=oos, holdout=holdout, trials=trials,
                upper_bound=upper(daily[0], SPLIT), meta=meta)


# ============================================================================ fixed ETF rules
def fixed_windows(a: str, b: str) -> dict:
    return {"headline": (a, b), "to_2021": (a, DEV_END), "from_2022": (HOLD, b)}


def fixed_steps(sid: str, published: float, build, win: dict,
                data_label: str = "corrected prices, NYSE days only") -> tuple:
    """``build(old, lag)`` -> path. The old figure, then one change at a time."""
    paths = {k: build(*k) for k in ((True, 0), (True, 1), (False, 1), (False, 0))}
    f = {k: figures(p, win) for k, p in paths.items()}
    reproduced = check_reproduced(sid, f[(True, 0)], {"headline": published})
    steps = step_table({"headline": published}, [
        ("reproduced: stored prices, old calendar, same close, price only", f[(True, 0)],
         "price_only"),
        ("traded one day later", f[(True, 1)], "price_only"),
        (data_label, f[(False, 1)], "price_only"),
        ("T-bill interest on uninvested money (total return)", f[(False, 1)], "total"),
        ("Sharpe above the T-bill (final)", f[(False, 1)], "excess")])
    return paths, f, steps, reproduced


def run_index(dry: Path | None) -> dict:
    sid = "meanrev_index_etf"
    old = old_summary("local-2026-12", sid)
    w0, w1 = rm.CRITERIA_A["window"]
    win = fixed_windows(w0, w1)

    def build(is_old, lag, variant="A1"):
        d = load(ext.ORIG, old=is_old)
        w, costs = index_weights(d)
        return book(delayed(w[variant], lag), d["rets"][list(costs.index)], costs).loc(w0, w1)
    paths, f, steps, reproduced = fixed_steps(sid, old["point"], build, win)
    path = paths[(False, 1)]
    idx = path.index
    trials = index_trials((w0, w1))

    d = load(ext.ORIG)
    w, costs = index_weights(d)
    with stored():
        open_ = store.read_daily(list(costs.index), start="2000-01-01", fields=("open",))["open"]
    nxt = {}
    for n, wv in w.items():
        dates = d["close"].loc[w0:w1].index
        r = rm.next_open_returns(wv, d["close"][list(costs.index)], open_.reindex(wv.index), costs)
        expo = wv.shift(1).abs().sum(axis=1)
        ex = (r + (1 - expo).clip(lower=0) * ev.tbill(wv.index) - ev.tbill(wv.index)).loc[dates]
        nxt[n] = {"headline": va.annual_sharpe(ex), "to_2021": va.annual_sharpe(ex.loc[:DEV_END]),
                  "from_2022": va.annual_sharpe(ex.loc[HOLD:])}
    others = {n: figures(build(False, 1, n), win) for n in rm.A_VARIANTS}
    compare = {
        "steps": steps, "old_figures_reproduced": reproduced,
        "by_period_one_day_late": f[(False, 1)], "same_close": f[(False, 0)],
        "four_rules_one_day_late": others,
        "filled_at_the_next_open_above_t_bill": {
            "note": "the original study's second execution check: signal at the close, filled at "
                    "the next open", **nxt},
    }
    spec = ev.Spec(
        id=sid, name="Index ETFs, buy after a weak close", family="meanrev_index",
        universe="SPY, QQQ, IWM and DIA (four large US index funds), a quarter of the money each "
                 "when a fund closes near the day's low; otherwise cash",
        metric="sharpe", benchmark="SPY", selection="frozen_in_sample",
        out_of_sample="Nothing here is unseen: this rule was the best of four tried on these same "
                      "years, after an earlier first look at the data.",
        execution=NEXT_CLOSE, n_trials=12,
        correction="Before, it bought at the same closing price that set off the signal. Now it "
                   "trades one day later, spare cash earns T-bills and Sharpe is measured above "
                   "T-bills.",
        command=COMMAND, data_source=DAILY_SOURCE,
        caveats=["The rule shown was picked from four rules tried on the same years.",
                 "Costs are 2 basis points a side (4 for IWM)."],
        known_biases=[OHLC_BIAS, COST_BIAS])
    rows = [*rows_for({"variant": "A1", "lag": 0}, f[(False, 0)], "[sharpe] same close"),
            *rows_for({"variant": "A1", "lag": 1}, f[(False, 1)], "[sharpe] by period"),
            *[{"params": {"variant": n, "fill": "next open"}, "period": "dev",
               "result_sharpe": v["headline"], "note": "[sharpe] original next-open check"}
              for n, v in nxt.items()]]
    meta = {"config": "config/strategies.yaml (meanrev_index_etf), rule A1: IBS < 0.2, sell at "
                      "the next close", "costs": "2 bp per side, IWM 4 bp"}
    return emit(spec, path, compare, dry, rows, oos=pd.Series(0, index=idx),
                holdout=pd.Series(0, index=idx), trials=trials,
                upper_bound=upper(paths[(False, 0)], win), meta=meta)


def etf_trades(w: pd.DataFrame, rets: pd.DataFrame, costs, w0, w1) -> pd.DataFrame:
    thr = ext.CFG["fresh_oos"]["ibs_entry"]
    return ext.trade_table(w, rets, costs, f"IBS<{thr:g}", "next_close", w0, w1)


def fresh_weights(tickers: list, is_old: bool, lag: int) -> tuple[pd.DataFrame, pd.DataFrame]:
    d = load(tickers, old=is_old)
    pos = ext.positions(d, tickers, ext.CFG["fresh_oos"]["ibs_entry"])
    return delayed(ext.slot_weights(pos), lag), d["rets"][tickers]


def run_fresh(dry: Path | None) -> dict:
    sid = "meanrev_etf_fresh"
    old = old_summary("local-2026-12-14", sid)
    groups, uni, costs = ext.fresh_universe()
    w0, w1 = ext.CFG["fresh_oos"]["window"]
    win = fixed_windows(w0, w1)

    def build(is_old, lag, names=None):
        names = names or uni
        w, rets = fresh_weights(names, is_old, lag)
        return book(w, rets, costs[names]).loc(w0, w1)
    paths, f, steps, reproduced = fixed_steps(sid, old["point"], build, win)
    path = paths[(False, 1)]
    idx = path.index
    w, rets = fresh_weights(uni, False, 1)
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)
    trades = etf_trades(w, rets, costs, w0, w1)
    trials = [*index_trials((w0, w1)),
              {"params": {"rule": "A1 unchanged", "universe": "22 other ETFs"},
               "sharpe": excess(path)}]
    per_group = {}
    for g, names in groups.items():
        t = trades[trades["symbol"].isin(names)]
        per_group[g] = {"etfs": names, "mean_net_per_trade": float(t["ret"].mean()),
                        "trades": int(len(t)), **figures(build(False, 1, names), win)}
    compare = {"steps": steps, "old_figures_reproduced": reproduced,
               "by_period_one_day_late": f[(False, 1)], "same_close": f[(False, 0)],
               "groups_one_day_late": per_group}
    spec = ev.Spec(
        id=sid, name="Index ETF reversal, unchanged rule on new ETFs", family="mean_reversion",
        universe="22 other US-listed funds (industry sectors, countries and regions, bonds and "
                 "commodities), an equal share each when a fund closes near the day's low",
        metric="sharpe", benchmark="SPY", selection="fixed_rule",
        out_of_sample="The rule was fixed before these funds were tested, so the funds are new. "
                      "The years are not: the rule was found on 2008 to 2026.",
        execution=NEXT_CLOSE, n_trials=13,
        correction="Before, it traded at the same closing price that set off the signal. Now it "
                   "trades one day later, spare cash earns T-bills and Sharpe is measured above "
                   "T-bills.",
        command=COMMAND, parent="meanrev_index_etf", data_source=DAILY_SOURCE,
        caveats=["Only the funds are new, not the time period.",
                 "Costs are 2 basis points a side (4 for the five least traded funds)."],
        known_biases=["The funds are ones that still trade today.", OHLC_BIAS, COST_BIAS])
    rows = [*rows_for({"rule": "A1 unchanged", "lag": 0}, f[(False, 0)], "[sharpe] same close"),
            *[r for g, v in per_group.items() for r in rows_for(
                {"rule": "A1 unchanged", "group": g, "lag": 1},
                {k: v[k] for k in win}, "[sharpe] one fund group")]]
    meta = {"config": "config/research/meanrev_ext.yaml (fresh_oos)", "universe_groups": groups,
            "costs": "2 bp per side; 4 bp for EWU, EWG, EWJ, IEF, HYG"}
    return emit(spec, path, compare, dry, rows, oos=pd.Series(1, index=idx),
                holdout=pd.Series(0, index=idx), trials=trials, bench_ew=ew.reindex(idx),
                trades=trades, upper_bound=upper(paths[(False, 0)], win), meta=meta)


def book_universe() -> tuple[list, pd.Series]:
    """The 20 funds of the 14 Dec book (groups chosen then from same-year results)."""
    uni = json.loads((SNAP / "local-2026-12-14" / "meanrev_etf_book" / "meta.json")
                     .read_text())["universe"]
    _, _, fresh_costs = ext.fresh_universe()
    return uni, pd.concat([COSTS4, fresh_costs[[t for t in uni if t not in ext.ORIG]]])[uni]


def book_weights(is_old: bool, lag: int, c: dict | None = None) -> tuple:
    """Risk-sized weights; the FINAL weights are delayed, so that the 60-day volatility used for
    sizing also ends the day before the fill."""
    uni, _ = book_universe()
    d = load(uni, old=is_old)
    rets = d["rets"][uni]
    pos = (ext.positions(d, uni, ext.CFG["fresh_oos"]["ibs_entry"]) if c is None else
           ext.positions(d, uni, c["ibs_entry"], c["exit"], ext.gates(d)[c["regime"]]))
    return delayed(mi.risk_weights(pos, rets), lag), rets


def run_book(dry: Path | None) -> dict:
    sid = "meanrev_etf_book"
    old = old_summary("local-2026-12-14", sid)
    uni, costs = book_universe()
    w0, w1 = ext.CFG["fresh_oos"]["window"]
    win = fixed_windows(w0, w1)

    def build(is_old, lag, c=None):
        w, rets = book_weights(is_old, lag, c)
        return book(w, rets, costs).loc(w0, w1)
    paths, f, steps, reproduced = fixed_steps(sid, old["point"], build, win)
    path = paths[(False, 1)]
    idx = path.index
    w, rets = book_weights(False, 1)
    ew = rets.mean(axis=1, skipna=True).fillna(0.0)
    trades = etf_trades(w, rets, costs, w0, w1)
    chosen = json.loads((SNAP / "local-2026-12-14" / "meanrev_etf_opt" /
                         "sensitivity.json").read_text())["chosen"]
    second = figures(build(False, 1, chosen), win)
    _, fresh_uni, fresh_costs = ext.fresh_universe()
    wf_, rf_ = fresh_weights(fresh_uni, False, 1)
    trials = [*index_trials((w0, w1)),
              {"params": {"rule": "A1 unchanged", "universe": "22 other ETFs"},
               "sharpe": excess(book(wf_, rf_, fresh_costs).loc(w0, w1))},
              {"params": {"rule": "A1 unchanged", "universe": "20-fund book, risk sized"},
               "sharpe": excess(path)},
              {"params": {**chosen, "universe": "20-fund book, risk sized"},
               "sharpe": second["headline"]["excess"]}]
    compare = {"steps": steps, "old_figures_reproduced": reproduced,
               "by_period_one_day_late": f[(False, 1)], "same_close": f[(False, 0)],
               "same_book_with_the_14_dec_tuned_settings_one_day_late": {"params": chosen,
                                                                         **second}}
    spec = ev.Spec(
        id=sid, name="Index ETF reversal, 20 funds in one account", family="mean_reversion",
        universe="SPY, QQQ, IWM, DIA, nine US sector funds and seven country funds; each signal "
                 "is sized by how much the fund moves, at most fully invested",
        metric="sharpe", benchmark="SPY", selection="frozen_in_sample",
        out_of_sample="Nothing here is unseen: which fund groups went into the account was "
                      "decided from their results over the same years.",
        execution=NEXT_CLOSE, n_trials=15,
        correction="Before, it traded at the same closing price that set off the signal. Now it "
                   "trades one day later, spare cash earns T-bills and Sharpe is measured above "
                   "T-bills.",
        command=COMMAND, parent="meanrev_index_etf", data_source=DAILY_SOURCE,
        caveats=["The fund groups were picked with 2008 to 2026 results of the same funds.",
                 "Costs are 2 basis points a side (4 for IWM and the less traded funds)."],
        known_biases=["The funds are ones that still trade today.", OHLC_BIAS, COST_BIAS])
    rows = [*rows_for({"rule": "A1 book", "lag": 0}, f[(False, 0)], "[sharpe] same close"),
            *rows_for({**chosen, "book": 20, "lag": 1}, second, "[sharpe] tuned settings")]
    meta = {"config": "config/research/meanrev_ext.yaml (book)",
            "sizing": ext.CFG["book"]["sizing"] + " (the finished weights are used one day late)",
            "universe_funds": uni, "costs_bps_per_side": costs.to_dict()}
    return emit(spec, path, compare, dry, rows, oos=pd.Series(0, index=idx),
                holdout=pd.Series(0, index=idx), trials=trials, bench_ew=ew.reindex(idx),
                trades=trades, upper_bound=upper(paths[(False, 0)], win), meta=meta)


# ====================================================================== weekly stock reversal
PERIODS = (("before 2010", None, "2009-12-31"), ("2010-2019", "2010-01-01", "2019-12-31"),
           ("2020 on", "2020-01-01", None))


def eligibility_change(before: pd.DataFrame, after: pd.DataFrame) -> dict:
    """Member-days per period that pass the price and size floor, before and after a change."""
    if not (before.index.equals(after.index) and before.columns.equals(after.columns)):
        raise SystemExit("the two panels differ in days or names")
    out = {}
    for tag, a, b in PERIODS:
        x, y = before.loc[a:b].to_numpy(), after.loc[a:b].to_numpy()
        out[tag] = {"before": int(x.sum()), "after": int(y.sum()),
                    "become_eligible": int((y & ~x).sum()), "drop_out": int((x & ~y).sum())}
    return out


def stock_setup() -> tuple[dict, float, float]:
    cfg = rm.load_cfg(rm.B_SID)
    params = {**rr.DEFAULTS, **cfg["params"]}
    loc = cfg["research_local"]
    params.update(loc.get("params", {}))
    return params, float(loc["cost_bps"]), float(loc["borrow_bps_year"])


@contextmanager
def adjusted_dollar_volume():
    """The earlier size filter, adjusted close x volume (it sees later dividends); only to show
    the steps that lead from the published figure."""
    real = store.dollar_volume
    store.dollar_volume = lambda close, close_raw, volume: close * volume
    try:
        yield
    finally:
        store.dollar_volume = real


def stock_weights(params: dict, is_old: bool, runs: dict,
                  traded: bool = True) -> tuple[dict, pd.DataFrame, dict]:
    """Same-close target weights of the named runs (``research_meanrev.run_stocks``).
    ``traded=False``: with the earlier dollar volume."""
    with stored(is_old), nullcontext() if traded else adjusted_dollar_volume():
        close, open_, cols, elig, info = rm.b_data(params)
    mk = params["market"]
    fac = close[[c for c in [mk, *params["sector_etfs"]] if c in close.columns]]
    prep = rr.prepare(close[cols], fac, params, open_.reindex(columns=cols))
    vix = close[params["vix"]].to_numpy(dtype=float)
    out = {}
    for name, (v, gap, skip) in runs.items():
        p = {**params, "variant": v, "gap_screen": gap, "skip": skip}
        res = rr.build(prep, p, elig, close[mk].to_numpy(dtype=float), vix, detail=True)
        w = pd.DataFrame(res["W"], index=close.index, columns=cols)
        w[mk] = res["Wm"]
        out[name] = w
    info["eligible"] = pd.DataFrame(elig, index=close.index, columns=cols)
    return out, close[[*cols, mk]].pct_change(fill_method=None), info


def run_resid(dry: Path | None) -> dict:
    sid = "resid_reversal_sp500"
    old = old_summary("local-2026-12", sid)
    params, base, borrow = stock_setup()
    w0, w1 = rm.CRITERIA_B["window"]
    win = fixed_windows(w0, w1)
    w_old, r_old, _ = stock_weights(params, True, {"B1": rm.B_RUNS["B1"]}, traded=False)
    w_mid, r_mid, i_mid = stock_weights(params, False, {"B1": rm.B_RUNS["B1"]}, traded=False)
    w_new, rets, info = stock_weights(params, False, rm.B_RUNS)

    def path_on(w, r, lag, name="B1"):
        return book(delayed(w[name], lag), r, base, borrow).loc("2001-01-02", None)

    def build(is_old, lag, name="B1"):                   # corrected data, earlier dollar volume
        return path_on(*((w_old, r_old) if is_old else (w_mid, r_mid)), lag, name)
    _, _, steps, reproduced = fixed_steps(
        sid, old["point"], build, win,
        data_label="current ticker map, corrected prices, NYSE days only")
    paths = {(False, lag): path_on(w_new, rets, lag) for lag in (1, 0)}
    f = {k: figures(p, win) for k, p in paths.items()}
    steps[-1]["step"] = "Sharpe above the T-bill"
    steps.append({"step": "size measured in the dollars traded at the time (final)",
                  **{k: v["excess"] for k, v in f[(False, 1)].items()}})
    eligibility = eligibility_change(i_mid.pop("eligible"), info.pop("eligible"))
    print("eligible member-days", json.dumps(eligibility))
    path = paths[(False, 1)]
    idx = path.index
    oos = pd.Series((idx >= pd.Timestamp(w0)).astype(int), index=idx)
    runs = {n: {"one_day_late": figures(path_on(w_new, rets, 1, n), win),
                "same_close": figures(path_on(w_new, rets, 0, n), win)} for n in rm.B_RUNS}
    trials = [{"params": {"run": n, "variant": v, "gap_screen": g, "skip": s},
               "sharpe": runs[n]["one_day_late"]["headline"]["excess"]}
              for n, (v, g, s) in rm.B_RUNS.items()]
    head = path.loc(w0, w1)
    before_cost = float(head.gross.mean() * ev.TD)
    cost_year = float(head.cost.mean() * ev.TD)
    share = [c["with_price"] / c["members"] for c in info["coverage_by_year"]
             if c["year"] >= 2012 and c["members"]]
    compare = {"steps": steps, "old_figures_reproduced": reproduced,
               "by_period_one_day_late": f[(False, 1)], "same_close": f[(False, 0)],
               "all_ten_runs": runs, "coverage_by_year": info["coverage_by_year"],
               "eligible_member_days": eligibility,
               "before_trading_cost_per_year": before_cost, "trading_cost_per_year": cost_year}
    spec = ev.Spec(
        id=sid, name="Weekly reversal of single-stock moves, S&P 500", family="residual_reversal",
        universe="S&P 500 members as of each date: buys the stocks that fell most against the "
                 "market and their sector over five days and sells short those that rose most",
        metric="sharpe", benchmark=None, selection="fixed_rule",
        out_of_sample="The rule and its settings were taken from published studies and written "
                      "down before any result; they were not tuned on these years.",
        execution="It reads prices up to a day's close and trades at the close of the next "
                  "trading day.",
        n_trials=len(rm.B_RUNS),
        correction="Trades a day after the signal; cash earns T-bills and Sharpe is above them; "
                   "wrong-company series, broken prices and a size filter that saw later "
                   "dividends are fixed.",
        command=COMMAND, data_source="Local store: Yahoo daily open, close (adjusted and as "
                                     "traded) and volume, corrected, S&P 500 members by date, "
                                     "T-bill rate FRED DTB3",
        caveats=[
            f"Before trading costs it made {before_cost:+.1%} a year on price moves (after the "
            f"charge for borrowing shares); trading costs were {cost_year:.1%} a year.",
            "A large overnight price jump stands in for an earnings calendar.",
            "Short sales are assumed always possible at 0.5% a year."],
        known_biases=[
            f"Members without a price history are left out ({min(share):.0%} to {max(share):.0%} "
            "of members have one from 2012), and losers that disappeared are the likeliest to "
            "be missing.",
            "Changes of weight caused by price moves alone are charged as trades, which overstates "
            "costs a little (the original cost model).", COST_BIAS])
    rows = [r for n, v in runs.items() for r in (
        *rows_for({"run": n, "lag": 1}, v["one_day_late"], "[sharpe] by period"),
        *rows_for({"run": n, "lag": 0}, v["same_close"], "[sharpe] same close"))]
    meta = {"config": "config/strategies.yaml (resid_reversal_sp500), run B1",
            "costs": f"{base:g} bp per side; {borrow:g} bp a year borrow on short positions, "
                     "not multiplied in the cost table", "rows_before_2012": "warm-up, oos = 0"}
    return emit(spec, path, compare, dry, rows, oos=oos, holdout=pd.Series(0, index=idx),
                trials=trials, upper_bound=upper(paths[(False, 0)], win), meta=meta)


A1 = {"ibs_entry": 0.2, "exit": "next_close", "regime": "none"}
RECORDS = {"opt": run_opt, "opt_1540": run_opt_1540, "index": run_index, "fresh": run_fresh,
           "book": run_book, "resid": run_resid}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("what", nargs="*", help=f"any of {', '.join(RECORDS)} (default: all)")
    ap.add_argument("--dry", type=Path, help="write into this folder and register nothing")
    a = ap.parse_args()
    for name in a.what or RECORDS:
        RECORDS[name](a.dry)


if __name__ == "__main__":
    main()
