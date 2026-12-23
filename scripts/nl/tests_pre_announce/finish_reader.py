"""Reader's finishing step for pre_announce: result_locked.json, result_replication.json,
result_tier.json and the site record, all from the SAVED paths and numbers of run_dev.py,
run_locked.py and run_replication.py.

No strategy is run and bench.guard is not called: nothing is read a second time and no registry
row is written.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_pre_announce/finish_reader.py [--record]

Written by the reader after the reads (23 Dec 2026); not part of the code frozen for them.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, record, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_pre_announce import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-sonnet-pre_announce"
NUMBERS = report.results_dir()
NO_HELD = "rebuilt from saved paths (holdings were not saved)"


def load(name: str) -> dict:
    return json.loads((NUMBERS / f"{name}.json").read_text())


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def grid_of(label: str, pre, source: dict) -> engine.GridResult:
    daily = lib.split_keys(saved(f"{label}_cells_daily"))
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=label,
                          params={}, note=NO_HELD)
    settings = {k: v for k, v in source["settings"].items() if k != "cells"}
    cells = [{"conc_years": c} for c in pre.grid["conc_years"]]
    empty = pd.DataFrame(index=daily["average"].index)
    results = [lib.rebuild_result(daily[engine.combo_key(c)], empty, settings,
                                  dataset=pre.dataset, info=info) for c in cells]
    grid = engine.collect(cells, results, info)
    lib.assert_same(0.0, (grid.average.daily["net"] - daily["average"]["net"]).abs().max(),
                    f"{label} average", 1e-12)
    lib.assert_same(source["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-5)
    return grid


def baseline_net(label: str) -> pd.Series:
    return saved(f"{label}_baseline_daily")["average"]["net"]


def falsifiers_of(locked: dict, repl: dict) -> dict:
    v = locked["verdict"]
    return {
        "1_expected_not_above_non_announcers": {
            "met": v["1_would_be_falsified"],
            "pooled_difference_a_month": v["1_pooled_difference_all_regular"]},
        "2_book_not_above_baseline_15bp": {
            "met": v["2_would_be_falsified"],
            "book_minus_baseline_a_year": v["2_book_minus_baseline_mean_a_year_15bp"]},
        "3_top_fifth_not_above_all_regular": {
            "met": v["3_would_be_falsified"],
            "top_fifth_difference_a_month": v["3_top_fifth_difference_mean_of_cells"],
            "all_regular_difference_a_month": v["1_pooled_difference_all_regular"]},
        "4_large_band_difference_not_positive": {
            "met": repl["verdict"]["4_falsified"],
            "pooled_difference_a_month": repl["verdict"]["4_pooled_difference_all_regular"],
            "t": repl["verdict"]["t"]},
    }


def period(src: dict) -> dict:
    three = ("cagr", "sharpe", "lo", "hi", "largest_loss", "mean_exposure")
    pick = lambda block: {k: block[k] for k in three if k in block}  # noqa: E731
    return {
        "window": src["window"],
        "book_grid_average": pick(src["headline_grid_average"]),
        "baseline": pick(src["baseline_grid_average"]),
        "spy": pick(src["spy"]), "iwm": pick(src["iwm"]),
        "book_minus_baseline": src["costs"],
        "all_expected": pick(src["all_expected"]["average"]),
        "control_non_announcers": pick(src["control"]["average"]),
        "readings": src["readings"], "hindsight": src["hindsight"],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()

    pre, frozen = prereg.require_frozen(CANDIDATE)
    d, lk, fr = load("result"), load("locked"), load("replication")
    dev, locked = grid_of("dev", pre, d), grid_of("locked", pre, lk)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    base = {"dev": baseline_net("dev"), "locked": baseline_net("locked")}
    inputs = tier.from_results(pre, head, dev, benchmark=base["dev"], prior_confirmed=True,
                               tradable_declared=True,
                               factors=data.base.factors(pre.dev_end).reindex(head.daily.index),
                               locked=locked_head)
    reading = fr["readings"]["all_regular"]
    fields = {k: getattr(inputs, k) for k in inputs.__dataclass_fields__}
    fields.update(
        replications=(tier.Replicated(pre.replication[0].name, reading["pooled_mean"],
                                      reading["pooled_t"], True),),
        whole_share_sharpe=d["whole_shares"]["average"]["sharpe"])
    inputs = tier.TierInputs(**fields)
    check = tier.check(inputs)
    six = check["criteria"][6]
    six["sentence"] = (f"{'Passed' if six['passed'] else 'Failed'}: large-band expected minus "
                       f"non-announcers {reading['pooled_mean']:.3%} a month "
                       f"(t {reading['pooled_t']:.2f}; same sign and t 1.5 needed).")
    p_value = confirm.confirmatory_p(pre, head, benchmark=base["dev"])
    falsifiers = falsifiers_of(lk, fr)
    met = [k for k, f in falsifiers.items() if f["met"]]

    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    files = {
        "result_locked": {**meta, "stage": "development and locked, with the reader's verdict",
                          "full_numbers": "result.json, locked.json",
                          "development": period(d), "locked": period(lk),
                          "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {**meta, "stage": "replication",
                               "full_numbers": "replication.json",
                               "replication": period(fr), "verdict": fr["verdict"]},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "falsifiers_met": met,
            "notes": [
                "Criteria 1 and 8 are the reader's declaration; the whole-share figure is the "
                "registered development run.",
                "Criterion 6 reads reading (a) of the large band (frozen text), not a book.",
                "Criterion 9: no blind re-implementation. The reader recomputed the development "
                "book, baseline, readings, expected month and hit rate with own code on the same "
                "panel loader; all agree."]},
    }
    for name, obj in files.items():
        report.write_json(NUMBERS / f"{name}.json", json_safe(obj), overwrite=True)
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; p {p_value['p']:.3f}; dsr {inputs.dsr:.3f} on "
          f"{inputs.n_trials}")
    for crit in check["criteria"].values():
        print(crit["sentence"])
    if not args.record:
        return

    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": met,
        "against_benchmark": {"development": d["costs"], "locked": lk["costs"]},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Stocks due to report earnings, held for the month",
        verdict="lags_benchmark", verdict_text=VERDICT_TEXT,
        universe="US stocks with four earnings releases in a year, USD 5M to 100M traded a day",
        benchmark="equal weight of the universe at the book's exposure",
        data_source="Local research store: daily closes and volume, a delisted-stock set for "
                    "names without a store file, a third-party build of SEC earnings releases, "
                    "T-bill rate FRED DTB3",
        command="python scripts/nl/tests_pre_announce/finish_reader.py --record (from the saved "
                "paths of run_dev.py and run_locked.py)",
        known_biases=[
            "2012 to 2018 has prices for companies that survived only.",
            "The delisted-stock set is of doubtful origin, has missing splits and no delisting "
            "returns.",
            "The release calendar is a third-party build of SEC filings, not compared with the "
            "originals.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=pd.concat([base["dev"], base["locked"]]), statistics_only=True,
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (cap B).",
            "The development years are flattered by survivors; the years from 2019 are the test.",
            "Not blind for the prices and the calendar: an earlier test of the desk read them.",
        ],
        stage="retired" if (audit or {}).get("verdict") == "retire" else "research",
        family="factor_themes", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


VERDICT_TEXT = (
    "Holding mid-sized US stocks that were due to report, where trading bunched around reports, "
    "earned less from 2019 on than the equal weight of the same stocks at the same exposure. "
    "Expected reporters did only slightly better than other stocks.")


if __name__ == "__main__":
    main()
