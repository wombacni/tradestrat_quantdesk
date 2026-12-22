"""The ONE read of each replication set, by someone who did not develop.

    python scripts/nl/tests_muni_cef_january/run_replication.py --reader NAME \
        --hash FROZEN_SHA256 [--set NAME] [--store DIR]

Without --set both sets are read, one after the other; the first failure stops the run, so that
the second read stays unused. A January that does not count (clarification C9, derived from the
panel) is not traded, is absent from the January statistics and is listed.
Writes results/muni_cef_january/replication_<set>*.{json,csv}.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

_ROOT = Path(__file__).resolve().parents[3]
for _p in (str(_ROOT / "scripts" / "nl"), str(_ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, stats, tier, validate  # noqa: E402

from tests_muni_cef_january import (  # noqa: E402
    data,
    report,
    rule,
    runner,
    windows,
)

SETS = ("single_state_funds", "national_funds_before_mub")


def set_inputs(pre, name: str) -> tuple[list[str], str | None]:
    """(funds, hedge symbol or None). The set before MUB is the primary list, unhedged."""
    if name == "single_state_funds":
        return runner.state_funds(pre), rule.RULE["hedge_symbol"]
    return list(pre.universe), None


def criterion_6(daily) -> dict:
    """As the bench computes it: Sharpe and Newey-West t of the mean daily excess return of the
    grid average."""
    x = daily["excess"]
    sharpe = stats.sharpe(x)["sharpe"]
    t = stats.mean_t(x)["t"]
    return {"sharpe": sharpe, "t": t, "passed": bool(sharpe > 0 and t >= tier.REPLICATION_T)}


def january_list(counts: dict, days) -> list[dict]:
    """The Januaries of the reported days with their number of eligible funds (C9)."""
    years = sorted(int(y) for y in windows.january_labels(days).unique())
    return [{"january": y, "data_day": str(counts[y]["data_day"].date()),
             **{k: counts[y][k] for k in ("n_eligible", "n_with_base", "counts")}}
            for y in years]


def statistics(panel, pre, name: str, grid_result, sel, counts: dict) -> tuple[dict, dict]:
    paths = runner.paths_of(grid_result)
    skip = tuple(y for y, c in counts.items() if not c["counts"])
    summary, _ = report.all_paths(paths, skip)
    head = paths["grid_average"]
    excess, days, rf = head["excess"], head.index, panel.rf
    shown = [n for n in ("grid_average", "hedged", "last_session") if n in summary]
    six = criterion_6(head)
    result = {
        "paths": {n: summary[n] for n in shown},
        "cells": {k: v for k, v in summary.items() if k.startswith("{")},
        "expected_januaries": runner.EXPECTED_JANUARIES[name],
        "januaries": january_list(counts, days),
        "criterion_6_bench": six,
        "positive_cells": validate.plateau_share(
            [summary[engine.combo_key(c)]["sharpe"]["sharpe"] for c in grid_result.cells]),
        "alpha": {"vs_SPY": report.alpha_of(excess, report.benchmark_excess(
            panel.extra["spy"], rf, days))},
        "year_table": stats.year_table(excess, rf.reindex(days)),
        "monthly": report.monthly(head),
        "januaries_without_trade": sel[sel.evaluated & sel.no_trade][
            ["selection", "entry", "january"]].to_dict("records"),
    }
    if name == "single_state_funds":
        three = windows.falsifier_state_funds(summary["hedged"]["january"])
        result["falsifier_3"] = three
        result["stricter_verdict_passed"] = bool(six["passed"] and three["same_sign_and_t"])
    return result, summary


def read_set(pre, frozen, name: str, args, sources) -> None:
    funds, hedge = set_inputs(pre, name)
    data.preflight(sources, funds, hedge)
    folder = runner.results_dir(pre)
    stem = f"replication_{name}"
    notes: dict = {}
    panel = guard.replication_panel(pre.id, args.frozen_hash, name,
                                    data.fetcher(sources, funds, hedge, notes), args.reader)
    one = next(r for r in pre.replication if r.name == name)
    grid = dict(one.grid)
    grid_result = runner.run_cells(panel, pre, grid, "replication", runner.DELISTING,
                                   note="C9: a January that does not count is not traded",
                                   signal=rule.replication_signal(name))
    runner.save_paths(folder, stem, grid_result)
    counts = rule.january_counts(panel, name)
    sel = report.selections(panel, grid, grid_result.average.daily.index[0], counts)
    sel.to_csv(folder / f"{stem}_selections.csv", index=False)

    result, summary = statistics(panel, pre, name, grid_result, sel, counts)
    report.january_table(summary).to_csv(folder / f"{stem}_januaries.csv")
    report.full_grid(summary, grid_result).to_csv(folder / f"{stem}_grid.csv", index=False)
    result = {**runner.stamp(pre), "period": name, "reader": args.reader,
              "frozen_commit": frozen["commit"],
              "sources": {k: str(v) for k, v in vars(sources).items()},
              "settings": grid_result.results[0].diagnostics["settings"],
              "data_coverage": data.coverage(panel.prices), "overlay": notes["overlay"],
              "series_ending_inside_panel": runner.ends_inside(panel.prices),
              "diagnostics": runner.evaluated(grid_result, panel), **result}
    runner.write_json(folder / f"{stem}.json", result)
    print(name, "criterion 6 (bench):", result["criterion_6_bench"])
    if "falsifier_3" in result:
        print(name, "falsifier 3:", result["falsifier_3"])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reader", required=True, help="who reads (not the developer)")
    ap.add_argument("--hash", required=True, dest="frozen_hash", help="frozen sha256")
    ap.add_argument("--set", choices=SETS, help="one set only (default: both)")
    ap.add_argument("--store", help="data store (default: $QUANTDESK_STORE)")
    args = ap.parse_args(argv)

    pre, frozen = prereg.require_frozen(runner.CANDIDATE)
    if args.frozen_hash != pre.sha256:
        raise SystemExit("the hash is not that of the frozen pre-registration: nothing was read")
    sources = data.default_sources(args.store)
    for name in [args.set] if args.set else SETS:
        read_set(pre, frozen, name, args, sources)
    return 0


if __name__ == "__main__":
    sys.exit(main())
