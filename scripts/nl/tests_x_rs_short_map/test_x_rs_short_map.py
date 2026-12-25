"""Tests of the fourth map on made-up data only: look-ahead of every signal table, planted effects
that must be found and noise that must not, the locked years, the cut of minute bars, delisting,
the statistics on known numbers, a toy book with turnover and costs worked out by hand."""

from __future__ import annotations

import copy
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_short_map import books, describe, evaluate, fake, run_map  # noqa: E402
from tests_x_rs_short_map import data as real  # noqa: E402
from tests_x_rs_short_map import measures as ms  # noqa: E402
from tests_x_rs_short_map.settings import CONFIG  # noqa: E402

K = real.K
pytestmark = pytest.mark.filterwarnings("ignore:Mean of empty slice")


def panel_of(g):
    return real.from_panel(g["prices"], g["extra"], g["minutes"])


@pytest.fixture(scope="module")
def world():
    return fake.make(5, stocks=160, start="2016-06-01", end="2018-12-31")


@pytest.fixture(scope="module")
def prepared(world):
    return evaluate.prepare(panel_of(world))


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    """No test may reach the bench's registry."""
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    monkeypatch.setattr(engine, "record_run", never)
    monkeypatch.setattr(registry, "record_run", never)
    monkeypatch.setattr(registry, "record_many", never)


# --------------------------------------------------------------------------------- look-ahead
def signals(panel) -> dict:
    """Every day x stock table that a cell, a mark, an entry form or an exit is made from."""
    b = ms.base(panel)
    out = {"eligible": panel.eligible, "third": panel.third, "vol": b.vol, "rel": b.rel,
           "hrel": b.hrel, "session": b.srel, "night": b.nrel}
    early = ms.at_1530(panel)
    out["early"] = early
    for w in CONFIG["lines"]["windows"]:
        for tag, close in (("", None), ("early ", early)):
            ln = ms.lines(panel, w, close)
            out |= {f"{tag}{k} {w}": v for k, v in vars(ln).items() if k != "window"}
        ln = ms.lines(panel, w)
        out[f"age {w}"] = describe.age_of(ln.leader)
        if w in CONFIG["blocks"]["windows"]:
            for k, v in ms.blocks(panel, b, ln).items():
                out[f"block {k} {w}"] = v
                out[f"yes {k} {w}"], out[f"no {k} {w}"] = ms.marks(v, k, ln.leader)
    return out


def changed_after(g: dict, t: int) -> dict:
    """The same world with everything after row t different, ends of series included."""
    rng = np.random.default_rng(9)
    g = copy.deepcopy(g)
    n, m = len(g["prices"]), g["prices"].shape[1] - 1
    later = np.arange(n) > t
    g["prices"].iloc[t + 1:, :] *= np.exp(rng.normal(0, 0.2, (n - t - 1, m + 1)))
    for k in ("dollars", "dv", "raw"):
        g["extra"][k].iloc[t + 1:] *= rng.uniform(0.01, 5, (n - t - 1, m))
    for k in ("member", "tradable", "suspect", "news"):
        g["extra"][k].iloc[t + 1:] = rng.random((n - t - 1, m)) < 0.5
    g["extra"]["sector"].iloc[t + 1:] = rng.integers(0, 11, (n - t - 1, m))
    alive = np.flatnonzero(np.isfinite(g["prices"].iloc[t, :m].to_numpy(dtype=float)))[:40]
    names = [g["prices"].columns[i] for i in alive]
    g["prices"].iloc[t + 2:, alive] = np.nan                       # last close on t + 1
    ends = g["extra"]["ends"]
    new = pd.DataFrame({c: -0.55 for c in ends.columns}, index=range(len(names)), dtype=object)
    new["label"], new["available"], new["reason"] = names, g["prices"].index[t + 1], "made up"
    g["extra"]["ends"] = pd.concat([ends[~ends["label"].isin(names)], new], ignore_index=True)
    q = g["minutes"]
    q["hp"][later] *= np.exp(rng.normal(0, 0.1, q["hp"][later].shape)).astype(np.float32)
    q["hv"][later] *= rng.uniform(0, 4, q["hv"][later].shape).astype(np.float32)
    q["hn"][later] = rng.integers(0, K + 1, q["hn"][later].shape)
    return g


@pytest.mark.parametrize("t", [260, 431])
def test_no_signal_sees_a_later_day(world, t):
    a, b = signals(panel_of(world)), signals(panel_of(changed_after(world, t)))
    assert a.keys() == b.keys() and len(a) > 100
    for k in a:
        np.testing.assert_array_equal(a[k][: t + 1], b[k][: t + 1], err_msg=k)
    assert not np.array_equal(a["xs 21"][t + 1:], b["xs 21"][t + 1:], equal_nan=True)


@pytest.mark.parametrize("last_bar", [False, True])
def test_the_early_form_does_not_see_the_close(world, last_bar):
    """A move of the closing auction (last minute bar unchanged) or of the last half-hour."""
    t, g = 300, copy.deepcopy(world)
    jump = np.exp(np.random.default_rng(1).normal(0, 0.1, len(g["minutes"]["names"])))
    g["prices"].iloc[t, :-1] *= jump
    g["extra"]["raw"].iloc[t] *= jump
    if last_bar:
        g["minutes"]["hp"][t, :, K] *= jump.astype(np.float32)
    a, b = panel_of(world), panel_of(g)
    for w in CONFIG["lines"]["windows"]:
        x, y = ms.lines(a, w, ms.at_1530(a)), ms.lines(b, w, ms.at_1530(b))
        np.testing.assert_allclose(x.xs[t], y.xs[t], atol=1e-6)
        assert (x.leader[t] == y.leader[t]).all() and (x.strong[t] == y.strong[t]).all()
        assert not (ms.lines(a, w).leader[t] == ms.lines(b, w).leader[t]).all()


def test_no_early_level_without_a_sound_traded_close(world):
    g = copy.deepcopy(world)
    g["extra"]["raw"].iloc[300, :3] = [np.nan, 1e-3, 1e6]
    p = panel_of(g)
    early = ms.at_1530(p)
    assert np.isnan(early[300, :3]).all() and np.isfinite(early[301, :3]).all()
    ratio = p.hp[:, :, K] / p.raw
    assert 0 < np.nanmax(np.abs(ratio[301:] - 1)) < 0.02             # the auction step is there


def test_book_targets_do_not_see_a_later_day(world, prepared):
    t = int(prepared.days[40])
    other = panel_of(changed_after(world, t))
    rows = prepared.days[: 41]
    for h in (5, 10, 21):
        a = books.weights(prepared.panel, prepared.lines[21].leader, rows, books.slices_of(h))[0]
        b = books.weights(other, ms.lines(other, 21).leader, rows, books.slices_of(h))[0]
        np.testing.assert_array_equal(a, b)


# ------------------------------------------------------------------------------ planted, noise
def test_a_planted_lead_is_found():
    p = evaluate.prepare(panel_of(fake.make(3, stocks=250, lead=0.015)))
    t = evaluate.evaluate(p, runs=300, draws=300, only={
        "A1_L21_H5", "A1_L21_H10", "A2_L21_H5_e1", "A2_L21_H10_e1"}).set_index("cell")
    assert (t["p"] < 0.02).all() and (t["verdict"] == "passes").all() and (t["mean"] > 0).all()


def test_a_planted_steady_effect_is_found():
    p = evaluate.prepare(panel_of(fake.make(4, stocks=250, steady=0.02)))
    t = evaluate.evaluate(p, runs=300, draws=300,
                          only={"B_steady_d_L21_H5", "B_steady_d_L21_H10"}).set_index("cell")
    assert (t["p"] < 0.02).all() and (t["verdict"] == "passes").all() and (t["mean"] > 0).all()


def test_noise_gives_few_small_p_values():
    small = []
    for seed in (21, 22):
        p = evaluate.prepare(panel_of(fake.make(seed, stocks=200)))
        t = evaluate.evaluate(p, runs=60, draws=200)
        small.append((t["p"] < 0.05).mean())
        assert (t["verdict"] == "open").all()
    assert np.mean(small) < 0.12


# ---------------------------------------------------------------------------------- locked years
def test_locked_dates_are_refused(monkeypatch, tmp_path):
    def never(*a, **k):
        raise AssertionError("a file was opened")
    for name in ("us_panel", "minute_store"):
        for f in ("load", "tickers", "read_bars"):
            if hasattr(getattr(real, name), f):
                monkeypatch.setattr(getattr(real, name), f, never)
    monkeypatch.setattr(real.data_version, "require", never)
    days = pd.DatetimeIndex(["2021-12-31", "2022-01-03"])
    with monkeypatch.context() as m:
        m.setattr(np, "load", never)
        for end in ("2022-01-01", "2022-01-03", "2026-12-11", None, pd.NaT):
            with pytest.raises(real.LockedDates):
                real.refuse_locked(end)
            with pytest.raises(real.LockedDates):
                real.fetch(None, end)
            with pytest.raises(real.LockedDates):
                real.half_hours(end)
            with pytest.raises(real.LockedDates):
                real.build_half_hours(["SYN"], days[:1], end)
        for stage in ("half_hours", "coverage", "calibrate", "run"):
            with pytest.raises(real.LockedDates):
                run_map.main(["--stage", stage, "--end", "2022-01-03"])
    with pytest.raises(real.LockedDates):
        real.build_half_hours(["SYN"], days, "2021-12-31")
    assert real.refuse_locked("2021-12-31") == pd.Timestamp("2021-12-31")
    monkeypatch.setattr(real, "cache_dir", lambda: tmp_path)
    np.savez(tmp_path / "half_hours.npz", days=days.to_numpy(), names=np.array(["SYN"]),
             version="None")
    with pytest.raises(real.LockedDates):
        real.half_hours("2021-12-31")
    np.savez(tmp_path / "half_hours.npz", days=days[:1].to_numpy(), names=np.array(["SYN"]),
             version="another state")
    with pytest.raises(real.data_version.DataChanged):
        real.half_hours("2021-12-31")


# ------------------------------------------------------------------------------------ minute bars
def test_half_hours_are_cut_as_written():
    days = pd.DatetimeIndex(["2020-07-01", "2020-07-02", "2020-07-06"])
    rows = [("2020-07-01 09:29", 1, 1, 999), ("2020-07-01 09:31", 10, 11, 5),
            ("2020-07-01 09:59", 11, 12, 7), ("2020-07-01 10:00", 12, 13, 1),
            ("2020-07-01 11:15", 14, 15, 2), ("2020-07-01 15:59", 15, 16, 3),
            ("2020-07-01 16:00", 50, 50, 999), ("2020-07-02 12:10", 20, 21, 4),
            ("2020-07-03 10:00", 77, 77, 77)]
    bars = pd.DataFrame(rows, columns=["ts", "open", "close", "volume"]).set_index("ts")
    bars.index = pd.DatetimeIndex(bars.index)
    hp, hv, hn = real.cut_half_hours(bars, days)
    assert hp[0].tolist() == [10, 12, 13, 13, 15, 15, 15, 15, 15, 15, 15, 15, 15, 16]
    assert hv[0].tolist() == [12, 1, 0, 2, 0, 0, 0, 0, 0, 0, 0, 0, 3]
    assert hp[1].tolist() == [20] * 6 + [21] * 8 and hn.tolist() == [4, 1, 0]
    assert np.isnan(hp[2]).all() and hv[2].sum() == 0
    aware = bars.copy()
    aware.index = bars.index.tz_localize("America/New_York").tz_convert("UTC")
    for a, b in zip(real.cut_half_hours(aware, days), (hp, hv, hn), strict=True):
        np.testing.assert_array_equal(a, b)


def test_early_close_uses_the_last_half_hour_traded(world):
    t, g = 300, copy.deepcopy(world)
    g["minutes"]["hv"][t, :, 7:] = 0
    g["minutes"]["hp"][t, :, 8:] = g["minutes"]["hp"][t, :, 7:8]
    p = panel_of(g)
    assert ms.session_end(p)[[t - 1, t, t + 1]].tolist() == [K, 7, K]
    np.testing.assert_allclose(ms.at_1530(p)[t], p.close[t] * p.hp[t, :, 6] / p.raw[t],
                               rtol=1e-6)
    b = ms.base(p)
    assert np.isnan(b.hrel[t, :, 7:]).all() and np.isfinite(b.hrel[t, :, 6]).any()


def test_lowest_third_leaves_the_minute_blocks_only():
    p = panel_of(fake.make(5, stocks=160, start="2016-06-01", end="2018-12-31"))
    run_map.drop_unmeasurable(p, {"lowest_third_measurable": False})
    q = evaluate.prepare(p)
    low = p.third == 0
    for (_, k), (yes, no) in q.marks.items():
        assert (yes & low).any() != (k in CONFIG["blocks"]["minute"])
        assert (yes & ~low).any() and (no & ~low).any()


# ------------------------------------------------------------------------------------ outcomes
def test_a_stock_that_ends_pays_its_table_value_then_the_market(prepared):
    p = prepared.panel
    level, step = evaluate.valued(p), evaluate.market_steps(p)
    pay = p.pay[CONFIG["delisting"]["headline"]]
    f = evaluate.forward(p, level, 10)
    seen = 0
    for i in np.flatnonzero(p.end_row < len(p.days) - 12):
        e = p.end_row[i]
        t = e - 4
        want = p.close[e, i] / p.close[t + 1, i] * (1 + pay[i]) * np.prod(1 + step[e + 2: t + 12])
        assert f[t, i] == pytest.approx(want - 1)
        assert np.isfinite(f[e - 1, i]) and np.isnan(f[e:, i]).all()        # no fill after the end
        seen += pay[i] < 0
    assert seen


def test_entry_prices(prepared):
    p, h = prepared.panel, 5
    level = evaluate.valued(p)
    first = p.hp[:, :, 0] * p.close / p.hp[:, :, K]
    f = evaluate.forward(p, level, h, first)
    t, i = 200, int(np.flatnonzero(np.isfinite(p.close[206]))[0])
    want = p.close[206, i] / (p.close[201, i] * p.hp[201, i, 0] / p.hp[201, i, K]) - 1
    assert f[t, i] == pytest.approx(want, rel=1e-5)
    assert evaluate.forward(p, level, h, offset=0)[t, i] == pytest.approx(
        p.close[205, i] / p.close[200, i] - 1)
    assert np.isnan(evaluate.forward(p, level, h)[-6:]).all()


# ----------------------------------------------------------------------------- cells, statistics
def test_there_are_135_cells(prepared):
    cells = evaluate.cells(prepared)
    count = pd.Series([c.family for c in cells]).value_counts().to_dict()
    assert count == {"A1": 12, "A2": 24, "A3": 12, "B": 72, "C": 15}
    assert len({c.name for c in cells}) == 135
    for c in cells:
        assert not (c.pick & ~prepared.panel.eligible).any()
        assert c.other is None or not (c.pick & c.other).any()


def test_benjamini_hochberg():
    p = np.array([0.216, 0.001, 0.039, 0.008, 0.041, 0.042, 0.06, 0.074, 0.205, 0.212])
    assert np.flatnonzero(evaluate.benjamini_hochberg(p, 0.05)).tolist() == [1, 3]
    # step-up: 0.04 fails its own line but is carried by 0.049
    assert evaluate.benjamini_hochberg(np.array([0.04, 0.049]), 0.05).all()
    assert evaluate.benjamini_hochberg(np.array([np.nan, 0.01]), 0.05).tolist() == [False, True]


def test_p_values():
    runs = np.r_[np.full(4, 2.0), np.zeros(45), np.full(50, -0.1)]
    boot = np.r_[np.full(1, -1.0), np.full(98, 1.0)]
    got = evaluate.p_values(1.0, runs, boot, 1)
    assert got["p_placebo"] == pytest.approx(0.05) and got["p_bootstrap"] == pytest.approx(0.02)
    assert got["p"] == pytest.approx(0.05)
    assert got["error"] == pytest.approx(max(runs.std(), boot.std()))
    assert evaluate.p_values(1.0, runs, boot, -1)["p"] == 1.0
    assert evaluate.p_values(1.0, runs, boot, 0)["p_bootstrap"] == pytest.approx(0.04)
    assert evaluate.p_values(-1.0, -runs, -boot, -1)["p"] == pytest.approx(0.05)


def test_verdicts_and_direction():
    t = pd.DataFrame({"p": [0.001, 0.001, 0.001, 1.0], "mean": [1.0, -1, -1, -1],
                      "sided": [0, 0, -1, 1]})
    for k in ("without_best_year", "third_low", "third_mid", "third_high", "same_volatility"):
        t[k] = t["mean"]
    got = evaluate.judge(t)
    assert got["verdict"].tolist() == ["passes", "passes", "passes", "open"]
    assert got["direction"].tolist() == ["continues", "reverses", "", ""]


def test_monthly_mean_weighs_events_then_months():
    months, x = evaluate.monthly(np.array([1.0, 5.0, 8.0, 0.0]), np.array([1.0, 3.0, 2.0, 0.0]),
                                 np.array([1, 1, 2, 3]))
    assert months.tolist() == [1, 2] and x.tolist() == [1.5, 4.0]


# ------------------------------------------------------------------------------------ description
def test_fixed_exits_are_the_readings(prepared):
    p = prepared
    level = evaluate.valued(p.panel)
    got = describe.exits(p, level, 100).set_index("exit")
    longest = CONFIG["describe"]["exits"]["longest"]
    ok = np.isfinite(evaluate.forward(p.panel, level, longest))
    for h in (5, 10, 21):
        f = evaluate.forward(p.panel, level, h)
        e1 = evaluate.against(np.where(ok, f, np.nan), p.panel.eligible, p.panel.third)
        want = describe.masked(p, e1, p.lines[21].leader, 100)
        assert got.at[f"hold {h}", "mean"] == pytest.approx(want["mean"])
        assert got.at[f"hold {h}", "events"] == want["events"]
    held = got["sessions_held"]
    assert held["gives back 1x"] < held["gives back 2x"] < held["gives back 3x"] <= longest
    assert got.at["hold 21", "minus_hold_21"] == 0


def test_exit_is_sold_one_close_after_the_decision():
    cond = np.zeros((6, 3), dtype=bool)
    cond[0, 0] = cond[2, 1] = cond[4, 1] = True
    assert describe.first_true(cond, 6).tolist() == [1, 3, 6]


def test_age_counts_sessions_in_a_row():
    x = np.array([[1, 0], [1, 1], [0, 1], [1, 1]], dtype=bool)
    assert describe.age_of(x).tolist() == [[1, 0], [2, 1], [0, 2], [1, 3]]


def test_concentration():
    got = describe.concentration_row("x", np.r_[10.0, np.zeros(18), -5.0], 0.1)
    assert got["best_tenth_of_total"] == 2 and got["worst_tenth_of_total"] == -1
    assert got["mean_without_best_tenth"] == pytest.approx(-5 / 18)


# ------------------------------------------------------------------------------------------ books
def toy_panel():
    """Flat prices, three stocks; the first is in the lowest liquidity third."""
    days = pd.bdate_range("2017-01-03", periods=20)
    shape = (20, 3)
    third = np.tile([0, 1, 2], (20, 1))
    pay = {k: np.zeros(3) for k in ("by_reason_v1", "flat_30", "strict_v1")}
    return real.Panel(days, ["SYNA", "SYNB", "SYNC"], np.full(shape, 100.0),
                      np.ones(shape, dtype=bool), np.zeros(shape, dtype=int), third,
                      np.ones(shape), np.zeros(shape, dtype=bool), np.zeros(shape, dtype=bool),
                      np.zeros(shape, dtype=bool), pay, np.full(3, 20))


def test_toy_book_turnover_and_costs():
    panel, rows = toy_panel(), np.array([0, 5, 10])
    mask = np.zeros((20, 3), dtype=bool)
    mask[0, 0] = mask[5, 1] = mask[10, 1] = True                    # A, then B, then B again
    runner = books.Runner(panel, None, False)
    d = runner.run(books.weights(panel, mask, rows, 1)[1], rows, "toy", "toy").daily
    assert np.flatnonzero(d["turnover"]).tolist() == [1, 6]          # the close after the signal
    assert d["turnover"].iloc[[1, 6]].tolist() == pytest.approx([1.0, 2.0])
    assert d["cost"].iloc[[1, 6]].tolist() == pytest.approx([16e-4, 16e-4 + 8e-4])
    assert (1 + d["net"]).prod() == pytest.approx((1 - 16e-4) * (1 - 24e-4))
    assert (1 + d["net_2x"]).prod() == pytest.approx((1 - 32e-4) * (1 - 48e-4))
    two = books.weights(panel, mask, rows, 2)[0]
    assert two.tolist() == [[1, 0, 0], [0.5, 0.5, 0], [0, 1, 0]]
    assert [books.slices_of(h) for h in (5, 10, 21)] == [1, 2, 4]
    like = books.like_thirds(panel, books.weights(panel, mask, rows, 2)[1], rows).sum(axis=1)
    np.testing.assert_allclose(like, two)                            # one stock in every third


def test_book_pays_the_delisting_return():
    panel, rows = toy_panel(), np.array([0, 5, 10])
    panel.close[8:, 0] = np.nan
    panel.end_row[0] = 7
    panel.pay["by_reason_v1"][0] = -0.5
    mask = np.zeros((20, 3), dtype=bool)
    mask[:, 0] = True
    got = books.weights(panel, mask, rows, 1)[1]
    assert got.sum(axis=(1, 2)).tolist() == [1, 1, 0]                # known to be gone on day 10
    d = books.Runner(panel, None, False).run(got, rows, "toy", "toy").daily
    assert d["net"].iloc[8] == pytest.approx(-0.5) and (d["net"].iloc[9:] == 0).all()


def test_books_of_chosen_cells(prepared, tmp_path):
    table = pd.DataFrame({
        "cell": ["A1_L21_H10", "A1_L5_H5", "B_one_jump_L10_H5", "B_traded_L10_H5"],
        "mean": [0.01, -0.01, -0.01, 0.01], "verdict": ["passes", "passes", "passes", "open"],
        "direction": ["continues", "reverses", "", ""]})
    got = books.run(prepared, table, tmp_path, 100, None, False)
    b = pd.DataFrame(got["books"]).set_index("cell")
    assert b.index.tolist() == table["cell"].tolist()[:3]
    assert b["book"].tolist() == ["events", "laggards (mirror of the leaders)", "second group"]
    both = (b["minus_universe_after_costs_low"] > 0) & (b["minus_thirds_after_costs_low"] > 0)
    assert (b["survives"] == both).all()
    cells = {c.name: c for c in evaluate.cells(prepared)}
    assert books.side_of(prepared, cells["A1_L5_H5"], -1)[0] is prepared.lines[5].laggard
    with pytest.raises(ValueError, match="one-sided"):
        books.side_of(prepared, cells["A2_L5_H5_e1"], -1)
    one = b.loc["A1_L21_H10"]
    assert one["return_before_costs"] > one["return"] > one["return_double_costs"]
    assert one["minus_universe_after_costs_low"] < one["minus_universe_after_costs_mean"]
    assert 0.9 < one["exposure"] <= 1.0001 and one["turnover"] > one["universe_turnover"]
    with pytest.raises(ValueError, match=r"bench\.guard"):
        books.Runner(prepared.panel, "team", True)


def test_no_passing_cell_gives_an_empty_books_file(prepared, tmp_path):
    table = pd.DataFrame({"cell": ["A1_L21_H10"], "mean": [0.01], "verdict": ["open"]})
    got = books.run(prepared, table, tmp_path, 50, None, False)
    assert got["books"] == [] and "no cell passes" in got["note"]
    assert len(pd.read_csv(tmp_path / "books.csv")) == 0


def test_updating_uses_complete_months_only(prepared, monkeypatch):
    monkeypatch.setitem(books.ADAPT, "first_signals", "2018-04-01")
    blocks = books.targets(prepared)["A2 e1"]
    first = books.walk(prepared, blocks, 1)
    assert len(first) and first["month"].min() >= 2018 * 12 + 4
    m = int(first["month"].iloc[3])
    row = int(np.searchsorted(prepared.month, m))
    changed = {"": {k: t.assign(x=np.where(t["done"] >= row, -9.0 * k[1], t["x"]))
                    for k, t in blocks[""].items()}}
    assert any((t["done"] >= row).sum() > (t.index >= m).sum() for t in blocks[""].values())
    again = books.walk(prepared, changed, 1)
    same = ["window", "horizon"]
    assert again[again["month"] <= m][same].equals(first[first["month"] <= m][same])


# --------------------------------------------------------------------------------------- whole run
def test_check_runs_end_to_end(tmp_path):
    got = run_map.check(tmp_path)
    assert got["cells"] == 135 and got["coverage"]["problems"] == []
    want = {"tests", "after_x", "exits", "entry_forms", "concentration", "mirrors", "by_index",
            "tails", "books", "adapt", "beside"}
    assert {Path(f).stem for f in got["files"]} == want
    assert isinstance(got["described"]["entry_1530_better"], bool)
    assert set(got["falsifiers"]) == {
        "owner_claim_short", "how_earned_does_not_matter", "minutes_add_nothing",
        "no_passing_cell_tradable", "updating_adds_nothing"}
    forms = pd.read_csv(tmp_path / "results" / "entry_forms.csv")
    assert len(forms) == 3 * 36 + 1 and np.isfinite(forms["difference"]).all()
    one = forms[forms["cell"] == "A2 average"].iloc[0]
    parts = forms[(forms["form"] == "E1") & (forms["family"] == "A2")].iloc[:-1]
    assert one["difference"] == pytest.approx(parts["difference"].mean(), rel=0.02)
    assert got["described"]["entry_1530_better"] == (one["low"] > 0)
    updated = pd.read_csv(tmp_path / "results" / "adapt.csv").set_index("what")
    assert len(updated) == 10
    assert got["tradable"]["updating_beats_fixed"] == (updated.at["A2 average", "low"] > 0)
    side = pd.read_csv(tmp_path / "results" / "beside.csv").pivot(
        index="cell", columns="delisting", values="mean")
    assert side.shape[0] >= 24 and side.shape[1] == 3
    assert (side["flat_30"] != side["by_reason_v1"]).all()
    run_map.json.dumps(run_map.plain(got))
