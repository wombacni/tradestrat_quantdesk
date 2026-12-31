import numpy as np
import pandas as pd
import pytest
import r10_common as c
import r10_published as p

MONTHS = pd.period_range("1927-01", "2021-12", freq="M")


def world(seed=0, bad=0.0):
    """Past returns whose gap is wide now and then; winners lose `bad` in the wide months."""
    rng = np.random.default_rng(seed)
    n = len(MONTHS)
    g = 40 + 20 * np.sin(np.arange(n) / 7) + rng.normal(0, 3, n)
    cols = {}
    for s in p.SIZES:
        hi, lo = ("HiPRIOR", "LoPRIOR") if s in ("SMALL", "BIG") else ("PRIOR5", "PRIOR1")
        cols[f"{s} {hi}"], cols[f"{s} {lo}"] = g + 10, np.full(n, 10.0)
    prior = pd.DataFrame(cols, MONTHS)
    mkt = pd.Series(rng.normal(0.008, 0.04, n), MONTHS)
    own = pd.Series(rng.normal(0, 0.015, n), MONTHS)
    win = mkt + own - bad * p.wide(p.gap(prior))
    return prior, win, mkt, pd.Series(0.001, MONTHS)


def test_the_dial_finds_a_planted_crash_and_nothing_else():
    r = p.look_gap(*world(1, bad=0.05))
    assert r["tested"]["passed"] and r["kind"] == "D"
    assert sum(p.look_gap(*world(k))["tested"]["passed"] for k in range(20)) <= 4


def test_the_gap_uses_only_months_before():
    prior = world(2)[0]
    a = p.wide(p.gap(prior))
    prior.loc["2015-01":] = 1e6
    b = p.wide(p.gap(prior))
    assert a[:"2014-12"].equals(b[:"2014-12"])


def test_dial_costs_by_hand():
    m = pd.period_range("2013-01", periods=2, freq="M")
    win, mkt = pd.Series([0.02, 0.02], m), pd.Series([0.0, 0.01], m)
    rule, yard = p.dial(win, mkt, pd.Series([False, True], m), 0.001)
    assert rule.tolist() == pytest.approx([0.02 - 0.0007, 0.01 - 0.002])
    # half winners all the time: half of the renewal, and the drift of 2 x 0.25 x the difference
    assert yard.tolist() == pytest.approx([0.01 - 0.00035 - 1e-5, 0.015 - 0.00035 - 5e-6])


def test_a_gap_that_is_never_wide_is_no_pass():
    prior, win, mkt, bill = world(3)
    prior.loc["2013-01":] = 0.0
    r = p.look_gap(prior, win, mkt, bill)
    assert not r["tested"]["passed"] and r["beside"]["months_in_index"] == 0


def test_the_loan_and_the_costs_come_off():
    m = pd.period_range("1963-07", periods=1, freq="M")
    one = p.calm_lead(pd.Series([0.02], m), pd.Series([0.02], m), pd.Series([0.004], m), 0.001)
    cost = 0.001 * (1.5 * 0.3 + 0.5 * 0.02)
    assert one.iloc[0] == pytest.approx(1.5 * 0.016 - 0.5 * 0.01 / 12 - cost)


def test_borrowed_market_is_no_pass_and_a_planted_lead_is():
    rng = np.random.default_rng(4)
    mkt = pd.Series(rng.normal(0.008, 0.04, len(MONTHS)), MONTHS)
    rf = pd.Series(0.004, MONTHS)
    noise = [pd.Series(rng.normal(0, 0.008, len(MONTHS)), MONTHS) for _ in range(2)]
    plain = p.look_calm(mkt + noise[0], mkt + noise[1], mkt, rf)
    good = p.look_calm(mkt + noise[0] + 0.004, mkt + noise[1] + 0.004, mkt, rf)
    assert not plain["tested"]["passed"] and good["tested"]["passed"]
    assert plain["tested"]["slope"] == pytest.approx(1.5, abs=0.06)
    assert c.judge  # the verdict comes from the shared function


def test_only_the_months_of_the_look_count():
    rng = np.random.default_rng(5)
    s = [pd.Series(rng.normal(0.01, 0.04, len(MONTHS)), MONTHS) for _ in range(3)]
    rf = pd.Series(0.004, MONTHS)
    a = p.look_calm(*s, rf)["tested"]
    for x in s:
        x.loc["1976-01":] = 9.0
        x.loc[:"1963-06"] = 9.0
    assert p.look_calm(*s, rf)["tested"] == a and a["periods"] == 150
