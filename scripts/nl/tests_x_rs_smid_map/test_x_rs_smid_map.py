"""Tests of the third map on made-up data only: reuse of the first map's cells, dated labels, the
locked years, delisting returns, look-ahead, cutoff, planted effects that must be found and noise
that must not."""

from __future__ import annotations

import copy
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_onset_map import core  # noqa: E402
from tests_x_rs_onset_map.outcomes import ExitStudy  # noqa: E402

from tests_x_rs_smid_map import data as real  # noqa: E402
from tests_x_rs_smid_map import describe, fake, measures, outcomes, run_map, stats  # noqa: E402
from tests_x_rs_smid_map.settings import CONFIG, first_map  # noqa: E402


@pytest.fixture(scope="module", autouse=True)
def old_constants():
    """The first map's constants, replaced for this file and put back after it."""
    before = copy.deepcopy(core.CONFIG)
    with first_map():
        yield
    assert core.CONFIG == before


@pytest.fixture(scope="module")
def panel():
    return fake.panel(3, stocks=220)


@pytest.fixture(scope="module")
def study(panel):
    return describe.Study(panel)


def confirm(p, runs=60):
    c = stats.Confirm(p)
    drawn = pd.DataFrame([c.placebo(k) for k in range(runs)])
    return c, drawn, stats.table_of(c, drawn).set_index("test")


# --------------------------------------------------------------------------- settings and data
def test_only_the_listed_constants_are_replaced():
    now = copy.deepcopy(core.CONFIG)
    import yaml
    old = yaml.safe_load((ROOT / "config" / "research" / "rs_onset.yaml").read_text())
    assert {k for k in old if old[k] != now[k]} <= set(CONFIG["first_map"])
    assert old["quiet"] == now["quiet"] and old["increasing"] == now["increasing"]


def test_locked_dates_are_refused(monkeypatch):
    def never(*a, **k):
        raise AssertionError("a file was opened")
    monkeypatch.setattr(real.us_panel, "load", never)
    monkeypatch.setattr(real.data_version, "require", never)
    for end in ("2022-01-01", "2022-01-03", "2026-12-11", None):
        with pytest.raises(real.LockedDates):
            real.fetch(None, end)
    with pytest.raises(real.LockedDates):
        run_map.main(["--stage", "coverage", "--end", "2022-01-03"])
    assert real.refuse_locked("2021-12-31") == pd.Timestamp("2021-12-31")


def test_labels_count_from_the_day_they_were_public():
    days = pd.bdate_range("2020-01-01", periods=10)
    m = pd.DataFrame({
        "known_from": [days[2], days[5], days[1], days[4]], "label": ["A", "A", "B", "C"],
        "cik": [1, 2, 3, 4], "sector": ["Energy", "Technology", "Energy", "Energy"],
        "sector_basis": ["dated", "dated", "nearest", None]})
    company, sector = real.company_tables(m, days, ["A", "B", "C"])
    energy, tech = (CONFIG["sectors"].index(x) for x in ("Energy", "Technology"))
    assert company[:, 0].tolist() == [1] * 6 + [2] * 4        # public on day 5: used from day 6
    assert sector[:, 0].tolist() == [energy] * 6 + [tech] * 4
    assert (sector[:, 1] == -1).all() and (sector[:, 2] == -1).all()   # later filing, none


def test_one_share_class_and_floor_use_yesterday():
    member = np.ones((2, 4), dtype=bool)
    company = np.array([[1.0, 1, 2, np.nan]] * 2)
    dv = np.array([[5.0, 9, 1, 1], [9, 5, 1, 1]])
    got = real.one_class(member, company, dv)
    assert got.tolist() == [[False, True, True, True], [True, False, True, True]]
    price = np.arange(100.0)[:, None] + 1
    last, median = real.trailing(price, price * 2)
    assert np.isnan(last[0, 0]) and last[50, 0] == price[49, 0]
    assert median[99, 0] == np.median(price[99 - 63:99, 0] * 2)
    assert np.isnan(median[39, 0]) and np.isfinite(median[40, 0])


def test_market_is_reset_daily():
    funds = pd.DataFrame({"IJH": [100, 110, 110], "IJR": [50, 50, 60.0]})
    want = [100, 104, 104 * 1.12]
    assert real.market_level(funds).tolist() == pytest.approx(want)


# ----------------------------------------------------------------------------------- readings
def test_base_cells_are_the_first_maps_cells(study):
    by = {c.name: c for c in study.cells}
    for cell in measures.base_cells(study.f):
        assert len(cell.t) and np.array_equal(cell.t, by[cell.name].t)
        assert np.array_equal(cell.i, by[cell.name].i)
    slope = {(t, i) for t, i in zip(by["D_63_SLP_10"].t, by["D_63_SLP_10"].i, strict=True)}
    base = by["D_63_base"]
    flag = measures.answer("slope", study.panel, study.f, base.t, base.i)
    assert {(t, i) for t, i, y in zip(base.t, base.i, flag, strict=True) if y} == slope


def test_no_event_on_a_suspect_or_unlisted_day(study):
    for cell in study.cells:
        assert not study.panel.suspect[cell.t, cell.i].any()
        assert study.panel.data.member[cell.t, cell.i].all()
        assert (study.f.year[cell.t] >= 2017).all()
    t, i = np.nonzero(study.panel.suspect[1:])
    assert not study.o.pool[t, i].any()                       # no fill on t + 1


def test_dead_names_pay_their_delisting_return(study):
    p, f, o = study.panel, study.f, study.o
    seen = 0
    for j in np.flatnonzero(p.end_row < len(f.year) - 130):
        k = p.end_row[j]
        t = k - 40
        if not o.pool[t, j]:
            continue
        spy = p.data.spy
        value = p.data.close[k, j] / f.level[t + 1, j] * (1 + p.pay["by_reason_v1"][j]) \
            * spy[t + 127] / spy[k]
        assert o.fm[126][t, j] == pytest.approx(value - spy[t + 127] / spy[t + 1], abs=1e-5)
        seen += p.pay["by_reason_v1"][j] < 0
        s = ExitStudy(o, study.line, study.pool, np.array([t]), np.array([j]), 63)
        if len(s.t):                                         # sold the day after the last close
            assert s.hold["time_126"][0] == k + 1 - (t + 1)
            assert s.at(s.hold["time_126"])[0][0] == pytest.approx(
                o.v[k + 1, j] / o.v[t + 1, j] - spy[k + 1] / spy[t + 1])
    assert seen


def test_comparison_groups_against_a_direct_version(study):
    f, o = study.f, study.o
    rng = np.random.default_rng(0)
    t, i = np.nonzero(o.pool & np.isfinite(o.e2_vol[126]))
    for k in rng.choice(len(t), 40, replace=False):
        a, j = t[k], i[k]
        fm = o.fm[126][a]
        ok = o.pool[a] & np.isfinite(fm)
        same = ok & (f.vol_fifth[a] == f.vol_fifth[a, j])
        same[j] = False
        assert o.e_vol[126][a, j] == pytest.approx(fm[j] - fm[same].mean(), abs=1e-5)
        both = same & (f.fifth[a] == f.fifth[a, j])
        assert o.e2_vol[126][a, j] == pytest.approx(fm[j] - fm[both].mean(), abs=1e-5)


def test_outcomes_equal_the_first_maps_without_dead_names(study):
    from tests_x_rs_onset_map.outcomes import Outcomes
    f = copy.copy(study.f)
    ours = outcomes.Outcomes(f, np.zeros(len(study.panel.data.names)), [126])
    theirs = Outcomes(f, [126], beside=False)
    for a, b in ((ours.e1, theirs.e1), (ours.e2, theirs.e2)):
        assert np.array_equal(a[126], b[126], equal_nan=True)


# -------------------------------------------------------------------------- look-ahead, cutoff
def test_look_ahead_probe(panel, monkeypatch):
    assert run_map.probe(panel, 2)["ok"]
    honest = measures.answer

    def peeks(name, p, f, t, i):
        later = np.minimum(t + 5, len(f.year) - 1)
        return honest(name, p, f, later, i)
    monkeypatch.setattr(measures, "answer", peeks)
    assert any("answer" in x for x in run_map.probe(panel, 2, every_cell=False)["moved"])


def test_a_cut_panel_gives_the_same_numbers(panel):
    whole, cut = stats.Confirm(panel), stats.Confirm(panel.cut("2020-06-30"))
    n = len(cut.f.year)
    for name, spec in stats.TESTS.items():
        cell = whole.cells[spec["cell"]]
        names = np.array(whole.f.data.names)
        # a cut series of months: whole windows only. The last day is no month end in the cut data
        ok = cell.t + 1 + 126 <= n - 1
        whole_x = whole.series(name, whole.o.table(spec["reading"], 126), keep=ok)
        cut_x = cut.series(name, cut.o.table(spec["reading"], 126))
        assert np.array_equal(whole_x[0], cut_x[0])
        np.testing.assert_allclose(whole_x[1], cut_x[1], atol=1e-5)
        assert set(np.array(cut.f.data.names)) <= set(names)


def test_choices_use_complete_windows_only(panel, study):
    _, full = describe.walk_forward(study)
    _, cut = describe.walk_forward(describe.Study(panel.cut("2021-03-31")))
    both = cut.merge(full, on=["setting", "form", "month"], suffixes=("_cut", "_full"))
    assert len(both) > 60 and (both["value_cut"] == both["value_full"]).all()


# ---------------------------------------------------------------------------- effects and noise
def test_planted_effects_are_found():
    """Large on purpose (10 points in 126 sessions for S1, spells of 0.4% a day for S3 to S5): this
    checks the code. What size can be detected is measured by ``--stage calibrate``."""
    _, _, t = confirm(fake.panel(21, stocks=900, sales=0.0030))
    assert t.loc["S1", "verdict"] == "confirmed"
    _, _, t = confirm(fake.panel(22, stocks=900, episodes=0.0040))
    assert (t.loc[["S3", "S4", "S5"], "verdict"] == "confirmed").sum() >= 2


def test_noise_is_not_confirmed():
    """60 panels. Benjamini-Hochberg at 10% allows a false confirmation in one panel of ten; up to
    10 of 60 is its 95% range. (200 panels, seeds 100 to 299, gave 2.4% and 5%.)"""
    got = pd.concat([confirm(fake.panel(100 + k, stocks=500), 100)[2].assign(panel=k)
                     for k in range(60)])
    assert (got["p"] < 0.05).mean() <= 0.08
    assert (got["verdict"] == "confirmed").groupby(got["panel"]).any().sum() <= 10
    assert ((got["wide_low"] <= 0) & (got["wide_high"] >= 0)).mean() >= 0.88


def test_placebo_keeps_the_share_of_yes(panel):
    c = stats.Confirm(panel)
    a = c.answers["sales"]
    given = a.answer["sales"]
    moved = np.concatenate([a.shuffled(np.random.default_rng(k))["sales"] for k in range(20)])
    assert np.nanmean(moved) == pytest.approx(np.nanmean(given), abs=0.03)
    # an event loses its answer if its own or the partner's is unknown
    unknown = 1 - np.isfinite(given).mean()
    assert np.isfinite(moved).mean() >= 1 - 2 * unknown - 0.02


def test_verdicts():
    row = {"mean": 0.03, "p": 0.001, "p_below": 1.0, "wide_high": 0.05,
           "without_best_year": 0.01, "same_volatility": 0.02}
    cases = [(row, "confirmed"), (row | {"mean": 0.009}, "open"),
             (row | {"same_volatility": -0.001}, "open"), (row | {"without_best_year": -0.01},
                                                           "open"),
             (row | {"mean": 0.002, "p": 0.4, "wide_high": 0.009}, "refuted"),
             (row | {"mean": -0.02, "p": 1.0, "p_below": 0.03, "wide_high": 0.001},
              "contradicted")]
    got = stats.judge(pd.DataFrame([r for r, _ in cases]))
    assert got["verdict"].tolist() == [w for _, w in cases]


def test_equal_weight_market_uses_yesterdays_members(panel):
    level = measures.equal_weight(panel)
    k = 700
    member = panel.data.member.copy()
    member[k:] = False
    other = measures.equal_weight(replace(panel, data=replace(panel.data, member=member)))
    assert np.array_equal(level[:k + 1], other[:k + 1]) and level[k + 1] != other[k + 1]


def test_whole_run_on_made_up_data(tmp_path):
    got = run_map.check(tmp_path)
    assert got["probe"]["ok"] and len(got["tests"]) == 5
    assert {"tests.csv", "cells.csv", "exits.csv", "durations.csv", "winners.csv", "adapt.csv",
            "beside.csv", "by_volatility.csv"} <= set(got["files"])
    assert not (tmp_path / "results" / "winner_runs.csv").exists()   # names of stocks: private
    cells = pd.read_csv(tmp_path / "results" / "cells.csv")
    assert cells[cells["block"] != "shown"]["cell"].nunique() == 79
    assert pd.read_csv(tmp_path / "results" / "exits.csv")["cell"].nunique() == 56


def as_fetched(p):
    """A made-up panel in the form ``fetch`` returns."""
    d = p.data
    prices = pd.DataFrame(d.close, index=d.days.rename("date"), columns=d.names)
    tables = {"listed": d.member, "member": d.member, "tradable": np.ones_like(d.member),
              "suspect": p.suspect, "sector": d.sector, "mid": np.ones_like(d.member),
              "dv": p.dv, "sales_growth": p.sales_growth, "sales_change": p.sales_change}
    extra = {k: pd.DataFrame(v, index=prices.index, columns=d.names) for k, v in tables.items()}
    j = np.flatnonzero(p.end_row < len(d.days))
    extra["ends"] = pd.DataFrame({"label": np.array(d.names)[j],
                                  "available": d.days[p.end_row[j]], "reason": "made up",
                                  **{k: v[j] for k, v in p.pay.items()}})
    prices[real.MARKET] = d.spy
    return prices, extra


def test_the_run_stage_with_a_made_up_panel(tmp_path, monkeypatch):
    """The real ``--stage run`` with the guard and the register replaced: nothing is recorded."""
    from types import SimpleNamespace

    from bench import guard, registry
    p = fake.panel(5, stocks=300)
    prices, extra = as_fetched(p)
    back = real.from_panel(prices, extra)
    assert np.array_equal(back.data.member, p.data.member)
    assert np.array_equal(back.end_row, p.end_row)
    rows = []
    monkeypatch.setattr(guard, "dev_panel",
                        lambda name, fetch: SimpleNamespace(prices=prices, extra=extra))
    monkeypatch.setattr(registry, "record_many", lambda built: rows.extend(built) or built)
    monkeypatch.setattr(run_map, "results_dir", lambda: tmp_path / "results")
    monkeypatch.setattr(run_map, "private_dir", lambda: tmp_path / "private")
    monkeypatch.setitem(CONFIG, "placebo_runs", 30)
    monkeypatch.setitem(CONFIG["describe"], "noise_runs", 5)
    monkeypatch.setitem(CONFIG["describe"], "draws", 100)
    args = SimpleNamespace(overwrite=False, team="test")
    with pytest.raises(SystemExit, match="calibrate"):
        run_map.stage_run(args)
    run_map.write(tmp_path / "private" / "calibration.json", {"passed": True})
    run_map.stage_run(args)
    assert len(rows) == 5 + 79 + 56 + 12
    assert (tmp_path / "results" / "result.json").exists()
    with pytest.raises(SystemExit, match="exists"):
        run_map.stage_run(args)
