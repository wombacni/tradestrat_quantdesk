"""Reader's finishing step for tech_energy_barbell: the tier check, the small result files and the
site record, all from the SAVED paths of run_dev.py, run_locked.py and run_replication.py.

No strategy is run and bench.guard is not called: nothing is read a second time and no registry
row is written. Loaded besides the saved paths: the six daily French factors of the development
period (reference series for the reported factor alpha).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_tech_energy_barbell/finish_reader.py            # result files
    <python> scripts/nl/tests_tech_energy_barbell/finish_reader.py --record   # and the record

Written by the reader after both reads (23 Dec 2026); not part of the code frozen at 2f9e6e0.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import (  # noqa: E402
    confirm,
    engine,
    prereg,
    record,
    registry,
    stats,
    tier,
    validate,
)
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_tech_energy_barbell import data  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = "tech_energy_barbell"
SET = "french_12_industries_1926_1998"
READER = "reader-tech-energy"
N_BOOT, SEED = 5000, 0
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
JANUARY = '{"rebalance_month": 1}'
DSR_NOTE = (
    "Deflated Sharpe: {dev:.2f} at the development run, on the spread of the 55 development "
    "Sharpe ratios (protocol reading I5). After the side read the bench gives {now:.2f}: the "
    "registry keeps the latest row of each configuration, so the nine-month Sharpe ratios of "
    "the side read (purpose robustness, same hypothesis and parameters) replaced 13 development "
    "figures and widened the spread from 0.05 to 0.15. Both are below the 0.95 needed.")


def cagr(x: pd.Series, ppy: int) -> float:
    return float(np.prod(1.0 + x.to_numpy()) ** (ppy / len(x)) - 1.0)


def total(x: pd.Series) -> float:
    return float(np.prod(1.0 + x.to_numpy()) - 1.0)


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, (list, tuple)):
        return [rounded(v, digits) for v in obj]
    return round(obj, digits) if isinstance(obj, float) else obj


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / CANDIDATE


def grid_of(label: str, source: dict, dataset: str, team: str, purpose: str, ppy: int):
    """The saved cells of one stage as a ``GridResult``; every Sharpe must equal the saved one."""
    daily = lib.split_keys(pd.read_parquet(store() / f"{label}_cells_daily.parquet"))
    held = lib.split_keys(pd.read_parquet(store() / f"{label}_cells_held.parquet"))
    cells = [{"rebalance_month": c["rebalance_month"]} for c in source["cells"]]
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={}, note="rebuilt from saved paths")
    grid = lib.rebuild_grid(daily, held, cells, source["settings"], dataset=dataset, info=info,
                            ppy=ppy)
    lib.assert_same(source["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], ppy)["sharpe"],
                    f"{label} grid average", 1e-6)
    for cell, result in zip(source["cells"], grid.results, strict=True):
        lib.assert_same(cell["sharpe"], stats.sharpe(result.daily["excess"], ppy)["sharpe"],
                        f"{label} cell {cell['rebalance_month']}", 1e-6)
    return grid


def book(label: str, name: str) -> pd.DataFrame:
    return pd.read_parquet(store() / f"{label}_{name}_daily.parquet")[name]


def path_figures(daily: pd.DataFrame) -> dict:
    return {"sharpe": stats.sharpe(daily["excess"], 252)["sharpe"],
            "cagr": cagr(daily["net"], 252),
            "largest_loss": stats.drawdown(daily["net"])["depth"]}


def whole_sample(dev, locked, spy: pd.DataFrame) -> dict:
    """Development and locked period joined, from the saved paths."""
    pair = pd.concat([dev.average.daily, locked.average.daily])
    january = pd.concat([dev.results[0].daily, locked.results[0].daily])
    gap = stats.bootstrap_sharpe_diff(pair["excess"], spy["excess"], n_boot=N_BOOT, seed=SEED,
                                      ppy=252)
    spread = stats.mean_t(pair["net"] - spy["net"], ppy=252)
    return {
        "note": "development and locked period joined (1998-12-22 to 2026-12-18); not a third "
                "sample, shown because the claim is about the whole history",
        "n": len(pair), "pair_average": path_figures(pair),
        "january_cell": path_figures(january), "SPY": path_figures(spy),
        "average_minus_SPY": {
            "sharpe_difference": gap["diff"], "lo": gap["lo"], "hi": gap["hi"],
            "cagr_difference": cagr(pair["net"], 252) - cagr(spy["net"], 252),
            "mean_return_difference_a_year": spread["mean_ann"],
            "t_mean_difference": spread["t"]},
    }


def after_the_claim(side: dict) -> dict:
    """The side read: returns of the window itself (not annualised) beside the saved figures."""
    cells = lib.split_keys(pd.read_parquet(store() / "side_after_the_claim_cells_daily.parquet"))
    spy = book("side_after_the_claim", "benchmark")
    return {
        "window": side["window"], "n": side["n"], "judged": False,
        "return_in_the_window": {"pair_average": total(cells["average"]["net"]),
                                 "january_cell": total(cells[JANUARY]["net"]),
                                 "SPY": total(spy["net"])},
        "sharpe": {"pair_average": side["headline_grid_average"]["sharpe"],
                   "january_cell": side["january_cell"]["sharpe"],
                   "SPY": side["benchmark"]["sharpe"]},
        "largest_loss": {"pair_average": side["headline_grid_average"]["largest_loss"],
                         "SPY": side["benchmark"]["largest_loss"]},
        "sharpe_difference": pick(side["average_against_benchmark"], "sharpe_difference", "lo",
                                  "hi"),
    }


def falsifier_table(d: dict, lk: dict, fr: dict) -> dict:
    """The three falsifiers of the pre-registration, each with its numbers."""
    verdict, french = lk["verdict"], fr["falsifier_return_minus_market_not_positive"]
    return {
        "1_sharpe_not_above_SPY_in_both_periods": {
            "met": verdict["falsified_not_above_benchmark_in_both"],
            "development": pick(d["average_against_benchmark"], "sharpe_difference", "lo", "hi"),
            "locked": pick(lk["average_against_benchmark"], "sharpe_difference", "lo", "hi"),
            "reading": "the sign of the point estimate (developer's listed reading 10); both "
                       "intervals include zero"},
        "2_french_return_minus_market_not_positive": {
            "met": bool(french["falsified_by_mean"] or french["falsified_by_compound_return"]),
            **french},
        "3_pair_ranks_do_not_carry": {
            "met": verdict["falsified_as_a_selection"], **verdict["rank_carry"],
            "rank_of_the_pair": {
                "development": [d["pairs"]["rank_by_sharpe"], d["pairs"]["rank_by_cagr"]],
                "locked": [lk["pairs"]["rank_by_sharpe"], lk["pairs"]["rank_by_cagr"]],
                "french_66_pairs": [fr["pairs"]["rank_by_sharpe"], fr["pairs"]["rank_by_cagr"]],
                "order": "[by Sharpe, by compound return], 1 = best"}},
    }


def write_record(pre, head, locked_head, dev, spy, inputs, check, p_value, saved, falsifiers,
                 whole, after) -> Path:
    d, lk, fr = saved["result"], saved["locked"], saved["replication"]
    c, met = check["criteria"], [n for n, f in falsifiers.items() if f["met"]]
    failed = ", ".join(f"{n} ({c[n]['name']})" for n in check["failed"])
    gap = ("sharpe_difference", "lo", "hi", "cagr_difference")
    three = ("sharpe", "cagr", "largest_loss")
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c[n]["sentence"] for n in c},
        "confirmatory_p": p_value["p"], "falsifiers_met": met,
        "against_benchmark": {
            "development": pick(d["average_against_benchmark"], *gap),
            "locked": pick(lk["average_against_benchmark"], *gap),
            "whole_fund_sample": whole["average_minus_SPY"]},
        "owner_cell_january": {"development": pick(d["january_cell"], *three),
                               "locked": pick(lk["january_cell"], *three)},
        "benchmark_figures": {"development": pick(d["benchmark"], *three),
                              "locked": pick(lk["benchmark"], *three)},
        "rank_among_36_pairs": falsifiers["3_pair_ranks_do_not_carry"]["rank_of_the_pair"],
        "rank_correlation_of_pairs": lk["verdict"]["rank_carry"]["sharpe"],
        "rebalancing_gain_a_year": {
            "development": d["rebalancing_never_reset"]["gain_against_never_reset"],
            "locked_from_1998_book": lk["rebalancing_never_reset"]["gain_against_never_reset"],
            "locked_from_2019_book":
                lk["rebalancing_never_reset_period"]["gain_against_never_reset"],
            "french_1926_1998": fr["rebalancing_never_reset"]["gain_against_never_reset"]},
        "replication": {
            "name": SET, "statistics_only": True,
            "pair": pick(fr["headline_grid_average"], "sharpe", "lo", "hi", "cagr",
                         "largest_loss"),
            "market": pick(fr["benchmark"], *three),
            "difference": pick(fr["average_against_benchmark"], *gap,
                               "mean_return_difference_a_year", "t_mean_difference"),
            "rank_among_66_pairs": [fr["pairs"]["rank_by_sharpe"], fr["pairs"]["rank_by_cagr"]]},
        "after_the_claim": after,
        "deflated_sharpe_note": DSR_NOTE.format(dev=d["tier_inputs"]["dsr"], now=inputs.dsr),
        "result_doc": "docs/research/next-level/results/tech_energy_barbell/RESULT.md",
    }
    # the audit verdict is the lead's (config/audit_verdicts.yaml); copied in once it exists
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    return record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Technology and energy, 50/50, reset once a year",
        verdict="no_edge",
        verdict_text=(
            "Half technology and half energy, reset once a year, earned more than the S&P 500 "
            "in every period tested, but the lead is within chance and the pair was not special "
            "before it was named."),
        universe="XLK and XLE (Select Sector SPDR funds), 50% each",
        benchmark="SPY",
        data_source="Local research store: Yahoo daily adjusted closes of the sector funds and "
                    "SPY (ext/etf_daily), T-bill rate FRED DTB3",
        command="python scripts/nl/tests_tech_energy_barbell/finish_reader.py --record (from the "
                "saved paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the funds' history is public, the claim of March 2026 was made after "
            "the pair's good years, and earlier sector tests of the desk had read these funds "
            "to 2026.",
            "XLK changed in September 2018 (Alphabet and Meta moved to communication services).",
            "The pair was named after the fact: among the 36 pairs of the nine sector funds it "
            "ranked 26th in 1998 to 2018 and 2nd from 2019; pair ranks did not carry over.",
        ],
        run_date=RUN_DATE, deflated_sharpe=d["tier_inputs"]["dsr"], tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=spy["net"],
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (capped at B: not blind). "
            f"Criteria failed: {failed}.",
            "US-listed sector funds cannot be bought by EU retail clients; UCITS funds on the "
            "S&P 500 sectors are the live route and were not tested.",
            "Headline: average of twelve books, one per reset month; the owner's version "
            "(reset at the turn of the year) is one of them and is shown in the result text.",
        ],
        stage=stage, family="fixed_mix", extra_summary=extra,
        extra_meta={"prereg": "docs/research/next-level/prereg/tech_energy_barbell.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": "docs/research/next-level/results/tech_energy_barbell/RESULT.md"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    one = {r.name: r for r in pre.replication}[SET]
    saved = {name: json.loads((NUMBERS / f"{name}.json").read_text())
             for name in ("result", "locked", "replication", "side_after_the_claim")}
    d, lk, fr = saved["result"], saved["locked"], saved["replication"]

    dev = grid_of("dev", d, pre.dataset, "barbell developer", "dev", 252)
    locked = grid_of("locked", lk, pre.dataset, READER, "locked", 252)
    french = grid_of("replication", fr, one.dataset, READER, "replication", 12)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    spy_dev, spy_locked = book("dev", "benchmark"), book("locked", "benchmark")
    for label, daily, source in (("dev", spy_dev, d), ("locked", spy_locked, lk)):
        lib.assert_same(source["benchmark"]["sharpe"],
                        stats.sharpe(daily["excess"], 252)["sharpe"], f"{label} SPY", 1e-6)
    spy = pd.concat([spy_dev, spy_locked])

    inputs = tier.from_results(
        pre, head, dev, benchmark=spy_dev["net"], prior_confirmed=None, tradable_declared=None,
        factors=data.factors(pre.dev_end).reindex(head.daily.index), locked=locked_head,
        replications={SET: french.results[0]})
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=spy_dev["net"])
    for key in ("sharpe", "sharpe_lo", "sharpe_hi", "sharpe_2x", "alpha_t_benchmark",
                "alpha_t_factors", "pbo", "plateau_share", "year_share", "total_without_best"):
        lib.assert_same(d["tier_inputs"][key], getattr(inputs, key), f"tier input {key}", 1e-6)
    lib.assert_same(d["confirmatory_p"]["p"], p_value["p"], "confirmatory p", 1e-6)

    whole, after = whole_sample(dev, locked, spy), after_the_claim(saved["side_after_the_claim"])
    falsifiers = falsifier_table(d, lk, fr)
    met = [name for name, f in falsifiers.items() if f["met"]]
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": "saved paths in data/store/nl_results/tech_energy_barbell (not in git)"}
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the side read and the reader's verdict",
            "full_numbers": "locked.json, side_after_the_claim.json",
            **pick(lk, "window", "n", "headline_grid_average", "january_cell", "benchmark",
                   "average_against_benchmark", "january_against_benchmark", "alpha_factors",
                   "cell_spread", "rebalancing_never_reset", "rebalancing_never_reset_period",
                   "equal_weight", "past_pair", "shown", "diagnostics", "data_check"),
            "pairs": {k: v for k, v in lk["pairs"].items() if k != "table"},
            "past_pair_chosen_for_the_locked_years": {
                k: v for k, v in lk["past_pair_chosen"].items() if k >= "2018-12"},
            "rank_carry": lk["verdict"]["rank_carry"],
            "after_the_claim": after, "whole_fund_sample": whole,
            "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {
            **meta, "stage": f"replication {SET}",
            "full_numbers": "replication.json (yearly returns of the source stay outside git)",
            "timing": "lag 0 as pre-registered: constant weights on calendar dates, no signal",
            **pick(fr, "window", "n", "ppy", "headline_grid_average", "benchmark",
                   "average_against_benchmark", "rebalancing_never_reset", "diagnostics",
                   "data_check", "criterion_6_t_of_mean_excess",
                   "falsifier_return_minus_market_not_positive"),
            "pairs": {k: v for k, v in fr["pairs"].items() if k != "table"}},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "falsifiers_met": met, "own_trials": registry.own_trials(CANDIDATE),
            "dsr_development_run": d["tier_inputs"]["dsr"],
            "notes": [
                DSR_NOTE.format(dev=d["tier_inputs"]["dsr"], now=inputs.dsr),
                "Criteria 1 and 8 need a person's declaration and criterion 9 a blind "
                "re-implementation: none was given to the bench, so they show as missing.",
                "Criterion 6: the bench counts no replication run at lag 0. The French set is "
                "pre-registered at lag 0 with constant weights on calendar dates (no signal, so "
                "no same-close problem). Its numbers: excess Sharpe "
                f"{fr['headline_grid_average']['sharpe']:.2f}, t of the mean excess return "
                f"{fr['criterion_6_t_of_mean_excess']:.2f}; any stock portfolio passes that "
                "over 72 years, the informative figure is the difference to the market.",
                "The tier is capped at B by the pre-registration (not blind)."]},
    }
    for name, obj in files.items():
        path = NUMBERS / f"{name}.json"
        path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; confirmatory p {p_value['p']:.3f}")
    for n, crit in check["criteria"].items():
        print(n, crit["sentence"])
    print("whole sample:", json.dumps(rounded(whole, 4)))
    print("after the claim:", json.dumps(rounded(after, 4)))
    if args.record:
        folder = write_record(pre, head, locked_head, dev, spy, inputs, check, p_value, saved,
                              falsifiers, whole, after)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
