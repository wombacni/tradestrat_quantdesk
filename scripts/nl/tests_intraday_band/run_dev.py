"""Development run of intraday_band, 2016-01-04 to 2021-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_intraday_band/run_dev.py [--probe-only]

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

from tests_intraday_band import data, report  # noqa: E402


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--probe-only", action="store_true",
                        help="data check and probes, then stop: no performance, no registry row")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(data.ID)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run")

    panel = guard.dev_panel(data.ID, data.fetch_main)
    checked = data.check(panel, data.US, report.rule.CONFIG["us"]["open"])
    checked["last_bar_against_official_close_bp"] = data.raw_close_gap(panel, panel.eval_end)
    checked["problems"] = data.problems(checked, data.US)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print("data check ok", flush=True)

    probes = report.run_probes(panel, "us")
    report.write_json(folder / "probes.json", probes, overwrite=True)
    failed = [k for k, v in probes.items() if not v["ok"]]
    if failed:
        raise SystemExit(f"look-ahead probe failed ({failed}): no performance is computed")
    print(f"probes ok for {len(probes)} books", flush=True)
    if args.probe_only:
        return

    out, saved = report.evaluate(panel, "us", "dev")
    report.save(private, "dev", saved)
    frame = registry.read()
    own = frame[frame["candidate"] == data.ID]
    report.write_json(folder / "result.json", {
        "id": data.ID, "stage": "development", "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "code": report.code_state(),
        "probes_ok": True, **out, "registry_rows": int(len(own))}, overwrite=args.overwrite)
    print(report.summary("development", out))
    print(report.rounded(report.json_safe(out["diagnostics"]), 4))
    print("falsifiers:", out["falsifiers"])


if __name__ == "__main__":
    main()
