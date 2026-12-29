"""The Passed strategies (config/passed.yaml, protocol amendment A17) against their records."""

import json
import re
from pathlib import Path

import pytest
import yaml

from quantdesk import findings, lab, passed

ROOT = Path(__file__).resolve().parents[1]
LISTS = passed.config()
RECORDS = passed.records()
KB = {e["id"]: e for e in findings._load_yaml(ROOT / findings.KB)["entries"]}


@pytest.mark.parametrize("sid", LISTS["passed"])
def test_a_passed_strategy_meets_the_conditions_its_record_can_answer(sid):
    assert RECORDS[sid]["checks"] == {"P2": True, "P3": True, "P4": True}
    assert RECORDS[sid]["summary"]["tradable"] is not False


def test_no_record_that_meets_the_figures_is_forgotten():
    """Met, or not to be told from the record: then the file says Passed, or why not. Tests of a
    change to another strategy (`__ov_`) are none of their own (P1)."""
    open_ = {i for i, r in RECORDS.items()
             if "__ov_" not in i and False not in r["checks"].values()}
    named = {*LISTS["passed"], *LISTS["not_passed"]}
    assert open_ <= named, f"say in config/passed.yaml whether they passed: {open_ - named}"
    assert not set(LISTS["passed"]) & set(LISTS["not_passed"])


def test_the_mechanical_result_gives_no_pass_past_the_file():
    good = {i for i, r in RECORDS.items() if r["summary"]["verdict"] == "pass"}
    assert good <= set(LISTS["passed"])


def test_every_answer_has_a_source_and_every_pass_its_weak_points():
    for sid, e in LISTS["passed"].items():
        assert {"since", "yardstick", "weak", "paper", "P1", "P5", "P6"} <= set(e), sid
        assert e["weak"] and all(w.endswith(".") for w in e["weak"]), sid
        assert re.search(r"[Ll]argest loss \d+%", " ".join(e["weak"])), sid
        for k in ("P1", "P5", "P6"):
            assert e[k]["why"] and (ROOT / e[k]["source"]).is_file(), (sid, k)
        assert KB[sid]["status"] in ("preregistered", "record") and "interesting" not in KB[sid]
    for sid, e in LISTS["not_passed"].items():
        assert sid in RECORDS and e["why"] and (ROOT / e["source"]).is_file(), sid
        assert e["missed"] and set(e["missed"]) <= set(passed.CONDITIONS), sid
        said = {k for k in ("P2", "P3", "P4") if k in e["missed"]}
        assert {k for k, ok in RECORDS[sid]["checks"].items() if ok is False} == said, sid


def _record(tmp_path, *, dev=1.0, later=0.8, dear=0.6, lead=(0.1, 0.1), alpha=(0.02, 0.02),
            benchmark="SPY"):
    s = {"id": "x", "metric": "sharpe", "benchmark": benchmark, "excess_sharpe": dev,
         "alpha_ann": alpha[0],
         "holdout": {"excess_sharpe": later, "double_cost": dear, "alpha_ann": alpha[1]},
         "against_benchmark": {"development": {"sharpe_difference": lead[0]},
                               "locked": {"sharpe_difference": lead[1]}}}
    (tmp_path / "summary.json").write_text(json.dumps(s))
    return passed.checks(s, tmp_path)


def test_the_rule_at_its_edges(tmp_path):
    ok = {"P2": True, "P3": True, "P4": True}
    assert _record(tmp_path) == ok
    assert _record(tmp_path, dev=1.5, later=0.75, dear=0.5, lead=(0.0, 0.0)) == ok
    assert _record(tmp_path, dev=1.6, later=0.79)["P2"] is False      # less than half is left
    assert _record(tmp_path, dev=-0.1)["P2"] is False
    assert _record(tmp_path, later=0.74)["P3"] is False
    assert _record(tmp_path, dear=0.49)["P3"] is False
    assert _record(tmp_path, dear=None)["P3"] is None                 # the record does not say
    assert _record(tmp_path, lead=(0.1, -0.01))["P4"] is False
    assert _record(tmp_path, alpha=(0.02, -0.01))["P4"] is False
    assert _record(tmp_path, alpha=(None, 0.02))["P4"] is None
    # T-bills are the yardstick of a long and short book: nothing else is asked
    assert _record(tmp_path, lead=(-1.0, -1.0), alpha=(None, None), benchmark=None) == ok


def test_the_site_says_passed_and_keeps_the_mechanical_result():
    index, sheets = lab.build_all(ROOT / "history/snapshots", n_boot=20)
    rows = {r["id"]: r for r in index["strategies"]}
    mechanical = {i: r["summary"]["verdict"] for i, r in RECORDS.items()}
    assert {i for i, r in rows.items() if r["verdict"] == "pass"} == set(LISTS["passed"])
    assert index["verdict_counts"]["pass"] == len(LISTS["passed"])
    assert index["passed_note"].startswith("Passed does not mean proven.")
    for sid, r in rows.items():
        assert r["measured"] == mechanical[sid] and sheets[sid]["info"]["measured"] == r["measured"]
        assert sheets[sid]["info"]["verdict"] == r["verdict"] == r["runs"][-1]["verdict"]
        assert bool(r["passed"]) != bool(r["not_passed"]), sid
    for r in index["log"]:
        assert "passed" not in r        # the log keeps what was measured on the day


def test_the_knowledge_base_and_the_site_name_the_same_tests():
    index, rows = findings.build()
    by = {r["id"]: r for r in rows}
    assert {i for i, r in by.items() if r["outcome"] == "passed"} == set(LISTS["passed"])
    assert index["counts"]["passed"] == len(LISTS["passed"])
    for sid in LISTS["passed"]:
        assert by[sid]["passed"]["weak"] and any("29 December 2026" in x for x in by[sid]["limits"])
    page = (ROOT / "docs/research/KNOWLEDGE_BASE.md").read_text()
    assert all(f"| `{sid}` |" in page for sid in LISTS["passed"])


def test_the_protocol_holds_the_figures_of_the_rule():
    text = (ROOT / "docs/research/next-level/PROTOCOL.md").read_text()
    a17 = text[text.index("**A17,"):]
    assert "at least 0.75" in a17 and "at least 0.5 at double costs" in a17
    assert "from the market it trades" in a17 and "asked for every market" in a17  # new and old P5
    assert LISTS["rule"] == {"kept": 0.5, "later_sharpe": 0.75, "later_sharpe_double_cost": 0.5}
    assert yaml.safe_load(passed.CONFIG.read_text())["note"] == passed.note()


def test_no_text_of_the_site_calls_a_strategy_proven():
    text = " ".join(p.read_text() for p in (ROOT / "site/assets").glob("*.js"))
    said = [text[m.start() - 60:m.end()] for m in re.finditer(r"\b(?:is|are|was) proven\b", text)]
    assert all(re.search(r"\b(?:no|not|none|neither|nothing|never)\b", s, re.I) for s in said), said
