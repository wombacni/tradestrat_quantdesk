"""Reader's finishing step for ath_trend: result_locked.json, result_replication.json,
result_tier.json and the site record, from the SAVED outputs of run_dev.py, run_locked.py and
run_replication.py. No stock data is read and nothing is run a second time; only SPY's adjusted
close (the benchmark, checked against the registered figures) and the factor file are loaded.

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_ath_trend/finish_reader.py [--record]

Holdings are not saved with the paths. For the record's disclosure check they are rebuilt from the
trade lists as equal shares of the day's exposure (the count of open names is checked against the
saved ``n_pos``); no other number uses them.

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

import loaders_xasset as xa  # noqa: E402
import pandas as pd  # noqa: E402
import yaml  # noqa: E402
from bench import confirm, engine, prereg, record, registry, stats, tier, validate  # noqa: E402
from finish_t4 import lib  # noqa: E402
from tests_learned_weights import data as parent_data  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_ath_trend import report, rule  # noqa: E402

RUN, RUN_DATE = "local-2026-12-23", "2026-12-23"
CANDIDATE = report.CANDIDATE
READER = "reader-sonnet-ath_trend"
NUMBERS = report.results_dir()


def load(name: str) -> dict:
    return json.loads((NUMBERS / f"{name}.json").read_text())


def saved(name: str) -> pd.DataFrame:
    return pd.read_parquet(report.private_dir() / f"{name}.parquet")


def held_of(daily: pd.DataFrame, trades: pd.DataFrame) -> pd.DataFrame:
    """Equal shares of the day's exposure over the names open at the start of the day."""
    days = daily.index
    names = sorted(trades["symbol"].unique())
    open_ = pd.DataFrame(0.0, index=days, columns=names)
    for t in trades.itertuples():
        inside = (days > pd.Timestamp(t.entry_date)) & (days <= pd.Timestamp(t.exit_date))
        open_.loc[inside, t.symbol] += 1.0
    count = open_.sum(axis=1)
    if int((count != daily["n_pos"]).sum()) > 0:
        raise AssertionError("the trade lists do not reproduce the saved position counts")
    return open_.mul(daily["exposure"] / count.where(count > 0), axis=0).fillna(0.0)


def grid_of(label: str, pre, source: dict) -> engine.GridResult:
    info = engine.RunInfo(team=READER, candidate=CANDIDATE, hypothesis_id="H1", purpose=label,
                          params={}, note="rebuilt from saved paths")
    settings = {"lag": 1, "cash": pre.cash, "execution": None, "kind": label, **pre.costs}
    daily = lib.split_keys(saved(f"{label}_cells_daily"))
    trades = saved(f"{label}_cells_trades")
    results, cells = [], []
    for m in pre.grid["stop_atr"]:
        key = engine.combo_key({"stop_atr": m})
        frame = daily[key]
        results.append(lib.rebuild_result(frame, held_of(frame, trades[trades["cell"] == key]),
                                          settings, dataset=pre.dataset, info=info))
        cells.append({"stop_atr": m})
    names = sorted(set().union(*[set(r.held.columns) for r in results]))
    for r in results:
        r.held = r.held.reindex(columns=names, fill_value=0.0)
    grid = engine.collect(cells, results, info)
    lib.assert_same(source["headline_grid_average"]["sharpe"],
                    stats.sharpe(grid.average.daily["excess"], 252)["sharpe"], label, 1e-5)
    return grid


def spy_net(days: pd.DatetimeIndex, source: dict, rf: pd.Series) -> pd.Series:
    """SPY bought once at 2 bp on the first day, checked against the registered row's Sharpe."""
    close = xa.load_etf_panel("adj_close", [rule.BENCH], end=str(days[-1].date()))[rule.BENCH]
    ret = close.pct_change(fill_method=None).reindex(days)
    ret.iloc[0] = (1.0 + ret.iloc[0]) * (1.0 - rule.CONFIG["index_bps"] / 1e4) - 1.0
    lib.assert_same(source["spy"]["sharpe"], stats.sharpe(ret - rf, 252)["sharpe"], "spy", 1e-5)
    return ret


def pick(source: dict, *keys: str) -> dict:
    return {k: source[k] for k in keys if k in source}


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--record", action="store_true", help="write the site record too")
    args = parser.parse_args()

    pre, frozen = prereg.require_frozen(CANDIDATE)
    d, lk, fr = load("result"), load("locked"), load("replication")
    dev, locked = grid_of("dev", pre, d), grid_of("locked", pre, lk)
    head, locked_head = validate.headline(pre, dev), validate.headline(pre, locked)
    spy = {"dev": spy_net(head.daily.index, d, head.daily["rf"]),
           "locked": spy_net(locked_head.daily.index, lk, locked_head.daily["rf"])}

    factors = parent_data.factors(pre.dev_end).reindex(head.daily.index)
    inputs = tier.from_results(pre, head, dev, benchmark=spy["dev"], prior_confirmed=True,
                               tradable_declared=True, factors=factors, locked=locked_head)
    abroad = saved("foreign_daily")["average"]["excess"]
    t_abroad = stats.mean_t(abroad, ppy=252)["t"]
    name = pre.replication[0].name
    lib.assert_same(fr["headline_grid_average"]["sharpe"],
                    stats.sharpe(abroad, 252)["sharpe"], "foreign", 1e-5)
    inputs = replace(inputs, replications=(
        tier.Replicated(name, fr["headline_grid_average"]["sharpe"], t_abroad, False),))
    check = tier.check(inputs)
    six = check["criteria"][6]
    six["sentence"] = six["sentence"].replace("lag 0: an upper bound, not counted",
                                              "not counted: survivors, can only falsify")
    p_value = confirm.confirmatory_p(pre, head, benchmark=spy["dev"])

    v = lk["verdict"]
    falsifiers = {
        "1_not_above_spy_at_exposure_or_spy_sharpe":
            v["falsifier_1_not_above_spy_at_exposure_or_spy_sharpe"] | {"met": lk["falsifier_1"][
                "met_not_above"]},
        "2_wide_stop_not_above_tight":
            v["falsifier_2_wide_stop_not_above_tight"] | {"met": lk["falsifier_2"][
                "met_not_above"]},
        "3_new_high_not_above_random_entry":
            v["falsifier_3_new_high_not_above_random_entry"] | {"met": lk["random_entry"][
                "falsifier_3_not_positive"]},
        "4_foreign_set": fr["falsifier_4"],
    }
    met = [k for k, f in falsifiers.items() if f["met"]]
    outcome = "falsified in the locked period and on the foreign set"
    meta = {"id": CANDIDATE, "reader": READER, "prereg_sha256": pre.sha256,
            "frozen_commit": frozen["commit"], "code_commit_of_the_reads": lk["code"]["commit"],
            "built_from": f"saved paths in data/store/nl_results/{CANDIDATE} (not in git)"}
    files = {
        "result_locked": {
            **meta, "stage": "locked, with the reader's verdict", "full_numbers": "locked.json",
            "outcome": outcome, "falsifiers": falsifiers, "falsifiers_met": met,
            **pick(lk, "headline_grid_average", "spy", "spy_at_exposure", "equal", "momentum",
                   "tight", "against_spy", "against_spy_at_exposure", "random_entry",
                   "years_shown")},
        "result_replication": {
            **meta, "stage": "replication", "full_numbers": "replication.json",
            "criterion_6": {"sharpe": fr["headline_grid_average"]["sharpe"], "t_mean_excess":
                            t_abroad, "counts": False, "why": "survivors: can only falsify"},
            **pick(fr, "headline_grid_average", "equal_at_exposure", "against_equal_at_exposure",
                   "equal", "momentum", "tight", "second_comparison", "falsifier_4",
                   "countries")},
        "result_tier": {
            "inputs": asdict(inputs), "check": check, "confirmatory_p": p_value,
            "outcome": outcome, "falsifiers_met": met,
            "own_trials": registry.own_trials(CANDIDATE),
            "notes": [
                "Criterion 8: tradable by declaration; no whole-share run.",
                "Criterion 6: the foreign set is a panel of survivors and cannot confirm.",
                "Criterion 9: no blind re-implementation. The reader recomputed the development "
                "cells and the 3-ATR book with own code (same data loader): every closed trade "
                "and the Sharpe ratios agree."]},
    }
    for stem, obj in files.items():
        report.write_json(NUMBERS / f"{stem}.json", json_safe(obj), overwrite=True)
    print(f"tier {check['tier']} (failed {check['failed']}, missing {check['missing']}); "
          f"falsifiers met: {met}; p {p_value['p']:.3f}; dsr {inputs.dsr:.3f} on "
          f"{inputs.n_trials}")
    for crit in check["criteria"].values():
        print(crit["sentence"])
    if not args.record:
        return

    extra = {
        "tier": check["tier"], "tier_cap": pre.max_tier, "criteria_failed": check["failed"],
        "criteria_missing": check["missing"],
        "criteria": {str(n): c["sentence"] for n, c in check["criteria"].items()},
        "confirmatory_p": p_value["p"], "falsifiers_met": met, "outcome": outcome,
        "locked_comparisons": {k: pick(lk[k], "sharpe", "cagr", "largest_loss")
                               for k in ("spy", "spy_at_exposure", "equal", "momentum", "tight")},
        "result_doc": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md",
    }
    audit = (yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
             ["strategies"].get(CANDIDATE))
    if audit:
        extra["audit"] = {"date": RUN_DATE, **audit}
    folder = record.write(
        CANDIDATE, head, out_root=ROOT / "history" / "snapshots", run=RUN,
        name="Buy an index member at a new all-time high, sell on a wide trailing stop",
        verdict="lags_benchmark",
        verdict_text=(
            "In the years 2019 to 2026, which the rule had not seen, buying S&P 500 members at a "
            "new high earned far less than SPY, and buying members at random with the same stop "
            "did better in every draw. Abroad it earned less than holding the same stocks at the "
            "same average share of the account."),
        universe="S&P 500 members as of each date, at most 40 positions of 1/40",
        benchmark="SPY",
        data_source="Local research store: daily bars of member stocks, a delisted-stock set for "
                    "members without a store file, Yahoo adjusted closes of SPY, T-bill rate "
                    "FRED DTB3",
        command="python scripts/nl/tests_ath_trend/finish_reader.py --record (from the saved "
                "paths of run_dev.py, run_locked.py and run_replication.py)",
        known_biases=[
            "Development years before 2016 hold surviving companies only.",
            "Not blind: the desk had read these stocks and years in earlier tests.",
            "The delisted-stock set is of doubtful origin and has no delisting returns (-30% "
            "assumed).",
            "The all-time high is the high since 2000 (2011 for delisted-set series).",
        ],
        run_date=RUN_DATE, deflated_sharpe=inputs.dsr, tradable=True,
        locked=locked_head, grid_result=dev, grid=dict(pre.grid),
        benchmark_returns=pd.concat([spy["dev"], spy["locked"]]),
        caveats=[
            f"Tier {check['tier']} (cap B). Falsified in the locked period and on the foreign set.",
            "Headline: average of the books with stops of 8, 10 and 12 average true ranges.",
            "The foreign set (five indices, survivors) can only falsify.",
        ],
        stage="retired" if (audit or {}).get("verdict") == "retire" else "research",
        family="momentum", extra_summary=extra,
        extra_meta={"prereg": f"docs/research/next-level/prereg/{CANDIDATE}.md",
                    "prereg_sha256": pre.sha256, "reader": READER,
                    "result": f"docs/research/next-level/results/{CANDIDATE}/RESULT.md"})
    print(f"record: {folder}: {sorted(p.name for p in folder.iterdir())}")


if __name__ == "__main__":
    main()
