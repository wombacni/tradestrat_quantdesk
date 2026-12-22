"""``vecstats`` against statsmodels, and the sign conventions of the rule, on made-up data."""

from collections import Counter

import numpy as np
import pytest
from statsmodels.tsa.adfvalues import mackinnonp
from tests_pairs_vecm import rule, vecstats, verify_stats


# ------------------------------------------------------------------ the proof, small
def test_every_number_and_decision_is_statsmodels():
    rng = np.random.default_rng(3)
    few = {"walks": 6, "cointegrated": 12, "near_i2": 5, "autocorrelated": 20, "scales": 6}
    tally, orders = verify_stats.Tally(), Counter()
    for _, values, pairs in verify_stats.made_up(rng, few):
        verify_stats.compare_window(values, pairs, tally, rng, orders)
    assert tally.differences() == 0
    over = {name: row for name, row in tally.values.items() if row["over_tolerance"]}
    assert not over
    assert set(orders) == set(range(1, 11))     # every VAR order was chosen somewhere


def test_one_window_of_many_series_equals_pair_by_pair():
    """The shared moment matrix and the cut-out per pair give what each pair gives alone."""
    rng = np.random.default_rng(4)
    values = np.cumsum(rng.normal(0, 0.01, (252, 9)), axis=0) + 4.0
    pairs = np.array([[0, 1], [7, 2], [2, 8], [3, 3 + 1], [1, 0]])
    lags = np.array([0, 3, 0, 9, 1])
    together = vecstats.reduced_rank(values, pairs, lags)
    bic = vecstats.var_bic(values, pairs)
    for i, pair in enumerate(pairs):
        alone = vecstats.reduced_rank(values[:, pair], [[0, 1]], lags[i])
        for name in ("trace", "beta2", "alpha", "se_alpha", "p_alpha", "se_beta2"):
            np.testing.assert_allclose(together[name][i], alone[name][0], rtol=1e-8)
        np.testing.assert_allclose(bic[i], vecstats.var_bic(values[:, pair], [[0, 1]])[0],
                                   rtol=1e-10)


def test_mackinnon_p_is_statsmodels():
    stats = np.array([-30.0, -18.83, -6.0, -2.86, -1.61, -1.6, 0.0, 2.0, 2.74, 3.0])
    expected = [mackinnonp(s, regression="c", N=1) for s in stats]
    np.testing.assert_allclose(vecstats.mackinnon_p(stats), expected, rtol=0, atol=1e-15)
    assert np.isnan(vecstats.mackinnon_p(np.nan))


def test_flat_or_identical_series_give_nan_and_pass_no_filter():
    rng = np.random.default_rng(5)
    walk = np.cumsum(rng.normal(0, 0.01, 252)) + 4.0
    values = np.column_stack([walk, walk, np.full(252, 3.0),
                              np.cumsum(rng.normal(0, 0.01, 252)) + 2.0])
    pairs = [[0, 1], [2, 3], [0, 3]]
    out = vecstats.reduced_rank(values, pairs, 0)
    assert np.isnan(out["trace"][:2]).all() and np.isfinite(out["trace"][2]).all()
    assert not rule.rank_exactly_one(out["trace"][:2]).any()
    assert not rule.vecm_filters(out["beta2"][:2], out["alpha"][:2], out["p_alpha"][:2]
                                 )["keep"].any()
    assert list(vecstats.var_order(vecstats.var_bic(values, pairs))[:2]) == [-1, -1]
    unit = vecstats.adf(values)
    assert np.isnan(unit["pvalue"][2]) and np.isfinite(unit["pvalue"][[0, 1, 3]]).all()
    with pytest.raises(ValueError):
        vecstats.adf(np.where(values > 4.0, np.nan, values))


# ------------------------------------------------------------------ sign conventions
def pair(alpha_x: float, alpha_y: float, beta: float = 1.25, days: int = 252, seed: int = 0):
    """dz = alpha (x - beta y - c) + noise: x corrects with alpha_x < 0, y with alpha_y > 0."""
    rng = np.random.default_rng(seed)
    z = np.zeros((days, 2))
    z[0] = 4.0, 3.0
    c = z[0, 0] - beta * z[0, 1]
    shock = rng.normal(0, 0.01, (days, 2))
    for t in range(1, days):
        gap = z[t - 1, 0] - beta * z[t - 1, 1] - c
        z[t] = z[t - 1] + np.array([alpha_x, alpha_y]) * gap + shock[t]
    return z


def estimate(values):
    out = vecstats.reduced_rank(values, [[0, 1]], 0)
    return out, rule.vecm_filters(out["beta2"], out["alpha"], out["p_alpha"])


def test_only_the_second_stock_corrects():
    out, flags = estimate(pair(0.0, 0.10))
    assert out["alpha"][0, 1] > 0 and out["p_alpha"][0, 1] < 0.05
    assert out["p_alpha"][0, 0] >= 0.05
    assert abs(flags["beta"][0] - 1.25) < 0.15            # the rule's beta is -beta2
    assert rule.rank_exactly_one(out["trace"])[0] and flags["keep"][0]
    # kappa = beta alpha_y - alpha_x, the half-life ln 2 / -ln(1 - kappa)
    kappa = flags["beta"][0] * out["alpha"][0, 1] - out["alpha"][0, 0]
    assert flags["kappa"][0] == pytest.approx(kappa)
    assert flags["half_life"][0] == pytest.approx(np.log(2) / -np.log(1 - kappa))


def test_only_the_first_stock_corrects():
    out, flags = estimate(pair(-0.12, 0.0))
    assert out["alpha"][0, 0] < 0 and out["p_alpha"][0, 0] < 0.05 and flags["keep"][0]


def test_the_printed_filter_has_the_sign_of_the_second_stock_wrong():
    """The thesis asks both speeds to be below -0.01: a second stock that corrects is missed,
    one that drifts away is taken."""
    good, _ = estimate(pair(0.0, 0.10))
    bad, _ = estimate(pair(0.0, -0.02, seed=1))
    assert not rule.printed_filter(good["alpha"], good["p_alpha"])[0]
    assert bad["alpha"][0, 1] < -0.01 and rule.printed_filter(bad["alpha"], bad["p_alpha"])[0]


def test_a_pair_that_drifts_apart_is_rejected():
    out, flags = estimate(pair(0.0, -0.02))
    assert out["alpha"][0, 1] < 0 and out["p_alpha"][0, 1] < 0.05      # the wrong direction
    assert not flags["not_wrong"][0] and not flags["keep"][0]
    # one path can fool a 5% test; twenty of each show what the filter does
    for alphas in ((0.0, -0.02), (0.02, 0.0)):
        kept = sum(estimate(pair(*alphas, seed=k))[1]["keep"][0] for k in range(20))
        assert kept <= 1
    for alphas in ((0.0, 0.10), (-0.12, 0.0)):
        assert sum(estimate(pair(*alphas, seed=k))[1]["keep"][0] for k in range(20)) >= 18


# ------------------------------------------------------------------ the decisions
def test_rank_is_the_sequential_test():
    trace = np.array([[20.0, 3.0], [20.0, 5.0], [10.0, 5.0], [10.0, 2.0], [15.4943, 3.0],
                      [16.0, 3.8415]])
    assert list(rule.rank_exactly_one(trace)) == [True, False, False, False, False, True]
    assert list(rule.rank_counted(trace)) == [1, 2, 1, 0, 0, 1]   # the printed code counts


def test_limits_of_beta_and_half_life_are_inclusive():
    def keep(beta, half_life, p_y=0.01):
        kappa = 1 - 0.5 ** (1 / half_life)
        alpha = np.array([[-kappa, 0.0]])
        return rule.vecm_filters(np.array([-beta]), alpha, np.array([[0.01, p_y]]))["keep"][0]

    assert keep(0.2, 10) and keep(5.0, 10) and not keep(0.19, 10) and not keep(5.01, 10)
    assert keep(1, 2.000001) and keep(1, 62.999999) and not keep(1, 1.99) and not keep(1, 63.01)
    one = rule.vecm_filters(np.array([-1.0]), np.array([[-1.2, 0.0]]), np.array([[0.01, 0.9]]))
    assert not one["keep"][0] and np.isnan(one["half_life"][0])          # kappa above 1
    none = rule.vecm_filters(np.array([-1.0]), np.array([[-0.1, 0.0]]), np.array([[0.05, 0.9]]))
    assert not none["correcting"][0]                                       # p must be below 5%
