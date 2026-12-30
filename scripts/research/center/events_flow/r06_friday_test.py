# ruff: noqa: E501
"""Looks C and D of events_flow-r06 on made-up bars. Run: python -m pytest -q scripts/research/center/events_flow/r06_friday_test.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r06_friday as f


def made(start="2021-01-01", days=1095, seed=0, swing=0.0):
    """Bars of 5 minutes; `swing` is the standard deviation of one bar's step in basis points. Volume 1 everywhere."""
    t = pd.date_range(start, periods=days * 288, freq="5min")
    step = np.random.default_rng(seed).normal(0, swing, len(t)) / 1e4 if swing else np.zeros(len(t))
    return pd.DataFrame({"t": t, "open": 100 * np.exp(np.cumsum(step)), "volume": 1.0})


def put(b, stamp, price=None, volume=None):
    m = b["t"] == pd.Timestamp(stamp)
    assert m.sum() == 1
    if price is not None:
        b.loc[m, "open"] = float(price)
    if volume is not None:
        b.loc[m, "volume"] = float(volume)


def days_of(b):
    return pd.DatetimeIndex(b["t"].dt.normalize().unique())


def one_day():
    """Friday 1 January 2021: 100 at 07:00, 101 at 08:00, 102 at 08:05, 104 at 09:30, every other bar 50."""
    b = made(days=1)
    b["open"] = 50.0
    for c, p in (("07:00", 100), ("08:00", 101), ("08:05", 102), ("09:30", 104)):
        put(b, f"2021-01-01 {c}", p)
    return b


def test_hours_are_the_opens_of_the_bars_that_start_then():
    r = f.day_table(one_day(), days_of(one_day())).iloc[0]
    assert (r["before"], r["expiry"], r["entry"], r["exit"]) == (100, 101, 102, 104)
    assert r["move"] == pytest.approx(100) and r["C"] == pytest.approx(1e4 * (104 / 102 - 1)) and r["D"] == pytest.approx(-r["C"])


def test_stamps_in_milliseconds_with_and_without_header():
    row = b"1609484400000,100.5,1,1,1,7,1609484699999,1,1,1,1,0\n"
    head = b"open_time,open,high,low,close,volume,close_time,quote_volume,count,a,b,ignore\n"
    for raw in (row, head + row):
        t = f.parse(raw)
        assert len(t) == 1 and t["t"][0] == pd.Timestamp("2021-01-01 07:00") and t["open"][0] == 100.5 and t["volume"][0] == 7


@pytest.mark.parametrize("fault", ["missing", "no trade"])
def test_next_bar_with_a_trade_up_to_30_minutes(fault):
    def without(clocks):
        b = one_day()
        stamps = [pd.Timestamp(f"2021-01-01 {c}") for c in clocks]
        if fault == "missing":
            return b[~b["t"].isin(stamps)]
        for s in stamps:
            put(b, s, price=999, volume=0)
        return b
    six = ["09:30", "09:35", "09:40", "09:45", "09:50", "09:55"]
    b = without(six)
    put(b, "2021-01-01 10:00", 77)
    r = f.day_table(b, days_of(b)).iloc[0]
    assert r["exit"] == 77 and r["late"] == 30
    r = f.day_table(without(six + ["10:00"]), days_of(b)).iloc[0]
    assert np.isnan(r["exit"]) and np.isnan(r["C"]) and np.isnan(r["D"])


def test_a_missing_seven_oclock_price_drops_the_day_only_where_it_is_used():
    b = one_day()
    m = (b["t"] >= "2021-01-01 07:00") & (b["t"] <= "2021-01-01 07:30")
    r = f.day_table(b[~m], days_of(b)).iloc[0]
    assert np.isnan(r["D"]) and np.isfinite(r["C"])


def test_first_of_two_bars_counts():
    b = one_day()
    twice = pd.DataFrame({"t": [pd.Timestamp("2021-01-01 08:05")], "open": [500.0], "volume": [1.0]})
    assert f.day_table(pd.concat([b, twice]), days_of(b)).iloc[0]["entry"] == 102
    assert f.day_table(pd.concat([twice, b]), days_of(b)).iloc[0]["entry"] == 500


def test_nothing_after_the_entry_reaches_the_decision():
    b = made(days=60, swing=8)
    clock = b["t"].dt.strftime("%H:%M")
    x = f.day_table(b, days_of(b))
    c = b.copy()
    late = clock > "08:05"
    c.loc[late, "open"] *= np.exp(np.random.default_rng(5).normal(0, 0.05, late.sum()))
    y = f.day_table(c, days_of(b))
    assert (x[["before", "expiry", "entry", "move"]] == y[["before", "expiry", "entry", "move"]]).all().all()
    sx, sy = np.sign(x["D"] / x["C"]), np.sign(y["D"] / y["C"])
    assert (sx == sy).all() and (sx == -np.sign(x["move"])).all() and not np.allclose(x["C"], y["C"])


def test_friday_by_the_utc_date():
    b = made(days=1095)
    t = f.day_table(b, days_of(b))
    fr = t.index[t["weekday"] == 4]
    assert fr[0] == pd.Timestamp("2021-01-01") and pd.Timestamp("2023-12-29") in fr and len(fr) == 157
    assert (fr.strftime("%A") == "Friday").all()
    late = f.last_of_month(fr)
    assert late.sum() == 36 and pd.Timestamp("2021-01-29") in fr[late] and pd.Timestamp("2021-01-22") not in fr[late] and pd.Timestamp("2021-12-31") in fr[late]


def test_planted_turn_is_found_to_the_basis_point():
    b = made()
    clock, wd = b["t"].dt.strftime("%H:%M"), b["t"].dt.day_of_week
    down = (b["t"].dt.day % 2 == 0)                       # on even days the price fell into the expiry, on odd days it rose
    b.loc[(clock == "07:00") & down, "open"] = 101.0
    b.loc[(clock == "07:00") & ~down, "open"] = 99.0
    fr = (clock == "09:30") & (wd == 4)
    b.loc[fr & down, "open"] = 100 * 1.003
    b.loc[fr & ~down, "open"] = 100 * 0.997
    t = f.day_table(b, days_of(b))
    r = f.compare(f.pick(t, "D", f.FRIDAY), f.pick(t, "D", f.OTHERS))
    assert r["mean"] == pytest.approx(30, abs=1e-6) and r["mean_other"] == pytest.approx(0, abs=1e-6)
    b.loc[fr, "open"] = 100 * 1.003
    t = f.day_table(b, days_of(b))
    assert f.pick(t, "C", f.FRIDAY).mean() == pytest.approx(30, abs=1e-6)


def test_planted_in_noise_passes_and_no_effect_gives_about_zero():
    means, hits = [], 0
    for seed in range(20):
        b = made(seed=seed, swing=16)                     # 17 bars: about 66 bp a case
        t = f.day_table(b, days_of(b))
        for look in "CD":
            r = f.compare(f.pick(t, look, f.FRIDAY), f.pick(t, look, f.OTHERS))
            means.append(r["mean"])
            hits += all(f.conditions(r))
    assert hits == 0 and abs(np.mean(means)) < 3 and 55 < r["sd"] < 77
    exits = (b["t"].dt.strftime("%H:%M") == "09:30") & (b["t"].dt.day_of_week == 4)
    b.loc[exits, "open"] *= 1.0050
    t = f.day_table(b, days_of(b))
    assert all(f.conditions(f.compare(f.pick(t, "C", f.FRIDAY), f.pick(t, "C", f.OTHERS))))


def test_a_day_without_a_move_drops_out_of_look_d_only():
    b = one_day()
    put(b, "2021-01-01 08:00", 100)
    r = f.day_table(b, days_of(b)).iloc[0]
    assert np.isnan(r["D"]) and np.isfinite(r["C"]) and r["move"] == 0


def test_difference_and_error_by_hand():
    r = f.compare(pd.Series([1.0, 3.0]), pd.Series([0.0, 0.0, 3.0]))
    assert r["diff"] == 1 and r["err"] == pytest.approx(np.sqrt(2 / 2 + 3 / 3)) and r["ratio"] == pytest.approx(1 / np.sqrt(2))


def test_limits_are_unrounded_and_reached_at_the_figure():
    assert f.conditions({"mean": 22.0, "ratio": 1.96}) == (True, True)
    assert f.conditions({"mean": 21.9999, "ratio": 1.9599}) == (False, False)


def test_money_and_largest_loss():
    m, dd = f.money(pd.Series([-89.0, 211.0, -189.0, 11.0]), 11, 2)      # after cost -100, 200, -200, 0
    assert m == pytest.approx(-0.5) and dd == pytest.approx(2.0)
    assert f.money(pd.Series([-89.0, 11.0]), 11, 1)[1] == pytest.approx(1.0)


def test_the_page_opens_2024_only_with_a_verdict(tmp_path):
    p = tmp_path / "page.md"
    for text, look, ok in (("nothing here", "C", False), ("until the line VERDICT 2021 to 2023: look C passed stands", "C", False),
                           ("VERDICT 2021 to 2023: look C not passed, look D not passed", "C", False), ("VERDICT 2021 to 2023: neither look C nor look D passed", "D", False), ("VERDICT 2021 to 2023: look C passed one of two conditions", "C", False),
                           ("VERDICT 2021 to 2023: look C passed, look D not passed", "D", False), ("VERDICT 2021 to 2023: look C passed, look D not passed", "C", True)):
        p.write_text("# page\n" + text + "\n")
        if ok:
            assert f.months(2024, look, p)[0] == "2024-01"
        else:
            with pytest.raises(PermissionError):
                f.months(2024, look, p)
    for y in (2020, 2025, 2026):
        with pytest.raises(PermissionError):
            f.months(y, "C", p)


def test_the_switch_refuses_and_opens_no_file(monkeypatch, tmp_path):
    p = tmp_path / "page.md"
    p.write_text("no verdict yet\n")
    monkeypatch.setattr(f.months, "__defaults__", (None, p))
    monkeypatch.setattr(f.zipfile, "ZipFile", lambda *a, **k: pytest.fail("a file was opened"))
    for look in "CD":
        with pytest.raises(SystemExit, match="refused"):
            f.main(["--year2024", look])
