import time

import numpy as np
import pandas as pd
import pytest
from bench import intraday
from bench.panel import synthetic_panel

SYMBOLS = ["SYNA", "SYNB"]
DAYS = pd.bdate_range("2019-01-02", periods=260)
EARLY = DAYS[20::23]  # shortened sessions, close 13:00
FULL_TIMES = ["09:30", "11:00", "12:38", "12:39", "12:40", "14:00", "15:38", "15:39", "15:40",
              "15:41", "15:59"]
SHORT_TIMES = ["09:30", "11:00", "12:00", "12:38", "12:39", "12:40", "12:41", "12:59"]


def calendar(days=DAYS, early=EARLY):
    close = np.where(days.isin(early), 13, 16)
    return pd.Series(days + pd.to_timedelta(close, unit="h"), days)


CLOSES = calendar()


def market(seed=0):
    """Minute bars, official daily closes and a VIX-like daily series."""
    rng = np.random.default_rng(seed)
    frames, daily = [], {}
    for symbol in SYMBOLS:
        level, rows, official = 100.0, [], []
        for day in DAYS:
            times = SHORT_TIMES if day in EARLY else FULL_TIMES
            path = level * np.exp(np.cumsum(rng.normal(0, 0.004, len(times) + 1)))
            for i, clock in enumerate(times):
                o, c = path[i], path[i + 1]
                rows.append((symbol, day + pd.Timedelta(clock + ":00"), o,
                             max(o, c) * (1 + abs(rng.normal(0, 0.001))),
                             min(o, c) * (1 - abs(rng.normal(0, 0.001))), c,
                             float(rng.integers(100, 1000))))
            level = path[-1] * np.exp(rng.normal(0, 0.001))
            official.append(level)
        frames.append(pd.DataFrame(rows, columns=["symbol", "time", "open", "high", "low",
                                                  "close", "volume"]))
        daily[symbol] = official
    bars = pd.concat(frames).set_index(["symbol", "time"])
    vix = pd.Series(20 * np.exp(rng.normal(0, 0.25, len(DAYS))), DAYS)
    return bars, pd.DataFrame(daily, DAYS), vix


def panel(seed=0, **extra):
    bars, prices, vix = market(seed)
    return synthetic_panel(prices, extra={"bars": bars, "vix": vix, **extra}, eval_start=DAYS[60])


# ---------------------------------------------------------------------------- the signals
def positions(enter, leave, allowed):
    """Hold half per symbol from an entry until the leave condition."""
    held = pd.DataFrame(0.0, enter.index, enter.columns)
    state = np.zeros(enter.shape[1], dtype=bool)
    e, x, a = enter.to_numpy(), leave.to_numpy(), np.asarray(allowed)
    for i in range(len(enter)):
        state = (state & ~x[i]) | (e[i] & a[i])
        held.iloc[i] = np.where(state, 0.5, 0.0)
    return held


def rule(last, high, low, p, entry, exit, vix, vix_lag=1):
    ibs = (last - low) / (high - low).where(high != low)
    ibs = ibs.reindex(p.prices.index).fillna(0.5)[SYMBOLS]
    enter = ibs < entry
    leave = ~enter if exit == "one_day" else ibs > 0.5
    if vix == "above_median":
        level = p.extra["vix"].shift(vix_lag)
        allowed = (level > level.rolling(20).median()).to_numpy()
    else:
        allowed = np.ones(len(ibs), dtype=bool)
    return positions(enter, leave, allowed)


def wide(table, column):
    return table[column].unstack("symbol")


def honest(p, entry=0.3, exit="one_day", vix="none", stamp="start", closes=CLOSES, vix_lag=1):
    seen = intraday.day_so_far(p.extra["bars"], closes, stamp=stamp)
    return rule(wide(seen, "last"), wide(seen, "high"), wide(seen, "low"), p, entry, exit, vix,
                vix_lag)


def whole_day(p):
    bars = p.extra["bars"]
    day = bars.index.get_level_values("time").normalize().rename("date")
    return bars.groupby([bars.index.get_level_values("symbol"), day])


def full_day_high(p, **kw):
    seen = intraday.day_so_far(p.extra["bars"], CLOSES, stamp="start")
    return rule(wide(seen, "last"), wide(whole_day(p)[["high"]].max(), "high"),
                wide(seen, "low"), p, **kw)


def full_day_low(p, **kw):
    seen = intraday.day_so_far(p.extra["bars"], CLOSES, stamp="start")
    return rule(wide(seen, "last"), wide(seen, "high"),
                wide(whole_day(p)[["low"]].min(), "low"), p, **kw)


def official_close(p, **kw):
    seen = intraday.day_so_far(p.extra["bars"], CLOSES, stamp="start")
    return rule(p.prices, wide(seen, "high"), wide(seen, "low"), p, **kw)


def uses_the_1540_bar(p, **kw):
    bars = p.extra["bars"]
    times = bars.index.get_level_values("time")
    cut = intraday.cutoffs(CLOSES).reindex(times.normalize()).to_numpy()
    keep = bars[times <= cut]  # "<=" on start stamps: one unfinished minute
    day = keep.index.get_level_values("time").normalize().rename("date")
    seen = keep.groupby([keep.index.get_level_values("symbol"), day]).agg(
        {"high": "max", "low": "min", "close": "last"})
    return rule(wide(seen, "close"), wide(seen, "high"), wide(seen, "low"), p, **kw)


def stamp_mixed_up(p, **kw):
    return honest(p, stamp="end", **kw)


def late_cutoff_on_short_days(p, **kw):
    return honest(p, closes=calendar(early=DAYS[:0]), **kw)


def vix_of_today(p, **kw):
    return honest(p, vix_lag=0, **kw)


def bar_count_of_the_day(p, **kw):
    """Skips days whose whole-day bar count is low: a halt later in the day is not known."""
    full = whole_day(p).size().unstack("symbol").reindex(p.prices.index)[SYMBOLS]
    return honest(p, **kw).where(full >= 10, 0.0)


def vol_with_todays_close(p, **kw):
    vol = p.prices.pct_change().rolling(20).std()
    return honest(p, **kw).where(vol > vol.rolling(40).median(), 0.0)


def vol_to_yesterday(p, **kw):
    vol = p.prices.pct_change().rolling(20).std()
    return honest(p, **kw).where((vol > vol.rolling(40).median()).shift(1, fill_value=False), 0.0)


def next_day_weights(p, **kw):
    return honest(p, **kw).shift(-1)


ONE_DAY = {"entry": 0.3, "exit": "one_day", "vix": "none"}
HALF = {"entry": 0.3, "exit": "ibs_above_half", "vix": "none"}
FILTERED = {"entry": 0.3, "exit": "one_day", "vix": "above_median"}


def run_probe(signal, p, params, **kw):
    kw.setdefault("closes", CLOSES)
    kw.setdefault("stamp", "start")
    return intraday.probe(signal, p, params, **kw)


@pytest.fixture(scope="module")
def base_panel():
    return panel()


# --------------------------------------------------------------------------------- probe
@pytest.mark.parametrize("params", [ONE_DAY, HALF, FILTERED,
                                    {**FILTERED, "exit": "ibs_above_half"}])
def test_honest_rules_pass_and_react(base_panel, params):
    out = run_probe(honest, base_panel, params)
    assert out.ok, out.message()
    assert out.errors == [] and out.warnings == [] and out.reacts_to == {"visible bars": True}
    assert len(out.cuts) >= 12 and set(out.cuts) & {str(d.date()) for d in EARLY}


@pytest.mark.parametrize("signal, params", [
    (uses_the_1540_bar, ONE_DAY), (uses_the_1540_bar, HALF),
    (full_day_high, ONE_DAY), (full_day_high, HALF),
    (full_day_low, ONE_DAY), (full_day_low, HALF),
    (official_close, ONE_DAY), (official_close, HALF),
    (stamp_mixed_up, ONE_DAY), (stamp_mixed_up, HALF),
    (late_cutoff_on_short_days, ONE_DAY), (late_cutoff_on_short_days, HALF),
    (vix_of_today, FILTERED), (next_day_weights, ONE_DAY),
    (bar_count_of_the_day, ONE_DAY), (vol_with_todays_close, ONE_DAY),
])
def test_leaks_are_caught(base_panel, signal, params):
    out = run_probe(signal, base_panel, params)
    assert not out.passed, out.message()
    assert out.first_difference["date"] <= out.first_difference["cut"]


def test_a_filter_on_closes_up_to_yesterday_passes(base_panel):
    out = run_probe(vol_to_yesterday, base_panel, ONE_DAY)
    assert out.ok, out.message()


def test_start_stamps_declared_as_end_are_refused(base_panel):
    with pytest.raises(ValueError, match="stamped at their start"):
        run_probe(honest, base_panel, {}, stamp="end")


def test_end_stamped_bars_pass_as_such():
    bars, prices, vix = market()
    later = bars.reset_index("time")
    later["time"] += pd.Timedelta(minutes=1)
    later = later.set_index("time", append=True)
    p = synthetic_panel(prices, extra={"bars": later, "vix": vix}, eval_start=DAYS[60])
    out = run_probe(lambda q: honest(q, stamp="end"), p, {}, stamp="end")
    assert out.ok, out.message()


def test_an_unlisted_early_close_is_warned_about(base_panel):
    wrong = calendar(early=DAYS[:0])
    out = run_probe(lambda q: honest(q, closes=wrong), base_panel, {}, closes=wrong)
    assert any("unlisted early close" in w for w in out.warnings)


def test_the_calendar_may_travel_in_the_panel():
    def from_panel(p):
        return honest(p, closes=p.extra["closes"])

    out = run_probe(from_panel, panel(closes=CLOSES), {})
    assert out.ok, out.message()
    assert out.not_probed == ["closes"]


def test_rules_that_do_not_use_the_day_prove_nothing(base_panel):
    def yesterday(p):
        return honest(p).shift(1)

    def constant(p):
        return pd.DataFrame(0.5, p.prices.index, SYMBOLS)

    for signal in (yesterday, constant):
        out = run_probe(signal, base_panel, {})
        assert out.passed and not out.reacts and not out.ok


def test_rows_stamped_with_a_time_are_refused(base_panel):
    def stamped(p):
        out = full_day_high(p, **ONE_DAY)
        out.index = out.index + pd.Timedelta(hours=15, minutes=40)
        return out

    with pytest.raises(ValueError, match="time of day"):
        run_probe(stamped, base_panel, {})


def test_probe_says_what_it_cannot_see():
    bars, prices, vix = market()
    times = bars.index.get_level_values("time")
    cut = intraday.cutoffs(CLOSES).reindex(times.normalize()).to_numpy()
    trimmed = bars[(times < cut) & ~times.normalize().isin(EARLY)]
    days = DAYS.difference(EARLY)
    p = synthetic_panel(prices.loc[days], extra={"bars": trimmed, "vix": vix.loc[days]})
    out = run_probe(honest, p, {})
    assert any("shortened" in w for w in out.warnings)
    assert any("no bar after the cutoff" in w for w in out.warnings)


def test_probe_input_checks(base_panel):
    with pytest.raises(ValueError, match="no extra"):
        run_probe(honest, base_panel, {}, bars="ticks")
    with pytest.raises(TypeError, match="stamp"):
        intraday.probe(honest, base_panel, {}, closes=CLOSES)

    def noisy(p):
        return pd.DataFrame(np.random.rand(len(p.prices), 2), p.prices.index, SYMBOLS)

    with pytest.raises(ValueError, match="not deterministic"):
        run_probe(noisy, base_panel, {})


# ----------------------------------------------------------------------- cutoffs and bars
def test_cutoffs_follow_the_scheduled_close():
    days = pd.DatetimeIndex(["2020-11-25", "2020-11-27", "2020-11-30"])
    closes = pd.Series(pd.to_datetime(["2020-11-25 16:00", "2020-11-27 13:00",
                                       "2020-11-30 17:30"]), days)
    assert intraday.cutoffs(closes).dt.strftime("%H:%M").tolist() == ["15:40", "12:40", "17:10"]
    assert intraday.cutoffs(closes, 30).iloc[0] == pd.Timestamp("2020-11-25 15:30")


@pytest.mark.parametrize("closes, minutes, message", [
    (CLOSES, 19, "at least 20"),
    (CLOSES.dt.tz_localize("America/New_York"), 20, "timezone"),
    (pd.Series(DAYS, DAYS), 20, "not a closing time"),
    (pd.Series(CLOSES.to_numpy(), DAYS - pd.Timedelta(days=1)), 20, "not a closing time"),
    (pd.Series("16:00", DAYS), 20, "timestamp for every session"),
    (CLOSES.iloc[::-1], 20, "sorted"),
])
def test_bad_closes_are_refused(closes, minutes, message):
    with pytest.raises(ValueError, match=message):
        intraday.cutoffs(closes, minutes)


def small_bars(times, symbol="SYNA"):
    stamps = pd.to_datetime([f"2020-11-{t}" for t in times])
    n = len(stamps)
    close = np.arange(n) + 101.0
    return pd.DataFrame(
        {"open": close - 1, "high": close + 1, "low": close - 2, "close": close},
        pd.MultiIndex.from_arrays([[symbol] * n, stamps], names=["symbol", "time"]))


TWO_DAYS = pd.Series(pd.to_datetime(["2020-11-25 16:00", "2020-11-27 13:00"]),
                     pd.DatetimeIndex(["2020-11-25", "2020-11-27"]))
EDGE = ["25 09:30", "25 15:38", "25 15:39", "25 15:40", "27 12:39", "27 12:40", "27 12:59"]


@pytest.mark.parametrize("stamp, kept", [
    ("start", ["25 09:30", "25 15:38", "25 15:39", "27 12:39"]),
    ("end", ["25 09:30", "25 15:38", "25 15:39", "25 15:40", "27 12:39", "27 12:40"]),
])
def test_only_complete_bars_are_visible(stamp, kept):
    seen = intraday.visible(small_bars(EDGE), TWO_DAYS, stamp=stamp)
    assert seen.index.get_level_values("time").strftime("%d %H:%M").tolist() == kept


def test_day_so_far_on_a_known_example():
    bars = pd.concat([small_bars(EDGE, "SYNB"), small_bars(["25 15:45", "27 09:30"], "SYNA")])
    out = intraday.day_so_far(bars, TWO_DAYS, stamp="start")
    assert out.index.tolist() == [("SYNA", pd.Timestamp("2020-11-27")),
                                  ("SYNB", pd.Timestamp("2020-11-25")),
                                  ("SYNB", pd.Timestamp("2020-11-27"))]  # no SYNA on the 25th
    row = out.loc[("SYNB", pd.Timestamp("2020-11-25"))]
    assert (row["open"], row["high"], row["low"], row["last"], row["bars"]) == \
        (100.0, 104.0, 99.0, 103.0, 3)
    assert row["last_time"] == pd.Timestamp("2020-11-25 15:39")
    nothing = intraday.day_so_far(small_bars(["25 15:50"]), TWO_DAYS, stamp="start")
    assert nothing.empty and list(nothing.columns) == list(intraday.FIELDS)
    holed = small_bars(EDGE)
    holed.iloc[1, 1] = np.nan
    assert np.isnan(intraday.day_so_far(holed, TWO_DAYS, stamp="start")["high"].iloc[0])


def test_longer_bars_must_be_declared():
    bars = small_bars(["25 15:00", "25 15:30"])
    with pytest.raises(ValueError, match="longer than"):
        intraday.visible(bars, TWO_DAYS, stamp="start")
    assert len(intraday.visible(bars, TWO_DAYS, 30, stamp="start")) == 1  # 15:30 ends at 16:00


@pytest.mark.parametrize("break_it, message", [
    (lambda b: b.tz_localize("America/New_York", level="time"), "timezone"),
    (lambda b: b.reset_index("symbol"), "MultiIndex"),
    (lambda b: pd.concat([b, b.iloc[:1]]), "twice"),
    (lambda b: b.drop(columns="low"), "missing column"),
    (lambda b: b * -1, "zero or below"),
])
def test_bad_bars_are_refused(break_it, message):
    with pytest.raises(ValueError, match=message):
        intraday.day_so_far(break_it(small_bars(EDGE)), TWO_DAYS, stamp="start")


def test_missing_session_and_stamp():
    with pytest.raises(ValueError, match="without a scheduled close"):
        intraday.visible(small_bars(["26 10:00"]), TWO_DAYS, stamp="start")
    with pytest.raises(TypeError, match="stamp"):
        intraday.visible(small_bars(EDGE), TWO_DAYS)
    with pytest.raises(ValueError, match="stamp must be"):
        intraday.visible(small_bars(EDGE), TWO_DAYS, stamp="open")


def test_eleven_years_of_minute_bars_take_seconds():
    days = pd.bdate_range("2016-01-04", periods=2770)
    minutes = pd.to_timedelta(np.arange(390) + 570, unit="min")
    times = pd.DatetimeIndex(np.add.outer(days.to_numpy(), minutes.to_numpy()).ravel())
    index = pd.MultiIndex.from_product([SYMBOLS, times], names=["symbol", "time"])
    bars = pd.DataFrame({c: 100.0 for c in ("open", "high", "low", "close", "volume")}, index)
    assert len(bars) > 2_000_000
    closes = pd.Series(days + pd.Timedelta(hours=16), days)
    start = time.perf_counter()
    out = intraday.day_so_far(bars, closes, stamp="start")
    assert time.perf_counter() - start < 5.0
    assert len(out) == 2 * 2770 and (out["bars"] == 370).all()
