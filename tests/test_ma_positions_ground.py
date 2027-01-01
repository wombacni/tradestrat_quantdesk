"""The door to prices and positions of masters-r12: what is closed stays closed."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).resolve().parents[1] / "scripts/research/center/masters"


def load(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


door = load("r12_door")
halves = load("r12_halves")
WITHHELD = [g for g, s in door.GOODS.items() if s["unit"] in door.HALVES["units_withheld"]]
STORE = Path(os.environ.get("QUANTDESK_STORE", "")) / "ext/futures_proxies/clean"


def test_the_draw_can_be_repeated():
    assert halves.draw() == door.HALVES


def test_one_year_of_each_pair_and_no_unit_twice():
    h = door.HALVES
    assert sorted(h["years_learning"] + h["years_closed"]) == list(range(1993, 2015))
    assert all((y + 1 if y % 2 else y - 1) in h["years_closed"] for y in h["years_learning"])
    assert not set(h["units_learning"]) & set(h["units_withheld"])


@pytest.mark.parametrize("good", WITHHELD)
def test_withheld_goods_have_no_door(good):
    for way in (door.curve, door.returns, door.positions, door.finer):
        with pytest.raises(door.Closed):
            way(good)


@pytest.mark.parametrize("year", [*door.HALVES["years_closed"], *range(2015, 2025)])
def test_closed_years_raise(year):
    with pytest.raises(door.Closed):
        door.curve(door.LEARN[0], year)


def test_a_roll_earns_nothing_and_a_year_starts_empty():
    days = pd.to_datetime(["2013-12-30", "2013-12-31", "2014-01-02", "2014-01-03", "2014-01-06"])
    d = pd.DataFrame(
        {
            "price": [100.0, 101.0, 102.0, 120.0, 126.0],
            "price_contract": ["A", "A", "A", "B", "B"],
            "forward": [110.0, 111.0, 120.0, 130.0, 131.0],
            "forward_contract": ["B", "B", "B", "C", "C"],
        },
        index=days,
    )
    r = door.one_contract(d)
    assert r.isna().tolist() == [True, False, True, False, False]
    assert r.iloc[3] == 0 and round(r.iloc[4], 10) == 0.05


@pytest.mark.skipif(
    not (STORE / "carver_multiple.parquet").is_file(), reason="needs the local store"
)
def test_nothing_closed_is_loaded():
    p = door._prices()
    assert set(p.index.year) <= set(door.HALVES["years_learning"])
    assert not set(p.market) & set(WITHHELD)
    assert max(door.positions(g).available.max() for g in door.LEARN) <= door.LAST
