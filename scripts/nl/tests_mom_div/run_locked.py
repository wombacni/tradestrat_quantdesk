"""The one read of ``mom_div``: the locked period 2022-01-03 to 2026-12-11 and both French
replication sets. For the READER (not team T3). Each read happens once; a failure after the read
is logged counts as the read.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_mom_div/run_locked.py \\
        --reader <team> --hash <frozen sha256> [--check-only]

``--check-only`` runs the checks that need no read (files, tables, date coverage) and stops.
The one locked panel holds both dollar-volume series (clarification C11), and both versions are
run from it: the deciding one (traded) and the first frozen one (adjusted), each with its
equal-weight book and whole-share books, plus the five-name book, SPY and the check with a
delisting return of 0 (deciding version).
Results: ``<store>/nl_results/mom_div/locked/`` and ``.../replication/<set>/`` (format:
``evaluate.py``); every block of the locked run is saved as soon as it is done, and
``--stats-only`` recomputes the statistics from the saved files without any new read.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
for _p in (str(ROOT / "scripts" / "nl" / "data"), str(ROOT / "scripts" / "nl"), str(ROOT),
           str(HERE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

import evaluate  # noqa: E402
import loaders_factors  # noqa: E402
import loaders_xasset  # noqa: E402
import replication  # noqa: E402
import stockpanel  # noqa: E402
from bench import engine, guard, prereg, stats  # noqa: E402

PPY_MONTHS = 12


# ------------------------------------------------------------------------- before any read
def check_inputs(pre) -> None:
    """Fail here, not after the read is logged. Dates, names and columns only: no return is
    computed."""
    days = stockpanel.calendar(pre.locked_end)
    if days[-1] < pd.Timestamp(pre.locked_end):
        raise RuntimeError(f"the store ends {days[-1].date()}, before {pre.locked_end}")
    etf = loaders_xasset.load_etf_panel("adj_close", list(stockpanel.FACTOR_ETFS),
                                        end=str(pre.locked_end))
    inside = etf.reindex(days[days >= pd.Timestamp("2002-01-01")])
    if inside.isna().any().any():
        raise RuntimeError(f"a factor ETF lacks sessions: {inside.isna().sum().to_dict()}")
    rates = stockpanel.store.read_rates(stockpanel.store_root())
    if rates.index[-1] < pd.Timestamp(pre.locked_end) - pd.Timedelta(days=7):
        raise RuntimeError(f"T-bill rates end {rates.index[-1].date()}")
    stockpanel.load_corrections()
    stockpanel.load_volume_splits()
    factors = loaders_factors.french_us_factors("daily", "all")
    missing = set(pre.factors) - set(factors.columns)
    if missing:
        raise RuntimeError(f"French factors lack {sorted(missing)}")
    sets = {r.name: r for r in pre.replication}
    if set(sets) != set(replication.SETS):
        raise RuntimeError(f"replication sets differ: {sorted(sets)}")
    for name, files in replication.SETS.items():
        for file in files.values():
            tables = [loaders_factors.load_french(file, table) for table in replication.TABLES]
            for frame in tables:
                if set(replication.ME5_CELLS) - set(frame.columns):
                    raise RuntimeError(f"{file}: cells missing")
                if not frame.index.equals(tables[0].index):
                    raise RuntimeError(f"{file}: the tables cover different months")
            if replication.last_weekday(tables[0].index)[-1] < pd.Timestamp(sets[name].end):
                raise RuntimeError(f"{file}: ends before {sets[name].end}")


# ------------------------------------------------------------------------- the locked period
def locked_statistics(run: dict, pre, folder: Path) -> dict:
    days = run["paths"]["grid_average"]["daily"].index
    factors = evaluate.french_factors(days, pre.factors)
    numbers = evaluate.statistics(run, pre, kind="locked", factors=factors)
    evaluate.write_stats(folder, numbers)
    return numbers


def read_locked(pre, frozen_hash: str, reader: str) -> dict:
    folder = evaluate.results_root() / "locked"
    panel = guard.locked_panel(evaluate.CANDIDATE, frozen_hash, stockpanel.fetch, reader)
    meta = {"prereg_sha256": pre.sha256, "period": "locked",
            "eval_start": str(panel.eval_start.date()), "eval_end": str(panel.eval_end.date()),
            "team": reader}
    run = evaluate.run_period(panel, pre, team=reader,
                              keep=lambda out: evaluate.save(out, folder, meta))
    return locked_statistics(run, pre, folder)


# ------------------------------------------------------------------------- replication
def month_statistics(daily: pd.DataFrame) -> dict:
    """A monthly series of excess returns net of cost."""
    x = daily["excess"]
    return {
        "first": str(x.index[0].date()), "last": str(x.index[-1].date()), "n_months": len(x),
        "mean_ann": float(x.mean() * PPY_MONTHS),
        "mean_is_positive": bool(x.mean() > 0),
        "vol_ann": float(x.std(ddof=1) * np.sqrt(PPY_MONTHS)),
        "sharpe": stats.sharpe(x, PPY_MONTHS)["sharpe"],
        "bootstrap": stats.bootstrap_sharpe(x, n_boot=evaluate.N_BOOT, seed=0, ppy=PPY_MONTHS),
        "newey_west": stats.mean_t(x, ppy=PPY_MONTHS),
        "drawdown": stats.drawdown(x, PPY_MONTHS),
        "years": stats.year_table(x, ppy=PPY_MONTHS),
    }


def shown_only(panel, info: engine.RunInfo) -> pd.DataFrame | None:
    """The months before the evaluation window (non-US: before 2010), net of the same cost.
    Shown, not evidence; it gets its registry row like every number looked at."""
    series = panel.extra["series"][replication.SERIES]
    early = series[series.index < panel.eval_start]
    if len(early) < 24:
        return None
    net = early - replication.COST_YEAR / PPY_MONTHS
    engine.register_run(info, panel.dataset, net.index, net.to_numpy(), PPY_MONTHS,
                        "months before the evaluation window: shown only")
    return pd.DataFrame({"net": net, "excess": net, "rf": 0.0}).rename_axis("date")


def read_replication(pre, frozen_hash: str, name: str, reader: str) -> dict:
    folder = evaluate.results_root() / "replication" / name
    folder.mkdir(parents=True, exist_ok=True)
    panel = guard.replication_panel(evaluate.CANDIDATE, frozen_hash, name,
                                    replication.fetch(name), reader)
    info = evaluate.run_info(f"replication_{name}", "replication", {}, team=reader)
    result = replication.run(panel, info, "Ken French 25 size x momentum portfolios, built by "
                                          "replication.py, 1% a year cost")
    result.daily.rename_axis("date").to_parquet(folder / "monthly.parquet")
    panel.extra["series"].rename_axis("date").to_parquet(folder / "series_before_cost.parquet")
    numbers = {"set": name, "evaluated": month_statistics(result.daily)}
    early = shown_only(panel, evaluate.run_info(f"replication_{name}_before", "replication", {},
                                                team=reader))
    if early is not None:
        numbers["shown_only"] = month_statistics(early)
    evaluate.write_stats(folder, numbers)
    return numbers


# ------------------------------------------------------------------------- main
def refuse_developer(reader: str) -> None:
    """The guard compares the reader with the team named in the pre-registration ("1C proposal"),
    which is not the team that developed the code. So the developer is refused here."""
    def plain(x):
        return "".join(c for c in x.casefold() if c.isalnum()).removeprefix("team")

    if plain(reader) == plain(evaluate.TEAM):
        raise SystemExit(f"team {evaluate.TEAM} developed this rule and does not read its "
                         "locked data")


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--reader", help="team that reads (not the developer's)")
    parser.add_argument("--hash", help="sha256 of the frozen pre-registration")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--stats-only", action="store_true")
    args = parser.parse_args(argv)
    pre, _ = prereg.require_frozen(evaluate.CANDIDATE)
    if args.stats_only:
        folder = evaluate.results_root() / "locked"
        locked_statistics(evaluate.load(folder), pre, folder)
        return
    check_inputs(pre)
    print("inputs checked")
    if args.check_only:
        return
    if not args.reader or not args.hash:
        parser.error("--reader and --hash are needed for the read")
    refuse_developer(args.reader)
    failures = []
    reads = [("locked", lambda: read_locked(pre, args.hash, args.reader))]
    reads += [(name, lambda name=name: read_replication(pre, args.hash, name, args.reader))
              for name in replication.SETS]
    for label, read in reads:  # one failed read must not stop the others
        try:
            numbers = read()
        except Exception as exc:  # reported at the end
            failures.append(f"{label}: {type(exc).__name__}: {exc}")
            continue
        head = numbers.get("evaluated") or numbers["paths"]["grid_average"]
        beside = numbers.get("paths", {}).get("adjvol_grid_average")
        print(f"{label}: sharpe {head['sharpe']:.2f}"
              + (f" (adjusted volume {beside['sharpe']:.2f})" if beside else ""))
    if failures:
        raise RuntimeError("; ".join(failures))


if __name__ == "__main__":
    main()
