"""The real-data adapters on made-up data: the frozen signals and engine options of the sleeves,
cut at ``end``; no look-ahead; the step A checks and the step B files."""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench import engine

from tests_multi_premium import adapters, checks, dump_inputs, inputs, saved
from tests_multi_premium.tests import world

PREREG = Path(__file__).resolve().parents[4] / "docs" / "research" / "next-level" / "prereg"
SLEEVE_IDS = ("rb_core", "xa_trend", "mom_div", "crypto_trend", "tsy_eom", "muni_cef_january")
SHORT, LONG = pd.Timestamp("2016-06-30"), pd.Timestamp("2016-12-30")
READ_PARQUET = pd.read_parquet   # kept before the autouse fixture closes it
KEPT: dict = {}


@pytest.fixture(autouse=True)
def sleeve_preregs(nl_root):
    for name in SLEEVE_IDS:
        shutil.copy(PREREG / f"{name}.md", nl_root / "docs" / "research" / "next-level" / "prereg")


def sleeves(leaky: bool = False) -> adapters.Sleeves:
    """One instance per kind for the whole module: it keeps its runs."""
    if leaky not in KEPT:
        KEPT[leaky] = adapters.Sleeves(world.loaders(leaky))
    return KEPT[leaky]


def built(name: str, end, leaky: bool = False) -> inputs.SleeveInput:
    key = (name, pd.Timestamp(end), leaky)
    if key not in KEPT:
        KEPT[key] = getattr(sleeves(leaky), name)(end)
    return KEPT[key]


def same_until(a: pd.DataFrame, b: pd.DataFrame, last) -> None:
    names = a.columns.union(b.columns)
    x = a.loc[:last].reindex(columns=names, fill_value=0.0)
    y = b.loc[:last].reindex(columns=names, fill_value=0.0)
    pd.testing.assert_frame_equal(x, y, check_freq=False, rtol=0, atol=1e-12)


@pytest.mark.parametrize("name", adapters.NAMES)
def test_nothing_after_end_reaches_an_adapter(name):
    """A loader that returns everything gives the same input as one that stops at ``end``."""
    honest, leaky = built(name, SHORT), built(name, SHORT, leaky=True)
    assert honest.prices.index.max() <= SHORT and honest.net.index.max() <= SHORT
    pd.testing.assert_frame_equal(honest.prices, leaky.prices, check_freq=False)
    pd.testing.assert_series_equal(honest.net, leaky.net, check_freq=False)
    for x, y in zip(honest.held, leaky.held, strict=True):
        same_until(x, y, SHORT)
    for x, y in zip(honest.orders, leaky.orders, strict=True):
        same_until(x, y, SHORT)


@pytest.mark.parametrize("name", adapters.NAMES)
def test_no_look_ahead_a_longer_run_leaves_the_past_alone(name):
    short, long = built(name, SHORT), built(name, LONG)
    pd.testing.assert_series_equal(short.net, long.net.loc[:SHORT], check_freq=False, rtol=0,
                                   atol=1e-12)
    pd.testing.assert_series_equal(short.net_2x, long.net_2x.loc[:SHORT], check_freq=False,
                                   rtol=0, atol=1e-12)
    for x, y in zip(short.held, long.held, strict=True):
        same_until(x, y, SHORT)
    before = short.prices.index[-2]
    for x, y in zip(short.orders, long.orders, strict=True):
        same_until(x, y, before)


@pytest.mark.parametrize("name", ["mom_div", "tsy_eom", "muni_cef_january"])
def test_weights_are_those_of_the_teams_own_function(name):
    one = sleeves()
    rule = adapters.RULES[name]
    theirs = checks.TEAM_FUNCTIONS[name].held_weights(one.view(rule.candidate, rule.loader, SHORT))
    ours = checks.start_of_day(one.raw(name, SHORT))
    for key, weights in theirs["cells"].items():
        assert checks.weight_gap(ours[key], weights) <= 1e-12
    net = checks.our_net(one, name, SHORT)["average"]
    pd.testing.assert_series_equal(net.loc[theirs["net"].index], theirs["net"]["average"],
                                   check_names=False, check_freq=False, rtol=0, atol=1e-12)


def test_the_sleeves_start_on_their_own_dev_start():
    first = {name: built(name, SHORT).net.index[0] for name in adapters.NAMES}
    assert first == {
        "rb_core": pd.Timestamp("2005-12-01"), "rb_core_no_gold": pd.Timestamp("2005-12-01"),
        "xa_trend": pd.Timestamp("2008-01-02"), "mom_div": pd.Timestamp("2005-01-03"),
        "mom_div_n30": pd.Timestamp("2005-01-03"), "tsy_eom": pd.Timestamp("2002-08-01"),
        "muni_cef_january": pd.Timestamp("2007-12-03"), "crypto_trend": pd.Timestamp("2015-01-02")}


def test_without_gold_holds_no_gold():
    gold = pd.concat([f["GLD"] for f in built("rb_core", SHORT).held])
    none = pd.concat([f["GLD"] for f in built("rb_core_no_gold", SHORT).held])
    assert gold.abs().max() > 0 and none.abs().max() == 0


def test_the_stock_sleeve_names_its_delisting_and_drops_unused_columns():
    one = built("mom_div", SHORT)
    assert dict(one.delisting) == {world.GONE: -0.30}
    assert "SPY" not in one.prices.columns and len(one.orders) == 6
    small = built("mom_div_n30", SHORT)
    assert len(small.orders) == 2 and list(small.prices.columns) == list(one.prices.columns)
    cells = sleeves().raw("mom_div", SHORT).cells
    picked = [k for k, c in enumerate(cells) if c["n"] == 30]
    for held, k in zip(small.held, picked, strict=True):
        pd.testing.assert_frame_equal(held, one.held[k])


def test_crypto_is_the_teams_calendar_path_compounded_onto_sessions():
    one = built("crypto_trend", SHORT)
    daily = sleeves().crypto_run(SHORT)["daily"]["average"]
    # 2015-01-01 is no session: its return counts to 2015-01-02
    first = (1 + daily["net"].loc["2015-01-01":"2015-01-02"]).prod() - 1
    assert one.net.iloc[0] == pytest.approx(first, abs=1e-15)
    weekend = (1 + daily["net"].loc["2015-01-03":"2015-01-05"]).prod() - 1
    assert one.net.iloc[1] == pytest.approx(weekend, abs=1e-15)
    assert one.prices.index[0] == pd.Timestamp("2014-12-31")


def test_prices_as_traded_undo_a_later_split():
    one = built("rb_core", SHORT)
    before, after = pd.Timestamp("2012-06-08"), pd.Timestamp(world.SPLIT_DAY)
    assert one.close.at[before, "SPY"] == pytest.approx(2 * one.prices.at[before, "SPY"])
    assert one.close.at[after, "SPY"] == pytest.approx(one.prices.at[after, "SPY"])
    assert one.split.at[after, "SPY"] == 2.0 and one.split.at[before, "SPY"] == 1.0
    funds = built("muni_cef_january", SHORT)
    assert (funds.split.to_numpy() == 1.0).all() and funds.dividend.to_numpy().max() == 0.0


def test_after_the_books_development_period_there_are_no_traded_prices():
    end = pd.Timestamp("2019-03-29")
    one = sleeves().rb_core(end)
    assert one.close is None and one.dividend is None and one.net.index[-1] == end
    view = sleeves().view("rb_core", "rb_core", end)   # past dev_end: all history, no guard
    assert view.kind == "locked" and view.prices.index[-1] == end


def test_the_warm_up_is_the_guards_and_the_comparison_sees_a_difference():
    one = sleeves()
    guarded = one.view("crypto_trend", "crypto_trend", SHORT)
    assert guarded.kind == "dev" and guarded.prices.index[0] == pd.Timestamp("2013-10-07")
    assert one.all_history("crypto_trend", "crypto_trend", SHORT).prices.index[0] \
        == pd.Timestamp("2012-01-01")
    # on these random walks a state outlives the warm-up: the report says so
    out = checks.convergence(one, "crypto_trend", SHORT)
    assert out["gap"] > 0 and out["days_apart"] > 0
    assert out["identical_from"] is None or out["identical_from"] > "2015-01-01"
    # the fund rule looks back one year at most: no difference
    out = checks.convergence(one, "muni_cef_january", SHORT)
    assert out["gap"] == 0 and out["identical_from"] == "2007-12-03"


def test_the_book_fetch_assembles_all_eight():
    one = sleeves()
    fetch = inputs.fetch_of(one.adapters(), one.rf)
    data = fetch(None, SHORT)
    assert data["prices"].index.max() == SHORT and not data["prices"].columns.duplicated().any()
    assert {"close", "dividend", "split", "delisting"} <= set(data["extra"])
    assert set(data["extra"]["delisting"].index) == {world.GONE}
    held = [k for k in data["extra"] if k.startswith("held|")]
    assert len(held) == 6 + 6 + 12 + 6 + 8 + 8 + 2 + 1


# -------------------------------------------------------------------------- saved paths, step A
def test_gaps_ask_for_every_saved_day():
    days = pd.date_range("2018-01-01", periods=4, name="date")
    mine = {"average": pd.Series([0.1, 0.2, 0.3, 0.4], days)}
    theirs = {"average": pd.Series([0.2, 0.3 + 1e-10, 0.4], days[1:])}
    gap, n = saved.gaps(mine, theirs)
    assert gap == pytest.approx(1e-10, rel=1e-3) and n == 3
    assert saved.gaps(mine, theirs, start=days[3]) == (0.0, 1)
    with pytest.raises(ValueError, match="not rebuilt"):
        saved.gaps({"average": mine["average"].iloc[:2]}, theirs)
    with pytest.raises(ValueError, match="no rebuilt path"):
        saved.gaps({}, theirs)


def test_weight_gap_counts_a_missing_instrument_as_zero():
    days = pd.date_range("2018-01-01", periods=2)
    mine = pd.DataFrame({"A": [0.5, 0.5]}, days)
    assert checks.weight_gap(mine, pd.DataFrame({"A": [0.5, 0.5], "B": [0.0, 0.0]}, days)) == 0
    assert checks.weight_gap(mine, pd.DataFrame({"B": [0.0, 0.2]}, days)) == 0.5


def test_the_saved_readers_cut_at_end(tmp_path, monkeypatch):
    monkeypatch.setattr(pd, "read_parquet", READ_PARQUET)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    days = pd.date_range("2018-12-28", "2019-01-04", freq="D", name="date").as_unit("us")
    keys = saved.cell_keys("rb_core")
    folder = tmp_path / "nl_results" / "rb_core"
    folder.mkdir(parents=True)
    rows = [pd.DataFrame({"date": days, "book": "rule", "cell": k, "net": np.arange(len(days))})
            for k in (*keys, "average")]
    pd.concat(rows).to_parquet(folder / "dev_daily.parquet", index=False)
    got = saved.net("rb_core", "dev", "2018-12-31")
    assert set(got) == {*keys, "average"}
    assert all(s.index.max() == pd.Timestamp("2018-12-31") and len(s) == 4 for s in got.values())

    keys = saved.cell_keys("tsy_eom")
    folder = tmp_path / "nl_results" / "tsy_eom"
    folder.mkdir()
    pd.DataFrame({k: 0.0 for k in (*keys, "average")}, index=days).to_parquet(
        folder / "dev_net.parquet")
    columns = pd.MultiIndex.from_tuples([(k, "IEF") for k in (*keys, "average")])
    pd.DataFrame(0.25, index=days, columns=columns).to_parquet(folder / "dev_held.parquet")
    assert len(saved.net("tsy_eom", "dev", "2018-12-31")[keys[0]]) == 4
    weights = saved.held("tsy_eom", "2018-12-31")
    assert list(weights["average"].columns) == ["IEF"] and len(weights["average"]) == 4
    pd.DataFrame({"date": days.strftime("%Y-%m-%d"), "net": 0.0}).to_csv(
        folder / "locked_daily.csv", index=False)
    assert len(saved.net("tsy_eom", "locked", "2019-01-02")["average"]) == 6


def test_a_gap_above_tolerance_is_a_failure():
    report = {"net": {"a": {"gap": 2e-9, "days": 3}}, "rf": {"a": 0.0},
              "held": {"mom_div": {"files": 1e-7, "function": 0.0},
                       "b": {"files": 1e-7}}}
    out = checks.failures(report)
    assert len(out) == 2 and out[0].startswith("a: net") and out[1].startswith("b: held")


# ------------------------------------------------------------------------------- step B
def test_the_dumped_inputs(tmp_path, monkeypatch):
    monkeypatch.setattr(pd, "read_parquet", READ_PARQUET)
    one = sleeves()
    folder = tmp_path / "dev_inputs"
    found = dump_inputs.dump(one, SHORT, folder, say=lambda _: None)
    assert found["ended_without_entry"] == [] and found["delisted"] == 1
    prices = READ_PARQUET(folder / "prices.parquet")
    assert inputs.CRYPTO not in prices.columns and prices.index.max() == SHORT
    assert json.loads((folder / "delisting.json").read_text()) == {world.GONE: -0.30}
    costs = json.loads((folder / "costs.json").read_text())
    assert costs["bps"]["CRYPTO_SLEEVE"] == 0 and costs["financing_spread"] == 0.025
    after_close = built("tsy_eom", SHORT).held[3]
    start = READ_PARQUET(folder / "tsy_eom" / "held_3.parquet")
    np.testing.assert_array_equal(start.to_numpy()[1:], after_close.to_numpy()[:-1])
    assert (start.to_numpy()[0] == 0).all()
    cells = json.loads((folder / "tsy_eom" / "cells.json").read_text())
    assert [engine.combo_key(c) for c in cells] == saved.cell_keys("tsy_eom")
    coins = READ_PARQUET(folder / "crypto_trend" / "net.parquet")
    assert coins.index[0] == pd.Timestamp("2015-01-01") and (coins.index.day_of_week == 6).any()
    assert len(json.loads((folder / "mom_div_n30" / "cells.json").read_text())) == 2
    assert (folder / "README.txt").exists() and not list(folder.rglob("*result*"))
