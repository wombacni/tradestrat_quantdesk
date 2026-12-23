"""Reader's finishing step for reversal_lowturn: result_tier.json and the site record, from the
saved daily paths (no market data is loaded, no registry row is written).

    <python> scripts/nl/tests_reversal_lowturn/finish_reader.py [--record]

The locked run's ``tier_check`` failed because the report hands its window's books to the tier step
as development evidence; here the tier is taken from the development inputs plus the locked and
replication figures.
"""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import engine, prereg, record, registry, tier, validate  # noqa: E402

from tests_reversal_lowturn import report  # noqa: E402

CANDIDATE = report.CANDIDATE
RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
READER = "reader-sonnet-reversal_lowturn"


def grid_of(stage: str, pre) -> engine.GridResult:
    frame = pd.read_parquet(report.private_dir() / f"{stage}_book_daily.parquet")
    cells = validate.grid_cells(pre.grid)
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=stage,
                          params={"book": "book"}, note="rebuilt from saved paths")
    first = frame.index[0].strftime("%Y-%m-%d")
    last = frame.index[-1].strftime("%Y-%m-%d")
    settings = {"lag": 1, "cash": pre.cash, "missing": "hold", "ppy": 252,
                "delisting": dict(report.DELISTING), "bps": dict(pre.costs["bps"]),
                "borrow_bps": pre.costs["borrow_bps"],
                "financing_spread": pre.costs["financing_spread"], "kind": stage,
                "execution": None, "eval_start": first, "eval_end": last}
    results = [engine.Result(
        daily=frame[f"cut_{c['turnover_cut']}"][list(engine.COLUMNS)].copy(),
        held=pd.DataFrame(index=frame.index), contributions=pd.Series(dtype=float),
        diagnostics={"settings": settings}, info=info, dataset=pre.dataset, ppy=252)
        for c in cells]
    grid = engine.collect(cells, results, info)
    gap = (grid.average.daily["net"] - frame["average"]["net"]).abs().max()
    if not gap <= 1e-12:
        raise AssertionError(f"rebuilt average differs from the saved one by {gap}")
    return grid


def load(folder: Path, name: str) -> dict:
    return json.loads((folder / name).read_text())


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, _ = prereg.require_frozen(CANDIDATE)
    folder = report.results_dir()
    dev, locked = load(folder, "result.json"), load(folder, "locked.json")

    raw = dict(dev["tier_check"]["inputs"])
    raw["conditions"] = tuple(tuple(c) for c in raw.get("conditions", ()))
    rows = registry.read()
    rows = rows[(rows["candidate"] == CANDIDATE) & (rows["purpose"] == "replication")]
    sets = []
    for one in pre.replication:
        sharpe = float(rows[rows["hypothesis_id"] == "R_" + one.name]["result_sharpe"].iloc[-1])
        got = load(folder, f"replication_{one.name}.json")
        main_path = got["spread" if one.name == "french_big_losers"
                        else "value_weighted_first_session_skipped"]
        sets.append(tier.Replicated(one.name, sharpe, main_path["all"]["t"], one.lag >= 1))
    whole = [w["sharpe"] for w in dev["whole_shares"].values()]
    raw.update(prior_confirmed=True, tradable_declared=True, replications=tuple(sets),
               locked_sharpe=locked["headline"]["sharpe"], locked_reads=1,
               whole_share_sharpe=sum(whole) / len(whole))
    inputs = tier.TierInputs(**raw)
    check = tier.check(inputs)
    fired = {"1_rank_correlation_not_positive":
             locked["verdict"]["falsifier_1_rank_correlation_not_positive"],
             "2_book_not_above_baseline_at_double_cost":
             locked["verdict"]["falsifier_2_book_10bp_not_above_low_turnover"]}
    p_value = dev["confirmatory_p"]
    report.write_json(folder / "result_tier.json", {
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declared by the reader; whole-share figure: mean of the two "
                  "cells in development.",
                  "Criterion 9: no blind re-implementation; the reader recomputed the development "
                  "headline, baseline, plain book and rank correlation with own code."]},
        overwrite=True)
    print(check["tier"], check["failed"], check["missing"], fired, p_value["p"])
    for c in check["criteria"].values():
        print(c["sentence"])
    if args.record:
        write_record(pre, inputs, check, p_value, fired, locked)


def write_record(pre, inputs, check, p_value, fired, locked) -> None:
    grid = grid_of("dev", pre)
    head = validate.headline(pre, grid)
    later = validate.headline(pre, grid_of("locked", pre))
    h, low, spy = locked["headline"], locked["books"]["low"], locked["books"]["spy"]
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
        extra["audit"] = {"date": RUN_DATE, **{k: v for k, v in audit.items() if k != "date"}}
    out = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="One-month reversal in quietly traded large stocks, earnings days taken out",
        verdict="lags_benchmark",
        verdict_text=(
            "Since 2019, buying last month's losers against their industry among quietly traded "
            "S&P 500 stocks did not beat simply holding those quiet stocks once costs were "
            "doubled, and the signal barely ranked them. It earned less than SPY."),
        universe="S&P 500 members as of each date with a filed share count and results filing; SPY",
        benchmark="Equal weight of the same low-turnover stocks",
        data_source="Local research store: daily closes and volumes of S&P 500 members with the "
                    "delisted-stock set; SEC share counts, results filings and industry codes",
        command="python scripts/nl/tests_reversal_lowturn/finish_reader.py --record (from the "
                "saved paths of run_dev.py and run_locked.py)",
        known_biases=[
            "2011 to 2018 lacks many companies that later failed: it flatters a reversal rule.",
            "The delisted-stock set is of doubtful origin; -30% on a delisting is assumed.",
            "A company identity table reaches up to 400 days past the decision day (about 1% of "
            "member months).",
            "Not blind: earlier stock tests read these years.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=later, grid_result=grid, grid=dict(pre.grid),
        caveats=[
            f"Tier {check['tier']} (cap B), falsified. 2019 to 2026: {h['cagr']:.1%} a year, "
            f"Sharpe {h['sharpe']:.2f}; the same quiet stocks {low['cagr']:.1%} and "
            f"{low['sharpe']:.2f}; SPY {spy['cagr']:.1%} and {spy['sharpe']:.2f}.",
            "The failed test is narrow: at double cost the book's mean month was 0.003 points "
            "below the quiet stocks'.",
        ],
        stage="retired", family="stock_reversal", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {out}: {sorted(p.name for p in out.iterdir())}")


if __name__ == "__main__":
    main()
