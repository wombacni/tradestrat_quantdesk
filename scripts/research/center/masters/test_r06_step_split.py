# ruff: noqa: E501
"""Tests of r06_step_split.py on made-up data. No market data is read."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r06_step_split as s  # noqa: E402

DAYS = pd.date_range("2021-01-01", "2023-03-31", freq="D")


def made_up(seed, drift_large=0.0, drift_small=0.0, coins=40):
    """Coins with slowly changing drift; the first half has a price step a thousand times larger. One part, decided at 00:00."""
    g = np.random.default_rng(seed)
    n = len(DAYS)
    turns = np.repeat(g.choice([-1.0, 1.0], (n // 90 + 1, coins)), 90, axis=0)[:n]
    size = np.where(np.arange(coins) < coins // 2, drift_large, drift_small)
    r = turns * size + g.normal(0, .04, (n, coins)) + g.normal(0, .02, (n, 1))
    r -= r.mean(axis=0) * .9                                   # keeps prices in one region, so the split stays put
    names = [f"C{i:02d}USDT" for i in range(coins)]
    f = lambda x: pd.DataFrame(x, DAYS, names)  # noqa: E731
    c = f(100 * np.exp(np.cumsum(r, axis=0)))
    q = f(np.exp(g.normal(18.5, .3, (n, coins)) + g.normal(0, .5, coins)))
    P = {"close": c, "fill_last": c * np.exp(g.normal(0, .002, (n, coins))), "quote": q, "buy": q / 2, "hs": f(np.full((n, coins), 2e-4)),
         "funding_day": f(np.full((n, coins), 1e-4)), "funding_held": f(g.normal(0, 1e-4, (n, coins)))}
    for k in ("ls_all", "ls_top", "oi"):
        P[k] = f(np.ones((n, coins)))
    T = f(np.tile(np.where(np.arange(coins) < coins // 2, 10.0, .0001), (n, 1)))
    return P, T


def run(P, T):
    p = s.part(P, s.measure(P["close"], T))
    return p, s.sums(p)


def lead_and_error(P, T):
    b = run(P, T)[1].loc["2021-06-01":]
    x, y = b["large", "net"], b["small", "net"]
    return s.ratio(x) - s.ratio(y), s.drawn_error(x, y, True)


@pytest.fixture(autouse=True)
def few_draws(monkeypatch):
    monkeypatch.setitem(s.C["error"], "draws", 1000)


def test_planted_lead_is_found():
    for seed in range(5):
        lead, e = lead_and_error(*made_up(seed, drift_large=.012))
        assert lead > 1.645 * e
        lead, e = lead_and_error(*made_up(seed, drift_small=.012))
        assert lead < -1.645 * e


@pytest.mark.parametrize("drift", [0.0, .006])
def test_no_lead_without_one(drift):
    z = np.array([a / e for a, e in (lead_and_error(*made_up(100 + k, drift, drift)) for k in range(40))])
    print("z mean", z.mean(), "sd", z.std(), "above", (z > 1.645).mean())
    assert abs(z.mean()) < .5 and (z > 1.645).mean() <= .15 and .6 < z.std() < 1.5


def test_halves_add_up_and_equal_the_known_book():
    P, T = made_up(3, .01)
    p, t = run(P, T)
    assert (t["large", "net"] + t["small", "net"] - t["whole", "net"]).abs().max() < 1e-12
    four = sum(t[k, "net"] for k in ("large_more", "small_more", "large_less", "small_less"))
    assert (four - t["whole", "net"]).abs().max() < 1e-12
    assert t["whole", "net"].abs().sum() > 0
    for k in ("large", "small"):                               # the charge can only add cost
        assert (t[k, "charge"] - t[k, "cost"]).min() > -1e-12


def test_prices_of_the_day_do_not_change_the_split():
    P, T = made_up(4)
    g = np.random.default_rng(0)
    T = T * g.choice([.01, 1, 100], T.shape[1])
    a = s.above_middle(s.measure(P["close"], T), P["close"].notna())
    day = pd.Timestamp("2022-03-10")
    c = P["close"].copy()
    c.loc[c.index > day] *= g.uniform(.3, 3, c.loc[c.index > day].shape)      # label day 00:00 is the last price before the day
    b = s.above_middle(s.measure(c, T), c.notna())
    pd.testing.assert_frame_equal(a.loc[:day], b.loc[:day])
    assert not a.loc[day:].equals(b.loc[day:])


def prices(step, n, g, lo=1000, hi=9000):
    return g.integers(lo, hi, n) * s.whole(step)


def test_prices_of_the_day_do_not_change_the_step():
    g = np.random.default_rng(1)
    day, px = np.repeat(np.arange(100, 160), 96), prices("0.001", 60 * 96, g)
    a = s.step_days(day, px, 110, 159)
    q = px.copy()
    q[day >= 130] = prices("0.1", (day >= 130).sum(), g)
    b = s.step_days(day, q, 110, 159)
    np.testing.assert_array_equal(a[:21], b[:21])              # days 110 to 130
    assert b[-1] == .1 and a[-1] == .001


@pytest.mark.parametrize("step", ["0.1", "0.0005", "0.01", "0.0000001", "2", "0.05"])
def test_known_steps(step):
    g = np.random.default_rng(2)
    day = np.repeat(np.arange(100, 130), 96)
    px = prices(step, len(day), g)
    px[::150] += s.whole(step) // 5 or 1                       # one stray price in 150
    assert (s.step_days(day, px, 107, 129) == float(step)).all()


def test_change_of_step():
    g = np.random.default_rng(3)
    day = np.repeat(np.arange(100, 160), 96)
    px = np.where(day < 130, prices("0.01", len(day), g), prices("0.001", len(day), g, 10000, 90000))
    t = s.step_days(day, px, 110, 159)
    assert (t[:21] == .01).all() and (t[21:] == .001).all()    # finer: known the day after
    px = np.where(day < 130, prices("0.001", len(day), g, 10000, 90000), prices("0.01", len(day), g))
    t = s.step_days(day, px, 110, 159)
    assert t[20 + 6] == .001 and t[20 + 7] == .01              # coarser: after a week


def test_too_few_prices_keep_the_last_step():
    g = np.random.default_rng(4)
    day = np.repeat(np.arange(100, 110), 96)
    t = s.step_days(day, prices("0.01", len(day), g), 107, 170)
    last = 116 - 107                                           # day 116 still sees day 109, 96 prices
    assert (t[:last + 30 + 1] == .01).all() and np.isnan(t[last + 31:]).all()


def test_text_is_read_exactly():
    assert s.whole("0.1") * 3 == s.whole("0.3") and s.whole("42000.10") == s.whole("42000.1") and s.whole("7") == 7 * 10**12
    with pytest.raises(ValueError):
        s.whole("1e-5")


def test_booking_of_changes_and_leavers():
    d = pd.date_range("2022-01-01", periods=5, freq="D")
    f = lambda a, b: pd.DataFrame({"X": a, "Y": b}, d, dtype=float)  # noqa: E731
    h = f([1, 1, 2, 0, 0], [1, 1, 1, 1, 1])
    n = np.nan
    big = f([1, 1, 0, n, n], [0, 0, 0, 0, 0])                  # X: large, large, small, then it leaves the 60
    side = f([.01] * 5, [.01] * 5)
    cost = h.diff().abs().fillna(0) * side
    gain = f([.1] * 3 + [0, 0], [0] * 5)
    whole = pd.DataFrame({"net": (gain - cost).sum(axis=1), "cost": cost.sum(axis=1)})
    t = s.sums({"h": h, "big": big, "more": f([1, 1, 1, n, n], [0] * 5), "side": side, "gain": gain, "cost": cost, "whole": whole})
    np.testing.assert_allclose(t["large", "net"], [.1, .1, 0, 0, 0])
    np.testing.assert_allclose(t["small", "net"], [0, 0, .1 - .01, -.02, 0])       # trade of the day of change, then the closing
    np.testing.assert_allclose(t["large", "charge"], [0, 0, .01, 0, 0])            # sold when it changes its half
    np.testing.assert_allclose(t["small", "charge"], [0, 0, .02, .02, 0])          # bought, then closed
    np.testing.assert_allclose(t["small_more", "net"], [0, 0, .09, -.02, 0])


def test_middle_and_missing_go_to_small():
    x = pd.DataFrame([[1, 2, 3, np.nan, 9], [1, 2, 2, 3, 4], [1, 2, 3, 4, 9]], dtype=float)
    ok = pd.DataFrame([[True] * 4 + [False], [True] * 5, [True] * 4 + [False]])
    got = s.above_middle(x, ok).to_numpy()
    np.testing.assert_array_equal(got, [[0, 0, 1, 0, np.nan], [0, 0, 0, 1, 1], [0, 0, 1, 1, np.nan]])


def test_changing_the_names_of_the_halves_turns_the_lead():
    """No side is favoured by the code: with the steps dealt the other way round the lead is the same with the other sign."""
    for k in range(3):
        P, T = made_up(200 + k, .006, .006)
        a = lead_and_error(P, T)[0]
        assert a == pytest.approx(-lead_and_error(P, T.iloc[:, ::-1].set_axis(T.columns, axis=1))[0])
