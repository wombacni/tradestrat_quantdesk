"""Tests of learned_weights_v2 on made-up prices (no real data, no registry row): the estimator,
rules R1 and R2 and what follows from them. What is imported from the parent is tested there.

    <python> -m pytest -q scripts/nl/tests_learned_weights_v2
"""

from __future__ import annotations

import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg  # noqa: E402
from tests_learned_weights import rule as parent_rule  # noqa: E402

from tests_learned_weights_v2 import data, report, rule  # noqa: E402

PRIORS = (60, 240, 960)
BENCH = report.MADE_UP_BENCH
PRE = prereg.load(report.CANDIDATE)      # read before the tests point the bench elsewhere
VOL = rule.NAMES.index("VOL")


@pytest.fixture(autouse=True)
def _no_registry(tmp_path, monkeypatch):
    """Nothing may reach the real registry or results from a test."""
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))


@pytest.fixture(scope="module")
def panel():
    """Volatile stocks rise: the opposite of the published sign of VOL."""
    return report.made_up_us(reversed_premium=0.0015)


@pytest.fixture(scope="module")
def built(panel):
    return rule.us_books(panel, PRIORS, BENCH)


# ------------------------------------------------------------------------------ the estimator
def _moments(seed=0, k=5, n=4000):
    rng = np.random.default_rng(seed)
    x = rng.normal(size=(n, k)) + 0.6 * rng.normal(size=(n, 1))
    y = x @ np.array([0.3, -0.2, 0.0, 0.1, -0.4]) + rng.normal(size=n)
    return x.T @ x / n, x.T @ y / n, x, y


def test_solve_is_ridge_towards_zero_without_a_constraint():
    s, g, x, y = _moments()
    lam = 0.7
    w = rule.solve(s, g, lam)
    stacked = np.vstack([x, np.sqrt(lam * len(x)) * np.eye(5)])
    target = np.r_[y, np.zeros(5)]
    assert np.allclose(w, np.linalg.lstsq(stacked, target, rcond=None)[0])
    assert (w < 0).any() and (w > 0).any()                    # signs are free
    assert np.allclose(rule.solve(s, g, 0.0), np.linalg.lstsq(x, y, rcond=None)[0])
    gradient = 2 * s @ w - 2 * g + 2 * lam * w                # the minimum of the stated objective
    assert np.allclose(gradient, 0.0, atol=1e-10)


def test_solve_against_a_case_computed_by_hand():
    # S + 0.5 I = [[1.5, 0.5], [0.5, 1.5]], its inverse = [[0.75, -0.25], [-0.25, 0.75]]
    s = np.array([[1.0, 0.5], [0.5, 1.0]])
    g = np.array([0.1, -0.2])
    assert np.allclose(rule.solve(s, g, 0.5), [0.125, -0.175])
    # m = 60 months of prior on M = 120 training months is the same lam
    assert np.allclose(rule.solve(s, g, 60 / 120), [0.125, -0.175])
    assert np.allclose(rule.solve(s, np.array([0.3, 0.3]), 0.5), [0.15, 0.15])   # 0.3 / (1.5 + 0.5)


def test_solve_shrinks_to_zero_and_its_direction_tends_to_g():
    s, g, _, _ = _moments(seed=3)
    small, large = rule.solve(s, g, 1.0), rule.solve(s, g, 1e6)
    assert np.linalg.norm(large) < 1e-5 < np.linalg.norm(small)
    assert np.allclose(large / np.linalg.norm(large), g / np.linalg.norm(g), atol=1e-5)


def test_there_is_no_fallback_where_the_parent_fell_back():
    s, g, _, _ = _moments(seed=1)
    g = -np.abs(g)                                            # the signed sum predicts badly
    assert parent_rule.solve(s, g, 0.5)["fallback"]
    w = rule.solve(s, g, 0.5)
    assert not np.allclose(w, w[0]) and w.sum() < 0


def test_the_learner_reverses_a_sign_the_data_reverse(built):
    fitted = built[1]["fits"]
    assert len(fitted) == 7 and fitted[0]["date"] == pd.Timestamp("2005-12-30")
    assert all(f["weights"][m][VOL] < 0 for f in fitted for m in PRIORS)
    last = fitted[-1]
    assert abs(last["weights"][60][VOL]) > abs(last["weights"][240][VOL]) \
        > abs(last["weights"][960][VOL])                      # more prior, smaller weights
    assert last["mean_rank_correlation"]["VOL"] < 0
    calm = report.made_up_us(low_vol_premium=0.0015)          # the published sign holds
    again = rule.us_books(calm, PRIORS, BENCH)[1]["fits"]
    assert all(f["weights"][m][VOL] > 0 for f in again for m in PRIORS)


def test_every_month_from_the_first_fit_has_fitted_weights(built):
    books, model = built
    assert books["prior_60"].index[0] == pd.Timestamp("2005-12-30")
    assert len(model["scored"]) == len(books["prior_60"])
    cross, scores = model["scored"][10]
    day = model["market"].days[cross.row]
    w = parent_rule.latest_weights(model["table"], day)[60].reindex(rule.NAMES).to_numpy()
    assert np.allclose(scores["prior_60"], cross.z @ w)
    assert np.allclose(scores[rule.COMPOSITE], cross.z.sum(axis=1))


def test_fit_dating_and_the_purge_of_63_sessions(built):
    model = built[1]
    market, crosses = model["market"], model["crosses"]
    table = parent_rule.moments(market, crosses)
    horizon = parent_rule.HORIZON
    assert horizon == 63
    for fit in model["fits"]:
        day = market.days[fit["row"]]
        assert day.month == 12 and fit["row"] in market.decisions      # a year's last session
        after = fit["row"] + 1
        assert after == len(market.days) or market.days[after].year == day.year + 1
        use = [(s, g) for row, s, g in table if row + horizon + 1 <= fit["row"]]
        assert fit["months"] == len(use)
        # the last training month's target ends on or before the fit date, the next one's after
        rows = [row for row, _, _ in table]
        last = max(r for r in rows if r + horizon + 1 <= fit["row"])
        later = [r for r in rows if r > last]
        assert not later or later[0] + horizon + 1 > fit["row"]
        assert market.days[last] >= parent_rule.FIRST_TRAINING
        s = np.mean([u[0] for u in use], axis=0)
        g = np.mean([u[1] for u in use], axis=0)
        for m in PRIORS:
            assert np.allclose(fit["weights"][m], np.linalg.solve(s + m / len(use) * np.eye(5), g))
    assert min(market.days[row] for row, _, _ in table) >= parent_rule.FIRST_TRAINING


def test_no_price_after_a_fit_date_moves_its_weights_or_the_features_before(panel, built):
    model = built[1]
    fit = model["fits"][3]
    cut = fit["row"]
    prices = panel.prices.copy()
    rng = np.random.default_rng(5)
    prices.iloc[cut + 1 :] = prices.iloc[cut + 1 :].to_numpy() * rng.uniform(
        0.5, 1.5, prices.iloc[cut + 1 :].shape)
    changed = report.base.synthetic_panel(prices, panel.rf, extra=panel.extra,
                                          eval_start=panel.eval_start)
    again = rule.us_books(changed, PRIORS, BENCH)[1]
    for m in PRIORS:
        assert np.allclose(again["fits"][3]["weights"][m], fit["weights"][m])
        assert not np.allclose(again["fits"][4]["weights"][m], model["fits"][4]["weights"][m])
    for old, new in zip(model["crosses"], again["crosses"], strict=True):
        if old.row <= cut:
            assert np.array_equal(old.cols, new.cols) and np.allclose(old.z, new.z)
    # the target of a month uses closes after it: P(t+64) / P(t+1) - 1, never the close of t
    month = next(c for c in model["crosses"] if c.row + horizon_rows() <= cut and len(c.cols))
    before = parent_rule.moments(model["market"], [month])[0]
    market = again["market"]
    bumped = market.close.copy()
    bumped[month.row] *= rng.uniform(0.5, 1.5, bumped.shape[1])              # the decision close
    moved = parent_rule.moments(rule.Market(**{**market.__dict__, "close": bumped}), [month])[0]
    assert np.allclose(before[2], moved[2])
    bumped = market.close.copy()
    bumped[month.row + 1] *= rng.uniform(0.5, 1.5, bumped.shape[1])          # the fill close
    moved = parent_rule.moments(rule.Market(**{**market.__dict__, "close": bumped}), [month])[0]
    assert not np.allclose(before[2], moved[2])


def horizon_rows() -> int:
    return parent_rule.HORIZON + 1


def test_turnover_block_counts_replaced_names(built):
    model = built[1]
    got = report.turnover_block(model)
    assert set(got) == {"prior_60", "prior_240", "prior_960", rule.COMPOSITE, rule.MOM_ONLY,
                        rule.EQUAL}
    assert 0.0 < got["prior_60"]["names_replaced_a_fill"] < 0.6
    assert got["prior_60"]["fills"] == len(model["scored"]) - 1
    half = np.arange(len(model["scored"])) % 2 == 0
    assert report.turnover_block(model, half)["prior_60"]["fills"] < got["prior_60"]["fills"]


# ------------------------------------------------------------------------------------ rule R1
def test_carry_takes_the_last_close_at_most_two_sessions_back():
    nan = np.nan
    close = np.array([[1.0, 1.0, 1.0], [nan, nan, nan], [nan, nan, 3.0], [nan, 4.0, nan],
                      [5.0, 5.0, 5.0]])
    other = close * 10
    (new, new_other), take = rule.carry(close, (other,), np.array([True, True, False]))
    assert np.array_equal(take[:, 0], [False, True, True, False, False])     # three: two carried
    assert np.allclose(new[1:3, 0], 1.0) and np.isnan(new[3, 0])
    assert np.allclose(new[:, 1], [1.0, 1.0, 1.0, 4.0, 5.0])
    assert np.isnan(new[1, 2]) and not take[:, 2].any()                      # a store column
    assert np.allclose(new_other[1:3, 0], 10.0)
    assert np.isnan(close[1, 0])                                             # input untouched


def test_carry_looks_backwards_only():
    rng = np.random.default_rng(0)
    close = rng.uniform(10, 20, (40, 4))
    close[rng.random(close.shape) < 0.2] = np.nan
    mask = np.ones(4, dtype=bool)
    (whole,), _ = rule.carry(close, (), mask)
    for cut in (5, 17, 30):
        (part,), _ = rule.carry(close[: cut + 1], (), mask)
        assert np.array_equal(part, whole[: cut + 1], equal_nan=True)


def test_short_holes_of_delisted_set_series_are_carried_for_features_only(panel):
    market = rule.us_market(panel, BENCH)
    names = list(market.names)
    one, two, three = (names.index(f"SYN{i:03d}.dl") for i in (11, 12, 13))
    assert np.isnan(market.close[:, [one, two, three]]).sum() == 2 + 2 + 3   # closes as they are
    assert not np.isnan(market.feature_close[:, [one, two]]).any()
    assert np.isnan(market.feature_close[:, three]).sum() == 1               # the third session
    hole = int(np.flatnonzero(np.isnan(market.close[:, one]))[0])
    assert market.feature_close[hole, one] == market.close[hole - 1, one]
    assert market.carried[:, [one, two, three]].sum() == 2 + 2 + 2
    assert not market.carried[:, [j for j in range(len(names)) if j not in (one, two, three)]].any()


def test_a_carried_name_stays_eligible_and_a_longer_hole_excludes_it(panel):
    market = rule.us_market(panel, BENCH)
    names = list(market.names)
    one, two, three = (names.index(f"SYN{i:03d}.dl") for i in (11, 12, 13))
    crosses = rule.cross_sections(market)
    old = parent_rule.cross_sections(parent_rule.us_market(panel, BENCH))
    hole = int(np.flatnonzero(np.isnan(market.close[:, three]))[0])
    after = [d for d, i in enumerate(market.decisions) if hole < i < hole + 200]
    assert after
    for d in after:
        assert one in crosses[d].cols and two in crosses[d].cols
        assert three not in crosses[d].cols                  # three sessions: not carried
        assert one not in old[d].cols and two not in old[d].cols     # the parent dropped them
    late = [d for d, i in enumerate(market.decisions) if i > hole + 400]
    assert all(three in crosses[d].cols for d in late[2:])


def test_a_hole_in_a_store_series_still_excludes_it(panel):
    market = rule.us_market(panel, BENCH)
    d = len(market.decisions) - 2
    j = 30
    assert j in rule.cross_sections(market)[d].cols
    market.feature_close = market.feature_close.copy()
    market.feature_close[market.decisions[d] - 300, j] = np.nan
    assert j not in rule.cross_sections(market)[d].cols


def test_a_month_end_inside_a_hole_ranks_on_the_last_close_and_the_fill_day_rule_stays():
    panel = report.made_up_us(holes=False, reversed_premium=0.001)
    days = panel.prices.index
    ends = parent_rule.month_end_rows(days)
    end, fill = int(ends[100]), int(ends[110]) + 1
    prices, extra = panel.prices.copy(), {k: v.copy() for k, v in panel.extra.items()}
    for row, name in ((end, "SYN011.dl"), (fill, "SYN012.dl")):
        prices.iloc[row, prices.columns.get_loc(name)] = np.nan
        for key in ("close_raw", "dollar_volume"):
            extra[key].iloc[row, extra[key].columns.get_loc(name)] = np.nan
    holed = report.base.synthetic_panel(prices, panel.rf, extra=extra,
                                        eval_start=panel.eval_start)
    _, model = rule.us_books(holed, PRIORS, BENCH)
    market, names = model["market"], list(model["market"].names)
    a, b = names.index("SYN011.dl"), names.index("SYN012.dl")
    at_end = next(c for c in model["crosses"] if c.row == end)
    assert a in at_end.cols                                   # ranked on the close before
    realised = parent_rule.realised_returns(market, model["scored"])
    month = next(k for k, (c, _) in enumerate(model["scored"]) if c.row == fill - 1)
    cross = model["scored"][month][0]
    assert b in cross.cols                                    # eligible at the month end ...
    ret = realised[month][1]
    assert np.isnan(ret[list(cross.cols).index(b)])           # ... but no close on the fill day
    assert np.isfinite(np.delete(ret, list(cross.cols).index(b))).all()


# ------------------------------------------------------------------------------------ rule R2
def test_split_number():
    assert data.split_number(0.5) == (2, 1.0)
    n, scaled = data.split_number(0.485)
    assert n == 2 and np.isclose(scaled, 0.97)
    assert data.split_number(0.44) is None                    # 12% from a half
    assert data.split_number(1 / 3)[0] == 3
    n, scaled = data.split_number(2.05)
    assert n == -2 and np.isclose(scaled, 1.025)
    assert data.split_number(1.45) is None and data.split_number(0.6) is None
    assert data.split_number(1 / 60) is None and data.split_number(float("nan")) is None


def _jump_case(multiple: float, sessions: int = 80, move: float = -0.515, zeroed: bool = False):
    days = pd.bdate_range("2012-01-02", periods=sessions + 40)
    level = pd.Series(100.0, index=days)
    level.iloc[sessions:] = 100.0 * (1.0 + move)
    dollar = pd.Series(5e7, index=days)
    dollar.iloc[sessions] = 5e7 * multiple
    prices = pd.DataFrame({"AAA.dl": level, "BBB": 50.0})
    jumps = pd.DataFrame([{"column": "AAA.dl", "date": days[sessions], "raw_move": move,
                           "set_to_zero": zeroed}])
    return prices, pd.DataFrame({"AAA.dl": dollar, "BBB": 1e8}), jumps, days[sessions]


def test_r2_rescales_a_split_on_ordinary_volume():
    prices, dollar, jumps, day = _jump_case(1.2)
    new, listed = data.apply_r2(prices, dollar, jumps)
    assert listed[0]["repaired"] and listed[0]["n"] == 2
    before = new["AAA.dl"].loc[:day].iloc[-2]
    assert np.isclose(new["AAA.dl"].loc[day] / before - 1.0, 2 * (1 - 0.515) - 1.0)   # -3%
    assert np.isclose(new["AAA.dl"].iloc[-1], 97.0) and new["BBB"].equals(prices["BBB"])
    assert np.isclose(prices["AAA.dl"].iloc[-1], 48.5)        # the input is not changed


def test_r2_leaves_a_real_move_and_what_the_join_repaired():
    for kwargs, word in (({"multiple": 8.0}, "dollar volume"),
                         ({"multiple": 1.0, "move": -0.44}, "no whole split ratio"),
                         ({"multiple": 1.0, "sessions": 10}, "no dollar volume"),
                         ({"multiple": 1.0, "zeroed": True}, "joined panel")):
        prices, dollar, jumps, _ = _jump_case(**kwargs)
        new, listed = data.apply_r2(prices, dollar, jumps)
        assert not listed[0]["repaired"] and word in listed[0]["class"], listed[0]
        assert new.equals(prices)
    prices, dollar, jumps, day = _jump_case(1.0, move=1.04)   # a reverse split 1:2
    new, listed = data.apply_r2(prices, dollar, jumps)
    assert listed[0]["n"] == -2 and np.isclose(new["AAA.dl"].loc[day], 102.0)


def test_r2_uses_only_sessions_before_the_day():
    prices, dollar, jumps, day = _jump_case(1.2)
    later = dollar.copy()
    later.loc[later.index > day, "AAA.dl"] = 1e12
    assert data.classify(next(jumps.itertuples()), later["AAA.dl"])["repaired"]
    multiple, sessions = data.volume_multiple(dollar["AAA.dl"], day)
    assert np.isclose(multiple, 1.2) and sessions == 60


# ------------------------------------------------------------------------------- the readings
def test_look_ahead_probe_passes_and_reacts(panel):
    got = report.probe(panel, PRIORS, BENCH, cuts=3)
    assert got["ok"], got["message"]
    assert all(got["reacts_to"].values())


def test_probe_catches_a_fit_that_peeks(panel, monkeypatch):
    original = parent_rule.moments

    def peeking(market, crosses):
        return [(row - 200, s, g) for row, s, g in original(market, crosses)]

    monkeypatch.setattr(parent_rule, "moments", peeking)
    assert not report.probe(panel, PRIORS, BENCH, cuts=3)["passed"]


def test_stop_reading_is_no_stop_when_the_learner_runs_against_the_composite(panel, built):
    got = report.stop_reading(panel, built[1], PRIORS)
    means = got["mean_rank_correlation_with_composite"]
    assert got["deciding_cell"] == "prior_60" and got["limit"] == 0.9
    assert means["prior_60"] < 0.9 and not got["stop"]
    calm = report.made_up_us(low_vol_premium=0.004, holes=False)
    again = report.stop_reading(calm, rule.us_books(calm, PRIORS, BENCH)[1], PRIORS)
    assert again["stop"] == (again["mean_rank_correlation_with_composite"]["prior_60"] > 0.9)


def test_weights_block_counts_signs_and_keeps_the_raw_weights(panel, built):
    months = report.months_of(panel, built[1]["market"], built[1]["scored"])
    block = report.weights_block(built[1], PRIORS, months)
    cell = block["by_prior"]["60"]
    assert cell["fits"] == 7 and cell["fits_with_a_negative_weight"]["VOL"] == 7
    assert cell["sign_changes_between_fits"]["VOL"] == 0
    share = cell["share_by_fit"]["2011-12-30"]
    assert np.isclose(sum(abs(v) for v in share.values()), 1.0) and share["VOL"] < 0
    table = report.table_from_json(block, PRIORS)
    assert np.allclose(table.to_numpy(), built[1]["table"][table.columns].to_numpy())
    held = block["holdings_mean_position_on_each_signed_metric"]
    assert held["prior_60"]["VOL"] < 0.35                     # it buys volatility ...
    assert held[rule.COMPOSITE]["VOL"] > 0.55                 # ... the composite calm stocks
    assert held[rule.MOM_ONLY]["MOM"] > 0.6


def test_books_and_both_delisting_rows_run_through_the_engine(panel, built):
    books, model = built
    for name in ("prior_60", "prior_240", "prior_960", rule.COMPOSITE, rule.MOM_ONLY):
        assert ((books[name] > 0).sum(axis=1) == 30).all()
        assert np.allclose(books[name].sum(axis=1), 1.0)
    block, rows = report.books_reading(panel, books, PRE, team="test", purpose="dev",
                                       other_purpose="robustness")
    assert not block["errors"], block["errors"]
    assert rows in (7, 9) and (rows == 9) == bool(block["series_that_ended_while_held"])
    assert 0.0 < block["headline_grid_average"]["turnover_one_way_per_fill"] < 1.0
    assert set(block["headline_against"]) == set(report.COMPARISONS)
    beside = report.run_beside(panel, books, PRE, team="test", purpose="robustness")
    assert set(beside) == {"delisting_0pc", "delisting_minus100pc"}
    assert beside["delisting_minus100pc"].daily["net"].sum() \
        <= beside["delisting_0pc"].daily["net"].sum() + 1e-12
    assert report.CANDIDATE in report.summary_lines("made-up", {"books": block})


def test_split_blocks_cover_the_period(panel, built):
    table = report.rank_table(panel, built[1], PRIORS)
    whole = report.rank_block(table, PRIORS)
    parts = report.split_blocks(table, PRIORS, "2009-01-01")
    assert parts["before_2009"]["months"] + parts["from_2009"]["months"] == whole["months"]
    assert whole["learned"]["mean"] > whole[rule.COMPOSITE]["mean"]      # the planted reversal


# ------------------------------------------------------------------------------ the runners
def _blocks(gap, own, after, t=1.0):
    ranks = {"learned_minus_composite": {"mean": gap, "t": t, "lo": 0.0, "hi": 0.0},
             "learned": {"mean": own, "t": 1.0}, rule.COMPOSITE: {"mean": own - gap, "t": 1.0},
             "after_momentum": {"learned": {"mean": after, "t": 1.0}}}
    return {"rank_correlations": ranks, "books": {"headline_grid_average": {"sharpe": 0.5}}}


def test_the_verdict_follows_the_registered_falsifiers():
    from tests_learned_weights_v2 import run_locked
    dev = _blocks(0.05, 0.05, 0.05)
    assert run_locked.judge(dev, _blocks(-0.01, 0.02, 0.01))["outcome"].startswith("falsified")
    assert run_locked.judge(dev, _blocks(0.01, -0.01, 0.01))["outcome"].startswith("falsified")
    out = run_locked.judge(dev, _blocks(0.01, 0.02, -0.01))
    assert out["falsifier_3_nothing_left_after_momentum"] and out["outcome"].startswith("falsified")
    assert run_locked.judge(dev, _blocks(0.01, 0.02, 0.01, t=2.3))["outcome"].startswith("pass")
    assert run_locked.judge(dev, _blocks(0.01, 0.02, 0.01, t=1.2))["outcome"].startswith("tie")
    bad_dev = _blocks(-0.05, -0.05, -0.05)                    # development does not count
    assert run_locked.judge(bad_dev, _blocks(0.01, 0.02, 0.01, t=2.3))["outcome"].startswith("pass")


def test_locked_runner_on_made_up_data(panel):
    from tests_learned_weights_v2 import run_locked
    run_locked.smoke_test(PRE)
    first = run_locked.run_period(panel, PRE, team="t", purpose="locked", bench=BENCH)
    second = run_locked.run_period(report.later_period(panel, "2009-01-02"), PRE, team="t",
                                   purpose="locked", bench=BENCH)
    verdict = run_locked.judge(first, second)
    assert verdict["outcome"].split()[0] in ("pass", "tie", "falsified")
    assert second["rank_correlations"]["months"] < first["rank_correlations"]["months"]
    assert len(second["weights"]["fits"]) == 7
    text = report.summary_lines("locked", second)
    assert all(f"\n{k} " in text for k in "123456") and text.index("\n2 ") < text.index("\n6 ")
    assert second["turnover"]["prior_60"]["fills"] < first["turnover"]["prior_60"]["fills"]


def test_replication_runner_on_made_up_data(built):
    from tests_learned_weights_v2 import run_replication
    run_replication.smoke_test(PRE, "osap")
    run_replication.smoke_test(PRE, "foreign")
    foreign = run_replication.made_up_foreign()
    out = run_replication.run_foreign(foreign, PRE, built[1]["table"], team="t",
                                      later="2011-01-03")
    assert not out["errors"] and not out["books"]["errors"], (out["errors"], out["books"])
    whole, late = out["whole_period"], out["from_2011"]
    assert not whole["errors"] and not late["errors"]
    assert set(whole["by_country"]) == set(parent_rule.FOREIGN["countries"])
    assert late["rank_correlations"]["months"] < whole["rank_correlations"]["months"]
    verdict = out["verdict"]
    assert verdict["falsified_abroad"] == (verdict["falsifier_4_whole_period"]
                                           or verdict["falsifier_4_months_from_2019"])
    signs = out["weight_signs"]
    assert signs["VOL"]["share_of_months_us_weight_negative"]["60"] == 1.0
    assert 0 <= signs["agreeing_metrics"] <= 5
    osap = run_replication.run_osap(run_replication.made_up_osap(), team="t", prefix="SYN")
    assert set(osap["signals"]) == {*data.OSAP["signals"], "mean_of_the_four"}
    assert "2006_to_2018" in osap["signals"]["RealizedVol"]


def test_data_check_lists_rule_r1(panel):
    got = data.carries(SimpleNamespace(prices=panel.prices, extra=panel.extra), BENCH)
    assert got["delisted_set_columns"] == 3 and got["holes_inside_a_series"] == 7
    assert got["holes_carried"] == 6 and got["holes_left_longer_than_two_sessions"] == 1
    assert got["store_holes_inside_a_series"] == 0
    assert got["hole_runs_by_length_in_sessions"] == {"1": 2, "2": 1, "3": 1}
