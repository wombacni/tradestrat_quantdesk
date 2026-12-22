"""eq_composite: the ONE read of the locked period and of ``developed_outside_us``. For the READER.

The developer never runs this on real data. It needs the development results of ``run_dev.py``
(for the falsifier "locked period below half of that") in ``<store>/nl_results/eq_composite/``.

    export PYTHONPATH=scripts/nl:.:scripts/nl/data
    <python> scripts/nl/tests_eq_composite/run_locked.py --preflight      # no locked return read
    <python> scripts/nl/tests_eq_composite/run_locked.py --go --reader NAME --frozen-hash HASH

``HASH`` is the sha256 of eq_composite in ``prereg/frozen.csv``. Each read is logged by
``bench.guard`` BEFORE the data is loaded and can never be repeated. The monthly series are
written to disk before any statistic, so a later error loses nothing.
"""

from __future__ import annotations

import argparse
import json
import pickle
import sys
from pathlib import Path

import pandas as pd

_ROOT = Path(__file__).resolve().parents[3]
for _p in (_ROOT / "scripts" / "nl" / "data", _ROOT / "scripts" / "nl", _ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, series, stats, tier, validate  # noqa: E402

from quantdesk.validation import combo_key  # noqa: E402
from tests_eq_composite import composite, data, run_dev  # noqa: E402

CANDIDATE, REPLICATION = run_dev.CANDIDATE, "developed_outside_us"
REPLICATION_NOTE = ("JKP country factors (signed long-short), group means, gross, equal average "
                    "over eleven countries; lag 0 (upper bound)")
REPLICATION_T = 1.5  # falsified_if, third line


# ------------------------------------------------------------------------------- locked period
def falsifier_locked(dev: dict, locked: dict) -> dict:
    """"locked period below half of that": falsified if it fails under EITHER reading (ruling C11):
    below half of the development return, or below half of the thresholds."""
    d, x = dev["average"], locked["average"]
    below = (x["net_active_ann"] < 0.5 * d["net_active_ann"], x["net_active_ann"] < 0.5 * 0.01,
             x["alpha_t_lower"] < 0.5 * 2.0)
    return {
        "falsified_c11": bool(any(below)),
        "development_net_active_ann": d["net_active_ann"],
        "locked_net_active_ann": x["net_active_ann"],
        "below_half_of_the_development_return":
            bool(x["net_active_ann"] < 0.5 * d["net_active_ann"]),
        "below_half_of_the_thresholds": {
            "net_active_below_0.5_percent": bool(x["net_active_ann"] < 0.5 * 0.01),
            "alpha_t_below_1": bool(x["alpha_t_lower"] < 0.5 * 2.0)},
        "criterion_5_sharpe": {
            "development": d["sharpe"], "locked": x["sharpe"],
            "holds": bool(d["sharpe"] > 0 and x["sharpe"] > 0
                          and x["sharpe"] >= 0.5 * d["sharpe"])},
    }


def read_locked(pre, frozen_hash: str, reader: str, out: Path):
    saved = json.loads((out / "dev_stats.json").read_text())  # before the read: it must exist
    cells = validate.grid_cells(pre.grid)
    panel = guard.locked_panel(CANDIDATE, frozen_hash, data.fetch_main, reader)
    built = run_dev.build(panel, cells)
    run_dev.save_series(out, "locked", built)
    grid = run_dev.run_grid(panel, built, team=reader, purpose="locked")
    run_dev.save_series(out, "locked", built, grid)
    result = run_dev.statistics(pre, panel, grid, built)

    # the same panel holds the development years: they must give the developer's numbers again
    again = run_dev.build(panel, cells, window=(pre.dev_start, pre.dev_end))["active"]
    gap = abs(float(again.mean(axis=1).mean() * 12) - saved["average"]["gross_active_ann"])
    result["development_reproduced"] = {"gap_in_gross_active_ann": gap, "ok": bool(gap < 1e-9)}
    result["falsifier_locked"] = falsifier_locked(saved, result)
    run_dev.write_json(out / "locked_stats.json", result)
    return panel, grid, result


# ------------------------------------------------------------------------------- replication
def read_replication(pre, frozen_hash: str, reader: str, out: Path):
    sets = {s.name: s for s in pre.replication}
    cells = validate.grid_cells(sets[REPLICATION].grid)
    panel = guard.replication_panel(CANDIDATE, frozen_hash, REPLICATION, data.fetch_replication,
                                    reader)
    days = panel.prices.index
    factors = panel.extra["country_factors"].reindex(days)
    pooled, by_country, counts = composite.pooled_long_short(cells, factors, data.COUNTRIES)
    inside = days[(days >= panel.eval_start) & (days <= panel.eval_end)]
    pooled, counts = pooled.loc[inside], counts.loc[inside]
    out.mkdir(parents=True, exist_ok=True)
    pooled.to_csv(out / "replication_pooled_cells.csv", float_format="%.12g")
    pd.concat({k: v.loc[inside] for k, v in by_country.items()}, names=["cell", "date"]).to_csv(
        out / "replication_by_country.csv", float_format="%.12g")
    counts.to_csv(out / "replication_counts.csv")
    run_dev.write_json(out / "replication_missing.json",
                       composite.missing_country_signals(factors.loc[inside], data.COUNTRIES))

    info = engine.RunInfo(team=reader, candidate=CANDIDATE, hypothesis_id=run_dev.HYPOTHESIS,
                          purpose="replication", params={})
    grid = series.run_series_grid(panel, pooled, info=info, lag=0, cash="zero", basis="excess",
                                  note=REPLICATION_NOTE)
    grid.average.daily.to_csv(out / "replication_average.csv", float_format="%.12g")

    def line(x: pd.Series) -> dict:
        t = stats.mean_t(x, ppy=12)
        return {"mean_ann": t["mean_ann"], "t_newey_west": t["t"], "p": t["p"],
                "lags": t["lags"], "sharpe": stats.sharpe(x, ppy=12)["sharpe"], "months": len(x)}

    average = grid.average.daily["excess"]
    boot = stats.bootstrap_sharpe(average, ppy=12)
    result = {
        "label": "upper bound: published portfolios, lag 0, gross long-short",
        "period": [str(inside[0].date()), str(inside[-1].date())],
        "average": {**line(average), "sharpe_lo": boot["lo"], "sharpe_hi": boot["hi"]},
        "cells": [{**c, **line(grid.excess[combo_key(c)])} for c in grid.cells],
        "year_table": stats.year_table(average, ppy=12),
        "drawdown": stats.drawdown(average, ppy=12),
        "countries_per_month": [int(counts["countries"].min()), int(counts["countries"].max())],
        "signals_per_country_month": [
            int(counts.drop(columns="countries").min().min()),
            int(counts.drop(columns="countries").max().max())],
    }
    result["falsifier_replication"] = {
        "t": result["average"]["t_newey_west"],
        "below_1_5": bool(result["average"]["t_newey_west"] < REPLICATION_T)}
    run_dev.write_json(out / "replication_stats.json", result)
    return panel, grid, result


# ------------------------------------------------------------------------------- preflight
def preflight() -> dict:
    """Are the files, names and months there? Reads names and dates only, never a return, then
    builds the development years once (allowed: they are not locked)."""
    from common import dataset_dir

    def table(dataset: str, name: str, columns: list[str], filters=None) -> pd.DataFrame:
        path = dataset_dir(dataset) / "clean" / f"{name}.parquet"
        return pd.read_parquet(path, columns=columns, filters=filters)

    names = list(composite.JKP_SIGNS)
    ports = table("jkp", "portfolios__usa_all_factors_monthly_vw_cap", ["name", "pf", "date"],
                  [("name", "in", names)])
    ports = ports[ports["date"].between("2019-01-01", "2025-12-31")]
    osap = table("osap", "ports_decilesvw", ["signalname", "port", "date"],
                 [("signalname", "in", list(composite.OSAP_SIGNALS)),
                  ("port", "in", list(composite.OSAP_LONG))])
    osap = osap[osap["date"].between("2019-01-01", "2025-12-31")]
    countries = table("jkp", "all_countries_all_factors_monthly_vw_cap",
                      ["location", "name", "date"],
                      [("location", "in", list(data.COUNTRIES)), ("name", "in", names)])
    countries = countries[countries["date"].between("2006-01-01", "2025-12-31")]
    market = table("jkp", "usa_mkt_monthly_vw_cap", ["date"])
    french = table("french", "f-f_research_data_factors__factors_monthly", ["series"])
    out = {
        "jkp_port_months_2019_2025": [int(ports.groupby(["name", "pf"]).size().reindex(
            pd.MultiIndex.from_product([names, [1, 3]]), fill_value=0).min()), 84],
        "osap_decile_months_2019_2025": [int(osap.groupby(["signalname", "port"]).size().reindex(
            pd.MultiIndex.from_product([composite.OSAP_SIGNALS, composite.OSAP_LONG]),
            fill_value=0).min()), 84],
        "country_signal_months_2006_2025": [int(countries.groupby(["location", "name"]).size()
                                                .reindex(pd.MultiIndex.from_product(
                                                    [data.COUNTRIES, names]), fill_value=0)
                                                .min()), 240],
        "jkp_market_ends": str(pd.Timestamp(market["date"].max()).date()),
        "french_series": sorted(french["series"].unique().tolist()),
    }
    pre = prereg.load(CANDIDATE)
    fetched = data.fetch_main(None, pd.Timestamp(pre.dev_end))
    out["development_loader_months"] = len(fetched["prices"])
    return out


def tier_check(pre, out: Path, locked_panel_, locked_grid, replication_grid) -> dict:
    """The nine criteria with everything the reader has (both bars of amendment A4)."""
    with open(out / "dev_grid.pkl", "rb") as handle:  # written by run_dev
        dev = pickle.load(handle)
    markets = locked_panel_.extra["markets"]
    benchmarks = {f"{s} market": markets[c] + markets["rf"]
                  for s, c in run_dev.MARKET_COLUMN.items()}
    inputs = tier.from_results(
        pre, validate.headline(pre, dev), dev, benchmark=benchmarks, prior_confirmed=None,
        tradable_declared=None, factors=locked_panel_.extra["factors"],
        locked=locked_grid.average, replications={REPLICATION: replication_grid.average})
    return tier.check(inputs)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--preflight", action="store_true")
    ap.add_argument("--go", action="store_true", help="do the one-time reads")
    ap.add_argument("--reader", help="who reads: not the developer")
    ap.add_argument("--frozen-hash", help="sha256 of eq_composite in prereg/frozen.csv")
    ap.add_argument("--only", choices=("locked", "replication"),
                    help="only one of the two reads (if the other has already happened)")
    args = ap.parse_args(argv)
    if args.preflight:
        print(json.dumps(preflight(), indent=1))
        return 0
    if not (args.go and args.reader and args.frozen_hash):
        print("Nothing done. One-time reads need --go, --reader and --frozen-hash.")
        return 2
    pre = prereg.load(CANDIDATE)
    out = data.results_dir()
    if not (out / "dev_stats.json").exists():
        raise FileNotFoundError(f"{out / 'dev_stats.json'} is missing: run_dev.py --go first")
    locked_part = replication_part = None
    if args.only != "replication":
        locked_part = read_locked(pre, args.frozen_hash, args.reader, out)
        print("LOCKED (upper bound, lag 0)")
        run_dev.show(locked_part[2])
        print(json.dumps(locked_part[2]["falsifier_locked"], indent=1))
        print("development reproduced:", locked_part[2]["development_reproduced"])
    if args.only != "locked":
        replication_part = read_replication(pre, args.frozen_hash, args.reader, out)
        print("REPLICATION developed_outside_us (upper bound, lag 0, gross)")
        print(json.dumps({k: replication_part[2][k] for k in (
            "average", "falsifier_replication", "countries_per_month",
            "signals_per_country_month")}, indent=1))
        print(pd.DataFrame(replication_part[2]["cells"]).round(4).to_string(index=False))
    if locked_part and replication_part and (out / "dev_grid.pkl").exists():
        bar = tier_check(pre, out, locked_part[0], locked_part[1], replication_part[1])
        run_dev.write_json(out / "tier_with_locked_and_replication.json", bar)
        print("bench tier:", bar["tier"], "failed", bar["failed"], "missing", bar["missing"])
    print("written to", out)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
