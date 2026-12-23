"""Development run of reversal_open_funds, 2008-01-02 to 2021-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reversal_open_funds/run_dev.py [--probe-only]

Order: data check (stop if it fails), look-ahead probe (stop if it fails), the two cells
(registry purpose dev), the comparison rows (purpose robustness). Numbers go to
docs/research/next-level/results/reversal_open_funds/, daily paths and the full data check to
data/store/nl_results/reversal_open_funds/ (never committed). The exposures and betas measured
here are frozen in result.json (``frozen``) for run_locked.py.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import confirm, engine, guard, prereg, probes, tier, validate  # noqa: E402

from tests_reversal_open_funds import data, report, rule  # noqa: E402


def probe_all(panel, grid: dict) -> list[dict]:
    """The bench's look-ahead probe on the orders decided at each close, one per cell."""
    out = []
    for i, cell in enumerate(validate.grid_cells(grid)):
        got = probes.lookahead(rule.decisions, panel, cell, cuts=24, seed=report.SEED + i)
        out.append({"params": cell, "ok": got.ok, "passed": got.passed, "reacts": got.reacts,
                    "message": got.message(), "warnings": got.warnings,
                    "errors": got.errors[:5], "cuts": len(got.cuts)})
    return out


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="reversal_open_funds developer")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    parser.add_argument("--probe-only", action="store_true",
                        help="data check and probe, then stop: no performance, no registry row")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_main)
    checked = data.check(panel)
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    bad = data.problems(checked)
    if bad:
        raise SystemExit(f"data check failed, nothing run: {bad}")
    print(f"data check ok: {panel.eval_start.date()} to {panel.eval_end.date()}", flush=True)

    probe = probe_all(panel, pre.grid)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    if not all(p["ok"] for p in probe):
        raise SystemExit(f"look-ahead probe failed, no performance: {probe}")
    print("probe ok", flush=True)
    if args.probe_only:
        return {}

    costs = engine.Costs(**pre.costs)
    books = report.run_books(
        panel, grid=pre.grid, costs=costs, cash=pre.cash, team=args.team, purpose="dev",
        other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_problems": bad, "probe_ok": True}
    out |= report.statistics(books, panel)

    head = validate.headline(pre, books["cells"])
    spy = books["spy"].daily["net"]
    inputs = tier.from_results(pre, head, books["cells"], benchmark=spy, prior_confirmed=None,
                               tradable_declared=None)
    inputs = report.with_dsr(inputs, head.daily["excess"], panel.ppy)
    out["tier_so_far"] = tier.check(inputs)
    out["confirmatory"] = confirm.confirmatory_p(pre, head, benchmark=spy)
    out["deflated_sharpe_line"] = report.line_dsr(head.daily["excess"], panel.ppy)
    gap, twin = out["against"]["next_close"], out["against"]["twin"]
    out["falsifiers"] = {
        "1_next_close_development": {"falsified": not gap["positive"],
                                     "mean_a_year": gap["mean_a_year"], "t": gap["t"]},
        "2_equal_weight_locked": "not read; the development analogue is "
                                 f"{twin['sharpe_diff']:+.2f} of excess Sharpe",
        "3_replication": "not read"}
    out["frozen"] = {"exposure": books["own_exposure"], "beta": books["own_beta"],
                     "note": "run_locked.py holds the equal weight and SPY at these levels"}
    out["registry_rows"] = report.registry_rows()
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"engine check: {out['engine_check_max_abs_daily_gap']}")
    print(f"registry rows: {out['registry_rows']}\nnumbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
