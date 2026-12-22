"""Offline tests of the muni CEF corrections and parsers; store tests skip when data is absent."""

import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_muni_cef as b  # noqa: E402
import loaders_muni_cef as la  # noqa: E402
from common import ext_root  # noqa: E402

DAYS = pd.DatetimeIndex(["2026-01-14", "2026-01-15", "2026-01-16"])


def _panels(factors):
    raw = pd.DataFrame({"AAA": [10.0, 9.9, 9.9]}, index=DAYS)
    close = raw.mul(pd.Series(factors, index=DAYS), axis=0)
    volume = pd.DataFrame({"AAA": [100.0, 100.0, 100.0]}, index=DAYS)
    return {"close": close, "close_raw": raw, "volume": volume}


def test_missing_distribution_is_applied_once():
    fix = (("AAA", "2026-01-15", 0.1, "test"),)
    out, flags = la.apply_distributions(_panels([1.0, 1.0, 1.0]), fix)
    assert flags["status"].tolist() == ["applied"]
    assert out["close"]["AAA"].tolist() == pytest.approx([9.9, 9.9, 9.9])
    assert out["close_raw"]["AAA"].tolist() == [10.0, 9.9, 9.9]
    assert out["volume"]["AAA"].tolist() == [100.0, 100.0, 100.0]
    again, flags = la.apply_distributions(out, fix)
    assert flags["status"].tolist() == ["already_in_data"]
    pd.testing.assert_frame_equal(again["close"], out["close"])


def test_distribution_outside_the_panel_is_only_flagged():
    fix = (("AAA", "2026-02-13", 0.1, "test"), ("BBB", "2026-01-15", 0.1, "test"))
    panels = _panels([1.0, 1.0, 1.0])
    out, flags = la.apply_distributions(panels, fix)
    assert flags["status"].tolist() == ["not_in_panel", "not_in_panel"]
    pd.testing.assert_frame_equal(out["close"], panels["close"])


def test_lists_and_tables():
    assert (len(la.PRIMARY), len(la.SINGLE_STATE), len(la.TICKERS)) == (49, 22, 72)
    assert len(set(la.TICKERS)) == 72
    issues = la.muni_cef_issues()
    assert list(issues.columns) == la.ISSUE_COLS
    assert set(issues["action"]) <= {"exclude", "correct", "keep"}
    assert (issues["start"] <= issues["end"]).all()
    dead = la.dead_muni_funds()
    assert dead["ticker"].is_unique and not set(dead["ticker"]) & set(la.TICKERS)
    assert set(dead["evidence"]) <= {"opened", "excerpt"}
    assert set(dead["kind"]) <= {"national", "state"}


def test_parse_stockanalysis():
    html = ("<table><tr><th>Ex</th><th>Cash</th></tr><tr><td>Dec 15, 2026</td><td>$0.029</td>"
            "<td></td></tr></table>")
    d = b.parse_stockanalysis(html)
    assert d.to_dict("records") == [{"date": pd.Timestamp("2026-12-15"), "amount": 0.029}]


def test_parse_blackrock_both_layouts():
    text = "\n".join([
        "Declaration- 12/12/2025 Ex-Date- 12/22/2025 Record- 12/22/2025 Payable-",
        "BlackRock 2037 Municipal Target Term Trust BMN $0.093750 -",
        "Distribution Month Ex & Record Date Payable Date",
        "January January 20, 2026 February 2, 2026",
        "February February 6, 2026 March 2, 2026",
        "BlackRock MuniHoldings Fund, Inc.* MHD $0.059500 -",
    ])
    d = b.parse_blackrock(text)
    assert [(r.ticker, str(r.date.date()), r.amount) for r in d.itertuples()] == [
        ("BMN", "2025-12-22", 0.09375), ("MHD", "2026-01-20", 0.0595),
        ("MHD", "2026-02-06", 0.0595)]


def test_parse_invesco_adds_capital_gains():
    html = """<div class="release-body">
    <table><tr><td>EX-DATE 12/12/19</td></tr></table>
    <table><tr><td>Name</td><td>Ticker</td><td>Monthly</td></tr>
    <tr><td>Fund</td><td>VKI</td><td>$0.0450 1</td></tr></table>
    <table><tr><td>Name</td><td>Ticker</td><td>Short-Term</td><td>Long-Term</td></tr>
    <tr><td>Fund</td><td>VKI</td><td>$0.0100</td><td>$0.0200</td></tr></table></div>"""
    d = b.parse_invesco(html)
    assert d["amount"].tolist() == pytest.approx([0.075])
    assert d["date"].tolist() == [pd.Timestamp("2019-12-12")]


def test_parse_eatonvance():
    html = ('<div class="release-body">Declaration - 12/3/2019 Ex-Date \u2013 12/12/2019 Capital '
            "Gain Distribution Trust EOT $0.0055 $0.0722 end</div>")
    d = b.parse_eatonvance(html)
    assert d["ticker"].tolist() == ["EOT"]
    assert d["amount"].tolist() == pytest.approx([0.0777])


HAS_STORE = (ext_root().parent / "daily" / "NDMO.parquet").exists()


@pytest.mark.skipif(not HAS_STORE, reason="local store not present")
def test_store_corrections_change_only_adjusted_prices():
    close, flags = la.load_muni_cef("close")
    plain, none = la.load_muni_cef("close", corrected=False)
    assert close.shape == plain.shape and close.shape[1] == 72 and none.empty
    changed = (close - plain).abs().gt(1e-9).any()
    assert set(changed[changed].index) <= {t for t, *_ in la.CORRECTIONS}
    assert set(flags["status"]) <= {"applied", "already_in_data", "not_in_panel"}
    raw, _ = la.load_muni_cef("close_raw")
    raw_plain, _ = la.load_muni_cef("close_raw", corrected=False)
    pd.testing.assert_frame_equal(raw, raw_plain)
