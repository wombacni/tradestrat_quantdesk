"""Development run of learned_weights: forecasts 2006-01-03 to 2018-12-31, fits from July 2001.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_learned_weights/run_dev.py --check     (data check and probe only)
    <python> scripts/nl/tests_learned_weights/run_dev.py

Order (fixed by the pre-registration):
0. the data check and the look-ahead probe (stop if either fails; no performance before);
1. the stop statistic: the mean cross-sectional rank correlation between the least-shrunk learned
   forecast (the 60-month cell) and the equal-weight composite, with the fitted weights. If it is
   above 0.9 the test stops with the outcome "learning changes nothing": no return of a forecast
   or book is computed, the three cells get a registry row without a number;
2. to 6., only without a stop: monthly rank correlations, weights, what remains after 12-1
   momentum, turnover, and last the books (registry purpose dev for the three cells, robustness
   for the comparison rows).

Numbers go to docs/research/next-level/results/learned_weights/ (stop_reading.json is written as
soon as it exists), daily paths and the full data check to
data/store/nl_results/learned_weights/ of the main checkout (never committed).
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, registry  # noqa: E402

from tests_learned_weights import data, report, rule  # noqa: E402

OUTCOME_STOP = "learning changes nothing"


def data_check(panel, private: Path) -> dict:
    """The check of the development window; the full table stays outside git."""
    checked = data.check(panel, dict(data.LAST_JOIN))
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    jumps = checked.get("listed_jumps_delisted_set", [])
    return {"sessions": checked["sessions"], "members": checked["members"],
            "listed_jumps_delisted_set": len(jumps),
            "listed_jumps_set_to_zero": sum(j["set_to_zero"] for j in jumps),
            "member_labels_without_series": checked.get("member_labels_without_series"),
            "problems": data.problems(checked)}


def register_stop(panel, pre, team: str) -> int:
    """The registry rows of a test that stopped before any return: one per cell, no number."""
    rows = []
    period = (panel.eval_start, panel.eval_end)
    for m in report.priors_of(pre):
        info = engine.RunInfo(team=team, candidate=report.CANDIDATE, hypothesis_id="H1",
                              purpose="dev", params={"prior_months": m},
                              note=f"stopped by the first falsifier ({OUTCOME_STOP}): no return "
                                   "of a forecast or book was computed")
        rows.append((info, panel.dataset, period, None))
    return len(registry.record_many(rows))


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--team", default="learned_weights developer")
    parser.add_argument("--cuts", type=int, default=8, help="cut dates of the look-ahead probe")
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result.json")
    parser.add_argument("--check", action="store_true",
                        help="data check and look-ahead probe only: no reading, no registry row")
    args = parser.parse_args(argv)

    pre, frozen = prereg.require_frozen(report.CANDIDATE)
    priors = report.priors_of(pre)
    folder, private = report.results_dir(), report.private_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit("result.json exists: nothing run (--overwrite for a rerun)")

    clock = time.time()
    panel = guard.dev_panel(report.CANDIDATE, data.fetch)
    print(f"panel: {panel.prices.shape}, {time.time() - clock:.0f} s")
    checked = data_check(panel, private)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print(f"data check ok: {checked['members']['decision_months']} month ends, eligible "
          f"{checked['members']['eligible_min']} to {checked['members']['eligible_max']}")

    clock = time.time()
    probe = report.probe(panel, priors, cuts=args.cuts)
    report.write_json(folder / "probes.json", probe, overwrite=True)
    if not probe["ok"]:
        raise SystemExit(f"look-ahead probe failed: no performance is computed: "
                         f"{probe['message']}")
    print(f"probe ok ({probe['message']}), {time.time() - clock:.0f} s")
    if args.check:
        print(f"--check: no reading was made. Year ends: {checked['members']['year_ends']}")
        return {"data_check": checked, "probe": probe}

    books, model = rule.us_books(panel, priors)
    out = {"id": report.CANDIDATE, "stage": "development", "prereg_sha256": pre.sha256,
           "frozen_commit": frozen["commit"], "code": report.code_state(),
           "period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
           "data_check": checked,
           "probe": {k: probe[k] for k in ("ok", "message", "cuts", "reacts_to", "warnings")}}
    out["stop_reading"] = report.stop_reading(panel, model, priors)
    out["weights"] = report.weights_block(model, priors)
    report.write_json(folder / "stop_reading.json",
                      {k: out[k] for k in ("id", "stage", "prereg_sha256", "period",
                                           "stop_reading", "weights")}, overwrite=True)
    print(report.summary_lines("development", out))

    if out["stop_reading"]["stop"]:
        out["outcome"] = OUTCOME_STOP
        out["registry_rows"] = register_stop(panel, pre, args.team)
        out["note"] = ("stopped by the first falsifier before any return of a forecast or book "
                       "was computed; the locked, foreign and OSAP data stay unread")
        report.write_json(folder / "result.json", out, overwrite=args.overwrite)
        print(f"STOP: {OUTCOME_STOP}. numbers: {folder}")
        return out

    table = report.rank_table(panel, model, priors)
    private.mkdir(parents=True, exist_ok=True)
    table.to_parquet(private / "dev_rank_correlations.parquet")
    out["rank_correlations"] = report.rank_block(table, priors)
    report.write_json(folder / "readings_2_to_4.json",
                      {k: out[k] for k in ("id", "stage", "period", "stop_reading",
                                           "rank_correlations", "weights")}, overwrite=True)
    print(report.summary_lines("development", {"rank_correlations": out["rank_correlations"]}))

    save = lambda name, got: report.save_paths(private, "dev", name, got)  # noqa: E731
    ran = report.run_books(panel, books, pre, team=args.team, purpose="dev",
                           other_purpose="robustness", on_result=save)
    rows = len(priors) + len(report.COMPARISONS)
    out["books"] = report.book_block(ran, panel.ppy, panel.extra.get("factors"))
    ended = sum(len(report.delisted_while_held(ran[rule.cell_name(m)])) for m in priors)
    out["books"]["series_that_ended_while_held"] = ended
    if ended:
        beside = report.run_beside(panel, books, pre, team=args.team, purpose="robustness",
                                   on_result=save)
        out["books"]["headline_with_delisting_at_zero"] = report.path_block(beside.daily,
                                                                           panel.ppy)
        rows += 1
    out["registry_rows"] = rows
    out["outcome"] = "development read; the locked period decides (pass, tie or hurts)"
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", {"books": out["books"]}))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
