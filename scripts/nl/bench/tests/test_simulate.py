"""The simulator's claims: realistic moments, zero edge where claimed, the planted truth, no
look-ahead, reproducible seeds, and agreement of the fast calculator with the real engine."""

import math
import time

import numpy as np
import pandas as pd
import pytest
from bench import simulate as sim

PARAMS = sim.make_params()
NOISE_EDGE = [("random_timing", "long_flat"), ("random_timing", "long_short"),
              ("random_rotation", "top_k"), ("price_rules", "tsmom"), ("price_rules", "ma"),
              ("price_rules", "tsmom_ls"), ("price_rules", "ma_ls")]
ALL = NOISE_EDGE + [("beta_only", "timing"), ("beta_only", "rotation")]
ANN = math.sqrt(252)


def paths(family, variant, n_paths, n_days, n_assets=5, seed=0, bps=0.0, borrow=0.0):
    rngs = [np.random.default_rng(s) for s in np.random.SeedSequence(seed).spawn(2)]
    return sim._sample(family, variant, n_paths, n_days, n_assets, rngs[0], rngs[1],
                       sim._world(family, PARAMS), bps, borrow, 1)


def sharpe(x, axis=-1):
    return x.mean(axis) / x.std(axis, ddof=1) * ANN


def with_average(x):
    """(paths, cells, days) plus the grid average as a thirteenth cell."""
    return np.concatenate([x, x.mean(1, keepdims=True)], axis=1)


# ---------------------------------------------------------------------------- market

def test_market_moments_and_autocorrelations():
    n_paths = 40
    m = sim.simulate_market(5040, 9, 11, params=PARAMS, batch=n_paths)
    idx = sim.calendar(5040)
    facts = [sim.stylised_facts(pd.DataFrame(m["excess"][i], idx),
                                pd.Series(m["market_excess"][i], idx)) for i in range(n_paths)]
    mkt = pd.DataFrame([sim.stylised_facts(pd.Series(x, idx))["per_series"].iloc[0]
                        for x in m["market_excess"]]).median()
    assert 0.155 < mkt["vol"] < 0.195
    assert -1.0 < mkt["skew"] < -0.05
    assert 4 < mkt["kurt"] < 30
    assert -0.08 < mkt["ac1"] < -0.02
    assert abs(mkt["ac5"]) < 0.03 and abs(mkt["ac20"]) < 0.02
    assert 0.18 < mkt["abs_ac1"] < 0.40 and 0.12 < mkt["abs_ac5"] < 0.36
    assert 0.08 < mkt["abs_ac20"] < 0.28 and 0.02 < mkt["abs_ac60"] < 0.14
    assert -0.12 < mkt["lev1"] < -0.03                       # falls raise volatility
    calm, stress = (np.mean([f[k] for f in facts]) for k in ("corr_calm", "corr_stress"))
    assert 0.35 < calm < 0.50 and 0.65 < stress < 0.80
    ratio = np.median([f["stress_vol_ratio"] for f in facts])
    assert 2.8 < ratio < 4.8
    vols = m["excess"].std(axis=(0, 1)) * ANN
    np.testing.assert_allclose(vols, sim.universe(9, PARAMS)["vol"], rtol=0.04)
    assert ((0.17 < vols) & (vols < 0.26)).all()
    assert m["market_excess"].std() * ANN == pytest.approx(PARAMS["mkt_vol"], rel=0.03)
    assert m["rf"].min() > 0 and m["rf"].max() * 252 < 0.05
    assert np.median(np.abs(np.diff(m["rf"] * 252, axis=1))) < 0.001        # moves slowly
    assert m["returns"].min() > -0.7


def test_stock_universe_and_premium():
    p = sim.make_params(asset_kind="stock", premium_sharpe=0.4, phi=0.0)
    m = sim.simulate_market(5040, 20, 3, params=p, batch=60)
    vols = m["excess"].std(axis=(0, 1)) * ANN
    assert ((0.24 < vols) & (vols < 0.47)).all()
    mkt = m["market_excess"]
    se = 1 / math.sqrt(mkt.size / 252)
    assert mkt.mean() / mkt.std() * ANN == pytest.approx(0.4, abs=3 * se)
    assert abs(np.corrcoef(mkt[:, 1:].ravel(), mkt[:, :-1].ravel())[0, 1]) < 0.01


def test_simulation_is_fast_and_reproducible():
    sim.simulate_market(10, 2, 0, params=PARAMS)             # one-off constants
    start = time.perf_counter()
    a = sim.simulate_market(11_000, 20, 5, params=PARAMS)
    assert time.perf_counter() - start < 1.0
    b = sim.simulate_market(11_000, 20, 5, params=PARAMS)
    pd.testing.assert_frame_equal(a["returns"], b["returns"])
    assert list(a["returns"].columns[:2]) == ["SYN001", "SYN002"]
    assert a["returns"].index.to_series().dt.year.value_counts().iloc[:-1].eq(252).all()


def test_unknown_parameter_is_refused():
    with pytest.raises(KeyError):
        sim.make_params(premium=0.4)


# ---------------------------------------------------------------------------- no edge

def zero_within(x, sigmas=3.0):
    """Mean over histories (axis 0) within ``sigmas`` standard errors of zero; returns z."""
    z = x.mean(0) / (x.std(0, ddof=1) / math.sqrt(len(x)))
    assert (np.abs(z) < sigmas).all(), z.round(1)
    return z


@pytest.mark.parametrize("family,variant", NOISE_EDGE)
def test_no_edge_before_costs(family, variant):
    """Mean of position x excess return over 600 independent histories of 5 years: zero.

    The MEAN RETURN is what "no edge" means. The mean sample Sharpe is not zero (next test)."""
    s = paths(family, variant, 600, 1260, seed=100 + ALL.index((family, variant)))
    mean = with_average(s["edge"]).mean(-1) * 252            # (paths, 13)
    zero_within(mean)
    vol = with_average(s["edge"]).std(-1).mean(0) * ANN
    se = mean.std(0, ddof=1) / math.sqrt(len(mean))
    assert (se / vol).max() < 0.022                          # sharp enough to see a Sharpe of 0.07
    np.testing.assert_allclose(s["edge"], s["excess"], atol=1e-3)    # no cost: only the T-bill


@pytest.mark.parametrize("family,variant", NOISE_EDGE[:3])
def test_no_edge_sharpe_in_a_symmetric_market(family, variant):
    """Signals independent of returns and a market without skew or leverage effect: the mean
    sample Sharpe is zero too, so its bias in the default market comes from the estimator."""
    plain = sim.make_params(garch_alpha=0.07, garch_gamma=0.0, garch_beta=0.91, xi=1.0)
    rngs = [np.random.default_rng(s) for s in
            np.random.SeedSequence(200 + ALL.index((family, variant))).spawn(2)]
    s = sim._sample(family, variant, 300, 1260, 5, rngs[0], rngs[1], sim._world(family, plain),
                    0.0, 0.0, 1)
    zero_within(sharpe(with_average(s["edge"])))


def test_sample_sharpe_is_biased_without_any_edge():
    """Kept visible on purpose. The population Sharpe is zero in both cases, the AVERAGE sample
    Sharpe over 5 years is not: a long position reads about +0.06 (losses come with high
    volatility), long/short momentum about -0.06 (it is short when volatility is high)."""
    m = sim.simulate_market(1260, 1, 9, params=sim.make_params(premium_sharpe=0.0),
                            batch=4000)["market_excess"]
    assert 0.03 < sharpe(m).mean() < 0.10
    assert abs(m.mean() / m.std() * ANN) < 0.025
    x = paths("price_rules", "tsmom_ls", 1000, 1260, seed=61)["edge"].mean(1)    # grid average
    assert -0.12 < sharpe(x).mean() < -0.025
    zero_within(x.mean(-1, keepdims=True))


@pytest.mark.parametrize("variant", ["timing", "rotation"])
def test_beta_only_has_sharpe_but_no_alpha(variant):
    s = paths("beta_only", variant, 500, 1260, seed=51)
    x = with_average(s["edge"])
    m = s["mkt_market_excess"][:, None, :]
    xc, mc = x - x.mean(-1, keepdims=True), m - m.mean(-1, keepdims=True)
    beta = (xc * mc).mean(-1) / (mc**2).mean(-1)
    alpha = (x.mean(-1) - beta * m.mean(-1)) * 252           # (paths, 13)
    zero_within(alpha)
    assert (alpha.std(0) / math.sqrt(len(alpha))).max() < 0.004
    assert (sharpe(x).mean(0) > 0.15).all()


def test_raw_truth_is_the_cost_drag():
    """With costs on, the true net Sharpe of a no-edge rule is below zero; independent paths
    reproduce the population value."""
    pop = sim.population("random_timing", "long_short", 5, params=PARAMS, bps=5.0,
                         n_paths=200)
    assert (pop["gross_mean"] == 0).all() and (pop["cost_mean"] > 0).all()
    truth = -pop["cost_mean"] / pop["vol"] * ANN
    s = paths("random_timing", "long_short", 300, 2520, seed=8, bps=5.0, borrow=50.0)
    got = sharpe(with_average(s["excess"]).transpose(1, 0, 2).reshape(13, -1))
    np.testing.assert_allclose(got, truth, atol=0.04)


# ---------------------------------------------------------------------------- planting

@pytest.mark.parametrize("family,variant", [("random_timing", "long_flat"),
                                            ("price_rules", "tsmom_ls")])
def test_planted_sharpe_is_the_population_value(family, variant):
    pop = sim.population(family, variant, 5, params=PARAMS, bps=5.0, n_paths=300)
    s = paths(family, variant, 400, 2520, seed=21, bps=5.0, borrow=50.0)
    x, info = sim.plant_sharpe(s["excess"].transpose(0, 2, 1), pop["cost_mean"][:12], 1.5,
                               pop_vol=pop["vol"][:12], gross_mean=pop["gross_mean"][:12])
    pooled = sharpe(x.reshape(-1, 12), axis=0)               # one very long sample
    assert pooled.mean() == pytest.approx(1.5, rel=0.02)
    np.testing.assert_allclose(pooled, info["true_sharpe"], rtol=0.04)
    # the sampling noise of a 10-year estimate is kept (iid: sqrt((1 + S^2/2) / 10) = 0.46) ...
    per_path = sharpe(x, axis=1)
    assert 0.30 < per_path.std(0).mean() < 0.65
    # ... and its mean reads high: volatility clusters, so most samples are calmer than average
    assert 1.02 < per_path.mean() / 1.5 < 1.10
    # ... while a drift fitted to each sample would remove the noise completely
    fitted = x - x.mean(1, keepdims=True) + 1.5 * x.std(1, ddof=1, keepdims=True) / ANN
    assert sharpe(fitted, axis=1).std(0).max() < 1e-9


def test_hill_shape():
    s = sim.target_sharpes(0.9, "hill")
    grid = s.reshape(4, 3)
    assert grid[0, 0] == pytest.approx(0.9) and grid[3, 2] == pytest.approx(0.3)
    assert s.mean() == pytest.approx(0.6)
    np.testing.assert_allclose(np.diff(grid, axis=0), -0.12)
    centre = sim.target_sharpes(0.9, "hill", best_cell=(1, 1)).reshape(4, 3)
    assert centre.max() == pytest.approx(0.9) == centre[1, 1]
    assert centre.min() == pytest.approx(0.3)
    with pytest.raises(ValueError):
        sim.target_sharpes(1.0, "spike")


def test_diversifier_has_the_planted_correlation_and_sharpe():
    pop = sim.population("random_timing", "long_flat", 5, params=PARAMS, bps=5.0, n_paths=300)
    s = paths("random_timing", "long_flat", 400, 2520, seed=31, bps=5.0, borrow=50.0)
    m0 = s["mkt_market_excess"]
    x, info = sim.plant_diversifier(
        s["excess"].transpose(0, 2, 1), m0, pop["cost_mean"][:12], 0.8, -0.3,
        pop_vol=pop["vol"][:12], pop_beta=pop["beta"][:12], market_vol=pop["market_vol"],
        gross_mean=pop["gross_mean"][:12])
    flat = x.reshape(-1, 12)
    corr = np.array([np.corrcoef(flat[:, j], m0.ravel())[0, 1] for j in range(12)])
    np.testing.assert_allclose(corr, -0.3, atol=0.015)
    assert sharpe(flat, axis=0).mean() == pytest.approx(0.8, abs=0.04)
    np.testing.assert_allclose(flat.std(0), info["vol"], rtol=0.05)          # sampling noise


# ---------------------------------------------------------------------------- look-ahead

@pytest.mark.parametrize("family,variant", ALL)
def test_weights_do_not_look_ahead(family, variant):
    rng = np.random.default_rng(4)
    excess = sim.simulate_market(900, 6, 4, params=PARAMS, batch=2)["excess"]
    noise = sim.raw_noise(2, 900, 6, rng)
    before = sim.family_weights(family, variant, excess, noise)
    for t in (100, 400, 650):
        other, noisy = excess.copy(), noise.copy()
        other[:, t + 1:] = rng.normal(0, 0.03, other[:, t + 1:].shape)
        noisy[:, t + 1:] = rng.standard_normal(noisy[:, t + 1:].shape)
        after = sim.family_weights(family, variant, other, noisy)
        np.testing.assert_allclose(after[:, :, : t + 1], before[:, :, : t + 1], atol=1e-12)
        assert np.abs(after[:, :, t + 1:] - before[:, :, t + 1:]).max() > 0


@pytest.mark.parametrize("family,variant", ALL)
def test_grid_cells(family, variant):
    cells = sim.cell_grid(family, variant)
    assert len(cells) == 12 and len({sim.cell_key(c) for c in cells}) == 12
    s = paths(family, variant, 30, 2520)
    corr = np.mean([np.corrcoef(x) for x in s["excess"]], axis=0)[np.triu_indices(12, 1)]
    assert 0.25 < corr.min() and corr.max() < 0.995 and 0.6 < corr.mean() < 0.95
    gross = np.abs(s["held"]).sum(-1)
    assert gross.max() < 1 + 1e-9                            # never leveraged


def test_fast_returns_timing_by_hand():
    w = np.array([[1.0], [1.0], [-1.0], [-1.0], [0.0]])
    r = np.array([[0.01], [0.02], [0.03], [0.04], [0.05]])
    out = sim.fast_returns(w, r, 10.0, lag=1, rf=np.full(5, 0.001), borrow_bps=252.0)
    # row 0 fills at the close of day 1 and earns from day 2
    drifted = 1.05 / (1 - 0.05 + 0.001 - 0.0001)             # the short grew: trade it back
    np.testing.assert_allclose(out["cost"], [0, 0.001, 0, 0.002, 0.001 * (drifted - 1)])
    np.testing.assert_allclose(out["net"][:3], [0.001, (1 + 0.001) * (1 - 0.001) - 1, 0.03])
    np.testing.assert_allclose(out["net"][3], (1 + 0.04) * (1 - 0.002) - 1)
    np.testing.assert_allclose(out["net"][4],
                               (1 - 0.05 + 0.001 - 0.0001) * (1 - 0.001 * (drifted - 1)) - 1)
    np.testing.assert_allclose(out["edge"][4], -(0.05 - 0.001))
    with pytest.raises(ValueError):
        sim.fast_returns(np.full((3, 1), np.nan), r[:3], 1.0, rf=np.zeros(3))


# ---------------------------------------------------------------------------- candidates

def candidate(seed=1, family="random_timing", **kw):
    kw.setdefault("n_assets", 5)
    kw.setdefault("pop_paths", 60)
    return sim.make_candidate(seed, family, 3, 1, 2, **kw)


def test_candidate_contents_and_truth():
    c = candidate(true_sharpe=0.6, variant="long_flat", shape="hill")
    keys = [sim.cell_key(x) for x in c.cells]
    assert [len(s.excess) for s in (c.dev, c.locked, c.replication)] == [756, 252, 504]
    for seg in (c.dev, c.locked, c.replication):
        assert list(seg.excess.columns) == keys and not seg.excess.isna().any().any()
        assert (seg.excess_2x <= seg.excess + 1e-15).all().all()
        assert (seg.excess_2x < seg.excess - 1e-6).any().all()
        np.testing.assert_allclose(seg.net.sub(seg.rf, axis=0), seg.excess, atol=1e-15)
        np.testing.assert_allclose(seg.factors["MKT"], seg.market_excess)
        assert seg.assets.shape == (len(seg.excess), 5)
    assert c.replication.excess.index[-1] < c.dev.excess.index[0] < c.locked.excess.index[0]
    assert c.dev.excess.index[-1] < c.locked.excess.index[0]
    assert c.truth["sharpe"].max() == pytest.approx(0.6)
    assert c.truth["sharpe_mean"] == pytest.approx(0.4)
    assert c.truth["average_sharpe"] > c.truth["sharpe_mean"]


def test_candidate_without_planting_pays_its_costs():
    raw = candidate(true_sharpe=None, variant="long_short")
    zero = candidate(true_sharpe=0.0, variant="long_short")
    assert (raw.truth["sharpe"] < 0).all() and raw.truth["average_sharpe"] < 0
    np.testing.assert_allclose(zero.truth["sharpe"], 0, atol=1e-12)
    assert zero.truth["average_sharpe"] == pytest.approx(0, abs=1e-12)
    gap = zero.dev.excess - raw.dev.excess                   # same draws, a constant apart
    np.testing.assert_allclose(gap.std(), 0, atol=1e-12)
    assert (gap.mean() > 0).all()
    beta = candidate(family="beta_only", true_sharpe=None, variant="timing")
    assert (beta.truth["sharpe"] > 0).all() and (beta.truth["alpha"] < 0).all()
    pop = sim.population("beta_only", "timing", 5, params=PARAMS, bps=5.0, n_paths=60)
    np.testing.assert_allclose(beta.truth["alpha"], -pop["cost_mean"][:12] * 252, rtol=1e-9)


def test_candidate_diversifier():
    kw = {"variant": "long_short", "true_sharpe": 0.7}
    c, raw = candidate(diversifier_corr=0.2, **kw), candidate(**kw)        # same draws
    assert c.truth["market_sharpe"] == pytest.approx(0.4)
    np.testing.assert_allclose(c.truth["sharpe"], 0.7)
    mkt_vol = c.settings["params"]["mkt_vol"]
    np.testing.assert_allclose(c.truth["beta"] * mkt_vol / c.truth["vol"], 0.2)
    # the benchmark gets its premium; each cell gets a multiple of the market's noise. The
    # correlation of ONE short sample is far from 0.2 (the rule's own beta moves with time).
    for seg, plain in zip((c.dev, c.replication), (raw.dev, raw.replication), strict=True):
        np.testing.assert_allclose(seg.market_excess - plain.market_excess, 0.4 * mkt_vol / 252)
        added = seg.excess - plain.excess
        assert added.corrwith(plain.market_excess).abs().min() > 0.999999
    with pytest.raises(ValueError):
        candidate(family="beta_only", diversifier_corr=0.2)


def test_seeds_reproduce_and_streams_are_independent():
    seeds = sim.candidate_seeds(42, 2)
    a, again, b = candidate(seeds[0]), candidate(seeds[0]), candidate(seeds[1])
    assert a.variant == again.variant and a.seed_key == again.seed_key
    pd.testing.assert_frame_equal(a.locked.excess, again.locked.excess)
    pd.testing.assert_frame_equal(a.dev.assets, candidate(sim.candidate_seeds(42, 2)[0]).dev.assets)
    markets = [a.dev.market_excess, b.dev.market_excess, a.replication.market_excess]
    corr = np.corrcoef(np.array([m.to_numpy()[:504] for m in markets]))
    assert np.abs(corr[np.triu_indices(3, 1)]).max() < 0.15
    other_family = candidate(seeds[0], "random_rotation")
    assert not np.allclose(other_family.dev.market_excess, a.dev.market_excess)
    variants = {candidate(s, "price_rules").variant for s in sim.candidate_seeds(1, 12)}
    assert len(variants) > 1


# ---------------------------------------------------------------------------- the real engine

def engine_gap(n_candidates=20, n_days=1260):
    """Sharpe (excess) of the engine minus fast_returns, cells and grid average, per candidate.

    ``daily``: an order every day. ``on_change``: an order only when the target changes, so
    that the engine lets positions drift in between."""
    engine = pytest.importorskip("bench.engine")
    from bench.panel import synthetic_panel

    gaps = {"daily": [], "on_change": []}
    total = n_days + sim.WARMUP
    for i, seed in enumerate(sim.candidate_seeds(2024, n_candidates)):
        family, variant = ALL[i % len(ALL)]
        rng_m, rng_s = (np.random.default_rng(s) for s in seed.spawn(2))
        world = sim._world(family, PARAMS)
        mkt = sim.simulate_paths(1, total, 6, rng_m, world)
        w = sim.family_weights(family, variant, mkt["excess"], sim.raw_noise(1, total, 6, rng_s))
        rf = mkt["rf"][0]
        returns = mkt["excess"][0] + rf[:, None]
        fast = sim.fast_returns(w[0], returns, 5.0, rf=rf)["excess"][:, sim.WARMUP:]
        dates, names = sim.calendar(total), sim.asset_names(6)
        panel = synthetic_panel(pd.DataFrame(100 * np.cumprod(1 + returns, 0), dates, names),
                                pd.Series(rf, dates), eval_start=dates[sim.WARMUP])
        cells = sim.cell_grid(family, variant)
        grid = {k: list(dict.fromkeys(c[k] for c in cells)) for k in cells[0]}
        for mode, out in gaps.items():
            frames = [pd.DataFrame(x, dates, names) for x in w[0]]
            if mode == "on_change":
                frames = [f[f.ne(f.shift()).any(axis=1)] for f in frames]
            table = dict(zip((sim.cell_key(c) for c in cells), frames, strict=True))

            def signal(_panel, _table=table, **params):
                return _table[sim.cell_key(params)]

            res = engine.run_grid(panel, signal, grid, engine.Costs(bps=5.0, borrow_bps=50.0),
                                  cash="tbill", info=None, lag=1)
            assert list(res.excess.columns) == [sim.cell_key(c) for c in cells]
            real = np.vstack([res.excess.to_numpy().T, res.average.daily["excess"].to_numpy()])
            mine = np.vstack([fast, fast.mean(0)])
            out.append(sharpe(real) - sharpe(mine))
            if mode == "daily":
                np.testing.assert_allclose(real, mine, rtol=0, atol=1e-10)
    return {k: np.array(v) for k, v in gaps.items()}


def test_fast_returns_agrees_with_the_engine():
    """Same numbers when there is an order every day. Signals that leave rows out drift in the
    engine, a different trading rule, which fast_returns cannot express (Sharpe gap shown)."""
    gaps = engine_gap()
    for mode, gap in gaps.items():
        print(f"{mode}: |Sharpe gap| mean {np.abs(gap).mean():.4f} max {np.abs(gap).max():.4f}")
    assert np.abs(gaps["daily"]).max() < 1e-8
    assert np.abs(gaps["on_change"]).max() < 0.16
    assert abs(gaps["on_change"].mean()) < 0.02
