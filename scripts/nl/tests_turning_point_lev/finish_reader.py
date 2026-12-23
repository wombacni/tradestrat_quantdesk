"""Reader's finishing step for turning_point_lev: whole shares (criterion 8), the tier check, the
small result files and the site record, from the SAVED paths of run_dev.py, run_locked.py and
run_replication.py. Same structure as tests_ndx_gold_mix/finish_reader.py.

Nothing of the locked period, the replication sets or the side read is read a second time. The one
run here is the published cell at scale 0.5 (the form that fits the account limit) in whole shares
on the DEVELOPMENT window (one registry row, once; later calls use the saved files).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_turning_point_lev/finish_reader.py            # result files
    <python> scripts/nl/tests_turning_point_lev/finish_reader.py --record   # and the record

Written by the reader after the reads (23 Dec 2026); not part of the frozen code.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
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

from tests_turning_point_lev import data, readings, report, rule  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-turning-point"
NUMBERS = report.results_dir()
SINGLE = {"us_market_1927_1968": "US_MARKET", "nasdaq_composite_1972_1999": "^IXIC",
          "nasdaq_100_1986_1999": "^NDX"}       # sets of one series: one path each
CHECKED = {"form": "published", "scale": 0.5}   # the whole-share cell
GAP = ("difference", "lo", "hi")


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def saved_paths(label: str, symbol: str) -> dict[str, pd.DataFrame]:
    name = symbol.replace("^", "").replace(".", "_")
    frame = pd.read_parquet(report.private_dir() / f"{label}_{name}_daily.parquet")
    return {k: v.dropna(how="all") for k, v in lib.split_keys(frame).items()}


def grid_of(label: str, symbol: str, source: dict, dataset: str, team: str, purpose: str):
    """The saved cells of one instrument as a ``GridResult``; every Sharpe must equal the saved
    one. One instrument: the weights held at the start of a day are the column ``long``."""
    paths = saved_paths(label, symbol)
    cells = [{"form": c["form"], "scale": c["scale"]} for c in source["cells"]]
    info = engine.RunInfo(team=team, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={"instrument": symbol}, note="rebuilt from saved paths")
    results = [lib.rebuild_result(
        paths[f"cell {report.key_of(c)}"], paths[f"cell {report.key_of(c)}"][["long"]]
        .rename(columns={"long": symbol}), source["settings"], dataset=dataset, info=info)
        for c in cells]
    grid = engine.collect(cells, results, info)
    lib.assert_same(source["headline_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"],
                    f"{label} {symbol}", 1e-5)
    for cell, result in zip(source["cells"], grid.results, strict=True):
        lib.assert_same(cell["sharpe"], stats.sharpe(result.daily["excess"], 252)["sharpe"],
                        f"{label} {symbol} {cell['form']} {cell['scale']}", 1e-5)
    return grid


def whole_shares(pre) -> shares.SharesResult:
    """100,000 USD in whole shares of SPY, development window (criterion 8)."""
    saved, store = NUMBERS / "whole_shares.json", report.private_dir()
    files = {k: store / f"dev_whole_shares_{k}.parquet"
             for k in ("daily", "held", "shares", "fractional", "nav")}
    if not saved.exists():
        panel = guard.dev_panel(CANDIDATE, data.fetch_funds_check)
        weights = rule.signal(panel, exchange=rule.FUND_EXCHANGE, **CHECKED)
        info = engine.RunInfo(
            team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares", purpose="dev",
            params={"instrument": "SPY", **CHECKED, "capital": 100000},
            note="criterion 8 in whole shares; Yahoo closes are split adjusted")
        got = shares.run_shares(
            panel.extra["close"][["SPY"]], weights, engine.Costs(**pre.costs), rf=panel.rf,
            cash=pre.cash, dividends=panel.extra["dividend"][["SPY"]], panel=panel, info=info)
        got.daily.to_parquet(files["daily"])
        got.held.to_parquet(files["held"])
        got.shares.to_parquet(files["shares"])
        got.fractional.to_parquet(files["fractional"])
        got.nav.to_frame("nav").to_parquet(files["nav"])
        report.write_json(saved, {
            "id": CANDIDATE, "reader": READER, "cell": CHECKED, "capital": 100000,
            "window": [got.daily.index[0].date().isoformat(),
                       got.daily.index[-1].date().isoformat()],
            "sharpe": stats.sharpe(got.daily["excess"], 252)["sharpe"],
            "comparison": got.comparison, "settings": got.diagnostics["settings"]})
    meta = json.loads(saved.read_text())
    return shares.SharesResult(
        daily=pd.read_parquet(files["daily"]), held=pd.read_parquet(files["held"]),
        contributions=pd.Series(dtype=float), diagnostics={"settings": meta["settings"]},
        info=engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares",
                            purpose="dev", params={}),
        dataset=pre.dataset, ppy=252, nav=pd.read_parquet(files["nav"])["nav"],
        shares=pd.read_parquet(files["shares"]),
        fractional=pd.read_parquet(files["fractional"]), comparison=meta["comparison"])


def series_figures(label: str, symbol: str, stat: dict) -> dict:
    """The figures of one series: rule average, index, constant leverage, and the t of the mean
    excess return of the rule (from the saved path)."""
    paths = saved_paths(label, symbol)
    out = {"window": stat["window"], "regression_beta": stat["headline_regression_beta"]}
    books = {"rule": paths["average of the cells"], "index": paths["index"],
             "constant": report.mean_path([v for k, v in paths.items()
                                           if k.startswith("constant_k")])}
    for name, daily in books.items():
        tail, _ = readings.worst_months_mean(readings.months(daily["net"]))
        out[name] = {
            "sharpe": stats.sharpe(daily["excess"], 252)["sharpe"],
            "cagr": readings.growth(daily["net"], 252)["cagr"],
            "largest_loss": stats.drawdown(daily["net"])["depth"],
            "worst_month": float(readings.months(daily["net"]).min()),
            "mean_worst_months": tail, "average_exposure": float(daily["long"].mean())}
    out["t_mean_excess"] = stats.mean_t(books["rule"]["excess"], ppy=252)["t"]
    out["growth_minus_constant"] = stat["against_constant_k"]["growth"]["growth_difference"]
    return out


def write_record(pre, head, locked_head, grid, bench, inputs, check, p_value, verdict) -> Path:
    c = check["criteria"]
    failed = ", ".join(f"{n} ({c[n]['name']})" for n in check["failed"])
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c[n]["sentence"] for n in c},
        "confirmatory_p": p_value["p"],
        "loss_claim": verdict["loss_claim"],
        "loss_readings": {"series_holding": verdict["series_holding"],
                          "series": verdict["series"], "needed": verdict["series_needed"]},
        "sign_test": verdict["b_sign_test"],
        "growth_interval_below_zero": verdict["growth_interval_below_zero"],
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
        name="Turning-point leverage on the S&P 500",
        verdict="no_edge",
        verdict_text=(
            "Holding more of the S&P 500 after calm rising months lost less than constant "
            "leverage of the same size in the long US and Nasdaq histories, but not in enough "
            "series to pass the test fixed in advance, and whether it earns more is not known."),
        universe="SPY (S&P 500 fund), 0 to 2 times, with T-bills or a loan",
        benchmark="SPY",
        data_source="Local research store: Yahoo daily adjusted closes of SPY and QQQ "
                    "(ext/etf_daily), T-bill rate FRED DTB3",
        command="python scripts/nl/tests_turning_point_lev/finish_reader.py --record (from the "
                "saved paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: the development years are the published sample and the desk had read "
            "the US funds to 2026.",
            "No tax, fund fee or daily-reset path of a 2x fund; no forced sale between resets.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=grid, grid=dict(pre.grid),
        benchmark_returns=bench, statistics_only=False,
        caveats=[
            f"Tier {check['tier']} of the next-level protocol (capped at B). Criteria failed: "
            f"{failed}. The loss claim registered in advance is {verdict['loss_claim']}.",
            "The full-scale cells (up to 2 times) exceed the account limit of 1.5 times; only "
            "the half-scale cells fit it.",
            "Headline: average of four cells (published and floor form, full and half scale).",
        ],
        stage=stage, family="index_leverage", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    sets = {r.name: r for r in pre.replication}
    d, lk, verdict = (json.loads((NUMBERS / f"{n}.json").read_text())
                      for n in ("result", "locked", "replication"))
    fr = {n: json.loads((NUMBERS / f"replication_{n}.json").read_text())["series"]
          for n in sets}
    side = json.loads((NUMBERS / f"side_{data.SIDE}.json").read_text())["series"]

    dev = grid_of("dev", "SPY", d["instruments"]["SPY"], pre.dataset,
                  "turning_point developer", "dev")
    locked = grid_of("locked", "SPY", lk["instruments"]["SPY"], pre.dataset, READER, "locked")
    long = {n: grid_of(f"rep_{n}", s, fr[n][s], sets[n].dataset, READER, "replication")
            for n, s in SINGLE.items()}
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    dev_index, locked_index = (saved_paths(x, "SPY")["index"] for x in ("dev", "locked"))
    traded = whole_shares(pre)

    # criteria 1 and 8 are the reader's declaration, as for the sister tests
    inputs = tier.from_results(
        pre, head, dev, benchmark=dev_index["net"], prior_confirmed=True, tradable_declared=True,
        factors=data.factors(pre.dev_end).reindex(head.daily.index), locked=locked_head,
        replications={n: validate.headline(pre, long[n]) for n in SINGLE}, shares=traded)
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=dev_index["net"])
    stored = d["instruments"]["SPY"]
    for key in ("sharpe", "sharpe_lo", "sharpe_hi", "sharpe_2x", "alpha_t_benchmark",
                "alpha_t_factors", "plateau_share", "year_share", "total_without_best"):
        lib.assert_same(stored["tier_inputs"][key], getattr(inputs, key), f"tier {key}", 1e-5)
    lib.assert_same(stored["confirmatory_p"]["p"], p_value["p"], "confirmatory p", 1e-5)

    series = {f"{n}: {s}": series_figures(f"rep_{n}", s, fr[n][s]) for n in sets for s in fr[n]}
    series |= {f"{data.SIDE}: US_MARKET":
               series_figures(f"side_{data.SIDE}", "US_MARKET", side["US_MARKET"])}
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    keys = ("window", "n", "headline_average", "headline_regression_beta", "index",
            "constant_k_average", "constant_b_average", "financing_scenario_average",
            "average_200", "cells", "episodes", "errors")
    files = {
        "result_locked": {
            **meta, "stage": "locked period", "full_numbers": "locked.json",
            "instruments": {n: {
                **pick(s, *keys),
                "growth_against_constant_k": {
                    g: pick(s["against_constant_k"]["growth"][g], *GAP)
                    for g in ("growth_difference", "mean_part", "variance_drag_part")}}
                for n, s in lk["instruments"].items()},
            "checks": lk["verdict"], "data_check": lk["data_check"]},
        "result_replication": {
            **meta, "stage": "replication sets and side read (robustness, not judged)",
            "full_numbers": "replication_<set>.json, side_<set>.json, replication.json",
            "series": series,
            "verdict": pick(verdict, "series", "complete", "loss_readings_hold",
                            "series_holding", "a_loss_readings", "b_sign_test", "clusters",
                            "loss_claim", "growth_interval_below_zero",
                            "insurance_at_a_price_not_a_strategy", "missing")},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "own_trials": registry.own_trials(CANDIDATE),
            "notes": [
                "Criteria 1 and 8 are the reader's declaration. Without them the bench gives "
                "Tier C.",
                "Criterion 6 passes on the t of the mean excess return of single-series sets, "
                "which the index itself also passes on the long US set.",
                "The seven non-US indices are one set without a registered way to pool them; "
                "they are not given to the bench.",
                "Criterion 9: no blind re-implementation; the reader recomputed the development "
                "cells exactly, after reading the code."]},
    }
    for name, obj in files.items():
        report.write_json(NUMBERS / f"{name}.json", obj, overwrite=True)
        print(f"wrote {name}.json ({(NUMBERS / f'{name}.json').stat().st_size} bytes)")
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"confirmatory p {p_value['p']:.3f}; own trials {registry.own_trials(CANDIDATE)}; "
          f"dsr {inputs.dsr:.3f}")
    for n, crit in check["criteria"].items():
        print(n, crit["sentence"])
    for name, s in series.items():
        print(name, "t", round(s["t_mean_excess"], 2),
              {k: (round(s[k]["worst_month"], 3), round(s[k]["mean_worst_months"], 3))
               for k in ("rule", "index", "constant")})
    print("whole shares:", report.rounded(report.json_safe(traded.comparison), 5),
          round(stats.sharpe(traded.daily["excess"], 252)["sharpe"], 4))
    if args.record:
        bench = pd.concat([dev_index["net"], locked_index["net"]])
        folder = write_record(pre, head, locked_head, dev, bench, inputs, check, p_value,
                              verdict)
        print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
