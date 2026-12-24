"""One yardstick for every research record: conventions, statistics, verdict, disclosure.

Used by ``scripts/corrections/`` (22 Dec 2026) and by later research. A strategy hands over a
:class:`BookPath` (what its positions earned before cost and interest, its costs, its exposure);
everything a record reports is computed here from that single path, so the headline, the
double-cost figure, the cost table and the deflated Sharpe always describe the same series.

Conventions (docs/RESULTS.md, "One convention for all records"):

- Idle cash earns the 3-month T-bill. Idle = 1 - long weights. The proceeds of short sales earn
  nothing. Long weights above 1 are financed at the T-bill rate plus 2.5% a year.
- ``ret = gross + interest - cost``, ``ret_2x = ret - cost``, ``ret_gross = ret + cost``.
- A Sharpe ratio is measured on the return in EXCESS of the T-bill (``summary.sharpe_basis`` =
  ``excess``); the total-return Sharpe is reported beside it (``total_sharpe``). An information
  ratio is the Sharpe of ``ret`` minus the benchmark's return.
- Days are NYSE sessions (Xetra sessions for DAX rules).
"""

from __future__ import annotations

import csv
import fcntl
import json
import math
from dataclasses import dataclass, field
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

from . import report, store, tearsheet
from . import validation as va

ROOT = Path(__file__).resolve().parents[1]
RUN = "local-2026-12-22"
RUN_DATE = "2026-12-22"
SNAP = ROOT / "history" / "snapshots"
CACHE = ROOT / "data" / "cache" / "corrections"
REGISTRY = ROOT / "docs" / "research" / "next-level" / "registry.csv"
AUDIT_VERDICTS = ROOT / "config" / "audit_verdicts.yaml"
TD = 252
N_BOOT = 2000
FINANCING_SPREAD = 0.025          # Alpaca margin rate, PROTOCOL.md amendment A1
COST_MULTS = (0.0, 0.5, 1.0, 2.0, 4.0, 8.0)
SELECTIONS = ("walk_forward", "fixed_rule", "frozen_in_sample")
CASH_CONVENTION = (
    "Idle cash earns the 3-month T-bill rate (FRED DTB3, known at the previous close); idle = 1 "
    "minus long weights, short-sale proceeds earn nothing, long weights above 1 pay the T-bill "
    "rate plus 2.5% a year. The Sharpe ratio is measured in excess of the T-bill."
)
# single-instrument disclosure limits (public repo, docs/RESULTS.md)
MAX_SHARE, MAX_RUN, DOMINANT = 0.10, 21, 0.90


# ------------------------------------------------------------------------------ market data
@lru_cache(maxsize=2)
def _spy_days(root: str) -> pd.DatetimeIndex:
    return store.trading_days()


def nyse_days(start=None, end=None) -> pd.DatetimeIndex:
    d = _spy_days(str(store.root()))
    if start is not None:
        d = d[d >= pd.Timestamp(start)]
    return d if end is None else d[d <= pd.Timestamp(end)]


def tbill(index: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return (rate known at the previous close, actual days / 360)."""
    from .strategies.momentum_rotation import tbill_daily

    ix = pd.DatetimeIndex(index)
    pre = pd.DatetimeIndex([ix[0] - pd.offsets.BDay(1)])  # so that the first day has a rate too
    return tbill_daily(store.read_rates(), pre.append(ix)).iloc[1:]


@lru_cache(maxsize=8)
def benchmark(symbol: str) -> pd.Series:
    c = store.read_daily([symbol], fields=("close",))["close"][symbol].dropna()
    return c.pct_change(fill_method=None).dropna()


def to_nyse(r: pd.Series) -> pd.Series:
    """Compound returns booked on days without an NYSE session into the next session."""
    cal = nyse_days()
    i = cal.searchsorted(r.index)
    ok = i < len(cal)
    return (1 + r[ok]).groupby(cal[i[ok]]).prod() - 1


# ------------------------------------------------------------------------------------ path
@dataclass
class BookPath:
    """Daily path of one book on one index. ``gross``: P&L of the positions before cost and
    before any interest; ``cost``: trading cost at the base level (>= 0); ``long``: sum of the
    positive weights held DURING the day (0 for a book that is flat overnight); ``exposure``:
    sum of absolute weights held; ``reveals``: per day the instrument that makes up at least
    90% of the exposure (else ""), see :func:`dominant`."""

    gross: pd.Series
    cost: pd.Series
    long: pd.Series
    exposure: pd.Series
    n_pos: pd.Series
    reveals: pd.Series | None = None

    def __post_init__(self):
        ix = self.gross.index
        for k in ("cost", "long", "exposure", "n_pos"):
            v = getattr(self, k).reindex(ix)
            if v.isna().any():
                raise ValueError(f"BookPath.{k}: {int(v.isna().sum())} days missing")
            setattr(self, k, v.astype(float))
        if self.gross.isna().any():
            raise ValueError("BookPath.gross has NaN")
        if (self.cost < -1e-12).any():
            raise ValueError("BookPath.cost must be >= 0")
        if self.reveals is not None:
            self.reveals = self.reveals.reindex(ix).fillna("")

    @classmethod
    def from_weights(cls, held: pd.DataFrame, gross: pd.Series, cost: pd.Series) -> BookPath:
        """``held``: weights held during each day (already shifted), index = days."""
        h = held.reindex(gross.index).fillna(0.0)
        a = h.abs()
        return cls(gross, cost, h.clip(lower=0).sum(axis=1), a.sum(axis=1),
                   (a > 1e-9).sum(axis=1), dominant(h))

    @property
    def index(self) -> pd.DatetimeIndex:
        return self.gross.index

    def loc(self, a=None, b=None) -> BookPath:
        s = slice(a, b)
        return BookPath(self.gross.loc[s], self.cost.loc[s], self.long.loc[s],
                        self.exposure.loc[s], self.n_pos.loc[s],
                        None if self.reveals is None else self.reveals.loc[s])

    def interest(self) -> pd.Series:
        rf = tbill(self.index)
        idle = 1.0 - self.long
        days = pd.Series(self.index, index=self.index).diff().dt.days.fillna(1.0)
        return idle * rf + idle.clip(upper=0.0) * FINANCING_SPREAD * days / 360.0

    def ret(self, mult: float = 1.0) -> pd.Series:
        return self.gross + self.interest() - mult * self.cost


def concat(parts: list[BookPath], switch_cost: list[float] | None = None) -> BookPath:
    """Join consecutive pieces (walk-forward folds, frozen holdout). ``switch_cost[i]`` (decimal,
    base cost level) is charged on the first day of piece i when the parameters changed."""
    cost = []
    for i, p in enumerate(parts):
        c = p.cost.copy()
        if switch_cost and switch_cost[i]:
            c.iloc[0] += switch_cost[i]
        cost.append(c)

    def cat(k):
        return pd.concat([getattr(p, k) for p in parts])

    rev = None if any(p.reveals is None for p in parts) else cat("reveals")
    out = BookPath(cat("gross"), pd.concat(cost), cat("long"), cat("exposure"), cat("n_pos"), rev)
    if not out.index.is_monotonic_increasing or out.index.has_duplicates:
        raise ValueError("pieces overlap or are out of order")
    return out


def dominant(held: pd.DataFrame) -> pd.Series:
    """Per day the instrument with at least 90% of the gross exposure, else ''. On such a day the
    book's return is that instrument's return up to a known factor."""
    a = held.abs()
    tot = a.sum(axis=1)
    top, name = a.max(axis=1), a.idxmax(axis=1)
    hit = (tot > 1e-9) & (top >= DOMINANT * tot)
    return name.where(hit, "").astype(str)


def disclosure(path: BookPath) -> dict:
    """Could a single instrument's prices be rebuilt from the daily file? Share of days and
    longest run of consecutive days on which one instrument dominates."""
    if path.reveals is None:
        return {"checked": False, "publish_daily": True}
    v = path.reveals.to_numpy()
    names = [n for n in pd.unique(v) if n]
    worst = max(names, key=lambda n: (v == n).mean(), default=None)
    share = float((v == worst).mean()) if worst else 0.0
    run = best = 0
    prev = ""
    for x in v:
        run = run + 1 if x and x == prev else (1 if x else 0)
        best, prev = max(best, run), x
    return {"checked": True, "instrument_most_days": worst, "share_of_days": share,
            "longest_run_days": int(best),
            "publish_daily": bool(share < MAX_SHARE and best < MAX_RUN),
            "rule": f"no daily file when one instrument is at least {DOMINANT:.0%} of the exposure "
                    f"on {MAX_SHARE:.0%} of the days or on {MAX_RUN} days in a row"}


# ------------------------------------------------------------------------------ statistics
def nw_alpha(y: pd.Series, x: pd.Series) -> dict:
    """Annualised alpha of excess returns ``y`` on excess benchmark returns ``x``, Newey-West t."""
    d = pd.concat([y, x], axis=1).dropna().to_numpy(dtype=float)
    n = len(d)
    if n < 60 or d[:, 1].std() == 0 or d[:, 0].std() == 0:
        return {"alpha_ann": None, "alpha_t": None, "beta": None, "r2": None}
    X = np.column_stack([np.ones(n), d[:, 1]])
    XtXi = np.linalg.inv(X.T @ X)
    b = XtXi @ X.T @ d[:, 0]
    e = d[:, 0] - X @ b
    u = X * e[:, None]
    S = u.T @ u
    for k in range(1, int(4 * (n / 100) ** (2 / 9)) + 1):
        g = u[k:].T @ u[:-k]
        S += (1 - k / (int(4 * (n / 100) ** (2 / 9)) + 1)) * (g + g.T)
    V = XtXi @ S @ XtXi
    return {"alpha_ann": float(b[0] * TD), "alpha_t": float(b[0] / math.sqrt(V[0, 0])),
            "beta": float(b[1]), "r2": float(1 - e.var() / d[:, 0].var())}


def series_for(metric: str, ret: pd.Series, rf: pd.Series, bench: pd.Series | None) -> pd.Series:
    """The series whose Sharpe ratio is the headline."""
    if metric == "information_ratio":
        return ret - bench.reindex(ret.index).fillna(0.0)
    return ret - rf.reindex(ret.index)


def block(path: BookPath, metric: str, bench: pd.Series, bench_id: str) -> dict:
    """All statistics of one window."""
    r, r2, rf = path.ret(), path.ret(2.0), tbill(path.index)
    b = tearsheet.align_benchmark(bench, r.index)
    main = va.sharpe_ci(series_for(metric, r, rf, b), n_boot=N_BOOT, seed=0)
    ex = va.sharpe_ci(r - rf, n_boot=N_BOOT, seed=0)
    out = {
        "start": str(r.index[0].date()), "end": str(r.index[-1].date()), "n_days": len(r),
        "point": main["sharpe"], "lo": main["lo"], "hi": main["hi"],
        "double_cost": va.annual_sharpe(series_for(metric, r2, rf, b)),
        "excess_sharpe": ex["sharpe"], "excess_lo": ex["lo"], "excess_hi": ex["hi"],
        "total_sharpe": va.annual_sharpe(r),
        "information_ratio": va.annual_sharpe(r - b),
        "cagr": tearsheet.cagr(r), "vol_ann": float(r.std() * math.sqrt(TD)),
        "max_drawdown": float(tearsheet.drawdown_series(r).min()),
        "avg_exposure": float(path.exposure.mean()),
        "cost_per_year": float(path.cost.mean() * TD),
        "interest_per_year": float(path.interest().mean() * TD),
        "benchmark": bench_id, "benchmark_excess_sharpe": va.annual_sharpe(b - rf),
        "benchmark_cagr": tearsheet.cagr(b),
        **nw_alpha(r - rf, b - rf),
    }
    return out


def verdict(h: dict, metric: str, *, dsr: float | None, holdout: dict | None, tradable: bool,
            selection: str, has_benchmark: bool, base: dict | None = None) -> tuple[str, str]:
    """One mechanical rule for all records (fixed 22 Dec 2026 before the reruns).

    ``base`` (tests of a change to another strategy, e.g. the VIX overlays): ``diff``, ``diff_lo``,
    the Sharpe ratio minus that of the unchanged strategy on the same days. Added after the first
    rerun, when an overlay without any gain over its base came out as "pass": the pre-registered
    criteria (config/research/vix.yaml, acceptance) always compared with the base, the first
    version of this function had left that out. It can only lower a verdict."""
    a, t = h.get("alpha_ann"), h.get("alpha_t")
    if h["point"] is None or h["point"] <= 0:
        if metric == "information_ratio" and (h["excess_sharpe"] or 0) > 0:
            return "lags_benchmark", "It did worse than its benchmark after costs."
        return "loses", "It earned less than T-bills after costs."
    if base is not None and base["diff"] <= 0:
        return "lags_benchmark", "It did worse than the same strategy without this change."
    if base is not None and base["diff_lo"] <= 0:
        return "no_edge", ("No better than the same strategy without this change: the difference "
                           "is within what luck explains.")
    if has_benchmark and (a or 0) <= 0:
        return "lags_benchmark", "Nothing is left once its share of the market's return is removed."
    if (h["lo"] or 0) <= 0:
        return "no_edge", "Positive, but the 95% range includes zero: luck explains it as well."
    fails = []
    if (h["double_cost"] or 0) <= 0:
        fails.append("it does not survive double cost")
    if (dsr or 0) < 0.95:
        fails.append("the deflated Sharpe is below 0.95")
    if (t or 0) < 2:
        fails.append("its return beyond the market is not significant (t below 2)")
    if holdout is not None and (holdout.get("point") or 0) <= 0:
        fails.append("the later years do not confirm it")
    if not tradable:
        fails.append("it cannot be traded as tested")
    if selection == "frozen_in_sample":
        fails.append("its parameters were chosen on the same years")
    if fails:
        return "inconclusive", "The 95% range is above zero, but " + ", and ".join(fails) + "."
    return "pass", "Every check is met."


# -------------------------------------------------------------------------------- registry
def register(rows: list[dict]) -> int:
    """Append rows to the trial register: ``candidate, params, period, result_sharpe, note`` and
    optional ``dataset, hypothesis_id``. Safe with several writers; equal rows are skipped."""
    n = 0
    with REGISTRY.open("a+", newline="") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        f.seek(0)
        seen = {tuple(r[1:]) for r in csv.reader(f)}
        w = csv.writer(f, lineterminator="\n")
        now = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        for r in rows:
            p = r["params"] if isinstance(r["params"], str) else json.dumps(
                r["params"], sort_keys=True, default=str)
            s = r.get("result_sharpe")
            row = ["2B", r["candidate"], r.get("hypothesis_id", "correction"), p,
                   r.get("dataset", "local store (Yahoo daily, corrected)"), r["period"],
                   "correction", "" if s is None else f"{float(s):.4f}", r.get("note", "")]
            if tuple(row) not in seen:
                f.seek(0, 2)
                w.writerow([now, *row])
                seen.add(tuple(row))
                n += 1
    return n


# ----------------------------------------------------------------------------- the record
def previous(sid: str) -> dict | None:
    """The newest record of ``sid`` from an earlier run: run, metric, point, summary."""
    best = None
    for p in SNAP.glob(f"*/{sid}/summary.json"):
        run = p.parent.parent.name
        if run == RUN:
            continue
        s = json.loads(p.read_text())
        key = (str(s.get("run_date", ""))[:10], run)
        if best is None or key > best[0]:
            best = (key, run, s)
    return None if best is None else {"run": best[1], "summary": best[2]}


@lru_cache(maxsize=1)
def _audit_file() -> dict:
    return yaml.safe_load(AUDIT_VERDICTS.read_text())


def audit_verdict(sid: str) -> dict:
    cfg = _audit_file()
    v = cfg["overlays"] if "__ov_" in sid else cfg["strategies"].get(sid)
    if v is None:
        raise ValueError(f"{sid} has no entry in {AUDIT_VERDICTS.name}")
    return dict(v)


@dataclass
class Spec:
    """What the author of a record states in words; numbers come from the path."""

    id: str
    name: str
    family: str
    universe: str
    metric: str                      # sharpe | information_ratio
    benchmark: str | None            # SPY | QQQ | None (then SPY is only a reference)
    selection: str                   # walk_forward | fixed_rule | frozen_in_sample
    out_of_sample: str               # one plain sentence: what "unseen" means here
    execution: str                   # one plain sentence: when it decides, at what price it fills
    n_trials: int
    correction: str                  # one plain sentence: what was wrong and what changed
    command: str
    lag: int = 1
    tradable: bool = True
    not_tradable_reason: str | None = None
    parent: str | None = None
    stage: str = "research"
    caveats: list[str] = field(default_factory=list)
    known_biases: list[str] = field(default_factory=list)
    data_source: str = "Local store: Yahoo daily bars (adjusted, corrected), T-bill rate FRED DTB3"
    base: dict | None = None         # change to another strategy: {"id", "diff", "diff_lo", ...}
    hide_costs: str | None = None    # why ret_2x and ret_gross are left out of returns.csv
    withhold_daily: str | None = None  # why no daily file may be published (shown on the site)
    holdout_reads: int = 2           # times the holdout was read including this run


def write(spec: Spec, path: BookPath, *, oos: pd.Series, holdout: pd.Series, trials: list[dict],
          upper_bound: dict | None = None, bench_ew: pd.Series | None = None,
          trades: pd.DataFrame | None = None, sensitivity: dict | None = None,
          folds: list | None = None, meta: dict | None = None, out: Path | None = None,
          compare: dict | None = None, log: bool = True) -> dict:
    """Compute every number of the record from ``path`` and write it.

    ``oos`` / ``holdout``: 0/1 flags per day. The headline window is oos = 1 and holdout = 0; when
    no such day exists (frozen parameters) all days with holdout = 0 are used and the record says
    that they are in sample. ``trials``: ``[{"params": {...}, "sharpe": x}]``, the headline
    metric of every configuration looked at, measured on the headline window at the same lag.
    ``upper_bound``: ``{"point": x, "label": ...}`` the untradable same-close figure.
    ``compare``: extra results for ``meta.json`` (never shown as a headline).
    """
    if spec.selection not in SELECTIONS:
        raise ValueError(f"selection must be one of {SELECTIONS}")
    if spec.lag == 0 and spec.tradable and "15:40" not in spec.execution:
        raise ValueError("a lag-0 path is only tradable with a price seen before 15:40 ET")
    oos = oos.reindex(path.index).astype(int)
    holdout = holdout.reindex(path.index).astype(int)
    head = (oos == 1) & (holdout == 0)
    in_sample = not head.any()
    if in_sample:
        head = holdout == 0
    if in_sample != (spec.selection == "frozen_in_sample"):
        raise ValueError(f"{spec.id}: selection {spec.selection!r} contradicts the oos flags")

    def window(m):
        d = path.index[m.to_numpy()]
        w = path.loc(d[0], d[-1])
        if len(w.index) != int(m.sum()):
            raise ValueError("a window must be contiguous")
        return w

    bid = spec.benchmark or "SPY"
    bench = benchmark(bid)
    wh = window(head)
    h = block(wh, spec.metric, bench, bid)
    hs = series_for(spec.metric, wh.ret(), tbill(wh.index),
                    tearsheet.align_benchmark(bench, wh.index))
    sh = [t["sharpe"] for t in trials if t.get("sharpe") is not None]
    # A handful of near-identical settings have almost the same Sharpe; their spread says nothing
    # about the luck in ``n_trials`` attempts. So the spread is never taken below that of Sharpe
    # estimates without any skill (1 / T per day): the lower of the two figures counts.
    dsr_own = va.deflated_sharpe(hs, sh, n_trials=spec.n_trials) if len(sh) > 1 else None
    dsr_null = va.deflated_sharpe(hs, n_trials=spec.n_trials, trial_sharpe_var=TD / len(hs))
    known = [x for x in (dsr_own, dsr_null) if x is not None]
    dsr = min(known) if known else None
    ho = block(window(holdout == 1), spec.metric, bench, bid) if (holdout == 1).any() else None
    vd, why = verdict(h, spec.metric, dsr=dsr, holdout=ho,
                      tradable=spec.tradable, selection=spec.selection,
                      has_benchmark=spec.benchmark is not None, base=spec.base)
    disc = disclosure(path)
    if spec.withhold_daily:    # a leak the concentration check cannot see
        disc = {**disc, "publish_daily": False, "reason": spec.withhold_daily}
    prev = previous(spec.id)
    aud = audit_verdict(spec.id)
    old = prev["summary"] if prev else {}
    summary = {
        "id": spec.id, "name": spec.name, "family": spec.family, "stage":
        "retired" if aud["verdict"] == "retire" else spec.stage,
        "verdict": vd, "verdict_text": why, "metric": spec.metric, "benchmark": spec.benchmark,
        "universe": spec.universe, "point": h["point"], "lo": h["lo"], "hi": h["hi"],
        "double_cost": h["double_cost"],
        "deflated_sharpe": dsr,
        "deflated_sharpe_basis": "spread of the trial Sharpes in trials.json"
        if dsr is not None and dsr == dsr_own else "spread of Sharpe estimates without any skill "
        "(larger than that of the trials, or no trial Sharpes)",
        "deflated_sharpe_trial_spread": dsr_own,
        "deflated_sharpe_null_variance": dsr_null, "n_trials": spec.n_trials,
        "period": [h["start"], h["end"]], "run_date": RUN_DATE, "source": spec.data_source,
        "lag": spec.lag, "tradable": spec.tradable,
        "not_tradable_reason": spec.not_tradable_reason, "sharpe_basis": "excess",
        "excess_sharpe": h["excess_sharpe"], "total_sharpe": h["total_sharpe"],
        "alpha_ann": h["alpha_ann"], "alpha_t": h["alpha_t"], "beta": h["beta"],
        "in_sample": in_sample, "selection": spec.selection,
        "out_of_sample": spec.out_of_sample, "execution": spec.execution,
        "cash_convention": CASH_CONVENTION, "daily_file": disc["publish_daily"],
        "holdout": None if ho is None else {
            "period": [ho["start"], ho["end"]], "point": ho["point"], "lo": ho["lo"],
            "hi": ho["hi"], "read_count": spec.holdout_reads, "double_cost": ho["double_cost"],
            "excess_sharpe": ho["excess_sharpe"], "total_sharpe": ho["total_sharpe"],
            "alpha_ann": ho["alpha_ann"], "alpha_t": ho["alpha_t"]},
        "upper_bound": upper_bound, "audit": {"date": RUN_DATE, **aud},
        "correction": spec.correction,
        "supersedes": None if not prev else {
            "run": prev["run"], "metric": old.get("metric"), "point": old.get("point"),
            "lo": old.get("lo"), "hi": old.get("hi"), "double_cost": old.get("double_cost"),
            "deflated_sharpe": old.get("deflated_sharpe"), "verdict": old.get("verdict"),
            "sharpe_basis": "total", "holdout": (old.get("holdout") or {}).get("point")},
        "caveats": spec.caveats,
    }
    if spec.parent:
        summary["parent"] = spec.parent
    if spec.base:
        summary["against_base"] = spec.base
    costs = []
    for m in COST_MULTS:
        r = wh.ret(m)
        s = series_for(spec.metric, r, tbill(wh.index), tearsheet.align_benchmark(bench, wh.index))
        costs.append({"cost_mult": m, "sharpe": va.annual_sharpe(r - tbill(wh.index)),
                      "cagr": tearsheet.cagr(r), "headline_metric": va.annual_sharpe(s)})
    m = {"source": spec.data_source, "data_source": spec.data_source, "run_date": RUN_DATE,
         "command": spec.command, "universe": spec.universe, "execution": spec.execution,
         "lag": spec.lag, "cash": CASH_CONVENTION, "calendar": "NYSE sessions",
         "returns_source": "ret = positions + interest on idle cash - trading cost; ret_2x and "
                           "ret_gross are the same path at double and at zero cost",
         "cost_note": "costs.json is the headline path at multiples of its own cost",
         "statistics": {"headline": h, "holdout": ho}, "disclosure": disc,
         "known_biases": [*spec.known_biases, *spec.caveats], "compare": compare or {},
         **(meta or {})}
    table = pd.DataFrame({
        "ret": path.ret(), "oos": oos, "holdout": holdout, "exposure": path.exposure,
        "ret_2x": path.ret(2.0), "ret_gross": path.ret(0.0), "n_pos": path.n_pos,
        "rf": tbill(path.index)})
    private = None
    if spec.hide_costs:       # a cost in points or per share divided by the return is a price
        private = {"returns": table, "meta": {"returns_source": m["returns_source"]}}
        table = table.drop(columns=["ret_2x", "ret_gross"])
        m["returns_source"] = ("ret = positions + interest on idle cash - trading cost. "
                               + spec.hide_costs)
    if bench_ew is not None:
        table["bench_ew"] = bench_ew.reindex(path.index).fillna(0.0)
        if private:
            private["returns"] = private["returns"].assign(bench_ew=table["bench_ew"])
    folder = (out or SNAP / RUN) / spec.id
    js = va.json_safe
    report.write_record(
        folder, js(summary), table, js(m), trades=trades,
        sensitivity=None if sensitivity is None else js(sensitivity),
        folds=None if folds is None else js(folds), costs=js(costs),
        trials=js({"metric": spec.metric, "basis": "headline metric on the headline window, same "
                   "lag and conventions as the headline", "window": [h["start"], h["end"]],
                   "n_trials_counted": spec.n_trials, "trials": trials}),
        publish_daily=disc["publish_daily"], bench=bench, bench_id=bid,
        withheld_note=spec.withhold_daily, private=private)
    if log:
        p = {"lag": spec.lag, "selection": spec.selection}
        rows = [{"candidate": spec.id, "params": p, "period": "dev", "result_sharpe": h["point"],
                 "note": f"[{spec.metric}] corrected headline"}]
        if ho:
            rows.append({"candidate": spec.id, "params": p, "period": "holdout (read before)",
                         "result_sharpe": ho["point"], "note": f"[{spec.metric}] corrected"})
        rows += [{"candidate": spec.id, "params": t["params"], "period": "dev",
                  "result_sharpe": t["sharpe"], "note": f"[{spec.metric}] trial, lag {spec.lag}"}
                 for t in trials]
        if upper_bound:
            rows.append({"candidate": spec.id, "params": {"lag": 0}, "period": "dev",
                         "result_sharpe": upper_bound["point"],
                         "note": f"[{spec.metric}] same-close upper bound, not tradable"})
        register(rows)
        save_path(spec.id, path, oos, holdout)
    return summary


# ------------------------------------------------------------- local cache for dependent books
def save_path(sid: str, path: BookPath, oos: pd.Series, holdout: pd.Series) -> None:
    """Keep the full path outside git (``data/cache``) for books and overlays built on it."""
    CACHE.mkdir(parents=True, exist_ok=True)
    cols = {k: getattr(path, k) for k in ("gross", "cost", "long", "exposure", "n_pos")}
    cols["reveals"] = path.reveals if path.reveals is not None else ""
    pd.DataFrame({**cols, "oos": oos, "holdout": holdout}).to_parquet(CACHE / f"{sid}.parquet")


def load_path(sid: str) -> tuple[BookPath, pd.Series, pd.Series]:
    """``(path, oos, holdout)`` of a record written by this machine's correction run."""
    d = pd.read_parquet(CACHE / f"{sid}.parquet")
    p = BookPath(*(d[k] for k in ("gross", "cost", "long", "exposure", "n_pos")), d["reveals"])
    return p, d["oos"], d["holdout"]
