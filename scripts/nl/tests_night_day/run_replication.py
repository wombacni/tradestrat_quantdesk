"""The one read of ndx_daily_opens_2008_2018 (weak: survivors, daily opens).

Run by someone who did not develop the test; ``--check`` reads no price. The part of the day comes
from the committed PICK.json.

    <python> scripts/nl/tests_night_day/run_replication.py --reader NAME --hash SHA [--check]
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
    return [root / x for x in ("daily", "meta/ndx100_membership.csv")]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    output = f"replication_{data.SET_OPENS}.json"
    state, pick = preflight.preflight(args, "replication", output, files())
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}, part {pick}, "
              f"{state['rows_checked']} rows pass the bench); --check: nothing was read")
        return
    panel = guard.replication_panel(data.ID, args.hash, data.SET_OPENS, data.fetch_opens,
                                    args.reader)
    folder = report.results_dir()
    checked = data.check(panel, crosses=False)
    probes = report.run_probes(panel, bars=False)
    report.write_json(folder / "replication_checks.json", {"data": checked, "probes": probes})
    if checked["problems"] or not all(p["ok"] for p in probes.values()):
        raise SystemExit("data check or probe failed: no performance computed "
                         "(replication_checks.json)")
    out, daily = report.evaluate(panel, "replication", pick, team=args.reader)
    report.save(data.SET_OPENS, daily)
    report.write_json(folder / output, {
        "id": data.ID, "stage": "replication", "reader": args.reader, "prereg_sha256": args.hash,
        "code": state, **out})
    print(report.summary("replication", out))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
