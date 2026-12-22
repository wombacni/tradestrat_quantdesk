"""The ONE read of the locked period and of each replication set with the frozen code, for an
agent who did not develop the candidate. Each set is read once (the guard logs the read BEFORE it
loads; a failure still counts), in its own try block, and writes its own files under
results/index_reversal_live/.

    QUANTDESK_STORE=... python run_locked.py --reader "NAME" [--sets locked mid_and_small_caps_lag1
                                                             dax_minute_bars]

Before any read: dev.json must exist and come from this code; every input file is checked by its
schema (no data row). On each loaded panel, before any performance number: data checks and the
look-ahead probes; a set whose probe is not ok gets no performance number.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback

import _paths  # noqa: F401
import analysis
import checks
import data
import numpy as np
import pandas as pd
import rule
from bench import engine, guard, stats

LOCKED = "locked"
FUNDS_SET = "mid_and_small_caps_lag1"
DAX_SET = "dax_minute_bars"
SETS = (LOCKED, FUNDS_SET, DAX_SET)
T_NEEDED = 1.5       # criterion 6
LOCKED_SHARE = 0.5   # criterion 5


def read_dev() -> dict:
    path = analysis.results_dir() / "dev.json"
    if not path.exists():
        raise SystemExit("no dev.json: the development run comes first")
    dev = json.loads(path.read_text())
    analysis.require_same_code(dev, "dev.json")
    try:  # everything used after a read is looked up now, while nothing has been read
        dev["form_1540"]["average"]["sharpe"]["sharpe"]
        for key in ("alpha_vs_SPY_positive", "sharpe_above_lag1",
                    "alpha_vs_SPY_positive_at_2x_cost"):
            dev["falsifiers_development_part"][key]
        dev["blend_beside_does_not_decide"]
    except KeyError as exc:
        raise SystemExit(f"dev.json lacks {exc}: run run_dev.py again") from None
    return dev


def probed(name: str, **groups) -> None:
    """Write the probes of a set; no performance number without them."""
    ok = analysis.all_ok(*groups.values())
    analysis.write_json(analysis.results_dir() / f"probe_{name}.json",
                        {"code": analysis.code_hashes(), "ok": ok, **groups})
    if not ok:
        raise RuntimeError(f"{name}: a look-ahead probe is not ok, see probe_{name}.json")


def _save_daily(name: str, forms: dict, totals: dict, rf: pd.Series) -> None:
    """Written before any statistic, so that a later error loses nothing."""
    table = analysis.daily_table(forms, totals, rf)
    table.to_csv(analysis.results_dir() / f"{name}_daily.csv", float_format="%.12g")


def _variant(name: str, panel, signal, probe, grid: dict, costs, primary, benches: dict,
             purpose: str, key: str, *, lag: int, execution: str | None = None,
             more=None) -> dict:
    """The registered FRED-VIX robustness run on the SAME panel object (C12). Its own probe comes
    first; it decides nothing, and the caller keeps a failure here away from the primary run."""
    checked = probe(signal, panel, grid)
    if not analysis.all_ok(checked):
        return {"error": "the probe of the FRED-VIX variant is not ok: no number",
                "probe": checked}
    result = analysis.fred_variant(panel, signal, grid, costs, purpose, key, lag=lag,
                                   missing="hold", execution=execution)
    _save_daily(f"{name}_fredvix", {key: result.average.daily}, {}, result.average.daily["rf"])
    return {**analysis.variant_block(result, primary, benches),
            **(more(result) if more else {}), "probe": checked}


def _set(pre, name: str):
    return next(r for r in pre.replication if r.name == name)


def _positive(x) -> bool:
    return x is not None and np.isfinite(x) and x > 0


# ------------------------------------------------------------------------------ locked period
def run_period(pre, frozen: dict, reader: str, dev: dict) -> dict:
    panel = guard.locked_panel(data.ID, frozen["sha256"], data.fetch_us, reader)
    found = analysis.safe(checks.us_checks, panel)  # a failed count must not cost the read
    probed(LOCKED, intraday_1540=analysis.probe_intraday(rule.signal_1540, panel, pre.grid),
           lookahead_lag1=analysis.probe_lag1(rule.signal_lag1, panel, pre.grid))
    same, nxt = analysis.runs(panel, pre.grid, engine.Costs(**pre.costs), "locked",
                              rule.signal_1540, rule.signal_lag1, missing="hold")
    rf = same.average.daily["rf"]
    totals = analysis.benchmark_returns(panel.prices)
    _save_daily(LOCKED, {"1540": same.average.daily, "lag1": nxt.average.daily}, totals, rf)

    benches = analysis.excess_of(totals, rf)
    form_1540, form_lag1 = analysis.form(same, benches), analysis.form(nxt, benches)
    head = form_1540["average"]
    sharpe = head["sharpe"].get("sharpe")
    lag1_sharpe = form_lag1["average"]["sharpe"].get("sharpe")
    dev_sharpe = dev["form_1540"]["average"]["sharpe"].get("sharpe")
    in_dev = dev["falsifiers_development_part"]

    def positive_alpha(bench: str, cost: str) -> bool:
        return _positive(head["alpha"][bench][cost].get("alpha_ann"))

    falsified = {  # alpha against SPY decides (C6.5); the blend is shown beside it
        "1_alpha_vs_SPY_not_positive_in_both_periods": not (
            positive_alpha("SPY", "cost_1x") and in_dev["alpha_vs_SPY_positive"]),
        "2_not_better_than_lag1_development": not in_dev["sharpe_above_lag1"],
        "2_not_better_than_lag1_locked": not (
            sharpe is not None and lag1_sharpe is not None and sharpe > lag1_sharpe),
        "3_alpha_vs_SPY_at_2x_cost_not_positive_in_both": not (
            positive_alpha("SPY", "cost_2x") and in_dev["alpha_vs_SPY_positive_at_2x_cost"]),
    }
    beside = dev["blend_beside_does_not_decide"]
    robust = analysis.safe(
        _variant, LOCKED, panel, rule.signal_1540_fredvix, analysis.probe_intraday, pre.grid,
        engine.Costs(**pre.costs), same, benches, "locked", "1540_fredvix", lag=0,
        execution="intraday_1540")
    return {
        "vix_source": data.VIX_SOURCE,
        "robustness_fred_vix": robust,
        "blend_days_with_fewer_instruments": analysis.blend_partial_days(panel.prices, rf.index),
        "blend_beside_does_not_decide": {
            "alpha_vs_blend_positive_locked": positive_alpha("blend", "cost_1x"),
            "alpha_vs_blend_positive_at_2x_cost_locked": positive_alpha("blend", "cost_2x"),
            "development": beside,
        },
        "data_checks": found, "form_1540": form_1540, "form_lag1": form_lag1,
        "paired_1540_minus_lag1": analysis.safe(
            stats.bootstrap_sharpe_diff, same.average.daily["excess"],
            nxt.average.daily["excess"], n_boot=2000, seed=0),
        "criterion_3_alpha_t": analysis.lower_alpha_t(head),
        "criterion_5": {"development_sharpe": dev_sharpe, "locked_sharpe": sharpe,
                        "passed": _positive(dev_sharpe) and _positive(sharpe)
                        and sharpe >= LOCKED_SHARE * dev_sharpe},
        "falsified": falsified,
    }


# ------------------------------------------------------------------------------ four funds
def run_funds(pre, frozen: dict, reader: str, dev: dict) -> dict:
    one = _set(pre, FUNDS_SET)
    panel = guard.replication_panel(data.ID, frozen["sha256"], FUNDS_SET, data.fetch_funds,
                                    reader)
    found = analysis.safe(checks.fund_checks, panel)  # a failed count must not cost the read
    probed(FUNDS_SET, lookahead_lag1=analysis.probe_lag1(rule.signal_lag1, panel, one.grid))
    costs = engine.Costs(**one.costs)
    grid = engine.run_grid(panel, rule.signal_lag1, one.grid, costs, cash="tbill", lag=1,
                           info=analysis.info("replication", "lag1", "four funds, lag 1"),
                           missing="hold")
    rf = grid.average.daily["rf"]
    totals = {"equal_weight": analysis.benchmark_returns(panel.prices)["blend"]}
    _save_daily("rep_mid_small", {"lag1": grid.average.daily}, totals, rf)

    times = 5.0 / costs.bps  # the same trades at the protocol's 5 bp (C6.7)
    five = grid.average.at_cost(times) - rf
    at_2 = analysis.mean_block(grid.average.daily["excess"])
    at_5 = analysis.mean_block(five)
    dev_sharpe = dev["form_1540"]["average"]["sharpe"].get("sharpe")

    def passes(block: dict) -> bool:
        return (_positive(dev_sharpe) and _positive(block.get("sharpe", {}).get("sharpe"))
                and block.get("t", float("-inf")) >= T_NEEDED)

    benches = analysis.excess_of(totals, rf)

    def five_bp(result) -> dict:
        return {"at_2bp": analysis.mean_block(result.average.daily["excess"]),
                "at_5bp": analysis.mean_block(result.average.at_cost(times) - rf)}

    robust = analysis.safe(
        _variant, "rep_mid_small", panel, rule.signal_lag1_fredvix, analysis.probe_lag1,
        one.grid, costs, grid, benches, "replication", "lag1_fredvix", lag=1, more=five_bp)
    return {
        "vix_source": data.VIX_SOURCE,
        "robustness_fred_vix": robust,
        "blend_days_with_fewer_instruments": analysis.blend_partial_days(panel.prices, rf.index),
        "data_checks": found, "form_lag1": analysis.form(grid, benches),
        "at_2bp": at_2, "at_5bp": at_5,
        "cells_at_5bp": {engine.combo_key(c): analysis.mean_block(r.at_cost(times) - rf)
                         for c, r in zip(grid.cells, grid.results, strict=True)},
        "criterion_6": {"passes_at_2bp": passes(at_2), "passes_at_5bp": passes(at_5),
                        "counts": passes(at_2) and passes(at_5)},
    }


# ------------------------------------------------------------------------------ DAX
def dax_statistics(grid, index_excess: pd.Series) -> dict:
    """Both statistics of C6.11 for the grid average and every cell."""

    def both(daily: pd.DataFrame) -> dict:
        x = daily["excess"]
        return {"plain_net_excess": analysis.mean_block(x),
                "minus_exposure_times_index": analysis.exposure_matched(
                    x, index_excess, daily["exposure"])}

    return {"average": both(grid.average.daily),
            "cells": {engine.combo_key(c): both(r.daily)
                      for c, r in zip(grid.cells, grid.results, strict=True)}}


def run_dax(pre, frozen: dict, reader: str, dev: dict) -> dict:
    one = _set(pre, DAX_SET)
    panel = guard.replication_panel(data.ID, frozen["sha256"], DAX_SET, data.fetch_dax, reader)
    found = analysis.safe(checks.dax_checks, panel)  # a failed count must not cost the read
    probed(DAX_SET,
           intraday_1710=analysis.probe_intraday(rule.signal_dax_1540, panel, one.grid),
           lookahead_lag1=analysis.probe_lag1(rule.signal_dax_lag1, panel, one.grid))
    same, nxt = analysis.runs(panel, one.grid, engine.Costs(**one.costs), "replication",
                              rule.signal_dax_1540, rule.signal_dax_lag1, missing="hold")
    rf = same.average.daily["rf"]
    index = panel.prices[data.DAX].pct_change()
    _save_daily("rep_dax", {"1710": same.average.daily, "lag1": nxt.average.daily},
                {"index": index}, rf)

    index_excess = index.reindex(rf.index) - rf
    index_excess.iloc[0] = 0.0  # the first session of the data has no earlier close
    benches = {"index": index_excess}
    primary = dax_statistics(same, index_excess)
    plain = primary["average"]["plain_net_excess"]
    matched = primary["average"]["minus_exposure_times_index"]
    ts = [plain.get("t"), matched.get("t")]
    stricter = min(ts) if all(t is not None for t in ts) else None
    dev_sharpe = dev["form_1540"]["average"]["sharpe"].get("sharpe")
    return {
        "vix_source": "not used: the DAX filter is the volatility of official ^GDAXI closes",
        "data_checks": found,
        "criterion_6": {
            "t_plain_net_excess": ts[0], "t_minus_exposure_times_index": ts[1],
            "t_stricter": stricter,
            "passed": bool(_positive(dev_sharpe) and _positive(plain.get("mean_ann"))
                           and _positive(matched.get("mean_ann"))
                           and stricter is not None and stricter >= T_NEEDED),
        },
        "statistics_1710": primary, "statistics_lag1_beside": dax_statistics(nxt, index_excess),
        "form_1710": analysis.form(same, benches), "form_lag1": analysis.form(nxt, benches),
        "paired_1710_minus_lag1": analysis.safe(
            stats.bootstrap_sharpe_diff, same.average.daily["excess"],
            nxt.average.daily["excess"], n_boot=2000, seed=0),
    }


RUNS = {LOCKED: (run_period, "locked.json"), FUNDS_SET: (run_funds, "rep_mid_small.json"),
        DAX_SET: (run_dax, "rep_dax.json")}


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--reader", required=True, help="who reads; not the developer")
    ap.add_argument("--sets", nargs="+", choices=SETS, default=list(SETS))
    args = ap.parse_args(argv)
    pre, frozen = analysis.frozen()
    dev = read_dev()
    data.preflight(args.sets)
    failed = []
    for name in args.sets:
        run, filename = RUNS[name]
        try:
            out = run(pre, frozen, args.reader, dev)
            analysis.write_json(analysis.results_dir() / filename, {
                "candidate": data.ID, "set": name, "reader": args.reader,
                "code": analysis.code_hashes(), "prereg_sha256": pre.sha256, **out})
            print(f"{name}: done, {filename}", flush=True)
        except Exception:
            traceback.print_exc()
            failed.append(name)
    if failed:
        print("FAILED:", ", ".join(failed), "(see locked_reads.csv before doing anything)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
