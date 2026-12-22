"""Corrected records of the two automatic pairs books (pairs_coint, pairs_distance).

    python scripts/corrections/pairs.py                   # both, into local-2026-12-22
    python scripts/corrections/pairs.py pairs_coint
    python scripts/corrections/pairs.py --reproduce       # old convention only, writes nothing
    python scripts/corrections/pairs.py --dry DIR         # writes into DIR, registers nothing

Rules, grid, folds, plateau choice and switch cost are those of the old runs
(``scripts/run_validation.py`` with ``config/strategies.yaml``, expanding window). What changes:

- A pair was opened and closed at the same close that produced the signal. Every daily weight is
  now traded one session later (lag 1), in the training years and in the test years.
- Double cost is the same path at twice the cost, not a walk-forward chosen again at double cost.
- The deflated Sharpe is computed on the headline series, not on the set chosen on all years.
- Idle cash (1 minus long weights) earns the T-bill and the Sharpe ratio is measured above it.
  The yearly choice of parameters uses the same excess return (fixed before the runs; the
  choice on the plain position return is reported beside it in ``meta.json``).
- Corrected prices and company names, NYSE sessions only.
- The liquidity floor uses dollars as traded at the time (``store.dollar_volume``), not the
  dividend-adjusted close x volume, which depends on dividends paid later.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from contextlib import contextmanager, nullcontext
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import refdata, store  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.backtest import run_backtest  # noqa: E402
from quantdesk.research import _expand, _grid  # noqa: E402
from quantdesk.strategies import pairs_auto  # noqa: E402

OLD_DIR = ROOT / "history" / "snapshots" / "local-2026-12"
OLD_MAP_COMMIT = "c1ee3cb"  # last commit with the old ticker map
SIDS = ("pairs_coint", "pairs_distance")
HEAD_SPLIT = pd.Timestamp("2022-01-01")
DESIGN_VARIANTS = {  # as in the old commands; "delay1" is left out: it is the lag itself
    "pairs_coint": {"nonoverlap": {"step_months": 6}, "zstop": {"stop_z": 4},
                    "timestop4": {"time_stop_hl_mult": 4},
                    "stocks_only": {"pair_types": ["stock"]}},
    "pairs_distance": {"nonoverlap": {"step_months": 6}, "gatev_pure": {"min_sigma_bps": 0},
                       "maxhold": {"max_hold_days": 63},
                       "stocks_only": {"pair_types": ["stock"]}},
}
TEXT = {
    "pairs_coint": {
        "name": "Pairs trading, pairs picked by a statistics test",
        "correction": "Traded at the signal's close; now a day later. Liquidity filter no longer "
                      "sees later dividends. Double cost, luck test, cash interest and prices "
                      "corrected.",
    },
    "pairs_distance": {
        "name": "Pairs trading, pairs picked by closest price paths",
        "correction": "Traded at the signal's close; now a day later. Liquidity filter no longer "
                      "sees later dividends. Double cost, luck test, cash interest and prices "
                      "corrected.",
    },
}
CAVEATS = [
    "The data holds almost no delisted stocks, so results before about 2019 are too good.",
    "Sectors are today's labels, not those of the time.",
    "Borrowing shares to sell them short is assumed to be free and always possible.",
]
BIASES = [
    "Survivorship: S&P 500 members that later delisted are missing from the candidates, so legs "
    "that collapsed (which a buy-the-loser strategy would have held) are not there.",
    "Sector map is today's iShares classification.",
    "Yahoo adjusted prices; the liquidity floor uses the close without dividend adjustment "
    "times volume.",
    "Cost is charged on every daily change of weight, including the drift of held legs that needs "
    "no trade: a small overstatement.",
]


# ------------------------------------------------------------------------------ config and data
def config(sid: str) -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    s = {x["id"]: x for x in cfg["strategies"]}[sid]
    settings = va.load_settings(ROOT / "config" / "strategies.yaml")
    settings["expanding"] = True  # --expanding in the old commands
    old = json.loads((OLD_DIR / sid / "summary.json").read_text())
    chosen = json.loads((OLD_DIR / sid / "validation.json").read_text())["validate"]["5bp"]
    return {"params": s["params"], "grid": s["research"]["grid"], "settings": settings,
            "combos": _grid(s["research"]["grid"]), "cost_bps": float(cfg["backtest"]["cost_bps"]),
            "old": old, "old_chosen": chosen["chosen"], "universe": old["universe"]}


@contextmanager
def old_dollar_volume():
    """The former liquidity definition, adjusted close x volume (for the step table)."""
    new = store.dollar_volume
    store.dollar_volume = lambda close, close_raw, volume: close * volume
    try:
        yield
    finally:
        store.dollar_volume = new


@contextmanager
def old_data():
    """Stored prices without the corrections, the ticker map and the dollar volume of the old
    runs."""
    text = subprocess.check_output(
        ["git", "show", f"{OLD_MAP_COMMIT}:config/ticker_changes.yaml"], cwd=ROOT, text=True)
    read, path = store.read_daily, refdata.TICKER_CHANGES_PATH
    with tempfile.TemporaryDirectory() as d:
        old = Path(d) / "ticker_changes.yaml"
        old.write_text(text)
        store.read_daily = lambda *a, **k: read(*a, **{**k, "corrected": False})
        refdata.TICKER_CHANGES_PATH = old
        try:
            with old_dollar_volume():
                yield
        finally:
            store.read_daily, refdata.TICKER_CHANGES_PATH = read, path


@contextmanager
def nyse_only():
    """Every panel read is put on the NYSE calendar (no 2026 holiday or foreign day)."""
    read, days = store.read_daily, ev.nyse_days()

    def wrapped(*a, **k):
        out = read(*a, **k)
        return {f: x.reindex(days[(days >= x.index[0]) & (days <= x.index[-1])])
                for f, x in out.items()}

    store.read_daily = wrapped
    try:
        yield
    finally:
        store.read_daily = read


def load(params: dict, *, old: bool = False, old_dv: bool = False):
    """Prices, candidate universe and info, as ``run_validation.py`` loads them."""
    with old_data() if old else nyse_only(), old_dollar_volume() if old_dv else nullcontext():
        return pairs_auto.research_data(params, "local", "2000-01-01")


# ------------------------------------------------------------------------------------ books
def book(px: pd.DataFrame, uni, params: dict, lag: int, cost_bps: float) -> ev.BookPath:
    """One parameter set: weights decided at the close of t, traded at the close of t+lag."""
    w = pairs_auto.run(px, params, universe=uni).weights
    used = w.columns[(w.abs() > 0).any()]
    if not len(used):
        used = w.columns[:1]
    bt = run_backtest(px[used], w[used], cost_bps, lag=lag)
    ix = px.index
    return ev.BookPath.from_weights(bt.weights.reindex(ix).fillna(0.0),
                                    bt.gross_returns.reindex(ix).fillna(0.0),
                                    bt.costs.reindex(ix).fillna(0.0))


def books(px, uni, cfg: dict, lag: int) -> dict[str, ev.BookPath]:
    return {va.combo_key(c): book(px, uni, {**cfg["params"], **_expand(c)}, lag, cfg["cost_bps"])
            for c in cfg["combos"]}


def plain(path: ev.BookPath, mult: float = 1.0) -> pd.Series:
    """What the old engine reported: positions minus cost, no interest."""
    return path.gross - mult * path.cost


def excess(path: ev.BookPath, mult: float = 1.0) -> pd.Series:
    return path.ret(mult) - ev.tbill(path.index)


def walk(paths: dict, cfg: dict, series) -> tuple[va.WalkForward, ev.BookPath]:
    """The original walk-forward on ``series(path)`` and the matching stitched path."""
    st = cfg["settings"]
    base = pd.DataFrame({k: plain(p) for k, p in paths.items()})
    start = base.abs().sum(axis=1).gt(0).idxmax()  # the original starts at the first position
    m = pd.DataFrame({k: series(p) for k, p in paths.items()}).loc[start:]
    gross = pd.DataFrame({k: p.exposure for k, p in paths.items()}).loc[start:]
    wf = va.walk_forward(
        m, cfg["combos"], grid=cfg["grid"], train_years=st["train_years"],
        test_years=st["test_years"], expanding=st["expanding"], embargo_days=st["embargo_days"],
        selection=st["selection"], plateau_stat=st["plateau_stat"],
        switch_cost_bps=st["switch_cost_bps"], min_train_obs=st["min_train_obs"],
        min_test_obs=st["min_test_obs"], gross=gross)
    return wf, stitch(paths, wf.folds, gross, st["switch_cost_bps"])


def stitch(paths: dict, folds: pd.DataFrame, gross: pd.DataFrame, switch_bps: float
           ) -> ev.BookPath:
    """Test windows with the fold's parameters; the switch charge of ``walk_forward`` as cost."""
    parts, switch, prev = [], [], None
    for f in folds.itertuples():
        key = va.combo_key(f.params)
        parts.append(paths[key].loc(f.test_start, f.test_end))
        cost = 0.0
        if f.switched:
            lo = gross.index.get_loc(f.test_start)
            cost = switch_bps / 2 / 1e4 * (gross[prev].iloc[lo - 1] + gross[key].iloc[lo])
        switch.append(cost)
        prev = key
    return ev.concat(parts, switch)


# -------------------------------------------------------------------------------- old figures
def old_figures(paths: dict, cfg: dict) -> dict:
    """Old convention: total return without interest; double cost chosen again at double cost."""
    wf1, path = walk(paths, cfg, plain)
    wf2, _ = walk(paths, cfg, lambda p: plain(p, 2.0))
    assert np.allclose(plain(path), wf1.returns)
    return {"point": va.annual_sharpe(wf1.returns),
            "double_cost_chosen_again": va.annual_sharpe(wf2.returns),
            "double_cost_same_path": va.annual_sharpe(plain(path, 2.0)),
            "period": [str(wf1.returns.index[0].date()), str(wf1.returns.index[-1].date())]}


def reproduce(sid: str, cfg: dict) -> dict:
    px, uni, info = load(cfg["params"], old=True)
    paths0 = books(px, uni, cfg, lag=0)
    fig0 = old_figures(paths0, cfg)
    old = cfg["old"]
    check = {"published": old["point"], "published_double": old["double_cost"],
             "n_tickers": int(px.shape[1]), **fig0}
    if abs(fig0["point"] - old["point"]) > 0.01 or \
            abs(fig0["double_cost_chosen_again"] - old["double_cost"]) > 0.01:
        print(f"WARNING {sid}: old figures not reproduced: {check}")
    lag1 = old_figures(books(px, uni, cfg, lag=1), cfg)
    return {"reproduced": check, "old_convention_lag1": lag1}


# ------------------------------------------------------------------------------------ record
def sharpe_row(path: ev.BookPath) -> dict:
    return {"total": va.annual_sharpe(path.ret()), "excess": va.annual_sharpe(excess(path)),
            "excess_double_cost": va.annual_sharpe(excess(path, 2.0)),
            "positions_only": va.annual_sharpe(plain(path))}


def run(sid: str, out: Path | None, log: bool) -> dict:
    cfg = config(sid)
    print(f"== {sid}: old convention")
    steps = reproduce(sid, cfg)
    print(json.dumps(steps, indent=1, default=str))

    print(f"== {sid}: corrected data, old liquidity filter")
    px, uni, info = load(cfg["params"], old_dv=True)
    _, path_old_filter = walk(books(px, uni, cfg, lag=1), cfg, plain)

    print(f"== {sid}: corrected data")
    px, uni, info = load(cfg["params"])
    paths = books(px, uni, cfg, lag=1)
    wf_plain, path_plain = walk(paths, cfg, plain)
    wf, path = walk(paths, cfg, excess)
    paths0 = books(px, uni, cfg, lag=0)
    _, path0 = walk(paths0, cfg, excess)

    ix = path.index
    one, zero = pd.Series(1, index=ix), pd.Series(0, index=ix)
    a, b = ix[0], ix[-1]

    def metric(p: ev.BookPath) -> float:
        return va.annual_sharpe(excess(p.loc(a, b)))

    trials = [{"params": c, "sharpe": metric(paths[va.combo_key(c)])} for c in cfg["combos"]]
    chosen_all = cfg["old_chosen"]  # the old full-sample set, on which the variants were defined
    variants = {}
    for name, over in DESIGN_VARIANTS[sid].items():
        p = book(px, uni, {**cfg["params"], **_expand(chosen_all), **over}, 1, cfg["cost_bps"])
        variants[name] = sharpe_row(p.loc(a, b))
        trials.append({"params": {**chosen_all, "variant": name, **over}, "sharpe": metric(p)})

    bench = ev.benchmark("SPY")
    periods = {tag: ev.block(path.loc(s, e), "sharpe", bench, "SPY")
               for tag, (s, e) in {"2004-2021": (a, HEAD_SPLIT - pd.Timedelta(days=1)),
                                   "2022-2026": (HEAD_SPLIT, b)}.items()}
    table = [
        {"step": "old published", "sharpe": cfg["old"]["point"],
         "double_cost": cfg["old"]["double_cost"]},
        {"step": "reproduced with old data", "sharpe": steps["reproduced"]["point"],
         "double_cost": steps["reproduced"]["double_cost_chosen_again"]},
        {"step": "old convention, one day later (lag 1)",
         "sharpe": steps["old_convention_lag1"]["point"],
         "double_cost": steps["old_convention_lag1"]["double_cost_same_path"]},
        {"step": "corrected data", "sharpe": va.annual_sharpe(plain(path_old_filter)),
         "double_cost": va.annual_sharpe(plain(path_old_filter, 2.0))},
        {"step": "liquidity filter without later dividends",
         "sharpe": va.annual_sharpe(plain(path_plain)),
         "double_cost": va.annual_sharpe(plain(path_plain, 2.0))},
        {"step": "cash earns T-bills, Sharpe above T-bills (final)",
         "sharpe": va.annual_sharpe(excess(path)),
         "double_cost": va.annual_sharpe(excess(path, 2.0))},
    ]
    compare = {
        "steps": table, "periods": periods, "design_variants_of_old_choice": variants,
        "same_close_same_data": sharpe_row(path0),
        "choice_on_plain_position_return": {
            **sharpe_row(path_plain), "params_by_year": [f["params"] for f in
                                                         wf_plain.folds.to_dict("records")]},
        "universe": {k: info[k] for k in ("n_tickers", "n_etfs", "n_twin_pairs",
                                          "n_member_tickers_in_store",
                                          "n_member_tickers_ever")},
    }
    folds = [{"train": [str(f.train_start.date()), str(f.train_end.date())],
              "test": [str(f.test_start.date()), str(f.test_end.date())], "params": f.params,
              "train_metric": f.train_sharpe, "test_metric": f.test_sharpe, "metric": "sharpe"}
             for f in wf.folds.itertuples()]
    rows = []
    for c, t in zip(cfg["combos"], trials, strict=False):
        p = paths[va.combo_key(c)].loc(a, b)
        r = p.ret()
        eq = (1 + r).cumprod()
        rows.append({"params": c, "is": t["sharpe"], "oos": None,
                     "cagr": float(eq.iloc[-1] ** (ev.TD / len(r)) - 1),
                     "max_dd": float((eq / eq.cummax() - 1).min())})
    sensitivity = {"metric": "sharpe", "period": [str(a.date()), str(b.date())],
                   "axes": cfg["grid"], "rows": rows, "chosen": wf.folds["params"].iloc[-1],
                   "n_trials_total": cfg["old"]["n_trials"]}
    spec = ev.Spec(
        id=sid, name=TEXT[sid]["name"], family="Pairs", universe=cfg["universe"],
        metric="sharpe", benchmark=None, selection="walk_forward",
        out_of_sample="Settings were re-chosen every year from earlier years only. The design "
                      "and the list of settings were written in December 2026, with all these "
                      "years already known, so this is only partly unseen.",
        execution="It decides from closing prices; every change is traded at the close of the "
                  "next trading day.",
        n_trials=cfg["old"]["n_trials"], correction=TEXT[sid]["correction"],
        command=f"python scripts/corrections/pairs.py {sid}", caveats=CAVEATS, known_biases=BIASES)
    summary = ev.write(
        spec, path, oos=one, holdout=zero, trials=trials,
        upper_bound={"point": va.annual_sharpe(excess(path0)), "metric": "sharpe",
                     "basis": "excess", "holdout": None,
                     "label": "same-close fill, cannot be traded"},
        sensitivity=sensitivity, folds=folds, compare=compare, out=out, log=log,
        meta={"n_trials_note": "41 and 23 are the counts of the old records; each includes one "
                               "delay test that is now the headline timing itself."
                               if sid == "pairs_coint" else
                               "23 is the count of the old record; it includes one delay test "
                               "that is now the headline timing itself.",
              "trades_scope": "no trade list (the old record had none)"})
    if log:                                  # everything else computed here, for the register
        extra = [({"step": r["step"]}, "2004-2026", r["sharpe"]) for r in table[1:-1]]
        extra += [({"part": "headline path"}, k, v["point"]) for k, v in periods.items()]
        extra += [({"choice": "plain position return"}, "2004-2026",
                   compare["choice_on_plain_position_return"]["excess"])]
        ev.register([{"candidate": sid, "params": p, "period": per, "result_sharpe": x,
                      "note": "[sharpe] comparison, not a new setting"} for p, per, x in extra])
    for row in table:
        print(f"  {row['step']:<48} {row['sharpe']:+.3f}  double cost {row['double_cost']:+.3f}")
    print(f"  {sid}: {summary['point']:+.3f} [{summary['lo']:+.3f}, {summary['hi']:+.3f}] "
          f"double {summary['double_cost']:+.3f} total {summary['total_sharpe']:+.3f} "
          f"DSR {summary['deflated_sharpe']:.3f} same-close "
          f"{summary['upper_bound']['point']:+.3f} {summary['verdict']} "
          f"daily file {summary['daily_file']}")
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("ids", nargs="*", help=f"of {SIDS}; default both")
    ap.add_argument("--reproduce", action="store_true", help="old convention only")
    ap.add_argument("--dry", type=Path, help="write here and register nothing")
    args = ap.parse_args(argv)
    if bad := set(args.ids) - set(SIDS):
        ap.error(f"unknown ids {sorted(bad)}")
    for sid in args.ids or SIDS:
        if args.reproduce:
            print(sid, json.dumps(reproduce(sid, config(sid)), indent=1, default=str))
        else:
            run(sid, args.dry, log=args.dry is None)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
