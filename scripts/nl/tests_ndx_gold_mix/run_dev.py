"""Development run of ndx_gold_mix, 2004-11-18 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_gold_mix/run_dev.py

Order: the data check (stop if it fails), the look-ahead probe (stop if it fails), then the
twelve plain cells (registry purpose dev), the twelve 1.3 cells and the comparison rows (purpose
robustness), each with its registry row, and the stored paths of comparison 6. Numbers go to
docs/research/next-level/results/ndx_gold_mix/, daily paths and the full data check to
data/store/nl_results/ndx_gold_mix/ of the main checkout (never committed).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg  # noqa: E402

from tests_ndx_gold_mix import data, report  # noqa: E402


def data_check(private: Path) -> dict:
    """The check of the development window; the full table stays outside git."""
    checked = data.check(guard.dev_panel(report.CANDIDATE, data.fetch_check))
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    funds = checked["funds"]
    return {
        **{k: v for k, v in checked.items() if k != "funds"},
        "first_price": {name: f["first"] for name, f in funds.items()},
        "jump_days_above_15_percent": {n: len(f["jumps"]) for n, f in funds.items() if f["jumps"]},
        "dividend_days": {name: f["dividends"] for name, f in funds.items()},
        "dividend_share_a_year": {name: f["dividend_share_a_year"] for name, f in funds.items()},
        "problems": data.problems(checked),
    }


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="ndx_gold_mix developer")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    checked = data_check(private)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print(f"data check ok: {checked['sessions']} sessions from {checked['window'][0]}")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    probe = report.probe_all(panel, report.FUNDS, pre.grid, pre.lag)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['book']} {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} books (all calendar-only: "
          f"{not report.probe_summary(probe)['react_to_prices']})")

    books = report.run_books(
        panel, report.FUNDS, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash,
        lag=pre.lag, team=args.team, purpose="dev", other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": checked, "probe": report.probe_summary(probe)}
    out |= report.statistics(books, report.FUNDS, ppy=panel.ppy, factors=panel.extra["factors"],
                             pre=pre)
    mix = report.held_days(books["cells"].average.daily)
    out["references"] = report.reference_block("dev", mix, panel.ppy, team=args.team)
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    for name, row in out["references"].items():
        print(f"reference {name}: {row.get('error') or row['reference']['sharpe']}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
