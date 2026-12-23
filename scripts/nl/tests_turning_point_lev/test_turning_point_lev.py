"""Tests of turning_point_lev on made-up data only (no file of the store is read).

    <python> -m pytest -q scripts/nl/tests_turning_point_lev
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg, probes  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_turning_point_lev import (  # noqa: E402
    data,
    readings,
    report,
    rule,
    run_dev,
    run_locked,
    run_replication,
)

FREE = engine.Costs(bps=0.0)
GRID = {"form": ["published", "floor"], "scale": [1.0, 0.5]}
X = "SYN_X"
RF = 0.0001


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry, read log or store."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    return root


@pytest.fixture
def pre(nl_root):
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    return prereg.load(report.CANDIDATE)


def toy(daily: float | np.ndarray = 0.001, first="2001-01-02", last="2003-12-31"):
    """One instrument on NYSE sessions that gains ``daily`` a day (a number or one per day)."""
    days = data.nyse_sessions(first, last)
    steps = np.full(len(days), daily) if np.isscalar(daily) else np.asarray(daily, dtype=float)
    steps = np.concatenate([[0.0], steps[1:]])
    return synthetic_panel(pd.DataFrame({X: 100 * np.cumprod(1 + steps)}, index=days),
                           pd.Series(RF, index=days))


def run(panel, symbol=X, **more):
    options = {"grid": GRID, "costs": FREE, "cash": "tbill", "lag": 1, "team": "t",
               "purpose": "dev", "other_purpose": "robustness", "exchange": rule.FUND_EXCHANGE}
    return report.run_instrument(panel, symbol, **{**options, **more})


def cell(books, form, scale):
    return books.cells.results[books.cells.cells.index({"form": form, "scale": scale})]


# ------------------------------------------------------------------------------- calendar
def test_month_ends_come_from_the_sessions_and_the_last_day_from_the_holiday_rules():
    days = data.nyse_sessions("2002-01-02", "2002-06-28")
    ends = days[rule.ends_month(days)]
    # 29 March 2002 was Good Friday; 28 June is the last session of the data: unknown by itself
    assert [str(d.date()) for d in ends] == ["2002-01-31", "2002-02-28", "2002-03-28",
                                             "2002-04-30", "2002-05-31"]
    assert rule.ends_month(days, "XNYS")[-1] and not rule.ends_month(days[:-1], "XNYS")[-1]
    assert str(rule.following_session(pd.Timestamp("2002-03-28"), "XNYS").date()) == "2002-04-01"
    assert len(rule.ends_month(days[:0])) == 0


def test_own_sessions_and_the_tbill_between_them():
    days = pd.bdate_range("2000-01-03", periods=6)
    rf = pd.Series([0.01, 0.02, 0.03, 0.04, 0.05, 0.06], index=days)
    column = pd.Series([np.nan, 5.0, np.nan, 6.0, 7.0, np.nan], index=days, name="i")
    assert rule.own_sessions(column).equals(days[1:])            # the panel's own calendar
    own = column.dropna().index
    got = rule.own_rf(rf, own)
    assert got.iloc[0] == 0.02 and got.iloc[2] == pytest.approx(0.05)
    assert got.iloc[1] == pytest.approx(1.03 * 1.04 - 1)         # compounded over the closed day
    assert rule.own_rf(rf, days[1:]).equals(rf.iloc[1:].rename("rf"))
    with pytest.raises(ValueError):
        rule.own_sessions(column, pd.DatetimeIndex(["1999-12-31"]))


# --------------------------------------------------------------------------------- states
def test_states_and_the_exposure_of_every_cell_as_registered():
    assert [rule.state_of(a, b) for a, b in ((0.0, 0.0), (0.1, -1e-12), (-1e-12, 0.0), (-1, -1))
            ] == ["bull", "correction", "rebound", "bear"]
    table = {(f, s): [rule.state_exposure(f, s)[x] for x in rule.STATES]
             for f in GRID["form"] for s in GRID["scale"]}
    assert table == {("published", 1.0): [2, 1, 1, 0], ("floor", 1.0): [2, 1, 1, 1],
                     ("published", 0.5): [1.5, 1, 1, 0.5], ("floor", 0.5): [1.5, 1, 1, 1]}
    with pytest.raises(ValueError):
        rule.state_exposure("other", 1.0)
    with pytest.raises(ValueError):
        rule.state_exposure("floor", 0.0)


def test_first_decision_is_the_first_month_end_with_252_returns():
    panel = toy()
    levels, rf = rule.market(panel, X)
    decided = rule.decisions(levels, rf, "XNYS")
    days = panel.prices.index
    with_252 = days[rule.LONG]                                   # 252 returns end here
    ends = days[rule.ends_month(days, "XNYS")]
    assert decided.index[0] == ends[ends >= with_252][0]
    assert decided.index.equals(ends[ends >= with_252]) and (decided["state"] == "bull").all()
    assert decided["s12"].iloc[0] == pytest.approx(rule.LONG * (0.001 - RF))
    assert decided["s1"].iloc[0] == pytest.approx(rule.SHORT * (0.001 - RF))


def test_signs_use_excess_returns_and_the_last_21_and_252_sessions():
    days = data.nyse_sessions("2001-01-02", "2003-12-31")
    steps = np.full(len(days), 0.0003)                  # up, but less than the T-bill after 2002
    panel = toy(steps)
    levels, _ = rule.market(panel, X)
    low, high = pd.Series(0.0001, index=days), pd.Series(0.0005, index=days)
    assert (rule.decisions(levels, low)["state"] == "bull").all()
    assert (rule.decisions(levels, high)["state"] == "bear").all()
    steps = np.full(len(days), 0.001)
    steps[-30:] = -0.004                                # a fall in the last 30 sessions
    fallen = rule.decisions(*rule.market(toy(steps), X), "XNYS")
    assert fallen["state"].iloc[-1] == "correction" and fallen["state"].iloc[-3] == "bull"
    steps = np.full(len(days), -0.001)
    steps[-21:] = 0.002                                 # 21 sessions up after a long fall
    assert rule.decisions(*rule.market(toy(steps), X), "XNYS")["state"].iloc[-1] == "rebound"
    sums = rule.window_sums(pd.Series(np.arange(6.0)), 3)
    assert sums.isna().sum() == 2 and sums.tolist()[2:] == [3.0, 6.0, 9.0, 12.0]


def test_the_grid_of_the_pre_registration_is_the_grid_of_the_rule(pre):
    assert pre.grid == GRID and pre.lag == 1 and pre.cash == "tbill"
    assert set(pre.grid["form"]) == set(rule.FORMS)
    assert pre.costs == {"bps": 2, "borrow_bps": 50, "financing_spread": 0.025}
    assert {r.name: len(data.SETS[r.name]) for r in pre.replication} == {
        "us_market_1927_1968": 1, "nasdaq_composite_1972_1999": 1, "nasdaq_100_1986_1999": 1,
        "non_us_before_1995": 7}
    assert [s.name for s in pre.side_reads] == [data.SIDE]


# ---------------------------------------------------------------------- timing and the engine
def test_fill_is_one_session_after_the_decision_and_the_debit_is_financed():
    panel = toy()
    books = run(panel, with_b=False)
    days = panel.prices.index
    decided = books.decided.index
    fill = days[days.get_loc(decided[0]) + 1]
    daily = cell(books, "published", 1.0).daily
    assert daily.index[0] == fill and books.days[0] == fill      # results from the first fill
    assert daily["long"].iloc[0] == 0 and daily["net"].iloc[0] == pytest.approx(RF)
    assert daily["turnover"].iloc[0] == pytest.approx(2.0)       # bought at that close
    assert daily["long"].iloc[1] == pytest.approx(2.0)
    assert daily["net"].iloc[1] == pytest.approx(2 * 0.001 - (RF + 0.025 / 252))
    assert daily["financing"].iloc[1] == pytest.approx(RF + 0.025 / 252)
    # the exposure drifts down while the price rises and is reset after every month's first fill
    second = days[days.get_loc(decided[1]) + 1]
    before, after = daily["long"].loc[second], daily["long"].iloc[daily.index.get_loc(second) + 1]
    assert before < 2.0 and after == pytest.approx(2.0)
    half = cell(books, "floor", 0.5).daily
    assert half["long"].iloc[1] == pytest.approx(1.5)
    assert half["financing"].iloc[1] == pytest.approx(0.5 * (RF + 0.025 / 252))


def test_a_bear_month_end_takes_the_published_form_to_tbills_one_session_later():
    days = data.nyse_sessions("2001-01-02", "2003-12-31")
    steps = np.full(len(days), 0.001)
    turn = int(np.flatnonzero(days >= "2003-03-03")[0])
    steps[turn:] = -0.01                                # falls from March 2003
    books = run(toy(steps))
    states = books.decided["state"]
    first_bear = states[states == "bear"].index[0]
    assert states.loc[:first_bear].iloc[-2] in ("bull", "correction")
    filled = days[days.get_loc(first_bear) + 1]
    for name, held in (("published", 0.0), ("floor", 1.0)):
        long = cell(books, name, 1.0).daily["long"]
        assert long.loc[filled] > 0.9                   # still held during the fill day
        assert long.iloc[long.index.get_loc(filled) + 1] == pytest.approx(held)
    cash = cell(books, "published", 1.0).daily
    assert cash["net"].iloc[-1] == pytest.approx(RF) and cash["excess"].iloc[-1] == 0


def test_the_probe_finds_no_look_ahead_and_catches_a_peeking_rule():
    panel, names = report.made_up_funds()
    rows = report.probe_all(panel, names, GRID, rule.FUND_EXCHANGE, cuts=4)
    assert len(rows) == 16 and all(r["ok"] and r["passed"] for r in rows)
    assert all(r["reacts"] for r in rows if r["row"] in ("cells", "average"))

    def peeking(panel, form, scale, symbol):
        honest = rule.signal(panel, form, scale, symbol)
        return honest.shift(-1).dropna()                # next month's state, one month early

    got = probes.lookahead(peeking, panel, {"form": "published", "scale": 1.0,
                                            "symbol": names[0]}, cuts=4)
    assert not got.passed


def test_comparison_rows():
    panel, names = report.made_up_funds()
    books = run(panel, names[0])
    days = books.days
    assert np.allclose(books.index.daily["long"].iloc[1:], 1.0)
    assert books.index.daily["turnover"].iloc[1:].sum() == 0     # bought once, held
    key = report.key_of({"form": "floor", "scale": 1.0})
    used = books.constants[key]
    assert used["measured"] and used["k"] == round(used["k_exact"], 2)
    assert used["k_exact"] == pytest.approx(cell(books, "floor", 1.0).daily["long"].mean())
    assert used["b_exact"] == pytest.approx(report.slope(
        cell(books, "floor", 1.0).daily["excess"], books.index_excess()))
    constant = books.constant_k[key].daily
    fills = days[np.flatnonzero(constant["turnover"].to_numpy() > 0)]
    month_firsts = days[1:][days[1:].to_period("M") != days[:-1].to_period("M")]
    assert fills.equals(month_firsts)                   # reset at every month's first session
    after = constant["long"].shift(-1).loc[fills].dropna()
    assert np.allclose(after, used["k"])
    assert set(books.constant_b) == set(books.constant_k) and len(books.financing) == 4
    assert set(books.average) == {1.0, 0.5}


def test_the_200_day_rule():
    days = data.nyse_sessions("2001-01-02", "2003-12-31")
    steps = np.full(len(days), 0.001)
    steps[-60:] = -0.01
    panel = toy(steps)
    levels, rf = rule.market(panel, X)
    dates = rule.decisions(levels, rf, "XNYS").index
    full, half = (rule.average_targets(levels, dates, s) for s in (1.0, 0.5))
    assert full.iloc[0] == 2.0 and half.iloc[0] == 1.5
    assert full.iloc[-1] == 1.0 and half.iloc[-1] == 1.0
    mean = levels.rolling(200).mean()
    assert ((levels > mean).reindex(dates).map({True: 2.0, False: 1.0}) == full).all()


def test_frozen_constants_are_used_and_not_measured_again():
    panel, names = report.made_up_funds()
    given = {report.key_of(c): {"k": 1.07, "b": 0.93} for c in report.validate.grid_cells(GRID)}
    books = run(panel, names[0], constants=given, own_calendar=True)
    one = next(iter(books.constants.values()))
    assert (one["k"], one["b"], one["measured"]) == (1.07, 0.93, False)
    assert one["k_exact"] != 1.07
    for kind, value in ((books.constant_k, 1.07), (books.constant_b, 0.93)):
        daily = next(iter(kind.values())).daily
        fills = np.flatnonzero(daily["turnover"].to_numpy() > 0)
        assert np.allclose(daily["long"].to_numpy()[fills[:-1] + 1], value)
    # a panel on the fund's own calendar: both ways of naming its sessions give the same paths
    plain = run(panel, names[0], constants=given)
    assert plain.cells.average.daily.equals(books.cells.average.daily)


def test_an_index_with_holidays_of_its_own_is_filled_on_its_own_sessions():
    panel, names = report.made_up_indices()
    books = run(panel, "SYN_A", own_calendar=True, exchange=None, with_b=False,
                with_financing=False)
    own = panel.prices["SYN_A"].dropna().index
    assert books.days.isin(own).all() and not books.constant_b and not books.financing
    daily = books.constant_k[report.key_of({"form": "floor", "scale": 1.0})].daily
    fills = daily.index[daily["turnover"].to_numpy() > 0]
    january = fills[fills.month == 1]
    # the series is closed on the first three weekdays of January: the fill waits for its fourth
    assert len(january) >= 10 and all(
        len(pd.bdate_range(f"{d.year}-01-01", d)) == 4 for d in january)
    decided = books.decided.index
    assert decided.isin(own).all() and (decided[decided.month == 12].day >= 28).all()
    rf_own = books.rf.loc[january[0]]
    assert rf_own > 0.0002 * 3                          # the closed days' T-bill is compounded
    with pytest.raises(engine.MissingPrice):            # without its own calendar: holes
        run(panel, "SYN_A", exchange=None, with_b=False, with_financing=False)


def test_real_and_probe_panels_are_checked_before_anything_runs():
    panel, names = report.made_up_funds()
    with pytest.raises(ValueError, match="probe panel"):
        run(panel.with_prices(panel.prices.copy()), names[0])
    with pytest.raises(ValueError, match="no month end"):
        run(toy(last="2001-06-29"))
    with pytest.raises(ValueError, match="no finite constant"):
        run(toy())                                      # an index that gains the same every day


def test_financing_scenario_is_the_base_path_with_the_spread_added_back():
    panel, names = report.made_up_funds()
    books = run(panel, names[0])
    key = report.key_of({"form": "floor", "scale": 1.0})
    base, alt = cell(books, "floor", 1.0).daily, books.financing[key]
    debit = (base["long"] - 1).clip(lower=0)
    assert np.allclose(alt["pre"] - base["pre"], debit * 0.015 / 252)
    assert (alt["net"] >= base["net"]).all() and alt["net"].sum() > base["net"].sum()
    assert np.allclose(alt["excess"], alt["net"] - alt["rf"])
    # against the engine run at T-bill plus 1.0% (allowed on made-up data): first-order equal
    cheap = run(panel, names[0], costs=engine.Costs(bps=0.0, financing_spread=0.010))
    real = cell(cheap, "floor", 1.0).daily["net"]
    assert readings.growth(alt["net"], 252)["cagr"] == pytest.approx(
        readings.growth(real, 252)["cagr"], abs=2e-5)
    assert books.base_spread == 0.025


# -------------------------------------------------------------------------------- readings
def test_loss_readings():
    days = pd.bdate_range("2000-01-03", "2003-12-31")
    rng = np.random.default_rng(0)
    a = pd.Series(rng.normal(0.0003, 0.01, len(days)), index=days)
    b = 1.5 * a
    monthly = readings.months(a)
    assert len(monthly) == 48 and monthly.iloc[0] == pytest.approx(
        np.prod(1 + a.loc["2000-01"]) - 1)
    tail, n = readings.worst_months_mean(monthly)
    assert n == 3 and tail == pytest.approx(np.sort(monthly)[:3].mean())      # 5% of 48, up
    assert readings.worst_months_mean(monthly.iloc[:10])[1] == 1
    got = readings.paired_losses(a, b)
    assert all(got[k]["rule_lost_less"] and got[k]["difference"] > 0 for k in readings.LOSS_KEYS)
    assert got["worst_day"]["rule"] == a.min() and got["months"] == 48
    with pytest.raises(ValueError):
        readings.paired_losses(a, b.iloc[1:])


def test_growth_difference_and_its_two_parts():
    days = pd.bdate_range("2000-01-03", "2007-12-31")
    rng = np.random.default_rng(1)
    a = pd.Series(rng.normal(0.0004, 0.008, len(days)), index=days)
    b = pd.Series(a.mean() + (a - a.mean()) * 2.0, index=days)        # same mean, twice the risk
    got = readings.paired_growth(a, b, 252, n_boot=400, seed=3)
    g, m, d = (got[k] for k in ("growth_difference", "mean_part", "variance_drag_part"))
    assert g["difference"] == pytest.approx(m["difference"] + d["difference"])
    assert abs(m["difference"]) < 1e-12 and d["difference"] > 0
    assert d["difference"] == pytest.approx(
        got["comparison"]["variance_drag"] - got["rule"]["variance_drag"])
    assert d["lo"] > 0 and g["lo"] < g["difference"] < g["hi"]        # the drag part is decided
    assert got["rule"]["cagr"] == pytest.approx(np.prod(1 + a) ** (252 / len(a)) - 1)
    assert readings.paired_growth(a, b, 252, n_boot=400, seed=3) == got
    idx = readings._resample(50, 20, 5.0, np.random.default_rng(0))
    assert idx.shape == (20, 50) and idx.min() >= 0 and idx.max() < 50
    steps = np.diff(idx, axis=1) % 50
    assert 0.6 < (steps == 1).mean() < 0.95                           # blocks of about five


def test_episodes_of_the_one_times_path():
    days = pd.bdate_range("2000-01-03", periods=12)
    #        start 1.0;  1.1   0.88  0.77  0.99   1.1   1.21  1.089  1.21 0.726 0.7986 0.6389
    moves = [0.10, -0.20, -0.125, 0.2857142857142858, 0.1111111111111112, 0.10, -0.10,
             0.1111111111111112, -0.40, 0.10, -0.20, 0.0]
    net = pd.Series(moves, index=days)
    found = readings.episodes(net)
    assert [(e["peak"], e["first"], e["trough"], e["recovered"]) for e in found] == [
        (days[0], days[1], days[2], days[4]), (days[7], days[8], days[10], None)]
    assert found[0]["index_loss"] == pytest.approx(-0.30)        # the 10% fall is not counted
    assert found[1]["index_loss"] == pytest.approx(0.6 * 1.1 * 0.8 - 1)
    start = readings.episodes(pd.Series([-0.25, 0.5], index=days[:2]))
    assert start[0]["peak"] is None and start[0]["first"] == days[0]
    lighter, heavier = 0.5 * net, 1.5 * net
    voted = readings.vote(found, lighter, heavier, "s")
    assert all(v["rule_wins"] for v in voted)
    assert voted[0]["rule_return"] == pytest.approx(0.9 * 0.9375 - 1)
    assert not readings.vote(found, heavier, lighter, "s")[0]["rule_wins"]
    assert not readings.vote(found, lighter, lighter, "s")[0]["rule_wins"]      # no gain: no win


def test_clusters_vote_by_majority_and_the_sign_test():
    def one(series, first, trough, wins):
        return {"series": series, "first": pd.Timestamp(first), "trough": pd.Timestamp(trough),
                "rule_wins": wins}

    voted = [one("a", "2000-01-03", "2000-06-30", True),
             one("b", "2000-06-30", "2001-03-30", False),
             one("c", "2001-03-01", "2001-09-28", True),          # chained into one cluster: 2:1
             one("a", "2002-01-02", "2002-10-09", True),
             one("b", "2002-05-01", "2002-07-23", False),         # a tie
             one("a", "2005-01-03", "2005-03-01", False)]         # one alone
    grouped = readings.clusters(voted)
    assert [(len(c["episodes"]), c["wins"], c["losses"], c["rule_wins"]) for c in grouped] == [
        (3, 2, 1, True), (2, 1, 1, False), (1, 0, 1, False)]
    assert grouped[0]["series"] == ["a", "b", "c"]
    text = [{**v, "first": str(v["first"].date()), "trough": str(v["trough"].date())}
            for v in voted]                                       # as read back from a json file
    assert [c["rule_wins"] for c in readings.clusters(text)] == [True, False, False]
    test = readings.sign_test(grouped)
    assert (test["clusters"], test["wins"], test["holds"]) == (3, 1, False)
    wins = lambda n, k: readings.sign_test([{"rule_wins": i < k} for i in range(n)])  # noqa: E731
    assert wins(12, 10)["holds"] and wins(12, 10)["p_one_sided"] == pytest.approx(79 / 4096)
    assert not wins(12, 9)["holds"] and wins(20, 15)["holds"] and not wins(20, 14)["holds"]
    assert not wins(4, 4)["holds"] and wins(5, 5)["holds"]
    assert readings.sign_test([]) == {"clusters": 0, "wins": 0, "p_one_sided": 1.0,
                                      "level": 0.05, "holds": False}


def test_states_in_force_and_their_tables():
    panel = toy()
    books = run(panel, with_b=False)
    days = books.levels.index
    in_force = readings.state_in_force(books.decided, days)
    first = books.decided.index[0]
    place = days.get_loc(first)
    assert in_force.iloc[:place + 2].isna().all() and in_force.iloc[place + 2] == "bull"
    table = readings.by_state_daily(books.index_excess(), in_force, 252)
    assert table["bull"]["share"] == 1.0 and table["bear"]["days"] == 0
    assert table["bull"]["mean_excess_a_year"] == pytest.approx(252 * (0.001 - RF))
    monthly = readings.by_state_monthly(books.levels, books.rf, books.decided, books.days[0],
                                        books.days[-1])
    assert monthly["bull"]["months"] == len(books.decided) - 1
    assert monthly["bull"]["mean_excess_a_year"] == pytest.approx(12 * 21 * (0.001 - RF), rel=0.05)
    targets = pd.Series([2, 2, 1, 1, 2, 0.0], index=pd.date_range("2000-01-31", periods=6,
                                                                  freq="ME"))
    assert readings.state_changes_a_year(targets, "2000-01-01", "2000-12-31") == pytest.approx(6)


# -------------------------------------------------------------------------------- runners
def test_development_run_and_statistics_on_made_up_data(pre, nl_root):
    panel, names = report.made_up_funds()
    saved = []
    out = run_dev.run_funds(panel, pre, names, team="t", headline_purpose="dev",
                            other_purpose="robustness", tier=True, save=saved.append)
    assert list(out) == list(names) and len(saved) == 2
    head, beside = out[names[0]], out[names[1]]
    assert head["errors"] == [] and beside["errors"] == []
    assert beside["window"][0] > head["window"][0]                # the later fund starts later
    assert len(head["cells"]) == 4 and head["tier_inputs"]["n_cells"] == 4
    assert "tier_inputs" not in beside and head["confirmatory_p"]["against"] == "SPY"
    for row in head["cells"]:
        key = report.key_of({"form": row["form"], "scale": row["scale"]})
        assert row["k_used"] == head["constants"][key]["k"] == round(row["average_exposure"], 2)
        assert row["constant_k"]["average_exposure"] == pytest.approx(row["average_exposure"],
                                                                      abs=0.03)
        assert row["financing_scenario"]["cagr"] >= row["cagr"]
    floor = next(r for r in head["cells"] if (r["form"], r["scale"]) == ("floor", 1.0))
    published = next(r for r in head["cells"] if (r["form"], r["scale"]) == ("published", 1.0))
    assert floor["average_exposure"] > published["average_exposure"]
    assert floor["state_changes_a_year"] < published["state_changes_a_year"]
    paired = head["against_constant_k"]
    assert paired["exposure"]["rule"] == pytest.approx(paired["exposure"]["comparison"], abs=0.03)
    g = paired["growth"]
    assert g["growth_difference"]["difference"] == pytest.approx(
        g["mean_part"]["difference"] + g["variance_drag_part"]["difference"])
    assert set(head["average_200"]) == {"1.0", "0.5"} and "against_constant_b" in head
    assert sum(head["states"]["share_of_month_ends"].values()) == pytest.approx(1.0)
    frozen = run_dev.frozen_constants(out)
    assert set(frozen) == set(names) and all(set(v) == set(head["constants"])
                                             for v in frozen.values())
    report.write_json(nl_root / "result.json", {"instruments": out})        # serialisable
    assert not (nl_root / "docs" / "research" / "next-level" / "registry.csv").exists()
    folder = nl_root / "paths"
    report.save_paths(folder, "dev", saved[0])
    table = pd.read_parquet(folder / f"dev_{names[0]}_daily.parquet")
    assert table.columns.get_level_values(0).nunique() == 20     # 19 rows and the average


def test_readers_scripts_run_on_made_up_data(pre):
    run_locked.smoke_test(pre)
    run_replication.smoke_test(pre)
    panel, names = report.made_up_indices()
    got = run_replication.run_set(panel, pre, names, team="t", purpose="replication", label="x")
    assert all(s["errors"] == [] for s in got["series"].values())
    assert set(got["data_check"]) == set(names)
    one = got["series"]["SYN_C"]
    assert "against_constant_b" not in one and "financing_scenario_average" not in one
    assert all(c["constants_measured_here"] for c in one["cells"])
    broken = run_replication.run_set(panel, pre, ["SYN_A", "NO_SUCH"], team="t",
                                     purpose="replication", label="x")
    assert broken["series"]["NO_SUCH"]["errors"] == ["run"]
    assert broken["series"]["SYN_A"]["errors"] == []


def _stat(series, es, dd, hi, episodes):
    return {"against_constant_k": {
        "losses": {"mean_worst_months": {"rule_lost_less": es},
                   "largest_drawdown": {"rule_lost_less": dd}},
        "growth": {"growth_difference": {"hi": hi}}},
        "episodes": [{"series": series, "first": f, "trough": t, "rule_wins": w}
                     for f, t, w in episodes]}


def test_verdict_over_the_replication_series():
    names = ["US_MARKET", *"abcdefghi"]
    years = [(f"{1930 + 4 * i}-01-02", f"{1931 + 4 * i}-06-30") for i in range(10)]
    good = {n: _stat(n, True, True, 0.01, [(*years[i], True)]) for i, n in enumerate(names)}
    v = report.verdict(good, _stat("SPY", True, True, 0.02, []))
    assert v["complete"] and v["a_loss_readings"] and v["series_holding"] == 10
    assert v["b_sign_test"]["clusters"] == 10 and v["b_sign_test"]["holds"]
    assert v["loss_claim"] == "holds" and not v["insurance_at_a_price_not_a_strategy"]
    # the decisive series fails: (a) fails although nine of ten hold; (b) still holds
    mixed = {**good, "US_MARKET": _stat("US_MARKET", True, False, -0.01, [(*years[0], True)])}
    v = report.verdict(mixed, _stat("SPY", True, True, 0.02, []))
    assert not v["a_loss_readings"] and v["loss_claim"] == "undecided"
    assert v["growth_interval_below_zero"] == {"US_MARKET": True, "development": False}
    assert v["insurance_at_a_price_not_a_strategy"]
    # five of ten hold and the episodes are lost: falsified
    bad = {n: _stat(n, i < 5, True, 0.01, [(*years[i], i < 3)]) for i, n in enumerate(names)}
    v = report.verdict(bad, _stat("SPY", True, True, -0.02, []))
    assert v["series_holding"] == 5 and not v["a_loss_readings"]
    assert not v["b_sign_test"]["holds"] and v["loss_claim"] == "falsified"
    assert v["growth_interval_below_zero"]["development"]
    # episodes of several series in the same months are one vote
    same = {n: _stat(n, True, True, 0.01, [("1987-08-25", "1987-12-04", True)]) for n in names}
    assert report.verdict(same)["b_sign_test"]["clusters"] == 1
    assert not report.verdict({"a": good["a"]})["complete"]


# ----------------------------------------------------------------------------------- data
def test_fund_fetch_is_cut_at_the_end_and_starts_with_the_headline(monkeypatch):
    days = data.nyse_sessions("2018-10-01", "2019-03-29")
    long = pd.concat([pd.DataFrame({"ticker": n, "adj_close": 10.0 + i, "close": 10.0,
                                    "dividend": 0.0, "split": 0.0},
                                   index=days[25 * i:].rename("date"))
                      for i, n in enumerate(reversed(data.FUNDS))])        # QQQ is the longer one

    def load(names, end=None):
        return long[long["ticker"].isin(names) & (long.index <= pd.Timestamp(end))]

    rates = pd.Series(2.4, index=pd.bdate_range("2018-01-01", "2019-12-31"))
    factors = pd.DataFrame(0.001, index=pd.bdate_range("2018-01-01", "2019-12-31"),
                           columns=["mkt_rf", "smb", "hml", "rf"])
    monkeypatch.setattr(data.xa, "load_etf_daily", load)
    monkeypatch.setattr(data.xa, "load_fred", lambda *a, **k: pd.DataFrame({"DTB3": rates}))
    monkeypatch.setattr(data.quant_store, "read_rates", lambda root: rates.loc[:"2018-12-10"])
    monkeypatch.setattr(data.loaders_factors, "french_us_factors", lambda *a: factors)
    end = pd.Timestamp("2018-12-31")
    got = data.fetch_funds(None, end)
    prices = got["prices"]
    assert prices.index[-1] == end and list(prices.columns) == list(data.FUNDS)
    assert prices.index[0] == days[25] and not prices.isna().any().any()   # from SPY's first day
    assert list(got["extra"]["factors"].columns) == ["mkt_rf"]
    assert got["extra"]["factors"].index[-1] == end
    assert got["rf"].iloc[1] == pytest.approx(0.024 / 360) and got["rf"].index.equals(prices.index)
    assert set(data.fetch_funds_check(None, end)["extra"]) == {"close", "dividend", "split",
                                                               "factors"}
    assert data.fetch_funds("2018-12-03", end)["prices"].index[0] == pd.Timestamp("2018-12-03")
    with pytest.raises(ValueError, match="duplicate"):
        monkeypatch.setattr(data.xa, "load_etf_daily", lambda n, end=None: pd.concat([long, long]))
        data.fetch_funds(None, end)


def test_us_market_fetch_has_a_level_before_the_first_return(monkeypatch):
    days = pd.bdate_range("1926-07-01", "1927-12-30")
    table = pd.DataFrame({"mkt_rf": 0.0004, "smb": 0.0, "hml": 0.0, "rf": 0.0001}, index=days)
    monkeypatch.setattr(data.loaders_factors, "french_us_factors", lambda *a: table)
    got = data.fetch_us_market(None, pd.Timestamp("1927-06-30"))
    prices, rf = got["prices"], got["rf"]
    assert list(prices.columns) == ["US_MARKET"] and str(prices.index[0].date()) == "1926-06-30"
    assert prices.index[-1] == pd.Timestamp("1927-06-30") and rf.index.equals(prices.index)
    assert prices.iloc[0, 0] == 100 and rf.iloc[0] == 0 and (rf.iloc[1:] == 0.0001).all()
    np.testing.assert_allclose(prices["US_MARKET"].pct_change().iloc[1:], 0.0005)
    assert data.fetch_of("us_market_1927_1968") is data.fetch_us_market
    assert data.fetch_of(data.SIDE) is data.fetch_us_market
    assert not data.own_calendar("us_market_1927_1968") and data.own_calendar("non_us_before_1995")
    with pytest.raises(KeyError):
        data.fetch_of("other")


def test_index_fetch_is_on_the_union_of_the_calendars(monkeypatch):
    days = pd.bdate_range("1990-01-01", "1990-03-30").rename("date")
    a = pd.DataFrame({"symbol": "^N225", "close": 100.0, "adj_close": 1.0}, index=days[::2])
    b = pd.DataFrame({"symbol": "^FTSE", "close": 50.0, "adj_close": 1.0}, index=days[10:])
    b.iloc[4, b.columns.get_loc("close")] = np.nan         # a row without a close is no session
    long = pd.concat([a, b])

    def load(symbols, end=None):
        return long[long["symbol"].isin(symbols) & (long.index <= pd.Timestamp(end))]

    rates = pd.Series(7.2, index=pd.bdate_range("1989-01-02", "1990-12-31"))
    monkeypatch.setattr(data.xa, "load_index_daily", load)
    monkeypatch.setattr(data.xa, "load_fred", lambda *a, **k: pd.DataFrame({"DTB3": rates}))
    monkeypatch.setattr(data.quant_store, "read_rates", lambda root: rates)
    monkeypatch.setitem(data.SETS, "non_us_before_1995", ("^N225", "^FTSE"))
    got = data.fetch_of("non_us_before_1995")(None, pd.Timestamp("1990-02-28"))
    prices = got["prices"]
    assert list(prices.columns) == ["^N225", "^FTSE"] and prices.index[-1] <= pd.Timestamp(
        "1990-02-28")
    assert prices["^FTSE"].first_valid_index() == days[10] and prices["^N225"].isna().any()
    assert pd.isna(prices.loc[days[14], "^FTSE"]) and not got["rf"].isna().any()
    assert days[11] in prices.index and pd.isna(prices.loc[days[11], "^N225"])
    assert got["rf"].iloc[1] == pytest.approx(2 * 0.072 / 360)      # two calendar days apart
    shape = data.coverage("non_us_before_1995", "1990-02-28")
    assert shape["series"]["^FTSE"]["first"] == str(days[10].date())
    assert shape["series"]["^FTSE"]["levels"] == prices["^FTSE"].notna().sum()


def test_fund_data_check_finds_what_it_should():
    days = data.nyse_sessions("2002-01-02", "2003-12-31")
    names = list(data.FUNDS)
    close = pd.DataFrame({n: 100.0 + np.arange(len(days)) * 0.01 for n in names}, index=days)
    dividend = pd.DataFrame(0.0, index=days, columns=names)
    dividend.iloc[100] = 0.5
    factor = (1 - dividend / close.shift(1)).fillna(1.0)[::-1].cumprod()[::-1].shift(-1)
    adj = close * factor.fillna(1.0)
    extra = {"close": close, "dividend": dividend, "split": dividend * 0}

    class Named:
        """A panel whose columns carry the fund names (the check reads the real names)."""

        def __init__(self, adjusted, extras):
            self.prices, self.extra = adjusted, extras
            self.rf = pd.Series(0.0001, index=adjusted.index)

    clean = data.check_funds(Named(adj, extra))
    assert data.fund_problems(clean) == [] and clean["funds"]["SPY"]["dividends"] == 1
    bad = data.check_funds(Named(adj.drop(index=days[50]), extra))
    assert any("missing_sessions" in p for p in data.fund_problems(bad))
    holed = adj.copy()
    holed.iloc[60, 1] = np.nan
    assert any("missing_inside" in p for p in data.fund_problems(data.check_funds(
        Named(holed, extra))))
    plain = data.check_funds(Named(close, extra))        # closes that carry no dividend
    assert any("does not carry the dividends" in p for p in data.fund_problems(plain))
    panel, _ = report.made_up_indices()
    rough = data.check_series(panel)
    assert rough["SYN_A"]["panel_dates_without_a_level"] > 30 and rough["SYN_A"]["rows"] > 3000
