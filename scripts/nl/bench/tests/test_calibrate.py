"""The calibration's fast judgement equals the real chain (run_grid, headline, from_results,
check), its seeds and planted Sharpes are what they say, and the report adds up."""

import dataclasses
import math

import numpy as np
import pandas as pd
import pytest
from bench import calibrate as cal
from bench import tier

# a shorter population run: only the planted truth depends on it, and it is used consistently
POP = 100


def test_fast_path_equals_the_real_engine(capsys):
    """20 candidates, every family and variant, both roles, all three headlines."""
    settings = [cal.Setting("B", 8, None, n=14), cal.Setting("C", 8, None, n=6)]
    largest = {}
    count = 0
    for setting in settings:
        for i in range(setting.n):
            c = cal.draw(setting, i, years_locked=2, years_replication=5, pop_paths=POP)
            res = cal.compare(c, "diversifier" if i % 2 else "alpha")
            assert res["decisions_differ"] == 0, (setting.name, i, c.family, c.variant)
            for key, gap in res["gaps"].items():
                largest[key] = max(largest.get(key, 0.0), gap)
            count += 1
    assert count == 20
    worst = max(largest, key=largest.get)
    with capsys.disabled():
        print(f"\n  largest engine-fast difference over {count} candidates: "
              f"{largest[worst]:.2e} ({worst})")
    assert largest[worst] < 1e-8, largest


def test_a_flat_year_is_exactly_flat_on_both_sides():
    """A rule out of the market for a year: rounding noise of +-1e-16 left in the fast path gave
    the mix an inverse volatility of 1e16, unlike the engine (found by scenario F)."""
    c = cal.draw(cal.Setting("F", 15, None, n=420), 60, pop_paths=POP)
    x = cal.paths_of(c)["cheating"].excess
    assert (x.rolling(252).max() - x.rolling(252).min() == 0).any()
    res = cal.compare(c, "diversifier")
    assert res["decisions_differ"] == 0 and max(res["gaps"].values()) < 1e-8, res["gaps"]


def test_binding_bar_is_that_of_tier_py_under_amendment_a4():
    setting = cal.Setting("D", 10, 1.0, "plateau", n=7)
    rows, direct = [], []
    for i in range(7):
        c = cal.draw(setting, i, pop_paths=POP)
        rows += cal.rows_of(setting, i, c, cal.judge(c, "alpha"), 0.0)
        inputs = cal.fast_inputs(c, "alpha")
        direct += [tier.check(dataclasses.replace(v, pbo_gate=h != "grid_average"))["tier"] == "A"
                   for h, v in inputs.items()]
    f = pd.DataFrame(rows)
    assert list(cal.flags(f)["Abind"]) == direct
    assert list(f.headline[:3]) == list(cal.HEADLINES)


@pytest.mark.parametrize("scenario, sharpe, shape", [
    ("D", 0.5, "plateau"), ("D", 0.8, "hill"), ("E", 0.3, "plateau"), ("E", 0.0, "plateau"),
    ("A", 0.0, "plateau"),
])
def test_planted_sharpe_is_that_of_the_grid_average(scenario, sharpe, shape):
    setting = cal.Setting(scenario, 6, sharpe, shape, n=7)
    for i in range(3):
        c = cal.draw(setting, i, years_locked=1, years_replication=1, pop_paths=POP)
        assert c.truth["average_sharpe"] == pytest.approx(sharpe, abs=1e-12)
        if shape == "hill":
            assert c.truth["sharpe"].max() > c.truth["sharpe"].min() > 0


def test_seeds_are_deterministic_and_distinct():
    settings = cal.all_settings()
    keys = {(tuple(cal.seed_of(s, i).spawn_key)) for s in settings for i in (0, 1, s.n - 1)}
    assert len(keys) == 3 * len(settings)
    a, b = (cal.draw(settings[0], 3, 1, 1, pop_paths=POP) for _ in range(2))
    pd.testing.assert_frame_equal(a.dev.excess, b.dev.excess)
    assert len({s.name for s in settings}) == len(settings)
    assert sum(len(m) for _, _, m in cal.chunks()) == sum(s.n for s in settings)
    by_scenario = {k: min(s.n for s in settings if s.scenario == k) for k in "ABCDE"}
    assert by_scenario["A"] >= 3000 and min(by_scenario.values()) >= 1000


def test_flags_and_wilson():
    lo, hi = cal.wilson(0, 100)
    assert lo == 0 and hi == pytest.approx(0.0370, abs=1e-4)
    lo, hi = cal.wilson(50, 100)
    assert (lo, hi) == pytest.approx((0.4038, 0.5962), abs=1e-4)
    row = {"c2": 1, "c3": 1, "c4": 0, "c5": 1, "c6": 1, "c7": 1, "lo": 0.1, "sharpe_2x": 0.2,
           "alpha_t": 2.5, "mix_lo": -0.1, "dsr": 0.97, "pbo": 0.5, "plateau": 1.0, "total": 0.3,
           "year_share": 0.2, "without_best": 0.1, "tier": "B"}
    f = cal.flags(pd.DataFrame([row, {**row, "pbo": math.nan, "c4": 1, "tier": "A"}]))
    assert list(f["A"]) == [False, True] and list(f["AB"]) == [True, True]
    assert list(f["no4"]) == [True, True] and list(f["no2"]) == [False, True]
    assert list(f["noPBO"]) == [True, True] and list(f["noDSR"]) == [False, True]
    assert list(f["alpha3"]) == [False, False] and list(f["stat"]) == [False, True]


def test_judged_rows_agree_with_the_thresholds():
    setting = cal.Setting("D", 10, 1.0, "plateau", n=7)
    rows = []
    for i in range(4):
        c = cal.draw(setting, i, pop_paths=POP)
        rows += cal.rows_of(setting, i, c, cal.judge(c, "alpha"), 0.0)
    f = pd.DataFrame(rows)
    ind = cal.flags(f)
    np.testing.assert_array_equal(ind["c2"], ind["ci"] & ind["cost2x"])
    np.testing.assert_array_equal(ind["c3"], ind["alpha2"])
    many = f.pbo.notna()
    np.testing.assert_array_equal(ind["c4"][many], (ind["dsr"] & ind["pbo"])[many])
    np.testing.assert_array_equal(ind["c4"][~many], ind["dsr"][~many])
    np.testing.assert_array_equal(ind["c7"], ind["plat"] & ind["year"] & ind["best10"])
    assert set(f.headline) == set(cal.HEADLINES)
    assert (f[f.headline == "cheating"].pbo.isna()).all()
    assert tier.PBO_MAX == 0.20 and tier.DSR_MIN == 0.95  # the frozen bar
