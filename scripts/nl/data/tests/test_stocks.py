"""Tests of the delisted-stocks build and loaders. Offline; real tables are skipped if absent."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[4]))

import build_stocks as b  # noqa: E402
import loaders_stocks as ls  # noqa: E402
from common import ext_root  # noqa: E402

REAL = ext_root() / ls.DS / "clean" / "prices.parquet"


def days(*dates: str) -> np.ndarray:
    return np.array(dates, dtype="datetime64[D]").astype(np.int32)


def test_price_order_sorts_and_drops_bad_rows():
    codes = np.array([1, 0, 0, 0, 1], dtype=np.int32)
    day = np.array([2, 1, 1, 2, 1], dtype=np.int32)
    close = np.array([5.0, 3.0, 3.5, 0.0, np.nan])
    order, counts = b.price_order(codes, day, close)
    assert list(order) == [1, 0]  # symbol 0 day 1 (first of the pair), then symbol 1 day 2
    assert counts == {"raw_rows": 5, "duplicate_keys": 1, "close_not_positive": 2}


def test_stale_rows_flags_copied_closes_on_a_bad_day_only():
    codes = np.repeat(np.arange(3, dtype=np.int32), 3)
    day = np.tile(np.array([1, 2, 3], dtype=np.int32), 3)
    close = np.array([10.0, 10.0, 11.0, 20.0, 20.0, 21.0, 30.0, 31.0, 31.0])
    cols = {"code": codes, "day": day, "close": close, "volume": np.full(9, 1e6)}
    stale, bad = b.stale_rows(cols, share=0.5, at_least=3)
    assert bad == ["1970-01-03"]  # day 2: two of three repeat; day 3: one of three
    assert list(np.flatnonzero(stale)) == [1, 4]


def test_write_prices_drops_days_without_session_and_nulls_bad_values(tmp_path):
    n = 3
    cols = {"code": np.zeros(n, dtype=np.int32),
            "day": days("2020-01-02", "2020-01-04", "2020-01-03"),
            "open": np.array([0.0, 1.0, 2.0]), "high": np.array([3.0, 1.0, 3.0]),
            "low": np.array([1.0, 1.0, 1.0]), "close": np.array([2.0, 2.0, 2.5]),
            "volume": np.array([100, 100, 200], dtype=np.int64)}
    out = tmp_path / "p.parquet"
    counts = b.write_prices(cols, np.array(["AAA"]), out, not_sessions=days("2020-01-04"))
    got = pd.read_parquet(out)
    assert counts["rows_on_days_without_a_session"] == 1
    assert list(got["date"].dt.strftime("%m-%d")) == ["01-02", "01-03"]
    assert np.isnan(got["open"].iloc[0]) and got["close"].iloc[1] == 2.5
    assert list(got["volume"]) == [100, 200]


def test_read_price_arrays_ranks_symbols_across_blocks(tmp_path):
    src = tmp_path / "x.csv"
    src.write_text("date,act_symbol,open,high,low,close,volume\n"
                   "2020-01-02,ZZ,1,2,1,1.5,10\n2020-01-02,NA,3,4,3,3.5,20\n")
    cols, names = b.read_price_arrays(src)
    assert list(names) == ["NA", "ZZ"]  # "NA" is a ticker, not a missing value
    assert list(cols["code"]) == [1, 0]
    assert list(cols["close"]) == [1.5, 3.5]


def test_clean_events_types_and_drops():
    s = pd.DataFrame({"act_symbol": ["A", "A"], "ex_date": ["2020-01-02", "2020-02-03"],
                      "to_factor": [2.0, 0.0], "for_factor": [1.0, 1.0]})
    d = pd.DataFrame({"act_symbol": ["A", "A"], "ex_date": ["2020-03-02", "2020-01-02"],
                      "amount": [0.5, 0.0]})
    splits, divs, counts = b.clean_events(s, d)
    assert list(splits["ratio"]) == [2.0]
    assert list(divs["amount"]) == [0.5]
    assert counts == {"split_rows_dropped": 1, "dividend_rows_dropped": 1}


def test_total_returns_split_dividend_and_ex_date_without_a_row():
    idx = pd.to_datetime(["2020-01-02", "2020-01-03", "2020-01-07"])
    close = pd.Series([100.0, 50.0, 49.0], index=idx)
    split = pd.Series([2.0], index=pd.to_datetime(["2020-01-03"]))
    div = pd.Series([1.0], index=pd.to_datetime(["2020-01-06"]))  # no row that day
    r = ls.total_returns(close, split, div)
    assert np.isnan(r.iloc[0])
    assert r.iloc[1] == pytest.approx(0.0)
    assert r.iloc[2] == pytest.approx(0.0)


@pytest.mark.parametrize("loader", [ls.load_prices, ls.load_splits, ls.load_dividends,
                                    ls.load_symbols])
def test_loaders_refuse_by_default(loader):
    with pytest.raises(PermissionError):
        loader()
    with pytest.raises(PermissionError):
        loader(acknowledge_unapproved="yes")  # only the boolean True counts


def test_load_prices_filters(tmp_path, monkeypatch):
    monkeypatch.setitem(os.environ, "QUANTDESK_EXT", str(tmp_path))
    n = 4
    cols = {"code": np.array([0, 0, 1, 1], dtype=np.int32),
            "day": days("2020-01-02", "2020-01-03", "2020-01-02", "2020-01-03"),
            "open": np.ones(n), "high": np.ones(n), "low": np.ones(n),
            "close": np.array([1.0, 1.1, 2.0, 2.2]), "volume": np.full(n, 5, dtype=np.int64)}
    out = tmp_path / ls.DS / "clean" / "prices.parquet"
    out.parent.mkdir(parents=True)
    b.write_prices(cols, np.array(["AAA", "BBB"]), out)
    got = ls.load_prices(["BBB"], start="2020-01-03", acknowledge_unapproved=True)
    assert list(got["symbol"]) == ["BBB"] and list(got["close"]) == [2.2]
    assert got.index.name == "date"


def test_identity_verdict_separates_other_company_from_other_price_basis():
    idx = pd.bdate_range("2020-01-02", periods=60)
    rng = np.random.default_rng(1)
    a = pd.Series(100 * np.cumprod(1 + rng.normal(0, 0.01, 60)), index=idx)
    other = pd.Series(30 * np.cumprod(1 + rng.normal(0, 0.01, 60)), index=idx)
    assert b.identity_verdict(*b.compare_closes(a, a)) == "same"
    assert b.identity_verdict(*b.compare_closes(a, a / 2)) == "same company, other price basis"
    assert b.identity_verdict(*b.compare_closes(a, other)) == "another company"
    assert b.identity_verdict(*b.compare_closes(a.iloc[:5], a.iloc[:5])) == "not testable"


def test_last_day_offset():
    cal = pd.bdate_range("2020-01-02", periods=40)
    ref = cal[10]
    last, offset, goes_on = b.last_day_offset(cal[:10], ref, cal)
    assert last == cal[9] and offset == 1 and not goes_on
    assert b.last_day_offset(cal, ref, cal)[2] is True
    assert b.last_day_offset(cal[20:], ref, cal) == (None, None, False)


def test_member_names_use_the_database_spelling():
    assert b.dolt_names("BRK-B", "BRK-B") == ["BRK.B"]
    assert b.dolt_names("FB", "META") == ["FB", "META"]


@pytest.mark.skipif(not REAL.exists(), reason="clean tables not built")
def test_real_table_has_a_known_close_and_no_holiday():
    px = ls.load_prices(["AAPL"], start="2018-12-01", end="2018-12-31",
                        acknowledge_unapproved=True)
    assert px.loc["2018-12-03", "close"] == pytest.approx(184.82)
    assert pd.Timestamp("2018-12-05") not in px.index  # exchanges closed that day
