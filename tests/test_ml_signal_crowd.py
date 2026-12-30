# ruff: noqa: E501
"""scripts/research/center/models/r06_gate1.py on made-up portfolios; no market data is read."""

from __future__ import annotations

import copy
import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("r06_gate1", ROOT / "scripts/research/center/models/r06_gate1.py")
G = importlib.util.module_from_spec(SPEC)
sys.modules["r06_gate1"] = G
SPEC.loader.exec_module(G)

CFG = yaml.safe_load(G.CONFIG.read_text())
MONTHS = pd.period_range("1995-01", "2021-12", freq="M", name="m")
FULL = (2005, 2021)


def world(returns, *, names=200.0, sides=100, rf=0.0, turn=0.10, period=12, year=1990, kind="Price"):
    r = pd.DataFrame(returns, index=MONTHS)
    r.columns = [f"s{i}" for i in range(r.shape[1])]
    zero = r * 0.0
    one = lambda x: pd.Series(x, r.columns)  # noqa: E731
    return G.World(
        ls=r, nl=zero + sides, ns=zero + sides, first=zero.copy(), first_strict=zero.copy(),
        names=pd.Series(names, MONTHS), rf=pd.Series(rf, MONTHS), year=one(year), kind=one(kind),
        period=one(period), turn=one(turn), long=r + 0.01, long_first=zero.copy(),
        market=pd.Series(0.01, MONTHS) + pd.Series(np.resize([0.03, -0.03], len(MONTHS)), MONTHS),
        market_first=pd.Series(0.0, MONTHS), everybody=pd.Series(0.01, MONTHS),
    )


def waves(mean, swing=0.03):
    """Two signals whose months repeat every year, each with exactly this swing, no link between them."""
    t = np.arange(len(MONTHS)) * 2 * np.pi / 12
    return mean + swing * np.sqrt(2) * np.column_stack([np.cos(t), np.sin(t)])


def noise(seed, n=30, mean=0.0, swing=0.03):
    return np.random.default_rng(seed).normal(mean, swing, (len(MONTHS), n))


def test_known_ratio_and_known_costs_are_recovered():
    mean, swing, rf = 0.004, 0.03, 0.002
    w = world(waves(mean, swing), rf=rf)
    b = G.make_book(w, CFG)
    size = 0.10 / (swing * np.sqrt(60 / 59) * np.sqrt(12))
    m = b.months
    assert np.allclose(b.years.K, 0.8 / np.sqrt(2))  # as many names as in the sides, no link
    assert np.allclose(m.dollars, size)
    # two signals without a link at half the money each: swing of one over root two
    want = mean / (swing / np.sqrt(2) * np.sqrt(204 / 203)) * np.sqrt(12)
    assert G.ratio(m.published) == pytest.approx(want)
    for year, spread in ((2005, 0.0012), (2006, 0.0009), (2009, 0.0017), (2010, 0.0009), (2021, 0.0009)):
        trading = 4 * spread * 0.35 * (0.10 + 0.045) * size
        assert np.allclose(m.trading.loc[str(year)], trading)
        for left, share in (("K", 0.8 / np.sqrt(2)), ("high", 0.8 / np.sqrt(2)), ("low", 0.25), (0.4, 0.4)):
            cost = trading + share * (0.012 / 12 + rf) * size
            net = G.after_costs(m, "published", left, CFG).loc[str(year)]
            assert np.allclose(m.published.loc[str(year)] - net, cost)


def test_nothing_is_found_where_nothing_is_and_a_planted_effect_is():
    def middle(mean):
        found = [G.ratio(G.make_book(world(noise(i, mean=mean)), CFG).months.published) for i in range(25)]
        return np.mean(found)

    assert abs(middle(0.0)) < 0.15
    planted = 0.0015  # thirty signals without a link: ratio of one times root 30
    assert middle(planted) == pytest.approx(planted / 0.03 * np.sqrt(12 * 30), abs=0.15)


@pytest.mark.parametrize("form", ["A", "B", "C"])
def test_no_look_ahead(form):
    w = world(noise(1))
    bad = copy.deepcopy(w)
    after = MONTHS > pd.Period("2010-12", "M")
    rng = np.random.default_rng(9)
    for t in (bad.ls, bad.nl, bad.ns, bad.first, bad.first_strict):
        t.loc[after] = rng.normal(50, 20, t.loc[after].shape)
    bad.names[after] = 9.0
    a, b = G.make_book(w, CFG, form=form), G.make_book(bad, CFG, form=form)
    for y in range(2005, 2012):
        pd.testing.assert_series_equal(a.share[y], b.share[y])
        pd.testing.assert_series_equal(a.size[y], b.size[y])
        assert a.years.K[y] == b.years.K[y]
    assert not a.size[2012].equals(b.size[2012])  # the probe has teeth
    assert a.years.K[2012] != b.years.K[2012]


@pytest.mark.parametrize("form", ["A", "B"])
def test_a_month_under_twenty_names_is_missing_everywhere(form):
    w = world(noise(2, 6), period=1)
    w.first.loc["2008-03", "s2"] = 0.01
    gone = copy.deepcopy(w)
    w.ls.loc["2008-03", "s2"] = 16.25  # one share, one month
    w.ns.loc["2008-03", "s2"] = 19
    gone.ls.loc["2008-03", "s2"] = np.nan
    a, b = G.make_book(w, CFG, form=form), G.make_book(gone, CFG, form=form)
    pd.testing.assert_frame_equal(a.months, b.months)
    pd.testing.assert_frame_equal(a.years, b.years)
    for y in a.size:
        pd.testing.assert_series_equal(a.size[y], b.size[y])
        pd.testing.assert_series_equal(a.share[y], b.share[y])
    one = a.months.loc["2008-03"]
    assert one.live == 5
    put = (a.share[2008] * a.size[2008]).drop("s2")
    assert one.dollars == pytest.approx(put.sum())  # idle and without cost
    assert one.trading == pytest.approx(4 * 0.0017 * 0.35 * 0.145 * put.sum())
    w.ns.loc["2008-03", "s2"] = 20
    assert G.make_book(w, CFG, form=form).months.live["2008-03"] == 6


def test_thirty_six_good_months_and_thin_ones_do_not_help():
    w = world(noise(3, 3))
    w.ls.loc[:"2006-12", "s0"] = np.nan  # 36 months to December 2009
    assert "s0" not in G.make_book(w, CFG).share[2009]
    assert "s0" in G.make_book(w, CFG).share[2010]
    w.nl.loc["2008-05", "s0"] = 19
    assert "s0" not in G.make_book(w, CFG).share[2010]


def test_a_signal_counts_from_the_year_after_its_paper():
    w = world(noise(4, 3))
    w.year["s1"] = 2009
    b = G.make_book(w, CFG)
    assert "s1" not in b.share[2009] and "s1" in b.share[2010]
    assert b.share[2009].tolist() == [0.5, 0.5]
    assert b.years.signals.loc[[2009, 2010]].tolist() == [2, 3]


def test_the_three_answers():
    def said(yearly_ratio, rf):
        mean = yearly_ratio * 0.03 / np.sqrt(2) / np.sqrt(12)
        return G.gate(G.make_book(world(waves(mean), rf=rf), CFG).months, CFG)

    assert said(1.5, 0.04 / 12)["answer"] == "open"
    assert said(1.05, 0.04 / 12)["answer"] == "hangs on the cancelling"
    assert said(0.9, 0.0)["answer"] == "closed"  # before costs
    late = said(1.05, 0.14 / 12)
    assert late["answer"] == "closed" and late["before"] > 1  # after costs, even with 0.25 left
    g = CFG["gate"]
    assert G.answer(1.0, 0.75, 0.7, 0.7, g) == "open"
    assert G.answer(1.2, 0.74, 0.9, 0.9, g) == "closed"


def test_the_delay_takes_the_first_day_from_monthly_signals_only():
    w = world(waves(0.008))
    w.period["s0"] = 1
    w.first += 0.001
    w.first_strict += 0.02
    b = G.make_book(w, CFG)
    put = (b.share[2010] * b.size[2010])["s0"]
    m = b.months.loc["2010"]
    assert np.allclose(m.published - m.delayed, 0.001 * put)
    assert np.allclose(m.published - m.strict, 0.02 * put)
    assert G.lower(b.months, CFG, FULL) == pytest.approx(G.ratio(b.months.delayed))
    w.first *= -1  # a bad first day must not help
    b = G.make_book(w, CFG)
    assert G.lower(b.months, CFG, FULL) == pytest.approx(G.ratio(b.months.published))
    w.first *= 0
    assert G.gate(G.make_book(w, CFG).months, CFG)["hangs on the delay"]


def test_left_after_cancelling_on_made_up_shares():
    rng = np.random.default_rng(5)
    shares, n, side = 1500, 40, 150
    order = rng.random((n, shares)).argsort(1)
    held = ((order < side) * 1.0 - (order >= shares - side)) / side
    past = pd.DataFrame(rng.normal(0, 0.10, (60, shares)) @ held.T, pd.period_range("2005-01", periods=60, freq="M"))
    share = pd.Series(1 / n, past.columns)
    size = 0.10 / (past.std() * np.sqrt(12))
    true = np.abs((held.T * (share * size).to_numpy()).sum(1)).sum() / 2 / (share * size).sum()
    k = G.left_after_cancelling(past, share, size, shares, pd.Series(2.0 * side, past.columns), 0.8)[0]
    assert k == pytest.approx(true, rel=0.2)


def test_mean_variance_shares():
    r = pd.DataFrame(noise(6, 4))
    r[1] = r[0] * 1.0 + 0.003
    s = G.mean_variance_shares(r, CFG["mean_variance"])
    assert s.sum() == pytest.approx(1) and (s >= 0).all()
    z = r.to_numpy()
    ratio = z.mean(0) / z.std(0, ddof=1)
    link = np.corrcoef(z.T) * 0.5 + np.eye(4) * 0.5
    want = np.linalg.inv(link) @ (ratio / 2 + ratio.mean() / 2) / z.std(0, ddof=1)
    want = np.clip(want, 0, None)
    assert np.allclose(s, want / want.sum())


def test_turnover_by_name_and_by_class():
    names = ["a", "b", "STreversal", "MomSeason", "slow", "slow2", "analyst", "analyst2"]
    doc = pd.DataFrame({"kind": ["Price", "Price", "Price", "Price", "Accounting", "Accounting", "Analyst", "Analyst"],
                        "period": [1, 1, 1, 1, 12, 36, 1, 1]}, index=names)
    rows = [("a", "1", 40.0), ("a", "10", 60.0), ("a", "5", 999.0), ("Mom1m", "1", 74.0), ("Mom1m", "10", 74.0),
            ("slow", "1", 4.0), ("slow", "10", 6.0), ("analyst", "10", 12.0)]
    t = pd.DataFrame(rows, columns=["signalname", "port", "turn"])
    out, said = G.turnover(t, doc, CFG["turnover"])
    assert out.to_dict() == pytest.approx({"a": 0.5, "b": 0.5, "STreversal": 0.74, "MomSeason": 0.74, "slow": 0.05,
                                           "slow2": 0.05, "analyst": 0.12, "analyst2": 0.12})
    assert said["found by name"] == 3
    with pytest.raises(AssertionError):
        G.turnover(t.assign(turn=t.turn * 3), doc, CFG["turnover"])


def test_nothing_after_the_last_day_is_read(tmp_path):
    f = tmp_path / "x.parquet"
    pd.DataFrame({"date": pd.to_datetime(["2021-12-31", "2022-01-31"]), "ret": [1.0, 2.0]}).to_parquet(f)
    assert G.read(f, ["date", "ret"], CFG["end"]).ret.tolist() == [1.0]
    with pytest.raises(AssertionError):
        G.read(f, ["date", "ret"], "2020-12-31")


def test_long_line_and_the_whole_report():
    w = world(noise(7, 24, mean=0.002), rf=0.001, period=1)
    w.kind[:] = np.resize(["Price", "Accounting", "Analyst"], 24)
    w.long_first += 0.0005
    books, line, out = G.run(w, CFG)
    # long sides are the signals plus 1% a month; the yardstick for all names pays 1% a month
    live = books["A"].parts.notna().loc["2010-05"]
    want = w.ls.loc["2010-05"].mean()
    assert live.all() and line["over all names"].loc["2010-05"] == pytest.approx(want)
    assert np.allclose(line.cost.loc["2012"], 2 * 0.0009 * 0.145)
    assert np.allclose(line.published - line.delayed, 0.0005)
    a = out["A"]
    assert a["a dollar on each side"]["0.25"]["fully paid, money a year"] == pytest.approx(
        a["a dollar on each side"]["0.25"]["money a year over T-bills"] / 2)
    assert set(a["by year"]["published"]) == set(range(2005, 2022))
    assert books["C"].years.signals.eq(16).all()
