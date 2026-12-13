"""Research summaries, the append-only log and lab.json (no store, no network)."""

import csv
import json

from quantdesk import lab


def _summary(sid="s1", **kw):
    base = {
        "id": sid,
        "name": "Test " + sid,
        "family": "Pairs",
        "verdict": "inconclusive",
        "verdict_text": "Positive, but only 0.1 at double cost.",
        "metric": "sharpe",
        "benchmark": None,
        "point": 0.35,
        "lo": 0.02,
        "hi": 0.67,
        "double_cost": 0.14,
        "deflated_sharpe": 0.89,
        "n_trials": 41,
        "period": ["2004-01-02", "2026-12-11"],
        "source": "Test data",
        "run_date": "2026-12-13",
        "caveats": ["Survivorship."],
    }
    base.update(kw)
    return base


def _write(root, run, sid, payload):
    d = root / run / sid
    d.mkdir(parents=True)
    (d / "summary.json").write_text(json.dumps(payload))
    return d


def test_normalise_rejects_unusable_and_fills_defaults():
    assert lab.normalise(None) is None
    assert lab.normalise({"id": "x", "metric": "sharpe"}) is None  # no point
    assert lab.normalise({"id": "x", "metric": "bogus", "point": 1}) is None
    s = lab.normalise(
        {"id": "x", "metric": "sharpe", "point": "0.5", "lo": float("nan"), "verdict": "great"}
    )
    assert s["point"] == 0.5 and s["lo"] is None and s["verdict"] == "inconclusive"
    assert s["caveats"] == [] and s["period"] is None and s["benchmark"] is None


def test_load_tolerates_missing_files_and_bad_json(tmp_path):
    _write(tmp_path, "run1", "a", _summary("a"))
    (tmp_path / "run1" / "no_summary").mkdir()
    (tmp_path / "run1" / "no_summary" / "meta.json").write_text("{}")
    bad = tmp_path / "run1" / "bad"
    bad.mkdir()
    (bad / "summary.json").write_text("{not json")
    assert [s["id"] for s in lab.load_summaries(tmp_path)] == ["a"]
    assert lab.load_summaries(tmp_path / "missing") == []


def test_newest_run_wins_for_same_id(tmp_path):
    _write(tmp_path, "run1", "a", _summary("a", run_date="2026-12-01", point=0.1))
    _write(tmp_path, "run2", "a", _summary("a", run_date="2027-01-05", point=0.9))
    (s,) = lab.load_summaries(tmp_path)
    assert s["point"] == 0.9


def test_record_is_idempotent_and_detects_changes(tmp_path):
    snaps, log = tmp_path / "snaps", tmp_path / "lab_log.csv"
    d = _write(snaps, "run1", "a", _summary("a"))
    assert len(lab.record(snaps, log)) == 1
    assert lab.record(snaps, log) == []  # nothing changed
    rows = list(csv.DictReader(log.open()))
    assert [r["id"] for r in rows] == ["a"] and rows[0]["note"] == "first result"
    assert list(rows[0]) == lab.LOG_COLS
    # only the prose changes: no new row
    (d / "summary.json").write_text(json.dumps(_summary("a", verdict_text="Reworded.")))
    assert lab.record(snaps, log) == []
    # numbers change: one new row, the old one stays
    (d / "summary.json").write_text(json.dumps(_summary("a", point=0.5, run_date="2027-01-05")))
    (new,) = lab.record(snaps, log)
    assert new["date"] == "2027-01-05" and new["note"] == "numbers or verdict changed"
    assert len(list(csv.DictReader(log.open()))) == 2
    # verdict change alone also counts
    (d / "summary.json").write_text(
        json.dumps(_summary("a", point=0.5, verdict="pass", run_date="2027-02-01"))
    )
    assert len(lab.record(snaps, log)) == 1


def test_build_lab_shape_and_order(tmp_path):
    snaps, log = tmp_path / "snaps", tmp_path / "lab_log.csv"
    _write(snaps, "run1", "bad", _summary("bad", verdict="loses", point=-0.3, lo=-0.7, hi=0.1))
    _write(snaps, "run1", "good", _summary("good", verdict="pass", lo=0.3))
    _write(snaps, "run1", "meh", _summary("meh", verdict="no_edge", lo=-0.5))
    lab.record(snaps, log)
    payload = lab.build_lab(snaps, log)
    assert [s["id"] for s in payload["strategies"]] == ["good", "meh", "bad"]
    first = payload["strategies"][0]
    for key in (
        "id",
        "name",
        "family",
        "verdict",
        "verdict_text",
        "metric",
        "benchmark",
        "point",
        "lo",
        "hi",
        "double_cost",
        "deflated_sharpe",
        "n_trials",
        "period",
        "source",
        "run_date",
        "caveats",
        "history",
    ):
        assert key in first
    assert first["history"] == [
        {
            "date": "2026-12-13",
            "point": 0.35,
            "lo": 0.3,
            "hi": 0.67,
            "double_cost": 0.14,
            "verdict": "pass",
            "note": "first result",
        }
    ]


def test_write_lab_json_without_anything(tmp_path):
    payload = lab.write_lab_json(tmp_path / "out", tmp_path / "nothing", tmp_path / "no.csv")
    assert payload["strategies"] == []
    assert json.loads((tmp_path / "out" / "lab.json").read_text())["strategies"] == []
