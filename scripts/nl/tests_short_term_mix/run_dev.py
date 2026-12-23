"""Development run of short_term_mix, 2011-01-03 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_short_term_mix/run_dev.py [--stage check|probe|run] [--overwrite]

Order: data check (stop if it fails), look-ahead probe of every book (stop if it fails), the rank
correlations (written before any book return), then the books. ``check`` and ``probe`` compute no
performance. Numbers go to docs/research/next-level/results/short_term_mix/, daily paths to
data/store/nl_results/short_term_mix/.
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

from tests_short_term_mix import data, report, rule  # noqa: E402


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="short_term_mix developer")
    parser.add_argument("--stage", choices=("check", "probe", "run"), default="run")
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

    m = rule.market_of(panel)
    checked = data.check(panel, m, rule.cross_sections(m))
    checked["problems"] = data.problems(checked)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print("data check ok", checked["names_a_month"]["universe"], flush=True)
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
        return {"probe": probe}

    def reading(found: dict) -> None:
        report.write_json(folder / "rank_correlations.json", found, overwrite=True)
        print(json.dumps(found, indent=1, default=str), flush=True)

    out, _, _ = report.run_period(
        panel, pre, team=args.team, purpose="dev", other_purpose="robustness",
        on_reading=reading,
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "probe": {"signals": len(probe), "all_ok": not failed,
                     "warnings": sorted({w for p in probe for w in p["warnings"]})}, **out}
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary("development", out))
    return out


if __name__ == "__main__":
    main()
