"""The door to the minute bars of momentum-r12: what is closed stays closed, clocks are right."""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1] / "scripts/research/center/momentum"


def load(name: str):
    sys.path.insert(0, str(HERE))
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


door = load("r12_bars")
halves = load("r12_halves")


def test_the_draw_can_be_repeated():
    assert halves.draw() == door.HALVES


@pytest.mark.parametrize(
    "name, year",
    [
        ("EURUSD", 2015),  # closed year
        ("GBPUSD", 2014),  # withheld currency in a learning year
        ("EURGBP", 2014),  # one leg withheld
        ("XAUUSD", 2018),
        ("HKXHKD", 2018),
        ("EURUSD", 2022),  # locked year
    ],
)
def test_closed_cells_raise(name, year):
    with pytest.raises(door.Closed):
        door.bars(name, year)


def test_2022_has_no_door_even_for_times():
    with pytest.raises(door.Closed):
        door.stamps("EURUSD", 2022)


def test_clock():
    # New York's dates to 2018, Europe's from 2019: 14 March lies between the two changes
    stamp = pd.DatetimeIndex(["2018-01-10 08:30", "2018-03-14 08:30", "2019-03-14 08:30"])
    got = door.to_utc(stamp)
    assert list(got) == list(
        pd.DatetimeIndex(["2018-01-10 13:30", "2018-03-14 12:30", "2019-03-14 13:30"])
    )
