"""Development of slope_rank (2002-01-02 to 2018-12-31): data check, look-ahead probe, runs.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_slope_rank/run_dev.py [--stage check|probe|run] [--overwrite]

Numbers: docs/research/next-level/results/slope_rank/; daily paths, holdings and the full data
check: data/store/nl_results/slope_rank/ (never committed).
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

from tests_slope_rank import data, report  # noqa: E402

SPEC = report.US


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="slope_rank developer")
    parser.add_argument("--stage", choices=("check", "probe", "run"), default="run")
    parser.add_argument("--cuts", type=int, default=8)
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    folder, private = report.results_dir(), report.private_dir()
    folder.mkdir(parents=True, exist_ok=True)
    private.mkdir(parents=True, exist_ok=True)
    if args.stage == "run" and (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    panel = guard.dev_panel(report.CANDIDATE, data.fetch_sp500)
    print(f"panel: {panel.prices.shape}, {panel.prices.index[0].date()} to "
          f"{panel.prices.index[-1].date()}, results from {panel.eval_start.date()}", flush=True)
    checked = data.check(panel, SPEC.first_fill)
    checked["problems"] = data.problems(checked)
    r2 = data.LAST_JOIN["r2"]
    checked["r2"] = {"listed": len(r2), "repaired": sum(x["repaired"] for x in r2)}
    checked["member_intervals_without_series"] = int(data.LAST_JOIN["missing"]["label"].nunique())
    data.LAST_JOIN["sources"].to_csv(private / "dev_sources.csv", index=False)
    report.write_json(private / "dev_data_check.json", {**checked, "r2_list": r2}, overwrite=True)
    report.write_json(folder / "data_check.json", checked, overwrite=True)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print("data check ok", flush=True)
    if args.stage == "check":
        return checked

    probe = report.probe_all(panel, SPEC, cuts=args.cuts)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    failed = [p for p in probe if not p["ok"]]
    for p in failed:
        print(f"PROBE FAILED {p['book']} {p['phase']}: {p['message']}")
    if failed:
        raise SystemExit("look-ahead probe failed: no performance is computed")
    print(f"probe ok for {len(probe)} signals", flush=True)
    if args.stage == "probe":
        return {"probe": report.probe_summary(probe)}

    books = report.run_books(
        panel, SPEC, pre_costs=pre.costs, cash=pre.cash, team=args.team, purpose="dev",
        other_purpose="robustness",
        on_result=lambda name, got: report.save_paths(private, "dev", name, got))
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "counts_for_or_against": False,
           "frozen_exposure_for_the_locked_period": books["exposure_used"],
           "data_check": {k: checked[k] for k in ("sessions", "members", "r2",
                                                  "delisted_set_agreement")},
           "probe": report.probe_summary(probe)}
    out |= report.statistics(books, SPEC, ppy=panel.ppy, factors=panel.extra["factors"])
    out["falsifiers_state_not_counted"] = report.falsifiers(out)
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", out))
    return out


if __name__ == "__main__":
    main()
