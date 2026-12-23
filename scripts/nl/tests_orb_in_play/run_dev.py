"""Development run of orb_in_play, May 2018 to 30 Dec 2022.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_orb_in_play/run_dev.py [--probe-only]

Order: look-ahead probe (stop if it fails), data check (stop if it fails), then every registered
row with its registry row. Uncommitted code is refused (not for --probe-only).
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

from tests_orb_in_play import data, report  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--probe-only", action="store_true",
                        help="probe and data check, then stop: no performance, no registry row")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(data.ID)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists():
        raise SystemExit("result.json exists: nothing run")
    state = report.code_state()
    if state["uncommitted"] and not args.probe_only:
        raise SystemExit(f"uncommitted code, nothing run: {state['uncommitted']}")

    probed = report.run_probe(report.PROBE_NAMES, None, pre.dev_start, pre.dev_end)
    report.write_json(folder / "probes.json", probed, overwrite=True)
    if not probed["ok"]:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print("probe ok", flush=True)
    panel = guard.dev_panel(data.ID, data.fetch_dev)
    checked = data.check(panel)
    checked["problems"] = data.problems(checked)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    print(checked, flush=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    if args.probe_only:
        return

    out, frames = report.evaluate(panel, report.STOCKS, "dev")
    report.save(private, "dev", frames)
    own = registry.read()
    report.write_json(folder / "result.json", {
        "id": data.ID, "stage": "development", "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "code": state, "probes_ok": True, **out,
        "registry_rows": int((own["candidate"] == data.ID).sum())})
    print(report.summary("development", out))
    print(report.rounded(out["diagnostics"], 4))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
