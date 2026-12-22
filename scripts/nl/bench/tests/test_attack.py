"""Regression tests from the independent attack on the bench (team 2A).

The first part closes gaps that mutation testing found: each test fails on a plausible single
error that the rest of the suite let through. The second part keeps the defects the attack found
in the first version from coming back.
"""

import threading
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest
from bench import (
    engine,
    futures,
    guard,
    panel,
    prereg,
    probes,
    record,
    registry,
    stats,
    tier,
    validate,
)
from bench import simulate as sim
from bench.panel import synthetic_panel

from quantdesk.validation import annual_sharpe

DAYS = pd.bdate_range("2008-01-02", "2019-12-31")
NAMES = ["SYNA", "SYNB", "SYNC"]


def walk(seed, index=DAYS, names=NAMES, mu=0.0004):
    steps = np.random.default_rng(seed).normal(mu, 0.01, (len(index), len(names)))
    return pd.DataFrame(100 * np.exp(np.cumsum(steps, axis=0)), index, list(names))


def loader(seed=1, extra=None, static=()):
    def fetch(start, end):
        rf = pd.Series(np.random.default_rng(seed).uniform(0, 2e-4, len(DAYS)), DAYS)
        data = {"prices": walk(seed, names=["AAA", "BBB", "CCC"]), "rf": rf}
        return data if extra is None else {**data, "extra": extra, "static": static}

    return fetch


def momentum(p, lookback=63, top=1):
    score = p.prices.pct_change(lookback, fill_method=None)
    return (score.rank(axis=1, ascending=False) <= top).astype(float) / top


def info(purpose="dev", candidate="demo", **params):
    return engine.RunInfo("3B", candidate, "h1", purpose, params)


# ------------------------------------------------------------ gaps found by mutation testing
def test_registry_sharpe_is_on_excess_returns(make_prereg):
    make_prereg()
    p = guard.dev_panel("demo", loader())
    res = engine.run_weights(p, momentum(p), engine.Costs(2.0), cash="tbill", info=info())
    logged = registry.read()["result_sharpe"].iloc[-1]
    assert logged == pytest.approx(annual_sharpe(res.daily["excess"]), abs=1e-6)
    assert abs(logged - annual_sharpe(res.daily["net"])) > 0.05


def test_extra_dated_one_day_after_the_end_is_refused():
    table = pd.DataFrame({"filed": [DAYS[-1] + pd.Timedelta(days=1)], "v": [1.0]})
    with pytest.raises(panel.PanelError):
        panel.assert_nothing_after(table, DAYS[-1])


def test_date_columns_are_recognised_whatever_their_case(make_prereg):
    make_prereg()
    table = pd.DataFrame({"Date": DAYS, "v": np.arange(len(DAYS))})
    p = guard.dev_panel("demo", loader(extra={"x": table}))
    assert p.extra["x"]["Date"].max() <= p.prices.index[-1]


def test_locked_period_may_not_start_on_the_last_development_day(make_prereg):
    with pytest.raises(prereg.PreregError, match="dev_end"):
        make_prereg(dev_end="2017-12-29", locked_start="2017-12-29", frozen=False)


def test_a_writer_holds_others_out():
    """The locked-read check and append must be one critical section."""
    done = threading.Event()

    def write():
        registry.record_run(info(), "demo_ds", "2012-01-01:2012-12-31", 0.1)
        done.set()

    with registry.locked_csv(registry.registry_path(), registry.HEADER):
        thread = threading.Thread(target=write)
        thread.start()
        assert not done.wait(0.4), "a second writer got in while the file was locked"
    thread.join(5)
    assert done.is_set()


def test_trials_are_development_runs_counted_by_hypothesis_and_parameters():
    period = "2012-01-01:2012-12-31"
    registry.record_run(info(a=1), "demo_ds", period, 0.1)
    registry.record_run(engine.RunInfo("3B", "demo", "h2", "dev", {"a": 1}), "demo_ds", period, 0.2)
    registry.record_run(info("locked", a=2), "demo_ds", period, 0.3)
    registry.record_run(info("replication", a=3), "old_ds", period, 0.4)
    assert registry.own_trials("demo") == 2


def _negated(p, lookback, sign):
    return momentum(p, lookback, 1) * sign


def test_from_results_uses_the_95_percent_interval_and_the_whole_grid():
    pan = synthetic_panel(walk(5), eval_start=DAYS[250])
    grid = {"lookback": [21, 63], "sign": [1, -1]}
    runs = engine.run_grid(pan, _negated, grid, engine.Costs(5.0), cash="tbill", info=None)
    pre = SimpleNamespace(id="demo", role="alpha", published_evidence=["x"], factors=[],
                          headline="grid_average", grid=grid, costs={"bps": 5.0}, mix=None,
                          replication=[])
    head = validate.headline(pre, runs)
    got = tier.from_results(pre, head, runs, benchmark=walk(9)["SYNA"].pct_change().fillna(0.0),
                            prior_confirmed=True, tradable_declared=True)
    cells = [annual_sharpe(runs.excess[c]) for c in runs.excess]
    assert got.plateau_share == pytest.approx(np.mean(np.array(cells) > 0))
    assert 0 < got.plateau_share < 1
    want = stats.bootstrap_sharpe(head.daily["excess"], ci=0.95)
    assert (got.sharpe_lo, got.sharpe_hi) == pytest.approx((want["lo"], want["hi"]))


def _record_args():
    return dict(run="local-test", name="n", verdict="fail", verdict_text="t", universe="u",
                benchmark=None, data_source="d", command="c", known_biases=[],
                run_date="2026-12-22", deflated_sharpe=None, tradable=True)


def _dev_and_locked(make_prereg, candidate):
    digest = make_prereg(candidate, grid={}, universe=f"universe of {candidate}")
    dev = guard.dev_panel(candidate, loader())
    a = engine.run_weights(dev, momentum(dev), engine.Costs(2.0), cash="tbill",
                           info=info(candidate=candidate))
    locked = guard.locked_panel(candidate, digest, loader(), "rev")
    b = engine.run_weights(locked, momentum(locked), engine.Costs(2.0), cash="tbill",
                           info=info("locked", candidate=candidate))
    return a, b


@pytest.mark.skipif(record.layer_missing(), reason="quantdesk lacks the record layer")
def test_record_refuses_another_candidates_locked_run_and_a_second_read(make_prereg, tmp_path):
    dev, locked = _dev_and_locked(make_prereg, "demo")
    _, foreign = _dev_and_locked(make_prereg, "other")
    with pytest.raises(record.RecordRefused, match="candidates"):
        record.write("demo", dev, locked=foreign, out_root=tmp_path / "a", **_record_args())
    with registry.locked_csv(prereg.locked_reads_path(), prereg.LOCKED_HEADER) as table:
        first = [r for r in table.rows() if r["id"] == "demo"][0]
        table.append([{**first, "dataset": "second"}])
    with pytest.raises(record.RecordRefused, match="2 read"):
        record.write("demo", dev, locked=locked, out_root=tmp_path / "b", **_record_args())


def test_a_leak_in_the_late_part_of_the_data_is_caught():
    pan = synthetic_panel(walk(3))

    def late_leak(p):
        now = p.prices
        out = (now > now.rolling(20).mean()).astype(float) / 3
        ahead = (now.shift(-1) > now).astype(float) / 3
        late = now.index >= DAYS[int(len(DAYS) * 0.7)]
        out[late] = ahead[late]
        return out

    assert not probes.lookahead(late_leak, pan, {}).passed


def test_simulated_locked_data_is_a_new_draw():
    c = sim.make_candidate(1, "random_timing", 5, 4, 5, 0.0, pop_paths=20)
    n = len(c.locked.rf)
    for segment in (c.locked, c.replication):
        a, b = c.dev.assets.to_numpy()[:n], segment.assets.to_numpy()[:n]
        assert abs(np.corrcoef(a.ravel(), b.ravel())[0, 1]) < 0.2


def test_unknown_market_on_a_real_panel_is_refused(make_prereg):
    make_prereg()
    p = guard.dev_panel("demo", loader())
    day = p.prices.index
    contracts = {"ZZZ": pd.DataFrame({"C1": 100.0}, day)}
    held = {"ZZZ": pd.Series("C1", day)}
    with pytest.raises(ValueError, match="instrument of the panel"):
        futures.run_futures(contracts, held, pd.DataFrame({"ZZZ": [1.0]}, day[:1]),
                            {"ZZZ": futures.Spec(1, 0.01, 1, 1)}, rf=p.rf, cash="tbill",
                            capital=1e5, whole=True, info=info(), panel=p)


# ------------------------------------------------ defects found by the attack, since repaired
def test_a_signal_cannot_change_the_prices_of_the_run():
    prices = walk(4, mu=0.0)

    def smooths_in_place(p, lookback):
        px = p.prices
        for c in px.columns:
            px[c] = px[c].rolling(5, min_periods=1).mean()
        return momentum(p, lookback)

    pan = synthetic_panel(prices)
    with pytest.raises(panel.PanelError, match="changed after"):
        engine.run_grid(pan, smooths_in_place, {"lookback": [1, 5]}, engine.Costs(0.0),
                        cash="zero", info=None)
    with pytest.raises(panel.PanelError, match="changed after"):  # before the run
        engine.run_weights(pan, momentum(pan), engine.Costs(0.0), cash="zero", info=None)


def test_a_run_that_never_trades_has_no_sharpe():
    rf = pd.Series(np.repeat([1e-5, 1e-4, 2.1e-4, 1.3e-4], len(DAYS) // 4 + 1)[: len(DAYS)], DAYS)
    idle = walk(1) * 0.0
    res = engine.run_weights(synthetic_panel(walk(1), rf), idle, engine.Costs(5.0), cash="tbill",
                             info=None)
    assert (res.daily["excess"] == 0).all()


def test_static_extras_survive_the_withholding(make_prereg):
    make_prereg(replication=[{"name": "early", "dataset": "demo_ds", "start": "2008-01-02",
                              "end": "2009-12-31", "reason": "unused"}])
    sectors = pd.Series({"AAA": "x", "BBB": "y", "CCC": "z"})
    p = guard.dev_panel("demo", loader(extra={"sectors": sectors}, static=["sectors"]))
    with pytest.raises(guard.GuardError, match="static"):
        guard.dev_panel("demo", loader(extra={"sectors": sectors}))
    assert len(p.extra["sectors"]) == 3


LATE = pd.bdate_range("2017-01-02", "2019-12-31", freq="20B")


@pytest.mark.parametrize("table", [
    pd.DataFrame({"v": 1.0}, index=LATE.strftime("%Y-%m-%d")),
    pd.DataFrame({"v": 1.0}, index=LATE.year * 100 + LATE.month),
    pd.DataFrame({"report_date": LATE.strftime("%Y-%m-%d"), "v": 1.0}),
], ids=["text index", "YYYYMM index", "text column"])
def test_dates_as_text_or_numbers_do_not_pass_the_guard(make_prereg, table):
    make_prereg()
    try:
        p = guard.dev_panel("demo", loader(extra={"x": table}))
    except (guard.GuardError, panel.PanelError):
        return
    assert len(p.extra["x"]) < len(table)


@pytest.mark.parametrize("candidate, lag", [("other", 1), ("demo", 0)])
def test_foreign_or_same_close_locked_evidence_is_refused(make_prereg, candidate, lag):
    make_prereg(grid={})
    dev = guard.dev_panel("demo", loader())
    runs = engine.run_grid(dev, momentum, {}, engine.Costs(2.0), cash="tbill", info=info())
    digest = prereg.load("demo").sha256
    if candidate != "demo":
        digest = make_prereg(candidate, grid={}, universe="another one")
    locked = guard.locked_panel(candidate, digest, loader(), "rev")
    after = engine.run_weights(locked, momentum(locked), engine.Costs(2.0), cash="tbill", lag=lag,
                               info=info("locked", candidate=candidate))
    pre = prereg.load("demo")
    with pytest.raises(ValueError):
        tier.from_results(pre, validate.from_result(runs.average), runs,
                          benchmark=walk(9)["SYNA"].pct_change().fillna(0.0), locked=after,
                          prior_confirmed=True, tradable_declared=True)


def test_a_signal_that_knows_where_the_data_ends_is_warned_about():
    def stops_before_the_end(p):
        left = len(p.prices) - 1 - np.arange(len(p.prices))
        return momentum(p, 20).mul((left > 250).astype(float), axis=0)

    out = probes.lookahead(stops_before_the_end, synthetic_panel(walk(3)), {})
    assert any("where the data ends" in w for w in out.warnings)
    assert probes.lookahead(momentum, synthetic_panel(walk(3)), {}).warnings == []


def test_refreezing_other_code_after_the_read_is_refused(make_prereg, git_root):
    from conftest import git

    digest = make_prereg()
    guard.locked_panel("demo", digest, loader(), "rev")
    (git_root / "code.py").write_text("x = 2\n")
    git(git_root, "commit", "-q", "-am", "tuned after the read")
    with pytest.raises(prereg.PreregError):
        prereg.freeze("demo", "HEAD")


def test_a_price_missing_on_the_last_day_is_no_delisting():
    prices = walk(2)
    prices.iloc[-1, 0] = np.nan
    pan = synthetic_panel(prices)
    held = pd.DataFrame(1 / 3, DAYS[:1], NAMES)
    out = engine.run_weights(pan, held, engine.Costs(0.0), cash="zero", info=None,
                             missing="hold", delisting={"*": -0.3})
    assert out.diagnostics["n_delistings"] == 0 and out.diagnostics["n_missing_prices"] == 1
    named = engine.run_weights(pan, held, engine.Costs(0.0), cash="zero", info=None,
                               missing="hold", delisting={"SYNA": -0.3})
    assert named.diagnostics["n_delistings"] == 1


def test_the_locked_panel_runs_the_frozen_grid_only(make_prereg):
    digest = make_prereg()
    locked = guard.locked_panel("demo", digest, loader(), "rev")
    weights = momentum(locked)
    with pytest.raises(ValueError, match="frozen grid"):
        engine.run_weights(locked, weights, engine.Costs(2.0), cash="tbill",
                           info=info("locked", lookback=90, top=1))
    engine.run_weights(locked, weights, engine.Costs(2.0), cash="tbill",
                       info=info("locked", lookback=63, top=1))


def test_a_copied_preregistration_gives_no_second_read(make_prereg):
    first, copy = make_prereg(), make_prereg("demo_again")
    guard.locked_panel("demo", first, loader(), "rev")
    with pytest.raises(guard.GuardError, match="same rule"):
        guard.locked_panel("demo_again", copy, loader(), "rev")


def test_the_hurdle_uses_the_spread_of_everything_that_was_tried(make_prereg):
    make_prereg()
    dev = guard.dev_panel("demo", loader())
    grid = prereg.load("demo").grid
    runs = engine.run_grid(dev, momentum, grid, engine.Costs(2.0), cash="tbill", info=info())
    pre = prereg.load("demo")
    bench = walk(9)["SYNA"].pct_change().fillna(0.0)

    def judge():
        return tier.from_results(pre, validate.headline(pre, runs), runs, benchmark=bench,
                                 prior_confirmed=True, tradable_declared=True)

    before = judge()
    for k, value in enumerate(np.random.default_rng(0).normal(0, 0.5, 40)):
        registry.record_run(info(lookback=1000 + k), "demo_ds", "2012-01-02:2017-12-29", value)
    after = judge()
    assert before.n_trials == 4 and after.n_trials == 44
    assert after.dsr < before.dsr


def test_rounding_noise_is_no_low_volatility_in_the_mix():
    """A strategy in cash for a year must not get the whole mix because its noise is small."""
    rng = np.random.default_rng(0)
    base = pd.Series(rng.normal(0.0003, 0.01, 1500), DAYS[:1500])
    cand = pd.Series(rng.normal(0.0003, 0.01, 1500), DAYS[:1500])
    cand.iloc[500:900] = 0.0
    noisy = cand.copy()
    noisy.iloc[500:900] = rng.choice([-1, 0, 1], 400) * 1.1e-16
    a, b = (stats.mix_with_base(base, c)["weights"] for c in (cand, noisy))
    pd.testing.assert_frame_equal(a, b)
    assert b["cand"].max() < 0.999
