"""Offline tests of the store-audit parsers and filters; store tests skip when data is absent."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_store_audit as b  # noqa: E402
import loaders_store_audit as la  # noqa: E402
from common import dataset_dir  # noqa: E402

CHANGES = """
{| class="wikitable" id="changes"
|-
! Date !! Added !! Name !! Removed !! Name !! Reason
|-
| January 19, 2016 || EXR || [[Extra Space Storage|Extra Space]] || ACE || ACE Ltd ||
ACE acquired Chubb.<ref name="a">{{cite web |url=https://example.org/r |date=January 12, 2016}}
</ref>
|-
| March 1, 2016 || || || XYZ || Xyz Corp || Market capitalization changes.<ref name="a"/>
|}
"""


def test_parse_changes_reads_cells_reason_and_citation():
    d = b.parse_changes(CHANGES)
    assert d["date"].tolist() == [pd.Timestamp("2016-01-19"), pd.Timestamp("2016-03-01")]
    assert d.loc[0, "add_name"] == "Extra Space" and d.loc[0, "rem"] == "ACE"
    assert d.loc[0, "reason"] == "ACE acquired Chubb."
    assert d.loc[1, "add"] == "" and d.loc[1, "ref_date"] == pd.Timestamp("2016-01-12")
    assert d.loc[1, "urls"] == ["https://example.org/r"]


def test_parse_release_takes_date_and_effective_sessions():
    html = ("<html><head><title>x</title></head><body>NEW YORK, May 21, 2012 -- Foo will "
            "replace Bar in the S&amp;P 500 after the close of trading on Friday, May 25. "
            "Baz joins prior to the open on Monday, June 4, 2012.</body></html>")
    pub, eff = b.parse_release(html)
    assert pub == pd.Timestamp("2012-05-21")
    assert eff == [(pd.Timestamp("2012-05-25"), "close"), (pd.Timestamp("2012-06-04"), "open")]


def test_names_similar():
    assert b.names_similar("El Paso Corp", "Empire Petroleum Corporation") is False
    assert b.names_similar("Harris Corporation", "HARRIS CORP") is True
    assert b.names_similar(None, "x") is None


def test_asset_class():
    assert b.asset_class("XLK", "etf") == "etf_us_sector"
    assert b.asset_class("GC=F", "index") == "future_continuous"
    assert b.asset_class("^VIX3M", "index") == "index_volatility"
    assert b.asset_class("AAPL", "stock") == "stock"
    listed = [t for names in b.ETF_CLASSES.values() for t in names.split()]
    assert len(listed) == len(set(listed)) == 160


def test_filter_members_drops_wrong_and_recovers():
    t = pd.Timestamp
    m = pd.DataFrame({"orig": ["AAA", "EQR", "GONE"], "ticker": ["AAA", "EQR", "GONE"],
                      "start": [t("2000-01-01")] * 3,
                      "end": [pd.NaT, pd.NaT, t("2005-01-01")]})
    wrong = pd.DataFrame({"index": ["sp500", "sp500"], "label": ["AAA", "EQR"],
                          "verdict": ["wrong", "suspicious"], "start": [t("2000-01-01")] * 2,
                          "end": [t("2010-01-01")] * 2})
    rec = pd.DataFrame({"index": ["sp500"], "label": ["EQR"], "file": ["VMRK"],
                        "start": [t("2001-01-01")], "end": [t("2026-08-18")]})
    assert la.filter_members(m, "2004-06-30", "sp500", wrong) == ["EQR", "GONE"]
    assert la.filter_members(m, "2004-06-30", "sp500", wrong, rec) == ["GONE", "VMRK"]
    assert la.filter_members(m, "2005-01-01", "sp500", wrong) == ["EQR"]
    assert la.filter_members(m, "2010-01-01", "sp500", wrong) == ["AAA", "EQR"]


def test_curated_rows_are_consistent():
    for w in b.WRONG:
        assert w["start"] < w["end"] and w["verdict"] in ("wrong", "suspicious")
        assert w["verdict"] == "suspicious" or w["url"].startswith("https://")
    for r in b.RECOVERY:
        assert r["basis"] in ("iex", "filing", "inferred")


built = pytest.mark.skipif(not (dataset_dir(la.DS) / "clean" / "bad_price_ranges.parquet").exists(),
                           reason="store audit not built")


@built
def test_loaders_on_built_tables():
    bad = la.bad_price_ranges()
    assert {"exclude", "caution"} == set(bad["action"]) and (bad["start"] <= bad["end"]).all()
    wrong = la.wrong_company_series()
    checked = wrong[wrong["store_expect"].notna()]
    assert len(checked) and (checked["cited_value_matches"].astype(str) == "True").all()
    for index in ("sp500", "ndx100"):
        c = la.member_coverage(index)
        assert c["share"].between(0, 1).all() and (c["share_clean"] <= c["share"]).all()
    assert "EP" not in la.clean_members_on("2008-06-30")
    assert "SKYD" in la.clean_members_on("2023-06-30", recover=True)
