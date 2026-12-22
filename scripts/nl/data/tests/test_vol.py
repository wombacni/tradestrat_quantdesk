"""Offline tests of the volatility parsers and roll logic; store tests skip when data is absent."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import build_vol as b  # noqa: E402
import loaders_vol as lv  # noqa: E402
from common import dataset_dir  # noqa: E402

HEADER = "Trade Date,Futures,Open,High,Low,Close,Settle,Change,Total Volume,EFP,Open Interest"


def test_parse_skips_disclaimer_footer_and_reads_both_date_formats():
    text = ("CFE data is compiled for convenience, no responsibility.\n" + HEADER + ",\n"
            "3/23/2007,J (Apr 07),137.0,139.0,136.0,138.0,138.5,1,10,0,20,\n"
            "2007-03-26,J (Apr 07),0,0,0,0,13.90,0.05,0,0,20,\n"
            "* footer text\n\n")
    d = b.parse_contract_csv(text)
    assert list(d.trade_date) == [pd.Timestamp("2007-03-23"), pd.Timestamp("2007-03-26")]
    assert d.settle.tolist() == [138.5, 13.9]


def test_clean_rescales_before_multiplier_change_and_blanks_zeros():
    text = HEADER + ("\n3/23/2007,J,137,139,136,138,138.5,1,10,0,20"
                     "\n3/26/2007,J,0,14.0,13.0,0,13.90,0.05,0,0,20"
                     "\n3/27/2007,J,0,0,0,0,0,0,0,0,20")
    d = b.clean_prices(b.parse_contract_csv(text))
    assert d.settle.iloc[0] == pytest.approx(13.85) and d.rescaled.tolist() == [True, False, False]
    assert np.isnan(d.open.iloc[1]) and np.isnan(d.high.iloc[1])  # no volume: quotes dropped
    assert d.settle.iloc[1] == 13.90 and np.isnan(d.settle.iloc[2])


def test_rule_expiry_normal_and_holiday():
    none = lambda x: False  # noqa: E731
    assert b.rule_expiry(2026, 12, none) == pd.Timestamp("2026-12-16")
    good_friday = pd.Timestamp("2014-04-18")
    assert b.rule_expiry(2014, 3, lambda x: x == good_friday) == pd.Timestamp("2014-03-18")


def test_parse_index_one_and_four_columns(tmp_path):
    one = tmp_path / "PUT_History.csv"
    one.write_text("DATE,PUT\n01/03/2007,100.5\n")
    four = tmp_path / "VIX_History.csv"
    four.write_text("DATE,OPEN,HIGH,LOW,CLOSE\n01/03/2007,1,3,0.5,2\n")
    a, c = b.parse_index_csv(one), b.parse_index_csv(four)
    assert a.close.iloc[0] == 100.5 and np.isnan(a.open.iloc[0])
    assert c.close.iloc[0] == 2 and c.high.iloc[0] == 3


def test_yahoo_total_return_adds_dividend(tmp_path):
    f = tmp_path / "X.csv"
    f.write_text("Date,Open,High,Low,Close,Adj Close,Volume,Dividends,Stock Splits\n"
                 "2020-01-02 00:00:00-05:00,10,10,10,10,9,1,0,0\n"
                 "2020-01-03 00:00:00-05:00,9,9,9,9,9,1,1,0\n")
    d = b.parse_yahoo_csv(f)
    assert d.ret.iloc[1] == pytest.approx(0.0)


def _toy():
    days = pd.bdate_range("2021-01-04", "2021-06-30")
    exp = pd.DatetimeIndex(["2021-01-20", "2021-02-17", "2021-03-17", "2021-04-21",
                            "2021-05-19", "2021-06-16"])
    return days, exp


def test_roll_weights_full_at_period_start_and_zero_at_end():
    days, exp = _toy()
    w = lv.roll_weights(days, exp)
    start = pd.Timestamp("2021-01-19")  # day before the January settlement
    assert w.loc[start, "w1"] == 1.0 and w.loc[start, "e1"] == exp[1]
    before_end = pd.Timestamp("2021-02-15")  # one day of the period left (Feb 16)
    assert w.loc[before_end, "w1"] == pytest.approx(1 / lv.trading_days_between(days, exp[0],
                                                                                exp[1]))
    assert np.allclose(w.w1 + w.w2, 1.0) and ((w.w1 >= 0) & (w.w1 <= 1)).all()
    assert (w.e1 > w.index).all() and (w.e2 > w.e1).all()


def test_mid_term_weights_hold_middle_contracts_fully():
    days, exp = _toy()
    w = lv.roll_weights(days, exp, first=1, last=3)
    assert (w.w2 == 1.0).all()


def test_returns_use_same_contract_and_no_later_data():
    days, exp = _toy()
    rng = np.random.default_rng(0)
    prices = pd.DataFrame(20 + rng.random((len(days), len(exp))), index=days, columns=exp)
    w = lv.roll_weights(days, exp)
    r = lv.weighted_returns(prices, w, 1, 2)
    t, t1 = days[30], days[31]
    rec = w.loc[t]
    want = ((rec.w1 * prices.loc[t1, rec.e1] + rec.w2 * prices.loc[t1, rec.e2])
            / (rec.w1 * prices.loc[t, rec.e1] + rec.w2 * prices.loc[t, rec.e2]) - 1)
    assert r[t1] == pytest.approx(want)
    later = prices.copy()
    later.iloc[32:] = 999.0  # changing the future must not change the past
    assert lv.weighted_returns(later, w, 1, 2)[t1] == pytest.approx(want)


def test_flat_curve_gives_zero_return_even_when_levels_differ():
    days, exp = _toy()
    prices = pd.DataFrame({e: 15.0 + i for i, e in enumerate(exp)}, index=days)
    r = lv.weighted_returns(prices, lv.roll_weights(days, exp), 1, 2).dropna()
    assert np.allclose(r, 0.0)  # rolling between contracts creates no return


def test_held_expiry_roll_days():
    days, exp = _toy()
    h0, h1 = lv.held_expiry(days, exp, 0), lv.held_expiry(days, exp, 1)
    eve = pd.Timestamp("2021-02-16")
    assert h0[eve] == exp[1] and h1[eve] == exp[2]
    h5 = lv.held_expiry(days, exp, 5)  # 6 days left on Feb 9, 5 on Feb 10
    assert h5[pd.Timestamp("2021-02-09")] == exp[1] and h5[pd.Timestamp("2021-02-10")] == exp[2]
    assert lv.held_expiry(days, exp, 1, rank=2)[eve] == exp[3]


# --------------------------------------------------------------------------- real store
needs_store = pytest.mark.skipif(
    not (dataset_dir("cboe_vix_futures") / "clean" / "contracts.parquet").exists(),
    reason="external store absent")


@needs_store
def test_store_front_month_and_rescale():
    w = lv.vx_monthly_wide(2)
    assert not w.index.duplicated().any()
    assert (w.expiry_1 > w.index).all() and (w.expiry_2 > w.expiry_1).all()
    assert w.settle_1.max() < 100  # nothing left in the x10 units
    d = lv.vx_contracts()
    assert (d.settle.dropna() > 0).all()
    assert not d.reset_index().duplicated(["trade_date", "expiry", "weekly"]).any()


@needs_store
def test_store_record_vix_close():
    v = lv.load_index("VIX")
    assert v.close.idxmax() == pd.Timestamp("2020-03-16") and v.close.max() == 82.69
    assert lv.load_index("VIX", lag=1).close.loc["2020-03-17"] == 82.69
