"""Shares: sigma with its floor, the 252 returns, budgets, caps, the absent K1, the band, the
drift and the dates, all computed by hand. What a sleeve needs is in ``rule.share_path``."""

import numpy as np
import pandas as pd
import pytest
from bench import sleeves

from tests_multi_premium import PARAMS, rule

from .hand import DAYS, DECIDED, FIRST_FILL, zigzag

JAN_END = pd.Timestamp("2009-01-30")
BUDGETS = {"rb_core": 1.0, "xa_trend": 1.0, "mom_div": 0.5, "crypto_trend": 0.25}
CAPS = {"mom_div": 0.20, "crypto_trend": 0.05}


def path(net: dict, window: int = 252, days=DAYS):
    table = pd.DataFrame(net, index=days)
    names = list(table.columns)
    return rule.share_path(table, table, {n: BUDGETS[n] for n in names},
                           {n: CAPS[n] for n in names if n in CAPS}, "rb_core", window,
                           rule.first_decision(days, FIRST_FILL))


def sigma_of_zigzag(amp: float) -> float:
    """sd of 252 values +-amp around 0 is amp sqrt(252/251); times sqrt(252)."""
    return amp * 252 / np.sqrt(251)


def last(n: int, series: pd.Series) -> pd.Series:
    """``series`` with exactly ``n`` returns through the first decision."""
    at = DAYS.get_loc(DECIDED)
    out = series.copy()
    out.iloc[: at + 1 - n] = np.nan
    return out


def test_the_config_holds_the_roster_of_the_text():
    assert {n: s["budget"] for n, s in PARAMS["sleeves"].items()} == BUDGETS
    assert {n: s["cap"] for n, s in PARAMS["sleeves"].items() if "cap" in s} == CAPS
    assert PARAMS["overlays"] == {"tsy_eom": 0.5, "muni_cef_january": 0.3}
    assert (PARAMS["vol_floor"], PARAMS["band"], PARAMS["max_gross"],
            PARAMS["min_returns"]) == (0.06, 0.02, 1.3, 252)
    assert PARAMS["vol_windows"] == {"sd_252": 252, "sd_756": 756}
    assert pd.Timestamp(PARAMS["first_fill"]) == FIRST_FILL


def test_risk_budgets_over_volatility_with_the_floor_not_binding():
    got = path({"rb_core": zigzag(0.01), "xa_trend": zigzag(0.02)}).targets.loc[DECIDED]
    raw = np.array([1 / sigma_of_zigzag(0.01), 1 / sigma_of_zigzag(0.02)])
    assert sigma_of_zigzag(0.01) > 0.06
    np.testing.assert_allclose(got, raw / raw.sum(), rtol=1e-12)
    np.testing.assert_allclose(got, [2 / 3, 1 / 3], rtol=1e-12)


def test_the_floor_binds_below_six_percent():
    got = path({"rb_core": zigzag(0.01), "xa_trend": zigzag(0.001)}).targets.loc[DECIDED]
    assert sigma_of_zigzag(0.001) < 0.06
    raw = np.array([1 / sigma_of_zigzag(0.01), 1 / 0.06])
    np.testing.assert_allclose(got, raw / raw.sum(), rtol=1e-12)


@pytest.mark.parametrize(("n", "present"), [(251, False), (252, True)])
def test_a_sleeve_needs_252_returns(n, present):
    out = path({"rb_core": zigzag(0.01), "xa_trend": last(n, zigzag(0.01))})
    np.testing.assert_allclose(out.targets.loc[DECIDED], [0.5, 0.5] if present else [1.0, 0.0])
    assert bool(out.after.loc[FIRST_FILL, "xa_trend"] > 0) is present


def test_the_window_is_the_last_252_or_up_to_756_returns():
    at = DAYS.get_loc(DECIDED)
    wild = zigzag(0.01)
    wild.iloc[: at + 1 - 252] = zigzag(0.05).iloc[: at + 1 - 252]  # older than 252 returns
    net = {"rb_core": zigzag(0.01), "xa_trend": wild}
    short = path(net, window=252).targets.loc[DECIDED]
    np.testing.assert_allclose(short, [0.5, 0.5], rtol=1e-12)
    every = wild.iloc[: at + 1].to_numpy()
    assert 252 < len(every) < 756  # sd_756 takes what there is
    raw = np.array([1 / (np.sqrt(252) * zigzag(0.01).iloc[: at + 1].std()),
                    1 / (np.sqrt(252) * every.std(ddof=1))])
    np.testing.assert_allclose(path(net, window=756).targets.loc[DECIDED], raw / raw.sum(),
                               rtol=1e-12)


def test_what_exceeds_a_cap_goes_to_k1():
    equal = {name: zigzag(0.01) for name in BUDGETS}
    got = path(equal).targets.loc[DECIDED]
    # budgets 1, 1, 0.5, 0.25: K4 would get 1/11, is capped at 5%, the rest goes to K1
    np.testing.assert_allclose(got, [1 / 2.75 + (0.25 / 2.75 - 0.05), 1 / 2.75, 0.5 / 2.75, 0.05])
    calm = equal | {"mom_div": zigzag(0.001), "crypto_trend": zigzag(0.001)}
    got = path(calm).targets.loc[DECIDED]
    raw = np.array([1 / sigma_of_zigzag(0.01)] * 2 + [0.5 / 0.06, 0.25 / 0.06])
    share = raw / raw.sum()
    assert share[2] > 0.20 and share[3] > 0.05
    np.testing.assert_allclose(got, [share[0] + share[2] - 0.20 + share[3] - 0.05, share[1],
                                     0.20, 0.05], rtol=1e-12)
    assert got.sum() == pytest.approx(1.0)


def test_without_k1_the_surplus_stays_in_cash():
    net = {name: zigzag(0.01) for name in BUDGETS} | {"rb_core": pd.Series(np.nan, index=DAYS)}
    got = path(net).targets.loc[DECIDED]
    # 1, 0.5, 0.25 over 1.75: 57%, 29% capped to 20%, 14% capped to 5%
    np.testing.assert_allclose(got, [0.0, 1 / 1.75, 0.20, 0.05], rtol=1e-12)
    assert got.sum() == pytest.approx(1 / 1.75 + 0.25)


def spike(move: float) -> dict:
    """Two sleeves at rest but for one day in January on which one gains and one loses ``move``:
    equal sigma, so c stays half and half, and the drifted share is 0.5 (1 + move)."""
    a, b = pd.Series(0.0, index=DAYS), pd.Series(0.0, index=DAYS)
    a.loc["2009-01-15"], b.loc["2009-01-15"] = move, -move
    return {"rb_core": a, "xa_trend": b}


@pytest.mark.parametrize(("away", "reset"), [(0.0199, False), (0.0201, True)])
def test_band_just_below_and_just_above_two_percent(away, reset):
    out = path(spike(2 * away))
    assert out.after.loc[JAN_END, "rb_core"] == pytest.approx(0.5 + away, abs=1e-15)
    assert (JAN_END in out.resets.index) is reset
    filled = out.after.loc["2009-02-02"]
    np.testing.assert_allclose(filled, [0.5, 0.5] if reset else [0.5 + away, 0.5 - away])


def test_shares_drift_with_the_sleeves_returns():
    net = {name: zigzag(0.01) for name in ("rb_core", "xa_trend", "mom_div")}
    for name, move in zip(net, (0.01, -0.02, 0.03), strict=True):
        net[name].loc["2009-01-06"] = move
    out = path(net)
    c = np.array([0.4, 0.4, 0.2])
    np.testing.assert_allclose(out.resets.loc[DECIDED], c, rtol=1e-12)
    assert (out.after.loc[:DECIDED] == 0).all().all()  # nothing before the first fill
    np.testing.assert_allclose(out.after.loc[FIRST_FILL], c, rtol=1e-12)  # no drift on the fill
    share = c
    for day in ("2009-01-05", "2009-01-06", "2009-01-07"):
        r = np.array([net[n].loc[day] for n in net])
        share = share * (1 + r) / (1 + share @ r)
        np.testing.assert_allclose(out.after.loc[day], share, rtol=1e-14)
    r = np.array([0.01, -0.02, 0.03])
    start = out.after.loc["2009-01-05"].to_numpy()
    np.testing.assert_allclose(out.after.loc["2009-01-06"],
                               [start[0] * 1.01, start[1] * 0.98, start[2] * 1.03]
                               / (1 + start @ r), rtol=1e-15)


def test_a_reset_is_recorded_on_its_fill_day_with_the_change_of_each_share():
    out = path(spike(0.05))
    assert list(out.traded.index) == [FIRST_FILL, pd.Timestamp("2009-02-02")]
    np.testing.assert_allclose(out.traded.loc[FIRST_FILL], [0.5, 0.5])
    np.testing.assert_allclose(out.traded.loc["2009-02-02"], [-0.025, 0.025], rtol=1e-12)


def test_month_end_of_the_last_date_comes_from_the_exchange_calendar():
    days = DAYS[DAYS <= "2009-05-29"]  # Friday before the last weekday of no May: 31 May is Sunday
    days = pd.DatetimeIndex(["2010-05-27", "2010-05-28"])  # 31 May 2010 is Memorial Day
    assert rule.month_end_mask(days).tolist() == [False, True]
    assert sleeves._month_ends(days).tolist() == [False, False]  # the bench takes the weekday
    assert rule.next_session(days[-1]) == pd.Timestamp("2010-06-01")


def test_the_first_decision():
    at = rule.first_decision(DAYS, FIRST_FILL)
    assert DAYS[at] == DECIDED
    assert rule.first_decision(DAYS[: at + 1], FIRST_FILL) == at
    assert rule.first_decision(DAYS[:at], FIRST_FILL) is None  # the data ends a day earlier
    with pytest.raises(ValueError, match="starts on or after"):
        rule.first_decision(DAYS[at + 1 :], FIRST_FILL)
    with pytest.raises(ValueError, match="not the next session"):
        rule.first_decision(DAYS, "2009-01-01")
    with pytest.raises(ValueError, match="not the first session of its month"):
        rule.first_decision(DAYS, "2009-01-05")


def test_bench_sleeve_shares_would_start_before_the_book():
    net = pd.DataFrame({"rb_core": zigzag(0.01), "xa_trend": zigzag(0.01)})
    early = sleeves.sleeve_shares(net, {"rb_core": 1.0, "xa_trend": 1.0}, {}, "rb_core", 252)
    assert early.resets.index[0] < DECIDED  # a sleeve with 252 returns is enough for the bench
    assert path(dict(net)).resets.index[0] == DECIDED
