"""Held weights of the sleeve for ``multi_premium`` (clarification C15). No statistic, no registry
row: the frozen signal and the bench's own day loop, weights and daily net returns only.

``panel`` needs ``prices`` with IEF and TLT (total-return levels), ``rf`` and ``extra["spy"]`` (SPY
level on every session); other instruments are ignored. ``held[t]`` are the weights at the START of
day t (drifted, after the fill at the close of t-1), as fractions of the NAV of the cell.
"""

from __future__ import annotations

from types import SimpleNamespace

import pandas as pd
from bench import engine, prereg, validate

from tests_tsy_eom import CANDIDATE, data, rule


def held_weights(panel) -> dict:
    """``{"cells": {combo_key: weights}, "average": weights, "net": date x (cells, average)}`` from
    the sleeve's ``dev_start`` to the last day of ``panel``. Check ``net["average"]`` against the
    saved paths (data/store/nl_results/tsy_eom/{dev,locked}_daily.csv, column net) to 1e-9."""
    pre = prereg.load(CANDIDATE)
    view = SimpleNamespace(prices=panel.prices[data.ETFS], extra={"spy": panel.extra["spy"]})
    cells = validate.grid_cells(pre.grid)
    keys = [engine.combo_key(c) for c in cells]
    frames = [rule.signal(view, **c) for c in cells]
    costs = engine.Costs(**{**pre.costs, "financing_spread": engine.FINANCING_FLOOR})
    days = view.prices.index
    days, names, cols, held, _, _ = engine.simulate_cells(
        view.prices, panel.rf.to_numpy(float), frames, costs, cash=pre.cash, lag=1,
        missing="error", delisting=None, start=int(days.searchsorted(pd.Timestamp(pre.dev_start))),
        end=len(days) - 1, ppy=252)
    net = pd.DataFrame((1 + cols["pre"]) * (1 - cols["cost"]) - 1, index=days, columns=keys)
    net["average"] = net[keys].mean(axis=1)
    out = {k: pd.DataFrame(held[:, i], index=days, columns=names) for i, k in enumerate(keys)}
    return {"cells": out, "average": sum(out.values()) / len(out), "net": net}
