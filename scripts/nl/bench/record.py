"""Write one result record in the form of docs/RESULTS.md, from engine results only.

Convention (protocol amendment A10, the same as ``quantdesk/evidence.py``):

- ``ret`` is the net TOTAL return, with interest on idle cash where the candidate earns it;
  ``ret_2x`` the same path at double trading cost, ``ret_gross`` before trading costs; ``rf`` the
  T-bill return.
- The headline Sharpe ratio is on ``ret - rf`` (``sharpe_basis`` = "excess"); ``total_sharpe``
  stands beside it. ``point``, ``lo`` and ``hi`` are computed as the tearsheet computes its
  ``sharpe_excess``, so the page shows exactly these numbers.
- Disclosure check: no daily file when one instrument is at least 90% of the exposure on 10% of the
  days or on 21 days in a row, when the holdings are not known, or when the data come from a
  licensed source. Then only finished statistics are written (``tearsheet.json``); the daily file
  goes to the private clone when ``QUANTDESK_PRIVATE_REPO`` is set (docs/HOSTING.md).

Headline days (``oos`` = 1, ``holdout`` = 0) are the development path; the locked read, if given,
follows with ``holdout`` = 1. The column ``rf`` and records without a daily file need the shared
record layer in ``quantdesk/report.py`` (branch research/corrections); without it nothing is
written.
"""

from __future__ import annotations

import inspect
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import report
from quantdesk import validation as qv

from . import prereg as prereg_mod
from . import registry, stats
from .validate import Headline, from_result, plateau_share

DASHBOARD_PPY = 252  # quantdesk.tearsheet annualises with this, whatever the data
COST_LEVELS = (0, 1, 2, 4, 8)
CASH_CONVENTION = {
    "tbill": "Idle cash earns the 3-month T-bill rate; idle = 1 minus long weights, short-sale "
             "proceeds earn nothing, long weights above 1 pay the T-bill rate plus at least 2.5% a "
             "year. The Sharpe ratio is measured in excess of the T-bill.",
    "zero": "Idle cash earns nothing; long weights above 1 pay the T-bill rate plus at least 2.5% "
            "a year. The Sharpe ratio is measured in excess of the T-bill.",
}
# disclosure limits of quantdesk/evidence.py
MAX_SHARE, MAX_RUN, DOMINANT = 0.10, 21, 0.90
# sources whose series must not be rebuilt from a public file: statistics only
LICENSED = ("french", "jkp", "osap", "aqr", "futures", "cboe", "index_daily")
GRID_NOTE = (
    "Average over the whole pre-registered grid in the development period: no parameter was "
    "picked from these days, but the idea was developed knowing them. They are not untouched data."
)
RULE_NOTE = (
    "A fixed rule in the development period: the days counted as out of sample were known when "
    "the idea was developed. They are not untouched data."
)


class RecordRefused(ValueError):
    """This record must not be written."""


def _sharpe(x: pd.Series) -> float:
    value = qv.annual_sharpe(x, DASHBOARD_PPY)
    if not np.isfinite(value):
        raise RecordRefused("the Sharpe ratio is not defined for this path")
    return value


def _interval(x: pd.Series) -> tuple[float | None, float | None]:
    """The tearsheet's own bootstrap (2,000 draws, seed 0), so both show the same interval."""
    ci = qv.sharpe_ci(x, n_boot=2000, periods_per_year=DASHBOARD_PPY)
    return ci["lo"], ci["hi"]


def _cagr(x: pd.Series) -> float:
    return float(np.prod(1.0 + x.to_numpy()) ** (DASHBOARD_PPY / len(x)) - 1.0)


def _max_drawdown(x: pd.Series) -> float:
    wealth = np.cumprod(1.0 + x.to_numpy())
    return float(np.min(wealth / np.maximum.accumulate(np.maximum(wealth, 1.0)) - 1.0))


def _period(daily: pd.DataFrame) -> list[str]:
    return [str(daily.index[0].date()), str(daily.index[-1].date())]


def layer_missing() -> bool:
    """True where ``quantdesk/report.py`` cannot yet take ``rf`` or withhold the daily file."""
    return "rf" not in report.RETURN_COLUMNS or \
        "publish_daily" not in inspect.signature(report.write_record).parameters


def dominant(held: pd.DataFrame) -> pd.Series:
    """Per day the instrument with at least 90% of the gross exposure, else ''. On such a day the
    book's return is that instrument's return up to a known factor (as in ``evidence.py``)."""
    a = held.fillna(0.0).abs()
    total = a.sum(axis=1)
    top, name = a.max(axis=1), a.idxmax(axis=1)
    return name.where((total > 1e-9) & (top >= DOMINANT * total), "").astype(str)


def disclosure(parts: list[Headline], licensed: bool) -> dict:
    """Could prices of one instrument, or a licensed series, be rebuilt from the daily file?"""
    out = {"checked": True, "instrument_most_days": None, "share_of_days": None,
           "longest_run_days": None, "licensed_source": licensed,
           "rule": f"no daily file when one instrument is at least {DOMINANT:.0%} of the exposure "
                   f"on {MAX_SHARE:.0%} of the days or on {MAX_RUN} days in a row, when the "
                   "holdings are not known, or when the source is licensed"}
    if any(p.held is None or not p.held.index.equals(p.daily.index) for p in parts):
        return {**out, "checked": False, "publish_daily": False}
    # a position opened and closed within the day is in no start-of-day holding
    inside_day = [(p.daily["exposure"] <= 1e-9) & (p.daily["gross"].abs() > 1e-12)
                  & ((p.daily["gross"] - p.daily["rf"]).abs() > 1e-12) for p in parts]
    if any(x.any() for x in inside_day):
        return {**out, "checked": False, "publish_daily": False}
    names = pd.concat([dominant(p.held) for p in parts]).to_numpy()
    seen = [n for n in pd.unique(names) if n]
    worst = max(seen, key=lambda n: (names == n).mean(), default=None)
    share = float((names == worst).mean()) if worst else 0.0
    run = longest = 0
    before = ""
    for name in names:
        run = run + 1 if name and name == before else (1 if name else 0)
        longest, before = max(longest, run), name
    return {**out, "instrument_most_days": worst, "share_of_days": share,
            "longest_run_days": int(longest),
            "publish_daily": bool(share < MAX_SHARE and longest < MAX_RUN and not licensed)}


def _rows(daily: pd.DataFrame, holdout: int, bench_ew: pd.Series | None) -> pd.DataFrame:
    out = pd.DataFrame({
        "ret": daily["net"], "oos": 1, "holdout": holdout, "exposure": daily["exposure"],
        "ret_2x": daily["net_2x"], "ret_gross": daily["pre"], "n_pos": daily["n_pos"],
        "rf": daily["rf"],
    })
    if bench_ew is not None:
        basket = bench_ew.reindex(daily.index)
        if basket.isna().any():
            raise RecordRefused("bench_ew must cover every day of the path")
        out["bench_ew"] = basket
    return out


def _alpha(daily: pd.DataFrame, benchmark: pd.Series | None) -> dict:
    """Alpha a year, its Newey-West t and beta against the benchmark's total return."""
    if benchmark is None:
        return {"alpha_ann": None, "alpha_t": None, "beta": None}
    b = benchmark.reindex(daily.index)
    if b.isna().any():
        raise RecordRefused("benchmark_returns must cover every day of the path")
    fit = stats.newey_west_alpha(daily["excess"], (b - daily["rf"]).rename("b"))
    return {"alpha_ann": fit["alpha_ann"], "alpha_t": fit["t_alpha"], "beta": fit["betas"]["b"]}


def _cost_levels(daily: pd.DataFrame) -> list[dict]:
    """Excess Sharpe and total CAGR at multiples of the trading costs, same trades."""
    out = []
    for mult in COST_LEVELS:
        x = daily["net"] + (1.0 - mult) * (daily["pre"] - daily["net"]) - daily["rf"]
        out.append({"cost_mult": mult, "sharpe": qv.annual_sharpe(x),
                    "cagr": _cagr(x + daily["rf"])})
    return out


def _sensitivity(grid_result, grid: dict, chosen: dict, n_trials: int) -> dict:
    rows = []
    for cell, result in zip(grid_result.cells, grid_result.results, strict=True):
        x = result.daily["excess"]
        rows.append({"params": cell, "is": _sharpe(x) if x.std() > 0 else None, "oos": None,
                     "cagr": _cagr(result.daily["net"]),
                     "max_dd": _max_drawdown(result.daily["net"])})
    return {"metric": "sharpe", "period": _period(grid_result.results[0].daily), "axes": grid,
            "rows": rows, "chosen": chosen, "n_trials_total": n_trials,
            "plateau_share": plateau_share([r["is"] if r["is"] is not None else np.nan
                                            for r in rows])}


def _git_sha() -> str | None:
    done = subprocess.run(["git", "-C", str(registry.root()), "rev-parse", "HEAD"],
                          capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def write(strategy_id: str, path, *, out_root, run: str, name: str, verdict: str,
          verdict_text: str, universe: str, benchmark: str | None, data_source: str,
          command: str, known_biases: list[str], run_date: str, deflated_sharpe: float | None,
          tradable: bool, not_tradable_reason: str | None = None,
          locked=None, grid_result=None, grid: dict | None = None, trades=None,
          bench_ew: pd.Series | None = None, benchmark_returns: pd.Series | None = None,
          statistics_only: bool = False, caveats: list[str] = (), stage: str = "research",
          family: str | None = None, parent: str | None = None,
          extra_summary: dict | None = None, extra_meta: dict | None = None,
          private_trades: pd.DataFrame | None = None,
          private_meta: dict | None = None) -> Path:
    """Write ``<out_root>/<run>/<strategy_id>/`` and return the folder.

    ``path``: the headline, a ``validate.Headline`` or an engine ``Result``, over the development
    period; ``locked``: the same for the locked read, or None. ``grid_result`` with ``grid`` (the
    pre-registered axes) writes sensitivity.json. ``bench_ew``: daily total returns of the
    equal-weight universe. Real data: the trial count comes from the registry. An existing record
    folder is never overwritten. ``benchmark_returns``: daily total returns of ``benchmark``, for
    alpha and the relative figures. ``statistics_only``: withhold the daily file although the check
    would allow it; for the sources in ``LICENSED`` that is automatic. ``private_trades`` (prices
    allowed) and ``private_meta`` go only into the private clone, never into this record.
    """
    if layer_missing():
        raise RecordRefused("quantdesk/report.py cannot take the column rf or withhold a daily "
                            "file yet: merge the record layer of research/corrections first")
    path = path if isinstance(path, Headline) else from_result(path)
    if locked is not None and not isinstance(locked, Headline):
        locked = from_result(locked)
    folder = Path(out_root) / run / strategy_id
    synthetic = path.dataset == "synthetic" or (locked is not None
                                                and locked.dataset == "synthetic")
    if synthetic and "history" in folder.resolve().parts:
        raise RecordRefused("synthetic results never go into history/: use another out_root")
    if folder.exists():
        raise RecordRefused(f"{folder} exists: a record is never overwritten, use a new run")
    for part in (path, locked):
        if part is None:
            continue
        if part.lag < 1 and part.settings.get("execution") != "intraday_1540":
            raise RecordRefused("lag 0 is an upper bound, never a headline: run with lag=1")
        if part.ppy != DASHBOARD_PPY:
            raise RecordRefused(
                f"{part.ppy} days a year: the dashboard annualises with {DASHBOARD_PPY}, so its "
                "Sharpe would differ from ours. Crypto: validate.onto_sessions first"
            )
    for part, kind in ((path, "dev"), (locked, "locked")):
        if part is not None and not synthetic and part.settings.get("kind") != kind:
            raise RecordRefused(f"the {kind} path must come from a {kind} panel, not "
                                f"{part.settings.get('kind')!r}")
    if locked is not None and locked.candidate != path.candidate:
        raise RecordRefused("development and locked path belong to different candidates")
    daily = path.daily
    if locked is not None and locked.daily.index[0] <= daily.index[-1]:
        raise RecordRefused("the locked path must start after the development path ends")

    if synthetic:
        n_trials = len(grid_result.cells) if grid_result is not None else 1
        reads = 1
    else:
        if not path.candidate:
            raise RecordRefused("a result on real data names its candidate (RunInfo)")
        n_trials = registry.own_trials(path.candidate)
        if not n_trials:
            raise RecordRefused(f"no registry row for {path.candidate!r}: no result")
        reads = sum(r["kind"] == "locked" for r in prereg_mod.locked_reads(path.candidate))
        if locked is not None and reads != 1:
            raise RecordRefused(f"locked path given, but locked_reads.csv has {reads} read(s)")

    point, double = _sharpe(daily["excess"]), _sharpe(daily["excess_2x"])
    lo, hi = _interval(daily["excess"])
    if verdict == "pass" and not (lo is not None and lo > 0 and double > 0
                                  and deflated_sharpe is not None and deflated_sharpe >= 0.95):
        raise RecordRefused("verdict 'pass' needs lo > 0, a positive Sharpe at double cost and a "
                            "deflated Sharpe of at least 0.95 (docs/RESULTS.md, rule 9)")
    licensed = statistics_only or any(
        word in f"{path.dataset} {data_source}".casefold() for word in LICENSED)
    parts = [p for p in (path, locked) if p is not None]
    checked = disclosure(parts, licensed)
    if trades is not None and licensed:
        raise RecordRefused("a trade log on licensed data is no coarse aggregate: leave it out "
                            "(or pass it as private_trades)")
    note = {"grid_average": GRID_NOTE, "single": RULE_NOTE}.get(path.kind)
    all_caveats = [*([note] if note else []), *caveats]
    cash = CASH_CONVENTION.get(path.settings.get("cash"), "The Sharpe ratio is measured in excess "
                               "of the T-bill.")
    if not tradable and not not_tradable_reason:
        raise RecordRefused("say why it cannot be traded as tested (not_tradable_reason)")
    execution = (f"Signal on data through the close of t-{path.lag}, filled at the close of t."
                 if path.lag else "Signal on prices seen at least 20 minutes before the close of "
                 "t (15:40 New York), filled at the close of t.")
    summary = {
        "id": strategy_id, "name": name, "verdict": verdict, "verdict_text": verdict_text,
        "metric": "sharpe", "point": point, "lo": lo, "hi": hi, "double_cost": double,
        "deflated_sharpe": deflated_sharpe, "n_trials": n_trials, "period": _period(daily),
        "source": data_source, "run_date": run_date, "universe": universe,
        "benchmark": benchmark, "stage": stage, "lag": path.lag, "caveats": all_caveats,
        "headline_kind": path.kind, "sharpe_basis": "excess", "excess_sharpe": point,
        "total_sharpe": _sharpe(daily["net"]), **_alpha(daily, benchmark_returns),
        "in_sample": False, "tradable": tradable, "not_tradable_reason": not_tradable_reason,
        "selection": "walk_forward" if path.kind == "walk_forward" else "fixed_rule",
        "out_of_sample": note or "Walk-forward test days.",
        "execution": execution, "cash_convention": cash, "daily_file": checked["publish_daily"],
        **({"family": family} if family else {}), **({"parent": parent} if parent else {}),
    }
    if locked is not None:
        x = locked.daily["excess"]
        h_lo, h_hi = _interval(x)
        summary["holdout"] = {"period": _period(locked.daily), "point": _sharpe(x), "lo": h_lo,
                              "hi": h_hi, "read_count": reads,
                              "double_cost": _sharpe(locked.daily["excess_2x"]),
                              "excess_sharpe": _sharpe(x),
                              "total_sharpe": _sharpe(locked.daily["net"]),
                              **_alpha(locked.daily, benchmark_returns)}
    for key, value in (extra_summary or {}).items():
        if key in summary:
            raise RecordRefused(f"extra_summary must not replace {key!r}")
        summary[key] = value

    returns = [_rows(daily, 0, bench_ew)]
    if locked is not None:
        returns.append(_rows(locked.daily, 1, bench_ew))
    settings = path.settings
    meta = {
        "command": command, "data_source": data_source, "dataset": path.dataset,
        "run_date": run_date, "git_sha": _git_sha(), "universe": universe,
        "candidate": path.candidate, "known_biases": list(known_biases), "lag": path.lag,
        "execution": execution,
        "returns_source": f"{path.kind} path: ret = positions + interest on idle cash - trading "
                          "cost (total return); ret_2x and ret_gross are the same path at double "
                          "and at zero trading cost; rf is the T-bill return",
        "cash": cash, "disclosure": checked,
        "costs": {k: settings[k] for k in ("bps", "borrow_bps", "financing_spread")
                  if k in settings},
        "settings": {k: v for k, v in settings.items() if k not in ("delisting",)},
    }
    for key, value in (extra_meta or {}).items():
        if key in meta:
            raise RecordRefused(f"extra_meta must not replace {key!r}")
        meta[key] = value

    sensitivity = None
    if grid_result is not None:
        if grid is None:
            raise RecordRefused("grid_result needs grid (the pre-registered axes)")
        chosen = path.folds[-1]["params"] if path.folds else {}
        sensitivity = _sensitivity(grid_result, grid, chosen, n_trials)
    return report.write_record(
        folder, summary, pd.concat(returns).rename_axis("date"), meta, trades=trades,
        sensitivity=sensitivity, folds=path.folds, costs=_cost_levels(daily),
        publish_daily=checked["publish_daily"], bench=benchmark_returns, bench_id=benchmark,
        private={"trades": private_trades, "meta": private_meta},
    )
