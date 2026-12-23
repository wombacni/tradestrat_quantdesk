"""Tests of dip_overlay on made-up data only (no file of the real store is read).

    <python> -m pytest -q scripts/nl/tests_dip_overlay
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

from bench import engine, guard, prereg, registry  # noqa: E402
from bench import panel as panel_mod  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_dip_overlay import data, report, rule, run_locked, run_replication  # noqa: E402

Q, S = "SYN_QQQ", "SYN_SPY"
FREE = engine.Costs(bps=0.0)
GRID = {"overlay": [0.25, 0.5]}
MINUTES = 390
CUT = 369            # the bar that starts at 15:39 is the last one complete at 15:40


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry, read log or store."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / "ext"))
    return root


def use_prereg(nl_root):
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / f"{report.CANDIDATE}.md",
                nl_root / "docs" / "research" / "next-level" / "prereg")
    return prereg.load(report.CANDIDATE)


def toy(paths: dict[str, np.ndarray], first="2016-01-04", early=(), warmup: int = 1,
        drop=None, rf: float = 0.0):
    """A panel from minute prices: ``paths[name]`` is days x 390 (each bar is flat at its price).
    ``early``: positions of days that close at 13:00 (their bars stop after 210 minutes).
    ``drop``: {(name, day position): minutes} bars left out. ``warmup`` daily sessions without
    bars come first, at the first day's opening price."""
    n = len(next(iter(paths.values())))
    days = pd.bdate_range(first, periods=n)
    before = pd.bdate_range(end=days[0] - pd.Timedelta(days=1), periods=warmup)
    every = before.append(days)
    frames, daily = {}, {k: {} for k in ("high", "low", "close")}
    for name, values in paths.items():
        rows, cols = [], {k: [] for k in ("high", "low", "close")}
        for i, day in enumerate(days):
            length = 210 if i in early else MINUTES
            v = np.asarray(values[i][:length], dtype=float)
            keep = np.ones(length, dtype=bool)
            keep[list((drop or {}).get((name, i), []))] = False
            times = day + pd.Timedelta("9h30min") + pd.to_timedelta(np.arange(length), unit="min")
            rows.append(pd.DataFrame({"open": v, "high": v, "low": v, "close": v},
                                     index=times)[keep])
            for key, value in (("high", v.max()), ("low", v.min()), ("close", v[-1])):
                cols[key].append(value)
        frames[name] = pd.concat(rows)
        start = float(values[0][0])
        for key in cols:
            daily[key][name] = pd.Series([start] * warmup + cols[key], index=every)
    bars = pd.concat(frames, names=["symbol", "time"]).sort_index()
    closes = pd.Series(days + pd.Timedelta("16h"), index=days, name="close")
    closes.iloc[list(early)] = days[list(early)] + pd.Timedelta("13h")
    wide = {k: pd.DataFrame(v) for k, v in daily.items()}
    panel = synthetic_panel(wide["close"], pd.Series(rf, index=every),
                            extra={"bars": bars, "closes": closes, **wide,
                                   "close_raw": wide["close"].copy()}, eval_start=days[0])
    return panel, (rule.Segment(days[0], Q, (S, Q)),)


def day(at_cutoff: float, close: float | None = None, low: float = 90.0, high: float = 110.0):
    """One day of minute prices: 100, down to ``low``, up to ``high``, at ``at_cutoff`` from
    15:30 to the cutoff, then at ``close`` (default: unchanged)."""
    v = np.full(MINUTES, 100.0)
    v[10:20], v[30:40] = low, high
    v[360:CUT + 1] = at_cutoff
    v[CUT + 1:] = at_cutoff if close is None else close
    return v


def flat(n: int) -> np.ndarray:
    return np.array([day(105.0) for _ in range(n)])   # IBS 0.75 at the cutoff: never on


# ------------------------------------------------------------------------------- the state
def test_ibs_is_nan_without_a_range():
    f = lambda x: pd.DataFrame({"a": x})  # noqa: E731
    got = rule.ibs(f([110.0, 100.0, np.nan]), f([90.0, 100.0, 90.0]), f([93.0, 100.0, 95.0]))
    assert got["a"].iloc[0] == pytest.approx(0.15) and got["a"].iloc[1:].isna().all()


def test_state_turns_on_below_entry_off_above_exit_and_keeps_otherwise():
    x = pd.DataFrame({"a": [0.3, 0.149, 0.15, 0.5, np.nan, 0.51, 0.14, 0.14, 0.2]})
    hole = pd.DataFrame({"a": [False] * 7 + [True, False]})
    got = rule.run_states(x, hole)["a"].tolist()
    #      off   on    keep  keep  keep  off    on    hole   stays off (0.2 is no entry)
    assert got == [False, True, True, True, True, False, True, False, False]
    assert (rule.ENTRY, rule.EXIT, rule.HOLE) == (0.15, 0.5, pd.Timedelta(minutes=2))


def test_only_bars_complete_at_the_cutoff_decide():
    # day 0: at the low at 15:40, recovers after it; day 1: at the high at 15:40, crashes after
    spy = np.array([day(90.0, close=108.0), day(110.0, close=90.0), day(105.0)])
    panel, seg = toy({S: spy, Q: flat(3)})
    x, hole = rule.seen_1540(panel, seg[0].funds)
    days = panel.prices.index[1:]
    assert x.loc[days, S].tolist() == pytest.approx([0.0, 1.0, 0.75]) and not hole.loc[days].any(
        axis=None)
    assert hole.iloc[0].all()   # the warm-up session has no bars
    on = rule.states(panel, seg, "1540")[0]
    assert on[S].tolist() == [True, False, False] and not on[Q].any()
    # the official bar says the opposite on both days: the next-day form reads that one
    daily, _ = rule.seen_daily(panel, seg[0].funds)
    assert daily.loc[days, S].tolist() == pytest.approx([0.9, 0.0, 0.75])


def test_early_close_is_cut_twenty_minutes_before_one():
    spy = flat(3)
    spy[1] = day(105.0)
    spy[1][150:190] = 91.0      # 12:00 to 12:39: seen, IBS 0.05 at the 12:40 cutoff
    spy[1][190:210] = 109.0     # after the cutoff: not seen
    panel, seg = toy({S: spy, Q: flat(3)}, early=(1,))
    x, _ = rule.seen_1540(panel, seg[0].funds)
    assert x[S].iloc[2] == pytest.approx(0.05)
    assert rule.states(panel, seg, "1540")[0][S].tolist() == [False, True, False]


def test_a_hole_before_the_cutoff_switches_the_state_off():
    spy = np.array([day(90.0), day(100.0), day(100.0), day(105.0)])   # on, keep, keep, keep
    whole, seg = toy({S: spy, Q: flat(4)})
    assert rule.states(whole, seg, "1540")[0][S].tolist() == [True, True, True, False]
    # the last bar before the cutoff starts at 15:38: two minutes, still a value
    two, _ = toy({S: spy, Q: flat(4)}, drop={(S, 1): [CUT]})
    assert rule.states(two, seg, "1540")[0][S].iloc[:3].all()
    # it starts at 15:36: a hole, the state is off and stays off (IBS 0.5 is no entry)
    four, _ = toy({S: spy, Q: flat(4)}, drop={(S, 1): [CUT - 2, CUT - 1, CUT]})
    assert rule.states(four, seg, "1540")[0][S].tolist() == [True, False, False, False]


# -------------------------------------------------------------------------------- the book
def test_book_sizes_and_the_cap():
    on = pd.DataFrame({S: [False, True, False, True], Q: [False, False, True, True]})
    small = rule.book(on, 0.25, Q, [Q, S])
    assert small[Q].tolist() == [1.0, 1.0, 1.25, 1.25] and small[S].tolist() == [0, 0.25, 0, 0.25]
    large = rule.book(on, 0.5, Q, [Q, S])
    assert large[Q].tolist() == [1.0, 1.0, 1.5, 1.25] and large[S].tolist() == [0, 0.5, 0, 0.25]
    assert large.sum(axis=1).max() == pytest.approx(1.5)
    parent = rule.book(on, 0.5, None, [Q, S])
    assert parent.sum(axis=1).tolist() == [0.0, 0.5, 0.5, 0.5]


def test_orders_only_when_a_state_changes():
    spy = np.array([day(105.0), day(90.0), day(100.0), day(100.0), day(110.0), day(105.0)])
    panel, seg = toy({S: spy, Q: flat(6)})
    rows = rule.signal_1540(panel, 0.5, seg)
    days = panel.prices.index[1:]
    assert list(rows.index) == [days[0], days[1], days[4]]
    assert rows[Q].tolist() == [1.0, 1.0, 1.0] and rows[S].tolist() == [0.0, 0.5, 0.0]
    parent = rule.parent_1540(panel, 0.25, seg)
    assert parent[S].tolist() == [0.0, 0.25, 0.0] and not parent[Q].any()


def test_fill_at_the_same_close_and_financing_of_the_extra():
    spy = np.array([day(105.0), day(90.0, close=100.0), day(100.0), day(110.0, close=100.0),
                    day(105.0)])
    rf = 0.0001
    panel, seg = toy({S: spy, Q: flat(5)}, rf=rf)
    got = engine.run_weights(panel, rule.signal_1540(panel, 0.5, seg), FREE, cash="tbill",
                             lag=0, execution="intraday_1540", info=None)
    days = panel.prices.index[1:]
    # decided on day 1 at 15:40, filled at its close, held on days 2 and 3, sold at day 3's close
    # (the financing paid on day 2 lowers the account a little, so the weights drift up)
    assert got.daily["exposure"].tolist() == pytest.approx([0.0, 1.0, 1.5, 1.5, 1.0], abs=5e-4)
    assert got.held.loc[days[2], S] == pytest.approx(0.5)
    # all closes are equal on days 2 to 4 (QQQ is flat, SPY closes at 100): the account pays
    # the financing of half an account at the T-bill rate plus 2.5% a year
    assert got.daily.loc[days[2], "net"] == pytest.approx(-0.5 * (rf + 0.025 / 252))
    assert got.daily.loc[days[4], "net"] == pytest.approx(0.0)
    assert got.daily.loc[days[0], "net"] == pytest.approx(rf)   # in T-bills until the first fill


def test_next_day_form_reads_the_official_bar_and_fills_a_session_later():
    # official bars: IBS 0.05 (on), 0.5 (keep), 0.95 (off), 0.75
    spy = np.array([day(105.0, close=91.0), day(100.0), day(105.0, close=109.0), day(105.0)])
    panel, seg = toy({S: spy, Q: flat(4)})
    rows = rule.signal_next_day(panel, 0.25, seg)
    sessions = panel.prices.index
    # the first row is dated the session before the start: both forms hold from the same close
    assert rows.index[0] == sessions[0] and rows[[Q, S]].iloc[0].tolist() == [1.0, 0.0]
    assert list(rows.index[1:]) == [sessions[1], sessions[3]]   # bar of day 0 on, bar of day 2 off
    got = engine.run_weights(panel, rows, FREE, cash="tbill", lag=1, info=None)
    # bought at the close of day 1; SPY then rises 9%, so its quarter drifts (and the financing
    # of a day moves the weights by a few millionths)
    drifted = (1.0 + 0.25 * 1.09) / (1.0 + 0.25 * 0.09)
    assert got.daily["exposure"].tolist() == pytest.approx([0.0, 1.0, 1.25, drifted], abs=1e-4)
    # the 15:40 form saw nothing below 0.15 on these days
    assert len(rule.signal_1540(panel, 0.25, seg)) == 1


def test_first_decision():
    sessions = pd.bdate_range("2015-12-28", "2016-01-08")
    seg = rule.Segment(pd.Timestamp("2016-01-04"), Q, (S, Q))
    assert rule.first_decision(sessions, seg, "1540") == pd.Timestamp("2016-01-04")
    assert rule.first_decision(sessions, seg, "next_day") == pd.Timestamp("2016-01-01")
    late = sessions[sessions >= "2016-01-04"]
    assert rule.first_decision(late, seg, "next_day") == pd.Timestamp("2016-01-04")
    # data that ends long before the segment has not reached it: no row yet
    early = pd.bdate_range("2015-11-02", "2015-11-30")
    assert rule.first_decision(early, seg, "next_day") is None
    assert rule.first_decision(early, seg, "1540") is None
    with pytest.raises(ValueError):
        rule.first_decision(sessions, seg, "open")


def test_constant_and_hold_and_two_segments():
    panel, segments = report.made_up_daily(sessions=60, second_from=30)
    a, b = panel.prices.columns
    days = panel.prices.index
    level = rule.constant(panel, [1.1, 1.2], segments, "next_day")
    assert len(level) == 60 and level[a].iloc[:29].eq(1.1).all() and level[b].iloc[:29].eq(0).all()
    assert level.loc[days[29]].tolist() == [0.0, 1.2]     # decided on the eve of the segment
    held = rule.hold(panel, segments, "next_day")
    assert list(held.index) == [days[0], days[29]] and held.iloc[1].tolist() == [0.0, 1.0]
    rows = rule.signal_next_day(panel, 0.5, segments)
    assert (rows.loc[:days[28], b] == 0).all() and (rows.loc[days[29]:, b] >= 1.0).all()
    # each segment starts with all states off: the first row of the second one can only hold
    # what the bar of that very day switched on
    on = rule.states(panel, segments, "next_day")
    assert list(on[0].columns) == [a] and list(on[1].columns) == [a, b]
    assert on[1].index[0] == days[29] and not on[1].iloc[0][b]   # no bar of b yet: a hole
    with pytest.raises(ValueError, match="one level per segment"):
        rule.constant(panel, [1.1], segments, "next_day")


# ------------------------------------------------------------------------------ random runs
def test_random_placements_keep_number_and_lengths():
    on = np.zeros(200, dtype=bool)
    for start, length in ((3, 1), (10, 4), (40, 2), (90, 7), (198, 2)):
        on[start:start + length] = True
    placed = rule.place_runs(on, 300, np.random.default_rng(1))
    assert placed.shape == (300, 200) and (placed.sum(axis=1) == on.sum()).all()
    assert all(sorted(rule.runs_of(p)) == [1, 2, 2, 4, 7] for p in placed)
    assert len({p.tobytes() for p in placed}) > 290
    assert not rule.place_runs(np.zeros(5, dtype=bool), 3, np.random.default_rng(0)).any()
    full = np.array([True, False, True])    # no room to move: the only placement is itself
    assert (rule.place_runs(full, 5, np.random.default_rng(0)) == full).all()


def test_random_books_change_the_window_only():
    panel, seg = report.made_up_main(sessions=120)
    on = rule.states(panel, seg, "1540")[0]
    window = np.arange(len(on)) >= 60
    books = rule.random_books(on, window, 0.25, seg[0].core, list(panel.prices.columns), 20, 0)
    real = rule.order_rows(rule.book(on, 0.25, seg[0].core, list(panel.prices.columns)))
    cut = on.index[59]
    assert all(b.loc[:cut].equals(real.loc[:cut]) for b in books)
    assert sum(not b.equals(real) for b in books) >= 19


# ------------------------------------------------------------------------------------ runs
def as_kind(panel, kind: str, grid=None, execution="intraday_1540"):
    """A made-up panel passed off as one of a real kind, as the guard would build it: the
    engine then checks purposes and cells and writes registry rows (into the test's own root)."""
    return panel_mod.Panel(
        prices=panel.prices, rf=panel.rf, dataset="made up", kind=kind,
        candidate=report.CANDIDATE, eval_start=panel.eval_start, eval_end=panel.eval_end,
        extra=panel.extra, ppy=panel.ppy, grid=grid, execution=execution, token=panel_mod._TOKEN)


def run_main(panel, seg, **more):
    return report.run_books(panel, seg, grid=GRID, costs=engine.Costs(bps=2.0), cash="tbill",
                            form="1540", team="t", purpose="dev", other_purpose="robustness",
                            other_form="next_day", **more)


def test_look_ahead_probes_pass_on_made_up_data():
    panel, seg = report.made_up_main(sessions=120)
    rows = report.probe_all(panel, GRID, seg, cuts=4)
    assert len(rows) == 10 and all(r["ok"] for r in rows) and report.intraday_ok(rows)
    assert {r["book"] for r in rows if r["reacts"]} == {"cells_1540", "parent_1540",
                                                        "cells_next_day"}

    def peeks(panel, overlay, segments=seg):   # decides from the official bar, fills that close
        return rule.signal_next_day(panel, overlay, segments)

    from bench import intraday
    bad = intraday.probe(peeks, panel, {"overlay": 0.25}, closes=panel.extra["closes"],
                         stamp="start", cuts=6, seed=0)
    assert not bad.passed


def test_constant_leverage_is_held_at_the_overlay_mean_exposure():
    panel, seg = report.made_up_main(sessions=200)
    books = run_main(panel, seg)
    for cell, own, twin in zip(books["cells"].results, books["own_exposure"].values(),
                               books["constant_frozen"], strict=True):
        held = cell.daily.loc[cell.daily["exposure"] > 0, "exposure"]
        assert own == [round(float(held.mean()), 6)] and 1.0 < own[0] < 1.5
        level = twin.daily.loc[twin.daily["exposure"] > 0, "exposure"]
        assert level.min() == pytest.approx(own[0]) and level.max() == pytest.approx(own[0])
        assert cell.daily["exposure"].max() < 1.5 * 1.1   # the cap holds at the order; drift
    assert books["constant_own"] is books["constant_frozen"]
    assert books["constant_cap"].daily["exposure"].max() == pytest.approx(1.5)
    assert (books["core"].daily["turnover"] > 0).sum() == 1
    assert all(r.daily["exposure"].max() <= 0.5 * 1.1 for r in books["parent"])
    # both forms hold the book from the close of the first session
    assert (books["other"].results[0].daily["exposure"].iloc[:2].tolist()
            == pytest.approx([0.0, books["other"].results[0].daily["exposure"].iloc[1]]))
    assert books["other"].results[0].daily["exposure"].iloc[1] >= 1.0


def test_statistics_on_made_up_data(nl_root):
    panel, seg = report.made_up_main(sessions=260)
    out = report.statistics(run_main(panel, seg), panel)
    assert out["errors"] == [] and out["form"] == "1540" and out["n"] == 260
    gap = out["average_against_constant_frozen"]["return_difference"]
    assert gap["ci95"][0] < gap["mean_a_year"] < gap["ci95"][1]
    assert set(out["condition"]) >= {"criterion_2", "criterion_7", "held_so_far"}
    assert out["condition"]["held_so_far"] in (False, None)
    assert set(out["random_placements"]) == {"0.25", "0.5"}
    assert out["random_placements"]["0.25"]["draws"] == 1000
    days = out["overlay_days"]["0.5"]
    assert days["share_of_days_any"] == pytest.approx(days["share_of_days_at_the_cap"])
    assert 0 < out["overlay_days"]["0.25"]["share_of_days_at_the_cap"] < days["share_of_days_any"]
    assert out["without_years"]["years_left_out"] == []
    assert set(out["parent"]) == {"0.25", "0.5"} and "average_against_constant_own" not in out
    assert out["other_form"]["lag"] == 1


def test_without_years_drops_whole_calendar_years():
    days = pd.bdate_range("2019-01-01", "2022-12-30")
    rng = np.random.default_rng(0)

    def frame(shift):
        net = pd.Series(rng.normal(0.0004 + shift, 0.01, len(days)), index=days)
        return pd.DataFrame({"net": net, "net_2x": net - 1e-5, "excess": net - 1e-4,
                             "rf": 1e-4})

    frames = {"average": frame(0.0002), "twin_frozen": frame(0.0), "core": frame(0.0)}
    out = report.without_years(frames)
    assert out["years_left_out"] == [2020, 2022]
    assert out["n"] == int((~days.year.isin([2020, 2022])).sum())
    assert "mean_a_year" in out["difference_to_constant_frozen"]


def test_registry_rows_of_every_stage(nl_root):
    pre = use_prereg(nl_root)
    panel, seg = report.made_up_main(sessions=260)
    books = report.run_books(
        as_kind(panel, "dev"), seg, grid=pre.grid, costs=engine.Costs(**pre.costs), cash=pre.cash,
        form="1540", team="t", purpose="dev", other_purpose="robustness", other_form="next_day")
    rows = registry.read()
    assert rows["purpose"].value_counts().to_dict() == {"robustness": 14, "dev": 2}
    assert set(rows.loc[rows["purpose"] == "dev", "hypothesis_id"]) == {"H1_1540"}
    assert rows.loc[rows["hypothesis_id"] == "C5_random", "result_sharpe"].isna().all()
    frozen = {"exposure": {k: v[0] for k, v in books["frozen_exposure"].items()},
              "beta": {k: v[0] for k, v in books["beta_level"].items()}}
    later, _ = report.made_up_main(sessions=260, eval_start=panel.prices.index[140])
    _, locked = run_locked.run_period(as_kind(later, "locked", dict(pre.grid)), pre, seg, frozen,
                                      team="reader", purpose="locked")
    assert locked["errors"] == [] and "average_against_constant_own" in locked
    assert locked["exposure"]["frozen"] == {k: [v] for k, v in frozen["exposure"].items()}
    assert (registry.read()["purpose"] == "locked").sum() == 18
    for one in pre.replication:
        daily, segments = run_replication.made_up(one.name)
        out = run_replication.run_set(
            as_kind(daily, "replication", dict(one.grid), execution=None), one, segments,
            team="reader")
        assert out["errors"] == [] and len(out["by_segment"]) == len(segments)
    rows = registry.read()
    assert (rows["purpose"] == "replication").sum() == 10
    # the pre-registration allows at most 100 registry rows
    assert len(rows) == 16 + 18 + 10 <= 100
    with pytest.raises(ValueError, match="purpose"):
        report.run_books(as_kind(later, "locked", dict(pre.grid)), seg, grid=pre.grid,
                         costs=engine.Costs(**pre.costs), cash=pre.cash, form="1540", team="t",
                         purpose="dev", other_purpose="robustness")


def test_readers_scripts_run_on_made_up_data(nl_root):
    pre = use_prereg(nl_root)
    assert (pre.lag, pre.execution, pre.grid) == (0, "intraday_1540", GRID)
    assert pre.conditions == (report.CONDITION,)
    run_locked.smoke_test(pre)
    names = {r.name: r for r in pre.replication}
    assert set(names) == set(run_replication.FETCH) == {data.SET_FUNDS, data.SET_INDICES}
    for one in pre.replication:
        assert (one.lag, one.execution, one.grid) == (1, None, GRID)
        run_replication.smoke_test(one)
    funds, seg = run_replication.made_up(data.SET_FUNDS)
    out = run_replication.run_set(funds, names[data.SET_FUNDS], seg, team="t")
    assert out["criterion_6"]["counts"] is False
    assert out["falsifier_3"]["falsified"] == (not out["statistic"]["positive"])
    indices, two = run_replication.made_up(data.SET_INDICES)
    out = run_replication.run_set(indices, names[data.SET_INDICES], two, team="t")
    assert out["criterion_6"]["counts"] is True and "falsifier_3" not in out
    assert [s["core"] for s in out["by_segment"]] == ["SYN_A", "SYN_B"]
    assert sum(s["n"] for s in out["by_segment"]) == out["n"]
    assert len(out["exposure"]["own"]["0.5"]) == 2


def verdict_inputs(dev_gap, locked_frozen, locked_own, c2=True, c7=True, sharpes=(1.0, 0.6)):
    def gap(mean, sharpe):
        return {"return_difference": {"mean_a_year": mean, "positive": mean > 0,
                                      "sharpe": sharpe}}
    dev = {"average_against_constant_frozen": gap(dev_gap, sharpes[0]),
           "condition": {"criterion_2": c2, "criterion_7": c7},
           "headline_grid_average": {"sharpe": 1.0}}
    locked = {"average_against_constant_frozen": gap(locked_frozen, sharpes[1]),
              "average_against_constant_own": gap(locked_own, 0.5),
              "headline_grid_average": {"sharpe": 0.4}}
    return dev, locked


def test_verdict_of_the_locked_period():
    days = pd.bdate_range("2019-01-01", "2023-12-29")
    rng = np.random.default_rng(3)
    base = pd.Series(rng.normal(0.0004, 0.01, len(days)), index=days)

    def frame(extra):
        net = base + extra
        return pd.DataFrame({"net": net, "net_2x": net, "excess": net, "rf": 0.0})

    only_2020 = pd.Series(np.where(days.year == 2020, 0.002, -0.0001)
                          + rng.normal(0.0, 0.0005, len(days)), index=days)
    both = {"average": frame(only_2020), "twin_frozen": frame(0.0), "core": frame(0.0)}
    got = run_locked.judge(*verdict_inputs(0.01, 0.02, 0.01), both)
    assert not got["falsifier_1"]["falsified"]
    assert got["falsifier_2"]["falsified"] and got["falsifier_2"]["years_left_out"] == [2020, 2022]
    assert got["condition"]["held"] and got["condition"]["criterion_5"]
    assert not got["criterion_5_of_the_book"]["holds"]          # 0.4 is less than half of 1.0
    # the locked period must beat BOTH constants
    assert run_locked.judge(*verdict_inputs(0.01, 0.02, -0.001), both)["falsifier_1"]["falsified"]
    assert run_locked.judge(*verdict_inputs(-0.01, 0.02, 0.01), both)["falsifier_1"]["falsified"]
    weak = run_locked.judge(*verdict_inputs(0.01, 0.02, 0.01, sharpes=(1.0, 0.4)), both)
    assert not weak["condition"]["held"]
    assert not run_locked.judge(*verdict_inputs(0.01, 0.02, 0.01, c7=False), both)[
        "condition"]["held"]
    assert not run_locked.half_and_same_sign(-1.0, -0.6)
    always = {"average": frame(0.0003 + only_2020 * 0.01), "twin_frozen": frame(0.0),
              "core": frame(0.0)}
    assert not run_locked.judge(*verdict_inputs(0.01, 0.02, 0.01), always)["falsifier_2"][
        "falsified"]


def test_a_missing_price_is_carried_in_the_readers_runs():
    panel, seg = report.made_up_daily(sessions=300)
    prices = panel.prices.copy()
    prices.loc[prices.index[150], seg[0].core] = np.nan
    holed = synthetic_panel(prices, panel.rf, extra=panel.extra)
    kw = dict(grid=GRID, costs=engine.Costs(bps=2.0), cash="tbill", form="next_day", team="t",
              purpose="replication", other_purpose="replication", full=False)
    with pytest.raises(engine.MissingPrice):
        report.run_books(holed, seg, **kw)
    out = report.statistics(report.run_books(holed, seg, missing="hold", **kw), holed)
    assert out["errors"] == [] and out["diagnostics"]["n_missing_prices"] >= 2


# ------------------------------------------------------------------------------------ data
def test_scheduled_closes():
    days = pd.DatetimeIndex(["2021-11-24", "2021-11-26", "2021-12-23", "2021-12-31"])
    got = data.us_closes(days)
    assert [t.hour for t in got] == [16, 13, 16, 16]
    assert (got.index == days).all()


def test_data_check_on_made_up_bars():
    panel, _ = report.made_up_main(sessions=60)
    checked = data.check(panel, list(panel.prices.columns))
    assert data.problems(checked) == []
    one = checked["minute"]["SYN_QQQ"]
    assert one["bars_a_day_median"] == 390 and one["holes_at_the_cutoff"] == 0
    assert one["ibs_correlation_minute_against_daily_bar"] > 0.999
    checked["daily"]["SYN_QQQ"]["non_positive"] = 1
    checked["minute"]["SYN_SPY"]["sessions_without_bars"] = 2
    assert len(data.problems(checked)) == 2


def write_store(tmp_path):
    """A tiny store and two external sets with the columns of the real files."""
    old = pd.bdate_range("1971-12-27", "1985-10-11").rename("date")
    days = pd.bdate_range("1999-03-01", "1999-04-30").rename("date")
    (tmp_path / "store" / "meta").mkdir(parents=True)
    pd.DataFrame({"date": pd.bdate_range("1954-01-04", "1999-12-31").strftime("%Y-%m-%d"),
                  "dtb3": 3.6}).to_csv(tmp_path / "store" / "meta" / "rates.csv", index=False)

    def bars(name, key, index, level):
        return pd.DataFrame({"open": level, "high": level + 1.0, "low": level - 1.0,
                             "close": level + 0.5, "adj_close": (level + 0.5) * 0.9,
                             key: name}, index=index)

    etf = pd.concat([bars("SPY", "ticker", days, 100.0),
                     bars("QQQ", "ticker", days[days >= "1999-03-10"], 50.0),
                     bars("XLK", "ticker", days, 30.0)])
    index = pd.concat([bars("^GSPC", "symbol", old, 100.0),
                       bars("^NDX", "symbol", old[old >= "1985-10-01"], 200.0),
                       bars("^DJI", "symbol", old, 900.0)])
    for name, table in (("etf_daily", etf), ("index_daily", index)):
        folder = tmp_path / "ext" / name / "clean"
        folder.mkdir(parents=True)
        table.to_parquet(folder / "daily.parquet")
    return old


def test_replication_fetches_are_cut_and_take_the_right_rows(tmp_path, nl_root):
    days = write_store(tmp_path)
    pre = use_prereg(nl_root)
    sets = {r.name: r for r in pre.replication}

    funds = data.fetch_funds(None, pd.Timestamp("1999-04-15"))
    assert list(funds["prices"].columns) == ["QQQ", "SPY"]
    assert str(funds["prices"].index[0].date()) == "1999-03-10"       # QQQ's first bar
    assert funds["prices"].index[-1] == pd.Timestamp("1999-04-15")
    assert funds["prices"]["QQQ"].iloc[0] == pytest.approx(50.5 * 0.9)   # adjusted close
    assert funds["extra"]["close"]["QQQ"].iloc[0] == pytest.approx(50.5)  # as traded
    assert funds["rf"].iloc[1] == pytest.approx(0.036 / 360)
    one = sets[data.SET_FUNDS]
    panel = guard._build(pre, funds, kind="replication", dataset=one.dataset, start=one.start,
                         end=one.end, ppy=one.ppy, grid=dict(one.grid))
    seg = rule.segments_of(data.SET_FUNDS)
    assert seg == (rule.Segment(pd.Timestamp("1999-03-10"), "QQQ", ("SPY", "QQQ")),)
    rows = rule.signal_next_day(panel, 0.25, seg)
    assert rows.index[0] == pd.Timestamp("1999-03-10") and rows.iloc[0].tolist() == [1.0, 0.0]

    index = data.fetch_indices(None, pd.Timestamp("1985-10-11"))
    prices = index["prices"]
    assert list(prices.columns) == ["^GSPC", "^NDX"]
    assert str(prices.index[0].date()) == "1972-01-03"        # nothing of 1971 is read
    assert prices.index[-1] == pd.Timestamp("1985-10-11")
    assert prices["^NDX"].first_valid_index() == pd.Timestamp("1985-10-01")
    one = sets[data.SET_INDICES]
    panel = guard._build(pre, index, kind="replication", dataset=one.dataset, start=one.start,
                         end=pd.Timestamp("1985-10-11"), ppy=one.ppy, grid=dict(one.grid))
    two = rule.segments_of(data.SET_INDICES)
    assert [(s.core, s.funds) for s in two] == [("^GSPC", ("^GSPC",)), ("^NDX", ("^GSPC", "^NDX"))]
    rows = rule.signal_next_day(panel, 0.5, two)
    eve = days[days < "1985-10-01"][-1]
    assert rows.index[0] == pd.Timestamp("1972-01-03") and rows.iloc[0].tolist() == [1.0, 0.0]
    assert rows.loc[eve].tolist() == [0.0, 1.0]              # the core changes on the eve
    info = engine.RunInfo(team="t", candidate=report.CANDIDATE, hypothesis_id="H1_next_day",
                          purpose="replication", params={"overlay": 0.5})
    got = engine.run_weights(panel, rows, engine.Costs(bps=2.0), cash="tbill", lag=1, info=info,
                             missing="hold")
    assert got.held.loc["1985-10-02", "^NDX"] == pytest.approx(1.0)
    assert got.held.loc["1985-10-01", "^GSPC"] == pytest.approx(1.0)
    data.preflight([data.SET_FUNDS, data.SET_INDICES])
