"""The one read of the locked period of orb_in_play, 2023-01-03 to 2026-12-22. Run by
someone who did not develop the test; ``--check`` reads nothing and also runs the engine's own
check on every registry row.

    <python> scripts/nl/tests_orb_in_play/run_locked.py --reader NAME --hash SHA [--check]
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

from tests_orb_in_play import data, preflight, report  # noqa: E402

OUTPUT = "result_locked.json"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    state = preflight.preflight(args, "locked", OUTPUT, report.STOCKS, args.check)
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}); --check: nothing was read")
        return
    panel = guard.locked_panel(data.ID, args.hash, data.fetch_locked, args.reader)
    folder, private = report.results_dir(), report.private_dir()
    checked = data.check(panel)
    checked["problems"] = data.problems(checked)
    probed = report.run_probe(report.PROBE_NAMES, panel.prices.index[0], panel.eval_start,
                              panel.eval_end)
    report.write_json(folder / "locked_checks.json", {"data": checked, "probes": probed})
    if checked["problems"] or not probed["ok"]:
        raise SystemExit("data check or probe failed: no performance computed")
    out, frames = report.evaluate(panel, report.STOCKS, "locked", team=args.reader)
    report.save(private, "locked", frames)
    report.write_json(folder / OUTPUT, {
        "id": data.ID, "stage": "locked", "reader": args.reader, "prereg_sha256": args.hash,
        "code": state, **out})
    print(report.summary("locked", out))
    print("falsifiers:", out.get("falsifiers", "judged on the locked period only"))


if __name__ == "__main__":
    main()
