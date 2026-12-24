"""Single-day price corrections applied by the store readers (synthetic data, no network)."""
import logging

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import store

SHIPPED = store.PRICE_CORRECTIONS_PATH
DAYS = pd.bdate_range("2024-01-01", periods=10)
FIELDS = ("open", "high", "low", "close", "volume", "close_raw")


def _daily(close):
    c = np.asarray(close, dtype="float64")
    return pd.DataFrame({"open": c * 0.99, "high": c * 1.02, "low": c * 0.98, "close": c,
                         "volume": 1000.0, "close_raw": c * 2.0}, index=DAYS[:len(c)])


CLOSE = [10, 11, 12, 6, 6.3, 6.4, 6.5, 13, 6.6, 6.7]


@pytest.fixture
def setup(tmp_path, monkeypatch):
    """A tiny store with tickers AAA / BBB and a corrections file written by each test."""
    store.write_daily("AAA", _daily(CLOSE), tmp_path)
    store.write_daily("BBB", _daily(CLOSE), tmp_path)

    def use(*entries):
        p = tmp_path / f"corr{len(list(tmp_path.glob('corr*')))}.yaml"
        p.write_text(yaml.safe_dump({"corrections": [
            {"ticker": "AAA", "evidence": "test", "source": "test", **e} for e in entries]}))
        monkeypatch.setattr(store, "PRICE_CORRECTIONS_PATH", p)
        return tmp_path
    return use


def _d(i):
    return DAYS[i].strftime("%Y-%m-%d")


def _check(root, expected):
    """Corrected returns equal ``expected`` {position: value}; all else as stored."""
    raw = store.read_daily_one("AAA", root, corrected=False)
    got = store.read_daily_one("AAA", root)
    r0, r1 = raw["close"].pct_change(), got["close"].pct_change()
    for i, x in expected.items():
        assert r1.iloc[i] == pytest.approx(x, abs=1e-12)
    other = [i for i in range(1, len(got)) if i not in expected]
    np.testing.assert_allclose(r1.iloc[other], r0.iloc[other], rtol=0, atol=1e-12)
    pd.testing.assert_frame_equal(got[["volume", "close_raw"]], raw[["volume", "close_raw"]])
    # the bar keeps its shape: one factor for open, high, low and close of a day
    for c in ("open", "high", "low"):
        np.testing.assert_allclose(got[c] / got["close"], raw[c] / raw["close"], rtol=1e-12)
    assert got["close"].iloc[-1] == raw["close"].iloc[-1]
    return got


def test_set_return_and_neutral(setup):
    root = setup({"date": _d(3), "action": "set_return", "value": 0.025})
    _check(root, {3: 0.025})
    root = setup({"date": _d(3), "action": "neutral"})
    _check(root, {3: 0.0})


def test_uncorrected_is_the_identity(setup, tmp_path):
    root = setup({"date": _d(3), "action": "set_return", "value": 0.025})
    stored = pd.read_parquet(store.daily_path("AAA", root)).astype("float64")
    got = store.read_daily_one("AAA", root, corrected=False)
    np.testing.assert_array_equal(got[list(stored.columns)].to_numpy(), stored.to_numpy())
    wide = store.read_daily(["AAA"], fields=FIELDS, store=root, corrected=False)
    for f in FIELDS:
        np.testing.assert_array_equal(wide[f]["AAA"].to_numpy(), stored[f].to_numpy())
    # reading corrected data never changes the file
    store.read_daily_one("AAA", root)
    pd.testing.assert_frame_equal(
        pd.read_parquet(store.daily_path("AAA", root)).astype("float64"), stored)


def test_entries_compose_in_any_order(setup):
    a = {"date": _d(3), "action": "set_return", "value": 0.025}
    b = {"date": _d(7), "action": "neutral"}
    c = {"date": _d(8), "action": "set_return", "value": 6.6 / 6.5 - 1}   # the two-day move
    got = _check(setup(a, b, c), {3: 0.025, 7: 0.0, 8: 6.6 / 6.5 - 1})
    # a one-day bad print: only the level of the bad day changes
    np.testing.assert_allclose(got["close"].iloc[[6, 8, 9]], [6.5, 6.6, 6.7], rtol=1e-7)
    assert got["close"].iloc[7] == pytest.approx(6.5, rel=1e-7)
    again = store.read_daily_one("AAA", setup(c, b, a))
    pd.testing.assert_frame_equal(again, got)


def test_wide_reader_matches_single_reader_for_any_fields_and_start(setup):
    root = setup({"date": _d(3), "action": "set_return", "value": 0.025})
    one = store.read_daily_one("AAA", root)
    for fields in (FIELDS, ("open",), ("low", "volume"), ("close",)):
        for start in (None, _d(2), _d(3), _d(5)):
            wide = store.read_daily(["AAA", "BBB"], start=start, fields=fields, store=root)
            for f in fields:
                want = one[f] if start is None else one.loc[start:, f]
                np.testing.assert_allclose(wide[f]["AAA"], want, rtol=1e-12)
    # a ticker without an entry is returned as stored
    both = store.read_daily(["BBB"], fields=FIELDS, store=root)
    raw = store.read_daily_one("BBB", root, corrected=False)
    for f in FIELDS:
        np.testing.assert_array_equal(both[f]["BBB"].to_numpy(), raw[f].to_numpy())


def test_set_value_and_drop_row(setup):
    root = setup({"date": _d(4), "action": "set_value", "value": 17.76, "low": 17.27},
                 {"date": _d(9), "action": "drop_row"})
    raw = store.read_daily_one("AAA", root, corrected=False)
    got = store.read_daily_one("AAA", root)
    assert list(got.index) == list(raw.index[:-1])
    row = got.iloc[4]
    assert (row["close"], row["close_raw"], row["low"]) == (17.76, 17.76, 17.27)
    assert row["open"] == raw["open"].iloc[4]
    pd.testing.assert_frame_equal(got.drop(got.index[4]), raw.iloc[:-1].drop(raw.index[4]))
    wide = store.read_daily(["AAA"], store=root)["close"]["AAA"]
    np.testing.assert_array_equal(wide.to_numpy(), got["close"].to_numpy())


def test_missing_dates_are_skipped_with_a_warning(setup, caplog):
    root = setup({"date": "2001-02-05", "action": "neutral"},
                 {"date": _d(0), "action": "set_return", "value": 0.5},
                 {"date": "2001-02-05", "action": "drop_row"})
    with caplog.at_level(logging.WARNING, logger=store.log.name):
        got = store.read_daily_one("AAA", root)
    pd.testing.assert_frame_equal(got, store.read_daily_one("AAA", root, corrected=False))
    assert "has no row on 2001-02-05" in caplog.text and "no row before" in caplog.text


def test_trading_days_are_the_spy_sessions(tmp_path):
    with pytest.raises(FileNotFoundError):
        store.trading_days(store=tmp_path)
    store.write_daily("SPY", _daily(CLOSE), tmp_path)
    assert list(store.trading_days(store=tmp_path)) == list(DAYS)
    assert list(store.trading_days(_d(2), _d(4), store=tmp_path)) == list(DAYS[2:5])


def test_shipped_file_loads_and_every_entry_has_evidence_and_source():
    cfg = yaml.safe_load(SHIPPED.read_text())["corrections"]
    loaded = store.load_price_corrections(SHIPPED)
    assert sum(len(v) for v in loaded.values()) == len(cfg) >= 15
    for e in cfg:
        assert e["evidence"].split(":")[0] in ("verified", "neutral", "inferred"), e
        assert e["source"].strip(), e
    keys = [(e["ticker"], e["date"]) for e in cfg]
    assert len(set(keys)) == len(keys)
    assert {"DHR", "XRX", "EXPE", "VTR", "JCI", "CPER", "WBD", "^VIX"} <= set(loaded)


def test_another_securitys_rows_and_a_wrong_traded_price_are_corrected(tmp_path):
    df = _daily(CLOSE)
    d = df.index
    fix = [{"action": "scale_raw", "date": d[4], "since": d[2], "value": 0.5}]
    out = store.apply_price_corrections(df, fix, "X")
    np.testing.assert_allclose(out["close_raw"] / df["close_raw"],
                               [0.5 if 2 <= i < 4 else 1.0 for i in range(len(d))])
    pd.testing.assert_frame_equal(out.drop(columns="close_raw"), df.drop(columns="close_raw"))
    # `date` need not be a trading day of the file
    late = d[2] - pd.Timedelta(hours=1)
    assert list(store.apply_price_corrections(
        df, [{"action": "drop_before", "date": late}], "X").index) == list(d[2:])
    assert "SW" in store.load_price_corrections() and "MTCH" in store.load_price_corrections()
