"""Development run of turnover_continuation, 2011-01-03 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_turnover_continuation/run_dev.py [--stage check|probe|rank|run]

Order: data check (stop if it fails), look-ahead probe of every book (stop if it fails), the first
reading (rank correlations, before any book return), then the books. ``check``, ``probe`` and
``rank`` compute no book performance.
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

from tests_turnover_continuation import data, report, rule  # noqa: E402


def main(argv: list[str] | None = None):
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="turnover_continuation developer")
    parser.add_argument("--stage", choices=("check", "probe", "rank", "run"), default="run")
    parser.add_argument("--cuts", type=int, default=12)
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    folder.mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    if args.stage == "run" and (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    print(f"panel: {panel.prices.shape}, results from {panel.eval_start.date()}", flush=True)

    m, crosses, months = rule.build(panel)
    checked = data.check(panel, m, crosses, months)
    checked["problems"] = data.problems(checked)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print("data check ok", checked["to1"]["names_a_month"]["universe"], flush=True)
    if args.stage == "check":
        return checked

    if args.stage == "probe" or not (folder / "probes.json").exists() or args.overwrite:
        probe = report.probe_all(panel, cuts=args.cuts)
        report.write_json(folder / "probes.json", probe, overwrite=True)
    else:
        probe = json.loads((folder / "probes.json").read_text())
    failed = [p for p in probe if not p["ok"]]
    for p in failed:
        print(f"PROBE FAILED {p['book']}: {p['message']}")
    if failed:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} signals", flush=True)
    if args.stage == "probe":
        return report.probe_summary(probe)

    first = panel.eval_start
    ranks = report.rank_block(report.rank_series(m, months, first, panel.eval_end))
    report.write_json(folder / "first_reading.json", ranks, overwrite=True)
    for key, v in ranks.items():
        if key.endswith("month_1"):
            print(f"{key}: {v}", flush=True)
    if args.stage == "rank":
        return ranks

    out, _, _, _ = report.run_period(
        panel, pre, team=args.team, purpose="dev", other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "probe": report.probe_summary(probe), **out}
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary("development", out))
    return out


if __name__ == "__main__":
    main()
