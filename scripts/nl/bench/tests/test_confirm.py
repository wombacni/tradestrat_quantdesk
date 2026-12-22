"""Amendment A9: one confirmatory p-value per candidate, by role."""

from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
import statsmodels.api as sm
from bench import confirm, stats, validate

DAYS = pd.bdate_range("2009-01-01", "2018-12-31")
RF = 0.0001


def head(excess, index=DAYS, ppy=252, kind="grid_average"):
    daily = pd.DataFrame(0.0, index, list(validate.DAILY_COLUMNS))
    daily["excess"], daily["rf"] = excess, RF
    for column in ("net", "net_2x", "pre", "gross"):
        daily[column] = excess + RF
    return validate.Headline(kind, daily, None, {}, "synthetic", ppy, 1)


def pre(role, **more):
    return SimpleNamespace(id="demo", role=role, headline="grid_average", benchmark="SPY", **more)


def series(seed=0, edge=0.0, index=DAYS):
    rng = np.random.default_rng(seed)
    market = pd.Series(rng.normal(0.0004, 0.01, len(index)), index)
    return market, edge + 0.6 * market + rng.normal(0, 0.005, len(index))


@pytest.mark.parametrize("edge", [0.0003, 0.0, -0.0003])
def test_one_sided_p_against_statsmodels(edge):
    market, x = series(edge=edge)
    got = confirm.confirmatory_p(pre("alpha"), head(x), benchmark=market + RF)
    fit = sm.OLS(x, sm.add_constant(market)).fit(
        cov_type="HAC", use_t=True, cov_kwds={"maxlags": stats.default_lags(len(x)),
                                              "use_correction": True})
    t = fit.tvalues.iloc[0]
    assert got["t"] == pytest.approx(t, abs=1e-8)
    want = fit.pvalues.iloc[0] / 2 if t > 0 else 1 - fit.pvalues.iloc[0] / 2
    assert got["p"] == pytest.approx(want, abs=1e-10)
    assert (got["p"] < 0.5) == (t > 0)


def test_market_exposure_alone_is_not_confirmed():
    """Why A9 does not use the p of the mean: holding the market passes that one."""
    market = pd.Series(np.random.default_rng(1).normal(0.0008, 0.01, len(DAYS)), DAYS)
    x = 0.8 * market + np.random.default_rng(2).normal(0, 0.002, len(DAYS))
    assert stats.mean_t(x)["t"] > 2.5
    assert confirm.confirmatory_p(pre("diversifier"), head(x), spy=market + RF)["p"] > 0.05


def test_the_weakest_of_several_benchmarks_counts():
    market, x = series(edge=0.0004)
    other = x - 0.0001 + np.random.default_rng(5).normal(0, 0.004, len(DAYS))
    got = confirm.confirmatory_p(pre("alpha"), head(x), benchmark={
        "SPY": market + RF, "equal weight": other + RF})
    assert len(got["tests"]) == 2
    assert got["p"] == max(t["p"] for t in got["tests"]) and got["against"] == "equal weight"


def test_the_role_decides_the_test():
    market, x = series()
    for role, wrong in (("alpha", {"spy": market}), ("diversifier", {"benchmark": market}),
                        ("alpha", {}), ("diversifier", {}),
                        ("diversifier", {"spy": market, "benchmark": market})):
        with pytest.raises(ValueError, match=f"role {role}"):
            confirm.confirmatory_p(pre(role), head(x), **wrong)
    with pytest.raises(ValueError, match="pre-registered headline"):
        confirm.confirmatory_p(pre("alpha"), head(x, kind="walk_forward"), benchmark=market)
    with pytest.raises(ValueError, match="no value"):
        confirm.confirmatory_p(pre("alpha"), head(x), benchmark=market.iloc[5:])


def test_only_the_development_path_is_accepted():
    market, x = series()
    path = replace(head(x), dataset="some_ds", candidate="demo", settings={"kind": "locked"})
    with pytest.raises(ValueError, match="from a dev panel"):
        confirm.confirmatory_p(pre("alpha", dataset="some_ds", costs={}, cash="tbill"), path,
                               benchmark=market)


def test_crypto_is_compounded_onto_sessions_before_spy():
    every_day = pd.date_range("2015-01-01", "2018-12-31")
    x = pd.Series(np.random.default_rng(0).normal(0.001, 0.02, len(every_day)), every_day)
    spy = series(index=DAYS)[0]
    got = confirm.confirmatory_p(pre("diversifier"), head(x, every_day, 365), spy=spy)
    sessions = validate.onto_sessions(head(x, every_day, 365), DAYS)
    assert got["n_obs"] == len(sessions.daily) < len(every_day)


def test_the_programme_needs_every_candidate():
    ids = [f"c{i}" for i in range(13)]
    rows = [{"id": i, "role": "alpha", "against": "SPY", "t": 0.0, "p": p}
            for i, p in zip(ids, [0.001, 0.012, 0.03, *[0.5] * 9], strict=False)]
    stopped = confirm.stopped_early(SimpleNamespace(id="c12", role="alpha"), "gate not passed")
    assert stopped["p"] == 1.0
    table = confirm.programme([*rows, stopped], ids)
    # Benjamini-Hochberg by hand: k q / 13 = 0.0077, 0.0154, 0.0231
    assert table["rejected"].tolist() == [True, True] + [False] * 11
    assert table["p_adjusted"].iloc[0] == pytest.approx(0.013)
    with pytest.raises(ValueError, match="missing \\['c12'\\]"):
        confirm.programme(rows, ids)
    with pytest.raises(ValueError, match="one result per candidate"):
        confirm.programme([*rows, stopped, stopped], ids)
