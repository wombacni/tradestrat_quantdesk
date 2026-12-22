"""January windows, the statistics per January and the falsifiers, by hand."""

import numpy as np
import pandas as pd
import pytest
from bench import engine

from tests_muni_cef_january import rule, windows
from tests_muni_cef_january.tests import toy


def test_window_is_from_the_fifth_last_fill_day_to_tau_january():
    days = toy.sessions("2007-12-03", "2009-02-27")
    labels = windows.january_labels(days)
    first = labels[labels == "2008"].index
    assert (first[0], first[-1]) == (toy.day("2007-12-24"), toy.day("2008-01-31"))
    assert first.equals(days[(days >= "2007-12-24") & (days <= "2008-01-31")])
    second = labels[labels == "2009"].index
    assert (second[0], second[-1]) == (toy.day("2008-12-24"), toy.day("2009-01-30"))
    assert sorted(labels.unique()) == ["2008", "2009"]


def test_incomplete_windows_are_left_out():
    # starts after S of January 2008, ends before tau(January 2010)
    days = toy.sessions("2007-12-26", "2010-01-20")
    assert sorted(windows.january_labels(days).unique()) == ["2009"]


def test_january_statistics_by_hand():
    days = toy.sessions("2007-12-03", "2009-02-27")
    excess = pd.Series(0.0, index=days)
    excess.loc["2008-01-02"], excess.loc["2008-01-03"] = 0.02, 0.01    # 2008
    excess.loc["2009-01-02"] = -0.01                                    # 2009
    s = windows.january_stats(excess, windows.january_labels(days))
    a, b = 1.02 * 1.01 - 1, -0.01
    mean = (a + b) / 2
    sd = np.std([a, b], ddof=1)
    assert s["n_windows"] == 2 and s["returns"]["2008"] == pytest.approx(a)
    assert s["mean"] == pytest.approx(mean) and s["t"] == pytest.approx(mean / sd * np.sqrt(2))
    assert s["share_positive"] == 0.5
    assert s["largest"] == "2008" and s["outside_log"] == 0.0
    assert s["largest_share"] == pytest.approx(np.log(1 + a) / (np.log(1 + a) + np.log(1 + b)))


def test_entry_cost_of_the_fifth_last_cells_is_inside_the_window():
    """Flat prices: the January return is minus the costs of entry (on S) and exit."""
    days = toy.sessions("2006-01-03", "2008-03-31")
    panel = toy.panel(toy.flat(days, ["SYNA", toy.HEDGE]))
    weights = rule.signal(panel, "all", "fifth_last", 1.0)
    result = engine.run_weights(panel, weights, engine.Costs(15.0, borrow_bps=0.0,
                                                             financing_spread=0.0),
                                cash="tbill", info=None)
    excess = result.daily["excess"]
    assert excess.loc["2007-12-24"] == pytest.approx(-0.003)
    jan = excess.loc["2007-12-24":"2008-01-31"]
    assert np.prod(1 + jan) - 1 == pytest.approx((1 - 0.003) ** 2 - 1)
    other = excess.drop(jan.index)
    assert (other == 0).all()


def _jan(mean, t):
    return {"mean": mean, "t": t, "n_windows": 12}


def test_falsifiers():
    assert not windows.falsifier_development(_jan(0.02, 2.0))["falsified"]
    assert windows.falsifier_development(_jan(0.02, 1.99))["falsified"]
    assert windows.falsifier_development(_jan(-0.02, -3.0))["falsified"]
    assert windows.falsifier_development(_jan(0.0, np.nan))["falsified"]
    assert not windows.falsifier_locked(_jan(0.01, 0.5), 0.02)["falsified"]
    assert windows.falsifier_locked(_jan(0.0099, 0.5), 0.02)["falsified"]
    assert windows.falsifier_locked(_jan(0.0, 0.0), -0.02)["falsified"]
    assert not windows.falsifier_state_funds(_jan(0.02, 1.5))["falsified"]
    assert windows.falsifier_state_funds(_jan(0.02, 1.49))["falsified"]
    assert not windows.falsifier_state_funds(_jan(-0.02, -5))["same_sign_and_t"]
    assert windows.mean_is_positive(_jan(1e-9, 0)) and not windows.mean_is_positive(_jan(0.0, 0))
