# ruff: noqa: E501
"""The trend and turning-point toolkit on made-up prices: does each tool do what its description says,
and does none of them know the future?"""

import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

REPO = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO / "scripts/nl"))

from trend_toolkit import SETTINGS, exposure, measure, names, neighbours, state  # noqa: E402
from trend_toolkit.changepoint import _two_sided, bocpd_up, cusum_limit  # noqa: E402
from trend_toolkit.common import frame  # noqa: E402
from trend_toolkit.ensembles import quarters_state  # noqa: E402
from trend_toolkit.execution import daily, quarters  # noqa: E402
from trend_toolkit.filters import l1_trend, largest_penalty, second_difference  # noqa: E402
from trend_toolkit.regimes import fit_hmm, hmm_probability, jump_states  # noqa: E402
from trend_toolkit.registry import needs  # noqa: E402

FOLLOW = [  # tools whose state says "the market is falling"
    "ten_month", "sma_200", "sma_50_200", "ema_10_50", "ema_20_100", "ema_50_200", "kama", "vidya",
    "tsmom_12", "tsmom_multi", "present", "turn_blend", "donchian", "donchian_ens", "keltner",
    "bollinger", "slope_t", "bocpd", "kalman", "hp_filter", "l1_filter", "filter_rule", "high52",
    "grossman_zhou", "climax", "speeds", "speeds_crash", "turn_126_21", "turn_daily", "present_crash",
    "two_key", "vote", "cusum", "page_hinkley", "hma", "frama", "supertrend",
]  # fmt: skip
QUICK = [  # out before the low of a five-week crash
    "ema_10_50", "ema_20_100", "kama", "donchian", "keltner", "bollinger", "supertrend", "vol_shock",
    "filter_rule", "high52", "speeds_crash", "present_crash", "two_key", "zlema", "macd", "frama",
]  # fmt: skip
SLOW = ["tsmom_12", "sma_50_200", "ema_50_200", "slope_t"]
STAY = ["two_key", "filter_rule", "high52", "vol_shock"]


def path(moves, seed=0, vol=0.008):
    """Prices from (sessions, total log move) pieces plus daily noise that sums to zero per piece."""
    rng = np.random.default_rng(seed)
    r = []
    for n, total in moves:
        z = rng.standard_normal(n) * vol
        r.append(z - z.mean() + total / n)
    return bars(np.concatenate(r), seed)


def bars(r, seed=0, start="1990-01-01"):
    rng = np.random.default_rng(seed + 99)
    c = np.exp(np.cumsum(r)) * 100
    prev = np.concatenate([[c[0]], c[:-1]])
    wide = np.abs(rng.standard_normal((2, len(c)))) * 0.004
    ix = pd.bdate_range(start, periods=len(c))
    d = frame(
        pd.Series(c, ix), high=np.maximum(c, prev) * (1 + wide[0]), low=np.minimum(c, prev) * (1 - wide[1]),
        open_=prev, volume=np.exp(rng.standard_normal(len(c)) * 0.3 + 10),
    )  # fmt: skip
    d["ret"] = np.expm1(np.concatenate([[0.0], np.diff(np.log(c))]))
    return d


def walk(n, seed, drift=0.0003, vol=0.01):
    """Random walk with volatility that clusters (GARCH) and fat tails."""
    rng = np.random.default_rng(seed)
    z = rng.standard_t(6, n) / np.sqrt(1.5)
    h, r = vol**2, np.empty(n)
    for i in range(n):
        r[i] = drift + np.sqrt(h) * z[i]
        h = vol**2 * 0.01 + 0.08 * (r[i] - drift) ** 2 + 0.91 * h
    return bars(r, seed)


@pytest.fixture(scope="module")
def slow_bear():
    return path([(1400, 0.9), (420, -0.65), (300, 0.45)], seed=1)


@pytest.fixture(scope="module")
def crash():
    return path([(1400, 1.5), (24, -0.40), (120, 0.42), (200, 0.12)], seed=2, vol=0.005)


# ---------------------------------------------------------------------------- behaviour


@pytest.mark.parametrize("name", FOLLOW)
def test_slow_bear_market_is_noticed(slow_bear, name):
    s = state(name, slow_bear)["state"].to_numpy()
    rise, late_fall = s[700:1400].mean(), s[1600:1820].mean()
    assert rise > late_fall + 0.3, (rise, late_fall)
    assert rise > 0.4  # short channels sit out part of every noisy rise


@pytest.mark.parametrize("name", QUICK)
def test_quick_tools_leave_before_the_low_of_a_crash(crash, name):
    s = state(name, crash)["state"].to_numpy()
    assert s[1400:1422].min() < 0.75


@pytest.mark.parametrize("name", SLOW)
def test_slow_tools_leave_later_than_quick_ones(crash, name):
    def first_out(n):
        s = state(n, crash)["state"].to_numpy()[1400:1500]
        return int(np.argmax(s < 0.75)) if (s < 0.75).any() else 100

    assert first_out(name) > np.median([first_out(q) for q in QUICK]) + 2


@pytest.mark.parametrize("name", ["macd", "zlema"])
def test_lag_free_crossings_measure_speed_and_not_direction(slow_bear, name):
    """In a steady fall they are in about half of the time: known, and said in the survey."""
    s = state(name, slow_bear)["state"].to_numpy()
    assert 0.3 < s[1600:1820].mean() < 0.75


@pytest.mark.parametrize("name", ["ema_10_50", "vol_shock", "filter_rule", "two_key", "speeds"])
def test_quick_tools_come_back_in_the_rebound(crash, name):
    assert state(name, crash)["state"].to_numpy()[1424:1544].max() == 1.0


@pytest.mark.parametrize("name", STAY)
def test_an_ordinary_setback_does_not_sell(name):
    # up, then 6% down in six weeks and up again: the owner does not want to leave there
    d = path([(1200, 0.6), (30, -0.06), (200, 0.15)], seed=3, vol=0.005)
    assert state(name, d)["state"].to_numpy()[1200:].min() == 1.0


def test_volatility_tools_shrink_when_the_market_gets_wild():
    rng = np.random.default_rng(4)
    d = bars(np.concatenate([rng.normal(0.0003, 0.006, 1200), rng.normal(0.0003, 0.02, 200)]), 4)
    d.loc[d.index[1200:], "high"] *= 1.01
    d.loc[d.index[1200:], "low"] *= 0.99
    for name in ("vol_target", "vol_inverse", "semi_vol", "range_vol"):
        s = state(name, d)["state"]
        assert s.iloc[1300:].mean() < 0.6 < s.iloc[600:1150].mean(), name
        assert s.max() <= 1.0


def test_regime_models_find_the_wild_state():
    rng = np.random.default_rng(5)

    def piece(n, total, vol):
        z = rng.standard_normal(n) * vol
        return z - z.mean() + total / n

    calm, wild = (500, 0.3, 0.006), (120, -0.3, 0.02)
    d = bars(np.concatenate([piece(*x) for x in (calm, wild, calm, wild, calm, wild)]), 5)
    p = hmm_probability(d).to_numpy()
    assert p[-100:].mean() > 0.9 and p[1300:1700].mean() < 0.1
    s = jump_states(d).to_numpy()
    assert s[-80:].mean() > 0.8 and s[1330:1700].mean() < 0.15


def test_hmm_recovers_its_parameters():
    rng = np.random.default_rng(6)
    st, x = 0, np.empty(6000)
    for i in range(6000):
        st = (rng.random() >= 0.01) * st + (rng.random() < 0.01) * (1 - st)
        x[i] = rng.normal(0.05, 0.6) if st == 0 else rng.normal(-0.1, 1.8)
    mu, var, p01, p10, _ = fit_hmm(x, [3000, 6000], 40)
    assert np.allclose(np.sqrt(var[1]), [0.6, 1.8], rtol=0.08)
    assert p01[1] < 0.03 and p10[1] < 0.03


def test_change_point_tools():
    k = 0.1
    h = cusum_limit(k, 504)
    rng = np.random.default_rng(7)
    first = []
    for _ in range(300):
        s = _two_sided(rng.standard_normal(6000), k, h, False)
        first.append(np.argmin(s) if s.min() == 0 else 6000)
    # Siegmund's formula speaks of a one-sided sum; the upward alarms in between restart it now and then
    assert 380 < np.mean(first) < 900
    x = np.concatenate([rng.normal(0.15, 1, 600), rng.normal(-0.6, 1, 60), rng.normal(0.5, 1, 100)])
    p = bocpd_up(x)
    assert p[590] > 0.6 and p[655] < 0.1 and p[-1] > 0.8


def test_l1_filter_is_the_exact_solution():
    from scipy.optimize import lsq_linear

    rng = np.random.default_rng(8)
    y = np.cumsum(rng.normal(0, 0.01, (80, 3)), axis=0)
    lam = largest_penalty(y) * np.array([0.1, 0.3, 0.02])
    fit = l1_trend(y, lam)
    m = second_difference(80)
    for j in range(3):
        u = lsq_linear(m.T, y[:, j], (-lam[j], lam[j]), method="bvls", tol=1e-14, max_iter=2000).x
        assert np.allclose(fit[:, j], y[:, j] - m.T @ u, atol=2e-5)
    line = l1_trend(y, largest_penalty(y) * 1.01)
    assert np.abs(m @ line).max() < 1e-4  # above the largest useful penalty: a straight line


def test_divergence_and_parabolic_warnings():
    up = [(400, 0.2), (20, 0.16), (15, -0.05), (30, 0.065), (60, -0.1)]
    d = path(up, seed=9, vol=0.002)
    s = state("divergence", d)["state"].to_numpy()
    assert s[455:475].min() == 0.0
    d = path([(700, 0.15), (120, 0.55), (60, -0.25), (100, 0.0)], seed=10, vol=0.006)
    s = state("parabolic", d)["state"].to_numpy()
    assert s[820:850].min() == 0.0 and s[400:700].min() == 1.0


def test_climax_brings_back_early(slow_bear):
    d = slow_bear.copy()
    i = 1700
    d.iloc[i, d.columns.get_loc("ret")] = -0.05
    d["close"] = 100 * (1 + d["ret"]).cumprod()
    quiet = state("climax", d)["state"]
    d.iloc[i, d.columns.get_loc("volume")] *= 8
    loud = state("climax", d)["state"]
    assert quiet.iloc[i + 1] == 0.0 and loud.iloc[i : i + 40].min() == 1.0


# ---------------------------------------------------------------------------- honesty


@pytest.mark.parametrize("name", names())
def test_no_tool_knows_the_future(name):
    if name == "logit":
        pytest.importorskip("sklearn")  # not installed on the build machine
    d = walk(2100, 11)
    full = state(name, d)
    for t in (700, 1337, 1849):
        for later in (0, 250):
            cut = state(name, d.iloc[: t + 1 + later])
            assert np.allclose(cut["state"].iloc[: t + 1], full["state"].iloc[: t + 1], atol=1e-12), (t, later)
            a, b = cut["conf"].iloc[: t + 1], full["conf"].iloc[: t + 1]
            assert np.allclose(a, b, atol=1e-7, equal_nan=True), (t, later)


@pytest.mark.parametrize("name", names())
def test_other_later_prices_change_nothing_held_before(name):
    if name == "logit":
        pytest.importorskip("sklearn")  # not installed on the build machine
    d = walk(1900, 12)
    t = 1500
    z = walk(1900, 13)
    other = d.copy()
    for c in ("ret", "volume"):
        other.iloc[t:, other.columns.get_loc(c)] = z[c].iloc[t:]
    other["close"] = 100 * (1 + other["ret"]).cumprod()
    d = d.assign(close=100 * (1 + d["ret"]).cumprod())
    for c in ("open", "high", "low"):
        ratio = (z[c] / z["close"]).where(np.arange(len(z)) >= t, d[c] / d["close"])
        other[c] = ratio * other["close"]
    a, b = exposure(name, d), exposure(name, other)
    assert np.allclose(a.iloc[: t + 1], b.iloc[: t + 1], atol=1e-12)


def test_a_smoothed_regime_would_be_caught():
    """The guard itself: smoothing over the next days must fail the truncation test."""
    d = walk(1200, 14)
    p = hmm_probability(d)
    peek = p[::-1].ewm(halflife=5).mean()[::-1]
    short = hmm_probability(d.iloc[:901])
    cut = short[::-1].ewm(halflife=5).mean()[::-1]
    assert not np.allclose(cut.iloc[800:901], peek.iloc[800:901], atol=1e-6)


def test_random_walks_give_no_gain():
    """On walks without memory no tool earns more than the same share held constantly."""
    todo = [n for n in names() if n not in ("hmm2", "jump_model", "bocpd", "logit", "vote", "l1_filter")]
    gains = {n: [] for n in todo}
    for seed in range(40):
        d = walk(2500, 100 + seed)
        for n in todo:
            e = exposure(n, d).iloc[504:]
            net, const, _ = measure.account(d.iloc[504:], e, 0)
            gains[n].append((net - const).mean() * 252)
    t = {n: np.mean(g) / (np.std(g, ddof=1) / len(g) ** 0.5) for n, g in gains.items()}
    assert max(np.abs(list(t.values()))) < 4.0, t


# ---------------------------------------------------------------------------- the desk's own rules


def test_present_filter_and_ten_month_rule_are_the_desks():
    sys.path.insert(0, str(REPO / "scripts/research/search/portfolio"))
    import check_turn
    import lit
    import stagger

    d = walk(3000, 15)
    e = stagger.stagger(check_turn.turn(d["ret"], "turn_out"))
    assert (exposure("present", d) == e).all()
    e = stagger.stagger(1.0 - lit.price_under(d["ret"]).astype(float))
    assert (exposure("ten_month", d) == e).all()


def test_supplement_trades_the_quarters_on_the_same_days():
    d = walk(3000, 16)
    s = state("present", d)["state"]
    a, b = quarters(s), daily(quarters_state(s))
    assert np.allclose(a.iloc[3:], b.iloc[3:])


def test_delay_of_one_day():
    s = pd.Series([1, 1, 0, 0, 0, 1, 1, 1.0], pd.bdate_range("2000-01-03", periods=8))
    assert daily(s).tolist() == [1, 1, 1, 1, 0, 0, 0, 1]


# ---------------------------------------------------------------------------- the measures


def test_falls_and_classes():
    d = path([(300, 0.4), (30, -0.07), (60, 0.2), (50, -0.13), (90, 0.3), (24, -0.4), (300, 0.8)], 17, 0.0005)
    big, small, cls = measure.fall_map(np.concatenate([[1.0], (1 + d["ret"]).cumprod()]))
    assert len(big) == 1 and len(small["ten"]) == 1 and len(small["five"]) == 1
    assert (np.bincount(cls, minlength=4) > 0).tolist() == [True, True, False, True]


def test_costs_of_exits_add_up_to_the_lead():
    d = walk(4000, 18)
    e = exposure("ema_20_100", d).iloc[504:]
    row, *_ = measure.one(d.iloc[504:], e)
    total = sum(row[f"cost_{k}"] for k in ("small", "ten", "fifteen", "large"))
    assert abs(row["lead"] + total) < 0.05
    n = row["right"] + row["late"] + row["false"] + row["small_gain"]
    assert abs(n - row["n_exits"]) < 1e-9


def test_perfect_foresight_and_holding_are_the_ends_of_the_scale():
    d = path([(700, 0.4), (24, -0.4), (300, 0.5)], 19, 0.0005)
    e = pd.Series(1.0, d.index)
    _, f, *_ = measure.one(d, e)
    assert abs(f[0]["avoided"]) < 1e-9 and f[0]["out"] == 0 and f[0]["fast"]
    e.iloc[700:724] = 0.0
    row, f, *_ = measure.one(d, e)
    assert f[0]["avoided"] > 0.98 and f[0]["out"] > 0.95 and row["right"] == pytest.approx(1)
    assert abs(f[0]["missed_log"]) < 1.0


# ---------------------------------------------------------------------------- settings and speed


def test_every_setting_has_a_reason_and_neighbours_run():
    pytest.importorskip("sklearn")  # the learned tool needs it; not installed on the build machine
    d = walk(1300, 20)
    for n, t in SETTINGS["tools"].items():
        assert len(t["why"]) > 20, n
        assert needs(n) in ("close", "hl", "volume")
        for change in neighbours(n):
            if n not in ("hmm2", "bocpd", "vote"):
                assert state(n, d, **change)["state"].between(0, 1).all(), n


def test_the_library_is_fast():
    pytest.importorskip("sklearn")  # the learned tool needs it; not installed on the build machine
    d = walk(7560, 21)
    t, cache = time.time(), {}
    for n in names():
        cache[n] = state(n, d, cache)["state"]
    assert time.time() - t < 45  # about 8 seconds on the desk's laptop
