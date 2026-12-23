"""Development run of season_sectors, 1998-12-22 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_season_sectors/run_dev.py

Order: the data check (stop if it fails), the look-ahead probe (stop if it fails), then the four
cells (registry purpose dev) and the comparison rows (purpose robustness), each with its registry
row. Numbers go to docs/research/next-level/results/season_sectors/, daily paths and the full data
check to data/store/nl_results/season_sectors/ of the main checkout (never committed).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_season_sectors import data, report  # noqa: E402


def data_check(private: Path) -> dict:
    """The check of the development window; the full table stays outside git."""
    checked = data.check(guard.dev_panel(report.CANDIDATE, data.fetch_check))
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    funds = checked["funds"]
    return {
        **{k: v for k, v in checked.items() if k != "funds"},
        "first_price": {name: f["first"] for name, f in funds.items()},
        "jump_days_above_15_percent": {n: len(f["jumps"]) for n, f in funds.items() if f["jumps"]},
        "jumps_on_a_split_or_dividend_day": sum(
            bool(j["split"] or j["dividend"]) for f in funds.values() for j in f["jumps"]),
        "dividend_share_a_year": {name: f["dividend_share_a_year"] for name, f in funds.items()},
        "problems": data.problems(checked),
    }


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="season_sectors developer")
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
    probe = report.probe_all(panel, report.FUNDS, pre.grid)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    if failed:
        for p in failed:
            print(f"PROBE FAILED {p['book']} {p['params']}: {p['message']}")
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} books")

    books = report.run_books(
        panel, report.FUNDS, grid=pre.grid, costs=report.costs_of(pre.costs, report.FUNDS),
        cash=pre.cash, lag=pre.lag, team=args.team, purpose="dev", other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": checked, "probe": report.probe_summary(probe)}
    out |= report.statistics(books, report.FUNDS, ppy=panel.ppy, factors=panel.extra["factors"],
                             pre=pre, periods=report.DEV_PERIODS)
    out["registry_rows"] = report.registry_rows()
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"registry rows of the candidate: {out['registry_rows']}")
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
