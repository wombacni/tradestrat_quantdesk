# ruff: noqa: E501
"""Tests of the wave 3 reruns on a made-up market. No real price is read, nothing is written to the register.

    <python> -m pytest -q scripts/nl/tests_reruns_wave3
"""

from __future__ import annotations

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

from bench import prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_reruns_wave1 import run as wave1  # noqa: E402

from tests_reruns_wave3 import books, counts, data, run, toy  # noqa: E402

RIDS = list(run.RERUNS)
T = pd.Timestamp


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    folder = tmp_path / "nlroot/docs/research/next-level/prereg"
    folder.mkdir(parents=True)
    source = ROOT / "docs/research/next-level/prereg"
    for name in ("reruns_wave3.md", "mom_div.md", "ndx_leaders.md", "slope_rank.md", "frozen.csv"):
        shutil.copy(source / name, folder / name)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nlroot"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return tmp_path / "nlroot"


@pytest.fixture(scope="module")
def world():
    return toy.World()


def panel_of(values, start="2005-01-03"):
    return synthetic_panel(values["prices"], values["rf"], extra=values["extra"], eval_start=start)


def new_panel(world, rid, start="2005-01-03"):
    one = run.RERUNS[rid]
    return panel_of(data.new_dict(world.bought(), one["index"], toy.BENCH, kind=one["kind"], tables=world.tables()), start)


# ------------------------------------------------------------------------------------ labels
def spells_of(rows, changes=()):
    lines = pd.DataFrame(rows, columns=["ticker", "first", "last"]).assign(first=lambda x: pd.to_datetime(x["first"]),
                                                                           last=lambda x: pd.to_datetime(x["last"]))
    moves = pd.DataFrame(changes, columns=["ticker", "day", "contraticker"]).assign(day=lambda x: pd.to_datetime(x["day"]))
    return data.symbol_spells(lines, moves)


def members_of(*rows):
    return pd.DataFrame(rows, columns=["label", "start", "end"]).assign(
        start=lambda x: pd.to_datetime(x["start"]), end=lambda x: pd.to_datetime(x["end"]))


def test_a_label_finds_the_line_that_carried_it_then():
    spells = spells_of([("NEW", "2000-01-03", "2021-12-31"), ("OLD", "2015-01-02", "2021-12-31"), ("GONE1", "1999-01-04", "2008-06-30")],
                       [("NEW", "2012-05-01", "OLD")])
    got = data.match_labels(spells, members_of(("OLD", "2010-01-04", "2012-05-01"), ("OLD", "2016-01-04", "2018-01-02"),
                                               ("GONE", "2007-02-01", "2008-07-01"), ("NEW", "2010-01-04", "2019-01-02")), {})
    assert got.line.tolist() == ["NEW", "OLD", "GONE1", "NEW"]         # the reused symbol is two companies
    assert got.how.tolist() == ["symbol of the day"] * 3 + ["last symbol"]


def test_the_hand_list_goes_first_and_an_empty_one_leaves_the_label_unpriced():
    spells = spells_of([("A1", "2000-01-03", "2019-03-20"), ("A", "2019-03-13", "2021-12-31"), ("B", "2001-01-02", "2021-12-31")])
    got = data.match_labels(spells, members_of(("A", "2015-01-02", "2021-01-04"), ("B", "2015-01-02", "2021-01-04")),
                            {"A": ["A1", "A"], "B": []})
    assert got.line.tolist() == ["A1", "A"] and got.until.iloc[0] == got.since.iloc[1] == T("2019-03-21")


# ------------------------------------------------------------------------------------ the two sources
def test_the_same_company_is_found_by_its_returns_and_a_vanished_one_is_not(world):
    rid = "mom_rot_sp500_d2"
    old = world.old(rid)
    found = counts.pairs_by_year(world.bought(), "sp500", old)
    assert (found.new.str.replace(data.SUFFIX, "") == found.old).all()
    assert not set(found.new) & set(world.ends_at)
    priced = data.priced_by_old(world.bought(), old, found)
    assert not priced[list(world.ends_at)].any().any() and priced["SYNA00.sh"].loc["2000-01-04":].all()


@pytest.mark.parametrize("rid", RIDS)
def test_nothing_vanished_means_the_same_result(rid):
    """Old and bought prices hold the same companies: C is B and C cut is C, to the last digit."""
    calm = toy.World(gone=0)
    one = run.RERUNS[rid]
    old = panel_of(calm.old(rid), one["span_word"][0])
    b = calm.bought()
    runner = books.Runner(rid, "test")
    # both from the parent's own first day, so that no band carries another past
    x = runner.run(old, "old", "B", "parent", {"*": -0.3}).daily
    made = data.new_dict(b, one["index"], toy.BENCH, kind=one["kind"], tables=calm.tables())
    late = {k: (v.loc["2000-01-03":] if k != "extra" else {q: w.loc["2000-01-03":] for q, w in v.items()}) for k, v in made.items()}
    y = runner.run(panel_of(late, one["span_word"][0]), "old", "C", "none", {}).daily
    assert (x["net"] - y["net"]).abs().max() < 1e-9
    gap = wave1.paired(run.within(y, one["span_word"]), run.within(x, one["span_word"]))
    assert abs(gap["points_a_year"]["difference"]) < 1e-9 and run.word(gap) == "stands"


def test_names_that_fall_before_they_vanish_flatter_the_old_figure():
    bad = toy.World(gone=30, fall=-1.2, seed=3)
    b, one = bad.bought(), run.RERUNS["mom_rot_sp500_d2"]
    made = data.new_dict(b, "sp500", toy.BENCH, kind="rotation", tables=bad.tables())
    full = books.run_comparison(panel_of(made, "2002-01-02"), "sp500", "equal", "C", run.HEADLINE,
                                data.delisting(b, made["extra"]["member"].columns, run.HEADLINE), "test").daily
    less = books.run_comparison(panel_of(bad.old("mom_rot_sp500_d2"), "2002-01-02"), "sp500", "equal", "B", "parent",
                                {"*": 0.0}, "test").daily
    gap = wave1.paired(run.within(full, one["span_word"]), run.within(less, one["span_word"]))
    assert run.word(gap) == "flattered"


@pytest.mark.parametrize("rid", RIDS)
def test_an_ending_reaches_the_book_the_day_after_the_last_price(rid, world):
    b, panel = world.bought(), new_panel(world, rid, "1999-02-02")
    columns = panel.extra["member"].columns
    loss = data.delisting(b, columns, run.HEADLINE)
    runner = books.Runner(rid, "test")
    got = runner.run(panel, "new", "C", run.HEADLINE, loss)
    free = runner.run(panel, "new", "C", "none", {k: 0.0 if v == -0.55 else v for k, v in loss.items()})
    hit = sorted((T(d["date"]), d["instrument"]) for d in got.diagnostics["delistings"] if loss[d["instrument"]] == -0.55)
    if not hit:
        pytest.skip("no failure was held")
    day, name = hit[0]
    assert panel.prices.index[panel.prices.index.get_loc(world.ends_at[name]) + 1] == day
    apart = (got.daily["net"] - free.daily["net"]).abs()
    assert apart[apart > 1e-12].index[0] == day                       # until then the two paths are one
    assert got.daily.at[day, "net"] < free.daily.at[day, "net"]


def test_an_ending_without_an_entry_stops_the_run(world):
    b = world.bought()
    import dataclasses

    short = dataclasses.replace(b, ends=b.ends.iloc[1:])
    with pytest.raises(KeyError):
        data.delisting(short, b.level.columns, run.HEADLINE)


# ------------------------------------------------------------------------------------ look-ahead
@pytest.mark.parametrize("rid", RIDS)
def test_no_order_moves_when_the_days_after_it_are_destroyed(rid, world):
    from bench import probes

    panel = new_panel(world, rid, run.RERUNS[rid]["span_whole"][0])
    got = probes.lookahead(lambda q: run.summed(books.orders(rid, q, "new")), panel, {}, cuts=2, seed=0)
    assert got.ok, got.message()


@pytest.mark.parametrize("name", ["equal", "top_tenth"])
def test_the_plain_books_do_not_look_ahead(name, world):
    from bench import probes

    f = {"equal": lambda q: books.equal_weights(q, "mom_rot_sp500"), "top_tenth": lambda q: books.top_tenth(q, "mom_rot_sp500", 10)}[name]
    got = probes.lookahead(f, new_panel(world, "mom_rot_sp500_d2"), {}, cuts=3, seed=0)
    assert got.ok, got.message()


def test_the_top_tenth_is_the_best_by_twelve_months_less_the_last(world):
    panel = new_panel(world, "mom_rot_sp500_d2")
    w = books.top_tenth(panel, "mom_rot_sp500", 5)
    d = w.index[100]
    i = panel.prices.index.get_loc(d)
    stocks = panel.prices[panel.extra["member"].columns]
    r = (stocks.iloc[i - 21] / stocks.iloc[i - 252] - 1)[panel.extra["member"].iloc[i].astype(bool)]
    assert set(w.columns[w.loc[d] > 0]) == set(r.nlargest(5).index)
    assert w.loc[d].sum() == pytest.approx(1.0)


# ------------------------------------------------------------------------------------ words
def gap(d, s, hi):
    return {"points_a_year": {"difference": d, "lo": 2 * d - hi, "hi": hi}, "sharpe": {"difference": s}}


def test_words():
    assert run.word(gap(-0.02, -0.06, -0.001)) == "flattered"
    assert run.word(gap(-0.02, -0.06, 0.001)) == "weaker"
    assert run.word(gap(-0.0099, -0.06, -0.001)) == "stands"
    assert run.word(gap(-0.02, -0.049, -0.001)) == "stands"
    assert run.higher(gap(0.01, 0.05, 0.03)) and not run.higher(gap(0.01, 0.04, 0.03))


def test_a_form_stands_out_only_with_all_five():
    days = pd.bdate_range("2000-01-03", periods=4000)
    rng = np.random.default_rng(1)
    fund = pd.Series(rng.normal(0.0003, 0.01, 4000), index=days)
    rf = pd.Series(0.0, index=days)
    good = run.against(fund + 0.0004 + rng.normal(0, 0.002, 4000), rf, fund)
    assert run.stands_out(good, good)["stands_out"] and run.lead_word(good) == "ahead"
    one = fund.copy()
    one.loc["2003"] += 0.003                                                       # all of the lead in one year
    lucky = run.against(one, rf, fund)
    assert not run.stands_out(lucky, lucky)["without_best_year"] and not run.stands_out(lucky, lucky)["stands_out"]
    assert run.lead_word(run.against(fund - 0.0001, rf, fund)) == "behind"


# ------------------------------------------------------------------------------------ the whole and the gates
def test_the_program_end_to_end_under_the_rules_of_the_side_reads(world, nl_root):
    rids = ["mom_rot_sp500_d2", "mom_div_d2", "sector_rel_high_leaders_d2"]
    old, new, rows = run.check(rids, world)
    assert set(rows["purpose"]) == {"robustness"} and len(rows) <= 170
    assert not (nl_root / "docs/research/next-level/registry.csv").exists()
    for rid in rids:
        assert new[rid]["word"] in ("flattered", "weaker", "stands")
        assert new[rid]["names"]["share_of_money_in_names_old_lacked"] > 0
        assert abs(sum(new[rid]["gaps"][k]["points_a_year"]["difference"] for k in ("C_less_C_cut", "C_cut_less_B"))
                   - new[rid]["gaps"]["C_less_B"]["points_a_year"]["difference"]) < 1e-9


def test_plan_and_settings_say_the_same():
    pre = prereg.load(run.ID)
    assert {s.name: (str(s.start), str(s.end)) for s in pre.side_reads} == run.panel_starts()
    assert run.codes_missing(pre) == [] and pre.max_tier == "C"
    for o in run.RERUNS.values():
        head = o.get("span_headline", o["span_word"])
        assert o["span_whole"][0] <= o["span_word"][0] <= head[0] < head[1] == o["span_word"][1]
    assert all(o["span_word"][1] <= run.CONFIG["end"] == "2021-12-31" for o in run.RERUNS.values())


def test_the_new_run_wants_the_old_one_of_the_same_plan_and_code():
    head = run.git("rev-parse", "HEAD").stdout.strip()
    old = {"prereg_sha256": "x", "code": {"commit": head}, "reruns": dict.fromkeys(RIDS)}
    run.same_as_old(old, "x", head)
    for bad in ({**old, "prereg_sha256": "y"}, {**old, "reruns": {RIDS[0]: None}}, {**old, "code": {"commit": "0" * 40}}):
        with pytest.raises(SystemExit, match="REFUSED"):
            run.same_as_old(bad, "x", head)


def test_the_chance_beside_stands_and_the_cause():
    wide = {"points_a_year": {"difference": 0.0, "lo": -0.08, "hi": 0.08}}
    assert run.seen(wide) == pytest.approx(76.9, abs=0.2)
    assert run.blamed_on_missing({"C_less_C_cut": {"points_a_year": {"difference": -0.012}}})
    assert not run.blamed_on_missing({"C_less_C_cut": {"points_a_year": {"difference": -0.008}}})


def test_two_shares_that_lie_still_are_not_one_company():
    days, rng = pd.bdate_range("2010-01-04", periods=250), np.random.default_rng(0)
    still = pd.DataFrame({k: 50 * np.exp(rng.normal(0, 0.0005, 250).cumsum()) for k in ("A", "B")}, index=days)
    assert not len(data.pairs(still[["A"]], still[["B"]]))
    assert len(data.pairs(still[["A"]], still[["A"]].set_axis(["B"], axis=1) * 3)) == 1


def test_the_bought_prices_stay_closed_without_the_heads_word(monkeypatch):
    monkeypatch.setattr(data, "require_versions", dict)
    monkeypatch.setattr(run.reader, "code_state", lambda code: {"commit": "0" * 40, "uncommitted": []})
    with pytest.raises((prereg.PreregError, SystemExit)):          # frozen or not: no run without a released commit
        run.main(["--new"])
    with pytest.raises(SystemExit, match="REFUSED"):
        run.released(None)
    with pytest.raises(SystemExit, match="REFUSED"):
        run.released(run.git("rev-parse", "HEAD").stdout.strip())
