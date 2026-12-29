"""The research log and "New ideas" fill themselves: every test of the knowledge base has a row."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

ASSETS = Path(__file__).resolve().parents[1] / "site" / "assets"
NODE = shutil.which("node")

LAB = {
    "strategies": [
        {"id": "a", "name": "A", "point": 0.9, "holdout": {"point": 0.8}, "run_date": "2026-12-28",
         "verdict": "no_edge", "metric": "sharpe", "history": [
             {"date": "2026-12-28", "point": 0.9, "verdict": "no_edge"}]},
        {"id": "b", "name": "B", "point": 0.5, "holdout": None, "run_date": "2026-12-22",
         "verdict": "loses", "metric": "sharpe", "history": []},
    ],
    # written into the log late: the day counts, not the place in the file
    "log": [{"date": "2026-12-28", "id": "a", "point": 0.9, "verdict": "no_edge"},
            {"date": "2026-12-22", "id": "b", "point": 0.5, "verdict": "loses"}],
}
FOUND = {"tests": [
    {"id": "a", "date": "2026-12-28", "title": "A", "outcome": "promising", "plain": ""},
    {"id": "t", "date": "2026-12-25", "title": "T", "outcome": "failed", "plain": "Nothing."},
    {"id": "idea", "date": None, "title": "I", "outcome": "untested", "plain": ""},
]}


@pytest.mark.skipif(NODE is None, reason="needs Node")
def test_every_test_is_in_the_log_and_new_strategies_move_in(tmp_path):
    for p in ASSETS.glob("*.js"):
        shutil.copy(p, tmp_path / p.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    (tmp_path / "t.js").write_text(f"""
import {{ logRows, resultRows, newestOf }} from "./lab-data.js";
const lab = {json.dumps(LAB)}, found = {json.dumps(FOUND)};
const row = (l) => [l.id, l.date, !!l.test, !!l.hope];
const ideas = newestOf(lab, found).map((r) => [r.id, r.dev, r.later, r.hope]);
console.log(JSON.stringify({{ log: logRows(lab, found).map(row), ideas,
  results: resultRows(lab, found).map(row), plain: logRows(lab).length }}));
""")
    out = subprocess.run([NODE, "t.js"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    got = json.loads(out.stdout)
    assert got["log"] == [["a", "2026-12-28", False, True], ["t", "2026-12-25", True, False],
                          ["b", "2026-12-22", False, False]]
    assert got["results"] == [["a", "2026-12-28", False, True], ["t", "2026-12-25", True, False]]
    assert got["plain"] == 2  # without the list of tests the log still stands
    assert got["ideas"] == [["a", 0.9, 0.8, True]]


@pytest.mark.skipif(NODE is None, reason="needs Node")
def test_the_log_says_passed_for_what_still_counts(tmp_path):
    for p in ASSETS.glob("*.js"):
        shutil.copy(p, tmp_path / p.name)
    (tmp_path / "package.json").write_text('{"type": "module"}')
    old = {"date": "2026-12-14", "point": 0.4, "verdict": "loses"}
    new = {"date": "2026-12-28", "point": 0.9, "verdict": "no_edge"}
    lab = {"strategies": [{**LAB["strategies"][0], "verdict": "pass", "passed": {"weak": ["w"]},
                           "correction": "c", "history": [old, new]}],
           "log": [{**old, "id": "a"}, {**new, "id": "a"}]}
    (tmp_path / "t.js").write_text(f"""
import {{ logRows, resultRows, closestOf }} from "./lab-data.js";
const lab = {json.dumps(lab)};
const words = (rows) => rows.map((r) => r.verdict);
console.log(JSON.stringify([words(logRows(lab)), words(resultRows(lab)),
  closestOf(lab.strategies)]));
""")
    out = subprocess.run([NODE, "t.js"], cwd=tmp_path, capture_output=True, text=True, timeout=30)
    assert out.returncode == 0, out.stderr
    # the entry from before the correction keeps what it was
    assert json.loads(out.stdout) == [["pass", "loses"], ["pass", "loses"], []]


def test_no_tile_of_the_research_page_is_kept_by_hand():
    text = (ASSETS / "research-board.js").read_text()
    assert "programme-2026-12" not in text
