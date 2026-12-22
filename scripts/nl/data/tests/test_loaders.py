"""The aggregate module exposes every area without name clashes, and loaders have docstrings."""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import common  # noqa: E402
import loaders  # noqa: E402


def test_public_loaders_are_documented():
    assert "load_etf_panel" in loaders.__all__
    assert len(loaders.__all__) == len(set(loaders.__all__))
    assert not [n for n in loaders.__all__ if not getattr(loaders, n).__doc__]


def test_check_series_finds_planted_faults():
    idx = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-03", "2020-01-07", "2020-01-08"])
    s = pd.Series([10.0, 0.0, 20.0, 20.0, 20.0], index=idx)
    cal = pd.bdate_range("2020-01-02", "2020-01-08")
    got = common.check_series(s, kind="price", calendar=cal, stale=2)
    assert got["duplicates"] == 1
    assert got["nonpositive"] == 1
    assert got["missing_vs_calendar"] == 1
    assert got["longest_stale_run"] == 2 and got["stale"]


def test_hosts_on_hold_are_refused(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path))
    for url in ("https://cdn.cboe.com/x.csv", "https://stockanalysis.com/x", "https://www.sec.gov/x"):
        with pytest.raises(PermissionError):
            common.fetch(url, "x", "x.csv")
    common.check_host("https://notcboe.com/x")
    kept = tmp_path / "x" / "raw" / "x.csv"
    kept.parent.mkdir(parents=True)
    kept.write_text("1")
    assert common.fetch("https://cdn.cboe.com/x.csv", "x", "x.csv") == kept
