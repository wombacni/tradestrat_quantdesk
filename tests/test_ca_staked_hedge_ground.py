"""models-r12: the lot can be repeated, and what is closed stays closed."""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

HERE = Path(__file__).resolve().parents[1] / "scripts/research/center/models"


def load(name: str):
    spec = importlib.util.spec_from_file_location(f"ml_{name}", HERE / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[f"ml_{name}"] = module
    spec.loader.exec_module(module)
    return module


door = load("r12_door")
halves = load("r12_halves")
TABLES = Path(os.environ.get("QUANTDESK_STORE", "")) / "nl_results/crypto_base/dev/um_60"
needs_store = pytest.mark.skipif(not TABLES.is_dir(), reason="needs the local store")
needs_lot = pytest.mark.skipif(not door.HALVES.exists(), reason="the lot has not been drawn")


def test_the_lot_takes_one_quarter_of_each_pair():
    h = halves.draw("0" * 40)
    assert h == halves.draw("0" * 40)
    every = sorted(h["quarters_learning"] + h["quarters_left_alone"])
    assert len(every) == 16 and len(h["quarters_learning"]) == 8
    for a, b in zip(every[::2], every[1::2], strict=True):
        assert (a in h["quarters_learning"]) != (b in h["quarters_learning"])


@needs_lot
def test_the_draw_on_file_is_the_draw_of_its_seed():
    h = yaml.safe_load(door.HALVES.read_text())
    assert halves.draw(h["seed"]) == h


@pytest.fixture
def no_lot(monkeypatch, tmp_path):
    door.learning.cache_clear()
    monkeypatch.setattr(door, "HALVES", tmp_path / "none.yaml")
    yield
    door.learning.cache_clear()


def test_without_a_lot_nothing_opens(no_lot):
    with pytest.raises(door.Closed):
        door.mask(pd.DatetimeIndex(["2022-02-02"]))


@needs_lot
def test_a_bar_that_ends_at_midnight_belongs_to_the_day_before():
    q = door.learning()[0]
    t = pd.DatetimeIndex([q.start_time, q.start_time + door.HOUR, (q + 1).start_time])
    assert list(door.mask(t)) == [(q - 1) in door.learning(), True, True]


@needs_lot
@needs_store
@pytest.mark.parametrize(
    ("market", "field"), [("um", "close"), ("um", "funding"), ("spot", "close")]
)
def test_nothing_closed_is_loaded(market, field):
    x = door.hours(market, field)
    k = (x.index - pd.Timedelta(seconds=1)).to_period("Q")
    assert set(k.unique()) == set(door.learning())


def test_units_of_a_contract():
    assert [door._units(s) for s in ("1000SHIBUSDT", "1INCHUSDT", "ATOMUSDT")] == [1000, 1, 1]
    assert door._base("1000SHIBUSDT") == "SHIBUSDT"


@needs_store
def test_pairs_join_a_coin_with_itself():
    p = door.pairs()
    assert p.index.is_unique and p.loc["ATOMUSDT", "spot"] == "ATOMUSDT"
    assert p.loc["1000SHIBUSDT", "units"] == 1000
    assert p.loc["LUNAUSDT", "asset"] == "LUNA_CLASSIC"
    assert np.isfinite(p.units[p.spot.notna()]).all()
