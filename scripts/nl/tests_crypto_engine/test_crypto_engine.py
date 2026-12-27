"""Tests on made-up data only: the cut of the bars, the stretched patterns against the parent's, no
look-ahead in anything known, nothing later in any fit, the engine without signed volume, costs,
planted effects, records, and what a run refuses.

    pytest scripts/nl/tests_crypto_engine
"""

from __future__ import annotations

import copy
import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

torch = pytest.importorskip("torch")
ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from crypto_base import tables  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from tests_chart_patterns import levels as lv  # noqa: E402
from tests_chart_patterns import library as lib  # noqa: E402
from tests_chart_patterns import models as pm  # noqa: E402
from tests_chart_patterns import patterns as pt  # noqa: E402
from tests_chart_patterns import targets as tg  # noqa: E402
from tests_chart_patterns import walk  # noqa: E402

from tests_crypto_engine import (  # noqa: E402
    books,
    calibrate,
    charts,
    explain,
    fake,
    inputs,
    learn,
    nets,
    run_engine,
    settings,
    shapes,
    study,
)
from tests_crypto_engine import evaluate as ev  # noqa: E402
from tests_crypto_engine.settings import CONFIG, spec  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore::RuntimeWarning")
CPU = torch.device("cpu")
COINS, START, END = 40, "2020-07-01", "2022-04-30"
CHANGED = pd.Timestamp("2022-02-10 12:00")
SMALL = {"rates": [0.001], "most_epochs": 1, "width": 8, "blocks": 1, "seeds": [1],
         "seeds_minus": [1], "updates": True}


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    monkeypatch.setattr(engine, "record_run", never)
    monkeypatch.setattr(registry, "record_run", never)
    monkeypatch.setattr(registry, "record_many", never)


@pytest.fixture(scope="module", autouse=True)
def one_test_year():
    old = learn.W["test_years"]
    learn.W["test_years"] = [2022]
    yield
    learn.W["test_years"] = old


@pytest.fixture(scope="module")
def market():
    w = fake.world(5, COINS, START, END)
    return w, charts.market(w, cols=np.arange(COINS))


def changed_after(w: wd.World, when: pd.Timestamp) -> charts.Market:
    """The same market with every price, volume and side of a trade after ``when`` replaced, a part
    of the trades gone; eligibility, classes and betas follow from the new tables."""
    source, rng = copy.copy(w.fine_spot), np.random.default_rng(9)
    source.tables = {k: v.copy() for k, v in source.tables.items()}
    r = int(source.times.searchsorted(when, side="right"))
    t, n = source.tables, len(source.times) - r
    walk_ = np.exp(np.cumsum(rng.normal(0, 0.03, (n, COINS)), axis=0) - 0.5).astype(np.float32)
    for k in ("open", "high", "low", "close"):
        t[k][r:] *= walk_
    t["quote"][r:] *= np.exp(rng.normal(0.3, 1, (n, COINS)))
    t["buy"][r:] = t["quote"][r:] * rng.random((n, COINS))
    gone = rng.random((n, COINS)) < 0.05
    for k in fake.FIELDS:
        t[k][r:][gone] = np.nan if k in ("open", "high", "low", "close") else 0.0
    other = wd.World(source.hourly(), None, w.assets, w.rf, w.usdt, {}, fine_spot=source)
    return charts.market(other, cols=np.arange(COINS))


@pytest.fixture(scope="module")
def studies(market):
    return {k: study.prepare(market[1], spec(k, 30), where=CPU) for k in ("h4", "d1")}


@pytest.fixture(scope="module")
def others(market):
    m = changed_after(market[0], CHANGED)
    return {k: study.prepare(m, spec(k, 30), where=CPU) for k in ("h4", "d1")}


# ------------------------------------------------------------------------------------ the plan
def test_sixty_four_tests():
    t = settings.all_tests()
    assert len(t) == len({x.name for x in t}) == 64
    price = [x for x in t if x.control == "price"]
    assert len(price) == 52 and len(t) - len(price) == 12
    assert pd.Series([x.family for x in t]).value_counts().to_dict() == {
        "R1": 14, "V": 12, "X": 12, "G": 8, "R2": 6, "F": 6, "E2": 2, "E3": 2, "S": 2}
    assert {x.name for x in t if x.sided == 0} == {
        x.name for x in t if x.family in ("R1", "R2", "V", "G")}
    assert len(shapes.SHAPES) == 34 and not set(CONFIG["dropped"]) & set(shapes.SHAPES)
    assert not set(CONFIG["dropped"]) & {k for g in settings.groups().values() for k in g}
    assert [len(settings.groups()[g]) for g in ("continuation", "reversal", "range", "bearish")
            ] == [5, 11, 4, 11]


def test_u0_is_the_figure_of_the_parents_stocks():
    from tests_chart_patterns import data as pd_
    from tests_chart_patterns import fake as parent_fake
    from tests_x_rs_short_map import data as sister

    g = parent_fake.make(1000, stocks=200, minutes=False)
    p = sister.from_panel(g["prices"], g["extra"])
    got = np.nanmedian(lv.median_range(pd_.bars_of(p, g["extra"]))[p.eligible])
    assert got == pytest.approx(CONFIG["u0"], rel=0.05)


# ------------------------------------------------------------------------------------ the bars
def test_bars_are_cut_right(market, studies):
    _, m = market
    b, c = m.bars, studies["h4"].chart
    assert set(c.days.hour) == {0, 4, 8, 12, 16, 20} and set(studies["d1"].days.hour) == {0}
    t, i = np.nonzero(np.isfinite(c.close))
    for k in np.random.default_rng(0).choice(len(t), 40):
        r = int(b.times.get_loc(c.days[t[k]]))
        own = slice(r - 3, r + 1)
        j = i[k]
        assert c.high[t[k], j] == np.nanmax(b.high[own, j])
        assert c.low[t[k], j] == np.nanmin(b.low[own, j])
        assert c.quote[t[k], j] == pytest.approx(b.quote[own, j].sum(), rel=1e-5)
        assert c.net[t[k], j] == pytest.approx((2 * b.buy - b.quote)[own, j].sum(), rel=1e-3)
        last = (2 * b.buy - b.quote)[r, j] / max(b.quote[r, j], 1e-9)
        assert c.late[t[k], j] == pytest.approx(last, abs=1e-4)      # last quarter: one hour


@pytest.mark.parametrize("size", ["h4", "d1"])
def test_fine_bars_make_up_their_bar(studies, size):
    c = studies[size].chart
    ok = np.isfinite(c.close)
    assert c.h_close.shape[2] == {"h4": 8, "d1": 24}[size]
    np.testing.assert_array_equal(np.nanmax(c.h_high, axis=2)[ok], c.high[ok])
    np.testing.assert_array_equal(np.nanmin(c.h_low, axis=2)[ok], c.low[ok])
    share = (c.h_share * c.h_volume * np.nan_to_num(c.h_close)).sum(2) / (
        c.h_volume * np.nan_to_num(c.h_close)).sum(2)
    np.testing.assert_allclose(share[ok], c.share[ok], atol=2e-3)


def test_days_cut_at_noon(market):
    _, m = market
    c = charts.chart(m, spec("d1", 30, 12), fine=False)
    assert set(c.days.hour) == {12}
    use, day = charts.usable(c, m), charts.days_of(c, m)
    t = 400                                                 # the midnight before is in force
    assert m.bars.times[24 * day[t] + 23] == c.days[t] - pd.Timedelta(hours=12)
    np.testing.assert_array_equal(use[t], m.u.eligible[day[t]] & np.isfinite(c.close[t]))


def test_five_minute_source_gives_the_same_charts():
    w = fake.world(6, 12, "2021-11-01", "2022-03-31", minutes=5)
    m = charts.market(w, cols=np.arange(12))
    for size, k in (("h1", 12), ("h4", 8), ("d1", 24)):
        s = spec(size, 5)
        assert s.k == k
        c = charts.chart(m, s)
        ok = np.isfinite(c.close)
        np.testing.assert_array_equal(np.nanmax(c.h_high, axis=2)[ok], c.high[ok])
        assert c.per == s.minutes // 5 and len(c.typ) == c.per * len(c.days)


def test_the_charts_of_the_stored_tables(tmp_path, monkeypatch):
    """Made-up bars written in the layout of the development tables and read by the base's loader
    give the charts that the same bars give directly."""
    w = fake.world(6, 6, "2021-11-01", "2022-01-31", minutes=5)
    monkeypatch.setattr(tables, "folder", lambda: tmp_path)
    monkeypatch.setattr(tables, "worth_keeping", lambda *a: set(range(6)))
    monkeypatch.setattr(tables, "bills", lambda end: w.rf)
    monkeypatch.setattr(tables, "tether", lambda end: w.usdt)
    names, rows = w.spot.names, []
    for mk in ("spot", "um"):
        for b, minutes in ((w.spot, 60), (w.fine_spot, 5)):
            times = tables.grid(mk, minutes)
            at = times.get_indexer(b.times)
            for k in tables.FIELDS:
                x = getattr(b, k) if minutes == 60 else b.tables[k]
                fill = np.nan if k in charts.PRICES else 0.0
                y = np.full((6, len(times)), fill, dtype=np.float32)
                y[:, at] = x.T
                tables.save(f"{mk}_{minutes}/{k}", y)
        tables.save(f"{mk}_5/gap", np.full((6, len(times)), 0.001))
        tables.save(f"{mk}_5/still", np.zeros(len(times)))
        tables.save(f"{mk}_5/hs_day", np.full((6, len(times) // 288), 0.001))
        tables.save(f"{mk}_60/hs", np.full((6, len(times) // 12), 0.001))
        if mk == "um":
            tables.save("um_60/funding", np.zeros((6, len(times) // 12)))
        (tmp_path / f"{mk}_5" / "done.json").write_text(json.dumps({"names": names, "done": names}))
        rows += [{"market": mk, "coin": n, "asset": n, "symbol": n, "first": "2021-11-01"}
                 for n in names]
    pd.DataFrame(rows).to_csv(tmp_path / "coins.csv", index=False)
    loaded = tables.load("2024-12-31")
    assert loaded.drawn == {}                               # no drawn.csv yet: not needed here
    got = charts.market(loaded, start="2021-10-01", cols=np.arange(6))
    own = charts.market(w, cols=np.arange(6))
    for size in ("h4", "d1"):
        a = charts.chart(got, spec(size, 5), stop="2022-02-01")
        b = charts.chart(own, spec(size, 5))
        r = a.days.get_indexer(b.days)
        assert (r >= 0).all() and a.days[-1] == b.days[-1]
        for k in ("open", "high", "low", "close", "share", "net", "late", "h_close", "h_share"):
            np.testing.assert_allclose(getattr(a, k)[r], getattr(b, k), rtol=1e-5, err_msg=k)
        per = b.per
        np.testing.assert_array_equal(a.typ[r[0] * per:], b.typ)


def test_volume_by_price_by_hand(studies, market):
    s = studies["h4"]
    c = charts.chart(market[1], s.spec, fine=False)
    t, i = (x[len(x) // 2] for x in np.nonzero(s.use & (s.volume_at > 0).any(axis=2)))
    rows = slice((t + 1) * c.per - 20 * c.per, (t + 1) * c.per)
    width = 0.5 * lv.median_range(c)[t, i]
    k = np.floor((c.typ[rows, i] - np.log(c.close[t, i])) / width) + 12
    v = c.units[rows, i]
    want = [v[k == j].sum() / v.sum() for j in range(24)]
    np.testing.assert_allclose(s.volume_at[t, i], want, atol=1e-3)


# -------------------------------------------------------------------------------- the patterns
SCALED = ["flag", "pennant", "cup", "double_bottom", "triangle", "triple_bottom",
          "inverse_head_shoulders", "rounding_bottom", "rectangle", "symmetrical_triangle",
          "falling_wedge", "channel_down", "hammer", "engulfing", "morning_star",
          "three_soldiers", "selling_climax"]


def test_without_a_stretch_the_patterns_are_the_parents(studies):
    c = studies["h4"].chart
    one = np.ones(c.close.shape)
    got = shapes.detect(c, one)
    want = {**pt.shapes(c), **lib.detect(c)}
    seen = 0
    for n in shapes.SHAPES:
        # the parent has no pattern before the usual range is known in fewer cases than here
        np.testing.assert_array_equal(got[n][120:], want[n][120:], err_msg=n)
        seen += want[n].any()
    assert seen >= 28


def test_every_signal_is_the_parents_on_the_stretched_chart(studies):
    """The other way round: the parent's detector, unchanged, on the chart stretched for that one
    bar, has to give the same answer for signals and for near misses."""
    s, checked = studies["d1"], 0
    c = s.chart
    shaped = SCALED[:12]
    for n in shaped:
        t, i = np.nonzero(s.hits[n] & s.use)
        for k in range(0, len(t), max(1, len(t) // 6)):
            b = shapes.stretched(c, t[k], i[k], s.k[t[k], i[k]])
            got = {**pt.shapes(b), **lib.bullish(b)}
            for q in shaped:
                assert bool(got[q][-1, 0]) == bool(s.hits[q][t[k], i[k]]), (n, q)
            checked += 1
    assert checked > 20


def test_patterns_do_not_depend_on_how_much_a_coin_moves(studies):
    """A coin that moves three times as much (log prices times three) has the same shapes."""
    c = studies["d1"].chart
    big = pt.Bars(c.days, *(np.exp(3 * np.log(x.astype(float) / 10)) for x in (
        c.open, c.high, c.low, c.close)), c.volume, c.close)
    base = pt.Bars(c.days, *(x.astype(float) for x in (c.open, c.high, c.low, c.close)), c.volume,
                   c.close)
    a, b = shapes.detect(base), shapes.detect(big)
    lost = lib.detect(big)
    for n in SCALED[:12]:
        same = (a[n] & b[n]).sum() / max((a[n] | b[n]).sum(), 1)
        assert same > 0.97 or (a[n] | b[n]).sum() < 5, (n, same)
    assert lost["rounding_bottom"].sum() != b["rounding_bottom"].sum()   # the parent's rule changes


def test_twins_read_the_chart_upside_down(studies):
    c, k = studies["h4"].chart, studies["h4"].k
    up, down = shapes.detect(c, k), shapes.detect(lib.inverted(c), k)
    for twin, own in lib.TWINS.items():
        np.testing.assert_array_equal(up[twin], down[own], err_msg=twin)


def test_support_broken_downward_mirrors_the_break(studies):
    s = studies["h4"]
    c, z = s.chart, s.zones
    m = lv.Zones(-z.high, -z.low, -z.side)
    np.testing.assert_array_equal(shapes.break_down(c, z),
                                  lv.level_signals(lib.inverted(c), m)["break"])
    assert s.hits["break_down"].sum() > 50


def test_anchor_points_are_bars_of_the_chart(studies):
    s, seen = studies["h4"], 0
    for n in shapes.SHAPES:
        t, i = np.nonzero(s.hits[n] & s.use)
        if len(t):
            a = shapes.anchors(s.chart, n, int(t[-1]), int(i[-1]), float(s.k[t[-1], i[-1]]))
            assert max(a.values()) == a["signal"] == t[-1] and min(a.values()) >= 0
            seen += 1
    assert seen > 25


# -------------------------------------------------------------------------------- no look-ahead
@pytest.mark.parametrize("size", ["h4", "d1"])
def test_nothing_known_at_t_changes_with_later_data(studies, others, size):
    a, b = studies[size], others[size]
    n = int(a.days.searchsorted(CHANGED, side="right"))
    assert (a.chart.close[n:] != b.chart.close[n:]).any()
    np.testing.assert_array_equal(a.use[:n], b.use[:n])
    np.testing.assert_array_equal(a.k[:n], b.k[:n])
    for k in a.hits:
        np.testing.assert_array_equal((a.hits[k] & a.use)[:n], (b.hits[k] & b.use)[:n], err_msg=k)
        np.testing.assert_array_equal(a.events[k][:n], b.events[k][:n], err_msg=k)
        assert (a.hits[k] != b.hits[k]).any() or a.hits[k].sum() < 30, k
    for k in a.groups:
        np.testing.assert_array_equal(a.groups[k][:n], b.groups[k][:n], err_msg=k)
    for k in a.marks:
        np.testing.assert_array_equal(a.marks[k][:n], b.marks[k][:n], err_msg=k)
    for x, y in ((a.range.length, b.range.length), (a.range.top, b.range.top),
                 (a.zones.low, b.zones.low), (a.zones.high, b.zones.high),
                 (a.volume_at, b.volume_at), (a.span, b.span), (a.world.x, b.world.x),
                 (a.frame.cls, b.frame.cls), (a.frame.beta, b.frame.beta)):
        np.testing.assert_array_equal(x[:n], y[:n])
    np.testing.assert_allclose(a.world.more[:n], b.world.more[:n], atol=1e-6)


def test_every_detector_forgets_the_bars_after_its_own_signal(studies):
    """Up to 40 signals of every rule and 200 other bars, each a column of its own: 400 bars to t
    and 30 after it. With those 30 replaced nothing up to t may move, neither a signal nor a near
    miss."""
    back, ahead, rng = 400, 30, np.random.default_rng(8)
    for s in studies.values():
        c, cells = s.chart, set()
        good = s.use.copy()
        good[:back], good[-ahead - 1:] = False, False
        for hit in s.hits.values():
            t, i = np.nonzero(hit & good)
            k = rng.permutation(len(t))[:40]
            cells |= set(zip(t[k].tolist(), i[k].tolist(), strict=True))
        t, i = np.nonzero(good)
        k = rng.choice(len(t), 200, replace=False)
        t, i = np.array(sorted(cells | set(zip(t[k].tolist(), i[k].tolist(), strict=True)))).T
        rows = np.arange(-back + 1, ahead + 1)[:, None] + t
        tab = {k: getattr(c, k)[rows, i].astype(float) for k in (
            "open", "high", "low", "close", "volume", "quote", "net", "share")}
        n, m = ahead, len(t)
        other = {k: v.copy() for k, v in tab.items()}
        move = np.exp(np.cumsum(rng.normal(0, 0.05, (n, m)), axis=0) + rng.choice([-1, 1], m))
        for k in ("open", "high", "low", "close"):
            other[k][back:] *= move
        for k in ("volume", "quote"):
            other[k][back:] *= np.exp(rng.normal(1, 1, (n, m)))
        other["share"][back:] = rng.random((n, m))
        other["net"][back:] = other["quote"][back:] * (2 * other["share"][back:] - 1)
        got = []
        for x in (tab, other):
            b = charts.Chart(c.days[:back + ahead], *(x[k] for k in (
                "open", "high", "low", "close", "volume")), x["close"], quote=x["quote"],
                net=x["net"], share=x["share"])
            use = np.zeros(b.close.shape, dtype=bool)
            use[back - 25: back + ahead] = True
            use &= np.isfinite(b.close)
            z, r = lv.zones(b, use), tg.in_range(b)
            got.append({**shapes.detect(b), **lv.level_signals(b, z),
                        "break_down": shapes.break_down(b, z), "low": z.low, "high": z.high,
                        "length": r.length, "top": r.top, "bottom": r.bottom,
                        "k": shapes.stretch(b),
                        **{f"mark {k}": v for k, v in study.marks(b).items()}})
        for k in got[0]:
            np.testing.assert_array_equal(got[0][k][:back], got[1][k][:back], err_msg=k)
        seen = [k for k in shapes.SHAPES if got[0][k][back - 1].any()]
        assert len(seen) >= 24


@pytest.mark.parametrize("size", ["h1", "h4", "d1"])
def test_inputs_at_random_times_ignore_later_data(size):
    """Everything the networks and E0 read, the 1-hour charts of the pre-training included, with all
    later prices, volumes and sides replaced at three random half-hours."""
    w, rng = fake.world(33, COINS, "2021-02-01", "2021-08-31"), np.random.default_rng(12)
    a = study.prepare(charts.market(w, cols=np.arange(COINS)), spec(size, 30), where=CPU,
                      rules=size != "h1")
    for _ in range(3):
        when = pd.Timestamp("2021-06-01") + pd.Timedelta(minutes=30 * int(rng.integers(48 * 80)))
        b = study.prepare(changed_after(w, when), spec(size, 30), where=CPU, rules=size != "h1")
        n = int(a.days.searchsorted(when, side="right"))
        np.testing.assert_array_equal(a.world.use[:n], b.world.use[:n])
        t, i = np.nonzero(a.world.use[n - 12: n])
        assert len(t) > 20
        tt, ii = torch.as_tensor(t + n - 12), torch.as_tensor(i)
        for signed in (True, False):
            for x, y in zip(*(z.world.tape.engine(tt, ii, signed) for z in (a, b)), strict=True):
                torch.testing.assert_close(x, y, atol=1e-4, rtol=1e-4)


def test_no_window_begins_before_the_first_bar(studies):
    """A negative row would wrap round to the end of the table, that is to later data."""
    for s in studies.values():
        assert not s.use[: charts.LOOK_BACK - 1].any() and s.use.any()


@pytest.mark.parametrize("size", ["h4", "d1"])
def test_the_networks_inputs_end_at_t(studies, others, size):
    a, b = studies[size].world, others[size].world
    n = int(a.days.searchsorted(CHANGED, side="right"))
    t, i = np.nonzero(a.use[n - 12: n])
    tt, ii = torch.as_tensor(t + n - 12), torch.as_tensor(i)
    for x, y in zip(a.tape.engine(tt, ii), b.tape.engine(tt, ii), strict=True):
        assert torch.isfinite(x).all()
        torch.testing.assert_close(x, y, atol=1e-5, rtol=1e-5)
    late = torch.full_like(tt, n + 3)
    assert not torch.equal(a.tape.engine(late, ii)[0], b.tape.engine(late, ii)[0])


def test_inputs_by_hand(studies):
    s = studies["h4"]
    c = s.chart
    t, i = (x[len(x) // 2] for x in np.nonzero(s.world.use & (s.range.length >= 15)))
    bars, fine, extra = (x[0].numpy() for x in s.world.tape.engine(torch.tensor([t]),
                                                                  torch.tensor([i])))
    assert bars.shape == (11, 60) and fine.shape == (8, 80) and extra.shape == (24 + 3 + 6 + 12,)
    np.testing.assert_allclose(bars[8], 2 * c.share[t - 59: t + 1, i] - 1, atol=1e-6)
    np.testing.assert_allclose(bars[9], c.late[t - 59: t + 1, i], atol=1e-6)
    n = s.range.length[t, i]
    own = slice(t - n + 1, t + 1)
    want = np.r_[np.zeros(60 - n), np.cumsum(c.net[own, i]) / c.quote[own, i].sum()]
    np.testing.assert_allclose(bars[10], want, atol=1e-5)
    np.testing.assert_allclose(fine[7], (2 * c.h_share[t - 9: t + 1, i] - 1).ravel(), atol=1e-6)
    assert inputs.balances(c, s.range)["range"][t, i] == pytest.approx(want[-1], abs=1e-5)


def test_the_engine_without_signed_volume_does_not_see_it(studies, market):
    w, _ = market
    source = copy.copy(w.fine_spot)
    source.tables = {k: v.copy() for k, v in source.tables.items()}
    source.tables["buy"] = source.tables["quote"] * np.random.default_rng(3).random(
        source.tables["quote"].shape).astype(np.float32)
    m = charts.market(wd.World(source.hourly(), None, w.assets, w.rf, w.usdt, {},
                               fine_spot=source), cols=np.arange(COINS))
    a, b = studies["h4"].world, study.prepare(m, spec("h4", 30), where=CPU).world
    t, i = np.nonzero(a.use)
    tt, ii = torch.as_tensor(t[-200:]), torch.as_tensor(i[-200:])
    for reader, same in ((nets.MINUS, True), (nets.ENGINE, False)):
        x, y = (reader.inputs(z.tape, tt, ii) for z in (a, b))
        assert all(torch.allclose(p, q, atol=1e-6) for p, q in zip(x, y, strict=True)) == same
    np.testing.assert_array_equal(learn.numbers(a, False), learn.numbers(b, False))
    assert (learn.numbers(a) != learn.numbers(b)).any()
    torch.manual_seed(1)
    one = nets.ENGINE.net()
    torch.manual_seed(1)
    assert all(torch.equal(p, q) for p, q in zip(one.parameters(), nets.MINUS.net().parameters(),
                                                 strict=True))


# --------------------------------------------------------------------------------- the answers
def test_answers_look_ahead_no_further_than_stated(studies, others):
    """Whatever a fit at the change may use is the same in both markets. Formation answers need
    signals of up to 21 bars later, so this covers the labels of every pattern."""
    for size in ("h4", "d1"):
        a, b = studies[size].world, others[size].world
        stop = int(a.days.searchsorted(CHANGED, side="right"))
        x, y = (walk.rows_before(w.y, w.use, learn.start_of(w), stop) for w in (a, b))
        np.testing.assert_array_equal(x.t, y.t)
        np.testing.assert_array_equal(x.y, y.y)
        assert x.t.max() < stop
        for k, reach in enumerate(tg.REACH):
            some = np.isfinite(x.y[:, k])
            assert not some.any() or x.t[some].max() + reach < stop
        late = walk.rows_before(a.y, a.use, stop - 20, stop + 40)
        other = walk.rows_before(b.y, a.use & b.use, stop - 20, stop + 40)
        assert not np.array_equal(late.y, other.y)          # and without the gap they differ


def test_answers_by_hand(studies):
    s = studies["h4"]
    c, y = s.chart, s.world.y
    hit = s.hits["base"]
    col = y.column(tg.COLUMNS.index("base_10"))
    t, i = np.nonzero(np.isfinite(col))
    for k in np.random.default_rng(1).choice(len(t), 50):
        assert col[t[k], i[k]] == hit[t[k] + 1: t[k] + 11, i[k]].any()
    kind = y.column(walk.EXIT)
    t, i = np.nonzero(np.isfinite(kind) & (s.range.length > 0))
    for k in np.random.default_rng(2).choice(len(t), 50):
        path = c.bar.level[t[k] + 1: t[k] + 22, i[k]]
        up, down = path > s.range.top[t[k], i[k]], path < s.range.bottom[t[k], i[k]]
        first = [np.argmax(x) if x.any() else 99 for x in (up, down)]
        want = tg.NONE if min(first) == 99 else (tg.UP if first[0] < first[1] else tg.DOWN)
        assert kind[t[k], i[k]] == want
    idle = [tg.COLUMNS.index(tg.FORMED[k]) for k in inputs.IDLE]
    assert len(idle) == 6 and np.isnan(y.data[:, idle]).all()


# ------------------------------------------------------------------------------------ the fits
def test_a_month_takes_in_only_what_is_known(studies):
    w = studies["h4"].world
    a, b = learn.begins(w.days, 2022, 1), learn.begins(w.days, 2022, 2)
    rows = learn.month_rows(w, learn.start_of(w), a, b, 1)
    new = rows.t >= a - learn.GAP
    assert rows.t.max() < b and (~new).sum() == 3 * new.sum()
    for k, reach in enumerate(tg.REACH):
        some = np.isfinite(rows.y[:, k])
        assert not some.any() or rows.t[some].max() + reach < b
    assert w.days[a] == pd.Timestamp("2022-01-01")          # the midnight signal opens the year
    assert learn.GAP == 31


@pytest.fixture(scope="module")
def forecasts(studies, others):
    """Small networks and plain numbers on both markets, on the processor so that they repeat."""
    out = []
    for s in (studies, others):
        worlds = {k: v.world for k, v in s.items()}
        first = learn.pretrain([(nets.ENGINE, [1])], lambda w=worlds["h4"]: w, CPU, None, SMALL,
                               calibrate.quiet)
        one = learn.networks(nets.ENGINE, first["engine"], worlds, [1], None, SMALL,
                             calibrate.quiet)
        out.append((one, {k: learn.plain(w, True, [0]) for k, w in worlds.items()}))
    return out


def test_no_forecast_changes_with_later_data(studies, forecasts):
    """Pre-training, January fit, monthly updates and the plain numbers. The change comes on
    10 February: nothing before it may move, and the update of 1 March must."""
    (a, a0), (b, b0) = forecasts
    for size in ("h4", "d1"):
        n = int(studies[size].days.searchsorted(CHANGED, side="right"))
        for x, y in ((a[size].z, b[size].z), (a0[size], b0[size])):
            before = x.t < n
            assert before.sum() > 100 and np.isfinite(x.data[before][:, learn.UP]).all()
            one, two = x.data[before], y.data[: before.sum()]
            np.testing.assert_allclose(one, two, atol=1e-5)
        # January to April (the bar that ends at the first midnight of May opens a fifth stretch)
        states = [[next(iter(s[2].values())).state_dict() for s in x[size].nets[:4]]
                  for x in (a, b)]
        same = [all(torch.allclose(p[k].float(), q[k].float(), atol=1e-6) for k in p)
                for p, q in zip(*states, strict=True)]
        assert same == [True, True, False, False]


def test_the_daily_engine_starts_from_the_four_hour_one(studies, monkeypatch):
    begun = []
    real = walk.fit_nets

    def spy(reader, w, first, stop, seeds, starts, *a):
        begun.append(starts)
        return real(reader, w, first, stop, seeds, starts, *a)
    monkeypatch.setattr(walk, "fit_nets", spy)
    worlds = {k: v.world for k, v in studies.items()}
    got = learn.networks(nets.ENGINE, None, worlds, [1], None, {**SMALL, "updates": False},
                         calibrate.quiet)
    assert begun[0] is None
    a, b = begun[1][1].state_dict(), got["h4"].nets[0][2][1].state_dict()
    assert all(torch.equal(a[k], b[k]) for k in b)


def test_later_seeds_start_from_the_three_pre_trained_ones(studies, monkeypatch):
    begun, small = [], {**SMALL, "updates": False}

    def stop(reader, w, first, stop_, seeds, starts, *a):
        begun.append(starts)
        raise RuntimeError("seen")
    monkeypatch.setattr(walk, "fit_nets", stop)
    monkeypatch.setattr(pm, "train", lambda *a, **k: (nets.ENGINE.net(SMALL),
                        {"epochs": 1}))
    w, both = studies["h4"].world, [(nets.ENGINE, CONFIG["walk"]["seeds"]),
                                    (nets.MINUS, CONFIG["walk"]["seeds_minus"])]
    first = learn.pretrain(both, lambda: w, CPU, None, small, calibrate.quiet)
    assert {k: list(v[2022]) for k, v in first.items()} == {"engine": [1, 2, 3],
                                                            "engine_minus": [1, 2]}
    first = {k: {2022: {q: q for q in v[2022]}} for k, v in first.items()}
    for reader, seeds in both:
        with pytest.raises(RuntimeError, match="seen"):
            learn.networks(reader, first[reader.name], {"h4": w}, seeds, None, small,
                           calibrate.quiet)
    assert begun == [{1: 1, 2: 2, 3: 3, 4: 1, 5: 2}, {1: 1, 2: 2}]


def test_finished_fits_are_kept(studies, tmp_path, monkeypatch):
    worlds = {"d1": studies["d1"].world}

    def go(cut):
        shelf = learn.Shelf(tmp_path, "crypto_archive@12345678")
        first = learn.pretrain([(nets.MINUS, [1])], cut, CPU, shelf, SMALL, calibrate.quiet)
        return learn.networks(nets.MINUS, first["engine_minus"], worlds, [1], shelf, SMALL,
                              calibrate.quiet)["d1"]
    a = go(lambda: worlds["d1"])
    # the months' networks lie on the disk, and one read back tells what was told
    for first, stop, kept in a.nets:
        assert all(isinstance(x, tuple) for x in kept.own.values())
        t, i = np.nonzero(worlds["d1"].use[first:stop])
        z = pm.to_probabilities(pm.predict(nets.MINUS, kept[1], worlds["d1"].tape, t + first, i))
        np.testing.assert_allclose(a.z[t + first, i], z, atol=1e-5)
    monkeypatch.setattr(pm, "train", None)                  # would fail if called again
    monkeypatch.setattr(nets, "update", None)
    b = go(None)                                            # nor are the 1-hour charts cut again
    np.testing.assert_array_equal(a.z.data, b.z.data)
    names = {p.name for p in tmp_path.iterdir()}
    assert all("12345678" in n for n in names) and len(names) == 6   # start, January, 4 updates


def test_the_plain_numbers_learn_an_exit(studies, forecasts):
    s, z = studies["h4"], forecasts[0][1]["h4"]
    rows, y = learn.test_rows(s.days), ev.exit_up(s)
    inside = s.world.use & (s.range.length > 0)
    err = ev.brier(ev.column(z, "exit_up"), y, rows, inside)
    flat = ev.brier(np.full(y.shape, np.nanmean(y[: rows[0]][inside[: rows[0]]])), y, rows, inside)
    assert np.nanmean(err) < np.nanmean(flat)
    p = z.data[:, learn.UP: learn.UP + 3]
    np.testing.assert_allclose(p.sum(axis=1), 1, atol=1e-5)


# ---------------------------------------------------------------------------------- the readings
def test_costs_and_e1_by_hand(studies):
    s, f = studies["h4"], studies["h4"].frame
    t, i = (x[len(x) // 2] for x in np.nonzero(s.use & np.isfinite(f.f(5))))
    c = s.chart
    assert f.f(5)[t, i] == pytest.approx(c.close[t + 6, i] / c.close[t + 1, i] - 1, abs=1e-5)
    others_ = np.flatnonzero(f.use[t] & (f.cls[t] == f.cls[t, i]) & np.isfinite(f.f(5)[t]))
    others_ = others_[others_ != i]
    if len(others_):
        assert f.e1(5)[t, i] == pytest.approx(f.f(5)[t, i] - f.f(5)[t, others_].mean(), abs=1e-5)
    hs = c.bar.hs
    assert f.round_trip(5)[t, i] == pytest.approx(0.002 + hs[t + 1, i] + hs[t + 6, i], abs=1e-6)
    one_hour = study.one_hour_later(s, 5)
    b = s.market.bars
    r = int(b.times.get_loc(c.days[t]))
    assert one_hour[t, i] == pytest.approx(b.open[r + 22, i] / b.open[r + 2, i] - 1, abs=1e-4)


def test_a_slice_pays_for_what_changes(studies):
    s = studies["h4"]
    rows = np.arange(600, 620)
    w = np.zeros((20, COINS))
    w[:, 0] = 1.0
    w[10:, 0], w[10:, 1] = 0.5, 0.5
    cost = s.frame.cost_side()[rows]
    got = ev.paid(s, w, rows, 5)
    np.testing.assert_allclose(got[:5], cost[:5, 0])        # bought new
    np.testing.assert_allclose(got[5:10], 0)                # kept
    np.testing.assert_allclose(got[10:15], 0.5 * cost[10:15, 0] + 0.5 * cost[10:15, 1])
    np.testing.assert_allclose(got[15:], 0)


def test_a_slice_without_a_successor_pays_its_sale(studies):
    """Nothing is picked at the moment that would take over: the coins are sold all the same."""
    s, rows = studies["h4"], np.arange(600, 620)
    w = np.zeros((20, COINS))
    w[:7, 0] = 1.0                                          # from row 7 on nothing is in a range
    cost = s.frame.cost_side()[rows][:, 0]
    got = ev.paid(s, w, rows, 5)
    np.testing.assert_allclose(got[:2], cost[:2])           # handed over to rows 5 and 6
    np.testing.assert_allclose(got[2:5], cost[2:5] + cost[7:10])
    np.testing.assert_allclose(got[5:7], cost[10:12])       # taken over, then sold
    assert np.isnan(got[7:]).all()


def test_picks_and_the_early_product(studies):
    s = studies["h4"]
    z = learn.empty(s.world).z
    z.data[:] = np.random.default_rng(0).random(z.data.shape)
    rows = learn.test_rows(s.days)
    inside = s.world.use & (s.range.length > 0)
    top = ev.picks(ev.column(z, "exit_up"), rows, inside, 0.2)
    n = inside[rows].sum(axis=1)
    want = np.where(n >= 10, np.maximum((n * 0.2).astype(int), 1), 0)
    np.testing.assert_array_equal(top[rows].sum(axis=1), want)
    assert not (top & ~inside).any()
    rare = learn.rare(s.world)
    names = ev.members("range", rare)
    assert "in_range_10" not in names
    p = 1 - np.prod([1 - ev.column(z, k) for k in names], axis=0)
    np.testing.assert_allclose(ev.some_member(z, names)[rows], p[rows], rtol=1e-4)


def test_random_picks_earn_nothing_before_and_lose_after_costs(studies):
    s = studies["h4"]
    got = {k: learn.empty(s.world) for k in ("engine", "minus")}
    rng = np.random.default_rng(4)
    for v in got.values():
        v.z.data[:] = rng.random(v.z.data.shape)
        v.first.data[:] = rng.random(v.first.data.shape)
    cells = learn.empty(s.world).z
    cells.data[:] = rng.random(cells.data.shape)
    got |= {"E0": cells, "E0_minus": cells}
    r = ev.engine_results(s, got, learn.rare(s.world))
    assert {k for k in r if not k.startswith("X_")} == {
        "E2_h4", "E3_h4", "S_h4", "F_h4_continuation", "F_h4_reversal", "F_h4_range"}
    assert r["E2_h4"].samples[0].estimate() < r["E2_h4"].more["before_costs"]
    assert abs(r["S_h4"].samples[0].estimate()) < 0.01
    x = r["X_h4_balance_in_E0"].samples[0]
    assert x.estimate() == 0                                # the same forecast twice


def test_trees_in_the_place_of_the_networks_give_every_reading(studies):
    """The path of the noise check at real size and of the trees shown beside the engine."""
    s = studies["h4"]
    got, rare = calibrate.cheap(s)
    r = ev.engine_results(s, got, rare)
    want = {t.name for t in (*settings.engine_tests("h4"), *settings.geometry_tests("h4"))
            if "forming" not in t.name}                     # E0 has no formation here: no reading
    assert set(r) == want
    assert got["E0_minus"].data.shape[1] == learn.FEW < got["E0"].data.shape[1]


def test_drawn_deals_agree_with_the_closed_form(studies):
    """Picks that pay, dealt 2,000 times: mean and deviation as computed over all deals, costs
    included. The drawn p then stands in the place of the computed one."""
    from crypto_base import stats

    s, rows = studies["h4"], learn.test_rows(studies["h4"].days)
    top = np.zeros(s.use.shape, dtype=bool)
    rng = np.random.default_rng(2)
    top[rows] = s.use[rows] & (rng.random((len(rows), COINS)) < 0.3)
    with stats.dealing(2000):
        x, _ = ev.held_sample(s, rows, top[rows], None, s.frame.use[rows], 5)
    mu, sd = x.placebo()
    assert mu < 0                                           # the dealt picks pay too
    assert x.dealt().mean() == pytest.approx(mu, abs=4 * sd / np.sqrt(2000))
    assert x.dealt().std() == pytest.approx(sd, rel=0.1)
    t = {q.name: q for q in settings.rule_tests("h4")}
    f = ev.table({k: ev.rule(s, q) for k, q in t.items()}, {"h4": s}, list(t.values()), 200)
    names = ["R1_h4_base", "G_h4_range"]
    f[["deal_up", "deal_down", "boot_up", "boot_down"]] = 1.0
    f.loc[f["test"].isin(names), ["deal_up", "boot_up"]] = 0.01
    f["same_volatility"] = 7.0
    g = ev.confirm(f, {"h4": s}, {}, {}, 200)
    asked = g["test"].isin(names)
    assert g.loc[asked, "p_deals"].notna().all() and g.loc[~asked, "p_deals"].isna().all()
    assert (g.loc[asked, "p"] == g.loc[asked, "p_deals"]).all()
    assert (g["same_volatility"] == 7.0).all()              # not computed again, not lost
    with stats.dealing(2000):
        r = ev.rule(s, t["R1_h4_base"])
    d, drawn, est = ev.decided(r, s, 200, 1), r.samples[0].dealt(), r.samples[0].estimate()
    both = [(1 + (k * q.dealt() >= k * q.estimate()).sum()) / 2001 for q in r.samples
            for k in (1, -1)]
    assert d["deal_up"] == pytest.approx(max(both[0], both[2]))
    assert d["deal_down"] == pytest.approx(max(both[1], both[3]))
    assert len(drawn) == 2000 and np.isfinite(est)


def test_which_tests_get_their_deals_drawn():
    """The map's rule: a computed p below 0.2 in a direction that is asked for, unless the bootstrap
    alone keeps that direction out of any set."""
    f = pd.DataFrame([
        ("both_near", "price", 0, .15, .9, .04, .9), ("both_down", "price", 0, .9, .15, .9, .04),
        ("both_boot", "price", 0, .01, .9, .06, .9), ("one_near", "price", 1, .15, .9, .09, .9),
        ("one_boot", "price", 1, .01, .9, .11, .9), ("one_down", "price", 1, .9, .01, .9, .01),
        ("far", "price", 0, .25, .9, .01, .9), ("shape", "geometry", 1, .0, .9, .01, .9)],
        columns=["test", "control", "sided", "deal_up", "deal_down", "boot_up", "boot_down"])
    assert ev.to_confirm(f) == {"both_near", "both_down", "one_near"}
    assert ev.to_confirm(f[["test", "control"]]) == set()


def test_early_and_waiting_are_paired_and_trade_the_same_patterns(studies):
    from crypto_base import stats

    s, rows, rng = studies["h4"], learn.test_rows(studies["h4"].days), np.random.default_rng(6)
    z = learn.empty(s.world).z
    z.data[:] = rng.random(z.data.shape)
    t = next(x for x in settings.engine_tests("h4") if x.name == "F_h4_reversal")
    rare = sorted({*learn.rare(s.world), "hammer_10", "engulfing_10"})
    r = ev.early_result(s, t, z, rare, rows)
    own = [n[:-3] for n in ev.members("reversal", rare)]
    assert own and "hammer" not in own and [f"{k}_10" for k in own] == r.more["members"]
    assert not (r.other & ~np.logical_or.reduce([s.hits[k] for k in own])).any()
    assert r.other.sum() < s.groups["reversal"].sum()       # the rare ones are gone from it
    assert np.isfinite(r.more["against_every_pattern"])
    # by hand: a difference inside every week with both, weighted by the smaller arm, ten at most
    unit, total, weight = ev.clock(s).unit, 0.0, 0.0
    for k, x in zip(("e1", "eb"), r.samples, strict=True):
        e, total, weight = ev.after_round_trip(s, k), 0.0, 0.0
        for u in np.unique(unit[rows]):
            v = [e[rows][unit[rows] == u][m[rows][unit[rows] == u]] for m in (r.picks, r.other)]
            v = [q[np.isfinite(q)] for q in v]
            n = min(10, *(len(q) for q in v))
            total, weight = total + n * (v[0].mean() - v[1].mean() if n else 0), weight + n
        assert x.arms == 1 and x.estimate() == pytest.approx(total / weight, abs=1e-6)
    # the drawn deals and the closed form agree
    with stats.dealing(2000):
        y = ev.early_result(s, t, z, rare, rows).samples[0]
        assert stats.deals_wanted() == 2000
    mu, sd = r.samples[0].placebo()
    assert y.estimate() == r.samples[0].estimate()
    assert y.dealt().mean() == pytest.approx(mu, abs=4 * sd / np.sqrt(2000))
    assert y.dealt().std() == pytest.approx(sd, rel=0.1)


def test_the_engine_needs_the_reading_net_of_the_market_too(studies, monkeypatch):
    """Picks of high beta in a rising market gain on their class and not net of beta: no pass."""
    s = studies["h4"]
    got = {k: learn.empty(s.world) for k in ("engine", "minus")}
    rng = np.random.default_rng(4)
    for v in got.values():
        v.z.data[:], v.first.data[:] = rng.random(v.z.data.shape), rng.random(v.first.data.shape)
    names = {t.name for t in settings.engine_tests("h4")}
    r = ev.engine_results(s, got, learn.rare(s.world), names)
    assert set(r) == names and all(len(x.samples) == 2 for x in r.values())
    good, bad = {1: 0.001, -1: 0.9}, {1: 0.4, -1: 0.6}
    for x in r.values():
        seen = iter([(good, good), (bad, good)])            # e1, then eb
        monkeypatch.setattr(ev.stats, "both_ways", lambda *a, q=seen, **k: next(q))
        assert ev.decided(x, s, 100, 1)["p"] == 0.4
    monkeypatch.undo()
    row = ev.row(r["E2_h4"], s, 100, 1)
    assert row["mean_e1"] == row["estimate"] and np.isfinite(row["mean_eb"])


def test_bitcoin_leaves_volume_in_its_zero_fee_months(market):
    _, m = market
    long_ = fake.world(5, COINS, "2021-06-01", "2023-06-30")
    m = charts.market(long_, cols=np.arange(COINS))
    s = study.prepare(m, spec("d1", 30), learn=False)
    a, b = (int(s.days.searchsorted(pd.Timestamp(x))) for x in ("2022-07-08", "2023-03-23"))
    assert m.btc >= 0 and s.no_btc[a:b, m.btc].all() and s.no_btc.sum() == b - a
    assert not s.events["break"][a:b, m.btc].any() and s.use[a:b, m.btc].any()


def test_planted_base_is_found():
    w = fake.world(21, 90, "2020-01-01", "2024-12-31", effects={"base": 0.03})
    s = study.prepare(charts.market(w), spec("h4", 30), learn=False)
    t = {x.name: x for x in settings.rule_tests("h4")}
    f = ev.table({k: ev.rule(s, x) for k, x in t.items()}, {"h4": s}, list(t.values()), 1000)
    f = f.set_index("test")
    assert f.loc["R1_h4_base", "in_set"] and f.loc["R1_h4_base", "direction"] == 1
    assert 0.015 < f.loc["R1_h4_base", "estimate"] < 0.04


def test_planted_accumulation_is_read_both_ways():
    signs = []
    for size in (0.04, -0.04):
        w = fake.world(22, 90, "2020-01-01", "2024-12-31", effects={"accumulation": size})
        s = study.prepare(charts.market(w), spec("h4", 30), learn=False)
        t = next(x for x in settings.rule_tests("h4") if x.of.get("mark") == "accumulation")
        got = ev.decided(ev.rule(s, t), s, 1000, 1)
        signs.append((got["p"] < 0.01, got["direction"]))
    assert signs == [(True, 1), (True, -1)]


# ------------------------------------------------------------------------------------ the words
def frame(**more) -> pd.DataFrame:
    rows = [{"test": t.name, "family": t.family, "size": t.size, "control": t.control, "p": 0.5,
             "direction": 1, "in_set": False, "steady": True} for t in settings.all_tests()]
    f = pd.DataFrame(rows).set_index("test")
    for k, v in more.items():
        for c, x in v.items():
            f.loc[k, c] = x
    return f.reset_index()


def test_geometry_decides_nothing_about_prices():
    sure = {n: {"in_set": True} for n in (t.name for t in settings.all_tests()
                                          if t.control == "geometry")}
    f = books.words(frame(**sure), pd.DataFrame(columns=["test", "pays", "adds"]))
    assert set(f.loc[f["control"] == "price", "verdict"]) == {"open"}
    assert set(f.loc[f["control"] == "geometry", "verdict"]) == {"described"}
    said = run_engine.falsifiers(f)
    assert said == run_engine.falsifiers(books.words(frame(), f.iloc[:0]))
    assert all(v for k, v in said.items() if k != "balance_reading")


def test_what_passes():
    pays = pd.DataFrame({"test": ["E2_h4", "E2_d1", "R1_h4_base", "F_h4_range"], "pays": True,
                         "adds": True})
    yes = {"in_set": True}
    f = books.words(frame(E2_h4=yes, E3_h4=yes, E2_d1=yes, R1_h4_base=yes, V_h4_break=yes,
                          R2_h4_accumulation={**yes, "direction": -1}, F_h4_range=yes,
                          G_h4_bearish=yes, V_h4_rejection={**yes, "direction": -1}), pays)
    v = f.set_index("test")["verdict"]
    assert v[["E2_h4", "E3_h4", "R1_h4_base", "F_h4_range"]].eq("passes").all()
    assert v["E2_d1"] == v["V_h4_break"] == "pattern without a tradable gain"
    # the return that follows counts, not the name: bearish patterns before gains can be bought, the
    # better arm of a contrast too; a signal before losses is a warning
    assert v["G_h4_bearish"] == v["R2_h4_accumulation"] == "pattern without a tradable gain"
    assert v["V_h4_rejection"] == "warning"
    pays.loc[len(pays)] = ["R2_h4_accumulation", True, True]
    assert books.words(f, pays).set_index("test")["verdict"]["R2_h4_accumulation"] == "passes"
    said = run_engine.falsifiers(f)                         # a pattern without a gain opens nothing
    assert said["balance_reading"] == {} and said["balance_tells_good_breaks_from_bad"]
    assert said["levels_matter"] and not said["patterns_say_something_about_prices"]
    paid = run_engine.falsifiers(books.words(f, pays))
    assert paid["balance_reading"] == {"R2_h4_accumulation": "exhausted"}
    assert not paid["balance_tells_good_breaks_from_bad"]
    assert not said["forecasting_the_break_pays"] and not said["early_beats_waiting"]


def test_the_better_arm_of_a_contrast_is_what_the_book_holds(market, studies, monkeypatch):
    s, held = studies["h4"], {}
    t = next(x for x in settings.rule_tests("h4") if x.of.get("mark") == "accumulation")
    r = ev.rule(s, t)
    monkeypatch.setattr(books.mb, "four_books", lambda *a: {"all_coins": books.path_of(r, s)})
    monkeypatch.setattr(books, "judged", lambda r, *a: held.update(picks=r.picks) or {
        "round_trips_a_year": 30, "longest_flat_days": 5})
    for way, own in ((1, r.picks), (-1, r.other)):
        f = pd.DataFrame([{"test": t.name, "family": "R2", "size": "h4", "control": "price",
                           "direction": way, "in_set": True, "steady": True}])
        out = books.of_passing(f, {t.name: r}, studies, market[0], 100)
        assert len(out) == 1 and np.array_equal(held["picks"], own)
    f["family"], f["direction"] = "V", -1                   # a single signal before losses
    assert not len(books.of_passing(f, {t.name: r}, studies, market[0], 100))


def test_a_book_that_loses_its_account_fails_without_stopping_the_run(monkeypatch):
    from bench.engine import Ruin

    def lost(*a, **k):
        raise Ruin(pd.Timestamp("2022-01-01"), "a book")
    monkeypatch.setattr(books, "through_bench", lost)
    assert books.booked(None, None, None, None, False, None) ["ruin"]
    held = pd.DataFrame({"test": ["R1_h4_base", "V_h4_break"], "pays": True, "adds": True,
                         "ruin": ["account lost", ""]})
    yes = {"in_set": True}
    v = books.words(frame(R1_h4_base=yes, V_h4_break=yes), held).set_index("test")["verdict"]
    assert v["R1_h4_base"] == "pattern without a tradable gain" and v["V_h4_break"] == "passes"
    assert books.chances({"round_trips_a_year": 23, "longest_flat_days": 60}) == {
        "often_enough": False, "never_long_flat": True}


def test_a_book_of_picks(market, studies):
    w, _ = market
    s = studies["d1"]
    t = next(x for x in settings.rule_tests("d1") if x.name == "R1_d1_base")
    path = books.path_of(ev.rule(s, t), s)
    assert path.entries > 10 and (path.exposure <= 1 + 1e-6).all()
    assert path.net().sum() < path.gross.sum()
    assert path.days[-1] <= pd.Timestamp("2022-05-01")


# ---------------------------------------------------------------------------------- the records
def test_a_record_holds_nothing_later(studies, others):
    a, b = studies["h4"], others["h4"]
    n = int(a.days.searchsorted(CHANGED, side="right"))
    t = n - 1
    i = int(np.flatnonzero(a.world.use[t])[0])
    x, y = (json.dumps(explain.record(s, t, i, ["sample"])) for s in (a, b))
    assert x == y
    one = json.loads(x)
    assert one["daily"]["dates"][-1] == one["day"] and len(one["daily"]["net"]) == 120
    assert np.shape(one["half_hours"]["share"]) == (10, 8)
    whole = np.array(one["profile"]["bought"]) + np.array(one["profile"]["sold"])
    np.testing.assert_allclose(whole, a.volume_at[t, i], atol=2e-3)
    torch.manual_seed(0)
    net = nets.ENGINE.net(SMALL)
    p, q = (explain.importance(nets.ENGINE, net, s.world.tape, t, i) for s in (a, b))
    np.testing.assert_allclose(p["daily"], q["daily"], atol=2e-3)
    np.testing.assert_allclose(p["daily_balance"], q["daily_balance"], atol=2e-3)
    assert np.shape(p["half_hours_balance"]) == (10, 8) and len(p["daily"]) == 60
    blind = explain.importance(nets.MINUS, net, a.world.tape, t, i)
    assert not np.any(blind["daily_balance"]) and not np.any(blind["half_hours_balance"])
    after = explain.later(a, t, i)
    assert min(after["dates"]) > one["day"] and len(after["close"]) == 21
    assert not {"exit", "outcome", "completed"} & set(one)
    assert explain.thumb(a, t, i) == explain.thumb(b, t, i)


def test_similar_charts_do_not_tell_what_came_next():
    """Later windows of the same coin whose 120 bars hold the 21 after t are no neighbours."""
    t = np.array([1000, 900, 1061, 1140, 1141, 1061, 500] + list(range(2000, 2020)))
    i = np.array([3, 3, 3, 3, 3, 4, 3] + [5] * 20)
    x = np.r_[np.zeros(7), np.full(20, 9.0)][:, None]
    near = explain.near_charts(x, t, i, 0)
    assert set(near[:4]) == {1, 4, 5, 6} and not {0, 2, 3} & set(near)


def test_coin_names():
    assert explain.coin("BTCUSDT/BTC/0") == "BTCUSDT" and explain.coin("SYN001") == "SYN001"
    assert explain.coin("LUNAUSDT/LUNA/1") == "LUNAUSDT-1"


# -------------------------------------------------------------------------------- what is refused
def test_the_locked_years_are_refused():
    for end in ("2025-01-01", "2026-12-24"):
        with pytest.raises(settings.LockedDates):
            run_engine.main(["--stage", "coverage", "--end", end])
        with pytest.raises(settings.LockedDates):
            tables.load(end)
    assert CONFIG["calibration"]["networks"]["updates"]     # the noise check moves month by month
    assert CONFIG["walk"]["test_years"] and calibrate.CAL["end"] <= settings.BASE["dev_end"]


def test_a_run_needs_a_frozen_plan_rulings_and_a_noise_check(tmp_path, monkeypatch):
    from bench import prereg

    with monkeypatch.context() as m:
        m.setattr(prereg, "frozen_path", lambda: tmp_path / "frozen.csv")         # as before it
        with pytest.raises(prereg.PreregError, match="not frozen"):
            run_engine.main(["--stage", "run"])
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (None, None))
    monkeypatch.setitem(CONFIG["open_points"], "O99", {"ruling": "", "now": "x"})
    with pytest.raises(SystemExit, match="not ruled"):
        run_engine.main(["--stage", "run"])
    with pytest.raises(SystemExit, match="not ruled"):
        run_engine.main(["--stage", "calibrate"])
    monkeypatch.setattr(run_engine, "need_rulings", lambda: None)
    monkeypatch.setattr(run_engine, "private", lambda: tmp_path)
    with pytest.raises(SystemExit, match="calibrate first"):
        run_engine.main(["--stage", "run"])
    note = {"code_state": settings.code_state(), "full": True, "complete": True, "passed": True}
    path = tmp_path / "calibration" / "calibration.json"
    for change, words in (({"code_state": "old"}, "other code"), ({"full": False}, "in full"),
                          ({"passed": False}, "failed")):
        run_engine.write(path, {**note, **change})
        with pytest.raises(SystemExit, match=words):
            run_engine.main(["--stage", "run"])
    run_engine.write(path, note)
    monkeypatch.setitem(settings.BASE, "data_version", "")
    with pytest.raises(SystemExit, match="data_version"):
        run_engine.main(["--stage", "run"])
    with pytest.raises(SystemExit, match="whole development period"):
        run_engine.main(["--stage", "run", "--end", "2023-12-31"])
    monkeypatch.setitem(CONFIG, "u0", 0.03)                 # an edit voids the noise check
    with pytest.raises(SystemExit, match="other code"):
        run_engine.main(["--stage", "run"])


def test_the_hash_covers_code_and_settings(monkeypatch):
    names = {(p.parent.name, p.name) for p in settings.files()}
    for want in (("tests_crypto_engine", "learn.py"), ("tests_chart_patterns", "library.py"),
                 ("crypto_base", "stats.py"), ("tests_crypto_map", "measure.py")):
        assert want in names
    key = settings.code_state()
    monkeypatch.setitem(CONFIG["open_points"]["O1_share_twice"], "ruling", "ok")
    assert settings.code_state() == key
    monkeypatch.setitem(settings.PARENT["patterns"]["flag"], "advance", 0.16)
    assert settings.code_state() != key


def markets(folder: Path, names: list, p: float = 0.5, enough: bool = True,
            found: tuple | bool = ("E2_h4", "E3_h4")) -> None:
    """Result files of made-up markets, as ``calibrate.one_panel`` leaves them."""
    cal = calibrate.CAL
    for j in calibrate.jobs({k: (cal[k]["panels"], cal[k].get("power_panels", 0))
                             for k in calibrate.PARTS}):
        if calibrate.job_name(j) not in names:
            continue
        tests = [t for s in settings.SIZES for t in (
            settings.rule_tests(s) if j["part"] == "rules" else
            (*settings.engine_tests(s), *settings.geometry_tests(s)))]
        pd.DataFrame([{"test": t.name, "control": t.control, "p": p, "enough": enough,
                       "in_set": j["effect"] == "balance" and t.name in (found or ()),
                       "estimate": 0.01, "error": 0.01, "events": 500,
                       "found_with_80": 0.01, "seconds": 1.0,
                       **{f"job_{k}": v for k, v in j.items()}} for t in tests]).to_csv(
            folder / f"{calibrate.job_name(j)}.csv", index=False)


def test_the_noise_check_passes_only_with_every_limit_evaluated(tmp_path):
    every, meta = calibrate.planned(), {"code_state": "x", "full": True}
    assert len(every) == len(set(every)) == 60 + 6 * 10 + 40 + 20 + 5

    def told(name, names, **more):
        (tmp_path / name).mkdir()
        markets(tmp_path / name, names, **more)
        return calibrate.summary(tmp_path / name, meta)
    good = told("good", every)
    assert good["passed"] and good["complete"] and not good["reasons"] and good["missing"] == 0
    # stopped in the third part: one market of it is there, the planted effect was never looked for
    some = [n for n in every if not n.startswith("networks")] + ["networks_3000"]
    got = told("stopped", some)
    assert not got["complete"] and not got["passed"] and got["missing"] == 24
    assert "the planted balance was not looked for" in got["reasons"]
    got = told("few", every, enough=False)                  # no p-value is no pass
    assert got["complete"] and not got["passed"] and len(got["reasons"]) == 3
    assert not told("nan", every, p=np.nan)["passed"]
    assert not told("blind", every, found=False)["passed"]
    apart = told("apart", every, found=("E2_h4", "E3_d1"))  # never both on one bar size
    assert apart["balance_found"] == 0 and not apart["passed"]
    assert told("daily", every, found=("E2_d1", "E3_d1"))["passed"]
    assert not told("loud", every, p=0.0001)["passed"]


def test_books_belong_to_code_and_data(monkeypatch):
    a, b = (books.shelf_name(f"crypto_archive@{x}") for x in ("11111111", "22222222"))
    assert a != b and settings.code_state()[:12] in a and "11111111" in a


def test_records_and_page_stay_out_of_the_repository(monkeypatch, tmp_path):
    from tests_crypto_engine.viewer import build

    monkeypatch.setattr(build, "in_temporary", lambda path: False)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    with pytest.raises(SystemExit, match="inside a repository"):
        explain.begin(Path(__file__).parent / "explain")
    assert not (Path(__file__).parent / "explain").exists()
