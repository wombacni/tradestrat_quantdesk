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


# ----------------------------------------------------------- run selection and schema 2
def _returns_csv(folder, n=400, seed=0):
    import numpy as np
    import pandas as pd

    idx = pd.bdate_range("2019-01-01", periods=n)
    r = np.random.default_rng(seed).normal(0.0003, 0.01, n)
    pd.DataFrame({"date": idx.strftime("%Y-%m-%d"), "ret": r, "oos": 1}).to_csv(
        folder / "returns.csv", index=False
    )


def test_latest_run_date_wins_across_run_folders_and_older_runs_are_listed(tmp_path):
    _write(tmp_path, "local-2026-12", "a", _summary("a", run_date="2026-12-13", point=0.1))
    _write(tmp_path, "local-2026-12-14", "a", _summary("a", run_date="2026-12-14", point=0.4))
    # a folder name that sorts last but carries an older run_date must not win
    _write(tmp_path, "zz-old", "a", _summary("a", run_date="2026-12-01", point=-0.2))
    _write(tmp_path, "local-2026-12", "b", _summary("b"))
    best = {s["id"]: s for s in lab.load_summaries(tmp_path)}
    assert best["a"]["point"] == 0.4 and best["b"]["point"] == 0.35
    index, sheets = lab.build_all(tmp_path, tmp_path / "none.csv")
    row = next(r for r in index["strategies"] if r["id"] == "a")
    assert row["point"] == 0.4 and row["run"] == "local-2026-12-14" and row["n_runs"] == 3
    assert [r["run_date"] for r in row["runs"]] == ["2026-12-01", "2026-12-13", "2026-12-14"]
    assert [r["is_latest"] for r in row["runs"]] == [False, False, True]
    assert {"run", "run_date", "point", "lo", "hi", "verdict", "is_latest", "metric", "lag",
            "sharpe_basis", "correction"} == set(row["runs"][0])
    assert sheets == {} and row["has_tearsheet"] is False and row["oos_cagr"] is None


def test_build_all_writes_index_and_tearsheets(tmp_path):
    import numpy as np
    import pandas as pd

    snaps = tmp_path / "snaps"
    d = _write(snaps, "run1", "a", _summary("a", period=["2019-03-01", "2020-06-30"]))
    _returns_csv(d)
    _write(snaps, "run1", "b", _summary("b"))  # no returns.csv: summary-only row
    log = tmp_path / "log.csv"
    assert len(lab.record(snaps, log)) == 2
    idx = pd.bdate_range("1999-01-01", "2021-12-31")
    bench = pd.Series(np.random.default_rng(1).normal(0.0003, 0.01, len(idx)), index=idx)
    bench = bench.iloc[1:]
    out = tmp_path / "out"
    payload = lab.write_lab_json(
        out,
        snaps,
        log,
        benchmarks={"series": {"SPY": bench}, "source": "synthetic", "synthetic": True},
    )
    index = json.loads((out / "lab.json").read_text())
    assert {r["id"] for r in index["strategies"]} == {"a", "b"}
    assert sorted(p.stem for p in (out / "lab").glob("*.json")) == ["a"]
    a = next(r for r in index["strategies"] if r["id"] == "a")
    assert a["has_tearsheet"] and len(a["spark_oos_growth"]) == 52 and a["oos_days"] > 100
    assert (
        a["benchmark_id"] == "SPY"
        and a["benchmark_is_default"]
        and a["oos_excess_cagr"] is not None
    )
    assert a["last_change"]["note"] == "first result" and a["stage"] == "research"
    assert index["benchmark_synthetic"] is True and index["total_trials"] == 82
    assert index["correlation"]["ids"] == ["a"] and len(index["log"]) == 2
    assert index["stage_counts"]["research"] == 2 and index["verdict_counts"]["inconclusive"] == 2
    sheet = json.loads((out / "lab" / "a.json").read_text())
    assert sheet["benchmark"]["synthetic"] is True and sheet["runs"][0]["is_latest"]
    assert payload["_sizes"]["lab/a.json"] == (out / "lab" / "a.json").stat().st_size
    # a tearsheet of a strategy that disappeared is removed
    for f in (snaps / "run1" / "a").iterdir():
        f.unlink()
    (snaps / "run1" / "a").rmdir()
    lab.write_lab_json(out, snaps, log)
    assert list((out / "lab").glob("*.json")) == []


def test_bad_returns_do_not_break_the_build(tmp_path):
    d = _write(tmp_path, "run1", "a", _summary("a"))
    (d / "returns.csv").write_text("date,ret\nnot,a-date\n")
    index, sheets = lab.build_all(tmp_path, tmp_path / "none.csv")
    assert sheets == {} and index["strategies"][0]["tearsheet_error"]


def test_overlay_records_are_marked_as_variants_with_readable_names(tmp_path):
    _write(tmp_path, "r1", "portfolio_core", _summary("portfolio_core"))
    _write(tmp_path, "r1", "portfolio_core__ov_o1", _summary("portfolio_core__ov_o1"))
    rows = {r["id"]: r for r in lab.build_lab(tmp_path, tmp_path / "log.csv")["strategies"]}
    assert rows["portfolio_core"]["variant_of"] is None
    assert rows["portfolio_core__ov_o1"]["variant_of"] == "portfolio_core"
    assert rows["portfolio_core__ov_o1"]["name"] == "Core book with VIX term structure"


def test_every_committed_record_has_method_notes():
    """The Method tab must never be empty: each record id needs an entry in strategy-notes.js."""
    from pathlib import Path

    root = Path(__file__).resolve().parents[1]
    notes = (root / "site/assets/strategy-notes.js").read_text()
    missing = [sid for sid in lab.scan_runs(root / "history/snapshots")
               if f"  {sid}: {{" not in notes and "__ov_" not in sid]
    assert missing == []
