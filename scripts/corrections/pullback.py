"""Corrected record of the momentum pullback on S&P 500 stocks (pullback_stocks_st).

    python scripts/corrections/pullback.py             # history/snapshots/local-2026-12-22/
    python scripts/corrections/pullback.py --dry DIR   # writes into DIR, registers nothing
    python scripts/corrections/pullback.py --no-cache  # simulate everything again

Rules, grid, design variants, folds, plateau choice and switch cost are those of
``scripts/research_pullback.py`` with ``config/strategies.yaml``; the walk-forward chooses on the
return minus SPY, as the old record's path did. The timing was already right (orders fill at the
close of the next session). What changes:

- Base cost, double cost, deflated Sharpe and verdict now come from one path (double cost was
  missing and the verdict text quoted a different choice path).
- 2022 on was held out in the research; it is now a separate block and not part of the headline.
- The SPY bought with unused money is a position; what is left over earns the T-bill.
- Prices with the current corrections, company names as mapped today, NYSE sessions only.
- The liquidity floor uses dollars as traded at the time (``store.dollar_volume``), not the
  dividend-adjusted close x volume, which depends on dividends paid later.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

import research_pullback as rp  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import refdata, store  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.backtest import run_backtest  # noqa: E402
from quantdesk.research import _expand, _grid  # noqa: E402
from quantdesk.strategies import pullback as pb  # noqa: E402

SID = "pullback_stocks_st"
OLD_DIR = ROOT / "history" / "snapshots" / "local-2026-12" / SID
OLD_MAP_COMMIT = "c1ee3cb"
WORK = ROOT / "data" / "cache" / "corrections" / "work_stocks"
DEV_START = pd.Timestamp(rp.DESIGN_START)
DEV_END = pd.Timestamp(rp.DESIGN_END)
HOLDOUT_START = pd.Timestamp(rp.HOLDOUT_START)
CAVEATS = [
    "The data misses many companies that collapsed or were bought, which flatters a strategy "
    "that buys stocks, above all before about 2019.",
    "Most of the money sits in SPY most of the time, so the record mainly tests a small stock "
    "add-on to SPY.",
]
BIASES = [
    "Survivorship: about half of the S&P 500 members of 2000 and about three quarters of those "
    "of the 2010s have prices in the store.",
    "Ticker reuse and renames: some old members are missing from the store.",
    "Yahoo adjusted closes; the liquidity floor uses the close without dividend adjustment "
    "times split-adjusted volume.",
    "Cost is 5 bp on each unit of traded weight; no market impact.",
]


# ------------------------------------------------------------------------------------ data
def config() -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    s = next(x for x in cfg["strategies"] if x["id"] == SID)
    old = json.loads((OLD_DIR / "summary.json").read_text())
    design = pd.read_csv(OLD_DIR / "design_trials.csv").drop_duplicates("over")
    settings = {**va.load_settings(ROOT / "config" / "strategies.yaml"),
                "expanding": True, "train_years": 3}
    base = dict(s["params"])
    design_base = {**{k: v for k, v in pb.DEFAULTS.items() if k != "universe"},
                   "min_price": base.get("min_price", 5),
                   "min_dollar_volume": base.get("min_dollar_volume", 1e7)}
    return {"params": base, "grid": s["research"]["grid"], "combos": _grid(s["research"]["grid"]),
            "design_base": design_base, "variants": [json.loads(x) for x in design["over"]],
            "n_trials": old["n_trials"], "old": old, "settings": settings,
            "cost_bps": float(cfg["backtest"]["cost_bps"])}


@contextmanager
def patched_reads(data: str):
    """``old``: stored prices, the old ticker map and the old dollar volume (adjusted close x
    volume). ``new_olddv``: corrected prices on NYSE sessions (no 2026 holiday or foreign day),
    old dollar volume. ``new``: the same with dollars as traded at the time."""
    read, path, dollars = store.read_daily, refdata.TICKER_CHANGES_PATH, store.dollar_volume
    with tempfile.TemporaryDirectory() as d:
        if data != "new":
            store.dollar_volume = lambda close, close_raw, volume: close * volume
        if data == "old":
            text = subprocess.check_output(
                ["git", "show", f"{OLD_MAP_COMMIT}:config/ticker_changes.yaml"], cwd=ROOT,
                text=True)
            (Path(d) / "ticker_changes.yaml").write_text(text)
            refdata.TICKER_CHANGES_PATH = Path(d) / "ticker_changes.yaml"
            store.read_daily = lambda *a, **k: read(*a, **{**k, "corrected": False})
        else:
            days = ev.nyse_days()

            def on_sessions(*a, **k):
                out = read(*a, **k)
                return {f: x.reindex(days[(days >= x.index[0]) & (days <= x.index[-1])])
                        for f, x in out.items()}

            store.read_daily = on_sessions
        try:
            yield
        finally:
            store.read_daily, refdata.TICKER_CHANGES_PATH = read, path
            store.dollar_volume = dollars


def code_digest(files: list[Path]) -> str:
    """Cache key part for the sources that shape a simulation. Python files count by their
    syntax tree without docstrings, so a changed comment or docstring keeps the cache."""
    h = hashlib.blake2b(digest_size=8)
    for f in files:
        if f.suffix != ".py":
            h.update(f.read_bytes())
            continue
        tree = ast.parse(f.read_text())
        for node in ast.walk(tree):
            body = getattr(node, "body", None)
            if isinstance(body, list) and body and isinstance(body[0], ast.Expr) and \
                    isinstance(body[0].value, ast.Constant) and isinstance(body[0].value.value,
                                                                           str):
                node.body = body[1:] or [ast.Pass()]
        h.update(ast.dump(tree).encode())
    return h.hexdigest()


class Lab:
    """The research script's data, one backtest per parameter set, cached on disk."""

    def __init__(self, cfg: dict, data: str, use_cache: bool = True):
        self.cfg, self.data, self.use_cache = cfg, data, use_cache
        with patched_reads(data):
            self.lab = rp.Lab(cfg["params"], cfg["cost_bps"], Path(tempfile.mkdtemp()))
        self.index = self.lab.px.index
        self.spy = self.lab.spy
        src = [ROOT / "quantdesk" / "strategies" / "pullback.py",
               ROOT / "quantdesk" / "store.py",
               ROOT / "config" / "price_corrections.yaml",
               ROOT / "config" / "ticker_changes.yaml"]
        self.digest = code_digest(src)

    def run(self, params: dict) -> dict:
        """``ret``: the engine's net return; ``path``: the record path of the same weights."""
        key = json.dumps({"sid": SID, "data": self.data, "p": params, "code": self.digest,
                          "shape": list(self.lab.px.shape)}, sort_keys=True, default=str)
        f = WORK / f"{hashlib.blake2b(key.encode(), digest_size=12).hexdigest()}.pkl"
        if self.use_cache and f.exists():
            return pd.read_pickle(f)
        o = pb.run(self.lab.px, params, universe=self.lab.uni, detail=True)
        w = o.weights
        used = w.columns[(w.abs() > 0).any()]
        bt = run_backtest(self.lab.px[used], w[used], self.cfg["cost_bps"])
        ix = self.index
        held = bt.weights.reindex(ix).fillna(0.0)
        path = ev.BookPath.from_weights(held, bt.gross_returns.reindex(ix).fillna(0.0),
                                        bt.costs.reindex(ix).fillna(0.0))
        stocks = held.drop(columns="SPY", errors="ignore").abs().sum(axis=1)
        res = {"ret": bt.returns.reindex(ix).fillna(0.0), "path": path, "stock_gross": stocks,
               "gross": held.abs().sum(axis=1),
               "trades": o.extras.get("all_trades", [])}
        WORK.mkdir(parents=True, exist_ok=True)
        pd.to_pickle(res, f)
        return res


# ------------------------------------------------------------------------------ walk-forward
def runs_of(lab: Lab, cfg: dict, lag: int | None = None) -> dict:
    over = {} if lag is None else {"lag": lag}
    return {va.combo_key(c): lab.run({**cfg["params"], **_expand(c), **over})
            for c in cfg["combos"]}


def walk(runs: dict, cfg: dict, lab: Lab, series) -> tuple[va.WalkForward, ev.BookPath]:
    """Walk-forward on ``series(run) - SPY`` and the stitched path (switch charge as cost)."""
    st = cfg["settings"]
    m = pd.DataFrame({k: series(r) - lab.spy for k, r in runs.items()}).loc[DEV_START:]
    g = pd.DataFrame({k: r["gross"] for k, r in runs.items()})
    wf = va.walk_forward(
        m, cfg["combos"], grid=cfg["grid"], train_years=st["train_years"],
        test_years=st["test_years"], expanding=st["expanding"], embargo_days=st["embargo_days"],
        selection=st["selection"], plateau_stat=st["plateau_stat"],
        switch_cost_bps=st["switch_cost_bps"], min_train_obs=st["min_train_obs"],
        min_test_obs=st["min_test_obs"], gross=g)
    parts, switch, prev = [], [], None
    for f in wf.folds.itertuples():
        key = va.combo_key(f.params)
        parts.append(runs[key]["path"].loc(f.test_start, f.test_end))
        cost = 0.0
        if f.switched:
            gm = g.loc[m.index]
            lo = gm.index.get_loc(f.test_start)
            cost = st["switch_cost_bps"] / 2 / 1e4 * (gm[prev].iloc[lo - 1] + gm[key].iloc[lo])
        switch.append(cost)
        prev = key
    return wf, ev.concat(parts, switch)


def plain_ret(res: dict) -> pd.Series:
    return res["ret"]


def book_ret(res: dict) -> pd.Series:
    return res["path"].ret()


def irs(ret: pd.Series, ret2: pd.Series, spy: pd.Series) -> dict:
    """Information ratio against SPY at base and double cost, per window."""
    out = {}
    for tag, a, b in (("2004-2026", "2004-01-01", "2099-12-31"),
                      ("2004-2021", "2004-01-01", DEV_END), ("2022 on", HOLDOUT_START,
                                                              "2099-12-31")):
        r, r2 = ret.loc[a:b], ret2.loc[a:b]
        s = spy.reindex(r.index).fillna(0.0)
        out[tag] = {"ir": va.annual_sharpe(r - s), "ir_double_cost": va.annual_sharpe(r2 - s)}
    return out


def plain_figures(path: ev.BookPath, spy: pd.Series) -> dict:
    return irs(path.gross - path.cost, path.gross - 2 * path.cost, spy)


def book_figures(path: ev.BookPath, spy: pd.Series) -> dict:
    return irs(path.ret(), path.ret(2.0), spy)


# ----------------------------------------------------------------------------------- record
def run(out: Path | None, log: bool, use_cache: bool = True) -> dict:
    cfg = config()
    print("== old data", flush=True)
    old = Lab(cfg, "old", use_cache)
    r_old = runs_of(old, cfg)
    wf_old, path_old = walk(r_old, cfg, old, plain_ret)
    assert np.allclose(path_old.gross - path_old.cost, wf_old.returns + old.spy.loc[
        wf_old.returns.index], atol=1e-12)
    fig_old = plain_figures(path_old, old.spy)
    rep = fig_old["2004-2026"]
    pub = cfg["old"]
    if abs(rep["ir"] - pub["point"]) > 0.01:
        print(f"WARNING old figure not reproduced: {rep['ir']} vs {pub['point']}")
    print(f"  reproduced {rep['ir']:+.4f} (published {pub['point']:+.4f}); double cost on the "
          f"same path {rep['ir_double_cost']:+.4f}", flush=True)
    del old, r_old

    print("== corrected data, old liquidity filter", flush=True)
    mid = Lab(cfg, "new_olddv", use_cache)
    _, path_old_filter = walk(runs_of(mid, cfg), cfg, mid, plain_ret)
    fig_old_filter = plain_figures(path_old_filter, mid.spy)
    del mid

    print("== corrected data", flush=True)
    lab = Lab(cfg, "new", use_cache)
    runs = runs_of(lab, cfg)
    wf_data, path_data = walk(runs, cfg, lab, plain_ret)
    wf, path = walk(runs, cfg, lab, book_ret)
    r0 = runs_of(lab, cfg, lag=0)
    _, path0 = walk(r0, cfg, lab, book_ret)

    ix = path.index
    head_end = ix[ix <= DEV_END][-1]
    oos = pd.Series(1, ix)
    holdout = pd.Series((ix >= HOLDOUT_START).astype(int), ix)
    bench = ev.benchmark("SPY")

    def metric(res: dict) -> float:
        p = res["path"].loc(ix[0], head_end)
        return va.annual_sharpe(p.ret() - bench.reindex(p.index).fillna(0.0))

    trials = [{"params": c, "sharpe": metric(runs[va.combo_key(c)])} for c in cfg["combos"]]
    skipped = []
    for over in cfg["variants"]:
        if over.get("_delay"):          # a delay test: the same idea one day later
            skipped.append(over)
            continue
        p = {**cfg["design_base"], **over, "lag": 1, "idle_asset": "SPY"}
        trials.append({"params": {"design_variant": over}, "sharpe": metric(lab.run(p))})

    frozen = lab.run(cfg["params"])
    same_close = book_figures(path0, lab.spy)
    fig, fig_data = book_figures(path, lab.spy), plain_figures(path_data, lab.spy)
    table = [
        {"step": "old published (2004-2026)", "ir": pub["point"], "double_cost": None},
        {"step": "reproduced with old data", "ir": rep["ir"],
         "double_cost": rep["ir_double_cost"]},
        {"step": "corrected data", "ir": fig_old_filter["2004-2026"]["ir"],
         "double_cost": fig_old_filter["2004-2026"]["ir_double_cost"]},
        {"step": "liquidity filter without later dividends", "ir": fig_data["2004-2026"]["ir"],
         "double_cost": fig_data["2004-2026"]["ir_double_cost"]},
        {"step": "left-over cash earns T-bills (2004-2026)", "ir": fig["2004-2026"]["ir"],
         "double_cost": fig["2004-2026"]["ir_double_cost"]},
        {"step": "2022 on held out: headline 2004-2021 (final)", "ir": fig["2004-2021"]["ir"],
         "double_cost": fig["2004-2021"]["ir_double_cost"]},
    ]
    stock_share = path.loc(ix[0], head_end)
    compare = {
        "steps": table,
        "walk_forward_windows": fig,
        "settings_of_the_frozen_design": {"params": {k: cfg["params"][k] for k in
                                                     cfg["combos"][0]},
                                          **book_figures(frozen["path"].loc("2004-01-01", None),
                                                         lab.spy)},
        "same_close_same_data": same_close,
        "params_by_fold_plain_choice": list(wf_data.folds["params"]),
        "stock_share_of_money_2004_2021": float(
            frozen["stock_gross"].loc[stock_share.index].mean()),
        "design_variants_not_counted_again": skipped,
        "data": {k: lab.lab.info[k] for k in ("n_tickers", "n_member_tickers_ever")},
    }
    folds = [{"train": [str(f.train_start.date()), str(f.train_end.date())],
              "test": [str(f.test_start.date()), str(f.test_end.date())], "params": f.params,
              "train_metric": f.train_sharpe, "test_metric": f.test_sharpe,
              "metric": "information_ratio"} for f in wf.folds.itertuples()]
    rows = []
    for c, t in zip(cfg["combos"], trials, strict=False):
        res = runs[va.combo_key(c)]
        r = res["path"].loc(ix[0], head_end).ret()
        eq = (1 + r).cumprod()
        rows.append({"params": c, "is": t["sharpe"], "oos": None,
                     "cagr": float(eq.iloc[-1] ** (ev.TD / len(r)) - 1),
                     "max_dd": float((eq / eq.cummax() - 1).min()),
                     "trades": sum(1 for x in res["trades"]
                                   if str(ix[0].date()) <= x["entry"] <= str(head_end.date()))})
    sensitivity = {"metric": "information_ratio",
                   "period": [str(ix[0].date()), str(head_end.date())], "axes": cfg["grid"],
                   "rows": rows, "chosen": wf.folds["params"].iloc[-1],
                   "n_trials_total": cfg["n_trials"]}
    spec = ev.Spec(
        id=SID, name="Buy leading S&P 500 stocks on a dip, rest in SPY",
        family="Momentum pullback",
        universe="S&P 500 members as of each date (large caps); unused money sits in SPY",
        metric="information_ratio", benchmark="SPY", selection="walk_forward",
        out_of_sample="Settings were re-chosen every year from earlier years only. The design "
                      "choices were made on 2001-2021; only 2022 on was unseen by them, and "
                      "those years had been read before this rerun.",
        execution="Signals use closing prices; orders fill at the close of the next trading day.",
        n_trials=cfg["n_trials"],
        correction="Double cost was missing and texts mixed paths. One path now, 2022 on apart; "
                   "liquidity filter no longer sees later dividends; prices corrected.",
        command="python scripts/corrections/pullback.py", caveats=CAVEATS, known_biases=BIASES)
    summary = ev.write(
        spec, path, oos=oos, holdout=holdout, trials=trials,
        upper_bound={"point": same_close["2004-2021"]["ir"], "metric": "information_ratio",
                     "basis": "versus SPY", "holdout": same_close["2022 on"]["ir"],
                     "label": "same-close fill, cannot be traded"},
        sensitivity=sensitivity, folds=folds, compare=compare, out=out, log=log,
        meta={"trials_note": f"the old count of {cfg['n_trials']} (58 design runs, some repeated, "
                             "plus 27 grid settings) is kept; design variants are rerun here "
                             "with next-day fills and SPY for unused money"})
    if log:                                  # everything else computed here, for the register
        extra = [({"step": r["step"]}, "2004-2026", r["ir"]) for r in table[1:-1]]
        for name, key in (("frozen design settings", "settings_of_the_frozen_design"),
                          ("same close, same data", "same_close_same_data"),
                          ("walk-forward run on into 2022", "walk_forward_windows")):
            extra += [({"compare": name}, k, v["ir"]) for k, v in compare[key].items()
                      if k != "params"]
        ev.register([{"candidate": SID, "params": p, "period": per, "result_sharpe": x,
                      "note": "[information_ratio] comparison, not a new setting"}
                     for p, per, x in extra])
    for row in table:
        print(f"  {row['step']:<48} {row['ir']:+.3f}  double cost "
              f"{'n/a' if row['double_cost'] is None else format(row['double_cost'], '+.3f')}")
    ho = summary["holdout"]
    print(f"  {SID}: IR {summary['point']:+.3f} [{summary['lo']:+.3f}, {summary['hi']:+.3f}] "
          f"double {summary['double_cost']:+.3f} holdout {ho['point']:+.3f} total "
          f"{summary['total_sharpe']:+.3f} excess {summary['excess_sharpe']:+.3f} DSR "
          f"{summary['deflated_sharpe']:.3f} same-close {summary['upper_bound']['point']:+.3f} "
          f"{summary['verdict']} daily file {summary['daily_file']}", flush=True)
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("--dry", type=Path, help="write here and register nothing")
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args(argv)
    run(args.dry, log=args.dry is None, use_cache=not args.no_cache)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
