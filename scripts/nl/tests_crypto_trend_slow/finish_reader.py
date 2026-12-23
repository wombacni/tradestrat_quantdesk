"""Reader's finishing step for crypto_trend_slow: result_locked.json, result_replication.json,
result_tier.json and the site record, from the SAVED paths of run_dev.py, run_locked.py and
run_replication.py. No crypto data is read and no book is run again (SPY is read for the session
calendar and the mix).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_crypto_trend_slow/finish_reader.py [--record]

Written by the reader after the reads (23 Dec 2026); not part of the frozen code.
"""

from __future__ import annotations

import argparse
import json
import os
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
from tests_crypto_trend import data as parent_data  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402

CANDIDATE, RUN, RUN_DATE = "crypto_trend_slow", "local-2026-12-23", "2026-12-23"
READER = "reader-sonnet-crypto_trend_slow"
SET_REP = "other_kraken_coins"
NUMBERS = ROOT / "docs" / "research" / "next-level" / "results" / CANDIDATE
SERIES = Path(os.environ["QUANTDESK_STORE"]) / "nl_results" / CANDIDATE


def saved(folder: Path, name: str, kind: str = "daily") -> dict[str, pd.DataFrame]:
    return lib.split_keys(pd.read_parquet(folder / f"{name}_{kind}.parquet"))


def grid_of(folder: Path, name: str, pre, purpose: str) -> engine.GridResult:
    settings = json.loads((folder / "engine.json").read_text())["runs"][name]["settings"]
    info = engine.RunInfo(READER, CANDIDATE, "H1", purpose, {}, "rebuilt from saved paths")
    return lib.rebuild_grid(saved(folder, name), saved(folder, name, "held"),
                            validate.grid_cells(pre.grid), settings, dataset=pre.dataset,
                            info=info, ppy=365)


def single_of(folder: Path, name: str, pre, purpose: str) -> engine.Result:
    settings = json.loads((folder / "engine.json").read_text())["runs"][name]["settings"]
    info = engine.RunInfo(READER, CANDIDATE, "H1", purpose, {}, "rebuilt from saved paths")
    daily, held = saved(folder, name)["average"], saved(folder, name, "held")["average"]
    return lib.rebuild_result(daily, held, settings, dataset=pre.dataset, info=info, ppy=365)


def on_sessions(result: engine.Result, sessions) -> engine.Result:
    h = validate.onto_sessions(validate.from_result(result), sessions)
    return engine.Result(daily=h.daily, held=h.held, contributions=pd.Series(dtype=float),
                         diagnostics={"settings": h.settings}, info=result.info,
                         dataset=result.dataset, ppy=252)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    dev = json.loads((NUMBERS / "result.json").read_text())
    locked = json.loads((NUMBERS / "locked.json").read_text())
    rep = json.loads((NUMBERS / f"replication_{SET_REP}.json").read_text())["sets"][SET_REP]

    grid = grid_of(SERIES, "rule", pre, "dev")
    locked_grid = grid_of(SERIES / "locked", "rule", pre, "locked")
    holding = single_of(SERIES, "holding", pre, "dev")
    head = validate.headline(pre, grid)
    locked_head = validate.headline(pre, locked_grid)
    spy = parent_data.load_spy(pre.locked_end)
    spy_dev = spy[spy.index <= pd.Timestamp(pre.dev_end)]
    spy_total = spy_dev.pct_change().dropna()
    rf = validate.onto_sessions(head, spy_total.index).daily["rf"]
    base = (spy_total.reindex(rf.index) - rf).rename("spy")

    rep_excess = saved(SERIES / SET_REP, "rule")["average"]["excess"]
    rep_t = stats.mean_t(rep_excess, ppy=365)
    inputs = tier.from_results(pre, head, grid, benchmark=holding.daily["net"],
                               prior_confirmed=True, tradable_declared=True, base=base,
                               locked=locked_head)
    line = dev["deflated_sharpe"]
    inputs = replace(inputs, dsr=line["line"]["dsr"], n_trials=line["line_trials"],
                     replications=(tier.Replicated(SET_REP, rep["rule"]["sharpe"]["sharpe"],
                                                   rep_t["t"], True),))
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, spy=spy_total)
    f = locked["falsifiers"]
    fired = {"1_cost": f["cost"], "2_loss": f["loss"],
             "3_replication": rep["falsifier_replication"], "4_weekday_form": f["weekday_form"]}

    books = ("rule", "parent", "parent_matched", "holding", "holding_matched", "vol50",
             "weekday_rule")
    lib.write_json(NUMBERS / "result_locked.json", {
        "id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
        "frozen_commit": frozen["commit"], "window": locked["period"],
        "books": {n: {k: locked["books"][n][k] for k in
                      ("sharpe", "sharpe_2x", "cagr", "drawdown", "turnover", "cost_year",
                       "exposure_mean", "worst_30_days")} for n in books},
        "comparisons": locked["comparisons"], "falsifiers": f,
        "parent_reproduction": locked["parent_reproduction"],
        "note": "summary of locked.json"})
    lib.write_json(NUMBERS / "result_replication.json", {
        "id": CANDIDATE, "reader": READER, "set": SET_REP, "t_mean_excess": rep_t,
        "rule": rep["rule"]["sharpe"], "holding": rep["holding"]["sharpe"],
        "difference": rep["rule_vs_holding"]["sharpe_diff"],
        "falsifier": rep["falsifier_replication"],
        "note": "details in replication_other_kraken_coins.json"})
    lib.write_json(NUMBERS / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declared by the reader; no whole-unit run (the parent's "
                  "showed the same sleeve tradable in units), so criterion 8 is not shown.",
                  "Criterion 9: no blind re-implementation; the reader recomputed the "
                  "development rule, parent, matched parent and holding with own code: equal "
                  "to four decimals.",
                  "Deflated Sharpe on the 79 trials of the line (A13)."]}))
    print(check["tier"], check["failed"], check["missing"], fired, p_value["p"], rep_t["t"])
    for c in check["criteria"].values():
        print(c["sentence"])
    if args.record:
        write_record(pre, grid, holding, spy, inputs, check, p_value, fired)


def write_record(pre, grid, holding, spy, inputs, check, p_value, fired) -> None:
    sessions = spy.index
    cells = [on_sessions(r, sessions) for r in grid.results]
    session_grid = engine.collect(grid.cells, cells, on_sessions(grid.average, sessions).info)
    head = validate.headline(pre, session_grid)
    locked_grid = grid_of(SERIES / "locked", "rule", pre, "locked")
    locked_head = validate.onto_sessions(validate.headline(pre, locked_grid), sessions)
    bench = pd.concat([on_sessions(holding, sessions).daily["net"],
                       on_sessions(single_of(SERIES / "locked", "holding", pre, "locked"),
                                   sessions).daily["net"]])
    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": [k for k, v in fired.items() if v],
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Bitcoin and Ether trend without the fastest channels", verdict="no_edge",
        verdict_text=(
            "Dropping the two fastest channels from the crypto trend rule more than halved "
            "its trading cost without deeper losses, but its return per unit of risk is not "
            "distinguishable from the parent rule, and since 2023 it was far below the "
            "2015 to 2022 level."),
        universe="Bitcoin and Ether, long or cash",
        benchmark="the same coins, volatility-sized, no trend signal",
        benchmark_returns=bench,
        data_source="Local research store: Bitstamp daily BTC-USD and ETH-USD, T-bill rate "
                    "FRED DTB3, compounded onto NYSE sessions",
        command="python scripts/nl/tests_crypto_trend_slow/finish_reader.py --record (from "
                "the saved paths of run_dev.py and run_locked.py)",
        known_biases=[
            "Not blind: the parent rule had read both periods, and the two channels were "
            "dropped because of that read.",
            "Bitcoin and Ether were chosen knowing they survived and grew.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=session_grid, grid=dict(pre.grid),
        caveats=[
            f"Tier {check['tier']} (cap B). Since 2023 the excess Sharpe is far below half of "
            "the 2015 to 2022 value.",
            "Turnover, cost and losses are the readable part: cost about 1.0% a year against "
            "2.4% for the parent rule since 2023.",
            "On 29 smaller coins from 2022 the rule was slightly positive and above holding "
            "them; many of those markets are too thin for a 5,000 USD order.",
        ],
        family="trend", parent="crypto_trend", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}; "
          f"trials {registry.own_trials(CANDIDATE)}")


if __name__ == "__main__":
    main()
