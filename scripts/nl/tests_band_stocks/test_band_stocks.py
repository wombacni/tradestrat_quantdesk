"""Tests of band_stocks on made-up minute bars only (no file of the real store is read).

    <python> -m pytest -q scripts/nl/tests_band_stocks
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

from bench import engine, prereg  # noqa: E402
from tests_intraday_band import rule as parent_rule  # noqa: E402

from tests_band_stocks import book, checks, data, features, probe, report, run_locked  # noqa: E402

OPEN = features.OPEN
DAYS = pd.bdate_range("2020-01-06", periods=40)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nlroot"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))


def calendar(days=DAYS, early=()) -> pd.DataFrame:
    return pd.DataFrame(
        {"close": [d + pd.Timedelta(hours=13 if d in early else 16) for d in days]},
        index=pd.DatetimeIndex(days, name="date"))


def walk(seed, days=DAYS, early=(), sigma=4e-4, level=100.0) -> pd.DataFrame:
    """Random-walk minute bars, one segment, no split."""
    rng = np.random.default_rng(seed)
    parts = []
    for day in days:
        length = 210 if day in early else 390
        times = day + pd.to_timedelta(OPEN + np.arange(length), unit="min")
        close = level * np.exp(np.cumsum(rng.normal(0, sigma, length)))
        open_ = np.r_[level, close[:-1]]
        level = close[-1]
        parts.append(pd.DataFrame(
            {"open": open_, "high": np.maximum(open_, close), "low": np.minimum(open_, close),
             "close": close, "volume": rng.integers(100, 1000, length).astype(float),
             "split_factor": 1.0, "segment": 0}, index=times))
    return pd.concat(parts)


def flat(days=DAYS, move=0.001) -> pd.DataFrame:
    """Every day opens at 100 and then stands at 100 * (1 +/- move): sigma = move."""
    out = walk(0, days)
    for n, day in enumerate(days):
        at = out.index.normalize() == day
        value = 100 * (1 + move * (1 if n % 2 else -1))
        out.loc[at, ["open", "high", "low", "close"]] = value
        out.loc[day + pd.Timedelta(minutes=OPEN), ["open", "high", "low"]] = 100.0
    return out


def jump(bars, day, clock: str, price: float) -> pd.DataFrame:
    """From ``clock`` to the end of the day at ``price``."""
    out = bars.copy()
    at = (out.index >= day + pd.Timedelta(minutes=features.minutes_of(clock))) & (
        out.index.normalize() == day)
    out.loc[at, ["open", "high", "low", "close"]] = price
    return out


def cube_of(inputs: dict, cal=None, member=None, crosses=None, events=None) -> book.Cube:
    cal = calendar() if cal is None else cal
    days, chk = [], []
    for name, bars in inputs.items():
        a, b = features.build_name(bars, (crosses or {}).get(name, pd.Series(dtype=float)), cal,
                                   (events or {}).get(name, {}))
        days.append(a.assign(name=name))
        chk.append(b.assign(name=name))
    if member is None:
        member = pd.DataFrame(True, index=cal.index, columns=sorted(inputs))
    return book.make_cube(pd.concat(days), pd.concat(chk), member, cal)


def test_one_name_one_slot_is_the_parent_rule_with_this_files_fill():
    early = (DAYS[30],)
    cal = calendar(early=early)
    bars = walk(3, early=early, sigma=8e-4)
    cube = cube_of({"AAA": bars}, cal)
    days = np.arange(15, len(DAYS))
    mine = book.daily(book.with_prices(book.run_book(cube, days, 1), cube), cube, days)
    assert (mine["entries"] > 0).sum() > 5

    altered = bars[["open", "high", "low", "close", "volume"]].copy()
    first = ~altered.index.normalize().duplicated()
    altered["open"] = np.where(first, altered["open"], altered["close"])
    daily = altered["close"].groupby(altered.index.normalize()).last()
    theirs, _ = parent_rule.simulate(altered, cal["close"], daily, parent_rule.Spec())
    theirs = theirs.loc[mine.index]
    np.testing.assert_allclose(mine["gross"], theirs["gross"], atol=1e-12)
    np.testing.assert_allclose(mine["traded"], theirs["traded"], atol=1e-12)


def test_fill_is_the_close_of_the_bar_at_the_check_and_exit_is_the_cross():
    day = DAYS[20]
    bars = jump(flat(), day, "09:45", 101.0)
    bars.loc[day + pd.Timedelta(minutes=features.minutes_of("10:00")), "close"] = 101.5
    cross = pd.Series({day: 102.0})
    cube = cube_of({"AAA": bars}, crosses={"AAA": cross})
    log = book.run_book(cube, [20], 1)
    assert len(log) == 1
    trade = log.iloc[0]
    assert (trade["entry"], trade["exit"], trade["k"]) == (101.5, 102.0, 0)
    assert trade["entry_min"] == features.minutes_of("10:01")


def test_slots_go_by_time_then_strength_and_held_names_stay():
    day = DAYS[20]
    base = flat()
    inputs = {"AAA": jump(base, day, "09:45", 101.0),          # first and weaker
              "BBB": jump(base, day, "10:15", 105.0),          # later and much stronger
              "CCC": jump(base, day, "09:45", 101.0),          # ties AAA: ticker decides
              "DDD": jump(base, day, "09:45", 102.0)}          # strongest at 10:00
    cube = cube_of(inputs)
    decisions: list = []
    log = book.run_book(cube, [20], 2, decisions=decisions)
    assert [n for n, _, _ in decisions[0][3]] == [3, 0]
    assert all(not bought for _, _, _, bought in decisions[1:])
    assert sorted(log["name"]) == [0, 3]


def test_a_sale_frees_the_slot_at_the_same_check():
    day = DAYS[20]
    base = flat()
    first = jump(jump(base, day, "09:45", 101.0), day, "10:15", 100.0)
    cube = cube_of({"AAA": first, "BBB": jump(base, day, "10:15", 101.0)})
    decisions: list = []
    book.run_book(cube, [20], 1, decisions=decisions)
    assert decisions[1][2] == (0,) and [n for n, _, _ in decisions[1][3]] == [1]


def test_only_members_are_bought_and_plain_form_divides_by_members():
    day = DAYS[20]
    base = flat()
    inputs = {n: jump(base, day, "09:45", 101.0) for n in ("AAA", "BBB", "CCC")}
    member = pd.DataFrame(True, index=calendar().index, columns=sorted(inputs))
    member["CCC"] = False
    cube = cube_of(inputs, member=member)
    log = book.run_book(cube, [20], None)
    assert sorted(log["name"]) == [0, 1]
    assert np.allclose(log["w"], cube.day["size"][20, 0] / 2)


def test_distribution_day_and_new_segment():
    day = DAYS[20]
    base = flat()
    halved = base.copy()
    halved.loc[halved.index >= day, ["open", "high", "low", "close"]] /= 2
    cal = calendar()
    plain, _ = features.build_name(halved, pd.Series(dtype=float), cal, {})
    fixed, _ = features.build_name(halved, pd.Series(dtype=float), cal, {day: 2.0})
    assert plain.loc[day, "ret_cc"] < -0.4
    assert abs(fixed.loc[day, "ret_cc"]) < 0.01
    after = DAYS[21]
    assert fixed.loc[after, "size"] > plain.loc[after, "size"]

    other = base.copy()
    other.loc[other.index >= day, "segment"] = 1
    new, _ = features.build_name(other, pd.Series(dtype=float), cal, {})
    assert not new.loc[day:DAYS[34], "ready"].any() and new.loc[DAYS[35], "ready"]


def test_a_name_without_a_recent_bar_is_kept():
    day = DAYS[20]
    bars = jump(flat(), day, "09:45", 101.0)
    at = (bars.index >= day + pd.Timedelta("10h20min")) & (bars.index < day + pd.Timedelta("11h"))
    bars = bars[~at]
    cube = cube_of({"AAA": bars})
    log = book.run_book(cube, [20], 1)
    assert len(log) == 1 and log.iloc[0]["exit_min"] == OPEN + 390


def test_whole_shares_by_hand():
    day = DAYS[20]
    bars = jump(flat(), day, "09:45", 101.0)
    cross = pd.Series({day: 103.0})
    cube = cube_of({"AAA": bars}, crosses={"AAA": cross})
    log = book.with_prices(book.run_book(cube, [20], 1), cube)
    rf = pd.Series([0.0], index=cube.dates[[20]])
    got = book.whole_shares(log, cube, [20], rf, 2.0, 1.0, 10_000.0)
    shares = np.floor(10_000 * log.iloc[0]["w"] / 100.0)
    fees = max(shares * 101 * 2e-4, 1.0) + max(shares * 103 * 2e-4, 1.0)
    assert got.iloc[0] == pytest.approx((shares * 2.0 - fees) / 10_000)


def _probe_setup():
    names = [f"N{i}" for i in range(6)]
    bars = {n: walk(i + 10, sigma=8e-4) for i, n in enumerate(names)}
    cal = calendar()
    member = pd.DataFrame(True, index=cal.index, columns=names)

    def load(day, first):
        out = {}
        for n in names:
            x = bars[n]
            x = x[(x.index >= first) & (x.index < day + pd.Timedelta(days=1))]
            out[n] = (x, x["close"].groupby(x.index.normalize()).last(), {})
        return out

    return load, member, cal


@pytest.mark.parametrize("side", ["long", "both"])
def test_look_ahead_probe(side):
    load, member, cal = _probe_setup()
    got = probe.probe(load, member, cal, [DAYS[25], DAYS[33]], 3, side)
    assert got["ok"], got


def test_look_ahead_probe_catches_a_cheat():
    load, member, cal = _probe_setup()

    def cheat(bars, crosses, calendar_, events):
        later = bars.assign(close=bars["close"].shift(-1).fillna(bars["close"]))
        return features.build_name(later, crosses, calendar_, events)

    got = probe.probe(load, member, cal, [DAYS[25], DAYS[33]], 3, builder=cheat)
    assert not got["passed"]


def _panel():
    names = [f"N{i}" for i in range(6)]
    cal = calendar()
    days, chk = [], []
    bars = {n: walk(i + 20, sigma=8e-4) for i, n in enumerate(names)}
    for n, x in bars.items():
        a, b = features.build_name(x, pd.Series(dtype=float), cal, {})
        days.append(a.assign(name=n))
        chk.append(b.assign(name=n))
    member = pd.DataFrame(True, index=cal.index, columns=names)
    qqq = walk(99, sigma=8e-4)
    extra = {"days": pd.concat(days), "checks": pd.concat(chk), "member": member,
             "calendar": pd.DataFrame({"close_min": 960}, index=cal.index), "qqq": qqq}
    close = qqq["close"].groupby(qqq.index.normalize()).last()
    prices = pd.DataFrame({"QQQ": close.to_numpy()}, index=cal.index)
    return SimpleNamespace(extra=extra, prices=prices, rf=pd.Series(1e-4, index=cal.index),
                           eval_start=DAYS[0], eval_end=DAYS[-1], dataset="made up")


def test_evaluate_and_every_row_passes_the_engine_on_the_locked_panel():
    panel = _panel()
    out, saved = report.evaluate(panel, "dev", register=False)
    assert set(out["falsifiers"]) == {"gross_not_above_zero", "break_even_below_2bp",
                                      "below_twin_at_base_decides"}
    assert len(out["rows"]) == 17
    cube = report.cube_of(panel)
    listed, _ = report.rows_main(panel, cube, report.window(panel, cube))
    grid = dict(prereg.load(data.ID).grid) if (prereg.path_of(data.ID)).exists() else report.GRID
    assert grid == report.GRID
    locked = SimpleNamespace(kind="locked", candidate=data.ID, grid=grid,
                             assert_unchanged=lambda: None)
    for info in report.infos(listed, "locked", "reader"):
        assert engine.check_run(locked, info, True)
    for *_, info in run_locked.side_rows(saved, DAYS[30], "reader"):
        assert engine.check_run(locked, info, True)


def test_replication_book_holds_both_funds_at_half():
    day = DAYS[20]
    base = flat()
    cube = cube_of({"DIA": jump(base, day, "09:45", 101.0),
                    "IWM": jump(base, day, "09:45", 101.0)})
    log = book.run_book(cube, [20], 2)
    assert len(log) == 2 and np.allclose(log["w"], cube.day["size"][20] / 2)


def test_preflight_refuses_a_wrong_hash(monkeypatch):
    monkeypatch.setattr(prereg, "require_frozen",
                        lambda _: (SimpleNamespace(sha256="a" * 64), {}))
    with pytest.raises(SystemExit, match="hash"):
        checks.preflight(SimpleNamespace(hash="b", reader="x"), "locked", "r.json", True)


def test_fund_close_is_continued_by_the_minute_data(monkeypatch):
    sessions = DAYS[:6]
    table = pd.DataFrame({"adj_close": [50.0, 51.0, 52.0]}, index=sessions[:3])
    monkeypatch.setattr(data.dip, "read_until", lambda *a, **k: table)
    monkeypatch.setattr(data.dip, "ext_file", lambda *a: "unused")
    last = pd.Series([200.0, 202.0, 204.0, 206.0], index=sessions[2:])
    bars = pd.DataFrame({"close": last.to_numpy()}, index=last.index + pd.Timedelta("15h59min"))
    monkeypatch.setattr(data, "name_inputs",
                        lambda *a: (bars, pd.Series(dtype=float), {}))
    got = data.fund_close("QQQ", sessions[-1], sessions)
    np.testing.assert_allclose(got, [50, 51, 52, 52 * 1.01, 52 * 1.02, 52 * 1.03])
