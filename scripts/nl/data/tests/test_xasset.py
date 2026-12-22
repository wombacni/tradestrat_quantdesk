"""Offline tests of the cross-asset parsers and rules; store tests skip when data are absent."""

from __future__ import annotations

import io
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import build_xasset as b  # noqa: E402
import common  # noqa: E402
import loaders_xasset as loaders  # noqa: E402


def have(dataset: str, name: str) -> bool:
    return (common.dataset_dir(dataset) / "clean" / f"{name}.parquet").exists()


def test_symbol_directory() -> None:
    text = ("Symbol|Security Name|Market Category|Test Issue|Financial Status|Round Lot Size|ETF|"
            "NextShares\nQQQ|Invesco QQQ Trust|G|N|N|100|Y|N\nZZZT|Test|G|Y|N|100|N|N\n"
            "File Creation Time: 1221202618:00|||||||\n")
    d = b.parse_symbol_directory(text, None)
    assert d["symbol"].tolist() == ["QQQ", "ZZZT"]
    assert d["etf"].tolist() == [True, False] and d["test"].tolist() == [False, True]


def test_tidy_factor_and_adjusted_prices() -> None:
    idx = pd.DatetimeIndex(["2026-01-02", "2026-01-05", "2026-01-06", "2030-01-02"], name="date")
    raw = pd.DataFrame({"Open": [10.0, 0.0, 9.0, 9.0], "High": [11.0, 10.0, 10.0, 9.0],
                        "Low": [9.0, 9.0, 8.0, 9.0], "Close": [10.0, 10.0, 9.0, 9.0],
                        "Adj Close": [5.0, 5.0, 4.5, 4.5], "Volume": [1, 2, 3, 4],
                        "Dividends": [0, 0, 1.0, 0]}, index=idx)
    d = b.tidy(raw, pd.Timestamp("2026-12-21"))
    assert len(d) == 3  # the bar after the last session is cut
    assert d["factor"].tolist() == [0.5, 0.5, 0.5]
    assert d["adj_open"].iloc[0] == 5.0 and np.isnan(d["adj_open"].iloc[1])
    assert d["adj_low"].iloc[2] == 4.0


def test_known_bad_bar_is_dropped() -> None:
    s = pd.Series([1.0, 2.0], index=pd.DatetimeIndex(["2026-12-18", "2026-12-21"]))
    assert len(b.drop_known("GLTR", s)) == 1 and len(b.drop_known("SPY", s)) == 2


def test_reconcile_finds_a_missing_dividend() -> None:
    idx = pd.bdate_range("2026-01-05", periods=3)
    close = pd.Series([100.0, 99.0, 99.0], index=idx)
    adj = pd.Series([99.0, 99.0, 99.0], index=idx)  # 1.0 was paid on day two
    d = pd.DataFrame({"close": close, "adj_close": adj, "dividend": [0.0, 1.0, 0.0],
                      "capital_gain": 0.0})
    assert b.reconcile(d).empty
    d["dividend"] = 0.0
    bad = b.reconcile(d)
    assert list(bad.index) == [idx[1]] and abs(bad["gap"].iloc[0] - np.log(100 / 99)) < 1e-12


def test_suspect_bar_needs_reversal_and_quiet_market() -> None:
    idx = pd.bdate_range("2026-01-05", periods=4)
    d = pd.DataFrame({"adj_close": [20.0, 13.0, 20.0, 20.0], "close": [20.0, 13.0, 20.0, 20.0],
                      "volume": 100.0}, index=idx)
    quiet = pd.Series(0.0, index=idx)
    assert list(b.suspect_bars(d, quiet).index) == [idx[1]]
    assert b.suspect_bars(d, pd.Series(0.05, index=idx)).empty


def test_ohlc_year_table_separates_synthetic_bars() -> None:
    idx = pd.bdate_range("2001-01-01", periods=60)
    rng = np.random.default_rng(1)
    c = pd.Series(100 + rng.normal(0, 1, 60).cumsum(), index=idx)
    flat = pd.DataFrame({"open": c, "high": c, "low": c, "close": c})
    real = pd.DataFrame({"open": c + 0.1, "high": c + 1.0, "low": c - 1.0, "close": c})
    assert not b.hl_pass(b.ohlc_year_table(flat)).iloc[0]
    y = b.ohlc_year_table(real)
    assert b.hl_pass(y).iloc[0] and b.open_pass(y).iloc[0]
    ok = pd.Series([True, False, True, True], index=[2000, 2001, 2002, 2003])
    assert b.real_from(ok) == 2002


def test_index_table_close_times() -> None:
    t = b.index_table().set_index("symbol")
    assert t.loc["^GDAXI", "close_ny_january"] == "11:30"
    assert t.loc["^N225", "close_ny_january"] == "01:30"
    assert not t.index.duplicated().any()


def test_fred_and_ecb_parsers() -> None:
    s = b.parse_fred("observation_date,DGS10\n2026-01-02,4.1\n2026-01-05,.\n")
    assert s.name == "DGS10" and s.iloc[0] == 4.1 and np.isnan(s.iloc[1])
    with pytest.raises(ValueError):
        b.parse_fred("<html></html>\n")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("e.csv", "Date,USD,JPY,\n2026-01-05,1.1,N/A,\n2026-01-02,1.2,160,\n")
    d = b.parse_ecb(buf.getvalue())
    assert list(d.columns) == ["USD", "JPY"] and d.index[0] == pd.Timestamp("2026-01-02")
    assert np.isnan(d["JPY"].iloc[1])


def test_publication_lags() -> None:
    fri = pd.DatetimeIndex(["2026-12-04"])
    assert b.fred_available(fri, "treasury_yield")[0] == pd.Timestamp("2026-12-07")
    assert b.fred_available(fri, "fx_h10")[0] == pd.Timestamp("2026-12-07")
    month = pd.DatetimeIndex(["2026-01-01"])
    assert b.fred_available(month, "interbank_3m")[0] == pd.Timestamp("2026-03-01")


def test_cot_release_dates() -> None:
    days = pd.DatetimeIndex(["2026-11-03", "2026-11-24", "2025-09-30", "1987-01-15",
                             "2026-12-14", "2026-12-16", "2001-12-21", "2018-07-03"])
    a = b.cot_available(days)
    got = [str(x.date()) for x in a["available"]]
    assert got[0] == "2026-11-06"  # ordinary week
    assert got[1] == "2026-11-30"  # Thanksgiving
    assert got[2] == "2025-11-19" and a["basis"].iloc[2] == "notice"
    assert got[3] >= "1987-02-12"  # monthly era
    assert got[4] == "2026-12-16" and got[5] == "2026-12-18"  # semiweekly
    assert got[6] > "2001-12-27"  # a Friday as-of date is published the week after
    assert got[7] == "2018-07-09"  # holiday on Wednesday 4 July


def test_parse_cot() -> None:
    head = ('"Market_and_Exchange_Names","As_of_Date_In_Form_YYMMDD",'
            '"CFTC_Contract_Market_Code",' + ",".join(f'"{c}"' for c in
                                                     b.COT_COLUMNS["financial"].values()))
    row = '"X - CME",161227,13874A ,' + ",".join(["5"] * len(b.COT_COLUMNS["financial"]))
    d = b.parse_cot(head + "\n" + row + "\n", "financial")
    assert d.index[0] == pd.Timestamp("2016-12-27")
    assert d["market_code"].iloc[0] == "13874A" and d["lev_short"].iloc[0] == 5


def test_eia_bulk_and_expiry_rules() -> None:
    lines = ['{"series_id":"PET.RCLC1.D","data":[["20200421",10.01],["20200420",-37.63]]}',
             '{"series_id":"PET.OTHER.D","data":[["20200421",1]]}']
    d = b.parse_eia_bulk(lines, ["PET.RCLC1.D"])
    assert d["value"].tolist() == [-37.63, 10.01]
    cal = pd.bdate_range("2020-03-02", "2020-06-30")
    cl = b.expiry_days(cal, "CL")
    assert pd.Timestamp("2020-04-21") in cl  # the May 2020 contract
    ng = b.expiry_days(cal, "NG")
    assert pd.Timestamp("2020-04-28") in ng


def test_roll_safe_returns_and_daily_reduction() -> None:
    text = ("DATETIME,CARRY,CARRY_CONTRACT,PRICE,PRICE_CONTRACT,FORWARD,FORWARD_CONTRACT\n"
            "2026-01-05 10:00:00,,20260600,99,20260300,104,20260600\n"
            "2026-01-05 23:00:00,,20260600,100,20260300,,20260600\n"
            "2026-01-06 23:00:00,,20260900,110,20260600,111,20260900\n"
            "2026-01-07 23:00:00,,20260900,121,20260600,122,20260900\n"
            "2026-01-08 23:00:00,,20261200,5,20270300,,20270600\n")
    d = b.carver_daily(text)
    assert d["price"].iloc[0] == 100 and d["forward"].iloc[0] == 104  # same day fill
    r = loaders.roll_safe_returns(d)
    assert abs(r.iloc[1] - (110 / 104 - 1)) < 1e-12  # previous price of the NEW contract
    assert abs(r.iloc[2] - 0.1) < 1e-12 and np.isnan(r.iloc[3])


def test_gap_measure_sees_an_unexplained_jump() -> None:
    idx = pd.bdate_range("2026-01-05", periods=50)
    ret = pd.Series(0.0, index=idx)
    y = pd.Series(100.0, index=idx)
    y.iloc[20:] = 110.0
    g = b.gap_measure(y, ret)
    assert g["days_gap_over_threshold"] == 1
    assert abs(g["cum_log_gap_pct"] - 100 * np.log(1.1)) < 1e-9


def test_nav_compare_handles_a_split() -> None:
    idx = pd.bdate_range("2026-01-05", periods=4)
    d = pd.DataFrame({"close": [50.0, 50.5, 51.0, 51.5], "dividend": 0.0, "capital_gain": 0.0,
                      "split": [0.0, 0.0, 2.0, 0.0]}, index=idx)
    nav = pd.Series([100.0, 101.0, 51.0, 51.5], index=idx)  # raw NAV halves at the split
    out = b.nav_compare(d, nav)
    assert out["median_abs_return_diff_bp"] < 1e-6 and out["days_premium_over_1pct"] == 0


@pytest.mark.skipif(not have("etf_daily", "daily"), reason="etf_daily not built")
def test_store_etf_reproduces_published_spy_return() -> None:
    p = loaders.load_etf_panel("adj_close", ["SPY"])["SPY"]
    ten = (p.loc["2026-09-30"] / p.loc[:"2016-09-30"].iloc[-1]) ** 0.1 - 1
    assert abs(ten - 0.1518) < 0.001  # fact sheet, market value, 10 years to 2026-09-30


@pytest.mark.skipif(not have("index_daily", "daily"), reason="index_daily not built")
def test_store_index_october_1987() -> None:
    c = loaders.load_index_daily(["^GSPC"], "1987-10-09", "1987-10-19")["close"]
    assert abs(c.iloc[-1] / c.iloc[-2] - 1 + 0.2047) < 0.001


@pytest.mark.skipif(not have("futures_proxies", "eia_futures"), reason="not built")
def test_store_eia_negative_oil() -> None:
    e = loaders.load_eia_futures()
    v = e[(e["series"] == "PET.RCLC1.D") & (e.index == "2020-04-20")]["value"]
    assert v.tolist() == [-37.63]


@pytest.mark.skipif(not have("futures_proxies", "cot_legacy"), reason="not built")
def test_store_cot_available_is_never_before_the_report() -> None:
    d = loaders.load_cot("legacy")
    assert (d["available"] > d.index).all()


@pytest.mark.skipif(not have("fx_rates", "fred"), reason="not built")
def test_store_fred_is_indexed_by_availability() -> None:
    raw = loaders.load_fred("DGS10", "2026-12-01", as_of_available=False)
    av = loaders.load_fred("DGS10", "2026-12-01")
    assert av.index[-1] > raw.index[-1]


def test_fix_double_split_rescales_only_earlier_bars():
    idx = pd.to_datetime(["2026-03-04", "2026-03-05", "2026-03-06"])
    d = pd.DataFrame({"close": [385.5, 38.93, 41.5], "adj_close": [374.8, 37.8, 40.3],
                      "volume": [3.7e5, 3.6e6, 4.3e6], "split": [0.0, 0.1, 0.0]}, index=idx)
    out = b.fix_double_split("MUD", d)
    assert out["close"].tolist() == pytest.approx([38.55, 38.93, 41.5])
    assert out["adj_close"].iloc[0] == pytest.approx(37.48)
    assert out["volume"].iloc[0] == pytest.approx(3.7e6)
    assert out["split"].sum() == 0
    assert b.fix_double_split("SPY", d) is d


def test_range_bars_flags_a_wild_low_only():
    idx = pd.date_range("2024-06-03", periods=2)
    d = pd.DataFrame({"open": [28.75, 28.76], "high": [29.28, 29.01], "low": [0.27, 28.19],
                      "close": [10.17, 28.93], "volume": [90600, 148000]}, index=idx)
    assert list(b.range_bars(d, 3.0).index) == [idx[0]]


def test_classify_option_income_is_not_leveraged():
    got = b.classify_by_name("YieldMax NVDA Option Income Strategy ETF")
    assert got == ("option_overlay", "option_income", "US", 1.0)
    sector = b.classify_by_name("Direxion Daily Aerospace & Defense Bull 3X ETF")
    assert sector[1] == "name_rule" and sector[3] == 3.0


@pytest.mark.skipif(not have("etf_daily", "meta"), reason="etf store absent")
def test_store_etf_meta_matches_the_panel() -> None:
    meta = loaders.load_etf_meta()
    assert set(meta["ticker"]) == set(loaders.load_etf_daily()["ticker"])
    assert not {"FUTS", "IVO", "JO", "ARKB"} & set(meta["ticker"])
