"""The two programs of the read from the first command to the last file, on a made-up store whose
made-up raw files go on to 31 January 2026. About five minutes. Nothing real is opened.

In the market: a hole of 25 contracts on 10 March 2025, a coin that stops for three hours on 15
January 2025 and comes back at five times its price, a hidden score worth ``EDGE`` a day.
"""

from __future__ import annotations

import contextlib
import copy
import dataclasses
import io
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "week_rank")]
import v2_books as vb  # noqa: E402
import v2_fits as vf  # noqa: E402
import v2_madeup as made  # noqa: E402
import v2_raw as raw  # noqa: E402
import v2_read as rd  # noqa: E402
import v2_run as vr  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_tables as vt  # noqa: E402
import wr_madeup as mu  # noqa: E402
import wr_sister as ws  # noqa: E402
from tests_crypto_models.settings import CONFIG as MODELS  # noqa: E402

EDGE, ROW = 0.003, {"commit": "c" * 40, "sha256": "s" * 64, "time": "now"}
REAL_DOOR = v2.require_read
CFG = v2.config()
CFG["read"] |= {"decisions": ["2025-01-01 00:00", "2026-01-31 20:00"], "end": "2026-01-31"}
CFG["first"] |= {"largest_perpetuals": 25}
# the made-up market gives open interest to a few contracts only; every other limit is the plan's
CFG["read"]["quality"] = CFG["read"]["quality"] | {"perpetual_hours_without_open_interest": 0.95}


@contextlib.contextmanager
def tiny_models():
    """Small forms of the three models, a few rounds and passes."""
    keep = copy.deepcopy(MODELS["models"])
    m = MODELS["models"]
    m["M1"].update(leaves=[8], rows_a_leaf=[500], rounds=15, patience=5)
    m["M2"].update(width=8, blocks=2, embedding=16, hours=48, days=20, rates=[0.003], passes=1,
                   patience=1, batch=512)
    try:
        yield
    finally:
        for k, v in keep.items():
            m[k].clear()
            m[k].update(v)


@pytest.fixture(scope="module")
def read(tmp_path_factory):
    """The first program: stopped by the comparison, broken off after the fits, then finished."""
    root = tmp_path_factory.mktemp("read")
    patch = pytest.MonkeyPatch()
    patch.setenv("QUANTDESK_STORE", str(root / "store"))
    patch.setenv("QUANTDESK_NL_ROOT", str(root))
    (root / "docs/research/next-level").mkdir(parents=True)
    trials = root / "trials.csv"
    trials.write_text(vr.wr.TRIALS.read_text().splitlines()[0] + "\n")
    mu.write(root / "store", seed=4)
    limit = rd.limit_of(CFG)
    truth = made.write_read(limit, EDGE)
    patch.setattr(vr.wr, "TRIALS", trials)
    patch.setattr(vr, "RESULTS", root / "results")
    patch.setattr(v2, "require_go", lambda: ROW)
    patch.setattr(v2, "require_read", lambda: ROW)
    patch.setattr(raw, "prove", lambda *_: pd.DataFrame({"different": [0], "coins_not_stored": 0}))
    p = rd.Place(root / "read", root / "panel", seeds=2, processes=1)
    p.panel.mkdir()
    said = []
    out = {"root": root, "place": p, "truth": truth, "trials": trials, "said": said}

    def panel(times):
        for k, x in truth["panel"].items():
            (x * times if k == "close" else x).to_parquet(p.panel / f"{k}.parquet")
    try:
        with np.errstate(all="ignore"), tiny_models(), contextlib.redirect_stdout(io.StringIO()
                                                                                 ) as shown:
            panel(1.001)                                      # a tenth of a per cent away
            gone = next(raw.tables.archive().rglob("S11USDT-1h-2025-06.zip"))
            gone.rename(gone.with_suffix(".away"))
            with pytest.raises(SystemExit, match="1 planned files are missing"):
                rd.run("forecasts", CFG, said.append, None, p)
            gone.with_suffix(".away").rename(gone)
            with pytest.raises(SystemExit) as stop:
                rd.run("forecasts", CFG, said.append, "the file was found", p)
            out["stop"], out["after_stop"] = str(stop.value), sorted(
                x.name for x in p.folder.iterdir())
            panel(1.0)
            own = vf.store

            def breaks(*_):
                raise RuntimeError("the lid was closed")
            patch.setattr(vf, "store", breaks)
            with pytest.raises(SystemExit):                   # not a second time in silence
                rd.run("forecasts", CFG, said.append, None, p)
            with pytest.raises(RuntimeError):
                rd.run("forecasts", CFG, said.append, "the panel was mended", p)
            patch.setattr(vf, "store", own)
            out["got"] = rd.run("forecasts", CFG, said.append, "the lid was closed", p)
        out["shown"] = shown.getvalue()
        yield out
    finally:
        patch.undo()


# ----------------------------------------------------------------------------- the first program
def test_it_stops_at_the_comparison_before_any_fit(read):
    assert "STOP below the agreement" in read["stop"]
    assert read["after_stop"] == ["commit.txt", "missing.csv", "panel.json",
                                  "panel_differences.csv", "tables"]
    x = json.loads((read["place"].folder / "panel.json").read_text())
    assert x["passed"] and x["share"] > 0.999 and x["counts"]["equal"] > 10000
    others = pd.read_csv(read["place"].folder / "panel_differences.csv")
    assert not others["word"].isin(["close", "funding"]).any()


def test_the_tables_have_the_hole_and_the_jumps(read):
    j = vt.load(read["place"].folder / "tables", "2024-06-01")
    assert j.holes["hour"].unique().tolist() == [(made.HOLE - pd.Timestamp("2025-01-01 01:00"))
                                                 // vt.HOUR] and len(j.holes) >= 20
    cut = [x for x in j.jumps if x["new_coin"]]
    assert sorted((x["market"], x["symbol"], x["hours_without_trade"]) for x in cut) == [
        ("spot", "S10USDT", 3), ("um", "S10USDT", 3)]
    um = j.filled()
    k = j.holes.iloc[0]
    at = int(k["hour"]) + j.old_hours
    assert um["trades"][int(k["contract"]), at] == 1
    spot = j.get("spot", "close", [int(k["mate"])])[0]
    assert um["close"][int(k["contract"]), at] == pytest.approx(spot[at] * k["ratio"], rel=1e-6)
    assert np.isnan(j.get("um", "close", [int(k["contract"])])[0, at])


def test_the_forecasts_are_complete_and_their_hash_is_entered(read):
    p, got = read["place"], read["got"]
    times, names, z = vb.forecasts(p.forecasts)
    assert times[0] == pd.Timestamp("2025-01-01") and times[-1] == pd.Timestamp("2026-01-31 20:00")
    assert got["decisions"] == len(times) == 396 * 6
    assert names[-1] == "S10USDT/S10/1" and len(set(names)) == len(names)
    assert vf.digest(p.forecasts) == got["sha256"]
    rows = pd.read_csv(read["trials"])
    mine = rows[rows["params"] == rd.HASH]
    assert len(mine) == 1 and got["sha256"] in mine["note"].iloc[0]
    started = rows["params"].str.startswith("read, forecasts started")
    assert started.sum() == 4 and mine.index[0] > rows.index[started][-1]
    fits = pd.read_csv(p.folder / "fits.csv")
    assert fits["found"].all() and len(fits) == 10            # all from the run that broke off
    assert not (p.folder / "bars.npy").exists()
    assert got["inputs_checked"]["further_than_a_thousandth"] == 0
    with pytest.raises(SystemExit, match="first complete set"):
        rd.run("forecasts", CFG, print, "once more", p)


def test_nothing_that_speaks_of_outcomes_is_shown_or_stored(read):
    p = read["place"]
    text = "\n".join(map(str, read["said"])) + read["shown"]
    files = {x.name: x.read_text() for x in p.folder.rglob("*") if x.suffix in (
        ".json", ".csv") and x.parent.name != "tables"}
    assert {"forecasts.json", "fits.csv", "panel.json"} <= set(files)
    for name, x in {"what was said": text, **files}.items():
        for word in ("loss", "return", "spread", "sharpe", "correlation", "setting", "penalty"):
            assert word not in x.lower(), (name, word)
    for x in (p.folder / "fits").glob("*.npz"):
        d = np.load(x)
        assert set(d.files) == {"z", "setting"} and "loss" not in str(d["setting"])
        assert set(json.loads(str(d["setting"]))) <= {"penalty", "leaves", "rows_a_leaf", "rounds",
                                                      "rate", "passes"}
    assert set(np.load(p.forecasts).files) == {"times", "names", "m", "i", "M0", "M1", "M2"}
    # the functions of crypto_models do give a loss, and it would be caught
    assert vf.clean({"penalty": 1, "loss": 0.5}) == {"penalty": 1}


def test_her_panel_from_the_joined_tables_is_hers(tmp_path):
    """On stored hours to 2024, cut in two at 1 July 2024: every column of every hour."""
    before = os.environ.get("QUANTDESK_STORE")
    try:
        mu.write(tmp_path / "store", seed=6)
        old = raw.wi.folder()
        n5 = 12 * len(raw.tables.grid("spot", 60))
        names = raw.wi.coins("spot")["coin"].tolist()
        (old / "spot_5" / "done.json").write_text(json.dumps({"names": names}))
        for k in ("buy", "quote"):
            np.save(old / "spot_5" / f"{k}.npy", np.zeros((len(names), n5), np.int8))
        j = vt.from_stored("2024-07-01", "2025-01-01", "2020-01-01")
        hers = ws.Panels(None, tmp_path / "work")
        mine = vb.Panels(j, {k: j.get("um", k) for k in ("close", "hs", "quote", "funding")})
        for hour in (0, 8, 20):
            a, b = hers.get(hour), mine.get(hour)
            for k, x in b.items():
                y = a[k].loc[:x.index[-1]]
                pd.testing.assert_frame_equal(x.loc[y.index], y, check_freq=False,
                                              check_names=False, check_column_type=False)
            assert len(b["close"]) >= len(a["close"]) and len(b) == 8
    finally:
        os.environ["QUANTDESK_STORE"] = before or ""


# ---------------------------------------------------------------------------- the second program
def give(read, name, part, noise, seed) -> rd.Place:
    """A read of its own with forecasts that know ``part`` of the hidden score: file, hash, row."""
    p = copy.copy(read["place"])
    f = dict(np.load(p.forecasts))
    folder = read["root"] / name
    folder.mkdir()
    (folder / "tables").symlink_to(p.folder / "tables")
    p.folder = folder
    score, rng = read["truth"]["score"], np.random.default_rng(seed)
    times, names = pd.DatetimeIndex(f["times"]), [str(x).split("/")[0] for x in f["names"]]
    at = {c.split("/")[0]: i for i, c in enumerate(score.columns)}
    rows = score.index.get_indexer(times + vt.HOUR)
    known = score.to_numpy()[rows[f["m"]], np.array([at[n] for n in names])[f["i"]]]
    for k in vf.MODELS:
        f[k] = (part * known + noise * rng.normal(size=len(known))).astype(np.float32)
    np.savez(p.forecasts, **f)
    trials = folder / "trials.csv"
    trials.write_text(read["trials"].read_text().splitlines()[0] + "\n")
    vr.wr.TRIALS = trials
    vr.line(rd.HASH, "x", "none", f"sha256 {vf.digest(p.forecasts)}; made up", "locked")
    return p


def books(read, p, check=1.2, again=None):
    said = io.StringIO()
    with np.errstate(all="ignore"), contextlib.redirect_stdout(said):
        res = rd.run("books", CFG, lambda _: None, again, p, {"check": check, "first": 1.38},
                     p.folder / "results")
    return res, said.getvalue()


@pytest.fixture(scope="module")
def good(read):
    return *books(read, p := give(read, "good", 1.0, 0.5, 1)), p


def test_confirmed_with_a_held_jump_and_all_its_files(read, good):
    from bench import registry

    res, said, p = good
    assert res["verdict"] == "CONFIRMED" and set(res["runs"]) == {"main", "held jumps booked"}
    assert [x["coin"] for x in res["held_jumps"]] == ["S10USDT/S10/0"]
    for x in res["runs"].values():
        assert list(x["forms"]) == CFG["forms_read"] and len(x["forms"]) == 10
    # the jump to five times the price: a short loses its stake, a long gains; it is booked once
    a, b = (res["runs"][k]["forms"]["stakes"] for k in ("main", "held jumps booked"))
    assert a["return"] != b["return"] and a["days"] == b["days"] == 389
    x = res["runs"]["main"]["forms"]
    assert set(a["years"]) == {"2025", "2026"} and x["at 10 bp"]["cost"] > 1.4 * a["cost"]
    assert x["leverage shared margin"]["stakes"]["lost"] == 0
    assert 0 < x["leverage shared margin"]["least_cover"] < 1
    assert x["leverage own margin"]["volatility"] > 1.5 * a["volatility"]
    assert res["holes"]["hours"] == 1 and len(res["rank_correlation_by_quarter"]) == 5
    assert min(res["rank_correlation_by_quarter"].values()) > 0
    assert "VERDICT CONFIRMED" in said and "without the three best coins" in said
    out = p.folder / "results"
    kept = json.loads((out / "result.json").read_text())
    assert kept["verdict"] == "CONFIRMED" and kept["forecasts_sha256"] == vf.digest(p.forecasts)
    assert len(pd.read_csv(out / "forms.csv")) == 20
    d = pd.read_parquet(p.folder / "series" / "daily.parquet")
    assert d.groupby(["run", "form"]).size().tolist() == [389] * 20 and not d.isna().any().any()
    assert registry.count_trials(v2.ID) == 20
    rows = pd.read_csv(p.folder / "trials.csv")
    assert (rows["params"].str.startswith("read: ")).sum() == 20
    assert set(rows["purpose"]) == {"locked"}
    with pytest.raises(SystemExit):
        books(read, p)                                        # once


def test_against_and_the_worse_verdict_of_a_repeat(read):
    p = give(read, "bad", -1.0, 0.5, 2)
    assert books(read, p)[0]["verdict"] == "AGAINST"
    # a fault is mended after the figures were seen: better forecasts do not wipe out the word
    f = give(read, "bad_mended", 1.0, 0.5, 3)
    p.forecasts.write_bytes(f.forecasts.read_bytes())
    vr.wr.TRIALS = p.folder / "trials.csv"
    vr.wr.TRIALS.write_bytes((f.folder / "trials.csv").read_bytes())
    res, _ = books(read, p, again="a fault that was mended")
    assert res["runs"]["main"]["word"] == "CONFIRMED"
    assert res["verdict"] == "AGAINST" and res["verdict_of_runs_before"] == ["AGAINST"]
    assert (p.folder / "results" / "run_1" / "result.json").exists()


def test_worth_watching_and_not_shown(read):
    p = give(read, "weak", 0.046, 1.0, 1)                     # knows little: p a little above 0.05
    res, said = books(read, p, check=0.1)
    f = res["runs"]["main"]["figures"]
    assert f["p"] > 0.05 and f["return"] > 0
    assert res["verdict"] == "WORTH WATCHING" and "this is no proof" in said
    res, _ = books(read, p, check=2.2 * f["sharpe"], again="another yardstick")
    assert res["runs"]["main"]["word"] == "NOT SHOWN" and res["verdict"] == "NOT SHOWN"


def test_it_refuses_another_forecast_file_and_none_at_all(read, good):
    p = copy.copy(good[2])
    folder = read["root"] / "changed"
    folder.mkdir()
    (folder / "trials.csv").write_bytes((p.folder / "trials.csv").read_bytes())
    f = dict(np.load(p.forecasts))
    f["M0"][0] += 1e-3
    np.savez(folder / "forecasts.npz", **f)
    p.folder, vr.wr.TRIALS = folder, folder / "trials.csv"
    with pytest.raises(SystemExit, match="not the one whose hash"):
        rd.books(CFG, print, None, p, {"check": 1, "first": 1})
    vr.wr.TRIALS.write_text(read["trials"].read_text().splitlines()[0] + "\n")
    with pytest.raises(SystemExit, match="no complete set"):
        rd.books(CFG, print, None, p, {"check": 1, "first": 1})


def test_neither_program_runs_without_the_entered_read(read, monkeypatch):
    def refuses():
        raise v2.NoRead("not entered")
    monkeypatch.setattr(v2, "require_read", refuses)
    p = read["place"]
    for call in (lambda: rd.run("forecasts", CFG, print, None, p),
                 lambda: rd.run("books", CFG, print, None, p),
                 lambda: rd.forecasts(CFG, print, None, p), lambda: rd.books(CFG, print, None, p),
                 lambda: rd.read_panel(p), lambda: vt.load(p.folder / "tables", "2024-06-01"),
                 lambda: vf.unlocked(pd.Timestamp("2026-02-01")).__enter__(),
                 lambda: raw.Span(pd.Timestamp("2025-01-01"), pd.Timestamp("2025-01-02"))):
        with pytest.raises(v2.NoRead):
            call()


def test_entering_the_read_happens_once_by_somebody_else(tmp_path, monkeypatch):
    from types import SimpleNamespace

    from bench import prereg

    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    (tmp_path / "docs/research/next-level").mkdir(parents=True)
    pre = SimpleNamespace(team="models", dataset="tables", locked_start="2025-01-01",
                          locked_end="2026-11-30", sha256="s" * 64)
    monkeypatch.setattr(v2, "require_go", lambda: ROW)
    monkeypatch.setattr(v2, "require_read", REAL_DOOR)
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (pre, ROW))
    for reader, order in (("", "note"), ("a checker", " "), ("models", "note")):
        with pytest.raises(SystemExit):
            rd.enter(reader, order)
    rd.enter("a checker", "round page, 30 December")
    assert v2.require_read()["reader"] == "a checker; order: round page, 30 December"
    with pytest.raises(SystemExit):
        rd.enter("a checker", "round page")


def test_stamps_in_microseconds():
    assert rd.stamps_agree()


def test_the_rank_correlation_reads_the_coins_that_were_picked(monkeypatch):
    """The read has perpetuals that are not in the forecast file: the world of the steps leaves them
    out, and its columns are not the rows of the tables."""
    pick = np.array([[4, 1, -1], [6, 4, 1]])                  # of seven perpetuals, three are kept
    assert vb.in_world(pick, np.array([1, 4, 6]), 7).tolist() == [[1, 0, -1], [2, 1, 0]]
    with pytest.raises(RuntimeError):
        vb.in_world(pick, np.array([1, 4]), 7)
    seen, up, rows = {}, np.arange(30.0), np.arange(30) * 2   # every second of sixty is kept

    def week_later(s):
        seen["pick"] = s.pick
        return None, np.stack([up, up])
    monkeypatch.setattr(vb.wf, "week_later", week_later)
    names = [f.name for f in dataclasses.fields(vb.wi.Steps)]
    s = vb.wi.Steps(**dict.fromkeys(names) | {
        "pick": np.stack([rows, rows]), "step4": np.ones((2, 30), bool),
        "times": pd.DatetimeIndex(["2025-02-01", "2025-05-01"])})
    got = vb.by_quarter(s, np.stack([up, -up]), rows, 60)
    assert seen["pick"].tolist() == [list(range(30))] * 2
    assert got["2025Q1"] == pytest.approx(1) and got["2025Q2"] == pytest.approx(-1)


def test_it_stops_where_the_new_tables_are_worse_than_allowed(read):
    """What the comparison with the panel does not see: spot, opens, highs, costs, positioning."""
    p = read["place"]
    q = json.loads((p.folder / "quality.json").read_text())
    assert q["passed"] and len(q["by_half_year"]) == 3 and len(q["limits"]) == 6
    old = [str(n) for n in np.load(raw.st.store() / CFG["first"]["forecasts"])["names"]]

    def spoilt(market, key, change):
        j = vt.load(p.folder / "tables", "2024-06-01")
        j.new[market] = j.new[market] | {key: change(np.array(j.new[market][key]))}
        return vt.quality(j, *vt.kept(j, old), CFG)["over"]
    wild = np.random.default_rng(3).normal(1, 0.05, 200000)
    cases = {
        "bars_that_do_not_hold_open_and_close": ("spot", "high", lambda x: x * 0.5),
        "opens_far_from_the_last_close": ("um", "open", lambda x: x * 1.05),
        "days_on_which_perpetual_and_spot_part": ("spot", "close", lambda x: x * np.resize(
            wild, x.shape).astype(np.float32)),
        "perpetual_hours_without_a_cost_estimate": ("um", "hs", lambda x: np.where(
            np.arange(x.shape[1]) % 5, x, np.nan)),
        "perpetual_days_without_funding": ("um", "funding", lambda x: x * 0),
        "perpetual_hours_without_open_interest": ("um", "oi", lambda x: x * np.nan)}
    for name, how in cases.items():
        assert any(name in x for x in spoilt(*how)), name


def test_what_another_state_of_the_code_left_is_set_aside(tmp_path):
    p, said = rd.Place(tmp_path / "read", tmp_path / "panel"), []
    rd.old_code(p, "a", said.append)                          # nothing there yet
    p.folder.mkdir()
    (p.folder / "commit.txt").write_text("a\n")
    rd.old_code(p, "a", said.append)
    assert p.folder.exists() and not said
    rd.old_code(p, "b", said.append)
    assert not p.folder.exists() and (tmp_path / "read_set_aside_1" / "commit.txt").exists()


def test_a_word_that_stands_in_the_rows_counts_without_a_file(tmp_path, monkeypatch):
    trials = tmp_path / "trials.csv"
    trials.write_text(Path(vr.wr.TRIALS).read_text().splitlines()[0] + "\n")
    monkeypatch.setattr(vr.wr, "TRIALS", trials)
    assert rd.earlier(tmp_path) == []
    vr.line("read: stakes", "x", "-0.1", "read, main: return -0.0100 a year, largest loss 0.2; "
            "AGAINST", "locked", "made up")
    assert rd.earlier(tmp_path) == ["AGAINST"]
