"""The one read of the set iwm_dia_2018_2026 of band_stocks. Run by someone who did not develop
the test; ``--check`` reads nothing.

    <python> scripts/nl/tests_band_stocks/run_replication.py --set iwm_dia_2018_2026 \
        --reader NAME --hash SHA [--check]
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard  # noqa: E402

from tests_band_stocks import checks, data, report  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", dest="name", required=True, choices=[data.SET_REP])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    output = f"replication_{args.name}.json"
    state = checks.preflight(args, "replication", output, args.check)
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}); --check: nothing was read")
        return
    panel = guard.replication_panel(data.ID, args.hash, args.name, data.fetch_funds, args.reader)
    folder = report.results_dir()
    cube = report.cube_of(panel)
    days = report.window(panel, cube)
    checked = report.data_check(cube, days)
    probes = checks.run_probes(panel, cube, days, funds=True)
    report.write_json(folder / "replication_checks.json", {"data": checked, "probes": probes})
    if checked["non_positive_prices"] or not all(v["ok"] for v in probes.values()):
        raise SystemExit("data check or probe failed: no performance computed")
    out, saved = report.evaluate(panel, "replication", team=args.reader, funds=True, cube=cube)
    report.save(report.private_dir(), args.name, saved)
    report.write_json(folder / output, {
        "id": data.ID, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": args.hash, "code": state, **out})
    print(report.summary(args.name, out))


if __name__ == "__main__":
    main()
