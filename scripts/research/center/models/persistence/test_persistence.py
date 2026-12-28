# ruff: noqa: E501
"""Tests of ml_setting_persistence on made-up data only; no store needed.

    python -m pytest -q scripts/research/center/models/persistence
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import books  # noqa: E402
import madeup  # noqa: E402
import measure  # noqa: E402
import run  # noqa: E402

CFG = books.config()
LB = CFG["lookbacks"]


def prices(seed=1, members=8, start="1980-01-01", end="2009-12-31", drift=0.0):
    days = pd.bdate_range(start, end)
    r = np.random.default_rng(seed).normal(drift, 0.01, (len(days), members))
    d = pd.DataFrame(r, days, [f"m{i}" for i in range(members)])
    d.iloc[:900, 0] = np.nan                                    # one member starts later
    d.iloc[4000:, 1] = np.nan                                   # one ends
    return d


def panel(seed=1, end="2009-12-31"):
    out = {g: prices(seed + i, end=end) for i, g in enumerate(["industries", "countries", "factors", *CFG["futures"]])}
    for g in CFG["futures"]:
        out[g].columns = [f"{g}{c}" for c in out[g].columns]
    out["industries_excess"] = out["industries"] - 0.0001
    return out


UNIT = books.build("TS x", "TS", "futures", prices(), 5.0, CFG)


# ------------------------------------------------------------------------------- look-ahead
@pytest.mark.parametrize("rule", ["RS", "TS", "LONG"])
def test_weights_do_not_see_the_fill_day_or_later(rule):
    d = prices()
    fills = pd.Series(d.index, d.index).groupby(d.index.to_period("M")).last()
    for month in ("1999-06", "2003-12", "2006-02"):
        day = fills[month]
        e = d.copy()
        e.loc[day:] = np.random.default_rng(9).normal(0.01, 0.05, e.loc[day:].shape)
        moved = False
        for lb in LB:
            a, b = (books.equal_risk(rule, *books.monthly(x), lb, CFG)[0] for x in (d, e))
            pd.testing.assert_frame_equal(a.loc[:month], b.loc[:month])
            moved |= not np.allclose(a.loc[month:].iloc[1:3].fillna(0), b.loc[month:].iloc[1:3].fillna(0))
        assert moved                                             # the probe can see something


def test_choice_does_not_see_the_close_at_which_it_trades():
    d = prices()
    year = 2006
    day = d.loc[f"{year - 1}-12"].index[-1]
    e, early = d.copy(), d.copy()
    e.loc[day:] = np.random.default_rng(3).normal(0, 0.2, e.loc[day:].shape)
    early.loc[f"{year - 4}-01":f"{year - 1}-11"] *= np.random.default_rng(3).choice([-4, 4], early.shape[1])
    got = []
    for x in (d, e, early):
        u = books.build("TS x", "TS", "futures", x, 5.0, CFG)
        net = u.gross[None] - 5e-4 * u.trades.own
        row = int(np.flatnonzero((u.months.year == year) & (u.months.month == 1))[0])
        total = net[0, row - 1 - 120:row - 1].sum(0)
        assert measure.choose(net, np.array([row]), 120)[0, 0] == total.argmax()
        got.append(total)
    np.testing.assert_allclose(got[0], got[1], atol=1e-12)
    assert not np.allclose(got[0], got[2])


# ------------------------------------------------------------------------------- counted by hand
def test_months_by_hand():
    days = pd.to_datetime(["2001-01-29", "2001-01-30", "2001-01-31", "2001-02-27", "2001-02-28", "2001-03-29", "2001-03-30"] + ["2001-04-30"])
    r = pd.DataFrame({"a": [0.1, 0, 0.1, 0.1, 0.1, 0, 0.5, 0], "b": [0.1, 0, 0.1, 0.1, 0.1, 0, 0.5, np.nan]}, days)
    sig, hold, own = books.monthly(r)
    assert np.isnan(sig["a"].iloc[:2]).all()                    # five returns are not "more than 5"
    assert sig["a"].iloc[2] == pytest.approx(1.1 ** 4)          # sixth value, one row before the fill
    assert hold["a"].iloc[1] == pytest.approx(0.21)
    assert hold["b"].iloc[3] == 0 and np.isfinite(own["b"].iloc[3])  # last value carried, still present (7 in 25 rows)


def test_relative_strength_by_hand():
    sig = pd.DataFrame([[1.0] * 6, [1.6, 1.5, 1.4, 1.3, 1.2, 1.1]])
    w = books.raw_weights("RS", sig, sig, 1, CFG)
    assert w.iloc[0].isna().all()
    np.testing.assert_allclose(w.iloc[1], np.array([0.5, 0.5, 0, 0, 0, 0]) - 1 / 6)
    assert books.raw_weights("RS", sig.iloc[:, :5], sig, 1, CFG).isna().all().all()       # five are too few
    tied = pd.DataFrame([[1.0] * 6, [1.6, 1.4, 1.4, 1.3, 1.2, 1.1]])                        # tie at 4.5/6: both in
    np.testing.assert_allclose(books.raw_weights("LONG", tied, tied, 1, CFG).iloc[1], [1 / 3, 1 / 3, 1 / 3, 0, 0, 0])


def small_trades():
    """Two settings, two members, three months. Setting 0 holds (1, 0), setting 1 holds (0, 2); member returns 10% and -50%."""
    w = np.array([[[1.0, 0], [0, 2]]] * 3)
    d = w * (1 + np.array([0.1, -0.5]))
    return books.Trades(w, d)


def test_turnover_and_costs_by_hand():
    t = small_trades()
    np.testing.assert_allclose(t.own[1], [0.1, 1.0])             # sell the drift of 0.1, buy back half
    np.testing.assert_allclose(t.pair[1], [[0.1, 1.1 + 2], [1 + 1, 1.0]])   # row: from, column: to
    np.testing.assert_allclose(t.enter[0], [1, 2])
    half = np.full((3, 2), 0.5)
    np.testing.assert_allclose(t.path(half, 0), [1.5, 0.05 + 0.5, 0.55])
    months = pd.period_range("2000-12", periods=3, freq="M")
    u = books.Unit("TS x", "TS", "futures", months, np.array([[0.0, 0], [0.3, 0.1], [0.3, 0.1]]), t, 5.0, 2, None)
    net, turn = measure.hold_choice(u, u.gross[None], np.array([[0, 0, 1]]), 1, 2.0)
    np.testing.assert_allclose(turn[0, 1:], [1, 3.1])
    np.testing.assert_allclose(net[0, 1:], [0.3 - 10e-4, 0.1 - 31e-4])
    assert np.isnan(net[0, 0])


def test_volatility_one_by_hand():
    u = books.replace(UNIT, months=pd.period_range("2000-01", periods=24, freq="M"))
    a = np.tile([0.3, -0.1], 12)[None]                           # mean 0.1, deviation 0.2 x root(24/23)
    b = np.stack([np.tile([0.02, 0.0], 12), np.tile([0.0, 0.4], 12)], 1)[None]          # both: mean = deviation
    tab = measure.Table([u], CFG)
    months = np.arange(24) >= 12
    tab.compare("x", 0, a, b, months)
    root = np.sqrt(11 / 12 * 12)                                  # yearly Sharpe ratio of mean / deviation = 1 over twelve months
    got = tab.get("x")
    assert got["value"][0] == pytest.approx((0.5 - 1) * root) and got["unit_years"][0] == 1
    tab.compare("y", 0, a * 7, b * 3, months)                    # size does not matter
    assert tab.get("y")["value"][0] == pytest.approx(got["value"][0])


def test_choice_by_hand():
    net = np.zeros((1, 200, 3))
    net[0, 20:140, 1] = 0.01                                     # 120 months of small gains
    net[0, 140, 2] = 5                                           # the month that ends at the close of the trade
    net[0, 19, 0] = 5                                            # one month too old
    assert measure.choose(net, np.array([141]), 120)[0, 0] == 1
    assert measure.choose(net, np.array([142]), 120)[0, 0] == 2
    assert measure.choose(net, np.array([141]), None)[0, 0] == 0
    assert measure.choose(np.zeros((1, 200, 3)), np.array([150]), 120)[0, 0] == 0     # tie: the shorter


def test_error_by_hand():
    # two units, four years; 12 x (sum of the year) as written, twelve months each
    sums = np.array([[[12.0, 0, 24, 12], [0, 12, 12, 0]]]) / 12
    counts = np.array([[[12.0, 12, 12, 12], [0, 12, 12, 0]]])
    n, total = 72, 12 + 24 + 12 + 12 + 12
    d = total / n
    e = np.array([12 - 12 * d, 12 - 24 * d, 36 - 24 * d, 12 - 12 * d])
    v = (e ** 2).sum() + 2 * (2 / 3 * (e[1:] * e[:-1]).sum() + 1 / 3 * (e[2:] * e[:-2]).sum())
    got = measure.estimate(sums, counts, CFG)
    assert got["value"][0] == pytest.approx(d) and got["se"][0] == pytest.approx(np.sqrt(max(v, 0)) / n)
    assert got["hi"][0] - got["value"][0] == pytest.approx(1.73 * got["se"][0]) and got["unit_years"][0] == 6


def test_against_a_slow_second_version():
    """Books, choice, average and their costs once more with plain loops over months, from daily prices on."""
    d = prices(4)
    u = books.build("TS x", "TS", "futures", d, 5.0, CFG)
    p = measure.paths(u, u.gross[None], CFG)
    index = (1 + d.fillna(0)).cumprod().where(d.notna().cumsum() > 0)
    seen = d.notna().rolling(25, min_periods=1).sum() > 5
    ends = [np.flatnonzero(d.index.to_period("M") == m)[-1] for m in d.index.to_period("M").unique()]
    lvl, sig = index.to_numpy()[ends], index.where(seen).to_numpy()[[e - 1 for e in ends]]
    r = np.full_like(lvl, np.nan)
    r[1:] = lvl[1:] / lvl[:-1] - 1
    here = seen.to_numpy()[ends]
    own = np.where(here & np.vstack([here[:1] * False, here[:-1]]), r, np.nan)
    total, size = len(ends), d.shape[1]

    def past_std(x, t):
        z = np.array([v for v in x[max(0, t - 36):t] if np.isfinite(v)])
        return z.std(ddof=1) if len(z) >= 24 else np.nan
    pos = np.full((7, total, size), np.nan)
    for k, lb in enumerate(LB):
        raw, g = np.full((total, size), np.nan), np.full(total, np.nan)
        for t in range(lb, total):
            z = np.array([np.sign(sig[t, i] / sig[t - lb, i] - 1) / past_std(own[:, i], t) for i in range(size)])
            if np.isfinite(z).any():
                raw[t] = np.nan_to_num(z) / np.isfinite(z).sum()
            if np.isfinite(raw[t - 1]).all():
                g[t] = np.nansum(raw[t - 1] * np.nan_to_num(r[t]))
        for t in range(total):
            pos[k, t] = raw[t] / (past_std(g, t) * np.sqrt(12))

    def run_path(at_fill):
        net, before = np.full(total, np.nan), np.zeros(size)
        for t in range(total - 1):
            now = at_fill(t)
            if now is None or not np.isfinite(now).all():
                continue
            net[t + 1] = np.nansum(now * np.nan_to_num(r[t + 1])) - 5e-4 * np.abs(now - before).sum()
            before = now * (1 + np.nan_to_num(r[t + 1]))
        return net
    singles = np.array([run_path(lambda t, k=k: pos[k, t]) for k in range(7)])
    months = d.index.to_period("M").unique()
    chosen = {}
    for t, m in enumerate(months):
        if m.month == 12 and t >= 120 and np.isfinite(singles[:, t - 120:t]).all():
            chosen[t] = int(np.argmax(singles[:, t - 120:t].sum(1)))      # returns that ended up to the fill before t
    first = min(chosen)
    picks = [chosen[t] for t in sorted(chosen)]
    choice = run_path(lambda t: pos[picks[(t - first) // 12], t] if t >= first else None)
    old = run_path(lambda t: pos[picks[(t - first) // 12 - 10], t] if t >= first + 120 else None)
    once = run_path(lambda t: pos[picks[0], t] if t >= first else None)
    average = run_path(lambda t: pos[:, t].mean(0))
    skip = total - len(u.months)
    for name, slow in {"choice": choice, "old": old, "once": once}.items():
        np.testing.assert_allclose(p.net[name][0], slow[skip:], atol=1e-10, err_msg=name)
    np.testing.assert_allclose(p.net["average"][0, 1:], average[skip + 1:], atol=1e-10)
    assert int(np.argmax(p.window)) + skip == first + 1 and p.years[p.window][0] == months[first].year + 1
    assert int(np.argmax(p.window_old)) + skip == first + 121

    def ratio(x, start):
        return x[start:].mean() / x[start:].std(ddof=1) * np.sqrt(12)
    tab, _ = measure.primary([u], [u.gross[None]], CFG)
    assert tab.get("D")["value"][0] == pytest.approx(ratio(choice, first + 1) - ratio(average, first + 1))
    assert tab.get("F")["value"][0] == pytest.approx(ratio(choice, first + 121) - ratio(old, first + 121))
    assert tab.get("K")["value"][0] == pytest.approx(ratio(choice, first + 1) - np.mean([ratio(x, first + 1) for x in singles]))


# ------------------------------------------------------------------------------- verdicts
def side(lo, hi):
    return {"value": (lo + hi) / 2, "se": (hi - lo) / 3.46, "lo": lo, "hi": hi}


def parts(value, **other):
    out = {k: {"value": value} for k in (*measure.FAMILY_PARTS, measure.ONE_MONTH)}
    out.update({measure.ONE_MONTH if k == "month" else k: {"value": v} for k, v in other.items()})
    return out


def judge(d, k=(0.01, 0.2), earned=0.3, **other):
    return measure.verdict(side(*d), side(*k), parts(sum(d) / 2, **other), earned, CFG)


def test_every_branch_of_the_verdict():
    v = judge((0.02, 0.2))
    assert v["verdict"] == 1 and v["said"] == [] and set(v["claims"].values()) == {"supported", "not refuted"}
    v = judge((0.02, 0.2), k=(-0.01, 0.2))
    assert v["verdict"] == 3 and v["text"].endswith("D is above zero, but not because the choice picks well")
    assert judge((0.001, 0.045), k=(-0.01, 0.2))["verdict"] == 3     # the sentence on K goes before condition 2
    v = judge((-0.1, 0.04))
    assert v["verdict"] == 2 and "worse" not in v["text"] and v["claims"]["choosing beats the average by a gain worth having"] == "refuted"
    assert judge((-0.1, -0.01))["text"].endswith("choosing is worse")
    v = judge((0.001, 0.045))
    assert v["verdict"] == 2 and v["text"].startswith("better, but by less than is worth having")
    assert judge((-0.1, 0.1))["text"] == "undecided" and judge((0.0, 0.05))["verdict"] == 3
    v = judge((0.02, 0.2), factors=0.02, futures=0.025)
    assert v["verdict"] == 3 and v["text"] == "undecided, hangs on factors, futures"
    v = judge((0.02, 0.2), month=0.0)
    assert v["text"] == "undecided, hangs on the one-month setting" and v["said"] == [] and "refuted" not in v["claims"].values()
    v = judge((-0.1, 0.04), countries=0.03)
    assert v["verdict"] == 3 and v["before_repetitions"] == 2 and v["hangs_on"] == ["countries"]
    assert judge((0.001, 0.045), industries=0.03)["verdict"] == 3
    for d in ((0.02, 0.2), (-0.1, 0.04), (-0.1, 0.1)):
        assert judge(d, earned=0.0)["said"] == ["the rules themselves earned nothing after costs"] and judge(d, earned=0.0)["verdict"] == judge(d)["verdict"]


def test_every_branch_of_the_second_question():
    assert measure.second_verdict(side(0.01, 0.2), parts(0.1))["text"] == "a fresh choice is worth more"
    assert measure.second_verdict(side(0.0, 0.2), parts(-0.1))["text"] == "not shown"
    assert measure.second_verdict(side(0.01, 0.2), parts(0.1, futures=0.0, month=-0.1))["text"] == "shown, but hangs on futures, the one-month setting"


def test_many_worlds_and_one_world_agree():
    seen = set()
    units = [books.replace(u, gross=u.gross - u.gross.mean(0), blind=True) for u in books.build_units(panel(), CFG)]
    for level, margin in ((0.3, 0.05), (0.3, 0.4), (-0.6, 0.05)):  # wide margins, so that all verdicts occur in a small panel
        cfg = {**CFG, "margin": margin, "middle": margin / 2}
        tab, _ = measure.primary(units, madeup.Planted(units, 40, spread=0.4, level=level, seed=3), cfg)
        many = measure.verdict_numbers(tab, cfg)
        d, k, f, a = (tab.get(q) for q in ("D", "K", "F", "Sharpe of the average"))
        reps, again = measure.repetitions(tab), measure.repetitions(tab, "F")
        for w in range(40):
            v = measure.verdict(measure.one(d, w), measure.one(k, w), {n: measure.one(r, w) for n, r in reps.items()}, float(a["value"][w]), cfg)
            z = measure.second_verdict(measure.one(f, w), {n: measure.one(r, w) for n, r in again.items()})
            assert (v["verdict"], v["before_repetitions"], bool(v["said"])) == (many["number"][w], many["raw"][w], many["earned_nothing"][w])
            assert v["text"].endswith("picks well") == bool(many["above_not_picked"][w] or many["number"][w] == 1)
            assert sorted(v["hangs_on"]) == sorted(n for n, x in many["fails"].items() if x[w])
            assert (z["shown"], bool(z["hangs_on"])) == (many["F_shown"][w], many["F_hangs"][w])
            seen.add(many["number"][w])
    assert seen == {1, 2, 3}


# ------------------------------------------------------------------------------- the gate
@pytest.fixture
def desk(tmp_path, monkeypatch):
    """A small repository with plan, config and code, in which nothing is frozen yet."""
    here = Path(books.__file__).resolve().parent
    code = tmp_path / here.relative_to(books.ROOT)
    shutil.copytree(here, code, ignore=shutil.ignore_patterns("__pycache__"))
    for rel in ("config/research/ml_setting_persistence.yaml", "scripts/nl/data/loaders_xasset.py",
                "docs/research/next-level/prereg/ml_setting_persistence.md"):
        (tmp_path / rel).parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(books.ROOT / rel, tmp_path / rel)

    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@t", *a], check=True, capture_output=True)
    git("init", "-q")
    git("add", "-A")
    git("commit", "-qm", "x")
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setattr(books, "ROOT", tmp_path)
    monkeypatch.setattr(books, "CONFIG", tmp_path / "config/research/ml_setting_persistence.yaml")
    monkeypatch.setattr(books, "__file__", str(code / "books.py"))
    monkeypatch.setattr(books, "_load", lambda cfg: panel(end="2012-12-31"))
    return tmp_path


def test_gate(desk):
    from bench import prereg
    plain = books.build_units(books._load(CFG), CFG)
    for u, x in zip(books.real_units(CFG), plain, strict=True):
        assert u.blind and u.long_share is None and np.abs(u.gross.mean(0)).max() < 1e-12
        assert np.abs(x.gross.mean(0)).max() > 1e-6
    with pytest.raises(books.NotFrozen):
        books.real_units(CFG, frozen=True)
    prereg.freeze(books.ID, "HEAD")
    np.testing.assert_allclose(books.real_units(CFG, frozen=True)[0].gross, plain[0].gross)
    for rel in (books.CONFIG, prereg.path_of(books.ID), Path(books.__file__)):
        text = rel.read_text()
        rel.write_text(text + "\n# changed\n")
        with pytest.raises(books.NotFrozen):
            books.real_units(CFG, frozen=True)
        rel.write_text(text)
    books.real_units(CFG, frozen=True)
    extra = Path(books.__file__).with_name("more.py")
    extra.write_text("")
    with pytest.raises(books.NotFrozen):
        books.require_go()


def test_dress_rehearsal_of_the_real_run(desk, monkeypatch, capsys):
    from bench import prereg, registry
    out = desk / "result"
    for name in CFG["data"].values():
        (desk / "store" / name).parent.mkdir(parents=True, exist_ok=True)
        (desk / "store" / name).write_text(name)
    monkeypatch.setenv("QUANTDESK_STORE", str(desk / "store"))
    monkeypatch.setattr(run, "OUT", out)
    monkeypatch.setattr(sys, "argv", ["run.py", "--real", "--series", str(desk.parent / "store" / "ml")])
    with pytest.raises(books.NotFrozen):
        run.main()
    assert not out.exists() and registry.count_trials(books.ID) == 0
    prereg.freeze(books.ID, "HEAD")
    run.main()
    assert "verdict" in capsys.readouterr().out
    res = json.loads((out / "result.json").read_text())
    assert res["verdict"]["verdict"] in (1, 2, 3) and res["frozen"]["commit"]
    assert set(res["cost twice"]["beside"]) == set(res["cost once"]["beside"]) and len(res["cost once"]["beside"]) == 7
    rows = registry.read()
    assert len(rows) == 33 and rows["result_sharpe"].isna().all() and registry.count_trials(books.ID) == 33
    assert {p.name for p in out.iterdir()} == {"result.json", "figures.csv", "units.csv", "agreement.csv", "years.csv"}
    assert len(list((desk.parent / "store" / "ml").iterdir())) == 14
    with pytest.raises(SystemExit):
        run.main()


def test_data_is_cut_while_it_is_read():
    text = Path(books.__file__).read_text()
    assert text.count("pd.read_parquet") == 1 and 'keep = [("date", "<=", end)]' in text
