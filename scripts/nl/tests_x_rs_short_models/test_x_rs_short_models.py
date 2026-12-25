"""Tests on made-up data only: no feature and no fit sees a later day, the gaps, cross-fitting, the
readings on numbers worked out by hand, planted patterns the models must find, and the locks."""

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

from tests_x_rs_short_map import data as real  # noqa: E402
from tests_x_rs_short_map import evaluate as parent_ev  # noqa: E402
from tests_x_rs_short_map import fake  # noqa: E402
from tests_x_rs_short_map.test_x_rs_short_map import changed_after  # noqa: E402

from tests_x_rs_short_models import evaluate as ev  # noqa: E402
from tests_x_rs_short_models import features, run_models, walk  # noqa: E402
from tests_x_rs_short_models import models as md  # noqa: E402
from tests_x_rs_short_models.settings import CONFIG  # noqa: E402

pytestmark = pytest.mark.filterwarnings("ignore:Mean of empty slice")
H = 5
ARRAYS = ("x", "sector", "half", "daily", "vol", "fifth", "third", "noise")


def sample_of(g):
    return features.build(real.from_panel(g["prices"], g["extra"], g["minutes"]))


@pytest.fixture(scope="module")
def world():
    return fake.make(5, stocks=110, start="2016-01-04", end="2019-12-31", lead=0.01)


@pytest.fixture(scope="module")
def sample(world):
    return sample_of(world)


@pytest.fixture(autouse=True)
def no_register(monkeypatch):
    from bench import engine, registry

    def never(*a, **k):
        raise AssertionError("a registry row was written")
    monkeypatch.setattr(engine, "record_run", never)
    monkeypatch.setattr(registry, "record_run", never)
    monkeypatch.setattr(registry, "record_many", never)


@pytest.fixture
def tiny():
    with run_models.small():
        yield


# ------------------------------------------------------------------- nothing sees a later day
@pytest.mark.parametrize("t", [430, 700])
def test_no_feature_sees_a_later_day(world, sample, t):
    other = sample_of(changed_after(world, t))
    a, b = np.flatnonzero(sample.row <= t), np.flatnonzero(other.row <= t)
    np.testing.assert_array_equal(sample.stock[a], other.stock[b])
    assert sample.columns == other.columns
    for k in ARRAYS:
        np.testing.assert_array_equal(getattr(sample, k)[a], getattr(other, k)[b], err_msg=k)
    for k in sample.simple:
        np.testing.assert_array_equal(sample.simple[k][a], other.simple[k][b], err_msg=k)
    done = sample.row[a] + 1 + H <= t                   # outcomes complete by t do not move
    np.testing.assert_array_equal(sample.y[H][a][done], other.y[H][b][done])
    assert not np.array_equal(sample.y[H][a], other.y[H][b], equal_nan=True)


def test_no_fit_sees_the_test_period(world, sample, tiny):
    """Everything after the first test day is changed: the forecasts of that day do not move."""
    first = sample.days.searchsorted(pd.Timestamp("2019-01-01"))
    day = int(np.unique(sample.row[sample.row >= first])[0])
    other = sample_of(changed_after(world, day))
    got = []
    for s in (sample, other):
        data = md.Inputs(s, md.pick_device("cpu"))
        f = walk.fit(s, data, H, first, seeds=2)
        assert (s.row[f.rows] + 1 + H + H + 2 <= first).all()
        got.append((f.settings, walk.forecast(s, data, f, np.flatnonzero(s.row == day))))
    assert got[0][0] == got[1][0]
    assert set(got[0][1]) == set(walk.MODELS)
    for k in walk.MODELS:
        np.testing.assert_array_equal(got[0][1][k], got[1][1][k], err_msg=k)
        assert np.std(got[0][1][k]) > 0


@pytest.mark.parametrize("schedule", ["yearly", "quarterly", "monthly"])
def test_no_schedule_sees_a_later_day(world, sample, tiny, schedule):
    """The whole walk, the monthly updates included: forecasts up to a day in summer do not move
    when everything after it does."""
    day = int(np.unique(sample.row[sample.row >= sample.days.searchsorted(
        pd.Timestamp("2019-06-20"))])[0])
    other = sample_of(changed_after(world, day))
    runs = [walk.walk(s, H, tuple(dict.fromkeys(["yearly", schedule])), 1, device="cpu",
                      talk=False)[0][schedule] for s in (sample, other)]
    a, b = sample.row <= day, other.row <= day
    for k in walk.MODELS:
        assert np.isfinite(runs[0][k][a]).sum() > 1000
        # not bit for bit: a batch of forecasts also holds rows of later days
        np.testing.assert_allclose(runs[0][k][a], runs[1][k][b], atol=1e-6, err_msg=k)


def test_a_fit_without_the_gap_would_be_caught(world, sample, tiny, monkeypatch):
    """The control of the tests above: with training rows up to the test day they fail."""
    first = sample.days.searchsorted(pd.Timestamp("2019-01-01"))
    day = int(np.unique(sample.row[sample.row >= first])[0])
    other = sample_of(changed_after(world, day))
    monkeypatch.setattr(walk, "reach", lambda h: 1)
    got = []
    for s in (sample, other):
        f = walk.fit(s, md.Inputs(s, md.pick_device("cpu")), H, first, 1)
        got.append(walk.forecast(s, f.nets["M2"][0].data, f, np.flatnonzero(s.row == day)))
    for k in ("M0", "M2", "M3+"):
        assert np.abs(got[0][k] - got[1][k]).max() > 1e-4, k


@pytest.fixture(scope="module")
def two_years():
    """(world, sample, forecasts of M3 and M3+ in every schedule), test period 2019 to May 2020."""
    g = fake.make(8, stocks=90, start="2016-01-04", end="2020-05-29", lead=0.01)
    s = sample_of(g)
    return g, s, stacked_walk(s)


def stacked_walk(s):
    with run_models.small():
        return walk.walk(s, H, ("yearly", "quarterly", "monthly"), 1, which=("M3", "M3+"),
                         device="cpu", talk=False)[0]


@pytest.mark.parametrize("start", ["2019-01-01", "2019-04-01", "2019-08-01", "2019-10-01",
                                   "2020-01-01", "2020-04-01"])
def test_the_stacked_model_sees_nothing_later_at_any_refit(two_years, start):
    """Everything after the first test day of a refit is changed. Neither that day's forecast of
    M3+ nor any earlier one moves; later ones do."""
    g, s, base = two_years
    day = int(s.row[s.row >= s.days.searchsorted(pd.Timestamp(start))].min())
    other = sample_of(changed_after(g, day))
    got = stacked_walk(other)
    a, b = s.row <= day, other.row <= day
    for schedule in base:
        for k in ("M3", "M3+"):
            x, y = base[schedule][k], got[schedule][k]
            assert np.isfinite(x[s.row == day]).all()
            np.testing.assert_allclose(x[a], y[b], atol=1e-6, err_msg=f"{schedule} {k}")
            assert abs(np.nanmean(x[~a]) - np.nanmean(y[~b])) > 1e-6


@pytest.mark.parametrize("year", [2019, 2020])
def test_the_stacked_fit_ends_with_its_last_outcome(two_years, tiny, year):
    """Everything after the last outcome a fit may see is changed, the gap included: choices, M3's
    cross-fitted output and M3+'s weights stay the same."""
    g, s, _ = two_years
    first = s.days.searchsorted(pd.Timestamp(year, 1, 1))
    last = first - (H + 2)
    got = []
    for one in (s, sample_of(changed_after(g, last))):
        data = md.Inputs(one, md.pick_device("cpu"))
        f = walk.fit(one, data, H, first, 1, which=("M3", "M3+"))
        assert one.row[f.rows].max() + 1 + H <= last
        got.append((f.settings, data.extra.numpy()[f.rows], md.average(f.nets["M3+"], f.rows)))
    assert got[0][0] == got[1][0]
    np.testing.assert_allclose(got[0][1], got[1][1], atol=1e-6)
    np.testing.assert_allclose(got[0][2], got[1][2], atol=1e-6)


def test_training_uses_all_that_is_allowed(sample):
    end = 760
    rows = walk.training_rows(sample, H, end)
    assert sample.row[rows].max() + 1 + H <= end - (H + 2)
    assert sample.row[rows].max() + 5 + walk.reach(H) > end        # the next event day is too late
    early, late = walk.split(sample, H, rows)
    assert sample.row[early].max() + walk.reach(H) <= sample.row[late].min()
    days = np.unique(sample.row[rows])
    assert len(np.unique(sample.row[late])) == pytest.approx(len(days) / 5, abs=1)


def test_cross_fitting_leaves_out_the_block_and_its_neighbours(sample, tiny, monkeypatch):
    rows = walk.training_rows(sample, H, 760)
    last = np.flatnonzero(sample.row == sample.row[rows].max())
    seen = []

    class One:
        def __init__(self, far):
            self.far = far

        def predict(self, inside):
            seen.append((self.far, inside))
            return np.zeros(len(inside))

    monkeypatch.setattr(md, "fit_nets", lambda k, d, y, far, c, n, first_seed: [One(far)])
    at, value = walk.cross_fitted(sample, None, H, rows, {}, np.zeros(len(last)), last)
    assert len(seen) == 4 and (np.diff(at) > 0).all() and len(at) == len(value)
    for far, inside in seen:
        lo, hi = sample.row[inside].min(), sample.row[inside].max()
        before, after = sample.row[far][sample.row[far] < lo], sample.row[far][sample.row[far] > hi]
        assert len(before) + len(after) == len(far)
        assert not len(before) or before.max() + 1 + H < lo
        assert not len(after) or after.min() > hi + 1 + H


def test_a_forecast_before_the_gap_is_refused(sample, tiny):
    f = walk.Fitted(H, 700, np.arange(3), {}, ridge=lambda x: x[:, 0])
    with pytest.raises(ValueError):
        walk.forecast(sample, None, f, np.flatnonzero(sample.row < 700)[-5:])


def test_periods_cover_the_test_years_once(sample):
    first = sample.days.searchsorted(pd.Timestamp("2019-01-01"))
    for months, n in ((12, 1), (3, 4), (1, 12)):
        got = walk.periods(sample, months)
        assert len(got) == n and got[0][0] == first and got[-1][1] == len(sample.days)
        assert all(a[1] == b[0] for a, b in zip(got, got[1:], strict=False))


# ------------------------------------------------------------------------------- features
def test_the_target_is_the_rank_of_the_parents_outcome(world, sample):
    panel = real.from_panel(world["prices"], world["extra"], world["minutes"])
    f = parent_ev.forward(panel, parent_ev.valued(panel), H)
    day = np.unique(sample.row)[60]
    own = sample.row == day
    np.testing.assert_array_equal(sample.f[H][own], f[day, sample.stock[own]])
    ok = np.isfinite(sample.f[H][own])
    order = np.argsort(sample.f[H][own][ok])
    assert (np.diff(sample.y[H][own][ok][order]) >= 0).all()
    assert abs(sample.y[H][own][ok].mean()) < 1e-6
    # taking the eligible mean off, as the plan words it, does not change a rank
    minus = features.day_rank(sample.f[H][own] - np.nanmean(sample.f[H][own]), sample.row[own],
                              np.nan)
    np.testing.assert_allclose(minus, sample.y[H][own], atol=1e-6)


def test_features_without_minute_bars(world):
    g = {**world, "minutes": None}
    s = sample_of(g)
    assert (s.half == 0).all() and np.isfinite(s.x).all()
    assert (s.x[:, s.columns.index("no_steady_h_10")] == 1).all()
    assert (s.x[:, s.columns.index("steady_h_10")] == 0).all()


def test_the_lowest_third_can_be_taken_out_of_the_minute_part(world):
    panel = real.from_panel(world["prices"], world["extra"], world["minutes"])
    panel.notes["lowest third"] = "minute blocks not measurable"
    s = features.build(panel)
    low = s.third == 0
    assert (s.half[low] == 0).all() and (s.half[~low] != 0).any()


def test_sequence_holds_the_right_days(world, sample):
    panel = real.from_panel(world["prices"], world["extra"], world["minutes"])
    b = parent_ev.prepare(panel).base
    k = np.flatnonzero(sample.half[:, -1, -1] == 1)[500]
    t, i = sample.row[k], sample.stock[k]
    cut = CONFIG["sequence"]["cut"]
    want = np.clip(b.rel[t - 62: t + 1, i] / b.vol[t, i], -cut, cut)
    np.testing.assert_allclose(sample.daily[k], np.nan_to_num(want), atol=0.01)
    want = np.clip(b.hrel[t, i] / b.vol[t, i] * np.sqrt(real.K), -cut, cut)
    np.testing.assert_allclose(sample.half[k, -1, : real.K], want, atol=0.01)


# --------------------------------------------------------------------------------- models
def test_ridge_is_the_textbook_formula():
    rng = np.random.default_rng(0)
    x = rng.normal(size=(500, 3))
    y = x @ [0.5, 0, -0.2] + 1
    assert np.allclose(md.fit_ridge(x, y, 1e-12)(x), y)
    heavy = md.fit_ridge(x, y, 1e6)(x)
    assert np.allclose(heavy, y.mean(), atol=1e-4)


def toy(rows=6000, days=60):
    """A sample whose outcome depends on the last two half-hours of the ten sessions only."""
    rng = np.random.default_rng(3)
    s = 2 * real.K + 2
    half = np.zeros((rows, 10, s), dtype=np.float16)
    half[:, :, : real.K] = rng.normal(size=(rows, 10, real.K))
    row = np.repeat(np.arange(days) * 5 + 300, rows // days)
    late = half[:, :, real.K - 2: real.K].astype(float).sum(axis=(1, 2))
    y = features.day_rank(late + rng.normal(0, 6, rows), row).astype(float)
    zero = np.zeros(rows)
    x = rng.normal(size=(rows, 4)).astype(np.float32)
    return features.Sample(row, np.tile(np.arange(rows // days), days), x, list("abcd"),
                           zero.astype(int), half, np.zeros((rows, 63), dtype=np.float16), {}, {},
                           {}, {H: y}, zero, zero, zero, {}, zero, pd.DatetimeIndex([]), 100)


def test_the_sequence_net_reads_half_hours_and_the_dense_net_cannot():
    s = toy()
    data = md.Inputs(s, md.pick_device("cpu"))
    fit, test = np.flatnonzero(s.row < 500), np.flatnonzero(s.row >= 500)
    size = {"layers": 1, "units": 32, "heads": 2, "inner": 64, "dropout": 0.0}
    net = md.Net("M3", size, data, 1)
    for _ in range(25):
        net.one_pass(fit, s.y[H], rate=5)
    assert ev.rank_correlation(net.predict(test), s.y[H][test]) > 0.3
    flat = md.Net("M2", {"layers": 1, "units": 32, "dropout": 0.0}, data, 1)
    flat.one_pass(fit, s.y[H])
    assert abs(ev.rank_correlation(flat.predict(test), s.y[H][test])) < 0.12


@pytest.mark.parametrize("name", ["cpu", None])
def test_the_same_seed_gives_the_same_network(sample, tiny, name):
    data = md.Inputs(sample, md.pick_device(name))
    rows = walk.training_rows(sample, H, 600)
    for kind in walk.NETS:
        size = CONFIG["models"]["M3" if kind == "M3" else "M2"]["sizes"][0]
        a, b, c = (md.fit_nets(kind, data, sample.y[H], rows, {"size": size, "passes": 1}, 1, k)[0]
                   .predict(rows[:500]) for k in (1, 1, 2))
        np.testing.assert_allclose(a, b, atol=1e-5)
        assert not np.allclose(a, c, atol=1e-5)


def test_a_copy_learns_without_its_original(sample, tiny):
    data = md.Inputs(sample, md.pick_device("cpu"))
    rows = walk.training_rows(sample, H, 600)
    net = md.fit_nets("M2", data, sample.y[H], rows,
                      {"size": CONFIG["models"]["M2"]["sizes"][0], "passes": 1}, 1)[0]
    before, other = net.predict(rows[:200]), net.copy()
    other.one_pass(rows, sample.y[H])
    np.testing.assert_array_equal(net.predict(rows[:200]), before)
    assert not np.array_equal(other.predict(rows[:200]), before)


def test_planted_lead_is_found_by_ridge_trees_and_net(sample, tiny):
    out, _ = walk.walk(sample, H, ("yearly",), 1, which=("M0", "M1", "M2"), device="cpu",
                       talk=False)
    for k, v in out["yearly"].items():
        rows = np.flatnonzero(np.isfinite(v))
        w = ev.read(v[rows], sample, rows, H).weekly
        assert w["ic"].mean() > 0.03, k
        assert w["with_lead"].mean() > 0.2, k


# -------------------------------------------------------------------------------- readings
def hand():
    """Two event days, ten stocks each, the top tenth is one stock."""
    n = 10
    row = np.repeat([0, 5], n)
    stock = np.tile(np.arange(n), 2)
    f = np.tile(np.arange(n) / 100, 2)
    third = np.tile([0, 0, 0, 1, 1, 1, 2, 2, 2, 2], 2)
    zero = np.zeros(2 * n)
    simple = {"reversal": -f, "lead": f}
    return features.Sample(row, stock, zero[:, None], ["a"], zero.astype(int), zero, zero, {H: f},
                           {H: f - f.mean()}, {H: f}, {H: f}, np.tile(np.linspace(-1, 1, n), 2),
                           np.tile(np.arange(n) // 2, 2), third, simple, zero,
                           pd.bdate_range("2019-01-01", periods=12), n)


def test_costs_and_turnover_by_hand():
    s = hand()
    score = np.zeros(20)
    score[9] = 1                                         # day 1: stock 9, highest third, 8 bp
    score[10] = 1                                        # day 2: stock 0, lowest third, 16 bp
    w = ev.read(score, s, np.arange(20), H).weekly
    assert w["turnover"].tolist() == [0.5, 1.0]
    np.testing.assert_allclose(w["cost"], [0.0008, 0.0008 + 0.0016])
    np.testing.assert_allclose(w["top_e1"], [0.045, -0.045])
    np.testing.assert_allclose(w["top_net"], [0.045 - 0.0008, -0.045 - 0.0024])
    assert w["best_tenth"].tolist() == [1.0, 0.0] and w["worst_tenth"].tolist() == [0.0, 1.0]
    same = ev.read(np.tile(np.arange(10.0), 2), s, np.arange(20), H).weekly
    np.testing.assert_allclose(same["ic"], 1.0)
    assert same["cost"].iloc[1] == 0


def test_neutral_takes_volatility_out_and_keeps_the_past_month(sample):
    rows = np.flatnonzero(sample.row >= 700)
    vol, month = sample.vol[rows].astype(float), sample.simple["reversal"][rows].astype(float)
    part = features.day_parts(sample.row[rows])[3]
    assert np.abs(ev.neutral(vol, sample, rows)).max() < 1e-5
    own = ev.neutral(vol + month, sample, rows)
    for x in (vol, vol**2):
        assert abs(np.corrcoef(own[part], x[part])[0, 1]) < 1e-6
    assert ev.rank_correlation(own[part], month[part]) > 0.5
    both = ev.neutral(vol + month + sample.noise[rows], sample, rows, month=True)
    for x in (vol, vol**2, month, month**2, vol * month):
        assert abs(np.corrcoef(both[part], x[part])[0, 1]) < 1e-6


def test_neutral_to_both_is_described_and_not_judged(sample):
    score = np.where(sample.row >= 700, sample.simple["lead"].astype(float), np.nan)
    _, reads, flat = run_models.readings(sample, {"M0": score, "M1": score}, H)
    assert "ic_both" in reads["M1"].weekly and "ic_both" not in reads["lead"].weekly
    table = ev.overview(reads, 300).set_index("model")
    assert np.isfinite(table.loc["M1", "ic_both"]) and np.isnan(table.loc["lead", "ic_both"])
    t = ev.family(reads, flat, 300)
    assert t["mean"].iloc[0] == pytest.approx(flat["M1"].weekly["ic"].mean())


def test_newey_west_and_summary():
    rng = np.random.default_rng(1)
    x = rng.normal(0, 1, 3000)
    assert ev.newey_west_t(x + 0.1, 0) == pytest.approx(
        (x + 0.1).mean() / ((x + 0.1).std() / np.sqrt(len(x))))
    slow = np.repeat(rng.normal(0, 1, 600), 5)
    assert abs(ev.newey_west_t(slow + 1, 4)) < abs(ev.newey_west_t(slow + 1, 0))
    days = pd.bdate_range("2019-01-01", periods=750)[::5]
    good = ev.summarise(pd.Series(rng.normal(0.05, 0.1, len(days)), index=days), 500)
    bad = ev.summarise(pd.Series(rng.normal(-0.05, 0.1, len(days)), index=days), 500)
    assert good["p"] < 0.01 and good["low"] > 0 and bad["p"] == 1.0


def weekly_table(ic, net, seed=0):
    days = pd.bdate_range("2019-01-01", "2021-12-20")[::5]
    rng = np.random.default_rng(seed)
    d = {k: rng.normal(ic, 0.05, len(days)) for k in
         ("ic", "ic_same_vol", *(f"ic_third{g}" for g in range(3)))}
    d |= {k: rng.normal(net, 0.01, len(days)) for k in
          ("top_net", "top_vol_net", *(f"net_third{g}" for g in range(3)))}
    return ev.Read(pd.DataFrame(d, index=days), np.zeros(0))


def test_family_has_twelve_tests_and_needs_the_neutral_form():
    base = {"M0": weekly_table(0.0, 0.0, 9)}
    good = base | {m: weekly_table(0.05, 0.005, k) for k, m in enumerate(ev.LEARNED)}
    t = ev.family(good, good, 500)
    assert len(t) == 12 and t["passes"].all()
    flat = base | {m: weekly_table(-0.01, 0.005, k) for k, m in enumerate(ev.LEARNED)}
    t = ev.family(good, flat, 500)                       # only volatility: no rank test passes
    assert t["passes"].sum() == 4 and set(t.loc[t["passes"], "reading"]) == {"top_net"}


def test_the_sequence_models_must_exceed_their_margin():
    reads = {"M0": weekly_table(0.0, 0.0, 9)} | {
        m: weekly_table(0.004, 0.005, k) for k, m in enumerate(ev.LEARNED)}
    for r in reads.values():                             # the same series for every learned model
        r.weekly["ic"] = 0.0 if r is reads["M0"] else reads["M1"].weekly["ic"]
    t = ev.family(reads, reads, 500).set_index("test")
    margins = CONFIG["read"]["margins"]
    assert margins == {"M1": 0.0, "M2": 0.0, "M3": 0.003, "M3+": 0.005}
    for name in ("rank correlation above zero", "better than ridge"):
        own = t.loc[[f"{m} {name}" for m in ev.LEARNED]]
        assert own["plain_mean"].nunique() == own["plain_p"].nunique() == 1
        np.testing.assert_allclose(own["mean"], own["plain_mean"] - own["margin"])
        assert own["margin"].tolist() == list(margins.values())
        assert own["p"].iloc[0] == own["p"].iloc[1] == own["plain_p"].iloc[0]
        assert own["p"].iloc[0] < own["p"].iloc[2] < own["p"].iloc[3]
    top = t[t["reading"] == "top_net"]
    assert (top["margin"] == 0).all() and (top["mean"] == top["plain_mean"]).all()


@pytest.mark.parametrize("low, nothing", [(0.004, True), (0.006, False)])
def test_half_hours_must_add_more_than_the_margin(low, nothing):
    reads = {"M0": weekly_table(0.0, 0.0, 9)} | {m: weekly_table(0.01, 0.0, k)
                                                for k, m in enumerate(ev.LEARNED)}
    for r in reads.values():
        r.weekly["with_volatility"] = 0.0
    versus = pd.DataFrame({"a": ["M3+"] * 2, "b": ["M2"] * 2, "reading": ["ic"] * 2, "h": [H] * 2,
                           "neutral": [True, False], "low": [low, 0.1]})
    again = pd.DataFrame({"model": ["average of the learned"], "reading": ["ic"],
                          "neutral": [True], "low": [-0.1]})
    flat_ic = {m: {"low": 0.0} for m in ev.LEARNED}
    got = run_models.falsifiers(ev.family(reads, reads, 300), flat_ic, reads, again, versus, H)
    assert got["half_hours_add_nothing"] == nothing


def test_what_follows_needs_all_three_and_the_book():
    t = pd.DataFrame({"model": ["M1"] * 3 + ["M2"] * 3, "passes": [True] * 5 + [False]})
    books = pd.DataFrame({"model": ["M1", "M2"], "beats_its_thirds": [False, True]})
    got = run_models.follows(t, books)
    assert got["pass_all_three"] == ["M1"] and got["next"] == "the line is closed"
    books["beats_its_thirds"] = True
    assert run_models.follows(t, books)["and_the_book"] == ["M1"]


# ------------------------------------------------------------------------------- locks, run
def test_the_real_run_refuses(monkeypatch, tmp_path):
    from bench import prereg
    with pytest.raises(prereg.PreregError):              # not frozen
        run_models.ready(False)
    monkeypatch.setattr(prereg, "require_frozen", lambda i: None)
    monkeypatch.setattr(run_models, "results_dir", lambda name="x": tmp_path / name)
    with pytest.raises(SystemExit, match="after its parent"):
        run_models.ready(False)


def test_later_dates_are_refused():
    with pytest.raises(real.LockedDates):
        real.fetch(None, "2022-01-03")
    with pytest.raises(real.LockedDates):
        real.half_hours("2022-01-03")


def test_sizes_come_back_after_a_small_run():
    before = copy.deepcopy(CONFIG["models"])
    with run_models.small():
        assert CONFIG["models"] != before
    assert CONFIG["models"] == before


def test_calibration_verdict():
    base = {"steady": 0.0, "p_below_0.05": 0.0}
    names = [f"pass {m} {x}" for m in ev.LEARNED for x in
             ("rank correlation above zero", "better than ridge")]
    names += [f"found {m}" for m in ev.LEARNED]
    rng = np.random.default_rng(0)

    def line(lead, ok, ic):
        return base | {"seed": 1, "lead": lead, "any_pass": ok} | dict.fromkeys(names, ok) | {
            f"{k} {m}": rng.normal(ic, 0.005) for m in walk.MODELS for k in ("ic", "ic as made")}
    top = max(CONFIG["calibration"]["lead"])
    quiet, found = [line(0, False, 0) for _ in range(20)], [line(top, True, 0.05)] * 4
    assert run_models.verdict(pd.DataFrame(quiet + found))["passed"]
    assert not run_models.verdict(pd.DataFrame(quiet + [line(top, False, 0)] * 4))["passed"]
    noise = pd.DataFrame(quiet + found)
    of_noise = noise["lead"] == 0
    for shift, ok in ((0.004, True), (0.012, False)):    # margin of M3+: 0.005
        moved = noise.copy()
        own = moved.loc[of_noise, "ic M3+"]
        moved.loc[of_noise, "ic M3+"] = own - own.mean() + shift
        got = run_models.verdict(moved)
        assert got["passed"] == ok and got["t_ic_without_margin"]["ic M3+"] > 2.5
    loud = [line(0, k < 4, 0) for k in range(20)]
    assert not run_models.verdict(pd.DataFrame(loud + found))["passed"]


def test_wide_check_judges_the_confirmatory_readings_only():
    t = pd.DataFrame({"p M0 rank correlation": [0.5] * 20, "mean M0 rank correlation": 0.0,
                      "p M0 as made": [0.01] * 20, "mean M0 as made": 0.01,
                      "p M0 neutral to both": [0.01] * 20, "mean M0 neutral to both": 0.01})
    assert run_models.wide_verdict(t)["passed"]
    t.loc[:3, "p M0 rank correlation"] = 0.01
    assert not run_models.wide_verdict(t)["passed"]


def test_the_plan_is_valid():
    from bench import prereg
    pre = prereg.load("x_rs_short_models")
    assert str(pre.dev_end) == "2021-12-31" and str(pre.locked_start) == "2022-01-03"
