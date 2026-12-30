# ruff: noqa: E501
"""r07_fill on small made-up trades; every answer worked out by hand (middle 100, so 0.1 is 10 bp)."""

import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r07_fill as f

M = 300_000  # the moment; arrival 301,000; end 3,900,000
ARRIVE, END = M + 1000, M + 3_600_000
SOLD, BOUGHT = True, False
START = [(1000, 99.9, SOLD), (2000, 100.1, BOUGHT)]


def run(more=(), start=START, moment=M, book=None):
    t = make([*start, *more])
    y = f.orders(t, book or t, [moment])
    return {k: np.asarray(v)[0] for k, v in y.items()}, t


def make(rows):
    t, p, s = zip(*rows, strict=True)
    return f.Trades(t, p, np.ones(len(t)), s)


def bp(x):
    return pytest.approx(np.array(x) / 1e4, abs=1e-12)


def test_purchase_traded_through_and_sale_runs_away():
    y, _ = run([(400_000, 99.8, SOLD)])
    assert y["cost"] == bp([-10, 24])  # own price 99.9, no fee; sale at the bid of 99.8 and 4 bp
    assert y["filled"].tolist() == [1, 0] and y["missed"].tolist() == [0, 1]
    parts = y["p_fee"] + y["p_filled"] + y["p_run"] + y["p_taken"]
    assert parts == pytest.approx(y["cost"], abs=1e-15)


def test_sale_traded_through_and_purchase_runs_away():
    y, _ = run([(400_000, 100.3, BOUGHT)])
    assert y["cost"] == bp([34, -10])


def test_only_touched_does_not_fill():
    y, _ = run([(400_000, 99.9, SOLD), (400_001, 100.1, BOUGHT)])
    assert y["cost"] == bp([14, 14])
    assert y["cost_touch"] == bp([-10, -10])


def test_whoever_forced_the_trade_beyond():
    y, _ = run([(400_000, 99.8, BOUGHT)])
    assert y["cost"][0] == bp(-10)
    # the offer of 99.8 is newer than the bid of 99.9: the bid lies one step (0.1) below it
    assert y["cost"][1] == bp(30 + 4)


def test_taken_at_once_pays_its_own_price_and_the_fee():
    step = (END + 9, 100.0, SOLD)  # after the end; it only makes the step 0.1
    y, _ = run([(300_500, 99.9, BOUGHT), step])
    assert y["taken"].tolist() == [1, 0]
    assert y["cost"] == bp([-10 + 4, 20 + 4])  # sale: bid rebuilt at 99.8 at the end as well
    y, _ = run([(300_500, 99.9, BOUGHT)])  # only 99.9 and 100.1 that day: the step is 0.2, the bid 99.7
    assert y["cost"] == bp([-10 + 4, 30 + 4])
    y, _ = run([(300_500, 100.1, SOLD), step])  # mirrored
    assert y["taken"].tolist() == [0, 1]
    assert y["cost"] == bp([20 + 4, -10 + 4])


def test_arrival_millisecond_does_not_fill_and_the_last_one_does():
    assert run([(ARRIVE, 99.8, SOLD)])[0]["filled"][0] == 0
    assert run([(ARRIVE + 1, 99.8, SOLD)])[0]["filled"][0] == 1
    assert run([(END, 99.8, SOLD)])[0]["filled"][0] == 1
    late, _ = run([(END + 1, 99.8, SOLD)])
    assert late["filled"][0] == 0 and late["cost"] == bp([14, 14])


def test_remainder_at_the_price_rebuilt_at_the_end():
    y, _ = run([(500_000, 99.9, BOUGHT), (600_000, 100.0, BOUGHT)])
    # offer 100.0 at the end, bid still 99.9 from the start
    assert y["cost"] == bp([4, 14])


def test_crossed_the_newer_stands_and_the_other_is_one_step_away():
    t = make([(1, 100.0, SOLD), (2, 99.8, BOUGHT), (3, 99.7, SOLD), (4, 99.95, SOLD)])
    assert t.step == 0.05
    assert [float(v[0]) for v in t.best(np.array([2]))] == [99.75, 99.8]
    assert [float(v[0]) for v in t.best(np.array([3]))] == [99.7, 99.8]
    assert [float(v[0]) for v in t.best(np.array([4]))] == [99.95, 100.0]


def test_equal_times_the_later_row_is_the_newer():
    a = make([(5, 100.0, SOLD), (5, 100.0, BOUGHT), (9, 100.1, BOUGHT)])
    b = make([(5, 100.0, BOUGHT), (5, 100.0, SOLD), (9, 100.1, BOUGHT)])
    assert [float(v[0]) for v in a.best(np.array([5]))] == [99.9, 100.0]
    assert [float(v[0]) for v in b.best(np.array([5]))] == [100.0, 100.1]


def test_a_trade_in_the_millisecond_of_the_moment_is_known():
    y, _ = run([(M, 99.7, SOLD)])
    assert y["mid"] == pytest.approx(99.9)


def test_fresh_to_the_millisecond():
    t = make(START)
    assert f.fresh(t, np.array([999, 1999, 301_000, 301_001])).tolist() == [False, False, True, False]


def test_moment_without_both_sides_is_left_out():
    y, _ = run(start=[(1000, 99.9, SOLD)], more=[(M + 1, 100.1, BOUGHT)])
    assert not y["ok"] and np.isnan(y["cost"]).all()


def test_nothing_after_the_hour_matters():
    rows = [(400_000, 99.9, SOLD), (500_000, 100.2, BOUGHT)]
    a, _ = run(rows)
    b, _ = run([*rows, (END + 1, 90.0, SOLD), (END + 2, 110.0, BOUGHT)])
    assert (a["cost"] == b["cost"]).all()


def test_true_prices_last_row_of_the_millisecond_and_fills_from_the_trades():
    q = f.Quotes([0, M, M, END], [99.0, 99.8, 99.95, 99.9], [101.0, 100.2, 100.05, 100.0])
    y, _ = run([(400_000, 99.9, SOLD)], book=q)
    assert y["cost"] == bp([-5, 10 + 4])  # purchase at 99.95, traded through at 99.9; sale left, bid 99.9
    assert not run(book=f.Quotes([M + 1], [99.0], [101.0]))[0]["ok"]


def test_a_planted_shift_is_found_and_none_where_there_is_none():
    rng = np.random.default_rng(1)
    n = 40_000
    t = np.sort(rng.integers(0, 86_400_000, n))
    middle = 100 + np.cumsum(rng.choice([-0.01, 0, 0.01], n))
    sold = rng.random(n) < 0.5
    trades = f.Trades(t, middle + np.where(sold, -0.01, 0.01), np.ones(n), sold)
    at = np.arange(276) * 300_000
    book = f.Quotes(t, *trades.best(t))
    same = f.compare(trades, book, at)
    assert same["moments"] > 270 and same["fresh middle"] == 0 and same["fresh half"] == 0
    assert same["all cost true"] == same["all cost rebuilt"]
    moved = f.compare(trades, f.Quotes(t, book.b * (1 - 2e-4), book.a), at)
    assert moved["fresh middle"] == pytest.approx(1, abs=0.01)  # the true middle is 1 bp lower, half the spread 1 wider
    assert moved["fresh half"] == pytest.approx(-1, abs=0.01)


def test_interval_draws_days_and_coin_days():
    assert f.interval([2.0] * 5, list("aabbb")).tolist() == [2, 2]
    lo, hi = f.interval([1.0, 1.0, 3.0, 3.0], list("aabb"))
    assert (lo, hi) == (1, 3)


def test_funding_from_one_to_one():
    import pandas as pd

    hours = pd.Series(pd.to_datetime(["2024-05-01 00:00", "2024-05-01 01:00", "2024-05-01 08:00", "2024-05-02 00:00", "2024-05-02 01:00", "2024-05-02 08:00"]))
    total, n, before = f.windows(hours, np.array([1.0, 2, 4, 8, 16, 32]), pd.DatetimeIndex(["2024-04-30", "2024-05-01", "2024-05-02"]))
    assert total.tolist() == [3, 28, 32] and n.tolist() == [2, 3, 1] and before.tolist() == [False, True, True]
