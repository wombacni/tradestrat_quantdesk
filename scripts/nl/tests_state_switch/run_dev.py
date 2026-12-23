"""Development run of state_switch, 2016-01-04 to 2018-12-31.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_state_switch/run_dev.py [--stage check|probe|run] [--overwrite]

Order: the data check (stop if it fails), the look-ahead probe of every book (stop if it fails),
then the books, each with its registry row. ``--stage check`` and ``--stage probe`` stop after
their step and compute no performance. Numbers go to docs/research/next-level/results/
state_switch/, daily paths and the full data check to data/store/nl_results/state_switch/ (never
committed). The exposures and betas measured here are frozen in result.json (``frozen``).
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg  # noqa: E402

from tests_state_switch import data, report, rule  # noqa: E402


def check_summary(checked: dict) -> dict:
    return {**{k: v for k, v in checked.items() if k != "daily"},
            "daily": {n: {k: (len(v) if isinstance(v, list) else v) for k, v in d.items()}
                      for n, d in checked["daily"].items()},
            "problems": data.problems(checked)}


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="state_switch developer")
    parser.add_argument("--stage", choices=("check", "probe", "run"), default="run")
    parser.add_argument("--cuts", type=int, default=16)
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    if (pre.lag, pre.execution) != (0, "intraday_1540"):
        raise SystemExit("the pre-registration does not name the 15:40 form as the headline")
    folder, private = report.results_dir(), report.private_dir()
    private.mkdir(parents=True, exist_ok=True)
    if args.stage == "run" and (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_main)
    print(f"panel: {panel.prices.shape}, results {panel.eval_start.date()} to "
          f"{panel.eval_end.date()}", flush=True)
    checked = data.check(panel, rule.MAIN)
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    summary = check_summary(checked)
    report.write_json(folder / "data_check.json", summary, overwrite=True)
    if summary["problems"]:
        raise SystemExit(f"data check failed, nothing run: {summary['problems']}")
    print(f"data check ok: {summary['members']}", flush=True)
    if args.stage == "check":
        return summary

    probe = report.probe_all(panel, rule.MAIN, pre.grid, "1540", cuts=args.cuts)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    for p in failed:
        print(f"PROBE FAILED {p['book']} {p['form']} {p['params']}: {p['message']}")
    if failed:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probes ok for {len(probe)} books", flush=True)
    if args.stage == "probe":
        return {"probe": report.probe_summary(probe)}

    books = report.run_books(
        panel, rule.MAIN, grid=pre.grid, costs=report.costs_of(pre.costs, rule.MAIN),
        cash=pre.cash, form="1540", team=args.team, purpose="dev", other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "data_check": {k: summary[k] for k in ("sessions", "members",
                                                  "delisted_set_agreement", "problems")},
           "probe": report.probe_summary(probe)}
    out |= report.statistics(books, panel, pre=pre, probe_ok=report.intraday_ok(probe))
    out["frozen"] = books["frozen"]
    out["registry_rows"] = report.registry_rows()
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
