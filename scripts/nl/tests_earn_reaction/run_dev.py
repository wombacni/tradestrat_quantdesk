"""Development run of earn_reaction, 2012-01-03 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_earn_reaction/run_dev.py

Order: the look-ahead probe on a panel of every fifth ticker (stop if it fails), the data check
of the full development panel (stop if it fails), then the three cells (registry purpose dev) and
the comparison rows (purpose robustness), each with its registry row. Numbers go to
docs/research/next-level/results/earn_reaction/, daily paths, trades and event lists to
data/store/nl_results/earn_reaction/ of the main checkout (never committed).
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

from tests_earn_reaction import data, report  # noqa: E402


def probe(folder: Path, cuts: int) -> list[dict]:
    """The probe on the reduced panel: same code, every fifth ticker."""
    panel = guard.dev_panel(report.CANDIDATE, data.fetch_probe)
    rows = report.probe_all(panel, cuts=cuts)
    report.write_json(folder / "probes.json", {"panel": list(panel.prices.shape), "rows": rows},
                      overwrite=True)
    return rows


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="earn_reaction developer")
    parser.add_argument("--cuts", type=int, default=12)
    parser.add_argument("--probe-only", action="store_true", help="probe, then stop")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite and not args.probe_only:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    rows = probe(folder, args.cuts)
    failed = [p for p in rows if not p["ok"]]
    for p in failed:
        print(f"PROBE FAILED {p['signal']} {p['params']}: {p['message']}")
    if failed:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(rows)} signals")
    if args.probe_only:
        return {}

    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    checked = data.check(panel)
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    found = data.problems(checked)
    if found:
        raise SystemExit(f"data check failed, nothing run: {found}")
    print(f"data check ok: {panel.prices.shape}, {checked['sessions']} sessions")

    books = report.run_books(
        panel, pre, team=args.team, purpose="dev", other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    try:   # the registry rows are written: nothing after them may lose the numbers
        report.save_lists(private, "dev", books)
    except Exception as exc:
        print(f"event lists not saved: {type(exc).__name__}: {exc}")
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": checked, "probe": report.probe_summary(rows)}
    out |= report.statistics(books, panel, pre=pre)
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
