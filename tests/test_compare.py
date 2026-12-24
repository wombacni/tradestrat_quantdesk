"""compare.json (quantdesk/compare.py): the strategies over 12 months and the year to date."""

import json
import math

import numpy as np
import pandas as pd
import pytest

from quantdesk import compare, lab, private_overlay

DAYS = pd.bdate_range("2024-01-02", "2026-12-18")


def _series(value: float, days=DAYS) -> pd.Series:
    return pd.Series(value, index=days)


def _folder(root, sid, returns=None, tearsheet=None):
    d = root / sid
    d.mkdir()
    if returns is not None:
        returns.rename("ret").rename_axis("date").to_csv(d / "returns.csv")
    if tearsheet is not None:
        (d / "tearsheet.json").write_text(json.dumps(tearsheet))
    return d


def _row(sid, **extra):
    return {"id": sid, "name": sid, "family": "f", "verdict": "no_edge", **extra}


@pytest.fixture
def built(tmp_path):
    sheet = {
        "windows": {"full": ["2012-01-03", "2026-12-11"]},
        "tables": {"calendar_years": [{"year": 2026, "strategy": 0.08, "n_days": 238}]},
    }
    old = DAYS[DAYS <= "2024-12-31"]
    folders = {
        "up": _folder(tmp_path, "up", _series(0.001)),
        "withheld": _folder(tmp_path, "withheld", tearsheet=sheet),
        "ended": _folder(tmp_path, "ended", _series(0.001, old)),
        "hidden": _folder(tmp_path, "hidden", _series(0.001), tearsheet=sheet),
    }
    rows = [
        _row("up", audit={"verdict": "hold", "by": "lead", "reason": "r", "date": "2026-12-22"}),
        _row("withheld", daily_file=False),
        _row("ended"),
        _row("hidden", daily_file=False),
    ]
    bench = {"series": {"SPY": _series(0.0005)}, "synthetic": True}
    out = compare.build(rows, folders, bench)
    return out, {s["id"]: s for s in out["strategies"]}


def test_figures_of_a_daily_path(built):
    out, by = built
    assert out["asof"] == "2026-12-18"
    assert out["starts"] == {"1y": "2025-12-18", "ytd": "2025-12-31"}
    assert len(out["dates"]) == compare.SESSIONS
    up = by["up"]
    assert up["daily"] and up["end"] == "2026-12-18"
    assert up["advice"]["verdict"] == "hold"
    for key, base in out["starts"].items():
        p = up["periods"][key]
        n = int((DAYS > base).sum())
        assert p["days"] == n
        assert p["ret"] == pytest.approx(1.001**n - 1, abs=1e-5)
        assert p["spy"] == pytest.approx(1.0005**n - 1, abs=1e-5)
        assert p["vol"] == 0 and p["mdd"] == 0
        # the path gives the same return as the figure
        i = out["dates"].index(base)
        assert up["path"][-1] / up["path"][i] - 1 == pytest.approx(p["ret"], abs=1e-4)
    assert up["path"][0] == 1 and out["benchmarks"]["SPY"][0] == 1


def test_largest_loss_and_volatility():
    r = pd.Series([0.0, 0.1, -0.2, 0.05], index=DAYS[:4])
    p = compare.period_figures(r, DAYS[0], None)
    assert p["ret"] == pytest.approx(1.1 * 0.8 * 1.05 - 1, abs=1e-5)
    assert p["mdd"] == pytest.approx(-0.2)
    assert p["vol"] == pytest.approx(np.std([0.1, -0.2, 0.05], ddof=1) * math.sqrt(252), abs=1e-5)
    assert p["spy"] is None
    assert compare.period_figures(r, DAYS[4], None) is None  # ends before the period


def test_withheld_records_get_no_path(built):
    _, by = built
    # "hidden" has a returns.csv that must not be read, the summary says it is withheld
    for sid in ("withheld", "hidden"):
        s = by[sid]
        assert s["path"] is None and not s["daily"] and s["periods"]["1y"] is None
        assert s["end"] == "2026-12-11"
        assert s["periods"]["ytd"]["ret"] == 0.08
        assert s["periods"]["ytd"]["vol"] is None and s["periods"]["ytd"]["spy"] is not None


def test_a_record_that_ended_before_the_window(built):
    _, by = built
    s = by["ended"]
    assert s["daily"] and s["path"] is None and s["end"] == "2024-12-31"
    assert s["periods"] == {"1y": None, "ytd": None}


def test_a_withheld_record_gets_its_path_from_the_private_overlay(tmp_path, monkeypatch):
    run = tmp_path / "local-1"
    run.mkdir()
    folder = _folder(run, "withheld", tearsheet={"windows": {}, "tables": {}})
    extra = tmp_path / "clone" / "records" / "local-1"
    extra.mkdir(parents=True)
    _folder(extra, "withheld", _series(0.001))
    monkeypatch.setenv(private_overlay.READ_ENV, str(tmp_path / "clone"))
    # lab.build_all sets daily_file once the overlay's tearsheet is built
    for shown in (True, False):
        out = compare.build([_row("withheld", daily_file=shown), _row("up")],
                            {"withheld": folder, "up": _folder(tmp_path, f"up{shown}",
                                                               _series(0.002))})
        s = out["strategies"][0]
        assert s["daily"] is shown and bool(s["path"]) is shown
        assert bool(s["periods"]["1y"]) is shown


def test_committed_records(tmp_path, monkeypatch):
    monkeypatch.delenv(private_overlay.READ_ENV, raising=False)
    lab.write_lab_json(tmp_path)
    d = json.loads((tmp_path / "compare.json").read_text())
    index = json.loads((tmp_path / "lab.json").read_text())
    assert [s["id"] for s in d["strategies"]] == [s["id"] for s in index["strategies"]]
    withheld = {s["id"] for s in index["strategies"] if s.get("daily_file") is False}
    assert withheld and all(
        s["path"] is None and not s["daily"] for s in d["strategies"] if s["id"] in withheld
    )
    for s in d["strategies"]:
        assert s["path"] is None or len(s["path"]) == len(d["dates"])
