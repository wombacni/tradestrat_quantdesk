"""The ONE read of the locked period (2019-07-01 to 2026-12-11), by someone who did not develop.

    python scripts/nl/tests_muni_cef_january/run_locked.py --reader NAME --hash FROZEN_SHA256 \
        [--store DIR]

The read is logged before the data is loaded and cannot be repeated. Everything that can fail
without data (frozen hash, development results, files, columns) is checked first. The daily paths
are saved before any statistic. Writes results/muni_cef_january/locked*.{json,csv}.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT / "scripts" / "nl"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, stats, validate  # noqa: E402

from tests_muni_cef_january import (  # noqa: E402
    data,
    report,
    rule,
    runner,
    windows,
)


def statistics(panel, pre, grid_result, sel, development: dict) -> tuple[dict, dict]:
    paths = runner.paths_of(grid_result)
    summary, _ = report.all_paths(paths)
    head = paths["grid_average"]
    excess, days, rf = head["excess"], head.index, panel.rf
    spy = report.benchmark_excess(panel.extra["spy"], rf, days)
    hedge = report.benchmark_excess(panel.prices[pre.benchmark], rf, days)
    dev_hedged = development["paths"]["hedged"]["january"]["mean"]
    dev_sharpe = development["paths"]["grid_average"]["sharpe"]["sharpe"]
    locked_sharpe = summary["grid_average"]["sharpe"]["sharpe"]
    cell_sharpes = [summary[engine.combo_key(c)]["sharpe"]["sharpe"] for c in grid_result.cells]
    result = {
        "paths": {n: summary[n] for n in ("grid_average", "hedged", "last_session")},
        "cells": {k: v for k, v in summary.items() if k.startswith("{")},
        "expected_januaries": runner.EXPECTED_JANUARIES["locked"],
        "falsifier_2": windows.falsifier_locked(summary["hedged"]["january"], dev_hedged),
        "conditions": {"last_session_half_positive_in_locked_januaries":
                       windows.mean_is_positive(summary["last_session"]["january"])},
        "criterion_5": {"development_sharpe": dev_sharpe, "locked_sharpe": locked_sharpe,
                        "passed": bool(dev_sharpe > 0 and locked_sharpe > 0
                                       and locked_sharpe >= 0.5 * dev_sharpe)},
        "positive_cells": validate.plateau_share(cell_sharpes),
        "alpha": {"vs_" + pre.benchmark: report.alpha_of(excess, hedge),
                  "vs_SPY": report.alpha_of(excess, spy)},
        "mix_with_spy": report.mix_stats(excess, spy, pre.mix["weight"]),
        "year_table": stats.year_table(excess, rf.reindex(days)),
        "concentration": report.concentration(head, grid_result.average.contributions,
                                              summary["grid_average"]["january"]),
        "monthly": report.monthly(head),
        "januaries_without_trade": sel[sel.evaluated & sel.no_trade][
            ["selection", "entry", "january"]].to_dict("records"),
    }
    return result, summary


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reader", required=True, help="who reads (not the developer)")
    ap.add_argument("--hash", required=True, dest="frozen_hash", help="frozen sha256")
    ap.add_argument("--store", help="data store (default: $QUANTDESK_STORE)")
    args = ap.parse_args(argv)

    pre, frozen = prereg.require_frozen(runner.CANDIDATE)
    if args.frozen_hash != pre.sha256:
        raise SystemExit("the hash is not that of the frozen pre-registration: nothing was read")
    folder = runner.results_dir(pre)
    development = runner.read_json(folder / "dev.json")  # needed for falsifier 2: check first
    if development["prereg_sha256"] != pre.sha256:
        raise SystemExit("dev.json belongs to another pre-registration: nothing was read")
    sources = data.default_sources(args.store)
    hedge = rule.RULE["hedge_symbol"]
    funds = list(pre.universe)
    data.preflight(sources, funds, hedge)

    notes: dict = {}
    panel = guard.locked_panel(pre.id, args.frozen_hash,
                               data.fetcher(sources, funds, hedge, notes), args.reader)
    grid_result = runner.run_cells(panel, pre, pre.grid, "locked", runner.DELISTING)
    runner.save_paths(folder, "locked", grid_result)
    sel = report.selections(panel, pre.grid, grid_result.average.daily.index[0])
    sel.to_csv(folder / "locked_selections.csv", index=False)

    result, summary = statistics(panel, pre, grid_result, sel, development)
    report.january_table(summary).to_csv(folder / "locked_januaries.csv")
    report.full_grid(summary, grid_result).to_csv(folder / "locked_grid.csv", index=False)
    result = {**runner.stamp(pre), "period": "locked", "reader": args.reader,
              "frozen_commit": frozen["commit"],
              "development_code": development["code"],
              "sources": {k: str(v) for k, v in vars(sources).items()},
              "settings": grid_result.results[0].diagnostics["settings"],
              "data_coverage": data.coverage(panel.prices), "overlay": notes["overlay"],
              "series_ending_inside_panel": runner.ends_inside(panel.prices),
              "diagnostics": runner.evaluated(grid_result, panel), **result}
    runner.write_json(folder / "locked.json", result)
    print("falsifier 2:", result["falsifier_2"])
    print("criterion 5:", result["criterion_5"])
    print("conditions:", result["conditions"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
