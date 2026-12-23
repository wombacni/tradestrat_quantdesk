"""Tests of tech_energy_barbell on made-up data only (no file of the store is read).

    <python> -m pytest -q scripts/nl/tests_tech_energy_barbell
"""

from __future__ import annotations

import shutil
import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, guard, prereg, probes, registry  # noqa: E402
from bench import panel as panel_mod  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_tech_energy_barbell import (  # noqa: E402
    data,
    report,
    rule,
    run_locked,
    run_replication,
)

FREE = engine.Costs(bps=0.0)
A, B, C = "SYN_A", "SYN_B", "SYN_C"


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry, read log or store."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    return root


def toy(first="2001-01-02", last="2004-12-31", late: int = 0):
    """Three funds on NYSE sessions: A rises 0.1% a day, B falls 0.05%, C is flat; C has no
    price on the first ``late`` days."""
    days = data.nyse_sessions(first, last)
    steps = np.arange(len(days))
    prices = pd.DataFrame({A: 100 * 1.001**steps, B: 100 * 0.9995**steps, C: 50.0}, index=days)
    prices.iloc[:late, 2] = np.nan
    return synthetic_panel(prices, pd.Series(0.0001, index=days))


# ------------------------------------------------------------------------------- calendar
def test_reset_day_is_the_last_session_of_the_month_before():
    days = data.nyse_sessions("2001-01-02", "2003-12-31")
    assert [str(d.date()) for d in rule.reset_days(days, 1)] == [
        "2001-12-31", "2002-12-31", "2003-12-31"]
    # 29 March 2002 was Good Friday: the last session of March is the 28th
    assert "2002-03-28" in [str(d.date()) for d in rule.reset_days(days, 4)]
    assert [d.month for d in rule.reset_days(days, 7)] == [6, 6, 6]
    with pytest.raises(ValueError):
        rule.reset_days(days, 13)


def test_month_end_comes_from_the_calendar_not_from_the_end_of_the_data():
    days = data.nyse_sessions("2002-01-02", "2002-12-16")       # ends inside December
    assert len(rule.reset_days(days, 1)) == 0
    assert str(rule.reset_days(days, 12)[-1].date()) == "2002-11-29"
    monthly = pd.date_range("1950-07-31", periods=30, freq="ME")
    assert [str(d.date()) for d in rule.reset_days(monthly, 1, ppy=12)] == [
        "1950-12-31", "1951-12-31", "1952-12-31"]


# ---------------------------------------------------------------------------------- weights
def test_cell_rows_are_the_first_day_and_every_reset_at_half_each():
    panel = toy()
    rows = rule.signal(panel, 1, (A, B))
    assert [str(d.date()) for d in rows.index] == [
        "2001-01-02", "2001-12-31", "2002-12-31", "2003-12-31", "2004-12-31"]
    assert list(rows.columns) == [A, B] and (rows == 0.5).all().all()
    june = rule.signal(panel, 6, (A, B))
    assert [str(d.date()) for d in june.index[:3]] == ["2001-01-02", "2001-05-31", "2002-05-31"]
    with pytest.raises(ValueError):
        rule.signal(panel, 1, (A, A))


def test_first_row_waits_for_both_funds():
    rows = rule.signal(toy(late=7), 1, (A, C))
    assert rows.index[0] == toy().prices.index[7]


def test_lag_one_fill_and_drift_between_resets():
    panel = toy()
    days = panel.prices.index
    got = engine.run_weights(panel, rule.signal(panel, 1, (A, B)), FREE, cash="tbill", info=None)
    held, daily = got.held, got.daily
    # decided at the first close, filled at the second: nothing is held on the first two days
    assert (held.iloc[:2] == 0).all().all()
    assert held.iloc[2][[A, B]].tolist() == [0.5, 0.5]
    assert daily["excess"].iloc[:2].abs().max() == 0 and daily["turnover"].iloc[1] == 1.0
    # weights drift with the prices since the fill
    k = 150
    grown = 0.5 * panel.prices.iloc[k][[A, B]] / panel.prices.iloc[1][[A, B]]
    np.testing.assert_allclose(held.iloc[k + 1][[A, B]], grown / grown.sum(), rtol=1e-12)
    assert held.iloc[k + 1][A] > 0.5 > held.iloc[k + 1][B]
    # the reset decided on the last session of December is filled on the first of January
    fill = days.get_loc(pd.Timestamp("2002-01-02"))
    assert held.iloc[fill][A] > 0.53                       # still drifted on the fill day
    assert held.iloc[fill + 1][[A, B]].tolist() == [0.5, 0.5]
    fills = daily.index[daily["turnover"] > 0]
    assert [str(d.date()) for d in fills] == ["2001-01-03", "2002-01-02", "2003-01-02",
                                              "2004-01-02"]
    after = held.iloc[fill][A] * 1.001 / (1 + daily["pre"].iloc[fill])   # A after that day
    assert daily["turnover"].iloc[fill] == pytest.approx(2 * (after - 0.5), rel=1e-9)


def test_costs_are_charged_on_the_traded_value():
    panel = toy()
    got = engine.run_weights(panel, rule.signal(panel, 1, (A, B)), engine.Costs(bps=5.0),
                             cash="tbill", info=None)
    daily = got.daily
    np.testing.assert_allclose(daily["cost"], daily["turnover"] * 5e-4, atol=1e-15)
    assert daily["cost"].iloc[1] == pytest.approx(5e-4)


def test_never_reset_is_bought_once_and_only_drifts():
    panel = toy()
    rows = rule.never_reset(panel, (A, B))
    assert len(rows) == 1 and rows.index[0] == panel.prices.index[0]
    got = engine.run_weights(panel, rows, FREE, cash="tbill", info=None)
    assert (got.daily["turnover"] > 0).sum() == 1
    grown = 0.5 * panel.prices.iloc[-2][[A, B]] / panel.prices.iloc[1][[A, B]]
    np.testing.assert_allclose(got.held.iloc[-1][[A, B]], grown / grown.sum(), rtol=1e-12)
    wealth = float(np.prod(1 + got.daily["gross"]))
    last = panel.prices.iloc[-1][[A, B]] / panel.prices.iloc[1][[A, B]]
    assert wealth == pytest.approx(0.5 * last.sum() * (1 + 0.0001) ** 2, rel=1e-9)


def test_reset_sells_the_winner():
    """A rises and B falls every day: the yearly reset ends below the pair bought once."""
    panel = toy()
    run = partial(engine.run_weights, panel, costs=FREE, cash="tbill", info=None)
    reset = run(rule.signal(panel, 1, (A, B))).daily["net"]
    never = run(rule.never_reset(panel, (A, B))).daily["net"]
    assert report.cagr(never, 252) > report.cagr(reset, 252)


def test_hold_and_equal_weight():
    panel = toy(late=5)
    hold = rule.hold(panel, C)
    assert len(hold) == 1 and hold.index[0] == panel.prices.index[5] and hold[C].iloc[0] == 1.0
    equal = rule.equal_weight(panel, (A, B, C))
    assert equal.index[0] == panel.prices.index[5] and len(equal) == 5
    np.testing.assert_allclose(equal.to_numpy(), 1 / 3)


def test_pair_enumeration():
    pairs = rule.all_pairs()
    assert len(pairs) == 36 == len(set(pairs)) and "XLE+XLK" in pairs and "XLK+XLE" not in pairs
    assert rule.pair_name(("XLK", "XLE")) == "XLE+XLK" == rule.pair_name(("XLE", "XLK"))
    assert all(a != b and {a, b} <= set(rule.SECTORS) for a, b in (p.split("+") for p in pairs))
    french = rule.all_pairs(data.FRENCH["industries"])
    assert len(french) == 66 and rule.pair_name(data.FRENCH["pair"],
                                                data.FRENCH["industries"]) == "Enrgy+BusEq"
    panel = toy()
    pd.testing.assert_frame_equal(rule.pair_signal(panel, f"{A}+{B}", 1),
                                  rule.signal(panel, 1, (A, B)))


# ---------------------------------------------------------------------- the past-data pair
def correlated_panel():
    """Four funds. Until the end of 2002 P and Q move against each other; from 2003 it is R
    and S."""
    days = data.nyse_sessions("2001-01-02", "2005-12-30")
    rng = np.random.default_rng(3)
    x, y = rng.normal(0, 0.01, (2, len(days)))
    noise = rng.normal(0, 0.01, (len(days), 4))
    early = np.asarray(days < pd.Timestamp("2003-01-01"))
    r = np.column_stack([x, np.where(early, -x, x), y, np.where(early, y, -y)]) + 0.2 * noise
    names = ["SYN_P", "SYN_Q", "SYN_R", "SYN_S"]
    prices = 100 * (1 + pd.DataFrame(r, index=days, columns=names)).cumprod()
    return synthetic_panel(prices), names


def test_past_pair_uses_the_past_window_only():
    panel, names = correlated_panel()
    rows = rule.past_pair(panel, names, lookback=250, first_year=2002)
    assert rule.chosen_pairs(rows) == {"2002-12-31": "SYN_P+SYN_Q", "2003-12-31": "SYN_R+SYN_S",
                                       "2004-12-31": "SYN_R+SYN_S", "2005-12-30": "SYN_R+SYN_S"}
    assert (rows.sum(axis=1) == 1.0).all() and set(np.unique(rows)) == {0.0, 0.5}
    # no choice before first_year, and none without a full window
    assert rule.past_pair(panel, names, lookback=250, first_year=2004).index[0].year == 2004
    assert rule.past_pair(panel, names, lookback=600, first_year=2002).index[0].year == 2003
    # the choice of a year end does not change when later prices change
    changed = panel.prices.copy()
    changed.loc["2003-01-02":] = changed.loc["2003-01-02":].to_numpy()[::-1]
    again = rule.past_pair(synthetic_panel(changed), names, lookback=250, first_year=2002)
    pd.testing.assert_series_equal(rows.loc["2002-12-31"], again.loc["2002-12-31"])


def test_past_pair_is_in_tbills_before_its_first_choice():
    panel, names = correlated_panel()
    got = engine.run_weights(panel, rule.past_pair(panel, names, lookback=250, first_year=2002),
                             FREE, cash="tbill", info=None)
    first = report.invested(got.daily).index[0]
    assert str(first.date()) == "2003-01-03"      # filled on 2 January, earns from the 3rd
    assert got.daily.loc[:"2003-01-02", "excess"].abs().max() == 0


def test_look_ahead_probe():
    panel, names = correlated_panel()
    past = probes.lookahead(partial(rule.past_pair, names=names, lookback=250, first_year=2002),
                            panel, {})
    assert past.ok and not past.warnings
    cell = probes.lookahead(partial(rule.signal, pair=names[:2]), panel, {"rebalance_month": 1})
    assert cell.passed and not cell.reacts and not cell.warnings   # calendar only
    rows = report.probe_all(*report.made_up_daily(last="2006-12-29"), {"rebalance_month": [1, 7]},
                            cuts=3)
    assert all(r["ok"] for r in rows) and len(rows) == 2 + 36 + 5
    assert report.probe_summary(rows)["react_to_prices"] == ["past_pair"]


# ----------------------------------------------------------------------------------- data
def test_french_levels_and_the_monthly_book():
    index = pd.date_range("1950-07-31", periods=30, freq="ME")
    returns = pd.DataFrame({A: 0.02, B: -0.01}, index=index)
    levels = data.french_levels(returns)
    assert str(levels.index[0].date()) == "1950-06-30" and (levels.iloc[0] == 100).all()
    np.testing.assert_allclose(levels.pct_change().iloc[1:], returns)
    rf = pd.Series(0.0, index=levels.index)
    panel = synthetic_panel(levels, rf, eval_start=index[0], ppy=12)
    rows = rule.signal(panel, 1, (A, B))
    assert [str(d.date()) for d in rows.index] == ["1950-06-30", "1950-12-31", "1951-12-31",
                                                   "1952-12-31"]
    got = engine.run_weights(panel, rows, FREE, cash="tbill", info=None, lag=0)
    assert got.daily["net"].iloc[0] == pytest.approx(0.005)       # July 1950 is earned in full
    assert got.held.loc["1951-01-31", [A, B]].tolist() == [0.5, 0.5]
    assert got.held.loc["1950-12-31", A] > 0.5


def test_fetch_french_is_cut_at_the_end(monkeypatch, nl_root):
    index = pd.date_range("1926-07-31", "2026-10-31", freq="ME")
    rng = np.random.default_rng(0)
    table = pd.DataFrame(rng.normal(0.01, 0.05, (len(index), 12)), index=index,
                         columns=data.FRENCH["industries"])
    ff3 = pd.DataFrame({"mkt_rf": 0.006, "smb": 0.0, "hml": 0.0, "rf": 0.003}, index=index)
    monkeypatch.setattr(data.loaders_factors, "load_french", lambda file, name: table)
    monkeypatch.setattr(data.loaders_factors, "french_us_factors", lambda freq, model: ff3)
    got = data.fetch_french(None, pd.Timestamp("1998-11-30"))
    prices, rf = got["prices"], got["rf"]
    assert str(prices.index[0].date()) == "1926-06-30" and prices.index[-1] == pd.Timestamp(
        "1998-11-30")
    assert list(prices.columns) == [*data.FRENCH["industries"], "Mkt"] and rf.index.equals(
        prices.index)
    assert rf.iloc[0] == 0 and (rf.iloc[1:] == 0.003).all() and not prices.isna().any().any()
    np.testing.assert_allclose(prices["Mkt"].pct_change().iloc[1:], 0.009)
    # the guard takes this shape and counts results from the first return
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    pre = prereg.load(report.CANDIDATE)
    one = pre.replication[0]
    panel = guard._build(pre, data.fetch_french(None, pd.Timestamp(one.end)), kind="replication",
                         dataset=one.dataset, start=one.start, end=one.end, ppy=one.ppy,
                         grid=dict(one.grid))
    assert str(panel.eval_start.date()) == "1926-07-31" and panel.ppy == 12
    assert str(panel.eval_end.date()) == "1998-11-30" and len(panel.prices) == 870
    rows = rule.signal(panel, 1, data.FRENCH["pair"])
    assert str(rows.index[0].date()) == "1926-06-30" and len(rows) == 1 + 72
    assert data.check_french(panel)["months"] == 869


def test_fund_fetch_is_cut_at_the_end(monkeypatch):
    days = data.nyse_sessions("2018-11-01", "2019-03-29")
    long = pd.concat([pd.DataFrame({"ticker": n, "adj_close": 10.0 + i, "close": 10.0,
                                    "dividend": 0.0, "split": 0.0}, index=days.rename("date"))
                      for i, n in enumerate(data.FUNDS)])

    def load(names, end=None):
        return long[long["ticker"].isin(names) & (long.index <= pd.Timestamp(end))]

    rates = pd.Series(2.4, index=pd.bdate_range("2018-01-01", "2019-12-31"))
    factors = pd.DataFrame(0.001, index=pd.bdate_range("2018-01-01", "2019-12-31"),
                           columns=[*data.FACTORS, "rf"])
    monkeypatch.setattr(data.xa, "load_etf_daily", load)
    monkeypatch.setattr(data.xa, "load_fred", lambda *a, **k: pd.DataFrame({"DTB3": rates}))
    monkeypatch.setattr(data.quant_store, "read_rates", lambda root: rates.loc[:"2018-12-10"])
    monkeypatch.setattr(data.loaders_factors, "french_us_factors", lambda *a: factors)
    end = pd.Timestamp("2018-12-31")
    got = data.fetch(None, end)
    assert got["prices"].index[-1] == end and list(got["prices"].columns) == list(data.FUNDS)
    assert got["extra"]["factors"].index[-1] == end
    assert list(got["extra"]["factors"].columns) == list(data.FACTORS)
    assert got["rf"].iloc[1] == pytest.approx(0.024 / 360)
    assert list(data.fetch_side(None, end)["prices"].columns) == ["XLK", "XLE", "SPY"]
    assert set(data.fetch_check(None, end)["extra"]) == {"close", "dividend", "split", "factors"}
    with pytest.raises(ValueError, match="duplicate"):
        monkeypatch.setattr(data.xa, "load_etf_daily", lambda n, end=None: pd.concat([long, long]))
        data.fetch(None, end)


def test_data_check_finds_what_it_should():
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

    clean = data.check(Named(adj, extra))
    assert data.problems(clean) == [] and clean["funds"]["XLK"]["dividends"] == 1
    assert clean["funds"]["XLK"]["max_abs_gap_to_dividend_identity"] < 1e-12
    holed = adj.drop(index=days[50])
    bad = data.check(Named(holed, extra))
    assert any("missing_sessions" in p for p in data.problems(bad))
    plain = data.check(Named(close, extra))          # closes that carry no dividend
    assert any("does not carry the dividends" in p for p in data.problems(plain))
    days = data.nyse_sessions("2001-09-04", "2001-09-28")     # the rules do not know 11 September
    shut = data.check(Named(adj.iloc[:len(days)].set_axis(days), {
        k: v.iloc[:len(days)].set_axis(days) for k, v in extra.items()}))
    assert shut["closure_days_with_a_price"] == list(data.CLOSURES[:4])


# -------------------------------------------------------------------------------- runners
def test_books_and_statistics_on_made_up_data(nl_root):
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    pre = prereg.load(report.CANDIDATE)
    panel, uni = report.made_up_daily()
    books = report.run_books(panel, uni, grid=pre.grid, costs=engine.Costs(**pre.costs),
                             cash=pre.cash, lag=pre.lag, team="t", purpose="dev",
                             other_purpose="robustness")
    assert len(books["cells"].cells) == 12 and len(books["pairs"].cells) == 36
    out = report.statistics(books, uni, ppy=252, factors=panel.extra["factors"], pre=pre)
    assert out["errors"] == []
    assert out["pairs"]["pairs"] == 36 and 1 <= out["pairs"]["rank_by_sharpe"] <= 36
    january = next(c for c in out["cells"] if c["rebalance_month"] == 1)
    assert january["cagr"] == pytest.approx(out["january_cell"]["cagr"])
    assert january["cagr"] == pytest.approx(out["pairs"]["cagr"])     # the same book twice
    assert all(c["fills"] in (14, 15) for c in out["cells"])
    gain = out["rebalancing_never_reset"]
    assert gain["gain_against_never_reset"] == pytest.approx(
        gain["cagr_reset_each_january"] - gain["cagr_never_reset"])
    assert gain["booth_fama_approximation"] > 0
    assert gain["diversification_return"] == pytest.approx(gain["booth_fama_approximation"],
                                                           abs=0.004)
    assert out["shown"]["first"] > out["window"][0] and out["past_pair"]["first"].year == 2005
    assert out["tier_inputs"]["n_cells"] == 12 and "2005" in out["years"]
    assert not (nl_root / "docs" / "research" / "next-level" / "registry.csv").exists()


def test_rank_carry():
    funds = list(rule.SECTORS)
    rng = np.random.default_rng(1)
    score = dict(zip(funds, rng.normal(size=9), strict=True))
    table = {p: {"sharpe": sum(score[f] for f in p.split("+")), "cagr": rng.normal()}
             for p in rule.all_pairs(funds)}
    same = report.rank_carry(table, table, funds, draws=300)
    assert same["sharpe"]["spearman"] == pytest.approx(1.0) and same["sharpe"]["above_zero"]
    assert same["sharpe"]["p_fund_labels"] < 0.02
    flipped = {p: {k: -v for k, v in row.items()} for p, row in table.items()}
    assert not report.rank_carry(table, flipped, funds, draws=50)["sharpe"]["above_zero"]


def test_readers_scripts_run_on_made_up_data(nl_root):
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    pre = prereg.load(report.CANDIDATE)
    run_locked.smoke_test(pre)
    one = pre.replication[0]
    assert (one.lag, one.ppy, one.grid, one.name) == (0, 12, {}, run_replication.SET)
    run_replication.smoke_test(one)
    panel, uni = report.made_up_monthly()
    out = run_replication.run_set(panel, one, uni, team="t")
    assert out["pairs"]["pairs"] == 66 and out["errors"] == [] and out["ppy"] == 12
    assert out["headline_grid_average"]["n"] == 240
    assert str(out["window"][0].date()) == "1950-07-31"
    assert set(out["falsifier_return_minus_market_not_positive"]) >= {"falsified_by_mean"}


def as_kind(panel, kind: str, grid=None):
    """A made-up panel passed off as one of a real kind, as the guard would build it: the
    engine then checks purposes and cells and writes registry rows (into the test's own root)."""
    return panel_mod.Panel(
        prices=panel.prices, rf=panel.rf, dataset="made up", kind=kind,
        candidate=report.CANDIDATE, eval_start=panel.eval_start, eval_end=panel.eval_end,
        extra=panel.extra, ppy=panel.ppy, grid=grid, token=panel_mod._TOKEN)


def test_registry_rows_of_every_stage(nl_root):
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    pre = prereg.load(report.CANDIDATE)
    daily, uni = report.made_up_daily(eval_start="2008-01-02")
    report.run_books(as_kind(daily, "dev"), uni, grid=pre.grid, costs=engine.Costs(**pre.costs),
                     cash=pre.cash, lag=pre.lag, team="t", purpose="dev",
                     other_purpose="robustness")
    rows = registry.read()
    assert rows["purpose"].value_counts().to_dict() == {"robustness": 43, "dev": 12}
    assert set(rows.loc[rows["purpose"] == "dev", "hypothesis_id"]) == {"H1"}
    # the locked panel carries the frozen grid: every row must be a cell of it or hold all of it
    locked = run_locked.run_period(as_kind(daily, "locked", dict(pre.grid)), pre, uni,
                                   team="reader", purpose="locked")
    assert locked["errors"] == [] and "rebalancing_never_reset_period" in locked
    assert (registry.read()["purpose"] == "locked").sum() == 56
    side = run_locked.run_side(as_kind(daily, "side"), pre,
                               report.Universe(uni.pair, uni.pair, uni.benchmark), team="reader")
    assert side["errors"] == [] and "pairs" not in side
    assert len(registry.read()) == 55 + 56 + 13
    monthly, french = report.made_up_monthly()
    one = pre.replication[0]
    out = run_replication.run_set(as_kind(monthly, "replication", dict(one.grid)), one, french,
                                  team="reader")
    assert out["errors"] == [] and out["data_check"]["missing_months"] == 0
    rows = registry.read()
    assert (rows["purpose"] == "replication").sum() == 71 and rows["result_sharpe"].notna().all()
    assert rows.loc[rows["hypothesis_id"] == "C3_pairs", "note"].iloc[-1].startswith("robustness")
    # the pre-registration allows at most 130 trials: distinct books, whatever the period (the
    # French pair has the parameters of the January cell)
    assert len(rows.drop_duplicates(["hypothesis_id", "params"])) == 55 + 1 + 70 <= 130
    with pytest.raises(ValueError, match="purpose"):
        report.run_books(as_kind(daily, "locked", dict(pre.grid)), uni, grid=pre.grid,
                         costs=engine.Costs(**pre.costs), cash=pre.cash, lag=pre.lag, team="t",
                         purpose="dev", other_purpose="robustness")


def test_missing_price_is_carried_in_the_readers_runs():
    panel, uni = report.made_up_daily(last="2003-12-31")
    prices = panel.prices.copy()
    prices.loc[prices.index[700], uni.pair[0]] = np.nan
    holed = synthetic_panel(prices, panel.rf, extra=panel.extra)
    run = partial(report.run_books, holed, uni, grid={"rebalance_month": [1, 6]},
                  costs=engine.Costs(bps=5.0), cash="tbill", lag=1, team="t", purpose="locked",
                  other_purpose="locked", books=("benchmark", "never_reset", "part_a", "part_b"))
    with pytest.raises(engine.MissingPrice):
        run()
    found = report.diagnostics_block(run(missing="hold"))
    assert found["cells"]["n_missing_prices"] == 2 and "never_reset" in found["other_books"]
