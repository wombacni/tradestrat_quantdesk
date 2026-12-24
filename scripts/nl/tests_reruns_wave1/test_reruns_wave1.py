"""Tests of the wave 1 reruns on a made-up world: the identity check, the combined panel, the
parents' rules on it, the reading, and the whole run under the rules of a side read. No real price
is read and nothing is written to the registry.

    <python> -m pytest -q scripts/nl/tests_reruns_wave1
"""

from __future__ import annotations

import dataclasses
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg  # noqa: E402
from bench.panel import synthetic_panel  # noqa: E402

from tests_reruns_wave1 import data, rules, run, toy  # noqa: E402

RIDS = list(run.RERUNS)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root with copies of the three pre-registrations."""
    folder = tmp_path / "nlroot" / "docs" / "research" / "next-level" / "prereg"
    folder.mkdir(parents=True)
    source = ROOT / "docs" / "research" / "next-level" / "prereg"
    for name in ("reruns_wave1.md", "mom_div.md", "ndx_leaders.md", "frozen.csv"):
        shutil.copy(source / name, folder / name)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path / "nlroot"))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return tmp_path / "nlroot"


@pytest.fixture(scope="module")
def world():
    return toy.world(end="2020-06-30")


@pytest.fixture(scope="module")
def combined(world):
    return run.combine("mom_rot_sp500_d1", run.toy_inputs("mom_rot_sp500_d1", world),
                       world["sources"])


def panel_of(values: dict, start="2016-08-01"):
    return synthetic_panel(values["prices"], values["rf"], extra=values["extra"], eval_start=start)


def books(rid):
    return run.Books(rid, toy.BENCH, run.parents(), "test")


# -------------------------------------------------------------------------------- identity
def test_the_wrong_company_is_left_out(combined, world):
    verdict = combined["table"].set_index("label")["verdict"]
    assert verdict[toy.WRONG] == "returns differ"
    assert verdict[toy.UNLISTED] == "not on the lists of the time"
    assert verdict[toy.SHORT] == "does not cover the membership"
    for name in (toy.WRONG, toy.UNLISTED, toy.SHORT):
        assert f"{name}{data.SUFFIX}" not in combined["new"]["prices"]
    assert set(combined["names"].values()) == set(world["gone"])
    assert verdict[world["gone"][0]] == "same, lists only"        # no second source for this one
    assert (verdict[world["gone"][1:]] == "same").all()


def test_returns_alone_need_a_long_overlap(world):
    src = world["sources"]
    name = world["gone"][3]
    nowhere = dataclasses.replace(src, lists=src.lists[src.lists["label"] != name])
    gaps = pd.DataFrame([(name, pd.Timestamp("2016-01-04"), pd.Timestamp("2017-12-29"), 503)],
                        columns=["label", "start", "end", "sessions"])
    assert data.identify(gaps, nowhere, "sp500").iloc[0]["verdict"] == "same, returns only"
    brief = dataclasses.replace(nowhere, second=lambda *a: src.second(*a).loc["2016-01":"2016-03"])
    assert data.identify(gaps, brief, "sp500").iloc[0]["verdict"] == "not on the lists of the time"


def test_two_series_under_one_symbol_are_refused_unless_one_covers():
    days = pd.bdate_range("2016-01-04", periods=300)
    one = pd.Series(np.linspace(10, 20, 300), index=days)
    price = pd.DataFrame({"SYNQ": one, "SYNQ@2016": one.where(np.arange(300) < 40)})
    base = toy.world(end="2018-12-31", dead=1)["sources"]
    lists = pd.DataFrame({"label": "SYNQ", "ticker": "SYNQ",
                          "date": pd.date_range("2015-12-31", "2017-03-31", freq="QE")})
    src = dataclasses.replace(
        base, panel=dataclasses.replace(base.panel, price=price), lists=lists,
        symbol={"SYNQ": "SYNQ", "SYNQ@2016": "SYNQ"}, second=lambda *a: None)
    gaps = pd.DataFrame([("SYNQ", days[0], days[-1], 300)],
                        columns=["label", "start", "end", "sessions"])
    assert data.identify(gaps, src, "sp500").iloc[0]["panel_label"] == "SYNQ"
    both = dataclasses.replace(src, panel=dataclasses.replace(
        src.panel, price=price.assign(**{"SYNQ@2016": one * 2})))
    assert data.identify(gaps, both, "sp500").iloc[0]["verdict"] == "two companies under the symbol"


def test_gaps_keep_store_prices_and_ignore_stubs():
    days = pd.bdate_range("2016-01-04", periods=200)
    close = pd.DataFrame({"A": 1.0, "B": np.nan, "C": 1.0}, index=days)
    close.loc[days[100], "B"] = 5.0                              # a stub: one stored day
    close.loc[days[50:55], "A"] = np.nan                         # a short hole
    raw = pd.DataFrame({"label": ["A", "B", "OLDC"], "start": days[0], "end": pd.NaT})
    pieces = raw.assign(file=["A", "B", "C"])
    got = data.find_gaps(raw, pieces, close).set_index("label")
    assert list(got.index) == ["A", "B"]                          # OLDC is priced as C
    assert got.loc["A", "sessions"] == 5 and got.loc["B", "sessions"] == 200
    assert data.find_gaps(raw, pieces, close, drop_labels=("B",))["label"].tolist() == ["A"]


# --------------------------------------------------------------------------- combined panel
def test_old_columns_are_untouched_and_flags_end_with_the_last_trade(combined, world):
    old, new = world["old"], combined["new"]
    pd.testing.assert_frame_equal(new["prices"][old["prices"].columns], old["prices"])
    name = world["gone"][2]
    flags = new["extra"]["member"][f"{name}{data.SUFFIX}"]
    assert flags[flags].index[-1] == world["ends"][name]
    assert flags[flags].index[0] == pd.Timestamp("2016-01-04")
    assert data.twins(new, combined["names"]) == []


def test_marked_closes_are_neither_signal_nor_fill_but_the_last_one_stays(world):
    p = world["sources"].panel
    name = world["gone"][0]
    last, inside = p.price[name].last_valid_index(), p.price.index[30]
    suspect = p.suspect.copy()
    suspect.loc[[inside, last], name] = True
    got = data.usable_close(dataclasses.replace(p, suspect=suspect), name)
    assert np.isnan(got[inside]) and got[last] == p.close.at[last, name]


def test_nothing_missing_means_the_same_result(world):
    """No member lacks a price: C is B to the last digit, although the panel is full of names."""
    src = world["sources"]
    stay = {k: v[v["label"].str.startswith("SYNA")] for k, v in src.raw.items()}
    src = dataclasses.replace(src, raw=stay)
    for rid in RIDS:
        got = run.toy_inputs(rid, world)
        made = run.combine(rid, got, src)
        assert made["new"] is got.old and not made["names"]
        ends, _ = data.delistings(made["new"], made["names"], src, "by_reason_v1", -0.3)
        b = books(rid).run(panel_of(got.old), "B", "parent", {"*": -0.3})
        c = books(rid).run(panel_of(made["new"]), "C", "by_reason_v1", ends)
        pd.testing.assert_frame_equal(b.daily, c.daily)
        gap = run.paired(run.in_window(rid, c), run.in_window(rid, b))
        assert gap["points_a_year"] == {"difference": 0.0, "lo": 0.0, "hi": 0.0}


# ------------------------------------------------------------------------- the rules on it
@pytest.mark.parametrize("rid", RIDS)
def test_a_delisting_return_reaches_the_book(rid, combined, world):
    panel, book = panel_of(combined["new"]), books(rid)
    ends, why = data.delistings(combined["new"], combined["names"], world["sources"],
                                "by_reason_v1", 0.0)
    failed = {c for c, r in why.items() if r == "distress"}
    assert failed and all(ends[c] == -0.55 for c in failed)
    got = book.run(panel, "C", "by_reason_v1", ends)
    free = book.run(panel, "C", "none", dict.fromkeys(ends, 0.0))
    hit = {d["date"]: d["instrument"] for d in got.diagnostics["delistings"]
           if d["instrument"] in failed}
    assert hit
    day = min(hit)                                # until then the two paths are the same
    weight = got.held.at[pd.Timestamp(day), hit[day]]
    loss = got.daily.at[pd.Timestamp(day), "gross"] - free.daily.at[pd.Timestamp(day), "gross"]
    assert weight > 0 and loss == pytest.approx(-0.55 * weight)


@pytest.mark.parametrize("rid", RIDS)
def test_no_look_ahead(rid, combined):
    for one in run.probe_panel(panel_of(combined["new"], "2018-02-02"), rid, toy.BENCH,
                               run.parents(), cuts=3):
        assert one["ok"], one


@pytest.mark.parametrize("rid", RIDS)
def test_first_signal_with_an_added_name(rid, combined):
    """The first order that can hold an added company is the one the config and the
    pre-registration state (mom_div: in the cell of 100 names, which holds every eligible one)."""
    every = run.signals(rid, toy.BENCH, run.parents())
    _, signal, params = next(x for x in every if x[2].get("n", 100) == 100)
    orders = signal(panel_of(combined["new"]), **params)
    added = orders[list(combined["names"])].sum(axis=1)
    assert added[added > 0].index[0] == pd.Timestamp(run.RERUNS[rid]["first_signal"])


def test_rotation_adapter_equals_the_old_code(world):
    """The engine path of B against the old simulator on the same tables: the same book. The old
    code subtracts costs from the return, the engine multiplies: a difference of cost x return."""
    old = world["old"]
    panel = panel_of(old)
    cfg, spec, frozen = rules.rotation_rule("mom_rot_sp500")
    old_run = rules.rotation().LagRunner(rules.panel_data(panel, spec, toy.BENCH), cfg, 1)
    want = old_run.net(frozen).loc[panel.eval_start:]
    got = books("mom_rot_sp500_d1").run(panel, "B", "parent", {"*": 0.0}).daily["net"]
    assert (got - want).abs().max() < 2e-4
    assert np.corrcoef(got, want)[0, 1] > 0.99999


def test_rotation_settings_are_the_paper_books():
    paper = yaml.safe_load((ROOT / "config" / "paper.yaml").read_text())["books"]
    for parent in ("mom_rot_ndx100", "mom_rot_sp500"):
        cfg, spec, frozen = rules.rotation_rule(parent)
        for key in ("signal", "top_n", "weighting", "buffer", "overlay", "rebalance"):
            assert frozen[key] == paper[parent][key], (parent, key)
        assert cfg["signals"][frozen["signal"]] == paper[parent]["signal_def"]
        assert spec["benchmark"] == paper[parent]["benchmark"]


# ------------------------------------------------------------------------------ the reading
def path(net):
    index = pd.bdate_range("2017-01-02", periods=len(net))
    return pd.DataFrame({"net": net, "excess": net}, index=index)


def test_paired_difference_and_words():
    rng = np.random.default_rng(0)
    base = rng.normal(0.0005, 0.01, 2500)
    lower = run.paired(path(base - 0.0002), path(base))
    assert lower["points_a_year"]["difference"] == pytest.approx(-0.0504)
    assert lower["points_a_year"]["hi"] < 0
    assert lower["sharpe"]["difference"] == pytest.approx(-0.0002 / base.std(ddof=1) * 252**0.5)
    said = run.reading(lower, 3, 0.0)
    assert (said["reading"], said["claim_missing_names_flattered"]) == ("flattered", "supported")
    noisy = run.paired(path(base - 0.0001 + rng.normal(0, 0.01, 2500)), path(base))
    assert noisy["points_a_year"]["lo"] < 0 < noisy["points_a_year"]["hi"]
    higher = run.reading(run.paired(path(base + 0.0002), path(base)), 3, 0.0)
    assert (higher["reading"], higher["beyond_chance"]) == ("better", True)
    small = run.reading(run.paired(path(base - 0.00001), path(base)), 3, 0.02)
    assert small["reading"] == "unchanged" and small["drift_to_explain_first"]
    assert small["claim_missing_names_flattered"] == "falsified for this record"
    assert run.reading(lower, 0, 0.0)["reading"].startswith("not tested")


# ------------------------------------------------------------------------------ the whole run
def test_the_run_end_to_end_under_the_rules_of_a_side_read(world, nl_root):
    out, rows = run.check(RIDS, world)
    assert set(out) == set(RIDS)
    assert len(rows) <= 80 and set(rows["hypothesis_id"]) == set(RIDS)
    assert set(rows["purpose"]) == {"robustness"}
    assert not (nl_root / "docs" / "research" / "next-level" / "registry.csv").exists()
    for one in out.values():
        assert {"A", "B", "C", "C_flat_30", "C_strict_v1"} <= set(one["paths"])
        assert one["new_names"]["C"]["of_these_added_names"] > 0
        assert one["reading"]["reading"] in ("flattered", "better", "unchanged")


def test_the_pre_registration_and_the_config_say_the_same():
    pre = prereg.load(run.ID)
    sides = {s.name: s for s in pre.side_reads}
    assert set(sides) == {f"{r}_{k}" for r in RIDS for k in ("old", "new")}
    for rid, one in run.RERUNS.items():
        for kind in ("old", "new"):
            assert str(sides[f"{rid}_{kind}"].start) == one["first_return_day"]
            assert str(sides[f"{rid}_{kind}"].end) == run.CONFIG["end"]
    assert run.codes_missing(pre) == []
    assert pre.max_tier == "C"


def test_a_real_run_refuses_a_file_that_is_not_frozen(monkeypatch, tmp_path):
    monkeypatch.setattr(run, "require_data", dict)
    monkeypatch.setattr(prereg, "frozen_path", lambda: tmp_path / "frozen.csv")   # no row for it
    with pytest.raises(prereg.PreregError, match="not frozen"):
        run.main(["--only", RIDS[0]])
