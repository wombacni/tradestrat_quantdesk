"""Held weights of the sleeve for ``multi_premium`` (clarification C15). No statistic, no registry
row: the frozen signal and the bench's own day loop, weights and daily net returns only.

``panel`` needs ``prices`` with the 49 funds and MUB (adjusted close WITH the overlay of C3, see
``data.overlay``), ``rf``, ``extra["close_raw"]`` and ``extra["volume"]``; other instruments are
ignored. ``held[t]`` are the weights at the START of day t (drifted, after the fill at the close of
t-1), as fractions of the NAV of the cell.
"""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd
from bench import engine, prereg, validate

from . import rule, runner


def held_weights(panel) -> dict:
    """``{"cells": {combo_key: weights}, "average": weights, "net": date x (cells, average)}`` from
    the sleeve's ``dev_start`` to the last day of ``panel``. Check ``net`` against the saved paths
    (data/store/nl_results/muni_cef_january/{dev,locked}_daily.csv, columns path and net; the
    average is ``grid_average``) to 1e-9."""
    pre = prereg.load(runner.CANDIDATE)
    names = [*pre.universe, rule.RULE["hedge_symbol"]]
    view = SimpleNamespace(prices=panel.prices[names], extra={
        k: panel.extra[k][names] for k in ("close_raw", "volume")})
    cells = validate.grid_cells(pre.grid)
    keys = [engine.combo_key(c) for c in cells]
    frames = [rule.signal(view, **c) for c in cells]
    days = view.prices.index
    days, names, cols, held, _, _ = engine.simulate_cells(
        view.prices, panel.rf.to_numpy(float), frames, runner.costs_of(pre), cash=pre.cash,
        lag=pre.lag, missing="hold", delisting=runner.DELISTING,
        start=int(days.searchsorted(pd.Timestamp(pre.dev_start))), end=len(days) - 1, ppy=252)
    net = pd.DataFrame((1 + cols["pre"]) * (1 - cols["cost"]) - 1, index=days, columns=keys)
    net["average"] = net[keys].mean(axis=1)
    out = {k: pd.DataFrame(held[:, i], index=days, columns=names) for i, k in enumerate(keys)}
    return {"cells": out, "average": sum(out.values()) / len(out), "net": net}
