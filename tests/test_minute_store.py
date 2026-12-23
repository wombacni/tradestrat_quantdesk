"""Minute-bar loader and the pure parts of its preparation, on small made-up data."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk import minute_store as ms

_P = Path(__file__).resolve().parent.parent / "scripts" / "data" / "databento_prepare.py"
_spec = importlib.util.spec_from_file_location("databento_prepare", _P)
prep = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(prep)

DAYS = pd.DatetimeIndex(
    ["2024-11-27", "2024-11-29", "2024-12-02"]
)  # the second one closes at 13:00
CAL = prep.make_sessions(DAYS)
SPLITS = pd.DataFrame({"date": [pd.Timestamp("2024-12-02")], "factor": [4.0]})


def bars(rows):
    df = pd.DataFrame(rows, columns=["ts", "close", "volume"])
    df["ts"] = pd.to_datetime(df["ts"])
    return df.assign(open=df["close"], high=df["close"] + 1, low=df["close"] - 1)


@pytest.fixture
def store(tmp_path):
    """One stock with a 4-for-1 split on 2 Dec, no closing cross on 29 Nov; a fund
    that is not listed there."""
    b = tmp_path / "ext" / "databento"
    (b / "bars").mkdir(parents=True)
    raw = bars(
        [
            ("2024-11-27 09:29", 400.0, 5),
            ("2024-11-27 09:30", 400.0, 100),
            ("2024-11-27 15:59", 404.0, 10),
            ("2024-11-27 16:00", 404.0, 900),
            ("2024-11-29 12:59", 408.0, 10),
            ("2024-11-29 13:00", 408.0, 700),
            ("2024-12-02 09:30", 102.0, 400),
            ("2024-12-02 15:59", 103.0, 40),
        ]
    )
    df = prep.add_session(raw, CAL)
    df["split_factor"] = prep.split_factor(df["ts"].dt.normalize(), SPLITS)
    df["segment"] = np.int8(0)
    df.to_parquet(b / "bars" / "AAA.parquet", index=False)
    cr = pd.DataFrame(
        {
            "date": DAYS,
            "ticker": "AAA",
            "open_cross": [400.0, 405.0, 102.0],
            "open_size": [80.0, 60.0, 300.0],
            "close_cross": [404.5, np.nan, 103.0],
            "close_size": [800.0, np.nan, 900.0],
            "official": True,
            "split_factor": [4.0, 4.0, 1.0],
            "segment": 0,
        }
    )
    fund = cr.assign(ticker="QQQ", official=False, split_factor=1.0)
    pd.concat([cr, fund]).to_parquet(b / "crosses.parquet", index=False)
    CAL.to_parquet(b / "sessions.parquet", index=False)
    return tmp_path


def test_split_adjusts_price_down_and_volume_up(store):
    adj, raw = ms.read_bars("AAA", store=store), ms.read_bars("AAA", adjusted=False, store=store)
    assert raw["close"].tolist() == [400, 404, 408, 102, 103]
    assert adj["close"].tolist() == [100, 101, 102, 102, 103]  # no jump over the split
    assert adj["volume"].tolist() == [400, 40, 40, 400, 40]  # the opening volume is comparable
    np.testing.assert_allclose(adj["close"] * adj["volume"], raw["close"] * raw["volume"])
    np.testing.assert_allclose(adj["high"] * adj["split_factor"], raw["high"])


def test_regular_session_and_early_close(store):
    cal = ms.sessions(store=store)
    assert cal["early_close"].tolist() == [False, True, False]
    assert cal.loc["2024-11-29", "close"] == pd.Timestamp("2024-11-29 13:00")
    assert cal["minutes"].tolist() == [390, 210, 390]
    reg = ms.read_bars("AAA", store=store)
    assert pd.Timestamp("2024-11-29 12:59") in reg.index
    assert (
        pd.Timestamp("2024-11-29 13:00") not in reg.index
        and pd.Timestamp("2024-11-27 16:00") not in reg.index
    )
    assert ms.read_bars("AAA", session="pre", store=store).index.tolist() == [
        pd.Timestamp("2024-11-27 09:29")
    ]
    assert len(ms.read_bars("AAA", session="all", store=store)) == 8
    with pytest.raises(ValueError, match="session"):
        ms.read_bars("AAA", session="day", store=store)


def test_dates_are_inclusive(store):
    d = ms.read_bars("AAA", "2024-11-29", "2024-11-29", store=store)
    assert d.index.tolist() == [pd.Timestamp("2024-11-29 12:59")]
    assert ms.read_crosses("AAA", "2024-11-29", "2024-12-02", store=store)["date"].tolist() == list(
        DAYS[1:]
    )


def test_missing_cross_is_nan_and_not_filled(store):
    p = ms.cross_panel("close_cross", ["AAA"], store=store)["AAA"]
    assert p.index.tolist() == list(DAYS)
    assert p.iloc[0] == 404.5 / 4 and np.isnan(p.iloc[1]) and p.iloc[2] == 103
    assert ms.cross_panel("open_size", ["AAA"], store=store)["AAA"].tolist() == [320, 240, 300]


def test_auction_away_from_the_listing_exchange(store):
    assert ms.read_crosses("QQQ", store=store)["open_cross"].isna().all()
    assert ms.read_crosses("QQQ", official_only=False, store=store)["open_cross"].notna().all()


def test_clear_error_without_data(tmp_path, store):
    empty = tmp_path / "empty"
    assert not ms.available(empty) and ms.available(store)
    for f in (
        lambda: ms.read_bars("AAA", store=empty),
        lambda: ms.read_crosses(store=empty),
        lambda: ms.sessions(store=empty),
        lambda: ms.coverage(store=empty),
    ):
        with pytest.raises(ms.MinuteDataMissing, match="databento_prepare.py"):
            f()
    with pytest.raises(KeyError, match="ZZZ"):
        ms.read_bars("ZZZ", store=store)


# ------------------------------------------------------------------------------------ preparation
def test_ticker_join_takes_each_symbol_on_its_own_dates():
    old = bars(
        [("2022-06-08 15:59", 196.0, 1), ("2022-06-09 09:30", 25.0, 1)]
    )  # FB, then another fund
    new = bars([("2022-06-08 15:59", 11.0, 1), ("2022-06-09 09:30", 194.0, 1)])  # a fund, then Meta
    j = prep.join_series([(old, None, "2022-06-09"), (new, "2022-06-09", None)])
    assert j["close"].tolist() == [196.0, 194.0]
    names = [(s[0], s[1], s[2]) for s in prep.SERIES["GEN"]]
    assert all(a[2] == b[1] for a, b in zip(names, names[1:], strict=False))  # no gap, no overlap


def test_cut_span_is_absent():
    d = bars(
        [("2024-11-27 10:00", 1.0, 1), ("2024-11-29 10:00", 2.0, 1), ("2024-12-02 10:00", 3.0, 1)]
    )
    assert prep.join_series([(d, None, None)], ("2024-11-29", "2024-12-02"))["close"].tolist() == [
        2.0
    ]


def test_steps_tell_splits_from_distributions():
    idx = pd.bdate_range("2024-01-01", periods=5)
    raw = pd.Series([400.0, 100.0, 99.0, 70.0, 70.0], idx)
    adj = raw / np.array(
        [4 * 1.402 * 1.01, 1.402 * 1.01, 1.402, 1.0, 1.0]
    )  # split, dividend, spin-off
    st = prep.find_steps(adj, raw)
    assert st["kind"].tolist() == ["split", "distribution"]
    assert st["factor"].tolist() == pytest.approx([4.0, 1.402])
    day = pd.DataFrame({"first": raw, "last": raw})
    st["expected"] = np.nan
    assert prep.check_steps(day, st)["status"].tolist() == ["ok", "ok"]
    flat = prep.check_steps(day * 0 + 5, st)  # the raw prices show no step
    assert flat["status"].tolist()[0] == "MISMATCH"


def test_pick_crosses_ignores_other_auctions_and_empty_ones():
    s = pd.DataFrame(
        {
            "ts": pd.to_datetime(
                ["2024-11-27 04:00", "2024-11-27 09:30", "2024-11-27 16:00", "2024-11-29 09:30"]
            ),
            "price": [1.0, 400.0, np.nan, 405.0],
            "quantity": [10, 80, 0, 60],
            "stat_type": [16, 1, 11, 1],
        }
    )
    c = prep.pick_crosses(s, CAL)
    assert c["open_cross"].tolist() == [400.0, 405.0] and c["close_cross"].isna().all()


def test_new_york_time_over_the_clock_change():
    ts = pd.Series(pd.to_datetime(["2024-07-01 13:30", "2024-12-02 14:30"], utc=True))
    assert prep.to_new_york(ts).dt.strftime("%H:%M").tolist() == ["09:30", "09:30"]
