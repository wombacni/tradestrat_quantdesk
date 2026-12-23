"""Reader's finishing step for learned_weights_v2: the correction of the OSAP long side of
RealizedVol, the tier check, the small result files and the site record, from the SAVED outputs of
run_dev.py, run_locked.py and run_replication.py.

No strategy is run again and nothing of the locked period or the foreign set is read a second time.
One table is loaded again: the OSAP deciles (already read), because the frozen constants took
portfolio 01 of RealizedVol as its long side; portfolio 10 is (``LS`` = 10 - 01 and the published
sign of RealizedVol is negative). The two affected registry rows are marked invalid and replaced.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_learned_weights_v2/finish_reader.py            # result files
    <python> scripts/nl/tests_learned_weights_v2/finish_reader.py --record   # and the record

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

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, record, registry, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402
from tests_learned_weights import rule as parent_rule  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_learned_weights_v2 import data, report, rule  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-learned-v2"
NUMBERS = report.results_dir()
CELLS = (60, 240, 960)
BOOKS = ("composite", "mom", "equal_weight", "bench")
PARENT_TRIALS = 3
THREE = ("sharpe", "cagr", "largest_loss")


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def load(name: str) -> dict:
    return json.loads((NUMBERS / f"{name}.json").read_text())


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


# ------------------------------------------------------------------------ the OSAP correction
def osap_corrected(pre) -> dict:
    """The long-side table with portfolio 10 of RealizedVol; written and registered once."""
    path = NUMBERS / "replication_osap_corrected.json"
    if path.exists():
        return load("replication_osap_corrected")
    first = load("replication_osap")
    parent_rule.CONFIG["osap"]["signals"]["RealizedVol"] = ["10", 2000]   # in memory only
    levels = data.fetch_osap(None, pd.Timestamp("2025-12-31"))["prices"]
    returns = levels.pct_change(fill_method=None).iloc[1:]
    returns = returns[returns.index >= pd.Timestamp("1930-06-30")]
    pairs = {"Mom12m": ("Mom12m", "Mom12m_mean", 1989),
             "High52": ("High52", "High52_mean", 2001),
             "ResidualMomentum": ("ResidualMomentum", "ResidualMomentum_mean", 2009),
             "RealizedVol": ("RealizedVol", "RealizedVol_mean", 2000),
             "mean_of_the_four": ("long", "mean", None)}
    out: dict = {"signals": {}}
    for name, (long, mean, last_year) in pairs.items():
        gap = (returns[long] - returns[mean]).rename(name)
        block = {"whole": report.mean_block(gap), "sharpe": stats.sharpe(gap, 12)["sharpe"]}
        if last_year is not None:
            block["paper_sample_ends"] = last_year
            block["after_the_sample"] = report.mean_block(gap[gap.index.year > last_year])
        for a, b in rule.CONFIG["osap_windows"]:
            block[f"{a}_to_{b}"] = report.mean_block(gap[(gap.index.year >= int(a))
                                                         & (gap.index.year <= int(b))])
        out["signals"][name] = block
    for name in ("Mom12m", "High52", "ResidualMomentum"):   # same numbers as the logged read
        lib.assert_same(first["signals"][name]["whole"]["mean"],
                        out["signals"][name]["whole"]["mean"], name, 1e-5)
    reason = ("wrong long side: the frozen constants take portfolio 01 of RealizedVol (high "
              "volatility) although the pre-registration says the long decile (10)")
    for name in ("RealizedVol", "mean_of_the_four"):
        registry.mark_invalid({"candidate": CANDIDATE, "hypothesis_id": "R2_osap_long_side",
                               "params": {"signal": name}}, reason, team=READER)
    one = {r.name: r for r in pre.replication}["osap_single_features_long_side"]
    rows = []
    for name in ("RealizedVol", "mean_of_the_four"):
        info = engine.RunInfo(team=READER, candidate=CANDIDATE,
                              hypothesis_id="R2_osap_long_side", purpose="replication",
                              params={"signal": name, "long_port": "10"},
                              note="correction of the long side; context only")
        rows.append((info, one.dataset, ("1930-06-30", "2025-12-31"),
                     out["signals"][name]["sharpe"]))
    registry.record_many(rows)
    out = {"id": CANDIDATE, "reader": READER, "stage": "replication osap, corrected",
           "correction": reason + "; found by the reader after the read; no criterion affected",
           **out}
    report.write_json(path, out)
    return out


# -------------------------------------------------------------- what the added months showed
def feature_target_correlations(locked: dict) -> dict:
    """Each signed metric's mean rank correlation with the 63-session target, from the fits' own
    inputs: over the training months of the 2018 fit, and over those the fit of 2025 has more."""
    fits = {f["date"]: f for f in locked["weights"]["fits"]}
    a, b = fits["2018-12-31"], fits["2025-12-31"]
    key = "mean_rank_correlation_of_signed_feature_with_target"
    n, m = a["training_months"], b["training_months"]
    return {"months_to_2018_fit": n, "months_added_by_2025_fit": m - n,
            "to_2018_fit": a[key],
            "added_months": {k: (b[key][k] * m - a[key][k] * n) / (m - n) for k in a[key]}}


# ------------------------------------------------------------------------------- the tier
def grid_of(label: str, pre, source: dict, dataset: str, team: str) -> engine.GridResult:
    settings = {"lag": 1, "cash": pre.cash, "execution": None, "kind": label, **pre.costs}
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=label,
                          params={}, note="rebuilt from saved paths")
    results = [lib.rebuild_result(saved(f"{label}_prior_{m}_daily"),
                                  saved(f"{label}_prior_{m}_held"), settings, dataset=dataset,
                                  info=info) for m in CELLS]
    grid = engine.collect([{"prior_months": m} for m in CELLS], results, info)
    lib.assert_same(source["books"]["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-5)
    return grid


def files_and_record(write_record: bool) -> None:
    pre, frozen = prereg.require_frozen(CANDIDATE)
    d, lk = load("result"), load("locked")
    fr, first_osap = load("replication_foreign"), load("replication_osap")
    osap = osap_corrected(pre)
    dev = grid_of("dev", pre, d, pre.dataset, "learned_weights_v2 developer")
    locked = grid_of("locked", pre, lk, pre.dataset, READER)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    comp = {s: saved(f"{s}_composite_daily") for s in ("dev", "locked")}
    spy = {s: saved(f"{s}_bench_daily") for s in ("dev", "locked")}

    factors = data.base.factors(pre.dev_end).reindex(head.daily.index)
    inputs = tier.from_results(
        pre, head, dev, benchmark=comp["dev"]["net"],
        # reader's judgement: the published evidence is for the fixed signs, this model reverses
        # them and the pre-registration claims no mechanism of its own
        prior_confirmed=False, tradable_declared=True, factors=factors, locked=locked_head)
    abroad = fr["books"]["headline_grid_average"]["sharpe"]
    inputs = replace(inputs, replications=(
        tier.Replicated("five_foreign_indices_us_weights", abroad,
                        fr["criterion_6"]["t_mean_excess"], False),
        tier.Replicated("osap_single_features_long_side",
                        osap["signals"]["mean_of_the_four"]["sharpe"],
                        osap["signals"]["mean_of_the_four"]["whole"]["t"], False)))
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=comp["dev"]["net"])
    line_n = registry.count_trials(CANDIDATE) + PARENT_TRIALS
    line_dsr = stats.dsr(head.daily["excess"],
                         trial_sharpes=registry.own_trial_sharpes(CANDIDATE), n_trials=line_n,
                         ppy=252)["dsr"]

    ranks, after = lk["rank_correlations"], lk["rank_correlations"]["after_momentum"]
    abroad_ranks = {k: fr[k]["rank_correlations"] for k in ("whole_period", "from_2019")}
    falsifiers = {
        "1_stop_forecast_equals_composite": {
            "met": d["stop_reading"]["stop"], "limit": d["stop_reading"]["limit"],
            "correlation_with_composite":
                d["stop_reading"]["mean_rank_correlation_with_composite"]},
        "2_locked_difference_or_own_correlation_not_positive": {
            "met": lk["verdict"]["falsifier_2_difference_or_own_correlation_not_positive"],
            "learned_minus_composite": pick(ranks["learned_minus_composite"],
                                            "mean", "t", "lo", "hi"),
            "learned": pick(ranks["learned"], "mean", "t", "lo", "hi")},
        "3_locked_nothing_left_after_momentum": {
            "met": lk["verdict"]["falsifier_3_nothing_left_after_momentum"],
            "learned": pick(after["learned"], "mean", "t")},
        "4_abroad": {
            "met": fr["verdict"]["falsified_abroad"],
            **{k: {"learned": pick(v["learned"], "mean", "t"),
                   "learned_minus_composite": pick(v["learned_minus_composite"], "mean", "t")}
               for k, v in abroad_ranks.items()}},
    }
    met = [name for name, f in falsifiers.items() if f["met"]]
    outcome = "falsified in the locked period and abroad"
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    period = ("headline_grid_average", "books", "headline_against", "alpha_against_factors",
              "series_that_ended_while_held", "headline_with_other_delisting_returns")
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the reader's verdict", "full_numbers": "locked.json",
            "outcome": outcome, "falsifiers": falsifiers, "falsifiers_met": met,
            "rank_correlations": ranks, "turnover": lk["turnover"],
            "books": pick(lk["books"], *period),
            "feature_target_correlations": feature_target_correlations(lk)},
        "result_replication": {
            **meta, "stage": "replication",
            "full_numbers": "replication_foreign.json, replication_osap_corrected.json",
            "foreign": {"verdict": fr["verdict"], "weight_signs": fr["weight_signs"],
                        "books": pick(fr["books"], *period), "criterion_6": fr["criterion_6"]},
            "osap": osap["signals"], "osap_correction": osap["correction"],
            "osap_as_first_read_realized_vol": first_osap["signals"]["RealizedVol"]["whole"]},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "outcome": outcome, "falsifiers_met": met,
            "own_trials": registry.own_trials(CANDIDATE),
            "deflated_sharpe_with_parent_trials": {"n_trials": line_n, "dsr": line_dsr},
            "notes": [
                "Criterion 1 is the reader's judgement: the published evidence is for the fixed "
                "signs, not for the reversed ones the model uses.",
                "Criterion 8: tradable by declaration; no whole-share run (tier C without it).",
                "Criterion 6: neither set can count (survivors abroad; OSAP is context only).",
                "Criterion 9: no blind re-implementation. The reader recomputed the development "
                "rank correlations and two fits outside the code; they agree."]},
    }
    for name, obj in files.items():
        report.write_json(NUMBERS / f"{name}.json", json_safe(obj), overwrite=True)
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; p {p_value['p']:.3f}; dsr {inputs.dsr:.3f} on "
          f"{inputs.n_trials}, {line_dsr:.3f} on {line_n}")
    for crit in check["criteria"].values():
        print(crit["sentence"])
    print(json.dumps(report.rounded(files["result_locked"]["feature_target_correlations"], 4)))
    print(json.dumps({k: {w: (round(v[w]["mean"] * 100, 3), round(v[w]["t"], 2))
                          for w in ("whole", "2006_to_2018", "2019_to_2025")}
                      for k, v in osap["signals"].items()}))
    if not write_record:
        return

    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": met, "outcome": outcome,
        "rank_correlation_locked": {k: ranks[k]["mean"] for k in
                                    ("learned", "composite", "mom", "learned_minus_composite")},
        "against_composite": {
            n: pick(src["books"]["headline_against"]["composite"],
                    "sharpe_difference", "lo", "hi", "cagr_difference")
            for n, src in (("development", d), ("locked", lk))},
        "books_locked": {k: pick(v, *THREE) for k, v in lk["books"]["books"].items()},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Learned weights on five price metrics, signs from the data",
        verdict="lags_benchmark",
        verdict_text=(
            "A model that learns each year the weight and sign of five price metrics turned most "
            "of the published signs around and bought fallen, volatile large stocks. In the years "
            "it never saw it did not rank stocks better than their equal-weight mix, and the same "
            "weights failed on five foreign indices."),
        universe="S&P 500 members as of each date, 30 names",
        benchmark="SPY",
        data_source="Local research store: daily adjusted closes of member stocks, a "
                    "delisted-stock set for members without a store file, Yahoo adjusted closes "
                    "of SPY, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_learned_weights_v2/finish_reader.py --record (from the "
                "saved paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Development years are a panel of survivors (before 2011) or incomplete (before "
            "2019); the fits learn mostly on them.",
            "Not blind: the parent's fit inputs were seen and the desk had read these stocks.",
            "The delisted-stock set is of doubtful origin and has no delisting returns (-30% "
            "assumed); the split repair rule rescaled a few real falls of March 2020.",
        ],
        run_date=RUN_DATE, deflated_sharpe=line_dsr, tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=pd.concat([spy["dev"]["net"], spy["locked"]["net"]]),
        caveats=[
            f"Tier {check['tier']} (cap B). Falsified in the locked period and abroad.",
            "Headline: average of the books of three shrinkage strengths, 30 names each.",
            "The deflated Sharpe is computed on the 32 trials of the line, parent included.",
            "The return rows cannot decide: the sample is far too short for them; the ranking "
            "figures are the test.",
        ],
        stage=stage, family="learned_models", parent=rule.CONFIG["parent"], extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")
    print(f"rows: {np.sum(registry.read()['candidate'] == CANDIDATE)}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    files_and_record(parser.parse_args().record)


if __name__ == "__main__":
    main()
