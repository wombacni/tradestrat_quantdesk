# ruff: noqa: E501, E731
"""momentum-r08: the program of the one look, on made-up data only."""

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HOME = str(Path(__file__).resolve().parents[1] / "scripts/research/center/momentum")
sys.path.insert(0, HOME)
look = pytest.importorskip("r08_look")
sys.path.remove(HOME)                      # other departments have programs of the same name


@pytest.fixture(autouse=True)
def store(monkeypatch):
    """The programs read the path when they are loaded; no test opens the store. Only for this file."""
    monkeypatch.syspath_prepend(HOME)
    if "QUANTDESK_STORE" not in os.environ:
        monkeypatch.setenv("QUANTDESK_STORE", "/nonexistent")


def market(seed=1, days=250, shares=120, fall=0.0, all_fall=0.0, light=0.0):
    """Made-up share-days: one in 60 a heavy fall with results that goes on by `fall`, one in 40 a light one going on by `light`."""
    g = np.random.default_rng(seed)
    d = pd.bdate_range("2017-02-01", periods=days)
    z = pd.DataFrame({"date": np.repeat(d, shares), "label": np.tile([f"MU.{i}" for i in range(shares)], days)})
    n = len(z)
    z["grp"] = np.tile(np.arange(shares) % 3 + 1, days)
    z["sig"], z["usual"], z["yc"] = .02, 1e9, 50.0
    z["third"] = np.tile(np.arange(shares) // 3 % 3 + 1, days)
    kind = g.choice([0, 1, 2], n, p=[1 - 1 / 60 - 1 / 40, 1 / 60, 1 / 40])
    z["g"] = np.where(kind > 0, -g.uniform(.8, 8, n), g.uniform(-.5, .5, n))
    z["gap"], z["share"] = z.g * z.sig, np.where(kind == 1, .05, .001)
    z["res"], z["r201"] = kind > 0, False
    z["o_px"] = 50.0
    move = g.normal(0, .02, n) + g.normal(0, .01, days).repeat(shares) + all_fall + np.where(kind == 1, fall, 0) + np.where(kind == 2, light, 0)
    z["exit"] = z.o_px * (1 + move)
    return z


def parts(z):
    g = look.groups(z)
    return look.lead(z, g["case"], g["pool"], "o_px", "exit"), look.lead(z, g["control"], g["pool"], "o_px", "exit")


def test_nothing_planted_and_a_falling_market_give_no_lead():
    x, y = parts(market(all_fall=-.02))
    r = look.two(x.lead, x.date)
    assert all(abs(r[k][0]) < 3 * r[k][1] for k in ("cases", "days"))
    v = look.versus(x, y)
    assert all(abs(v[k][0]) < 3 * v[k][1] for k in ("cases", "days"))


def test_a_planted_fall_is_a_gain_of_its_size_less_cost():
    a, b = parts(market())[0], parts(market(fall=-.01))[0]
    assert np.allclose(b.lead - a.lead, 100) and np.allclose(b.lead - b.net, 7)


def test_control_with_the_same_fall_takes_the_volume_away():
    base, both = look.versus(*parts(market())), look.versus(*parts(market(fall=-.01, light=-.01)))
    only = look.versus(*parts(market(fall=-.01)))
    assert abs(both["cases"][0] - base["cases"][0]) < 1e-6 and abs(only["days"][0] - base["days"][0] - 100) < 1e-6


def test_control_is_weighted_to_the_depth_of_the_cases_both_ways():
    x, y = parts(market())
    deep = lambda q: np.where((q.g < -3) & (q.gap <= -.10), 80.0, 8.0)
    x["lead"], y["lead"] = deep(x), deep(y)
    y = pd.concat([y, y[y.g > -1.5]] * 3, ignore_index=True)
    r = look.versus(x, y)
    assert abs(r["cases"][0]) < 1e-9 and abs(r["days"][0]) < 1e-9


def test_errors_know_that_a_day_is_one_bet():
    d = np.repeat(np.arange(100), 5)
    v = np.random.default_rng(0).normal(0, 1, 100).repeat(5)
    r = look.two(v, d)
    assert r["cases"][1] == pytest.approx(r["days"][1], rel=.02) and r["days"][1] == pytest.approx(.1, rel=.25)


def test_account_never_owes_and_shares_out_a_full_day():
    d = pd.bdate_range("2017-02-01", periods=3)
    x = pd.DataFrame({"date": [d[1]] * 20, "raw": -1000.0, "usual": 1e12})
    k = look.account(x, d)
    assert k["worst"] == pytest.approx(-.1007) and k["loss"] == pytest.approx(-.1007)
    assert look.account(x.head(5), d)["worst"] == pytest.approx(-.05035)


def test_lean_is_positive_when_the_stand_ins_flatter():
    x = pd.DataFrame({"date": [1], "sh_open": [101.0], "o_px": [100.0], "d_close": [99.0], "c_px": [100.0], "sh_prev": [50.5], "yc": [50.0]})
    assert look.lean(x)[0].iloc[0] == pytest.approx(200)
    assert len(look.lean(x.assign(sh_prev=80.0))[0]) == 0                 # another company behind the same letters


def test_signal_ignores_the_day_itself():
    frame = pytest.importorskip("r08_frame")
    g = np.random.default_rng(3)
    d, n = pd.bdate_range("2017-02-01", periods=90), [f"MU.{i}" for i in range(6)]
    w = lambda v: pd.DataFrame(v, index=d, columns=n)
    close = w(50 * np.exp(np.cumsum(g.normal(0, .02, (90, 6)), 0)))
    usd, low, sus, grp, out = w(np.full((90, 6), 1e8)), close * .99, w(np.zeros((90, 6))), w(np.ones((90, 6), int)), w(np.zeros((90, 6), bool))
    pre, pdv = close.shift() * .9, w(np.full((90, 6), 5e6))
    a = frame.signal(pre, pdv, usd, close, close, low, sus, grp, out, d)
    noise = [x.copy() for x in (usd, close, low, sus)]
    for x in noise:
        x.iloc[-1] = 7.0
    b = frame.signal(pre, pdv, noise[0], noise[1], noise[1], noise[2], noise[3], grp, out, d)
    assert len(a[a.date == d[-1]]) == 6
    pd.testing.assert_frame_equal(a, b)


def test_the_whole_run_on_a_made_up_market_and_only_once(tmp_path, monkeypatch):
    build = pytest.importorskip("r08_build")
    z = market(days=1250, fall=-.01)
    g = np.random.default_rng(5)
    for c in ("o0", "f31", "sh_open"):
        z[c] = z.o_px * (1 + g.normal(0, .001, len(z)))
    z["c_px"] = z["last"] = z["d_close"] = z.exit
    z["sh_prev"] = z.yc
    z["late_exit"], z["o_min"], z["ex"] = False, 570, np.where(np.arange(len(z)) % 2, "NYSE", "Nasdaq")
    z.loc[::11, "o_min"] = 573
    z.loc[z.label.isin(["MU.1", "MU.2"]), "usual"] = 2e7
    up = z.index[::97]
    z.loc[up, ["g", "gap", "share", "res"]] = [2.0, .04, .05, True]
    pd.concat([z.assign(form="old"), z.assign(form="plan")]).to_parquet(tmp_path / "look_frame.parquet", index=False)
    monkeypatch.setattr(build, "OUT", tmp_path)
    monkeypatch.setattr(look, "NOTE", tmp_path / "note.txt")
    monkeypatch.setattr(look, "CSV", tmp_path / "t.csv")
    with pytest.raises(SystemExit, match="step 0"):
        look.main()
    with pytest.raises(SystemExit, match="once"):
        look.main()
    (tmp_path / "look_result.json").unlink()
    monkeypatch.setattr(look, "TOL", 1e9)
    look.main()
    text = (tmp_path / "note.txt").read_text()
    assert "MISSED" not in text and "not shown that heavy" not in text and "Not stopped" in text and "NaN" not in text.replace("nan", "NaN")
    with pytest.raises(SystemExit, match="once"):
        look.main()
