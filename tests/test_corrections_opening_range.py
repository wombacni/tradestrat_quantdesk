"""scripts/corrections/opening_range.py: no choice and no fill uses later data; the daily file
gives no price away. Synthetic bars only, no store."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk import evidence as ev

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "corrections_opening_range", ROOT / "scripts" / "corrections" / "opening_range.py")
orng = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(orng)

GRID = {"or_minutes": [5, 30], "entry": ["open", "break"], "stop_atr": [0.1, 0.5],
        "exit": ["eod", "trail"]}
PARAMS = {"market": "US", "ticker": "X", "mode": "orb",
          "costs": {"spread": 0.01, "slip_market": 0.005, "slip_stop": 0.01, "commission": 0.0}}
NK = 6              # bars of a 30-minute range on 5-minute bars


def bars(seed=1) -> pd.DataFrame:
    """Random 5-minute bars, 2016 to 2021."""
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2016-01-04", "2021-12-31")
    n = 78
    idx = pd.DatetimeIndex(np.concatenate(
        [pd.date_range(d + pd.Timedelta(hours=9, minutes=30), periods=n, freq="5min").values
         for d in days]))
    close = 100 * np.exp(np.cumsum(rng.normal(0, 0.0015, len(idx))))
    open_ = np.concatenate([[100.0], close[:-1]])
    wig = np.abs(rng.normal(0, 0.001, len(idx)))
    return pd.DataFrame({"open": open_, "high": np.maximum(open_, close) * (1 + wig),
                         "low": np.minimum(open_, close) * (1 - wig), "close": close,
                         "volume": 1000.0}, index=idx)


def shocked(b: pd.DataFrame, where: np.ndarray) -> pd.DataFrame:
    """The same bars with the prices of the rows in ``where`` replaced."""
    rng = np.random.default_rng(99)
    out = b.copy()
    f = np.exp(rng.normal(0, 0.02, int(where.sum())))
    close = out.loc[where, "close"].to_numpy() * f
    out.loc[where, "close"] = close
    out.loc[where, "open"] = close * 1.0005
    out.loc[where, "high"] = close * 1.004
    out.loc[where, "low"] = close * 0.996
    return out


def run(b: pd.DataFrame):
    inst = orng.orb.Instrument.__new__(orng.orb.Instrument)
    inst.g = orng.orb.orb.build_grid(b, "US")
    inst.base = {**PARAMS, "cost_mult": 1.0}
    combos = orng.orb._grid(GRID)
    logs = inst.grid_logs(combos)
    return (*orng.walk(logs, combos, GRID), combos, logs)


@pytest.fixture(scope="module")
def data():
    return bars()


@pytest.fixture(scope="module")
def walked(data):
    return run(data)


@pytest.mark.parametrize("cut", ["2019-05-15", "2020-09-02"])
def test_walk_forward_up_to_t_ignores_later_bars(data, walked, cut):
    t = pd.Timestamp(cut)
    _, wf, log, *_ = walked
    _, wf2, log2, *_ = run(shocked(data, data.index >= t))
    before = log.index < t
    assert before.sum() > 80
    cols = ["side", "entry", "exit", "gross_unit", "cost_unit"]
    pd.testing.assert_frame_equal(log.loc[before, cols], log2.loc[before, cols])
    early = wf.folds["test_start"] <= t
    assert early.sum() >= 1
    assert list(wf.folds.loc[early, "params"]) == list(wf2.folds.loc[early, "params"])
    assert not np.allclose(log.loc[~before, "gross_unit"], log2.loc[~before, "gross_unit"])


def test_entry_of_a_day_ignores_bars_after_the_range(data):
    """Market entry at the first bar after the range: side and entry price are fixed before any
    later bar of that day (the exit is not)."""
    day = pd.Timestamp("2019-03-14")
    p = {**PARAMS, "or_minutes": 30, "entry": "open", "stop_atr": 0.5, "exit": "eod"}
    sim = orng.orb.orb.simulate
    build = orng.orb.orb.build_grid
    later = (data.index >= day + pd.Timedelta(hours=10, minutes=5)) & (
        data.index < day + pd.Timedelta(days=1))
    assert later.sum() == 78 - NK - 1
    a = sim(build(data, "US"), p).loc[day]
    b = sim(build(shocked(data, later), "US"), p).loc[day]
    assert a["side"] != 0
    assert (a["side"], a["entry"], a["stop"]) == (b["side"], b["entry"], b["stop"])
    assert a["exit"] != b["exit"]


def test_book_is_flat_overnight_and_pays_cost_once_or_twice(walked, monkeypatch):
    _, _, log, *_ = walked
    monkeypatch.setattr(ev, "tbill", lambda i: pd.Series(1e-4, index=i))
    path = orng.book(log)
    traded = (log["side"] != 0).astype(float)
    assert (path.long == 0).all() and path.exposure.equals(traded) and path.n_pos.equals(traded)
    assert (path.reveals == "").all()
    np.testing.assert_allclose(path.ret(), log["gross_unit"] - log["cost_unit"] + 1e-4)
    np.testing.assert_allclose(path.ret() - path.ret(2.0), log["cost_unit"])


def test_share_of_days_from_end_of_range_to_close():
    idx = pd.bdate_range("2024-01-01", periods=4)
    log = pd.DataFrame({"side": [1, -1, 1, 0], "entry_bar": [1, 1, 3, -1],
                        "reason": ["close", "stop", "close", ""]}, index=idx)
    out = orng.revealed(log, pd.Series(5, index=idx), 5)
    assert out["share_of_days_from_end_of_range_to_close"] == pytest.approx(0.25)
    assert out["share_of_days_with_a_trade"] == pytest.approx(0.75)
