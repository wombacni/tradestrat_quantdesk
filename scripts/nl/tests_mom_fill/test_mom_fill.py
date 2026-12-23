"""mom_fill on made-up data: the simulator against the parent's engine, the fill prices, the
rankings (look-ahead probe), the minute extract and every reading end to end."""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_mom_fill import data, report, rule  # noqa: E402


def panel(n=700, k=9, seed=1):
    rng = np.random.default_rng(seed)
    days = pd.bdate_range("2017-06-01", periods=n, name="date")
    cols = [f"S{i}" for i in range(k)]
    close = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0, 0.02, (n, k)), axis=0)), days, cols)
    raw = close * 2.0
    prices = close.assign(QQQ=100 * np.exp(np.cumsum(rng.normal(0, 0.01, n))))

    def around(sd):
        return raw * (1 + rng.normal(0, sd, raw.shape))

    extra = {"member": pd.DataFrame(True, days, cols), "close_raw": raw,
             "store_open": close * (1 + rng.normal(0, 0.01, raw.shape)),
             "close_cross": around(0.0005), "open_cross": around(0.01),
             "first_open": around(0.01), "px_signal": around(0.002), "px_fill": around(0.002)}
    rf = pd.Series(0.0001, days, name="rf")
    return SimpleNamespace(prices=prices, rf=rf, extra=extra)


def test_close_fill_at_store_close_is_the_parent_engine():
    out = report.parent_reproduction(panel())
    assert max(out.values()) < 1e-12


def test_open_fill_holds_old_book_overnight_and_charges_cost():
    level = np.array([[10.0, 10.0], [10.0, 10.0], [12.0, 10.0]])
    fill = np.array([[10.0, 10.0], [10.0, 10.0], [11.0, 10.0]])
    out = rule.simulate(level, fill, {1: np.array([1.0, 0.0]), 2: np.array([0.0, 1.0])},
                        np.zeros(3), 10)
    assert np.isclose(out["net"][1], -0.001)
    # old name 10 -> 11 overnight, then both legs traded at the fill, new name flat
    assert np.isclose(out["net"][2], 1.1 * (1 - 0.002) - 1)


def test_fill_replacements():
    level = pd.DataFrame([[100.0, 100.0, 100.0]])
    raw = level * 2
    cross = pd.DataFrame([[202.0, np.nan, 260.0]])
    fill, replaced = rule.ratio_fill(level, raw, cross, 0.02)
    assert fill.iloc[0].tolist() == [101.0, 100.0, 100.0]
    assert replaced.iloc[0].tolist() == [False, True, True]
    first = pd.DataFrame([[np.nan, 198.0, np.nan]])
    fill, replaced = rule.open_fill(level, raw, pd.DataFrame([[202.0, np.nan, np.nan]]), first,
                                    pd.DataFrame([[1.0, 1.0, 97.0]]))
    assert fill.iloc[0].tolist() == [101.0, 99.0, 97.0]
    assert replaced.iloc[0].tolist() == [False, True, True]


def test_minute_extract_times():
    sessions = pd.DataFrame({"close": [pd.Timestamp("2020-11-27 13:00")]},
                            index=[pd.Timestamp("2020-11-27")])
    stamps = pd.to_datetime([f"2020-11-27 {t}" for t in
                             ("09:30", "12:39", "12:40", "12:41", "12:42")])
    bars = pd.DataFrame({"open": [1.0, 2, 3, 4, 5], "close": [10.0, 20, 30, 40, 50]}, stamps)
    got = data.day_prices(bars, sessions).iloc[0]
    assert (got["first_open"], got["px_signal"], got["px_fill"]) == (1.0, 30.0, 40.0)


def test_lookahead_probe_passes_and_catches_a_peek(monkeypatch):
    p = panel()
    assert report.probe(p)["ok"]
    monkeypatch.setattr(rule, "score_of", lambda close: close.shift(0) / close.shift(126) - 1)
    assert not report.probe(p)["ok"]


def test_shifted_ranking_is_the_ranking_of_the_earlier_day():
    p = panel()
    close = p.prices.drop(columns="QQQ")
    member = p.extra["member"]
    day = close.index[400]
    a = rule.picks(close, member, [day], 1)[day]
    b = rule.picks(close, member, [close.index[399]], 0)[close.index[399]]
    assert a.equals(b)


def test_outcomes():
    assert rule.outcome({"diff": 0.02, "lo": 0.001, "hi": 0.04}) == "difference"
    assert rule.outcome({"diff": 0.001, "lo": -0.005, "hi": 0.006}) == "no difference"
    assert rule.outcome({"diff": 0.02, "lo": -0.01, "hi": 0.05}) == "not decided"


def test_all_readings_run(monkeypatch):
    monkeypatch.setitem(rule.CONFIG, "bootstrap", {"draws": 200, "mean_block": 21, "seed": 0})
    monkeypatch.setitem(rule.CONFIG, "last_rebalance", "2019-12-31")
    p = panel()
    out, daily = report.evaluate(p)
    assert out["cost_5bp"]["b_minus_a"]["outcome"] in ("difference", "no difference",
                                                       "not decided")
    assert daily.shape[1] == 2 * len(report.FORMS) + 1 and not daily.isna().any().any()
    assert report.paper_match(p, report.all_picks(p)[0])["differ"] == []
    dev, four = report.evaluate(p, ("a", "b", "c", "d"), [5])
    assert four.shape[1] == 5 and dev["cost_5bp"]["shifts_minus_a"] == {}
    assert rule.schedule_of(p.prices.index[:420])[-1] < p.prices.index[419]
    same = rule.cagr_diff(daily["a_5bp"], daily["a_5bp"])
    assert same["diff"] == same["lo"] == same["hi"] == 0
