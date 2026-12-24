"""Tests of the wave 2 reruns on made-up worlds: sectors of added companies, the adapter to the
sector rules, the mapping of releases to panel series, the cut of reused tickers, the count of
faulty positions, and the whole run under the rules of a side read. No real price is read and
nothing is written to the registry.

    <python> -m pytest -q scripts/nl/tests_reruns_wave2
"""

from __future__ import annotations

import shutil
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT / "scripts", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402
from tests_earn_reaction import data as base  # noqa: E402
from tests_earn_reaction import rule as earn_rule  # noqa: E402
from tests_reruns_wave1 import data as wave1  # noqa: E402

from tests_reruns_wave2 import events, run, sectors, toy  # noqa: E402

SECTOR = [r for r, x in run.RERUNS.items() if x["kind"] == "sector"]
EARNINGS = [r for r in run.RERUNS if r not in SECTOR]
NAMES = sorted(sectors.sr.SECTOR_ETF)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root with copies of the pre-registrations, and no store."""
    folder = tmp_path / "nlroot" / "docs" / "research" / "next-level" / "prereg"
    folder.mkdir(parents=True)
    source = ROOT / "docs" / "research" / "next-level" / "prereg"
    for name in ("reruns_wave2.md", "earn_reaction.md", "pre_announce.md", "frozen.csv"):
        shutil.copy(source / name, folder / name)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nlroot"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return tmp_path / "nlroot"


@pytest.fixture(scope="module")
def sector_world():
    return toy.sector_world(end="2020-06-30")


@pytest.fixture(scope="module")
def combined(sector_world):
    return run.sector_combine(sector_world, "2020-06-30")


@pytest.fixture(scope="module")
def earnings():
    """The three dicts of earn_reaction_d1 on made-up data."""
    with toy.event_world() as world:
        made = run.event_combine("earn_reaction_d1", world)
        return {**made, "split": run.split_dict("earn_reaction_d1", made["gaps"])}, world


def panel_of(values, start="2016-12-01"):
    return synthetic_panel(values["prices"], values["rf"], extra=values["extra"], eval_start=start)


# ------------------------------------------------------------------- sectors of added companies
def test_a_dated_label_counts_from_the_session_after_the_list_and_hand_labels_fill_only_gaps():
    days = pd.bdate_range("2016-01-04", "2016-12-30")
    lists = pd.DataFrame(
        [("X", "2015-12-31", "Technology", "dated"),
         ("X", "2016-06-30", "Telecom & Media", "dated"),
         ("Y", "2015-12-31", "Energy", "nearest"), ("FRC", "2015-12-31", None, None),
         ("Z", "2015-12-31", "Shell & Blank Check", "dated")],
        columns=["label", "date", "sector", "sector_basis"])
    lists["date"] = pd.to_datetime(lists["date"])
    lists["known_from"] = lists["date"]
    got = sectors.dated_sectors(["X", "Y", "FRC", "Z", "NONE"], days, lists, NAMES)
    assert got.loc["2016-06-30", "X"] == NAMES.index("Information Technology")
    assert got.loc["2016-07-01", "X"] == NAMES.index("Communication")
    assert (got[["Y", "Z", "NONE"]] == -1).all().all()       # nearest: a later filing, not used
    assert (got["FRC"] == NAMES.index("Financials")).all()
    bare = sectors.dated_sectors(["FRC"], days, lists, NAMES, by_hand=False)
    assert (bare == -1).all().all()
    with pytest.raises(ValueError, match="not in the config"):
        sectors.dated_sectors(["X"], days, lists.assign(sector="Space"), NAMES)


def test_config_sectors_are_the_parents():
    c = sectors.CONFIG["sectors"]
    assert set(c["to_parent"].values()) == set(NAMES)
    assert set(c["by_hand"].values()) <= set(NAMES)


def test_store_columns_are_untouched_and_added_ones_have_every_table(combined):
    old, new = combined["old"], combined["new"]
    for key, table in old["extra"].items():
        pd.testing.assert_frame_equal(new["extra"][key][table.columns], table)
    added = list(combined["names"])
    assert added and all(set(added) <= set(v.columns) for v in new["extra"].values())
    unlabelled = [c for c in added if (new["extra"]["sector"][c] < 0).all()]
    assert len(unlabelled) == 1
    assert combined["coverage"]["sectors"]["on_none"] == [combined["names"][unlabelled[0]]]
    ctx = sectors.panel_ctx(panel_of(new), "SYN_SPY")
    assert not ctx.panel()["ok"][:, ctx.cols.index(unlabelled[0])].any()     # stays out


# --------------------------------------------------------------------------- the sector rules
@pytest.mark.parametrize("rid", SECTOR)
def test_the_engine_path_is_the_parents_own_book(rid, combined):
    """B through the bench engine against ``corrections.sector_relative.book`` on one panel."""
    one = run.RERUNS[rid]
    panel = panel_of(combined["old"])
    code, cand = sectors.parent(), one["candidate"]
    params = {**code.CFG["candidates"][cand]["fixed"],
              **sectors.record_choices(one["parent"])[-1][2]}
    ctx = sectors.panel_ctx(panel, "SYN_SPY")
    want = code.book(ctx, cand, params, 1, panel.rf)
    got = engine.run_weights(panel, sectors.weights(panel, cand, params, "SYN_SPY"),
                             engine.Costs(bps=5), cash="tbill", info=None, missing="hold",
                             delisting={"*": 0.0}).daily
    idle = (1 - want.long) * panel.rf
    net = (want.gross + idle - want.cost).loc[got.index]
    assert got["exposure"].max() > 0.5
    assert (got["net"] - net).abs().max() < 1e-4
    assert np.corrcoef(got["net"], net)[0, 1] > 0.99999


@pytest.mark.parametrize("rid", SECTOR)
def test_first_signal_with_an_added_company(rid, combined, sector_world):
    one = run.RERUNS[rid]
    fixed = sectors.parent().CFG["candidates"][one["candidate"]]["fixed"]
    panel = panel_of(combined["new"])
    first = []
    for _, stop, p in sectors.record_choices(one["parent"]):
        if stop < pd.Timestamp("2017-01-01"):
            continue
        orders = sectors.weights(panel, one["candidate"], {**fixed, **p}, "SYN_SPY")
        held = orders[list(combined["names"])].sum(axis=1)
        first.append(held[held > 0].index[0])
    assert min(first) == pd.Timestamp(one["first_signal"])


@pytest.mark.parametrize("rid", SECTOR)
def test_no_look_ahead_in_the_sector_rules(rid, combined):
    for one in run.probe_panel(panel_of(combined["new"]), rid, run.parents(), "SYN_SPY", cuts=3):
        assert one["ok"], one


def test_a_delisting_return_reaches_the_sector_book(combined, sector_world):
    panel = panel_of(combined["new"])
    ends, why = wave1.delistings(combined["new"], combined["names"], sector_world.src,
                                 "by_reason_v1", 0.0)
    orders = sectors.weights(panel, "b2", {"theta": 0.75, "theta_exit": 0.0, "cap": 0.05},
                             "SYN_SPY")
    got = engine.run_weights(panel, orders, engine.Costs(bps=5), cash="tbill", info=None,
                             missing="hold", delisting=ends)
    failed = [d for d in got.diagnostics["delistings"] if why.get(d["instrument"]) == "distress"]
    assert failed and all(d["return"] == -0.55 for d in failed)


def test_stitch_takes_each_year_from_its_cell_and_charges_the_switch():
    days = pd.bdate_range("2018-12-31", periods=6)
    frame = pd.DataFrame({"net": 0.01, "excess": 0.01, "exposure": 1.0}, index=days)

    def result(net):
        return SimpleNamespace(daily=frame.assign(net=net, excess=net),
                               held=pd.DataFrame({"A": 1.0}, index=days),
                               diagnostics={"delistings": []})

    a, b = {"q": 1}, {"q": 2}
    cells = {sectors.key_of(a): result(0.01), sectors.key_of(b): result(0.02)}
    choices = [(days[0], days[2], a), (days[3], pd.Timestamp.max, b)]
    net = sectors.stitch(cells, choices, 10.0).daily["net"]
    assert net.tolist() == pytest.approx([0.01, 0.01, 0.01, 0.02 - 0.001, 0.02, 0.02])
    with pytest.raises(ValueError, match="do not cover"):
        sectors.stitch(cells, choices[:1], 10.0)


# --------------------------------------------------------------------- releases to panel series
def test_every_case_of_the_mapping(earnings):
    made, _ = earnings
    verdict = made["pairs"].set_index("ticker")["verdict"]
    assert verdict["SYN001"] == "same"
    assert verdict[toy.OTHER_CIK] == "same, returns only"
    assert verdict[toy.WRONG] == "returns differ"
    assert verdict["SYNRUA"] == "same"                 # the later company does not disturb it
    table = made["old"]["extra"]["events"].assign(label=made["labels"]["label"].to_numpy(),
                                                  verdict=made["labels"]["verdict"].to_numpy())
    late = table[table["available"] >= "2019-01-01"]
    assert late.loc[late["ticker"] == toy.WRONG, "label"].isna().all()
    assert set(late.loc[late["ticker"] == "SYN139", "verdict"]) == {"company not in the panel"}
    assert table.loc[table["available"] < "2016-01-01", "label"].isna().all()


def test_ticker_or_cik_alone_need_a_long_agreement(earnings, monkeypatch):
    made, world = earnings
    monkeypatch.setitem(events.RULES, "overlap_alone", 10_000)
    pairs, labels = events.identify(made["old"]["extra"]["events"], made["old"], world.src,
                                    world.lists)
    assert pairs.set_index("ticker")["verdict"][toy.OTHER_CIK] == "ticker only, not confirmed"


def test_panel_columns_hold_the_panels_own_numbers(earnings):
    made, world = earnings
    new, p = made["new"], world.src.panel
    name = toy.SPLIT + events.SUFFIX
    inside = p.price.index[p.price.index >= "2017-01-03"]
    pd.testing.assert_series_equal(new["extra"]["raw"].loc[inside, name],
                                   p.price.loc[inside, toy.SPLIT], check_names=False)
    dollars = p.price[toy.SPLIT] * p.volume[toy.SPLIT]
    pd.testing.assert_series_equal(new["extra"]["dollar"].loc[inside, name], dollars.loc[inside],
                                   check_names=False)
    # one split basis: the made-up volume before it was divided by factors
    truth = made["old"]["extra"]["volume"].loc[inside, toy.SPLIT]
    assert np.allclose(new["extra"]["volume"].loc[inside, name], truth)
    assert not np.allclose(p.volume.loc[inside, toy.SPLIT], truth)
    gone = new["extra"]["delisting"].set_index("symbol")["ret"]
    assert gone["SYNRUA@2024" + events.SUFFIX] == pytest.approx(0.01)
    assert gone[toy.CARRIED + events.SUFFIX] == -0.55


# ----------------------------------------------------------------------------- reused tickers
def test_a_gap_is_a_cut_unless_the_same_company_reports_on_both_sides(earnings):
    made, _ = earnings
    gaps = made["gaps"].set_index("column")
    assert set(gaps.index) == {base.PREFIX + t for t in toy.REUSED}
    assert not gaps["same_company"].any()
    values = {"extra": {k: made["old"]["extra"][k] for k in ("raw", "events")}}
    one = values["extra"]["events"].iloc[[0]].assign(
        ticker="SYNRUA", cik=gaps.loc["S:SYNRUA", "before"], available=pd.Timestamp("2025-01-06"))
    values["extra"]["events"] = pd.concat([values["extra"]["events"], one], ignore_index=True)
    assert events.reused(values).set_index("column")["same_company"]["S:SYNRUA"]


def test_the_split_build_changes_the_reused_tickers_only(earnings):
    made, _ = earnings
    old, split = made["old"], made["split"]
    others = [c for c in old["prices"].columns if events.ticker_of(c) not in toy.REUSED]
    pd.testing.assert_frame_equal(old["prices"][others], split["prices"][others])
    for name, day in toy.REUSED.items():
        column = base.PREFIX + name
        assert split["prices"][column].last_valid_index() == pd.Timestamp(day)
        assert old["prices"][column].last_valid_index() > pd.Timestamp(day)
        row = split["extra"]["delisting"].set_index("symbol").loc[column]
        assert row["ret"] == 0.0 and row["reason"] == "deal"        # the parent's own rule


def test_a_later_release_under_the_ticker_goes_to_the_later_piece():
    gaps = pd.DataFrame({"column": ["AAA", "S:BBB"], "back": pd.to_datetime(["2020-01-06"] * 2),
                         "same_company": [False, True]})
    cuts = events._Cuts(gaps)
    table = pd.DataFrame({"ticker": ["AAA", "AAA", "BBB", None],
                          "available": pd.to_datetime(["2019-01-02", "2020-01-06", "2021-01-04",
                                                       "2021-01-04"])})
    assert cuts.rename(table)["ticker"].tolist()[:3] == ["AAA", "AAA#1", "BBB"]
    days = pd.to_datetime(["2019-01-02", "2020-01-06", "2020-01-07"]).to_numpy()
    assert cuts.stretch("AAA", days, "AAA").tolist() == [True, False, False]
    assert cuts.stretch("AAA#1", days, "AAA").tolist() == [False, True, True]
    # a source without a gap of its own is not cut
    assert cuts.stretch("AAA#1", days, "S:AAA").tolist() == [True, True, True]


def test_patches_are_taken_back(earnings):
    before = base.read_store
    with pytest.raises(RuntimeError), events.patched(read_store=None):
        raise RuntimeError
    assert base.read_store is before


def test_faulty_positions_are_told_apart():
    days = pd.bdate_range("2021-01-04", periods=60)
    price = pd.DataFrame(10.0, index=days, columns=["F", "H", "W", "P", "OK"])
    price.iloc[10:40, 0], price.iloc[10:18, 1] = np.nan, np.nan
    price.iloc[40:, 0] = 15.0
    held = pd.DataFrame(0.1, index=days, columns=price.columns)
    releases = pd.DataFrame({"ticker": ["W", "P", "OK"], "available": days[0]})
    labels = pd.DataFrame({"label": [None, "PP", "QQ"],
                           "verdict": ["returns differ", "same", "same"]})
    ends = pd.DataFrame({"label": ["PP"], "last": [days[30]]})
    src = SimpleNamespace(panel=SimpleNamespace(ends=ends))
    gaps = pd.DataFrame({"column": ["F"], "last": [days[9]], "same_company": [False]})
    values = {"prices": price, "extra": {"events": releases}}
    got = events.faulty(SimpleNamespace(held=held), values, gaps, labels, src, days[0])
    count = {k: v["positions"] for k, v in got.items() if isinstance(v, dict)}
    assert count == {"frozen_other_company": 1, "frozen_same_company": 1, "wrong_company": 1,
                     "past_the_last_trade": 1}
    assert got["positions"] == 5
    assert got["frozen_other_company"]["booked_points_a_year"] == pytest.approx(0.05 * 252 / 60)


@pytest.mark.parametrize("rid", EARNINGS)
def test_no_look_ahead_in_the_earnings_books(rid, earnings):
    made, world = earnings
    values = made["new"]
    few = [c for c in values["extra"]["raw"].columns][:70] if rid.startswith("pre") \
        else list(values["extra"]["raw"].columns)
    funds = {"SPY": "SYNSPY", "IWM": "SYNIWM"}
    extra = {k: v[few] if k in ("raw", "volume", "dollar") else v
             for k, v in values["extra"].items()}
    rename = {c: c.replace(base.PREFIX, "SYNSET") for c in few}
    prices = values["prices"][[*funds, *few]].rename(columns={**funds, **rename})
    extra |= {k: extra[k].rename(columns=rename) for k in ("raw", "volume", "dollar")}
    panel = synthetic_panel(prices, values["rf"], extra=extra, eval_start="2024-01-02")
    for one in run.probe_panel(panel, rid, run.parents(), "SYNSPY", cuts=2):
        assert one["ok"], one


# ------------------------------------------------------------------------------ the whole run
def test_the_run_end_to_end_under_the_rules_of_a_side_read(nl_root):
    out, rows = run.check(list(run.RERUNS))
    assert len(rows) <= 90 and set(rows["hypothesis_id"]) == set(run.RERUNS)
    assert set(rows["purpose"]) == {"robustness"}
    assert not (nl_root / "docs" / "research" / "next-level" / "registry.csv").exists()
    for rid in SECTOR:
        assert {"A", "B", "C", "C_flat_30", "C_strict_v1"} <= set(out[rid]["paths"])
        assert out[rid]["new_names"]["C"]["of_these_added_names"] > 0
    for rid in EARNINGS:
        for one in out[rid]["readings"].values():
            assert {"A", "B", "S", "C", "C_flat_30", "C_strict_v1"} <= set(one["paths"])
            assert one["fault_alone"]["days_that_differ"] > 0
        touched = out[rid]["faulty_positions"]
        frozen = {p: sum(c["frozen_other_company"]["positions"] for c in x.values())
                  for p, x in touched.items()}
        assert frozen["B"] >= 3 and frozen["S"] == frozen["C"] == 0
        assert sum(c["past_the_last_trade"]["positions"] for c in touched["B"].values()) > 0


def test_the_pre_registration_and_the_config_say_the_same():
    pre = prereg.load(run.ID)
    sides = {s.name: s for s in pre.side_reads}
    want = {f"{r}_{k}" for r in SECTOR for k in ("old", "new")} \
        | {f"{r}_{k}" for r in EARNINGS for k in ("old", "split", "new")}
    assert set(sides) == want
    for name, side in sides.items():
        one = run.RERUNS[name.rsplit("_", 1)[0]]
        assert str(side.start) == one["first_return_day"]
        assert str(side.end) == one.get("end", run.CONFIG["end"])
    assert run.codes_missing(pre) == []
    assert pre.max_tier == "C"


def test_the_window_is_the_parents_and_the_panel_serves_every_look_back():
    parents = run.parents()
    for rid in EARNINGS:
        one, pre = run.RERUNS[rid], parents[run.RERUNS[rid]["kind"]]
        assert (one["first_return_day"], one["end"]) == (str(pre.locked_start), str(pre.locked_end))
    from tests_pre_announce import rule as pre_rule

    lag = pre_rule.CONFIG["concentration"]["lag_months"] + 1
    for reading in run.RERUNS["pre_announce_d1"]["readings"]:
        month = pd.Period(reading["start"], "M")
        width = max(pre_rule.window_months(c, month) for c in (
            pre_rule.CELLS if reading["cell"] == "average" else [reading["cell"]]))
        assert month - lag - width + 1 >= pd.Period("2016-01", "M")
    assert earn_rule.CONFIG["signal"]["reference_sessions"] == 252


def test_a_real_run_refuses_a_file_that_is_not_frozen(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "require_data", dict)
    monkeypatch.setattr(prereg, "frozen_path", lambda: tmp_path / "frozen.csv")   # no row for it
    with pytest.raises(prereg.PreregError, match="not frozen"):
        run.main(["--only", SECTOR[0]])


def test_a_changed_file_of_the_store_stops_the_run(monkeypatch, tmp_path):
    monkeypatch.setattr(run.store, "root", lambda *a: tmp_path)
    monkeypatch.setitem(run.CONFIG, "data_versions", {})
    monkeypatch.setitem(run.CONFIG, "pinned_files", {"x.csv": "0" * 16})
    (tmp_path / "x.csv").write_text("changed")
    with pytest.raises(run.data_version.DataChanged):
        run.require_data()
