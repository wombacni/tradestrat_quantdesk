"""Ticker-change resolution of the point-in-time S&P 500 membership (no network)."""
import pandas as pd

from quantdesk import refdata, store

CHANGES = pd.DataFrame([
    {"old": "ANTM", "new": "ELV", "start": "2002-07-25", "end": "2022-06-28"},
    {"old": "IR", "new": "TT", "start": "1996-01-02", "end": "2020-03-02"},
    {"old": "ARNC", "new": "HWM", "start": "2016-11-01", "end": "2020-04-01"},
])
REUSE = pd.DataFrame([{"ticker": "TT", "start": "2002-05-13", "end": "2008-06-06"}])
for _df in (CHANGES, REUSE):
    _df["start"], _df["end"] = pd.to_datetime(_df["start"]), pd.to_datetime(_df["end"])


def _m(rows):
    df = pd.DataFrame(rows, columns=["ticker", "start", "end"])
    df["start"], df["end"] = pd.to_datetime(df["start"]), pd.to_datetime(df["end"])
    return df


def _resolve(rows):
    return refdata.apply_ticker_changes(_m(rows), CHANGES, REUSE)


def test_map_applies_only_inside_its_date_range():
    m = _resolve([("ARNC", "1996-01-02", "2020-04-06")])
    got = {(r.ticker, r.start.date().isoformat(), r.end.date().isoformat())
           for r in m.itertuples()}
    # before 2016-11-01 the label means Alcoa Inc: stays unmapped; after 2020-04-01 the new
    # Arconic Corp took the symbol: stays unmapped
    assert got == {("ARNC", "1996-01-02", "2016-11-01"), ("HWM", "2016-11-01", "2020-04-01"),
                   ("ARNC", "2020-04-01", "2020-04-06")}
    assert set(store.members_on("2018-01-02", m)) == {"HWM"}
    assert set(store.members_on("2010-01-04", m)) == {"ARNC"}
    assert set(store.members_on("2010-01-04", m, original=True)) == {"ARNC"}


def test_original_label_kept_for_display():
    m = _resolve([("ANTM", "2002-07-25", "2022-06-28"), ("ELV", "2022-06-28", None)])
    assert store.members_on("2010-01-04", m) == ["ELV"]
    assert store.members_on("2010-01-04", m, original=True) == ["ANTM"]
    assert store.members_on("2023-01-03", m) == ["ELV"]
    assert store.members_on("2023-01-03", m, original=True) == ["ELV"]
    # the instant of the change: the old row ends, the new one starts, no double count
    assert store.members_on("2022-06-28", m) == ["ELV"]


def test_unmapped_and_acquired_tickers_stay_unmapped():
    rows = [("RTN", "1996-01-02", "2020-04-06"), ("XLNX", "1999-11-08", "2022-02-15"),
            ("AAPL", "1996-01-02", None)]
    m = _resolve(rows)
    assert sorted(m["ticker"]) == ["AAPL", "RTN", "XLNX"]
    assert (m["ticker"] == m["orig"]).all()


def test_reused_symbol_does_not_leak_into_other_company():
    # TT 2002-2008 was another company (Trane Inc.): dropped; IR (Ingersoll-Rand) becomes TT
    rows = [("TT", "2002-05-13", "2008-06-06"), ("IR", "1996-01-02", "2009-07-01"),
            ("IR", "2010-11-17", None), ("TT", "2020-03-03", None)]
    m = _resolve(rows)
    assert not ((m["ticker"] == "TT") & (m["orig"] == "TT")
                & (m["start"] < "2008-06-06")).any()
    assert store.members_on("2005-01-03", m) == ["TT"]            # Ingersoll-Rand, once
    assert store.members_on("2005-01-03", m, original=True) == ["IR"]
    # after the change IR means Ingersoll Rand Inc (Gardner Denver): stays IR, not TT
    r = m[(m["orig"] == "IR") & (m["end"].isna())].iloc[0]
    assert r["ticker"] == "IR" and r["start"] == pd.Timestamp("2020-03-02")
    assert store.members_on("2021-01-04", m) == ["IR", "TT"]


def test_read_membership_translates_and_raw_does_not(tmp_path):
    meta = tmp_path / "meta"
    meta.mkdir()
    (meta / "sp500_membership.csv").write_text(
        "ticker,start,end\nANTM,2002-07-25,2022-06-28\nELV,2022-06-28,\nRTN,1996-01-02,2020-04-06\n")
    raw = store.read_membership(tmp_path, raw=True)
    assert sorted(raw["ticker"]) == ["ANTM", "ELV", "RTN"]
    m = store.read_membership(tmp_path)           # real config/ticker_changes.yaml
    assert "ANTM" not in set(m["ticker"]) and "RTN" in set(m["ticker"])
    assert store.members_on("2010-01-04", m) == ["ELV", "RTN"]
    assert store.members_on("2010-01-04", m, original=True) == ["ANTM", "RTN"]


def test_shipped_map_is_sane():
    ch, reuse = refdata.load_ticker_changes()
    assert len(ch) >= 25
    assert (ch["start"] < ch["end"]).all()
    assert not set(ch["old"]) & {"RTN", "STI", "LLL", "DISCK", "XEC", "CXO"}   # acquired names
    assert (ch["old"] != ch["new"]).all()
    # two entries for one old ticker must not overlap in time
    for _, g in ch.groupby("old"):
        g = g.sort_values("start")
        assert (g["start"].iloc[1:].values >= g["end"].iloc[:-1].values).all()
    assert (reuse["start"] < reuse["end"]).all()
