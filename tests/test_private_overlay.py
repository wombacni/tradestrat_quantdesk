"""The private overlay (quantdesk/private_overlay.py): no trace without it, everything with it."""

import json
import logging
import re

import numpy as np
import pandas as pd
import pytest

from quantdesk import lab, private_overlay, report

DAYS = pd.bdate_range("2019-01-02", "2024-12-31")
HELD, OPEN = "held_rule", "open_rule"
SECRET_BENCH = "Equal weight of the same stocks"


def _table(seed: int) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    cost = np.full(len(DAYS), 1e-4)
    ret = rng.normal(0.0004, 0.01, len(DAYS))
    return pd.DataFrame({"ret": ret, "oos": 1, "holdout": (DAYS >= "2022-01-01").astype(int),
                         "exposure": 1.0, "ret_2x": ret - cost, "ret_gross": ret + cost,
                         "rf": 1e-4}, index=DAYS)


def _summary(sid: str, **extra) -> dict:
    return {"id": sid, "name": sid, "metric": "sharpe", "point": 0.5, "lo": 0.1, "hi": 0.9,
            "double_cost": 0.4, "deflated_sharpe": 0.5, "n_trials": 3, "verdict": "no_edge",
            "verdict_text": "Made up.", "period": ["2019-01-02", "2021-12-31"], "source": "made up",
            "run_date": "2026-12-23", "stage": "research", "sharpe_basis": "excess",
            "benchmark": "SPY", "caveats": [], **extra}


def _bench(seed: int = 9) -> pd.Series:
    return pd.Series(np.random.default_rng(seed).normal(0.0003, 0.01, len(DAYS)), DAYS)


TRADES = pd.DataFrame({"id": [1, 2], "symbol": ["SYNA", "SYNB"], "side": "long",
                       "entry_date": ["2020-01-02", "2020-02-03"],
                       "exit_date": ["2020-01-09", "2020-02-10"], "days": 5,
                       "entry_price": [10.0, 20.0], "exit_price": [11.0, 19.0],
                       "ret": [0.1, -0.05]})


@pytest.fixture(autouse=True)
def no_overlay(monkeypatch):
    monkeypatch.delenv(private_overlay.READ_ENV, raising=False)
    monkeypatch.delenv(private_overlay.WRITE_ENV, raising=False)


@pytest.fixture
def world(tmp_path, monkeypatch):
    """A snapshot folder with a withheld and an open record, and the overlay of the withheld one,
    both written by ``report.write_record``."""
    clone = tmp_path / "clone"
    (clone / ".git").mkdir(parents=True)
    monkeypatch.setenv(private_overlay.WRITE_ENV, str(clone))
    snaps = tmp_path / "public" / "history" / "snapshots"
    run = snaps / "local-2026-12-23"
    full = _table(1)
    report.write_record(
        run / HELD, _summary(HELD, daily_file=False, benchmark=SECRET_BENCH),
        full.drop(columns=["ret_2x", "ret_gross"]), {"source": "made up", "cash": "public"},
        publish_daily=False, bench=_bench(), bench_id=SECRET_BENCH,
        private={"returns": full, "trades": TRADES, "meta": {"trades_scope": "all"}})
    report.write_record(run / OPEN, _summary(OPEN, daily_file=True), _table(2),
                        {"source": "made up"}, bench=_bench())
    monkeypatch.delenv(private_overlay.WRITE_ENV)
    return snaps, clone


def _build(snaps, out) -> dict[str, str]:
    lab.write_lab_json(out, snaps, out / "no.csv",
                       {"series": {"SPY": _bench()}, "source": "made up", "synthetic": True})
    return {str(p.relative_to(out)): re.sub(r'("generated_at":")[^"]*', r"\1", p.read_text())
            for p in sorted(out.rglob("*.json"))}


def _tree(folder) -> dict:
    return {p: p.read_bytes() for p in folder.rglob("*") if p.is_file()}


def test_only_the_withheld_record_gets_private_files(world):
    snaps, clone = world
    run = snaps / "local-2026-12-23"
    assert not (run / HELD / "returns.csv").exists() and (run / OPEN / "returns.csv").exists()
    assert not (run / HELD / "trades.csv").exists()
    files = {str(p.relative_to(clone)) for p in clone.rglob("*") if p.is_file()}
    assert files == {f"records/local-2026-12-23/{HELD}/{n}"
                     for n in ("returns.csv", "bench.csv", "trades.csv", "meta.json")}
    kept = report.read_record(private_overlay.folder_of(clone, run / HELD))
    assert {"ret_2x", "ret_gross"} <= set(kept["returns"].columns)
    assert np.array_equal(kept["returns"]["ret"], _table(1)["ret"])  # full precision


def test_without_an_overlay_nothing_changes(world, tmp_path, monkeypatch):
    """Byte for byte the same with the variable unset, empty, naming a missing folder, naming an
    overlay without this record, and equal to a build that has never heard of the overlay."""
    snaps, _ = world
    plain = _build(snaps, tmp_path / "plain")
    empty = tmp_path / "empty"
    (empty / "records").mkdir(parents=True)
    for i, value in enumerate(("", str(tmp_path / "missing"), str(empty))):
        monkeypatch.setenv(private_overlay.READ_ENV, value)
        assert _build(snaps, tmp_path / f"out{i}") == plain
    monkeypatch.setattr(private_overlay, "read_record", report.read_record)
    assert _build(snaps, tmp_path / "old") == plain
    text = "".join(plain.values())
    assert '"private"' not in text and "entry_price" not in text
    sheet = json.loads(plain[f"lab/{HELD}.json"])
    assert sheet["daily_withheld"] and sheet["curves"] is None
    row = next(r for r in json.loads(plain["lab.json"])["strategies"] if r["id"] == HELD)
    assert row["daily_file"] is False and row["spark_oos_growth"] is None


def test_with_the_overlay_the_page_is_complete(world, tmp_path, monkeypatch, caplog):
    snaps, clone = world
    plain, before = _build(snaps, tmp_path / "plain"), _tree(snaps)
    monkeypatch.setenv(private_overlay.READ_ENV, str(clone))
    with caplog.at_level(logging.INFO):
        full = _build(snaps, tmp_path / "full")
    assert _tree(snaps) == before                      # tracked files are never touched
    assert full[f"lab/{OPEN}.json"] == plain[f"lab/{OPEN}.json"]
    sheet = json.loads(full[f"lab/{HELD}.json"])
    assert sheet["private"] is True and sheet["info"]["daily_file"] is True
    assert "daily_withheld" not in sheet and "withheld_note" not in sheet
    assert len(sheet["curves"]["dates"]) and sheet["tables"]["monthly_grid"]["years"]
    assert sheet["tables"]["monthly_histogram"]["bins"] and sheet["regimes"]["stress"]
    # the record's own benchmark, which the build cannot load, comes from the overlay
    assert sheet["benchmark"]["available"] and sheet["periods"]["oos"]["relative"]
    assert sheet["trades"]["recent"][0]["entry_price"] == 20.0
    assert sheet["trades"]["scope_note"] == "all" and sheet["meta"]["cash"] == "public"
    # the statistics are the published ones
    public = json.loads(plain[f"lab/{HELD}.json"])
    for name in ("full", "oos", "holdout"):
        assert sheet["periods"][name]["strategy"]["cagr"] == pytest.approx(
            public["periods"][name]["strategy"]["cagr"], abs=1e-6)
    index = json.loads(full["lab.json"])
    row = next(r for r in index["strategies"] if r["id"] == HELD)
    assert row["private"] is True and row["daily_file"] is True and row["spark_oos_growth"]
    assert HELD in index["correlation"]["ids"]
    item = next(s for s in json.loads(full["compare.json"])["strategies"] if s["id"] == HELD)
    assert item["daily"] and item["path"] and item["periods"]["1y"]
    # the public build log names records, no figures
    said = " ".join(r.getMessage() for r in caplog.records if "overlay" in r.getMessage())
    assert HELD in said and not re.search(r"\d\.\d", said)


@pytest.mark.parametrize("name, text", [
    ("returns.csv", "date,ret\n2020-01-02,7.77\n2020-01-03,0.1\n"),   # not a daily return
    ("returns.csv", "nonsense"), ("bench.csv", "date\n2020-01-02\n")])
def test_an_unusable_overlay_leaves_the_public_record(world, tmp_path, monkeypatch, caplog, name,
                                                      text):
    snaps, clone = world
    plain = _build(snaps, tmp_path / "plain")
    (clone / "records" / "local-2026-12-23" / HELD / name).write_text(text)
    monkeypatch.setenv(private_overlay.READ_ENV, str(clone))
    assert _build(snaps, tmp_path / "full") == plain
    assert "7.77" not in caplog.text and HELD in caplog.text


def test_a_daily_file_in_public_is_never_replaced(world, monkeypatch):
    snaps, clone = world
    folder = snaps / "local-2026-12-23" / OPEN
    private_overlay.save(clone, folder, _table(5))
    monkeypatch.setenv(private_overlay.READ_ENV, str(clone))
    rec = private_overlay.read_record(folder)
    assert "private" not in rec and rec["returns"].equals(report.read_record(folder)["returns"])


def test_where_private_files_may_be_written(tmp_path, monkeypatch):
    assert private_overlay.write_root() is None
    for bad in (tmp_path, private_overlay.ROOT):
        monkeypatch.setenv(private_overlay.WRITE_ENV, str(bad))
        with pytest.raises(private_overlay.OverlayError):
            private_overlay.write_root()
    assert private_overlay.is_snapshot(tmp_path / "history/snapshots/local-1/a")
    assert not private_overlay.is_snapshot(tmp_path / "out/local-1/a")
