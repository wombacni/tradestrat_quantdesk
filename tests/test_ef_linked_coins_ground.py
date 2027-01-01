"""events_flow-r12: what is closed stays closed, and a shared contract goes to who traded."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1] / "scripts/research/center/events_flow"


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"ef_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"ef_{name}"] = module
    spec.loader.exec_module(module)
    return module


door = load("r12_door")
halves = load("r12_halves")
TABLES = Path(os.environ.get("QUANTDESK_STORE", "")) / "nl_results/crypto_base/dev/um_60"
needs_store = pytest.mark.skipif(not TABLES.is_dir(), reason="needs the local store")


def test_the_draw_can_be_repeated_and_takes_one_of_each_pair():
    h = door.HALVES
    assert halves.draw() == h
    every = sorted(h["quarters_learning"] + h["quarters_left_alone"])
    assert len(every) == 16 and len(h["quarters_learning"]) == 8
    for a, b in zip(every[::2], every[1::2], strict=True):
        assert (a in h["quarters_learning"]) != (b in h["quarters_learning"])


def test_a_bar_that_ends_at_midnight_belongs_to_the_day_before():
    q = door.LEARN[0]
    start, end = q.start_time, (q + 1).start_time
    assert door.is_open(start + door.HOUR) and door.is_open(end)
    assert door.is_open(start) == ((q - 1) in door.LEARN)
    assert not door.is_open(pd.Timestamp("2025-01-01 01:00"))


@needs_store
@pytest.mark.parametrize("field", ["close", "quote", "funding"])
def test_nothing_closed_is_loaded(field):
    x = door.hours(field)
    k = (x.index - pd.Timedelta(seconds=1)).to_period("Q")
    assert set(map(str, k.unique())) == set(door.HALVES["quarters_learning"])
    assert x.index.max() <= pd.Timestamp("2025-01-01")


@needs_store
def test_no_price_of_a_later_year_helps_the_likeness():
    with pytest.raises(door.Closed):
        door.likeness(pd.Timestamp("2025-01-01"))
    r = door.likeness(pd.Timestamp("2022-06-30"))
    assert r.shape[0] > 30 and np.allclose(r, r.T) and r.abs().max().max() < 1


@pytest.mark.parametrize(
    ("day", "trade", "who"),
    [
        ("2023-03-01", {"MATICUSDT": 5.0, "POLUSDT": np.nan}, "MATICUSDT"),
        ("2024-09-20", {"MATICUSDT": 0.0, "POLUSDT": 7.0}, "POLUSDT"),
        ("2022-03-01", {}, "MATICUSDT"),
    ],
)
def test_a_shared_contract_goes_to_the_ticker_that_traded(monkeypatch, day, trade, who):
    monkeypatch.setenv("QUANTDESK_STORE", os.environ.get("QUANTDESK_STORE", "/nowhere"))
    ground = load("r12_ground")
    c = pd.DataFrame(
        {"symbol": ["MATICUSDT", "POLUSDT"], "from": None, "to": [None, "2024-09"], "n": [7, 7]}
    )
    t = pd.DataFrame(trade, index=[pd.Timestamp(day)]) if trade else pd.DataFrame()
    assert ground.whose(c, pd.Timestamp(day), t) == {7: who}
