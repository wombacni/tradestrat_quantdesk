# ruff: noqa: E501
"""cross_asset-r10, the gate: nothing of day d or later may enter what explains day d. Invented data only."""

import numpy as np
import pandas as pd
import pytest

pytest.importorskip("pyarrow")
import r10_gate as g  # noqa: E402

DAY = pd.Timedelta(days=1)


def window(end: str, coins: list[str], rng) -> dict:
    n = len(coins)
    o = rng.poisson(8, (n, n)).astype(float)
    o = np.triu(o, 1) + np.triu(o, 1).T
    f = pd.DataFrame({k: rng.normal(size=n) for k in ("trade", "age", "people")} | {"home": rng.integers(0, 2, n)}, index=coins)
    e = g.m.chance(o.sum(axis=1))
    return {"end": pd.Timestamp(end), "O": pd.DataFrame(o, coins, coins), "E": pd.DataFrame(e, coins, coins), "f": f}


@pytest.fixture
def made():
    rng = np.random.default_rng(0)
    coins = [f"C{i}" for i in range(30)]
    ws = [window(e, coins, rng) for e in ("2022-01-10", "2022-02-10", "2022-03-10", "2022-04-10", "2022-05-25")]
    idx = pd.date_range("2021-06-01", "2022-08-01")
    lr = pd.DataFrame(rng.normal(0, 0.05, (len(idx), 30)), idx, coins)
    return ws, lr, pd.DataFrame(True, idx, coins)


def test_map_ends_before_the_loss_week(made):
    ws, _, _ = made
    ends = [w["end"] for w in g.known(ws, pd.Timestamp("2022-06-02"))]
    assert ends == [pd.Timestamp(x) for x in ("2022-03-10", "2022-04-10", "2022-05-25")]
    assert g.known(ws, pd.Timestamp("2022-06-01"))[-1]["end"] == pd.Timestamp("2022-04-10")


def test_the_day_and_later_change_nothing(made):
    ws, lr, listed = made
    d = pd.Timestamp("2022-06-15")
    a, _ = g.design([d], ws, lr, listed)
    other, later = lr.copy(), listed.copy()
    other.loc[d:] = 9.0
    later.loc[d:] = False
    b, _ = g.design([d], ws, other, later)
    pd.testing.assert_frame_equal(a, b)
    other.loc[d - DAY] = -1.0
    c, _ = g.design([d], ws, other, later)
    assert not np.allclose(a.owners, c.owners)


def test_earlier_readings_are_earlier():
    t = pd.DataFrame({"day": np.repeat(pd.date_range("2022-01-01", periods=6), 2), "coin": ["A", "B"] * 6, "y": np.arange(12.0) ** 2})
    full = g.before(t, "y")
    t.loc[t.index[-2:], "y"] = [500.0, -500.0]
    assert np.allclose(full.iloc[-2:], g.before(t, "y").iloc[-2:])
    assert full.iloc[:6].isna().all() and full.iloc[6:].notna().all()


def test_gains_count_as_nothing(made):
    ws, lr, listed = made
    d = pd.Timestamp("2022-06-15")
    t, _ = g.design([d], ws, lr.abs(), listed)
    assert (t.owners == 0).all() and (t.own_loss == 0).all()
