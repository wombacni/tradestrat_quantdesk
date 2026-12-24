"""US small and mid cap universe: walk-back, symbols of the date, reuse; made-up data."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import pandas as pd

_P = Path(__file__).resolve().parent.parent / "scripts" / "data" / "us_smid_universe.py"
_spec = importlib.util.spec_from_file_location("us_smid_universe", _P)
u = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(u)
T = pd.Timestamp


def master() -> u.Master:
    cusips = pd.DataFrame(
        [("111111101", "OLD", 1, "Alpha Corp", "2010-01-01", "2018-06-30"),
         ("111111101", "NEW", 1, "Alpha Corp", "2018-07-02", "2026-12-01"),
         ("333333101", "DEAD", 3, "Gone Inc", "2010-01-01", "2017-03-01")],
        columns=["cusip", "ticker", "cik", "issuer_name", "first_seen", "last_seen"])
    ids = pd.DataFrame(
        [("ticker", 1, "OLD", "2010-01-01", "2018-06-30", 100),
         ("ticker", 1, "NEW", "2018-07-02", "2026-12-01", 100),
         ("ticker", 3, "DEAD", "2010-01-01", "2017-03-01", 100),
         ("ticker", 4, "DEAD", "2021-01-01", "2026-12-01", 100),
         ("ticker", 5, "BRKB", "2010-01-01", "2026-12-01", 100),
         ("ticker", 5, "BRK.B", "2010-01-01", "2026-12-01", 1)],
        columns=["kind", "cik", "value", "valid_from", "valid_to", "observations"])
    return u.Master(cusips, ids)


def member(symbol, cik, cusip=None):
    return {"symbol": symbol, "cik": cik, "cusip": cusip, "isin": None, "name": None,
            "weight": None}


def changes(rows):
    x = pd.DataFrame(rows, columns=["date_text", "added", "removed", "date"])
    return x.assign(d=u.change_dates(x))


def test_walk_back_undoes_changes_and_follows_renames():
    m = master()
    anchor = [member("NEW", 1, "111111101"), member("XYZ", 9)]
    ch = changes([("2017-03-02", "XYZ", "DEAD", "2017-03-02")])
    got, counts = u.walk_back(anchor, T("2019-09-30"), [T("2016-12-31"), T("2017-12-31")], ch, m)
    assert {x["symbol"] for x in got[T("2017-12-31")]} == {"OLD", "XYZ"}
    before = {x["symbol"]: x["cik"] for x in got[T("2016-12-31")]}
    assert before == {"OLD": 1, "DEAD": 3}                 # the dead company, not the later one
    assert counts[T("2016-12-31")]["added_unmatched"] == 0


def test_range_row_around_the_anchor_is_undone():
    m = master()
    ch = changes([("1/1 - 12/31/2019", "XYZ", None, None)])
    got, _ = u.walk_back([member("XYZ", 9)], T("2019-09-30"), [T("2019-06-30")], ch, m)
    assert got[T("2019-06-30")] == []


def test_symbol_of_the_date_and_share_class():
    m = master()
    assert m.symbol_at("111111101", 1, "NEW", T("2015-12-31")) == "OLD"
    assert m.canon("BRKB", 5) == "BRK-B"
    assert m.canon("NEW", 1) == "NEW"
    assert u.clean_symbol("BRK.B") == "BRK-B" and u.clean_symbol("LUMNXXXX") is None


def test_reused_symbol_gets_two_labels_and_pull_list_dates_the_dead_one():
    days = [T("2016-12-31"), T("2017-03-31"), T("2022-03-31")]
    rows = [(days[0], "DEAD", 3, "333333101", "Gone Inc"),
            (days[1], "DEAD", 3, "333333101", "Gone Inc"),
            (days[2], "DEAD", 4, "444444101", "Fresh Co")]
    x = pd.DataFrame(rows, columns=["date", "ticker", "cik", "cusip", "name"])
    x = u.series_of(x.assign(index="Russell 2000"))
    assert list(x["label"]) == ["DEAD@2017", "DEAD@2017", "DEAD"]
    p = u.pull_list(x, days[-1]).set_index("label")
    assert p.loc["DEAD@2017", "asof"] == days[1] and pd.isna(p.loc["DEAD", "asof"])
    s = u.spells_of(x, days)
    until = s.sort_values("first")["until"]
    assert until.iat[0] == days[2] and pd.isna(until.iat[1])
