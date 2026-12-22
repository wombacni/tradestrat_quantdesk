"""The one read of the locked period and of the two replication sets of ``loser_eom``. For the
READER (someone who did not develop it), with the frozen code, once.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_loser_eom/run_locked.py --check-only
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_loser_eom/run_locked.py --reader NAME
        [--only locked | emerging_and_canada | us_before_1980]
    ... run_locked.py --stats-only          # locked statistics again, from the saved files

``--check-only`` reads no return: it checks the frozen hash and the read log, builds the weights
on the DEVELOPMENT panel (the loader and the rule, no performance), lists the planned window dates
of the locked period from the calendar and the names, dates, counts and missing values of the
replication files. It never calls ``guard.locked_panel`` or ``guard.replication_panel``.

A real read is logged before the data is loaded and cannot be repeated. Every block is saved at
once under ``<store>/nl_results/loser_eom/locked/`` and ``.../replication/<set>/``. The one read of
``emerging_and_canada`` also gives the series with the country's stock count (clarification C13):
saved as ``*_information``, with its own registry row, no evidence.
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(HERE), str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"),
           str(ROOT), str(ROOT / "scripts" / "nl" / "tests_mom_div")):
    if _p not in sys.path:
        sys.path.append(_p)

import loser_data  # noqa: E402
import loser_eval  # noqa: E402
import loser_rule  # noqa: E402
import pandas as pd  # noqa: E402
import replication  # noqa: E402
from bench import guard, prereg, registry, series, stats, validate  # noqa: E402

LOCKED = "locked"
INFORMATION = "information, no evidence (clarification C13)"


def check_only(pre, frozen) -> None:
    print("frozen hash", pre.sha256, "code commit", frozen["commit"])
    print("earlier reads:", prereg.locked_reads(pre.id) or "none")
    panel = guard.dev_panel(pre.id, loser_data.fetch)
    for cell in validate.grid_cells(pre.grid):
        for volume in loser_rule.VOLUME_EXTRA:
            w = loser_rule.weights(panel, **cell, volume=volume)
            print(f"  dev weights {loser_eval.cell_name(cell)} {volume}: {len(w)} rows, "
                  f"{w.index[0].date()} to {w.index[-1].date()}")
    print("planned dates of the locked period (calendar only):")
    for month in ("2019-01", "2024-04", "2024-05", "2026-11", "2026-12"):
        for window in loser_rule.WINDOWS:
            w = loser_rule.month_window(pd.Period(month, "M"), window)
            print(f"  {month} {window}: entry row {w.entry_decision.date()}, earns "
                  f"{w.earning[0].date()} to {w.earning[-1].date()}, exit row "
                  f"{w.exit_decision.date()}")
    import json

    print(json.dumps(replication.check(), indent=1))
    print("check only: no locked or replication data was read")


def read_locked(pre, reader: str) -> None:
    folder = loser_eval.results_root() / LOCKED
    panel = guard.locked_panel(pre.id, pre.sha256, loser_data.fetch, reader)
    meta = {"prereg_sha256": pre.sha256, "period": LOCKED, "reader": reader,
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date())}
    run = loser_eval.run_period(panel, pre, team=reader,
                                keep=lambda out: loser_eval.save(out, folder, meta))
    statistics_of(run, pre, folder)
    print("locked: saved in", folder)


def statistics_of(run: dict, pre, folder: Path) -> None:
    days = run["paths"]["grid_average"]["daily"].index
    factors = loser_eval.french_factors(days, pre.factors)
    numbers = loser_eval.statistics(run, pre, kind=LOCKED, factors=factors)
    loser_eval.write_stats(folder, numbers)


def run_replication(panel, pre, name: str, reader: str) -> dict:
    """Run one replication panel: the daily series as the bench's ``Result`` plus statistics, and
    the information series of the same panel where it has one."""
    days = panel.prices.index[(panel.prices.index >= panel.eval_start)
                              & (panel.prices.index <= panel.eval_end)]
    daily = panel.extra["series"].reindex(days)
    monthly = panel.extra["monthly"]
    result = series.run_series(
        panel, daily, info=loser_eval.run_info(f"loser_eom_{name}", "replication",
                                               {"set": name}, team=reader),
        lag=0, cash="zero", basis="excess",
        note="window contrast of published daily factors, gross, C5.12")
    monthly = monthly[(monthly.index >= panel.eval_start)]
    out = {"result": result, "monthly": monthly,
           "statistics": replication.statistics(daily, monthly)}
    if "series_information" in panel.extra:
        out["information"] = run_information(panel, name, reader)
    return out


def run_information(panel, name: str, reader: str) -> dict:
    """The series with the country's stock count, from the same panel; it has its own dates, so it
    is registered directly and not run on the panel's calendar. No pass or fail is given."""
    daily = panel.extra["series_information"].loc[panel.eval_start:panel.eval_end]
    monthly = panel.extra["monthly_information"].loc[panel.eval_start:]
    numbers = replication.statistics(daily, monthly)
    numbers.pop("passes_t_1_5")
    if panel.kind != "synthetic":
        registry.record_run(
            loser_eval.run_info(f"loser_eom_{name}_market_count", "replication",
                                {"set": name, "stock_count": "market"}, INFORMATION, reader),
            panel.dataset, (daily.index[0], daily.index[-1]), stats.sharpe(daily)["sharpe"])
    return {"daily": daily, "monthly": monthly,
            "statistics": {"label": INFORMATION, **numbers}}


def read_replication(pre, name: str, reader: str) -> None:
    folder = loser_eval.results_root() / "replication" / name
    panel = guard.replication_panel(pre.id, pre.sha256, name, replication.fetch(name), reader)
    out = run_replication(panel, pre, name, reader)
    folder.mkdir(parents=True, exist_ok=True)
    out["result"].daily.to_parquet(folder / "daily.parquet")
    out["monthly"].to_parquet(folder / "monthly.parquet")
    numbers = {**out["statistics"], "set": name, "reader": reader, "prereg_sha256": pre.sha256,
               "dataset": out["result"].dataset,
               "settings": out["result"].diagnostics["settings"]}
    if "information" in out:
        other = out["information"]
        other["daily"].to_frame().to_parquet(folder / "daily_information.parquet")
        other["monthly"].to_parquet(folder / "monthly_information.parquet")
        numbers["information_market_count"] = other["statistics"]
    loser_eval.write_stats(folder, numbers)
    print(f"{name}: saved in {folder}: {out['statistics']}")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--stats-only", action="store_true")
    parser.add_argument("--reader")
    parser.add_argument("--only", choices=(LOCKED, *replication.SETS))
    args = parser.parse_args(argv)
    pre, frozen = prereg.require_frozen(loser_eval.CANDIDATE)
    if args.check_only:
        check_only(pre, frozen)
        return
    if args.stats_only:  # no guard read, no registry row
        folder = loser_eval.results_root() / LOCKED
        statistics_of(loser_eval.load(folder), pre, folder)
        return
    if not args.reader:
        parser.error("--reader NAME (who did not develop the strategy), or --check-only")
    started = time.time()
    for block in (args.only,) if args.only else (LOCKED, *replication.SETS):
        if block == LOCKED:
            read_locked(pre, args.reader)
        else:
            read_replication(pre, block, args.reader)
    print(f"done in {time.time() - started:.0f} s")


if __name__ == "__main__":
    main()
