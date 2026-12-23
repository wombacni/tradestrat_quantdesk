"""Reader's finishing step for earn_reaction: the tier check, the small result files and the site
record, all from the SAVED paths and numbers of run_dev.py, run_locked.py and run_replication.py.

No strategy is run and bench.guard is not called: nothing is read a second time and no registry
row is written.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_earn_reaction/finish_reader.py            # result files
    <python> scripts/nl/tests_earn_reaction/finish_reader.py --record   # and the record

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
from bench import engine, prereg, record, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_earn_reaction import report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-earn-reaction"
NUMBERS = report.results_dir()
NO_HELD = "rebuilt from saved paths (holdings were not saved)"


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def grid_of(label: str, source: dict, dataset: str, purpose: str) -> engine.GridResult:
    """The three holding periods from the saved daily paths, without holdings."""
    daily = lib.split_keys(saved(f"{label}_cells_daily"))
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={}, note=NO_HELD)
    settings = {k: v for k, v in source["settings"].items() if k != "cells"}
    cells = [{"hold": c["hold"]} for c in source["cells"]]
    results = [lib.rebuild_result(daily[engine.combo_key(c)],
                                  pd.DataFrame(index=daily["average"].index), settings,
                                  dataset=dataset, info=info) for c in cells]
    grid = engine.collect(cells, results, info)
    gap = (grid.average.daily["net"] - daily["average"]["net"]).abs().max()
    lib.assert_same(0.0, gap, f"{label} average", 1e-12)
    lib.assert_same(source["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-5)
    return grid


def tier_block(dev: dict, locked: dict, repl: dict) -> tuple[tier.TierInputs, dict]:
    """The bench's inputs of the development run, completed with the locked period, the
    replication set, the whole-share run and the reader's two declarations."""
    fields = dict(dev["tier_inputs"])
    fields["replications"] = (tier.Replicated(
        repl["set"], repl["criterion_6"]["sharpe"], repl["criterion_6"]["t"], True),)
    fields["conditions"] = tuple(tuple(x) for x in fields["conditions"])
    fields.update(
        # reader's judgement: the published evidence is older than the test (with published
        # evidence against it); mid-sized US stocks trade on Alpaca
        prior_confirmed=True, tradable_declared=True,
        locked_sharpe=locked["headline_grid_average"]["sharpe"], locked_reads=1,
        whole_share_sharpe=dev["whole_shares"]["average"]["sharpe"])
    inputs = tier.TierInputs(**fields)
    return inputs, tier.check(inputs)


def falsifiers_of(locked: dict, repl: dict) -> dict:
    events = locked["events"]["rule"]
    cost = locked["costs"]["30bp"]
    late = repl["headline_average"]["survival_from_2011"]
    return {
        "1_per_event_mean_positive_at_fewer_than_two_horizons": {
            "met": events["horizons_with_a_positive_mean"] < 2,
            **{f"sessions_{h}": {"mean": events[f"sessions_{h}"]["mean_over_universe"],
                                 "t": events[f"sessions_{h}"]["t_clustered"]}
               for h in report.HORIZONS}},
        "2_book_not_above_baseline_at_double_cost": {
            "met": not cost["mean_return_over_baseline_a_year"] > 0,
            "mean_return_over_baseline_a_year": cost["mean_return_over_baseline_a_year"],
            "t": cost["t"]},
        "3_published_top_decile_not_positive_2011_to_2025": {
            "met": not late["positive_before_cost"],
            "before_cost_a_year": late["mean_before_cost_a_year"],
            "after_cost_a_year": late["mean_after_cost_a_year"],
            "t_before_cost": late["t_before_cost"]},
    }


def costs_with_interval(block: dict) -> dict:
    """Newey-West 95% range of the mean return difference, from its t-statistic."""
    out = {}
    for label, row in block.items():
        mean = row["mean_return_over_baseline_a_year"]
        half = 1.96 * abs(mean / row["t"])
        out[label] = {**row, "lo": mean - half, "hi": mean + half}
    return out


def period(source: dict) -> dict:
    three = ("cagr", "sharpe", "largest_loss")
    return {
        "window": source["window"],
        "book_grid_average": {k: source["headline_grid_average"][k] for k in three},
        "cells": [{k: c[k] for k in (
            "hold", "cagr", "sharpe", "trades_a_year", "mean_slots_filled", "turnover_a_year",
            "cost_a_year", "best_ten_share_of_sum", "mean_trade_return",
            "mean_trade_return_without_best_ten", "stopped")} for c in source["cells"]],
        "baseline": {k: source["baseline_grid_average"][k] for k in three},
        "spy": {k: source["spy"][k] for k in three},
        "iwm": {k: source["iwm"][k] for k in three},
        "book_minus_baseline": costs_with_interval(source["costs"]),
        "events": source["events"],
        "delisting": {name: {
            "sharpe": source[name]["average"]["sharpe"], "cagr": source[name]["average"]["cagr"]}
            for name in ("all_zero", "all_haircut")},
        "no_volume": {k: source["no_volume"]["average"][k] for k in three},
        "upper_bound_lag0": {k: source["upper_bound"]["average"][k] for k in three},
        "whole_shares": {k: source["whole_shares"]["average"][k] for k in three},
    }


def write_record(pre, dev_grid, locked_grid, inputs, check, falsifiers, dev, locked, repl) -> Path:
    base = pd.concat([saved(f"{label}_baseline_daily")["average"]["net"]
                      for label in ("dev", "locked")])
    met = [n for n, f in falsifiers.items() if f["met"]]
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": dev["confirmatory_p"]["p"], "falsifiers_met": met,
        "against_benchmark": {"development": costs_with_interval(dev["costs"]),
                              "locked": costs_with_interval(locked["costs"])},
        "replication": {repl["set"]: {
            "criterion_6": repl["criterion_6"],
            "from_2011": repl["headline_average"]["survival_from_2011"]}},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    return record.write(
        CANDIDATE, engine_path(dev_grid), out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Earnings reactions on heavy volume, held for weeks",
        verdict="lags_benchmark",
        verdict_text=(
            "Buying the strongest price reactions to earnings on heavy volume a day later showed "
            "no further drift in mid-sized US stocks from 2019 on, and the 30-position book earned "
            "less than the equal weight of the same stocks at the same exposure."),
        universe="US stocks with an earnings release, USD 5M to 100M traded a day",
        benchmark="equal weight of the universe at the book's exposure",
        data_source="Local research store: daily closes and volume, a delisted-stock set for "
                    "names without a store file, a third-party build of SEC earnings releases, "
                    "T-bill rate FRED DTB3",
        command="python scripts/nl/tests_earn_reaction/finish_reader.py --record (from the saved "
                "paths of run_dev.py and run_locked.py)",
        known_biases=[
            "2012 to 2018 has prices for 51% to 86% of releases, from companies that survived; "
            "from 2019 for 96% to 97%.",
            "The delisted-stock set is of doubtful origin, has missing splits and no delisting "
            "returns.",
            "The release calendar is a third-party build of SEC filings, not compared with the "
            "originals, and holds only releases whose statement followed within 150 days.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=engine_path(locked_grid), grid_result=dev_grid, grid=dict(pre.grid),
        benchmark_returns=base, statistics_only=True,
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (cap B). Met: 1, 2, 6 and 8; "
            "failed: 3, 4, 5 and 7; 9 not run.",
            "The development years are flattered by survivors; the years from 2019 are the test.",
            "Daily bars only: no stop and no intraday path. Whether a German retail account can "
            "trade these stocks was not checked.",
        ],
        stage=stage, family="factor_themes", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})


def engine_path(grid: engine.GridResult):
    return validate.headline(prereg.load(CANDIDATE), grid)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    dev, locked, repl = (json.loads((NUMBERS / f"{n}.json").read_text())
                         for n in ("result", "locked", "replication"))
    inputs, check = tier_block(dev, locked, repl)
    falsifiers = falsifiers_of(locked, repl)
    met = [n for n, f in falsifiers.items() if f["met"]]
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": locked["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    files = {
        "result_locked": {**meta, "stage": "development and locked, with the reader's verdict",
                          "full_numbers": "result.json, locked.json",
                          "development": period(dev), "locked": period(locked),
                          "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {**meta, "stage": "replication",
                               "full_numbers": "replication.json",
                               **{k: repl[k] for k in ("weighting_check", "criterion_6",
                                                       "headline_average")}},
        "result_tier": {
            "inputs": asdict(inputs), "check": check,
            "confirmatory_p": dev["confirmatory_p"], "falsifiers_met": met,
            "notes": [
                "Criteria 1 and 8 are the reader's declaration; the whole-share figure is the "
                "registered development run.",
                "Criterion 6 passes on 1993 to 2025 as registered; the years from 2011 alone "
                "show nothing.",
                "Criterion 9: no blind re-implementation."]},
    }
    for name, obj in files.items():
        report.write_json(NUMBERS / f"{name}.json", json_safe(obj), overwrite=True)
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}")
    for crit in check["criteria"].values():
        print(crit["sentence"])
    if args.record:
        dev_grid = grid_of("dev", dev, pre.dataset, "dev")
        locked_grid = grid_of("locked", locked, pre.dataset, "locked")
        folder = write_record(pre, dev_grid, locked_grid, inputs, check, falsifiers, dev, locked,
                              repl)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
