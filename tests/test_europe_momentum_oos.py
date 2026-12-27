"""The one read of the European momentum portfolios, on made-up tables only: book, statistic,
readings, costs, the cut at 2021 and the refusals."""

from __future__ import annotations

import json
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

NL = Path(__file__).resolve().parents[1] / "scripts" / "nl"
if str(NL) not in sys.path:
    sys.path.insert(0, str(NL))
from bench import guard, prereg, registry  # noqa: E402
from tests_europe_momentum_oos import run  # noqa: E402


def write(frames: dict, where: Path) -> None:
    """Tables in the store's long form."""
    where.mkdir(parents=True, exist_ok=True)
    for key, one in run.CFG["files"].items():
        x = frames[key].stack().rename("value").rename_axis(["date", "series"])
        x = x.reset_index("series")
        x.to_parquet(where / f"{one['name']}.parquet")


@pytest.fixture
def store(tmp_path, monkeypatch):
    """Made-up tables from 2010 to October 2026 in a store of their own, the hashes switched off."""
    where = tmp_path / "store" / "ext" / "french" / "clean"
    write(run.made_up(202, start="2010-01-31"), where)
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    monkeypatch.setattr(run, "check_files", lambda where: None)
    return where


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """A copy of the plan in a small git repository of its own."""
    root = tmp_path / "desk"
    folder = root / "docs" / "research" / "next-level" / "prereg"
    folder.mkdir(parents=True)
    text = prereg.path_of(run.ID).read_text()
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    (folder / f"{run.ID}.md").write_text(text)
    for args in (["init", "-q"], ["config", "user.email", "a@b.c"], ["config", "user.name", "a"],
                 ["add", "-A"], ["commit", "-q", "-m", "plan"]):
        subprocess.run(["git", "-C", str(root), *args], check=True)
    monkeypatch.setattr(run, "unchanged_since", lambda commit: None)
    return root


def test_the_gap_by_hand():
    day = pd.DatetimeIndex(["2022-01-31"])
    ret = pd.DataFrame([[0.0, 0.01, 0.02, 0.03, 0.10]], day, run.cells(2))
    firms = pd.DataFrame([[1.0, 1, 1, 1, 6]], day, run.cells(2))
    size = pd.DataFrame([[2.0, 2, 2, 2, 1]], day, run.cells(2))
    f = {"ret_vw": ret, "ret_ew": ret, "firms": firms, "size": size}
    value = 0.10 - (0.02 * (0.01 + 0.02 + 0.03) * 100 + 0.10 * 6) / 14
    assert run.gap(f, 2).iloc[0] == pytest.approx(value)
    assert run.gap(f, 2, "ew").iloc[0] == pytest.approx(0.10 - (0.06 + 0.60) / 10)
    f["ret_vw"] = ret * np.nan
    with pytest.raises(ValueError, match="without winners"):
        run.gap(f, 2)


def test_the_statistic_finds_a_gain_and_not_a_loss():
    x = np.random.default_rng(0).normal(0, 0.018, 58)
    x -= x.mean()
    up, flat, down = (run.measure(x + m) for m in (0.01, 0.0, -0.01))
    assert up["points"] == pytest.approx(12) and up["p_one_sided"] < 0.01 < up["t"]
    assert 0.4 < flat["p_one_sided"] < 0.6
    assert down["p_one_sided"] > 0.99 and down["hi"] < 0
    assert up["t_plain"] == pytest.approx(0.01 / (x.std(ddof=1) / 58**0.5))


def test_the_false_pass_rate_is_near_five_in_a_hundred():
    rng = np.random.default_rng(1)
    hits = [run.measure(rng.normal(0, 0.018, 58), runs=400)["p_one_sided"] < 0.05
            for _ in range(400)]
    assert 0.02 < np.mean(hits) < 0.10


def test_the_readings():
    bound = run.CFG["against_below"]
    assert run.reading(6.0, 0.02) == "PASS"
    assert run.reading(3.0, 0.15) == run.reading(bound + 0.1, 0.7) == "NOT SHOWN"
    assert run.reading(bound - 0.1, 0.8) == "AGAINST"


def test_costs_are_those_of_the_area_file():
    two, three = run.net(8.25, 2), run.net(5.23, 3)
    for have, want in ((two["euro area without taxed names"]["central"], 5.1),
                       (two["United Kingdom"]["central"], 1.5), (two["Nordics"]["high"], 1.9),
                       (three["euro area without taxed names"]["central"], 3.2)):
        assert have == pytest.approx(want, abs=0.06)


def test_code_that_is_not_in_the_frozen_commit_is_refused():
    with pytest.raises(SystemExit, match="not the file of the frozen commit"):
        run.unchanged_since("0" * 40)


def test_nothing_after_the_cut_is_loaded(store):
    frames = run.load(run.DEV_END, store)
    assert all(f.index.max() == run.DEV_END for f in frames.values())
    later = run.made_up(202, start="2010-01-31")
    for key in ("ret_vw", "ret_ew"):
        later[key].loc["2022":] = 9.9
    write(later, store)
    pd.testing.assert_series_equal(run.gap(run.load(run.DEV_END, store), 2), run.gap(frames, 2))


def test_another_version_of_the_file_is_refused(tmp_path):
    write(run.made_up(30), tmp_path)
    with pytest.raises(SystemExit, match="not the version"):
        run.check_files(tmp_path)


def test_the_read_needs_a_freeze_and_a_reader(store, desk):
    with pytest.raises(SystemExit, match="needs --reader"):
        run.main(["--stage", "run"])
    with pytest.raises(prereg.PreregError, match="not frozen"):
        run.main(["--stage", "run", "--reader", "somebody"])
    assert prereg.locked_reads(run.ID) == []


def test_the_read_happens_once_and_writes_statistics_only(store, desk, monkeypatch):
    prereg.freeze(run.ID, "HEAD")
    with pytest.raises(guard.GuardError, match="did not develop"):
        run.main(["--stage", "run", "--reader", prereg.load(run.ID).team])
    run.main(["--stage", "run", "--reader", "somebody"])
    out = json.loads((run.results_dir() / "result.json").read_text())
    assert out["claim"]["months"] == run.CFG["months"] and out["period"][0] == "2022-01-31"
    assert out["reading"] in (run.results_dir() / "RESULT.md").read_text()
    assert [y["months"] for y in out["by_year"].values()] == [12, 12, 12, 12, 10]
    assert len(prereg.locked_reads(run.ID)) == 1
    assert list(registry.read()["purpose"]) == ["locked"] + 3 * ["robustness"]
    longest = max(len(v) for v in out.values() if isinstance(v, list | dict))
    assert longest < 20                                   # no monthly series in the result
    with pytest.raises(SystemExit, match="read once"):
        run.main(["--stage", "run", "--reader", "somebody"])
    (run.results_dir() / "result.json").unlink()
    with pytest.raises(guard.GuardError, match="already read"):
        run.main(["--stage", "run", "--reader", "somebody else"])


def test_a_changed_plan_is_refused(store, desk):
    prereg.freeze(run.ID, "HEAD")
    path = prereg.path_of(run.ID)
    path.write_text(path.read_text() + "\nlater\n")
    with pytest.raises(prereg.PreregError, match="changed after"):
        run.main(["--stage", "run", "--reader", "somebody"])


def test_the_plan_and_the_settings_say_the_same():
    pre = prereg.load(run.ID)
    months = (pre.locked_end.year - pre.locked_start.year) * 12 + pre.locked_end.month
    assert months == run.CFG["months"] and pre.dev_end == run.DEV_END.date()
    assert replace(pre).max_tier == "C" and pre.replication == []
    text = pre.path.read_text()
    assert all(one["sha256"] in text for one in run.CFG["files"].values())
