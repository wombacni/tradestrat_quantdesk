"""Development run of pre_announce, 2012-07-02 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_pre_announce/run_dev.py

Order: the look-ahead probe on a panel of every fifth ticker (stop if it fails), the data check
of the full development panel (stop if it fails), then both cells (registry purpose dev) and
every comparison row (purpose robustness). Numbers go to
docs/research/next-level/results/pre_announce/, daily paths and lists to
data/store/nl_results/pre_announce/ of the main checkout (never committed).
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

from tests_pre_announce import data, report, rule  # noqa: E402


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="pre_announce developer")
    parser.add_argument("--cuts", type=int, default=12)
    parser.add_argument("--probe-only", action="store_true")
    parser.add_argument("--data-only", action="store_true", help="probe and data check only")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not (args.overwrite or args.probe_only
                                                  or args.data_only):
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    probed = report.probe(guard.dev_panel(report.CANDIDATE, data.fetch_probe), cuts=args.cuts)
    report.write_json(folder / "probes.json", probed, overwrite=True)
    print(f"probe: {probed['message']}")
    if not probed["ok"]:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    if args.probe_only:
        return {}

    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    sched = rule.schedule(panel)
    checked = data.check(panel, sched)
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    found = data.problems(checked)
    if found:
        raise SystemExit(f"data check failed, nothing run: {found}")
    print(f"data check ok: {panel.prices.shape}, {checked['sessions']} sessions")
    if args.data_only:
        print(checked["per_month_by_year"])
        return checked

    books = report.run_books(
        panel, pre, sched, pre.costs, team=args.team, purpose="dev",
        other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    try:   # the registry rows are written: nothing after them may lose the numbers
        report.save_lists(private, "dev", books)
    except Exception as exc:
        print(f"lists not saved: {type(exc).__name__}: {exc}")
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": checked, "probe": probed}
    out |= report.statistics(books, panel, pre, float(pre.costs["bps"]["*"]))
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
