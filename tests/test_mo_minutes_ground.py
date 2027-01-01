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


lab = load("r12_lab")


def invented(name, year=2014):
    """Price rises by 1 bp in every five minutes between 9:55 and 13:00 Tokyo time, else flat."""
    grid = pd.date_range(f"{year}-01-01", f"{year}-12-31 23:55", freq="5min")
    tokyo = grid.tz_localize("UTC").tz_convert("Asia/Tokyo")
    minute = tokyo.hour * 60 + tokyo.minute
    step = ((minute > 9 * 60 + 55) & (minute <= 13 * 60)) * 1e-4
    c = pd.Series(step, index=grid).cumsum()
    return pd.DataFrame({"c": c, "h": c, "l": c})


def test_window_measures_the_right_hours_in_any_clock(monkeypatch):
    monkeypatch.setattr(lab, "marks", invented)
    d = lab.days([2014])
    inside = lab.window(["A"], ("09:55", lab.TYO), ("13:00", lab.TYO), d)["A"]
    before = lab.window(["A"], ("08:00", lab.TYO), ("09:55", lab.TYO), d)["A"]
    assert inside.dropna().between(36.99, 37.01).all()
    assert before.dropna().abs().max() < 1e-6
    # 19:00 in New York the evening before is 8:00 or 9:00 in Tokyo
    night = lab.window(["A"], ("19:00", lab.NY, -1), ("09:55", lab.TYO), d)["A"]
    assert night.dropna().abs().max() < 1e-6


def test_nothing_is_held_over_the_end_of_a_learning_year(monkeypatch):
    monkeypatch.setattr(lab, "marks", invented)
    w = lab.window(["A"], ("16:00", lab.LDN), ("16:00", lab.LDN, 1), lab.days([2014]))["A"]
    assert pd.isna(w.loc["2014-12-31"])
