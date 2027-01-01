"""Tests of the lot and the door of cross_asset-r12, on invented papers and an invented seed.

    python -m pytest -q scripts/research/center/cross_asset/test_r12_halves.py
"""
import importlib.util
from pathlib import Path

import pandas as pd
import pytest

HERE = Path(__file__).with_name("r12_halves.py")
spec = importlib.util.spec_from_file_location("ca_r12_halves", HERE)
m = importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)


@pytest.fixture
def world(tmp_path, monkeypatch):
    first = list(pd.date_range("2015-01-02", "2021-12-30", freq="9D"))
    n = len(first)
    t = pd.DataFrame({
        "ticker": [f"N{i}" for i in range(n)] + [f"O{i}" for i in range(40)],
        "first": first + [pd.Timestamp("2014-09-22")] * 40,
        "cik": [str(i) for i in range(n + 40)],
        "par25": True,
    })
    t["new"] = t["first"] >= "2015-01-01"
    t.to_parquet(tmp_path / "papers.parquet")
    d = pd.DataFrame({"ticker": t.ticker, "date": pd.Timestamp("2021-12-31"), "close": 25.0})
    d.to_parquet(tmp_path / "days.parquet")
    pd.DataFrame({"out": [True]}, index=["N5"]).to_parquet(tmp_path / "listing.parquet")
    monkeypatch.setattr(m, "LIST", tmp_path / "lot.csv")
    m.draw("invented").to_csv(tmp_path / "lot.csv", index=False)
    return tmp_path


def test_one_of_each_pair_and_no_month_is_parted(world):
    q = m.lot()
    assert len(q) == 28
    assert all(set(q.half[i:i + 2]) == {"learning", "alone"} for i in range(0, 28, 2))
    t = m.papers(world)
    t["half"] = m.sides(t, q)
    n = t[t.new & (t.half != "out")]
    assert (n.groupby(n["first"].dt.to_period("M")).half.nunique() == 1).all()


def test_neighbours_of_a_list_day_share_a_half():
    t = pd.DataFrame({"first": pd.to_datetime(["2016-03-15", "2016-04-10"]), "new": True})
    t["cik"], t["out"] = "1", False
    assert m.sides(t, m.draw("invented")).nunique() == 1


def test_door_hands_out_no_paper_left_alone_and_none_that_is_out(world):
    t = m.papers(world)
    s = m.sides(t, m.lot())
    shut = set(t.ticker[s != "learning"])
    p, d = m.learning(world)
    assert "N5" in shut
    assert not shut & set(d.ticker) and not shut & set(p.ticker)
    assert set(d.ticker) == set(t.ticker[s == "learning"])


def test_door_refuses_a_closed_year(world):
    d = pd.read_parquet(world / "days.parquet")
    d["date"] = pd.Timestamp("2022-01-03")
    d.to_parquet(world / "days.parquet")
    with pytest.raises(SystemExit):
        m.learning(world)


def test_door_refuses_a_changed_or_missing_lot(world):
    q = pd.read_csv(m.LIST)
    q["half"] = q.half.map({"learning": "alone", "alone": "learning"})
    q.to_csv(m.LIST, index=False)
    with pytest.raises(SystemExit):
        m.learning(world)
    m.LIST.unlink()
    with pytest.raises(SystemExit):
        m.learning(world)
