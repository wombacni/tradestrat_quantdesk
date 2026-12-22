"""Small tests of the loser_eom re-implementation (made-up data only)."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reimpl as R  # noqa: E402


def test_window_dates_and_sandy():
    planned = R.planned_sessions(2012, 2012)
    assert pd.Timestamp("2012-10-29") in planned and pd.Timestamp("2012-04-06") not in planned
    entry, exit_, earn = R.window_days(planned, pd.Period("2012-10", "M"), "w9_4")
    assert len(earn) == 6
    assert (str(earn[0].date()), str(earn[-1].date())) == ("2012-10-18", "2012-10-25")
    assert (str(entry.date()), str(exit_.date())) == ("2012-10-17", "2012-10-25")
    late = R.window_days(planned, pd.Period("2012-10", "M"), "w8_3")
    assert (str(late[0].date()), str(late[1].date())) == ("2012-10-18", "2012-10-26")


def test_split_ratio_rule():
    assert R.split_ratio(2.0000002) == 2.0
    assert R.split_ratio(1.398) == 1.398
    assert R.split_ratio(0.1) == 0.1
    assert R.split_ratio(1.0101) is None          # dividend
    assert R.split_ratio(1.1145417) is None       # special dividend


def test_product_after_is_strictly_later():
    idx = pd.bdate_range("2020-01-01", periods=5)
    got = R.product_after(idx, pd.Series({idx[2]: 2.0, idx[4]: 3.0}))
    assert got.tolist() == [6.0, 6.0, 3.0, 3.0, 1.0]


def test_engine_cost_borrow_and_timing():
    days = pd.bdate_range("2005-01-03", periods=5)
    prices = pd.DataFrame({"A": [10, 10, 11, 11, 11.0], "SPY": [100, 100, 100, 102, 102.0]},
                          index=days)
    rf = pd.Series(0.0001, index=days)
    orders = {days[1]: {"A": -1.0, "SPY": 1.0}, days[3]: {}}
    bps = pd.Series({"A": 5.0, "SPY": 2.0})
    d, _ = R.run_cell(prices, rf, orders, bps)
    assert d["net"].iloc[0] == pytest.approx(0.0001)                  # flat: T-bill
    assert d["net"].iloc[1] == pytest.approx(1.0001 * (1 - 7e-4) - 1)  # entry at this close
    w = -1.0, 1.0                                                     # weights after entry
    pre = w[0] * 0.10 - R.BORROW / 252                                 # no cash: SPY is 1.0
    assert d["net"].iloc[2] == pytest.approx(pre)
    a, s = -1.1 / (1 + pre), 1.0 / (1 + pre)
    cash = max(0.0, 1 - s) * 0.0001 - max(0.0, s - 1) * (0.0001 + 0.025 / 252)
    pre2 = s * 0.02 + cash - (-a) * R.BORROW / 252
    cost = (abs(a / (1 + pre2)) * 5 + abs(s * 1.02 / (1 + pre2)) * 2) / 1e4
    assert d["net"].iloc[3] == pytest.approx((1 + pre2) * (1 - cost) - 1)
    assert d["net_2x"].iloc[3] == pytest.approx((1 + pre2) * (1 - 2 * cost) - 1)
    assert d["net"].iloc[4] == pytest.approx(0.0001)


def _panel():
    days = pd.bdate_range("2003-01-01", "2005-03-31")
    rng = np.random.default_rng(0)
    names = [f"SYN{i:02d}" for i in range(30)]
    close = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0, 0.02, (len(days), 30)), axis=0)),
                         index=days, columns=names)
    return {"close": close, "raw": close.copy(), "dv": close * 1e6,
            "count": close.notna().cumsum()}, days, names


def test_no_look_ahead_in_targets():
    data, days, names = _panel()
    planned = R.planned_sessions(2003, 2005)
    month = pd.Period("2005-02", "M")
    s = days[days.to_period("M") == month - 1][-1]
    members = {month: (s, names)}
    args = ("dv", days, pd.period_range(month, month), members, planned)
    before, _ = R.build_targets(data, *args)
    for cell in R.CELLS:
        entry, _, _ = R.window_days(planned, month, cell[2])
        cut = days[days.get_loc(entry)]                   # scramble from the fill day on
        other = {k: v.copy() for k, v in data.items()}
        for k in ("close", "raw", "dv"):
            other[k].loc[cut:] = other[k].loc[cut:] * 3.7
        after, _ = R.build_targets(other, *args)
        assert after[cell][entry] == before[cell][entry]
        assert len(before[cell][entry]) > 1
