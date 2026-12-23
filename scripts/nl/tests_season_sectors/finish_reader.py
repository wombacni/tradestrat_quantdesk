"""Reader's finishing step for season_sectors: the tier check, the small result files and the site
record, all from the SAVED paths of run_dev.py, run_locked.py and run_replication.py.

No strategy is run and bench.guard is not called: nothing is read a second time and no registry
row is written. Loaded besides the saved paths: the six daily French factors of the development
period (reference series for the reported factor alpha).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_season_sectors/finish_reader.py            # result files
    <python> scripts/nl/tests_season_sectors/finish_reader.py --record   # and the record

Written by the reader after the reads (23 Dec 2026); not part of the code frozen for them.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from dataclasses import asdict, replace
from pathlib import Path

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
from tests_season_sectors import data, report  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = "season_sectors"
READER = "reader-season-sectors"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
F49, F17, GLOB = "french_49_paper_lists", "french_17_named_sectors", "global_sector_funds"
AFTER = pd.Timestamp("2007-01-01")


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / CANDIDATE


def rounded(obj, digits: int = 6):
    if isinstance(obj, dict):
        return {k: rounded(v, digits) for k, v in obj.items()}
    if isinstance(obj, list | tuple):
        return [rounded(v, digits) for v in obj]
    return round(obj, digits) if isinstance(obj, float) else obj


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def grid_of(label: str, source: dict, dataset: str, purpose: str):
    """The saved cells of one fund stage as a ``GridResult``; Sharpe must equal the saved one."""
    daily = lib.split_keys(pd.read_parquet(store() / f"{label}_cells_daily.parquet"))
    held = lib.split_keys(pd.read_parquet(store() / f"{label}_cells_held.parquet"))
    cells = [pick(c, "winter_start", "winter_list") for c in source["cells"]]
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={}, note="rebuilt from saved paths")
    grid = lib.rebuild_grid(daily, held, cells, source["settings"], dataset=dataset, info=info,
                            ppy=252)
    lib.assert_same(source["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"],
                    f"{label} grid average", 1e-6)
    return grid


def paths(label: str) -> dict[str, pd.DataFrame]:
    """The average path of the rule, the mix and the reverse rule, and the benchmark."""
    out = {}
    for name, key in (("rule", "cells"), ("mix", "mix"), ("reverse", "reverse")):
        out[name] = pd.read_parquet(store() / f"{label}_{key}_daily.parquet")["average"]
    out["benchmark"] = pd.read_parquet(store() / f"{label}_benchmark_daily.parquet")["benchmark"]
    return out


def period(books: dict, ppy: int, first=None, last=None) -> dict:
    """Every number of the period table for one window of the saved paths."""
    part = {k: v.loc[first:last] for k, v in books.items()}
    out = {"first": part["rule"].index[0], "last": part["rule"].index[-1], "n": len(part["rule"])}
    for name, d in part.items():
        out[name] = {"sharpe": stats.sharpe(d["excess"], ppy)["sharpe"],
                     "cagr": report.cagr(d["net"], ppy),
                     "largest_loss": stats.drawdown(d["net"])["depth"]}
    for name in ("mix", "benchmark", "reverse"):
        got = report.versus(part["rule"], part[name], name, ppy)
        out[f"rule_minus_{name}"] = pick(got, "sharpe_difference", "lo", "hi", "cagr_difference")
    out["season_spread"] = report.mean_block(part["rule"]["net"] - part["reverse"]["net"], ppy)
    return out


def spread_path(label: str, dataset: str, ppy: int, lag: int, first=None):
    """Criterion 6 is read on the season spread: rule minus reverse rule as the excess path."""
    books = paths(label)
    x = (books["rule"]["net"] - books["reverse"]["net"]).loc[first:]
    one = lib.outside_headline(x, dataset=dataset, candidate=CANDIDATE, cash="tbill", lag=lag,
                               kind="replication", ppy=ppy, source="season spread, saved paths")
    # the saved path is the average of the whole grid of the set, which the bench asks about
    cells = pd.read_parquet(store() / f"{label}_cells_daily.parquet").columns.get_level_values(0)
    return replace(one, settings={**one.settings, "cells": cells.nunique() - 1})


def falsifier_table(d: dict, lk: dict, f49: dict) -> dict:
    gap = ("sharpe_difference", "lo", "hi")
    spread = f49["readings"]
    return {
        "1_not_above_the_all_year_mix_in_both_periods": {
            "met": bool(lk["verdict"]["falsifier_1_not_above_mix_in_both"]),
            "development": pick(d["average_against_mix"], *gap),
            "locked": pick(lk["average_against_mix"], *gap)},
        "2_season_spread_after_2006_not_positive": {
            "met": bool(spread["falsifier_2_not_positive_after_the_sample"]),
            "set": F49, **pick(spread, "season_spread_a_year", "t", "n")},
        "3_reverse_rule_at_least_as_good_in_either_period": {
            "met": bool(lk["verdict"]["falsifier_3_reverse_as_good_in_either"]),
            "development": pick(d["average_against_reverse"], *gap),
            "locked": pick(lk["average_against_reverse"], *gap)},
    }


def write_record(pre, head, locked_head, dev, spy, inputs, check, p_value, saved, falsifiers,
                 periods) -> Path:
    d, lk = saved["result"], saved["locked"]
    c, met = check["criteria"], [n for n, f in falsifiers.items() if f["met"]]
    failed = ", ".join(f"{n} ({c[n]['name']})" for n in check["failed"])
    gap = ("sharpe_difference", "lo", "hi", "cagr_difference")
    three = ("sharpe", "cagr", "largest_loss")
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"], "conditions": check["conditions"],
        "criteria": {str(n): c[n]["sentence"] for n in c},
        "confirmatory_p": p_value["p"], "falsifiers_met": met,
        "against_benchmark": {
            "development": pick(d["average_against_benchmark"], *gap),
            "locked": pick(lk["average_against_benchmark"], *gap),
            "whole_fund_sample": periods["funds_joined"]["rule_minus_benchmark"]},
        "against_all_year_mix": {
            "development": pick(d["average_against_mix"], *gap),
            "locked": pick(lk["average_against_mix"], *gap)},
        "mix_figures": {"development": pick(d["mix"], *three), "locked": pick(lk["mix"], *three)},
        "benchmark_figures": {"development": pick(d["benchmark"], *three),
                              "locked": pick(lk["benchmark"], *three)},
        "season_spread": {
            "development": pick(d["season_spread"]["whole"], "mean_a_year", "t"),
            "locked": pick(lk["season_spread"]["whole"], "mean_a_year", "t"),
            **{name: pick(periods[name]["season_spread"], "mean_a_year", "t") for name in
               ("french_49_1926_2006", "french_49_2007_2026", "french_17_1926_2006",
                "french_17_2007_2026", "global_funds")}},
        "statistics_only_sets": [F49, F17, GLOB],
        "result_doc": "docs/research/next-level/results/season_sectors/RESULT.md",
    }
    # the audit verdict is the lead's (config/audit_verdicts.yaml); copied in once it exists
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    return record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Cyclical sectors in winter, defensive sectors in summer",
        verdict="no_edge",
        verdict_text=(
            "Switching sector funds by half-year beat holding them all year and the S&P 500 up "
            "to 2018, but did neither from 2019."),
        universe="XLI, XLB, XLY from November to April; XLP, XLV, XLU from May to October "
                 "(Select Sector SPDR funds)",
        benchmark="SPY",
        data_source="Local research store: Yahoo daily adjusted closes of the sector funds and "
                    "SPY (ext/etf_daily), T-bill rate FRED DTB3",
        command="python scripts/nl/tests_season_sectors/finish_reader.py --record (from the "
                "saved paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the funds' history is public and earlier sector tests of the desk had "
            "read these funds to 2026.",
            "1999 to 2006 lies inside the sample of the paper the rule comes from.",
            "XLY changed in September 2018 (Amazon's weight rose, media moved out).",
        ],
        run_date=RUN_DATE, deflated_sharpe=d["tier_inputs"]["dsr"], tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=spy["net"],
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (capped at B: not blind). "
            f"Criteria failed: {failed}.",
            "US-listed sector funds cannot be bought by EU retail clients; UCITS sector funds "
            "are the live route and were not tested.",
            "Two switches a year realise all gains: for a German investor a tax cost that the "
            "figures do not show.",
        ],
        stage=stage, family="seasonality", extra_summary=extra,
        extra_meta={"prereg": "docs/research/next-level/prereg/season_sectors.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": "docs/research/next-level/results/season_sectors/RESULT.md"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    sets = {r.name: r for r in pre.replication}
    saved = {name: json.loads((NUMBERS / f"{name}.json").read_text())
             for name in ("result", "locked", f"replication_{F49}", f"replication_{F17}",
                          f"replication_{GLOB}")}
    d, lk = saved["result"], saved["locked"]
    f49, f17, gl = (saved[f"replication_{n}"] for n in (F49, F17, GLOB))

    dev = grid_of("dev", d, pre.dataset, "dev")
    locked = grid_of("locked", lk, pre.dataset, "locked")
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    spy_dev, spy_locked = paths("dev")["benchmark"], paths("locked")["benchmark"]
    lib.assert_same(d["benchmark"]["sharpe"], stats.sharpe(spy_dev["excess"], 252)["sharpe"],
                    "dev SPY", 1e-6)
    spy = pd.concat([spy_dev, spy_locked])

    against = {"SPY": spy_dev["net"], "all-year mix": paths("dev")["mix"]["net"]}
    inputs = tier.from_results(
        pre, head, dev, benchmark=against,
        prior_confirmed=None, tradable_declared=None,
        factors=data.factors(pre.dev_end).reindex(head.daily.index), locked=locked_head,
        replications={
            F49: spread_path(f"replication_{F49}", sets[F49].dataset, 12, sets[F49].lag, AFTER),
            F17: spread_path(f"replication_{F17}", sets[F17].dataset, 252, sets[F17].lag, AFTER),
            GLOB: spread_path(f"replication_{GLOB}", sets[GLOB].dataset, 252, sets[GLOB].lag)},
        conditions={
            "beats_all_year_mix_in_development_and_locked":
                lk["verdict"]["condition_beats_all_year_mix_in_development_and_locked"],
            "season_spread_positive_after_2006":
                f49["readings"]["condition_season_spread_positive_after_2006"]})
    # the lead's ruling of 23 Dec 2026: the monthly set counts at lag 0 (the signal is the calendar)
    inputs = replace(inputs, replications=tuple(
        replace(r, counts=True) if r.name == F49 else r for r in inputs.replications))
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=against)
    for key in ("sharpe", "sharpe_lo", "sharpe_hi", "sharpe_2x", "alpha_t_benchmark",
                "alpha_t_factors", "plateau_share", "year_share", "total_without_best"):
        lib.assert_same(d["tier_inputs"][key], getattr(inputs, key), f"tier input {key}", 1e-6)
    lib.assert_same(d["confirmatory_p"]["p"], p_value["p"], "confirmatory p", 1e-6)

    joined = {k: pd.concat([paths("dev")[k], paths("locked")[k]]) for k in paths("dev")}
    periods = {
        "development": period(paths("dev"), 252),
        "locked": period(paths("locked"), 252),
        "funds_joined": period(joined, 252),
        "global_funds": period(paths(f"replication_{GLOB}"), 252),
    }
    for short, name, ppy in (("french_49", F49, 12), ("french_17", F17, 252)):
        books = paths(f"replication_{name}")
        periods[f"{short}_1926_2006"] = period(books, ppy, last="2006-12-31")
        periods[f"{short}_2007_2026"] = period(books, ppy, first=AFTER)
        periods[f"{short}_1926_1989"] = period(books, ppy, last="1989-12-31")
        periods[f"{short}_1990_2006"] = period(books, ppy, "1990-01-01", "2006-12-31")

    falsifiers = falsifier_table(d, lk, f49)
    met = [name for name, f in falsifiers.items() if f["met"]]
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": "saved paths in data/store/nl_results/season_sectors (not in git)"}
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the reader's verdict", "full_numbers": "locked.json",
            **pick(lk, "window", "n", "headline_grid_average", "benchmark", "mix", "reverse",
                   "season_spread", "cell_spread", "verdict", "diagnostics"),
            "periods": {k: periods[k] for k in ("development", "locked", "funds_joined")},
            "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {
            **meta, "stage": "the three replication sets",
            "full_numbers": "replication_<set>.json (yearly French returns stay outside git)",
            "periods": {k: v for k, v in periods.items() if k.startswith(("french", "global"))},
            "readings": {F49: f49["readings"], F17: f17["readings"], GLOB: gl["readings"]},
            "reproduction_of_table_6": f49["reproduction_of_table_6"]},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "falsifiers_met": met, "own_trials": registry.own_trials(CANDIDATE),
            "dsr_development_run": d["tier_inputs"]["dsr"],
            "notes": [
                "Criteria 1 and 8 need a person's declaration and criterion 9 a blind "
                "re-implementation: none was given to the bench, so they show as missing.",
                "Criterion 6 is read on the season spread (rule minus reverse rule): from 2007 "
                "in the French sets, whole in the global funds. The 49-industry set counts at "
                "lag 0 by the lead's ruling. No set reaches t 1.5.",
                "Deflated Sharpe: the figure of the development run is used in the record; the "
                "bench recomputes it from the latest registry row of each configuration.",
                "The tier is capped at B by the pre-registration (not blind)."]},
    }
    for name, obj in files.items():
        path = NUMBERS / f"{name}.json"
        path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"conditions {check['conditions']}; falsifiers met: {met}; "
          f"confirmatory p {p_value['p']:.3f}; dsr now {inputs.dsr:.3f}")
    for n, crit in check["criteria"].items():
        print(n, crit["sentence"])
    for name, p in periods.items():
        r = rounded(json_safe(p), 3)
        print(name, json.dumps({k: v for k, v in r.items() if k not in ("first", "last")},
                               default=str))
    if args.record:
        folder = write_record(pre, head, locked_head, dev, spy, inputs, check, p_value, saved,
                              falsifiers, periods)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
