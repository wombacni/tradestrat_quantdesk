"""``held_weights(panel)`` of crypto_trend for the candidate multi_premium (ruling C15).

The frozen rule and the frozen account settings of ``run_dev.run_sleeve`` without panel kind,
registry or files: it computes, it does not register. The caller owns the panel (and its one
read) and must check the net path against the saved one (:func:`check_against`).

``panel``: anything with ``prices`` (columns BTC and ETH, calendar days, NaN = no trade) and ``rf``
(T-bill return of one calendar day), as ``data.make_fetch("main")`` gives them. How much history the
panel holds matters: the states start at its first close. Development: the 451 calendar days
before 2015-01-01 (``bench.guard.dev_panel``). Locked: all history (``guard.locked_panel``).

Timing. Row d of ``held``: weights carried DURING the UTC day d, set by fills up to the close of
d-1, as fractions of the sleeve; the rest is in T-bills. ``net``, ``net_2x`` of row d: return of
that day after costs (27.5 bp a side, and twice that), lag 1. The 5% of the account is not applied.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT), str(ROOT / "scripts" / "nl")):  # the worktree before the installed package
    if _p in sys.path:
        sys.path.remove(_p)
    sys.path.insert(0, _p)

from bench import engine, prereg  # noqa: E402

from tests_crypto_trend import rule  # noqa: E402

AVERAGE = "average"


def held_weights(panel, start=None, end=None) -> dict[str, dict[str, pd.DataFrame]]:
    """``{"held": {key: frame}, "daily": {key: frame}}`` with a key per cell ("5" ... "360") and
    "average" (nine equal sub-accounts, the headline). Days from ``start`` to ``end`` (default:
    the panel's evaluation window); earlier days are simulated as warm-up."""
    pre = prereg.load("crypto_trend")
    costs = engine.costs_for(panel, engine.Costs(**pre.costs))
    prices = panel.prices
    first, last = engine.eval_window(prices.index, pd.Timestamp(start or panel.eval_start),
                                     pd.Timestamp(end or panel.eval_end))
    lengths = pre.grid["n"]
    days, names, cols, held, _, _ = engine.simulate_cells(
        prices, panel.rf.to_numpy(float), [rule.signal(panel, n) for n in lengths], costs,
        cash=pre.cash, lag=pre.lag, missing="hold", delisting=rule.DELISTING, start=first,
        end=last, ppy=pre.ppy)
    out: dict = {"held": {}, "daily": {}}
    for k, n in enumerate(lengths):
        out["held"][str(n)] = pd.DataFrame(held[:, k], index=days, columns=names)
        out["daily"][str(n)] = pd.DataFrame(
            engine.finish_columns({c: a[:, k] for c, a in cols.items()}), index=days)
    for what in ("held", "daily"):
        out[what][AVERAGE] = sum(out[what].values()) / len(lengths)
    return out


def check_against(result: dict, saved_daily: pd.DataFrame, tol: float = 1e-9) -> float:
    """Largest gap between the net path of the average and the saved one (``trend_daily.parquet``,
    column level "average"); raises above ``tol`` or if the days differ."""
    got, saved = result["daily"][AVERAGE]["net"], saved_daily[AVERAGE]["net"]
    if not got.index.equals(saved.index):
        raise AssertionError("the sleeve covers other days than the saved path")
    gap = float(np.abs(got.to_numpy() - saved.to_numpy()).max())
    if not gap <= tol:
        raise AssertionError(f"net path differs from the saved one by {gap:.2e}")
    return gap
