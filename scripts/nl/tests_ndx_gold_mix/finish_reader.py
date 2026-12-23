"""Reader's finishing step for ndx_gold_mix: whole shares (criterion 8), the tier check, the small
result files and the site record, from the SAVED paths of run_dev.py, run_locked.py and
run_replication.py. Same structure as tests_tech_energy_barbell/finish_reader.py.

Nothing of the locked period or of the long sets is read a second time. The one run here is the
January cell in whole shares on the DEVELOPMENT window (one registry row, once; later calls use
the saved files).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_gold_mix/finish_reader.py            # result files
    <python> scripts/nl/tests_ndx_gold_mix/finish_reader.py --record   # and the record

Written by the reader after the three reads (23 Dec 2026); not part of the frozen code.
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
    guard,
    prereg,
    record,
    registry,
    shares,
    stats,
    tier,
    validate,
)
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_ndx_gold_mix import data, rule  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = "ndx_gold_mix"
SETS = ("nasdaq_gold_1971_2004", "market_gold_1971_2004")
READER = "reader-ndx-gold"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
THREE = ("sharpe", "cagr", "largest_loss")
GAP = ("sharpe_difference", "lo", "hi", "cagr_difference")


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


def grid_of(label: str, name: str, source: dict, dataset: str, team: str, purpose: str, ppy: int):
    """The saved cells of one stage and exposure as a ``GridResult``; every Sharpe must equal the
    saved one."""
    daily = lib.split_keys(pd.read_parquet(store() / f"{label}_{name}_daily.parquet"))
    held = lib.split_keys(pd.read_parquet(store() / f"{label}_{name}_held.parquet"))
    block = "1x" if name == "cells" else "13"
    saved = source[f"cells_{block}"]
    cells = [{"rebalance_month": c["rebalance_month"]} for c in saved]
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={}, note="rebuilt from saved paths")
    grid = lib.rebuild_grid(daily, held, cells, source["settings"], dataset=dataset, info=info,
                            ppy=ppy)
    days = pd.DatetimeIndex(source["window"])
    lib.assert_same(source[f"headline_{block}"]["sharpe"], stats.sharpe(
        grid.average.daily.loc[days[0]:days[1], "excess"], ppy)["sharpe"], f"{label} {name}", 1e-5)
    for cell, result in zip(saved, grid.results, strict=True):
        lib.assert_same(cell["sharpe"], stats.sharpe(
            result.daily.loc[days[0]:days[1], "excess"], ppy)["sharpe"],
            f"{label} {name} cell {cell['rebalance_month']}", 1e-5)
    return grid


def book(label: str, name: str) -> pd.DataFrame:
    return pd.read_parquet(store() / f"{label}_{name}_daily.parquet")[name]


def whole_shares(pre) -> shares.SharesResult:
    """The January cell, 100,000 USD in whole shares, development window (criterion 8)."""
    saved = NUMBERS / "whole_shares.json"
    files = {k: store() / f"dev_whole_shares_{k}.parquet"
             for k in ("daily", "held", "shares", "fractional", "nav")}
    if not saved.exists():
        panel = guard.dev_panel(CANDIDATE, data.fetch_check)
        mix = list(rule.MIX)
        weights = rule.signal(panel, rule.JANUARY)
        info = engine.RunInfo(
            team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares", purpose="dev",
            params={"rebalance_month": rule.JANUARY, "capital": 100000},
            note="criterion 8, January cell in whole shares; Yahoo closes are split adjusted")
        got = shares.run_shares(
            panel.extra["close"][mix], weights, engine.Costs(**pre.costs), rf=panel.rf,
            cash=pre.cash, dividends=panel.extra["dividend"][mix], panel=panel, info=info)
        got.daily.to_parquet(files["daily"])
        got.held.to_parquet(files["held"])
        got.shares.to_parquet(files["shares"])
        got.fractional.to_parquet(files["fractional"])
        got.nav.to_frame("nav").to_parquet(files["nav"])
        saved.write_text(json.dumps(rounded(json_safe({
            "id": CANDIDATE, "reader": READER, "cell": "rebalance_month 1", "capital": 100000,
            "window": [got.daily.index[0].date().isoformat(),
                       got.daily.index[-1].date().isoformat()],
            "sharpe": stats.sharpe(got.daily["excess"], 252)["sharpe"],
            "comparison": got.comparison, "settings": got.diagnostics["settings"]})), indent=1)
            + "\n")
    meta = json.loads(saved.read_text())
    return shares.SharesResult(
        daily=pd.read_parquet(files["daily"]), held=pd.read_parquet(files["held"]),
        contributions=pd.Series(dtype=float), diagnostics={"settings": meta["settings"]},
        info=engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares",
                            purpose="dev", params={}),
        dataset=pre.dataset, ppy=252, nav=pd.read_parquet(files["nav"])["nav"],
        shares=pd.read_parquet(files["shares"]),
        fractional=pd.read_parquet(files["fractional"]), comparison=meta["comparison"])


def falsifier_table(d: dict, lk: dict, fr: dict) -> dict:
    """The four falsifiers of the pre-registration, each with its numbers."""
    v, long = lk["verdict"], fr[SETS[0]]["falsifiers"]
    return {
        "1_sharpe_not_above_QQQ_in_development_or_locked": {
            "met": v["falsified_sharpe_not_above_index_in_both"],
            "development": pick(d["1x_against_benchmark"], "sharpe_difference", "lo", "hi"),
            "locked": pick(lk["1x_against_benchmark"], "sharpe_difference", "lo", "hi"),
            "reading": "sign of the point estimate; both intervals include zero"},
        "2_long_set_sharpe_difference_not_positive": {
            "met": bool(long["sharpe_1x_not_above_index"]),
            **pick(fr[SETS[0]]["1x_against_benchmark"], "sharpe_difference", "lo", "hi")},
        "3_long_set_reset_not_above_never_reset": {
            "met": bool(long["reset_not_above_never_reset"]),
            "cagr_average_of_cells":
                fr[SETS[0]]["rebalancing_never_reset"]["cagr_average_of_cells"],
            "cagr_never_reset": fr[SETS[0]]["rebalancing_never_reset"]["cagr_never_reset"],
            "gain": long["gain_average_against_never_reset"]},
        "4_levered_version_loses_more_than_QQQ": {
            "met": v["falsified_13_loses_more_than_index_in_either"], **v["largest_loss"]},
    }


def write_record(pre, head, locked_head, grid, bench, inputs, check, p_value, saved,
                 falsifiers) -> Path:
    d, lk, fr = saved["result"], saved["locked"], saved["replication"]
    c, met = check["criteria"], [n for n, f in falsifiers.items() if f["met"]]
    failed = ", ".join(f"{n} ({c[n]['name']})" for n in check["failed"])
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c[n]["sentence"] for n in c},
        "confirmatory_p": p_value["p"], "falsifiers_met": met,
        "against_benchmark": {"development": pick(d["1x_against_benchmark"], *GAP),
                              "locked": pick(lk["1x_against_benchmark"], *GAP)},
        "levered_13": {
            name: {"mix": pick(o["headline_13"], *THREE),
                   "difference": pick(o["13_against_benchmark"], *GAP)}
            for name, o in (("development", d), ("locked", lk))},
        "benchmark_figures": {"development": pick(d["benchmark"], *THREE),
                              "locked": pick(lk["benchmark"], *THREE)},
        "rebalancing_gain_a_year": {
            "development": d["rebalancing_never_reset"]["gain_average_against_never_reset"],
            "locked_from_2004_book":
                lk["rebalancing_never_reset"]["gain_average_against_never_reset"],
            "locked_from_2019_book":
                lk["rebalancing_never_reset_period"]["gain_average_against_never_reset"],
            **{n: fr[n]["rebalancing_never_reset"]["gain_average_against_never_reset"]
               for n in SETS}},
        "replication": {
            n: {"statistics_only": True,
                "mix": pick(fr[n]["headline_1x"], "sharpe", "lo", "hi", "cagr", "largest_loss"),
                "index": pick(fr[n]["benchmark"], *THREE),
                "difference": pick(fr[n]["1x_against_benchmark"], *GAP),
                "from_1975": pick(fr[n]["from_1975"]["1x"], *GAP)}
            for n in SETS},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    # the audit verdict is the lead's (config/audit_verdicts.yaml); copied in once it exists
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    return record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Nasdaq-100 and gold, 50/50, reset once a year",
        verdict="inconclusive",
        verdict_text=(
            "Half Nasdaq-100 and half gold had a smaller worst fall and a slightly higher return "
            "per unit of risk than the Nasdaq-100 in both fund periods, but a lower return, the "
            "lead is within chance, and before 2004 it rests on the 1970s."),
        universe="QQQ (Nasdaq-100) and GLD (gold), 50% each",
        benchmark="QQQ",
        data_source="Local research store: Yahoo daily adjusted closes of QQQ and GLD "
                    "(ext/etf_daily), T-bill rate FRED DTB3",
        command="python scripts/nl/tests_ndx_gold_mix/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the funds' history is public, earlier records of the desk had read QQQ "
            "and GLD to 2026, and the idea was taken up after gold's strong years.",
            "Gold's strong years to 2011 lie inside the development period.",
            "From 1971 the Nasdaq series are price indices without dividends; the whole lead over "
            "them in return per unit of risk comes from 1971 to 1979, when gold was repriced.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=grid, grid=dict(pre.grid),
        benchmark_returns=bench["net"],
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (capped at B: not blind). "
            f"Criteria failed: {failed}. Criterion 6 rests on the mean excess return of the long "
            "sets, which most share portfolios pass.",
            "US-listed funds cannot be bought by EU retail clients; a UCITS Nasdaq-100 fund and "
            "Xetra-Gold are the live route and were not tested.",
            "Headline: average of twelve books, one per reset month, without leverage. The 1.3 "
            "times version is in the result text.",
        ],
        stage=stage, family="fixed_mix", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    sets = {r.name: r for r in pre.replication}
    d, lk = (json.loads((NUMBERS / f"{n}.json").read_text()) for n in ("result", "locked"))
    fr = {n: json.loads((NUMBERS / f"replication_{n}.json").read_text()) for n in SETS}

    dev = grid_of("dev", "cells", d, pre.dataset, "ndx developer", "dev", 252)
    locked = grid_of("locked", "cells", lk, pre.dataset, READER, "locked", 252)
    long = {n: grid_of(n, "cells", fr[n], sets[n].dataset, READER, "replication", 12)
            for n in SETS}
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    bench = book("dev", "benchmark")
    lib.assert_same(d["benchmark"]["sharpe"], stats.sharpe(
        bench.loc[d["window"][0]:, "excess"], 252)["sharpe"], "dev QQQ", 1e-5)
    traded = whole_shares(pre)

    inputs = tier.from_results(
        pre, head, dev, benchmark=bench["net"],
        # reader's judgement, as the finishers of tracks 3 and 4 gave it: reason and older
        # published evidence listed; two liquid funds are tradable on Alpaca
        prior_confirmed=True, tradable_declared=True,
        factors=data.factors(pre.dev_end).reindex(head.daily.index), locked=locked_head,
        replications={n: validate.headline(pre, long[n]) for n in SETS}, shares=traded)
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench["net"])
    for key in ("sharpe", "sharpe_lo", "sharpe_hi", "sharpe_2x", "alpha_t_benchmark",
                "alpha_t_factors", "pbo", "plateau_share", "year_share", "total_without_best"):
        lib.assert_same(d["tier_inputs"][key], getattr(inputs, key), f"tier input {key}", 1e-5)
    lib.assert_same(d["confirmatory_p"]["p"], p_value["p"], "confirmatory p", 1e-5)

    falsifiers = falsifier_table(d, lk, fr)
    met = [name for name, f in falsifiers.items() if f["met"]]
    saved = {"result": d, "locked": lk, "replication": fr}
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    shown = ("window", "n", "headline_1x", "january_1x", "headline_13", "january_13",
             "benchmark", "gold", "matched_1x", "matched_13", "1x_against_benchmark",
             "13_against_benchmark", "1x_against_matched", "13_against_matched",
             "cell_spread_1x", "cell_spread_13", "rebalancing_never_reset",
             "index_largest_drawdown", "correlation_of_the_parts", "diagnostics")
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the reader's verdict", "full_numbers": "locked.json",
            **pick(lk, *shown, "second", "sixty_forty", "thirds", "rebalancing_never_reset_period",
                   "alpha_factors_1x", "alpha_factors_13", "references"),
            "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {
            **meta, "stage": "replication 1971 to 2004",
            "full_numbers": "replication_<set>.json (yearly returns stay outside git)",
            **{n: pick(fr[n], *shown, "sub_periods", "from_1975",
                       "criterion_6_t_of_mean_excess",
                       "gold_fixing_against_world_bank_average") for n in SETS}},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "falsifiers_met": met, "own_trials": registry.own_trials(CANDIDATE),
            "dsr_development_run": d["tier_inputs"]["dsr"],
            "notes": [
                "Criteria 1 and 8 are the reader's declaration (the published figures of the "
                "front matter were seen as excerpts only and not checked). Without them the bench "
                "gives Tier C.",
                "Criterion 6 passes on the t of the mean excess return of the long sets (2.0), "
                "which most share portfolios pass; the difference to the Nasdaq series is "
                "+0.06 with an interval around zero.",
                "Criterion 9: no blind re-implementation; the reader's recomputation of the "
                "development paths agrees exactly but was written after reading the code.",
                "The tier is capped at B by the pre-registration (not blind)."]},
    }
    for name, obj in files.items():
        path = NUMBERS / f"{name}.json"
        path.write_text(json.dumps(rounded(json_safe(obj)), indent=1) + "\n")
        print(f"wrote {path.name} ({path.stat().st_size} bytes)")
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; confirmatory p {p_value['p']:.3f}; own trials "
          f"{registry.own_trials(CANDIDATE)}; dsr {inputs.dsr:.3f}")
    for n, crit in check["criteria"].items():
        print(n, crit["sentence"])
    print("whole shares:", json.dumps(rounded(traded.comparison, 5)),
          np.round(stats.sharpe(traded.daily["excess"], 252)["sharpe"], 4))
    if args.record:
        both = pd.concat([bench, book("locked", "benchmark")])
        folder = write_record(pre, head, locked_head, dev, both, inputs, check, p_value, saved,
                              falsifiers)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
