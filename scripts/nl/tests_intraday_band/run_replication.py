"""The one read of the DAX set of intraday_band (CFD bid minute bars, 2013-10 to 2026-12). Run by
someone who did not develop the test; ``--check`` reads nothing.

    <python> scripts/nl/tests_intraday_band/run_replication.py --set dax_cfd_2013_2026 \\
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

from tests_intraday_band import data, preflight, report  # noqa: E402


def files() -> list:
    return [data.store_dir() / "intraday" / "_iGDAXI" / f"{y}.parquet" for y in range(2013, 2027)]


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--set", dest="name", required=True, choices=[data.SET_DAX])
    parser.add_argument("--reader", required=True)
    parser.add_argument("--hash", required=True)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    output = f"replication_{args.name}.json"
    state = preflight.preflight(args, "replication", output, files(), args.check)
    if args.check:
        print(f"preflight ok (commit {state['commit'][:12]}); --check: nothing was read")
        return
    panel = guard.replication_panel(data.ID, args.hash, args.name, data.fetch_dax, args.reader)
    folder, private = report.results_dir(), report.private_dir()
    checked = data.check(panel, (data.DAX,), report.rule.CONFIG["dax"]["open"])
    checked["problems"] = data.problems(checked, (data.DAX,))
    probes = report.run_probes(panel, "dax")
    report.write_json(folder / "replication_checks.json", {"data": checked, "probes": probes})
    if checked["problems"] or not all(v["ok"] for v in probes.values()):
        raise SystemExit("data check or probe failed: no performance computed")
    out, saved = report.evaluate(panel, "dax", "replication", team=args.reader)
    report.save(private, args.name, saved)
    report.write_json(folder / output, {
        "id": data.ID, "stage": f"replication {args.name}", "reader": args.reader,
        "prereg_sha256": args.hash, "code": state, **out})
    print(report.summary(args.name, out))


if __name__ == "__main__":
    main()
