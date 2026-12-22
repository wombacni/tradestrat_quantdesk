import json
import time

import numpy as np
import pandas as pd
import pytest

from quantdesk import research, validation
from quantdesk.validation import (
    combo_key,
    deflated_sharpe,
    expected_max_sharpe,
    make_folds,
    plateau_report,
    plateau_scores,
    probabilistic_sharpe,
    psr_from_stats,
    select,
    sharpe_ci,
    validate,
    walk_forward,
)

GRID = {"a": [1, 2, 3, 4, 5], "b": [10, 20, 30, 40, 50]}
COMBOS = research._grid(GRID)

# a 5x5 Sharpe surface: an isolated spike at (a=1, b=10), a broad plateau at a,b in the top 3x3
SURFACE = np.zeros((5, 5))
SURFACE[2:, 2:] = 1.5
SURFACE[0, 0], SURFACE[0, 1], SURFACE[1, 0] = 3.0, -1.0, -1.0


def _surface_value(c):
    return SURFACE[GRID["a"].index(c["a"]), GRID["b"].index(c["b"])]


def _matrix(n=2016, seed=0, drift=None):
    """Return matrix over the 5x5 grid: common noise plus small idiosyncratic noise."""
    rng = np.random.default_rng(seed)
    idx = pd.bdate_range("2010-01-01", periods=n)
    common = rng.normal(0, 0.01, n)
    cols = {}
    for c in COMBOS:
        mu = (drift(c) if drift else 0.0) * 0.01 / np.sqrt(252)
        cols[combo_key(c)] = mu + common + rng.normal(0, 0.002, n)
    return pd.DataFrame(cols, index=idx)


# ------------------------------------------------------------------- walk-forward

def test_folds_are_consecutive_embargoed_and_non_overlapping():
    idx = pd.bdate_range("2010-01-01", "2017-12-31")
    folds = make_folds(idx, train_years=3, test_years=1, embargo_days=7)
    assert len(folds) == 5
    for f in folds:
        assert f["test_lo"] - f["train_hi"] == 7                 # embargo, in trading rows
        assert idx[f["train_lo"]] >= idx[f["test_lo"]] - pd.DateOffset(years=3, days=5)
        assert idx[f["test_lo"]].year == idx[f["test_hi"] - 1].year
    for f, g in zip(folds, folds[1:], strict=False):
        assert f["test_hi"] == g["test_lo"]                      # consecutive, no overlap
    assert idx[folds[0]["test_lo"]] == pd.Timestamp("2013-01-01")
    exp = make_folds(idx, 3, 1, expanding=True, embargo_days=0)
    assert all(f["train_lo"] == 0 and f["test_lo"] == f["train_hi"] for f in exp)


def test_stitched_series_covers_exactly_the_test_spans():
    m = _matrix(drift=_surface_value)
    wf = walk_forward(m, COMBOS, train_years=3, test_years=1, embargo_days=5)
    spans = [m.index[(m.index >= r.test_start) & (m.index <= r.test_end)]
             for r in wf.folds.itertuples()]
    expected = spans[0].append(spans[1:])
    assert wf.returns.index.equals(expected) and wf.returns.index.is_unique
    assert wf.summary["n_folds"] == len(wf.folds) == 5  # last one partial
    assert (wf.folds["train_end"] < wf.folds["test_start"]).all()


def test_switch_cost_is_charged_at_fold_boundaries():
    m = _matrix(drift=_surface_value)
    a = walk_forward(m, COMBOS, selection="best", switch_cost_bps=0)
    b = walk_forward(m, COMBOS, selection="best", switch_cost_bps=25)
    diff = (a.returns - b.returns).round(10)
    assert diff[diff != 0].eq(25 / 1e4).all()
    assert int((diff != 0).sum()) == b.summary["n_switches"]


def test_switch_cost_scales_with_gross_exposure():
    # a low-exposure book must not pay a switch cost sized for gross 1
    m = _matrix(seed=5)                    # no edge anywhere: the choice switches often
    flat = walk_forward(m, COMBOS, selection="best", switch_cost_bps=0)
    g = pd.DataFrame(0.1, index=m.index, columns=m.columns)
    low = walk_forward(m, COMBOS, selection="best", switch_cost_bps=20, gross=g)
    diff = (flat.returns - low.returns).round(12)
    assert int((diff != 0).sum()) == low.summary["n_switches"] > 0
    assert diff[diff != 0].eq(round(20 / 2 / 1e4 * (0.1 + 0.1), 12)).all()
    # gross 1 on both sides reproduces the flat charge
    one = walk_forward(m, COMBOS, selection="best", switch_cost_bps=20, gross=g * 10)
    plain = walk_forward(m, COMBOS, selection="best", switch_cost_bps=20)
    pd.testing.assert_series_equal(one.returns, plain.returns)
    assert low.summary["settings"]["switch_cost_scaled_by_gross"]


@pytest.mark.parametrize("rule", ["best", "plateau"])
def test_test_window_data_never_influences_selection(rule):
    m = _matrix(seed=3, drift=_surface_value)
    base = walk_forward(m, COMBOS, selection=rule, embargo_days=5)
    folds = make_folds(m.index, 3, 1, embargo_days=5)
    assert len(folds) == len(base.folds) >= 3
    cheat = combo_key({"a": 5, "b": 10})                     # mediocre everywhere ...
    for k, f in enumerate(folds):
        m2 = m.copy()
        m2.iloc[f["train_hi"]:, m2.columns.get_loc(cheat)] += 0.02   # ... great from embargo on
        wf2 = walk_forward(m2, COMBOS, selection=rule, embargo_days=5)
        assert wf2.folds["params"].iloc[k] == base.folds["params"].iloc[k]
        tr, tr2 = base.folds["train_sharpe"].iloc[k], wf2.folds["train_sharpe"].iloc[k]
        assert tr2 == pytest.approx(tr)
    # sanity: once the change is inside a later training window it does get picked
    m3 = m.copy()
    m3.iloc[folds[0]["test_lo"]:, m3.columns.get_loc(cheat)] += 0.02
    later = walk_forward(m3, COMBOS, selection="best", embargo_days=5)
    assert later.folds["params"].iloc[0] != {"a": 5, "b": 10}
    assert later.folds["params"].iloc[-1] == {"a": 5, "b": 10}


# --------------------------------------------------------------------- plateaus

def test_plateau_prefers_broad_region_over_spike():
    vals = [_surface_value(c) for c in COMBOS]
    i_best, _ = select(vals, COMBOS, "best")
    i_plat, score = select(vals, COMBOS, "plateau")
    assert COMBOS[i_best] == {"a": 1, "b": 10}
    assert COMBOS[i_plat] == {"a": 4, "b": 40} and score == pytest.approx(1.5)
    s = plateau_scores(vals, COMBOS)
    assert s[COMBOS.index({"a": 1, "b": 10})] == pytest.approx((3 - 1 - 1) / 3)
    # the same through the walk-forward, with noisy returns
    m = _matrix(seed=1, drift=_surface_value)
    plat = walk_forward(m, COMBOS, selection="plateau")
    best = walk_forward(m, COMBOS, selection="best")
    assert all(p["a"] >= 3 and p["b"] >= 30 for p in plat.folds["params"])
    assert (best.folds["params"] == {"a": 1, "b": 10}).all()


def test_neighbours_follow_grid_order_and_handle_list_values():
    grid = {"fast__slow": [[10, 30], [20, 60], [50, 200]], "x": [True, False]}
    combos = research._grid(grid)
    nb = validation.grid_neighbours(combos, grid)
    i = combos.index({"fast__slow": [20, 60], "x": True})
    assert sorted(combos[j]["fast__slow"][0] for j in nb[i] if combos[j]["x"]) == [10, 50]
    assert len(nb[i]) == 3


def test_plateau_report_axes_and_stability():
    trials = [{"params": c, "is_sharpe": _surface_value(c)} for c in COMBOS]
    rep = plateau_report(trials, "is_sharpe")
    assert rep["chosen"] == {"a": 1, "b": 10} and rep["rank"] == 1
    assert rep["neighbour_mean"] == pytest.approx(-1.0) and rep["stability"] < 0
    a1 = rep["axes"]["a"][0]
    assert a1["value"] == 1 and a1["n"] == 5 and a1["mean"] == pytest.approx((3 - 1) / 5)
    flat = plateau_report(trials, "is_sharpe", chosen={"a": 4, "b": 40})
    assert flat["stability"] == pytest.approx(1.0) and flat["n_neighbours"] == 4
    json.dumps(rep, allow_nan=False)


# --------------------------------------------------------------------- bootstrap

def test_bootstrap_iid_covers_truth_with_analytic_width():
    n, sr_true = 2520, 1.0
    rng = np.random.default_rng(7)
    sd = 0.01
    r = pd.Series(rng.normal(sr_true * sd / np.sqrt(252), sd, n))
    res = sharpe_ci(r, n_boot=2000, seed=1)
    assert res["lo"] < sr_true < res["hi"]
    sr_p = res["sharpe"] / np.sqrt(252)
    se = np.sqrt((1 + sr_p ** 2 / 2) / n) * np.sqrt(252)        # Lo (2002), i.i.d.
    assert res["se"] == pytest.approx(se, rel=0.12)
    assert (res["hi"] - res["lo"]) == pytest.approx(2 * 1.96 * se, rel=0.12)
    assert res["block_length"] < 3


def test_block_bootstrap_wider_on_autocorrelated_returns():
    rng = np.random.default_rng(11)
    n, e = 2520, rng.normal(0, 0.01, 2520)
    x = np.zeros(n)
    for t in range(1, n):
        x[t] = 0.6 * x[t - 1] + e[t]
    r = pd.Series(x + 0.0005)
    iid = sharpe_ci(r, block_length=1, seed=0)
    blk = sharpe_ci(r, block_length="auto", seed=0)
    assert blk["block_length"] > 3
    assert (blk["hi"] - blk["lo"]) > 1.4 * (iid["hi"] - iid["lo"])


def test_bootstrap_deterministic_and_fast():
    r = pd.Series(np.random.default_rng(0).normal(0.0003, 0.01, 6500))
    t0 = time.perf_counter()
    a = sharpe_ci(r, n_boot=2000, seed=5)
    assert time.perf_counter() - t0 < 10
    assert a == sharpe_ci(r, n_boot=2000, seed=5)
    assert a["lo"] != sharpe_ci(r, n_boot=2000, seed=6)["lo"]
    assert 0 <= a["p_le_zero"] <= 1


def test_stationary_bootstrap_indices_form_wrapped_blocks():
    idx = validation.stationary_bootstrap_indices(50, 4, 5.0, np.random.default_rng(0))
    assert idx.shape == (4, 50) and idx.min() >= 0 and idx.max() < 50
    steps = (np.diff(idx, axis=1) % 50 == 1).mean()
    assert 0.7 < steps < 0.9                                     # about 1 - 1/5 continue a block


# ----------------------------------------------------------- deflated Sharpe

def test_deflated_sharpe_paper_example():
    # Bailey & López de Prado (2014), numerical example: SR 2.5 annualised over 5 years of
    # daily data (T=1250, 250 days/year), skew -3, kurtosis 10, N=100 trials whose annualised
    # Sharpes have variance 0.5. Paper: SR0 = 0.1132 per day, DSR = 0.9004.
    sr0 = expected_max_sharpe(0.5 / 250, 100)
    assert sr0 == pytest.approx(0.1132, abs=1e-4)
    dsr = psr_from_stats(2.5 / np.sqrt(250), 1250, -3.0, 10.0, sr0)
    assert dsr == pytest.approx(0.9004, abs=1e-3)


def test_deflated_sharpe_more_trials_lower_and_psr_limit():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0.0006, 0.01, 1500))
    trials = list(rng.normal(0, 0.6, 20))
    few = deflated_sharpe(r, trials, n_trials=2)
    many = deflated_sharpe(r, trials, n_trials=1000)
    assert 0 <= many < few <= 1
    assert deflated_sharpe(r, [1.0]) == pytest.approx(probabilistic_sharpe(r))
    assert research.deflated_sharpe is deflated_sharpe          # one implementation


# ------------------------------------------------------------------------ validate

def test_validate_is_json_serialisable():
    m = _matrix(seed=2, drift=_surface_value)
    m.iloc[:40, 0] = np.nan                                       # a late-starting combination
    s = {**validation.DEFAULTS, "bootstrap_resamples": 300}
    out = validate(m, COMBOS, grid=GRID, chosen={"a": 4, "b": 40, "unused": 1}, settings=s)
    txt = json.dumps(out, allow_nan=False)
    assert "Timestamp" not in txt
    assert out["chosen"] == {"a": 4, "b": 40} and out["n_trials"] == 25
    wf = out["walk_forward"]
    assert wf["n_folds"] == 5 and 0 <= wf["share_positive_folds"] <= 1
    assert out["oos_bootstrap"]["lo"] <= out["walk_forward"]["oos_sharpe"] <= \
        out["oos_bootstrap"]["hi"]
    assert out["plateau"]["stability"] is not None


def test_validate_from_callable_and_config_defaults():
    m = _matrix(seed=4, drift=_surface_value)
    out = validate(lambda p: m[combo_key({"a": p["a"], "b": p["b"]})], grid=GRID,
                   base_params={"other": 1}, bootstrap_resamples=200)
    json.dumps(out, allow_nan=False)
    assert out["chosen_by"].startswith("plateau") and out["settings"]["bootstrap_resamples"] == 200
    cfg = validation.load_settings()
    assert set(validation.DEFAULTS) <= set(cfg) and cfg["selection"] == "plateau"


def test_deflated_sharpe_refuses_a_trial_count_without_a_spread():
    """Counting trials without their Sharpes or a variance would deflate nothing."""
    r = pd.Series(np.random.default_rng(5).normal(0.0005, 0.01, 1000))
    assert deflated_sharpe(r, n_trials=100) is None
    assert deflated_sharpe(r, [0.7, 0.7, 0.7]) is None
    assert deflated_sharpe(r, n_trials=1) == pytest.approx(probabilistic_sharpe(r))
    assert deflated_sharpe(r, n_trials=100, trial_sharpe_var=0.25) < probabilistic_sharpe(r)
