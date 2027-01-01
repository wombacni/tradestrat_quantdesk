"""Tests of ef_gotobi_fix_later on invented prices. No market data is read."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).parent))
import r11_later as later
from r11_calendar import calendar

CAL = calendar(2015, 2021)
DAYS = CAL.index[CAL.index.day_of_week > 0]


def made(on: float, other: float, seed: int = 1, swing: float = 18.0) -> pd.Series:
    noise = np.random.default_rng(seed).normal(0, swing, len(DAYS))
    return pd.Series(np.where(CAL.pay[DAYS], on, other) + noise, index=DAYS)


def test_words():
    assert later.judge(made(8, 0), CAL.pay)["word"] == "held"
    assert later.judge(made(0, 0, swing=5), CAL.pay)["word"] == "gone"
    small = later.judge(made(2, -4, swing=5), CAL.pay)
    assert small["a"] and small["c"] and not small["b"] and small["word"] == "small"
    only_source = made(0, 0, swing=5)
    hit = only_source.index.year.isin([2018, 2019, 2020]) & CAL.pay[DAYS].to_numpy()
    only_source[hit] += 30
    only_source[~hit & CAL.pay[DAYS].to_numpy()] -= 3
    got = later.judge(only_source, CAL.pay)
    assert got["a"] and got["b"] and not got["c"] and got["word"] == "gone"


def test_british_vote_is_a_payment_day():
    assert CAL.pay[pd.Timestamp("2016-06-24")] and CAL.moved[pd.Timestamp("2016-06-24")]


def test_money_counts_the_fall_inside_the_night():
    days = pd.DatetimeIndex(["2015-01-09", "2015-01-20", "2015-02-05"])
    move = pd.Series([101.0, -49.0, 201.0], index=days)
    deep = pd.Series([0.0, -99.0, -199.0], index=days)
    got = later.money(move, deep, 1.0)
    assert got["a year"] == pytest.approx(2.5)
    assert got["largest loss, finished trades"] == pytest.approx(0.5)
    assert got["largest loss, inside the night"] == pytest.approx(0.5 + 2.0)


def test_deepest_point_lies_inside_the_window():
    day = pd.Timestamp("2015-07-10")
    at = pd.date_range(day + pd.Timedelta("2h59min"), day + pd.Timedelta("9h58min"), freq="1min")
    close = pd.Series(100.0, index=at)
    low = pd.Series(100.0, index=at)
    low[day + pd.Timedelta("3h")] = 90.0  # the bar that ends with the purchase
    low[day + pd.Timedelta("9h56min")] = 90.0  # after the sale
    low[day + pd.Timedelta("6h")] = 99.0
    got = later.inside(pd.DatetimeIndex([day]), close, low)
    assert got.iloc[0] == pytest.approx(1e4 * np.log(0.99))


def test_read_is_refused_without_a_row(monkeypatch):
    sys.path.insert(0, str(later.ROOT / "scripts"))
    from nl.bench import prereg

    def refuse(name):
        raise prereg.PreregError("not frozen")

    monkeypatch.delenv("QUANTDESK_NL_ROOT", raising=False)
    monkeypatch.setattr(prereg, "require_frozen", refuse)
    with pytest.raises(later.Refused):
        later.gate()


@pytest.fixture
def door(monkeypatch, tmp_path):
    """Everything in order, except that no real price or git file is touched."""
    sys.path.insert(0, str(later.ROOT / "scripts"))
    from types import SimpleNamespace

    from nl.bench import prereg

    monkeypatch.delenv("QUANTDESK_NL_ROOT", raising=False)
    row = {"hash": "h" * 20, "period": "2015-01-01:2021-12-31", "kind": "locked", "timestamp": "t"}
    plan = SimpleNamespace(sha256="h" * 20)
    monkeypatch.setattr(prereg, "require_frozen", lambda name: (plan, {"commit": "c" * 40}))
    monkeypatch.setattr(prereg, "locked_reads", lambda name: [row])
    monkeypatch.setattr(later, "OUT", tmp_path)
    monkeypatch.setattr(later, "same", lambda commit, names: None)
    monkeypatch.setattr(later, "repair", lambda: None)
    monkeypatch.setattr(later, "prices", lambda: later.SET["prices"])
    return prereg


def test_the_door_opens_once(door, monkeypatch):
    assert "commit cccccccc" in later.gate()
    with pytest.raises(later.Refused, match="started before"):
        later.gate()
    note = {"fault": "f", "change": "x", "commit": "d" * 40}
    monkeypatch.setattr(later, "repair", lambda: note)
    assert "commit dddddddd" in later.gate()
    (later.OUT / "read.txt").write_text("figures")
    with pytest.raises(later.Refused, match="has been done"):
        later.gate()


def test_the_door_stays_shut(door, monkeypatch):
    monkeypatch.setattr(later, "prices", lambda: {})
    with pytest.raises(later.Refused, match="price files"):
        later.gate()
    monkeypatch.setattr(later, "prices", lambda: later.SET["prices"])
    monkeypatch.setattr(door, "locked_reads", lambda name: [])
    with pytest.raises(later.Refused, match="no row"):
        later.gate()
    assert not (later.OUT / "started.txt").exists()


def test_changed_files_are_refused():
    with pytest.raises(later.Refused, match="differs"):
        later.same("3a2fc2ec", [f"{later.CODE}/r11_later.py"])


def test_the_whole_report_on_invented_prices(door, monkeypatch, capsys):
    """The read from end to end, also with no reading on the day of the British vote."""
    days = CAL.index
    rng = np.random.default_rng(4)
    into = np.where(CAL.pay, 9.0, 0.0) + rng.normal(0, 15, len(days))
    parts = []
    for clock, size in (("3h", 0 * into), ("6h", into / 2), ("9h55min", into)):
        parts.append(pd.Series(100 * np.exp(size / 1e4), index=days + pd.Timedelta(clock)))
    closes = pd.concat(parts).sort_index()
    closes = closes[closes.index.normalize() != pd.Timestamp("2016-06-24")]
    monkeypatch.setattr(later, "period", lambda name: (CAL, closes, closes * 0.9999))
    monkeypatch.setattr(later, "checks", lambda: ["THE READ MAY GO ON"])
    monkeypatch.setattr(later, "bills", lambda years: dict.fromkeys(years, 1.0))
    monkeypatch.setattr(sys, "argv", ["r11_later.py", "read"])
    later.main()
    text = capsys.readouterr().out
    assert "WORD: HELD" in text and "no reading" in text and "gain beyond" in text
    assert (later.OUT / "read.txt").exists() and (later.OUT / "read.parquet").exists()
