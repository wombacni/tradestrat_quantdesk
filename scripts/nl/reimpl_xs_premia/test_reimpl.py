"""Hand-made cases for the blind re-implementation of ``xs_premia`` (no market data)."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reimpl as r  # noqa: E402


def panel_from(ret: np.ndarray, tickers: list[str], start: str = "2000-01-03",
               div: np.ndarray | None = None) -> r.Panel:
    idx = pd.bdate_range(start, periods=len(ret))
    tr = pd.DataFrame(100.0 * np.cumprod(1.0 + ret, axis=0), index=idx, columns=tickers)
    d = pd.DataFrame(0.0 if div is None else div, index=idx, columns=tickers)
    return r.make_panel(tr, tr.copy(), d, tickers)


def random_panel(n_days: int = 1700, seed: int = 1) -> r.Panel:
    rng = np.random.default_rng(seed)
    ret = rng.normal(0.0002, 0.01, (n_days, len(r.TICKERS)))
    div = np.where(rng.random(ret.shape) < 0.01, 0.3, 0.0)
    return panel_from(ret, r.TICKERS, div=div)


def test_index_mapping():
    n = 1400
    idx = pd.bdate_range("2000-01-03", periods=n)
    tr = pd.DataFrame({"A": np.arange(n) + 1000.0}, index=idx)
    p = pd.DataFrame({"A": np.arange(n) + 500.0}, index=idx)
    div = pd.DataFrame({"A": 0.0}, index=idx)
    i = 1300                       # row of F-1
    div.iloc[i - 252, 0] = 100.0   # F-253: outside the 252 sessions
    div.iloc[i - 251, 0] = 1.0     # F-252: first session inside
    div.iloc[i, 0] = 2.0           # F-1
    div.iloc[i + 1, 0] = 50.0      # F: not known
    pan = r.make_panel(tr, p, div, ["A"])
    c = np.array([0])
    f1, f22, f64, f127, f253, f1282 = i, i - 21, i - 63, i - 126, i - 252, i - 1281
    assert r.momentum_signal(pan, i, c, "m12")[0] == pytest.approx(
        (1000.0 + f22) / (1000.0 + f253) - 1)
    ok = np.array([True])
    for k, row in ((64, f64), (127, f127), (253, f253)):
        assert r.past_return(pan.tr, i, 22, k, c, ok)[0] == pytest.approx(
            (1000.0 + f22) / (1000.0 + row) - 1)
    assert r.value_signal(pan, i, c)[0] == pytest.approx(-((500.0 + f22) / (500.0 + f1282) - 1))
    assert r.yield_signal(pan, i, c)[0] == pytest.approx(3.0 / (500.0 + f1))


def test_joining_thresholds():
    pan = panel_from(np.zeros((1300, 1)) + 0.001, ["A"])
    c = np.array([0])
    # row t has t returns behind it
    assert np.isnan(r.momentum_signal(pan, 252, c, "m12")[0])
    assert np.isfinite(r.momentum_signal(pan, 253, c, "m12")[0])
    assert np.isnan(r.yield_signal(pan, 252, c)[0])
    assert np.isnan(r.value_signal(pan, 1281, c)[0])
    assert np.isfinite(r.value_signal(pan, 1282, c)[0])


def test_q_scores_ties_and_missing():
    q = r.q_scores(np.array([3.0, 1.0, np.nan, 3.0, 2.0]))
    # ranks of the four: 3.5, 1, 3.5, 2 -> 2(rank-1)/3 - 1
    assert q[[0, 1, 3, 4]] == pytest.approx([2 / 3, -1.0, 2 / 3, -1 / 3])
    assert np.isnan(q[2])
    assert np.isnan(r.q_scores(np.array([1.0, np.nan]))).all()


def test_neutral_u_by_hand():
    # z/s = 100, 0, -50; 1/s = 100, 100, 50; k = 50/250 = 0.2
    u = r.neutral_u(np.array([1.0, 0.0, -1.0]), np.array([0.01, 0.01, 0.02]))
    assert u == pytest.approx([80.0, -20.0, -60.0])


def orthogonal_returns(n: int, drift: list[float], amp: list[float]) -> np.ndarray:
    """Drift plus +-amp in patterns of period 4 or 8 that are uncorrelated over 252 rows."""
    pats = [[1, -1, 1, -1], [1, 1, -1, -1], [1, -1, -1, 1]]
    t = np.arange(n)
    return np.column_stack([drift[j] + amp[j] * np.array(pats[j % 3])[t % 4]
                            for j in range(len(amp))])


def test_small_bucket_by_hand():
    names = ["GLD", "SLV", "DBB"]
    ret = orthogonal_returns(400, [0.003, 0.002, 0.001], [0.01, 0.01, 0.02])
    pan = panel_from(ret, names)
    i = 399
    for momentum in ("m12", "blend"):
        z = r.composite(pan, i, np.arange(3), ("mom",), momentum)
        assert z == pytest.approx([1.0, 0.0, -1.0])
    w = r.tranche_target(pan, i, ("m12", "sd_252", "with_yield"), {"commodity": names})
    # diagonal covariance, one bucket: weights proportional to u = 80, -20, -60
    assert w == pytest.approx([0.5, -0.125, -0.375])


def test_two_buckets_equal_risk():
    names = ["GLD", "SLV", "DBB", "IEF", "TLT", "TIP"]
    a = orthogonal_returns(400, [0.003, 0.002, 0.001], [0.01, 0.01, 0.02])
    b = orthogonal_returns(400, [0.003, 0.002, 0.001], [0.002, 0.004, 0.004])
    pan = panel_from(np.hstack([a, b]), names)
    buckets = {"commodity": names[:3], "bond": names[3:]}
    w = r.tranche_target(pan, 399, ("m12", "sd_252", "without_yield"), buckets)
    assert np.abs(w).sum() == pytest.approx(1.0)
    cov = np.cov(pan.ret[148:400], rowvar=False, ddof=1)
    vol = [np.sqrt(w[s] @ cov[np.ix_(s, s)] @ w[s]) for s in (np.arange(3), np.arange(3, 6))]
    assert vol[0] == pytest.approx(vol[1])
    assert w[:3].sum() == pytest.approx(0.0, abs=1e-12)
    assert w[3:].sum() == pytest.approx(0.0, abs=1e-12)


def test_bucket_needs_three_names():
    pan = panel_from(orthogonal_returns(400, [0.002, 0.001], [0.01, 0.01]), ["GLD", "SLV"])
    w = r.tranche_target(pan, 399, ("m12", "sd_63", "with_yield"), {"commodity": ["GLD", "SLV"]})
    assert (w == 0).all()


def test_session_numbers_and_tranches():
    dates = pd.bdate_range("2001-01-01", "2001-03-30")
    numbers = r.session_numbers(dates)
    assert numbers[0] == 1 and numbers[dates.get_loc("2001-02-01")] == 1
    seen = []

    def target(i):
        seen.append(i)
        return np.array([float(len(seen))])

    avail_from = dates.get_loc("2001-01-09")
    orders = r.order_rows(dates, lambda i: 8 if i >= avail_from else 7, target)
    fills = [dates[o.fill] for o in orders]
    # January 2001 business days: session 11 is 15 January
    assert fills[0] == pd.Timestamp("2001-01-15")
    assert [numbers[o.fill] for o in orders[:5]] == [11, 16, 1, 6, 11]
    assert all(s == o.fill - 1 for s, o in zip(seen, orders, strict=True))
    # first fill sets all four, then one quarter at a time
    got = [o.target[0] for o in orders[:5]]
    assert got == pytest.approx([1.0, (3 * 1 + 2) / 4, (2 + 2 + 3) / 4, (1 + 2 + 3 + 4) / 4,
                                 (2 + 3 + 4 + 5) / 4])


def test_account_by_hand():
    ret = np.array([[0.0, 0.0], [0.0, 0.0], [0.10, -0.10]])
    rf = np.array([0.0, 0.0, 0.001])
    orders = [r.Order(1, np.array([0.5, -0.5]))]
    res = r.simulate(ret, rf, orders)
    assert res["turnover"][1] == pytest.approx(1.0)
    assert res["net"][1] == pytest.approx(-0.0005)
    pre = 0.05 + 0.05 + 0.5 * 0.001 - 0.5 * 0.005 / 252
    assert res["net"][2] == pytest.approx(pre)
    # a second fill on day 2 costs the distance from the drifted weights
    res2 = r.simulate(ret, rf, [*orders, r.Order(2, np.array([0.5, -0.5]))])
    drifted = np.array([0.55, -0.45]) / (1 + pre)
    turn = np.abs(np.array([0.5, -0.5]) - drifted).sum()
    assert res2["turnover"][2] == pytest.approx(turn)
    assert res2["net"][2] == pytest.approx((1 + pre) * (1 - 0.0005 * turn) - 1)


@pytest.mark.parametrize("cell", [r.CELLS[0], r.CELLS[-1], ("blend", "sd_252", "with_yield")])
def test_no_look_ahead(cell):
    pan = random_panel()
    cut = 1600
    other = random_panel(seed=2)
    mixed = r.Panel(pan.dates, pan.tickers, *[
        np.concatenate([getattr(pan, k)[:cut + 1], getattr(other, k)[cut + 1:]])
        for k in ("tr", "p", "div", "ret")], pan.nret)
    a = {o.fill: o.target for o in r.cell_orders(pan, cell)}
    b = {o.fill: o.target for o in r.cell_orders(mixed, cell)}
    early = [f for f in a if f <= cut + 1]  # data through f - 1 <= cut
    assert early and all(np.array_equal(a[f], b[f]) for f in early)
    assert any(not np.array_equal(a[f], b[f]) for f in a if f > cut + 1)
    assert all(np.abs(t).sum() <= 1 + 1e-12 and abs(t.sum()) < 1e-12 for t in a.values())
