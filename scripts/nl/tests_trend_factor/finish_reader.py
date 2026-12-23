"""Reader's finishing step for trend_factor: result_locked.json, result_replication.json,
result_tier.json and the site record, from the SAVED outputs of run_dev.py, run_locked.py and
run_replication.py. No market data is read and nothing is run a second time.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_trend_factor/finish_reader.py [--record]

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
from tests_learned_weights import data as parent_data  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_trend_factor import report, rule  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-sonnet-trend_factor"
NUMBERS = report.results_dir()


def load(name: str) -> dict:
    return json.loads((NUMBERS / f"{name}.json").read_text())


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def grid_of(label: str, pre, source: dict) -> engine.GridResult:
    settings = {"lag": 1, "cash": pre.cash, "execution": None, "kind": label, **pre.costs}
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=label,
                          params={}, note="rebuilt from saved paths")
    results = [lib.rebuild_result(saved(f"{label}_{n}_daily"), saved(f"{label}_{n}_held"),
                                  settings, dataset=pre.dataset, info=info) for n in rule.CELLS]
    grid = engine.collect([{"estimator": n} for n in rule.CELLS], results, info)
    lib.assert_same(source["books"]["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-5)
    return grid


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()

    pre, frozen = prereg.require_frozen(CANDIDATE)
    d, lk = load("result"), load("locked")
    fr, osap = load("replication_foreign"), load("replication_osap")
    dev, locked = grid_of("dev", pre, d), grid_of("locked", pre, lk)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    mom = {s: saved(f"{s}_mom_daily") for s in ("dev",)}
    spy = {"dev": saved("dev_bench_daily"), "locked": saved("locked_bench_daily")}

    factors = parent_data.factors(pre.dev_end).reindex(head.daily.index)
    inputs = tier.from_results(pre, head, dev, benchmark=mom["dev"]["net"], prior_confirmed=True,
                               tradable_declared=True, factors=factors, locked=locked_head)
    gap = osap["readings"]["value_weighted_decile_10"]
    inputs = replace(inputs, replications=(
        tier.Replicated("five_foreign_indices_us_weights",
                        fr["books"]["headline_grid_average"]["sharpe"],
                        fr["criterion_6"]["t_mean_excess"], False),
        tier.Replicated("osap_trend_factor", gap["sharpe"], gap["2015_to_2025"]["t"], False)))
    check = tier.check(inputs)
    # tier.check words every uncounted set as "lag 0"; abroad is lag 1 and not counted as survivors
    six = check["criteria"][6]
    said = f"t {fr['criterion_6']['t_mean_excess']:.2f}, "
    six["sentence"] = six["sentence"].replace(said + "lag 0: an upper bound, not counted",
                                              said + "not counted: survivors, read before")
    p_value = confirm.confirmatory_p(pre, head, benchmark=mom["dev"]["net"])

    ranks, abroad = lk["rank_correlations"], fr["rank_correlations"]
    found = lk["verdict"]["falsifiers_1_to_3"]
    falsifiers = {
        **{k: {"met": v} for k, v in found.items()},
        "4_abroad_forecast_not_positive": {
            "met": fr["verdict"]["falsifier_4"],
            "forecast": pick(abroad["forecast"], "mean", "t", "lo", "hi")},
        "5_osap_best_decile_not_above_mean_of_ten": {
            "met": osap["verdict"]["falsifier_5"],
            "monthly_difference": pick(gap["2015_to_2025"], "mean", "t", "lo", "hi")},
    }
    met = [name for name, f in falsifiers.items() if f["met"]]
    outcome = "falsified in the locked period"
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "incident": "first locked read stopped on a software fault before locked.json; one "
                        "technical re-read by amendment A14",
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    period = ("headline_grid_average", "books", "headline_against", "alpha_against_factors",
              "series_that_ended_while_held", "delisting_beside")
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the reader's verdict", "full_numbers": "locked.json",
            "outcome": outcome, "falsifiers": falsifiers, "falsifiers_met": met,
            "rank_correlations": ranks, "turnover": lk["turnover"],
            "what_the_books_buy": lk["what_the_books_buy"], "books": pick(lk["books"], *period)},
        "result_replication": {
            **meta, "stage": "replication",
            "full_numbers": "replication_foreign.json, replication_osap.json",
            "foreign": {"verdict": fr["verdict"], "rank_correlations": abroad,
                        "by_country": fr["by_country"], "books": pick(fr["books"], *period),
                        "criterion_6": fr["criterion_6"]},
            "osap": {"readings": osap["readings"], "verdict": osap["verdict"]}},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "outcome": outcome, "falsifiers_met": met,
            "own_trials": registry.own_trials(CANDIDATE),
            "notes": [
                "Criterion 8: tradable by declaration; no whole-share run.",
                "Criterion 6: neither set counts (abroad: survivors, read by earlier tests; OSAP: "
                "gross, lag 0).",
                "Criterion 9: no blind re-implementation. The reader recomputed the development "
                "books and rank correlations with own code; they agree to 6 decimals."]},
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
        "confirmatory_p": p_value["p"], "falsifiers_met": met, "outcome": outcome,
        "rank_correlation_locked": {k: ranks[k]["mean"] for k in ("forecast", "mom")},
        "books_locked": {k: pick(v, "sharpe", "cagr", "largest_loss")
                         for k, v in lk["books"]["books"].items()},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Trend factor on moving averages of 3 to 1,000 days",
        verdict="lags_benchmark",
        verdict_text=(
            "A score built from eleven price averages did not rank S&P 500 stocks in the years "
            "2019 to 2026, which it had not seen: its rank correlation with the next month was "
            "slightly negative and no better than plain momentum. Its book traded much and "
            "earned less than plain momentum, the equal weight and SPY."),
        universe="S&P 500 members as of each date, 50 names",
        benchmark="SPY",
        data_source="Local research store: daily adjusted closes of member stocks, a "
                    "delisted-stock set for members without a store file, Yahoo adjusted closes "
                    "of SPY, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_trend_factor/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Development years are a panel of survivors (before 2014) or incomplete.",
            "Not blind: the desk had read these stocks and years in earlier tests.",
            "The delisted-stock set is of doubtful origin and has no delisting returns (-30% "
            "assumed); the split repair rule rescaled a few probably real moves.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=pd.concat([spy["dev"]["net"], spy["locked"]["net"]]),
        caveats=[
            f"Tier {check['tier']} (cap B). Falsified in the locked period.",
            "Headline: average of the books of the two estimators, 50 names each.",
            "On five foreign indices the US coefficients gave a rank correlation of about zero; "
            "the published US portfolios of the same signal were weakly positive, gross.",
            "The first one-time read stopped on a software fault and was repeated once, with the "
            "rule unchanged.",
        ],
        stage="retired" if (audit or {}).get("verdict") == "retire" else "research",
        family="momentum", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
