import json
from pathlib import Path

import pandas as pd
import pytest

from quantdesk import refdata, store, universe

FIX = Path(__file__).parent / "fixtures"


def test_membership_parser_on_real_format():
    m = refdata.parse_membership((FIX / "sp500_components_sample.csv").read_text())
    assert list(m.columns) == ["ticker", "start", "end"]
    rows = {(r.ticker, r.start.strftime("%Y-%m-%d"),
             None if pd.isna(r.end) else r.end.strftime("%Y-%m-%d")) for r in m.itertuples()}
    assert ("AAL", "1996-01-02", "1997-02-14") in rows          # '-199702' suffix stripped
    assert ("AAL", "2015-03-23", None) in rows                  # back in later: new interval
    assert ("BRK-B", "1996-01-02", None) in rows                # dot class normalised
    assert ("ZION", "2001-06-25", "2024-03-18") in rows         # duplicate date row ignored
    assert store.members_on("1997-02-14", m) == ["AAPL", "ABT", "BRK-B", "XOM"]
    assert "AAL" in store.members_on("1997-02-13", m)


def test_pick_membership_file_prefers_newest_dated_then_updated():
    base = "S&P 500 Historical Components & Changes"
    names = ["README.md", f"{base}.csv", f"{base} (Updated).csv", "sp500.csv"]
    assert refdata.pick_membership_file(names) == f"{base} (Updated).csv"
    names += [f"{base}(08-17-2024).csv", f"{base}(01-27-2025).csv"]
    assert refdata.pick_membership_file(names) == f"{base}(01-27-2025).csv"
    assert refdata.pick_membership_file(["x.csv"]) is None


def test_fetch_membership_discovers_file_and_falls_back():
    sample = (FIX / "sp500_components_sample.csv").read_text()
    listing = [{"name": "S&P 500 Historical Components & Changes(01-27-2025).csv",
                "type": "file", "download_url": "https://raw.example/dated.csv"}]
    calls = []

    def get(url):
        calls.append(url)
        if url == refdata.SP500_CONTENTS:
            return json.dumps(listing)
        if url == "https://raw.example/dated.csv":
            raise OSError("boom")
        return sample
    m, url = refdata.fetch_membership(get)
    # the first known name is the one the source uses since December 2026
    assert len(m) and url == refdata.SP500_RAW.format(
        name="S%26P%20500%20Historical%20Components.csv")
    assert calls[:2] == [refdata.SP500_CONTENTS, "https://raw.example/dated.csv"]


@pytest.mark.parametrize("header", ["DATE,DTB3", "observation_date,DTB3"])
def test_fred_parser_both_headers_and_missing(header):
    df = refdata.parse_fred_csv(f"{header}\n2024-01-02,5.20\n2024-01-03,.\n2024-01-04,5.21\n")
    assert list(df.columns) == ["date", "dtb3"]
    assert list(df["dtb3"]) == [5.20, 5.21]


def test_http_get_keeps_the_default_user_agent(monkeypatch):
    """FRED silently drops requests with a custom User-Agent; http_get must not set one."""
    requests = pytest.importorskip("requests")
    seen = {}

    class Resp:
        text = "observation_date,DTB3\n2024-11-01,4.44\n"

        def raise_for_status(self):
            pass

    def fake_get(url, **kw):
        seen.update(kw)
        return Resp()
    monkeypatch.setattr(requests, "get", fake_get)
    assert refdata.fetch_rates("DTB3", refdata.http_get)["dtb3"].item() == 4.44
    assert "User-Agent" not in (seen.get("headers") or {})
    assert seen.get("timeout")


# ---------------------------------------------------------------------------- universe
def test_universe_parsers():
    ish = universe.parse_ishares((FIX / "ishares_iwv_sample.csv").read_text())
    # equity rows only; escrow / unlisted placeholder ids and '-' (CVRs) dropped
    assert list(ish["ticker"]) == ["AAPL", "BRKB", "HEI A", "MSFT"]
    assert ish.loc[ish["ticker"] == "AAPL", "sector"].item() == "Information Technology"
    # the live file writes share classes with a space; merging normalises to Yahoo style
    assert "HEI-A" in set(universe.merge_sources([ish])["ticker"])
    with pytest.raises(ValueError, match="ishares_url"):            # old link: HTML page
        universe.parse_ishares("<!DOCTYPE html>\n<html><head><title>iShares</title></head>")
    nq = universe.parse_nasdaqtrader((FIX / "nasdaqlisted_sample.txt").read_text(), "nasdaq")
    assert set(nq["ticker"]) == {"AAPL", "QQQ", "GOOGL"}             # no warrant, unit, test
    assert nq.loc[nq["ticker"] == "QQQ", "type"].item() == "etf"
    ot = universe.parse_nasdaqtrader((FIX / "otherlisted_sample.txt").read_text(), "other")
    assert set(ot["ticker"]) == {"BRK.B", "SPY", "XOM"}              # no preferred, warrant


def test_universe_merge_dedup_normalise():
    ish = universe.parse_ishares((FIX / "ishares_iwv_sample.csv").read_text())
    ot = universe.parse_nasdaqtrader((FIX / "otherlisted_sample.txt").read_text(), "other")
    cfg = universe.from_config({"etfs": ["SPY", "XLK"], "indices": ["^VIX"],
                                "extra_tickers": ["GOOG", "brk.b"]})
    m = pd.DataFrame({"ticker": ["AAPL", "LEH"], "start": pd.Timestamp("2000-01-01"),
                      "end": pd.NaT})
    uni = universe.merge_sources([ish, ot, universe.from_membership(m), cfg])
    t = list(uni["ticker"])
    assert t == sorted(set(t))
    assert "BRK-B" in t and "BRKB" not in t and "BRK.B" not in t     # one Berkshire B
    b = uni.set_index("ticker")
    assert b.loc["BRK-B", "sector"] == "Financials"                  # iShares metadata kept
    assert "ishares_iwv" in b.loc["BRK-B", "source"] and "config_extra" in b.loc["BRK-B", "source"]
    assert b.loc["SPY", "type"] == "etf" and b.loc["^VIX", "type"] == "index"
    assert b.loc["LEH", "source"] == "sp500_membership"


def test_build_universe_fails_soft(tmp_path):
    texts = {"nl": (FIX / "nasdaqlisted_sample.txt").read_text(),
             "ol": (FIX / "otherlisted_sample.txt").read_text()}

    def get(url):
        if url == "nl":
            return texts["nl"]
        if url == "ol":
            return texts["ol"]
        raise OSError("blocked")                   # iShares unreachable
    cfg = {"universe": {"sources": ["ishares", "nasdaqtrader", "sp500", "config"],
                        "ishares_url": "is", "nasdaqlisted_url": "nl", "otherlisted_url": "ol"},
           "etfs": ["XLK"]}
    user = tmp_path / "mine.csv"
    user.write_text("symbol\nbf.b\n")
    uni = universe.build_universe(cfg, tmp_path, str(user), get)
    assert {"AAPL", "GOOGL", "BRK-B", "XOM", "XLK", "BF-B"} <= set(uni["ticker"])
    assert "QQQ" not in set(uni["ticker"])          # listed ETFs only from the config list
    assert len(store.read_universe(tmp_path)) == len(uni)
