"""Development run of ``crypto_trend_slow`` (2015-01-01 to 2022-12-31). Real data, registry rows.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_crypto_trend_slow/run_dev.py

Order: day-stamp check in the loader, look-ahead probe of every book (stops before any performance),
the parent's nine cells and the check against its saved path, the rule, the comparators, the
labelled rows. Writes ``results/crypto_trend_slow/result.json`` and daily paths to
``<store>/nl_results/crypto_trend_slow/``.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

from bench import engine, guard, prereg, probes, registry, stats, validate  # noqa: E402
from tests_crypto_trend import data as parent_data  # noqa: E402
from tests_crypto_trend import run_dev as parent  # noqa: E402

from tests_crypto_trend_slow import data, rule  # noqa: E402

CANDIDATE, TEAM, HYPOTHESIS = "crypto_trend_slow", "W3", "H1"
PPY = 365
#: purposes of the comparison rows and of the labelled rows by panel kind
PURPOSE = {"dev": ("dev", "robustness"), "locked": ("locked", "locked"),
           "replication": ("replication", "replication"), "side": ("robustness", "robustness"),
           "synthetic": ("dev", "robustness")}
PARENT_PATH_TOLERANCE = 1e-9
LOSS_POINTS = float(rule.SETTINGS["falsifiers"]["loss_points"])
WEEKDAY_SHARPE = float(rule.SETTINGS["falsifiers"]["weekday_sharpe"])


class ProbeFailed(RuntimeError):
    """The look-ahead probe did not pass: no performance is computed."""


def probe_books(pre) -> dict:
    """name -> (signal, params) of every kind of book that is run."""
    out = {f"rule n={n}": (rule.signal, {"n": n}) for n in pre.grid["n"]}
    out |= {f"parent n={n}": (rule.signal, {"n": n}) for n in rule.PARENT_GRID}
    out["holding"] = (rule.holding, {})
    out["holding scaled"] = (rule.holding, {"scale": 1.5})
    out |= {f"vol50 n={n}": (rule.signal, {"n": n, "vol_target": rule.VOL_ROW})
            for n in pre.grid["n"]}
    out |= {f"parent scaled n={n}": (rule.signal, {"n": n, "scale": 1.5}) for n in (5, 360)}
    out |= {f"weekday rule n={n}": (rule.signal, {"n": n, "weekdays": True})
            for n in pre.grid["n"]}
    out |= {f"weekday parent n={n}": (rule.signal, {"n": n, "weekdays": True})
            for n in rule.PARENT_GRID}
    return out


def probe_all(panel, books: dict, *, need_reaction: bool = True, cuts: int = 12) -> dict:
    out, failed = {}, []
    for name, (signal, params) in books.items():
        found = probes.lookahead(signal, panel, params, cuts=cuts)
        out[name] = {"ok": found.ok, "passed": found.passed, "message": found.message(),
                     "warnings": found.warnings}
        unexpected = [w for w in found.warnings if not w.startswith(parent.EXPECTED_WARNING)]
        if not (found.ok if need_reaction else found.passed) or unexpected:
            failed.append(f"{name}: {found.message()} {unexpected}")
    if failed:
        raise ProbeFailed("; ".join(failed))
    return out


class Runner:
    """Runs books on one panel, one registry row per cell (none on made-up panels), and writes
    each book's daily paths as soon as it exists."""

    def __init__(self, panel, pre, out_dir: Path):
        self.panel, self.pre, self.out_dir = panel, pre, out_dir
        self.costs = engine.Costs(**pre.costs)
        self.common = {"cash": pre.cash, "lag": pre.lag, "missing": "hold",
                       "delisting": rule.parent.DELISTING}
        self.record = {"dataset": panel.dataset, "ppy": PPY, "runs": {}}

    def _info(self, name: str, params: dict, labelled: bool) -> engine.RunInfo:
        # "grid" marks a row of the frozen read, so that comparators may run on locked data too
        return engine.RunInfo(TEAM, CANDIDATE, HYPOTHESIS, PURPOSE[self.panel.kind][labelled],
                              {"book": name, "grid": dict(self.pre.grid), **params}, name)

    def _keep(self, name: str, run):
        self.record["runs"][name] = parent.save_paths(self.out_dir, name, run)
        parent.write_json(self.out_dir / "engine.json", self.record)
        return run

    def grid(self, name: str, lengths, *, labelled: bool = False, **params):
        return self._keep(name, engine.run_grid(
            self.panel, _with(params), {"n": list(lengths)}, self.costs,
            info=self._info(name, params, labelled), **self.common))

    def holding(self, name: str, scale: float = 1.0):
        return self._keep(name, engine.run_weights(
            self.panel, rule.holding(self.panel, scale), self.costs,
            info=self._info(name, {"scale": round(scale, 6)}, False), **self.common))


def _with(params: dict):
    def signal(panel, n: int):
        return rule.signal(panel, n, **params)

    return signal


def daily_of(run) -> pd.DataFrame:
    return run.average.daily if isinstance(run, engine.GridResult) else run.daily


def exposure(run) -> float:
    return float(daily_of(run)["exposure"].mean())


def worst_window(net: pd.Series, days: int = 30) -> float:
    wealth = np.concatenate([[1.0], np.cumprod(1.0 + net.to_numpy())])
    k = min(days, len(wealth) - 1)
    return float((wealth[k:] / wealth[:-k] - 1.0).min())


def measures(run) -> dict:
    daily = daily_of(run)
    out = parent.path_report(daily)
    out["cost_year"] = float(daily["cost"].mean() * PPY)
    out["worst_30_days"] = worst_window(daily["net"])
    out["days_with_financing"] = int((daily["financing"] > 0).sum())
    if isinstance(run, engine.GridResult):
        out["cells"] = {str(c["n"]): parent.cell_report(r)
                        for c, r in zip(run.cells, run.results, strict=True)}
    return out


def compare(a, b) -> dict:
    """Differences ``a`` minus ``b``: Sharpe (paired block bootstrap), cost, turnover, loss."""
    out = parent.versus_holding(daily_of(a), daily_of(b))
    x, y = measures(a), measures(b)
    out["cost_year_diff"] = x["cost_year"] - y["cost_year"]
    out["turnover_diff"] = x["turnover"]["turnover_year"] - y["turnover"]["turnover_year"]
    out["largest_loss_diff"] = x["drawdown"]["depth"] - y["drawdown"]["depth"]
    out["exposure"] = [exposure(a), exposure(b)]
    return out


def falsifiers_of_period(books: dict) -> dict:
    """The three period-wise falsifier facts (True = the adverse condition holds here)."""
    cost, wd = books["rule"], books["weekday_rule"]
    a, b = measures(cost), measures(books["parent_matched"])
    weekday = measures(wd)["sharpe"]["sharpe"] - a["sharpe"]["sharpe"]
    return {
        "cost_not_below_matched_parent": bool(a["cost_year"] >= b["cost_year"]),
        "cost_year": [a["cost_year"], b["cost_year"]],
        "loss_deeper_by_more_than_limit": bool(
            a["drawdown"]["depth"] < b["drawdown"]["depth"] - LOSS_POINTS),
        "largest_loss": [a["drawdown"]["depth"], b["drawdown"]["depth"]],
        "weekday_lower_by_more_than_limit": bool(weekday < -WEEKDAY_SHARPE),
        "weekday_minus_seven_day_sharpe": weekday,
    }


def main_books(runner: Runner, *, after_parent=None) -> dict:
    """Every book of the development and locked periods."""
    pre = runner.pre
    out = {"parent": runner.grid("parent", rule.PARENT_GRID)}
    if after_parent is not None:
        after_parent(out["parent"])
    out["rule"] = runner.grid("rule", pre.grid["n"])
    out["holding"] = runner.holding("holding")
    k = exposure(out["rule"]) / exposure(out["parent"])
    out["parent_matched"] = runner.grid("parent_matched", rule.PARENT_GRID, scale=round(k, 6))
    out["holding_matched"] = runner.holding(
        "holding_matched", exposure(out["rule"]) / exposure(out["holding"]))
    out["vol50"] = runner.grid("vol50", pre.grid["n"], labelled=True, vol_target=rule.VOL_ROW)
    k50 = exposure(out["vol50"]) / exposure(out["parent"])
    out["parent_matched_vol50"] = runner.grid(
        "parent_matched_vol50", rule.PARENT_GRID, labelled=True, scale=round(k50, 6))
    out["weekday_rule"] = runner.grid("weekday_rule", pre.grid["n"], labelled=True, weekdays=True)
    out["weekday_parent"] = runner.grid(
        "weekday_parent", rule.PARENT_GRID, labelled=True, weekdays=True)
    return out


def evaluate(pre, panel, books: dict, *, spy: pd.Series | None) -> dict:
    cells = {n: rule.book(panel, n) for n in pre.grid["n"]}
    head, days = books["rule"], daily_of(books["rule"]).index
    out = {
        "period": [parent.day(days[0]), parent.day(days[-1])],
        "first_price": {c: parent.day(panel.prices[c].first_valid_index())
                        for c in panel.prices.columns},
        "days_without_trade": parent.days_without_trade(panel, days),
        "books": {name: measures(run) for name, run in books.items()},
        "comparisons": {
            "rule_vs_parent": compare(head, books["parent"]),
            "rule_vs_parent_matched": compare(head, books["parent_matched"]),
            "rule_vs_holding": compare(head, books["holding"]),
            "rule_vs_holding_matched": compare(head, books["holding_matched"]),
            "vol50_vs_rule": compare(books["vol50"], head),
            "vol50_vs_parent_matched": compare(books["vol50"], books["parent_matched_vol50"]),
            "weekday_vs_seven_day_rule": compare(books["weekday_rule"], head),
            "weekday_vs_seven_day_parent": compare(books["weekday_parent"], books["parent"]),
        },
        "falsifier_facts": falsifiers_of_period(books),
        "plateau_share": validate.plateau_share(
            [c["sharpe"] or float("nan") for c in measures(head)["cells"].values()]),
        "orders": parent.order_report(cells, head.average),
        "liquidity": parent.liquidity_report(panel, cells, head.average.held, days),
    }
    if spy is not None:
        out["vs_spy"] = parent.sessions_report(
            validate.headline(pre, head), books["holding"], spy, pre.mix["weight"])
    return out


def deflated_sharpe(books: dict) -> dict:
    """On the trials of the line: this candidate's and the parent's (A13)."""
    ids = (CANDIDATE, "crypto_trend")
    spread = [s for i in ids for s in registry.own_trial_sharpes(i)]
    n = sum(registry.own_trials(i) or 0 for i in ids)
    if len(spread) < 2:
        return {"line": None}
    return {"line": stats.dsr(daily_of(books["rule"])["excess"], trial_sharpes=spread,
                              n_trials=max(n, len(spread)), ppy=PPY), "line_trials": n}


def parent_path_gap(run, path: Path) -> float:
    """Largest gap between the parent's net path run here and its saved one."""
    saved = pd.read_parquet(path)["average"]["net"]
    got = run.average.daily["net"]
    if not got.index.equals(saved.index):
        raise AssertionError("the parent run covers other days than its saved path")
    return float(np.abs(got.to_numpy() - saved.to_numpy()).max())


def execute(panel, pre, *, spy, out_dir: Path, json_path: Path, parent_path: Path | None,
            data_report: dict | None = None, cuts: int = 12) -> dict:
    probe = probe_all(panel, probe_books(pre), cuts=cuts)  # before any performance
    gap: dict = {}

    def reproduce(run) -> None:
        if parent_path is None:
            return
        gap["max_net_gap"] = parent_path_gap(run, parent_path)
        if not gap["max_net_gap"] <= PARENT_PATH_TOLERANCE:
            raise SystemExit(f"the parent's saved path is not reproduced: {gap['max_net_gap']:.2e}")

    runner = Runner(panel, pre, out_dir)
    books = main_books(runner, after_parent=reproduce)
    report = {"candidate": CANDIDATE, "purpose": "dev", "written": registry.utc_now(),
              "prereg_sha256": pre.sha256, "ppy": PPY, "data": data_report,
              "loader_sha256": parent_data.LOADER_SHA256, "parent_reproduction": gap,
              "probe": {"books": len(probe), "all_ok": all(p["ok"] for p in probe.values())}}
    report |= evaluate(pre, panel, books, spy=spy)
    report["deflated_sharpe"] = deflated_sharpe(books)
    report["files"] = str(out_dir)
    parent.write_json(json_path, report)
    return report


def summary(report: dict) -> str:
    lines = [f"{report['period'][0]} to {report['period'][1]}; parent gap "
             f"{report['parent_reproduction']}"]
    for name, m in report["books"].items():
        s = m["sharpe"]
        lines.append(
            f"{name:22s} Sharpe {s['sharpe']:.2f} [{s['lo']:.2f}, {s['hi']:.2f}] 2x "
            f"{m['sharpe_2x']['sharpe']:.2f} turnover {m['turnover']['turnover_year']:.2f} cost "
            f"{m['cost_year']:.4f} loss {m['drawdown']['depth']:.3f} 30d {m['worst_30_days']:.3f} "
            f"expo {m['exposure_mean']:.3f} cagr {m['cagr']:.3f}")
    for name, c in report["comparisons"].items():
        d = c["sharpe_diff"]
        lines.append(f"{name}: {d['diff']:+.2f} [{d['lo']:+.2f}, {d['hi']:+.2f}]")
    lines.append(f"falsifier facts: {report['falsifier_facts']}")
    return "\n".join(lines)


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def main() -> None:
    store = os.environ.get("QUANTDESK_STORE")
    if not store:
        raise SystemExit("set QUANTDESK_STORE to the data store")
    pre = prereg.load(CANDIDATE)
    parent_path = Path(store) / "nl_results" / "crypto_trend" / "trend_daily.parquet"
    if not parent_path.exists():
        raise SystemExit(f"{parent_path} is missing: nothing run")
    found: dict = {}
    panel = guard.dev_panel(CANDIDATE, data.dev_fetch(pre.dev_start, report=found))
    report = execute(panel, pre, spy=parent_data.load_spy(pre.dev_end), data_report=found,
                     out_dir=Path(store) / "nl_results" / CANDIDATE,
                     json_path=results_dir() / "result.json", parent_path=parent_path)
    print(summary(report))


if __name__ == "__main__":
    main()
