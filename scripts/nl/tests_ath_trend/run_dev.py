"""Development run of ath_trend, 2005-01-03 to 2018-12-31 (history from 2000 as warm-up).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ath_trend/run_dev.py --check       (data check and probe only)
    <python> scripts/nl/tests_ath_trend/run_dev.py

Order: the data check of the development panel (stop if it fails), the look-ahead probe on every
decision of the rule (stop if it fails), then the three cells (registry purpose dev) and the
comparison rows (purpose robustness), each with its registry row. Numbers go to
docs/research/next-level/results/ath_trend/, daily paths and trade lists to
data/store/nl_results/ath_trend/ of the main checkout (never committed).

The development period shows and does not judge: before 2016 every series that can signal is a
survivor. The locked period decides (run_locked.py, for the reader).
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_ath_trend import data, report  # noqa: E402


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="ath_trend developer")
    parser.add_argument("--cuts", type=int, default=8)
    parser.add_argument("--check", action="store_true", help="data check and probe, then stop")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    parser.add_argument("--reuse-probe", action="store_true",
                        help="take probes.json of an earlier run on the same panel (the probe "
                             "takes 12 minutes; only where rule.signal is unchanged since)")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite and not args.check:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    checked = data.check(panel, dict(data.LAST_JOIN))
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    report.write_json(folder / "dev_data_check.json", checked, overwrite=True)
    found = data.problems(checked)
    if found:
        raise SystemExit(f"data check failed, nothing run: {found}")
    print(f"data check ok: {panel.prices.shape}, first signal {checked['bars']['first_signal']}")

    earlier = folder / "probes.json"
    if args.reuse_probe and earlier.exists() \
            and json.loads(earlier.read_text())["panel"] == list(panel.prices.shape):
        rows = json.loads(earlier.read_text())["rows"]
        print("probe: the rows of the earlier run on this panel are used")
    else:
        rows = report.probe_all(panel, cuts=args.cuts)
        report.write_json(earlier, {"panel": list(panel.prices.shape), "rows": rows},
                          overwrite=True)
    failed = [p for p in rows if not p["ok"]]
    for p in failed:
        print(f"PROBE FAILED {p['signal']} {p['params']}: {p['message']}")
    if failed:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(rows)} decisions")
    if args.check:
        return {}

    books = report.run_books(
        panel, pre, team=args.team, purpose="dev", other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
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
