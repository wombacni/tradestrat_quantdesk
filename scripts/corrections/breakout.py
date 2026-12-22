"""Corrected records of the three Qullamaggie books (qm_breakout, qm_episodic_pivot,
qm_parabolic_short).

    python scripts/corrections/breakout.py                      # all three
    python scripts/corrections/breakout.py qm_parabolic_short
    python scripts/corrections/breakout.py --dry DIR            # writes into DIR, registers nothing
    python scripts/corrections/breakout.py --no-cache           # simulate everything again

Rules, grids, design variants, folds, plateau choice, switch cost and the held-out years from
2024 are those of ``scripts/research_qullamaggie.py`` with ``config/strategies.yaml``. What
changes:

- Episodic pivot and parabolic short filled at the close that produced the signal. The order now
  fills at the close of the next session, in the training years and in the test years
  (``simulate(..., close_lag=1)``). Breakout buy-stops already rest for the next day.
- Double cost is the same path at twice the cost (old: a walk-forward chosen again at double
  cost). The deflated Sharpe is computed on the reported path (old: on the set chosen on all
  years). The years from 2024 are a separate held-out block.
- Idle cash (1 minus long weights) earns the T-bill and the Sharpe ratio is measured above it.
  The yearly choice of parameters uses that same excess return (fixed before the runs; the
  choice on the plain position return is kept in ``meta.json`` for comparison).
- Prices with the current corrections, NYSE sessions only.
- The liquidity floor, the size class of the short book and the spread model use dollars as traded
  at the time (``store.dollar_volume``), not the dividend-adjusted close x volume, which depends on
  dividends paid later.
- ``returns.csv`` carries no cost columns: the costs hold a commission per share, so next to the
  trade list they would give away share prices.

Simulations are cached under ``data/cache/corrections/work_stocks/``; the cache key holds a
digest of the simulator, the store reader and the correction file, so a change to any of them
runs them again.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import sys
import time
import warnings
from contextlib import contextmanager, nullcontext
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT), str(ROOT / "scripts")]

from quantdesk import evidence as ev  # noqa: E402
from quantdesk import store  # noqa: E402
from quantdesk import validation as va  # noqa: E402
from quantdesk.research import _expand, _grid  # noqa: E402
from quantdesk.strategies import qullamaggie as qm  # noqa: E402

OLD_DIR = ROOT / "history" / "snapshots" / "local-2026-12"
WORK = ROOT / "data" / "cache" / "corrections" / "work_stocks"
DEV_START = pd.Timestamp("2001-01-01")
DEV_END = pd.Timestamp("2023-12-31")
HOLDOUT_START = pd.Timestamp("2024-01-01")
SETTINGS = {"train_years": 3, "expanding": True}     # as research_qullamaggie.report
SIDS = {"qm_breakout": "breakout", "qm_episodic_pivot": "ep",
        "qm_parabolic_short": "parabolic_short"}
CLOSE_ENTRY = {"qm_episodic_pivot", "qm_parabolic_short"}     # filled at a close

TEXT = {
    "qm_breakout": {
        "name": "Buy strong stocks breaking out of a pause",
        "execution": "Buy orders just above the pause's high are placed after the close and can "
                     "fill the next day; the stop rests in the market.",
        "correction": "Liquidity filter no longer sees later dividends. Double cost and luck test "
                      "now use the reported path, 2024 on is shown apart, prices corrected.",
    },
    "qm_episodic_pivot": {
        "name": "Buy after a big price jump on heavy trading",
        "execution": "The signal is the jump day; the stock is bought at the close of the next "
                     "trading day, with the stop at the jump day's low.",
        "correction": "Bought at the signal's close; now a day later. Liquidity filter no longer "
                      "sees later dividends. Double cost, luck test, later years and prices fixed.",
    },
    "qm_parabolic_short": {
        "name": "Short a stock after a very steep rise",
        "execution": "The signal is the first down day after the rise; the stock is sold short at "
                     "the close of the next trading day, stop at the signal day's high.",
        "correction": "Sold at the signal's close; now a day later. Liquidity filter no longer "
                      "sees later dividends. Double cost, luck test, later years and prices fixed.",
    },
}
WITHHOLD = ("Commissions are charged per share, so on days with a single new position the daily "
            "return would give away the share price. The data licence does not allow that: only "
            "finished statistics are shown, no curve and no monthly table.")
HIDE_COSTS = ("The cost columns are left out: the costs hold a commission per share, so next to "
              "the trade list they would give away share prices.")
SURVIVORS = ("The data holds almost no delisted stocks, so results for buying are too good, above "
             "all before about 2019.")
CAVEATS = {
    "qm_breakout": [SURVIVORS, "Daily price bars only: the entry during the day is approximated.",
                    "Very few trades: a handful a year."],
    "qm_episodic_pivot": [SURVIVORS, "Daily price bars only; whether the stop is too wide, and "
                                     "the position size, are judged at the fill price."],
    "qm_parabolic_short": [
        "Whether shares could be borrowed, and at what fee, is unknown; 30% a year is assumed.",
        "The data holds almost no delisted stocks; which way that moves a short book is unknown.",
    ],
}


# ------------------------------------------------------------------------------------ data
@contextmanager
def stored_prices():
    """Stored numbers without corrections, as the old run read them."""
    read = store.read_daily_one
    store.read_daily_one = lambda *a, **k: read(*a, **{**k, "corrected": False})
    try:
        yield
    finally:
        store.read_daily_one = read


@contextmanager
def old_dollar_volume():
    """The former liquidity definition, adjusted close x volume (for the step table)."""
    new = store.dollar_volume
    store.dollar_volume = lambda close, close_raw, volume: close * volume
    try:
        yield
    finally:
        store.dollar_volume = new


FIELDS = ("open", "high", "low", "close", "volume", "close_raw")


def ever_eligible(df: pd.DataFrame, floor: tuple[float, float]) -> bool:
    """Could this stock pass the price and dollar-volume floor on any day? Same bad-bar rule and
    dollar volume as ``qm.base_features``, but deliberately looser (partial windows, 0.1% slack):
    it may only keep too many, never too few."""
    O, H, L, C, V, R = (df[f].astype("float32") for f in FIELDS)  # noqa: E741
    ok = (np.isfinite(O) & np.isfinite(H) & np.isfinite(L) & np.isfinite(C) & (L > 0) & (H >= L)
          & (V > 0) & (O <= H * 1.001) & (O >= L * 0.999) & (C <= H * 1.001) & (C >= L * 0.999))
    raw = R.where(np.isfinite(R), C)
    dv = store.dollar_volume(C.where(ok), raw, V.where(ok)).rolling(50, min_periods=1).mean()
    return bool((ok & (raw >= floor[0] * 0.999) & (dv >= floor[1] * 0.999)).any())


def load_panel(days: pd.DatetimeIndex | None = None, start: str = "2000-01-01",
               min_rows: int = 60, floor: tuple[float, float] | None = None) -> qm.Panel:
    """``qm.research_data`` with the same files, filters and column order, filled straight into
    single-precision arrays: the original builds three double-precision copies on the way and
    needs more than 5 GB. ``days``: keep only these sessions. ``floor`` = (min_price,
    min_dollar_volume): leave out stocks that can never pass it; they cannot signal, be ranked
    or be traded, so results do not change. Equality with the original is tested on a small
    store (tests/test_corrections_breakout.py)."""
    uni = store.read_universe()
    stocks = set(uni.loc[uni["type"] == "stock", "ticker"])
    cut = pd.Timestamp(start)
    kept, union = [], np.array([], dtype="datetime64[ns]")
    for t in store.list_daily():
        if t not in stocks and t not in ("SPY", "QQQ"):
            continue
        df = store.read_daily_one(t)
        df.index = pd.DatetimeIndex(df.index)
        df = df[df.index >= cut]
        if len(df) < min_rows:
            continue
        union = np.union1d(union, df.index.to_numpy().astype("datetime64[ns]"))
        own = df[df.index.day_of_week < 5]                # the rows the panel will hold
        if days is not None:
            own = own[own.index.isin(days)]
        if t not in stocks or floor is None or ever_eligible(own, floor):
            kept.append(t)
    idx = pd.DatetimeIndex(union)
    idx = idx[idx.day_of_week < 5]
    dropped = 0
    if days is not None:
        keep = idx.isin(days)
        idx, dropped = idx[keep], int((~keep).sum())
    trad = [t for t in kept if t in stocks]
    arr = {f: np.full((len(idx), len(trad)), np.nan, dtype=np.float32) for f in FIELDS}
    market = {}
    column = {t: j for j, t in enumerate(trad)}
    for t in kept:
        df = store.read_daily_one(t)
        df.index = pd.DatetimeIndex(df.index)
        df = df[df.index >= cut]
        if t in ("SPY", "QQQ"):
            market[t] = df["close"].reindex(idx).to_numpy(dtype=float)
        if t not in column:
            continue
        pos = idx.get_indexer(df.index)
        for f in FIELDS:
            arr[f][pos[pos >= 0], column[t]] = df[f].to_numpy(dtype=np.float32)[pos >= 0]
    raw = np.where(np.isfinite(arr["close_raw"]), arr["close_raw"], arr["close"])
    market = {m: market[m] for m in ("SPY", "QQQ") if m in market}
    out = qm.Panel(idx, trad, arr["open"], arr["high"], arr["low"], arr["close"], arr["volume"],
                   raw, market)
    out.info = {"n_tickers": len(trad), "start": str(idx[0].date()), "end": str(idx[-1].date()),
                "non_session_days_dropped": dropped}
    return out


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
    """Simulations on one data version, cached on disk. ``data``: ``old`` (stored prices, old
    dollar volume), ``new_olddv`` (corrected prices, old dollar volume) or ``new``."""

    def __init__(self, data: str, use_cache: bool = True):
        self.data, self.use_cache, self._panel, self._floor = data, use_cache, None, None
        src = [ROOT / "quantdesk" / "strategies" / "qullamaggie.py",
               ROOT / "quantdesk" / "store.py",
               ROOT / "config" / "price_corrections.yaml"]
        self.digest = code_digest(src)

    @contextmanager
    def reading(self):
        """The data definitions of this version, for loading and for simulating."""
        with stored_prices() if self.data == "old" else nullcontext():
            with nullcontext() if self.data == "new" else old_dollar_volume():
                yield

    def panel(self, floor: tuple[float, float]) -> qm.Panel:
        """One price panel at a time, holding only the stocks that can pass ``floor``."""
        if self._panel is None or floor != self._floor:
            t0 = time.time()
            self.close()
            with self.reading():
                days = None if self.data == "old" else ev.nyse_days()
                self._panel = load_panel(days, floor=floor)
            self._floor = floor
            print(f"  panel {self.data} floor {floor}: {self._panel.C.shape} in "
                  f"{time.time() - t0:.0f}s", flush=True)
        return self._panel

    def close(self):
        self._panel = None
        qm.clear_cache()

    def run(self, params: dict, close_lag: int, cost_mult: float = 1.0,
            lean: bool = False) -> dict:
        """``lean``: drop the derived feature arrays first (one-off variants, saves memory).
        On macOS set ``MallocLargeCache=0`` to keep the process near 5 GB."""
        key = json.dumps({"data": self.data, "p": params, "lag": close_lag, "m": cost_mult,
                          "code": self.digest, "n": len(store.list_daily())}, sort_keys=True,
                         default=str)
        f = WORK / f"{hashlib.blake2b(key.encode(), digest_size=12).hexdigest()}.pkl"
        if self.use_cache and f.exists():
            return pd.read_pickle(f)
        p = qm._p({**params, "cost_mult": cost_mult})
        panel = self.panel(floor_of(p))
        if lean:
            mine = qm._CACHE.get(panel, {})
            for k in [k for k in mine if k[0] not in ("prep", "elig")]:
                del mine[k]
        with warnings.catch_warnings(), self.reading():
            warnings.simplefilter("ignore", RuntimeWarning)
            sim = qm.simulate(panel, p, close_lag=close_lag)
        res = pack(sim, panel)
        WORK.mkdir(parents=True, exist_ok=True)
        pd.to_pickle(res, f)
        return res


def floor_of(p: dict) -> tuple[float, float]:
    return float(p["min_price"]), float(p["min_dollar_volume"])


def reveals(sim: dict, index: pd.DatetimeIndex, cols: list[str]) -> pd.Series:
    """Per day the stock that makes up at least 90% of what the book holds or trades that day."""
    held: list[dict] = [{} for _ in range(len(index))]
    for t, a in sim["weights"].items():          # held from the close of t through t+1
        if t + 1 < len(index):
            for j, w in a:
                held[t + 1][int(j)] = abs(float(w))
    for q in [*sim["trades"], *sim["open"]]:     # entered (and maybe left) during the day
        d = held[q["entry"]]
        d[q["j"]] = max(d.get(q["j"], 0.0), abs(float(q["w0"])))
    out = []
    for d in held:
        tot = sum(d.values())
        j, w = max(d.items(), key=lambda x: x[1]) if d else (0, 0.0)
        out.append(cols[j] if tot > 1e-9 and w >= ev.DOMINANT * tot else "")
    return pd.Series(out, index)


def pack(sim: dict, panel: qm.Panel) -> dict:
    ix = panel.index
    ret = pd.Series(sim["returns"], ix)
    cost = pd.Series(sim["costs"], ix)
    gl, gs = pd.Series(sim["gross_long"], ix), pd.Series(sim["gross_short"], ix)
    held = lambda x: x.shift(1).fillna(0.0)  # noqa: E731  end-of-day -> held during the next day
    path = ev.BookPath(gross=ret + cost, cost=cost.clip(lower=0.0), long=held(gl),
                       exposure=held(gl + gs), n_pos=held(pd.Series(sim["npos"], ix)),
                       reveals=reveals(sim, ix, panel.cols))
    return {"path": path, "ret": ret, "end_gross": gl + gs, "trades": qm.trade_rows(sim, panel),
            "stats": sim["stats"]}


# ------------------------------------------------------------------------------ walk-forward
def config(sid: str) -> dict:
    cfg = yaml.safe_load((ROOT / "config" / "strategies.yaml").read_text())
    s = {x["id"]: x for x in cfg["strategies"]}[sid]
    grid = s["local_research"]["grid"]
    design = pd.read_csv(OLD_DIR / sid / "design_trials.csv").drop_duplicates("over")
    variants = [json.loads(x) for x in design["over"]]
    old = json.loads((OLD_DIR / sid / "summary.json").read_text())
    chosen = json.loads((OLD_DIR / sid / "validation.json").read_text())["chosen"]
    combos = _grid(grid)
    return {"params": dict(s["params"]), "grid": grid, "combos": combos, "variants": variants,
            "n_trials": old["n_trials"], "old": old, "chosen": chosen,
            "universe": old["universe"]}


def combo_runs(lab: Lab, cfg: dict, close_lag: int, cost_mult: float = 1.0) -> dict:
    return {va.combo_key(c): lab.run({**cfg["params"], **_expand(c)}, close_lag, cost_mult)
            for c in cfg["combos"]}


def plain(res: dict) -> pd.Series:
    """What the old run used: the simulator's net return (idle cash earns nothing)."""
    return res["ret"]


def excess(res: dict) -> pd.Series:
    return res["path"].ret() - ev.tbill(res["path"].index)


def walk(runs: dict, cfg: dict, series) -> va.WalkForward:
    m = pd.DataFrame({k: series(r) for k, r in runs.items()}).loc[DEV_START:]
    g = pd.DataFrame({k: r["end_gross"] for k, r in runs.items()})
    st = va.load_settings(ROOT / "config" / "strategies.yaml")
    return va.walk_forward(m, cfg["combos"], grid=cfg["grid"],
                           train_years=SETTINGS["train_years"],
                           expanding=SETTINGS["expanding"],
                           switch_cost_bps=st["switch_cost_bps"], gross=g)


def stitch(runs: dict, wf: va.WalkForward) -> tuple[ev.BookPath, list]:
    """Test windows with the fold's parameters, the switch charge of ``walk_forward`` as cost,
    and the trades entered in each window by that window's parameters."""
    bps = va.load_settings(ROOT / "config" / "strategies.yaml")["switch_cost_bps"]
    parts, switch, trades, prev = [], [], [], None
    for f in wf.folds.itertuples():
        key = va.combo_key(f.params)
        parts.append(runs[key]["path"].loc(f.test_start, f.test_end))
        cost = 0.0
        if f.switched:
            gp, gk = runs[prev]["end_gross"], runs[key]["end_gross"]
            lo = gk.index.get_loc(f.test_start)
            cost = bps / 2 / 1e4 * (gp.iloc[lo - 1] + gk.iloc[lo])
        switch.append(cost)
        a, b = str(f.test_start.date()), str(f.test_end.date())
        trades += [t for t in runs[key]["trades"] if a <= t["entry"] <= b]
        prev = key
    return ev.concat(parts, switch), trades


def dev_part(x: pd.Series) -> pd.Series:
    return x.loc[x.index <= DEV_END]


def hold_part(x: pd.Series) -> pd.Series:
    return x.loc[x.index >= HOLDOUT_START]


def old_figures(lab: Lab, cfg: dict, close_lag: int, again: bool = False) -> dict:
    """Old convention: plain return; ``again``: also the walk-forward chosen again at double cost
    (how the old record computed its double-cost figure)."""
    r1 = combo_runs(lab, cfg, close_lag)
    wf1 = walk(r1, cfg, plain)
    wf2 = walk(combo_runs(lab, cfg, close_lag, 2.0), cfg, plain) if again else None
    path, _ = stitch(r1, wf1)
    check = path.gross - path.cost
    assert np.allclose(check, wf1.returns, atol=1e-12)
    return {"point": va.annual_sharpe(dev_part(wf1.returns)),
            "double_cost_chosen_again": va.annual_sharpe(dev_part(wf2.returns)) if again
            else None,
            "double_cost_same_path": va.annual_sharpe(dev_part(path.gross - 2 * path.cost)),
            "holdout": va.annual_sharpe(hold_part(wf1.returns)),
            "params_by_fold": [f for f in wf1.folds["params"]]}


# ----------------------------------------------------------------------------------- record
def figures(path: ev.BookPath) -> dict:
    x, x2 = path.ret() - ev.tbill(path.index), path.ret(2.0) - ev.tbill(path.index)
    return {"excess": va.annual_sharpe(dev_part(x)), "excess_double_cost":
            va.annual_sharpe(dev_part(x2)), "total": va.annual_sharpe(dev_part(path.ret())),
            "excess_holdout": va.annual_sharpe(hold_part(x)),
            "positions_only": va.annual_sharpe(dev_part(path.gross - path.cost))}


def trade_table(trades: list, last: str) -> pd.DataFrame:
    rows = [{"symbol": t["ticker"], "side": "long" if t["side"] > 0 else "short",
             "entry_date": t["entry"], "exit_date": t["exit"] or last, "days": t["days"],
             "ret": t["ret"], "r_multiple": t["r_mult"], "exit_reason": t["reason"],
             "setup": t["setup"]} for t in trades]
    return pd.DataFrame(sorted(rows, key=lambda r: (r["entry_date"], r["symbol"])))


def trade_summary(trades: list) -> dict:
    out = {}
    for tag, part in (("2004-2023", [t for t in trades if t["entry"] < "2024"]),
                      ("2024 on", [t for t in trades if t["entry"] >= "2024"])):
        r = np.array([t["r_mult"] for t in part])
        out[tag] = {"trades": len(part), "expectancy_r": float(r.mean()) if len(r) else None,
                    "expectancy_r_gross": float(np.mean([t["r_gross"] for t in part]))
                    if part else None, "win_rate": float((r > 0).mean()) if len(r) else None}
    return out


def fill_lag(sid: str) -> int:
    return 1 if sid in CLOSE_ENTRY else 0      # lag of the close fill; stop orders rest anyway


def old_steps(sid: str, old: Lab) -> dict:
    """The published figures again (old data and timing), then the old data one day later."""
    cfg = config(sid)
    print(f"== {sid}: old data", flush=True)
    rep, pub = old_figures(old, cfg, 0, again=True), cfg["old"]
    if abs(rep["point"] - pub["point"]) > 0.01 or \
            abs(rep["double_cost_chosen_again"] - pub["double_cost"]) > 0.01:
        print(f"WARNING {sid}: old figures not reproduced: {rep['point']} vs {pub['point']}")
    print(f"  reproduced {rep['point']:+.4f} (published {pub['point']:+.4f}), double cost "
          f"{rep['double_cost_chosen_again']:+.4f} ({pub['double_cost']:+.4f})", flush=True)
    lag = fill_lag(sid)
    return {"reproduced": rep, "old_lag1": old_figures(old, cfg, lag) if lag else rep}


def run(sid: str, new: Lab, steps: dict, out: Path | None, log: bool) -> dict:
    """``steps``: the figures of ``old_steps`` plus ``corrected_data`` (old dollar volume)."""
    cfg = config(sid)
    lag = fill_lag(sid)
    rep, pub = steps["reproduced"], cfg["old"]
    print(f"== {sid}: corrected data", flush=True)
    runs = combo_runs(new, cfg, lag)
    steps["dollar_volume"] = old_figures(new, cfg, lag)
    wf = walk(runs, cfg, excess)
    path, trades = stitch(runs, wf)
    wf_plain = walk(runs, cfg, plain)
    path_plain, _ = stitch(runs, wf_plain)

    ix = path.index
    head_end = ix[ix <= DEV_END][-1]
    holdout = pd.Series((ix >= HOLDOUT_START).astype(int), ix)
    oos = pd.Series(1, ix)

    def metric(res: dict) -> float:
        p = res["path"].loc(ix[0], head_end)
        return va.annual_sharpe(p.ret() - ev.tbill(p.index))

    trials = [{"params": c, "sharpe": metric(runs[va.combo_key(c)])} for c in cfg["combos"]]
    skipped = []
    for over in sorted(cfg["variants"], key=lambda o: floor_of(qm._p(o))):
        unknown = set(over) - set(qm.DEFAULTS) - {"mode", "costs"}
        if unknown:           # settings of the first-pass definition that no longer exist
            skipped.append(over)
            continue
        trials.append({"params": {"design_variant": over},      # "both" holds gap buys too
                       "sharpe": metric(new.run(over, 1, lean=True))})
    frozen = new.run({**cfg["params"], **cfg["chosen"]}, lag)

    upper, same_close = None, None
    if lag:
        r0 = combo_runs(new, cfg, 0)
        path0, _ = stitch(r0, walk(r0, cfg, excess))
        same_close = figures(path0)
        upper = {"point": same_close["excess"], "metric": "sharpe", "basis": "excess",
                 "holdout": same_close["excess_holdout"],
                 "label": "same-close fill, cannot be traded"}

    bench = ev.benchmark("SPY")
    periods = {tag: ev.block(path.loc(a, b), "sharpe", bench, "SPY")
               for tag, (a, b) in {"2010-2023": ("2010-01-01", DEV_END),
                                   "2019-2023": ("2019-01-01", DEV_END)}.items()}
    fig = figures(path)
    table = [
        {"step": "old published", "sharpe": pub["point"], "double_cost": pub["double_cost"],
         "holdout": None},
        {"step": "reproduced with old data", "sharpe": rep["point"],
         "double_cost": rep["double_cost_chosen_again"], "holdout": rep["holdout"]},
        {"step": "old convention, filled one day later" if lag else
         "old convention, same timing", "sharpe": steps["old_lag1"]["point"],
         "double_cost": steps["old_lag1"]["double_cost_same_path"],
         "holdout": steps["old_lag1"]["holdout"]},
        {"step": "corrected data", "sharpe": steps["corrected_data"]["point"],
         "double_cost": steps["corrected_data"]["double_cost_same_path"],
         "holdout": steps["corrected_data"]["holdout"]},
        {"step": "liquidity filter without later dividends",
         "sharpe": steps["dollar_volume"]["point"],
         "double_cost": steps["dollar_volume"]["double_cost_same_path"],
         "holdout": steps["dollar_volume"]["holdout"]},
        {"step": "cash earns T-bills, Sharpe above T-bills (final)", "sharpe": fig["excess"],
         "double_cost": fig["excess_double_cost"], "holdout": fig["excess_holdout"]},
    ]
    compare = {
        "steps": table, "periods": periods, "trades": trade_summary(trades),
        "settings_chosen_on_all_years_to_2023_old": {
            "params": cfg["chosen"], **figures(frozen["path"].loc(ix[0], ix[-1])),
            **trade_summary([t for t in frozen["trades"] if t["entry"] >= str(ix[0].date())])},
        "same_close_same_data": same_close,
        "choice_on_plain_position_return": {**figures(path_plain),
                                            "params_by_fold": list(wf_plain.folds["params"])},
        "design_variants_not_rerunnable": skipped,
        "simulator_stats_all_years": frozen["stats"],
    }
    folds = [{"train": [str(f.train_start.date()), str(f.train_end.date())],
              "test": [str(f.test_start.date()), str(f.test_end.date())], "params": f.params,
              "train_metric": f.train_sharpe, "test_metric": f.test_sharpe, "metric": "sharpe"}
             for f in wf.folds.itertuples()]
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
    sensitivity = {"metric": "sharpe", "period": [str(ix[0].date()), str(head_end.date())],
                   "axes": cfg["grid"], "rows": rows, "chosen": wf.folds["params"].iloc[-1],
                   "n_trials_total": cfg["n_trials"]}
    spec = ev.Spec(
        id=sid, name=TEXT[sid]["name"], family="qullamaggie", universe=cfg["universe"],
        metric="sharpe", benchmark=None, selection="walk_forward",
        out_of_sample="Settings were re-chosen every year from earlier years only. The rules and "
                      "the list of settings were drawn up after looking at 2001-2023, and the "
                      "years from 2024 had been looked at before this rerun.",
        execution=TEXT[sid]["execution"], n_trials=cfg["n_trials"],
        correction=TEXT[sid]["correction"],
        command=f"python scripts/corrections/breakout.py {sid}", caveats=CAVEATS[sid],
        known_biases=list(qm.KNOWN_BIASES), hide_costs=HIDE_COSTS,
        withhold_daily=WITHHOLD if sid == "qm_parabolic_short" else None)
    summary = ev.write(
        spec, path, oos=oos, holdout=holdout, trials=trials, upper_bound=upper,
        trades=trade_table(trades, str(ix[-1].date())), sensitivity=sensitivity, folds=folds,
        compare=compare, out=out, log=log,
        meta={"trades_scope": "trades of the reported path: entries in each test year with "
                              "that year's settings",
              "trials_note": f"{len(skipped)} of the old design variants belong to a removed "
                             "definition of the pause and cannot be run again; the old count of "
                             f"{cfg['n_trials']} is kept."})
    if log:                                  # everything else computed here, for the register
        extra = [({"step": r["step"]}, "2004-2023", r["sharpe"]) for r in table[1:-1]]
        extra += [({"step": r["step"]}, "holdout (read before)", r["holdout"])
                  for r in table[1:-1]]
        extra += [({"part": "headline path"}, k, v["point"]) for k, v in periods.items()]
        kept = compare["settings_chosen_on_all_years_to_2023_old"]
        for name, fig_x in (("old chosen settings", kept),
                            ("choice on plain position return",
                             compare["choice_on_plain_position_return"])):
            extra += [({"compare": name}, "2004-2023", fig_x["excess"]),
                      ({"compare": name}, "holdout (read before)", fig_x["excess_holdout"])]
        ev.register([{"candidate": sid, "params": p, "period": per, "result_sharpe": x,
                      "note": "[sharpe] comparison, not a new setting"} for p, per, x in extra])
    for row in table:
        print(f"  {row['step']:<48} {row['sharpe']:+.3f}  double {row['double_cost']:+.3f}  "
              f"holdout {row['holdout'] if row['holdout'] is None else round(row['holdout'], 3)}")
    print(f"  {sid}: {summary['point']:+.3f} [{summary['lo']:+.3f}, {summary['hi']:+.3f}] double "
          f"{summary['double_cost']:+.3f} holdout {summary['holdout']['point']:+.3f} total "
          f"{summary['total_sharpe']:+.3f} DSR {summary['deflated_sharpe']:.3f} same-close "
          f"{None if upper is None else round(upper['point'], 3)} {summary['verdict']} daily "
          f"file {summary['daily_file']}", flush=True)
    return summary


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    ap.add_argument("ids", nargs="*", help=f"of {list(SIDS)}; default all")
    ap.add_argument("--dry", type=Path, help="write here and register nothing")
    ap.add_argument("--no-cache", action="store_true")
    args = ap.parse_args(argv)
    if bad := set(args.ids) - set(SIDS):
        ap.error(f"unknown ids {sorted(bad)}")
    old, mid, new = (Lab(d, not args.no_cache) for d in ("old", "new_olddv", "new"))
    qm._LRU.update({"elig": 1, "rank": 1, "pivot": 1})    # keep memory below 5 GB
    ids = args.ids or list(SIDS)
    steps = {sid: old_steps(sid, old) for sid in ids}
    old.close()                                 # one price panel in memory at a time
    for sid in ids:
        print(f"== {sid}: corrected data, old liquidity filter", flush=True)
        steps[sid]["corrected_data"] = old_figures(mid, config(sid), fill_lag(sid))
    mid.close()
    for sid in ids:
        run(sid, new, steps[sid], args.dry, log=args.dry is None)
        qm.clear_cache()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
