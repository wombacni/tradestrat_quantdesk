import numpy as np
import pandas as pd
import pytest

from quantdesk import store


def _daily(dates, px=100.0, step=1.0, raw_mult=1.0, vol=1e6):
    idx = pd.DatetimeIndex(pd.to_datetime(dates))
    c = px + step * np.arange(len(idx))
    return pd.DataFrame({"open": c - 0.5, "high": c + 1, "low": c - 1, "close": c,
                         "volume": vol, "close_raw": c * raw_mult}, index=idx)


@pytest.mark.parametrize("t", ["AAPL", "BRK-B", "BRK.B", "^GSPC", "GC=F", "EURUSD=X", "A/B",
                               "X_Y", "abc", "SAP.DE", "^VIX3M", "Ü"])
def test_ticker_file_names_round_trip(t):
    name = store.ticker_to_file(t)
    assert store.file_to_ticker(name) == t
    assert store.is_safe_file_stem(name)


def test_ticker_file_names_do_not_collide_case_insensitively():
    names = [store.ticker_to_file(t) for t in ["BRK.B", "BRK-B", "BRK_B", "brk.b", "^BRKB"]]
    assert len({n.lower() for n in names}) == len(names)


def test_daily_round_trip_and_incremental_merge(tmp_path):
    a = _daily(pd.bdate_range("2024-01-01", periods=30))
    store.write_daily("AAPL", a, tmp_path)
    got = store.read_daily_one("AAPL", tmp_path)
    pd.testing.assert_frame_equal(got, a.astype("float32").astype("float64"),
                                  check_names=False, check_freq=False, check_index_type=False)
    # new rows overlapping the end: history before the overlap must survive
    b = _daily(pd.bdate_range(a.index[25], periods=10), px=a["close"].iloc[25])
    merged = store.write_daily("AAPL", b, tmp_path)
    assert merged.index.min() == a.index.min()
    assert merged.index.max() == b.index.max()
    assert len(merged) == 25 + 10
    assert not list((tmp_path / "daily").glob(".*tmp"))      # no temp files left behind
    assert store.list_daily(tmp_path) == ["AAPL"]
    assert store.last_daily_date("AAPL", tmp_path) == b.index.max()


def test_merge_rescales_old_history_after_a_new_dividend_and_split(tmp_path):
    a = _daily(pd.bdate_range("2024-01-01", periods=20))
    store.write_daily("X", a, tmp_path)
    # provider re-adjusted history: prices x0.5 (2:1 split + nothing else), volume x2
    b = a.iloc[15:].copy()
    b[["open", "high", "low", "close"]] *= 0.5
    b["volume"] *= 2
    merged = store.write_daily("X", b, tmp_path)
    assert merged["close"].iloc[0] == pytest.approx(a["close"].iloc[0] * 0.5, rel=1e-6)
    assert merged["volume"].iloc[0] == pytest.approx(2e6, rel=1e-6)
    r = merged["close"].pct_change().dropna()
    assert r.abs().max() < 0.02                       # no artificial jump at the seam
    # a dividend re-adjustment scales prices only
    c = merged.iloc[-5:].copy()
    c[["open", "high", "low", "close"]] *= 0.99
    merged2 = store.write_daily("X", c, tmp_path)
    assert merged2["close"].iloc[0] == pytest.approx(merged["close"].iloc[0] * 0.99, rel=1e-5)
    assert merged2["volume"].iloc[0] == pytest.approx(merged["volume"].iloc[0], rel=1e-6)


def test_read_daily_wide_frames(tmp_path):
    store.write_daily("A", _daily(pd.bdate_range("2024-01-01", periods=5)), tmp_path)
    store.write_daily("^GSPC", _daily(pd.bdate_range("2024-01-03", periods=5), px=50), tmp_path)
    out = store.read_daily(["A", "^GSPC", "MISSING"], start="2024-01-02",
                           fields=("close", "close_raw"), store=tmp_path)
    assert set(out) == {"close", "close_raw"}
    assert list(out["close"].columns) == ["A", "^GSPC"]
    assert out["close"].index.min() == pd.Timestamp("2024-01-02")
    assert out["close"].dtypes.eq("float64").all()
    with pytest.raises(ValueError):
        store.read_daily(["A"], fields=("adj",), store=tmp_path)


def test_canonical_daily_requires_close_raw():
    df = _daily(pd.bdate_range("2024-01-01", periods=3)).drop(columns="close_raw")
    with pytest.raises(ValueError):
        store.canonical_daily(df)


# ------------------------------------------------------------------------------ intraday
def _minutes_utc(day: str, tz: str, start="04:00", end="20:00"):
    idx = pd.date_range(f"{day} {start}", f"{day} {end}", freq="1min", inclusive="left", tz=tz)
    return idx.tz_convert("UTC")


def test_intraday_tz_session_filter_and_5min_resample(tmp_path):
    idx = _minutes_utc("2024-03-08", "America/New_York")        # Friday before US DST
    n = len(idx)
    px = 100 + np.arange(n) * 0.01
    df = pd.DataFrame({"open": px, "high": px + 0.05, "low": px - 0.05, "close": px + 0.01,
                       "volume": 1.0}, index=idx)
    store.write_intraday("QQQ", df, "US", tmp_path)
    one = store.read_intraday_1min("QQQ", store=tmp_path)
    assert one.index.min() == pd.Timestamp("2024-03-08 09:30")
    assert one.index.max() == pd.Timestamp("2024-03-08 15:59")
    assert len(one) == 390
    five = store.read_intraday("QQQ", interval="5min", market="US", store=tmp_path)
    assert len(five) == 78
    assert five.index[0] == pd.Timestamp("2024-03-08 09:30")
    assert five.index[-1] == pd.Timestamp("2024-03-08 15:55")
    first = one.iloc[:5]
    b = five.iloc[0]
    assert b["open"] == pytest.approx(first["open"].iloc[0])
    assert b["high"] == pytest.approx(first["high"].max())
    assert b["low"] == pytest.approx(first["low"].min())
    assert b["close"] == pytest.approx(first["close"].iloc[-1])
    assert b["volume"] == 5
    assert list(five.columns) == ["open", "high", "low", "close", "volume"]


def test_intraday_dst_change_day_keeps_local_session(tmp_path):
    # US DST starts Sun 2024-03-10: the open is 14:30 UTC before and 13:30 UTC after
    days = ["2024-03-08", "2024-03-11"]
    idx = _minutes_utc(days[0], "America/New_York").append(
        _minutes_utc(days[1], "America/New_York"))
    df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0},
                      index=idx)
    assert idx[0].hour != idx[len(idx) // 2].hour        # UTC offsets differ
    store.write_intraday("SPY", df, "US", tmp_path)
    bars = store.read_intraday("SPY", interval="5min", market="US", store=tmp_path)
    for d in days:
        g = bars[bars.index.normalize() == pd.Timestamp(d)]
        assert g.index[0].strftime("%H:%M") == "09:30" and len(g) == 78
    # EU: DST starts Sun 2024-03-31 in Europe; DAX session 09:00-17:30 local both days
    eu = _minutes_utc("2024-03-28", "Europe/Berlin", "07:00", "20:00").append(
        _minutes_utc("2024-04-02", "Europe/Berlin", "07:00", "20:00"))
    df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0},
                      index=eu)
    store.write_intraday("^GDAXI", df, "EU", tmp_path)
    b = store.read_intraday("^GDAXI", interval="15min", market="EU", store=tmp_path)
    for d in ("2024-03-28", "2024-04-02"):
        g = b[b.index.normalize() == pd.Timestamp(d)]
        assert g.index[0].strftime("%H:%M") == "09:00"
        assert g.index[-1].strftime("%H:%M") == "17:15" and len(g) == 34


def test_resample_never_spans_sessions_and_anchors_at_open():
    idx = pd.date_range("2024-01-02 09:30", "2024-01-02 15:59", freq="1min").append(
        pd.date_range("2024-01-03 09:30", "2024-01-03 15:59", freq="1min"))
    df = pd.DataFrame({"open": 1.0, "high": 2.0, "low": 0.5, "close": 1.5, "volume": 2.0},
                      index=idx)
    h = store.resample_session(df, "60min", "US")
    day1 = h[h.index.normalize() == pd.Timestamp("2024-01-02")]
    assert [t.strftime("%H:%M") for t in day1.index] == [
        "09:30", "10:30", "11:30", "12:30", "13:30", "14:30", "15:30"]
    assert day1["volume"].iloc[-1] == 60       # 15:30-15:59 only, nothing from the next day


def test_intraday_merge_is_incremental(tmp_path):
    idx = pd.date_range("2023-12-29 09:30", periods=30, freq="1min")
    df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0},
                      index=idx)
    store.write_intraday("QQQ", df, "US", tmp_path)
    idx2 = pd.date_range("2023-12-29 09:50", periods=20, freq="1min").append(
        pd.date_range("2024-01-02 09:30", periods=10, freq="1min"))
    df2 = pd.DataFrame({"open": 2.0, "high": 2.0, "low": 2.0, "close": 2.0, "volume": 2.0},
                       index=idx2)
    store.write_intraday("QQQ", df2, "US", tmp_path)
    assert store.intraday_years("QQQ", tmp_path) == [2023, 2024]
    allb = store.read_intraday_1min("QQQ", store=tmp_path)
    assert len(allb) == 20 + 20 + 10
    assert allb.loc["2023-12-29 09:49", "close"] == 1.0
    assert allb.loc["2023-12-29 09:50", "close"] == 2.0
    assert store.last_intraday_ts("QQQ", tmp_path) == pd.Timestamp("2024-01-02 09:39")
    cov = store.coverage(tmp_path)
    assert cov.iloc[0]["rows"] == 50 and cov.iloc[0]["kind"] == "intraday"


def test_meta_readers_and_manifest(tmp_path):
    assert store.read_universe(tmp_path).empty
    assert store.read_rates(tmp_path).empty
    store.update_manifest("daily", {"provider": "fake", "tickers": 3}, tmp_path)
    store.update_manifest("daily", {"end": "2024-01-05"}, tmp_path)
    man = store.read_manifest(tmp_path)
    assert man["datasets"]["daily"]["provider"] == "fake"
    assert man["datasets"]["daily"]["end"] == "2024-01-05"
    s = store.manifest_summary(tmp_path)
    assert s["datasets"]["daily"]["tickers"] == 3


def test_us_early_closes_match_alpaca_half_days():
    got = {str(d.date()) for d in store.us_early_closes(range(2020, 2027))}
    assert got == {"2020-11-27", "2020-12-24", "2021-11-26", "2022-11-25", "2023-07-03",
                   "2023-11-24", "2024-07-03", "2024-11-29", "2024-12-24", "2025-07-03",
                   "2025-11-28", "2025-12-24", "2026-11-27", "2026-12-24"}


def test_xetra_holidays_match_cash_index_gaps():
    # weekdays without a Yahoo ^GDAXI bar (checked live, Dec 2026)
    gaps = {"2016-01-01", "2016-03-25", "2016-03-28", "2016-05-16", "2016-10-03", "2016-12-26",
            "2017-04-14", "2017-04-17", "2017-05-01", "2017-06-05", "2017-10-03", "2017-10-31",
            "2017-12-25", "2017-12-26", "2024-01-01", "2024-03-29", "2024-04-01", "2024-05-01",
            "2024-12-24", "2024-12-25", "2024-12-26", "2024-12-31", "2025-01-01",
            "2025-04-18", "2025-04-21", "2025-05-01", "2025-12-24", "2025-12-25", "2025-12-26",
            "2025-12-31"}
    got = {str(d.date()) for d in store.xetra_holidays([2016, 2017, 2024, 2025])}
    assert got == gaps
    assert pd.Timestamp("2023-05-29") not in store.xetra_holidays([2023])   # Whit Monday open


def test_session_filter_drops_half_day_after_hours_and_xetra_holidays(tmp_path):
    us = pd.date_range("2024-11-29 09:30", "2024-11-29 15:59", freq="1min")  # 13:00 close
    df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0},
                      index=us)
    out = store.session_filter(df, "US")
    assert len(out) == 210 and out.index[-1] == pd.Timestamp("2024-11-29 12:59")
    eu = pd.date_range("2024-12-23 09:00", "2024-12-27 17:29", freq="1min")
    df = pd.DataFrame({"open": 1.0, "high": 1.0, "low": 1.0, "close": 1.0, "volume": 1.0},
                      index=eu)
    days = sorted({str(d.date()) for d in store.session_filter(df, "EU").index})
    assert days == ["2024-12-23", "2024-12-27"]                 # 24/25/26 Dec: no Xetra
    # bars stored before the calendar fix are cleaned on the next write and hidden on read
    store._atomic_write_parquet(df.astype("float32"), store.intraday_dir("^GDAXI", tmp_path)
                                / "2024.parquet")
    store.update_manifest("intraday/^GDAXI", {"market": "EU"}, tmp_path)
    assert {str(d.date()) for d in store.read_intraday_1min("^GDAXI", store=tmp_path).index} \
        == {"2024-12-23", "2024-12-27"}
    store.write_intraday("^GDAXI", df.iloc[:5], "EU", tmp_path)
    raw = pd.read_parquet(store.intraday_dir("^GDAXI", tmp_path) / "2024.parquet")
    assert not pd.DatetimeIndex(raw.index).normalize().isin(
        [pd.Timestamp("2024-12-24"), pd.Timestamp("2024-12-26")]).any()


def test_dollar_volume_ignores_later_dividends_and_splits():
    """What was traded in 2010 must not depend on what the company paid or split in 2011."""
    idx = pd.bdate_range("2010-01-04", periods=400)
    rng = np.random.default_rng(3)
    traded = pd.Series(50 * np.exp(np.cumsum(rng.normal(0, 0.01, 400))), index=idx)
    shares = pd.Series(rng.integers(1e5, 2e5, 400).astype(float), index=idx)
    true = traded * shares
    raw, vol = traded.copy(), shares.copy()
    raw.iloc[200:] /= 4                                       # 4-for-1 split on day 200
    after = pd.Series(np.where(np.arange(400) < 200, 4.0, 1.0), index=idx)
    vol_adj = vol * after                                     # provider: split-adjusted volume
    vol_adj.iloc[200:] *= 4                                   # four times the shares trade
    adj = raw / after
    for d in range(50, 400, 60):                              # a 3% dividend every 60 days
        adj.iloc[:d] *= 0.97
    out = store.dollar_volume(adj, raw, vol_adj)
    assert np.allclose(out, true)
    assert (adj * vol_adj).iloc[0] < 0.9 * true.iloc[0]       # the old way is too low
    df = store.dollar_volume(adj.to_frame("A"), raw.to_frame("A"), vol_adj.to_frame("A"))
    assert np.allclose(df["A"], true)


def test_dollar_volume_handles_reverse_splits_and_gaps():
    idx = pd.bdate_range("2010-01-04", periods=6)
    raw = pd.Series([1.0, 1.0, np.nan, 10.0, 10.0, 10.0], index=idx)     # 1-for-10
    adj = pd.Series([10.0, 10.0, np.nan, 10.0, 10.0, 10.0], index=idx)
    assert np.allclose(store.split_adjusted_close(adj, raw).dropna(), 10.0)
