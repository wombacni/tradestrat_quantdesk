"""The one read of the locked period of tsy_eom, with the frozen grid. For the READER.

    <python> scripts/nl/tests_tsy_eom/run_locked.py <frozen hash> <reader>

Before the guard is called (it counts the read before it loads), the loader is rehearsed on the
development period and the output folder is tried. Falsifier 2 is printed: the mean over the
months of the compounded excess return of the grid average over the union of the windows
(tau-5 .. tau, buy and sale costs included), net; falsified if it is zero or negative.
"""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

if __package__ in (None, ""):
    _NL = Path(__file__).resolve().parents[1]
    sys.path[:0] = [str(_NL), str(_NL.parents[1])]

from bench import engine, guard, prereg, stats, validate

from tests_tsy_eom import CANDIDATE, HYPOTHESIS, analysis, data, outputs, rule


def rehearse(pre, fetch: Callable) -> None:
    """Load the development period and build every cell's rows: no return is computed."""
    panel = guard.dev_panel(pre.id, fetch)
    for cell in validate.grid_cells(pre.grid):
        rule.signal(panel, **cell)


def run_locked(frozen_hash: str, reader: str, *, fetch: Callable | None = None,
               out_dir: Path | None = None) -> dict:
    pre, _ = prereg.require_frozen(CANDIDATE)
    if frozen_hash != pre.sha256:
        raise ValueError("frozen_hash is not the hash of the frozen pre-registration")
    out = outputs.prepare(out_dir)
    fetch = data.etf_fetch() if fetch is None else fetch
    rehearse(pre, fetch)

    panel = guard.locked_panel(CANDIDATE, frozen_hash, fetch, reader)

    info = engine.RunInfo(team=reader, candidate=CANDIDATE, hypothesis_id=HYPOTHESIS,
                          purpose="locked", params={})
    grid = engine.run_grid(panel, rule.signal, pre.grid, engine.Costs(**pre.costs),
                           cash=pre.cash, info=info)
    head = validate.headline(pre, grid)
    days, k_max = panel.prices.index, max(pre.grid["k"])
    excess = head.daily["excess"]
    windows = analysis.window_stats(excess, days, k_max)
    cells = {engine.combo_key(c): r.daily["excess"]
             for c, r in zip(grid.cells, grid.results, strict=True)}
    window_frame = analysis.window_frame(
        excess.to_frame("grid_average").join(grid.excess[list(cells)]), days, k_max)
    summary = {
        "candidate": CANDIDATE, "period": "locked", "reader": reader, "frozen_hash": frozen_hash,
        "code": outputs.code_state(), "settings": head.settings, "dataset": head.dataset,
        "falsifier_2": {
            "text": "mean window return in excess of the T-bill, net, of the grid average: zero or "
                    "negative falsifies", "mean_window_return": windows["mean"],
            "t_plain": windows["t"], "n_windows": windows["n_windows"],
            "share_positive": windows["share_positive"],
            "falsified": bool(not windows["mean"] > 0)},
        "headline": analysis.path_summary(head.daily),
        "cells": {key: analysis.path_summary(grid.results[i].daily)
                  for i, key in enumerate(cells)},
        "windows": windows,
        "etf_window_test_information": analysis.etf_window_test(
            panel.prices, head.daily.index[0], head.daily.index[-1], pre.grid["k"]),
        "year_table": stats.year_table(excess, head.daily["rf"]),
    }
    outputs.write_json(out / "locked.json", summary)
    outputs.write_csv(out / "locked_daily.csv", head.daily)
    outputs.write_csv(out / "locked_monthly.csv", analysis.monthly_table(head.daily))
    outputs.write_csv(out / "locked_windows.csv", window_frame)
    return summary


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description="One read of the locked period of tsy_eom.")
    parser.add_argument("frozen_hash")
    parser.add_argument("reader")
    args = parser.parse_args(argv)
    summary = run_locked(args.frozen_hash, args.reader)
    two, head = summary["falsifier_2"], summary["headline"]
    print(f"locked {head['first']} to {head['last']}: Sharpe {head['sharpe']:.2f} "
          f"({head['lo']:.2f} to {head['hi']:.2f}), double cost {head['sharpe_double_cost']:.2f}")
    print(f"falsifier 2: mean window return net of T-bill {two['mean_window_return']:.5f} over "
          f"{two['n_windows']} months (t {two['t_plain']:.2f}): "
          + ("FALSIFIED" if two["falsified"] else "not met"))


if __name__ == "__main__":
    main()
