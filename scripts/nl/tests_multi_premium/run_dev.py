"""Development run of multi_premium (launcher step C). Also the runs and files of run_locked.py.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_multi_premium/run_dev.py [--passed a,b]
    QUANTDESK_STORE=<store> <python> scripts/nl/tests_multi_premium/run_dev.py --stats-only

Order: the adapters against the sleeves' saved paths (gaps only); guard.dev_panel; the look-ahead
probe of the four cells, before any performance; the grid (H1) with the true double cost; the
extras (hypothesis "extra", each a registered run). Every run is saved as soon as it exists in
``<store>/nl_results/multi_premium/dev/``; the statistics are computed from those files only, so
``--stats-only`` repeats them without a run.

``--passed``: the sleeves of the "passed only" line. Empty (the default, and the state after the
sleeve tests: none reached Tier A or B) means T-bills alone, beside it the line with K1 as core.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if sys.path and Path(sys.path[0]).resolve() == HERE:
    sys.path.pop(0)  # or this folder's modules would shadow other names
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "nl"), str(ROOT / "scripts" / "nl" / "data")]

import loaders_factors  # noqa: E402
import loaders_xasset as xa  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, probes, series, shares, validate  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_multi_premium import (  # noqa: E402
    CANDIDATE,
    HYPOTHESIS,
    PARAMS,
    TEAM,
    adapters,
    books,
    checks,
    inputs,
    report,
    rule,
    saved,
    variants,
)
from tests_multi_premium.double_cost import with_true_double_cost  # noqa: E402

EXTRA_HYPOTHESIS = "extra"
UNCAPPED = 1e9
FACTOR_NAMES = ("mkt_rf", "smb", "hml", "mom", "rmw", "cma", "hyg_ief")


def load_factors(end) -> pd.DataFrame:
    """Daily factor returns up to ``end``: French market, size, value, momentum, profitability and
    investment, and high yield minus intermediate Treasuries (HYG minus IEF)."""
    french = pd.concat([loaders_factors.french_us_factors("daily", m) for m in ("ff5", "mom")],
                       axis=1)
    bonds = xa.load_etf_panel("adj_close", ["HYG", "IEF"], end=str(pd.Timestamp(end).date()))
    moves = bonds.pct_change(fill_method=None)
    french["hyg_ief"] = moves["HYG"] - moves["IEF"]
    french.index = pd.DatetimeIndex(french.index)
    return french.sort_index().loc[: pd.Timestamp(end), list(FACTOR_NAMES)].dropna()


def info_of(panel, run: str, note: str = "") -> engine.RunInfo:
    """The registry line. "grid" is the hypothesis itself; every other run is an extra. A locked
    panel wants the frozen grid in the parameters of anything that is not one of its cells."""
    locked = panel.kind == "locked"
    if run == "grid":
        return engine.RunInfo(TEAM, CANDIDATE, HYPOTHESIS, "locked" if locked else "dev", {}, note)
    params = {"extra": run}
    if locked:
        params["grid"] = dict(prereg.load(CANDIDATE).grid)
    return engine.RunInfo(TEAM, CANDIDATE, EXTRA_HYPOTHESIS, "locked" if locked else "robustness",
                          params, note)


def _long(parts: dict[str, pd.DataFrame]) -> pd.DataFrame:
    """``{cell: frame on dates}`` as one table with the columns date and cell."""
    out = pd.concat([frame.rename_axis("date").reset_index().assign(cell=cell)
                     for cell, frame in parts.items()], ignore_index=True)
    return out[["date", "cell", *[c for c in out.columns if c not in ("date", "cell")]]]


class Book:
    """The runs on one panel, each written to ``folder`` as soon as it exists."""

    def __init__(self, panel, folder: Path, say: Callable = print):
        self.panel, self.folder, self.say = panel, Path(folder), say
        self.folder.mkdir(parents=True, exist_ok=True)
        self.pre = prereg.load(CANDIDATE)
        self.costs = engine.Costs(**self.pre.costs)
        self.delisting = inputs.delisting_of(panel)
        self.options = {"cash": self.pre.cash, "lag": self.pre.lag, "missing": PARAMS["missing"],
                        "delisting": self.delisting or None}

    # saving ----------------------------------------------------------------------------------
    def write(self, name: str, frame: pd.DataFrame) -> None:
        frame.to_parquet(self.folder / f"{name}.parquet", index=False)

    def daily(self, run: str, parts: dict[str, pd.DataFrame]) -> None:
        self.write(f"daily_{run}", _long(parts))
        self.say(f"saved {run}")

    def _held(self, run: str, parts: dict[str, pd.DataFrame]) -> None:
        used = sorted({c for frame in parts.values() for c in frame.columns[(frame != 0).any()]})
        self.write(f"held_{run}",
                   _long({k: v.reindex(columns=used, fill_value=0.0) for k, v in parts.items()}))

    # runs ------------------------------------------------------------------------------------
    def grid(self, run: str, signal: Callable) -> engine.GridResult:
        """The four cells of ``signal``, with K4's cost doubled in the 2x path as well."""
        grid = engine.run_grid(self.panel, signal, self.pre.grid, self.costs,
                               info=info_of(self.panel, run), **self.options)
        grid = with_true_double_cost(self.panel, grid, signal)
        keys = [engine.combo_key(c) for c in grid.cells]
        self.daily(run, {**{k: r.daily for k, r in zip(keys, grid.results, strict=True)},
                         report.AVERAGE: grid.average.daily})
        held = {report.AVERAGE: grid.average.held}
        if run == "grid":
            held |= {k: r.held for k, r in zip(keys, grid.results, strict=True)}
        self._held(run, held)
        rows = {k: signal(self.panel, **c) for k, c in zip(keys, grid.cells, strict=True)}
        used = sorted({c for f in rows.values() for c in f.columns[(f != 0).any()]})
        self.write(f"orders_{run}",
                   _long({k: f.reindex(columns=used, fill_value=0.0) for k, f in rows.items()}))
        return grid

    def single(self, run: str, weights: pd.DataFrame, costs: engine.Costs) -> None:
        result = engine.run_weights(self.panel, weights, costs, info=info_of(self.panel, run),
                                    **self.options)
        self.daily(run, {report.AVERAGE: result.daily})

    def k1_alone(self) -> None:
        """K1 is its frozen grid average: its own returns and double cost, no book costs. The
        line has no positions of the book, so exposure and turnover are not reported."""
        own = books.sleeve_alone(self.panel, PARAMS["remainder"])
        out = series.run_series(
            self.panel, own["net"], info=info_of(self.panel, "k1_alone"), lag=1,
            cash=self.pre.cash, basis="total", note="rb_core's frozen grid average")
        daily = out.daily.copy()
        daily["net_2x"], daily["excess_2x"] = own["net_2x"], own["excess_2x"]
        self.daily("k1_alone", {report.AVERAGE: daily})

    def shares(self, roster: rule.Roster, run: str) -> None:
        """The sleeve shares of both volatility windows: in force after each close (from the
        close before the first reported day), the target of every decision and the targets that
        reset."""
        tables = []
        for vol in PARAMS["vol_windows"]:
            path = rule.shares_of(self.panel, roster, vol)
            first = max(path.after.index.searchsorted(self.panel.eval_start) - 1, 0)
            for kind, frame in (("after", path.after.iloc[first:]), ("target", path.targets),
                                ("reset", path.resets)):
                tables.append(frame.rename_axis("date").reset_index().assign(vol=vol, kind=kind))
        self.write(f"shares_{run}", pd.concat(tables, ignore_index=True))

    def cap(self, roster: rule.Roster, cells: list[dict]) -> dict:
        """Per cell: the order rows, and on how many of them the gross cap scales the overlays."""
        out = {}
        for cell in cells:
            held = rule.book_rows(self.panel, roster, cell["vol"], cell["overlays"])
            free = rule.book_rows(self.panel, roster, cell["vol"], cell["overlays"],
                                  max_gross=UNCAPPED)
            bound = (held - free).abs().max(axis=1) > 1e-12
            out[engine.combo_key(cell)] = {"order_rows": int(len(held)),
                                           "cap_bound": int(bound.sum())}
        return out

    def whole_shares(self, run: str, roster: rule.Roster, *, fractional: bool = False) -> float:
        """Criterion 8: the average book of the cells in one account of whole shares (crypto in
        fractions; with ``fractional`` every instrument). Returns the orders a month."""
        cells = validate.grid_cells(self.pre.grid)
        signal = variants.signal_of(roster)
        rows = [signal(self.panel, **cell) for cell in cells]
        book = books.average_book(self.panel, rows, self.costs)
        close, dividends, splits = books.whole_share_inputs(
            self.panel, list(self.panel.prices.columns) if fractional else None)
        out = shares.run_shares(
            close, book, self.costs, rf=self.panel.rf, cash=self.pre.cash,
            capital=float(PARAMS["whole_shares"]["capital"]), lag=self.pre.lag,
            dividends=dividends, splits=splits, missing=PARAMS["missing"],
            delisting=self.delisting or None, panel=self.panel, info=info_of(self.panel, run))
        self.daily(run, {report.AVERAGE: out.daily, "fractional_account": out.fractional})
        units = out.shares.loc[:, (out.shares != 0).any()]
        self.write(f"units_{run}", units.rename_axis("date").reset_index())
        self.write(f"orders_{run}", book.loc[:, (book != 0).any()].rename_axis("date")
                   .reset_index())
        return books.orders_per_month(out.shares, close, splits)


def execute(panel, folder: Path, *, factors: Callable[[], pd.DataFrame],
            passed: set[str] = frozenset(), say: Callable = print, note: dict | None = None,
            probe_first: bool = True, whole: bool = True) -> dict:
    """Probe, runs and files on a panel of the guard. ``factors``: loads the factor returns, after
    the runs. ``note``: kept in ``meta.json``. ``probe_first`` and ``whole`` are off in the locked
    run: the probe belongs to development, and prices as traded exist for it only."""
    book = Book(panel, folder, say)
    cells = validate.grid_cells(book.pre.grid) if probe_first else []
    probe = []
    for cell in cells:
        found = probes.lookahead(rule.signal, panel, cell)
        probe.append({"cell": cell, "ok": bool(found.ok), "message": found.message()})
        if not found.ok:
            raise SystemExit(f"look-ahead probe failed for {cell}, nothing was run:\n"
                             + found.message())
    say("probe passed" if probe else "no probe in this run")
    everything = rule.all_in()
    days = panel.prices.index[panel.prices.index >= panel.eval_start]
    total = panel.prices[PARAMS["benchmarks"]["spy"]].pct_change(fill_method=None)
    book.write("bench", pd.DataFrame({"date": days, "spy": total.loc[days].to_numpy(),
                                      "rf": panel.rf.loc[days].to_numpy()}))
    book.write("sleeves", panel.extra["net"].rename_axis("date").reset_index())
    book.shares(everything, "grid")

    grid = book.grid("grid", rule.signal)
    head = validate.headline(book.pre, grid)
    meta = {"kind": panel.kind, "dataset": head.dataset, "eval_start": str(days[0].date()),
            "eval_end": str(days[-1].date()), "settings": head.settings,
            "cells": [dict(c) for c in grid.cells], "probe": probe, "passed": sorted(passed),
            "cap": book.cap(everything, grid.cells), **(note or {})}

    def write_meta():
        (book.folder / "meta.json").write_text(json.dumps(json_safe(meta), indent=1) + "\n")

    write_meta()
    book.single("sixty_forty", books.sixty_forty(panel), book.costs)
    book.single("spy", books.spy_alone(panel),
                engine.Costs({"*": 0.0}, 0.0, book.pre.costs["financing_spread"]))
    book.k1_alone()
    out = variants.k4_share_cost(panel, grid, everything, info=info_of(panel, "k4_share_cost"))
    book.daily("k4_share_cost", {report.AVERAGE: out.average.daily})

    rosters = {**variants.leave_one_out(), "without_gold": variants.without_gold(),
               "passed_only": variants.passed_only(set(passed)),
               "passed_only_core": variants.passed_only(set(passed), core_anyway=True)}
    for name, roster in rosters.items():
        book.grid(name, variants.signal_of(roster))
        book.shares(roster, name)

    if whole:
        small = variants.replaced("mom_div", "mom_div_n30")
        meta["orders_per_month"] = {
            "whole": book.whole_shares("shares_whole", everything),
            "whole_n30": book.whole_shares("shares_whole_n30", small),
            "fractional": book.whole_shares("shares_fractional", everything, fractional=True)}
    try:  # data of another source, needed for one regression only: the runs above stand
        book.write("factors", factors().rename_axis("date").reset_index())
    except Exception as exc:
        meta["factors_error"] = f"{type(exc).__name__}: {exc}"
        say(f"no factor returns: {meta['factors_error']}")
    write_meta()
    return meta


def complete(panel, folder: Path, *, factors: Callable, say: Callable = print) -> None:
    """The last steps of :func:`execute` for a run that stopped in the order count of fractional
    shares: that one extra, the factor returns and ``meta.json``. Nothing saved is run again."""
    book, everything = Book(panel, folder, say), rule.all_in()
    path = book.folder / "meta.json"
    meta = json.loads(path.read_text())
    if "orders_per_month" in meta:
        raise SystemExit("the run is complete")
    counts = {}
    for key, run in (("whole", "shares_whole"), ("whole_n30", "shares_whole_n30")):
        units = pd.read_parquet(book.folder / f"units_{run}.parquet").set_index("date")
        close, _, splits = books.whole_share_inputs(panel)
        counts[key] = books.orders_per_month(units, close, splits)
    counts["fractional"] = book.whole_shares("shares_fractional", everything, fractional=True)
    meta["orders_per_month"] = counts
    book.write("factors", factors().rename_axis("date").reset_index())
    path.write_text(json.dumps(json_safe(meta), indent=1) + "\n")


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="development run of multi_premium")
    parser.add_argument("--passed", default="", help="comma separated sleeves of 'passed only'")
    parser.add_argument("--stats-only", action="store_true", help="from the saved files")
    parser.add_argument("--complete", action="store_true", help="only the steps after the "
                        "whole-share runs, for a run that stopped there")
    args = parser.parse_args(argv)
    folder = saved.store_results() / CANDIDATE / "dev"
    began = time.time()

    def say(text):
        print(f"[{time.time() - began:6.0f}s] {text}", flush=True)

    if not args.stats_only:
        passed = {p for p in args.passed.split(",") if p}
        variants.passed_only(passed)  # a wrong name stops here, before anything is run
        end = pd.Timestamp(prereg.load(CANDIDATE).dev_end)
        sleeves = adapters.Sleeves()
        panel = guard.dev_panel(CANDIDATE, inputs.fetch_of(sleeves.adapters(), sleeves.rf))
        gaps = {}
        for name in checks.SLEEVES:
            gaps[name], _ = saved.gaps(checks.our_net(sleeves, name, end),
                                       saved.net(name, "dev", end))
        if any(not g <= checks.TOL_NET for g in gaps.values()):
            raise SystemExit(f"a sleeve differs from its saved path, nothing was run: {gaps}")
        say("panel built, sleeves equal their saved paths")
        if args.complete:
            complete(panel, folder, factors=lambda: load_factors(end), say=say)
        else:
            execute(panel, folder, factors=lambda: load_factors(end), passed=passed, say=say,
                    note={"sleeve_gaps": gaps})
    report.stats_of(folder)
    say(f"statistics in {folder / 'stats.json'}")


if __name__ == "__main__":
    main()
