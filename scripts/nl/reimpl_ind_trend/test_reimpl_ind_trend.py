"""Hand-made cases for the ind_trend re-implementation."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reimpl as R  # noqa: E402


def test_level_starts_at_first_close_and_carries_missing():
    p = R.level(np.array([0.5, 0.10, np.nan, -0.50]))
    assert p == pytest.approx([1.0, 1.1, 1.1, 0.55])


def test_channel_entry_stop_and_exit():
    # n=2, m=3, k=2.8. Changes are large enough that upper = rolling max and lower = rolling min.
    p = np.array([10.0, 9, 10, 9, 11, 12, 11, 10, 9, 13])
    # upper(t-1) exists from t=3 but lower(t) needs 3 changes (t=3): first chance is t=3.
    # t=3: 9 < max(9,10). t=4: 11 >= max(10,9) -> in, stop = min(10,9,11) = 9.
    # t=5: 12 > 9, stop(6) = max(9, min(9,11,12)) = 9. t=6: 11 > 9, stop(7) = max(9, 11) = 11
    # because min(11,12,11) = 11. t=7: 10 <= 11 -> out. t=8: 9 no. t=9: 13 >= max(10,9) -> in.
    assert R.channel_state(p, 2, 3).tolist() == [0, 0, 0, 0, 1, 1, 1, 0, 0, 1]


def test_channel_no_state_before_lower_band_exists():
    p = np.array([1.0, 2, 3, 4, 5, 6])
    # upper(t-1) exists from t=3 (n=2), lower(t) only from t=m=4
    assert R.channel_state(p, 2, 4).tolist() == [0, 0, 0, 0, 1, 1]


def test_return_signs_against_tbill():
    p = np.array([100.0, 101, 101.5, 101])
    rf = np.array([0.0, 0.008, 0.008, 0.0])
    # L=1: 1% > 0.8%, 0.495% < 0.8%, -0.49% < 0. L=2 at t=2: 1.5% < 1.6064%; t=3: 0 < 0.8%
    assert R.return_signs_state(p, rf, (1, 2)).tolist() == [0, 0.5, 0, 0]


def test_average_state_uses_closes_through_t():
    assert R.average_state(np.array([1.0, 2, 3, 2, 1]), 3).tolist() == [0, 0, 1, 0, 0]


def test_base_weights_count_returns_after_first_close():
    ret = pd.DataFrame({"a": [0.0, 0.01, -0.01, 0.01], "b": [0.0, 0.02, -0.02, 0.02]})
    base, avail = R.base_weights(ret, "inverse_vol", min_returns=2, vol_n=2)
    assert avail[:, 0].tolist() == [False, False, True, True]
    assert base[2] == pytest.approx([2 / 3, 1 / 3])
    assert base[1].tolist() == [0.0, 0.0]


def test_order_rows_band_drift_and_scale():
    ret = np.array([[0, 0], [0, 0], [0, 0], [1.0, 0.0], [0.0, 0.0]])
    state = np.ones((5, 2))
    base = np.full((5, 2), 0.5)
    avail = np.zeros((5, 2), dtype=bool)
    avail[1:] = True
    rows = R.order_rows(state, base, avail, ret)
    assert sorted(rows) == [1, 3]
    assert rows[1].tolist() == [0.5, 0.5]
    # d=2 the book is the row as filled; d=3 it drifts to 2/3, 1/3: both outside 0.2 x 0.5
    assert rows[3].tolist() == [0.5, 0.5]


def test_order_rows_untriggered_keeps_drifted_and_scales_to_one():
    ret = np.array([[0, 0], [0, 0], [0, 0], [0.3, 0.0]])
    state = np.ones((4, 2))
    base = np.array([[0.5, 0.5], [0.5, 0.5], [0.5, 0.5], [0.55, 0.45]])
    avail = np.ones((4, 2), dtype=bool)
    rows = R.order_rows(state, base, avail, ret)
    # d=3: book = (0.65, 0.5)/1.15; asset a within 0.11 of 0.55; asset b 0.4348 within 0.09
    assert sorted(rows) == [0]
    base[3] = [0.65, 0.35]  # b now outside its band (0.085 > 0.07), a inside
    rows = R.order_rows(state, base, avail, ret)
    a = 0.65 / 1.15
    assert rows[3] == pytest.approx([a, 0.35])  # a keeps its drifted weight, sum below 1
    base[3] = [0.65, 0.6]  # b to target 0.6: the row sums above 1 and is scaled
    rows = R.order_rows(state, base, avail, ret)
    assert rows[3] == pytest.approx(np.array([a, 0.6]) / (a + 0.6))


def test_simulate_fill_cost_cash_and_drift():
    ret = np.array([[0.5], [0.5], [0.10], [0.0]])
    rf = np.array([0.001, 0.001, 0.001, 0.001])
    net, turn = R.simulate({0: np.array([0.5])}, ret, rf, cost=0.01)
    assert net[0] == pytest.approx(0.001)  # in cash
    assert turn[1] == pytest.approx(0.5)  # filled at close 1, no return of that day earned
    assert net[1] == pytest.approx(1.001 * 0.995 - 1)
    assert net[2] == pytest.approx(0.5 * 0.10 + 0.5 * 0.001)  # earns from d+2
    w = 0.55 / (1 + net[2])
    assert net[3] == pytest.approx((1 - w) * 0.001)
    assert turn[[0, 2, 3]].tolist() == [0, 0, 0]


@pytest.mark.parametrize("rule", R.RULES)
def test_no_look_ahead(rule):
    rng = np.random.default_rng(1)
    ret = rng.normal(0.0004, 0.012, (420, 4))
    rf = np.full(420, 0.0001)
    other = ret.copy()
    cut = 350
    other[cut + 1:] = rng.normal(-0.01, 0.05, other[cut + 1:].shape)
    out = []
    for x in (ret, other):
        state = R.rule_states(rule, R.level(x), rf)
        base, avail = R.base_weights(pd.DataFrame(x), "inverse_vol")
        out.append((state[:cut + 1], R.order_rows(state, base, avail, x)))
    assert np.array_equal(out[0][0], out[1][0])
    a, b = ({d: r for d, r in o[1].items() if d <= cut} for o in out)
    assert a.keys() == b.keys() and a
    assert all(np.array_equal(a[d], b[d]) for d in a)
