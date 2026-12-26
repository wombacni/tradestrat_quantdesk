"""Tests of crypto_models on made-up data only: the plan's counts, look-ahead of every column, raw
bar, model, schedule and of the search, books by hand, the shelf, planted effects, the refusals."""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from crypto_base import readings as rd  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from crypto_base.settings import CONFIG as BASE  # noqa: E402
from crypto_base.settings import LockedDates  # noqa: E402
from crypto_base.test_crypto_base import later_changed  # noqa: E402
from scipy.stats import t as student  # noqa: E402

from tests_crypto_models import (  # noqa: E402
    calibrate,
    describe,
    evaluate,
    features,
    library,
    made_up,
    models,
    pipeline,
    run_models,
    search,
    settings,
    walk,
)

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")
YEARS = ("2021-03-01", "2021-09-01", "2022-02-28")


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    """No test may reach the bench's registry."""
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    monkeypatch.setattr(engine, "record_run", never)
    monkeypatch.setattr(registry, "record_run", never)
    monkeypatch.setattr(registry, "record_many", never)


@pytest.fixture(scope="module", autouse=True)
def small_models():
    with run_models.small(**run_models.years(*YEARS)):
        yield


@pytest.fixture(scope="module")
def world():
    return made_up.world(5, coins=80, start="2021-01-01", end="2022-02-28")


@pytest.fixture(scope="module")
def grid(world):
    return features.make_grid(world)


@pytest.fixture(scope="module")
def table(grid):
    return features.build(grid)


class Changed:
    """A 5-minute source whose every value after a row is another one."""

    def __init__(self, src, row):
        self.src, self.row = src, row
        self.times, self.cols, self.names, self.hs_day = src.times, src.cols, src.names, src.hs_day

    def load(self, first, stop):
        t = self.src.load(first, stop)
        late = np.arange(first, stop) > self.row
        for k, x in t.items():
            if k != "still":
                t[k] = np.where(late[:, None], x[::-1] * 1.9, x)
        return t


def another_future(w, row: int):
    """Prices, volumes and all else go on in another way after the hour ``row``; the coins live."""
    out, rng = copy.copy(w), np.random.default_rng(2)
    for name in ("spot", "um"):
        b = copy.copy(getattr(w, name))
        b._cache, n = {}, len(b.times) - row - 1
        shape = (n, b.n)
        drift = np.exp(np.cumsum(rng.normal(0, 0.02, shape), axis=0)).astype(np.float32)
        for k, by in (("open", drift), ("high", drift), ("low", drift), ("close", drift),
                      ("quote", rng.uniform(0.5, 2, shape)), ("buy", rng.uniform(0.3, 0.5, shape)),
                      ("hs", 2.0), ("funding", -1.0)):
            x = getattr(b, k)
            if x is not None:
                x = x.copy()
                x[row + 1:] *= np.asarray(by, dtype=np.float32)
                setattr(b, k, x)
        b.more = {k: np.concatenate([v[: row + 1], v[row + 1:][::-1] * 1.7])
                  for k, v in b.more.items()}
        setattr(out, name, b)
    out.universe = {}
    out.fine_spot = Changed(w.fine_spot, 12 * row + 11)
    return out


def changed_after(w, row: int):
    """The harsher change of the shared base: half of the coins stop, volumes lose their sense."""
    out = later_changed(w, row)
    out.fine_spot = Changed(w.fine_spot, 12 * row + 11)
    out.short = Changed(w.short, 12 * row + 11)
    return out


# --------------------------------------------------------------------------------- the columns
def test_the_columns_are_those_of_the_plan(table):
    got = pd.Series(table.groups).value_counts().to_dict()
    assert got == {"returns": 11, "volatility": 5, "trading": 6, "balance": 9, "place": 6,
                   "positioning": 8, "market": 6, "coin": 7, "marks": 3}
    assert len(set(table.names)) == 61 and np.isfinite(table.x).all()
    assert np.abs(table.x).max() <= 1
    for name in ("imb_quarter_24h", "node_above", "ratio_top"):
        assert table.x[:, table.names.index(name)].std() > 0.2, name


def test_ranks_run_from_minus_one_to_one_and_equal_values_are_alike():
    x = np.array([[3.0, 1.0, 1.0, np.nan, 9.0], [1.0, 2.0, 3.0, 4.0, 5.0]])
    use = np.array([[1, 1, 1, 1, 1], [1, 1, 1, 0, 0]], dtype=bool)
    r = features.ranks(x, use)
    np.testing.assert_allclose(r[0], [1 / 3, -2 / 3, -2 / 3, np.nan, 1], atol=1e-6)
    np.testing.assert_allclose(r[1], [-1, 0, 1, np.nan, np.nan])


def test_rolling_tables_by_hand():
    rng = np.random.default_rng(1)
    x = rng.normal(size=(60, 3))
    rows = np.array([5, 23, 59])
    for n in (4, 7, 24):
        hi, s = features.rolled(x, n, True), features.Sums(x).at(rows, n)
        for k, r in enumerate(rows):
            part = x[max(r + 1 - n, 0): r + 1]
            np.testing.assert_allclose(hi[r], part.max(axis=0))
            if r + 1 >= n:
                np.testing.assert_allclose(s[k], part.sum(axis=0))
            else:
                assert np.isnan(s[k]).all()


def test_the_fill_is_the_open_an_hour_after_the_decision(grid):
    b = grid.b
    t, i = np.argwhere(grid.use & b.traded[grid.rows + 2] & np.isfinite(grid.f[24]))[500]
    r = grid.rows[t]
    assert b.times[r].hour % 4 == 0 and b.traded[r + 26, i]
    assert grid.f[24][t, i] == pytest.approx(b.open[r + 26, i] / b.open[r + 2, i] - 1, abs=1e-6)


def test_bitcoin_has_no_volume_in_its_zero_fee_months(grid, table, monkeypatch):
    monkeypatch.setitem(BASE, "bitcoin_volume_inflated", ["2021-06-01", "2021-07-31"])
    got = features.build(grid)
    btc = grid.b.col(grid.w.code(BASE["bitcoin"]))
    t = grid.times[got.m]
    mine = (got.i == btc) & (t >= pd.Timestamp("2021-06-01")) & (t < pd.Timestamp("2021-08-01"))
    k = [got.names.index(n) for n in ("size", "imb_24h", "imb_perp_minus_spot")]
    assert mine.sum() > 300 and (got.x[mine][:, k] == 0).all()
    assert (table.x[mine][:, k[0]] != 0).all()
    j = got.names.index("ret_24h")
    np.testing.assert_array_equal(got.x[:, j], table.x[:, j])


def test_a_silent_coin_delays_what_is_known(world):
    b = copy.copy(world.spot)
    b._cache, b.trades = {}, world.spot.trades.copy()
    rows, use = np.array([2403, 2407]), np.ones((2, b.n), dtype=bool)
    f = np.ones((2, b.n))
    b.trades[:] = 1
    np.testing.assert_array_equal(features.known_rows(b, rows, use, f, 24), rows + 26)
    b._cache = {}
    b.trades[2420:2500, 3] = 0
    np.testing.assert_array_equal(features.known_rows(b, rows, use, f, 24), [2500, 2500])
    b._cache = {}
    b.trades[2420:, 3] = 0
    np.testing.assert_array_equal(features.known_rows(b, rows, use, f, 24), rows + 26 + 120)


def test_the_perpetual_of_a_thousand_coins_has_no_premium_of_a_thousand():
    got = features.premium(np.array([2.0, 0.01]), np.array([2.02, 10.05]))
    np.testing.assert_allclose(got, np.log([1.01, 1.005]), atol=1e-6)


# -------------------------------------------------------------------------------- look-ahead
def test_no_column_and_no_raw_bar_uses_a_later_value(world, grid, table):
    row = int(grid.rows[900])
    other = features.make_grid(changed_after(world, row))
    late = features.build(other)
    a, b = grid.rows[table.m] <= row, other.rows[late.m] <= row
    np.testing.assert_array_equal(table.m[a], late.m[b])
    np.testing.assert_array_equal(table.i[a], late.i[b])
    for k, name in enumerate(table.names):
        np.testing.assert_array_equal(table.x[a, k], late.x[b, k], err_msg=name)
    assert not np.array_equal(table.x[~a][:1000], late.x[~b][:1000])
    device = models.pick_device("cpu")
    x, y = models.Tape(grid, table, device), models.Tape(other, late, device)
    pick = np.flatnonzero(a)[-3000:]
    for p, q in zip(x.windows(models.torch.from_numpy(pick)),
                    y.windows(models.torch.from_numpy(np.flatnonzero(b)[-3000:])), strict=True):
        assert models.torch.equal(p, q) and p.abs().sum() > 0


def test_the_raw_bars_end_at_the_decision(grid, table):
    tape = models.Tape(grid, table, models.pick_device("cpu"))
    k = 40000
    r, i = grid.rows[table.m[k]], table.i[k]
    hours, days = (x[0].numpy() for x in tape.windows(models.torch.tensor([k])))
    level, vol = np.log(grid.b.level[:, i].astype(float)), grid.vol[table.m[k], i]
    n = models.M["M2"]["hours"]
    assert hours.shape == (9, n) and days.shape == (9, models.M["M2"]["days"])
    assert hours[3, -1] == 0
    assert hours[3, 0] == pytest.approx((level[r + 1 - n] - level[r]) / vol, abs=1e-3)
    share = grid.b.buy[r, i] / grid.b.quote[r, i]
    assert hours[5, -1] == pytest.approx(4 * (share - 0.5), abs=1e-4)
    d = grid.day[table.m[k]]
    move = level[24 * d - 1] - level[24 * d + 23]
    assert days[3, -2] == pytest.approx(move / vol / 5, abs=1e-3)


ALL = ("M0", "M1", "M2", "MF")


def forecasts(w, **more):
    g = features.make_grid(w)
    t = features.build(g)
    f = walk.Walk(g, t, walk.Shelf(None, ""), which=ALL, seeds=1, device="cpu", talk=False,
                  importance=False, **more).run()
    return g, t, f


@pytest.fixture(scope="module")
def first(world):
    return forecasts(world)


def up_to(run, row: int) -> tuple:
    g, t, f = run
    keep = g.rows[t.m] <= row
    return {(s, m): z[keep] for s, own in f.z.items() for m, z in own.items()}, keep


@pytest.mark.parametrize("day, refits", [("2021-10-01", ("quarterly", "monthly")),
                                         ("2022-01-01", ("yearly", "quarterly", "monthly")),
                                         ("2021-11-17", ())])
def test_no_forecast_of_any_model_and_schedule_uses_a_later_value(world, first, day, refits):
    """The change comes right after the first decision of a refit, where a fit that sees too much
    would show, or inside a month. Everything decided up to then must stay as it is."""
    row = int(np.searchsorted(world.spot.times, pd.Timestamp(day)))
    assert row in first[0].rows
    a, keep = up_to(first, row)
    second = forecasts(another_future(world, row))
    b, _ = up_to(second, row)
    assert len(a) == 3 * 3 + 1                                 # MF once a year only
    for key, x in a.items():
        np.testing.assert_array_equal(x, b[key], err_msg=str(key))
        assert np.isfinite(x[-1]).all()
        later = first[2].z[key[0]][key[1]][~keep]
        other = second[2].z[key[0]][key[1]][second[0].rows[second[1].m] > row]
        assert len(other) > 1000 and not np.array_equal(later[-500:], other[-500:])
    assert all(row in {int(first[0].rows[p[0]]) for p in walk.periods(
        first[0], settings.CONFIG["walk"]["schedules"][s])} for s in refits)


def test_a_fit_without_the_gap_fails_the_same_test(world, monkeypatch):
    monkeypatch.setattr(walk.Window, "seen", lambda self, first: self.has & (
        self.row < first)[:, None])
    row = int(np.searchsorted(world.spot.times, pd.Timestamp("2021-10-01")))
    a, b = (up_to(forecasts(w, schedules=("quarterly", "monthly")), row)[0]
            for w in (world, another_future(world, row)))
    for schedule in ("quarterly", "monthly"):
        for model in ("M0", "M1", "M2"):
            assert not np.array_equal(a[schedule, model], b[schedule, model], equal_nan=True)


def test_the_gap_covers_the_holding_time(grid, table):
    w = walk.Window(grid, table)
    for start, _ in walk.periods(grid, 1):
        first = int(grid.rows[start])
        seen = w.seen(first)
        for c, h in enumerate(settings.HOURS):
            last = w.row[seen[:, c]].max()
            assert last + 2 + h + 24 <= first          # a coin that ended delays it by five days
            assert last + 2 + h + 24 > first - 24 - features.OVER
        early, late, cut = w.split(first)
        assert (w.known[early] + 24 <= cut).all() if early.any() else True
        assert w.row[late.any(axis=1)].min() >= cut and not (early & late).any()


def test_the_schedules_have_the_plans_fits(first):
    log = pd.DataFrame(first[2].log)
    count = log.groupby(["schedule", "model"]).size()
    assert count["yearly", "M2 seed 1"] == 2 and count["quarterly", "M2 seed 1"] == 1
    assert count["monthly", "M2 seed 1"] == 4                  # the first month is January's fit
    assert ("monthly", "MF seed 1") not in count
    z = first[2].z
    rows = first[1].m < walk.periods(first[0], 1)[0][1]
    np.testing.assert_array_equal(z["monthly"]["M2"][rows], z["yearly"]["M2"][rows])


# ----------------------------------------------------------------------------------- the shelf
def test_a_stopped_walk_goes_on_from_its_shelf(grid, table, first, tmp_path, monkeypatch):
    def go(stop=None):
        shelf = walk.Shelf(tmp_path, "x")
        w = walk.Walk(grid, table, shelf, which=("M0", "M2"), seeds=1, device="cpu", talk=False,
                      importance=False)
        if stop:
            make = models.fit_net
            left = [stop]

            def broken(*a, **k):
                left[0] -= 1
                if left[0] < 0:
                    raise KeyboardInterrupt
                return make(*a, **k)
            monkeypatch.setattr(models, "fit_net", broken)
            with pytest.raises(KeyboardInterrupt):
                w.run()
            monkeypatch.setattr(models, "fit_net", make)
            return shelf, None
        return shelf, w.run()

    def third_of(shelf):
        return len(list(shelf.folder.glob("*.pt")))
    half, _ = go(stop=2)
    again, f = go()
    assert half.made > 0 and again.made > 0 and half.made + again.made == third_of(again)
    third, f3 = go()
    assert third.made == 0
    for s in f.z:
        np.testing.assert_array_equal(f.z[s]["M2"], first[2].z[s]["M2"])
        np.testing.assert_array_equal(f3.z[s]["M2"], first[2].z[s]["M2"])


def test_codes_follow_the_settings_and_not_the_rulings():
    a, fit = settings.code_state(), settings.fit_state()
    c = settings.CONFIG
    keep = copy.deepcopy(c)
    try:
        c["open_points"]["N2_dense"]["ruling"] = "ok"
        assert settings.code_state() == a
        c["search"]["most"] = 21
        assert settings.code_state() != a and settings.fit_state() == fit
        c["update"]["rate"] = 0.4
        assert settings.fit_state() != fit
    finally:
        c.clear()
        c.update(keep)
        for m, name in ((walk, "W"), (library, "S"), (search, "S"), (pipeline, "S"),
                        (models, "M"), (evaluate, "B")):
            key = {"W": "walk", "S": "search", "M": "models", "B": "books"}[name]
            c[key] = _same(getattr(m, name), keep[key])


def _same(live: dict, values: dict) -> dict:
    live.clear()
    live.update(values)
    return live


# ------------------------------------------------------------------------------------ the search
def test_the_search_cannot_see_the_judging_years(world, grid):
    end = pd.Timestamp(settings.CONFIG["search"]["end"])
    row = int(np.searchsorted(world.spot.times, end + pd.Timedelta(days=1)))
    a = pipeline.screen(world, 100)
    b = pipeline.screen(changed_after(world, row), 100)
    pd.testing.assert_frame_equal(a, b)
    assert len(a) == 160 and a["feature"].nunique() == 80
    with pytest.raises(ValueError, match="goes on after"):
        search.screen(grid, {}, 10)
    cut = library.until(world, end)
    assert cut.spot.times[-1] == end + pd.Timedelta(days=1)
    with pytest.raises(ValueError, match="after the end"):
        cut.fine_spot.load(len(cut.fine_spot.times) - 10, len(cut.fine_spot.times) + 1)


@pytest.fixture(scope="module")
def shelf_of_features(grid):
    return library.build(grid)


def test_no_feature_of_the_library_uses_a_later_value(world, grid, shelf_of_features):
    row = int(grid.rows[grid.moments(24)[150]])
    other = features.make_grid(changed_after(world, row))
    late = library.build(other)
    k = grid.rows[grid.moments(24)] <= row
    j = other.rows[other.moments(24)] <= row
    for name, x in shelf_of_features.items():
        np.testing.assert_array_equal(x[k], late[name][j], err_msg=name)
        assert np.isfinite(x[k]).any(), name


def test_the_library_by_hand(world, grid, shelf_of_features):
    f, b = shelf_of_features, world.spot
    t = 100
    r = grid.rows[grid.moments(24)[t]]
    i = np.flatnonzero(grid.use[grid.moments(24)[t]] & b.traded[r - 200: r + 1].all(axis=0))[3]
    s = slice(r - 167, r + 1)
    close, q, buy = b.close[s, i].astype(float), b.quote[s, i].astype(float), b.buy[s, i]
    ret = np.diff(np.log(b.close[r - 168: r + 1, i].astype(float)))
    assert f["ret_168h"][t, i] == pytest.approx(close[-1] / b.close[r - 168, i] - 1, abs=1e-5)
    assert f["rising_168h"][t, i] == pytest.approx((ret > 0).mean(), abs=1e-6)
    assert f["largest_bar_168h"][t, i] == pytest.approx(np.abs(ret).max() / np.abs(ret).sum(),
                                                        rel=1e-4)
    assert f["imb_168h"][t, i] == pytest.approx(2 * buy.sum() / q.sum() - 1, abs=1e-5)
    net = 2 * buy - q
    slope = np.polyfit(net, ret, 1)[0] * q.sum()
    assert f["response_168h"][t, i] == pytest.approx(slope, rel=1e-3)
    fell = ret < 0
    assert f["absorption_168h"][t, i] == pytest.approx(net[fell].sum() / q[fell].sum(), abs=1e-5)
    fine = world.fine_spot.load(12 * (r + 1) - 48, 12 * (r + 1))
    share = fine["buy"][:, i].sum() / fine["quote"][:, i].sum()
    assert f["imb_4h"][t, i] == pytest.approx(2 * share - 1, abs=1e-5)


def test_top_volume_by_hand():
    high = np.array([[10.0], [5.0], [10.0]])
    low = np.array([[9.0], [0.0], [6.0]])
    got = library._top_volume(high, low, np.array([[1.0], [2.0], [4.0]]))
    assert got[0] == pytest.approx((1 + 0 + 4 * 0.5) / 7)


def test_at_most_twenty_finds_and_44_judged_tests(monkeypatch, world):
    cut = library.until(world, settings.CONFIG["search"]["end"])
    g = features.make_grid(cut, end=settings.CONFIG["search"]["end"])
    k = iter(range(200))
    monkeypatch.setattr(search, "reading", lambda *a: None)
    monkeypatch.setattr(evaluate, "read", lambda *a, **b: {"p": 1e-6 * next(k), "direction": 1,
                                                           "estimate": 0.1})
    t = search.screen(g, {f"f{j}": np.zeros((len(g.moments(24)), g.use.shape[1]))
                          for j in range(80)}, 10)
    assert len(t) == 160 and t["found"].sum() == 20
    assert t.loc[t["found"], "p"].max() < t.loc[~t["found"], "p"].min()
    judged = t[t["found"]].assign(name="x", kind="feature")
    assert len(search.confirm(judged, None)) == 44
    assert not search.confirm(judged[:0], None)["confirmed"].any()


# ------------------------------------------------------------------------------------- readings
def test_neutral_takes_out_volatility_and_beta(grid):
    k = grid.moments(24)[60:160]
    use = grid.use[k]
    takes = evaluate.usual_takes(grid, k, use)
    calm = evaluate.neutral(-grid.vol[k] + 0.3 * grid.beta[k] * grid.vol[k], use, takes)
    for x in takes:
        dot = np.nansum(np.nan_to_num(calm) * np.nan_to_num(x), axis=1)
        assert np.abs(dot).max() < 1e-3
    flat = evaluate.neutral(np.zeros(use.shape), use, takes)
    s = evaluate.spread(grid, k, flat, np.where(use, np.arange(use.shape[1]) * 1.0, np.nan))
    assert abs(np.nanmean(s.x)) < 6                 # a constant forecast does not order by column


def test_equal_forecasts_are_not_ordered_by_column():
    use = np.ones((400, 100), dtype=bool)
    fifth = rd.tiles(evaluate.ordered(np.zeros(use.shape), use), use)
    place = np.arange(100)[None, :]
    top = np.where(fifth == 4, place, np.nan)
    assert abs(np.nanmean(top) - 49.5) < 1.5


def test_a_coin_stays_while_it_is_in_the_best_two_fifths():
    use = np.ones((4, 25), dtype=bool)
    z = np.tile(np.arange(25.0), (4, 1))
    z[1, 24], z[2, 24] = 16.5, 3.5                   # 17th of 25: second fifth; then out
    use[3, 23] = False
    day = np.arange(4)
    held = evaluate.held_coins(z, use, 1, day)
    assert held[0].sum() == 5 and held[1, 24] and not held[2, 24]
    assert not held[3, 23]
    assert evaluate.held_coins(z, use, 1, day, band=False)[1].sum() == 5
    two = evaluate.held_coins(z, use, 2, day)
    np.testing.assert_array_equal(two[2], evaluate.held_coins(z[[0, 2]], use[[0, 2]], 1,
                                                              day[:2])[1])


def test_the_book_by_hand(grid):
    k = grid.moments(24)[80:110]
    rng = np.random.default_rng(3)
    held = grid.use[k] & (rng.random((len(k), grid.use.shape[1])) < 0.2)
    b = evaluate.book(grid, 24, k, held)
    w, before, want = held / held.sum(axis=1, keepdims=True), None, []
    for t in range(len(k)):
        f = np.nan_to_num(grid.f[24][k[t]])
        trade = np.abs(w[t] - (0 if before is None else before))
        paid = (trade * (0.001 + grid.hs[k[t]])).sum()
        want.append(np.nanmean(grid.e1[24][k[t]][held[t]]) - paid)
        before = w[t] * (1 + f) / (1 + w[t] @ f)
    np.testing.assert_allclose(b.readings["e1"].x, want, atol=1e-6)
    assert (b.gross["e1"].x > b.readings["e1"].x).all()


def test_the_book_and_its_daily_path_agree(world, grid):
    """The path of the sister's walker, on the same coins, over the same days."""
    k = grid.moments(24)
    k = k[grid.times[k] >= pd.Timestamp(YEARS[1])][:-3]
    z = np.random.default_rng(4).random((len(k), grid.use.shape[1]))
    held = evaluate.held_coins(z, grid.use[k], 1, grid.day[k])
    shop = describe.Shop(world, draws=50)
    path = shop.path(grid, 24, k, held)
    b = evaluate.book(grid, 24, k, held)
    assert (path.net() - path.compare).mean() == pytest.approx(np.nanmean(b.readings["e1"].x),
                                                               abs=2e-4)
    assert path.turnover[1:-1].mean() == pytest.approx(b.traded[1:].mean(), rel=0.05)
    got = shop.judge(24, path)
    assert got["round_trips_a_year"] > 24 and not got["owners_measure"]
    entered = (held & ~np.vstack([np.zeros((1, held.shape[1]), bool), held[:-1]])).sum()
    assert path.entries - held[-1].sum() <= path.round_trips <= path.entries <= entered


def test_a_reading_has_the_larger_p_and_a_margin_raises_it(grid):
    k = grid.moments(4)
    k = k[k > 200]
    rng = np.random.default_rng(5)
    x = 0.0006 + rng.normal(0, 0.01, len(k))
    s = evaluate.Series(k, x, np.tile(x[:, None], 3))
    a = evaluate.read(grid, s, "week", 500)
    b = evaluate.read(grid, s, "week", 500, margin=0.0004)
    assert a["p"] < b["p"] and a["estimate"] == pytest.approx(b["estimate"])
    assert a["low"] < a["estimate"] < a["high"]
    assert evaluate.steady(a | {"same_volatility": 0.001})
    assert not evaluate.steady(a | {"same_volatility": -0.001}) and not evaluate.steady(a)
    settings.CONFIG["newey_west_freedom"] = "units"
    try:
        assert evaluate.read(grid, s, "week", 500)["p"] <= a["p"]
    finally:
        settings.CONFIG["newey_west_freedom"] = "blocks"
    down = evaluate.read(grid, evaluate.Series(k, -x, -s.by_class), "week", 500)
    both = evaluate.read(grid, evaluate.Series(k, -x, -s.by_class), "week", 500, sided=0)
    assert down["p"] > 0.9 and both["direction"] == -1
    assert both["p"] == pytest.approx(min(1, 2 * a["p"]), abs=0.02)
    kept = evaluate.read(grid, evaluate.Series(k, -x, -s.by_class), "week", 500, 0, 0.0004)
    assert kept["direction"] == -1 and kept["estimate"] == pytest.approx(both["estimate"])
    assert kept["p"] == pytest.approx(min(1, 2 * b["p"]), abs=0.02)


# ------------------------------------------------------------------------------------- the family
def tables_of(first, schedule):
    g, t, f = first
    return evaluate.with_mix({m: pipeline.wide(g, t, z) for m, z in f.z[schedule].items()
                              if m != "MF"})


def test_the_family_has_the_35_tests_of_the_plan(first):
    g = first[0]
    by = {s: evaluate.Judge(g, tables_of(first, s)) for s in ("yearly", "quarterly", "monthly")}
    t = evaluate.family(g, by, 50)
    assert t.groupby("test").size().to_dict() == {"spread": 12, "book": 12, "beats ridge": 9,
                                                  "refit": 2}
    assert t["name"].is_unique and len(t) == 35 and t["p"].between(0, 1).all()
    some = evaluate.family(g, {"yearly": evaluate.Judge(g, {
        "M0": tables_of(first, "yearly")["M0"]})}, 50)
    assert len(some) == 35 and (some.loc[some["model"] != "M0", "p"] == 1).all()
    one = by["monthly"].book("M2", 24).readings["e1"].x - by["monthly"].book(
        "M0", 24).readings["e1"].x
    row = t.set_index("name").loc["beats ridge M2 24h"]
    assert np.sign(row["plain_mean"]) == np.sign(np.nanmean(one)) or abs(np.nanmean(one)) < 1e-4
    margin = {"spread M2 24h": 0.01}
    assert evaluate.family(g, by, 50, margin).set_index("name").loc["spread M2 24h", "p"] >= \
        t.set_index("name").loc["spread M2 24h", "p"]


def test_the_mix_is_the_mean_of_three_ranks(first):
    z = tables_of(first, "yearly")
    k = np.flatnonzero(np.isfinite(z["M0"][:, :, 1]).any(axis=1))[7]
    ok = np.isfinite(z["M0"][k, :, 1])
    want = np.mean([features.ranks(z[m][[k], :, 1], ok[None])[0] for m in ("M0", "M1", "M2")], 0)
    np.testing.assert_allclose(z["M3"][k, ok, 1], want[ok], atol=1e-6)


def test_a_model_needs_all_its_tests(first):
    names = [f"{t} {m} {h}h" for h in settings.HOURS for m in settings.MODELS
             for t in ("spread", "book", "beats ridge") if (t, m) != ("beats ridge", "M0")]
    t = pd.DataFrame({"name": names, "in_set": True, "steady": True})
    adds = {(m, h): True for m in settings.MODELS for h in settings.HOURS}
    assert evaluate.models_that_pass(t, adds)["passes"].all()
    t.loc[t["name"] == "beats ridge M1 24h", "in_set"] = False
    t.loc[t["name"] == "book M0 4h", "steady"] = False
    adds["M2", 168] = False
    p = evaluate.models_that_pass(t, adds)
    lost = {(r.model, r.horizon) for r in p.itertuples() if not r.passes}
    assert lost == {("M1", 24), ("M0", 4), ("M2", 168)}


def test_the_owners_measure_and_the_order():
    good = {"owner_return_rule": 0.5, "owner_return_hold": 0.4, "owner_largest_loss_rule": 0.3,
            "owner_largest_loss_hold": 0.5, "round_trips_a_year": 30, "longest_flat_days": 10}
    assert describe.owners_measure(good)["owners_measure"]
    for k, v in (("owner_return_rule", 0.39), ("owner_largest_loss_rule", 0.34),
                 ("round_trips_a_year", 23), ("longest_flat_days", 61)):
        assert not describe.owners_measure(good | {k: v})["owners_measure"], k
    assert pipeline.in_order(["M2 24h", "M0 24h", "M0 168h", "imb_24h 24h"]) == [
        "imb_24h 24h", "M0 168h", "M0 24h", "M2 24h"]


def test_what_a_model_leans_on_is_seen(first):
    g = first[0]
    z = np.repeat(np.where(g.use, g.vol, np.nan)[:, :, None], 3, axis=2)
    z[g.times < pd.Timestamp(YEARS[1])] = np.nan
    got = describe.uses(evaluate.Judge(g, {"M0": z})).set_index("horizon")
    assert (got["goes_with_volatility"] > 0.99).all()
    assert (got["goes_with_past_return"].abs() < 0.3).all()


# ------------------------------------------------------------------------------ made-up markets
def test_the_made_up_bars_hold_no_structure():
    """What a sequence model could use: the last bars' moves, gaps between close and open, wicks,
    volume and balance say nothing about the return from fill to fill."""
    got = []
    for seed in (31, 32, 33):
        w = made_up.world(seed, 60, coins=80, start="2021-01-01", end="2021-12-31")
        g = features.make_grid(w)
        b, r = g.b, g.rows
        with np.errstate(all="ignore"):
            lc, lo = np.log(b.close), np.log(b.open)
            x = {"last move": lc[r] - lo[r], "gap": lo[r] - np.log(b.close[r - 1]),
                 "wick": np.log(b.high[r]) + np.log(b.low[r]) - lc[r] - lo[r],
                 "turn": np.sign(lc[r] - lo[r]) * np.sign(lc[r - 1] - lo[r - 1]),
                 "volume": b.quote[r] / b.quote[r - 1], "bought": b.buy[r] / b.quote[r]}
        k = np.arange(300, len(r) - 50)
        for name, v in x.items():
            c = search.correlation(v[k], g.eb[4][k], g.use[k])
            got.append({"name": name, "t": np.nanmean(c) / np.nanstd(c) * np.sqrt(len(c))})
    t = pd.DataFrame(got).groupby("name")["t"].agg(["mean", "max", "min"])
    assert (t["mean"].abs() * np.sqrt(3) < 3.5).all(), t


def test_what_a_made_up_coin_earns_by_construction_is_its_beta(grid):
    f, beta = made_up.expected(grid, 24), grid.w.notes["maker"].beta
    ok = np.isfinite(grid.f[24])
    assert np.corrcoef(f[ok], np.broadcast_to(beta, f.shape)[ok])[0, 1] > 0.999
    assert np.nanmean(f[grid.use]) == pytest.approx(0.0016 * 1.05, rel=0.1)
    k = grid.moments(24)[60:]
    z = np.where(grid.use[k], grid.beta[k], np.nan)            # a taste for beta alone
    use, takes = grid.use[k], evaluate.usual_takes(grid, k, grid.use[k])
    raw = evaluate.spread(grid, k, z, f[k])
    flat = evaluate.spread(grid, k, evaluate.neutral(z, use, takes), rd.eb(f[k], use, grid.beta[k]))
    assert np.nanmean(raw.x) > 3e-4 and abs(np.nanmean(flat.x)) < 1e-4


def test_the_planted_meeting_is_seen_by_trees_and_not_by_ridge():
    w = made_up.world(41, 60, {"meet": 0.02}, coins=80, start="2020-10-01", end="2022-02-28")
    g = features.make_grid(w, "2020-12-01")
    t = features.build(g)
    y = t.y[24]
    a = np.flatnonzero(np.isfinite(y) & (g.times[t.m] < pd.Timestamp("2021-08-01")))
    b = np.flatnonzero(np.isfinite(y) & (g.times[t.m] >= pd.Timestamp("2021-08-10")))
    trees = models.fit_trees(t.x[a], y[a], {"leaves": 31, "rows_a_leaf": 200, "rounds": 100})
    ridge = models.fit_ridge(t.x[a], y[a], 0.1)
    skill = [np.corrcoef(f(t.x[b]), y[b])[0, 1] for f in (trees, ridge)]
    assert skill[0] > 0.08 and skill[0] > 2 * abs(skill[1]), skill


def test_a_planted_zigzag_pays_the_coins_that_have_it():
    plain, bent = (made_up.world(42, 60, e, coins=60, start="2021-01-01", end="2021-06-30")
                   for e in ({}, {"shape": 0.01}))
    a, b = (w.spot.level[-1] / w.spot.level[2000] for w in (plain, bent))
    assert np.nanmedian(np.log(b) - np.log(a)) > 0.1
    with pytest.raises(ValueError, match="hourly"):
        made_up.world(1, 5, {"shape": 0.01}, coins=60)


# -------------------------------------------------------------------------------- the noise check
def job(kind, seed, estimate, p, **more):
    row = {"name": "book M2 24h", "test": "book", "model": "M2", "horizon": 24, "p": p,
           "estimate": estimate, "in_set": p < 0.001, "enough": True}
    look = {"feature": "ret_24h", "horizon": 24, "p": 0.5, "estimate": 0.0, "enough": True}
    judged = {"name": "cluster 0 24h", "kind": "cluster", "p": 0.5, "estimate": 0.001 * (
        seed % 2 - 0.5), "confirmed": False}
    return {"kind": kind, "name": "none", "seed": seed, "seconds": 60.0, "tests": [row],
            "screen": [look], "judged": [judged], "beside": [], **more}


def test_the_noise_check_fails_on_a_bias_and_names_the_margin():
    rng = np.random.default_rng(1)

    def panels(kind, mean, first=0):
        return [job(kind, first + k, x, 0.5) for k, x in enumerate(rng.normal(mean, 1e-3, 10))]
    clean, fair = panels("cheap", 0), panels("networks", 0, 100)
    assert calibrate.summary(clean + fair)["passed"]
    assert calibrate.summary(clean + panels("networks", -9e-3, 100))["passed"]   # the bad side
    bent = clean + panels("networks", 5e-3, 100)
    got = calibrate.summary(bent)
    assert not got["passed"] and got["reasons"] == ["networks: book M2 24h"]
    r = next(x for x in got["lean"]["table"] if x["fails"])
    assert r["limit"] == pytest.approx(student.ppf(1 - 0.05 / 2 / 3, 9))
    assert r["margin_by_the_rule"] == pytest.approx(r["mean"] + 2 * r["error"], rel=0.1)
    assert calibrate.summary(panels("cheap", 5e-3) + fair)["reasons"] == [
        "ridge and trees: book M2 24h"]
    settings.CONFIG["margins"]["book M2 24h"] = r["margin_by_the_rule"]
    try:
        assert calibrate.summary(bent)["passed"]
    finally:
        settings.CONFIG["margins"].clear()
    many = [job("cheap", k, x["tests"][0]["estimate"], 0.01 if k < 5 else 0.5)
            for k, x in enumerate(clean)] + fair
    assert "small p-values" in calibrate.summary(many)["reasons"][0]


def test_the_noise_check_fails_if_m2_finds_a_spread_in_too_many_panels():
    clean = [job("cheap", k, (-1) ** k * 1e-3, 0.5) for k in range(10)]
    for hits, passed in ((2, True), (3, False)):
        nets = [job("networks", 100 + k, (-1) ** k * 1e-3, 0.01 if k < hits else 0.5)
                for k in range(10)]
        for j in nets:
            j["tests"][0] |= {"name": "spread M2 24h", "test": "spread"}
        assert calibrate.summary(clean + nets)["passed"] is passed


def test_the_noise_check_has_the_plans_panels():
    c = settings.CONFIG["calibration"]
    todo = calibrate.jobs(c["cheap"], c["networks"], c["power"])
    count = pd.Series([j["name"] if j["kind"] == "power" else j["kind"] for j in todo])
    assert count.value_counts().to_dict() == {"cheap": 40, "networks": 10, "strength": 10,
                                              "meet": 3, "shape": 3}
    assert len({calibrate.job_name(j) for j in todo}) == 66
    assert c["network_schedules"][-1] == settings.CONFIG["walk"]["headline"]
    assert c["power_networks"] == ["meet", "shape"]


# -------------------------------------------------------------------------------------- refusals
def test_the_run_refuses_without_a_frozen_plan(monkeypatch):
    def opened(*a, **k):
        raise AssertionError("data was opened")
    monkeypatch.setattr(run_models.tables, "load", opened)
    from bench import prereg

    with pytest.raises(prereg.PreregError):
        run_models.main(["--stage", "run"])


def test_the_run_refuses_step_by_step(monkeypatch, tmp_path):
    from bench import prereg

    monkeypatch.setattr(prereg, "require_frozen", lambda i: (None, None))
    monkeypatch.setattr(run_models, "private", lambda: tmp_path)
    monkeypatch.setattr(run_models, "results", lambda name="crypto_models": tmp_path / name)
    points = {"N1": {"ruling": "", "now": "x"}}
    monkeypatch.setitem(settings.CONFIG, "open_points", points)
    with pytest.raises(SystemExit, match="not ruled"):
        run_models.ready()
    points["N1"]["ruling"] = "ok"
    with pytest.raises(SystemExit, match="crypto_map has no result"):
        run_models.ready()
    (tmp_path / "crypto_map").mkdir()
    (tmp_path / "crypto_map" / "result.json").write_text("{}")
    with pytest.raises(SystemExit, match="calibrate first"):
        run_models.ready()
    path = tmp_path / "calibration" / "calibration.json"
    path.parent.mkdir()
    for noise, word in (({"code_state": "x"}, "other code"),
                        ({"code_state": settings.code_state()}, "plan's size"),
                        ({"code_state": settings.code_state(), "full": True, "passed": False,
                          "reasons": ["r"]}, "failed")):
        path.write_text(json.dumps(noise))
        with pytest.raises(SystemExit, match=word):
            run_models.ready()
    path.write_text(json.dumps({"code_state": settings.code_state(), "full": True, "passed": True}))
    monkeypatch.setitem(BASE, "data_version", "")
    with pytest.raises(SystemExit, match="data_version"):
        run_models.ready()
    monkeypatch.setitem(BASE, "data_version", "crypto_archive@1")
    monkeypatch.setattr(run_models.tables, "version", lambda: "crypto_archive@2")
    with pytest.raises(SystemExit, match="not those"):
        run_models.ready()
    monkeypatch.setattr(run_models.tables, "version", lambda: "crypto_archive@1")
    assert run_models.ready()[1]["passed"]
    (tmp_path / "crypto_models").mkdir()
    (tmp_path / "crypto_models" / "result.json").write_text("{}")
    with pytest.raises(SystemExit, match="holds a result"):
        run_models.ready()


def test_the_locked_period_is_refused_at_the_door():
    for stage in ("run", "coverage", "calibrate"):
        with pytest.raises(LockedDates):
            run_models.main(["--stage", stage, "--end", "2025-06-30"])


def test_every_daily_book_goes_through_the_bench():
    from bench.panel import synthetic_panel
    from tests_crypto_map.books import Path as Daily

    days = pd.date_range("2021-01-01", "2021-12-31")
    p = Daily(days, *(np.full(len(days), x) for x in (0.001, 0.2, 1e-5, 0.0, 1.0)), 5)
    panel = synthetic_panel(pd.DataFrame({"SYN": 1.0}, index=days),
                            rf=pd.Series(0.0001, index=days), ppy=365)
    assert run_models.book_rows(panel, {"M0 24h": p}, "t", None, register=False) == 1


def test_small_settings_go_back():
    before = copy.deepcopy(settings.CONFIG)
    with run_models.small(start="2020-06-01"):
        assert settings.CONFIG["walk"]["start"] == "2020-06-01"
    assert settings.CONFIG == before and wd.CONFIG is BASE
