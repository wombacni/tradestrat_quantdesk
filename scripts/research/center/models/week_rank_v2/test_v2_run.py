"""Tests of the check, its gate, the doors of the read, and the verdict. Made-up markets only."""

from __future__ import annotations

import copy
import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent / "week_rank")]
import v2_run as vr  # noqa: E402
import v2_settings as v2  # noqa: E402
import v2_verdict as vv  # noqa: E402
import wr_madeup as mu  # noqa: E402
import wr_settings as st  # noqa: E402

CFG = v2.config()


@pytest.fixture(scope="module")
def whole(tmp_path_factory):
    before, where = os.environ.get("QUANTDESK_STORE"), tmp_path_factory.mktemp("v2") / "store"
    own, kept = vr.check, {}

    def listen(*a):
        res, kept["frames"] = own(*a)
        return res, kept["frames"]
    vr.check = listen
    try:
        with np.errstate(all="ignore"):
            res = vr.main(["--made-up", str(where), "--edge", "0.0006"])
    finally:
        vr.check = own
        os.environ["QUANTDESK_STORE"] = before or ""
    return res, where, kept["frames"]


# ------------------------------------------------------------------------------------ the check
def test_the_check_on_a_made_up_store(whole):
    res, where, _ = whole
    assert list(res["forms"]) == ["stakes", "stress", "cap", "dearer way"]
    assert res["difference_to_the_parent"] < 1e-9 and res["faults"] == []
    x = res["stakes"]["stakes"]
    assert 0.5 < x["stakes_mean"] <= 1.0 and x["largest_gap_of_the_ledger"] < 1e-9
    assert res["forms"]["dearer way"]["cost"] > 1.5 * res["forms"]["stakes"]["cost"]
    d = pd.read_parquet(where / "series" / "daily.parquet")
    assert d.groupby("form").size().tolist() == [1089] * 4 and not d.isna().any().any()
    np.testing.assert_allclose(d["net"] - d["net_2x"], d["gross"] - d["net"], atol=1e-12)
    kept = json.loads((where / "results" / "result.json").read_text())
    assert kept["said"] == res["said"] and len(pd.read_csv(where / "results" / "stakes.csv")) == 4
    lost = pd.read_csv(where / "series" / "lost.csv")
    assert list(lost.columns) == ["coin", "hour", "side", "day", "share", "also", "form"]


def test_what_the_check_decides(whole):
    res = copy.deepcopy(whole[0])
    res["forms"]["stakes"]["return"] = 0.15
    assert vr.judged(res, CFG)["said"].startswith("no fault; the stakes form makes")
    res["forms"]["stakes"]["return"] = 0.1499
    x = vr.judged(res, CFG)
    assert x["faults"] == [] and "the head decides" in x["said"]
    s = res["stakes"]["cap"]
    for change, back in (({"largest_gap_of_the_ledger": 2e-9}, {"largest_gap_of_the_ledger": 0.0}),
                         ({"least_free_money": -0.01}, {"uncovered": 1}),
                         ({"largest_loss_of_a_stake": 1.01}, {"largest_loss_of_a_stake": 1.0})):
        s.update(change)
        assert vr.judged(res, CFG)["said"] == "FAULT: no read"
        s.update(back)
        assert vr.judged(res, CFG)["faults"] == []
    res["difference_to_the_parent"] = np.nan                  # not reckoned is a fault
    assert vr.judged(res, CFG)["faults"]


def test_nothing_borrowed_is_said_to_be_broken_when_it_is():
    b = vr.ve.Book.__new__(vr.ve.Book)
    for cases, ok in (([], True), ([(0, -0.01, "costs")] * 5, True), ([(0, -1e-6, "x")] * 6, False),
                      ([(0, -0.0101, "x")], False)):
        b.uncovered = cases
        assert vr.kept(b) is ok


def not_frozen(_):
    from bench import prereg

    raise prereg.PreregError("not frozen")


def test_the_check_refuses_until_the_plan_is_frozen(whole, monkeypatch):
    from bench import prereg

    monkeypatch.setenv("QUANTDESK_STORE", str(whole[1]))
    monkeypatch.setattr(mu, "is_made_up", lambda: False)
    monkeypatch.setattr(prereg, "require_frozen", not_frozen)
    for call in (lambda: vr.main(["--check"]), lambda: vr.check(CFG)):
        with pytest.raises(st.NotFrozen):
            call()
    monkeypatch.setattr(prereg, "require_frozen", lambda _: (None, {"commit": "0" * 40}))
    with pytest.raises(st.NotFrozen):                         # frozen, but another text or code
        vr.main(["--check"])


def test_the_real_branch_writes_start_rows_and_files_once(whole, tmp_path, monkeypatch):
    from bench import registry

    res, _, frames = whole
    (tmp_path / "docs/research/next-level").mkdir(parents=True)
    (tmp_path / "meta").mkdir()
    (tmp_path / "meta" / "rates.csv").write_text("date,dtb3\n2017-01-02,3.0\n")
    trials = tmp_path / "trials.csv"
    trials.write_text(vr.wr.TRIALS.read_text().splitlines()[0] + "\n")
    row = {"commit": "c" * 40, "sha256": "s" * 64, "time": "now"}
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(tmp_path))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    monkeypatch.setattr(v2, "require_go", lambda: row)
    monkeypatch.setattr(vr.wr, "TRIALS", trials)
    monkeypatch.setattr(vr.wr, "files_read", lambda _: {"tables": "crypto_archive@x"})
    monkeypatch.setattr(vr, "RESULTS", tmp_path / "results")

    def dies(_):
        raise RuntimeError("half way")
    monkeypatch.setattr(vr.wi, "filled", dies)
    with pytest.raises(RuntimeError):
        vr.main(["--check"])
    assert len(pd.read_csv(trials)) == 1                      # the start row stands
    with pytest.raises(SystemExit):
        vr.main(["--check"])                                  # not a second time in silence

    def done(cfg, say, again):
        vr.started(row, "check", again)
        return copy.deepcopy(res), frames
    monkeypatch.setattr(vr, "check", done)
    vr.main(["--check", "--again", "it broke off"])
    assert registry.count_trials(v2.ID) == 4 and len(pd.read_csv(trials)) == 6
    with pytest.raises(SystemExit):
        vr.main(["--check"])
    vr.main(["--check", "--again", "a fault that was mended"])
    out = tmp_path / "results" / "check"
    assert (out / "result.json").exists() and (out / "run_1" / "result.json").exists()
    assert (tmp_path / vr.STORE / "check" / "run_1" / "daily.parquet").exists()
    assert pd.read_csv(trials)["note"].str.contains("a fault that was mended").sum() == 5


# ------------------------------------------------------------------------------ the read's doors
def test_the_read_needs_the_frozen_plan_and_an_entered_read(monkeypatch, tmp_path):
    from bench import prereg

    monkeypatch.setattr(prereg, "require_frozen", not_frozen)
    for step in ("forecasts", "books"):
        with pytest.raises(st.NotFrozen):
            vr.main(["--read", step])
    monkeypatch.setattr(v2, "require_go", lambda: {"commit": "c", "sha256": "s"})
    rows = [{"kind": "locked", "hash": "another plan"}, {"kind": "replication", "hash": "s"}]
    monkeypatch.setattr(prereg, "locked_reads", lambda _: rows)
    for step in ("forecasts", "books"):
        with pytest.raises(v2.NoRead):
            vr.main(["--read", step])
    rows.append({"kind": "locked", "hash": "s"})
    assert v2.require_read()["sha256"] == "s"


# ----------------------------------------------------------------------------------- the verdict
GOOD = {"return": 0.10, "p": 0.04, "without_the_two_days": 0.08, "return_at_10_bp": 0.06,
        "sharpe": 0.9, "without_three_best_coins": 0.03}


@pytest.mark.parametrize("change, word", [
    ({}, "CONFIRMED"), ({"p": 0.05}, "CONFIRMED"),
    ({"return": 0.0}, "AGAINST"), ({"return": -0.01, "p": 0.6}, "AGAINST"),
    ({"without_the_two_days": 0.0}, "WORTH WATCHING"), ({"p": 0.0501}, "WORTH WATCHING"),
    ({"p": 0.2, "sharpe": 0.60}, "WORTH WATCHING"), ({"p": 0.2, "sharpe": 0.59}, "NOT SHOWN"),
    ({"p": 0.2, "return_at_10_bp": 0.0}, "NOT SHOWN"),
    ({"p": 0.2, "without_three_best_coins": 0.0}, "NOT SHOWN"),
    # confirmed asks for nothing else
    ({"return_at_10_bp": -0.01, "without_three_best_coins": -0.01}, "CONFIRMED")])
def test_each_word_of_the_verdict(change, word):
    assert vv.verdict(GOOD | change, 1.2, CFG) == word


def test_the_worse_verdict_a_missing_figure_and_the_first_line():
    assert vv.worse("CONFIRMED", "WORTH WATCHING") == "WORTH WATCHING"
    assert vv.worse("WORTH WATCHING", "NOT SHOWN") == "NOT SHOWN"
    assert vv.worse("AGAINST", "NOT SHOWN", "CONFIRMED") == "AGAINST"
    with pytest.raises(ValueError):
        vv.verdict(GOOD | {"sharpe": np.nan}, 1.2, CFG)
    for word in ("CONFIRMED", "WORTH WATCHING"):
        assert "8.0% a year, without the three best coins 3.0%" in vv.said(word, GOOD)
    assert "no proof" in vv.said("WORTH WATCHING", GOOD) and "best" not in vv.said("AGAINST", GOOD)
    assert vv.known_signals(0.10, 0.049, CFG).startswith("The gain is the known signals")
    assert vv.known_signals(0.10, 0.05, CFG) is None and vv.known_signals(-0.1, -0.2, CFG) is None


def test_the_figures_of_the_verdict_by_hand():
    days = pd.date_range("2025-01-08", "2026-11-30")
    assert len(days) == 692
    net = pd.Series(np.where(np.arange(692) % 2, 0.012, -0.010), days)
    net[pd.DatetimeIndex(CFG["read"]["left_out"])] = [0.5, 0.3]
    total = net.sum()
    coin = pd.Series({"A": 0.4, "B": 0.3, "C": 0.2, "D": 0.1, "E": total - 1.0})
    f = vv.figures(net, net - 0.001, coin, CFG)
    assert f["return"] == pytest.approx(total / 692 * 365)
    assert f["without_the_two_days"] == pytest.approx((total - 0.8) / 690 * 365)
    assert f["return_at_10_bp"] == pytest.approx(f["return"] - 0.365)
    best = coin.nlargest(3).sum()
    assert f["without_three_best_coins"] == pytest.approx((total - best) / 692 * 365)
    noise = pd.Series(np.random.default_rng(0).normal(0.0, 0.01, 692), days)
    flat = vv.one_sided(noise - noise.mean(), 10)
    assert flat == pytest.approx(0.5, abs=1e-6)
    assert vv.one_sided(noise - noise.mean() + 0.001, 10) < 0.05
    with pytest.raises(ValueError):
        vv.figures(net.iloc[:100], net.iloc[:100], coin, CFG)
