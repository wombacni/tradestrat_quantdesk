"""The double-cost path of the book.

The engine's net_2x doubles the trading cost of the book. K4's own trading cost sits inside the
level of its instrument, so the engine does not double it, while criterion 2 asks for the result
at double cost. Here the same orders run once more with that level chained from K4's net_2x, and
only net_2x and excess_2x are taken from that run. The configuration is unchanged: no registry row.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import replace

from bench import engine, series

from tests_multi_premium import PARAMS


def with_true_double_cost(panel, grid: engine.GridResult, signal: Callable,
                          sleeve: str | None = None,
                          instrument: str | None = None) -> engine.GridResult:
    """``grid`` (runs of ``signal`` on ``panel``) with K4's cost doubled in the 2x path too; all
    engine settings are those recorded in ``grid``."""
    sleeve = sleeve or PARAMS["crypto"]["sleeve"]
    instrument = instrument or PARAMS["crypto"]["instrument"]
    if instrument not in panel.prices:
        raise ValueError(f"the panel has no instrument {instrument!r}")
    used = grid.results[0].diagnostics["settings"]
    prices = panel.prices.copy()
    prices[instrument] = series.levels(panel.extra["net_2x"][sleeve])
    costs = engine.Costs(used["bps"], used["borrow_bps"], used["financing_spread"])
    start, end = engine.eval_window(prices.index, panel.eval_start, panel.eval_end)
    _, _, cols, _, _, _ = engine.simulate_cells(
        prices, panel.rf.to_numpy(float), [signal(panel, **cell) for cell in grid.cells], costs,
        cash=used["cash"], lag=used["lag"], missing=used["missing"], delisting=used["delisting"],
        start=start, end=end, ppy=panel.ppy)
    results = []
    for k, result in enumerate(grid.results):
        twice = engine.finish_columns({name: values[:, k] for name, values in cols.items()})
        daily = result.daily.copy()
        daily["net_2x"], daily["excess_2x"] = twice["net_2x"], twice["excess_2x"]
        results.append(replace(result, daily=daily))
    return engine.collect(grid.cells, results, grid.average.info)
