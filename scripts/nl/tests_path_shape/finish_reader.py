"""Reader's finishing step for path_shape: the tier check, the small result files and the site
record, from the SAVED outputs of run_dev.py, run_locked.py and run_replication.py. No strategy is
run again and nothing is read a second time.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_path_shape/finish_reader.py            # result files
    <python> scripts/nl/tests_path_shape/finish_reader.py --record   # and the record

Written by the reader after the reads (23 Dec 2026); not part of the code frozen for them.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict, replace
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, record, registry, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_path_shape import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-sonnet-path_shape"
NUMBERS = report.results_dir()
CELLS = (60, 240, 960)
OUTCOME = "falsified abroad (not in the locked period)"


def load(name: str) -> dict:
    return json.loads((NUMBERS / f"{name}.json").read_text())


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def grid_of(label: str, pre, source: dict, team: str) -> engine.GridResult:
    settings = {"lag": 1, "cash": pre.cash, "execution": None, "kind": label, **pre.costs}
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=label,
                          params={}, note="rebuilt from saved paths")
    results = [lib.rebuild_result(saved(f"{label}_prior_{m}_daily"),
                                  saved(f"{label}_prior_{m}_held"), settings,
                                  dataset=pre.dataset, info=info) for m in CELLS]
    grid = engine.collect([{"prior_months": m} for m in CELLS], results, info)
    lib.assert_same(source["books"]["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-5)
    return grid


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    write_record = parser.parse_args().record

    pre, frozen = prereg.require_frozen(CANDIDATE)
    d, lk = load("result"), load("locked")
    fr, ind = load("replication_foreign"), load("replication_industries")
    dev = grid_of("dev", pre, d, "path_shape developer")
    locked = grid_of("locked", pre, lk, READER)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    equal = {s: saved(f"{s}_equal_weight_daily") for s in ("dev", "locked")}
    spy = {s: saved(f"{s}_bench_daily") for s in ("dev", "locked")}
    factors = data.factors(pre.dev_end).reindex(head.daily.index)
    inputs = tier.from_results(
        pre, head, dev, benchmark=equal["dev"]["net"],
        # reader's judgement: the published result is for a neural network whose text was not
        # read; the pre-registration says this ridge is not a replication of it
        prior_confirmed=False, tradable_declared=True, factors=factors, locked=locked_head)
    abroad = sum(saved(f"foreign_prior_{m}_daily")["excess"] for m in CELLS) / len(CELLS)
    abroad_t = report.mean_block(abroad)["t"]
    abroad_sharpe = stats.sharpe(abroad, 252)["sharpe"]
    inputs = replace(inputs, replications=(
        tier.Replicated("five_foreign_indices_us_weights", abroad_sharpe, abroad_t, False),
        tier.Replicated("french_49_industries_first_weights", None, None, False)))
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=equal["dev"]["net"])
    # the bench words every set that does not count as "lag 0"; the foreign run was at lag 1
    six = check["criteria"][next(k for k in check["criteria"] if str(k) == "6")]
    six["sentence"] = ("Not shown (evidence missing): neither set can count. Five foreign "
                       f"indices at lag 1: book Sharpe {abroad_sharpe:.2f} (t {abroad_t:.2f}), "
                       "survivors only; French industries: rank correlations only, lag 0, context.")

    ranks, after = lk["rank_correlations"], lk["rank_correlations"]["after_momentum"]
    abroad_ranks = {k: fr[k]["rank_correlations"] for k in ("whole_period", "from_2019")}
    bounds = ("mean", "t", "lo", "hi")
    falsifiers = {
        "1_stop_momentum_again": {
            "met": d["stop_reading"]["stop"], "limit": d["stop_reading"]["limit"],
            "correlation_with_momentum":
                d["stop_reading"]["mean_rank_correlation_with_momentum"]},
        "2_locked_not_positive_or_not_above_momentum": {
            "met": lk["verdict"]["falsifier_2_not_positive_or_not_above_momentum"],
            "learned": pick(ranks["learned"], *bounds),
            "momentum": pick(ranks["mom"], *bounds),
            "learned_minus_momentum": pick(ranks["paired"]["learned_minus_mom"], *bounds)},
        "3_locked_nothing_left_after_momentum": {
            "met": lk["verdict"]["falsifier_3_nothing_left_after_momentum"],
            "learned": pick(after["learned"], *bounds)},
        "4_abroad": {
            "met": fr["verdict"]["falsified_abroad"],
            **{k: {"learned": pick(v["learned"], *bounds), "momentum": pick(v["mom"], *bounds),
                   "learned_minus_momentum": pick(v["paired"]["learned_minus_mom"], *bounds)}
               for k, v in abroad_ranks.items()}},
    }
    met = [name for name, f in falsifiers.items() if f["met"]]
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    period = ("headline_grid_average", "books", "headline_against", "alpha_against_factors",
              "series_that_ended_while_held", "headline_with_other_delisting_returns")
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the reader's verdict", "full_numbers": "locked.json",
            "outcome": OUTCOME, "falsifiers": falsifiers, "falsifiers_met": met,
            "rank_correlations": ranks, "turnover": lk["turnover"],
            "books": pick(lk["books"], *period)},
        "result_replication": {
            **meta, "stage": "replication",
            "full_numbers": "replication_foreign.json, replication_industries.json",
            "foreign": {"verdict": fr["verdict"], "books": pick(fr["books"], *period),
                        "rank_correlations": {k: v for k, v in abroad_ranks.items()}},
            "industries": pick(ind, "period", "months", "learned", "mom", "learned_minus_mom",
                               "note")},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "outcome": OUTCOME, "falsifiers_met": met,
            "own_trials": registry.own_trials(CANDIDATE),
            "notes": [
                "Criterion 1 is the reader's judgement: the published result is for a neural "
                "network whose text was not read.",
                "Criterion 6: neither set can count (survivors abroad; industries are context).",
                "Criterion 8: tradable by declaration; no whole-share run.",
                "Criterion 9: no blind re-implementation. The reader recomputed the development "
                "fits, rank correlations and books with own code; they agree.",
                "Registry: the three cell rows of a crashed first development run are "
                "duplicates of the second run's (identical numbers); not deleted."]},
    }
    for name, obj in files.items():
        report.write_json(NUMBERS / f"{name}.json", json_safe(obj), overwrite=True)
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; p {p_value['p']:.3f}; dsr {inputs.dsr} on {inputs.n_trials}")
    for crit in check["criteria"].values():
        print(crit["sentence"])
    if not write_record:
        return

    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": met, "outcome": OUTCOME,
        "rank_correlation_locked": {
            "learned": ranks["learned"]["mean"], "momentum": ranks["mom"]["mean"],
            "learned_minus_momentum": ranks["paired"]["learned_minus_mom"]["mean"],
            "after_momentum": after["learned"]["mean"]},
        "against_equal_weight": {
            n: pick(src["books"]["headline_against"]["equal_weight"],
                    "sharpe_difference", "lo", "hi", "cagr_difference")
            for n, src in (("development", d), ("locked", lk))},
        "books_locked": {k: pick(v, "sharpe", "cagr", "largest_loss")
                         for k, v in lk["books"]["books"].items()},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Learned model on the shape of the past year's price path",
        verdict="lags_benchmark",
        verdict_text=(
            "A small model that reads the shape of each stock's past year ranked large US stocks "
            "hardly at all in the years it never saw, did not beat plain momentum on five foreign "
            "indices, and its book earned less than holding all the stocks equally."),
        universe="S&P 500 members as of each date, 50 names",
        benchmark="SPY",
        data_source="Local research store: daily adjusted closes of member stocks, a "
                    "delisted-stock set for members without a store file, Yahoo adjusted closes "
                    "of SPY, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_path_shape/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Development years are an incomplete panel of survivors; the fits from 2012 to 2017 "
            "miss the firms that failed.",
            "Not blind: the desk had read these stocks before.",
            "The delisted-stock set is of doubtful origin and has no delisting returns (-30% "
            "assumed).",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=pd.concat([spy["dev"]["net"], spy["locked"]["net"]]),
        caveats=[
            f"Tier {check['tier']} (cap B). Falsified on five foreign indices; not falsified in "
            "the locked US years, where it could not be told apart from momentum or from "
            "nothing.",
            "Headline: average of the books of three shrinkage strengths, 50 names each.",
            "The desk's own model, not a replication of the published network.",
            "The return rows cannot decide: the sample is far too short for them; the ranking "
            "figures are the test.",
        ],
        stage=stage, family="learned_models", parent=None, extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
