"""Tests of night_day on made-up prices only.

    PYTHONPATH=scripts/nl/data:scripts/nl:. <python> -m pytest scripts/nl/tests_night_day -q
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_night_day import data, preflight, probe, report, rule, synthetic  # noqa: E402

GRID = {"names": [5, 10, 20]}


def small(o, c, kc=None, g=None, ended=None, o_out=None, sf=None):
    """A market of a few days and names, given as lists of rows."""
    c = np.array(c, float)
    o = np.array(o, float)
    days = pd.DatetimeIndex(pd.bdate_range("2020-03-02", periods=len(c)), name="date")
    one = np.ones_like(c)
    return rule.Market(days=days, names=[f"N{i}" for i in range(c.shape[1])], close=c, raw=c,
                       member=one.astype(bool), o_in=o, o_out=o if o_out is None else o_out,
                       c_in=c, c_out=c, kc=c if kc is None else np.array(kc, float),
                       g=one if g is None else np.array(g, float),
                       sf=one if sf is None else np.array(sf, float),
                       ended=(one * 0).astype(bool) if ended is None else np.array(ended, bool))


def test_night_and_session_by_hand():
    m = small([[10, 20], [11, 19], [10, 21]], [[10, 20], [12, 20], [9, 22]],
              kc=[[8, 20], [12, 20], [9, 22]])
    book = {0: ([0, 1], 2)}
    night, orders = rule.simulate(m, book, "night")
    # half of equity each: 0.5/8 and 0.5/20 shares, sized on the price known at 15:48
    s = np.array([0.5 / 8, 0.5 / 20])
    assert orders[0] == (0, "close", 0, s[0])
    assert night["gross"].iloc[0] == pytest.approx(s[0] * 1 + s[1] * -1)
    assert night["traded"].iloc[0] == pytest.approx(s @ [10, 20] + s @ [11, 19])
    session, orders = rule.simulate(m, book, "session")
    s = np.array([0.5 / 10, 0.5 / 20])                      # sized on the close before
    assert orders[0] == (1, "open", 0, s[0])
    assert session["gross"].iloc[0] == pytest.approx(s[0] * 1 + s[1] * 1)
    assert session["traded"].iloc[0] == pytest.approx(s @ [11, 19] + s @ [12, 20])


def test_the_two_parts_make_the_day():
    m = small([[10.0], [11.0], [13.0]], [[10.0], [12.0], [12.5]])
    book = {0: ([0], 1)}
    night = rule.simulate(m, book, "night")[0]["gross"]
    day = m.c_out[1:, 0] / m.o_in[1:, 0] - 1
    whole = rule.hold(m, book)["gross"]
    np.testing.assert_allclose((1 + night) * (1 + day) - 1, whole)


def test_dividend_goes_to_the_night_only():
    g = [[1.0], [10 / 9.5], [1.0]]                          # 0.50 on a close of 10
    m = small([[10.0], [9.5], [9.5]], [[10.0], [9.5], [9.5]], g=g)
    book = {0: ([0], 1)}
    night = rule.simulate(m, book, "night")[0]
    assert night["gross"].iloc[0] == pytest.approx(0.0)
    assert night["traded"].iloc[0] == pytest.approx(1.0 + 0.95)
    assert rule.simulate(m, book, "session")[0]["gross"].iloc[0] == pytest.approx(0.0)
    assert rule.hold(m, book)["gross"].iloc[0] == pytest.approx(0.0)


def test_missing_open_waits_and_blocks_an_entry():
    nan = np.nan
    m = small([[10.0], [nan], [10.0]], [[10.0], [11.0], [10.0]])
    book = {0: ([0], 1)}
    night = rule.simulate(m, book, "night")[0]
    assert night["late"].iloc[0] == 1
    assert night["gross"].iloc[0] == pytest.approx(0.10)    # sold at that day's close
    assert rule.simulate(m, book, "session")[0]["gross"].iloc[0] == 0.0


def test_a_series_that_ends():
    nan = np.nan
    ended = [[0], [0], [1], [1]]
    m = small([[10.0], [10.0], [nan], [nan]], [[10.0], [10.0], [nan], [nan]], ended=ended)
    book = {0: ([0], 1)}
    for frame in (rule.simulate(m, book, "night")[0], rule.hold(m, book)):
        assert list(frame["gross"].round(12)) == [0.0, -0.30, 0.0]
    assert rule.simulate(m, book, "session")[0]["gross"].abs().sum() == 0
    assert rule.simulate(m, book, "night", delist=0.0)[0]["gross"].abs().sum() == 0


def test_all_day_trades_only_the_difference():
    c = [[10.0, 10.0], [20.0, 10.0], [20.0, 10.0]]
    m = small(c, c)
    out = rule.hold(m, {0: ([0, 1], 2), 1: ([0, 1], 2)})
    assert out["gross"].iloc[0] == pytest.approx(0.5)
    assert out["traded"].iloc[0] == pytest.approx(1.0)      # first purchase
    assert out["traded"].iloc[1] == pytest.approx(0.5 / 1.5)  # 0.25 sold, 0.25 bought of 1.5


def test_whole_shares_and_the_minimum_ticket():
    m = small([[30.0], [33.0]], [[30.0], [33.0]], sf=[[4.0], [4.0]])   # as traded: 120
    acc = rule.Account(1000.0, 2e-4, 0.35)
    m.days = m.days[:2]
    frame, orders = rule.simulate(m, {0: ([0], 1)}, "night", account=acc, stop=5)
    assert orders[0][3] == 8 * 4                            # 8 shares of 120
    gain = 32 * 3.0
    assert frame["net"].iloc[0] == pytest.approx((gain - 0.70) / 1000.0)


def bars_for(day: str, minutes: list[str], prices: list[float]) -> pd.DataFrame:
    ts = pd.DatetimeIndex([f"{day} {x}" for x in minutes])
    p = np.array(prices, float)
    return pd.DataFrame({"open": p, "high": p, "low": p, "close": p}, index=ts)


def test_day_fills_early_close_and_missing_minutes():
    bars = pd.concat([
        bars_for("2020-11-25", ["09:30", "09:31", "15:47", "15:49", "15:59"], [1, 2, 3, 4, 5]),
        bars_for("2020-11-27", ["09:30", "09:40", "12:48", "12:49", "12:59"], [6, 7, 8, 9, 10])])
    early = pd.Series([False, True], index=pd.to_datetime(["2020-11-25", "2020-11-27"]))
    out = data.day_fills(bars, early)
    assert list(out["known"]) == [3, 8]
    assert list(out["last"]) == [5, 10]
    assert out["at_open"].iloc[0] == 2 and np.isnan(out["at_open"].iloc[1])
    assert list(out["later"]) == [2, 7]
    assert probe.bar_probe(bars, early, early.index)["ok"]


def test_factors_need_a_listed_event():
    days = pd.bdate_range("2020-06-29", periods=4)
    raw = pd.DataFrame({"A": [100.0, 100, 99, 99], "B": [100.0, 50, 50, 50],
                        "C": [100.0, 60, 60, 60], "D": [100.0, 99, 99, 99]}, index=days)
    split = pd.DataFrame(1.0, index=days, columns=list("ABCD"))
    split["B"] = [2.0, 1, 1, 1]
    close = raw.copy()
    close.iloc[:2, 0] /= 3.5                                # a false step, no event
    close.iloc[0, 1] = 50.0                                 # a split
    close.iloc[0, 2] = 60.0                                 # a listed distribution
    close.iloc[0, 3] = 99.0                                 # a dividend of 1
    events = pd.DataFrame([{"ticker": "C", "date": days[1], "kind": "distribution"}])
    g, refused = data.dividend_factors(close, raw, split, events)
    assert [(r["ticker"], r["date"]) for r in refused] == [("A", days[2])]
    assert g["A"].max() == 1.0 and g["B"].max() == pytest.approx(1.0)
    assert g["C"].iloc[1] == pytest.approx(100 / 60)
    assert g["D"].iloc[1] == pytest.approx(100 / 99)
    np.testing.assert_allclose(data.undo(close, refused)["A"], [100, 100, 99, 99])
    found = data.early_refusals(close, raw, days[-1] + pd.Timedelta(days=1))
    assert [(r["ticker"], r["date"]) for r in found] == [("A", days[2])]


def test_ranking_uses_nothing_from_the_fill_day():
    p = synthetic.panel()
    m = rule.market_of(p)
    f = int(rule.fill_days(m.days)[-1])
    base = rule.ranked(m, f)
    assert len(base) == 30
    score = m.close[f - 22] / m.close[f - 253] - 1
    assert base == sorted(range(30), key=lambda k: -score[k])
    new = copy.copy(m)
    new.close = m.close.copy()
    new.close[f:] = 1.0
    assert rule.ranked(new, f) == base
    new.close[: f - 251, 3] = np.nan                        # 252 closes left: not eligible
    assert 3 not in rule.ranked(new, f)


def test_the_probe_passes_the_rule_and_catches_cheats():
    p = synthetic.panel()
    m = rule.market_of(p)
    assert probe.probe(m, p.eval_start, p.eval_end)["ok"]

    def peeks_at_the_close(m, *a, **k):
        x = copy.copy(m)
        x.kc = m.c_in
        return rule.simulate(x, *a, **k)

    def peeks_at_the_open(m, *a, **k):
        x = copy.copy(m)
        x._last_close = m.o_in
        return rule.simulate(x, *a, **k)
    for cheat in (peeks_at_the_close, peeks_at_the_open):
        assert not probe.probe(m, p.eval_start, p.eval_end, run=cheat)["passed"]


@pytest.mark.parametrize(("drift", "part"), [({"night": 0.002}, "night"),
                                             ({"session": 0.002}, "session")])
def test_the_pick_finds_the_part_with_the_drift(drift, part):
    books = report.Books(synthetic.panel(**drift), GRID)
    assert report.choose(books, 2e-4)["part"] == part


@pytest.mark.parametrize(("stage", "count"), [("dev", 17), ("locked", 14), ("replication", 9)])
def test_every_row_passes_the_bench(stage, count):
    assert preflight.rows_pass(stage, GRID, GRID, "night") == count


def test_costs_and_cash_of_the_two_forms():
    p = synthetic.panel()
    books = report.Books(p, GRID)
    night = books.cell("night", 5, 1e-3)
    d = books.forms["night"][5]
    pd.testing.assert_series_equal(night, d["gross"] - 1e-3 * d["traded"] - 1e-4,
                                   check_names=False)
    d = books.forms["session"][5]
    pd.testing.assert_series_equal(books.cell("session", 5, 1e-3),
                                   d["gross"] - 1e-3 * d["traded"], check_names=False)


def test_evaluate_runs_for_every_stage():
    for stage in ("dev", "locked", "replication"):
        out, daily = report.evaluate(synthetic.panel(), stage, "session", write=False)
        assert set(out["falsifiers"]) == {"below_all_day", "spread_reversed",
                                          "net_excess_below_zero"}
        assert not daily.isna().any().any()
        assert report.summary(stage, out)


def test_the_pick_file_is_checked(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "pick_file", lambda: tmp_path / "PICK.json")
    with pytest.raises(SystemExit, match="missing"):
        report.read_pick("abc")
    (tmp_path / "PICK.json").write_text(json.dumps({"prereg_sha256": "x", "part": "night"}))
    monkeypatch.setattr(report, "ROOT", tmp_path)
    monkeypatch.setattr(report, "git", lambda *a: "" if a[0] == "status" else "PICK.json")
    with pytest.raises(SystemExit, match="does not belong"):
        report.read_pick("abc")
    assert report.read_pick("x") == "night"
    monkeypatch.setattr(report, "git", lambda *a: "?? PICK.json" if a[0] == "status" else "")
    with pytest.raises(SystemExit, match="not committed"):
        report.read_pick("x")
