"""Tests of bench.stats. Published values and their sources:
docs/research/next-level/bench/sources_stats.md. No real prices are used.

Slow Monte-Carlo checks (coverage and test sizes, about 15 minutes on 2 processes):
``NL_SLOW=1 pytest scripts/nl/bench/tests/test_stats.py -k slow -s``
or, printing the same tables, ``python scripts/nl/bench/tests/test_stats.py``.
"""

from __future__ import annotations

import json
import math
import os
import sys
import time
from itertools import combinations, product
from pathlib import Path

if __name__ == "__main__":  # conftest.py does this under pytest
    _root = Path(__file__).resolve().parents[4]
    sys.path[:0] = [str(_root / "scripts" / "nl"), str(_root)]
    for _v in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
        os.environ[_v] = "1"

import numpy as np
import pandas as pd
import pytest
from bench import stats as S
from scipy.signal import lfilter
from scipy.stats import chisquare, rankdata
from statsmodels.api import OLS, add_constant
from statsmodels.stats.multitest import multipletests

from quantdesk import validation

SLOW = pytest.mark.skipif(not os.environ.get("NL_SLOW"), reason="set NL_SLOW=1 (15 minutes)")


def noise(n, seed=0, mean=0.0004, sd=0.01):
    return np.random.default_rng(seed).normal(mean, sd, n)


def days(n, start="2001-01-02"):
    return pd.bdate_range(start, periods=n)


def ar1(phi, n, rng, burn=300):
    return lfilter([1.0], [1.0, -phi], rng.standard_normal(n + burn))[burn:]


# ------------------------------------------------------------------------------- inputs, Sharpe

def test_bad_input_is_refused_not_dropped():
    x = noise(100)
    x[7] = np.nan
    for call in (S.sharpe, S.block_length, S.bootstrap_sharpe, S.mean_t, S.psr, S.drawdown):
        with pytest.raises(ValueError, match="NaN or inf"):
            call(x)
    with pytest.raises(ValueError, match="first at Timestamp"):
        S.sharpe(pd.Series(x, days(100)))
    x[7] = np.inf
    with pytest.raises(ValueError, match="NaN or inf"):
        S.sharpe(x)
    a = pd.Series(noise(50), days(50))
    b = pd.Series(noise(50, 1), days(50, "2002-01-01"))
    for call in (S.bootstrap_sharpe_diff, S.newey_west_alpha, S.spanning_test, S.mix_with_base):
        with pytest.raises(ValueError, match="indexes differ"):
            call(a, b)
        with pytest.raises(ValueError, match="lengths differ"):
            call(a, b.iloc[:-1])
    # a constant that is not exact in binary must not produce a Sharpe ratio of 1e16
    flat = np.full(100, 0.001)
    assert flat.std() > 0
    for call in (S.sharpe, S.bootstrap_sharpe, S.psr, S.mean_t):
        with pytest.raises(ValueError, match="constant"):
            call(flat)


def test_sharpe():
    x = noise(1000)
    got = S.sharpe(x)
    assert got["sharpe"] == pytest.approx(x.mean() / x.std(ddof=1) * math.sqrt(252), rel=1e-14)
    assert got["sharpe"] == pytest.approx(validation.annual_sharpe(x), rel=1e-14)
    assert S.sharpe(x, ppy=365)["sharpe"] == pytest.approx(got["sharpe"] * math.sqrt(365 / 252))


# Lo (2002), Table 1: asymptotic standard errors, per period, iid returns
LO_T = (12, 24, 36, 48, 60, 125, 250, 500)
LO = {0.50: (.306, .217, .177, .153, .137, .095, .067, .047),
      0.75: (.327, .231, .189, .163, .146, .101, .072, .051),
      1.00: (.354, .250, .204, .177, .158, .110, .077, .055),
      1.25: (.385, .272, .222, .193, .172, .119, .084, .060),
      1.50: (.421, .298, .243, .210, .188, .130, .092, .065),
      1.75: (.459, .325, .265, .230, .205, .142, .101, .071),
      2.00: (.500, .354, .289, .250, .224, .155, .110, .077),
      2.25: (.542, .384, .313, .271, .243, .168, .119, .084),
      2.50: (.586, .415, .339, .293, .262, .182, .128, .091),
      2.75: (.631, .446, .364, .316, .282, .196, .138, .098),
      3.00: (.677, .479, .391, .339, .303, .210, .148, .105)}


def test_lo_table_1():
    for sr, row in LO.items():
        got = [S.lo_standard_error(t, sr, ppy=1) for t in LO_T]
        assert got == pytest.approx(row, abs=5.01e-4), sr
    assert S.lo_standard_error(2520) == pytest.approx(math.sqrt(252 / 2520))


# ------------------------------------------------------------------------------- block length

def ar1_block(phi, n):
    """Optimal stationary-bootstrap block of an AR(1): g(0) = R0 (1+phi)/(1-phi),
    G = sum |k| R(k) = 2 R0 phi / (1-phi)^2, so b = (2 G^2 / (2 g(0)^2))^(1/3) n^(1/3)."""
    return abs(2 * phi / (1 - phi ** 2)) ** (2 / 3) * n ** (1 / 3)


def test_ar1_closed_form_matches_patton_politis_white_table_1():
    table = {(0.7, 200): 11.47, (0.7, 800): 18.20, (0.1, 200): 2.01, (0.1, 800): 3.20,
             (-0.4, 200): 5.66, (-0.4, 800): 8.99}
    for (phi, n), printed in table.items():
        assert ar1_block(phi, n) == pytest.approx(printed, abs=0.01)


def test_block_length_converges_to_closed_form():
    rng = np.random.default_rng(11)
    for phi in (0.7, 0.3, -0.4):
        got = np.mean([validation.politis_white_block(ar1(phi, 100_000, rng)) for _ in range(20)])
        assert got == pytest.approx(ar1_block(phi, 100_000), rel=0.05), phi


def reference_block(x):
    """As validation.politis_white_block but mhat = FIRST lag of the insignificant run, the
    convention of np::b.star (and, by the published numbers, of Patton's code)."""
    n = len(x)
    e = x - x.mean()
    kn = max(5, int(np.ceil(np.log10(n))))
    m_max = int(np.ceil(np.sqrt(n))) + kn
    acv = np.array([e[k:] @ e[:n - k] / n for k in range(m_max + 1)])
    small = np.abs(acv[1:] / acv[0]) < 2 * np.sqrt(np.log10(n) / n)
    mhat = next((j + 1 for j in range(len(small) - kn + 1) if small[j:j + kn].all()), None)
    if mhat is None:
        mhat = int(np.nonzero(~small)[0][-1]) + 1
    m = min(2 * mhat, m_max)
    k = np.arange(-m, m + 1)
    w = np.clip(2 * (1 - np.abs(k / m)), 0, 1)
    big_g, g0 = np.sum(w * np.abs(k) * acv[np.abs(k)]), np.sum(w * acv[np.abs(k)])
    b = (big_g / g0) ** 2
    return float(np.clip(b ** (1 / 3) * n ** (1 / 3), 1, np.ceil(min(3 * np.sqrt(n), n / 3))))


def test_block_length_against_published_simulation():
    """Patton-Politis-White Table 2: mean of b_hat / b_opt over 1,000 AR(1) series. The imported
    function follows the paper's wording (mhat = last lag before the run) and is close for
    positive phi; for phi = -0.4, n = 200 it gives 2.3 where the table has 1.06, which the
    reference-code convention reproduces."""
    printed = {(0.7, 200): 0.859, (0.7, 800): 0.927, (0.1, 200): 0.959, (0.1, 800): 0.881,
               (-0.4, 200): 1.062, (-0.4, 800): 1.081}
    rng = np.random.default_rng(5)
    for (phi, n), value in printed.items():
        series = [ar1(phi, n, rng) for _ in range(1000)]
        opt = ar1_block(phi, n)
        ref = np.mean([reference_block(x) for x in series]) / opt
        ours = np.mean([validation.politis_white_block(x) for x in series]) / opt
        assert ref == pytest.approx(value, abs=0.08), (phi, n)
        if phi > 0:
            assert ours == pytest.approx(value, abs=0.11), (phi, n)
        elif n == 200:
            assert 2.0 < ours < 2.6


def test_block_length_is_the_larger_of_two():
    rng = np.random.default_rng(2)
    vol = np.exp(np.convolve(rng.standard_normal(3100), np.ones(100) / 10, "valid"))
    x = 0.01 * vol[:3000] * rng.standard_normal(3000)  # clustered volatility
    got = S.block_length(x)
    assert got["block"] == max(got["block_x"], got["block_x2"]) == got["block_x2"] > 10
    assert got["block"] == validation.auto_block_length(x)


# ------------------------------------------------------------------------------- bootstrap

def index_sharpes(x, idx, ppy=252):
    xb = x[idx]
    return xb.mean(axis=1) / xb.std(axis=1, ddof=1) * math.sqrt(ppy)


def test_blocks_fill_exactly_n_with_geometric_lengths():
    rng = np.random.default_rng(0)
    for n, b in ((1, 1), (7, 3.5), (500, 1), (500, 25.0), (500, 5000.0)):
        starts, lengths = S.draw_blocks(n, 400, b, rng)
        assert starts.shape == lengths.shape and (lengths.sum(axis=1) == n).all()
        assert lengths.min() >= 0 and starts.min() >= 0 and starts.max() < n
        assert S.blocks_to_indices(starts, lengths, n).shape == (400, n)
    _, lengths = S.draw_blocks(100_000, 20, 8.0, rng)
    full = lengths[:, :10_000].ravel()
    assert full.mean() == pytest.approx(8.0, rel=0.01)
    assert (full == 1).mean() == pytest.approx(1 / 8, rel=0.02)
    assert (full == 3).mean() == pytest.approx((7 / 8) ** 2 / 8, rel=0.03)


def test_cumulative_sums_give_the_index_value_for_the_same_blocks():
    x = noise(1500, 3)
    for b in (1.0, 2.5, 40.0, 1e6):
        starts, lengths = S.draw_blocks(len(x), 200, b, np.random.default_rng(4))
        fast, bad = S._block_sharpes(S._cumulative(x), starts, lengths, len(x), 252)
        slow = index_sharpes(x, S.blocks_to_indices(starts, lengths, len(x)))
        assert bad == 0
        assert fast == pytest.approx(slow, abs=1e-10)


@pytest.mark.parametrize("case", ["offset", "outlier", "tiny", "crash_at_start"])
def test_cumulative_sums_keep_precision(case):
    z = np.random.default_rng(1).standard_normal(6000)
    x = {"offset": 1.0 + 1e-6 * z,  # mean a million standard deviations from zero
         "outlier": np.where(np.arange(6000) == 3000, 0.5, 1e-4 * z),
         "tiny": 1e-9 * z + 1e-10,
         "crash_at_start": np.where(np.arange(6000) == 0, -0.9, 1e-4 * z + 1e-5)}[case]
    starts, lengths = S.draw_blocks(6000, 100, 5.0, np.random.default_rng(2))
    fast, _ = S._block_sharpes(S._cumulative(x), starts, lengths, 6000, 252)
    slow = index_sharpes(x, S.blocks_to_indices(starts, lengths, 6000))
    assert fast == pytest.approx(slow, rel=1e-6)


def test_same_distribution_as_exact_enumeration():
    """n = 4, mean block 2: every index sequence has probability 1/n * prod((1-p)[next] + p/n)."""
    x = np.array([0.01, -0.02, 0.05, 0.035])
    n, p = 4, 0.5
    exact: dict = {}
    for seq in product(range(n), repeat=n):
        prob = 1 / n
        for a, b in zip(seq, seq[1:], strict=False):
            prob *= (1 - p) * (b == (a + 1) % n) + p / n
        v = x[list(seq)]
        key = 0.0 if np.ptp(v) == 0 else round(float(v.mean() / v.std(ddof=1)), 8)
        exact[key] = exact.get(key, 0.0) + prob
    assert sum(exact.values()) == pytest.approx(1.0)
    b_draws = 200_000
    (got,), _ = S._draws([x], 2.0, b_draws, 7, ppy=1)
    values, counts = np.unique(np.round(got, 8), return_counts=True)
    observed = dict(zip(values.tolist(), counts.tolist(), strict=True))
    assert set(observed) <= set(exact)
    keys = sorted(exact)
    expected = np.array([exact[k] for k in keys])
    test = chisquare([observed.get(k, 0) for k in keys], expected / expected.sum() * b_draws)
    assert test.pvalue > 0.001


def test_same_distribution_as_index_version():
    rng = np.random.default_rng(9)
    x = 0.0005 + 0.01 * ar1(0.25, 750, rng)
    n_boot, block = 20_000, 8.0
    fast = S._draws([x], block, n_boot, 1, 252)[0][0]
    idx_rng = np.random.default_rng(2)
    slow = np.concatenate([index_sharpes(x, validation.stationary_bootstrap_indices(
        len(x), 1000, block, idx_rng)) for _ in range(n_boot // 1000)])
    sd = slow.std()
    assert fast.mean() == pytest.approx(slow.mean(), abs=4 * sd * math.sqrt(2 / n_boot))
    assert fast.std() == pytest.approx(sd, rel=0.03)
    q = [0.025, 0.1, 0.5, 0.9, 0.975]
    assert np.quantile(fast, q) == pytest.approx(np.quantile(slow, q), abs=0.08 * sd)
    old = validation.sharpe_ci(x, n_boot=2000, block_length=block, seed=0)
    new = S.bootstrap_sharpe(x, n_boot=2000, block=block, seed=0)
    assert new["sharpe"] == pytest.approx(old["sharpe"], rel=1e-12)
    assert new["se"] == pytest.approx(old["se"], rel=0.08)
    assert [new["lo"], new["hi"]] == pytest.approx([old["lo"], old["hi"]], abs=0.2 * sd)


def test_bootstrap_sharpe_output():
    x = noise(2520, 5)
    got = S.bootstrap_sharpe(x)
    assert got == S.bootstrap_sharpe(x) != S.bootstrap_sharpe(x, seed=1)
    assert got["lo"] < got["sharpe"] < got["hi"]
    assert got["block"] == S.block_length(x)["block"] and got["block_rule"] == "auto"
    assert got["se"] == pytest.approx(S.lo_standard_error(2520, got["sharpe"]), rel=0.15)
    assert 0 <= got["p_le_zero"] <= 1 and got["degenerate_draws"] == 0
    json.dumps(got, allow_nan=False)
    rare = np.zeros(1000)
    rare[500] = 0.02  # one trade: most draws are all zero and must score 0, not noise / noise
    out = S.bootstrap_sharpe(rare, block=20)
    assert out["degenerate_draws"] > 500 and abs(out["hi"]) < 10 and out["lo"] == 0


def test_paired_difference_uses_the_same_blocks():
    a = noise(2520, 6)
    b = a + noise(2520, 7, mean=-0.0002, sd=0.002)
    same = S.bootstrap_sharpe_diff(a, a)
    assert same["diff"] == same["lo"] == same["hi"] == same["se"] == 0
    got = S.bootstrap_sharpe_diff(a, b)
    assert got["diff"] == pytest.approx(S.sharpe(a)["sharpe"] - S.sharpe(b)["sharpe"])
    assert got["block"] == max(got["block_a"], got["block_b"])
    assert got["block_a"] == S.block_length(a)["block"]
    assert got["lo"] < got["diff"] < got["hi"]
    unpaired = math.hypot(S.bootstrap_sharpe(a)["se"], S.bootstrap_sharpe(b)["se"])
    assert got["se"] < 0.4 * unpaired  # correlation 0.98: pairing matters
    back = S.bootstrap_sharpe_diff(b, a, block=got["block"])
    assert back["diff"] == -got["diff"] and back["lo"] == pytest.approx(-got["hi"])


def test_speed():
    x = noise(6000)
    t0 = time.perf_counter()
    S.bootstrap_sharpe(x, block=10)
    S.cscv_pbo(noise(72_000).reshape(6000, 12))
    assert time.perf_counter() - t0 < 2.0  # about 0.05 s; loose for a busy machine


# ------------------------------------------------------------------------------- regressions

def regression_data(n, k, seed):
    rng = np.random.default_rng(seed)
    x = 0.01 * np.column_stack([ar1(0.2, n, rng) for _ in range(k)])
    vol = 0.005 * np.exp(0.5 * ar1(0.9, n, rng) * 0.4)
    y = 0.0002 + x @ np.linspace(0.6, 0.1, k) + vol * ar1(0.3, n, rng)
    return y, x


def hac_fit(y, design, lags):
    return OLS(y, design).fit(cov_type="HAC", use_t=True,
                              cov_kwds={"maxlags": lags, "use_correction": True})


@pytest.mark.parametrize("n,k,lags", [(60, 1, 0), (500, 1, None), (2520, 3, None),
                                      (2520, 5, 1), (6000, 2, 25)])
def test_newey_west_equals_statsmodels(n, k, lags):
    y, x = regression_data(n, k, n + k)
    used = S.default_lags(n) if lags is None else lags
    ref = hac_fit(y, add_constant(x), used)
    got = S.newey_west_alpha(y, x, lags=lags)
    assert got["lags"] == used
    assert got["alpha_per_period"] == pytest.approx(ref.params[0], abs=1e-10)
    assert got["alpha_ann"] == pytest.approx(252 * ref.params[0], abs=1e-8)
    assert got["se_alpha_ann"] == pytest.approx(252 * ref.bse[0], rel=1e-8)
    assert got["t_alpha"] == pytest.approx(ref.tvalues[0], rel=1e-8)
    assert got["p_alpha"] == pytest.approx(ref.pvalues[0], rel=1e-8)
    assert list(got["betas"].values()) == pytest.approx(ref.params[1:], abs=1e-10)
    assert list(got["t_betas"].values()) == pytest.approx(ref.tvalues[1:], rel=1e-8)
    assert got["r2"] == pytest.approx(ref.rsquared, abs=1e-10)
    m = hac_fit(y, np.ones(n), used)
    mean = S.mean_t(y, lags=lags)
    assert (mean["t"], mean["p"]) == pytest.approx((m.tvalues[0], m.pvalues[0]), rel=1e-8)


def test_newey_west_names_and_lag_rule():
    y, x = regression_data(300, 2, 1)
    idx = days(300)
    got = S.newey_west_alpha(pd.Series(y, idx), pd.DataFrame(x, idx, ["MKT", "SMB"]))
    assert list(got["betas"]) == ["MKT", "SMB"]
    assert [S.default_lags(n) for n in (100, 1260, 2520, 6000)] == [4, 7, 8, 9]
    with pytest.raises(ValueError, match="collinear"):
        S.newey_west_alpha(y, np.column_stack([x[:, 0], 2 * x[:, 0]]))


@pytest.mark.parametrize("k", [1, 3])
def test_spanning_equals_statsmodels(k):
    y, x = regression_data(1500, k, 20 + k)
    got = S.spanning_test(y, x)
    lags = S.default_lags(1500)
    r_mat = np.zeros((2, k + 1))
    r_mat[0, 0] = 1
    r_mat[1, 1:] = 1
    joint = hac_fit(y, add_constant(x), lags).wald_test((r_mat, [0, 1]), use_f=True, scalar=True)
    assert got["f_joint"] == pytest.approx(float(joint.fvalue), rel=1e-8)
    assert got["p_joint"] == pytest.approx(float(joint.pvalue), rel=1e-6, abs=1e-12)
    second = hac_fit(y, x, lags).wald_test((np.ones((1, k)), [1]), use_f=True, scalar=True)
    assert got["f_stepdown_delta"] == pytest.approx(float(second.fvalue), rel=1e-8)
    assert got["t_alpha"] == pytest.approx(S.newey_west_alpha(y, x)["t_alpha"], rel=1e-12)
    # exact iid-normal statistics of Kan & Zhou against ordinary F tests
    plain = OLS(y, add_constant(x)).fit()
    assert got["kz_f1"] == pytest.approx(float(plain.f_test((r_mat[:1], [0])).fvalue), rel=1e-8)
    assert got["kz_joint"] == pytest.approx(float(plain.f_test((r_mat, [0, 1])).fvalue), rel=1e-8)
    restricted = OLS(y, x).fit().f_test((np.ones((1, k)), [1]))
    assert got["kz_f2"] == pytest.approx(float(restricted.fvalue), rel=1e-8)


def test_spanning_delta_is_not_a_sharpe_improvement():
    spy = noise(2520, 8)
    useless = noise(2520, 9, mean=0.0, sd=0.003)
    useless -= useless.mean()  # no return at all
    with pytest.raises(ValueError, match="exact fit"):
        S.spanning_test(2 * spy, spy)
    got = S.spanning_test(useless, spy)
    assert got["p_alpha"] > 0.9
    assert got["p_joint"] < 1e-6 and got["p_stepdown_delta"] < 1e-6  # lowers variance only


# ------------------------------------------------------------------- probabilistic / deflated

def test_psr_example_of_bailey_and_lopez_de_prado():
    # monthly fund: SR 0.458, skew -2.448, kurtosis 10.164; printed 0.913, 0.982, 0.953
    sr = 0.458 * math.sqrt(12)
    assert S.psr_from_moments(sr, 24, -2.448, 10.164, ppy=12) == pytest.approx(0.913, abs=5e-4)
    assert S.psr_from_moments(sr, 24, 0, 3, ppy=12) == pytest.approx(0.982, abs=5e-4)
    assert S.psr_from_moments(sr, 36, -2.448, 10.164, ppy=12) == pytest.approx(0.953, abs=6e-4)


# MinTRL in years at 95% (rows: observed Sharpe; columns: benchmark 0, 0.5, 1, ...), annualised
MINTRL_HEAD = {1: (2.71, 10.85), 2: (.69, 1.22, 2.73, 10.91), 3: (.31, .44, .69, 1.23),
               5: (.12, .14, .18, .24)}
MINTRL = {
    ("daily", 250, 0, 3): MINTRL_HEAD,
    ("weekly", 52, 0, 3): {1: (2.75, 10.95), 2: (.72, 1.27, 2.83, 11.26),
                           3: (.35, .49, .75, 1.33), 5: (.15, .18, .23, .29)},
    ("monthly", 12, 0, 3): {1: (2.90, 11.36), 2: (.87, 1.49, 3.24, 12.71),
                            3: (.50, .68, 1.01, 1.74), 5: (.30, .36, .43, .53)},
    ("monthly_hfr", 12, -0.72, 5.78): {1: (3.62, 14.23), 2: (1.31, 2.26, 4.99, 19.72),
                                       3: (.84, 1.17, 1.79, 3.11), 5: (.57, .69, .85, 1.08)},
}


def test_minimum_track_record_tables():
    for (name, ppy, g3, g4), rows in MINTRL.items():
        for sr, row in rows.items():
            for j, printed in enumerate(row):
                got = S.min_track_record_from_moments(sr, g3, g4, 0.5 * j, ppy=ppy)
                assert got["years_required"] == pytest.approx(printed, abs=5.1e-3), (name, sr, j)
    never = S.min_track_record_from_moments(0.5, 0, 3, 0.5)
    assert never["years_required"] == math.inf and never["reason"]


def test_min_track_record_is_where_psr_reaches_the_confidence():
    x = noise(1000, 12, mean=0.001)
    got = S.min_track_record(x, sr_star=0.2)
    p = S.psr(x, 0.2)
    n = got["n_obs_required"]
    assert S.psr_from_moments(p["sharpe"], n, p["skew"], p["kurtosis"], 0.2) == pytest.approx(0.95)


def test_deflated_sharpe_example_of_the_paper():
    # SR 2.5, 5 years of 250 days, skew -3, kurtosis 10, V = 1/2: SR0 0.1132, DSR 0.9004
    def deflated(n_trials, g3=-3, g4=10):
        sr0 = S.expected_max_sharpe(0.5, n_trials, ppy=250)
        return sr0, S.psr_from_moments(2.5, 1250, g3, g4, sr0["sr0"], ppy=250)

    sr0, value = deflated(100)
    assert sr0["sr0_per_period"] == pytest.approx(0.1132, abs=5e-5)
    assert value == pytest.approx(0.9004, abs=5e-5)
    assert deflated(46)[1] == pytest.approx(0.9505, abs=5e-5)
    assert deflated(88, 0, 3)[1] == pytest.approx(0.9505, abs=5e-5)
    assert deflated(89, 0, 3)[1] < 0.9505


def test_dsr_and_psr_on_series():
    x = noise(1260, 13, mean=0.0006)
    trials = [0.1, 0.5, 0.9, 1.3]
    got = S.dsr(x, trials)
    assert got["trial_sharpe_var"] == pytest.approx(np.var(trials, ddof=1))
    assert got["sr0"] == S.expected_max_sharpe(np.var(trials, ddof=1), 4)["sr0"]
    p = S.psr(x, got["sr0"])
    assert got["dsr"] == p["psr"] < S.psr(x)["psr"]
    old = validation.probabilistic_sharpe(pd.Series(x))
    assert S.psr(x)["psr"] == pytest.approx(old, abs=1e-14)
    assert S.dsr(x, trials, n_trials=100)["dsr"] < got["dsr"]
    assert S.dsr(x, [0.7])["dsr"] == S.psr(x)["psr"]  # one trial: hurdle 0
    assert S.dsr(x, n_trials=1)["sr0"] == 0
    assert S.dsr(x, n_trials=50, trial_var=0.3)["sr0"] > 0
    for bad in ({"n_trials": 100}, {"trial_sharpes": [0.7], "n_trials": 100}, {}):
        with pytest.raises(ValueError):
            S.dsr(x, **bad)
    with pytest.raises(ValueError, match="NaN"):
        S.dsr(x, [0.5, np.nan, 1.0])
    with pytest.raises(ValueError, match="non-excess"):
        S.psr_from_moments(6.0, 100, 2.0, 0.0, ppy=1)


def test_expected_max_sharpe_against_simulated_maxima():
    rng = np.random.default_rng(3)
    for n in (10, 100, 1000):
        sim = rng.standard_normal((20_000, n)).max(axis=1).mean()
        assert S.expected_max_sharpe(1.0, n)["sr0"] == pytest.approx(sim, rel=0.03)


# ------------------------------------------------------------------------------- CSCV / PBO

def brute_pbo(m, blocks):
    """The paper's algorithm 2.3 with plain loops."""
    size = len(m) // blocks
    m = m[len(m) - size * blocks:]
    parts = np.split(m, blocks)
    n = m.shape[1]
    logits, losses, pairs = [], [], []
    for c in combinations(range(blocks), blocks // 2):
        ins = np.vstack([parts[i] for i in c])
        out = np.vstack([parts[i] for i in range(blocks) if i not in c])
        a, b = (z.mean(0) / z.std(0, ddof=1) * math.sqrt(252) for z in (ins, out))
        best = int(np.argmax(a))
        omega = rankdata(b)[best] / (n + 1)
        logits.append(math.log(omega / (1 - omega)))
        losses.append(b[best] < 0)
        pairs.append((a[best], b[best]))
    pairs = np.array(pairs)
    slope, intercept = np.polyfit(pairs[:, 0], pairs[:, 1], 1)
    return {"pbo": np.mean(np.array(logits) <= 0), "logit_median": np.median(logits),
            "prob_loss": np.mean(losses), "slope": slope, "intercept": intercept}


@pytest.mark.parametrize("blocks,cells,rows", [(4, 3, 101), (8, 5, 403), (10, 12, 1000)])
def test_cscv_equals_plain_loops(blocks, cells, rows):
    m = np.random.default_rng(cells).normal(0.0002, 0.01, (rows, cells))
    got, ref = S.cscv_pbo(m, blocks), brute_pbo(m, blocks)
    for key, value in ref.items():
        assert got[key] == pytest.approx(value, abs=1e-9), key
    assert got["rows_dropped"] == rows % blocks
    assert got["n_splits"] == math.comb(blocks, blocks // 2)


def test_cscv_noise_signal_order_and_ties():
    rng = np.random.default_rng(4)
    # pure noise: about one half (single data sets scatter widely)
    pbos = [S.cscv_pbo(rng.normal(0, 0.01, (504, 8)), 8)["pbo"] for _ in range(150)]
    assert np.mean(pbos) == pytest.approx(0.5, abs=0.07)
    m = rng.normal(0, 0.01, (2016, 8))
    m[:, 3] += 0.002  # one cell with a real edge
    got = S.cscv_pbo(m)
    assert got["n_splits"] == 12870 and got["pbo"] == 0 and got["prob_loss"] == 0
    assert got == S.cscv_pbo(m[:, [5, 3, 0, 1, 2, 4, 7, 6]])  # order of the cells is irrelevant
    assert got == S.cscv_pbo(pd.DataFrame(m))
    # identical columns: no crash; all equal means the pick is always the median
    same = S.cscv_pbo(np.repeat(m[:, :1], 4, axis=1))
    assert same["pbo"] == 1 and same["share_at_median"] == 1 and same["n_distinct_cells"] == 1
    assert same["logit_median"] == 0
    twin = S.cscv_pbo(np.column_stack([m, m[:, 3]]))
    assert twin["n_distinct_cells"] == 8 and twin["pbo"] == 0
    flat = S.cscv_pbo(np.column_stack([m[:, 3], np.full(2016, 0.001), np.zeros(2016)]))
    assert flat["pbo"] == 0 and math.isfinite(flat["slope"])
    with pytest.raises(ValueError):
        S.cscv_pbo(m[:, :1])
    with pytest.raises(ValueError, match="even"):
        S.cscv_pbo(m, 15)


# ------------------------------------------------------------------- power and multiplicity

def test_min_detectable_sharpe():
    got = S.min_detectable_sharpe(0.3)
    assert got["factor"] == pytest.approx(1.959964 + 0.841621, abs=1e-6)
    assert got["mds"] == pytest.approx(0.3 * got["factor"])
    x = noise(2520, 14)
    both = S.min_detectable_sharpe(x)
    assert both["se_lo"] == pytest.approx(math.sqrt(252 / 2520))
    assert both["mds_lo"] == pytest.approx(0.886, abs=1e-3)  # 10 years cannot see below 0.89
    assert both["se_bootstrap"] == S.bootstrap_sharpe(x)["se"]


# Benjamini & Hochberg (1995), section 3.2: at q = 0.05 four rejections (Bonferroni: three)
BH_P = [0.0001, 0.0004, 0.0019, 0.0095, 0.0201, 0.0278, 0.0298, 0.0344, 0.0459, 0.3240,
        0.4262, 0.5719, 0.6528, 0.7590, 1.000]


def test_benjamini_hochberg_original_example():
    got = S.benjamini_hochberg(BH_P, q=0.05)
    assert got["rejected"] == [True] * 4 + [False] * 11
    assert got["n_rejected"] == 4 and got["p_threshold"] == 0.0095
    assert got["critical_value"] == pytest.approx(4 * 0.05 / 15)
    assert sum(p <= 0.05 / 15 for p in BH_P) == 3


def test_benjamini_hochberg_against_statsmodels():
    rng = np.random.default_rng(6)
    for m in (1, 7, 40):
        p = np.round(rng.uniform(0, 1, m) ** 3, 3)
        ref = multipletests(p, alpha=0.1, method="fdr_bh")
        got = S.benjamini_hochberg(p)
        assert got["rejected"] == ref[0].tolist()
        assert got["p_adjusted"] == pytest.approx(ref[1])
    named = S.benjamini_hochberg({"b": 0.9, "a": 0.001})
    assert named["rejected"] == {"b": False, "a": True} and named["q"] == 0.10
    assert S.benjamini_hochberg([0.5, 0.6])["n_rejected"] == 0
    assert S.benjamini_hochberg(pd.Series({"b": 0.9, "a": 0.001})) == named
    with pytest.raises(ValueError):
        S.benjamini_hochberg([0.1, np.nan])


# ------------------------------------------------------------------------------- mixing

def pair(n=700):
    idx = days(n)
    return pd.Series(noise(n, 30), idx), pd.Series(noise(n, 31, sd=0.02), idx)


@pytest.mark.parametrize("rebalance", ["M", "D", 7])
def test_mix_uses_only_data_through_t_minus_2(rebalance):
    base, cand = pair()
    full = S.mix_with_base(base, cand, rebalance=rebalance)["weights"]
    for t in range(280, 330):  # every position relative to two month ends
        scr_b, scr_c = base.copy(), cand.copy()
        scr_b.iloc[t - 1:] = noise(700 - t + 1, 99, sd=0.05)
        scr_c.iloc[t - 1:] = noise(700 - t + 1, 98, sd=0.001)
        other = S.mix_with_base(scr_b, scr_c, rebalance=rebalance)["weights"]
        pd.testing.assert_frame_equal(other.iloc[:t + 1], full.iloc[:t + 1])
        cut = S.mix_with_base(base.iloc[:t], cand.iloc[:t], rebalance=rebalance)["weights"]
        pd.testing.assert_frame_equal(cut, full.iloc[:t])


def test_mix_weights_and_timing():
    base, cand = pair()
    got = S.mix_with_base(base, cand)
    w = got["weights"]
    assert np.allclose(w.sum(axis=1), 1) and (w >= 0).all().all()
    assert (w.iloc[:got["n_warmup"]] == 0.5).all().all() and got["n_warmup"] >= 253
    pd.testing.assert_series_equal(got["mix"], w["base"] * base + w["cand"] * cand,
                                   check_names=False)
    # weights change only on the 2nd trading day of a month: decided at the last close of the
    # month before, traded at the close of the 1st day
    changed = w.index[w["cand"].diff().fillna(0).abs() > 0]
    second = w.groupby(w.index.to_period("M")).apply(lambda g: g.index[1] if len(g) > 1 else None)
    assert set(changed) <= set(second.dropna())
    d = base.index.get_loc(changed[3]) - 2
    assert base.index[d].month != base.index[d + 1].month
    sb, sc = base.iloc[d - 251:d + 1].std(), cand.iloc[d - 251:d + 1].std()
    assert w.loc[changed[3], "cand"] == pytest.approx((1 / sc) / (1 / sc + 1 / sb), rel=1e-10)
    assert w["cand"].iloc[-1] == pytest.approx(1 / 3, abs=0.05)  # twice as volatile
    daily = S.mix_with_base(base.to_numpy(), cand.to_numpy(), window=20, rebalance="D")
    d = 100
    sb, sc = base.iloc[d - 19:d + 1].std(), cand.iloc[d - 19:d + 1].std()
    assert daily["weights"]["cand"].iloc[d + 2] == pytest.approx(sb / (sb + sc), rel=1e-10)
    assert daily["n_warmup"] == 21
    fixed = S.mix_with_base(base, cand, weight=0.2)
    assert fixed["rule"] == "fixed" and (fixed["weights"]["cand"] == 0.2).all()
    assert (S.mix_with_base(base, cand, rule="equal")["weights"] == 0.5).all().all()
    idle = cand.copy()
    idle.iloc[:400] = 0.0
    out = S.mix_with_base(base, idle)
    assert out["n_undefined_decisions"] > 0 and out["weights"]["cand"].iloc[300] == 0.5
    with pytest.raises(ValueError, match="DatetimeIndex"):
        S.mix_with_base(base.to_numpy(), cand.to_numpy())


# ------------------------------------------------------------------------------- description

def test_drawdown_by_hand():
    r = pd.Series([0.10, -0.20, -0.10, 0.50, -0.05, 0.02], days(6))
    got = S.drawdown(r)
    assert got["depth"] == pytest.approx(0.8 * 0.9 - 1)
    assert (got["peak"], got["trough"], got["recovery"]) == tuple(
        d.strftime("%Y-%m-%d") for d in (r.index[0], r.index[2], r.index[3]))
    assert got["longest_underwater_days"] == 2
    assert got["share_underwater"] == pytest.approx(4 / 6)
    assert got["depth"] == pytest.approx(((1 + r).cumprod() / (1 + r).cumprod().cummax() - 1).min())
    first = S.drawdown(np.array([-0.5, 0.1]))  # loss on day one counts, from the starting capital
    assert (first["depth"], first["peak"], first["trough"], first["recovery"]) == (-0.5, None, 0,
                                                                                  None)
    assert first["longest_underwater_days"] == 2
    assert S.drawdown(np.array([0.01, 0.02]))["depth"] == 0


def test_year_and_subperiod_tables():
    idx = days(800)
    x, rf = pd.Series(noise(800, 40), idx), pd.Series(0.0001, idx)
    got = S.year_table(x, rf)
    y = x[x.index.year == 2002]
    assert got["2002"]["days"] == len(y)
    assert got["2002"]["excess"] == pytest.approx((1 + y).prod() - 1)
    assert got["2002"]["return"] == pytest.approx((1 + y + 0.0001).prod() - 1)
    assert got["2002"]["sharpe"] == pytest.approx(S.sharpe(y)["sharpe"])
    assert got["2002"]["volatility"] == pytest.approx(y.std() * math.sqrt(252))
    assert got["2002"]["max_drawdown"] == S.drawdown(y + 0.0001)["depth"]
    assert math.isnan(S.year_table(x)["2002"]["return"])
    parts = S.subperiod_table(x)
    assert list(parts) == ["1", "2", "3"] and sum(p["days"] for p in parts.values()) == 800
    assert parts["1"]["start"] == "2001-01-02"
    cut = S.subperiod_table(x, boundaries=["2002-01-01", "2003-01-01"])
    assert cut["2"]["start"].startswith("2002") and cut["2"]["days"] == len(y)
    assert cut["2"]["sharpe"] == pytest.approx(got["2002"]["sharpe"])


def test_year_share_and_best_days():
    idx = pd.to_datetime(["2001-01-02", "2001-01-03", "2002-01-02", "2002-01-03"])
    x = pd.Series([0.10, 0.10, -0.05, 0.05], idx)
    got = S.year_share(x)
    logs = np.log1p(x.to_numpy())
    assert got["year"] == "2001"
    assert got["year_share"] == pytest.approx(logs[:2].sum() / logs.sum()) and got["year_share"] > 1
    lost = S.year_share(-x)
    assert math.isnan(lost["year_share"]) and "not positive" in lost["reason"]
    best = S.drop_best_days(x, k=2)
    assert best["total"] == pytest.approx(np.prod(1 + x) - 1)
    assert best["total_without"] == pytest.approx(0.95 * 1.05 - 1)
    assert best["dropped"] == ["2001-01-02", "2001-01-03"]


def engine_daily(cost, n=500):
    rng = np.random.default_rng(50)
    pre = rng.normal(0.0006, 0.01, n)
    rf = np.full(n, 0.0001)
    cost = cost * rng.uniform(0, 1, n)
    return pre, pd.DataFrame({"net": (1 + pre) * (1 - cost) - 1, "cost": cost, "rf": rf,
                              "turnover": cost / 2e-4}, days(n))


def test_cost_break_even_and_turnover():
    pre, daily = engine_daily(0.0004)
    got = S.cost_break_even(daily, cost_bps=2.0)
    k = got["multiple"]
    at_k = (1 + pre) * (1 - k * daily["cost"].to_numpy()) - 1 - daily["rf"].to_numpy()
    assert at_k.mean() == pytest.approx(0, abs=1e-15)
    assert k > 0 and got["bps_per_side"] == pytest.approx(2 * k)
    assert got["mean_excess_ann"] == pytest.approx((daily.net - daily.rf).mean() * 252)
    free = S.cost_break_even(engine_daily(0.0)[1])
    assert free["multiple"] == math.inf and "no trading costs" in free["reason"]
    loser = S.cost_break_even(daily.assign(net=daily.net - 0.01))
    assert loser["multiple"] < 0 and "before trading costs" in loser["reason"]
    turn = S.turnover_year(daily)
    assert turn["turnover_year"] == pytest.approx(daily.turnover.mean() * 252)
    assert set(turn["by_year"]) == {"2001", "2002"}
    assert S.turnover_year(daily["turnover"])["turnover_year"] == turn["turnover_year"]


def test_top_names_share():
    c = {"A": 0.5, "B": 0.3, "C": -0.2, "D": 0.1}
    got = S.top_names_share(c, k=2)
    assert got["top_share"] == pytest.approx(0.8 / 0.7)
    assert got["share_of_gross_gains"] == pytest.approx(0.8 / 0.9)
    assert list(got["top_names"]) == ["A", "B"]
    lost = S.top_names_share({"A": 0.1, "B": -0.5})
    assert math.isnan(lost["top_share"]) and lost["reason"]


def test_results_are_json_safe():
    idx = days(600)
    x, y = pd.Series(noise(600, 60), idx), pd.Series(noise(600, 61), idx)
    results = [S.sharpe(x), S.block_length(x), S.bootstrap_sharpe(x, 200),
               S.bootstrap_sharpe_diff(x, y, 200), S.newey_west_alpha(x, y), S.mean_t(x),
               S.psr(x), S.dsr(x, [0.1, 0.4]), S.min_track_record(x),
               S.cscv_pbo(np.column_stack([x, y])), S.min_detectable_sharpe(x, n_boot=200),
               S.benjamini_hochberg([0.01, 0.5]), S.spanning_test(x, y), S.year_table(x),
               S.subperiod_table(x), S.year_share(x), S.drop_best_days(x), S.drawdown(x),
               S.expected_max_sharpe(0.2, 10), S.top_names_share({"a": -1.0})]
    for out in results:
        assert isinstance(out, dict)
        json.dumps(validation.json_safe(out), allow_nan=False)


# ------------------------------------------------------------------------------- Monte Carlo

T_SIM, TRUE_SHARPES = 2520, (0.0, 0.5)
GARCH = {"alpha": 0.08, "beta": 0.90, "nu": 6}  # fourth moment finite, barely
DGPS = ("iid_normal", "iid_t4", "garch_t6", "ar1_+0.2", "ar1_-0.1")


def garch_t(rng, n_series, n, alpha=GARCH["alpha"], beta=GARCH["beta"], nu=GARCH["nu"], burn=500):
    """(n_series, n) GARCH(1,1) with standardised Student t innovations, unit variance."""
    z = rng.standard_t(nu, (n_series, n + burn)) * math.sqrt((nu - 2) / nu)
    h = np.ones(n_series)
    out = np.empty_like(z)
    for i in range(n + burn):
        out[:, i] = np.sqrt(h) * z[:, i]
        h = (1 - alpha - beta) + alpha * out[:, i] ** 2 + beta * h
    return out[:, burn:]


def simulate(name, rng, reps, n=T_SIM):
    """(reps, n) series with mean 0 and unit unconditional variance."""
    if name == "iid_normal":
        return rng.standard_normal((reps, n))
    if name == "iid_t4":
        return rng.standard_t(4, (reps, n)) / math.sqrt(2)
    if name == "garch_t6":
        return garch_t(rng, reps, n)
    phi = float(name.split("_")[1])
    e = rng.standard_normal((reps, n + 300))
    return lfilter([1.0], [1.0, -phi], e, axis=1)[:, 300:] * math.sqrt(1 - phi ** 2)


def coverage_cell(args):
    name, true_sr, reps, seed = args
    rng = np.random.default_rng(seed)
    x = 0.01 * (simulate(name, rng, reps) + true_sr / math.sqrt(252))
    out = [S.bootstrap_sharpe(v, seed=i) for i, v in enumerate(x)]
    lo, hi = (np.array([o[k] for o in out]) for k in ("lo", "hi"))
    est = np.array([o["sharpe"] for o in out])
    return {"dgp": name, "sharpe": true_sr, "reps": reps,
            "coverage": float(((lo <= true_sr) & (true_sr <= hi)).mean()),
            "lo_above_truth": float((lo > true_sr).mean()),
            "hi_below_truth": float((hi < true_sr).mean()),
            "sd_of_estimate": float(est.std()), "mean_se": float(np.mean([o["se"] for o in out])),
            "mean_block": float(np.mean([o["block"] for o in out]))}


def pair_sample(name, rng, reps):
    """Two series with the same true Sharpe 0.5 (the second with other volatility)."""
    mu = 0.5 / math.sqrt(252)
    if name.startswith("iid"):
        rho = float(name.split("_")[1])
        a, e = rng.standard_normal((2, reps, T_SIM))
        b = rho * a + math.sqrt(1 - rho ** 2) * e
    else:  # common GARCH factor plus own GARCH noise, correlation 0.7
        f, ea, eb = (garch_t(rng, reps, T_SIM) for _ in range(3))
        a = math.sqrt(0.7) * f + math.sqrt(0.3) * ea
        b = math.sqrt(0.7) * f + math.sqrt(0.3) * eb
    return 0.01 * (a + mu), 0.005 * (b + mu)


PAIRS = ("iid_0.3", "iid_0.9", "garch_0.7")


def pair_cell(args):
    name, reps, seed = args
    a, b = pair_sample(name, np.random.default_rng(seed), reps)
    out = [S.bootstrap_sharpe_diff(u, v, seed=i) for i, (u, v) in enumerate(zip(a, b, strict=True))]
    lo, hi = (np.array([o[k] for o in out]) for k in ("lo", "hi"))
    return {"case": name, "reps": reps, "size_two_sided": float(((lo > 0) | (hi < 0)).mean()),
            "lo_above_0": float((lo > 0).mean())}


def alpha_cell(args):
    """y = beta f + e, true alpha 0 (beta = 0.5, or 1 for the spanning tests)."""
    name, n, reps, seed = args
    rng = np.random.default_rng(seed)
    hit = dict.fromkeys(("alpha_5pct", "alpha_positive_2.5pct", "hk_joint_5pct",
                         "stepdown_delta_5pct"), 0)
    for lo in range(0, reps, 1000):
        r = min(1000, reps - lo)
        if name == "iid":
            f, e = rng.standard_normal((2, r, n))
        elif name == "garch":
            f, e = garch_t(rng, r, n), garch_t(rng, r, n)
        else:  # residual volatility moves with the factor's volatility
            f = garch_t(rng, r, n)
            e = np.abs(f) * rng.standard_normal((r, n))
        for i in range(r):
            x = 0.01 * f[i]
            got = S.newey_west_alpha(0.5 * x + 0.008 * e[i], x)
            span = S.spanning_test(x + 0.008 * e[i], x)
            hit["alpha_5pct"] += got["p_alpha"] < 0.05
            hit["alpha_positive_2.5pct"] += got["p_alpha"] < 0.05 and got["t_alpha"] > 0
            hit["hk_joint_5pct"] += span["p_joint"] < 0.05
            hit["stepdown_delta_5pct"] += span["p_stepdown_delta"] < 0.05
    return {"errors": name, "T": n, "reps": reps, **{k: v / reps for k, v in hit.items()}}


def run_cells(func, cells):
    from concurrent.futures import ProcessPoolExecutor

    with ProcessPoolExecutor(max_workers=2) as pool:
        return list(pool.map(func, cells))


def coverage_cells(reps=2000):
    return [(d, s, reps, 100 + i) for i, (d, s) in enumerate(product(DGPS, TRUE_SHARPES))]


def pair_cells(reps=2000):
    return [(name, reps, 200 + i) for i, name in enumerate(PAIRS)]


def alpha_cells(reps=10_000):
    return [(e, n, reps, 300 + i) for i, (e, n) in
            enumerate(product(("iid", "garch", "factor_vol"), (504, 2520)))]


@SLOW
def test_slow_coverage_of_the_sharpe_interval():
    for row in run_cells(coverage_cell, coverage_cells()):
        print(row)
        assert 0.90 < row["coverage"] < 0.98, row


@SLOW
def test_slow_size_of_the_paired_test():
    for row in run_cells(pair_cell, pair_cells()):
        print(row)
        assert row["size_two_sided"] < 0.09, row


@SLOW
def test_slow_size_of_the_alpha_test():
    for row in run_cells(alpha_cell, alpha_cells()):
        print(row)
        assert row["alpha_5pct"] < 0.09, row


if __name__ == "__main__":
    for func, cells in ((coverage_cell, coverage_cells()), (pair_cell, pair_cells()),
                        (alpha_cell, alpha_cells())):
        t0 = time.time()
        for row in run_cells(func, cells):
            print(json.dumps({k: round(v, 4) if isinstance(v, float) else v
                              for k, v in row.items()}), flush=True)
        print(f"# {func.__name__}: {time.time() - t0:.0f} s", flush=True)
