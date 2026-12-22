"""The frozen rule on hand-computable cases: window dates, universe, losers, weights."""

import functools

import loser_rule as rule
import numpy as np
import pandas as pd
import pytest
from bench import probes
from loser_toy import HEDGE, sessions, toy_data, toy_panel


def day(text: str) -> pd.Timestamp:
    return pd.Timestamp(text)


def dates(month: str, window: str) -> tuple:
    w = rule.month_window(pd.Period(month, "M"), window)
    return (str(w.entry_decision.date()), str(w.entry_fill.date()),
            str(w.earning[0].date()), str(w.earning[-1].date()),
            str(w.exit_decision.date()), str(w.exit_fill.date()), len(w.earning))


@pytest.mark.parametrize(("month", "window", "expected"), [
    # April 2024: tau = 30th; tau-9 = 17th, tau-4 = 24th (the old window)
    ("2024-04", "w9_4", ("2024-04-15", "2024-04-16", "2024-04-17", "2024-04-24",
                         "2024-04-23", "2024-04-24", 6)),
    ("2024-04", "w8_3", ("2024-04-16", "2024-04-17", "2024-04-18", "2024-04-25",
                         "2024-04-24", "2024-04-25", 6)),
    # May 2024: tau = 31st, the 27th a holiday; tau-8 = 20th, tau-3 = 28th (shifted)
    ("2024-05", "w9_4", ("2024-05-16", "2024-05-17", "2024-05-20", "2024-05-28",
                         "2024-05-24", "2024-05-28", 6)),
    ("2024-05", "w8_3", ("2024-05-17", "2024-05-20", "2024-05-21", "2024-05-29",
                         "2024-05-28", "2024-05-29", 6)),
    # Sandy: 29 and 30 October 2012 count as planned sessions (tau-2, tau-1)
    ("2012-10", "w9_4", ("2012-10-16", "2012-10-17", "2012-10-18", "2012-10-25",
                         "2012-10-24", "2012-10-25", 6)),
    ("2012-10", "w8_3", ("2012-10-17", "2012-10-18", "2012-10-19", "2012-10-26",
                         "2012-10-25", "2012-10-26", 6)),
    # February 2005 has 19 sessions; the 21st is a holiday
    ("2005-02", "w9_4", ("2005-02-10", "2005-02-11", "2005-02-14", "2005-02-22",
                         "2005-02-18", "2005-02-22", 6)),
    # December 2026 ends on the 31st (the 25th a holiday)
    ("2026-12", "w9_4", ("2026-12-16", "2026-12-17", "2026-12-18", "2026-12-28",
                         "2026-12-24", "2026-12-28", 6)),
])
def test_window_dates(month, window, expected):
    assert dates(month, window) == expected


def test_data_that_stops_in_december_2026_is_not_taken_as_the_end_of_the_month():
    for end, expected in (("2026-12-11", []),
                          ("2026-12-16", ["2026-12-16"]),
                          ("2026-12-23", ["2026-12-16"]),
                          ("2026-12-24", ["2026-12-16", "2026-12-24"])):
        data = toy_data(sessions("2025-10-01", end))
        data["extra"]["member"].iloc[:] = True
        panel = toy_panel(data, eval_start=day("2026-12-01"))
        rows = rule.weights(panel, "decile", "equal", "w9_4", hedge=HEDGE).index
        assert [str(d.date()) for d in rows] == expected, end


def hand_panel():
    """20 stocks; formation returns of February 2005 set by hand: P(S-21) against P(S-252)."""
    days = sessions("2004-01-02", "2005-03-31")
    data = toy_data(days)
    close = data["prices"]
    s = days.get_loc(day("2005-01-31"))  # S, the last session of January
    wanted = {f"SYN{k:02d}": 0.01 * k for k in range(20)}
    # two equal lowest returns: the ticker decides (SYN07 before SYN09)
    wanted["SYN09"] = wanted["SYN07"] = -0.5
    wanted["SYN12"] = -0.4
    wanted["SYN15"] = -0.3
    wanted["SYN16"] = -0.2
    for name, value in wanted.items():
        close.loc[days[s - 21], name] = 100 * (1 + value)
    data["extra"]["close_raw"] = close.drop(columns=HEDGE).copy()
    return days, data, s


def test_losers_and_weights_by_hand():
    days, data, s = hand_panel()
    volume = data["extra"]["dollar_volume_traded"]
    volume["SYN07"] = 3e7
    volume["SYN09"] = 9e7
    volume["SYN12"] = 6e7
    volume["SYN15"] = 2.5e7
    panel = toy_panel(data, eval_start=day("2005-02-01"))
    m = rule.market_of(panel)
    cols = rule.eligible(m, s)
    assert len(cols) == 20
    assert list(m.names[rule.lowest(m, s, cols, "decile")]) == ["SYN07", "SYN09"]
    assert list(m.names[rule.lowest(m, s, cols, "quintile")]) == ["SYN07", "SYN09", "SYN12",
                                                                  "SYN15"]
    w = rule.weights(panel, "quintile", "dollar_volume", "w9_4", hedge=HEDGE)
    entry = w.loc[day("2005-02-10")]  # tau-11 of February 2005
    assert entry[HEDGE] == 1.0
    total = 3 + 9 + 6 + 2.5
    assert entry["SYN07"] == pytest.approx(-3 / total)
    assert entry["SYN09"] == pytest.approx(-9 / total)
    assert entry["SYN12"] == pytest.approx(-6 / total)
    assert entry["SYN15"] == pytest.approx(-2.5 / total)
    assert entry.drop(HEDGE).sum() == pytest.approx(-1.0)
    assert (w.loc[day("2005-02-18")] == 0).all()  # the exit row: tau-5
    assert list(w.index[:2]) == [day("2005-02-10"), day("2005-02-18")]
    equal = rule.weights(panel, "decile", "equal", "w8_3", hedge=HEDGE)
    assert list(equal.index[:2]) == [day("2005-02-11"), day("2005-02-22")]
    assert equal.iloc[0]["SYN07"] == equal.iloc[0]["SYN09"] == -0.5


def test_a_loser_without_a_close_on_the_decision_day_is_left_out_and_the_rest_reweighted():
    days, data, s = hand_panel()
    data["prices"].loc[day("2005-02-10"), "SYN09"] = np.nan  # F-1 of the w9_4 entry
    panel = toy_panel(data, eval_start=day("2005-02-01"))
    w = rule.weights(panel, "quintile", "equal", "w9_4", hedge=HEDGE)
    entry = w.loc[day("2005-02-10")]
    assert entry["SYN09"] == 0
    assert entry["SYN07"] == entry["SYN12"] == entry["SYN15"] == pytest.approx(-1 / 3)
    # the w8_3 cell decides a day later and keeps it
    later = rule.weights(panel, "quintile", "equal", "w8_3", hedge=HEDGE)
    assert later.loc[day("2005-02-11"), "SYN09"] == pytest.approx(-0.25)


def test_universe_filters():
    days, data, s = hand_panel()
    extra = data["extra"]
    extra["member"].loc[days[s], "SYN00"] = False           # not a member at S
    extra["close_raw"].loc[days[s], "SYN01"] = 5.0          # not above 5 USD
    extra["dollar_volume_traded"]["SYN02"] = 2e7            # median not above 20M
    data["prices"].iloc[: s - 251, data["prices"].columns.get_loc("SYN03")] = np.nan  # 252
    data["prices"].iloc[: s - 252, data["prices"].columns.get_loc("SYN04")] = np.nan  # 253
    extra["dollar_volume"]["SYN05"] = 1e7                   # only the adjusted version is small
    panel = toy_panel(data)
    m = rule.market_of(panel)
    names = set(m.names[rule.eligible(m, s)])
    assert names == {f"SYN{k:02d}" for k in range(20)} - {"SYN00", "SYN01", "SYN02", "SYN03"}
    adjusted = rule.market_of(panel, "adjusted")
    assert "SYN05" not in set(adjusted.names[rule.eligible(adjusted, s)])
    assert "SYN02" in set(adjusted.names[rule.eligible(adjusted, s)])


def test_floor_of_the_bucket_size():
    days = sessions("2004-01-02", "2005-03-31")
    data = toy_data(days, n_stocks=29)
    panel = toy_panel(data, eval_start=day("2005-02-01"))
    m = rule.market_of(panel)
    s = days.get_loc(day("2005-01-31"))
    cols = rule.eligible(m, s)
    assert len(rule.lowest(m, s, cols, "decile")) == 2      # floor(29 / 10)
    assert len(rule.lowest(m, s, cols, "quintile")) == 5    # floor(29 / 5)


def test_look_ahead_probe_on_made_up_data():
    days = sessions("2004-01-02", "2005-12-30")
    rng = np.random.default_rng(1)
    data = toy_data(days, rng.normal(0, 0.02, (len(days), 30)))
    data["extra"]["dollar_volume_traded"] *= rng.lognormal(0, 1, (len(days), 30))
    data["extra"]["member"] &= rng.random((len(days), 30)) > 0.001
    panel = toy_panel(data, eval_start=day("2005-02-01"))
    signal = functools.partial(rule.weights, hedge=HEDGE)
    for cell in ({"losers": "decile", "weight": "dollar_volume", "window": "w9_4"},
                 {"losers": "quintile", "weight": "equal", "window": "w8_3"}):
        result = probes.lookahead(signal, panel, cell)
        assert result.ok, result.message()
        # the bench's standard note on extras without an 'available' date is expected
        assert not [w for w in result.warnings if "'available' date" not in w]
