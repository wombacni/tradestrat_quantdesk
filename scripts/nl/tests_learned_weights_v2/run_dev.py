"""Development run of learned_weights_v2: forecasts 2006-01-03 to 2018-12-31, fits from July 2001.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_learned_weights_v2/run_dev.py --check   (data check and probe only)
    <python> scripts/nl/tests_learned_weights_v2/run_dev.py

Order (fixed by the pre-registration):
0. the data check with the lists of rule R1 (carried holes) and rule R2 (every listed day move
   and its class), printed before any return; then the look-ahead probe (stop if either fails);
1. the stop statistic: the mean cross-sectional rank correlation between the least-shrunk learned
   forecast (the 60-month cell) and the fixed-sign composite, with the fitted weights and their
   signs. Above +0.9 the test stops with the outcome "learning changes nothing": no return of a
   forecast or book is computed, the three cells get a registry row without a number. A negative
   value is no stop;
2. to 6., only without a stop: monthly rank correlations (whole and split at 2011), weights and
   what the books hold, what remains after 12-1 momentum, turnover, and last the books (registry
   purpose dev for the three cells, robustness for the comparison and delisting rows).

The development period does not judge this version (survivors' panel): every development reading
is labelled so. Numbers go to docs/research/next-level/results/learned_weights_v2/
(stop_reading.json is written as soon as it exists), daily paths and the full data check to
data/store/nl_results/learned_weights_v2/ of the main checkout (never committed).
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

from tests_learned_weights_v2 import data, report, rule  # noqa: E402

OUTCOME_STOP = "learning changes nothing"
BIASED = ("development period: a panel of survivors before 2011 and incomplete before 2019; it "
          "favours a learner with free signs and counts neither for nor against (the locked "
          "period and the foreign set decide)")


def data_check(panel, private: Path) -> dict:
    """The check of the development window; the full table stays outside git."""
    checked = data.check(panel, dict(data.LAST_JOIN))
    report.write_json(private / "dev_data_check.json", checked, overwrite=True)
    listed = checked.get("rule_r2", [])
    return {"sessions": checked["sessions"], "members": checked["members"],
            "rule_r1": checked["rule_r1"],
            "rule_r2": [{"column": j["column"], "date": j["date"],
                         "raw_move": round(j["raw_move"], 2), "n": j["n"],
                         "volume_multiple": None if j["volume_multiple"] is None
                         else round(j["volume_multiple"], 1),
                         "class": j["class"]} for j in listed],
            "rule_r2_rescaled": sum(j["repaired"] for j in listed),
            "member_labels_without_series": checked.get("member_labels_without_series"),
            "problems": data.problems(checked)}


def print_data_rules(checked: dict) -> None:
    r1 = checked["rule_r1"]
    print(f"rule R1: {r1['holes_carried']} of {r1['holes_inside_a_series']} holes inside "
          f"delisted-set series carried, {r1['holes_left_longer_than_two_sessions']} hole days "
          f"left in {r1['columns_with_a_hole_left']} series; members carried on dates with ten "
          f"or more: {r1['dates_with_ten_or_more_members_carried']}; month ends: "
          f"{r1['month_ends_with_members_carried']}; fill days without a close: "
          f"{r1['fill_days_without_a_close_for_members']}")
    print(f"rule R2: {len(checked['rule_r2'])} listed moves, {checked['rule_r2_rescaled']} "
          "rescaled as splits")
    for j in checked["rule_r2"]:
        print(f"  {j['column']:<12} {j['date']}  move {j['raw_move']:+.2f}  n {j['n']}  "
              f"dollar volume x{j['volume_multiple']}  {j['class']}")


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
    parser.add_argument("--team", default="learned_weights_v2 developer")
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
    print_data_rules(checked)
    if checked["problems"]:
        raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    print(f"data check ok: {checked['members']['decision_months']} month ends, eligible "
          f"{checked['members']['eligible_min']} to {checked['members']['eligible_max']}, names "
          f"from the delisted set in "
          f"{checked['members']['months_with_names_from_the_delisted_set']} months")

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
    months = report.months_of(panel, model["market"], model["scored"])
    out = {"id": report.CANDIDATE, "parent": report.PARENT, "stage": "development",
           "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"],
           "code": report.code_state(),
           "period": [report.day_text(panel.eval_start), report.day_text(panel.eval_end)],
           "label": BIASED, "data_check": checked,
           "probe": {k: probe[k] for k in ("ok", "message", "cuts", "reacts_to", "warnings")}}
    out["stop_reading"] = report.stop_reading(panel, model, priors)
    out["weights"] = report.weights_block(model, priors, months)
    report.write_json(folder / "stop_reading.json",
                      {k: out[k] for k in ("id", "parent", "stage", "prereg_sha256", "period",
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
    out["rank_correlations_split"] = report.split_blocks(table, priors)
    out["turnover"] = report.turnover_block(model, months)
    report.write_json(folder / "readings_2_to_5.json",
                      {k: out[k] for k in ("id", "parent", "stage", "period", "label",
                                           "stop_reading", "rank_correlations",
                                           "rank_correlations_split", "weights", "turnover")},
                      overwrite=True)
    print(report.summary_lines("development, " + BIASED, {
        k: out[k] for k in ("rank_correlations", "rank_correlations_split", "weights",
                            "turnover")}))

    save = lambda name, got: report.save_paths(private, "dev", name, got)  # noqa: E731
    out["books"], out["registry_rows"] = report.books_reading(
        panel, books, pre, team=args.team, purpose="dev", other_purpose="robustness", save=save,
        factors=panel.extra.get("factors"))
    out["outcome"] = ("development read; it does not judge this version: the locked period and "
                      "the foreign set decide (falsified, pass or tie)")
    report.write_json(folder / "result.json", out, overwrite=args.overwrite)
    print(report.summary_lines("development", {"books": out["books"]}))
    print(f"numbers: {folder}\ndaily paths: {private}")
    return out


if __name__ == "__main__":
    main()
