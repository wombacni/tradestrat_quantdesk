"""The books of one stage, run, saved and loaded.

    book                        cells                       registry
    rule                        each grid cell, "average"   hypothesis H1
    no_gold                     each grid cell, "average"   "extra", params book
    bench_60_40, bench_60_bills "single"                    "extra", params book
    stock                       "single": the stock leg bought and held, no costs, not registered

The average is equal sub-accounts, one per cell (the bench's definition). ``held`` are the weights
at the start of each day, ``orders`` the signal rows dated F-1. The stock book is a market's daily
return, not a result of the rule: it is stored apart, in the data store (never committed).

Two ways to run: :func:`weights_books` (``bench.engine``: development and locked period) and
:func:`mixed_books` (own mixed-cost simulation: replication sets). Files are written by
:func:`save`: ``<stage>_daily.parquet``, ``<stage>_weights.parquet``,
``<stage>_contributions.parquet`` and, in the data store, ``<stage>_stock_leg.parquet``.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from pathlib import Path

import common
import numpy as np
import pandas as pd
from bench import engine, registry, series, validate

from . import rule, simulate

TEAM = "T2"
CANDIDATE = "rb_core"
EXTRA_NOTE = "extra, no evidence"
DAILY = ("net", "net_2x", "gross", "excess", "excess_2x", "rf", "exposure", "turnover", "cost",
         "pre")
GRID_BOOKS = {"rule": rule.ASSET_SETS, "no_gold": rule.WITHOUT_GOLD}
BENCHMARKS = {"bench_60_40": rule.BENCH_60_40, "bench_60_bills": rule.BENCH_60_BILLS}
LAG = 1
SIZING = "before_cost"  # replication: contracts are sized as bench.futures sizes them


@dataclass
class BookPath:
    daily: pd.DataFrame
    held: pd.DataFrame
    orders: pd.DataFrame
    contributions: pd.Series


Books = dict[str, dict[str, BookPath]]


def results_dir() -> Path:
    """In the repository: statistics only."""
    return registry.research_dir() / "results" / CANDIDATE


def private_dir() -> Path:
    """In the main checkout's data store, never committed: daily series, weights and
    contributions of every stage."""
    return common.ext_root().parent / "nl_results" / CANDIDATE


def run_info(panel, book: str, *, purpose: str, note: str) -> engine.RunInfo:
    """What the registry gets. ``note``: who read, "" for development."""
    if book == "rule":
        return engine.RunInfo(TEAM, CANDIDATE, "H1", purpose, {}, note)
    params = {"book": book}
    if panel.grid:  # locked and replication data: only the frozen grid may run
        params["grid"] = dict(panel.grid)
    return engine.RunInfo(TEAM, CANDIDATE, "extra", purpose, params,
                          "; ".join(n for n in (EXTRA_NOTE, note) if n))


# ------------------------------------------------------------------------------ building
def _path(result: engine.Result, orders: pd.DataFrame) -> BookPath:
    return BookPath(result.daily[list(DAILY)], result.held, orders, result.contributions)


def _grid_paths(grid: engine.GridResult, orders: dict[str, pd.DataFrame]) -> dict[str, BookPath]:
    keys = [engine.combo_key(c) for c in grid.cells]
    first = orders[keys[0]].index
    if not all(orders[k].index.equals(first) for k in keys):
        raise ValueError("the cells order on different days")
    paths = {k: _path(r, orders[k]) for k, r in zip(keys, grid.results, strict=True)}
    paths["average"] = _path(grid.average, sum(orders[k] for k in keys) / len(keys))
    return paths


def stock_path(panel, universe: rule.Universe, days: pd.DatetimeIndex) -> BookPath:
    """The stock leg bought and held over the reported days: total return and excess."""
    levels = panel.prices[universe.stock]
    total = levels.pct_change(fill_method=None).loc[days]
    rf = panel.rf.loc[days]
    zero = pd.Series(0.0, index=days)
    daily = pd.DataFrame({"net": total, "net_2x": total, "gross": total, "excess": total - rf,
                          "excess_2x": total - rf, "rf": rf, "exposure": 1.0, "turnover": zero,
                          "cost": zero, "pre": total})[list(DAILY)]
    if not np.isfinite(daily.to_numpy()).all():
        raise ValueError("the stock leg has gaps in the reported days")
    empty = pd.DataFrame(columns=[universe.stock], dtype=float, index=days[:0])
    return BookPath(daily, empty, empty, pd.Series(dtype=float))


def weights_books(panel, universe: rule.Universe, first_fill, pre, *, purpose: str,
                  note: str) -> tuple[Books, engine.GridResult]:
    """All books through ``bench.engine`` (lag 1, the pre-registration's costs and cash).
    Returns them and the rule's grid."""
    costs = engine.Costs(**pre.costs)
    books: Books = {}
    grids = {}
    for book, asset_sets in GRID_BOOKS.items():
        signal = rule.risk_signal(universe, first_fill, asset_sets)
        grids[book] = engine.run_grid(
            panel, signal, pre.grid, costs, cash=pre.cash, lag=LAG,
            info=run_info(panel, book, purpose=purpose, note=note))
        orders = {engine.combo_key(c): signal(panel, **c) for c in grids[book].cells}
        books[book] = _grid_paths(grids[book], orders)
    for book, weights in BENCHMARKS.items():
        rows = rule.fixed_signal(universe, first_fill, weights)(panel)
        result = engine.run_weights(panel, rows, costs, cash=pre.cash, lag=LAG,
                                    info=run_info(panel, book, purpose=purpose, note=note))
        books[book] = {"single": _path(result, rows)}
    days = books["rule"]["average"].daily.index
    books["stock"] = {"single": stock_path(panel, universe, days)}
    return books, grids["rule"]


# ------------------------------------------------------------------- replication (own sim)
def _simulated(panel, rows: pd.DataFrame, cash: str, info) -> engine.Result:
    book = simulate.simulate(panel.prices, rows, panel.extra, rf=panel.rf, cash=cash, lag=LAG,
                             start=panel.eval_start, end=panel.eval_end, sizing=SIZING)
    return simulate.engine_result(book, info=info, dataset=panel.dataset, ppy=panel.ppy, lag=LAG,
                                  cash=cash, kind=panel.kind, sizing=SIZING)


def _series_args(results: dict[str, engine.Result], column: str) -> pd.DataFrame:
    return pd.DataFrame({k: r.daily[column] for k, r in results.items()})


def _register(panel, results: dict[str, engine.Result], cells: list[dict] | None, info,
              cash: str) -> None:
    """Registry rows through ``bench.series``, checked to be the simulated returns."""
    note = "rb_core: own mixed-cost simulation, tests_rb_core/simulate.py"
    excess = {k: r.daily["pre"] - r.daily["rf"] for k, r in results.items()}
    if cells is None:
        (key, result), = results.items()
        kept = series.run_series(
            panel, excess[key], cost=result.daily["cost"], exposure=result.daily["exposure"],
            info=info, lag=LAG, cash=cash, basis="excess", note=note)
        nets = {key: kept.daily["net"]}
    else:
        grid = series.run_series_grid(
            panel, pd.DataFrame(excess), cost=_series_args(results, "cost"),
            exposure=_series_args(results, "exposure"), info=info, lag=LAG, cash=cash,
            basis="excess", note=note)
        nets = {key: grid.net[key] for key in results}
    for key, net in nets.items():
        if not np.allclose(net, results[key].daily["net"], rtol=0, atol=1e-14):
            raise RuntimeError(f"the registered returns of {key} differ from the simulated ones")


def _events(results: dict[str, engine.Result]) -> dict:
    """Rolls, skipped orders and unfilled orders by cell."""
    return {key: {name: r.diagnostics[name] for name in ("rolls", "skipped_orders", "unfilled")}
            for key, r in results.items()}


def mixed_books(panel, universe: rule.Universe, first_fill, grid: Mapping[str, list], *,
                cash: str, purpose: str, note: str) -> tuple[Books, dict]:
    """All books of a replication set through :mod:`simulate`. Returns them and the events
    (rolls, skipped orders, unlinked rolls)."""
    cells = validate.grid_cells(dict(grid))
    books: Books = {}
    events: dict = {"books": {}}
    for book, asset_sets in GRID_BOOKS.items():
        signal = rule.risk_signal(universe, first_fill, asset_sets)
        info = run_info(panel, book, purpose=purpose, note=note)
        orders = {engine.combo_key(c): signal(panel, **c) for c in cells}
        results = {k: _simulated(panel, rows, cash, info) for k, rows in orders.items()}
        _register(panel, results, cells, info, cash)
        collected = engine.collect(cells, [results[engine.combo_key(c)] for c in cells], info)
        books[book] = _grid_paths(collected, orders)
        events["books"][book] = _events(results)
    for book, weights in BENCHMARKS.items():
        rows = rule.fixed_signal(universe, first_fill, weights)(panel)
        info = run_info(panel, book, purpose=purpose, note=note)
        result = _simulated(panel, rows, cash, info)
        _register(panel, {"single": result}, None, info, cash)
        books[book] = {"single": _path(result, rows)}
        events["books"][book] = _events({"single": result})
    days = books["rule"]["average"].daily.index
    books["stock"] = {"single": stock_path(panel, universe, days)}
    unlinked = panel.extra["unlinked"].loc[days[0]:days[-1]]
    events["unlinked_rolls"] = {leg: [engine.day_text(d) for d in unlinked.index[unlinked[leg]]]
                                for leg in unlinked.columns}
    return books, events


# ---------------------------------------------------------------------------- files
def _files(folder: Path, stage: str, market_dir: Path) -> dict[str, Path]:
    files = {name: folder / f"{stage}_{name}.parquet"
             for name in ("daily", "weights", "contributions")}
    return {**files, "stock_leg": market_dir / f"{stage}_stock_leg.parquet"}


def exists(folder: Path, stage: str, market_dir: Path) -> bool:
    """Any file of the stage is there."""
    return any(p.exists() for p in _files(folder, stage, market_dir).values())


def complete(folder: Path, stage: str, market_dir: Path) -> bool:
    return all(p.exists() for p in _files(folder, stage, market_dir).values())


def _dated(daily: pd.DataFrame, book: str, cell: str) -> pd.DataFrame:
    return daily.rename_axis("date").reset_index().assign(book=book, cell=cell)


def _write(parts: list[pd.DataFrame], lead: list[str], path: Path) -> None:
    table = pd.concat(parts, ignore_index=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    table[[*lead, *[c for c in table.columns if c not in lead]]].to_parquet(path, index=False)


def save(books: Books, folder: Path, stage: str, market_dir: Path) -> None:
    daily, weights, contributions = [], [], []
    for book, paths in books.items():
        if book == "stock":
            continue
        for cell, path in paths.items():
            tag = {"book": book, "cell": cell}
            daily.append(_dated(path.daily, book, cell))
            for kind, frame in (("held", path.held), ("order", path.orders)):
                weights.append(frame.rename_axis("date").reset_index().assign(**tag, kind=kind))
            contributions.append(pd.DataFrame(
                {**tag, "instrument": path.contributions.index,
                 "contribution": path.contributions.to_numpy()}))
    files = _files(folder, stage, market_dir)
    first = ["date", "book", "cell"]
    _write([_dated(books["stock"]["single"].daily, "stock", "single")], first, files["stock_leg"])
    _write(daily, first, files["daily"])
    _write(weights, [*first, "kind"], files["weights"])
    _write(contributions, ["book", "cell", "instrument"], files["contributions"])


def _one(table: pd.DataFrame) -> pd.DataFrame:
    return table.drop(columns=["book", "cell"]).set_index("date").rename_axis(None)


def load(folder: Path, stage: str, market_dir: Path) -> Books:
    files = _files(folder, stage, market_dir)
    daily = pd.read_parquet(files["daily"])
    weights = pd.read_parquet(files["weights"])
    contributions = pd.read_parquet(files["contributions"])
    books: Books = {}
    for (book, cell), part in daily.groupby(["book", "cell"], sort=False):
        held = weights[(weights.book == book) & (weights.cell == cell)]
        frames = {kind: _one(held[held.kind == kind]).drop(columns="kind").dropna(axis=1, how="all")
                  for kind in ("held", "order")}
        mine = contributions[(contributions.book == book) & (contributions.cell == cell)]
        books.setdefault(book, {})[cell] = BookPath(
            _one(part), frames["held"], frames["order"],
            pd.Series(mine.contribution.to_numpy(), index=mine.instrument.to_numpy()))
    stock = _one(pd.read_parquet(files["stock_leg"]))
    empty = pd.DataFrame(index=stock.index[:0])
    books["stock"] = {"single": BookPath(stock, empty, empty, pd.Series(dtype=float))}
    return books
