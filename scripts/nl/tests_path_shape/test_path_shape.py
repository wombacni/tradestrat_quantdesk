"""Tests of path_shape on made-up prices (no real data, no registry row). The estimator's solver,
rules R1 and R2 and the book rule are imported and tested with their own tests.

    <python> -m pytest -q scripts/nl/tests_path_shape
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

from bench import engine, prereg  # noqa: E402
from tests_learned_weights import rule as base  # noqa: E402

from tests_path_shape import report, rule, run_locked, run_replication  # noqa: E402

PRIORS = (60, 240, 960)
BENCH = report.BENCH_MADE_UP
PRE = prereg.load(report.CANDIDATE)      # read before the tests point the bench elsewhere


@pytest.fixture(autouse=True)
def _no_registry(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))


@pytest.fixture(scope="module")
def panel():
    return report.made_up_us()


@pytest.fixture(scope="module")
def built(panel):
    return rule.us_books(panel, PRIORS, BENCH)


def test_twelve_cumulative_returns_of_a_known_path():
    days = pd.bdate_range("2018-01-01", "2020-12-31")
    names = np.array(["A", "B", "C"], dtype=str)
    step = np.array([0.001, -0.0005, 0.0002])
    close = 100 * np.exp(np.arange(len(days))[:, None] * step)
    ends = pd.Series(np.arange(len(days)), index=days).groupby([days.year, days.month]).max()
    market = base.Market(days=days, names=names, close=close, bench=close[:, 0],
                         decisions=ends.to_numpy(), ok=np.ones((len(ends), 3), dtype=bool),
                         member=np.ones((len(days), 3), dtype=bool))
    cross = rule.cross_sections(market)[-1]
    d = len(ends) - 1
    m = market.decisions[d - 12 : d + 1]
    for k in range(1, 13):
        assert np.allclose(cross.cr[:, k - 1], close[m[k]] / close[m[0]] - 1.0)
    assert cross.row == m[12]
    mom = close[cross.row - 21] / close[cross.row - 252] - 1.0
    assert np.allclose(cross.mom, base.unit_rank(mom))
    # ranks: A rises most, B least on every horizon
    x = cross.z[:, :12]
    assert np.allclose(x[0], np.sqrt(12) / 3) and np.allclose(x[1], -np.sqrt(12) / 3)
    assert np.allclose(cross.z[:, 12:], (x**2 - 1) * np.sqrt(5) / 2)
    # one missing close in the last 253 sessions takes the stock out
    close[cross.row - 5, 1] = np.nan
    assert list(rule.cross_sections(market)[-1].cols) == [0, 2]


def test_features_have_mean_zero_and_unit_spread():
    cr = np.random.default_rng(1).normal(size=(2000, 12))
    z = rule.features(cr)
    assert np.allclose(z.mean(axis=0), 0, atol=1e-6)
    assert np.allclose(z.std(axis=0), 1, atol=2e-3)


def test_purge_and_fit_use_only_the_past(built):
    model = built[1]
    market, crosses = model["market"], model["crosses"]
    table = {t["row"]: t for t in model["moments"]}
    rows = sorted(table)
    for variant, fitted in model["fits"].items():
        assert fitted[0]["date"] == pd.Timestamp("2014-12-31")
        for fit in fitted:
            used = [r for r in rows if market.days[r] >= rule.VARIANTS[variant][0]
                    and table[r]["end"] <= fit["row"]]
            assert fit["months"] == len(used) and market.days[used[-1]] == fit["last_month"]
            later = [r for r in rows if r > used[-1]]
            assert not later or table[later[0]]["end"] > fit["row"]
            assert fit["last_month"].month <= 10 or fit["last_month"].year < fit["date"].year
    assert model["fits"]["prior"][0]["first_month"] >= pd.Timestamp("2012-01-31")
    assert model["fits"]["store"][0]["months"] > model["fits"]["prior"][0]["months"]
    # changing every close after the fit date leaves that fit unchanged
    fit = model["fits"]["prior"][1]
    changed = market.close.copy()
    changed[fit["row"] + 1 :] *= np.random.default_rng(3).uniform(0.5, 2.0,
                                                                   changed[fit["row"] + 1 :].shape)
    from dataclasses import replace
    other = replace(market, close=changed, feature_close=changed)
    before = replace(market, feature_close=market.close)
    a = rule.fits(before, rule.cross_sections(before), PRIORS)[1]
    b = rule.fits(other, rule.cross_sections(other), PRIORS)[1]
    assert a["date"] == b["date"] == fit["date"]
    assert all(np.array_equal(a["weights"][m], b["weights"][m]) for m in PRIORS)
    assert crosses


def test_the_forecast_uses_the_latest_earlier_fit(built):
    model = built[1]
    market = model["market"]
    for cross, scores in model["scored"][::7]:
        day = market.days[cross.row]
        fit = [f for f in model["fits"]["prior"] if f["date"] <= day][-1]
        assert np.allclose(scores["prior_60"], cross.z @ fit["weights"][60])


def test_holding_band(built):
    books, model = built
    market, scored = model["market"], model["scored"]
    held = model["held"]["prior_60"]
    for k in range(1, len(held)):
        cross, scores = scored[k]
        ranked = base.ranking(market.names, cross.cols, scores["prior_60"])
        place = {int(c): i for i, c in enumerate(ranked, start=1)}
        kept = set(held[k - 1][1]) & set(held[k][1])
        assert all(place[c] <= 150 for c in kept)
        assert all(c in kept or place.get(c, 999) > 150 for c in held[k - 1][1])
        assert len(held[k][1]) == 50
    w = books["prior_60"].iloc[0]
    assert np.isclose(w.sum(), 1.0) and (w[w > 0] == 0.02).all()
    assert rule.BOOK == {"names": 50, "keep": 150}


def test_lag_one_fills_at_the_next_close(panel, built):
    books = built[0]
    got = engine.run_weights(panel, books["mom"], engine.Costs(bps=5), cash="tbill", lag=1,
                             missing="hold", delisting={"*": -0.3}, info=None, register=False)
    first = books["mom"].index[0]
    traded = got.daily.index[got.daily["turnover"] > 0][0]
    days = panel.prices.index
    assert traded == days[days.get_loc(first) + 1]


def test_no_look_ahead_and_the_probe_reacts(panel):
    got = report.probe(panel, PRIORS, BENCH, cuts=3)
    assert got["ok"], got["message"]


def test_the_whole_locked_path_and_books(panel, built, tmp_path):
    out = run_locked.run_period(panel, PRE, team="t", purpose="locked", bench=BENCH)
    assert not out["books"]["errors"]
    assert out["registry_rows"] >= 3 + 5
    verdict = run_locked.judge(out)
    assert verdict["outcome"]
    assert out["rank_correlations"]["months"] >= 30
    assert set(out["weights"]["variants"]) == {"prior", "linear", "store"}
    assert len(out["weights"]["variants"]["linear"]["by_prior"]["60"]["share_mean"]) == 12


def test_industry_path_and_weights_round_trip(built):
    model = built[1]
    block = report.weights_block(model, PRIORS)
    table = run_replication.weights_from_json(block, PRIORS)
    assert np.allclose(table.to_numpy(),
                       model["tables"]["prior"][table.columns].to_numpy())
    out = run_replication.run_industries(run_replication.made_up_industries(), PRE, table,
                                         team="t")
    assert out["months"] > 300 and out["weights_dated"] == "2014-12-31"


def test_foreign_smoke():
    run_replication.smoke_test(PRE, "foreign")
