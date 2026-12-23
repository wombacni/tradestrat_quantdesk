"""Reader's finishing step for ndx_leaders: whole shares (criterion 8), the tier check, the small
result files and the site record, from the SAVED paths of run_dev.py, run_locked.py and
run_replication.py. Same structure as tests_ndx_gold_mix/finish_reader.py.

Nothing of the locked period or of the replication sets is read a second time. The one run here is
the single-date board in whole shares on the DEVELOPMENT window (one registry row, once; later
calls use the saved files).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ndx_leaders/finish_reader.py            # result files
    <python> scripts/nl/tests_ndx_leaders/finish_reader.py --record   # and the record

Written by the reader after the five reads (23 Dec 2026); not part of the frozen code.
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
from tests_ndx_leaders import data, report, rule  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-ndx-leaders"
NUMBERS = report.results_dir()
SETS = ("ndx_survivors_2007_2012", "sp500_members_2002_2026", "large_stocks_five_countries",
        "osap_residual_momentum_1930_2025")
THREE = ("sharpe", "cagr", "largest_loss")
GAP = ("sharpe_difference", "lo", "hi", "cagr_difference")
PARENT_TRIALS = 36          # pre-registration "Trials": parent's trials plus ours


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def grid_of(label: str, source: dict, dataset: str, team: str, purpose: str) -> engine.GridResult:
    """The two forms of the board from the saved paths; Sharpe and average must equal the saved
    ones."""
    daily = lib.split_keys(saved(f"{label}_board_daily"))
    held = lib.split_keys(saved(f"{label}_board_held"))
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={}, note="rebuilt from saved paths")
    settings = {k: v for k, v in source["settings"].items() if k != "cells"}
    results = [lib.rebuild_result(daily[f], held[f], settings, dataset=dataset, info=info)
               for f in ("single_date", "four_tranche")]
    grid = engine.collect(report.FORM_CELLS, results, info)
    gap = (grid.average.daily["net"] - daily["average"]["net"]).abs().max()
    lib.assert_same(0.0, gap, f"{label} average", 1e-12)
    days = pd.DatetimeIndex(source["window"])
    lib.assert_same(source["headline"]["sharpe"], stats.sharpe(
        grid.average.daily.loc[days[0]:days[1], "excess"], 252)["sharpe"], f"{label} Sharpe", 1e-5)
    return grid


def book(label: str, name: str) -> pd.DataFrame:
    return saved(f"{label}_{name}_daily")[name]


def whole_shares(pre) -> shares.SharesResult:
    """The single-date board, 100,000 USD in whole shares, development window (criterion 8)."""
    note = NUMBERS / "whole_shares.json"
    place = report.private_dir()
    files = {k: place / f"dev_whole_shares_{k}.parquet"
             for k in ("daily", "held", "shares", "fractional", "nav")}
    if not note.exists():
        panel = guard.dev_panel(CANDIDATE, data.fetch_ndx)
        spec = report.spec_of("ndx")
        market = rule.market_of(panel, spec.bench)
        weights, _ = rule.book(market, 1, spec.first_fill)
        used = [c for c in weights.columns if (weights[c] != 0).any()]
        info = engine.RunInfo(
            team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares", purpose="dev",
            params={"form": "single_date", "capital": 100000},
            note="criterion 8; prices are total-return levels, not traded prices")
        got = shares.run_shares(
            panel.prices[used], weights[used], report.costs_of(pre.costs, spec), rf=panel.rf,
            cash=pre.cash, missing="hold", delisting=report.DELISTING, panel=panel, info=info)
        got.daily.to_parquet(files["daily"])
        got.held.to_parquet(files["held"])
        got.shares.to_parquet(files["shares"])
        got.fractional.to_parquet(files["fractional"])
        got.nav.to_frame("nav").to_parquet(files["nav"])
        report.write_json(note, {
            "id": CANDIDATE, "reader": READER, "form": "single_date", "capital": 100000,
            "window": [got.daily.index[0], got.daily.index[-1]],
            "sharpe": stats.sharpe(got.daily["excess"], 252)["sharpe"],
            "prices": "total-return levels (adjusted), so share counts are approximate",
            "comparison": got.comparison, "settings": got.diagnostics["settings"]})
    meta = json.loads(note.read_text())
    return shares.SharesResult(
        daily=pd.read_parquet(files["daily"]), held=pd.read_parquet(files["held"]),
        contributions=pd.Series(dtype=float), diagnostics={"settings": meta["settings"]},
        info=engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares",
                            purpose="dev", params={}),
        dataset=pre.dataset, ppy=252, nav=pd.read_parquet(files["nav"])["nav"],
        shares=pd.read_parquet(files["shares"]),
        fractional=pd.read_parquet(files["fractional"]), comparison=meta["comparison"])


def replicated(fr: dict) -> tuple:
    """Criterion 6 as the pre-registration reads it: the two US sets cannot count; the five
    countries count only if BOTH t (excess return, minus equal weight) reach 1.5; of the OSAP
    portfolio only the years after the paper (2010 to 2025) count."""
    out = []
    for name in SETS[:2]:
        o = fr[name]
        out.append(tier.Replicated(name, o["headline"]["sharpe"], o["t_of_mean_excess"], False))
    five = fr[SETS[2]]
    c6 = five["criterion_6"]
    out.append(tier.Replicated(SETS[2], five["headline"]["sharpe"],
                               min(c6["t_net_excess"], c6["t_net_minus_equal_weight"]), True))
    monthly = saved("replication_osap_monthly")["main"]["excess"].loc["2010-01-01":]
    out.append(tier.Replicated(SETS[3], stats.sharpe(monthly, 12)["sharpe"],
                               stats.mean_t(monthly, ppy=12)["t"], True))
    return tuple(out)


def sp500_subperiods() -> dict:
    """CAGR, excess Sharpe and largest loss of the S&P set's saved paths in its three periods."""
    label = "replication_sp500_members_2002_2026"
    board = saved(f"{label}_board_daily")
    plain = saved(f"{label}_plain_daily")
    paths = {"single_date": board["single_date"], "four_tranche": board["four_tranche"],
             "board": board["average"], "plain": plain["average"],
             "index": book(label, "index"), "equal": book(label, "equal")}
    out = {}
    for a, b in report.spec_of("sp500_members_2002_2026").subperiods:
        out[f"{a[:4]}-{b[:4]}"] = {
            name: {"cagr": report.cagr(d.loc[a:b, "net"], 252),
                   "sharpe": stats.sharpe(d.loc[a:b, "excess"], 252)["sharpe"],
                   "largest_loss": stats.drawdown(d.loc[a:b, "net"])["depth"]}
            for name, d in paths.items()}
    return out


def falsifier_table(lk: dict) -> dict:
    v = lk["verdict"]
    return {
        "1_turnover_not_below_plain_12_1": {
            "met": v["falsifier_1_turnover_not_lower_in_both"],
            "lower_in": v["turnover_lower_than_plain"]},
        "2_return_difference_to_plain_at_double_cost_below_zero": {
            "met": v["falsifier_2_interval_below_zero"],
            **pick(v["falsifier_2_return_difference"], "mean_a_year", "lo", "hi", "n")},
    }


def write_record(pre, head, locked_head, grid, bench, inputs, check, p_value, d, lk, fr,
                 falsifiers) -> Path:
    c = check["criteria"]
    met = [n for n, f in falsifiers.items() if f["met"]]
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c[n]["sentence"] for n in c},
        "confirmatory_p": p_value["p"], "falsifiers_met": met,
        "against_benchmark": {"development": pick(d["headline_against_index"], *GAP),
                              "locked": pick(lk["headline_against_index"], *GAP)},
        "against_plain_momentum": {"development": pick(d["headline_against_plain"], *GAP),
                                   "locked": pick(lk["headline_against_plain"], *GAP)},
        "turnover_a_year": {n: {"board": o["turnover"]["board"]["average"]["turnover_a_year"],
                                "plain": o["turnover"]["plain"]["average"]["turnover_a_year"]}
                            for n, o in (("development", d), ("locked", lk))},
        "replication": {
            **{n: {"mix": pick(fr[n]["headline"], *THREE), "index": pick(fr[n]["index"], *THREE),
                   "plain": pick(fr[n]["plain"]["average"], *THREE), "counts": False}
               for n in SETS[:2]},
            SETS[2]: {"board": pick(fr[SETS[2]]["headline"], *THREE),
                      "plain": pick(fr[SETS[2]]["plain"], *THREE),
                      "equal": pick(fr[SETS[2]]["equal"], *THREE),
                      "counts": fr[SETS[2]]["criterion_6"]["counts"]}},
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
        name="Nasdaq-100 leaders board, ten names",
        verdict="inconclusive",
        verdict_text=(
            "Ten Nasdaq-100 leaders, ranked by their own move against the index and kept while in "
            "the best 25, traded half as much as plain 12-month momentum, but did not beat the "
            "Nasdaq-100 per unit of risk after 2018 and showed no lead over plain momentum that "
            "chance would not explain."),
        universe="Nasdaq-100 members as of each decision date, ten names",
        benchmark="QQQ",
        data_source="Local research store: daily adjusted closes of member stocks, a "
                    "delisted-stock set for members without a store file, Yahoo adjusted closes "
                    "of QQQ, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_ndx_leaders/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the desk had read momentum on these members to 2026.",
            "The delisted-stock set is of doubtful origin, has no delisting returns (-30% "
            "assumed) and three unrepaired 2-for-1 split days (no board held them).",
            "Members without a price series were mostly taken over later, which flatters the "
            "stock books and not QQQ.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=grid, grid=dict(pre.grid),
        benchmark_returns=bench["net"],
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (cap B). Not met: 3 (alpha t "
            f"{inputs.alpha_t_benchmark:.2f} against QQQ, 3.0 needed) and 6 (no replication set "
            "that can count passes).",
            "Headline: mean of a single-date form and a four-tranche form of ten names each.",
            "No falsifier registered in advance was met. Ten names: the book is concentrated, and "
            "the return depends strongly on the day of the month it trades.",
            "The survivor-only years 2007 to 2012 are biased upward and are not in this record.",
        ],
        stage=stage, family="stock_momentum", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    d, lk = (json.loads((NUMBERS / f"{n}.json").read_text()) for n in ("result", "locked"))
    fr = {n: json.loads((NUMBERS / f"replication_{n}.json").read_text()) for n in SETS}

    dev = grid_of("dev", d, pre.dataset, "ndx_leaders developer", "dev")
    locked = grid_of("locked", lk, pre.dataset, READER, "locked")
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    bench = book("dev", "index")
    traded = whole_shares(pre)

    factors = data.factors(pre.dev_end).reindex(head.daily.index)
    inputs = tier.from_results(
        pre, head, dev, benchmark=bench["net"],
        # reader's judgement: momentum and residual momentum are older published evidence (the
        # pre-registration claims none for this score); Nasdaq-100 names trade on Alpaca
        prior_confirmed=True, tradable_declared=True, factors=factors, locked=locked_head,
        shares=traded)
    inputs = replace(inputs, replications=replicated(fr))
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench["net"])
    for key in ("sharpe", "sharpe_lo", "sharpe_hi", "sharpe_2x", "alpha_t_benchmark",
                "alpha_t_factors", "plateau_share", "year_share", "total_without_best"):
        lib.assert_same(d["tier_inputs"][key], getattr(inputs, key), f"tier input {key}", 1e-5)
    lib.assert_same(d["confirmatory_p"]["p"], p_value["p"], "confirmatory p", 1e-5)
    line_n = inputs.n_trials + PARENT_TRIALS
    line_dsr = stats.dsr(head.daily["excess"],
                         trial_sharpes=registry.own_trial_sharpes(CANDIDATE), n_trials=line_n,
                         ppy=252)["dsr"]

    falsifiers = falsifier_table(lk)
    met = [name for name, f in falsifiers.items() if f["met"]]
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    shown = ("window", "n", "headline", "forms", "index", "plain", "equal", "parent",
             "index_beta_development", "index_beta_locked", "index_beta_own_period",
             "headline_against_index", "headline_against_plain", "headline_against_parent",
             "turnover", "beta_forecast", "top_five", "tranches", "alpha_factors",
             "eligible_names", "series_ended_while_held", "board_delisting_0",
             "plain_delisting_0")
    files = {
        "result_locked": {**meta, "stage": "locked, with the reader's verdict",
                          "full_numbers": "locked.json", **pick(lk, *shown),
                          "falsifiers": falsifiers, "falsifiers_met": met},
        "result_replication": {
            **meta, "stage": "replication", "full_numbers": "replication_<set>.json",
            **{n: pick(fr[n], *shown, "t_of_mean_excess") for n in SETS[:2]},
            "sp500_by_period": sp500_subperiods(),
            SETS[2]: pick(fr[SETS[2]], "window", "n", "headline", "forms", "plain", "equal",
                          "headline_against_plain", "headline_against_equal", "criterion_6",
                          "turnover", "countries"),
            SETS[3]: pick(fr[SETS[3]], "top_decile_minus_market_less_cost",
                          "minus_plain_momentum_top_decile", "criterion_6", "legs")},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "falsifiers_met": met, "own_trials": registry.own_trials(CANDIDATE),
            "dsr_development_run": d["tier_inputs"]["dsr"],
            "deflated_sharpe_with_parent_trials": {"n_trials": line_n, "dsr": line_dsr},
            "notes": [
                "Criteria 1 and 8 are the reader's declaration. Whole shares were run for the "
                "single-date form on total-return levels.",
                "Criterion 6 is read as the pre-registration says: the two US sets cannot count, "
                "the five countries need both t of 1.5, of OSAP only 2010 to 2025 counts.",
                "Criterion 9: no blind re-implementation; the reader's recomputation of the "
                "single-date development path agrees exactly but was written after reading the "
                "code.",
                "Tier C: neither criterion 3 nor 6 is met."]},
    }
    for name, obj in files.items():
        report.write_json(NUMBERS / f"{name}.json", json_safe(obj), overwrite=True)
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; confirmatory p {p_value['p']:.3f}; dsr {inputs.dsr:.3f} on "
          f"{inputs.n_trials}, {line_dsr:.3f} on {line_n}")
    for crit in check["criteria"].values():
        print(crit["sentence"])
    print("whole shares:", report.rounded(traded.comparison, 5),
          round(stats.sharpe(traded.daily["excess"], 252)["sharpe"], 4))
    print("sp500:", json.dumps(report.rounded(files["result_replication"]["sp500_by_period"], 3)))
    if args.record:
        both = pd.concat([bench, book("locked", "index")])
        folder = write_record(pre, head, locked_head, dev, both, inputs, check, p_value, d, lk,
                              fr, falsifiers)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
