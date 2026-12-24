"""Tests of the map on made-up data only: definitions against slow direct versions, look-ahead,
the cutoff of ``build_map``, a planted effect that must be found and noise that must not."""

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

from tests_x_rs_onset_map import build, core, durations, fake, frequency, run_map, stats  # noqa: E402
from tests_x_rs_onset_map.outcomes import CAP, EXITS, ExitStudy, Outcomes  # noqa: E402

HORIZONS = [63, 126, 252]


@pytest.fixture(scope="module")
def small():
    return fake.panel(3, stocks=90, sectors=5)


@pytest.fixture(scope="module")
def study(small):
    return build.Study(small, horizons=HORIZONS)


# --------------------------------------------------------------------------------- definitions
def test_cell_and_test_counts_match_the_plan(study):
    by_block = pd.Series([c.block for c in study.cells]).value_counts().to_dict()
    assert by_block == {"A": 16, "B": 8, "C": 8, "D": 18, "E": 6, "F": 4, "G": 8, "H": 5, "T": 6}
    kinds = [(c.block, c.kind) for c in study.cells if c.kind]
    assert [kinds.count(k) for k in (("D", "rising"), ("E", "rising"), ("D", "acceleration"),
                                     ("E", "acceleration"))] == [14, 4, 2, 2]
    table = build.judged(build.evaluate(study, study.cells, samples=("search", "held")))
    assert table["family"].value_counts().to_dict() == {1: 316, 2: 22, 3: 79, 4: 56}
    assert len(study.cells) + 4 * len(EXITS) == 135


def test_lines_states_and_measures_against_direct_versions(study):
    f, data = study.f, study.f.data
    rng = np.random.default_rng(0)
    ts, js = np.nonzero(f.eligible & (f.year >= 2005)[:, None])
    for k in rng.integers(0, len(ts), 25):
        t, j = ts[k], js[k]
        level = pd.Series(data.close[:t + 1, j]).ffill()
        r = level.pct_change()
        spy = pd.Series(data.spy[:t + 1]).pct_change()
        d = (np.log1p(r) - np.log1p(spy)).fillna(0.0)
        x = d.cumsum().to_numpy()
        assert f.s["M"][t, j] == pytest.approx(d.iloc[-252:].std(), rel=1e-6)
        peers = f.eligible[t] & (data.sector[t] == data.sector[t, j])
        peers[j] = False
        if peers.sum() >= 3:
            assert f.m[t, j] == pytest.approx(f.r[t, peers].mean(), abs=1e-12)
        for n in core.CONFIG["frames"]:
            window = x[-n:]
            z = (x[-1] - x[-1 - n]) / (d.iloc[-252:].std() * np.sqrt(n))
            assert f.state("R", "M", n)[0][t, j] == (z >= 1)
            assert f.state("C", "M", n)[0][t, j] == (x[-5:].mean() > window.mean())
            assert f.state("B", "M", n)[0][t, j] == (x[-1] > window.mean() + 2 * window.std())
            high = any(x[len(x) - 1 - b] == x[len(x) - n - b:len(x) - b].max() for b in range(5))
            assert f.state("H", "M", n)[0][t, j] == high
        for w in core.CONFIG["increasing"]["windows"]:
            slope = np.polyfit(np.arange(w), x[-w:], 1)[0]
            assert f.rising("SLP", w, "M")[t, j] == (slope > 0)
            assert f.rising("AVG", w, "M")[t, j] == (x[-w:].mean() > x[-w - 5:-5].mean())
            path = pd.Series(x[-380:]).ewm(span=w, adjust=False).mean().to_numpy()
            assert f.rising("EMA", w, "M")[t, j] == (path[-1] > path[-6])
        raw = (x[-1] - x[-64]) - (x[-64] - x[-127])
        sd = d.iloc[-252:].std()
        assert f.acceleration("RAW", "M")[t, j] == pytest.approx(raw / sd / np.sqrt(126), abs=1e-7)
        # QUAD: the same sign and, up to one constant, the size of the fitted curvature
        fit = np.polyfit(np.arange(127), x[-127:], 2)[0]
        ratio = f.acceleration("QUAD", "M")[t, j] * sd / fit
        assert ratio == pytest.approx(_quad_scale(), rel=1e-5)


def _quad_scale():
    basis = np.eye(126)
    curved = [np.polyfit(np.arange(127), np.r_[0, np.cumsum(e)], 2)[0] for e in basis]
    return 1 / np.sqrt(np.sum(np.square(curved)))


def test_onset_needs_the_quiet_time(study):
    f = study.f
    on, known = f.joint("R", 63)
    c = next(x for x in study.cells if x.name == "A_R_63")
    for t, i in list(zip(c.t, c.i, strict=True))[:200]:
        assert on[t, i] and not on[t - 63:t, i].any() and known[t - 63:t, i].all()
    base = next(x for x in study.cells if x.name == "D_63_base")
    first = {(t, i) for t, i in zip(*np.nonzero(f.onset((on, known), 63)), strict=True)}
    assert all((t - 21, i) in first for t, i in zip(base.t, base.i, strict=True))


def test_age_ignores_short_breaks():
    f = core.Features.__new__(core.Features)
    on = np.array([0, 1, 1, 0, 0, 0, 0, 0, 1, 0, 0, 0, 0, 0, 0, 1], dtype=bool)[:, None]
    got = f.age((on, np.ones_like(on))).ravel().tolist()
    assert got == [0, 1, 2, 0, 0, 0, 0, 0, 8] + [0] * 6 + [1]


# ---------------------------------------------------------------------- outcomes and exits
def test_forward_return_starts_at_the_next_close_and_baselines(study):
    o, f = study.o, study.f
    v, spy = f.level, f.data.spy
    ts, js = np.nonzero(o.pool & (f.year >= 2005)[:, None])
    rng = np.random.default_rng(1)
    for k in rng.integers(0, len(ts), 40):
        t, j = ts[k], js[k]
        if t + 64 >= len(v) or f.last[j] < t + 64:
            continue
        own = v[t + 64, j] / v[t + 1, j] - spy[t + 64] / spy[t + 1]
        assert o.fm[63][t, j] == pytest.approx(own, abs=1e-6)
        pool = o.fm[63][t][o.pool[t]]
        assert o.e1[63][t, j] == pytest.approx(own - pool.mean(), abs=1e-6)
        same = o.pool[t] & (f.fifth[t] == f.fifth[t, j])
        same[j] = False
        assert o.e2[63][t, j] == pytest.approx(own - o.fm[63][t][same].mean(), abs=1e-6)
        assert study.pool[t, 63] == pytest.approx(pool.mean(), abs=1e-6)


def test_a_series_that_ends_earns_the_market_afterwards(study):
    f, o = study.f, study.o
    j = next(k for k in np.flatnonzero(f.last < len(f.year) - 300) if f.last[k] > 2000)
    t = f.last[j] - 20
    own = f.level[f.last[j], j] / f.level[t + 1, j]
    spy = f.data.spy
    want = own * spy[t + 127] / spy[f.last[j]] - spy[t + 127] / spy[t + 1]
    if o.fill[t, j]:
        assert o.fm[126][t, j] == pytest.approx(want, abs=1e-6)


def test_exits_against_a_loop(study):
    f = study.f
    for _, frame, entry in study.exit_entries()[:2]:
        s = ExitStudy(study.o, study.line, study.pool, entry.t, entry.i, frame)
        z = f.x["Z"]
        for e in range(0, len(s.t), max(1, len(s.t) // 12)):
            t, i = s.t[e], s.i[e]
            q = f.s["Z"][t, i] * np.sqrt(21)
            end = min(CAP, f.last[i] - t - 1)
            want = {}
            path = z[t + 1:t + 2 + end, i]
            for k in range(end + 1):
                now, high, row = path[k], path[:k + 1].max(), t + 1 + k
                for n in (21, 200):
                    above = any(path[m] > z[t + 2 + m - n:t + 2 + m, i].mean() + 1e-12
                                for m in range(k + 1))
                    if above and now < z[row + 1 - n:row + 1, i].mean() - 1e-12:
                        want.setdefault(f"average_{n}", k + 1)
                for m in (1, 2, 3):
                    if now <= high - m * q:
                        want.setdefault(f"fall_{m}", k + 1)
                gain, peak = now - path[0], high - path[0]
                if (gain <= peak / 2) if peak >= 2 * q else (gain <= -2 * q):
                    want.setdefault("give_back_half", k + 1)
                if now < z[row - frame, i]:
                    want.setdefault("run_over", k + 1)
            for name in ("average_21", "average_200", "fall_1", "fall_2", "fall_3",
                         "give_back_half", "run_over"):
                assert s.hold[name][e] == min(want.get(name, end), end), name
            assert s.hold["time_63"][e] == min(63, end)


# ------------------------------------------------------------------------------- statistics
def test_payoff_figures_against_direct_versions():
    rng = np.random.default_rng(2)
    v = rng.standard_t(4, 400) + 0.2
    got = stats.payoff(v, np.repeat(np.arange(40), 10), 3, draws=200)
    top = np.sort(v)[::-1]
    assert got["hit_rate"] == pytest.approx((v > 0).mean())
    assert got["median"] == pytest.approx(np.median(v), abs=1e-6)
    assert got["best_10_share"] == pytest.approx(top[:40].sum() / v.sum(), rel=1e-5)
    assert got["mean_without_best_5"] == pytest.approx(top[20:].mean(), rel=1e-5)
    assert got["skew"] == pytest.approx(pd.Series(v).skew() * 398 / np.sqrt(400 * 399), rel=1e-5)
    assert got["mean_low"] < got["mean"] < got["mean_high"]


def test_benjamini_hochberg_and_verdict():
    p = np.array([0.001, 0.02, 0.03, 0.5, 0.9])
    assert stats.benjamini_hochberg(p, 0.10).tolist() == [True, True, True, False, False]
    verdict, _ = stats.verdicts(p, [1, 1, 1, 1, 1], [0.05, 0.3, 0.01, 0.01, 0.01],
                                [1, 1, -1, 1, 1], [1] * 5)
    assert verdict.tolist() == ["holds", "hint", "noise", "noise", "noise"]


def test_kaplan_meier_without_and_with_censoring():
    time, month = np.array([10, 20, 30, 40]), np.arange(4)
    got = durations.kaplan_meier(time, np.ones(4, bool), month, draws=0)
    assert (got["quartile_1"], got["median"], got["quartile_3"]) == (10, 20, 30)
    got = durations.kaplan_meier(time, np.array([True, False, True, True]), month, draws=0)
    assert got["median"] == 30                       # 0.75, then 0.75 x 1/2


def test_halves_keep_every_window_inside_its_block(small):
    periods = build.Periods(small.days)
    year = np.asarray(small.days.year)
    for half, blocks in core.CONFIG["halves"].items():
        ok = np.flatnonzero(periods.ok(half, 126))
        block = {y: k for k, b in enumerate(blocks) for y in range(b[0], b[1] + 1)}
        assert all(block[year[t]] == block.get(year[t + 127]) for t in ok[::7])


# ------------------------------------------------------------------------- look-ahead, cutoff
def test_look_ahead_probe(small):
    assert run_map.probe(small, cuts=3) == {"ok": True, "cuts": 3, "moved": []}


def test_look_ahead_probe_finds_a_leak(small, monkeypatch):
    honest = core.Features.condition

    def leaking(self, name):
        out = honest(self, name)
        return np.vstack([out[5:], out[-5:]])

    monkeypatch.setattr(core.Features, "condition", leaking)
    assert not run_map.probe(small, cuts=2)["ok"]


def _same(a, b):
    for key in a:
        if isinstance(a[key], pd.DataFrame):
            pd.testing.assert_frame_equal(a[key], b[key], rtol=1e-6, atol=1e-9)
        elif isinstance(a[key], dict):
            assert repr(run_map.plain(a[key])) == repr(run_map.plain(b[key]))
        else:
            assert a[key] == pytest.approx(b[key], nan_ok=True)


def test_nothing_after_the_cutoff_reaches_the_map():
    data = fake.panel(4, stocks=60, sectors=4)
    n = int(data.days.searchsorted(pd.Timestamp("2014-06-30"), side="right"))
    changed = data.cut("2018-12-31")
    changed.close, changed.seen = changed.close.copy(), changed.seen.copy()
    changed.member, changed.spy = changed.member.copy(), changed.spy.copy()
    rng = np.random.default_rng(5)
    changed.close[n:] *= np.exp(rng.normal(0, 0.1, changed.close[n:].shape))
    changed.seen[n:] = changed.close[n:]
    changed.member[n:] = False
    changed.spy[n:] *= 2
    keep = [k for k, name in enumerate(data.names)
            if np.isfinite(data.close[:n, k]).any()]
    loaded = core.Data(data.days[:n], [data.names[k] for k in keep], data.close[:n][:, keep],
                       data.seen[:n][:, keep], data.member[:n][:, keep], data.sector[:n][:, keep],
                       data.spy[:n])
    first = build.build_map(data, "2014-06-30", draws=100)
    _same(first, build.build_map(changed, "2014-06-30", draws=100))
    _same(first, build.build_map(loaded, "2014-06-30", draws=100))


@pytest.mark.parametrize("cutoff", ["2010-12-31", "2013-03-29", "2016-08-31"])
def test_frequency_reading_equals_the_map_at_its_cutoff(small, study, cutoff):
    day = pd.Timestamp(cutoff)
    month = day.year * 12 + day.month
    whole = frequency.MonthlySeries(study)
    part = frequency.MonthlySeries(build.Study(small.cut(day), horizons=HORIZONS, beside=False))
    a = whole.values(np.ones((1, len(whole.months))), month, 0)
    b = part.values(np.ones((1, len(part.months))), month, 0)
    for name in a:
        np.testing.assert_allclose(a[name], b[name], rtol=1e-6, atol=1e-9)


# --------------------------------------------------------------------- known answers
def test_a_planted_persistence_is_found():
    data = fake.panel(11, stocks=560, planted=0.0025)      # the size of the real panel
    s = build.Study(data, horizons=HORIZONS, beside=False)
    got = build.judged(build.evaluate(s, s.cells, samples=("search", "held")))
    # Frames of 3 to 12 months. The 1-month onset cannot find it: it asks for 63 quiet sessions, and
    # a stock inside an episode is rarely quiet that long, so it mostly picks stocks outside one.
    long = got["cell"].isin([f"A_R_{n}" for n in (63, 126, 252)]) & (got["family"] == 1)
    assert long.sum() == 12
    assert got.loc[long, "verdict"].isin(["holds", "hint"]).all()
    assert (got.loc[long, "verdict"] == "holds").mean() >= 0.6
    assert (got.loc[long, "mean_search"] > 0).all()


def test_noise_passes_at_about_the_stated_rate():
    small_p, holds, tests = 0, 0, 0
    for seed in (21, 22, 23):
        s = build.Study(fake.panel(seed, stocks=200), horizons=HORIZONS, beside=False)
        got = build.judged(build.evaluate(s, s.cells, samples=("search", "held")))
        use = got["p_search"] < 1
        small_p += int((got.loc[use, "p_search"] < 0.05).sum())
        tests += int(use.sum())
        holds += int((got["verdict"] == "holds").sum())
    # the exact rate is measured by ``run_map.py --stage calibrate``; cells are correlated, so
    # three panels only bound it
    assert small_p / tests < 0.15
    assert holds <= 0.01 * tests


def test_placebo_keeps_dates_and_sectors(study):
    rng = np.random.default_rng(3)
    moved = build.placebo_events(study, rng)
    f = study.f
    for a, b in zip(study.cells, moved, strict=True):
        assert len(b.t) <= len(a.t) and np.isin(b.t, a.t).all() and f.eligible[b.t, b.i].all()
    a, b = study.cells[0], moved[0]
    count = lambda c: pd.Series(f.data.sector[c.t, c.i]).value_counts(normalize=True)  # noqa: E731
    assert (count(a) - count(b)).abs().max() < 0.15


def test_outcomes_use_no_row_after_the_window(small):
    o = Outcomes(core.Features(small), [63], beside=False)
    assert np.isnan(o.fm[63][-64:]).all() and np.isfinite(o.fm[63][-65]).any()


def test_placebo_p_values_against_a_direct_count():
    rng = np.random.default_rng(6)
    keys = [(1, f"c{k}", "e1", 63) for k in range(30)]
    rows = [(*key, r, *rng.normal(0.5, 1, 2), "noise") for key in keys for r in range(199)]
    placebo = pd.DataFrame(rows, columns=[*run_map.KEYS, "run", "mean_search", "mean_held",
                                          "verdict"])
    tests = pd.DataFrame(keys, columns=run_map.KEYS).assign(
        mean_search=np.r_[9.0, 0.5, 0.5, 1.2, np.full(26, 0.5)],
        mean_held=np.r_[9.0, np.zeros(29)],
        verdict="noise")
    got, holds = run_map.by_placebo(tests, placebo)
    x = placebo.loc[placebo["cell"] == "c3", "mean_search"].to_numpy()
    want = (1 + (abs(x - x.mean()) >= abs(tests["mean_search"][3] - x.mean())).sum()) / 200
    assert got["p_search_placebo"][3] == pytest.approx(want)
    assert got["p_search_placebo"][0] == pytest.approx(1 / 200) and len(holds) == 199
    assert got["verdict"][0] == "noise"       # 1/200 is above 0.10/30
    many = pd.concat([placebo.assign(run=placebo["run"] + 199 * k) for k in range(3)])
    more = run_map.by_placebo(tests.assign(passes_search=False), many)[0]
    assert more["verdict"][0] == "holds" and more["passes_search"].tolist() == [True] + [False] * 29


def test_the_whole_run_on_made_up_data(tmp_path, monkeypatch):
    """Every step of ``--stage run`` in a temporary project root; nothing real is touched."""
    import json
    import shutil

    plan = "docs/research/next-level/prereg/x_rs_onset_map.md"
    (tmp_path / plan).parent.mkdir(parents=True)
    shutil.copy(ROOT / plan, tmp_path / plan)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    private = tmp_path / "private"
    data = fake.panel(8, stocks=120, sectors=6)
    monkeypatch.setattr(run_map, "private_dir", lambda: private)
    monkeypatch.setattr(run_map, "real_data", lambda guarded: (data, {"problems": []}))
    monkeypatch.setattr(run_map.build.stats, "DRAWS", stats.DRAWS)
    monkeypatch.setattr(run_map.build.build_map, "__kwdefaults__", {"draws": 100, "full": True})
    run_map.calibrate(private, panels=1, processes=1)
    summary = json.loads((private / "calibration.json").read_text())
    (private / "calibration.json").write_text(json.dumps({**summary, "share_p_below_0.05": 1.0}))
    run_map.main(["--stage", "run", "--placebos", "4", "--processes", "1"])
    folder = tmp_path / "docs/research/next-level/results/x_rs_onset_map"
    result = json.loads((folder / "result.json").read_text())
    assert result["registry_rows"] == 135 and result["probe"]["ok"]
    assert not (folder / "winner_runs.csv").exists() and (private / "winner_runs.csv").exists()
    tests = pd.read_csv(folder / "tests.csv")
    assert len(tests) == 473 and tests["p_search_placebo"].between(0, 1).all()
    assert "made_up_p95_movement_ratio" in pd.read_csv(folder / "frequency.csv")
