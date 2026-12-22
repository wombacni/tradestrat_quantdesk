"""Development run of ``crypto_trend`` (2015-01-01 to 2022-12-31). Real data, registry rows: run it
only after the main session's go.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_crypto_trend/run_dev.py

Order: day-stamp check in the loader, look-ahead probe of the nine cells and the benchmark (stops
before any performance if one fails), the grid and the benchmark, the statistics of protocol
section 4. Writes ``docs/research/next-level/results/crypto_trend/dev.json`` and, for the later
candidate multi_premium, daily returns and held weights to ``<store>/nl_results/crypto_trend/``.
"""

from __future__ import annotations

import json
import os
import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT), str(ROOT / "scripts" / "nl")):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, guard, prereg, probes, registry, stats, validate  # noqa: E402

from quantdesk import validation  # noqa: E402
from tests_crypto_trend import data, rule  # noqa: E402

CANDIDATE, TEAM, HYPOTHESIS = "crypto_trend", "T4", "H1"
PPY = 365            # sleeve on calendar days
SESSION_PPY = 252    # sleeve compounded onto NYSE sessions
N_BOOT = 2000
ORDER_USD = float(rule.SETTINGS["liquidity"]["order_usd"])
MAX_VOLUME_SHARE = float(rule.SETTINGS["liquidity"]["max_share_of_volume"])
GROSS_ABOVE_ONE = 1.0 + 1e-9  # rounding aside
EXTRA = "holding_same_start"
EXTRA_NOTE = "extra, no evidence: holding that starts together with trend cell n (C10.3)"
#: the one warning the probe may give: row d of the dollar volume is known with the close of row d,
#: and no rule reads it
EXPECTED_WARNING = "extra 'dollar_volume' has no 'available' date"

NOTES = {
    "timing": "Row d = the UTC day that has ended (close at 24:00 UTC of d). A decision dated d "
              "uses closes through d, fills at the close of d+1 (lag 1) and earns from d+2.",
    "live": "Live, the fill would be the New York close of date d+1, 20 to 21 hours after the "
            "signal's close (the pre-registration says 16 to 17), a shorter delay than tested.",
    "costs": "27.5 bp a side: 25 bp Alpaca tier 1 taker fee and 2.5 bp half spread.",
    "benchmarks": "holding (state always 1, 90 returns) decides. holding_same_start is an extra, "
                  "no evidence: identical for n up to 90.",
    "liquidity": "Share of evaluated days, within a coin's first and last price, on which an order "
                 "was above the share of that day's dollar volume; days without a trade count as "
                 "above. held_or_ordered: the average trend book held the coin during the day or "
                 "an order of a cell was due at its close.",
}


class ProbeFailed(RuntimeError):
    """The look-ahead probe did not pass: no performance is computed."""


def run_info(purpose: str, params: dict, note: str) -> engine.RunInfo:
    return engine.RunInfo(TEAM, CANDIDATE, HYPOTHESIS, purpose, params, note)


def day(stamp) -> str:
    return pd.Timestamp(stamp).strftime("%Y-%m-%d")


# ------------------------------------------------------------------------------------ the runs
def probe_all(panel, grid: dict, *, need_reaction: bool = True) -> dict:
    """Look-ahead probe of every cell and of both benchmarks. Raises :class:`ProbeFailed` on a
    changed past row, an error or a warning other than :data:`EXPECTED_WARNING`."""
    runs = {f"n={n}": (rule.signal, {"n": n}) for n in grid["n"]}
    runs["holding"] = (rule.benchmark, {})
    runs |= {f"{EXTRA} n={n}": (rule.benchmark_same_start, {"n": n}) for n in grid["n"]}
    out, failed = {}, []
    for name, (signal, params) in runs.items():
        found = probes.lookahead(signal, panel, params)
        out[name] = {"ok": found.ok, "passed": found.passed, "reacts": found.reacts,
                     "message": found.message(), "warnings": found.warnings}
        good = found.ok if need_reaction else found.passed
        unexpected = [w for w in found.warnings if not w.startswith(EXPECTED_WARNING)]
        if not good or unexpected:
            failed.append(f"{name}: {found.message()} {unexpected}")
    if failed:
        raise ProbeFailed("; ".join(failed))
    return out


def save_paths(folder: Path, label: str, run) -> dict:
    """All engine columns and the held weights of one run, in the layout of
    ``tests_ind_trend/report.save_paths``: ``<label>_daily.parquet`` and ``<label>_held.parquet``
    with column levels (path, column), where a path is "average" or a cell's ``combo_key`` (a
    single run has "average" only). Returns what ``finish_t4/lib`` needs next to the files."""
    grid = isinstance(run, engine.GridResult)
    paths = {"average": run.average if grid else run}
    if grid:
        paths |= {engine.combo_key(c): r for c, r in zip(run.cells, run.results, strict=True)}
    folder.mkdir(parents=True, exist_ok=True)
    for what in ("daily", "held"):
        frame = pd.concat({k: getattr(r, what) for k, r in paths.items()}, axis=1)
        frame.to_parquet(folder / f"{label}_{what}.parquet")
    return {"settings": paths["average"].diagnostics["settings"],
            "cells": run.cells if grid else []}


def run_sleeve(panel, pre, purpose: str, out_dir: Path):
    """(grid result, headline path = grid average, benchmark result, extra benchmark grid, engine
    record). Each run is written to ``out_dir`` as soon as it exists, with its engine settings: a
    one-time read must not be lost to a later step."""
    record = {"dataset": panel.dataset, "ppy": PPY, "runs": {}}

    def keep(label: str, run) -> None:
        record["runs"][label] = save_paths(out_dir, label, run)
        write_json(out_dir / "engine.json", record)

    costs = engine.Costs(**pre.costs)
    info = run_info(purpose, {}, "trend cell")
    common = {"cash": pre.cash, "lag": pre.lag, "missing": "hold", "delisting": rule.DELISTING}
    grid = engine.run_grid(panel, rule.signal, pre.grid, costs, info=info, **common)
    keep("trend", grid)
    head = validate.headline(pre, grid)
    holding = replace(info, params={"benchmark": "holding", "grid": dict(pre.grid)},
                      note="benchmark: volatility-sized holding, state always 1")
    bench = engine.run_weights(panel, rule.benchmark(panel), costs, info=holding, **common)
    keep("holding", bench)
    same_start = replace(info, params={"benchmark": EXTRA}, note=EXTRA_NOTE)
    extra = engine.run_grid(panel, rule.benchmark_same_start, pre.grid, costs, info=same_start,
                            **common)
    keep(EXTRA, extra)
    return grid, head, bench, extra, record


# ------------------------------------------------------------------------------- statistics
def path_report(daily: pd.DataFrame) -> dict:
    """Statistics of one daily path on calendar days, at base and double cost."""
    out = {"first": day(daily.index[0]), "last": day(daily.index[-1]), "days": len(daily)}
    for tag, excess, net in (("", "excess", "net"), ("_2x", "excess_2x", "net_2x")):
        wealth = float((1.0 + daily[net]).prod())
        out["sharpe" + tag] = stats.bootstrap_sharpe(daily[excess], n_boot=N_BOOT, ppy=PPY)
        out["moments" + tag] = stats.sharpe(daily[excess], ppy=PPY)
        out["total_return" + tag] = wealth - 1.0
        out["cagr" + tag] = wealth ** (PPY / len(daily)) - 1.0
        out["drawdown" + tag] = stats.drawdown(daily[net], ppy=PPY)
    excess = daily["excess"]
    out |= {
        "year_table": stats.year_table(excess, daily["rf"], ppy=PPY),
        "subperiods": stats.subperiod_table(excess, k=3, ppy=PPY),
        "without_best_10_days": stats.drop_best_days(excess, 10),
        "year_share": stats.year_share(excess),
        "turnover": stats.turnover_year(daily, ppy=PPY),
        "cost_break_even": stats.cost_break_even(daily, cost_bps=27.5, ppy=PPY),
        "min_detectable_sharpe": stats.min_detectable_sharpe(excess, ppy=PPY),
        "exposure_mean": float(daily["exposure"].mean()),
        "exposure_max": float(daily["exposure"].max()),
        "share_of_days_invested": float((daily["exposure"] > 0).mean()),
        "days_with_financing": int((daily["financing"] > 0).sum()),
    }
    return out


def cell_report(result) -> dict:
    daily = result.daily
    return {
        "sharpe": engine.excess_sharpe(daily["excess"].to_numpy(), PPY),
        "sharpe_2x": engine.excess_sharpe(daily["excess_2x"].to_numpy(), PPY),
        "total_return": float((1.0 + daily["net"]).prod() - 1.0),
        "max_drawdown": stats.drawdown(daily["net"], ppy=PPY)["depth"],
        "turnover_year": stats.turnover_year(daily, ppy=PPY)["turnover_year"],
        "share_of_days_invested": float((daily["exposure"] > 0).mean()),
    }


def versus_holding(trend: pd.DataFrame, holding: pd.DataFrame) -> dict:
    out = {"correlation": float(trend["excess"].corr(holding["excess"]))}
    for tag, column in (("", "excess"), ("_2x", "excess_2x")):
        a, b = trend[column], holding[column].rename("holding")
        out["alpha" + tag] = stats.newey_west_alpha(a, b, ppy=PPY)
        out["sharpe_diff" + tag] = stats.bootstrap_sharpe_diff(a, b, n_boot=N_BOOT, ppy=PPY)
    return out


def sessions_report(head, bench, spy: pd.Series, weight: float) -> dict:
    """Against SPY on NYSE sessions: Newey-West alpha, and the gain of a fixed ``weight`` of the
    sleeve next to 1 - ``weight`` SPY (T-bill as cash), for the trend book and the holding."""
    change = spy.pct_change()
    out = {"mix_weight": weight}
    for name, path in (("trend", head), ("holding", validate.from_result(bench))):
        daily = validate.onto_sessions(path, spy.index).daily
        market = (change.reindex(daily.index) - daily["rf"]).rename("SPY")
        if market.isna().any():
            raise ValueError("SPY has no return for every session of the sleeve")
        one = {"sessions": len(daily), "correlation_spy": float(daily["excess"].corr(market)),
               "spy_sharpe": engine.excess_sharpe(market.to_numpy(), SESSION_PPY),
               "sleeve_sharpe": engine.excess_sharpe(daily["excess"].to_numpy(), SESSION_PPY)}
        for tag, column in (("", "excess"), ("_2x", "excess_2x")):
            one["alpha_spy" + tag] = stats.newey_west_alpha(daily[column], market, ppy=SESSION_PPY)
            mixed = stats.mix_with_base(market, daily[column], weight=weight)
            one["mix_gain" + tag] = stats.bootstrap_sharpe_diff(
                mixed["mix"], market, n_boot=N_BOOT, ppy=SESSION_PPY)
        out[name] = one
    return out


def dsr_report(head, grid) -> dict:
    """Deflated Sharpe on the candidate's own trials and on every trial of the programme (same
    counting as ``bench.tier.from_results``)."""
    cells = [engine.excess_sharpe(grid.excess[c].to_numpy(), PPY) for c in grid.excess.columns]
    n_own = max(len(cells), registry.own_trials(CANDIDATE) or 0)
    spread = registry.own_trial_sharpes(CANDIDATE) if n_own > len(cells) else cells
    every, n_every = registry.trial_sharpes(), registry.count_trials()
    excess = head.daily["excess"]
    return {
        "own": stats.dsr(excess, trial_sharpes=spread, n_trials=n_own, ppy=PPY),
        "programme": stats.dsr(excess, trial_sharpes=every, n_trials=n_every, ppy=PPY)
        if len(every) > 1 else None,
    }


def order_report(books: dict, average) -> dict:
    """What happened to orders: unfilled, delisted, and rows that ask for more than the capital (a
    triggered coin at its target next to the other coin's drifted weight)."""
    gross = pd.concat([book.rows.sum(axis=1) for book in books.values()])
    found = average.diagnostics
    return {
        "max_row_gross": float(gross.max()) if len(gross) else 0.0,
        "rows_with_gross_above_1": int((gross > GROSS_ABOVE_ONE).sum()),
        "order_rows_all_cells": int(len(gross)),
        **{k: found.get(f"n_{k}", 0) for k in ("missing_prices", "skipped_orders", "delistings",
                                               "unfilled")},
        "delisting_list": found.get("delistings", []),
    }


def financing_report(grid, bench, extra) -> dict:
    """Days that start with gross above 100% (they pay financing): drift put them there."""
    def over(result) -> pd.Series:
        return result.daily["long"] > GROSS_ABOVE_ONE

    def any_cell(results) -> int:
        return int(pd.concat([over(r) for r in results], axis=1).any(axis=1).sum())

    return {
        "days_any_trend_cell": any_cell(grid.results),
        "days_per_trend_cell": {str(c["n"]): int(over(r).sum())
                                for c, r in zip(grid.cells, grid.results, strict=True)},
        "days_holding": int(over(bench).sum()),
        "days_any_same_start_cell": any_cell(extra.results),
    }


def listed_days(prices: pd.Series, days: pd.DatetimeIndex) -> pd.DatetimeIndex:
    """The ``days`` between a coin's first and last price."""
    first, last = prices.first_valid_index(), prices.last_valid_index()
    if first is None:
        return days[:0]
    return days[(days >= first) & (days <= last)]


def days_without_trade(panel, days: pd.DatetimeIndex) -> dict:
    """Per coin: days inside ``days`` and between its first and last price without a trade."""
    return {c: int(panel.prices[c].reindex(listed_days(panel.prices[c], days)).isna().sum())
            for c in panel.prices.columns}


def liquidity_report(panel, books: dict, held: pd.DataFrame, days: pd.DatetimeIndex) -> dict:
    """Per coin, the share of days on which an order of ``ORDER_USD`` was above
    ``MAX_VOLUME_SHARE`` of the day's dollar volume (a day without a trade counts as above); and
    the same on the days the average book held the coin or had an order due for it. ``held``: the
    average book's weights during each day; ``books``: the cells' books (orders fill a day after
    the decision)."""
    volume = panel.extra["dollar_volume"]
    due = None
    for book in books.values():
        fills = book.triggered.astype(bool).shift(1, fill_value=False)
        due = fills if due is None else due | fills
    coins = {}
    for coin in panel.prices.columns:
        listed = listed_days(panel.prices[coin], days)
        traded = panel.prices[coin].reindex(listed).notna()
        enough = ORDER_USD <= MAX_VOLUME_SHARE * volume[coin].reindex(listed)
        above = ~(traded & enough)  # no trade or no volume: above
        active = (held[coin].reindex(listed) > 0) | due[coin].reindex(listed, fill_value=False)
        coins[coin] = {
            "days": int(len(listed)), "days_not_listed": int(len(days) - len(listed)),
            "share_above": float(above.mean()) if len(listed) else None,
            "days_held_or_ordered": int(active.sum()),
            "share_above_held_or_ordered": float(above[active].mean()) if active.any() else None,
        }
    return {"order_usd": ORDER_USD, "max_share_of_volume": MAX_VOLUME_SHARE, "coins": coins}


def evaluate(pre, panel, grid, head, bench, extra) -> dict:
    """The statistics every read shares (development, locked, replication)."""
    cells = {str(c["n"]): cell_report(r) for c, r in zip(grid.cells, grid.results, strict=True)}
    books = {c["n"]: rule.book(panel, c["n"]) for c in grid.cells}
    days = head.daily.index
    return {
        "period": [day(days[0]), day(days[-1])],
        "first_price": {c: day(panel.prices[c].first_valid_index())
                        for c in panel.prices.columns if panel.prices[c].notna().any()},
        "days_without_trade": days_without_trade(panel, days),
        "grid_average": path_report(grid.average.daily),
        "holding": path_report(bench.daily),
        EXTRA: {"label": EXTRA_NOTE, **path_report(extra.average.daily),
                "cells": {str(c["n"]): cell_report(r)
                          for c, r in zip(extra.cells, extra.results, strict=True)}},
        "cells": cells,
        "plateau_share": validate.plateau_share([c["sharpe"] or float("nan")
                                                 for c in cells.values()]),
        "vs_holding": versus_holding(head.daily, bench.daily),
        f"vs_{EXTRA}": versus_holding(head.daily, extra.average.daily),
        "contributions": {"trend": grid.average.contributions.to_dict(),
                          "holding": bench.contributions.to_dict(),
                          EXTRA: extra.average.contributions.to_dict()},
        "orders": order_report(books, grid.average),
        "financing": financing_report(grid, bench, extra),
        "liquidity": liquidity_report(panel, books, grid.average.held, days),
    }


# ------------------------------------------------------------------------------------ output
SERIES_README = {
    "returns.parquet": "index date = UTC day that ended (close 24:00 UTC); values are of that day, "
                       "from the close of d-1 to the close of d, lag 1, after costs: net, net_2x, "
                       "excess, excess_2x (net minus rf), rf (one calendar day of DTB3/360), "
                       "turnover, cost of the grid average; holding_*: the benchmark; net_n<n>: "
                       "single cells; holding_same_start_*: the extra benchmark, no evidence",
    "held_weights.parquet": "index date; weights held during day d (since the close of d-1), "
                            "fraction of the sleeve: <coin> = average over the nine cells, "
                            "holding_<coin> = the benchmark",
    "held_weights_cells.parquet": "the same per cell: index date, column n, one column per coin",
    "<run>_daily.parquet, <run>_held.parquet": "run = trend, holding, holding_same_start: all "
                                               "engine columns and held weights; column levels "
                                               "(average or cell, column)",
    "engine.json": "dataset, ppy and per run the engine settings and the cells",
}


def save_series(out_dir: Path, grid, bench, extra) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    average, holding = grid.average.daily, bench.daily
    returns = average[["net", "net_2x", "excess", "excess_2x", "rf", "turnover", "cost"]].copy()
    for column in ("net", "net_2x", "excess", "excess_2x"):
        returns[f"holding_{column}"] = holding[column]
        returns[f"{EXTRA}_{column}"] = extra.average.daily[column]
    for cell, result in zip(grid.cells, grid.results, strict=True):
        returns[f"net_n{cell['n']}"] = result.daily["net"]
    held = grid.average.held.join(bench.held.add_prefix("holding_"))
    per_cell = pd.concat([r.held.assign(n=c["n"])
                          for c, r in zip(grid.cells, grid.results, strict=True)])
    per_cell = per_cell[["n", *grid.average.held.columns]]
    for name, frame in (("returns", returns), ("held_weights", held),
                        ("held_weights_cells", per_cell)):
        frame.index.name = "date"
        frame.to_parquet(out_dir / f"{name}.parquet")
    return {"folder": str(out_dir), "readme": SERIES_README}


def write_json(path: Path, report: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(validation.json_safe(report), indent=1) + "\n")


def execute(panel, pre, *, spy: pd.Series, out_dir: Path, json_path: Path,
            data_report: dict | None = None) -> dict:
    """Probe, run, evaluate, save. ``panel``: the development panel."""
    probe = probe_all(panel, pre.grid)  # before any performance
    grid, head, bench, extra, record = run_sleeve(panel, pre, "dev", out_dir)
    files = save_series(out_dir, grid, bench, extra)  # on disk before any statistic
    report = {"candidate": CANDIDATE, "team": TEAM, "purpose": "dev",
              "written": registry.utc_now(), "prereg_sha256": pre.sha256, "ppy": PPY,
              "notes": NOTES, "data": data_report, "loader_sha256": data.LOADER_SHA256,
              "engine": record, "probe": probe}
    report |= evaluate(pre, panel, grid, head, bench, extra)
    report["vs_spy"] = sessions_report(head, bench, spy, pre.mix["weight"])
    report["deflated_sharpe"] = dsr_report(head, grid)
    report["pbo"] = stats.cscv_pbo(grid.excess, ppy=PPY)  # reported, not a gate (A4)
    difference = report["vs_holding"]["sharpe_diff"]  # the literal benchmark only (C10.3)
    same_start = report[f"vs_{EXTRA}"]["sharpe_diff"]
    report["falsifier_2"] = {
        "extra_no_evidence": {"against": EXTRA, "difference": same_start["diff"],
                              "interval": [same_start["lo"], same_start["hi"]]},
        "rule": "no positive paired difference in development at lag 1 and 27.5 bp a side",
        "difference": difference["diff"], "interval": [difference["lo"], difference["hi"]],
        "falsified": bool(difference["diff"] <= 0),  # C4.11: the point difference
    }
    report["files"] = files
    write_json(json_path, report)
    return report


def summary(report: dict) -> str:
    trend, holding = report["grid_average"]["sharpe"], report["holding"]["sharpe"]
    cells = ", ".join(f"{n}: {c['sharpe']:.2f}" for n, c in report["cells"].items())
    return (f"{report['period'][0]} to {report['period'][1]}\n"
            f"grid average Sharpe {trend['sharpe']:.2f} [{trend['lo']:.2f}, {trend['hi']:.2f}], "
            f"holding {holding['sharpe']:.2f} [{holding['lo']:.2f}, {holding['hi']:.2f}]\n"
            f"cells: {cells}\n"
            f"extra, no evidence: holding with the cells' own start "
            f"{report[EXTRA]['sharpe']['sharpe']:.2f}\n"
            f"difference to holding {report['falsifier_2']['difference']:.2f}, falsifier 2 "
            f"{'met' if report['falsifier_2']['falsified'] else 'not met'}")


def main() -> None:
    store = os.environ.get("QUANTDESK_STORE")
    if not store:
        raise SystemExit("set QUANTDESK_STORE to the data store")
    pre = prereg.load(CANDIDATE)
    absent = data.missing_sources(data.SETS["main"])
    if absent:
        raise SystemExit(f"no data source set for {absent} in {rule.CONFIG}")
    found: dict = {}
    panel = guard.dev_panel(CANDIDATE, data.make_fetch("main", report=found))
    report = execute(
        panel, pre, spy=data.load_spy(pre.dev_end), data_report=found,
        out_dir=Path(store) / "nl_results" / CANDIDATE,
        json_path=registry.research_dir() / "results" / CANDIDATE / "dev.json")
    print(summary(report))


if __name__ == "__main__":
    main()
