import numpy as np
import pandas as pd
import pytest
import r10_common as c


def test_judge_finds_a_planted_lead_and_not_an_empty_one():
    rng = np.random.default_rng(1)
    noise = rng.normal(0, 0.03, 240)
    noise -= noise.mean()
    assert not c.judge(noise, hurts=1, active=240)["passed"]
    good = c.judge(noise + 0.01, hurts=1, active=240)
    assert good["passed"] and good["lead_a_year"] == pytest.approx(0.12)
    assert good["t"] == pytest.approx(good["ratio"] * np.sqrt(20), rel=1e-9)
    assert not c.judge(noise + 0.01, hurts=-1, active=240)["passed"]
    assert not c.judge(noise + 0.01, hurts=1, active=11)["passed"]


def test_a_long_book_does_not_pass_because_the_market_rose():
    rng = np.random.default_rng(2)
    market = rng.normal(0.01, 0.04, 240)
    own = rng.normal(0, 0.005, 240)
    book = 1.2 * market + own - own.mean()
    assert c.judge(book, hurts=1, active=240)["passed"]
    r = c.judge(book, yard=market, hurts=1, active=240)
    assert not r["passed"] and r["slope"] == pytest.approx(1.2, abs=0.03)


def test_lags_widen_the_error_of_overlapping_gains():
    x = np.random.default_rng(3).normal(size=605)
    y = np.convolve(x, np.ones(6), "valid")
    assert c.intercept(y, None, 5)[1] > 1.5 * c.intercept(y, None, 0)[1]


def test_costs():
    got = c.side_cost(2000, [100, 700, 1500, 1500], [1e9, 1e8, 3e6, 2e5])
    assert got == pytest.approx([0.0020, 0.0035, 0.0060, 0.0133])
    assert c.side_cost(2015, [1500], [1.5e6]) == pytest.approx([0.0042])
    with pytest.raises(ValueError):
        c.side_cost(1998, [1], [1e9])


def test_places_go_by_time_and_are_free_again_at_the_end():
    got = c.places([1, 2, 3, 5], [5, 6, 4, 7], room=2)
    assert got.tolist() == [True, True, False, True]
    assert c.places([1] * 9, [2] * 9, room=4).sum() == 4


def test_held_is_a_fixed_number_of_shares_and_starts_after_the_fill():
    ret = np.array([[9.0], [9.0], [0.10], [0.10], [9.0]])
    assert c.held(ret, [0], [1], [3], [1.0]) == pytest.approx([0, 0, 0.10, 0.11, 0])
    assert c.held(ret, [0], [1], [3], [-0.5]).sum() == pytest.approx(-0.105)


def test_bill_uses_the_rate_of_the_session_before():
    days = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-06"])
    b = c.bill_from(pd.Series([3.65, 7.3], days[[0, 2]]), days)
    assert b.tolist() == pytest.approx([0, 1e-4, 3e-4])


def test_months_without_a_position_count():
    d = pd.Series([0.1], pd.DatetimeIndex(["2020-03-02"]))
    m = c.monthly(d, "2020-01-01", "2020-04-30")
    assert m.tolist() == [0, 0, 0.1, 0]


def test_a_dirty_tree_or_a_second_look_is_refused(monkeypatch, tmp_path):
    class Done:
        returncode, stderr = 0, ""

        def __init__(self, out):
            self.stdout = out

    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: Done(" M x"))
    with pytest.raises(SystemExit):
        c.release("a", __file__)
    f = tmp_path / "t.csv"
    f.write_text("round,idea,purpose\nmodels-r10,a,look\n")
    monkeypatch.setattr(c, "TRIALS", f)
    monkeypatch.setattr(c.subprocess, "run", lambda *a, **k: Done(""))
    with pytest.raises(SystemExit):
        c.release("a", __file__)
    c.release("b", __file__)
    c.release("a", __file__, further="wrong month")
