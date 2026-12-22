import json
from dataclasses import replace
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bench import engine, stats, tier, validate
from bench.panel import synthetic_panel

GOOD = dict(
    candidate="c", role="alpha", has_published_evidence=True, needs_factors=False, n_cells=12,
    prior_confirmed=True, lag=1, sharpe=1.0, sharpe_lo=0.3, sharpe_hi=1.7, sharpe_2x=0.8,
    alpha_t_benchmark=2.5, dsr=0.97, pbo=0.1, locked_sharpe=0.7, locked_reads=1,
    replications=(tier.Replicated("early", 0.6, 2.0),), plateau_share=0.9, total_excess=1.0,
    year_share=0.3, total_without_best=0.5, tradable_declared=True, whole_share_sharpe=0.9,
    reimpl_correlation=0.999, reimpl_sharpe_gap=0.01,
)


def check(**changes):
    return tier.check(tier.TierInputs(**{**GOOD, **changes}))


def passed(number, **changes):
    return check(**changes)["criteria"][number]["passed"]


def test_all_nine_give_tier_a():
    out = check()
    assert out["tier"] == "A" and out["failed"] == out["missing"] == []
    assert list(out["criteria"]) == list(range(1, 10))
    for c in out["criteria"].values():
        assert c["sentence"].startswith("Passed: ") and c["threshold"] and c["numbers"]
    json.dumps(out, allow_nan=False)


@pytest.mark.parametrize("number, changes, expected", [
    (1, {"prior_confirmed": False}, False), (1, {"prior_confirmed": None}, None),
    # 2: the interval must lie above zero and double cost must stay positive
    (2, {"sharpe_lo": 1e-9}, True), (2, {"sharpe_lo": 0.0}, False),
    (2, {"sharpe_2x": 0.0}, False), (2, {"lag": 0}, False), (2, {"lag": None}, None),
    (2, {"sharpe_lo": float("nan")}, None),
    # 3: alpha t at least 2, or 3 without published evidence
    (3, {"alpha_t_benchmark": 2.0}, True), (3, {"alpha_t_benchmark": 1.9999}, False),
    (3, {"alpha_t_benchmark": None}, None), (3, {"has_published_evidence": False}, False),
    (3, {"has_published_evidence": False, "alpha_t_benchmark": 3.0}, True),
    (3, {"needs_factors": True}, None),
    (3, {"needs_factors": True, "alpha_t_factors": 1.9}, False),
    (3, {"needs_factors": True, "alpha_t_factors": 2.0}, True),
    (3, {"role": "diversifier", "alpha_t_benchmark": 0.0, "mix_gain_lo": 1e-9}, True),
    (3, {"role": "diversifier", "alpha_t_benchmark": 0.0, "mix_gain_lo": 0.0}, False),
    (3, {"role": "diversifier", "alpha_t_benchmark": 0.0}, None),
    (3, {"alpha_t_benchmark": 0.0, "mix_gain_lo": 1.0}, False),  # not a diversifier
    # 4: DSR at least 0.95; PBO at most 0.20 from 8 cells on
    (4, {"dsr": 0.95}, True), (4, {"dsr": 0.9499}, False), (4, {"dsr": None}, None),
    (4, {"pbo": 0.20}, True), (4, {"pbo": 0.2001}, False), (4, {"pbo": None}, None),
    (4, {"n_cells": 8, "pbo": 0.5}, False), (4, {"n_cells": 7, "pbo": 0.5}, True),
    (4, {"n_cells": 4, "pbo": None}, True),
    # 5: same sign and at least half
    (5, {"locked_sharpe": 0.5}, True), (5, {"locked_sharpe": 0.4999}, False),
    (5, {"locked_sharpe": None}, None), (5, {"sharpe": -1.0, "locked_sharpe": -0.4}, False),
    # 6: one unused dataset, same sign, t at least 1.5
    (6, {"replications": (tier.Replicated("a", 0.1, 1.5),)}, True),
    (6, {"replications": (tier.Replicated("a", 0.1, 1.4999),)}, False),
    (6, {"replications": (tier.Replicated("a", -0.5, 2.0),)}, False),
    (6, {"replications": (tier.Replicated("a", -1, -2), tier.Replicated("b", 1, 2))}, True),
    (6, {"replications": (tier.Replicated("a", 0.1, 1.0),
                          tier.Replicated("b", None, None))}, None),
    (6, {"replications": ()}, None),
    # 7
    (7, {"plateau_share": 0.7}, True), (7, {"plateau_share": 7 / 10}, True),
    (7, {"plateau_share": 0.6999}, False), (7, {"year_share": 0.5}, True),
    (7, {"year_share": 0.5001}, False), (7, {"total_without_best": 0.0}, False),
    (7, {"total_excess": -0.1, "year_share": None}, False), (7, {"year_share": None}, None),
    # 8
    (8, {"tradable_declared": False, "whole_share_sharpe": None}, False),
    (8, {"tradable_declared": None}, None), (8, {"whole_share_sharpe": 0.0}, False),
    # 9: correlation at least 0.99, Sharpe within 0.05
    (9, {"reimpl_correlation": 0.99}, True), (9, {"reimpl_correlation": 0.9899}, False),
    (9, {"reimpl_sharpe_gap": 0.05}, True), (9, {"reimpl_sharpe_gap": 0.0501}, False),
    (9, {"reimpl_sharpe_gap": -0.2}, False), (9, {"reimpl_correlation": None}, None),
])
def test_boundaries(number, changes, expected):
    assert passed(number, **changes) is expected


@pytest.mark.parametrize("changes, expected", [
    ({"reimpl_correlation": None}, "B"),                        # missing is never a pass for A
    ({"dsr": 0.1}, "B"),
    ({"alpha_t_benchmark": 0.0}, "B"),                          # 6 holds
    ({"replications": ()}, "B"),                                # 3 holds
    ({"alpha_t_benchmark": 0.0, "replications": ()}, "C"),
    ({"prior_confirmed": None}, "C"), ({"sharpe_lo": -0.1}, "C"),
    ({"locked_sharpe": None}, "C"), ({"plateau_share": 0.1}, "C"),
    ({"tradable_declared": None}, "C"),
])
def test_tier_rule(changes, expected):
    assert check(**changes)["tier"] == expected


def test_programme_trials_are_reported_but_do_not_gate():
    text = check(dsr_programme=0.5, n_trials_programme=80)["criteria"][4]
    assert text["passed"] is True and "80 trials of the programme" in text["sentence"]


def test_unknown_role_is_refused():
    with pytest.raises(ValueError, match="role"):
        check(role="hedge")


# ------------------------------------------------------------------- from engine results
DAYS = pd.bdate_range("2008-01-02", "2019-12-31")
GRID = {"lookback": [21, 63, 126, 189], "top": [1, 2]}


def momentum(panel, lookback, top):
    score = panel.prices.pct_change(lookback, fill_method=None)
    weight = (score.rank(axis=1, ascending=False) <= top).astype(float) / top
    return weight.resample("W-FRI").last().reindex(panel.prices.index).dropna()


@pytest.fixture(scope="module")
def results():
    rng = np.random.default_rng(3)
    steps = rng.normal(0.0006, 0.01, (len(DAYS), 3))
    prices = pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), DAYS, ["SYNA", "SYNB", "SYNC"])
    rf = pd.Series(0.0001, DAYS)

    def run(start, end):
        panel = synthetic_panel(prices.loc[:end], rf.loc[:end], eval_start=start)
        return engine.run_grid(panel, momentum, GRID, engine.Costs(bps=5.0), cash="tbill",
                               info=None)

    return run(DAYS[250], "2017-12-31"), run("2018-01-01", None), run(DAYS[250], "2012-12-31")


def prereg(**changes):
    base = dict(id="demo", role="alpha", published_evidence=["x"], factors=["mkt", "smb"],
                headline="grid_average", grid=GRID, costs={"bps": 5.0}, mix=None,
                replication=[SimpleNamespace(name="early"), SimpleNamespace(name="abroad")])
    return SimpleNamespace(**{**base, **changes})


def factor_frame(index):
    rng = np.random.default_rng(9)
    return pd.DataFrame(rng.normal(0, 0.005, (len(index), 2)), index, ["smb", "mkt"])


def test_from_results_computes_every_number(results):
    dev, locked, early = results
    pre = prereg()
    head = validate.headline(pre, dev)
    whole = replace(dev.average)
    whole.comparison = {}  # what marks the result of run_shares
    bench = pd.Series(np.random.default_rng(4).normal(0.0004, 0.01, len(DAYS)), DAYS)
    inputs = tier.from_results(
        pre, head, dev, benchmark=bench, factors=factor_frame(DAYS), prior_confirmed=True,
        tradable_declared=True, locked=locked.average, replications={"early": early.average},
        shares=whole, reimplementation=replace(head), n_trials_own=40)
    excess = head.daily["excess"]
    assert inputs.sharpe == pytest.approx(stats.sharpe(excess)["sharpe"])
    assert inputs.sharpe_lo < inputs.sharpe < inputs.sharpe_hi
    assert inputs.sharpe_2x < inputs.sharpe
    assert inputs.alpha_t_benchmark == pytest.approx(stats.newey_west_alpha(
        excess, bench.reindex(excess.index) - 0.0001)["t_alpha"])
    assert inputs.alpha_t_factors is not None
    assert inputs.n_trials == 40  # the registered trials set the hurdle, not the 8 cells
    by_cell = [stats.sharpe(dev.excess[c])["sharpe"] for c in dev.excess]
    assert inputs.dsr == pytest.approx(stats.dsr(excess, by_cell, n_trials=40)["dsr"])
    assert inputs.dsr < stats.dsr(excess, by_cell)["dsr"]
    assert inputs.n_cells == 8 and 0 <= inputs.pbo <= 1
    assert inputs.locked_sharpe == pytest.approx(
        stats.sharpe(locked.average.daily["excess"])["sharpe"])
    first, second = inputs.replications
    assert (first.name, second.name, second.t) == ("early", "abroad", None) and first.t > 0
    assert inputs.reimpl_correlation == pytest.approx(1.0) and inputs.reimpl_sharpe_gap == 0
    out = tier.check(inputs)
    assert out["criteria"][9]["passed"] is True
    json.dumps(out, allow_nan=False)


def test_from_results_leaves_missing_evidence_missing(results):
    dev = results[0]
    pre = prereg(factors=[], grid=GRID)
    head = validate.headline(pre, dev)
    inputs = tier.from_results(pre, head, dev, benchmark=pd.Series(
        np.random.default_rng(4).normal(0.0004, 0.01, len(DAYS)), DAYS),
        prior_confirmed=None, tradable_declared=None)
    out = tier.check(inputs)
    assert out["tier"] == "C" and {1, 5, 6, 8, 9} <= set(out["missing"])
    assert inputs.n_trials == 8 and inputs.dsr_programme is None


def test_from_results_adds_a_diversifier_to_its_base(results):
    dev = results[0]
    pre = prereg(role="diversifier", factors=[], mix={"rule": "inverse_vol"})
    head = validate.headline(pre, dev)
    noise = np.random.default_rng(5).normal(0.0002, 0.01, len(DAYS))
    base = pd.Series(noise, DAYS)
    inputs = tier.from_results(pre, head, dev, benchmark=base, base=base, prior_confirmed=True,
                               tradable_declared=True)
    assert inputs.mix_gain_lo <= inputs.mix_gain <= inputs.mix_gain_hi
    fixed = tier.from_results(
        prereg(role="diversifier", factors=[], mix={"rule": "fixed", "weight": 1.0}), head, dev,
        benchmark=base, base=base, prior_confirmed=True, tradable_declared=True)
    want = stats.sharpe(head.daily["excess"])["sharpe"] - stats.sharpe(
        base.reindex(head.daily.index))["sharpe"]
    assert fixed.mix_gain == pytest.approx(want)


def test_from_results_refuses_what_was_not_preregistered(results):
    dev = results[0]
    head = validate.headline(prereg(), dev)
    bench = pd.Series(0.0, DAYS) + np.random.default_rng(1).normal(0, 0.01, len(DAYS))
    args = dict(benchmark=bench, prior_confirmed=True, tradable_declared=True)
    with pytest.raises(ValueError, match="replication"):
        tier.from_results(prereg(), head, dev, replications={"cherry": dev.average}, **args)
    with pytest.raises(ValueError, match="pre-registered ones"):
        tier.from_results(prereg(), head, dev, factors=factor_frame(DAYS)[["mkt"]], **args)
    with pytest.raises(ValueError, match="headline is walk_forward"):
        tier.from_results(prereg(headline="walk_forward"), head, dev, **args)
    with pytest.raises(ValueError, match="every day"):
        tier.from_results(prereg(), head, dev, **{**args, "benchmark": bench.iloc[:-800]})
    with pytest.raises(ValueError, match="start after"):
        tier.from_results(prereg(), head, dev, locked=dev.average, **args)
    with pytest.raises(ValueError, match="not the pre-registered grid"):
        tier.from_results(prereg(grid={"lookback": [21], "top": [1]}), head, dev, **args)
