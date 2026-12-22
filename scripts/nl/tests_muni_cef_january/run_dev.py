"""Development period (2007-12-03 to 2019-06-28): probe, whole grid, all statistics.

    python scripts/nl/tests_muni_cef_january/run_dev.py [--store DIR]

Order: preflight, guard.dev_panel, look-ahead probe on all 8 cells (before any performance, a
failure stops here), the grid (8 registry rows), statistics, whole shares (2 registry rows).
Writes docs/research/next-level/results/muni_cef_january/dev*.{json,csv}.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT / "scripts" / "nl"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, probes, stats, validate  # noqa: E402

from tests_muni_cef_january import (  # noqa: E402
    data,
    report,
    rule,
    runner,
    wholeshares,
    windows,
)

CAPITALS = (30_000, 100_000)


def probe_cells(panel, grid: dict) -> dict:
    """``probes.lookahead`` for every cell: weights only, no performance."""
    out = {}
    for cell in validate.grid_cells(grid):
        r = probes.lookahead(rule.signal, panel, cell)
        out[engine.combo_key(cell)] = {
            "ok": r.ok, "passed": r.passed, "reacts": r.reacts, "cuts": r.cuts,
            "message": r.message(), "warnings": r.warnings, "reacts_to": r.reacts_to}
    return out


def whole_share_report(panel, pre, grid_result, labels, delisting) -> dict:
    out = {}
    for capital in CAPITALS:
        r = wholeshares.run(panel, pre, grid_result, capital, delisting)
        out[str(capital)] = {
            "sharpe": report.sharpe_stats(r.daily["excess"]),
            "sharpe_2x": stats.sharpe(r.daily["excess_2x"])["sharpe"],
            "january": windows.january_stats(r.daily["excess"], labels),
            "comparison": r.comparison,
            "max_positions": int(r.daily["n_pos"].max()),
            "final_nav": float(r.nav.iloc[-1]),
            "implied_dividends": r.diagnostics["implied_dividends"],
            "n_skipped_orders": len(r.diagnostics["skipped_orders"])}
    return out


def statistics(panel, pre, grid_result, sel) -> dict:
    """Everything of protocol section 4 and the pre-registration, from the finished grid."""
    paths = runner.paths_of(grid_result)
    summary, labels = report.all_paths(paths)
    head = paths["grid_average"]
    excess, days, rf = head["excess"], head.index, panel.rf
    spy = report.benchmark_excess(panel.extra["spy"], rf, days)
    hedge = report.benchmark_excess(panel.prices[pre.benchmark], rf, days)
    cell_sharpes = [summary[engine.combo_key(c)]["sharpe"]["sharpe"] for c in grid_result.cells]
    hedged = summary["hedged"]["january"]
    return {
        "paths": {name: summary[name] for name in ("grid_average", "hedged", "last_session")},
        "cells": {k: v for k, v in summary.items() if k.startswith("{")},
        "expected_januaries": runner.EXPECTED_JANUARIES["dev"],
        "falsifier_1": windows.falsifier_development(hedged),
        "conditions": {"last_session_half_positive_in_development":
                       windows.mean_is_positive(summary["last_session"]["january"])},
        "plateau_share": validate.plateau_share(cell_sharpes),
        "alpha": {"vs_" + pre.benchmark: report.alpha_of(excess, hedge),
                  "vs_SPY": report.alpha_of(excess, spy),
                  "hedged_vs_" + pre.benchmark: report.alpha_of(paths["hedged"]["excess"], hedge),
                  "hedged_vs_SPY": report.alpha_of(paths["hedged"]["excess"], spy)},
        "mix_with_spy": report.mix_stats(excess, spy, pre.mix["weight"]),
        "pbo_reported_only": stats.cscv_pbo(grid_result.excess),
        "deflated_sharpe": report.deflated(excess, cell_sharpes, pre.id),
        "year_table": stats.year_table(excess, rf.reindex(days)),
        "subperiods": stats.subperiod_table(excess, k=3),
        "concentration": report.concentration(head, grid_result.average.contributions,
                                              summary["grid_average"]["january"]),
        "power": report.power_of(excess, summary["grid_average"]["january"]),
        "monthly": report.monthly(head),
        "selection_counts": sel[sel.evaluated].groupby(["selection", "entry"])[
            ["n_eligible", "n_selected"]].mean().reset_index().to_dict("records"),
        "januaries_without_trade": sel[sel.evaluated & sel.no_trade][
            ["selection", "entry", "january"]].to_dict("records"),
    }, summary, labels


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--store", help="data store (default: $QUANTDESK_STORE)")
    args = ap.parse_args(argv)

    pre, frozen = prereg.require_frozen(runner.CANDIDATE)
    folder = runner.results_dir(pre)
    sources = data.default_sources(args.store)
    hedge = rule.RULE["hedge_symbol"]
    funds = list(pre.universe)
    data.preflight(sources, funds, hedge)

    notes: dict = {}
    panel = guard.dev_panel(pre.id, data.fetcher(sources, funds, hedge, notes))
    probe = probe_cells(panel, pre.grid)
    runner.write_json(folder / "dev_probe.json", probe)
    if not all(p["ok"] for p in probe.values()):
        print("LOOK-AHEAD PROBE FAILED, nothing computed; see dev_probe.json")
        return 1

    grid_result = runner.run_cells(panel, pre, pre.grid, "dev", runner.DELISTING)
    runner.save_paths(folder, "dev", grid_result)
    sel = report.selections(panel, pre.grid, grid_result.average.daily.index[0])
    sel.to_csv(folder / "dev_selections.csv", index=False)

    result, summary, labels = statistics(panel, pre, grid_result, sel)
    ended = runner.ends_inside(panel.prices)
    robustness = {"delisting_0": "identical to the headline: no series ends inside the panel"}
    if ended:
        other = runner.run_cells(panel, pre, pre.grid, "robustness", runner.DELISTING_OTHER,
                                 params={"delisting": 0.0}, note="delisting return 0%")
        s, _ = report.all_paths(runner.paths_of(other))
        robustness["delisting_0"] = {n: s[n] for n in ("grid_average", "hedged", "last_session")}
    result["robustness"] = robustness
    result["whole_shares"] = whole_share_report(panel, pre, grid_result, labels, runner.DELISTING)

    report.january_table(summary).to_csv(folder / "dev_januaries.csv")
    report.full_grid(summary, grid_result).to_csv(folder / "dev_grid.csv", index=False)
    result = {**runner.stamp(pre), "period": "development", "frozen_commit": frozen["commit"],
              "sources": {k: str(v) for k, v in vars(sources).items()},
              "settings": grid_result.results[0].diagnostics["settings"],
              "data_coverage": data.coverage(panel.prices), "overlay": notes["overlay"],
              "series_ending_inside_panel": ended,
              "diagnostics": runner.evaluated(grid_result, panel), **result}
    runner.write_json(folder / "dev.json", result)
    print_summary(result)
    return 0


def print_summary(result: dict) -> None:
    for name, path in result["paths"].items():
        jan = path["january"]
        print(f"{name}: Sharpe {path['sharpe']['sharpe']:.2f} "
              f"[{path['sharpe']['lo']:.2f}, {path['sharpe']['hi']:.2f}], January mean "
              f"{jan['mean']:+.2%}, t {jan['t']:.2f}, n {jan['n_windows']}")
    print("falsifier 1:", result["falsifier_1"])
    print("conditions:", result["conditions"])


if __name__ == "__main__":
    sys.exit(main())
