import numpy as np
import pandas as pd
import pytest
import r10_formulas as f

RNG = np.random.default_rng(0)


def made_up(seed=0, t=320, n=40):
    rng = np.random.default_rng(seed)
    r = rng.normal(0, 0.02, (t, n))
    close = 50 * np.cumprod(1 + r, axis=0)
    open_ = close * (1 + rng.normal(0, 0.005, (t, n)))
    high = np.maximum(open_, close) * (1 + rng.uniform(0, 0.01, (t, n)))
    low = np.minimum(open_, close) * (1 - rng.uniform(0, 0.01, (t, n)))
    volume = rng.lognormal(12, 0.5, (t, n))
    groups = dict(sector=np.arange(n) % 3, industry=np.arange(n) % 5, subindustry=np.arange(n) % 8)
    w = f.World(open_, high, low, close, (high + low) / 2, volume, r, np.ones((t, n), bool), groups)
    return w, r


def value(text, w):
    return w.value(f.parse(text))


def test_text_is_cut_into_formulas():
    raw = "x Alpha#1: (close -\n0.5)\n8\n=== PAGE 9\nAlpha#2: open\nA.1. Functions and Operators"
    assert f.split_text(raw) == {1: "(close - 0.5)", 2: "open"}


def test_parser_order_of_strength():
    assert f.parse("-1 * 2 + 3 ^ 2") == ("+", ("*", ("neg", 1.0), 2.0), ("^", 3.0, 2.0))
    assert f.parse("a < b ? 1 : c < d ? 2 : 3")[0] == "if"
    assert f.parse("(1 < a) || (a == 1)")[0] == "||"
    assert f.parse("rank(x, .5)") == ("call", "rank", ("name", "x"), 0.5)
    for bad in ("(a", "a b", "a & b"):
        with pytest.raises(ValueError):
            f.parse(bad)


def test_windows_agree_with_pandas():
    w, _ = made_up()
    c, v = (pd.DataFrame(w.names[k]) for k in ("close", "volume"))
    same = {
        "sum(close, 7.9)": c.rolling(7).sum(),
        "stddev(close, 20)": c.rolling(20).std(),
        "correlation(close, volume, 10)": c.rolling(10).corr(v),
        "covariance(close, volume, 5)": c.rolling(5).cov(v),
        "ts_rank(close, 9)": c.rolling(9).rank(pct=True),
        "ts_min(close, 5)": c.rolling(5).min(),
        "max(close, 5)": c.rolling(5).max(),
        "ts_argmax(close, 6)": c.rolling(6).apply(np.argmax, raw=True) + 1,
        "delta(close, 3)": c.diff(3),
        "adv20": v.rolling(20).mean(),
        "decay_linear(close, 3)": (3 * c + 2 * c.shift(1) + c.shift(2)) / 6,
    }
    for text, right in same.items():
        got = value(text, w)
        assert np.array_equal(np.isnan(got), right.isna().to_numpy()), text
        assert np.nanmax(np.abs(got / right.to_numpy() - 1)) < 1e-7, text


def test_across_shares():
    w, _ = made_up()
    w.member[:, 0] = False
    r = value("rank(close)", w)
    assert np.isnan(r[:, 0]).all() and r[5, 1:].max() == 1.0
    assert np.allclose(np.nansum(np.abs(value("scale(delta(close, 1))", w))[1:], axis=1), 1)
    g = value("indneutralize(close, IndClass.sector)", w)
    assert np.allclose(np.nansum(g[:, w.groups["sector"] == 1], axis=1), 0)
    flat = value("correlation(sign(close), volume, 5)", w)
    assert np.isnan(flat[:4]).all() and not flat[4:].any()


def test_no_formula_part_sees_tomorrow():
    text = (
        "(rank(correlation(vwap, sum(adv20, 9), 6)) < rank(ts_argmin(open, 8)) ? "
        "ts_rank(decay_linear(indneutralize(close, IndClass.industry), 4), 5) : "
        "min(rank(high), scale(delay(low, 2))) ^ rank(product(returns, 2)))"
    )
    w, _ = made_up(1)
    before = value(text, w)
    late, _ = made_up(1)
    for k in late.names:
        late.names[k][200:] = RNG.uniform(1, 9, late.names[k][200:].shape)
    assert np.array_equal(before[:200], value(text, late)[:200], equal_nan=True)
    assert np.isfinite(before[60:]).mean() > 0.5


def test_position_is_even_and_one_unit():
    x = f.positions(np.array([[1.0, 2, 3, np.nan], [5, 5, 5, 5]]), np.ones((2, 4), bool))
    assert x[0].tolist() == [-0.5, 0, 0.5, 0] and not x[1].any()


def test_fill_is_a_day_later_and_costs_come_off():
    target = np.array([[0.5, -0.5], [0.0, 0.0], [0.0, 0.0], [0.0, 0.0]])
    ret = np.array([[0.0, 0], [9.0, 0], [0.1, 0.2], [9.0, 9.0]])
    there, paid = np.ones((4, 2), bool), np.zeros((4, 2), bool)
    lead, short, traded = f.run_book(target, ret, there, paid, [0, 0, 0.001, 0], [0, 1, 1, 1], 0.01)
    loan = 0.5 * f.LOAN / 365
    assert lead[1] == pytest.approx(-0.01) and lead[3] == 0
    assert lead[2] == pytest.approx(0.05 - 0.1 - 0.0005 - loan - 0.01 * (0.55 + 0.6))
    assert short.tolist() == [0, 0, 0.5, 0] and traded[1] == 1


def test_a_share_that_ended_is_paid_once_and_gone():
    target = np.tile([0.5, -0.5], (5, 1))
    ret = np.zeros((5, 2))
    ret[3, 0] = -0.3
    there, paid = np.ones((5, 2), bool), np.zeros((5, 2), bool)
    there[3:, 0], paid[3, 0] = False, True
    lead = f.run_book(target, ret, there, paid, np.zeros(5), np.zeros(5), 0.0)[0]
    assert lead.tolist() == pytest.approx([0, 0, 0, -0.15, 0])


def small_look(skill, seed=3):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2016-10-03", "2021-12-31")
    n = 60
    score = rng.normal(size=(len(days), n))
    ret = rng.normal(0, 0.015, score.shape)
    ret[2:] += skill * score[:-2]  # known at t, bought at t+1, earned at t+2
    ok = np.ones(ret.shape, bool)
    target, rival = (
        f.unit(f.positions(score, ok)),
        f.unit(f.positions(rng.normal(size=ret.shape), ok)),
    )
    paid = np.zeros(ret.shape, bool)
    return f.look(target, rival, ret, ok, paid, days, np.full(len(days), 1e-5))


def test_a_planted_skill_passes_and_none_does_not():
    good, empty = small_look(0.004), small_look(0.0)
    assert good["tested"]["passed"] and good["tested"]["periods"] == 60
    assert not empty["tested"]["passed"]
    assert empty["beside"]["before_trading_cost_a_year"] > empty["tested"]["lead_a_year"]


def test_a_gain_of_the_day_between_signal_and_fill_is_not_earned():
    days = pd.bdate_range("2016-10-03", "2021-12-31")
    score = np.random.default_rng(4).normal(size=(len(days), 50))
    ret = np.zeros(score.shape)
    ret[1:] = 0.05 * score[:-1]
    ok = np.ones(ret.shape, bool)
    t = f.unit(f.positions(score, ok))
    r = f.look(t, t, ret, ok, ~ok, days, np.zeros(len(days)))
    assert r["tested"]["lead_a_year"] < 0.1
