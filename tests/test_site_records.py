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

from quantdesk import lab, tearsheet

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "site" / "assets"
VERDICTS = {"pass", "inconclusive", "no_edge", "lags_benchmark", "loses"}
AUDIT = {"improve", "hold", "retire"}
# names after "s." in the scripts that are not fields of a strategy row (string and array methods)
NOT_FIELDS = {"length", "slice", "split", "map", "find", "filter", "replace", "includes"}


@pytest.fixture(scope="module")
def built():
    days = pd.bdate_range("1993-01-01", "2026-12-31")
    rng = np.random.default_rng(0)
    series = {k: pd.Series(rng.normal(0.0003, 0.01, len(days)), index=days) for k in ("SPY", "QQQ")}
    with contextlib.chdir(ROOT):
        return lab.build_all(
            benchmarks={"series": series, "source": "synthetic", "synthetic": True}, n_boot=50)


def _ids():
    return {p.parent.name for p in (ROOT / "history" / "snapshots").glob("*/*/summary.json")}


def _reads(name: str, *objects: str) -> set[str]:
    """Field names a script reads from the given objects, e.g. ``info.lag`` or ``s?.audit``."""
    text = (ASSETS / name).read_text()
    obj = "|".join(re.escape(o) for o in objects)
    return set(re.findall(rf"(?<![\w.$])(?:{obj})\??\.([a-z_][a-z_0-9]*)", text)) - NOT_FIELDS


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
    for name, objects in (("lab.js", ("s", "r.s")), ("lab-kit.js", ("s",))):
        for key in _reads(name, *objects):
            assert all(key in row for row in rows), f"{name} reads {key}: not in every row"
    # a tearsheet's info holds the summary fields its record has; the newer ones may be absent
    known = set(tearsheet.SUMMARY_EXTRA).union(*(t["info"] for t in sheets.values()))
    for key in _reads("tearsheet.js", "info"):
        assert key in known, f"tearsheet.js reads info.{key}, which no record provides"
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
    index, sheets = built
    held = [s for s in index["strategies"] if s["daily_file"] is False]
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
