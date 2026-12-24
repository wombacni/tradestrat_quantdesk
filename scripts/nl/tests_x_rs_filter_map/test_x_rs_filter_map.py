"""Tests of the second map on made-up data only: measures and filings against slow direct versions,
look-ahead, cutoff, placebo, embargo, planted effects that must be found and noise that must not."""

from __future__ import annotations

import copy
import json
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

from tests_x_rs_filter_map import confirm, evaluate, fake, inputs, learn, run_map  # noqa: E402
from tests_x_rs_filter_map import measures as ms  # noqa: E402
from tests_x_rs_filter_map.panel import CONFIG, Events, Periods, Study  # noqa: E402


@pytest.fixture(scope="module")
def study():
    return Study(fake.panel(3, stocks=110, sectors=5, even=False))


@pytest.fixture(scope="module")
def measured(study):
    return ms.Measures(study.panel, study.f)


@pytest.fixture(scope="module")
def bases(study, measured):
    return [evaluate.Base(study, measured, name, True) for name in study.bases]


# ----------------------------------------------------------------------------------- measures
def test_measures_against_direct_versions(study, measured):
    f, p = study.f, study.panel
    rng = np.random.default_rng(0)
    for name in ("onset_63", "level_126"):
        e = study.bases[name]
        late = np.flatnonzero(f.year[e.t] >= 2017)
        pick = rng.choice(late, 25, replace=False)
        e = Events(e.name, e.frame, e.t[pick], e.i[pick])
        got = {k: measured.filter_value(k, e) for k in (*ms.DAILY, *ms.INTRADAY)}
        for n, (t, i) in enumerate(zip(e.t, e.i, strict=True)):
            r = pd.Series(f.r[: t + 1, i])
            dv = pd.Series(p.dv[: t + 1, i])
            d = f.d["M"][: t + 1, i]
            x = np.cumsum(d)
            spy = pd.Series(p.data.spy[: t + 1])
            L = e.frame
            want = {
                "VOLUME": dv.iloc[-21:].mean() / dv.iloc[-252:].mean(),
                "UPVOL": dv.iloc[-63:][r.iloc[-63:] > 0].sum() / dv.iloc[-63:].sum(),
                "SMOOTH": np.sort(d[-L:])[-5:].sum() / (x[-1] - x[-1 - L]),
                "POSDAYS": (d[-L:] > 0).mean(), "MAXDAY": r.iloc[-21:].max(),
                "HIGH52": f.level[t, i] / f.level[t - 251: t + 1, i].max(),
                "OLDMOM": f.level[t - 126, i] / f.level[t - 252, i]
                - spy.iloc[-127] / spy.iloc[-253]}
            y, m = r.iloc[-252:].to_numpy(), spy.pct_change().iloc[-252:].to_numpy()
            fit = np.polyfit(m, y, 1)
            want["OWNVOL"] = np.sqrt(((y - np.polyval(fit, m)) ** 2).sum() / 250)
            seen = np.flatnonzero(p.results[: t + 1, i])
            age = t - seen[-1] if len(seen) else 10 ** 6
            want["EARN"] = float(age < 21)
            if age < 63:
                k = seen[-1]
                a = f.r[k - 127: k - 1, i]
                b = f.r_spy[k - 127: k - 1]
                fit = np.polyfit(b, a, 1)
                sd = np.sqrt(((a - np.polyval(fit, b)) ** 2).sum() / (len(a) - 2))
                want["EARNSIZE"] = float((f.r[k, i] - fit[0] * f.r_spy[k]) / sd >= 1)
            level = f.level[f.first[i]: t + 1, i]
            top = np.maximum.accumulate(level)
            hits = [level[-1 - q] == top[-1 - q] and level[-1 - q] > top[-2 - q] for q in range(21)]
            if len(level) >= 1260:
                want["ALLHIGH"] = float(any(hits))
            line = np.cumsum(np.log1p(f.m[: t + 1, i]) - np.log1p(f.r_spy[: t + 1]))[-63:]
            want["SECTOR"] = float(np.polyfit(np.arange(63), line, 1)[0] > 0)
            want["MARKET"] = float(spy.iloc[-1] > spy.iloc[-200:].mean())
            size = np.median(p.dv[t - 62: t + 1], axis=0)
            want["SMALL"] = float(size[i] < np.nanmedian(size[f.eligible[t]]))
            want["INSIDER"] = float(p.insider[t, i] > 0)
            q = p.minutes
            step = np.log(q["last"] / q["first"])
            own = (step[:, i] - step[:, -1])[t - L + 1: t + 1]
            want["NIGHT"] = (d[-L:] - own).sum() / (x[-1] - x[-1 - L])
            last = np.log(q["last"] / q["at1530"])[t - 20: t + 1]
            want["LAST30"] = (last[:, i] - last[:, -1]).mean()
            square = (step[t - 62: t + 1, i] ** 2).sum()
            want["TRENDDAY"] = square / q["rv5"][t - 62: t + 1, i].sum()
            share = (q["early_volume"] / q["volume"])[:, i]
            want["OPENVOL"] = share[t - 20: t + 1].mean() / share[t - 83: t - 20].mean()
            for k, v in want.items():
                assert got[k][n] == pytest.approx(v, rel=1e-6, abs=1e-9), k


def test_median_uses_only_earlier_events_of_the_window():
    rng = np.random.default_rng(1)
    t = np.sort(rng.integers(0, 2000, 900))
    v = rng.normal(size=900)
    v[::50] = np.nan
    got = ms.earlier_median(v, t, 756, 100)
    for k in range(0, 900, 37):
        use = (t < t[k]) & (t >= t[k] - 756) & np.isfinite(v)
        want = np.median(v[use]) if use.sum() >= 100 else np.nan
        assert got[k] == pytest.approx(want, nan_ok=True)


# ------------------------------------------------------------------------------------ filings
def stamp(text):
    return pd.Timestamp(text, tz="America/New_York").tz_convert("UTC")


def test_sales_growth_as_it_was_known():
    days = pd.bdate_range("2012-01-02", "2013-12-31")
    rows = [(1, "2011-03-31", "2012-01-03 08:00", 100), (1, "2011-06-30", "2012-01-03 08:00", 100),
            (1, "2012-03-31", "2012-05-01 17:00", 110), (1, "2012-06-30", "2012-08-01 09:00", 130),
            (1, "2012-06-30", "2012-09-03 09:00", 105)]       # the last one restates the quarter
    filed = pd.DataFrame(rows, columns=["cik", "period_end", "accepted", "revenue"])
    filed["accepted"] = [stamp(x) for x in filed["accepted"]]
    got = inputs.sales_tables(filed, days)
    growth = pd.Series(got["sales_growth"][1.0], index=days)
    change = pd.Series(got["sales_change"][1.0], index=days)
    assert np.isnan(growth["2012-05-01"]) and growth["2012-05-02"] == pytest.approx(0.10)
    assert growth["2012-08-01"] == pytest.approx(0.10)       # filed that day: known the next
    assert growth["2012-08-02"] == pytest.approx(0.30)
    assert change["2012-08-02"] == pytest.approx(0.20)
    assert growth["2012-09-04"] == pytest.approx(0.05)
    assert change["2012-09-04"] == pytest.approx(-0.05)
    assert np.isnan(growth["2013-01-17"]) and np.isfinite(growth["2013-01-16"])


def test_insider_buys_count_from_filing_and_follow_revisions():
    days = pd.bdate_range("2006-01-02", "2008-12-31")
    rows = [("a", 1, "2007-03-05 18:00", "P", True, 10.0, 5e4),
            ("b", 1, "2007-03-07 10:00", "P", True, 10.0, 5e4),
            ("b", 2, "2007-03-12 10:00", "P", True, 10.0, 50.0),     # corrected to a tiny value
            ("c", 1, "2007-03-05 18:00", "S", True, 10.0, 5e4),
            ("d", 1, "2007-03-05 18:00", "P", False, 10.0, 5e4)]
    trades = pd.DataFrame(rows, columns=["id", "revision", "accepted", "code", "insider", "price",
                                         "value"]).assign(cik=7.0)
    trades["accepted"] = [stamp(x) for x in trades["accepted"]]
    got = pd.Series(inputs.insider_table(trades, days, {7.0, 8.0})[7.0], index=days)
    assert np.isnan(got["2006-06-30"]) and got["2006-07-03"] == 0
    assert got["2007-03-05"] == 0 and got["2007-03-06"] == 1 and got["2007-03-08"] == 2
    assert got["2007-03-13"] == 1
    assert got["2007-09-03"] == 1 and got["2007-09-04"] == 0           # 182 days later
    assert (inputs.insider_table(trades, days, {8.0})[8.0][days >= "2006-07-03"] == 0).all()


def test_breadth_waits_for_the_filing_season():
    days = pd.bdate_range("2013-07-01", "2014-06-30")
    rows = [("x", "2013-06-30", "2013-08-10", 100), ("x", "2013-09-30", "2013-10-20", 20),
            ("x", "2013-09-30", "2013-11-13", 130), ("x", "2013-09-30", "2013-11-20", 135),
            ("y", "2013-09-30", "2013-11-13", 10)]
    held = pd.DataFrame(rows, columns=["cusip", "period", "accepted", "managers"]).assign(cik=3.0)
    held["period"] = pd.to_datetime(held["period"])
    held["accepted"] = [stamp(x) for x in held["accepted"]]
    got = pd.Series(inputs.breadth_table(held, days)[3.0], index=days)
    assert np.isnan(got["2013-11-14"]) and got["2013-11-15"] == 30
    assert got["2013-11-20"] == 30 and got["2013-11-21"] == 35
    assert np.isfinite(got["2014-02-14"]) and np.isnan(got["2014-02-17"])


def test_minute_values_of_one_day():
    rng = np.random.default_rng(2)
    ts = pd.date_range("2020-03-02 09:30", periods=390, freq="min")
    close = 50 * np.exp(rng.normal(0, 1e-3, 390).cumsum())
    bars = pd.DataFrame({"open": np.r_[50.0, close[:-1]], "high": close, "low": close,
                         "close": close, "volume": rng.integers(1, 100, 390).astype(float)},
                        index=ts)
    calendar = pd.DataFrame({"early_close": [False]}, index=[pd.Timestamp("2020-03-02")])
    got = inputs.minute_values(bars.drop(ts[355]), calendar).iloc[0]
    bars = bars.drop(ts[355])
    assert got["first"] == 50.0 and got["last"] == close[-1] and got["at1530"] == close[359]
    assert got["volume"] == bars["volume"].sum()
    assert got["early_volume"] == bars["volume"][:"2020-03-02 09:59"].sum()
    assert got["late_volume"] == bars["volume"]["2020-03-02 15:30":].sum()
    five = bars["close"].groupby(bars.index.floor("5min")).last()
    assert got["rv5"] == pytest.approx((np.diff(np.log(np.r_[50.0, five])) ** 2).sum())
    part = bars[:"2020-03-02 09:59"]
    assert got["vwap"] == pytest.approx((part["close"] * part["volume"]).sum()
                                        / part["volume"].sum())


# --------------------------------------------------------------------- contrasts and placebo
def test_contrast_against_pandas(bases):
    base = bases[0]
    ok = base.ok["search", 126]
    flag, value = base.answer["VOLUME"][ok], base.value["e2_126"][ok]
    frame = pd.DataFrame({"m": base.month[ok], "f": flag, "v": value}).dropna()
    wide = frame.groupby(["m", "f"])["v"].mean().unstack().dropna()
    want = (wide[1.0] - wide[0.0]).to_numpy()
    np.testing.assert_allclose(evaluate.contrast(flag, value, base.month[ok]), want)
    yes, no = (frame[frame["f"] == k].groupby("m")["v"].mean().mean() for k in (1.0, 0.0))
    got = evaluate.contrast(flag, value, base.month[ok], unpaired=True)
    assert got[0] == pytest.approx(yes - no)


def test_counts_match_the_plan(study, bases):
    table = evaluate.table_of(study, bases)
    assert table["family"].value_counts().to_dict() == {1: 102, 2: 51, 3: 30}
    assert table.loc[table["family"] != 3, "cell"].nunique() == 51
    assert table.loc[table["family"] == 3, "cell"].nunique() == 15
    assert len(learn.FEATURES) == 51 and len(set(learn.COLUMNS)) == 55
    assert sum(len(learn.settings(m)) for m in learn.MODELS) * 2 == 22
    assert len(learn.FAMILIES) == 10


def test_windows_stay_inside_their_block(study):
    days = study.panel.data.days
    periods = Periods(days)
    for half, blocks in CONFIG["halves"].items():
        ok = np.flatnonzero(periods.ok(half, 252))
        for t in ok[::50]:
            a, b = next(x for x in blocks if x[0] <= days[t].year <= x[1])
            assert a <= days[t + 253].year <= b


def test_placebo_keeps_the_share_of_yes_and_the_year(bases):
    base = bases[2]
    rng = np.random.default_rng(3)
    given = base.shuffled(rng)
    for name, real in base.answer.items():
        moved = given[name]
        if name in ("MARKET", "SECTOR"):
            continue
        assert np.isfinite(moved).sum() <= np.isfinite(real).sum()
        a, b = np.nanmean(real), np.nanmean([np.nanmean(base.shuffled(rng)[name])
                                             for _ in range(5)])
        # a small panel; the partner is drawn by stock, so stocks with many events weigh less
        assert abs(a - b) < 0.12, name
    year = {y: set(base.answer["VOLUME"][base.year == y]) for y in np.unique(base.year)}
    assert all(set(given["VOLUME"][base.year == y][np.isfinite(given["VOLUME"][base.year == y])])
               <= year[y] for y in year)


def test_p_values_take_the_sign_from_zero():
    runs = np.linspace(0.5, 1.5, 999)                       # placebo runs far above zero
    two, one = evaluate.placebo_p(0.2, runs)
    assert two == pytest.approx(1 / 1000) and one == 1.0     # positive, but below every run
    _, one = evaluate.placebo_p(-0.2, runs)
    assert one == pytest.approx(1 / 1000)


def test_verdicts_need_both_halves():
    rows = [(1, f"b:F{k}", "e2_126", 1.0 if k else -1.0, 1.0) for k in range(4)]
    table = pd.DataFrame(rows, columns=["family", "cell", "reading", "mean_search", "mean_held"])
    table.loc[2, "mean_held"] = 0.01
    rng = np.random.default_rng(4)
    runs = pd.DataFrame({(f, c, r, s): rng.normal(0, 0.1, 999) for f, c, r, *_ in rows
                         for s in ("search", "held")})
    got = evaluate.judge(table, runs)
    assert got["verdict"].tolist() == ["noise", "holds", "hint", "holds"]
    assert got["for_its_reason"].tolist() == [False, True, True, True]


# ------------------------------------------------------------------------- look-ahead, cutoff
def test_look_ahead_probe():
    panel = fake.panel(5, stocks=90, sectors=5, even=False)
    assert run_map.probe(panel, cuts=2) == {"ok": True, "cuts": 2, "moved": []}


def test_look_ahead_probe_finds_a_leak(monkeypatch):
    honest = ms.Measures.volume_ratio
    monkeypatch.setattr(ms.Measures, "volume_ratio",
                        lambda self: np.roll(honest(self), -63, axis=0))
    got = run_map.probe(fake.panel(5, stocks=60, sectors=4, minutes=False), cuts=1)
    assert not got["ok"] and any("VOLUME" in x for x in got["moved"])


def test_nothing_after_the_cutoff_reaches_the_study(study, measured):
    cut = Study(study.panel.cut("2016-06-30"))
    m = ms.Measures(cut.panel, cut.f)
    n = len(cut.panel.data.days)
    names = np.array(study.panel.data.names)
    few = np.array(cut.panel.data.names)
    for name, e in cut.bases.items():
        whole = study.bases[name]
        own = whole.t < n - 1            # the last day of a panel is not taken as a month end
        e = Events(e.name, e.frame, e.t[e.t < n - 1], e.i[e.t < n - 1])
        assert np.array_equal(whole.t[own], e.t)
        assert np.array_equal(names[whole.i[own]], few[e.i])
        a = ms.answers(measured, whole, (*ms.DAILY, *ms.INTRADAY))
        b = ms.answers(m, e, (*ms.DAILY, *ms.INTRADAY))
        for k in b:
            np.testing.assert_array_equal(a[k][own], b[k], err_msg=k)
        done = e.t + 1 + 126 < n
        np.testing.assert_allclose(study.values(whole)["e2_126"][own][done],
                                   cut.values(e)["e2_126"][done], atol=1e-5)
    a, b = learn.sample(study, measured, paths=False), learn.sample(cut, m, paths=False)
    np.testing.assert_allclose(a.x[a.row < n - 1], b.x, atol=1e-6)


# --------------------------------------------------------------------------- planted, noise
def judged(panel, runs=200):
    s = Study(panel)
    got = [evaluate.Base(s, ms.Measures(panel, s.f), name, True) for name in s.bases]
    drawn = pd.DataFrame([run_map.one_run(k, got) for k in range(runs)])
    drawn.columns = pd.MultiIndex.from_tuples(drawn.columns)
    return evaluate.judge(evaluate.table_of(s, got), drawn), got


def test_a_planted_filter_is_found_and_pairs_follow():
    # 1,200 runs: the smallest p must lie below 0.10/102, or two clear effects cannot pass
    got, used = judged(fake.panel(11, stocks=500, planted=0.0006), runs=1200)
    sales = got[got["cell"].str.endswith(":SALES") & (got["family"] == 1)]
    assert (sales["mean_search"] > 0).all() and (sales["p"] < 0.06).all()
    six_months = sales[sales["reading"] == "e2_126"].set_index("cell")["verdict"]
    assert six_months["onset_63:SALES"] == six_months["onset_126:SALES"] == "holds"
    others = got[~got["cell"].str.endswith(":SALES") & (got["family"] == 1)]
    assert (others["verdict"] == "holds").mean() <= 0.1
    assert len(evaluate.pair_cells(got, used)) <= CONFIG["pairs"]


def test_noise_holds_nothing():
    got, _ = judged(fake.panel(12, stocks=300))
    assert (got["p"] < 0.05).mean() < 0.15        # the exact share: --stage calibrate
    assert (got["verdict"] == "holds").sum() <= 1


# ------------------------------------------------------------------------------------- models
@pytest.fixture(scope="module")
def rows(study, measured):
    return learn.sample(study, measured)


def test_no_training_window_reaches_the_test_year(rows, study):
    year = study.f.year
    for target in learn.TARGETS:
        h = CONFIG["learn"]["horizon"][target]
        for y in learn.test_years(target):
            own = learn.training_rows(rows, target, rows.first_of_year[y])
            assert len(own) and (year[rows.row[own] + 1 + h] < y).all()


def test_inner_choice_is_embargoed(rows, monkeypatch):
    seen = []
    honest = learn.fit

    def spy(model, setting, s, use, *more, **kw):
        seen.append(use)
        return honest(model, setting, s, use, *more, **kw)

    monkeypatch.setattr(learn, "fit", spy)
    y = learn.labels(rows, "winner")
    train = learn.training_rows(rows, "winner", rows.first_of_year[2015])
    learn.choose("linear", rows, train, y, "winner")
    late = np.unique(rows.month[train])[-24:]
    begin = rows.row[train][np.isin(rows.month[train], late)].min()
    assert len(seen) == 3 and all((rows.row[u] + 253 < begin).all() for u in seen)


def test_ranks_paths_and_top_of_the_month(rows, study):
    f = study.f
    k = learn.COLUMNS.index("mom_12_1")
    own = np.flatnonzero(rows.month == rows.month[len(rows.month) // 2])
    raw = f.mom[rows.row[own], rows.stock[own]]
    assert np.array_equal(np.argsort(raw), np.argsort(rows.x[own, k], kind="stable"))
    assert np.abs(rows.x[:, :51]).max() <= 5 and rows.x.shape[1] == 55
    n = own[3]
    t, i = rows.row[n], rows.stock[n]
    want = np.clip(f.d["M"][t - 251: t + 1, i] / f.s["M"][t, i], -5, 5)
    np.testing.assert_allclose(rows.paths[n, :, 0], want, rtol=1e-4, atol=1e-5)
    score = np.random.default_rng(0).normal(size=len(own))
    pick = learn.top(score, rows.noise[own], np.zeros(len(own), dtype=int))
    size = int(np.ceil(0.05 * len(own)))
    assert pick.sum() == size and score[pick].min() >= np.sort(score)[-size]


def test_sign_flip_is_exact():
    assert learn.sign_flip([1, 2, 3, 4]) == pytest.approx(1 / 16)
    assert learn.sign_flip([1, -1]) == pytest.approx(3 / 4)


def test_linear_models_reach_their_optimum():
    pytest.importorskip("sklearn")
    rng = np.random.default_rng(5)
    x = rng.normal(size=(3000, 4)).astype(np.float32)
    y = x @ np.array([1.0, -0.5, 0, 0]) + rng.normal(size=3000)
    score = learn.fit_linear(x, y, 0.0, False)
    full = np.column_stack([np.ones(3000), x])
    np.testing.assert_allclose(score(x), full @ np.linalg.lstsq(full, y, rcond=None)[0], atol=1e-6)
    from sklearn.linear_model import LogisticRegression

    flag = (y > 1).astype(float)
    # mean loss + p |w|^2 equals scikit-learn's 0.5 |w|^2 + C x sum of losses for C = 1 / (2 n p)
    other = LogisticRegression(C=1 / (2 * 3000 * 0.01), tol=1e-8, max_iter=1000).fit(x, flag)
    np.testing.assert_allclose(learn.fit_linear(x, flag, 0.01, True)(x),
                               other.decision_function(x), atol=2e-2)


def test_trees_find_a_combination_that_momentum_cannot():
    pytest.importorskip("sklearn")
    panel = fake.panel(21, stocks=260, combined=0.002, minutes=False)
    s = Study(panel)
    sample = learn.sample(s, ms.Measures(panel, s.f), paths=False)
    read = {}
    for model, setting in (("baseline", {}), ("trees", {"leaves": 4, "rounds": 100})):
        parts = [learn.fold(model, sample, "return", y, setting=setting)[:2]
                 for y in range(2013, 2021)]
        read[model] = learn.monthly(np.concatenate([b for _, b in parts]),
                                    np.concatenate([a for a, _ in parts]), sample, "return")
    got = learn.compare(read["trees"], read["baseline"], "top_e2_126", 126)
    assert got["difference"] > 0.03 and got["p"] < 0.02 and got["low"] > 0
    moved = learn.shuffled_outcomes(sample, np.random.default_rng(1))
    parts = [learn.fold("trees", moved, "return", y, setting=setting)[:2]
             for y in range(2013, 2021)]
    nothing = learn.monthly(np.concatenate([b for _, b in parts]),
                            np.concatenate([a for a, _ in parts]), moved, "return")
    assert abs(nothing["rank_correlation"].mean()) < 0.03 < read["trees"]["rank_correlation"].mean()


# ----------------------------------------------------------------------------- the whole run
class Inline:
    """A process pool that works in this process, so that changed constants apply."""

    def __init__(self, _processes, initializer=None, initargs=()):
        if initializer:
            initializer(*initargs)

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def map(self, call, *jobs, chunksize=1):
        return map(call, *jobs)


def test_the_three_stages_on_made_up_data(tmp_path, monkeypatch):
    pytest.importorskip("sklearn")
    pytest.importorskip("torch")
    plan = "docs/research/next-level/prereg/x_rs_filter_map.md"
    (tmp_path / plan).parent.mkdir(parents=True)
    shutil.copy(ROOT / plan, tmp_path / plan)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    private = tmp_path / "private"
    private.mkdir()
    panel = fake.panel(31, stocks=130, sectors=5, planted=0.0008)
    monkeypatch.setattr(run_map, "private_dir", lambda: private)
    monkeypatch.setattr(run_map, "real_panel", lambda guarded, minutes: (panel, None))
    for module in (run_map, learn):
        monkeypatch.setattr(module, "ProcessPoolExecutor", Inline)
    small = copy.deepcopy(CONFIG["learn"])
    small["test_years"] = {"winner": [2014, 2017], "return": [2014, 2017]}
    small["net"].update(seeds=1, passes=2)
    small["sequence"].update(seeds=1, passes=1)
    small["trees"].update(leaves=[4], rounds=[20])
    small["importance_draws"] = 1
    monkeypatch.setattr(learn, "C", small)
    folder = tmp_path / "docs/research/next-level/results/x_rs_filter_map"

    with pytest.raises(SystemExit, match="calibrate"):
        run_map.main(["--stage", "confirm"])
    (private / "calibration.json").write_text(json.dumps({"share_p_below_0.05": 0.2}))
    with pytest.raises(SystemExit, match="lead rules"):
        run_map.main(["--stage", "confirm"])
    with pytest.raises(SystemExit, match="confirm comes first"):
        run_map.main(["--stage", "run"], panel=panel)
    (private / "calibration.json").write_text(json.dumps({"share_p_below_0.05": 0.05}))
    run_map.main(["--stage", "confirm", "--placebos", "5"])
    block = json.loads((folder / "block0.json").read_text())["tests"]
    assert set(block) == {"D_63_SLP_10", "F_126"}
    with pytest.raises(SystemExit, match="run comes first"):
        run_map.main(["--stage", "learn"], panel=panel)
    run_map.main(["--stage", "run", "--placebos", "60", "--processes", "1", "--cuts", "1",
                  "--draws", "50"], panel=panel)
    result = json.loads((folder / "result.json").read_text())
    assert result["probe"]["ok"] and result["registry_rows"] == 66 + len(result["pairs"])
    assert len(result["execution_bp"]) == 6
    run_map.main(["--stage", "learn", "--processes", "1"], panel=panel,
                 shuffled={"linear": 1, "trees": 1, "net": 1, "sequence": 1})
    learned = json.loads((folder / "learn.json").read_text())
    assert learned["features"] == 51
    five = pd.read_csv(folder / "learn_family_5.csv")
    assert len(five) == 16 and len(pd.read_csv(folder / "learn_family_6.csv")) == 20
    assert not any("stock" in pd.read_csv(p, nrows=1).columns for p in folder.glob("*.csv"))
    assert (private / "scores.parquet").exists() and not (private / "learn_sample.pkl").exists()


def test_block_0_reads_only_its_years():
    panel = fake.panel(41, stocks=120, sectors=5, minutes=False)
    got = confirm.run(panel, runs=5)
    early = panel.data.days < "2016-06-01"
    assert all(25 <= v["months"] <= 30 for v in got["tests"].values())
    # members that leave before the lines of 2019 begin change nothing
    other = copy.deepcopy(panel)
    other.data.member[early] = False
    again = confirm.run(other, runs=5)["tests"]
    for name, v in got["tests"].items():       # (the draws of the placebo runs do change)
        assert v["mean"] == pytest.approx(again[name]["mean"], abs=1e-6)
        assert v["months"] == again[name]["months"]


def test_data_reading_counts_added_and_lost_events(monkeypatch):
    from tests_x_rs_filter_map import data as real

    panel = fake.panel(51, stocks=100, sectors=5, minutes=False)
    other = copy.deepcopy(panel)
    gone = [3, 4, 5]
    other.data.member[:, gone] = False
    monkeypatch.setattr(real, "better_panel", lambda *_: (other, {"replaced": 0}))
    held = pd.DataFrame([{"family": 1, "cell": "level_126:VOLUME", "reading": "e2_126",
                          "verdict": "holds", "mean_all": 0.01}])
    got = run_map.better_data(panel, {"sources": None, "missing": None}, held)
    level = got["bases"]["level_126"]
    change = level["events_added"] - level["events_lost"]
    assert level["after"]["events"] - level["before"]["events"] == change
    assert level["events_lost"] > 0 and len(got["contrasts_that_hold"]) == 1


def test_exempted_days_get_their_real_move_back():
    from tests_learned_weights_v2 import data as v2

    from tests_x_rs_filter_map import data as real

    days = pd.bdate_range("2020-01-01", periods=100)
    raw = pd.DataFrame({c: 10.0 for c in ("A.dl", "B.dl", "C.dl")}, index=days)
    raw.loc[days[80]:, ["A.dl", "B.dl"]] = 5.2
    raw.loc[days[80]:, "C.dl"] = 19.6
    dollar = pd.DataFrame(1e6, index=days, columns=raw.columns)
    jumps = pd.DataFrame({"column": raw.columns, "date": days[80],
                          "raw_move": raw.iloc[80] / 10 - 1, "set_to_zero": False})
    fixed, listed = v2.apply_r2(raw, dollar, jumps)
    assert all(x["repaired"] for x in listed)
    day = str(days[80].date())
    got = real.undo_r2(fixed, listed, [["A.dl", day], ["C.dl", day]])
    pd.testing.assert_series_equal(got["A.dl"], raw["A.dl"])
    pd.testing.assert_series_equal(got["C.dl"], raw["C.dl"])
    pd.testing.assert_series_equal(got["B.dl"], fixed["B.dl"])        # not named: R2 stands
    with pytest.raises(ValueError, match="rescaled nothing"):
        real.undo_r2(fixed, listed, [["A.dl", str(days[50].date())]])
    early = real.undo_r2(fixed.iloc[:50], [], [["A.dl", day]])
    pd.testing.assert_frame_equal(early, fixed.iloc[:50])            # a cut before the day
