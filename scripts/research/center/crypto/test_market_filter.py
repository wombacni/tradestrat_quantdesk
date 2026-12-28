# ruff: noqa: E501
"""Tests of `market_filter.py` on made-up data only: ``QUANTDESK_STORE=... python -m pytest -q scripts/research/center/crypto/test_market_filter.py``."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QUANTDESK_STORE", "/nonexistent")                         # nothing here reads the store
sys.path.insert(0, str(Path(__file__).resolve().parent))
import market_filter as mf  # noqa: E402

DAYS = pd.date_range("2020-01-02", "2024-12-31", freq="D")
A, E = mf.CFG["periods"]["decide"]
COINS = ["BTCUSDT"] + [f"C{i:02d}USDT" for i in range(39)]


def prices(seed: int = 1, drift: float = 0.004, edge_cut: float = 0.0, edge_keep: float = 0.0, cost: bool = True) -> tuple[dict, pd.DataFrame, pd.DataFrame, pd.Series]:
    """A market with long rises and falls. Half of the coins changes sides every 40 days between long and short; `edge_cut` is what the side the
    filter cuts makes beyond the mean coin (a day, in the book's favour), `edge_keep` the same for the other side."""
    rng, T, N = np.random.default_rng(seed), len(DAYS), len(COINS)
    up = np.zeros(T, bool)
    t, s = 0, True
    while t < T:
        n = int(rng.integers(120, 260))
        up[t : t + n] = s
        t, s = t + n, not s
    side = np.where((np.arange(T)[:, None] // 40 + np.arange(N)[None, :]) % 2, 1.0, -1.0)      # +1 long, -1 short, decided at the close of the day
    market = np.where(up, drift, -drift) + rng.normal(0, 0.02, T)
    r = market[:, None] + rng.normal(0, 0.015, (T, N))
    state = mf.rising(pd.Series(100 * np.exp(np.cumsum(r[:, 0])), DAYS), "A 0% keep").to_numpy()[:, None] == 1     # as the filter sees it, from Bitcoin alone
    planted = np.where(np.where(state, side < 0, side > 0), edge_cut, edge_keep) * side
    r[1:, 1:] += planted[:-1, 1:]                                                # in the return after the decision, Bitcoin left out
    c = pd.DataFrame(100 * np.exp(np.cumsum(r, axis=0)), DAYS, COINS)
    P = {"close": c, "fill_last": c, "quote": c * 0 + 5e7 * np.exp(rng.normal(0, 0.3, (T, N))), "hs": c * 0 + (2e-4 if cost else 0.0),
         "funding_day": c * 0, "funding_held": c * 0, "buy": c * 0 + 2.5e7, "ls_all": c * 0 + 1.0, "ls_top": c * 0 + 1.0, "oi": c * 0 + 1e8}
    return P, pd.DataFrame(side / N, DAYS, COINS), pd.DataFrame(True, DAYS, COINS), c["BTCUSDT"]


def world(**kw) -> mf.World:
    P, h, ok, btc = prices(**kw)
    trend = pd.Series(np.random.default_rng(5).normal(0.0005, 0.01, len(DAYS)), DAYS)
    return mf.World(P, ok, h, btc, trend, str(A), str(E))


def judged(w: mf.World) -> tuple[str, dict, pd.DataFrame]:
    T, main = mf.table(w)
    n = {k: v["net"] for k, v in main.items()}
    D = mf.draws(len(n["filter"]))[:1000]
    L = {k: mf.lead(n["filter"], n[k], D) for k in n if k != "filter"}
    v, _ = mf.verdict(T, L, mf.by_phase(main, w.up[mf.MAIN[0]]), main)
    return v, L, T


def test_full_strength_is_the_parent():
    w = world()
    for k in mf.KEYS:
        assert (mf.cut(w.h, w.up[k], 1.0) == w.h).all().all()


def test_the_right_side_is_cut():
    h = pd.DataFrame([[1.0, -1.0]] * 3, DAYS[:3], ["a", "b"])
    f = mf.cut(h, pd.Series([1.0, 0.0, 0.5], DAYS[:3]), 0.5)
    assert f.to_numpy().tolist() == [[1.0, -0.5], [0.5, -1.0], [0.75, -0.75]]


def test_the_forms_of_the_plan():
    assert len(mf.FORMS) == 36 and len(mf.KEYS) == 15 and mf.MAIN == ("A 4% keep", 0.5) and mf.MAIN in mf.FORMS.values()
    assert sum(k.startswith("A") for k in mf.FORMS) == 28


def test_band_by_hand():
    g = pd.Series([0.01, -0.01, 0.02, 0.05, 0.01, -0.03, -0.05, 0.03, 0.041])
    assert mf.hold(g, 0.04).tolist() == [1, 0, 1, 1, 1, 1, 0, 0, 1]              # sign before the first exit, then the old state
    n = mf.hold(g, 0.04, "neutral")
    assert n.isna().tolist() == [True, True, True, False, True, True, False, True, False] and n.dropna().tolist() == [1, 0, 1]
    assert mf.hold(g).tolist() == mf.hold(g, 0.0, "neutral").tolist() == (g > 0).astype(float).tolist()


def test_band_zero_equals_no_band_and_neutral_leaves_the_book_alone():
    P, h, ok, btc = prices()
    up = mf.states(P, ok, btc)
    old = (mf.ema(btc, 20) > mf.ema(btc, 200)).astype(float)
    assert (up["A 0% keep"] == old).all()
    r = mf.ema(btc, 20) / mf.ema(btc, 200) - 1
    f = mf.cut(h, up["A 4% neutral"], 0.5)
    inside = r.abs() <= 0.04
    assert 0 < inside.sum() < len(r)
    assert (f[inside] == h[inside]).all().all() and not (f[~inside] == h[~inside]).all(axis=1).any()
    assert (mf.cut(h, up["A 4% keep"], 0.5)[~inside] == f[~inside]).all().all()  # outside the band both do the same


def test_crossings():
    """A rise, a short dip of the pair that turns back, a real fall: the narrow band moves later or not at all."""
    d = pd.date_range("2016-01-01", periods=1100)
    x = pd.Series(np.r_[np.linspace(100, 200, 700), np.full(400, 200.0)], d)
    e = pd.Series(np.r_[np.linspace(100, 200, 700), np.linspace(199, 60, 400)], d)
    assert mf.crossings(x, x).empty
    c = mf.crossings(e, e)
    assert c.to.tolist() == ["falling"] and c["turned back in 30 days"].tolist() == ["no"] and (c[["3%", "4%", "5%"]] == "seen").all().all()
    assert 0 < c["3% days later"][0] < c["4% days later"][0] < c["5% days later"][0] and c["5% price, %"][0] < c["3% price, %"][0] < 0
    dip = pd.Series(np.r_[np.linspace(100, 200, 500), np.full(200, 200.0), np.full(12, 190.0), np.linspace(203, 300, 388)], d)
    c = mf.crossings(dip, dip)
    assert c.to.tolist() == ["falling", "rising"] and c["turned back in 30 days"].tolist() == ["yes", "no"]
    assert c["5%"].tolist() == ["avoided", "there already"]


def test_ema_by_hand():
    x = pd.Series([1.0, 2.0, 4.0])
    assert mf.ema(x, 3).tolist() == [1.0, 1.5, 2.75]


def test_comparison_2_identity_without_costs():
    """Filter less (parent plus bet) = -(1 - m) x what the cut side makes beyond the mean coin."""
    P, h, ok, btc = prices(edge_cut=0.001, cost=False)
    w = mf.World(P, ok, h, btc, pd.Series(0.0, DAYS), str(A), str(E))
    m = 0.25
    f = mf.cut(h, w.up["A 0% keep"], m)
    a = w.run(f, 0)["net"] - w.run(mf.with_bet(h, f, ok, "2 mean coin"), 0)["net"]
    up = w.up["A 0% keep"].to_numpy()[:, None] == 1
    side = h.where(np.where(up, h < 0, h > 0), 0.0)
    beyond = (side * w.R.sub(w.R.where(ok).mean(axis=1), axis=0).fillna(0)).sum(axis=1).loc[w.a : w.e]
    assert np.allclose(a, -(1 - m) * beyond, atol=1e-12)
    assert np.allclose(f.sum(axis=1), mf.with_bet(h, f, ok, "2 Bitcoin").sum(axis=1))


@pytest.mark.parametrize("seed", [1, 2, 3])
def test_a_trend_market_gives_a_trend_bet(seed):
    """The choice of coins works on both sides: the filter beats the parent by its market bet, earns less than parent plus bet, and is never BETTER."""
    w = world(drift=0.012, edge_cut=0.0002, edge_keep=0.0002, seed=seed)
    v, L, _ = judged(w)
    c = w.compare(*mf.MAIN, fee=0)
    assert L["1 parent"][0] > 0 and v != "BETTER"
    assert c["filter"]["price"].sum() < c["2 mean coin"]["price"].sum()
    if min(L[k][0] for k in mf.TWO) <= 0:
        assert v.startswith("A TREND BET WITH ANOTHER NAME") and ("is open" in v) == (L["1 parent"][1] <= 0), (v, L)
    assert seed != 1 or v.startswith("A TREND BET WITH ANOTHER NAME"), (v, L)


def test_failing_choice_on_the_cut_side_is_found():
    v, L, _ = judged(world(edge_cut=-0.0025, edge_keep=0.0025))
    assert v == "BETTER", (v, L)


@pytest.mark.parametrize("seed", range(4))
def test_nothing_there_is_never_better(seed):
    assert judged(world(seed=seed, drift=0.0))[0] != "BETTER"


def made_up_store(tmp_path: Path, P: dict) -> None:
    rng = np.random.default_rng(3)
    d = tmp_path / "ext/coinbase_daily_full"
    d.mkdir(parents=True)
    c = P["close"]
    for n in c:
        pd.DataFrame({"close": c[n] * np.exp(rng.normal(0, 0.001, len(c))), "money": 1e6 * np.exp(rng.normal(0, 0.5, len(c)))}).to_parquet(d / f"{n[:-4]}.parquet")


def test_no_look_ahead(tmp_path, monkeypatch):
    """Everything after day t is spoiled, at Binance and at Coinbase: no position of parent, filter or bet up to t moves."""
    P, _, _, btc = prices()
    made_up_store(tmp_path, P)
    monkeypatch.setattr(mf.reg, "STORE", tmp_path)

    def positions(P: dict, btc: pd.Series) -> dict:
        ok = mf.signals(P)[1]
        h, up = mf.parent(P), mf.states(P, ok, btc)
        out = {"parent": h}
        for k in mf.KEYS:
            f = out[k] = mf.cut(h, up[k], 0.5)
            out |= {f"{k} {x}": mf.with_bet(h, f, ok, x) for x in mf.TWO}
        return out

    t = pd.Timestamp("2023-06-15")
    a = positions(P, btc)
    noise = np.random.default_rng(9)
    late = P["close"].index > t
    Q = {k: v.mask(np.broadcast_to(late[:, None], v.shape), v * np.exp(noise.normal(0, 0.5, v.shape))) for k, v in P.items()}
    b_btc = btc.where(~late, btc * np.exp(noise.normal(0.5, 0.5, len(btc))))
    for f in (tmp_path / "ext/coinbase_daily_full").glob("*.parquet"):
        d = pd.read_parquet(f)
        d.loc[d.index > t] *= np.exp(noise.normal(0, 0.5, (int(late.sum()), 2)))
        d.to_parquet(f)
    b = positions(Q, b_btc)
    assert a["parent"].loc[:t].abs().sum().sum() > 100                           # there is a book to look at
    for k in a:
        # the fill of day t itself (an hour later) is part of the spoiled day only for returns, never for positions
        assert np.allclose(a[k].loc[:t], b[k].loc[:t], atol=1e-12), k
        assert not np.allclose(a[k].loc[t:], b[k].loc[t:]), k


def test_turns_and_phases():
    x = pd.Series(np.r_[np.linspace(100, 200, 300), np.linspace(199, 80, 200)], pd.date_range("2022-01-01", periods=500))
    r = mf.turns(x, "A 0% keep", "2022-01-01", "2023-12-31")
    assert r.to.tolist() == ["falling"] or r.to.tolist() == ["rising", "falling"]
    last = r.iloc[-1]
    assert (last.day - pd.Timestamp("2022-10-27").date()).days == last["days since the turn"] and last.distance < 0
    assert mf.phases(pd.Series([1, 1, 0, 0, 1])).tolist() == [1, 1, 2, 2, 3]
    y = pd.Series([1.0] * 12 + [0.0] * 3 + [1.0] * 11 + [0.0] * 10)
    assert mf.phases(y, 10).tolist() == [1] * 26 + [2] * 10


def test_state_e_is_known_at_the_decision():
    """The mean coin moves by the return up to 00:00 of the day itself, over the coins of the day before."""
    c = pd.DataFrame({"a": [1.0, 2.0, 2.0, 2.0], "b": [1.0, 1.0, 3.0, 3.0]}, DAYS[:4])
    ok = pd.DataFrame({"a": [True, True, False, True], "b": [False, True, True, True]}, DAYS[:4])
    assert mf.mean_coin_index({"close": c}, ok).tolist() == pytest.approx([2.0, 2.0 * 2.0, 4.0])


def test_widening_is_at_least_one_and_grows_with_long_phases():
    d = pd.date_range("2021-04-01", periods=1369)
    long, short = (mf.widening(pd.Series(np.arange(1369) // n + 1, d)) for n in (200, 20))
    assert long > short >= 1


def test_lead_and_visible():
    rng = np.random.default_rng(0)
    x = pd.Series(rng.normal(0, 0.01, 1365), pd.date_range("2021-04-01", periods=1365))
    D = mf.draws(len(x))[:500]
    assert mf.lead(x, x, D) == (0, 0, 0)
    got, lo, hi = mf.lead(x + 0.002, x, D)
    assert lo < got < hi and lo > 0
    y = pd.Series(rng.normal(0, 0.01, 1365), x.index)
    assert mf.visible(x + 0.5, y)[1] == pytest.approx(mf.visible(x, y)[1])       # the mean does not enter


def test_report_runs(capsys):
    w = world(edge_cut=0.0004)
    mf.power(w)
    mf.report(w, True, w.btc)
    mf.counts(w.up)
    assert "VERDICT:" in capsys.readouterr().out
