"""The one read of the locked period and of the replication sets of stockbond_flow. To be run by
the reader, who has not developed the candidate, after the freeze, once.

    <python> scripts/nl/tests_stockbond_flow/run_locked.py            # self-test, made-up data
    <python> scripts/nl/tests_stockbond_flow/run_locked.py --reader NAME --execute  # the reads

With --execute: preflight (frozen file, no earlier read, file columns, contract specs, the whole
script on made-up data), then three guarded reads: locked ETF period (2023-03-20 to 2026-12-18),
replication "uk", replication "germany_and_japan". Before any performance each read is probed for
look-ahead; a failed probe stops that read without computing anything. A failure in one read does
not stop the others. Writes results/stockbond_flow/{locked.json, replication.json, *.csv}.
"""

from __future__ import annotations

import argparse
import json
import sys
import traceback
from functools import partial
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, probes, registry, series, stats, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_stockbond_flow import data, futures_account, probe, report, rule  # noqa: E402
from tests_stockbond_flow.run_dev import CANDIDATE, cell_name, info  # noqa: E402

NOTE = ("futures replication: tests_stockbond_flow/futures_account.py, excess returns, 1 tick "
        "plus fee per side")
POOLED_DATASET = "ext/futures_proxies, pooled UK, DE, JP"


def write(name: str, content: dict) -> None:
    probe.out_dir().mkdir(parents=True, exist_ok=True)
    (probe.out_dir() / name).write_text(json.dumps(json_safe(content), indent=1) + "\n")


def header(pre, reader: str) -> dict:
    return {"candidate": CANDIDATE, "reader": reader, "generated": registry.utc_now(),
            "head_commit": probe.head_commit(), "code_sha256": probe.code_hashes(),
            "prereg_sha256": pre.sha256}


# ------------------------------------------------------------------------------ locked period
def locked_period(pre, reader: str) -> dict:
    panel = guard.locked_panel(CANDIDATE, pre.sha256, data.fetch_etf, reader)
    checks = probe.run(panel, pre.grid, write=False)
    out = {**header(pre, reader), "probe": {k: checks[k] for k in ("ok", "warnings", "panel")}}
    # A difference stops the read. A warning alone does not: the data cannot be read a second
    # time to compute what was held back, so the numbers are written with the warning beside them.
    if not (all(r["ok"] for r in checks["lookahead"].values()) and checks["truncation"]["ok"]):
        out["error"] = "look-ahead probe not ok: no performance was computed"
        out["probe"] = checks
        return out
    # "hold": a missing bar keeps the position and is listed, it does not use up the one read
    grid = engine.run_grid(panel, rule.signal, pre.grid, engine.Costs(**pre.costs), cash=pre.cash,
                           info=info("H1", "locked"), missing="hold")
    head = validate.headline(pre, grid)
    factors = report.factor_frame(panel)
    by_cell = {cell_name(c): r for c, r in zip(grid.cells, grid.results, strict=True)}
    average = report.path_stats(head.daily, factors)
    out |= {
        "period": [str(panel.eval_start.date()), str(panel.eval_end.date())],
        "not_blind": "the public result of this period was known: it cannot count as support",
        "grid_average": average,
        "cells": {name: report.path_stats(r.daily, factors) for name, r in by_cell.items()},
        "plateau_share": validate.plateau_share(
            [stats.sharpe(r.daily["excess"])["sharpe"] for r in grid.results]),
        "failed_locked_at_or_below_zero": bool(not average["sharpe"]["sharpe"] > 0),
        "top_5_names": stats.top_names_share(grid.average.contributions, k=5),
        "diagnostics_missing_or_skipped": {
            name: {k: r.diagnostics[k] for k in ("n_missing_prices", "n_skipped_orders",
                                                 "n_unfilled")}
            for name, r in by_cell.items()},
        "deflated_sharpe": report.dsr_block(
            head.daily["excess"],
            [stats.sharpe(r.daily["excess"])["sharpe"] for r in grid.results], CANDIDATE),
    }
    daily = head.daily.copy()
    for name, r in by_cell.items():
        daily[f"excess_{name}"] = r.daily["excess"]
    probe.out_dir().mkdir(parents=True, exist_ok=True)
    daily.rename_axis("date").to_csv(probe.out_dir() / "locked_daily_headline.csv",
                                     float_format="%.10g", date_format="%Y-%m-%d")
    return out


# ------------------------------------------------------------------------------ replication
def _window(panel) -> pd.DatetimeIndex:
    days = panel.prices.index
    return days[(days >= panel.eval_start) & (days <= panel.eval_end)]


def _as_daily(frame: pd.DataFrame) -> pd.DataFrame:
    """A pooled or country path as the columns the statistics read (excess returns, rf = 0)."""
    return frame.assign(rf=0.0, excess=frame["net"], excess_2x=frame["net_2x"])


def _summary(daily: pd.DataFrame) -> dict:
    out = report.path_stats(daily)
    out["return_split"] = {"price_profit": float(daily["pre"].mean() * 252),
                           "trading_cost": float((daily["net"] - daily["pre"]).mean() * 252),
                           "unit": "mean a day x 252, excess returns of futures"}
    return out


def country_accounts(panel, set_name: str, legs: list[str]) -> tuple[dict, dict, dict]:
    """``({country: {leg: account}}, {country: first fill day}, {country: facts})``."""
    countries = data.SETS[set_name]
    specs = data.futures_specs([m for pair in countries.values() for m in pair])
    accounts, starts, facts = {}, {}, {}
    for country, (stock, bond) in countries.items():
        parts = rule.futures_parts(rule.country_prices(panel, stock, bond))
        tables = [panel.extra[f"fut_{m}"] for m in (stock, bond)]
        starts[country] = rule.first_fill(parts)
        accounts[country] = {}
        for leg in legs:
            orders = rule.futures_orders(parts, leg)
            accounts[country][leg] = futures_account.country_account(
                parts.dates, parts.returns, tables, [specs[stock], specs[bond]], orders)
        month_end = pd.Series(parts.dates, index=parts.dates).groupby(
            parts.dates.to_period("M")).max()
        short = month_end[month_end.index.to_timestamp(how="end").normalize()
                          - pd.DatetimeIndex(month_end) > pd.Timedelta(days=5)]
        facts[country] = {
            "stock": stock, "bond": bond, "first_common_date": str(parts.dates[0].date()),
            "last_common_date": str(parts.dates[-1].date()), "common_dates": len(parts.dates),
            "first_fill_day": None if starts[country] is None else str(starts[country].date()),
            "unlinkable_roll_days": {m: [str(d.date()) for d in t.index[t["unlinkable"] > 0]]
                                     for m, t in zip((stock, bond), tables, strict=True)},
            "months_whose_last_common_date_is_over_5_days_early":
                [str(d.date()) for d in short.iloc[:-1]],
            "specs": {m: specs[m] for m in (stock, bond)}}
    return accounts, starts, facts


def replication_set(pre, set_name: str, reader: str) -> tuple[dict, dict, dict]:
    """(result, {country: path averaged over legs}, {country: first fill day})."""
    one = next(r for r in pre.replication if r.name == set_name)
    legs = list(one.grid["leg"])
    panel = guard.replication_panel(CANDIDATE, pre.sha256, set_name, data.fetch_futures(set_name),
                                    reader)
    signal = partial(rule.signal_futures, set_name=set_name)
    checks = {leg: probes.lookahead(signal, panel, {"leg": leg}) for leg in legs}
    out = {**header(pre, reader), "set": set_name, "dataset": panel.dataset,
           "probe": {leg: {"ok": r.ok, "message": r.message(), "warnings": r.warnings,
                           "cuts": r.cuts} for leg, r in checks.items()}}
    if not all(r.ok for r in checks.values()):
        out["error"] = "look-ahead probe not ok: no performance was computed"
        return out, {}, {}
    accounts, starts, out["countries"] = country_accounts(panel, set_name, legs)
    window, calendar = _window(panel), panel.prices.index
    before, cost, exposure, turnover = {}, {}, {}, {}
    for leg in legs:
        pooled = futures_account.pool({c: a[leg] for c, a in accounts.items()}, starts, calendar)
        key = engine.combo_key({"leg": leg})
        before[key], cost[key] = pooled.loc[window, "pre"], pooled.loc[window, "cost"]
        exposure[key], turnover[leg] = pooled.loc[window, "exposure"], pooled.loc[window,
                                                                                  "turnover"]
    grid = series.run_series_grid(
        panel, pd.DataFrame(before), info=info("H1", "replication"), cost=pd.DataFrame(cost),
        exposure=pd.DataFrame(exposure), lag=1, cash="zero", basis="excess", note=NOTE)
    average = grid.average.daily.drop(columns="cash_income")
    average["turnover"] = sum(turnover.values()) / len(legs)
    out["period"] = [str(window[0].date()), str(window[-1].date())]
    out["set_average"] = _summary(average)
    first = min(s for s in starts.values() if s is not None)
    out["set_average_from_first_fill_day"] = {"first_fill_day": str(first.date()),
                                              **_summary(average[average.index >= first])}
    out["cells"] = {c["leg"]: _summary(r.daily.drop(columns="cash_income").assign(
        turnover=turnover[c["leg"]])) for c, r in zip(grid.cells, grid.results, strict=True)}
    registry.record_run(info("H1", "replication", grid={"leg": legs}), panel.dataset,
                        (window[0], window[-1]),
                        engine.excess_sharpe(average["excess"].to_numpy(), 252),
                        "average of the set; " + NOTE)

    # per country: its own dates inside the set's period, each leg and their average
    paths, daily_out = {}, {"set_average": average["net"]}
    out["per_country"] = {}
    for country, by_leg in accounts.items():
        dates = next(iter(by_leg.values())).index
        three = futures_account.pool(by_leg, dict.fromkeys(by_leg, dates[0]), dates)
        paths[country] = three
        inside = dates[(dates >= panel.eval_start) & (dates <= panel.eval_end)]
        rows = {"average": _as_daily(three.loc[inside])} | {
            leg: _as_daily(a.loc[inside]) for leg, a in by_leg.items()}
        out["per_country"][country] = {}
        for name, daily in rows.items():
            out["per_country"][country][name] = {
                "period": _summary(daily),
                "from_first_fill_day": _summary(daily[daily.index >= starts[country]])}
            registry.record_run(
                info("H1", "replication", country=country, leg=name), panel.dataset,
                (inside[0], inside[-1]),
                engine.excess_sharpe(daily["excess"].to_numpy(), 252), NOTE)
            daily_out[f"{country}_{name}"] = daily["net"]
    probe.out_dir().mkdir(parents=True, exist_ok=True)
    pd.DataFrame(daily_out).rename_axis("date").to_csv(
        probe.out_dir() / f"replication_daily_{set_name}.csv", float_format="%.10g",
        date_format="%Y-%m-%d")
    return out, paths, starts


def pooled_replication(pre, paths: dict, starts: dict) -> dict:
    """UK, Germany and Japan: each day the average of the started countries' three-leg averages,
    from the first day of the earliest set."""
    first = pd.Timestamp(min(r.start for r in pre.replication))
    last = pd.Timestamp(max(r.end for r in pre.replication))
    calendar = sorted(set().union(*[set(p.index) for p in paths.values()]))
    calendar = pd.DatetimeIndex([d for d in calendar if first <= d <= last])
    daily = _as_daily(futures_account.pool(paths, starts, calendar))
    begin = min(s for s in starts.values() if s is not None)
    result = _summary(daily)
    sharpe, t = result["sharpe"]["sharpe"], result["newey_west_mean"]["t"]
    registry.record_run(info("H1", "replication", pooled=sorted(paths)), POOLED_DATASET,
                        (calendar[0], calendar[-1]),
                        engine.excess_sharpe(daily["excess"].to_numpy(), 252),
                        "pooled replication; " + NOTE)
    probe.out_dir().mkdir(parents=True, exist_ok=True)
    daily[["net", "net_2x", "countries"]].rename_axis("date").to_csv(
        probe.out_dir() / "replication_daily_pooled.csv", float_format="%.10g",
        date_format="%Y-%m-%d")
    return {"countries": sorted(paths), "result": result,
            "from_first_fill_day": {"first_fill_day": str(begin.date()),
                                    **_summary(daily[daily.index >= begin])},
            "falsified_if_sharpe_at_or_below_zero_or_t_below_1.5":
                {"sharpe": sharpe, "t": t, "triggered": not (sharpe > 0 and t >= 1.5)}}


# ------------------------------------------------------------------------------ the whole run
def run_all(reader: str) -> dict:
    pre, _ = prereg.require_frozen(CANDIDATE)
    errors, replication, paths, starts = {}, {}, {}, {}
    try:
        locked = locked_period(pre, reader)
        write("locked.json", locked)
        if "error" in locked:
            errors["locked"] = locked["error"]
    except Exception:
        errors["locked"] = traceback.format_exc()
        write("locked.json", {**header(pre, reader), "error": errors["locked"]})
    for one in pre.replication:
        try:
            result, got, when = replication_set(pre, one.name, reader)
            replication[one.name] = result
            paths |= got
            starts |= when
            if "error" in result:
                errors[one.name] = result["error"]
        except Exception:
            errors[one.name] = traceback.format_exc()
            replication[one.name] = {"error": errors[one.name]}
        write("replication.json", replication)
    if paths:
        try:
            replication["pooled"] = pooled_replication(pre, paths, starts)
            replication["pooled"]["complete"] = sorted(paths) == ["DE", "JP", "UK"]
        except Exception:
            errors["pooled"] = traceback.format_exc()
            replication["pooled"] = {"error": errors["pooled"]}
        write("replication.json", replication)
    return errors


def self_test() -> None:
    """The whole script, guard included, on made-up data in a temporary folder."""
    from tests_stockbond_flow import synthetic

    with synthetic.sandbox():
        errors = run_all("self-test reader")
        if errors:
            raise SystemExit("self-test failed, no real data was touched:\n" + "\n".join(
                f"--- {k}\n{v}" for k, v in errors.items()))
        rows = prereg.locked_reads(CANDIDATE)
        assert [r["kind"] for r in rows] == ["locked", "replication", "replication"]
    print("self-test ok on made-up data: three guarded reads, all files written there")


def preflight() -> None:
    """What can be checked without reading one value of the locked or replication data."""
    import pyarrow.parquet as pq

    prereg.require_frozen(CANDIDATE)
    if prereg.locked_reads(CANDIDATE):
        raise SystemExit(f"{CANDIDATE}: {prereg.locked_reads_path()} already lists a read")
    wanted = {("etf_daily", "daily"): {"date", "ticker", "adj_close"},
              ("fx_rates", "fred"): {"date", "series", "value"},
              ("futures_proxies", "carver_multiple"): {
                  "date", "market", "price", "price_contract", "forward", "forward_contract"}}
    for (dataset, name), columns in wanted.items():
        schema = pq.read_schema(data.common.dataset_dir(dataset) / "clean" / f"{name}.parquet")
        missing = columns - set(schema.names)
        if missing:
            raise SystemExit(f"{dataset}/{name}: columns {sorted(missing)} are missing")
    data.futures_specs([m for s in data.SETS.values() for pair in s.values() for m in pair])
    self_test()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--execute", action="store_true", help="read the real data, once")
    parser.add_argument("--reader", help="who reads (not the developer)")
    args = parser.parse_args()
    if not args.execute:
        self_test()
    elif not (args.reader or "").strip():
        raise SystemExit("--execute needs --reader NAME")
    else:
        preflight()
        failed = run_all(args.reader)
        print("done" if not failed else "finished with errors:\n" + "\n".join(
            f"--- {k}\n{v}" for k, v in failed.items()))
