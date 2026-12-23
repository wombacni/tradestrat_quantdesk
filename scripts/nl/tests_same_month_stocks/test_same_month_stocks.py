"""Tests of same_month_stocks on made-up data only (no file of the store is read).

    <python> -m pytest -q scripts/nl/tests_same_month_stocks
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
if str(ROOT / "scripts" / "nl" / "tests_mom_div") not in sys.path:   # its planned calendar
    sys.path.append(str(ROOT / "scripts" / "nl" / "tests_mom_div"))

import nyse_calendar  # noqa: E402
from bench import engine, prereg, probes  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from scipy.stats import spearmanr  # noqa: E402

from tests_same_month_stocks import (  # noqa: E402
    data,
    report,
    rule,
    run_dev,
    run_locked,
    run_replication,
)

GRID = {"years": [5, 10]}
COSTS = engine.Costs(bps=5.0)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry, read log or store."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    return root


@pytest.fixture(scope="module")
def stocks():
    return report.made_up_stocks()[0]


@pytest.fixture(scope="module")
def market(stocks):
    return rule.prepared(stocks)


def by_hand_month_returns(prices: pd.DataFrame) -> pd.DataFrame:
    """r(i, month) written the slow way: the close on the last session of each month."""
    period = prices.index.to_period("M")
    last = pd.Series(prices.index, index=prices.index).groupby(period).max()
    ends = prices.loc[last.to_numpy()]
    ends.index = last.index
    return ends / ends.shift(1) - 1.0


# ------------------------------------------------------------------------------- calendar
def test_a_decision_is_the_session_before_the_last_of_the_month():
    days = nyse_calendar.planned_sessions("2004-11-01", "2005-06-30")
    rows = rule.decision_rows(days)
    assert [str(days[r].date()) for r, _ in rows] == [
        "2005-01-28", "2005-02-25", "2005-03-30", "2005-04-28", "2005-05-27", "2005-06-29"]
    for row, _ in rows:   # the fill day is the next session and the last one of its month
        fill = days[row + 1]
        assert fill == nyse_calendar.last_session_of_month(fill)


def test_the_first_fill_is_the_one_of_the_pre_registration():
    days = nyse_calendar.planned_sessions("2004-01-02", "2005-03-31")
    first = rule.decision_rows(days)[0][0]
    assert str(days[first + 1].date()) == "2005-01-31"
    late = rule.decision_rows(days, "2005-02-28")[0][0]
    assert str(days[late + 1].date()) == "2005-02-28"


def test_decisions_do_not_depend_on_where_the_data_ends():
    days = nyse_calendar.planned_sessions("2004-06-01", "2006-12-29")
    full = {days[r] for r, _ in rule.decision_rows(days)}
    for cut in (days[300], days[411], pd.Timestamp("2005-08-30"), pd.Timestamp("2005-08-31"),
                pd.Timestamp("2005-09-01")):
        short = days[days <= cut]
        got = {short[r] for r, _ in rule.decision_rows(short)}
        assert got == {d for d in full if d <= cut}


def test_an_unforeseen_closure_before_the_month_end_moves_the_decision_back():
    days = nyse_calendar.planned_sessions("2012-06-01", "2012-12-31")
    days = days[~days.isin(pd.to_datetime(["2012-10-29", "2012-10-30"]))]   # hurricane Sandy
    decided = {str(days[r].date()) for r, _ in rule.decision_rows(days, "2012-06-29")}
    assert "2012-10-26" in decided and "2012-10-31" not in decided


def test_month_returns_use_the_close_of_the_last_session_only():
    days = nyse_calendar.planned_sessions("2003-01-02", "2003-06-30")
    close = np.column_stack([np.linspace(10, 20, len(days)), np.linspace(30, 15, len(days))])
    months = rule.months_of(days)
    close[months.last[2], 1] = np.nan           # no close on the last session of March
    r = rule.month_returns(close, months)
    assert np.isnan(r[0]).all()
    assert r[1, 0] == pytest.approx(close[months.last[1], 0] / close[months.last[0], 0] - 1)
    assert np.isnan(r[2, 1]) and np.isnan(r[3, 1])     # March and April need the March close
    assert np.isfinite(r[4, 1])
    bad = np.zeros(close.shape, dtype=bool)
    bad[months.first[4] + 3, 0] = True          # a marked day in May
    assert np.isnan(rule.month_returns(close, months, bad)[4, 0])
    short = days[:-2]                           # June has not ended: no return for it
    assert np.isnan(rule.month_returns(close[:-2], rule.months_of(short))[-1]).all()


# ------------------------------------------------------------------------------ eligibility
def test_the_eligible_set_applies_every_filter(stocks, market):
    names = list(market.names)
    first = market.decisions[0]
    eligible = set(market.names[first.stocks])
    assert "SYN_000" in eligible                       # still a member in 2005
    assert "SYN_001" not in eligible                   # raw close of 3 USD
    assert "SYN_002" not in eligible                   # traded 1M USD a day
    assert not {"SYN_087", "SYN_088", "SYN_089"} & eligible   # five years of history missing
    assert len(eligible) == len(names) - 5
    last = market.decisions[-1]
    assert "SYN_000" not in set(market.names[last.stocks])    # left the index
    assert {"SYN_087", "SYN_088", "SYN_089"} <= set(market.names[last.stocks])
    hole = stocks.prices.index[stocks.prices["SYN_005"].isna()
                               & (stocks.prices.index > "2001-01-01")][0]
    after = [d for d in market.decisions if 0 < d.row - stocks.prices.index.get_loc(hole) < 60]
    assert after and all("SYN_005" not in set(market.names[d.stocks]) for d in after)


def test_signals_equal_a_computation_by_hand(stocks, market):
    r = by_hand_month_returns(stocks.prices)
    for d in (market.decisions[0], market.decisions[17], market.decisions[-1]):
        names = list(market.names[d.stocks])
        x = r[names].sub(r[names].mean(axis=1), axis=0)
        for years in rule.YEARS:
            same = [d.month - 12 * k for k in range(1, years + 1)]
            same = [m for m in same if m in x.index and m > x.index[0]]
            assert np.allclose(d.same[years], x.loc[same].mean().to_numpy(), atol=1e-12)
            off = [d.month - back for back in range(13, 12 * years) if back % 12]
            off = [m for m in off if m in x.index and m > x.index[0]]
            expected = x.loc[off].mean().to_numpy()
            few = x.loc[off].notna().sum().to_numpy() < rule.CONFIG["off_season"]["min_values"]
            assert np.allclose(d.off[years][~few], expected[~few], atol=1e-12)
            assert np.isneginf(d.off[years][few]).all()
        assert len(same) >= 5 and str(d.month - 12) == str(same[0])


def test_the_five_year_cell_uses_five_years_and_the_ten_year_cell_what_there_is(market):
    first, late = market.decisions[0], market.decisions[-1]
    assert np.allclose(first.same[5], first.same[10])          # only five years exist in 2005
    assert not np.allclose(late.same[5], late.same[10])


def test_momentum_counts_the_stocks_own_closes(stocks, market):
    d = market.decisions[30]
    for name in ("SYN_005", "SYN_020"):                        # SYN_005 has a hole
        own = stocks.prices[name].dropna().loc[:stocks.prices.index[d.row]]
        j = list(market.names[d.stocks]).index(name) if name in market.names[d.stocks] else None
        if j is not None:
            assert d.momentum[j] == pytest.approx(own.iloc[-22] / own.iloc[-253] - 1.0)
    assert "SYN_020" in market.names[d.stocks]


# ------------------------------------------------------------------------------- the books
def test_rule_a_holds_fifty_names_at_one_fiftieth(stocks, market):
    for years in rule.YEARS:
        w = rule.rule_a(stocks, years)
        assert ((w > 0).sum(axis=1) == 50).all() and set(np.unique(w)) == {0.0, 0.02}
        d = market.decisions[10]
        chosen = set(w.columns[w.iloc[10] > 0])
        order = np.argsort(-d.same[years], kind="stable")[:50]
        assert chosen == set(market.names[d.stocks][order])
    assert list(rule.rule_a(stocks, 5).index) == [stocks.prices.index[d.row]
                                                  for d in market.decisions]


def test_ties_go_by_ticker(market):
    stocks = np.array([3, 1, 2, 0])
    score = np.array([1.0, 2.0, 2.0 + 1e-15, 0.5])
    assert list(market.names[rule.best(market, stocks, score, 2)]) == ["SYN_001", "SYN_002"]


def test_rule_b_takes_twenty_of_the_forty_momentum_leaders(stocks, market):
    b, rest, whole = rule.rule_b(stocks), rule.shortlist_rest(stocks), rule.shortlist_all(stocks)
    plain = rule.momentum_book(stocks, 40)
    assert ((b > 0).sum(axis=1) == 20).all() and set(np.unique(b)) == {0.0, 0.05}
    assert ((rest > 0).sum(axis=1) == 20).all() and set(np.unique(rest)) == {0.0, 0.05}
    assert not ((b > 0) & (rest > 0)).to_numpy().any()
    assert (((b > 0) | (rest > 0)) == (whole > 0)).to_numpy().all()
    assert ((whole > 0) == (plain > 0)).to_numpy().all()
    assert set(np.unique(whole)) == {0.0, 0.025}
    d = market.decisions[5]
    short = rule.shortlist(market, d)
    signal = dict(zip(market.names[d.stocks], d.same[10], strict=True))
    picked = set(b.columns[b.iloc[5] > 0])
    worst_in = min(signal[n] for n in picked)
    assert all(signal[n] <= worst_in for n in set(market.names[short]) - picked)


def test_comparison_books(stocks, market):
    ew = rule.equal_weight(stocks)
    for i in (0, 20, 47):
        held = ew.iloc[i][ew.iloc[i] > 0]
        assert len(held) == len(market.decisions[i].stocks)
        assert np.allclose(held, 1.0 / len(held))
    spy = rule.benchmark(stocks)
    assert len(spy) == 1 and spy["SYN_SPY"].iloc[0] == 1.0 and spy.to_numpy().sum() == 1.0
    assert spy.index[0] == ew.index[0]
    assert ((rule.momentum_book(stocks, 20) > 0).sum(axis=1) == 20).all()
    off = rule.off_season_book(stocks, 10)
    assert ((off > 0).sum(axis=1) == 50).all()
    assert not (off > 0).equals(rule.rule_a(stocks, 10) > 0)


def test_a_later_first_fill_only_drops_the_earlier_rows(stocks):
    whole, late = rule.rule_a(stocks, 10), rule.rule_a(stocks, 10, first_fill="2007-06-29")
    assert str(late.index[0].date()) == "2007-06-28"
    pd.testing.assert_frame_equal(whole.loc[late.index[0]:], late)


# -------------------------------------------------------------------------------- look-ahead
@pytest.mark.parametrize("book", ["rule_a", "rule_b", "equal_weight", "momentum_20",
                                  "off_season", "shortlist_rest"])
def test_no_book_looks_ahead(stocks, book):
    for name, signal, params in report.probe_signals(GRID, books=(book,)):
        got = probes.lookahead(signal, stocks, params, cuts=4, seed=1)
        assert got.ok, (name, got.message(), got.errors[:1])
        assert not [w for w in got.warnings if "data ends" in w or "fails" in w], got.warnings


def test_the_benchmark_book_passes_the_probe_without_reacting(stocks):
    got = probes.lookahead(rule.benchmark, stocks, {}, cuts=3)
    assert got.passed and not got.reacts


def test_the_probe_catches_a_rule_that_reads_the_holding_month(stocks):
    def cheat(panel, years):
        m = rule.prepared(panel)
        picks = []
        for d in m.decisions:
            ahead = m.close[min(d.row + 15, len(m.days) - 1), d.stocks] / m.close[d.row, d.stocks]
            picks.append((d.row, rule.best(m, d.stocks, np.nan_to_num(ahead), 50), 0.02))
        return rule._frame(panel, m, picks)
    assert not probes.lookahead(cheat, stocks, {"years": 5}, cuts=4).passed


def test_weights_are_unchanged_when_later_prices_change(stocks):
    cut = stocks.prices.index[1900]
    changed = stocks.prices.copy()
    changed.loc[changed.index > cut] *= 3.0
    other = stocks.with_prices(changed)
    for signal in (lambda p: rule.rule_a(p, 10), rule.rule_b, rule.equal_weight):
        pd.testing.assert_frame_equal(signal(stocks).loc[:cut], signal(other).loc[:cut])


# --------------------------------------------------------------------------- rank correlation
def test_rank_correlations_equal_scipy(stocks, market):
    table = rule.rank_correlations(stocks)
    assert len(table) == len(market.decisions) - 1
    d, following = market.decisions[7], market.decisions[8]
    names = list(market.names[d.stocks])
    start, end = stocks.prices.index[d.row + 1], stocks.prices.index[following.row + 1]
    ahead = (stocks.prices.loc[end, names] / stocks.prices.loc[start, names] - 1.0).to_numpy()
    row = table.loc[start]
    assert row["month"] == str(d.month) and row["n"] == np.isfinite(ahead).sum()
    assert row["same_10"] == pytest.approx(spearmanr(d.same[10], ahead, nan_policy="omit")[0])
    assert row["off_5"] == pytest.approx(spearmanr(d.off[5], ahead, nan_policy="omit")[0])
    assert table["same_10"].mean() > 0.03      # the made-up stocks have a calendar pattern


def test_spearman_handles_ties_and_too_few_values():
    assert rule.spearman(np.array([1.0, 1.0, 2.0, 3.0]), np.array([4.0, 4.0, 5.0, 9.0])) == \
        pytest.approx(1.0)
    assert np.isnan(rule.spearman(np.array([1.0, 2.0]), np.array([2.0, 1.0])))
    assert np.isnan(rule.spearman(np.ones(5), np.arange(5.0)))


# ------------------------------------------------------------------------------ the engine
@pytest.fixture(scope="module")
def books(stocks):
    return report.run_books(stocks, grid=GRID, costs=COSTS, cash="tbill", lag=1, team="t",
                            purpose="dev", other_purpose="robustness")


def test_books_run_and_only_the_free_ones_pay_nothing(books):
    assert set(books) == {"rule_a", "off_season", "rule_b", "benchmark", "equal_weight",
                          "momentum_50", "momentum_20", "shortlist_rest", "shortlist_all"}
    for name, book in books.items():
        daily = report.daily_of(book)
        assert (daily["cost"].sum() == 0) == (name in report.FREE), name
        assert daily["exposure"].iloc[5:].min() > 0.9
    a = books["rule_a"].average.daily
    fills = a.index[a["turnover"] > 0]
    assert all(d == nyse_calendar.last_session_of_month(d) for d in fills)   # filled at D
    assert len(fills) == 48


def test_statistics_have_every_block(stocks, books):
    ranks = rule.rank_correlations(stocks)
    out = report.statistics(books, ppy=252, ranks=ranks, factors=stocks.extra["factors"])
    assert out["errors"] == []
    block = out["rule_a_grid_average"]
    assert block["lo"] < block["sharpe"] < block["hi"]
    assert block["cost_a_year_double"] == pytest.approx(2 * block["cost_a_year"])
    assert 0.2 < block["share_of_book_traded_a_month_one_way"] < 1.0
    assert out["rank_correlation"]["months"] == 47
    assert out["rank_correlation"]["falsifier_not_above_zero"] is False
    assert out["rule_a_minus_off_season_monthly"]["difference"]["n"] == 47
    assert set(out["rule_a_minus_equal_weight_by_calendar_month"]["by_month"]) == \
        {str(k) for k in range(1, 13)}
    assert out["criterion_3_lower_alpha_t"] == min(
        out["rule_a_against_benchmark"]["t_alpha"], out["rule_a_against_equal_weight"]["t_alpha"])
    part = report.statistics(books, ppy=252, ranks=ranks,
                             window=(pd.Timestamp("2007-01-03"), None))
    assert part["errors"] == [] and part["rank_correlation"]["months"] == 24


def test_monthly_returns_drop_incomplete_months():
    days = nyse_calendar.planned_sessions("2005-01-31", "2005-04-15")
    x = pd.Series(0.01, index=days)
    got = report.monthly(x)
    assert [str(m) for m in got.index] == ["2005-02", "2005-03"]
    assert got.iloc[0] == pytest.approx(1.01 ** 19 - 1)


def test_ranks_are_cut_by_holding_month():
    table = pd.DataFrame({"month": ["2018-12", "2019-01", "2019-02"], "n": 3},
                         index=pd.to_datetime(["2018-11-30", "2018-12-31", "2019-01-31"]))
    assert list(report.ranks_in(table, "2019-01-02")["month"]) == ["2019-01", "2019-02"]
    assert list(report.ranks_in(table, "2018-01-02", "2019-01-31")["month"]) == \
        ["2018-12", "2019-01"]


def test_whole_shares_and_lag_zero_run(stocks, books):
    whole = report.run_whole_shares(stocks, grid=GRID, costs=COSTS, cash="tbill", lag=1,
                                    team="t", purpose="robustness")
    block = report.shares_block(whole, {"rule_a": books["rule_a"].average.daily,
                                        "rule_b": books["rule_b"].daily}, 252)
    assert block["rule_a"]["correlation"] > 0.99 and block["rule_b"]["nonzero_targets"] > 0
    lag0 = report.run_lag0(stocks, grid=GRID, costs=COSTS, cash="tbill", team="t",
                           purpose="robustness")
    a0 = lag0["rule_a"].average.daily      # filled on the decision day itself
    assert a0.index[a0["turnover"] > 0][0] == rule.rule_a(stocks, 5).index[1]


# -------------------------------------------------------------------- the delisted set
def test_delisted_columns_are_left_out_unless_asked_for():
    panel, _ = report.made_up_stocks(first="2010-06-01", last="2019-12-31",
                                     eval_start="2016-02-01", delisted=3)
    plain, with_set = rule.prepared(panel), rule.prepared(panel, True)
    assert not [n for n in plain.names if rule.is_delisted_column(n)]
    assert len(with_set.names) == len(plain.names) + 3
    w = rule.rule_a(panel, 5, first_fill="2016-01-29", delisted=True)
    assert str(w.index[0].date()) == "2016-01-28"
    assert rule.equal_weight(panel)[[c for c in panel.prices if rule.is_delisted_column(c)]] \
        .to_numpy().sum() == 0
    held = rule.equal_weight(panel, delisted=True)
    assert held[[c for c in panel.prices if rule.is_delisted_column(c)]].to_numpy().sum() > 0


def test_a_marked_day_removes_the_month_from_the_signal_only_with_the_set():
    panel, _ = report.made_up_stocks(first="2010-06-01", last="2019-12-31",
                                     eval_start="2016-02-01", delisted=3)
    name = "SYN_DL:000"
    bad = panel.extra["bad_move"].copy()
    bad.loc["2014-03-12", name] = True
    marked = synthetic_panel(panel.prices, panel.rf, extra={**panel.extra, "bad_move": bad},
                             eval_start=panel.eval_start)
    m = rule.prepared(marked, True)
    j = list(m.names).index(name)
    k = int(np.flatnonzero(m.months.code[m.months.first] == 2014 * 12 + 2)[0])
    assert np.isnan(m.month_return[k, j])
    assert np.isfinite(rule.prepared(panel, True).month_return[k, j])
    for d in m.decisions:   # no March of the next five years may use the stock
        if d.month.month == 3 and 2015 <= d.month.year <= 2019:
            assert name not in set(m.names[d.stocks])


def test_a_series_that_ends_while_held_is_sold_at_its_last_close():
    panel, _ = report.made_up_stocks(first="2010-06-01", last="2019-12-31",
                                     eval_start="2016-02-01", delisted=3)
    got = report.run_delisted(panel, grid=GRID, costs=COSTS, cash="tbill", lag=1, team="t",
                              purpose="robustness")
    assert set(got) == {"rule_a", "off_season", "equal_weight", "rule_a_harsh"}
    ended = got["equal_weight"].diagnostics["delistings"]
    assert len(ended) == 3 and all(e["return"] == 0.0 for e in ended)
    hit = [e for r in got["rule_a_harsh"].results for e in r.diagnostics["delistings"]]
    assert hit and all(e["return"] == -0.3 for e in hit)
    soft, harsh = got["rule_a"].average.daily["net"], got["rule_a_harsh"].average.daily["net"]
    assert np.prod(1 + harsh) < np.prod(1 + soft)
    first = pd.Timestamp(min(e["date"] for e in hit))
    assert np.allclose(soft.loc[:first].iloc[:-1], harsh.loc[:first].iloc[:-1])
    days = report.invested(got["rule_a"].average.daily).index
    assert str(days[0].date()) == "2016-02-01"


def test_last_stretch_and_set_series():
    assert report.rounded(1.23456789, 3) == 1.235
    assert data.last_stretch(np.array([0, 1, 2, 30, 31, 60, 61, 62]), 20) == 5
    assert data.last_stretch(np.array([0, 1, 2, 23, 24]), 20) == 0
    days = nyse_calendar.planned_sessions("2012-01-03", "2012-12-31")
    close = pd.Series(50.0, index=days)
    close.iloc[100:] = 25.0         # a 2-for-1 split with its row
    close.iloc[150:] = 12.0         # a fall of 52% without a split row
    close.iloc[200:] = 20.0         # a rise of 67% without a split row
    rows = pd.DataFrame({"close": close, "volume": 1000}).drop(days[20:50])   # a long hole
    rows.loc[days[180], "close"] = np.nan       # a close that the build of the set nulled
    splits = pd.Series({days[100]: 2.0})
    dividends = pd.Series({days[120]: 0.5})
    got = data.set_series(rows, days, days[-10], splits, dividends)
    assert got.index[0] == days[50] and got.index[-1] == days[-10]
    assert list(got.index[got["bad"]]) == [days[150], days[200]]
    total = got["level"].pct_change()
    assert total[days[100]] == pytest.approx(0.0) and total[days[120]] == pytest.approx(0.02)
    assert got["dollar"].iloc[-1] == pytest.approx(20000.0)
    assert np.isnan(got.loc[days[180], "level"]) and not got.loc[days[180], "bad"]
    assert got.loc[days[180], "dollar"] == pytest.approx(12000.0)
    assert got.loc[days[181], "level"] == pytest.approx(got.loc[days[179], "level"])
    assert got["dollar"].notna().all()
    assert data.set_series(rows.iloc[:0], days, days[-1], splits, dividends) is None


def test_derive_actions_keeps_the_total_return():
    days = pd.bdate_range("2015-01-01", periods=8)
    traded = pd.DataFrame({"SYN_A": [100, 101, 50.5, 51, 50, 50.5, 51, 52.0]}, index=days)
    factor = np.array([0.49, 0.49, 0.98, 0.98, 1.0, 1.0, 1.0, 1.0])   # split, then a dividend
    adjusted = traded.mul(factor, axis=0)
    dividends, splits = data.derive_actions(adjusted, traded)
    assert splits["SYN_A"].iloc[2] == pytest.approx(2.0) and (splits["SYN_A"] != 1).sum() == 1
    assert dividends["SYN_A"].iloc[4] == pytest.approx(50 / 0.98 - 50, abs=1e-9)
    rebuilt = (splits["SYN_A"] * traded["SYN_A"] + dividends["SYN_A"]) / traded["SYN_A"].shift(1)
    assert np.allclose(rebuilt.iloc[1:], (adjusted["SYN_A"] / adjusted["SYN_A"].shift(1)).iloc[1:])


# ------------------------------------------------------------------------------ long history
def toy_months(n: int = 96, series: int = 8, seed: int = 3) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    index = pd.date_range("1950-01-31", periods=n, freq="ME")
    return pd.DataFrame(rng.normal(0.01, 0.05, (n, series)), index=index,
                        columns=[f"P{i}" for i in range(series)])


def test_month_sort_equals_a_computation_by_hand():
    r = toy_months()
    got = rule.month_sort(r, 5, 2)
    assert got["top"].iloc[:60].isna().all() and got["top"].iloc[60:].notna().all()
    t = 75
    past = r.iloc[[t - 12 * k for k in range(1, 6)]]
    signal = past.sub(past.mean(axis=1), axis=0).mean()
    best = signal.sort_values(ascending=False).index[:2]
    assert got["top"].iloc[t] == pytest.approx(r.iloc[t][best].mean())
    assert got["all"].iloc[t] == pytest.approx(r.iloc[t].mean()) and got["n"].iloc[t] == 8
    off = rule.month_sort(r, 5, 2, kind="off", bottom=2)
    lags = [t - back for back in range(13, 60) if back % 12]
    past = r.iloc[lags]
    signal = past.sub(past.mean(axis=1), axis=0).mean().sort_values(ascending=False)
    assert off["top"].iloc[t] == pytest.approx(r.iloc[t][signal.index[:2]].mean())
    assert off["bottom"].iloc[t] == pytest.approx(r.iloc[t][signal.index[-2:]].mean())


def test_month_sort_does_not_look_ahead_and_handles_late_series():
    r = toy_months()
    base = rule.month_sort(r, 10, 2)
    changed = r.copy()
    changed.iloc[80:] = changed.iloc[80:][::-1].to_numpy() * 2.0
    pd.testing.assert_frame_equal(base.iloc[:80], rule.month_sort(changed, 10, 2).iloc[:80])
    scaled = r.copy()
    scaled.iloc[75] *= 3.0     # the month's own return does not choose the portfolios
    assert rule.month_sort(scaled, 10, 2)["top"].iloc[75] == pytest.approx(
        3.0 * base["top"].iloc[75])
    late = r.copy()
    late.iloc[:30, 0] = np.nan
    got = rule.month_sort(late, 5, 2)
    assert got["n"].iloc[60] == 7 and got["n"].iloc[95] == 8
    with pytest.raises(ValueError):
        rule.month_sort(r.drop(r.index[10]), 5, 2)


def test_osap_series_is_top_decile_minus_the_mean_of_the_deciles():
    panel = report.made_up_monthly("osap", months=120, eval_start="1932-01-31")
    r = data.monthly_returns(panel)
    table = report.osap_series(panel)
    cfg = rule.CONFIG["long_history"]["osap"]
    one = cfg["signals"][1]
    cols = [data.osap_column("decilesvw", one, p) for p in cfg["deciles"]]
    by_hand = r[cols[-1]] - r[cols].mean(axis=1)
    assert np.allclose(table[f"signal:{one}"], by_hand)
    assert np.allclose(table["main"], table[[f"signal:{s}" for s in cfg["signals"]]].mean(axis=1))
    assert not np.allclose(table["main"], table["equal_weighted"])


def test_months_without_a_value_inside_a_series_are_carried():
    osap = report.made_up_monthly("osap", months=120, eval_start="1932-01-31")
    r = data.monthly_returns(osap)
    empty = data.osap_column("decilesvw", "MomSeasonShort", "05")
    assert np.isnan(r.loc["1933-06-30", empty]) and r[empty].notna().sum() == 119
    cols = [data.osap_column("decilesvw", "MomSeasonShort", p)
            for p in rule.CONFIG["long_history"]["osap"]["deciles"]]
    got = report.osap_series(osap).loc["1933-06-30", "signal:MomSeasonShort"]
    assert got == pytest.approx(r.loc["1933-06-30", cols[-1]]
                                - r.loc["1933-06-30", cols].dropna().mean())
    assert report.osap_series(osap)["main"].notna().all()
    checked = data.check_monthly(osap)
    assert checked["months_without_a_value_inside_a_series"] == {"SYN_" + empty: ["1933-06-30"]}
    industries = report.made_up_monthly("industries", months=438, eval_start="1931-07-31")
    n = report.industry_series(industries, GRID)["eligible"]['{"years": 5}']
    assert n.loc["1943-06-30"] == 49 and n.loc["1943-07-31"] == 48    # the year without Ind07
    assert n.loc["1949-06-30"] == 48 and n.loc["1949-07-31"] == 49    # and five years after it


def test_long_history_rows_pay_the_stated_cost():
    panel = report.made_up_monthly("industries", months=438, eval_start="1931-07-31")
    rows = report.run_long(panel, "industries", grid=GRID, team="t", purpose="replication")
    assert set(rows) == {'same {"years": 5}', 'same {"years": 10}', 'off {"years": 5}',
                         'off {"years": 10}', "same average", "off average"}
    frames = report.industry_series(panel, GRID)
    one = rows['same {"years": 5}'].daily
    before = frames["same"]['{"years": 5}'].reindex(one.index)
    assert np.allclose(one["excess"], (1 + before + one["rf"]) * (1 - 0.001) - 1 - one["rf"])
    assert str(one.index[0].date()) == "1931-07-31" and len(one) == 378
    assert np.allclose(rows["same average"].daily["excess"],
                       (rows['same {"years": 5}'].daily["excess"]
                        + rows['same {"years": 10}'].daily["excess"]) / 2)
    stats = report.long_statistics(rows)
    assert stats["errors"] == [] and stats["same average"]["months"] == 378


# ------------------------------------------------------------------ the readers' scripts
def frozen_copy(nl_root: Path):
    """The real pre-registration, frozen inside the throw-away root."""
    source = ROOT / "docs" / "research" / "next-level" / "prereg" / "same_month_stocks.md"
    target = nl_root / "docs" / "research" / "next-level" / "prereg" / "same_month_stocks.md"
    target.write_bytes(source.read_bytes())
    return prereg.load("same_month_stocks")


def test_locked_smoke_run_and_verdict(nl_root):
    pre = frozen_copy(nl_root)
    out = run_locked.smoke_test(pre)
    assert out["errors"] == [] and out["robustness_with_delisted_set"]["errors"] == []
    verdict = out["verdict"]
    assert verdict["criterion_5_same_sign_and_half"] is True
    assert verdict["falsified_rank_correlation_not_above_zero"] is False
    dl = out["robustness_with_delisted_set"]
    assert dl["with_delisted_set"]["rank_correlation"]["months"] == \
        dl["store_only_same_days"]["rank_correlation"]["months"]
    worse = {**out, "rank_correlation": {"same_month_average": {"mean": -0.01}}}
    assert run_locked.judge(out, worse)["falsified_rank_correlation_not_above_zero"] is True


def test_replication_smoke_run_and_verdict(nl_root):
    pre = frozen_copy(nl_root)
    out = run_replication.smoke_test(pre)
    assert set(out["sets"]) == set(run_replication.SETS)
    side = out["side_reads"]["industries_1963_2026"]
    assert "published_number" in side and side["paper sort"]["months"] == 762
    assert set(side["same average"]) >= {"papers_sample_1963_2011", "from_2012"}
    verdict = out["verdict"]
    assert isinstance(verdict["criterion_6"], bool)

    def fake(mean_a, t_a, mean_b, t_b):
        return {"osap_before_1963": {"main": {"mean_a_month": mean_a, "t_newey_west": t_a}},
                "industries_before_1963": {"same average": {"mean_a_month": mean_b,
                                                            "t_newey_west": t_b}}}
    sides = out["side_reads"]
    assert run_replication.judge(fake(0.002, 1.6, 0.001, 0.3), sides)["criterion_6"] is True
    assert run_replication.judge(fake(0.002, 1.6, -0.001, -0.3), sides)["criterion_6"] is False
    assert run_replication.judge(fake(0.002, 1.4, 0.001, 1.4), sides)["criterion_6"] is False
    assert run_replication.judge(fake(0.001, 0.4, 0.002, 2.0), sides)["criterion_6"] is True


def test_the_sets_and_costs_are_those_of_the_pre_registration(nl_root):
    pre = frozen_copy(nl_root)
    assert {r.name for r in pre.replication} == set(run_replication.SETS)
    assert {s.name for s in pre.side_reads} == {s for _, _, s in run_replication.SETS.values()}
    assert pre.grid == {"years": list(rule.YEARS)} and pre.lag == 1 and pre.costs["bps"] == 5
    assert str(pre.dev_start) == str(rule.CONFIG["first_fill"])
    assert run_replication.CONDITION in pre.conditions
    assert run_dev.DELISTED_BOOKS == ("rule_a", "off_season", "equal_weight")
