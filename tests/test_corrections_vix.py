"""scripts/corrections/vix.py: decisions use no later data; the cash leg is idle cash. No store."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location("corrections_vix",
                                               ROOT / "scripts" / "corrections" / "vix.py")
vix = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(vix)

IDX = pd.bdate_range("2000-01-03", "2023-12-29")


@pytest.fixture(scope="module")
def panel():
    rng = np.random.default_rng(7)
    spy = 100 * np.exp(np.cumsum(rng.normal(3e-4, 0.01, len(IDX))))
    vix_ = 18 * np.exp(0.3 * np.sin(np.arange(len(IDX)) / 40) + rng.normal(0, 0.12, len(IDX)))
    vix3m = vix_ * np.exp(rng.normal(0.04, 0.06, len(IDX)))
    return pd.DataFrame({"spy": spy, "vix": vix_, "vix3m": vix3m}, index=IDX)


def path_weights(rule, panel, lag=1):
    s = vix.setup(rule)
    spy = panel["spy"].pct_change().fillna(0.0)
    fund = pd.Series(5e-5, index=panel.index)
    w = vix.weights(rule, s, panel, lag)
    mat, folds = vix.choose_folds(s, w, lambda x: vix.fund_return(x, spy, fund),
                                  vix.live_date(rule, s, panel))
    return vix.stitch(s, w, folds), folds


@pytest.mark.parametrize("rule", vix.RULES)
@pytest.mark.parametrize("cut", ["2012-05-15", "2018-03-07", "2022-06-15"])
def test_later_data_do_not_change_earlier_positions(panel, rule, cut):
    """Signal from data through t-1, filled at the close of t: with every input after T replaced,
    the positions up to two days after T and the yearly choices made before stay the same."""
    base, folds = path_weights(rule, panel)
    rng = np.random.default_rng(3)
    q = panel.copy()
    after = q.index > pd.Timestamp(cut)
    q.loc[after] = q.loc[after] * rng.uniform(0.3, 3.0, (int(after.sum()), q.shape[1]))
    other, folds2 = path_weights(rule, q)
    i = int(after.argmax())  # first changed day
    upto = IDX[i + 1]        # held during i+1 = decided at the close of i from data of i-1
    pd.testing.assert_series_equal(base.loc[:upto], other.loc[:upto])
    old = {f["year"]: f["i"] for f in folds if f["start"] <= pd.Timestamp(cut)}
    assert old == {f["year"]: f["i"] for f in folds2 if f["start"] <= pd.Timestamp(cut)}


def test_same_close_positions_are_one_day_earlier(panel):
    s = vix.setup("s1")
    w1, w0 = vix.weights("s1", s, panel, 1), vix.weights("s1", s, panel, 0)
    for k in s["keys"]:
        pd.testing.assert_series_equal(w1[k].iloc[3:], w0[k].shift(1).iloc[3:], check_names=False)


def test_book_keeps_cash_idle_and_charges_both_legs(panel):
    spy = panel["spy"].pct_change().fillna(0.0)
    w = pd.Series([0.0, 1.0, 1.0, 0.0, 0.0], index=IDX[10:15])
    b = vix.book(w, spy)
    np.testing.assert_allclose(b.cost.to_numpy(), [0.0, 6e-4, 0.0, 6e-4, 0.0])
    np.testing.assert_allclose(b.gross.to_numpy(), (w * spy.loc[w.index]).to_numpy())
    np.testing.assert_allclose(b.long.to_numpy(), w.to_numpy())
    assert list(b.reveals) == ["", "SPY", "SPY", "", ""]
