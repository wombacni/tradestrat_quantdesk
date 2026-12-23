"""Reader's finishing step for reversal_open_funds: result_locked.json, result_tier.json and the
site record, from the SAVED paths of run_dev.py, run_locked.py and run_replication.py. No market
data is read and nothing is run a second time.

The one locked run stopped at comparison row 3 (the bench refuses a locked run whose registry
params name no grid cell; the SPY row has none). Saved by then, and used here: the rule, the
next-close form and both equal weights, which decide falsifiers 1 and 2. Rows 3 to 7 (SPY, SPY
at beta, slot 1/24, sale at the entry day's close, stale fills, random placements) were not run on
the locked period.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reversal_open_funds/finish_reader.py [--record]

Written by the reader after the reads (23 Dec 2026); not part of the frozen code.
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
from bench import confirm, engine, prereg, record, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_reversal_open_funds import report, rule  # noqa: E402
from tests_reversal_open_funds.run_locked import falsifiers  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-sonnet-reversal_open_funds"
NUMBERS = report.results_dir()
SET_REP = "sectors_countries_1999_2007"


def saved(label: str, name: str, kind: str = "daily") -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{label}_{name}_{kind}.parquet")


def grid_of(label: str, pre, window: list, purpose: str) -> engine.GridResult:
    daily = lib.split_keys(saved(label, "cells"))
    held = lib.split_keys(saved(label, "cells", "held"))
    cells = validate.grid_cells(pre.grid)
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=purpose,
                          params={}, note="rebuilt from saved paths")
    settings = {"lag": 1, "cash": pre.cash, "ppy": 252, "bps": pre.costs["bps"],
                "borrow_bps": pre.costs["borrow_bps"],
                "financing_spread": pre.costs["financing_spread"], "kind": purpose,
                "execution": None, "eval_start": window[0], "eval_end": window[1]}
    results = [lib.rebuild_result(daily[report.key_of(c)], held[report.key_of(c)], settings,
                                  dataset=pre.dataset, info=info) for c in cells]
    grid = engine.collect(cells, results, info)
    gap = (grid.average.daily["net"] - daily["average"]["net"]).abs().max()
    lib.assert_same(0.0, gap, f"{label} average", 1e-12)
    return grid


def locked_block() -> dict:
    daily = {n: saved("locked", n)["average"]
             for n in ("cells", "next_close", "twin", "twin_frozen")}
    head = daily["cells"]
    cells = lib.split_keys(saved("locked", "cells"))
    out = {
        "window": [head.index[0], head.index[-1]],
        "books": {n: report.path_block(d, 252) for n, d in daily.items()},
        "cells": {k: report.path_block(v, 252) for k, v in cells.items() if k != "average"},
        "against": {n: report.difference_block(head, d, 252)
                    for n, d in daily.items() if n != "cells"},
    }
    keep = ~head.index.year.isin(report.WITHOUT_YEARS)
    out["without_2022"] = {
        "cells": report.path_block(head[keep], 252),
        "against": {n: report.difference_block(head[keep], d[keep], 252)
                    for n, d in daily.items() if n != "cells"}}
    out["year_table"] = {n: {y: v["return"] for y, v in stats.year_table(
        d["excess"], d["rf"], ppy=252).items()} for n, d in daily.items()}
    even = stats.cost_break_even(head, ppy=252)
    bp = head["cost"].sum() / head["turnover"].sum() * 1e4
    out["break_even"] = {**even, "mean_cost_bp_per_side": float(bp),
                         "break_even_bp_per_side": float(even["multiple"] * bp)}
    trades = saved("locked", "cells", "trades")
    out["trades"] = {}
    for book, t in trades.groupby("book"):
        out["trades"][str(book)] = {
            "trades": len(t), "net_per_trade_bp": float(t["ret"].mean() * 1e4),
            "groups_net_per_trade_bp": {
                g: float(t.loc[t["symbol"].isin(f), "ret"].mean() * 1e4)
                for g, f in rule.CONFIG["groups"].items()}}
    out["falsifiers"] = falsifiers(out)
    out["locked_sharpe"] = out["books"]["cells"]["sharpe"]
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, frozen = prereg.require_frozen(CANDIDATE)
    dev = json.loads((NUMBERS / "result.json").read_text())
    rep = json.loads((NUMBERS / f"replication_{SET_REP}.json").read_text())
    lk = locked_block()
    lk = {"id": CANDIDATE, "stage": "locked, from the saved paths", "reader": READER,
          "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"],
          "partial": "the run stopped at row 3 (bench refused params without a grid cell); "
                     "rows 3 to 7 were not run on the locked period and were not rerun", **lk}
    report.write_json(NUMBERS / "result_locked.json", json_safe(lk), overwrite=True)

    grid = grid_of("dev", pre, dev["window"], "dev")
    locked_grid = grid_of("locked", pre, [str(pre.locked_start), str(pre.locked_end)], "locked")
    head = validate.headline(pre, grid)
    locked_head = validate.headline(pre, locked_grid)
    spy = saved("dev", "spy")["spy"]["net"]
    inputs = tier.from_results(pre, head, grid, benchmark=spy, prior_confirmed=True,
                               tradable_declared=True, locked=locked_head)
    inputs = report.with_dsr(inputs, head.daily["excess"], 252)
    inputs = replace(inputs, replications=(
        tier.Replicated(SET_REP, rep["books"]["cells"]["sharpe"], rep["statistic"]["t"], True),))
    check = tier.check(inputs)
    p_value = confirm.confirmatory_p(pre, head, benchmark=spy)
    fired = {"1_next_close": bool(lk["falsifiers"]["1_next_close_locked"]["falsified"]),
             "2_equal_weight_locked": bool(lk["falsifiers"]["2_equal_weight_locked"]["falsified"]),
             "3_replication": bool(rep["falsifier_3"]["falsified"])}
    report.write_json(NUMBERS / "result_tier.json", json_safe({
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declaration by the reader; no whole-share run.",
                  "Criterion 9: no blind re-implementation; the reader recomputed the "
                  "development headline and next-close row with own code (written after "
                  "reading the code): equal."]}), overwrite=True)
    print(check["tier"], check["failed"], check["missing"], fired, p_value["p"])
    for c in check["criteria"].values():
        print(c["sentence"])
    print(report.rounded(json_safe({k: lk[k] for k in ("books", "against", "cells", "trades",
                                                       "year_table", "break_even",
                                                       "without_2022")}), 3))
    if args.record:
        write_record(pre, head, locked_head, grid, inputs, check, p_value, lk, rep, fired)


def write_record(pre, head, locked_head, grid, inputs, check, p_value, lk, rep, fired) -> None:
    books, rb = lk["books"], rep["books"]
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
    stage = "retired" if (audit or {}).get("verdict") == "retire" else "research"
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Next-open reversal in 24 equity funds", verdict="loses",
        verdict_text=(
            "Buying funds after a weak close at the next open looked better than waiting for "
            "the close in 2008 to 2021, but it lost money from 2022, did worse than waiting, "
            "and did not beat simply holding the funds in 1999 to 2007."),
        universe="24 US-listed equity index, sector and country funds",
        benchmark="SPY",
        data_source="Local research store: Yahoo daily open, high, low, close and adjusted "
                    "prices of the funds, T-bill rate FRED DTB3",
        command="python scripts/nl/tests_reversal_open_funds/finish_reader.py --record (from "
                "the saved paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Not blind: next-close and same-close results of the parent rule were known to 2026.",
            "The stored open stands for the auction price; checked against minute bars for SPY "
            "and QQQ only.",
            "The fund list is today's, chosen with hindsight.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=grid, grid=dict(pre.grid),
        caveats=[
            f"Tier {check['tier']} (cap B). From 2022 Sharpe {books['cells']['sharpe']:.2f} "
            f"against {books['next_close']['sharpe']:.2f} for the same rule filled at the next "
            f"close and {books['twin_frozen']['sharpe']:.2f} for holding the funds.",
            f"1999 to 2007 (sectors and countries): Sharpe {rb['cells']['sharpe']:.2f} against "
            f"{rb['twin']['sharpe']:.2f} for holding them.",
            "All three claims registered in advance as ways to fail did fail.",
            "Cost decides: at double cost the development Sharpe falls from 0.46 to 0.07. "
            "Much of the development result is from 2008 and 2009.",
        ],
        stage=stage, family="index_reversal", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
