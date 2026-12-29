"""Tests of the tables of 2025 on: the lock, stamps in microseconds, the rule for jumps. Made-up raw
files only. That October to December 2024 come out as stored is shown by ``v2_raw.py --prove``."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "week_rank")]
import v2_madeup as made  # noqa: E402
import v2_raw as raw  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_madeup as mu  # noqa: E402
import wr_settings as st  # noqa: E402

LIMIT = pd.Timestamp("2025-02-01")
JAN = pd.Timestamp("2025-01-01")


@pytest.fixture(scope="module")
def store(tmp_path_factory):
    before = os.environ.get("QUANTDESK_STORE")
    where = tmp_path_factory.mktemp("raw") / "store"
    mu.write(where, seed=2)
    made.write()
    yield where
    os.environ["QUANTDESK_STORE"] = before or ""


@pytest.fixture(scope="module")
def got(store):
    """The tables of January 2025, under a read that is entered for the test alone; every raw file
    that is opened is written down."""
    opened, read, ask = [], Path.read_bytes, v2.require_read
    names = {"spot": ["BTCUSDT/BTC/0", "S02USDT/S02/0", "S03USDT/S03/0", "S03USDT/S03/1",
                      "S05USDT/S05/1", "NEWUSDT/NEW/0"]}
    # (the parent's store has a second contract of coin 3 under the name S03USDT/S03/1)
    names["um"], kept = [x.replace("S03/1", "S03/2") for x in names["spot"]], []
    Path.read_bytes = lambda p: opened.append(p.name) or read(p)
    v2.require_read = lambda: {}
    try:
        with np.errstate(all="ignore"):
            t = raw.cut(JAN, LIMIT, 1, lambda _: names, lambda _: None, lambda new: kept.append(
                vt.holes_and_jumps(new, v2.config(), lambda _: None)))
    finally:
        Path.read_bytes, v2.require_read = read, ask
    return t, [x for x in opened if x.endswith(".zip")], kept[0][1]


def test_no_span_beyond_2024_without_the_entered_read(store):
    raw.Span(pd.Timestamp("2024-10-01"), JAN)
    for limit in ("2025-01-02", "2026-12-01"):
        with pytest.raises(st.NotFrozen):
            raw.Span(pd.Timestamp("2024-10-01"), pd.Timestamp(limit))


def test_a_file_at_or_after_the_limit_is_never_touched(store, monkeypatch):
    seen = []
    for name in ("read_bytes", "exists", "stat", "open"):
        old = getattr(Path, name)

        def spy(self, *a, _old=old, **k):
            if self.suffix == ".zip":
                seen.append(self.name)
            return _old(self, *a, **k)
        monkeypatch.setattr(Path, name, spy)
    with np.errstate(all="ignore"):
        raw.cut("2024-12-20", JAN, 1, lambda _: dict.fromkeys(
            ("spot", "um"), ["BTCUSDT/BTC/0"]), say=lambda _: None)
    assert seen and all(raw.tables.file_day(x) < JAN for x in seen)
    span = raw.Span(pd.Timestamp("2024-12-20"), JAN)
    n = len(seen)
    for key in ("BTCUSDT-1h-2025-01.zip", "BTCUSDT-metrics-2025-01-01.zip", "BTCUSDT-1h.zip"):
        with pytest.raises(raw.LockedDates):
            span.bytes(f"data/x/{key}")
    assert len(seen) == n


def test_of_the_later_months_only_those_before_the_limit_are_opened(got):
    days = {raw.tables.file_day(x) for x in got[1]}
    assert max(days) == pd.Timestamp("2025-01-31") and JAN in days


def test_stamps_in_microseconds_give_the_same_bars(got):
    t = got[0]
    want = made.klines("BTCUSDT", 60)["close"].loc["2025-01-01 01:00":LIMIT].to_numpy()
    assert len(want) == 744
    for market in ("spot", "um"):                             # micro- and milliseconds
        i = int(t[market].rows(["BTCUSDT/BTC/0"])[0])
        np.testing.assert_allclose(t[market].data["close"][i], want, rtol=1e-6)
        assert (t[market].data["trades"][i] == 12 * made.TRADES).all()
        np.testing.assert_allclose(t[market].data["hs"][i], 5e-4, rtol=1e-3)
    five = made.klines("BTCUSDT", 5).loc["2025-01-01 00:05":LIMIT, "quote_volume"].to_numpy()
    i = int(t["spot"].rows(["BTCUSDT/BTC/0"])[0])
    np.testing.assert_allclose(t["spot"].data["first5_quote"][i],
                               five.reshape(-1, 12)[:, ::3].sum(axis=1), rtol=1e-5)
    assert not t["spot"].data["still"].any()


def test_the_rule_for_jumps_alone_decides(got):
    back = made.JUMP + pd.Timedelta(hours=1)
    grid = pd.date_range("2025-01-01 01:00", LIMIT, freq="h")
    at = grid.get_loc(back)
    for market in ("spot", "um"):
        t = got[0][market]
        on = t.data["trades"] > 0
        row = {n: i for i, n in enumerate(t.coins["coin"])}
        # without a pause: a move, the same coin goes on
        i = row["S02USDT/S02/0"]
        assert on[i].all() and "S02USDT/S02/1" not in row
        assert t.data["open"][i, at] / t.data["close"][i, at - 1] > 4.5
        # after a pause of three hours: the old coin ends, a new one starts on that hour
        a, b = row["S03USDT/S03/0"], row[f"S03USDT/S03/{1 if market == 'spot' else 2}"]
        assert on[a, : at - 3].all() and not on[a, at - 3:].any()
        assert on[b, at:].all() and not on[b, :at].any()
        assert np.isnan(t.data["close"][b, :at]).all()
        # a pause without a jump changes nothing
        assert on[row["S04USDT/S04/0"], at:].all() and "S04USDT/S04/1" not in row
        # what died in 2022 comes back as another piece, a new listing as the first
        assert on[row["S05USDT/S05/1"]].sum() == 27 * 24 and not on[row["S05USDT/S05/0"]].any()
        assert on[row["NEWUSDT/NEW/0"]].sum() == 22 * 24
        assert not t.coins["asset"].str.contains("BTCDOM").any()
        # (the made-up store ends 2024 at other prices than the made-up files begin 2025 with)
        own = [j for j in got[2] if j["market"] == market]
        jumps = [j for j in own if j["back"] != "2025-01-01 01:00:00"]
        assert sorted((j["symbol"], j["new_coin"]) for j in jumps) == [
            ("S02USDT", False), ("S03USDT", True)]
        assert all(4 < j["ratio"] < 6 and j["back"] == str(back) for j in jumps)
        assert not any(j["new_coin"] for j in own if j not in jumps)


def table_of(on, price, before=True):
    """One perpetual of a new span of 200 hours; stored to 2024, it traded in the last hour at 1."""
    span = raw.Span(pd.Timestamp("2024-06-01"), pd.Timestamp("2024-06-01") + pd.Timedelta(days=10))
    coins = raw.wi.coins("um").iloc[[0]].reset_index(drop=True)
    x = np.where(on, price, np.nan).astype(np.float32)[None]
    data = {k: x.copy() for k in raw.PRICES} | {k: np.where(on, 9.0, 0.0).astype(np.float32)[None]
                                                for k in ("quote", "buy", "trades", "funding")}
    return raw.Tables(span, "um", coins, data)


@pytest.mark.parametrize("hours, ratio, listed, new", [
    (0, 9.0, 1, 0), (1, 9.0, 1, 1), (1, 3.0, 0, 0), (1, 1 / 3.01, 1, 1), (1, 0.34, 0, 0),
    (0, 0.1, 1, 0), (30, 3.01, 1, 1)])
def test_a_pause_is_one_whole_hour_and_a_jump_more_than_three_times(store, hours, ratio, listed,
                                                                    new):
    on, price = np.ones(240, dtype=bool), np.full(240, 10.0)
    on[100:100 + hours] = False
    price[100 + hours:] = 10.0 * ratio
    t = table_of(on, price)
    jumps = [j for j in vt.jumps_of(t, t.data, 3, 1) if j["hour"] > 0]       # not the seam
    assert (len(jumps), sum(j["new_coin"] for j in jumps)) == (listed, new)
    vt.split(t, jumps)
    assert len(t.coins) == 1 + new
    if new:
        assert (t.data["trades"][1] > 0).tolist() == [False] * (100 + hours) + [True] * (
            140 - hours)
        assert not (t.data["trades"][0, 100:] > 0).any()
        assert t.coins["coin"][1].endswith("/1") and jumps[0]["into_row"] == 1


def test_two_jumps_of_one_coin_make_three(store):
    on, price = np.ones(240, dtype=bool), np.full(240, 10.0)
    on[[50, 150]] = False
    price[51:], price[151:] = 100.0, 1.0
    t = table_of(on, price)
    jumps = [j for j in vt.jumps_of(t, t.data, 3, 1) if j["hour"] > 0]
    vt.split(t, jumps)
    assert [(j["row"], j["into_row"]) for j in jumps] == [(0, 1), (1, 2)]
    assert [(x > 0).sum() for x in t.data["trades"]] == [50, 99, 89]


def test_a_hole_needs_twenty_contracts_that_come_back_and_spot_that_trades(store):
    """Hour 30: 21 contracts are silent; hour 60: 19; hour 90: 21, of which spot trades in 19."""
    n, hours = 24, 240
    span = raw.Span(pd.Timestamp("2024-06-01"), pd.Timestamp("2024-06-11"))
    new = {}
    for m in ("spot", "um"):
        c = raw.wi.coins(m)
        on = np.zeros((len(c), hours), dtype=bool)
        on[:n] = True
        if m == "um":
            on[:21, 30] = on[:19, 60] = on[:21, 90] = False
            on[23, 100:] = False                              # ends for good: no hole
        else:
            on[:2, 90] = False
        x = np.where(on, 10.0 if m == "spot" else 20.0, np.nan).astype(np.float32)
        new[m] = raw.Tables(span, m, c, {k: x.copy() for k in raw.PRICES} | {
            "trades": on.astype(np.float32)})
    holes = vt.find_holes(new, 20)
    assert holes["hour"].unique().tolist() == [30] and len(holes) == 21
    assert np.allclose(holes["ratio"], 2.0)
    um = vt.fill(new["um"].data, new["spot"].data, holes)
    assert (um["close"][:21, 30] == 20.0).all() and (um["trades"][:21, 30] == 1).all()
    assert np.isnan(new["um"].data["close"][:21, 30]).all()   # the tables themselves stay as cut
    assert not (um["trades"][:19, 60] > 0).any()


def test_funding_and_positioning(got):
    t = got[0]["um"]
    row = {n: i for i, n in enumerate(t.coins["coin"])}
    stamps = pd.date_range("2025-01-01 01:00", LIMIT, freq="h").hour % 8 == 0
    rate = t.data["funding"]
    # the stamp of 1 February belongs to a file that is not opened
    want = np.where(stamps, 1e-4, 0.0)
    want[-1] = 0.0
    np.testing.assert_allclose(rate[row["BTCUSDT/BTC/0"]], want, atol=1e-9)
    assert (rate[row["NEWUSDT/NEW/0"]][: 9 * 24] == 0).all()
    # five minutes after its stamp a value counts: at 01:00 the one of 00:55
    assert t.data["oi"][row["BTCUSDT/BTC/0"], 0] == 1000 + 11
