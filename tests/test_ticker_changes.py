"""Ticker-change resolution of the point-in-time S&P 500 membership (no network)."""
import pandas as pd
import yaml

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


# The live paper account resolves TODAY'S member lists with apply_ticker_changes, so no entry of
# the store-audit correction (marked ``added``) may reach this date or later.
LIVE_FROM = pd.Timestamp("2026-12-14")


def _yaml_entries():
    cfg = yaml.safe_load(refdata.TICKER_CHANGES_PATH.read_text())
    return cfg["changes"], cfg["symbol_reuse"]


def _frame(rows, cols):
    df = pd.DataFrame([{c: r[c] for c in cols} for r in rows], columns=cols)
    df = df.rename(columns={"from": "start", "to": "end"})
    df["start"], df["end"] = pd.to_datetime(df["start"]), pd.to_datetime(df["end"])
    return df


def test_correction_entries_end_before_the_live_account_dates():
    changes, reuse = _yaml_entries()
    added = [e for e in changes + reuse if "added" in e]
    assert len(added) >= 25
    assert all(pd.Timestamp(e["to"]) <= LIVE_FROM for e in added)

    # synthetic membership: every symbol these entries touch, a member from 1996 without end
    labels = sorted({e[k] for e in added for k in ("old", "new", "ticker") if k in e})
    m = _m([(t, "1996-01-02", None) for t in labels])
    cols_c, cols_r = ["old", "new", "from", "to"], ["ticker", "from", "to"]
    before = refdata.apply_ticker_changes(
        m, _frame([e for e in changes if "added" not in e], cols_c),
        _frame([e for e in reuse if "added" not in e], cols_r))
    after = refdata.apply_ticker_changes(m, *refdata.load_ticker_changes())
    for d in (LIVE_FROM, "2026-12-22", "2030-01-02"):
        assert store.members_on(d, after) == store.members_on(d, before)
    # and the entries do something in the past
    assert store.members_on("2005-01-03", after) != store.members_on("2005-01-03", before)


def test_shipped_map_relabels_and_drops_as_intended():
    m = refdata.apply_ticker_changes(_m([
        ("CB", "1996-01-02", None), ("DD", "1996-01-02", "2017-09-01"),
        ("DOW", "1996-01-02", "2017-09-01"), ("DOW", "2019-04-02", None),
        ("DWDP", "2017-09-01", "2019-06-03"), ("PARA", "2022-02-17", "2025-08-08"),
        ("VIP", "2013-10-29", "2015-12-21"), ("MNST", "2007-02-01", "2008-11-10"),
        ("HANS", "2007-12-24", "2009-12-21")]))
    assert store.members_on("1999-01-04", m) == ["DD"]            # Dow's series, not DuPont
    assert store.members_on("1999-01-04", m, original=True) == ["DOW"]
    assert store.members_on("2008-01-02", m) == ["CB", "DD", "MNST"]
    assert store.members_on("2008-01-02", m, original=True) == ["CB", "DOW", "HANS"]
    assert store.members_on("2008-12-01", m) == ["DD", "MNST"]    # old Chubb dropped
    assert store.members_on("2014-01-02", m) == ["CB", "DD", "VEON"]
    assert store.members_on("2018-01-02", m) == ["CB", "DD"]      # DowDuPont
    assert store.members_on("2023-01-03", m) == ["CB", "DOW", "SKYD"]
