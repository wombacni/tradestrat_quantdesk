"""Strategy book: weights use only past data, absent components, costs, leverage cap."""

import numpy as np
import pandas as pd

from quantdesk import portfolio as pf


def _mat(n=600, seed=0, start_b=200):
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2015-01-01", periods=n)
    a = pd.Series(rng.normal(0.0004, 0.01, n), index=idx)
    b = pd.Series(rng.normal(0.0002, 0.004, n), index=idx)
    oos_a = pd.Series(1, index=idx)
    oos_b = pd.Series((np.arange(n) >= start_b).astype(int), index=idx)
    return pf.component_matrix({"a": a, "b": b}, {"a": oos_a, "b": oos_b}), a, b


def test_absent_component_is_nan_not_zero():
    R, _, _ = _mat()
    assert R["b"].iloc[:200].isna().all()
    assert R["b"].iloc[200:].notna().all()
    t = pf.target_weights(R, "inverse_vol")
    early = t[t.index < R.index[200 + 125]]
    assert (early["b"] == 0).all()
    assert np.allclose(early.loc[early.sum(axis=1) > 0].sum(axis=1), 1.0)


def test_component_needs_min_history_then_enters_lower_vol_gets_more():
    R, _, _ = _mat()
    t = pf.target_weights(R, "inverse_vol")
    late = t.iloc[-1]
    assert late["b"] > late["a"]  # b has the lower volatility
    eq = pf.target_weights(R, "equal").iloc[-1]
    assert eq["a"] == eq["b"] == 0.5
    p3 = pf.target_weights(R, "inverse_vol", members=["a"]).iloc[-1]
    assert p3["b"] == 0 and p3["a"] == 1.0


def test_weights_use_only_past_data():
    R, _, _ = _mat()
    t0 = pf.target_weights(R, "inverse_vol")
    cut = R.index[400]
    R2 = R.copy()
    R2.loc[R2.index > cut] = R2.loc[R2.index > cut] * 5 + 0.05  # change the future only
    t1 = pf.target_weights(R2, "inverse_vol")
    same = t0.index <= cut
    pd.testing.assert_frame_equal(t0[same], t1[t1.index <= cut])
    b0 = pf.run_book(R, t0)["ret"]
    b1 = pf.run_book(R2, t1)["ret"]
    # returns up to and including the first day after the cut can differ only from `cut` onward
    np.testing.assert_allclose(b0[b0.index <= cut], b1[b1.index <= cut])


def test_weights_apply_from_next_day_and_rebalance_cost():
    R, _, _ = _mat()
    t = pf.target_weights(R, "equal", members=["a"])
    first = t.index[t.sum(axis=1) > 0][0]
    book = pf.run_book(R, t, cost_bp=5.0)
    assert (book["weights"].loc[:first].sum(axis=1) == 0).all()
    nxt = R.index[R.index.get_loc(first) + 1]
    assert book["weights"].loc[nxt, "a"] == 1.0
    assert abs(book["cost"].loc[nxt] - 5e-4) < 1e-12  # entry from zero: 1 unit traded
    assert abs(book["turnover"].loc[nxt] - 1.0) < 1e-12
    np.testing.assert_allclose(book["ret"] + book["cost"], book["ret_gross"])
    # a book that never changes its target pays no further cost beyond drift-back at month ends
    assert book["cost"].sum() >= 5e-4


def test_cost_scales_with_weight_traded():
    R, _, _ = _mat()
    t = pf.target_weights(R, "inverse_vol")
    c5 = pf.run_book(R, t, 5.0)["cost"].sum()
    c10 = pf.run_book(R, t, 10.0)["cost"].sum()
    assert abs(c10 - 2 * c5) < 1e-12 and c5 > 0


def test_risk_contributions_sum_to_one():
    R, _, _ = _mat()
    t = pf.target_weights(R, "inverse_vol")
    book = pf.run_book(R, t)
    rc = pf.risk_contributions(book["weights"], R, book["ret_gross"])
    assert abs(rc.sum() - 1.0) < 1e-9


def test_leverage_cap_and_financing():
    idx = pd.bdate_range("2015-01-01", periods=600)
    rng = np.random.default_rng(1)
    low = pd.Series(rng.normal(0.0003, 0.001, 600), index=idx)  # book far calmer than target
    tgt = pd.Series(rng.normal(0.0004, 0.01, 600), index=idx)
    active = pd.Series(True, index=idx)
    L = pf.leverage_path(low, active, tgt, cap=2.0)
    assert L.dropna().max() == 2.0 and L.iloc[:100].isna().all()
    rate = pd.Series(4.0, index=idx[::50])
    lev = pf.apply_leverage(low, L, rate, spread=0.005, cost_bp=0.0)
    d = L.dropna().index[10]
    expected = 2.0 * low[d] - 1.0 * (0.04 + 0.005) / 252
    assert abs(lev[d] - expected) < 1e-12
    assert lev[L.isna()].isna().all()
    # a book calmer than target is levered; one wilder than target is cut below 1 (cash earns rate)
    L2 = pf.leverage_path(tgt * 3, active, tgt, cap=2.0).dropna()
    assert (L2 < 1).all()


def test_leverage_uses_only_past():
    idx = pd.bdate_range("2015-01-01", periods=600)
    rng = np.random.default_rng(2)
    b = pd.Series(rng.normal(0, 0.005, 600), index=idx)
    s = pd.Series(rng.normal(0, 0.01, 600), index=idx)
    act = pd.Series(True, index=idx)
    L0 = pf.leverage_path(b, act, s)
    b2 = b.copy()
    b2.iloc[400:] *= 10
    L1 = pf.leverage_path(b2, act, s)
    pd.testing.assert_series_equal(L0.iloc[:401], L1.iloc[:401])


def test_monthly_rebalanced_and_stats():
    idx = pd.bdate_range("2020-01-01", periods=300)
    rng = np.random.default_rng(3)
    a = pd.Series(rng.normal(0.0005, 0.01, 300), index=idx)
    b = pd.Series(rng.normal(0.0001, 0.003, 300), index=idx)
    m = pf.monthly_rebalanced(a, b, 0.6)
    assert abs(m.iloc[0] - (0.6 * a.iloc[0] + 0.4 * b.iloc[0])) < 1e-12
    p = pf.perf(a)
    assert p["vol"] > 0 and p["max_dd"] < 0
    ab = pf.alpha_beta(2 * a, a)
    assert abs(ab["beta"] - 2) < 1e-9 and abs(ab["alpha_ann"]) < 1e-9
