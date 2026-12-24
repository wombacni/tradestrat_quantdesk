"""What may enter the store: impossible rows are set aside, another company's prices are refused,
running sessions are never stored as daily closes, real extremes only get a note."""
import numpy as np
import pandas as pd
import pytest

from quantdesk import fetch, store
from quantdesk import write_gate as gate
from quantdesk.providers import DAILY

DAYS = pd.bdate_range("2026-10-01", periods=40)


def frame(days=DAYS, seed=0, level=100.0):
    c = level * np.exp(np.cumsum(np.random.default_rng(seed).normal(0, 0.01, len(days))))
    return pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c,
                         "volume": 1e6, "close_raw": c}, index=days)


@pytest.mark.parametrize("change, reason", [
    ({"close": -3.0}, "bad_price"), ({"close": np.inf}, "bad_price"), ({"open": 0.0}, "bad_price"),
    ({"high": 50.0}, "bad_range"), ({"close": 9999.0}, "bad_range"), ({"volume": -1.0},
                                                                      "bad_volume")])
def test_a_row_with_a_hard_fault_is_set_aside_and_the_stored_day_survives(tmp_path, change, reason):
    good = frame()
    store.write_daily("AAA", good, tmp_path)
    before = store.read_daily_one("AAA", tmp_path)
    bad = good.iloc[-10:].copy()
    for c, v in change.items():
        bad.iloc[4, bad.columns.get_loc(c)] = v
    store.write_daily("AAA", bad, tmp_path)
    store.write_daily("AAA", bad, tmp_path)                       # the same fault comes back
    pd.testing.assert_frame_equal(store.read_daily_one("AAA", tmp_path), before, rtol=1e-6)
    q = gate.quarantine(tmp_path)
    assert q[["ticker", "reason", "rows"]].values.tolist() == [["AAA", reason, 1]]
    assert q["first"].iloc[0] == bad.index[4]


def test_a_future_day_and_two_closes_for_one_day_are_refused(tmp_path):
    f = frame(pd.bdate_range("2026-10-01", periods=5))
    twice = f.iloc[[2]].assign(close=f["close"].iloc[2] * 1.005)
    ahead = f.iloc[[4]].set_axis([pd.Timestamp("2099-01-02")])
    got = store.write_daily("AAA", pd.concat([f, twice, ahead]), tmp_path)
    assert list(got.index) == list(f.index.delete(2))
    assert set(gate.quarantine(tmp_path)["reason"]) == {"two_values", "future_date"}
    same = pd.concat([f, f.iloc[[2]]])                            # a plain repeat is no fault
    assert len(store.write_daily("BBB", same, tmp_path)) == 5


def test_nothing_is_written_when_every_row_is_refused(tmp_path):
    with pytest.raises(gate.RefusedWrite, match="bad_price"):
        store.write_daily("AAA", frame() * -1, tmp_path)
    assert store.list_daily(tmp_path) == []


def test_another_company_under_the_symbol_is_refused_not_rescaled(tmp_path):
    old = frame(level=50.0, seed=1)
    store.write_daily("SW", old, tmp_path)
    new = frame(DAYS[-10:].append(pd.bdate_range(DAYS[-1], periods=6)[1:]), seed=2, level=5.0)
    with pytest.raises(gate.RefusedWrite, match="not the stored company"):
        store.write_daily("SW", new, tmp_path)
    assert store.read_daily_one("SW", tmp_path)["close"].iloc[0] == pytest.approx(
        old["close"].iloc[0], rel=1e-6)
    late = frame(pd.bdate_range("2027-03-01", periods=30)).set_axis(
        pd.bdate_range(DAYS[-1] + pd.Timedelta(days=40), periods=30))
    c = gate.check_daily("SW", late, old, now=pd.Timestamp("2027-12-01"))
    assert "days after the stored file ends" in c.other_company
    # an explicit yes replaces the file and keeps the old one
    store.write_daily("SW", new, tmp_path, accept_new_company=True)
    assert len(store.read_daily_one("SW", tmp_path)) == len(new)
    kept = list((tmp_path / "meta" / "replaced").glob("SW-*.parquet"))
    assert len(kept) == 1 and len(pd.read_parquet(kept[0])) == len(old)


@pytest.mark.parametrize("kind", ["dividend", "split", "both"])
def test_dividends_and_splits_are_the_same_company(tmp_path, kind):
    old = frame()
    store.write_daily("AAA", old, tmp_path)
    new = old.iloc[-12:].copy()
    k = {"dividend": 0.97, "split": 0.05, "both": 0.05 * 0.97}[kind]
    new[["open", "high", "low", "close"]] *= k
    # the provider's traded price may lag behind a split: the returns still agree
    if kind == "both":
        new["close_raw"] *= 0.05
    got = store.write_daily("AAA", new, tmp_path)
    assert got["close"].iloc[0] == pytest.approx(old["close"].iloc[0] * k, rel=1e-6)
    assert not (tmp_path / "meta" / "flags.csv").exists()


def test_real_extremes_are_stored_and_noted(tmp_path):
    f = frame()
    store.write_daily("GME", f.iloc[:30], tmp_path)
    g = f.iloc[20:].copy()
    g.iloc[12:, :4] *= 2.3                                        # one day of +130%
    g.iloc[12:, 5] *= 2.3
    store.write_daily("GME", g, tmp_path)
    notes = pd.read_csv(tmp_path / "meta" / "flags.csv")
    assert notes[["ticker", "kind", "date"]].values.tolist() == [
        ["GME", "big_move", str(g.index[12].date())]]
    assert len(store.read_daily_one("GME", tmp_path)) == 40
    # negative crude oil, settlement outside the range: real for a future
    oil = f.copy()
    oil.iloc[5] = [-14, 13, -40, -37.63, 1e5, -37.63]
    oil.iloc[8, 3] *= 1.05
    assert len(store.write_daily("CL=F", oil, tmp_path)) == 40


def test_a_changed_past_return_is_noted(tmp_path):
    f = frame()
    store.write_daily("AAA", f, tmp_path)
    g = f.iloc[-10:].copy()
    g.iloc[3, [0, 1, 2, 3, 5]] *= 1.04
    store.write_daily("AAA", g, tmp_path)
    notes = pd.read_csv(tmp_path / "meta" / "flags.csv")
    assert set(notes["kind"]) == {"restated"} and len(notes) == 2


def test_minute_bars_with_impossible_prices_are_set_aside(tmp_path):
    t = pd.date_range("2026-10-01 09:30", periods=30, freq="1min")
    x = pd.DataFrame({"open": 10.0, "high": 10.1, "low": 9.9, "close": 10.0, "volume": 5.0},
                     index=t)
    x.iloc[3, 3] = 0.0
    assert store.write_intraday("QQQ", x, "US", tmp_path) == 29
    assert gate.quarantine(tmp_path, "intraday")["rows"].tolist() == [1]


@pytest.mark.parametrize("ticker, now, last", [
    ("AAPL", "2026-12-10 15:00", "2026-12-09"), ("AAPL", "2026-12-10 18:00", "2026-12-10"),
    ("^GDAXI", "2026-12-10 15:00", "2026-12-09"), ("BTC-USD", "2026-12-10 18:30", "2026-12-09"),
    ("BTC-USD", "2026-12-10 19:30", "2026-12-10")])
def test_when_a_daily_bar_is_final(ticker, now, last):
    assert gate.last_final_day(ticker, pd.Timestamp(now, tz=gate.NY)) == pd.Timestamp(last)


class Provider:
    """Serves the history up to ``now``, with a half-finished bar for the running day."""
    name, supports, notes = "fake", frozenset({DAILY}), {}

    def __init__(self, full, day, partial):
        self.errors, self.calls = {}, 0
        self.df = full.loc[:day].copy()
        if partial:
            self.df.iloc[-1, :4] *= 0.86
            self.df.iloc[-1, 5] *= 0.86

    def daily(self, tickers, start, end=None):
        self.calls += 1
        for t in tickers:
            yield t, self.df.loc[start:]


def test_a_bar_of_a_running_session_never_becomes_a_daily_close(tmp_path):
    full = frame()
    day, after = full.index[-2], full.index[-1]
    cfg = {"daily": {"start": "2026-10-01"}}

    def run(prov, now):
        return fetch.cmd_daily(cfg, ["AAA"], tmp_path, provider=prov, today=pd.Timestamp(now))

    run(Provider(full, day, True), day + pd.Timedelta("15:00:00"))
    assert store.last_daily_date("AAA", tmp_path) == full.index[-3]
    p = Provider(full, day, True)                    # nothing new to store: skipped, no failure
    assert run(p, day + pd.Timedelta("16:00:00"))["skipped"] == 1 and p.calls == 0
    run(Provider(full, day, False), day + pd.Timedelta("20:00:00"))
    run(Provider(full, after, True), after + pd.Timedelta("10:00:00"))
    got = store.read_daily_one("AAA", tmp_path)
    assert got.index[-1] == day
    np.testing.assert_allclose(got["close"], full["close"].loc[:day], rtol=1e-6)
