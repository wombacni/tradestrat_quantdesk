"""Made-up data for events_flow-r09. Run: pytest -q
scripts/research/center/events_flow/r09_test.py"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import r09_inputs as inp  # noqa: E402
import r09_learn as le  # noqa: E402
import r09_state as st  # noqa: E402

COINS = [f"C{i:02d}" for i in range(16)]
USE = ["r1", "r7", "r28", "a", "b", "c", "e"]


@pytest.fixture(autouse=True)
def fewer_seeds(monkeypatch):
    monkeypatch.setattr(le, "SEEDS", 1)


def drift(rng, days, keep):
    x = np.zeros((days, len(COINS)))
    x[0] = rng.normal(size=len(COINS))
    for i in range(1, days):
        x[i] = keep * x[i - 1] + np.sqrt(1 - keep**2) * rng.normal(size=len(COINS))
    return x


def world(kind: str, seed: int = 1) -> pd.DataFrame:
    """Public inputs a, b, c, e; people whose share under water hangs on the returns and on (state)
    a, or on (trait)
    a level of the coin that input b also carries, or on nothing (noise)."""
    rng = np.random.default_rng(seed)
    days = pd.date_range("2023-11-04", "2025-01-01")
    n = len(days)
    v = {
        k: drift(rng, n, r)
        for k, r in dict(r1=0.0, r7=0.85, r28=0.96, a=0.97, b=0.97, c=0.9, e=0.5).items()
    }
    level = rng.normal(size=len(COINS))
    v["b"] = level + 0.05 * v["b"]
    hidden = {
        "state": 1.2 * v["a"],
        "trait": 1.2 * level * np.ones((n, 1)),
        "noise": 1.2 * drift(rng, n, 0.97),
    }[kind]
    p = 1 / (1 + np.exp(-(-0.5 * v["r1"] - 0.8 * v["r7"] - 0.8 * v["r28"] + hidden)))
    buyers = rng.integers(40, 200, p.shape)
    half = buyers // 2
    k0, k1 = rng.binomial(half, p), rng.binomial(buyers - half, p)
    f = pd.DataFrame(
        {
            "d": np.repeat(days, len(COINS)),
            "coin": np.tile(COINS, n),
            "uw": ((k0 + k1) / buyers).ravel(),
            "n": buyers.ravel(),
            "n0": half.ravel(),
            "n1": (buyers - half).ravel(),
        }
    )
    for k, x in v.items():
        f[k] = (pd.DataFrame(x).rank(axis=1, pct=True) - 0.5).to_numpy().ravel()
    f["age"], f["size"] = (
        np.tile(rng.permutation(16) / 16 - 0.5, n),
        np.tile(rng.permutation(16) / 16 - 0.5, n),
    )
    for k in ("crude5", "crude20", "crude60"):
        f[k] = f.c
    for k in le.PATH:
        f[k] = f[k] if k in f else f.e
    return f


def test_planted_state_is_found():
    out = le.study(world("state"), USE, shuffles=0)
    assert out["verdict"].startswith("STATE")
    assert out["score"]["learner (trees)"]["last months"]["mean"] > 0.6
    assert out["state"]["learner (trees)"]["last months"]["mean"] > 0.5


@pytest.mark.parametrize("seed", [1, 3, 5])
def test_constant_trait_is_recognised(seed):
    """Worlds 3 and 5 are the ones that came nearest to fooling the line in a trial of eight."""
    out = le.study(world("trait", seed), USE, shuffles=0)
    assert out["verdict"].startswith("TRAIT")
    assert out["state"]["learner (trees)"]["fit months"]["mean"] < 0.3
    assert out["last months, seen coins only"]["own mean of the fit months"] > 0.8


def test_trait_that_passes_the_lines_is_no_state():
    assert le.verdict(0.7, 0.6, 0.1, 0.1, 0.0, 0.0).startswith("TRAIT")
    assert le.verdict(0.7, 0.6, 0.6, 0.5, 0.68, 0.1).startswith("TRAIT")
    assert le.verdict(0.7, 0.6, np.nan, 0.5, 0.0, 0.0).startswith("TRAIT")
    assert le.verdict(0.49, 0.6, 0.5, 0.5, 0.0, 0.0).startswith("DEAD")
    assert le.verdict(0.6, 0.39, 0.5, 0.5, 0.0, 0.0).startswith("DEAD")
    assert le.verdict(np.nan, 0.6, 0.5, 0.5, 0.0, 0.0).startswith("DEAD")
    assert le.verdict(0.5, 0.4, 0.3, 0.3, 0.0, 0.0).startswith("STATE")


def test_nothing_there_is_dead():
    c = world("noise")
    x = c.set_index(["d", "coin"])
    out = le.study(c, USE, x, shuffles=2)
    assert out["verdict"].startswith("DEAD")
    assert abs(out["score"]["learner (trees)"]["fit months"]["mean"]) < 0.3
    assert len(out["chance"]["last months"]) == 2


def test_a_look_into_the_last_months_is_caught():
    c = world("state")
    with pytest.raises(le.HeldOut):
        le.train(c, USE, le.Line)
    first = le.unseen(c, USE, le.Trees)
    late = (c.d > le.SPLIT).to_numpy()
    z = c.copy()
    z.loc[late, "uw"] = np.random.default_rng(3).random(late.sum())
    assert np.array_equal(first, le.unseen(z, USE, le.Trees))


@pytest.mark.parametrize("kind", [le.Line, le.Trees])
def test_the_coin_judged_is_not_in_its_fit(kind):
    c = world("state")
    first = le.unseen(c, USE, kind)
    me = (c.coin == "C03").to_numpy()
    z = c.copy()
    z.loc[me, "uw"] = np.random.default_rng(3).random(me.sum())
    then = le.unseen(z, USE, kind)
    assert np.array_equal(first[me], then[me])
    assert not np.array_equal(first[~me], then[~me])


def test_a_coin_never_seen_gets_the_model_of_all():
    c = world("state")
    c = c[~((c.coin == "C05") & (c.d <= le.SPLIT))].reset_index(drop=True)
    g = le.unseen(c, USE, le.Line)
    assert np.isfinite(g).all()
    me = (c.coin == "C05").to_numpy()
    whole = le.train(c[c.d <= le.SPLIT], USE, le.Line)
    assert np.allclose(g[me], whole.predict(c.loc[me, USE].to_numpy(float)))


def made_tables(seed=0, coins=12, days=260):
    rng = np.random.default_rng(seed)
    at, cols = pd.date_range("2023-01-02", periods=days), [f"X{i}" for i in range(coins)]
    f = lambda x: pd.DataFrame(x, at, cols)  # noqa: E731
    close = 10 * np.exp(np.cumsum(rng.normal(0, 0.04, (days, coins)), 0))
    quote = rng.lognormal(10, 0.5, (days, coins))
    return {
        "close": f(close),
        "quote": f(quote),
        "buy": f(quote * rng.uniform(0.4, 0.6, (days, coins))),
        "funding": f(rng.normal(0, 1e-4, (days, coins))),
        "var": f(rng.uniform(0.001, 0.004, (days, coins))),
        "coins": f(quote / close),
        "oi": f(1000 * np.exp(np.cumsum(rng.normal(0, 0.05, (days, coins)), 0))),
        "ls_all": f(rng.uniform(0.5, 3, (days, coins))),
        "ls_top": f(rng.uniform(0.5, 3, (days, coins))),
    }


def test_inputs_know_no_later_day():
    t = made_tables()
    x = inp.ranked(inp.raw_inputs(t), t["close"])
    cut = t["close"].index[219]
    z = {k: v.copy() for k, v in t.items()}
    for v in z.values():
        v.iloc[220:] = v.iloc[220:] * np.random.default_rng(4).uniform(0.2, 5, v.iloc[220:].shape)
    y = inp.ranked(inp.raw_inputs(z), z["close"])
    old = x.index.get_level_values("d") <= cut
    pd.testing.assert_frame_equal(x[old], y.loc[x.index[old]])
    assert not np.allclose(x[~old], y.loc[x.index[~old]])


def test_ledger_by_hand():
    now, paid = np.array([[10.0], [8.0], [12.0]]), np.array([[10.0], [9.0], [11.0]])
    oi = np.array([[100.0], [200.0], [200.0]])
    w = inp.ledger(paid, now, oi, leave=0.5)
    # day 2: half leaves, 100 kept of 100 before (unknown), 100 added: (0.5 + 1) / 2 = 0.75
    # new at 9, above 8
    assert np.isnan(w[0, 0]) and w[1, 0] == pytest.approx(1.0) and w[2, 0] == pytest.approx(0.0)


def test_positions_by_hand():
    d0 = int(pd.Timestamp("2024-03-01").timestamp())
    hour = 3600
    t = pd.DataFrame(
        [
            (1, d0 + 1 * hour, "increase", 100.0, 100.0, 10.0),
            (1, d0 + 2 * hour, "increase", 100.0, 200.0, 20.0),
            (1, d0 + 30 * hour, "decrease", 150.0, 50.0, 30.0),
            (1, d0 + 50 * hour, "decrease", 50.0, 0.0, 30.0),
            (2, d0 + 3 * hour, "increase", 100.0, 100.0, 10.0),
            (2, d0 + 5 * hour, "decrease", 100.0, 0.0, 9.0),
        ],
        columns=["account", "timestamp", "type", "sizeDeltaUsd", "sizeInUsd", "px"],
    )
    t["market"], t["contract"], t["isLong"], t["block"] = "m", "C", True, range(len(t))
    price, opened = st.entries(t)
    assert (
        price[1] == pytest.approx(200 / 15)
        and price[2] == pytest.approx(200 / 15)
        and opened[2] == d0 + hour
    )
    close = pd.DataFrame(
        {"C": [13.0, 14.0, 5.0]}, pd.to_datetime(["2024-03-02", "2024-03-03", "2024-03-04"])
    )
    h = st.holders(t, close)
    assert h.account.tolist() == [1, 1] and h.under.tolist() == [
        True,
        False,
    ]  # shut before the third midnight


def test_a_day_without_a_rest_is_left_out():
    c = world("state")
    c = c[c.d <= le.SPLIT].reset_index(drop=True)
    c.loc[c.d == c.d.min(), "uw"] = 0.5
    e = le.errors(c.uw.to_numpy(), c.a.to_numpy(), c, np.ones(len(c), bool))
    assert np.isfinite(e["mean"]) and np.isfinite(e["error"]) and e["days"] == c.d.nunique() - 1


def test_rest_is_free_of_the_returns():
    c = world("state").iloc[: 16 * 40]
    r = c[le.RET].to_numpy()
    d = c.d.to_numpy()
    e = st.rest(c.uw.to_numpy(), r, d)
    for k in range(3):
        assert abs(st.by_day(e, r[:, k], d)).max() < 0.05
    assert st.by_day(e, e, d).mean() == pytest.approx(1)
