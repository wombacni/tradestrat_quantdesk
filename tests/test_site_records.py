"""The committed research records against what the static site reads (no browser, no store).

The benchmarks are made up here: only the shape of the files matters, no figure is checked against
the market.
"""

import contextlib
import json
import re
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import lab, private_overlay, tearsheet

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "site" / "assets"
VERDICTS = {"pass", "inconclusive", "no_edge", "lags_benchmark", "loses"}
AUDIT = {"improve", "hold", "retire"}
# names after "s." in the scripts that are not fields of a strategy row (string and array methods)
NOT_FIELDS = {"charAt", "length", "slice", "split", "map", "find", "filter", "replace", "includes"}
# The scripts that read a row of lab.json's "strategies": the names they use for a row, and, where a
# name also means something else in the file, a pattern for the part that is about rows.
ROW_READERS = {
    "lab-data.js": (("s", "r.s", "x"), None),
    "lab-kit.js": (("s",), None),
    "leaderboard-view.js": (("s", "r.s"), None),
    "research-board.js": (("s", "best.s"), None),
    "map-view.js": (("s",), None),
    # elsewhere in the file "s" is a line of a chart or a strategy of the manifest
    "log-view.js": (("s",), r"(?s)export function entriesHtml.*?\n// ----"),
    # elsewhere in the file "s" is not used for a row; "x" is a position of a paper book
    "desk.js": (("s",), r"(?s)// -+ research \(lab\.json\).*"),
    # "s" is the statistics of a period, or the figure a record supersedes, except beside "rows."
    "strategy-view.js": (("row", "s"), r"(?m)^.*(?:\brow\??\.|\brows\.).*$"),
    "strategy-live.js": (("rec",), None),
    # "x" is also a sector page or a paper book in the search
    "shell.js": (("x",), r"(?m)^.*lab\?\.strategies.*$"),
}


@pytest.fixture(scope="module")
def built():
    days = pd.bdate_range("1993-01-01", "2026-12-31")
    rng = np.random.default_rng(0)
    series = {k: pd.Series(rng.normal(0.0003, 0.01, len(days)), index=days) for k in ("SPY", "QQQ")}
    with contextlib.chdir(ROOT), pytest.MonkeyPatch.context() as mp:
        mp.delenv(private_overlay.READ_ENV, raising=False)  # what the public repository gives
        return lab.build_all(
            benchmarks={"series": series, "source": "synthetic", "synthetic": True}, n_boot=50)


def _ids():
    return {p.parent.name for p in (ROOT / "history" / "snapshots").glob("*/*/summary.json")}


def _reads(name: str, *objects: str, part: str | None = None) -> set[str]:
    """Field names a script reads from the given objects, e.g. ``info.lag`` or ``s?.audit``."""
    text = (ASSETS / name).read_text()
    if part:
        text = "\n".join(re.findall(part, text))
    obj = "|".join(re.escape(o) for o in objects)
    return set(re.findall(rf"(?<![\w.$])(?:{obj})\??\.([a-z_][a-zA-Z_0-9]*)", text)) - NOT_FIELDS


def test_every_strategy_loads_without_nan(built):
    index, sheets = built
    assert {s["id"] for s in index["strategies"]} == _ids()
    assert not {s["id"]: s["tearsheet_error"] for s in index["strategies"] if s["tearsheet_error"]}
    assert set(sheets) == _ids()
    json.dumps(index, allow_nan=False)
    for sheet in sheets.values():
        json.dumps(sheet, allow_nan=False)
    for s in index["strategies"]:
        assert s["verdict"] in VERDICTS, s["id"]


def test_fields_the_scripts_read_exist(built):
    index, sheets = built
    rows = index["strategies"]
    # a script that takes lab.json is listed, so its reads are checked; correlation-view.js and
    # ideas-view.js only hand it to corrModel and newestOf (lab-data.js)
    takes = {
        p.name for p in ASSETS.glob("*.js")
        if re.search(r"\bloadLab\b|\blab\??\.strategies\b", p.read_text())
    } - {"market-data.js"}  # where loadLab is defined
    assert takes <= {*ROW_READERS, "correlation-view.js", "ideas-view.js"}
    assert not _reads("correlation-view.js", "s", "r.s")
    for name, (objects, part) in ROW_READERS.items():
        keys = _reads(name, *objects, part=part)
        assert keys, f"{name}: no field found, the scan no longer matches the script"
        for key in keys:
            assert all(key in row for row in rows), f"{name} reads {key}: not in every row"
    # a tearsheet's info holds the summary fields its record has; the newer ones may be absent
    known = set(tearsheet.SUMMARY_EXTRA).union(*(t["info"] for t in sheets.values()))
    found = {}
    for path in sorted(ASSETS.glob("strategy-*.js")):
        found[path.name] = _reads(path.name, "info", "t.info")
        for key in found[path.name]:
            assert key in known, f"{path.name} reads info.{key}, which no record provides"
    # strategy-robustness.js calls it "i" in places ("i" is an index or a chart item elsewhere)
    found["robustness, as i"] = _reads("strategy-robustness.js", "i")
    for key in found["robustness, as i"]:
        assert key in known, f"strategy-robustness.js reads i.{key}, which no record provides"
    for name in ("view", "overview", "method", "history", "risk"):
        assert found[f"strategy-{name}.js"], f"strategy-{name}.js: no info field found"
    assert found["robustness, as i"]
    for key in ("trials_counted_once", "total_trials", "correlation", "risk_return", "log"):
        assert key in index


def test_audit_verdicts(built):
    index, _ = built
    cfg = yaml.safe_load((ROOT / "config" / "audit_verdicts.yaml").read_text())
    for s in index["strategies"]:
        entry = cfg["overlays"] if "__ov_" in s["id"] else cfg["strategies"].get(s["id"])
        assert entry and entry["verdict"] in AUDIT and entry["reason"], s["id"]
        if s["sharpe_basis"] == "excess":  # a recomputed record carries it; older ones show no tag
            assert s["audit"]["verdict"] == entry["verdict"] and s["audit"]["reason"], s["id"]
            if s["audit"]["verdict"] == "retire":
                assert s["stage"] == "retired", s["id"]


def test_records_without_daily_file_have_no_curve(built):
    """Without the private overlay; with it they are complete: tests/test_private_overlay.py."""
    index, sheets = built
    held = [s for s in index["strategies"] if s["daily_file"] is False]
    assert held and not any("private" in s for s in index["strategies"])
    correlated = set(index["correlation"]["ids"])
    for s in held:
        t = sheets[s["id"]]
        assert t["daily_withheld"] and t["withheld_note"]
        assert t["curves"] is None
        assert t["tables"]["monthly_grid"] is None and t["tables"]["monthly_histogram"] is None
        assert not (t["regimes"] or {}).get("stress")
        assert s["spark_oos_growth"] is None and s["id"] not in correlated


def test_in_sample_and_same_close_figures_are_labelled(built):
    index, sheets = built
    for s in index["strategies"]:
        blk = sheets[s["id"]]["periods"]["oos"]
        if s["in_sample"]:
            assert blk["label"] == "In sample", s["id"]
        if s["sharpe_basis"] == "excess":
            assert blk["strategy"]["sharpe_excess"] is not None, s["id"]
        if s["lag"] == 0 and s["tradable"]:
            assert "15:40" in s["execution"], s["id"]


def test_outdated_claims_are_gone():
    text = " ".join(p.read_text() for p in ASSETS.glob("*.js")).lower()
    for phrase in ("untouched", "read once", "tested on unseen years", "is convincing"):
        assert phrase not in text, phrase


@pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
@pytest.mark.parametrize("path", sorted(ASSETS.glob("*.js")), ids=lambda p: p.name)
def test_script_syntax(path):
    out = subprocess.run(["node", "--input-type=module", "--check"], input=path.read_text(),
                         capture_output=True, text=True, check=False)
    assert out.returncode == 0, out.stderr
