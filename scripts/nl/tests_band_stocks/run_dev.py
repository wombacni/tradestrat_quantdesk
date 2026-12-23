"""Development run of band_stocks, May 2018 to 2022-12-30.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_band_stocks/run_dev.py [--probe-only]

Order: data check (stop if it fails), look-ahead probes (stop if one fails), then every
registered row with its registry row.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg, registry  # noqa: E402

from tests_band_stocks import checks, data, report  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--probe-only", action="store_true",
                        help="data check and probes, then stop: no performance, no registry row")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(data.ID)
    folder = report.results_dir()
    if (folder / "result.json").exists():
        raise SystemExit("result.json exists: nothing run")
    state = report.code_state()
    if state["uncommitted"] and not args.probe_only:
        raise SystemExit(f"uncommitted code, nothing run: {state['uncommitted']}")

    panel = guard.dev_panel(data.ID, data.fetch_main)
    cube = report.cube_of(panel)
    days = report.window(panel, cube)
    checked = report.data_check(cube, days)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    print(checked, flush=True)
    if checked["non_positive_prices"]:
        raise SystemExit("data check failed, nothing run")

    probes = checks.run_probes(panel, cube, days)
    report.write_json(folder / "probes.json", probes, overwrite=True)
    failed = [k for k, v in probes.items() if not v["ok"]]
    if failed:
        raise SystemExit(f"look-ahead probe failed ({failed}): no performance is computed")
    print("probes ok", flush=True)
    if args.probe_only:
        return

    out, saved = report.evaluate(panel, "dev", cube=cube)
    report.save(report.private_dir(), "dev", saved)
    out["deflated_sharpe"] = report.deflated(saved["daily"]["headline"])
    frame = registry.read()
    report.write_json(folder / "result.json", {
        "id": data.ID, "stage": "development", "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "code": state, "probes_ok": True, **out,
        "registry_rows": int((frame["candidate"] == data.ID).sum())})
    print(report.summary("development", out))
    print(report.rounded(report.parent.json_safe(out["diagnostics"]), 4))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
