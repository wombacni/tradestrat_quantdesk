"""The one read of the locked period of night_day, 2023-01-03 to 2026-12-11.

Run by someone who did not develop the test; ``--check`` reads no price. The part of the day comes
from the committed PICK.json.

    <python> scripts/nl/tests_night_day/run_locked.py --reader NAME --hash SHA [--check]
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

from tests_night_day import data, preflight, report  # noqa: E402


def files() -> list:
    root = data.store_dir()
    return [root / x for x in ("ext/databento/crosses.parquet", "ext/databento/bars", "daily",
                                 "meta/ndx100_membership.csv")]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    output = "result_locked.json"
    state, pick = preflight.preflight(args, "locked", output, files())
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}, part {pick}, "
              f"{state['rows_checked']} rows pass the bench); --check: nothing was read")
        return
    panel = guard.locked_panel(data.ID, args.hash, data.fetch_main, args.reader)
    folder = report.results_dir()
    checked = data.check(panel, crosses=True)
    probes = report.run_probes(panel, bars=True)
    report.write_json(folder / "locked_checks.json", {"data": checked, "probes": probes})
    if checked["problems"] or not all(p["ok"] for p in probes.values()):
        raise SystemExit("data check or probe failed: no performance computed "
                         "(locked_checks.json)")
    out, daily = report.evaluate(panel, "locked", pick, team=args.reader)
    report.save("locked", daily)
    report.write_json(folder / output, {
        "id": data.ID, "stage": "locked", "reader": args.reader, "prereg_sha256": args.hash,
        "code": state, **out})
    print(report.summary("locked", out))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
