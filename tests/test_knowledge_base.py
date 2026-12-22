"""The knowledge base stays complete: every research record and result folder has an entry.

Fast and without market data: it reads docs/research/knowledge_base.yaml and looks at which folders
exist on the branch the test runs on.
"""

import importlib.util
import sys
from pathlib import Path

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
    assert len(need) >= 60, "the folders the check relies on were not found"
    have = {e["id"] for e in ENTRIES}
    assert sorted(set(need) - have) == []


def test_ids_are_unique():
    ids = [e["id"] for e in ENTRIES]
    assert len(ids) == len(set(ids))


def test_no_test_is_recorded_as_passed_without_saying_so_everywhere():
    # A pass changes the README, the history and the decision record as well. Make it deliberate.
    passed = [
        e["id"]
        for e in ENTRIES
        if "tier a" in e["verdict"].lower() or e["verdict"].lower().startswith("passed")
    ]
    assert passed == [], f"update README.md, docs/research/HISTORY.md and this test for: {passed}"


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
