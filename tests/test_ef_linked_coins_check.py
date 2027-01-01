"""events_flow-r12: no look at the quarters left alone without the head; the score is the plan."""

from __future__ import annotations

import importlib
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1] / "scripts/research/center/events_flow"


@pytest.fixture
def check(monkeypatch):
    monkeypatch.setenv("QUANTDESK_STORE", os.environ.get("QUANTDESK_STORE", "/nowhere"))
    monkeypatch.syspath_prepend(str(HERE))
    for name in ("r12_door", "r12_second", "r12_rule", "r12_maps", "r12_check"):
        sys.modules.pop(name, None)
    return importlib.import_module("r12_check")


def test_no_word_no_door(check, monkeypatch):
    monkeypatch.setitem(check.CFG, "word_of_the_head", None)
    with pytest.raises(check.learning.Closed):
        check.door_for("left alone")


def test_the_second_door_opens_the_other_quarters_only(check, monkeypatch):
    monkeypatch.setitem(check.CFG, "word_of_the_head", "invented for the test")
    d = check.door_for("left alone")
    assert {str(q) for q in d.LEARN} == set(check.learning.HALVES["quarters_left_alone"])
    assert not d.is_open(pd.Timestamp("2025-01-02")) and not d.is_open(pd.Timestamp("2024-08-02"))
    assert check.learning.is_open(pd.Timestamp("2024-08-02"))


def test_a_coin_that_rose_alone_stands_last(check):
    """Two circles of twelve: in the first one coin rises alone, the second rises whole."""
    names = [f"C{i}" for i in range(24)]
    t = pd.date_range("2024-04-01 01:00", periods=100, freq="h")
    move = np.r_[0.10, np.full(11, -0.05), np.full(12, 0.05)] + np.linspace(0, 1e-4, 24)
    px = pd.DataFrame(np.exp(np.outer(np.arange(100) / 99, move)), t, names)
    w = np.zeros((24, 24))
    w[:12, :12] = w[12:, 12:] = 1
    np.fill_diagonal(w, 0)

    class Door:
        hours = staticmethod(lambda field="close": px)
        beta = staticmethod(lambda last: pd.Series(1.0, names))

    check.rule.weights = lambda last, kind: pd.DataFrame(w, names, names)
    when = [(t[80], pd.Timestamp("2024-03-01"), names)]
    s = check.rule.scores(Door, windows=(24, 48, 72), when=when)[t[80]]
    assert s.idxmin() == "C0"
    assert s[names[12:]].mean() > s["C0"]


@pytest.mark.parametrize(
    ("ok", "word"),
    [
        ([True] * 5, "HELD"),
        ([True, True, False, True, True], "PAYS, CIRCLE NOT SHOWN"),
        ([False, True, True, True, True], "CIRCLE HINTED, MONEY MISSED"),
        ([True, True, True, False, False], "NOT SHOWN"),
    ],
)
def test_the_words(check, ok, word):
    assert check.words(ok) == word


def test_another_map_is_refused(check, tmp_path):
    (tmp_path / "people").mkdir()
    (tmp_path / "people/month_x.parquet").write_bytes(b"another map")
    with pytest.raises(check.learning.Closed):
        check.the_map(tmp_path)
