"""Tests of intraday_band on made-up minute bars only (no file of the real store is read).

    <python> -m pytest -q scripts/nl/tests_intraday_band
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench.panel import synthetic_panel  # noqa: E402

from tests_intraday_band import data, preflight, probe, report, rule, run_locked  # noqa: E402

OPEN = 9 * 60 + 30
DAYS = pd.bdate_range("2020-01-06", periods=16)   # 14 history days, then the test days
T = DAYS[14]


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nlroot"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return tmp_path


def stamp(day, clock: str) -> pd.Timestamp:
    return day + pd.Timedelta(minutes=rule.minutes_of(clock))


def make(days=DAYS, move=0.001, early=(), seed=None) -> tuple[pd.DataFrame, pd.Series, pd.Series]:
    """Every day: open 100, close of every later minute 100 * (1 +/- move): sigma = move.
    ``seed``: a random walk instead."""
    rng = np.random.default_rng(seed)
    parts, closes = [], {}
    for n, day in enumerate(days):
        length = 210 if day in early else 390
        times = day + pd.to_timedelta(OPEN + np.arange(length), unit="min")
        if seed is None:
            close = np.full(length, 100 * (1 + move * (1 if n % 2 else -1)))
            open_ = np.full(length, 100.0)
        else:
            close = 100 * np.exp(np.cumsum(rng.normal(0, 4e-4, length)))
            open_ = np.r_[100.0, close[:-1]]
        parts.append(pd.DataFrame({"open": open_, "high": np.maximum(open_, close),
                                   "low": np.minimum(open_, close), "close": close,
                                   "volume": 1000.0}, index=times))
        closes[day] = day + pd.Timedelta(minutes=OPEN + length)
    daily = series(days, 0.01)
    return pd.concat(parts), pd.Series(closes), daily


def series(days, swing) -> pd.Series:
    """Daily closes that alternate by +/- ``swing``, with 20 sessions before the minute bars."""
    index = pd.bdate_range(end=days[0] - pd.Timedelta(days=1), periods=20).append(days)
    return pd.Series(100 * np.cumprod(1 + np.resize([swing, -swing], len(index))), index=index)


def quiet(bars: pd.DataFrame, day, previous_close=100.0) -> None:
    """Set a whole day to 100 (inside the band)."""
    at = bars.index.normalize() == day
    bars.loc[at, ["open", "high", "low", "close"]] = previous_close


def level(bars, day, start, end, price) -> None:
    at = (bars.index >= stamp(day, start)) & (bars.index <= stamp(day, end))
    bars.loc[at, ["open", "high", "low", "close"]] = price


def scene(move=0.001, **kw):
    bars, closes, daily = make(move=move, **kw)
    quiet(bars, DAYS[13])       # yesterday closes at 100
    quiet(bars, T)
    return bars, closes, daily


def run(bars, closes, daily, **kw):
    return rule.simulate(bars, closes, daily, rule.Spec(**kw))


def of(decisions, day=T):
    return decisions[decisions["date"] == day].set_index("check")


# ------------------------------------------------------------------------------------ rule
def test_signal_uses_complete_bars_and_fills_at_the_next_open():
    bars, closes, daily = scene()
    level(bars, T, "09:59", "09:59", 101.0)             # last complete bar at 10:00
    level(bars, T, "10:00", "10:00", 101.5)             # the fill bar: open 101.5
    level(bars, T, "10:01", "15:59", 102.0)
    days, dec = run(bars, closes, daily)
    first = of(dec).loc[600]
    assert first["target"] == 1 and first["fill"] == 101.5 and first["fill_time"] == 600
    size = first["size"]
    # bought at the open of the 10:00 bar, sold at the close of the last bar, on the day's open
    assert days.loc[T, "gross"] == pytest.approx(size * (102.0 - 101.5) / 100.0)
    assert days.loc[T, "traded"] == pytest.approx(size * (101.5 + 102.0) / 100.0)
    assert days.loc[T, "entries"] == 1
    assert days.loc[T, "time_in"] == pytest.approx((390 - 30) / 390)
    # a move in the bar that starts at the check is not seen at that check
    bars2, _, _ = scene()
    level(bars2, T, "10:00", "15:59", 101.0)
    _, dec2 = run(bars2, closes, daily)
    assert of(dec2).loc[600, "target"] == 0 and of(dec2).loc[630, "target"] == 1


def test_exit_below_band_or_vwap_and_short_form():
    bars, closes, daily = scene()
    level(bars, T, "09:59", "10:28", 101.0)
    level(bars, T, "10:29", "15:59", 100.0)             # back inside: out at 10:30
    days, dec = run(bars, closes, daily)
    assert list(of(dec).loc[[600, 630, 660], "position"]) == [1, 0, 0]
    assert days.loc[T, "gross"] == pytest.approx(of(dec).loc[600, "size"] * (100 - 101) / 100)
    bars, closes, daily = scene()
    level(bars, T, "09:59", "15:59", 99.0)
    days_long, dec = run(bars, closes, daily)
    assert (of(dec)["position"] == 0).all() and days_long.loc[T, "gross"] == 0
    days_both, dec = run(bars, closes, daily, side="both")
    assert of(dec).loc[600, "position"] == -1 and days_both.loc[T, "entries"] == 1
    # above the band but below the average price: no long
    bars, closes, daily = scene()
    level(bars, T, "09:30", "09:58", 103.0)
    level(bars, T, "09:59", "15:59", 101.0)
    _, dec = run(bars, closes, daily)
    assert of(dec).loc[600, "target"] == 0


def test_a_reversal_counts_two_sides():
    bars, closes, daily = scene()
    level(bars, T, "09:59", "10:28", 101.0)
    level(bars, T, "10:29", "15:59", 98.0)
    days, dec = run(bars, closes, daily, side="both")
    size = of(dec).loc[600, "size"]
    assert days.loc[T, "entries"] == 2
    assert days.loc[T, "units"] == pytest.approx(size * 4 / 100.0)


def test_band_uses_the_14_earlier_sessions_and_the_gap():
    bars, closes, daily = scene()
    # day 0 lies 15 sessions before the second test day but inside the 14 before the first
    for day, price in ((DAYS[0], 115.0),):
        level(bars, day, "09:31", "15:59", price)
    wide, _ = run(bars, closes, daily)
    level(bars, T, "09:59", "15:59", 101.0)
    _, dec = run(bars, closes, daily)
    assert of(dec).loc[600, "target"] == 0              # sigma includes day 0: band near 1%+
    level(bars, DAYS[15], "09:30", "15:59", 101.0)
    quiet(bars, DAYS[15])
    level(bars, DAYS[15], "09:59", "15:59", 101.0 * 1.002)
    bars.loc[bars.index.normalize() == DAYS[15], "open"] = 101.0
    # change day 0 again: the second test day does not see it
    other = bars.copy()
    level(other, DAYS[0], "09:31", "15:59", 130.0)
    _, a = run(bars, closes, daily)
    _, b = run(other, closes, daily)
    assert a[a["date"] == DAYS[15]].equals(b[b["date"] == DAYS[15]])
    # today's own bars after a check do not move the band at that check
    later = bars.copy()
    level(later, T, "12:00", "15:59", 150.0)
    _, c = run(later, closes, daily)
    assert of(c).loc[600].equals(of(a).loc[600])
    # a gap down raises the upper band to the previous close
    bars, closes, daily = scene()
    at = bars.index.normalize() == T
    bars.loc[at, ["open", "high", "low", "close"]] = 98.0
    level(bars, T, "09:59", "15:59", 99.5)              # +1.5% on the open, below yesterday
    _, dec = run(bars, closes, daily)
    assert of(dec).loc[600, "target"] == 0


def test_vwap_uses_only_bars_before_the_check():
    bars, closes, daily = scene()
    level(bars, T, "09:59", "15:59", 101.0)
    _, base = run(bars, closes, daily)
    other = bars.copy()
    other.loc[other.index >= stamp(T, "10:00"), "volume"] = 1e9
    level(other, T, "10:00", "10:00", 101.0)
    _, new = run(other, closes, daily)
    assert of(new).loc[600].equals(of(base).loc[600])
    heavy = bars.copy()                                  # volume before the check moves it
    level(heavy, T, "09:30", "09:30", 120.0)
    heavy.loc[stamp(T, "09:30"), "volume"] = 1e7
    _, new = run(heavy, closes, daily)
    assert of(new).loc[600, "target"] == 0


def test_early_close_and_missing_minutes():
    bars, closes, daily = scene(early=(T,))
    level(bars, T, "09:59", "12:59", 101.0)
    days, dec = run(bars, closes, daily)
    assert list(of(dec).index) == list(range(600, 751, 30))     # last check 12:30
    assert days.loc[T, "time_in"] == pytest.approx((210 - 30) / 210)
    # the fill bar is missing: the next existing bar; the check bar missing: the one before
    bars, closes, daily = scene()
    level(bars, T, "09:58", "15:59", 101.0)
    level(bars, T, "10:02", "15:59", 101.4)
    holes = bars.drop([stamp(T, c) for c in ("09:59", "10:00", "10:01")])
    _, dec = run(holes, closes, daily)
    assert of(dec).loc[600, "fill_time"] == rule.minutes_of("10:02")
    assert of(dec).loc[600, "fill"] == 101.4


def test_flat_at_the_close_and_size_capped():
    bars, closes, daily = scene()
    level(bars, T, "09:59", "15:58", 101.0)
    level(bars, T, "15:59", "15:59", 102.0)
    days, dec = run(bars, closes, daily * 0 + 100.0)    # no volatility: the cap
    assert days.loc[T, "size"] == 1.5 and (of(dec)["size"] == 1.5).all()
    assert days.loc[T, "gross"] == pytest.approx(1.5 * (102 - 101) / 100)
    wild = series(DAYS, 0.05)
    days, _ = run(bars, closes, wild)
    own = wild.pct_change()[wild.index < T].iloc[-14:]
    assert days.loc[T, "size"] == pytest.approx(0.02 / own.std())
    assert run(bars, closes, daily, cap=None)[0].loc[T, "size"] == 1.0
    assert run(bars, closes, daily, cap=4.0)[0].loc[T, "size"] <= 4.0
    # the next day starts flat: its first order is an entry
    assert not days["ready"].iloc[:14].any() and days.loc[T, "ready"]


# ----------------------------------------------------------------------------------- probe
def walk():
    days = pd.bdate_range("2020-01-06", periods=40)
    return make(days=days, early=(days[20],), seed=3)


def test_probe_passes_the_simulator_and_catches_a_cheat():
    bars, closes, daily = walk()
    spec = rule.Spec(side="both")
    got = probe.probe(bars, closes, daily, spec, closes.index[0], cuts=6)
    assert got["ok"], got

    def cheat(bars, closes, daily_close, spec):
        ahead = bars.copy()
        ahead["close"] = bars["close"].shift(-5).fillna(bars["close"])
        return rule.simulate(ahead, closes, daily_close, spec)

    assert not probe.probe(bars, closes, daily, spec, closes.index[0], cuts=6, run=cheat)["passed"]


# ---------------------------------------------------------------------------- report, runs
def panel_of():
    bars, closes, daily = walk()
    daily = daily.loc[closes.index]
    prices = pd.DataFrame({"SYN_A": daily, "SYN_B": daily * 1.1})
    stacked = pd.concat({"SYN_A": bars, "SYN_B": bars}, names=["symbol", "time"])
    return synthetic_panel(prices, extra={"bars": stacked, "closes": closes})


def test_evaluate_costs_twin_and_side_read(monkeypatch):
    monkeypatch.setattr(report, "names_of", lambda market: ("SYN_A", "SYN_B"))
    monkeypatch.setitem(report.BOOT, "draws", 200)
    out, saved = report.evaluate(panel_of(), "us", "dev", register=False)
    daily = saved["daily"]
    assert out["sessions"] == len(daily) and len(out["rows"]) == 14
    # double cost: the same trades at twice the rate
    drag = daily["gross"] - daily["headline"]
    assert np.allclose(daily["headline__2x"], daily["headline"] - drag)
    # break-even: at that rate the mean excess is zero
    bp = out["diagnostics"]["break_even"]["zero"]["bp_per_side"]
    at = daily["gross"].mean() - drag.mean() * bp / report.COSTS["base_bps"]
    assert at == pytest.approx(0.0, abs=1e-12)
    assert set(out["falsifiers"]) == {"not_above_twin_at_base", "negative_at_double_cost",
                                      "break_even_below_1bp"}
    got = run_locked.side_read(panel_of(), saved, daily.index[5], "x", register=False)
    assert got["headline"]["days"] == len(daily) - 5


def test_dax_cost_is_points_a_side():
    assert report.cost_models("dax") == {"base": ("units", 1.5)}
    assert report.specs("dax")["headline"].vwap == "equal"
    assert report.specs("dax")["headline"].open == "09:00"


def test_preflight_refuses_without_reading(monkeypatch):
    class Args:
        reader, hash = "a reader", "0" * 64

    monkeypatch.setattr(preflight.prereg, "require_frozen",
                        lambda _id: (type("P", (), {"sha256": "1" * 64})(), {}))
    with pytest.raises(SystemExit, match="nothing read"):
        preflight.preflight(Args(), "locked", "result_locked.json", [], True)
    Args.hash = "1" * 64
    Args.reader = "intraday_band developer"
    with pytest.raises(SystemExit, match="nothing read"):
        preflight.preflight(Args(), "locked", "result_locked.json", [], True)
    Args.reader = "a reader"
    with pytest.raises(SystemExit, match="development"):
        preflight.preflight(Args(), "locked", "result_locked.json", [], True)


def test_problems_flags_bad_bars():
    ok = {"bars_after_the_scheduled_close": 0, "non_positive_prices": 0, "nan_values": 0}
    assert data.problems({"A": ok, "same_sessions": True}, ("A",)) == []
    assert data.problems({"A": {**ok, "nan_values": 2}, "same_sessions": False}, ("A",))
