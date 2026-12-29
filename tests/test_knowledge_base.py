"""The knowledge base stays complete: every research record and result folder has an entry.

Fast and without market data: it reads docs/research/knowledge_base.yaml and looks at which folders
exist on the branch the test runs on.
"""

import importlib.util
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("knowledge_base", ROOT / "scripts/knowledge_base.py")
kb = importlib.util.module_from_spec(spec)
sys.modules["knowledge_base"] = kb
spec.loader.exec_module(kb)

ENTRIES = kb.load()


def test_entries_are_well_formed_and_every_path_exists():
    assert kb.problems(ENTRIES) == []


def test_every_record_result_and_line_folder_has_an_entry():
    need = kb.expected_ids()
    # guards against an empty or half-read tree: the 52 corrected records of 22 Dec 2026 stay
    assert len(kb.record_ids()) >= 52, "record folders the check relies on were not found"
    assert len(need) >= 60, "the folders the check relies on were not found"
    have = {e["id"] for e in ENTRIES}
    assert sorted(set(need) - have) == []


def test_ids_are_unique():
    ids = [e["id"] for e in ENTRIES]
    assert len(ids) == len(set(ids))


def test_passed_is_said_in_one_place_only():
    """config/passed.yaml gives the word (tests/test_passed.py); Tier A would be a second bar."""
    said = [e["id"] for e in ENTRIES
            if "tier a" in e["verdict"].lower() or e["verdict"].lower().startswith("passed")]
    assert said == [], f"put them into config/passed.yaml instead: {said}"
    assert kb.passed_ids() <= {e["id"] for e in ENTRIES}


def test_the_page_tables_match_the_data_file():
    assert not kb.stale_tables(ENTRIES), "run: python scripts/knowledge_base.py render"


def test_a_missing_entry_and_a_dead_link_are_reported(tmp_path):
    (tmp_path / "history/snapshots/local-2026-12-22/some_rule").mkdir(parents=True)
    (tmp_path / "history/snapshots/local-2026-12-22/some_rule/summary.json").write_text("{}")
    entry = dict(
        ENTRIES[0], id="other_rule", sources=["docs/nowhere.md"], links={"doc": "docs/nowhere.md"}
    )
    found = kb.problems([entry], root=tmp_path)
    assert any("no entry for history/snapshots/local-2026-12-22/some_rule" in p for p in found)
    assert any("path does not exist: docs/nowhere.md" in p for p in found)


def test_a_newer_run_folder_adds_records_and_drops_none(tmp_path):
    for run, sid in (("local-2026-12-21", "old_total_return"), ("local-2026-12-22", "kept"),
                     ("local-2026-12-22", "rerun"), ("local-2026-12-23", "rerun"),
                     ("local-2026-12-23", "new")):
        (tmp_path / "history/snapshots" / run / sid).mkdir(parents=True)
        (tmp_path / "history/snapshots" / run / sid / "summary.json").write_text("{}")
    assert kb.record_ids(tmp_path) == {
        "kept": "history/snapshots/local-2026-12-22/kept",
        "new": "history/snapshots/local-2026-12-23/new",
        "rerun": "history/snapshots/local-2026-12-23/rerun",
    }


def test_interesting_is_only_for_results_that_lack_nothing_but_months():
    good = {"id": "x", "interesting": "Held up. Missing: months.", "status": "preregistered",
            "failure_class": "low_power", "headline": {"value": 0.8}}
    assert kb._interesting(good) == []
    for bad in ({"interesting": " "}, {"status": "exploratory"}, {"failure_class": "decay"},
                {"headline": {"value": -0.1}}, {"headline": None}):
        assert len(kb._interesting(good | bad)) == 1, bad
    assert len(kb._interesting(good | {"id": "coin_neutral"})) == 1  # Passed is the word above it


def test_a_test_without_a_record_says_why(tmp_path):
    """Else it would be missing from half of the Research page without anybody noticing."""
    e = {"id": "x", "status": "preregistered"}
    assert len(kb.without_record([e], tmp_path)) == 1
    assert kb.without_record([e | {"no_record": "Monthly returns only."}], tmp_path) == []
    folder = tmp_path / "history/snapshots/run/x"
    folder.mkdir(parents=True)
    (folder / "summary.json").write_text("{}")
    assert kb.without_record([e], tmp_path) == []
    assert len(kb.without_record([e | {"no_record": "Old reason."}], tmp_path)) == 1


def test_every_configured_record_is_written():
    root = Path(kb.ROOT)
    cfg = yaml.safe_load((root / "config/research_records.yaml").read_text())
    for i, spec in cfg["records"].items():
        run = spec.get("run", cfg["run"])
        assert (root / "history/snapshots" / run / i / "summary.json").exists(), i
