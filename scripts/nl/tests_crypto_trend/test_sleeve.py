"""held_weights of sleeve.py against the engine's own grid run, on made-up data."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT)]

from bench import engine, prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_crypto_trend import rule, sleeve  # noqa: E402


def made_up():
    days = pd.date_range("2016-01-01", periods=900, freq="D")
    moves = np.random.default_rng(3).normal(0.001, 0.035, (900, 2))
    prices = pd.DataFrame(100 * np.exp(moves.cumsum(axis=0)), days, ["SYNBTC", "SYNETH"])
    prices.iloc[:200, 1] = np.nan          # listed later
    prices.iloc[500:503, 0] = np.nan       # days without a trade
    return synthetic_panel(prices, pd.Series(5e-5, days), eval_start=days[400], ppy=365)


def test_sleeve_equals_the_grid_run():
    panel, pre = made_up(), prereg.load("crypto_trend")
    grid = engine.run_grid(panel, rule.signal, pre.grid, engine.Costs(**pre.costs),
                           cash=pre.cash, info=None, missing="hold", delisting=rule.DELISTING)
    got = sleeve.held_weights(panel)
    pd.testing.assert_frame_equal(got["held"]["average"], grid.average.held, check_names=False)
    for cell, one in zip(grid.cells, grid.results, strict=True):
        pd.testing.assert_series_equal(got["daily"][str(cell["n"])]["net"], one.daily["net"])
    saved = pd.concat({"average": grid.average.daily}, axis=1)
    assert sleeve.check_against(got, saved) < 1e-12
    saved.iloc[5] += 1e-6
    with pytest.raises(AssertionError):
        sleeve.check_against(got, saved)
