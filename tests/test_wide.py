"""The fast copy gives exactly the frames of the single files, or is not used."""
import numpy as np
import pandas as pd
import pytest

from quantdesk import store, wide


@pytest.fixture
def filled(tmp_path):
    rng = np.random.default_rng(0)
    for i in range(60):
        idx = pd.bdate_range("2026-01-01", periods=80)[int(rng.integers(0, 30)):]
        if i % 7 == 0:
            idx = idx.delete(5).union([pd.Timestamp("2026-01-04")])       # a hole and a Sunday
        c = 50 * np.exp(np.cumsum(rng.normal(0, 0.01, len(idx))))
        d = pd.DataFrame({"open": c, "high": c * 1.01, "low": c * 0.99, "close": c,
                          "volume": 1e6, "close_raw": c * 2}, index=idx)
        if i % 5 == 0:
            d["volume"] = np.nan
        store.write_daily({0: "^VIX", 1: "SW", 2: "BRK-B"}.get(i, f"T{i}"), d, tmp_path)
    return tmp_path


def _same(a, b):
    assert list(a) == list(b)
    for f in a:
        pd.testing.assert_frame_equal(a[f], b[f], check_freq=False)


@pytest.mark.parametrize("fields", [("close",), ("volume", "close_raw"), store.DAILY_COLS])
@pytest.mark.parametrize("start", [None, "2026-02-10"])
def test_same_frames_with_and_without_the_copy(filled, fields, start, monkeypatch):
    used = []
    real = wide.read

    def spy(*a):
        used.append(1)
        return real(*a)

    monkeypatch.setattr(wide, "read", spy)
    ask = store.list_daily(filled)[::-1] + ["MISSING"]
    for corrected in (True, False):
        slow = store.read_daily(ask, start, fields, filled, corrected)
        wide.build(filled)
        assert not used
        _same(slow, store.read_daily(ask, start, fields, filled, corrected))
        assert used
        used.clear()
        for p in wide.folder(filled).glob("*"):
            p.unlink()


def test_a_changed_file_sends_readers_back_to_the_store(filled):
    wide.build(filled)
    assert wide.is_current(filled)
    d = store.read_daily_one("T9", filled)
    d.iloc[-1, :4] *= 1.02
    store.write_daily("T9", d, filled)
    assert not wide.is_current(filled)
    got = store.read_daily(store.list_daily(filled), store=filled)["close"]["T9"].dropna()
    assert got.iloc[-1] == pytest.approx(d["close"].iloc[-1], rel=1e-6)
