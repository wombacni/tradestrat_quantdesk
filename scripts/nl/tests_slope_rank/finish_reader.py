"""Reader's finishing step for slope_rank: whole shares (criterion 8, development), the tier check,
result_tier.json and the site record, from the saved paths of run_dev.py, run_locked.py and
run_replication.py. Nothing of the locked period or of the replication sets is read again.

    <python> scripts/nl/tests_slope_rank/finish_reader.py [--record]

Written by the reader after the reads; not part of the frozen code.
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
    shares,
    stats,
    tier,
    validate,
)

from tests_slope_rank import data, report, rule  # noqa: E402

CANDIDATE = report.CANDIDATE
RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
READER = "reader-sonnet-slope_rank"
INTL, INDUSTRIES = "five_foreign_indices", "french_49_industries_1927_1999"


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def load(name: str) -> dict:
    return json.loads((report.results_dir() / f"{name}.json").read_text())


def grid_of(stage: str, pre) -> engine.GridResult:
    """The two resize phases from the saved paths. Only the averaged holdings were saved, so both
    cells carry them; their average, the headline's, is exact."""
    frame, held = saved(f"{stage}_rule_daily"), saved(f"{stage}_rule_held")
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=stage,
                          params={}, note="rebuilt from saved paths")
    first, last = (frame.index[i].strftime("%Y-%m-%d") for i in (0, -1))
    costs = report.costs_of(pre.costs, report.US)
    settings = {"lag": 1, "cash": pre.cash, "missing": "hold", "ppy": 252,
                "delisting": dict(report.DELISTING), "bps": dict(costs.bps),
                "borrow_bps": costs.borrow_bps, "financing_spread": costs.financing_spread,
                "kind": stage, "execution": None, "eval_start": first, "eval_end": last}
    results = [engine.Result(
        daily=frame[f"phase_{p}"][list(engine.COLUMNS)].copy(), held=held,
        contributions=pd.Series(dtype=float), diagnostics={"settings": settings}, info=info,
        dataset=pre.dataset, ppy=252) for p in report.PHASES]
    grid = engine.collect(report.CELLS, results, info)
    gap = (grid.average.daily["net"] - frame["average"]["net"]).abs().max()
    if not gap <= 1e-12:
        raise AssertionError(f"rebuilt average differs from the saved one by {gap}")
    return grid


def whole_shares(pre) -> dict:
    """Both phases, 100,000 USD in whole shares, development window; run once."""
    note = report.results_dir() / "whole_shares.json"
    if note.exists():
        return json.loads(note.read_text())
    panel = guard.dev_panel(CANDIDATE, data.fetch_sp500)
    market = rule.market_of(panel, report.US.bench)
    feats = rule.features(market)
    out = {"id": CANDIDATE, "reader": READER, "capital": 100000,
           "prices": "total-return levels (adjusted), so share counts are approximate",
           "phases": {}}
    for p in report.PHASES:
        weights, _ = rule.walk(market, feats, p, report.US.first_fill)
        used = [c for c in weights.columns if (weights[c] != 0).any()]
        info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="C8_whole_shares",
                              purpose="dev", params={"resize_phase": p, "capital": 100000},
                              note="criterion 8")
        got = shares.run_shares(
            panel.prices[used], weights[used], report.costs_of(pre.costs, report.US),
            rf=panel.rf, cash=pre.cash, missing="hold", delisting=report.DELISTING, panel=panel,
            info=info)
        out["phases"][str(p)] = {"sharpe": stats.sharpe(got.daily["excess"], 252)["sharpe"],
                                 "comparison": got.comparison}
    report.write_json(note, out)
    return out


def replications(pre) -> tuple:
    """The foreign books are survivors only (they can falsify, not confirm); the industry set
    counts, at lag 1."""
    intl = load(f"replication_{INTL}")
    foreign = saved(f"replication_{INTL}_pooled_daily")["rule"]["excess"]
    industries = saved(f"replication_{INDUSTRIES}_rule_daily")["average"]["excess"]
    return (tier.Replicated(INTL, intl["rule"]["sharpe"], stats.mean_t(foreign, ppy=252)["t"],
                            False),
            tier.Replicated(INDUSTRIES, load(f"replication_{INDUSTRIES}")["headline"]["sharpe"],
                            stats.mean_t(industries, ppy=252)["t"], True))


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()
    pre, _ = prereg.require_frozen(CANDIDATE)
    dev_grid, locked_grid = grid_of("dev", pre), grid_of("locked", pre)
    head, later = validate.headline(pre, dev_grid), validate.headline(pre, locked_grid)
    bench = saved("dev_market_daily")["market"]["net"]
    factors = data.ndx_data.factors(pre.dev_end).reindex(head.daily.index)[list(pre.factors)]
    inputs = tier.from_results(
        pre, head, dev_grid, benchmark=bench,
        # reader's judgement: Clenow 2015 and momentum evidence are older than the test
        prior_confirmed=True, tradable_declared=True, factors=factors, locked=later)
    whole = whole_shares(pre)
    values = [v["sharpe"] for v in whole["phases"].values()]
    inputs = replace(inputs, replications=replications(pre), locked_reads=1,
                     whole_share_sharpe=sum(values) / len(values))
    check = tier.check(inputs)
    six = check["criteria"][6]
    six["sentence"] = six["sentence"].replace("lag 0: an upper bound, not counted",
                                              "not counted: survivors, can only falsify")
    p_value = confirm.confirmatory_p(pre, head, benchmark=bench)
    lk = load("locked")
    fired = {"1_return_not_above_index_at_exposure_double_cost": lk["falsifiers"]["f1_met"],
             "2_sharpe_not_above_plain_12_1_double_cost": lk["falsifiers"]["f2_met"]}
    # ruling C16: a candidate that meets one of its own falsifiers is Tier C
    final = "C" if any(fired.values()) else check["tier"]
    report.write_json(report.results_dir() / "result_tier.json", {
        "tier": final, "tier_by_criteria": check["tier"],
        "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
        "falsifiers_fired": fired,
        "notes": ["Criteria 1 and 8 declared by the reader; whole-share figure: mean of the two "
                  "phases in development.",
                  "Criterion 9: no blind re-implementation; the reader recomputed the development "
                  "features, headline, equal-weight row, plain row and index-at-exposure row with "
                  "own code."]}, overwrite=True)
    print(final, "by criteria", check["tier"], check["failed"], check["missing"], fired,
          p_value["p"])
    for c in check["criteria"].values():
        print(c["sentence"])
    if args.record:
        write_record(pre, head, later, dev_grid, inputs, check, final, p_value, fired, lk)


def write_record(pre, head, later, grid, inputs, check, final, p_value, fired,
                 lk) -> None:
    h, spy, fund = lk["headline"], lk["market"], lk["exposure"]
    extra = {
        "tier": final, "tier_by_criteria": check["tier"], "tier_cap": pre.max_tier,
        "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": [k for k, v in fired.items() if v],
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **{k: v for k, v in audit.items() if k != "date"}}
    bench = pd.concat([saved(f"{s}_market_daily")["market"]["net"] for s in ("dev", "locked")])
    out = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Stocks on the Move: S&P 500 names ranked by regression slope, sized by daily range",
        verdict="lags_benchmark",
        verdict_text=(
            "Since 2019 the published weekly rule on S&P 500 stocks earned less than a mix of SPY "
            "and T-bills with the same average stock exposure, and less per unit of risk. Its "
            "falls were smaller."),
        universe="S&P 500 members as of each date, one share class per company",
        benchmark="SPY",
        data_source="Local research store: daily high, low and close of S&P 500 members with a "
                    "delisted-stock set; S&P 500 closes for the filter; SPY; T-bill rate",
        command="python scripts/nl/tests_slope_rank/finish_reader.py --record (from the saved "
                "paths of run_dev.py and run_locked.py)",
        known_biases=[
            "Before 2011 only companies that survived are held, which flatters the stock books "
            "and not SPY.",
            "The delisted-stock set is of doubtful origin and has no delisting returns (-30% "
            "assumed, also where the company was taken over).",
            "Not blind: the desk had read momentum on these members to 2026.",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=later, grid_result=grid, grid=dict(pre.grid), benchmark_returns=bench,
        caveats=[
            f"Tier {final} by its own falsifier (by the criteria {check['tier']}, cap B). "
            "2019 to 2026: "
            f"{h['cagr']:.1%} a year, Sharpe {h['sharpe']:.2f}; SPY with T-bills at the same "
            f"average exposure {fund['cagr']:.1%} and {fund['sharpe']:.2f}; SPY "
            f"{spy['cagr']:.1%} and {spy['sharpe']:.2f}.",
            "The range sizing and the regression score did not beat equal weights on the same "
            "names; a stock pinned by a takeover offer can get a very large weight.",
        ],
        stage="retired", family="stock_momentum", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {out}: {sorted(p.name for p in out.iterdir())}")


if __name__ == "__main__":
    main()
