"""A code stands for one state of the data, and every code in the trial register is on record."""
import csv
import os

import pandas as pd
import pytest

from quantdesk import data_version as dv
from quantdesk import store


def _fill(root, close=10.0):
    d = pd.DataFrame({c: close for c in ("open", "high", "low", "close", "close_raw")},
                     index=pd.bdate_range("2026-01-01", periods=5)).assign(volume=1.0)
    store.write_daily("AAA", d, root)
    (root / "meta").mkdir(exist_ok=True)
    for n in ("sp500", "ndx100"):
        (root / "meta" / f"{n}_membership.csv").write_text("ticker,start,end\nAAA,2026-01-01,\n")


def test_the_code_follows_the_content_not_the_file_time(tmp_path):
    _fill(tmp_path)
    a = dv.current("daily", tmp_path)
    p = store.daily_path("AAA", tmp_path)
    os.utime(p, ns=(1, 1))
    assert dv.current("daily", tmp_path) == a and dv.CODE.fullmatch(a.code)
    assert dv.require(a.code, tmp_path) == a
    _fill(tmp_path, 10.001)
    b = dv.current("daily", tmp_path)
    assert b.code != a.code
    with pytest.raises(dv.DataChanged, match=b.code):
        dv.require(a.code, tmp_path)


def test_a_correction_or_a_membership_change_is_a_new_version(tmp_path, monkeypatch):
    _fill(tmp_path / "s")
    a = dv.current("daily", tmp_path / "s")
    (tmp_path / "s/meta/sp500_membership.csv").write_text("ticker,start,end\n")
    b = dv.current("daily", tmp_path / "s")
    monkeypatch.setattr(dv, "ROOT", tmp_path)
    (tmp_path / "config").mkdir()
    for n in ("price_corrections.yaml", "ticker_changes.yaml"):
        (tmp_path / "config" / n).write_text("corrections: []\n")
    c = dv.current("daily", tmp_path / "s")
    assert len({a.code, b.code, c.code}) == 3


def test_record_lists_a_state_once(tmp_path):
    _fill(tmp_path)
    out = tmp_path / "versions.csv"
    v = dv.record("daily", "first", tmp_path, out)
    dv.record("daily", "again", tmp_path, out)
    rows = dv.recorded(out)
    assert [r["code"] for r in rows] == [v.code] and rows[0]["note"] == "first"


def test_every_code_in_the_register_is_on_record():
    listed = {r["code"]: r for r in dv.recorded()}
    assert all(r["sha256"][:8] == c.split("@")[1] for c, r in listed.items())
    with (dv.ROOT / "docs/research/next-level/registry.csv").open(newline="") as f:
        used = dv.codes_in(r["dataset"] for r in csv.DictReader(f))
    assert used <= set(listed), f"record these first: {sorted(used - set(listed))}"
    # a company label such as SW@2016 is not a version code
    assert dv.codes_in(["ext/alpaca_daily [alpaca_daily@0a1b2c3d]", "ABC@2016"]) == {
        "alpaca_daily@0a1b2c3d"}
