"""Tests of ndx_leaders on made-up prices: the score, eligibility, the lists, the calendar, the
books, the join's pure parts, and the whole path of every runner. Nothing here reads real data
or writes into the registry (QUANTDESK_NL_ROOT points to a temporary folder).

    <python> -m pytest -q scripts/nl/tests_ndx_leaders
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

from bench import engine, prereg, probes, registry  # noqa: E402
from bench import panel as panel_mod  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_mom_div import nyse_calendar  # noqa: E402

from quantdesk import risk_metrics  # noqa: E402
from quantdesk.strategies import momentum_rotation  # noqa: E402
from tests_ndx_leaders import (  # noqa: E402
    foreign,
    published,
    report,
    rule,
    run_locked,
    run_replication,
    stock_join,
)

PRE_COSTS = {"bps": 5, "borrow_bps": 50, "financing_spread": 0.025}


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
    """The pre-registration, read from a copy inside the throw-away root."""
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    return prereg.load(report.CANDIDATE)


@pytest.fixture(scope="module")
def made_up():
    return report.made_up_us()


@pytest.fixture(scope="module")
def market(made_up):
    panel, spec = made_up
    return rule.market_of(panel, spec.bench)


def simple_market(prices: pd.DataFrame, bench: str = "SYN_QQQ", member=None, raw=None):
    names = [c for c in prices.columns if c != bench]
    flags = pd.DataFrame(True, index=prices.index, columns=names) if member is None else member
    return rule.make_market(prices, flags, bench=bench, raw=raw)


def random_prices(days: int = 700, names: int = 30, seed: int = 3) -> pd.DataFrame:
    index = nyse_calendar.planned_sessions("2010-01-04", "2014-12-31")[:days]
    rng = np.random.default_rng(seed)
    market = rng.normal(0.0003, 0.01, days)
    own = rng.normal(0.0, 0.02, (days, names))
    frame = pd.DataFrame(40.0 * np.exp(np.cumsum(market[:, None] + own, axis=0)), index=index,
                         columns=[f"SYN{k:02d}" for k in range(names)])
    frame["SYN_QQQ"] = 100.0 * np.exp(np.cumsum(market))
    return frame


# --------------------------------------------------------------------------------- the score
def test_score_is_the_radar_measure_with_the_index_fund(made_up, market):
    panel, spec = made_up
    i = market.days.get_loc(pd.Timestamp("2012-06-29"))
    cols, score = rule.eligible_scores(market, i)
    log_returns = np.log(panel.prices).diff()
    stocks = log_returns[list(market.names)]
    z = [risk_metrics.excess_move(stocks, log_returns[spec.bench], h, 252)[1].iloc[i]
         for h in rule.HORIZONS]
    wanted = (z[0] + z[1]) / 2.0
    complete = [k for k, c in enumerate(cols)
                if panel.prices[market.names[c]].iloc[i - 509 : i + 1].notna().all()]
    assert len(complete) > 30
    got = pd.Series(score[complete], index=market.names[cols[complete]])
    assert np.allclose(got, wanted[got.index], atol=1e-9)


def test_score_by_hand():
    """One stock: y = 0.5 x + noise in the estimation windows, then a steady extra drift."""
    rng = np.random.default_rng(0)
    x = rng.normal(0.0, 0.01, 504)
    y = 0.5 * x + rng.normal(0.0, 0.004, 504)
    y[252:] += 0.001
    total = 0.0
    for h in (126, 252):
        xe, ye = x[504 - h - 252 : 504 - h], y[504 - h - 252 : 504 - h]
        beta, alpha = np.polyfit(xe, ye, 1)
        resid = ye - alpha - beta * xe
        s = np.sqrt((resid**2).sum() / 250)
        total += (y[-h:].sum() - beta * x[-h:].sum()) / (s * np.sqrt(h))
    assert rule.own_move(y[:, None], x[:, None])[0] == pytest.approx(total / 2, rel=1e-10)


def test_score_uses_no_month_skip_and_reacts_to_the_last_day():
    prices = random_prices()
    m = simple_market(prices)
    i = len(prices) - 1
    cols, before = rule.eligible_scores(m, i)
    bumped = prices.copy()
    bumped.iloc[-1, 0] *= 1.10
    cols2, after = rule.eligible_scores(simple_market(bumped), i)
    assert after[list(cols2).index(0)] > before[list(cols).index(0)]


def test_eligibility_floor_history_membership_and_gaps():
    prices = random_prices()
    names = [c for c in prices.columns if c != "SYN_QQQ"]
    raw = prices[names].copy()
    raw["SYN01"] = 5.0                                        # not above the floor
    member = pd.DataFrame(True, index=prices.index, columns=names)
    member.iloc[-1, 2] = False                                # not a member on d
    prices.iloc[-1, 3] = np.nan                               # no close on d
    prices.iloc[300:305, 4] = np.nan                          # five closes missing: 505 of 510
    prices.iloc[300:306, 5] = np.nan                          # six missing: 504 of 510
    prices.iloc[:250, 6] = np.nan                             # a short history
    m = simple_market(prices, member=member, raw=raw)
    cols, _ = rule.eligible_scores(m, len(prices) - 1)
    assert not {1, 2, 3, 5, 6} & set(cols)
    assert {0, 4, 7} <= set(cols)
    assert len(rule.eligible_scores(m, 503)[0]) == 0           # fewer than 505 rows in all


def test_a_gap_is_bridged_with_own_row_returns():
    """A stock with one missing close gets the score of its own rows: the same as if the index
    were given on those rows only."""
    prices = random_prices(seed=5)
    hole = prices.copy()
    hole.iloc[400, 0] = np.nan
    i = len(prices) - 1
    cols, score = rule.eligible_scores(simple_market(hole), i)
    rows = [k for k in range(i - 505, i + 1) if k != 400]
    y = np.diff(np.log(hole.iloc[rows, 0].to_numpy()))[:, None]
    x = np.diff(np.log(hole["SYN_QQQ"].iloc[rows].to_numpy()))[:, None]
    assert score[list(cols).index(0)] == pytest.approx(rule.own_move(y, x)[0], abs=1e-12)


def test_plain_score_is_the_12_1_return(market, made_up):
    panel, _ = made_up
    i = market.days.get_loc(pd.Timestamp("2013-05-31"))
    cols, _ = rule.eligible_scores(market, i)
    got = rule.trailing_return(market, i, cols, 252, 21)
    filled = panel.prices[list(market.names)].ffill(limit=5)
    wanted = filled.iloc[i - 21] / filled.iloc[i - 252] - 1.0
    assert np.allclose(got, wanted.to_numpy()[cols])


# ----------------------------------------------------------------------------------- the lists
def test_renew_is_select_holdings_with_buffer_2_5():
    rng = np.random.default_rng(1)
    held: list[int] = []
    previous: list[str] = []
    for _ in range(200):
        scores = pd.Series(rng.normal(size=60), index=[f"N{k:02d}" for k in range(60)])
        wanted = momentum_rotation.select_holdings(scores, previous, 10, 2.5)
        ranked = scores.sort_values(ascending=False, kind="mergesort").index.tolist()
        codes = [int(n[1:]) for n in ranked]
        held = rule.renew(held, codes, 10, 25)
        assert [f"N{k:02d}" for k in held] == wanted
        bought = [c for c in held if f"N{c:02d}" not in previous]
        assert all(codes.index(c) < 10 for c in bought)       # purchases come from the best 10
        assert len(held) == 10
        previous = wanted


def test_renew_keeps_sells_and_fills():
    ranked = list(range(40))
    assert rule.renew([], ranked, 10, 25) == list(range(10))
    held = [0, 5, 24, 25, 39]                 # 25 and 39 are off the watch list
    out = rule.renew(held, ranked, 10, 25)
    assert out[:3] == [0, 5, 24] and 25 not in out and 39 not in out
    assert out[3:] == [1, 2, 3, 4, 6, 7, 8]
    assert rule.renew([3, 4], [3, 4], 10, 25) == [3, 4]        # fewer names than places


# -------------------------------------------------------------------------------- the calendar
def test_fill_sessions_and_decision_days():
    days = nyse_calendar.planned_sessions("2013-01-02", "2013-06-28")
    rows = {s: [days[i] for i in rule.fill_rows(days, s, rule.nyse_next, "2013-02-01")]
            for s in (1, 6, 11, 16)}
    assert rows[1][:2] == [pd.Timestamp("2013-01-31"), pd.Timestamp("2013-02-28")]
    assert rows[6][0] == pd.Timestamp("2013-02-07")            # session 6 of February is the 8th
    assert rows[11][0] == pd.Timestamp("2013-02-14")
    assert rows[16][0] == pd.Timestamp("2013-02-22")           # after Washington's birthday
    # Good Friday 29 March 2013: the last session of March is Thursday the 28th
    assert pd.Timestamp("2013-03-28") in rows[1]


def test_sub_accounts_start_on_the_first_fill_day():
    days = nyse_calendar.planned_sessions("2013-01-02", "2013-06-28")
    for s in (6, 11, 16):
        rows = rule.schedule(days, s, rule.nyse_next, "2013-02-01")
        assert days[rows[0]] == pd.Timestamp("2013-01-31")
        assert days[rows[1]] == days[rule.fill_rows(days, s, rule.nyse_next, "2013-02-01")[0]]


def test_schedule_does_not_depend_on_where_the_data_ends():
    days = nyse_calendar.planned_sessions("2012-01-03", "2014-12-31")
    full = [days[i] for i in rule.schedule(days, 1, rule.nyse_next, "2012-06-01")]
    for cut in ("2013-01-31", "2013-02-15", "2014-03-31"):
        short = days[days <= cut]
        got = [short[i] for i in rule.schedule(short, 1, rule.nyse_next, "2012-06-01")]
        assert got == [d for d in full if d <= pd.Timestamp(cut)]


def test_calendar_next_follows_the_given_sessions():
    sessions = pd.DatetimeIndex(["2020-01-02", "2020-01-03", "2020-01-07"])
    following = rule.calendar_next(sessions)
    assert following("2020-01-03") == pd.Timestamp("2020-01-07")
    assert following("2020-01-07") == pd.Timestamp("2020-01-08")   # after the data: a weekday
    assert following(pd.Timestamp("2020-01-10")) == pd.Timestamp("2020-01-13")


# ------------------------------------------------------------------------------------ the books
def test_board_holds_ten_names_at_ten_percent(market):
    weights, notes = rule.book(market, 1, "2011-03-01")
    assert len(weights) == len(notes) > 40
    held = (weights > 0).sum(axis=1)
    assert (held == 10).all()
    assert np.allclose(weights.to_numpy()[weights.to_numpy() > 0], 0.1)
    assert weights["SYN_QQQ"].eq(0).all() and weights["SYN02"].eq(0).all()   # fund; under USD 5
    assert notes["forecast_beta"].between(0.5, 1.6).all()


def test_board_band_by_hand():
    """A name is bought only from the best 10, stays while within the best 25, and is sold after."""
    prices = random_prices(days=900, names=40, seed=11)
    m = simple_market(prices)
    held: list[int] = []
    for one in rule.walk(m, 1, prices.index[520]):
        position = {c: k for k, c in enumerate(one.ranked, 1)}
        for c in one.held:
            assert position[c] <= 25
            if c not in held:
                assert position[c] <= 10
        for c in held:
            if c not in one.held:
                assert position.get(c, 99) > 25
        held = one.held
    assert len(held) == 10


def test_plain_has_no_band_and_equal_weight_is_everything(market):
    plain, _ = rule.book(market, 1, "2011-03-01", kind="plain")
    i = market.days.get_loc(plain.index[5])
    cols, _ = rule.eligible_scores(market, i)
    best = cols[np.argsort(-rule.trailing_return(market, i, cols, 252, 21), kind="stable")[:10]]
    assert set(plain.columns[plain.iloc[5] > 0]) == set(market.names[best])
    equal = rule.equal_weights(market, "2011-03-01")
    row = equal.iloc[5]
    assert (row > 0).sum() == len(cols) and row.sum() == pytest.approx(1.0)


def test_parent_is_the_paper_book_at_lag_1(made_up, market):
    """The five-name rule through the repository's own rotation code: decided on the session
    before the month's last session, filled at that last close."""
    panel, _ = made_up
    names = list(market.names)
    index = panel.prices.index
    longer = index.append(nyse_calendar.rest_of_month(index[-1]))
    close = panel.prices[names].reindex(longer)
    flags = panel.extra["member"][names].reindex(longer, fill_value=False)
    score = close.shift(21) / close.shift(126) - 1.0
    params = {"top_n": 5, "weighting": "equal", "rebalance": "monthly", "buffer": 1.0, "lag": 1}
    orders = momentum_rotation.rotation_weights(close, flags.astype(bool), score,
                                                params).targets.dropna(how="all")
    orders = orders[orders.index <= index[-1]]
    mine = rule.parent_weights(market, "2011-03-01")
    fills = pd.DatetimeIndex([rule.nyse_next(d) for d in mine.index])
    wanted = orders.loc[orders.index >= fills[0]]
    assert list(fills[: len(wanted)]) == list(wanted.index)
    assert np.allclose(mine[names].to_numpy()[: len(wanted)], wanted[names].to_numpy())


def test_index_weights_and_bad_exposure(market):
    frame = rule.index_weights(market, "2011-03-01", 1.25)
    assert frame["SYN_QQQ"].eq(1.25).all() and frame.drop(columns="SYN_QQQ").eq(0).all().all()
    with pytest.raises(ValueError):
        rule.index_weights(market, "2011-03-01", 0.0)


def test_basket_is_the_mean_return_of_yesterdays_members():
    logp = np.log(np.array([[10.0, 20.0, 5.0], [11.0, 20.0, 5.0], [11.0, 22.0, np.nan]]))
    member = np.array([[True, True, False], [True, True, True], [True, True, True]])
    level = rule.basket_log(logp, member)
    assert np.expm1(level[1]) == pytest.approx(0.05)                  # (10% + 0%) / 2
    assert np.expm1(level[2] - level[1]) == pytest.approx(0.05)       # the third has no close


def test_no_look_ahead_on_made_up_data(made_up):
    panel, spec = made_up
    for kind in ("board", "plain", "parent", "equal"):
        got = probes.lookahead(rule.signal, panel, {"book_kind": kind, "session": 6,
                                                    "first_fill": spec.first_fill,
                                                    "bench": spec.bench}, cuts=3)
        assert got.ok, (kind, got.message())
        assert not [w for w in got.warnings if "data ends" in w]


# ----------------------------------------------------------------------- the join, pure parts
def test_split_like_and_pieces():
    assert all(stock_join.split_like(r) for r in (0.5, 0.4975, 3.0))
    assert not stock_join.split_like(0.5083)          # a 2-for-1 with a 1.7% move: not repaired
    assert not stock_join.split_like(0.667) and not stock_join.split_like(1.45)
    assert stock_join.pieces_of(np.array([0, 1, 2, 30, 31, 60]), 20) == [(0, 2), (3, 4), (5, 5)]
    assert stock_join.pieces_of(np.array([0, 21, 22]), 20) == [(0, 2)]


def test_chain_applies_splits_dividends_and_the_jump_rule():
    days = pd.bdate_range("2012-01-02", periods=6)
    close = pd.Series([100.0, 50.0, 51.0, 25.4, 26.0, 13.2], index=days)
    splits = pd.Series([2.0], index=[days[1]])        # a split row: no jump
    cash = pd.Series([1.0], index=[days[2]])
    level, jumps = stock_join.chain(close, splits, cash)
    assert level.iloc[1] == pytest.approx(100.0)                       # 2 * 50 / 100
    assert level.iloc[2] == pytest.approx(100.0 * 52.0 / 50.0)         # the dividend
    assert [j["set_to_zero"] for j in jumps] == [True, False]          # 25.4/51 and 13.2/26
    assert level.iloc[3] == pytest.approx(level.iloc[2])               # set to zero
    assert level.iloc[5] == pytest.approx(level.iloc[4] * 13.2 / 26.0)  # 1.5% off: left as it is


# ---------------------------------------------------------------------- the whole path, made up
@pytest.fixture(scope="module")
def books(made_up):
    panel, spec = made_up
    out = report.run_books(panel, spec, pre_costs=PRE_COSTS, cash="tbill", team="test",
                           purpose="dev", other_purpose="robustness")
    beta = report.headline_beta(out, spec, panel.ppy)
    report.add_index_at_beta(out, panel, spec, "development", beta, pre_costs=PRE_COSTS,
                             cash="tbill", team="test", purpose="robustness")
    return out, beta


def test_forms_are_means_of_their_parts(books):
    out, _ = books
    board = out["board"]
    four = sum(board.sessions[s].daily["net"] for s in report.SESSIONS) / 4
    assert np.allclose(board.four.daily["net"], four)
    assert np.allclose(board.single.daily["net"], board.sessions[1].daily["net"])
    assert np.allclose(board.average.daily["net"],
                       (board.single.daily["net"] + board.four.daily["net"]) / 2)
    assert [c["form"] for c in board.grid.cells] == ["single_date", "four_tranche"]


def test_statistics_have_every_block(made_up, books, pre):
    panel, spec = made_up
    out, beta = books
    assert pre.costs == PRE_COSTS and pre.cash == "tbill" and pre.grid == {
        "form": ["single_date", "four_tranche"]}
    numbers = report.statistics(out, spec, ppy=panel.ppy, factors=panel.extra["factors"], pre=pre)
    assert numbers["errors"] == []
    assert numbers["beta_of_headline_on_index"] == pytest.approx(beta)
    turnover = numbers["turnover"]
    assert turnover["board"]["average"]["turnover_a_year"] < \
        turnover["plain"]["average"]["turnover_a_year"]
    assert turnover["falsifier_turnover_not_lower"] is False
    assert numbers["beta_forecast"]["board"]["decisions"] > 20
    assert 0 < numbers["top_five"]["board"]["top_share"]
    assert set(numbers["tranches"]["board"]["sessions"]) == {"1", "6", "11", "16"}
    assert numbers["tier_inputs"]["n_cells"] == 2
    assert numbers["headline_against_plain"]["return_difference"]["n"] == numbers["n"]
    report.rounded(report.json_safe(numbers))                 # can be written as JSON


def test_index_at_beta_holds_the_exposure_and_pays_financing(made_up, books):
    out, beta = books
    row = out["index_beta_development"].daily
    assert row["exposure"].iloc[30:].mean() == pytest.approx(beta, abs=0.02)
    assert (row["financing"].sum() > 0) == (beta > 1.0)


def test_realised_beta_window(made_up, books):
    out, _ = books
    table = report.realised_betas(out["board"], out["index"].daily)
    daily = out["board"].single.daily
    day = table.index[3]
    fill = daily.index.searchsorted(day, side="right")
    assert daily.index[fill] == out["board"].decisions[1].loc[day, "fill"]
    ys = daily["net"].iloc[fill + 1 : fill + 127]
    xs = out["index"].daily["net"].iloc[fill + 1 : fill + 127]
    assert len(ys) == 126
    assert table.loc[day, "realised"] == pytest.approx(np.polyfit(xs, ys, 1)[0])
    last = daily.index[-1]
    assert (table.index < daily.index[len(daily) - 127]).all() and last not in table.index


def test_costs_name_the_index_fund(made_up):
    _, spec = made_up
    assert report.costs_of(PRE_COSTS, spec).bps == 5.0
    costs = report.costs_of(PRE_COSTS, spec, funds=True)
    assert costs.bps == {"*": 5.0, "SYN_QQQ": 2.0}
    assert isinstance(costs, engine.Costs)


def test_made_up_panel_is_synthetic(made_up):
    panel, _ = made_up
    assert panel.kind == "synthetic" and isinstance(panel, type(synthetic_panel(panel.prices)))


# ------------------------------------------------------------------------- the readers' code
def as_kind(panel, kind: str, grid=None):
    """A made-up panel passed off as one of a real kind, as the guard would build it: the
    engine then checks purposes and cells and writes registry rows (into the test's own root)."""
    return panel_mod.Panel(
        prices=panel.prices, rf=panel.rf, dataset="made up", kind=kind,
        candidate=report.CANDIDATE, eval_start=panel.eval_start, eval_end=panel.eval_end,
        extra=panel.extra, ppy=panel.ppy, grid=grid, static=panel.static,
        token=panel_mod._TOKEN)


def test_readers_scripts_run_on_made_up_data(pre):
    run_locked.smoke_test(pre)
    run_replication.smoke_us(pre)
    run_replication.smoke_intl()
    sets = {r.name: r for r in pre.replication}
    assert set(sets) == set(run_replication.SETS)
    one = sets[run_replication.OSAP_SET]
    assert (one.lag, one.ppy, one.grid, one.skips_month) == (0, 12, {}, True)
    run_replication.smoke_osap(one)
    for name, first in (("ndx_survivors_2007_2012", "2007-03-01"),
                        ("sp500_members_2002_2026", "2002-02-01")):
        assert str(sets[name].evaluate_from) == first == report.spec_of(name).first_fill
    assert str(pre.dev_start) == report.spec_of("ndx").first_fill
    assert str(sets[run_replication.INTL_SET].evaluate_from) == foreign.INTL["first_fill"]


def test_registry_rows_of_every_stage(made_up, pre):
    panel, spec = made_up
    books = report.run_books(as_kind(panel, "dev"), spec, pre_costs=pre.costs, cash=pre.cash,
                             team="t", purpose="dev", other_purpose="robustness")
    report.add_index_at_beta(books, as_kind(panel, "dev"), spec, "development", 1.1,
                             pre_costs=pre.costs, cash=pre.cash, team="t", purpose="robustness")
    rows = registry.read()
    assert rows["purpose"].value_counts().to_dict() == {"robustness": 10, "dev": 6}
    assert set(rows.loc[rows["purpose"] == "dev", "hypothesis_id"]) == {"H1"}
    forms = rows[(rows["hypothesis_id"] == "H1") & ~rows["params"].str.contains("fill_session")]
    assert len(forms) == 2                    # the four-tranche form and the mean of the forms
    # the locked panel carries the frozen grid: every row must be a cell of it or hold all of it
    locked = run_locked.run_period(as_kind(panel, "locked", dict(pre.grid)), pre, spec,
                                   team="reader", frozen_beta=1.1)
    assert locked["errors"] == [] and "index_beta_locked" in locked
    assert (registry.read()["purpose"] == "locked").sum() == 17
    one = {r.name: r for r in pre.replication}
    us = run_replication.run_us(as_kind(panel, "replication", dict(pre.grid)), pre, spec,
                                team="reader")
    assert us["errors"] == [] and us["counts_for_criterion_6"] is False
    intl = foreign.made_up_intl()
    out = foreign.run(as_kind(intl, "replication", dict(pre.grid)), team="reader")
    assert foreign.statistics(out)["errors"] == []
    monthly, names = published.made_up_osap()
    osap = one[run_replication.OSAP_SET]
    got = published.run(as_kind(monthly, "replication", dict(osap.grid)), osap, team="reader",
                        names=names)
    assert published.statistics(got)["errors"] == []
    rows = registry.read()
    assert (rows["purpose"] == "replication").sum() == 16 + 13 + 2
    assert rows["result_sharpe"].notna().all()
    assert len(rows.drop_duplicates(["hypothesis_id", "params"])) <= 40
    with pytest.raises(ValueError, match="purpose"):
        report.run_books(as_kind(panel, "locked", dict(pre.grid)), spec, pre_costs=pre.costs,
                         cash=pre.cash, team="t", purpose="dev", other_purpose="robustness")


def test_locked_verdict():
    dev = {"turnover": {"falsifier_turnover_not_lower": False}, "headline": {"sharpe": 1.0}}
    weak = {"turnover": {"falsifier_turnover_not_lower": True}, "headline": {"sharpe": 0.4}}
    days = pd.bdate_range("2020-01-01", periods=400)
    rng = np.random.default_rng(0)
    plain = pd.DataFrame({"net_2x": rng.normal(0.001, 0.01, 400)}, index=days)
    board = pd.DataFrame({"net_2x": plain["net_2x"] - 0.002 + rng.normal(0, 0.001, 400)},
                         index=days)
    pooled = run_locked.pooled_difference(board.iloc[:200], plain.iloc[:200],
                                          {"board": board.iloc[200:], "plain": plain.iloc[200:]},
                                          252)
    assert pooled["n"] == 400 and pooled["hi"] < 0 and pooled["falsified_interval_below_zero"]
    verdict = run_locked.judge(dev, weak, pooled)
    assert verdict["falsifier_1_turnover_not_lower_in_both"]
    assert verdict["falsifier_2_interval_below_zero"] and verdict["a_falsifier_is_met"]
    assert verdict["criterion_5_same_sign_and_half"] is False
    fine = run_locked.judge(dev, {**dev, "headline": {"sharpe": 0.6}},
                            {**pooled, "falsified_interval_below_zero": False})
    assert not fine["a_falsifier_is_met"] and fine["criterion_5_same_sign_and_half"]
    with pytest.raises(ValueError, match="overlap"):
        run_locked.pooled_difference(board, plain, {"board": board, "plain": plain}, 252)


# ------------------------------------------------------------------------------ foreign set
def test_holes_cut_series_and_set_what_a_position_earns():
    days = pd.bdate_range("2010-01-01", periods=120)
    close = pd.DataFrame({"GB:AAA": 10.0, "GB:BBB": 20.0, "GB:CCC": 30.0}, index=days)
    close.iloc[40:70, 0] = np.nan             # a hole of 30 sessions: two pieces
    close.iloc[60:65, 1] = np.nan             # five sessions: one piece
    close.iloc[80:, 2] = np.nan               # ends 40 sessions before the data
    member = pd.DataFrame(True, index=days, columns=close.columns)
    volume = pd.DataFrame(1.0, index=days, columns=close.columns)
    cut, flags, _, ended = foreign.cut_pieces(close, member, volume, 20)
    assert list(cut.columns) == ["GB:AAA", "GB:AAA#2", "GB:BBB", "GB:CCC"]
    assert cut["GB:AAA"].notna().sum() == 40 and cut["GB:AAA#2"].notna().sum() == 50
    assert not flags["GB:AAA#2"].iloc[:70].any() and flags["GB:AAA#2"].iloc[70:].all()
    assert [e["piece"] for e in ended] == ["GB:AAA", "GB:CCC"]
    listed = pd.DataFrame({"ticker": ["CCC"], "last_bar": [days[79]], "first_bar": [pd.NaT],
                           "class": ["failure"], "country": ["GB"]})
    returns, table = foreign.hole_returns(ended, listed, 20)
    assert returns == {"GB:AAA": -0.30, "GB:CCC": -1.0}
    assert table["listed"].tolist() == [False, True]


def test_pool_counts_a_closed_market_as_zero():
    days = pd.bdate_range("2020-01-01", periods=4)
    a = pd.DataFrame(0.02, index=days, columns=list(foreign.LINEAR))
    b = pd.DataFrame(0.04, index=days[[0, 2]], columns=list(foreign.LINEAR))
    pooled = foreign.pool([a, b], days)
    assert pooled["net"].tolist() == pytest.approx([0.03, 0.01, 0.03, 0.01])
    assert pooled["excess"].tolist() == pytest.approx([0.0, 0.0, 0.0, 0.0])


def test_foreign_books_use_the_sizes_of_the_index():
    panel = foreign.made_up_intl()
    for code, held in (("DE", 4), ("CA", 6), ("GB", 10)):
        country = foreign.country_of(panel, code)
        weights, _ = rule.book(country.market, 1, foreign.INTL["first_fill"], n=held,
                               watch=foreign.INTL["countries"][code]["watch"])
        assert ((weights > 0).sum(axis=1) == held).all()
        assert np.allclose(weights.to_numpy()[weights.to_numpy() > 0], 1.0 / held)
        assert country.market.raw is None and country.market.bench_column is None
        quiet = [n for n in country.market.names if n.endswith("03")]
        assert weights[quiet].eq(0).all().all()                     # no volume: never eligible


# ---------------------------------------------------------------------------- published set
def test_published_cousin_is_the_decile_minus_the_market_less_cost(pre):
    panel, names = published.made_up_osap(months=240)
    one = {r.name: r for r in pre.replication}[published.SET]
    out = published.run(panel, one, names=names)
    returns = out["returns"]
    spread = returns[names["signal"]] - returns[names["market"]]
    wanted = (1 + spread + 0.003) * (1 - 0.01 / 12) - 1 - 0.003
    assert np.allclose(out["main"].daily["excess"], wanted)
    assert len(returns) == 240 and str(returns.index[0].date()) == "1950-06-30"
    numbers = published.statistics(out)
    assert numbers["errors"] == [] and set(numbers["top_decile_minus_market_less_cost"]) == {
        "whole"}                                  # the made-up months end before 2009
    assert numbers["minus_plain_momentum_top_decile"]["whole"]["months"] == 240
