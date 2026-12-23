"""Tests of season_sectors on made-up data only (no file of the store is read).

    <python> -m pytest -q scripts/nl/tests_season_sectors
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
from bench.panel import synthetic_panel  # noqa: E402

from tests_season_sectors import (  # noqa: E402
    data,
    report,
    rule,
    run_locked,
    run_replication,
)

FREE = engine.Costs(bps=0.0)
W, S, M = "SYN_W", "SYN_S", "SYN_M"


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


def toy(first="2001-01-02", last="2004-12-31", jumps: dict | None = None, rf: float = 0.0):
    """Three instruments on NYSE sessions with flat prices; ``jumps``: {(name, date): return}."""
    days = data.nyse_sessions(first, last)
    returns = pd.DataFrame(0.0, index=days, columns=[W, S, M])
    for (name, day), size in (jumps or {}).items():
        returns.loc[pd.Timestamp(day), name] = size
    return synthetic_panel(100.0 * (1.0 + returns).cumprod(), pd.Series(rf, index=days))


def dates(frame) -> list[str]:
    return [str(d.date()) for d in frame.index]


# ------------------------------------------------------------------------------ half-years
def test_half_years_and_fill_months():
    assert rule.start_month("november") == 11 and rule.start_month("october") == 10
    assert rule.start_month(3) == 3
    assert rule.fill_months(11) == (10, 4) and rule.fill_months(10) == (9, 3)
    assert rule.fill_months(1) == (12, 6) and rule.fill_months(6) == (5, 11)
    assert list(rule.in_winter(range(1, 13), 11)) == [True] * 4 + [False] * 6 + [True] * 2
    assert list(rule.in_winter(range(1, 13), 10)) == [True] * 3 + [False] * 6 + [True] * 3
    for bad in ("december", 0, 13, True, 2.5):
        with pytest.raises(ValueError):
            rule.start_month(bad)


# -------------------------------------------------------------------------------- calendar
def test_the_row_is_dated_the_session_before_the_last_session_of_the_month():
    days = data.nyse_sessions("2001-01-02", "2003-12-31")
    got = rule.decision_rows(days, [10, 4])
    assert [str(d.date()) for d in got] == [
        "2001-04-27", "2001-10-30", "2002-04-29", "2002-10-30", "2003-04-29", "2003-10-30"]
    # Good Friday 29 March 2002: the last session of March is Thursday the 28th
    assert "2002-03-27" in [str(d.date()) for d in rule.decision_rows(days, [9, 3])]


def test_a_special_closure_moves_the_row_not_the_fill():
    days = data.nyse_sessions("2012-09-04", "2012-12-31")       # 29 and 30 October: no session
    assert "2012-10-29" not in [str(d.date()) for d in days]
    assert [str(d.date()) for d in rule.decision_rows(days, [10])] == ["2012-10-26"]


def test_rows_do_not_depend_on_where_the_data_ends():
    days = data.nyse_sessions("2001-01-02", "2003-12-31")
    full = rule.decision_rows(days, rule.ALL_MONTHS)
    for cut in ("2001-04-27", "2002-10-30", "2002-03-27", "2003-06-27", "2001-07-16"):
        short = days[days <= cut]
        assert list(rule.decision_rows(short, rule.ALL_MONTHS)) == list(full[full <= cut])
    assert rule.nyse_following(pd.Timestamp("2012-10-26")) == pd.Timestamp("2012-10-31")
    assert rule.nyse_following(pd.Timestamp("2018-12-31")) == pd.Timestamp("2019-01-02")


def test_old_calendars_with_saturday_sessions_use_the_dates_of_the_data():
    days = pd.date_range("1936-09-01", "1937-01-30", freq="D")
    days = days[days.day_of_week < 6]                           # Monday to Saturday
    got = [str(d.date()) for d in rule.decision_rows(days, [10])]
    assert got == ["1936-10-30"]                # the last session is Saturday 31 October


def test_monthly_rows_are_the_month_ends_themselves():
    index = pd.date_range("1950-06-30", periods=30, freq="ME")
    assert [str(d.date()) for d in rule.decision_rows(index, [10, 4], ppy=12)] == [
        "1950-10-31", "1951-04-30", "1951-10-31", "1952-04-30", "1952-10-31"]


# ----------------------------------------------------------------------------------- books
def test_rule_reverse_and_mix_rows():
    panel = toy()
    lists = ([W], [S, M])
    ours = rule.signal(panel, "november", *lists)
    assert dates(ours)[:4] == ["2001-01-02", "2001-04-27", "2001-10-30", "2002-04-29"]
    assert ours.iloc[0].to_dict() == {W: 1.0, S: 0.0, M: 0.0}      # January: winter
    assert ours.iloc[1].to_dict() == {W: 0.0, S: 0.5, M: 0.5}
    mirror = rule.reverse(panel, "november", *lists)
    assert mirror.index.equals(ours.index)
    assert mirror.iloc[0].to_dict() == {S: 0.5, M: 0.5, W: 0.0}
    both = rule.mix(panel, "november", *lists)
    assert both.index.equals(ours.index)
    assert (both == pd.Series({W: 0.5, S: 0.25, M: 0.25})).all().all()
    early = rule.signal(panel, "october", *lists)
    assert dates(early)[:3] == ["2001-01-02", "2001-03-29", "2001-09-27"]
    with pytest.raises(ValueError):
        rule.mix(panel, "november", [W], [W, S])


def test_first_row_takes_the_half_year_of_the_first_day_it_earns():
    summer = toy(first="2001-06-01")
    assert rule.signal(summer, "november", [W], [S]).iloc[0].to_dict() == {W: 0.0, S: 1.0}
    # first day 29 October: the fill is the 30th, the first earning day the 31st, still summer;
    # the switch row of the 30th (fill on the 31st) follows at once
    edge = rule.signal(toy(first="2001-10-29"), "november", [W], [S])
    assert dates(edge)[:2] == ["2001-10-29", "2001-10-30"]
    assert edge.iloc[0][S] == 1.0 and edge.iloc[1][W] == 1.0
    # first day 30 October: its fill is the last session of October, so it is the switch row
    late = rule.signal(toy(first="2001-10-30"), "november", [W], [S])
    assert dates(late)[:1] == ["2001-10-30"] and late.iloc[0][W] == 1.0


def test_the_position_earns_from_the_first_session_of_the_new_month():
    jumps = {(S, "2001-10-31"): 0.10,      # last session of October: the summer list is held
             (W, "2001-11-01"): 0.20,      # first session of November: the winter list is held
             (W, "2001-10-31"): -0.50, (S, "2001-11-01"): -0.50}
    panel = toy(jumps=jumps)
    ours = engine.run_weights(panel, rule.signal(panel, "november", [W], [S]), FREE,
                              cash="tbill", info=None).daily["net"]
    assert ours["2001-10-31"] == pytest.approx(0.10) and ours["2001-11-01"] == pytest.approx(0.20)
    mirror = engine.run_weights(panel, rule.reverse(panel, "november", [W], [S]), FREE,
                                cash="tbill", info=None).daily["net"]
    assert mirror["2001-10-31"] == pytest.approx(-0.50)
    assert mirror["2001-11-01"] == pytest.approx(-0.50)
    paid = engine.run_weights(panel, rule.signal(panel, "november", [W], [S]),
                              engine.Costs(bps=5.0), cash="tbill", info=None).daily
    assert paid.loc["2001-10-31", "cost"] == pytest.approx(2 * 5e-4)   # all sold, all bought
    assert paid.loc["2001-10-31", "turnover"] == pytest.approx(2.0)


def test_halloween_hold_and_monthly_equal_weight():
    panel = toy(rf=0.0001)
    plain = rule.halloween(panel, "november", M)
    assert plain.iloc[0][M] == 1.0 and plain.iloc[1][M] == 0.0
    daily = engine.run_weights(panel, plain, FREE, cash="tbill", info=None).daily
    assert daily.loc["2001-07-02", "exposure"] == 0.0
    assert daily.loc["2001-07-02", "net"] == pytest.approx(0.0001)     # T-bills in summer
    assert daily.loc["2001-12-03", "exposure"] == pytest.approx(1.0)
    assert dates(rule.hold(panel, W)) == ["2001-01-02"]
    nine = rule.equal_monthly(panel, [W, S, M])
    assert dates(nine)[:3] == ["2001-01-02", "2001-01-30", "2001-02-27"]
    assert np.allclose(nine.to_numpy(), 1 / 3)


# -------------------------------------------------------------------------------- rotation
def history(last="2004-12-31", months=400):
    index = pd.date_range(end=pd.Timestamp(last) + pd.offsets.MonthEnd(0), periods=months,
                          freq="ME")
    table = pd.DataFrame({"a": 0.01, "b": 0.02, "c": 0.03}, index=index)
    table.loc[index.month == 3, "a"] = 0.09          # a is the best in March
    table.loc[index.month == 6, ["a", "b", "c"]] = 0.05      # a three-way tie in June
    table["available"] = index + pd.offsets.MonthEnd(2)
    return table[table["available"] <= pd.Timestamp(last)]


def test_rotation_ranks_the_coming_month_on_past_years_only():
    panel = toy()
    panel = synthetic_panel(panel.prices, panel.rf, extra={"french12": history()})
    mapping = {W: "a", S: "b", M: "c"}
    rows = rule.rotation(panel, mapping, years=20, top=1)
    assert dates(rows)[:3] == ["2001-01-02", "2001-01-30", "2001-02-27"]
    held = rows.idxmax(axis=1)
    assert held["2001-01-30"] == M                    # February: c has the highest mean
    assert held["2001-02-27"] == W                    # the row for March
    assert held["2001-05-30"] == M                    # the tie of June: by name, SYN_M first
    assert np.allclose(rows.sum(axis=1), 1.0)
    assert rule.top_names(pd.Series({"B": 1.0, "A": 1.0, "C": 0.5}), 2) == ["A", "B"]
    # a March return of the last year that changes moves nothing decided before it was published
    changed = history()
    changed.loc["2004-03-31", "a"] = -5.0
    again = rule.rotation(synthetic_panel(panel.prices, panel.rf, extra={"french12": changed}),
                          mapping, years=20, top=1)
    pd.testing.assert_frame_equal(rows, again)
    assert rule.chosen(rows)[W] == 4                  # four Marches


def test_rotation_needs_the_whole_history_and_its_publication():
    table = history()
    month = pd.Period("2001-03", "M")
    known = pd.Timestamp("2001-02-27")
    assert rule.same_month_mean(table, month, 20, known, ["a"])["a"] == pytest.approx(0.09)
    assert rule.same_month_mean(table, month, 40, known, ["a"]) is None       # too few years
    late = table.copy()
    late.loc["2000-03-31", "available"] = pd.Timestamp("2001-06-30")
    assert rule.same_month_mean(late, month, 20, known, ["a"]) is None        # not yet published
    panel = toy()
    short = synthetic_panel(panel.prices, panel.rf, extra={"french12": history(months=60)})
    assert rule.rotation(short, {W: "a", S: "b", M: "c"}, years=20, top=1).empty


# ----------------------------------------------------------------------------------- probe
def test_look_ahead_probe(pre):
    panel, uni = report.made_up_daily(last="2006-12-29")
    rows = report.probe_all(panel, uni, pre.grid, cuts=3)
    assert len(rows) == 4 + 1 + 4 + 4 + 10 + 2 + 1 + 1
    assert all(r["ok"] for r in rows), [r["message"] for r in rows if not r["ok"]]
    assert report.probe_summary(rows)["react_to_data"] == ["rotation"]
    assert not any("where the data ends" in w for r in rows for w in r["warnings"])

    def peeking(panel, winter_start):
        frame = rule.signal(panel, winter_start, *uni.lists())
        ahead = panel.prices[frame.columns].shift(-5).reindex(frame.index)
        return frame.mul((ahead.rank(axis=1) > 3).astype(float))
    assert not probes.lookahead(peeking, panel, {"winter_start": "november"}, cuts=3).passed


# -------------------------------------------------------------------- monthly return series
def test_monthly_series_of_the_paper_strategy():
    index = pd.date_range("1950-07-31", periods=24, freq="ME")
    winter = pd.Series(0.02, index=index)
    summer = pd.Series(0.01, index=index)
    ours = rule.season_series(winter, summer, "november")
    assert ours["1950-10-31"] == 0.01 and ours["1950-11-30"] == 0.02
    assert ours["1951-04-30"] == 0.02 and ours["1951-05-31"] == 0.01
    cost = rule.switch_cost(index, "november", 0.001)
    assert cost["1950-07-31"] == 0 and cost["1950-11-30"] == 0.001 and cost["1951-05-31"] == 0.001
    assert cost.sum() == pytest.approx(0.004)
    first = rule.switch_cost(pd.date_range("1950-11-30", periods=3, freq="ME"), 11, 0.001)
    assert first.iloc[0] == 0                         # the first month follows no switch
    frame = pd.DataFrame({"x": [0.01, 0.03], "y": [0.03, 0.05]}, index=index[:2])
    assert list(rule.list_return(frame, ["x", "y"])) == pytest.approx([0.02, 0.04])
    with pytest.raises(ValueError):
        rule.list_return(frame.assign(y=np.nan), ["x", "y"])


def test_series_books_on_made_up_monthly_data(pre):
    one = {r.name: r for r in pre.replication}["french_49_paper_lists"]
    assert one.lag == 0 and one.ppy == 12 and one.costs == "text"
    panel, uni = report.made_up_monthly()
    books = report.run_series_books(panel, uni, grid=one.grid, switch_cost=0.001, cash=one.cash,
                                    lag=one.lag, team="t", purpose="replication")
    assert len(books["cells"].cells) == 2 and len(books["start_months"].cells) == 10
    returns = report.monthly_returns(panel)
    winter, summer = uni.lists()
    november = books["cells"].results[0].daily
    assert november.loc["1950-11-30", "gross"] == pytest.approx(
        returns.loc["1950-11-30", winter].mean())
    assert november.loc["1951-05-31", "gross"] == pytest.approx(
        returns.loc["1951-05-31", summer].mean())
    assert november.loc["1950-11-30", "cost"] == pytest.approx(0.001)
    assert november["cost"].sum() == pytest.approx(0.001 * 60)
    assert books["mix"].results[0].daily["cost"].sum() == 0
    mirror = books["reverse"].results[0].daily
    np.testing.assert_allclose(november["gross"] + mirror["gross"],
                               2 * books["mix"].results[0].daily["gross"])
    out = report.statistics(books, uni, ppy=12, periods={"early": (None, "1965-12-31")})
    assert out["errors"] == [] and out["season_spread"]["early"]["n"] == 186
    made = report.reproduction_block(books["cells"], 12)
    assert set(made) == set(report.CFG["french_49"]["table_6"])


# -------------------------------------------------------------------------------- runners
def planted(effect: float = 0.0008, seed: int = 3):
    """A made-up fund panel in which the winter funds earn ``effect`` a day more in the months
    November to April and as much less in the others."""
    panel, uni = report.made_up_daily(seed=seed)
    returns = panel.prices.pct_change(fill_method=None).fillna(0.0)
    cold = rule.in_winter(returns.index.month, 11)
    for name in uni.winter[uni.wide]:
        returns[name] += np.where(cold, effect, -effect)
    prices = 100.0 * (1.0 + returns).cumprod()
    return synthetic_panel(prices, panel.rf, extra=dict(panel.extra)), uni


def test_books_and_statistics_find_a_planted_season(pre):
    panel, uni = planted()
    costs = report.costs_of(pre.costs, uni)
    assert costs.bps == {"SYN_SPY": 2, "*": 5}
    books = report.run_books(panel, uni, grid=pre.grid, costs=pre.costs, cash=pre.cash,
                             lag=pre.lag, team="t", purpose="dev", other_purpose="robustness")
    # the cells carry the pre-registered cost setting; only the index books pay the index cost
    assert books["cells"].results[0].diagnostics["settings"]["bps"] == pre.costs["bps"]
    assert books["benchmark"].diagnostics["settings"]["bps"] == {"SYN_SPY": 2.0, "*": 5.0}
    assert len(books["cells"].cells) == 4 and len(books["start_months"].cells) == 10
    assert len(books["halloween"].cells) == 2
    out = report.statistics(books, uni, ppy=252, factors=panel.extra["factors"], pre=pre,
                            periods=report.DEV_PERIODS)
    assert out["errors"] == []
    spread = out["season_spread"]
    assert spread["whole"]["mean_a_year"] > 0.1 and spread["whole"]["t"] > 3
    assert spread["to_2006_12"]["n"] + spread["from_2007_01"]["n"] == spread["whole"]["n"]
    assert out["falsifier_1_not_above_mix"] is False
    assert out["falsifier_3_reverse_as_good"] is False
    half = out["half_years"]["november"]
    assert half["winter_minus_summer_list_in_winter"] > 0 > \
        half["winter_minus_summer_list_in_summer"]
    assert half["difference_winter_minus_summer"] == pytest.approx(
        half["winter_minus_summer_list_in_winter"] - half["winter_minus_summer_list_in_summer"])
    table = out["start_months"]["table"]
    for month in rule.ALL_MONTHS:                     # a start and the start six months later
        other = str((month + 5) % 12 + 1)
        assert table[str(month)]["season_spread_a_year"] == pytest.approx(
            -table[other]["season_spread_a_year"])
    assert out["start_months"]["rank_by_sharpe"]["11"] <= 2
    assert all(c["fills"] in (28, 29) for c in out["cells"])       # two a year and the first
    assert out["tier_inputs"]["n_cells"] == 4 and "p" in out["confirmatory_p"]
    assert out["rotation_chosen"] and out["halloween"]["share_of_days_invested"] < 0.6
    report.write_json(Path(pre.path).parent / "out.json", out)


def test_readers_scripts_run_on_made_up_data(pre, tmp_path):
    run_locked.smoke_test(pre)
    panel, uni = planted()
    out = run_locked.run_period(panel, pre, uni, team="t", purpose="locked")
    assert out["diagnostics"]["n_missing_prices"] == 0
    holed = panel.prices.copy()
    holed.loc[holed.index[500], uni.summer[0]] = np.nan        # a price missing in a held fund
    gap = run_locked.run_period(synthetic_panel(holed, panel.rf, extra=dict(panel.extra)), pre,
                                uni, team="t", purpose="locked")
    assert gap["errors"] == [] and gap["diagnostics"]["n_missing_prices"] > 0
    verdict = run_locked.judge(out, out)
    assert verdict["falsifier_1_not_above_mix_in_both"] is False
    assert verdict["condition_beats_all_year_mix_in_development_and_locked"] is True
    assert verdict["falsifier_3_reverse_as_good_in_either"] is False
    assert verdict["criterion_5_same_sign_and_half"] is True
    sets = {r.name: r for r in pre.replication}
    assert set(sets) == set(run_replication.SETS)
    for name, plan in run_replication.SETS.items():
        run_replication.smoke_test(sets[name], plan)
    plan = run_replication.SETS["french_49_paper_lists"]
    panel, uni = report.made_up_monthly(first="1985-07-31", months=420)
    got = run_replication.run_set(panel, sets["french_49_paper_lists"], plan, team="t", uni=uni)
    assert got["errors"] == []
    read = got["readings"]
    assert read["judged_on"] == "after_sample_2007_on" and read["n"] == 162
    assert read["falsifier_2_not_positive_after_the_sample"] == (
        not read["season_spread_a_year"] > 0)


def test_universes_match_the_pre_registration(pre):
    assert set(pre.grid["winter_list"]) == set(report.FUNDS.winter)
    assert set(pre.grid["winter_start"]) == set(rule.STARTS)
    assert report.other_starts(pre.grid) == [1, 2, 3, 4, 5, 6, 7, 8, 9, 12]
    sets = {r.name: r for r in pre.replication}
    assert set(sets["global_sector_funds"].grid["winter_list"]) == set(report.GLOBAL.winter)
    assert report.FRENCH_17.lists() == (["Cnstr", "Steel", "Machn"], ["Food", "Cnsum", "Utils"])
    assert report.FRENCH_49.lists()[0] == ["Autos", "Coal", "Cnstr", "Mach", "Txtls"]
    assert set(report.FUNDS.mapping) == set(report.FUNDS.nine)
    with pytest.raises(ValueError):
        report.FUNDS.lists("XLK")


def test_registry_rows_of_a_development_run(pre, monkeypatch):
    """A panel of the kind "dev" writes one row per cell and comparison row: 4 + 23."""
    from bench.panel import _TOKEN, Panel

    made, uni = report.made_up_daily(last="2003-12-31")
    real = made.prices.rename(columns=lambda c: c.removeprefix("SYN_"))
    panel = Panel(prices=real, rf=made.rf, dataset=pre.dataset, kind="dev",
                  candidate=report.CANDIDATE, eval_start=real.index[0], eval_end=real.index[-1],
                  extra=dict(made.extra), ppy=252, token=_TOKEN)
    report.run_books(panel, report.FUNDS, grid=pre.grid, costs=pre.costs, cash=pre.cash,
                     lag=pre.lag, team="t", purpose="dev", other_purpose="robustness")
    rows = registry.read()
    assert len(rows) == 27 and report.registry_rows() == 27
    assert (rows["purpose"] == "dev").sum() == 4
    assert rows["hypothesis_id"].value_counts().to_dict() == {
        "C4_start_month": 10, "H1": 4, "C2_mix": 4, "C3_reverse": 4, "C5_halloween": 2,
        "C1_benchmark": 1, "C6_rotation": 1, "C6_nine_equal": 1}


# ------------------------------------------------------------------------------ data check
def test_calendar_check_and_base_row():
    days = data.nyse_sessions("2012-01-03", "2013-12-31")
    assert data.month_end_disagreements(days) == []
    missing = days.delete(days.get_loc(pd.Timestamp("2013-04-30")))     # a lost last session
    assert data.month_end_disagreements(missing) != []
    returns = pd.DataFrame({"a": [0.1, -0.5]},
                           index=pd.to_datetime(["1926-07-31", "1926-08-31"]))
    levels = data.with_base_row(returns, pd.Timestamp("1926-06-30"))
    assert list(levels["a"]) == pytest.approx([100.0, 110.0, 55.0])
    with pytest.raises(ValueError):
        data.with_base_row(returns, pd.Timestamp("1926-07-31"))


def test_data_check_finds_what_it_should():
    days = data.nyse_sessions("2001-01-02", "2002-12-31")
    names = ["SYN_A", "SYN_B"]
    close = pd.DataFrame({n: 50.0 + np.arange(len(days)) * 0.01 for n in names}, index=days)
    dividend = pd.DataFrame(0.0, index=days, columns=names)
    dividend.loc[days[100], names] = 0.25
    factor = (1.0 - dividend / close.shift(1)).fillna(1.0)[::-1].cumprod()[::-1].shift(-1)
    adj = close * factor.fillna(1.0)
    extra = {"close": close, "dividend": dividend, "split": dividend * 0.0}
    good = data.check(synthetic_panel(adj, pd.Series(0.0001, index=days), extra=extra), names)
    assert data.problems(good) == [] and good["sessions"] == len(days)
    holed = adj.drop(index=days[50])
    bad = data.check(synthetic_panel(
        holed, pd.Series(0.0001, index=holed.index),
        extra={k: v.drop(index=days[50]) for k, v in extra.items()}), names)
    assert any("missing_sessions" in p for p in data.problems(bad))
