"""Tests of crypto_map on made-up data only: the plan's counts, look-ahead of every pick, planted
effects that must be found, books by hand and against the bench engine, and the refusals."""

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

from crypto_base import fake, stats  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from crypto_base.settings import CONFIG as BASE  # noqa: E402
from crypto_base.settings import LockedDates  # noqa: E402
from crypto_base.test_crypto_base import later_changed  # noqa: E402

from tests_crypto_map import (  # noqa: E402
    books,
    calibrate,
    geometry,
    middle_long,
    pairs,
    run_map,
    settings,
    short,
    trend,
    verdicts,
)
from tests_crypto_map import measure as ms  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    """No test may reach the bench's registry."""
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    monkeypatch.setattr(engine, "record_run", never)
    monkeypatch.setattr(registry, "record_run", never)
    monkeypatch.setattr(registry, "record_many", never)


@pytest.fixture(scope="module")
def world():
    return fake.world(6, coins=130, start="2020-07-01", end="2021-12-31")


@pytest.fixture(scope="module")
def short_world():
    return fake.world(6, 5, coins=130, start="2020-11-01", end="2021-03-31")


# ------------------------------------------------------------------------------- the counts
def test_the_tests_are_those_of_the_plan():
    cells = settings.price_cells()
    count = pd.crosstab([c.level for c in cells], [c.letter for c in cells])
    want = {"short": {"T": 9, "D": 0, "B": 16, "K": 12, "P": 0},
            "middle": {"T": 6, "D": 0, "B": 36, "K": 12, "P": 8},
            "long": {"T": 25, "D": 3, "B": 13, "K": 14, "P": 0}}
    for level, row in want.items():
        assert count.loc[level].to_dict() == row
    assert len(cells) == 154
    assert len(settings.risk_cells()) == 12 and len(settings.geometry_cells()) == 5
    every = settings.all_cells()
    assert len(every) == len({c.name for c in every}) == 166     # with a verdict
    assert not {c.name for c in settings.geometry_cells()} & {c.name for c in every}
    assert [c.name for c in every if c.beside] == ["B7_S_n4h_H4h"]


def test_the_counts_by_family():
    cells = settings.price_cells()
    got = pd.Series([c.family for c in cells]).value_counts().to_dict()
    assert got == {"T1": 5, "T2": 18, "T3": 8, "T4": 9, "D": 3, "B1": 18, "B2": 8, "B3": 8,
                   "B3L": 2, "B4": 17, "B5": 6, "B6": 3, "B7": 3, "K1": 5, "K1b": 3, "K2": 6,
                   "K3": 6, "K4": 7, "K5": 6, "K6": 5, "P1": 4, "P2": 2, "P3": 2}


def test_every_test_gets_a_row_and_is_counted(world):
    t = verdicts.table({}, {}, settings.all_cells(), 100)
    assert len(t) == 166 and (t["p"] == 1).all() and not t["in_set"].any()


# -------------------------------------------------------------------------------- look-ahead
def picks_of(w, monkeypatch) -> dict:
    """What every cell of the middle and long level would hold, by signal row."""
    found = calibrate.scans(w, ("middle",))["middle"]
    cells = settings.price_cells()
    more = {"keep": True, "start": "2020-09-01"}
    got = middle_long.run(w, cells, found, **more) | pairs.run(w, cells, runs=2, **more)
    out = {}
    for name, r in got.items():
        for side, (b, rows, mask) in r.held.items():
            out[name, side] = (b.b.minutes, rows, mask)
    d, u = w.days_of(w.spot), wd.universe(w)["spot"]
    days = np.arange(len(d.times))
    for n in (7, 112):
        out[f"T1_{n}", 1] = (1440, days, trend.trend_weights(d, u, n, np.ones(d.n, bool))[0])
    base = trend.make_base(w, "P1")
    for k, v in trend.exposures(w, base, trend.crowding(w)).items():
        out[f"R_{k}", 1] = (1440, days, v[:, None])
    for way, (rows, cols) in found.broken.items():
        out[f"node_{way}", 1] = (60, rows, cols[:, None])
    rows, cols, _, side = found.attract[24]
    out["attract", 1] = (60, rows, np.column_stack([cols, side]))
    return out


def test_no_pick_of_the_middle_and_long_level_uses_a_later_value(world, monkeypatch):
    # whether a year has enough small coins is a property of the sample, fixed for whole years
    monkeypatch.setattr(middle_long.Bench, "small_years",
                        lambda self, view: np.ones(len(view.rows), bool))
    row = 24 * 330 + 23
    a, b = picks_of(world, monkeypatch), picks_of(later_changed(world, row), monkeypatch)
    assert a.keys() == b.keys() and len(a) > 150
    some = 0
    for key, (minutes, rows, mask) in a.items():
        last = row if minutes == 60 else row // 24
        x, y = mask[rows <= last], b[key][2][b[key][1] <= last]
        np.testing.assert_array_equal(x, y, err_msg=str(key))
        some += bool(np.asarray(x).any())
    assert some > 120                                            # most cells do hold something


class Changed:
    """A 5-minute source whose every value after a row is another one."""

    def __init__(self, src, row):
        self.src, self.row = src, row
        self.times, self.cols, self.names = src.times, src.cols, src.names

    @property
    def hs_day(self):
        x = self.src.hs_day.copy()
        x[(self.row + 1) // 288:] *= 7
        return x

    def load(self, first, stop):
        t = self.src.load(first, stop)
        late = np.arange(first, stop) > self.row
        for k, x in t.items():
            if k != "still":
                x = x.copy()
                x[late] = x[late][::-1] * 1.9
                t[k] = x
        return t


def test_no_pick_of_the_short_level_uses_a_later_value(short_world, monkeypatch):
    monkeypatch.setattr(short.Run, "_small_years",
                        lambda self: np.ones(len(self.u.eligible), bool))
    w, row = short_world, 288 * 110 + 143
    late = copy.copy(w)
    late.um = later_changed(w, (row + 1) // 12 - 1).um if w.spot is not None else _um(w, row)
    late.short, late.universe = Changed(w.short, row), {}
    cells = [c for c in settings.price_cells() if c.level == "short"]
    got = []
    for x in (w, late):
        found = calibrate.scans(x, ("short",))["short"]
        run = short.walk(x, cells, found, keep=True)[1]
        got.append((run, found))
    a, b = got[0][0], got[1][0]
    seen = 0
    for c in cells:
        for p, q in zip(a.picks[c.name], b.picks[c.name], strict=False):
            k, j = p[0] <= row, q[0] <= row
            for x, y in zip(p, q, strict=True):
                np.testing.assert_array_equal(np.asarray(x)[k], np.asarray(y)[j], err_msg=c.name)
            seen += k.sum()
    assert seen > 10000
    for name in ("K1_S_H1h",):
        x, y = (np.concatenate(r.series[name]) for r in (a, b))
        k = x[:, 0] <= row
        np.testing.assert_array_equal(x[k][:, 4:6], y[k][:, 4:6])          # the states


def _um(w, row):
    one = copy.copy(w)
    one.spot = w.um                                             # later_changed walks both markets
    return later_changed(one, (row + 1) // 12 - 1).um


# ------------------------------------------------------------------------------- standstills
LOST = (24 * 180 + 3, 24 * 200 + 7, 24 * 245 + 23, 24 * 330 + 15)


def with_standstills(w, rows=LOST):
    """The same market with a standstill of an hour at each row; a decision falls on each."""
    out = copy.copy(w)
    for name in ("spot", "um"):
        b = copy.copy(getattr(w, name))
        b._cache, b.outage = {}, b.outage.copy()
        b.outage[list(rows)] = True
        setattr(out, name, b)
    out.universe = {}
    return out


def test_pairs_survive_a_standstill_and_stay_on_their_hours(world):
    """Decisions lost to a standstill leave holes: twins must be read on the 4-hour closes of the
    decisions that are left, not one row beside them."""
    a, b = (middle_long.Bench(w, "spot", "middle", start="2020-10-01")
            for w in (world, with_standstills(world)))
    assert len(b.rows) == len(a.rows) - 4
    x, y = (pairs.Spreads(k).pairs(False)["events"] for k in (a, b))
    at = [{(int(k.rows[r]), i, j) for r, i, j, *_ in e.tolist()} for k, e in ((a, x), (b, y))]
    assert len(at[0]) > 100
    # but for events on a lost row, and the silence they would have started, nothing moves
    assert len(at[0] ^ at[1]) < 0.05 * len(at[0])


def test_every_cell_and_book_survives_standstills(world):
    w = with_standstills(world)
    cells = settings.price_cells()
    found = calibrate.scans(w, ("middle",))["middle"]
    got = middle_long.run(w, cells, found, keep=True) | pairs.run(w, cells, runs=2, keep=True)
    assert len(got) > 100
    for name in ("T2_M_n24h_H24h", "B3_M_selling_H24h", "P1_M_behind_H24h", "T2_L_n7d_H7d"):
        b, rows, mask = got[name].held[1]
        p = books.bench_path(b, rows, mask, got[name].cell.h, got[name].cell.family in books.EVENTS)
        assert np.isfinite(p.net()).all(), name


@pytest.mark.parametrize("lost", [1, 2])
def test_a_book_whose_first_decisions_lie_apart_keeps_its_step(world, lost):
    b = middle_long.Bench(world, "spot", "middle", start="2021-01-01")
    picks = b.v.use & (np.arange(b.b.n) % 7 == 0)
    whole = picks.copy()
    whole[lost] = False
    a = books.bench_path(b, b.rows, whole, 24, False)
    p = books.bench_path(b, np.delete(b.rows, lost), np.delete(picks, lost, axis=0), 24, False)
    np.testing.assert_allclose(a.gross, p.gross, atol=1e-12)
    np.testing.assert_allclose(a.turnover, p.turnover, atol=1e-12)


def test_a_coin_whose_depth_begins_during_the_day_is_dealt_too(short_world, monkeypatch):
    """The placebo of whole coin-days deals every coin that is picked on the day."""
    class Late:
        def __init__(self, src):
            self.src = src

        def __getattr__(self, k):
            return getattr(self.src, k)

        def load(self, first, stop):
            t = dict(self.src.load(first, stop))
            t["depth"] = t["depth"].copy()
            early = (np.arange(first, stop) + 1) % 288 < 36
            t["depth"][np.ix_(early, np.arange(t["depth"].shape[1]) % 2 == 1)] = np.nan
            return t
    monkeypatch.setitem(settings.C["B6"], "from", "2020-01-01")
    seen, whole = [], stats.deal_days
    monkeypatch.setattr(stats, "deal_days", lambda a, e, c: seen.append(a.sum(axis=1))
                        or whole(a, e, c))
    w = copy.copy(short_world)
    w.short = Late(w.short)
    short.run(w, [c for c in settings.price_cells() if c.name == "B6_S_H1h"], stop_after=1)
    assert len(seen) > 10 and np.concatenate(seen) == pytest.approx(1.0, abs=1e-5)


@pytest.mark.parametrize("level", ["middle", "long"])
def test_the_waiting_order_is_compared_at_the_fills_of_its_level(short_world, level):
    """Middle and long cells on 5-minute bars: buying at once there is the headline fill of the
    level, so the waiting order rests at the close of the bar before it."""
    from crypto_base import readings as rd

    b = middle_long.Bench(short_world, "um", level, start="2021-01-15")
    h, per = (24, 12) if level == "middle" else (7, 288)
    f = b.v.f(h)
    mask = b.v.use & np.isfinite(f) & (np.arange(b.b.n) < 40)
    mask[b.rows + h + 3 >= len(b.b.times)] = False       # no bar follows the last close of all
    at, k = np.nonzero(mask)
    base = (b.rows[at] + 1) * per - 1
    got = books.waiting(short_world.short, b.hourly, b.u, level, base, k, h * per * 5)
    paid = np.cumsum(b.b.funding, axis=0, dtype=float)
    o = b.v.out.paid_from
    fund = paid[b.rows[at] + o + h, k] - paid[b.rows[at] + o, k]
    want = f[at, k] + fund - 2 * rd.HEADLINE
    assert got["orders"] > 500 and 0 < got["filled"] <= 1
    # the spread charged differs by hours (here it never moves); prices are the same
    hs = b.hourly.hs[0, k]
    assert got["immediate_mean"] == pytest.approx(float((want - 2 * hs).mean()), abs=4e-4)


def test_the_waiting_order_of_a_new_listing_has_a_size(world):
    """Without 30 days of volume the order size was not a number, and with it the whole mean."""
    b = middle_long.Bench(world, "spot", "long", start="2020-10-01")
    u = b.u
    assert np.isnan(u.order[0]).all()
    assert books._order(u, 0, 0) == pytest.approx(500)
    k = int(np.flatnonzero(u.eligible[300])[0])
    assert books._order(u, 300, k) == pytest.approx(float(u.order[300, k]))


def test_short_books_have_a_harsh_end_and_the_owners_condition(short_world, monkeypatch):
    """A coin that dies inside a short hold: with ``half_lost`` its holder loses half more."""
    from tests_crypto_map import describe

    k = short_world.short
    run = short.Run(short_world, [], end="half_lost")
    same = short.Run(short_world, [])
    i = next(j for j in np.flatnonzero(k.dead < len(k.days) - 20) if same.ended[j])
    end = int(same.last_row[i])
    first = end // 288 * 288 - 1
    a, b = (short.Month(r, first - 288, first + 2 * 288).fills.price[:, i] for r in (same, run))
    lo = short.Month(run, first - 288, first + 2 * 288).lo
    assert b[end - lo + 5] == pytest.approx(a[end - lo + 5] / 2)
    assert b[end - lo - 288] == a[end - lo - 288]
    for entries, flat, want in ((24, 60, (True, True)), (23, 61, (False, False))):
        got = describe._enough_chances({"round_trips_a_year": entries, "longest_flat_days": flat})
        assert (got["often_enough"], got["never_long_flat"]) == want


# --------------------------------------------------------------------------- planted effects
def p_of(results, name, draws=500):
    return verdicts.decided(results[name], draws, 1)


def test_planted_strength_is_found():
    w = fake.world(8, coins=110, start="2020-01-01", end="2022-06-30",
                   effects={"strength": 0.006})
    cells = [c for c in settings.price_cells() if c.name == "T2_L_n28d_H7d"]
    got = p_of(middle_long.run(w, cells), "T2_L_n28d_H7d")
    assert got["p"] < 0.01 and got["direction"] == 1


def test_planted_twins_that_come_back_are_found():
    w = fake.world(8, coins=110, start="2020-01-01", end="2021-12-31", effects={"pull": 1})
    got = pairs.run(w, settings.price_cells(), runs=100)
    assert p_of(got, "P2_M_twin_H24h")["p"] < 0.01
    quiet = pairs.run(fake.world(8, coins=110, start="2020-01-01", end="2021-12-31"),
                      settings.price_cells(), runs=100)
    assert p_of(quiet, "P2_M_twin_H24h")["p"] > 0.01


def test_a_delay_of_small_coins_is_found_before_costs_and_paid_for_after(monkeypatch):
    monkeypatch.setattr(short.Run, "_small_years",
                        lambda self: np.ones(len(self.u.eligible), bool))
    w = fake.world(8, 5, coins=140, start="2020-11-01", end="2021-06-30",
                   effects={"delay": 0.4})
    cells = [c for c in settings.price_cells() if c.name in ("K1_S_H1h", "K1b_S_H1h")]
    got = short.run(w, cells)["K1_S_H1h"]
    s = got.samples[0]
    mu, sd = s.placebo()
    assert (s.estimate() - mu) / sd > 4
    assert got.net[1][0].estimate() < s.estimate() - 0.001        # a round trip of 10 bp and more


def test_volatility_alone_does_not_look_like_a_signal(world):
    """Lesson of the week: a rule that only prefers calm or volatile coins must find nothing."""
    b = middle_long.Bench(world, "spot", "middle", start="2020-10-01")
    c = settings.Cell("calm", "T2", "middle", 24, ("e1", "eb"))
    r = middle_long.by_signal(b, c, -b.u.usual_hour[b.v.day])
    assert verdicts.decided(r, 500, 1)["p"] > 0.10 / 154


def test_a_move_of_the_whole_market_is_no_signal(world):
    """The difference of two groups does not contain the common factor, and eb takes out beta."""
    b = middle_long.Bench(world, "spot", "middle", start="2020-10-01")
    f = b.v.f(24)
    moved = f + np.where(np.arange(len(f)) % 7 == 0, 0.3, 0.0)[:, None].astype(np.float32)
    from crypto_base import readings as rd

    a, c = (rd.e1(x, b.v.use, b.v.cls) for x in (f, moved))
    np.testing.assert_allclose(a[b.v.use], c[b.v.use], atol=2e-5)


DEALT = ("T2_L_n14d_H7d", "T3_L_filter_n7d_H7d", "B3_M_selling_H24h", "B3L_M_H24h", "K3_L_day1_H7d",
         "K6_L_size_H28d", "K4_M_weekend_H24h", "K1_M_H24h", "P2_M_twin_H24h", "D_L_O4_H7d")


@pytest.mark.parametrize("name", DEALT)
def test_drawn_deals_and_the_closed_form_agree(world, name):
    """Every kind of null: the deals really drawn have the mean and the width of the formula."""
    c = next(c for c in settings.price_cells() if c.name == name)

    def compute():
        if c.letter == "P":
            return pairs.run(world, [c], runs=400)[name].samples[0]
        if c.family == "D":
            return trend.run(world, [c])[name].samples[0]
        return middle_long.run(world, [c])[name].samples[0]
    exact = compute()
    with stats.dealing(3000):
        drawn = compute()
    x = drawn.dealt()
    assert len(x) and drawn.estimate() == pytest.approx(exact.estimate(), nan_ok=True)
    mu, sd = exact.placebo()
    assert x.std() == pytest.approx(sd, rel=0.15)
    assert x.mean() == pytest.approx(mu, abs=0.2 * sd)


def test_drawn_deals_of_the_short_level_agree(short_world, monkeypatch):
    monkeypatch.setattr(short.Run, "_small_years",
                        lambda self: np.ones(len(self.u.eligible), bool))
    names = ("B1_S_n1h_H1h", "K4_S_from08_H4h", "K5_S_hour_H4h", "K1_S_H1h")
    cells = [c for c in settings.price_cells() if c.name in names]
    exact = short.run(short_world, cells)
    with stats.dealing(2000):
        drawn = short.run(short_world, cells)
    for name in names:
        for side in (1, -1):
            a, b = exact[name].net[side][0], drawn[name].net[side][0]
            if not a.n.any():
                continue
            (mu, sd), x = a.placebo(), b.dealt()
            assert x.std() == pytest.approx(sd, rel=0.2), name
            assert x.mean() == pytest.approx(mu, abs=0.3 * sd), name


def test_cells_near_the_set_get_their_deals_drawn_before_it_is_formed():
    cells = settings.all_cells()
    t = verdicts.table({}, {}, cells, 100)
    assert verdicts.to_confirm(t, cells) == []
    for k in ("deal_up", "deal_down", "boot_up", "boot_down"):
        t[k] = 0.5
    hit = ["T2_L_n28d_H7d", "B1_M_n24h_H24h", "T1_L_n28d_H1d"]
    t.loc[t["cell"].isin(hit), ["p", "deal_up", "boot_up"]] = 1e-5
    # falls after an event: the formula says 0.15, the deals may say far less
    t.loc[t["cell"] == "B3_M_buying_H24h", ["deal_down", "boot_down"]] = 0.15, 0.001
    # whatever the deals say of these, the bootstrap alone or the formula keeps them out
    t.loc[t["cell"] == "B3_M_buying_H72h", ["deal_down", "boot_down"]] = 0.01, 0.06
    t.loc[t["cell"] == "K2_M_best_H24h", ["deal_down", "boot_down"]] = 0.21, 0.001
    t.loc[t["cell"] == "B7_S_n4h_H4h", ["deal_up", "boot_up"]] = 1e-5      # beside: never counted
    t = verdicts.form_sets(t)
    assert [c.name for c in verdicts.to_confirm(t, cells)] == [
        "T2_L_n28d_H7d", "B1_M_n24h_H24h", "B3_M_buying_H24h"]
    s = stats.Sample(80, np.repeat([0, 1], 40))
    s.add(np.repeat(np.arange(80), 3), np.random.default_rng(0).normal(1, 0.1, 240))
    s.given, s.drawn = (0.0, 0.01), np.random.default_rng(0).normal(0, 1, 2000)
    one = next(c for c in cells if c.name == hit[0])
    got = verdicts.confirmed(t, {hit[0]: ms.Result(one, [s, s])}, 200, 1).set_index("cell")
    assert got.at[hit[0], "p"] > 0.1 and not got.at[hit[0], "in_set"]
    assert got.at[hit[1], "in_set"] and got.at[hit[0], "p_first"] == 1e-5
    # and the other way round: the formula far too large, the drawn deals small
    s.given, s.drawn = (0.0, 3.0), np.random.default_rng(0).normal(0, 0.1, 20000)
    t["p"] = 1.0
    got = verdicts.confirmed(t, {hit[0]: ms.Result(one, [s, s])}, 10000, 1).set_index("cell")
    assert got.at[hit[0], "p"] < 0.0005 and got.at[hit[0], "in_set"]


def test_falls_after_events_are_not_lost_to_the_normal_tail():
    """Right-skewed returns: a clear fall after 150 events lies inside the normal tail's reach only
    when the deals are drawn."""
    rng = np.random.default_rng(0)
    e = np.exp(rng.standard_t(3, (150, 30)).clip(-6, 6) * 0.9)
    e[:, 0] = np.quantile(e, 0.12, axis=1)                     # the event coin does badly, always
    clock = ms.Clock(pd.date_range("2021-01-01", periods=150, freq="7D"), "middle")
    rows, cols = np.arange(150), np.zeros(150, int)
    pool, cls = np.ones(e.shape, bool), np.zeros(e.shape, int)

    def p(runs):
        with stats.dealing(runs):
            s = ms.events(clock, rows, cols, e, pool, cls)
        return stats.both_ways(s, "week", 4, 200, 1, drawn_alone=True)[0][-1]
    assert p(20000) < 0.2 * p(0)


def test_the_states_of_d_move_by_the_hour(world):
    """A daily series has about 2,500 places for a state: twice the smallest p was 0.0008, more than
    the 0.00065 that a lone cell needs."""
    c = next(c for c in settings.price_cells() if c.name == "D_L_O4_H7d")
    seen = {}
    whole = ms.shifted

    def spy(clock, x, arm, least, runs, seed, step=1, finer=None):
        seen.update(x=x, finer=finer)
        return whole(clock, x, arm, least, runs, seed, step, finer)
    ms.shifted = spy
    try:
        with stats.dealing(20000):
            s = trend.run(world, [c])[c.name].samples[0]
    finally:
        ms.shifted = whole
    x, finer = seen["x"], seen["finer"]
    days = len(x)
    assert finer.shape == (24, days)
    k = np.isfinite(x) & np.isfinite(finer[0])
    np.testing.assert_allclose(finer[0][k], x[k], atol=2e-3)      # no hour later: the day itself
    late, after = finer[23][:-1], x[1:]                           # 23 hours: nearly the next day
    k = np.isfinite(late) & np.isfinite(after)
    assert k.sum() > 200 and np.corrcoef(late[k], after[k])[0, 1] > 0.98
    assert len(s.drawn) == min(20000, (days - 56) * 24)
    # over the 2,557 days of the plan every deal is there
    assert (2557 - 56) * 24 > 60000 and 2 / 20001 < 0.0005 / 4


def test_shifts_by_parts_find_what_is_there():
    """By hand: the state falls on the moments with a value of 1; no other shift does as well."""
    clock = ms.Clock(pd.date_range("2020-01-01", periods=400), "long")
    x = np.zeros(400)
    x[100:140] = 1.0
    arm = np.where(x == 1, 0, 1)
    hours = np.interp(np.arange(400 * 24) / 24, np.arange(400), x).reshape(400, 24).T
    with stats.dealing(20000):
        s = ms.shifted(clock, x, arm, 28, 10, 1, finer=hours)
    assert len(s.drawn) == 344 * 24 and s.estimate() == pytest.approx(1.0)
    assert (s.drawn >= s.estimate()).sum() == 0


def test_trend_is_compared_with_coins_that_could_be_held(world):
    d, u = world.days_of(world.spot), wd.universe(world)["spot"]
    rule, whole = trend.trend_weights(d, u, 112, np.ones(d.n, bool))
    young = u.eligible & ~np.isfinite(d.past(112))
    assert young.any() and not whole[young].any()
    assert ((rule == whole) | (rule == 0)).all()
    assert whole[u.eligible & np.isfinite(d.past(112)) & np.isfinite(u.sigma)].min() > 0


def test_every_price_cell_has_its_plain_returns_beside(world, short_world, monkeypatch):
    monkeypatch.setattr(short.Run, "_small_years",
                        lambda self: np.ones(len(self.u.eligible), bool))
    cells = settings.price_cells()
    found = calibrate.scans(world, ("middle",))["middle"]
    got = middle_long.run(world, cells, found) | pairs.run(world, cells, runs=2) | trend.run(
        world, cells) | short.run(short_world, cells, calibrate.scans(short_world, ("short",))[
            "short"])
    assert len(got) == 154
    for name, r in got.items():
        assert set(r.beside) == {"raw", "net_of_bitcoin"}, name
    # by hand: the plain difference of the groups, before anything is taken off
    c = next(c for c in cells if c.name == "T2_M_n24h_H24h")
    r = middle_long.run(world, [c], keep=True)[c.name]
    b, _, top = r.held[1]
    f, s = b.v.f(24), r.beside["raw"]
    low = r.held[-1][2]
    ok = (top & np.isfinite(f)).any(axis=1) & (low & np.isfinite(f)).any(axis=1)
    want = (np.nanmean(np.where(top, f, np.nan), axis=1)
            - np.nanmean(np.where(low, f, np.nan), axis=1))[ok]
    assert s.s[:, 0].sum() == pytest.approx(want.sum(), rel=1e-3)
    t = verdicts.table(got, {}, settings.all_cells(), 50).set_index("cell")
    assert t.at[c.name, "raw"] == pytest.approx(s.estimate())
    assert t.loc[t["enough"].fillna(False).astype(bool) & (t["family"] != "D"),
                 "net_of_bitcoin"].notna().all()


def test_a_cell_has_to_keep_its_sign_among_equally_volatile_coins():
    row = {"cell": "x", "estimate": 1.0, "direction": 1, "small_only": False, "family": "T2",
           "large": 1.0, "middle": 1.0, "small": 1.0, "without_best_year": 1.0, "plain_mean": 1.0,
           "half_1": 1.0, "half_2": 1.0, "times_a_basket": False}
    t = verdicts.steady(pd.DataFrame([{**row, "same_volatility": v} for v in (0.5, -0.5, np.nan)]
                                     + [{**row, "same_volatility": np.nan,
                                         "times_a_basket": True}]))
    assert t["steady"].tolist() == [True, False, False, True]


def test_the_common_limit_of_the_trap_looks():
    """Drawn: the largest of many clean looks exceeds the limit about once in twenty sets."""
    limit = float(calibrate.common_limit(10, 390))
    x = np.random.default_rng(0).standard_t(9, (4000, 390))
    assert (np.abs(x).max(axis=1) > limit).mean() == pytest.approx(0.05, abs=0.012)


# ------------------------------------------------------------------------------ small parts
def test_events_keep_silence():
    hit = np.zeros((10, 2), bool)
    hit[[1, 2, 5, 9], 0] = True
    hit[2, 1] = True
    r, c = ms.once(hit, 4)
    assert list(zip(r.tolist(), c.tolist(), strict=True)) == [(1, 0), (2, 1), (5, 0), (9, 0)]


def test_matched_moves_by_hand():
    got = ms.matched(np.array([1.0, 1.0, 2.0]), np.array([4.0, 9.0, 4.0]),
                     np.array([1.0, 1.0, 2.0]), np.array([4.4, 4.6, 4.0]),
                     np.array([0.1, 0.9, 0.5]), 0.5)
    assert got[0] == pytest.approx(0.1) and np.isnan(got[1]) and got[2] == pytest.approx(0.5)


def test_quiet_market_by_hand():
    rng = np.random.default_rng(0)
    days = 900
    r = np.r_[rng.normal(0, 0.05, 450), rng.normal(0, 0.01, 450)]
    q = pairs.quiet_days(100 * np.exp(np.cumsum(r)))
    assert q[500:700].mean() > 0.7 and q[:240].mean() == 0 and len(q) == days


def test_the_worst_weeks_and_the_largest_loss():
    assert trend.worst(np.arange(100.0)) == pytest.approx(2.0)
    assert trend.drawdown(np.array([0.10, -0.50, 0.2])) == pytest.approx(0.5)


def test_an_overlay_that_only_holds_less_gains_nothing():
    rng = np.random.default_rng(0)
    r, e = rng.standard_t(3, 300) * 0.05, np.full(300, 0.4)
    got = trend.overlay_test(0.4 * r, r, e, r, np.ones(300), 300, 1, False)
    assert got["estimate"] == pytest.approx(0) and got["p"] == 1.0


def test_volatility_sizing_is_the_yardstick_and_never_a_find():
    """The smallest p there is, on both bases: counted at 1 among the 12, its own beside. The others
    are judged as before."""
    cells = settings.risk_cells()
    good = {"p": 1e-6, "halves": [1.0, 1.0], "without_worst_year": 1.0}
    risk = {c.name: {**good, "p": 1e-6 if c.of["overlay"] in ("O1", "O3") else 0.5} for c in cells}
    risk["R_O1_P1"]["owner"] = {"share": 0.9}
    t = verdicts.table({}, risk, settings.all_cells(), 50).set_index("cell")
    assert (t["control"] == "risk").sum() == 12
    assert t.loc[["R_O1_P1", "R_O1_P2"], "p"].tolist() == [1.0, 1.0]
    assert t.at["R_O1_P1", "p_beside"] == 1e-6 and np.isnan(t.at["R_O3_P1", "p_beside"])
    assert set(t.index[t["in_set"]]) == {"R_O3_P1", "R_O3_P2"}
    got = verdicts.risk_passes(t.reset_index(), risk).set_index("overlay")["passes"]
    assert got["O3"] and not got["O1"]
    # what it does for the owner still counts for the falsifier
    from tests_crypto_map import describe

    t = t.reset_index().assign(verdict="open")
    none = pd.DataFrame({"overlay": ["O1"], "passes": [False]})
    said = "like_holding_with_less_loss"
    assert describe.falsifiers(t, none, risk, {})[said] is False
    risk["R_O1_P1"]["owner"] = {"share": 0.1}
    assert describe.falsifiers(t, none, risk, {})[said] is True


def test_the_yardstick_is_reported_against_holding_and_the_same_exposure(world):
    from tests_crypto_map import describe

    cells = [c for c in settings.risk_cells() if c.of["overlay"] == "O1"]
    risk = trend.overlays(world, cells, 200, 1, full=True)
    got = describe.yardstick(world, risk)
    assert [r["cell"] for r in got] == ["R_O1_P1", "R_O1_P2"]
    for r in got:
        g = risk[r["cell"]]
        assert r["p_beside"] == g["p"] and r["exposure"] == pytest.approx(g["exposure"])
        for mine, theirs in (("rule", "rule"), ("holding", "hold")):      # the family's own paths
            assert r[f"return_{mine}"] == pytest.approx(g["owner"][f"return_{theirs}"])
            assert r[f"largest_loss_{mine}"] == pytest.approx(g["owner"][f"largest_loss_{theirs}"])
        assert r["largest_loss_same_exposure"] <= r["largest_loss_holding"]
        assert r["reaches_the_owners_measure"] == (g["owner"]["share"] >= 0.8)


def test_the_owners_measure():
    hold = np.random.default_rng(0).normal(0.001, 0.03, 1000)
    assert trend.owner_measure(hold, hold, 100)["share"] == 0
    half = trend.owner_measure(np.where(hold < 0, hold / 2, hold), hold, 100)
    assert half["share"] > 0.95


def test_holding_is_decided_within_the_longest_holding_time():
    limit = settings.CONFIG["geometry"]["hold"]["limit_hours"]
    longest = {k: max(c.h * settings.BAR[k] for c in settings.price_cells() if c.level == k) // 60
               for k in limit}
    assert limit == longest == {"short": 4, "middle": 72}


def test_attraction_and_holding_on_a_walk_without_memory(world):
    f = geometry.scan(world.spot, wd.universe(world)["spot"], "middle", "2020-10-01")
    rows, cols, value, side = f.attract[24]
    assert set(np.unique(value[np.isfinite(value)])) <= {-1.0, 0.0, 1.0}
    assert abs(np.nanmean(value)) < 0.05
    _, _, held, arm = f.hold
    assert abs(held[arm == 0].mean() - held[arm == 1].mean()) < 0.05


# ------------------------------------------------------------------------------------- books
def test_a_book_by_hand():
    """Two coins, two slices: weights, turnover and the comparison worked out on paper."""
    w = books.Walker(3, 2, False)
    use, cls = np.ones((3, 3), bool), np.zeros((3, 3), int)
    picks = np.array([[1, 0, 0], [0, 1, 0], [0, 0, 0]], bool)
    ret = np.array([[0.10, 0, 0], [0, 0.20, 0], [0, 0, 0.0]])
    day = np.array(["2021-01-01", "2021-01-02", "2021-01-03"], dtype="datetime64[ns]")
    w.push(day, picks, use, cls, ret, np.full((3, 3), 0.001))
    p = w.path()
    # half in coin 0; then half in each; then half in coin 1 only
    assert p.gross == pytest.approx([0.05, 0.10, 0.0])
    first = 0.5
    second = abs(0.5 - 0.55 / 1.05) + 0.5
    third = 0.5 / 1.1 + abs(0.5 - 0.6 / 1.1)
    assert p.turnover == pytest.approx([first, second, third])
    assert p.spread == pytest.approx(0.001 * p.turnover)
    assert p.compare == pytest.approx([0.5 / 3 * 0.10, 1.0 / 3 * 0.20, 0.0])
    assert p.net("retail") == pytest.approx(p.gross - p.turnover * 0.0025 - p.spread)
    assert p.entries == 2 and p.round_trips == 1                  # coin 1 is still held


def test_a_book_of_events_holds_a_coin_once_and_a_twentieth_at_most():
    w = books.Walker(30, 3, True)
    use, cls = np.ones((5, 30), bool), np.zeros((5, 30), int)
    picks = np.zeros((5, 30), bool)
    picks[0, 0] = picks[1, 0] = picks[3, 0] = True               # the second comes while it is held
    own = w.targets(picks, use, cls)[0]
    assert own[:, 0] == pytest.approx([0.05, 0.05, 0.05, 0.05, 0.05])
    w = books.Walker(30, 3, True)
    picks = np.zeros((5, 30), bool)
    picks[0, 0] = picks[1, 0] = True
    assert w.targets(picks, use, cls)[0][:, 0] == pytest.approx([0.05, 0.05, 0.05, 0, 0])
    w = books.Walker(30, 3, True)
    picks[0] = True
    own = w.targets(picks, use, cls)[0]
    assert own[0] == pytest.approx(np.full(30, 1 / 30))


def test_a_long_book_agrees_with_the_bench_engine():
    """The path computed here against the bench's weights engine: daily bars, one fixed cost."""
    from bench import engine
    from bench.panel import synthetic_panel

    w = fake.world(9, coins=60, start="2020-01-01", end="2020-12-31", traps=())
    b = middle_long.Bench(w, "spot", "long", start="2020-03-01")
    b.b.hs = np.full_like(b.b.hs, 0.0005)
    live = b.b.traded.all(axis=0)
    rng = np.random.default_rng(0)
    picks = (rng.random((len(b.rows), b.b.n)) < 0.1) & live
    p = books.bench_path(b, b.rows, picks, 7, False)
    days = (b.b.times - pd.Timedelta(days=1)).normalize()
    names = [f"SYN{i:03d}" for i in np.flatnonzero(live)]
    prices = pd.DataFrame(b.b.close[:, live].astype(float), index=days, columns=names)
    walker = books.Walker(b.b.n, 7, False)
    rows = b.rows[b.rows + 2 < len(b.b.times)]
    k = len(rows)
    target = walker.targets(picks[:k], b.u.eligible[rows], b.u.cls[rows])[0][:, live]
    got = engine.run_weights(synthetic_panel(prices, ppy=365),
                             pd.DataFrame(target, index=days[rows], columns=names),
                             engine.Costs(bps=15.0), cash="zero", info=None, register=False)
    theirs = got.daily["pre"].reindex(p.days)
    np.testing.assert_allclose(p.gross[:-1], theirs.to_numpy()[:-1], atol=2e-5)
    # the engine books a trade on the day of the fill, the path on the day after it
    assert p.cost().sum() == pytest.approx(got.daily["cost"].sum(), rel=0.02)


def test_a_book_that_trades_itself_to_ruin_fails_alone(world):
    """Turning the account over every 15 minutes at 30 bp a side: the bench refuses the path, and
    the other books still have to be judged."""
    from bench.panel import synthetic_panel

    from tests_crypto_map import describe

    days = pd.date_range("2021-01-01", "2021-12-31")
    panel = synthetic_panel(pd.DataFrame({"SYN": 1.0}, index=days),
                            rf=pd.Series(0.0001, index=days), ppy=365)
    x = np.zeros(365)
    cell = settings.price_cells()[0]
    dear = books.Path(days, x, x + 192, x + 192 * 0.002, x, x + 1, 1)
    assert "trading costs" in describe._booked(dear, cell, panel, None, False, world)["ruin"]
    fair = books.Path(days, x, x + 1, x + 0.001, x, x + 1, 1)
    assert describe._booked(fair, cell, panel, None, False, world)["ruin"] == ""


def test_a_book_goes_through_the_bench(world):
    from bench.panel import synthetic_panel

    b = middle_long.Bench(world, "spot", "long", start="2021-01-01")
    p = books.bench_path(b, b.rows, b.v.use, 7, False)
    days = pd.date_range("2021-01-01", "2021-12-31")
    panel = synthetic_panel(pd.DataFrame({"SYN": 1.0}, index=days),
                            rf=pd.Series(0.0001, index=days), ppy=365)
    r = books.through_bench(p, "x", "long", panel, None, False)
    x = pd.Series(p.net(), index=p.days).reindex(days).fillna(0.0)
    assert r.daily["net"].sum() == pytest.approx(x.sum(), abs=1e-2)
    assert (r.daily["net"] - r.daily["excess"]).round(6).eq(0.0001).all()


# ---------------------------------------------------------------------------------- refusals
def test_the_run_refuses_without_a_frozen_plan(monkeypatch, tmp_path):
    def opened(*a, **k):
        raise AssertionError("data was opened")
    monkeypatch.setattr(run_map.tables, "load", opened)
    from bench import prereg

    monkeypatch.setattr(prereg, "frozen_path", lambda: tmp_path / "frozen.csv")   # as before it
    with pytest.raises(prereg.PreregError, match="not frozen"):
        run_map.main(["--stage", "run"])


def test_the_locked_period_is_refused_at_the_door():
    for stage in ("run", "coverage", "calibrate", "tables"):
        with pytest.raises(LockedDates):
            run_map.main(["--stage", stage, "--end", "2025-06-30"])


def test_open_points_stop_the_run_and_the_full_check(monkeypatch):
    points = {"O1": {"ruling": "", "now": "x"}}
    monkeypatch.setitem(settings.CONFIG, "open_points", points)
    with pytest.raises(SystemExit, match="O1"):
        run_map.need_rulings()
    with pytest.raises(SystemExit, match="O1"):
        run_map.main(["--stage", "calibrate"])
    points["O1"]["ruling"] = "ok"
    run_map.need_rulings()


def test_a_noise_check_of_other_code_is_void(tmp_path, monkeypatch):
    monkeypatch.setattr(run_map, "private", lambda: tmp_path)
    with pytest.raises(SystemExit, match="calibrate first"):
        run_map.noise_check()
    good = {"code_state": settings.code_state(), "full": True, "passed": True}
    path = tmp_path / "calibration" / "calibration.json"
    path.parent.mkdir()
    for change, word in (({"code_state": "x"}, "other code"), ({"full": False}, "plan's size"),
                         ({"passed": False, "reasons": ["r"]}, "failed")):
        path.write_text(json.dumps(good | change))
        with pytest.raises(SystemExit, match=word):
            run_map.noise_check()
    path.write_text(json.dumps(good))
    assert run_map.noise_check()["passed"]


def test_a_changed_setting_changes_the_hash(monkeypatch):
    before = settings.code_state()
    monkeypatch.setitem(BASE, "data_version", "crypto_archive@00000000")
    assert settings.code_state() == before                       # written in later, not used here
    monkeypatch.setitem(BASE, "headline_fee", "retail")
    assert settings.code_state() != before


def test_the_noise_check_fails_loudly():
    """A family that finds things in noise more often than allowed voids the check."""
    rows = []
    for seed in range(12):
        for c in settings.all_cells():
            if c.level == "short":
                continue
            bad = c.family == "B1"
            rows.append({"cell": c.name, "family": c.family, "control": c.control,
                         "level": c.level, "p": 1e-6 if bad and seed < 4 else 0.5, "estimate": 0.0,
                         "error": 1.0, "in_set": False, "made": "middle_long", "kind": "noise",
                         "name": "all", "seed": seed, "size": None, "seconds": 1.0})
    t = pd.DataFrame(rows)
    got = calibrate.noise(t)
    assert got["panels_with_a_find"]["middle_long"] == pytest.approx(4 / 12)
    assert got["by_family"]["B1"] > 0.3 and "calm" not in got


def test_the_whole_family_counts_on_every_panel():
    """A short panel alone: the other 117 tests stand at p = 1, so 1 of 37 needs 0.10 / 154."""
    p = pd.Series(np.ones(154))
    p[0] = 0.10 / 154 * 0.99
    assert calibrate.finds(p)
    p[0] = 0.10 / 37 * 0.99
    assert not calibrate.finds(p)


def test_a_stopped_noise_check_goes_on(tmp_path, monkeypatch):
    calls = []

    def one(args):
        job, folder, *_ = args
        calls.append(calibrate.job_name(job))
        cells = settings.all_cells()
        t = verdicts.table({}, {}, cells, 10).assign(
            kind=job["kind"], name=job["name"], seed=job["seed"], size=None, made=job["level"],
            seconds=1.0, estimate=0.0, error=1.0, p_before_costs=1.0)
        calm = {**t.iloc[0].to_dict(), "cell": "CALM", "control": "gate", "level": "middle",
                "estimate": 1e-4 * (-1) ** job["seed"]}
        t = pd.concat([t, pd.DataFrame([calm])])
        t.to_csv(Path(folder) / f"{calibrate.job_name(job)}.csv", index=False)
        return ""

    class Pool:
        def __init__(self, *a, **k): ...
        def __enter__(self): return self
        def __exit__(self, *a): ...
        map = staticmethod(lambda f, x: [f(y) for y in x])
    monkeypatch.setattr(calibrate, "one_panel", one)
    monkeypatch.setattr(calibrate, "ProcessPoolExecutor", Pool)
    kw = dict(traps=(0, 0), power=0, coins=20, say=lambda x: None)
    few = calibrate.run(tmp_path, panels=(3, 1), **kw)
    assert few["passed"] is False and "calm-coin" in few["reasons"][0]        # 24 are asked for
    got = calibrate.run(tmp_path, panels=(24, 1), **kw)
    limit = settings.CONFIG["calibration"]["calm"]
    size = abs(got["noise"]["calm"]["mean_bp_a_day"])
    assert limit["most_bp"] == 2.0 and 0 < size < 0.1
    for most, passed in ((size * 1.1, True), (size * 0.9, False)):     # judged by its size alone
        monkeypatch.setitem(limit, "most_bp", most)
        meta = {k: got[k] for k in ("coins", "years", "draws", "full")}
        again = calibrate.summary(next(tmp_path.glob("*/*")), meta)
        assert again["passed"] is passed, again["reasons"]
    assert len(calls) == 25 and len(set(calls)) == 25            # only the new panels were made
    assert got["full"] is False and got["passed"] is True


def test_coverage_holds_counts_and_no_return(world):
    got = run_map.coverage(world)
    text = json.dumps(calibrate.plain(got)).lower()
    assert not [x for x in ("mean_return", "sharpe", "estimate", "profit") if x in text]
    y = got["markets"]["spot"]["years"][2021]
    assert y["eligible"] == pytest.approx(y["large"] + y["middle"] + y["small"], abs=1e-6)
    assert got["markets"]["spot"]["flagged_share"] < 0.5
    assert stats is not None
