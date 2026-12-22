"""Small tests of the eq_composite re-implementation, on made-up numbers only."""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reimpl_eq_composite as R  # noqa: E402

MONTHS = pd.date_range("2006-01-31", periods=24, freq="ME")


def made_up(n: int = 5, seed: int = 1) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    return pd.DataFrame(rng.normal(0.01, 0.05, (len(MONTHS), n)), index=MONTHS)


def test_rule_lists_match_the_text():
    assert len(R.GROUPS) == 10 and len(R.JKP_NAMES) == 21 and len(R.OSAP_NAMES) == 21
    assert not {"Beta", "BetaFP"} & set(R.OSAP_NAMES)
    assert sorted(R.SETS["all_ten"]) == sorted(R.GROUPS)


def test_costs():
    assert R.monthly_cost(R.SETS["all_ten"]) == pytest.approx(2.05 * 0.001 / 12)
    assert R.monthly_cost(R.SETS["price_five"]) == pytest.approx(3.6 * 0.001 / 12)
    assert R.monthly_cost(R.SETS["fundamental_five"]) == pytest.approx(0.5 * 0.001 / 12)


def test_monthly_weights_are_equal():
    assert np.allclose(R.group_weights(made_up(), "monthly"), 0.2)


def test_quarterly_weights_equal_quarter_start_wealth():
    r = made_up()
    w = R.group_weights(r, "quarterly")
    assert np.allclose(w[w.index.month.isin([1, 4, 7, 10])], 0.2)
    quarter = r.index.to_period("Q")
    wealth = (1 + r).groupby(quarter).cumprod().mean(axis=1)
    expected = wealth / wealth.groupby(quarter).shift(1).fillna(1.0) - 1
    pd.testing.assert_series_equal((w * r).sum(axis=1), expected, check_freq=False)


@pytest.mark.parametrize("reset", R.RESETS)
def test_weights_do_not_look_ahead(reset):
    r = made_up()
    changed = r.copy()
    changed.iloc[10:] = made_up(seed=7).iloc[10:]
    a, b = R.group_weights(r, reset), R.group_weights(changed, reset)
    pd.testing.assert_frame_equal(a.iloc[:11], b.iloc[:11])


def test_jkp_long_leg_follows_the_sign():
    cols = pd.MultiIndex.from_product([R.JKP_NAMES, [1, 2, 3]])
    ports = pd.DataFrame(np.tile([1.0, 2.0, 3.0], (2, len(R.JKP_NAMES))), columns=cols)
    legs = R.jkp_long_legs(ports)
    assert (legs["ret_12_1"] == 3).all() and (legs["beta_60m"] == 1).all()
    assert all((legs[n] == (3 if s > 0 else 1)).all() for n, s in R.JKP_SIGN.items())


def test_osap_long_leg_is_the_mean_of_three_deciles():
    deciles = [f"{i:02d}" for i in range(1, 11)]
    cols = pd.MultiIndex.from_product([R.OSAP_NAMES, deciles])
    values = np.tile(np.arange(1.0, 11.0), (2, len(R.OSAP_NAMES)))
    ports = pd.DataFrame(values, columns=cols)
    assert (R.osap_long_legs(ports) == 9.0).all().all()
    ports.loc[0, ("BM", "09")] = np.nan  # a missing decile is not silently averaged away
    assert np.isnan(R.osap_long_legs(ports).loc[0, "BM"])


def test_active_series_on_constant_returns():
    months = MONTHS[:6]
    legs = {"jkp": pd.DataFrame(0.02, index=months, columns=R.JKP_NAMES),
            "osap": pd.DataFrame(0.03, index=months, columns=R.OSAP_NAMES)}
    market = {"jkp": pd.Series(0.01, index=months), "osap": pd.Series(0.01, index=months)}
    cells = R.build_cells(legs, market, pd.Series(0.002, index=months))
    assert len(cells) == 12
    for name, c in cells.items():
        groups, source, _ = name.split("|")
        gross = 0.01 if source == "jkp" else 0.02
        assert np.allclose(c["gross"], gross)
        assert np.allclose(c["net"], gross - R.monthly_cost(R.SETS[groups]))


@pytest.mark.parametrize("lags", [0, 4, 12])
def test_newey_west_matches_statsmodels(lags):
    sm = pytest.importorskip("statsmodels.api")
    rng = np.random.default_rng(3)
    x = rng.normal(0, 0.04, 156)
    y = 0.001 + 0.1 * x + rng.normal(0, 0.01, 156)
    fit = sm.OLS(y, sm.add_constant(x)).fit(cov_type="HAC",
                                           cov_kwds={"maxlags": lags, "use_correction": False})
    alpha, t, beta = R.newey_west(y, x, lags)
    assert (alpha, t, beta) == pytest.approx((fit.params[0], fit.tvalues[0], fit.params[1]))
