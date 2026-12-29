"""Step 1 and the read from the first command to the last file on a made-up store; the doors; the
words. About three minutes. Nothing real is opened."""

from __future__ import annotations

import contextlib
import copy
import io
import json
import os
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import ur_books as ub  # noqa: E402
import ur_list as ul  # noqa: E402
import ur_madeup as made  # noqa: E402
import ur_read as rd  # noqa: E402
import ur_run as run  # noqa: E402
import ur_settings as ur  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_verdict as vv  # noqa: E402

EDGE, ROW = 0.003, {"commit": "c" * 40, "sha256": "s" * 64, "time": "now"}
DOORS = {"go": ur.require_go, "read": ur.require_read}
FORMS = ["stakes", "twice the costs", "stress", "leverage own margin",
         "leverage shared margin"]
CFG = ur.config()
CFG["read"] |= {"decisions": ["2025-01-01 00:00", "2026-01-31 20:00"], "end": "2026-01-31"}


@pytest.fixture(scope="module")
def whole(tmp_path_factory):
    """Step 1 by its command on a new made-up store."""
    root, patch = tmp_path_factory.mktemp("ur"), pytest.MonkeyPatch()
    patch.setenv("QUANTDESK_STORE", str(root / "none"))
    patch.setenv("QUANTDESK_NL_ROOT", str(root))
    (root / "docs/research/next-level").mkdir(parents=True)
    trials = root / "trials.csv"
    trials.write_text(run.wr.TRIALS.read_text().splitlines()[0] + "\n")
    patch.setattr(run.wr, "TRIALS", trials)
    said = io.StringIO()
    try:
        with contextlib.redirect_stdout(said):
            res = run.main(["--made-up", str(root / "store"), "--edge", str(EDGE)])
        yield SimpleNamespace(root=root, store=root / "store", res=res, said=said.getvalue(),
                              trials=trials)
    finally:
        patch.undo()


@pytest.fixture(scope="module")
def read(whole):
    """The tables of a made-up read behind that store, with the hashes written before it."""
    patch = pytest.MonkeyPatch()
    patch.setenv("QUANTDESK_STORE", str(whole.store))
    patch.setattr(v2, "require_read", lambda: ROW)
    patch.setattr(ur, "require_read", lambda: ROW)
    with np.errstate(all="ignore"):
        folder = made.write_read(CFG, edge=EDGE)
    ur.write_hashes(whole.store, whole.root / "hashes.json")
    go = whole.root / "go"
    go.mkdir()
    (go / "result.json").write_text(json.dumps({"word": "GO"}))
    try:
        yield SimpleNamespace(folder=folder, go=go, hashes=whole.root / "hashes.json",
                              root=whole.root, trials=whole.trials)
    finally:
        patch.undo()


def place(read, name: str) -> rd.Place:
    return rd.Place(read.folder, read.root / name / "results", read.root / name / "series",
                    read.hashes)


def go_on(read, p, **more):
    said = io.StringIO()
    with np.errstate(all="ignore"), contextlib.redirect_stdout(said):
        res = rd.run(CFG, lambda _: None, p=p, go=read.go, **more)
    return res, said.getvalue()


# ------------------------------------------------------------------------------------- step 1
def test_step_1_on_a_made_up_store(whole):
    res = whole.res
    assert res["word"] == "GO" and res["faults"] == [] and "MADE UP | GO" in whole.said
    assert list(res["forms"]["main"]) == FORMS == CFG["forms"]
    f = res["forms"]["main"]
    assert f["stakes"]["return"] > f["twice the costs"]["return"] > 0
    assert f["twice the costs"]["cost"] == pytest.approx(2 * f["stakes"]["cost"], rel=0.02)
    assert f["leverage own margin"]["volatility"] > 1.7 * f["stakes"]["volatility"]
    assert f["stakes"]["stakes"]["largest_gap_of_the_ledger"] < 1e-9
    d = pd.read_parquet(whole.store / "series" / "daily.parquet")
    assert d.groupby("form").size().to_dict() == dict.fromkeys(FORMS, 1089)
    assert not d.isna().any().any()
    np.testing.assert_allclose(d["net"] - d["net_2x"], d["gross"] - d["net"], atol=1e-12)
    kept = json.loads((whole.store / "results" / "result.json").read_text())
    assert kept["word"] == "GO" and len(pd.read_csv(whole.store / "results" / "forms.csv")) == 5
    assert "are not two independent answers" in whole.said
    assert 0 < res["forms"]["main"]["stakes"]["charged_beside_the_fee_bp"] < 20
    s = f["stakes"]
    assert s["charged_beside_the_fee_bp"] == pytest.approx(
        s["cost"] / 365 / s["traded_a_day"] * 1e4 - 5)
    t = f["twice the costs"]                                  # its own fee is off, its spread twice
    assert t["charged_beside_the_fee_bp"] == pytest.approx(
        2 * s["charged_beside_the_fee_bp"], rel=0.05)
    assert not (whole.store / "nl_results/center" / ur.ID / "work").exists()


def test_the_list_of_step_1(whole):
    x = pd.read_parquet(whole.store / "series" / "list.parquet")
    x["asset"] = x["coin"].astype(str).str.split("/").str[1]
    at = {a: g["time"] for a, g in x.groupby("asset")}
    base = {f"S{i:02d}" for i in range(2, 46)} | {"BTC", "ETH", "L0", "L1", "L2"}
    # her own coins are on her list, or have just left it because they stopped trading
    assert not {a for a in at if a in base}
    turn = made.TURN
    # its spot volume jumps; a month's middle later the parent ranks it, and it is off this list
    left = at["GOES"].max()
    assert turn["GOES"] + pd.Timedelta(days=14) < left < turn["GOES"] + pd.Timedelta(days=17)
    assert at["COMES"].min() > turn["COMES"] + pd.Timedelta(days=14 + 7)
    assert at["X07"].max() < pd.Timestamp("2023-09-13 08:00")          # it ended the day before
    # listed on 1 February 2022: the sixtieth day with a trade
    assert at["X20"].min() == pd.Timestamp("2022-04-01 04:00")
    assert set(x.loc[x["asset"] == "X05", "coin"].astype(str)) == {"X05USDT/X05/0"}
    c = whole.res["coins"]
    assert c["least_by_year"]["2022"] < 20 <= c["least_by_year"]["2023"]
    assert c["decisions_below_20"] == whole.res["forms"]["main"]["stakes"]["stakes"]["counts"][
        "empty"]
    assert c["decisions"] == 6 * 1096 - 1                     # the standstill of March 2023
    o = whole.res["beside"]["overlaps"]
    assert 1 <= o["coin_days_in_both_lists"] <= 8 and list(o["by_year"].values())[1] >= 1


def test_what_stands_beside(whole):
    b, f = whole.res["beside"], whole.res["forms"]["main"]["stakes"]
    for k in ("first_traded_within_the_span", "spot_pair"):
        assert sum(v["return"] for v in b[k].values()) == pytest.approx(f["return"])
    o = b["overlaps"]
    assert o["gain_in_them_a_year"] + o["gain_without_them_a_year"] == pytest.approx(f["return"])
    assert b["named_late"]["named late"]["coin_days"] == 0
    n = b["never_on_either_list_before"]
    assert 0 < n["coin_days"] < o["coin_days_held"]
    assert b["without_the_3_best_coins"] + sum(b["best_coins"].values()) == pytest.approx(
        f["return"])
    assert sum(b["months"].values()) * 365 / 1089 == pytest.approx(f["return"])
    assert len(b["rank_correlation_by_quarter"]) == 12
    assert np.mean(list(b["rank_correlation_by_quarter"].values())) > 0.02
    a = b["against_the_parent"]
    assert a["days"] == 1089 and set(a["correlation"]) == {"parent, stakes", "parent, known part"}


def test_never_on_either_list_by_hand(monkeypatch):
    """Four coins held on three days: the parent ranked A on day 2 and D in 2021, the sister holds B
    at the last decision of day 1. A counts on day 1 alone, B and D never, C always."""
    days = pd.date_range("2025-01-08", periods=3)
    times = pd.date_range("2025-01-08", periods=18, freq="4h")
    on = np.zeros((19, 4), dtype=bool)
    on[0, 3], on[7, 0] = True, True
    hers = np.zeros((18, 4), dtype=bool)
    hers[5, 1] = True
    x = SimpleNamespace(hers=hers, ranked=ul.Ranked(pd.DatetimeIndex(["2021-01-01"]).append(times),
                                                    on),
                        steps=SimpleNamespace(times=times, grid=SimpleNamespace(
                            b=SimpleNamespace(asset=np.arange(4)))))
    each = np.array([[1, 10, 100, 1000]] * 3) / 1e4
    monkeypatch.setattr(ub, "held_days", lambda b: np.ones((3, 4), dtype=bool))
    b = SimpleNamespace(days=days, by_coin=lambda: each)
    n = ub.never_ranked(b, x, np.arange(4), days[0], days[-1])
    assert n["coin_days"] == 4 and n["gain_a_year"] == pytest.approx((300 + 1) / 1e4 * 365 / 3)


def test_the_regression_on_the_parent_by_hand():
    days, rng = pd.date_range("2025-01-08", periods=600), np.random.default_rng(1)
    p, k, e = (pd.Series(rng.normal(0, 0.01, 600), days) for _ in range(3))
    x = ub.against_the_parent(0.5 * p + 0.2 * k + 0.1 * e + 0.0001 + 0.0009, p + 0.002, k, CFG)
    assert x["constant_a_year"] == pytest.approx(365 * (0.001 - 0.5 * 0.002), abs=0.04)
    assert x["slopes"]["parent, stakes"] == pytest.approx(0.5, abs=0.02)
    assert x["share_of_the_return_left"] < 0.5
    own = ub.against_the_parent(e + 0.001 - e.mean(), p, k, CFG)
    assert own["share_of_the_return_left"] > 0.5
    assert ub.against_the_parent(e - 0.01, p, k, CFG)["share_of_the_return_left"] is None
    with pytest.raises(ValueError):
        ub.against_the_parent(e, p.iloc[5:], k, CFG)


def test_another_known_part_stops_before_the_list(whole, monkeypatch):
    monkeypatch.setenv("QUANTDESK_STORE", str(whole.store))

    def never(*_, **__):
        raise AssertionError("the list was made")
    for name in ("signals", "the_list", "score"):
        monkeypatch.setattr(ul, name, never)
    got, said = whole.res["proof"]["known_part"], []
    with pytest.raises(SystemExit, match="STOP: the parent's known part"):
        run.step1(CFG, said.append, want=got + 2e-6)
    assert len(said) == 1                                     # no figure of the new list
    with pytest.raises(AssertionError, match="the list was made"):
        run.step1(CFG, said.append, want=got + 5e-7)          # agrees: it goes on


@pytest.mark.parametrize("early, late, word", [
    (0.001, 0.001, "GO"), (-0.001, 0.001, "GO"), (0.001, -0.0001, "STOPPED"),
    (-0.01, 0.001, "STOPPED"), (0.0, 0.0, "STOPPED"), (-0.002, -0.001, "STOPPED")])
def test_the_two_conditions_of_step_1(early, late, word):
    days = pd.date_range("2022-01-01", "2024-12-31")
    net = pd.Series(np.where(days.year == 2022, early, late), days)
    net[:7] = 9.0                                             # days before the 8th do not count
    x = ub.conditions(net, CFG)
    assert x["word"] == word and x["b_return_without_2022"] == pytest.approx(365 * late)
    with pytest.raises(ValueError):
        ub.conditions(net * np.nan, CFG)


# -------------------------------------------------------------------------------- the doors
def not_frozen(_):
    from bench import prereg

    raise prereg.PreregError("not frozen")


def test_step_1_and_read_refuse_until_the_plan_is_frozen(whole, monkeypatch, tmp_path):
    from bench import prereg

    monkeypatch.setattr(ur, "require_go", DOORS["go"])
    monkeypatch.setattr(ur, "require_read", DOORS["read"])
    monkeypatch.setenv("QUANTDESK_STORE", str(whole.store))
    monkeypatch.setattr(run.mu, "is_made_up", lambda: False)
    monkeypatch.setattr(prereg, "require_frozen", not_frozen)
    for call in (["--step1"], ["--read"], ["--enter-read", "a checker", "--order", "note"]):
        with pytest.raises(ur.st.NotFrozen, match="not frozen"):
            run.main(call)
    with pytest.raises(ur.st.NotFrozen):
        run.step1(CFG, want=0.3)                              # nor by the function
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (None, {"commit": "0" * 40}))
    for call in (["--step1"], ["--read"]):                    # frozen, but another text or code
        with pytest.raises(ur.st.NotFrozen, match="differ from the frozen commit"):
            run.main(call)
    monkeypatch.setattr(ur, "HASHES", tmp_path / "none.json")
    with pytest.raises(ur.st.NotFrozen, match="hashes before the freeze"):
        run.main(["--step1"])


def test_what_must_be_as_frozen():
    own = ur.paths()
    assert set(v2.paths()) <= set(own)
    for part in (f"config/research/{ur.ID}.yaml", "week_rank_unranked",
                 "models/week_rank_v2", "models/week_rank", "crypto_base", "research/neutral"):
        assert any(part in x for x in own), part
    own = ur.HERE.relative_to(ur.ROOT).as_posix()          # the hashes lie in the frozen folder
    assert own in ur.paths() and ur.HASHES.parent == ur.HERE and ur.HASHES.exists()


def test_files_that_nobody_committed_are_refused(monkeypatch):
    from bench import prereg

    monkeypatch.setattr(prereg, "require_frozen", lambda _: (None, {"commit": "c" * 40}))
    seen = []

    def git(cmd, **_):
        seen.append(cmd)
        return SimpleNamespace(returncode=0, stdout="scripts/x/new.py\n" if "ls-files" in cmd
                               else "")
    monkeypatch.setattr(ur.subprocess, "run", git)
    with pytest.raises(ur.st.NotFrozen, match="new.py"):
        DOORS["go"]()
    assert all(set(ur.paths()) <= set(c) for c in seen) and len(seen) == 2


def test_the_read_needs_an_entry_for_this_hash(monkeypatch):
    from bench import prereg

    monkeypatch.setattr(ur, "require_go", lambda: ROW)
    monkeypatch.setattr(ur, "require_read", DOORS["read"])
    rows = [{"kind": "locked", "hash": "another plan"}, {"kind": "replication", "hash": "s" * 64}]
    monkeypatch.setattr(prereg, "locked_reads", lambda _: rows)
    for call in (lambda: run.main(["--read"]), lambda: rd.run(CFG, print),
                 lambda: rd.measure(CFG, print, None, None)):
        with pytest.raises(ur.NoRead):
            call()
    rows.append({"kind": "locked", "hash": "s" * 64})
    assert ur.require_read()["sha256"] == "s" * 64


def test_entering_the_read_happens_once_by_somebody_else_after_a_go(tmp_path, monkeypatch):
    from bench import prereg

    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    (tmp_path / "docs/research/next-level").mkdir(parents=True)
    pre = SimpleNamespace(team="models", dataset="tables", locked_start="2025-01-01",
                          locked_end="2026-11-30", sha256="s" * 64)
    monkeypatch.setattr(ur, "require_go", lambda: ROW)
    monkeypatch.setattr(ur, "require_read", DOORS["read"])
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (pre, ROW))
    monkeypatch.setattr(ur, "RESULTS", tmp_path / "results")
    trials = tmp_path / "trials.csv"
    trials.write_text(run.wr.TRIALS.read_text().splitlines()[0] + "\n")
    monkeypatch.setattr(run.wr, "TRIALS", trials)
    with pytest.raises(SystemExit, match="step 1 has no result"):
        rd.enter("a checker", "round page")
    (tmp_path / "results/step1").mkdir(parents=True)
    file = tmp_path / "results/step1/result.json"
    for word in ("STOPPED", "FAULT"):
        file.write_text(json.dumps({"word": word}))
        with pytest.raises(SystemExit, match="the read is not made"):
            rd.enter("a checker", "round page")
    # a STOPPED before the GO counts: in the files of the run set aside, and in the rows alone
    file.write_text(json.dumps({"word": "GO"}))
    (tmp_path / "results/step1/run_1").mkdir()
    first = tmp_path / "results/step1/run_1/result.json"
    for x in ({"word": "STOPPED"}, {"word": "FAULT", "conditions": {"word": "STOPPED"}}):
        first.write_text(json.dumps(x))
        with pytest.raises(SystemExit, match="the worse outcome"):
            rd.enter("a checker", "round page")
    first.write_text(json.dumps({"word": "FAULT", "conditions": {"word": "GO"}}))
    head = trials.read_text()
    run.line("step 1: stakes", "x", "0.1", "step 1, main: y, stakes lost 1; STOPPED", "dev")
    with pytest.raises(SystemExit, match="the worse outcome"):
        rd.enter("a checker", "round page")
    trials.write_text(head)
    for reader, order in (("", "note"), ("a checker", " "), ("models", "note")):
        with pytest.raises(SystemExit):
            rd.enter(reader, order)
    rd.enter("a checker", "round page, 30 December")
    assert ur.require_read()["reader"] == "a checker; order: round page, 30 December"
    with pytest.raises(SystemExit, match="happens once"):
        rd.enter("a checker", "round page")


def test_the_real_branch_writes_start_rows_and_files_once(whole, tmp_path, monkeypatch):
    from bench import registry

    (tmp_path / "docs/research/next-level").mkdir(parents=True)
    trials = tmp_path / "trials.csv"
    trials.write_text(whole.trials.read_text().splitlines()[0] + "\n")
    first = CFG["v2"]["first"]["forecasts"]
    (tmp_path / first).parent.mkdir(parents=True)
    (tmp_path / first).write_bytes(b"forecasts")
    listed = tmp_path / "hashes.json"
    listed.write_text(json.dumps({"files": {first: {"sha256": ur.digest(tmp_path / first)}}}))
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setattr(ur, "require_go", lambda: ROW)
    monkeypatch.setattr(run.wr, "TRIALS", trials)
    monkeypatch.setattr(run.wr, "files_read", lambda _: {"tables": "crypto_archive@x"})
    monkeypatch.setattr(ur, "RESULTS", tmp_path / "results")
    check = ur.check_hashes
    monkeypatch.setattr(ur, "check_hashes", lambda store, only: check(store, listed, only=only))

    def dies(_):
        raise RuntimeError("half way")
    monkeypatch.setattr(run, "parents_steps", dies)
    with pytest.raises(RuntimeError):
        run.main(["--step1"])
    assert len(pd.read_csv(trials)) == 1                      # the start row stands
    with pytest.raises(SystemExit, match="started before"):
        run.main(["--step1"])                                 # not a second time in silence

    def done(cfg, say, again, want):
        assert want == 0.306258
        run.started(ROW, "step 1", "x", "dev", again)
        keep = pd.DataFrame({"x": [1]})
        return copy.deepcopy(whole.res), {"daily": keep, "list": keep, "lost": keep}
    monkeypatch.setattr(run, "step1", done)
    run.main(["--step1", "--again", "it broke off"])
    assert registry.count_trials(ur.ID) == len(FORMS) and len(pd.read_csv(trials)) == 7
    with pytest.raises(SystemExit, match="holds a result"):
        run.main(["--step1"])
    run.main(["--step1", "--again", "a fault that was mended"])
    out = tmp_path / "results" / "step1"
    assert (out / "result.json").exists() and (out / "run_1" / "result.json").exists()
    assert (tmp_path / ur.STORE / "step1" / "run_1" / "daily.parquet").exists()
    rows = pd.read_csv(trials)
    assert rows["note"].str.contains("a fault that was mended").sum() == 6
    assert set(rows["idea"]) == {ur.ID} and set(rows["round"]) == {"models-r04"}
    (tmp_path / first).write_bytes(b"other forecasts")
    with pytest.raises(SystemExit, match="STOP: the hash"):
        run.main(["--step1", "--again", "x"])


# ---------------------------------------------------------------------------------- the read
def test_the_read_from_the_doors_to_its_files(read):
    from bench import registry

    p, before = place(read, "good"), registry.count_trials(ur.ID)
    res, said = go_on(read, p)
    assert res["word"] == "CONFIRMED" and "CONFIRMED: " in said and res["faults"] == []
    assert set(res["forms"]) == {"main", "held jumps booked"}
    assert [x["coin"] for x in res["held_jumps"]] == ["X03USDT/X03/0"]
    for forms in res["forms"].values():
        assert list(forms) == FORMS and all(f["days"] == 389 for f in forms.values())
    assert res["quality"]["passed"] and len(res["quality"]["by_half_year"]) == 3
    b = res["beside"]
    assert b["first_traded_within_the_span"]["new"]["contracts_held"] == made.NEW + 1
    assert len(b["rank_correlation_by_quarter"]) == 5
    d = pd.read_parquet(p.series / "daily.parquet")
    assert d.groupby(["run", "form"]).size().tolist() == [389] * 2 * len(FORMS)
    assert not d.isna().any().any()
    assert {x.name for x in p.series.iterdir()} == {"daily.parquet", "list.parquet",
                                                    "lost.parquet", "quality.json"}
    assert registry.count_trials(ur.ID) == before + 2 * len(FORMS)
    rows = pd.read_csv(read.trials)
    assert rows["params"].str.startswith("read: ").sum() == 2 * len(FORMS)
    assert set(rows["purpose"]) == {"locked"}
    x = pd.read_parquet(p.series / "list.parquet")
    names = x["coin"].astype(str)
    assert x["time"].min() == pd.Timestamp("2025-01-01") and names.str.startswith("N").any()
    # GOES was in the parent's step 1 to the end of 2024: only the older file knows it
    assert "GOES" not in set(names[x["time"] < "2025-01-07 20:00"].str.split("USDT").str[0])
    with pytest.raises(SystemExit, match="holds a result"):
        go_on(read, p)
    (p.out / "result.json").unlink()
    with pytest.raises(SystemExit, match="started before"):   # nor after a run without files
        go_on(read, p)


def test_no_read_after_a_step_1_that_stopped(read, tmp_path):
    (tmp_path / "result.json").write_text(json.dumps({"word": "STOPPED"}))
    with pytest.raises(SystemExit, match="the read is not made"):
        rd.run(CFG, print, "again", place(read, "none"), None, tmp_path)


def stops(read, monkeypatch, name: str, match: str, want=None, forbid=(), p=None) -> list:
    said = []

    def never(*_, **__):
        raise AssertionError("it went on")
    for module, what in forbid:
        monkeypatch.setattr(module, what, never)
    p = p or place(read, name)
    with pytest.raises(SystemExit, match=match), np.errstate(all="ignore"):
        rd.run(CFG, said.append, name, p, want, read.go)
    assert not (p.out / "result.json").exists() and not (p.series / "daily.parquet").exists()
    return said


def test_a_changed_or_missing_file_stops_before_it_is_opened(read, monkeypatch, tmp_path):
    p = copy.copy(place(read, "hash"))
    p.parent = tmp_path / "read"
    p.parent.mkdir()
    (p.parent / "tables").mkdir()
    for x in [*(read.folder / "tables").iterdir(), read.folder / "forecasts.npz"]:
        (p.parent / x.relative_to(read.folder)).symlink_to(x)
    changed = p.parent / "tables" / "um_close.npy"
    changed.unlink()
    body = bytearray((read.folder / "tables" / "um_close.npy").read_bytes())
    body[-1] ^= 1
    changed.write_bytes(body)
    forbid = [(rd.vt, "load")]
    assert not stops(read, monkeypatch, "hash", "um_close.npy", forbid=forbid, p=p)
    changed.unlink()
    assert not stops(read, monkeypatch, "hash", "other files", forbid=forbid, p=p)


def test_another_known_part_stops_the_read_before_the_list(read, monkeypatch):
    said = stops(read, monkeypatch, "proof", "STOP: the parent's known part", want=0.5,
                 forbid=[(ul, "the_list"), (ub, "run_forms")])
    assert len(said) == 2                                     # the hashes, the parent's steps


def test_bad_data_of_the_listed_perpetuals_stop_before_any_book(read, monkeypatch):
    own = rd.quality

    def worse(j, rows, cfg):
        j.new["um"] = j.new["um"] | {"funding": np.asarray(j.new["um"]["funding"]) * 0}
        return own(j, rows, cfg)
    monkeypatch.setattr(rd, "quality", worse)
    stops(read, monkeypatch, "quality", "STOP: the data of the listed perpetuals",
          forbid=[(ub, "run_forms"), (ul, "score")])
    q = json.loads((read.root / "quality" / "series" / "quality.json").read_text())
    assert {x.split(": ")[1] for x in q["over"]} == {"perpetual_days_without_funding"}


def test_the_six_counts_see_perpetuals_alone(read):
    j = rd.vt.load(read.folder / "tables", "2024-06-01")
    rows = np.array([i for i, a in enumerate(j.coins["um"]["asset"]) if a.startswith("X")])
    assert rd.quality(j, rows, CFG)["passed"]
    half = {k: np.asarray(j.new["um"][k]).copy() for k in ("open", "high", "oi", "hs")}
    keep = j.new
    for table, change, name in (
            ("high", half["high"] * 0.5, "bars_that_do_not_hold_open_and_close"),
            ("open", half["open"] * 1.05, "opens_far_from_the_last_close"),
            ("oi", half["oi"] * np.nan, "perpetual_hours_without_open_interest")):
        j.new = keep | {"um": keep["um"] | {table: change}}
        assert any(name in x for x in rd.quality(j, rows, CFG)["over"]), name
    # a spot bar that is wrong says nothing about a perpetual
    j.new = keep | {"spot": keep["spot"] | {"high": np.asarray(keep["spot"]["high"]) * 0.5}}
    assert rd.quality(j, rows, CFG)["passed"]


def test_a_word_of_an_earlier_run_is_not_wiped_out(read, monkeypatch, tmp_path):
    trials = tmp_path / "trials.csv"
    trials.write_text(read.trials.read_text().splitlines()[0] + "\n")
    monkeypatch.setattr(run.wr, "TRIALS", trials)
    assert rd.earlier(tmp_path) == []
    note = "read, main: return -0.0100 a year, largest loss 0.2; AGAINST"
    run.line("read: stakes", "x", "-0.1", note, "locked")
    text = trials.read_text()
    assert rd.earlier(tmp_path) == ["AGAINST"]
    trials.write_text(text.replace(ur.ID, v2.ID))             # the parent's row is not ours
    assert rd.earlier(tmp_path) == []


# ---------------------------------------------------------------------------------- the words
GOOD = {"return": 0.10, "p": 0.04, "without_the_two_days": 0.08, "return_at_twice_the_costs": -0.01,
        "sharpe": 0.9, "without_three_best_coins": -0.03}


@pytest.mark.parametrize("change, word", [
    ({}, "CONFIRMED"), ({"p": 0.05}, "CONFIRMED"), ({"p": 0.0501}, "NOT SHOWN"),
    ({"return": 0.0}, "AGAINST"), ({"return": -0.01, "p": 0.6}, "AGAINST"),
    ({"without_the_two_days": 0.0}, "NOT SHOWN")])
def test_each_word_of_the_read(change, word):
    f = GOOD | change
    assert ub.word_of_the_read(f, CFG) == word
    # the same order and limits as the parent's, whose fourth word does not exist here
    theirs = vv.verdict({k: v for k, v in f.items() if k != "return_at_twice_the_costs"} | {
        "return_at_10_bp": 1.0}, 0.0, CFG["v2"])
    assert word == theirs.replace("WORTH WATCHING", "NOT SHOWN")
    with pytest.raises(ValueError):
        ub.word_of_the_read(f | {"sharpe": np.nan}, CFG)


def test_the_costs_of_the_forms():
    a, b = ub.rules(CFG, "stakes"), ub.rules(CFG, ub.TWICE)
    assert (a.fee, a.spread_times, a.no_spread, a.parts, a.backing) == (5e-4, 1.0, 20e-4, 84, 1.0)
    assert (b.fee, b.spread_times) == (10e-4, 2.0)
    assert ub.dataclasses.replace(b, fee=a.fee, spread_times=1.0) == a
    x = ub.rules(CFG, "leverage own margin")
    assert (x.parts, x.backing, x.maintenance) == (42, 0.5, 0.05)


def test_the_hashes_are_written_once_and_name_every_file(tmp_path):
    store = tmp_path / "store"
    first = store / ur.v2.config()["first"]["forecasts"]
    tables = store / ur.READ / "tables"
    first.parent.mkdir(parents=True)
    tables.mkdir(parents=True)
    for x in (first, store / ur.READ / "forecasts.npz", tables / "a.npy", tables / "b.csv"):
        x.write_bytes(x.name.encode())
    to = tmp_path / "out" / "h.json"
    assert len(ur.write_hashes(store, to)["files"]) == 4 == ur.check_hashes(store, to)
    with pytest.raises(SystemExit, match="written once"):
        ur.write_hashes(store, to)
    (tables / "c.npy").write_bytes(b"new")
    with pytest.raises(SystemExit, match="other files"):
        ur.check_hashes(store, to)


def test_the_store_that_is_real_is_never_a_made_up_one(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    (tmp_path / "MADE_UP").write_text("x")
    monkeypatch.setattr(ur, "require_go", lambda: ROW)
    for call in ("--step1", "--prove"):
        with pytest.raises(SystemExit, match="made up"):
            run.main([call])
    assert os.environ["QUANTDESK_STORE"] == str(tmp_path)
