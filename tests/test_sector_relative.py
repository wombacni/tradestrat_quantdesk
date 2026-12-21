"""Look-ahead and plumbing tests for quantdesk.strategies.sector_relative."""

from __future__ import annotations

import numpy as np
import pandas as pd
import pytest

from quantdesk.strategies import sector_relative as sr

T, N, G = 620, 60, 3


def _panel(seed=0):
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0003, 0.015, (T, N))
    C = 50 * np.exp(np.cumsum(r, axis=0))
    labels = np.repeat(np.arange(G), N // G)
    idx = pd.bdate_range("2018-01-01", periods=T)
    elig = np.ones((T, N), dtype=bool)
    return C, labels, idx, elig


def _setup(C, labels, elig):
    pan = sr.sector_panel(C, elig, labels, 252, 15)
    return pan


def test_loo_median_matches_brute_force():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(5, 30))
    x[2, 4] = np.nan
    labels = np.repeat([0, 1, 2], 10)
    peers = rng.random((5, 30)) > 0.2
    out = sr.loo_median(x, labels, peers)
    for t in range(5):
        for i in range(30):
            if not np.isfinite(x[t, i]):
                assert np.isnan(out[t, i])
                continue
            m = (labels == labels[i]) & peers[t] & np.isfinite(x[t])
            m[i] = False
            exp = np.median(x[t, m]) if m.any() else np.nan
            assert out[t, i] == pytest.approx(exp, nan_ok=True)


def test_size_rule_drops_small_sector():
    C, labels, idx, elig = _panel()
    labels = labels.copy()
    labels[:] = 0
    labels[:10] = 1          # sector 1 has 10 names: below 15
    pan = sr.sector_panel(C, elig, labels, 252, 15)
    assert not pan["ok"][:, :10].any()
    assert pan["ok"][300, 10:].all()
    assert not pan["ok"][100].any()      # less than 252 days of history


def _all_targets(C, labels, elig, idx, rows):
    pan = _setup(C, labels, elig)
    ok, base = pan["ok"], pan["base"]
    gap = np.zeros(C.shape, dtype=bool)
    gap[::7] = True
    out = {
        "a1": sr.a1_targets(C, ok, labels, gap, rows, {"L": 21, "q": 0.2}),
        "b1": sr.b1_targets(C, ok, labels, gap, rows, {"q": 0.33}),
        "b2": sr.b2_targets(sr.b2_signal(C, ok, base, labels, rows, {}), ok, gap, rows,
                            {"theta": 0.5}),
        "b0": sr.baseline_momentum_targets(C, elig, pan["hist"], gap, rows, {}),
        "r0": sr.baseline_reversal_targets(C, elig, pan["hist"], gap, rows, {}),
    }
    return out


def test_no_lookahead_future_prices_and_one_peer():
    C, labels, idx, elig = _panel()
    rows = np.arange(260, T - 1, 21)
    base = _all_targets(C, labels, elig, idx, rows)
    t0 = 450
    k = int((rows <= t0).sum())
    # 1) scramble every price after t0
    C2 = C.copy()
    rng = np.random.default_rng(9)
    C2[t0 + 1:] = C2[t0 + 1:] * np.exp(rng.normal(0, 0.3, (T - t0 - 1, N)))
    alt = _all_targets(C2, labels, elig, idx, rows)
    for name in base:
        assert np.allclose(base[name][:k], alt[name][:k]), name
    # 2) shuffle the future of one peer only
    C3 = C.copy()
    C3[t0 + 1:, 5] = rng.permutation(C3[t0 + 1:, 5])
    alt3 = _all_targets(C3, labels, elig, idx, rows)
    for name in base:
        assert np.allclose(base[name][:k], alt3[name][:k]), name
    # and the future does change later targets (the test is not vacuous)
    assert not np.allclose(base["a1"][k:], alt["a1"][k:])


def test_ineligible_name_never_enters_peer_median():
    C, labels, idx, elig = _panel()
    elig = elig.copy()
    elig[:, 7] = False
    rows = np.arange(300, T - 1, 21)
    pan = sr.sector_panel(C, elig, labels, 252, 15)
    a = sr.rel_return(C, pan["ok"], labels, rows, 21)
    C2 = C.copy()
    C2[:, 7] *= np.exp(np.cumsum(np.random.default_rng(3).normal(0, .1, T)))
    a2 = sr.rel_return(C2, pan["ok"], labels, rows, 21)
    others = [i for i in range(N) if i != 7]
    assert np.allclose(a[np.ix_(rows, others)], a2[np.ix_(rows, others)], equal_nan=True)


def test_lag_execution_and_drift():
    C, labels, idx, elig = _panel()
    rows = np.array([300, 321, 342])
    tg = np.zeros((3, N))
    tg[:, 0] = [0.5, 0.0, 0.3]
    for lag in (0, 1):
        W = sr.hold_weights(C, rows, tg, lag)
        assert W[300 + lag - 1, 0] == 0 and W[300 + lag, 0] == pytest.approx(0.5)
        # holding drifts with price
        assert W[310, 0] == pytest.approx(0.5 * C[310, 0] / C[300 + lag, 0])
        assert W[321 + lag, 0] == 0.0
        assert W[342 + lag, 0] == pytest.approx(0.3)


def test_weights_depend_only_on_data_to_signal_row():
    """Lag 1: a target set at row s is filled at s+1; changing prices after s+1 changes only the
    drift of the weights, never the share count bought at s+1."""
    C, labels, idx, elig = _panel()
    rows = np.array([300])
    tg = np.zeros((1, N))
    tg[0, :4] = 0.1
    W1 = sr.hold_weights(C, rows, tg, 1)
    C2 = C.copy()
    C2[302:] *= 1.5
    W2 = sr.hold_weights(C2, rows, tg, 1)
    assert np.allclose(W1[:302], W2[:302])
    assert W1[301, :4].sum() == pytest.approx(0.4)


def test_a1_is_dollar_and_sector_neutral():
    C, labels, idx, elig = _panel()
    rows = np.arange(300, T - 1, 21)
    pan = _setup(C, labels, elig)
    gap = np.zeros(C.shape, dtype=bool)
    tg = sr.a1_targets(C, pan["ok"], labels, gap, rows, {"L": 21, "q": 0.2})
    assert np.allclose(tg.sum(axis=1), 0.0, atol=1e-12)
    assert np.allclose(np.abs(tg).sum(axis=1), 1.0)
    for g in range(G):
        assert np.allclose(tg[:, labels == g].sum(axis=1), 0.0, atol=1e-12)


def test_a2_no_lookahead_and_hedge():
    C, labels, idx, elig = _panel()
    pan = _setup(C, labels, elig)
    rng = np.random.default_rng(5)
    E = 100 * np.exp(np.cumsum(rng.normal(0, 0.01, (T, G)), axis=0))
    etf_idx = labels.copy()
    gap = np.zeros(C.shape, dtype=bool)
    params = {"theta": 1.0, "H": 5, "exit_z": -0.25, "pos_size": 0.01, "max_pos": 40,
              "crash_sigma": 2.0, "z_days": 10, "sd_days": 60}

    def build(Cx, Ex, lag):
        z, cr = sr.a2_signals(Cx, pan["ok"], labels, params)
        return sr.a2_simulate(Cx, Ex, z, cr, gap, pan["ok"], etf_idx, params, lag)

    for lag in (0, 1):
        W = build(C, E, lag)
        t0 = 480
        C2, E2 = C.copy(), E.copy()
        C2[t0 + 1:] *= np.exp(rng.normal(0, 0.3, (T - t0 - 1, N)))
        E2[t0 + 1:] *= 1.7
        W2 = build(C2, E2, lag)
        assert np.allclose(W[:t0 + 1], W2[:t0 + 1])
        assert not np.allclose(W[t0 + 1:], W2[t0 + 1:])
        assert (W[:, :N] >= 0).all() and (W[:, N:] <= 1e-9).all()
        # every long dollar is hedged by about the same short dollar (at entry)
        assert W[:, :N].sum() > 0
        assert np.abs(W[:, N:].sum(axis=1) + W[:, :N].sum(axis=1)).max() < 0.2
        assert (np.count_nonzero(W[:, :N], axis=1) <= 40).all()
