"""Held weights of the sleeve ``mom_div`` for ``multi_premium`` (clarification C15): the deciding
version (traded dollar volume, a missing residual at the median), the six frozen cells and their
average. No statistic, no registry row: the frozen signal and the bench's own day loop, weights
and daily net returns only.

Import as ``from tests_mom_div import held`` with ``scripts/nl`` on the path. The module puts no
plain module name of this candidate on the path (``books``, ``evaluate``, ``replication`` of other
candidates stay theirs).

``panel`` must hold what ``tests_mom_div.stockpanel.fetch`` returns, from the first session of the
guard's panel (2000) on, so that the lists have run since the first fill of January 2004:

* ``prices``: adjusted closes, sessions x store tickers (NaN after a delisting),
* ``rf``: the T-bill return of each session (credited on cash),
* ``extra["member"]``: 1 where the ticker is an index member that day,
* ``extra["close_raw"]``: the as-traded close (price filter),
* ``extra["dollar_volume_traded"]``: close_raw x split-adjusted volume (the filter that decides),
* ``extra["dollar_volume"]``: adjusted close x volume (read with the other, not used here),
* ``extra["factors"]``: adjusted closes of SPY, IWM, IWD and IWF (residual regression),
* ``extra["tbill"]``: the T-bill return of each session (residual regression).

Row dates: ``held[t]`` are the weights at the START of day t (drifted, after a fill at the close
of t-1), as fractions of the NAV of the cell; a list decided with data through F-1 is filled at
the close of F (``lag=1``) and shows from F+1. ``net[t]`` is the return of day t after costs.

Check ``net`` to 1e-9 against the column ``net`` of
``<store>/nl_results/mom_div/{dev,locked}/daily/<name>.parquet``, where ``<name>`` is
``cell_<signal>_n<n>`` for the cell with the key ``{"n": <n>, "signal": "<signal>"}`` and
``grid_average`` for the column ``average``.
"""

from __future__ import annotations

import sys
from dataclasses import replace
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):   # bench and quantdesk of this checkout
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, prereg, validate  # noqa: E402

from . import mom_signal  # noqa: E402

CANDIDATE = "mom_div"


def held_weights(panel) -> dict:
    """``{"cells": {combo_key: weights}, "average": weights, "net": date x (cells, average)}``
    from ``dev_start`` to the last day of ``panel``; see the module text."""
    pre = prereg.load(CANDIDATE)
    cells = validate.grid_cells(pre.grid)
    keys = [engine.combo_key(c) for c in cells]
    frames = [mom_signal.mom_weights(panel, **c) for c in cells]
    costs = engine.Costs(**pre.costs)
    costs = replace(costs, financing_spread=max(costs.financing_spread, engine.FINANCING_FLOOR))
    days = panel.prices.index
    days, names, cols, held, _, _ = engine.simulate_cells(
        panel.prices, panel.rf.to_numpy(float), frames, costs, cash=pre.cash, lag=1,
        missing="hold", delisting={"*": mom_signal.RULE["delisting_return"]},
        start=int(days.searchsorted(pd.Timestamp(pre.dev_start))), end=len(days) - 1,
        ppy=pre.ppy)
    net = pd.DataFrame((1 + cols["pre"]) * (1 - cols["cost"]) - 1, index=days, columns=keys)
    net["average"] = net[keys].mean(axis=1)
    out = {k: pd.DataFrame(held[:, i], index=days, columns=names) for i, k in enumerate(keys)}
    return {"cells": out, "average": sum(out.values()) / len(out), "net": net}
