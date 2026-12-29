# ruff: noqa: E501
"""models-r04: the mapping of names and the test "live at Binance that day" on made-up data. Run: python -m pytest r04_test_count.py"""
from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

os.environ.setdefault("QUANTDESK_STORE", "/nowhere")
os.environ.setdefault("R04", "/nowhere")
sys.path[:0] = [str(Path(__file__).parent)]
import r04_count as rc  # noqa: E402
import r04_power as rp  # noqa: E402
from r04_names import alive, canon, canon_all  # noqa: E402


@pytest.mark.parametrize("venue, name, day, want", [
    ("hyperliquid", "kPEPE", None, "PEPE"), ("binance", "1000PEPEUSDT", None, "PEPE"), ("binance", "1MBABYDOGEUSDT", None, "BABYDOGE"),
    ("binance", "1000000MOGUSDT", None, "MOG"), ("binance", "1000XUSDT", None, "X"), ("hyperliquid", "KAS", None, "KAS"), ("hyperliquid", "kLUNC", None, "LUNC"),
    ("binance", "1INCHUSDT", None, "1INCH"), ("binance", "0GUSDT", None, "0G"), ("binance", "SLPUSDTSETTLED", None, "SLP"), ("binance", "AERGOUSDTSETTLEDSETTLED", None, "AERGO"),
    ("hyperliquid", "RNDR", None, "RENDER"), ("binance", "RENDERUSDT", None, "RENDER"), ("hyperliquid", "MATIC", None, "POL"), ("binance", "FTMUSDT", None, "S"),
    ("hyperliquid", "NEIROETH", None, "NEIROETH"), ("hyperliquid", "kNEIRO", None, "NEIRO"), ("binance", "RAYSOLUSDT", None, "RAY"),
    ("binance", "LUNAUSDT", "2022-05-01", "LUNC"), ("bybit", "LUNAUSDT", "2022-06-15", "LUNA2"), ("binance", "1000LUNCUSDT", "2023-01-01", "LUNC"),
    ("binance", "LITUSDT", "2024-01-01", "LIT_ENTRY"), ("binance", "LITUSDT", "2026-01-01", "LIT"), ("hyperliquid", "LIT", "2026-01-01", "LIT")])
def test_names(venue, name, day, want):
    assert canon(venue, name, day) == want


def test_whole_column_equals_single_names():
    n = pd.Series(["LUNAUSDT", "LUNAUSDT", "LITUSDT", "1000PEPEUSDT"])
    d = pd.Series(pd.to_datetime(["2022-05-19", "2022-05-20", "2025-12-23", "2024-01-01"]))
    assert list(canon_all("binance", n, d)) == [canon("binance", a, b) for a, b in zip(n, d, strict=True)] == ["LUNC", "LUNA2", "LIT", "PEPE"]


def days(n):
    return pd.date_range("2024-01-01", periods=n)


def test_alive_fills_the_archives_holes_and_keeps_a_pause():
    t = pd.DataFrame({"hole": [1, 1, 0, 0, 0, 1, 1] + [1] * 13, "pause": [1, 1] + [0] * 6 + [1] * 12, "ended": [1] * 5 + [0] * 15, "late": [0] * 10 + [1] * 10}, index=days(20)).astype(bool)
    a = alive(t)
    assert a.hole.all()
    assert a.pause.sum() == 14 and not a.pause.iloc[2:8].any()
    assert a.ended.sum() == 5                                   # nothing after the last bar
    assert not a.late.iloc[:10].any() and a.late.iloc[10:].all()


def test_only_the_days_without_binance_count():
    live = pd.DataFrame({"X": True, "Y": True, "Z": True}, index=days(10))
    bn = pd.DataFrame({"X": [False] * 6 + [True] * 4, "Y": True}, index=days(10))
    m = rc.lone(live, bn)
    assert m.X.sum() == 6 and m.Y.sum() == 0 and m.Z.sum() == 10            # Z never had one


def test_middle_of_30_days_and_age_use_nothing_later(tmp_path, monkeypatch):
    monkeypatch.setattr(rc, "OUT", tmp_path)
    x = pd.concat([pd.DataFrame({"coin": "OLD", "day": days(60), "usd": 1e6, "live": True}), pd.DataFrame({"coin": "kNEW", "day": days(60)[10:], "usd": np.r_[np.full(40, 1.0), np.full(10, 9e9)], "live": True}),
                   pd.DataFrame({"coin": "NFTI", "day": days(60), "usd": 1e9, "live": True})])
    x.to_parquet(tmp_path / "t.parquet")
    p = rc.panel("t", "hyperliquid")
    assert list(p["live"].columns) == ["NEW", "OLD"]                        # an index of pictures is no coin
    assert p["age"].NEW.iloc[10] == 0 and p["age"].NEW.iloc[40] == 30 and (p["age"].OLD == 9999).all()
    assert p["med"].NEW.iloc[:50].max() == 1.0 and np.isnan(p["med"].NEW.iloc[5])
    x.loc[x.day > days(60)[30], "usd"] = 7e9
    x.to_parquet(tmp_path / "t.parquet")
    q = rc.panel("t", "hyperliquid")
    pd.testing.assert_frame_equal(p["med"].iloc[:31], q["med"].iloc[:31])


def test_describe():
    m = pd.DataFrame({"a": [True] * 10, "b": [True] * 4 + [False] * 3 + [True] * 3}, index=days(10))
    d = rc.describe(m, "x")
    assert (d["median"], d["low"], d["high"], d["coin_days"], d["steady"], d["spell"]) == (2, 1, 2, 17, ["a"], 4)


def test_swing_and_chance():
    r = np.random.default_rng(1).normal(0, .04, (4000, 40))
    w = np.zeros(40)
    w[:8], w[8:16] = .5 / 8, -.5 / 8                                        # a fifth on each side of 40 coins
    assert abs((r @ w).std() * 365**.5 / rp.raw(.04, 0, 40) - 1) < .04
    assert abs(rp.chance(0, .2, 1, 700) - 5) < .01 and abs(rp.chance(.2 * 2.4865, .2, 1, 365) - 80) < .1
    x = pd.DataFrame(r + np.random.default_rng(2).normal(0, .05, (4000, 1)), index=pd.date_range("2010-01-01", periods=4000))
    s = rp.scatter(x, x.notna())
    assert abs(s["s"] - .04) < .001 and abs(s["rho"]) < .04                 # the day's mean takes the common move out
