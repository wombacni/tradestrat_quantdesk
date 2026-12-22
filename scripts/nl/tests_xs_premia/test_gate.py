"""Tests of the xs_premia gate on made-up numbers only (no file of the store is read).

    .venv/bin/python -m pytest -q scripts/nl/tests_xs_premia

Inside the window the two factors are VAL = 0.015 + 0.01 s and MOM = 0.005 + 0.03 s with
s = +1, -1, +1, ... over 72 months. Half of each is 0.01 + 0.02 s: mean 0.01, sample sd
0.02 sqrt(72/71), Sharpe 0.01 / (0.02 sqrt(72/71)) x sqrt(12) = sqrt(3 x 71/72).
"""

from __future__ import annotations

import json
import math
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import prereg, registry  # noqa: E402

from tests_xs_premia import gate  # noqa: E402

INSIDE = slice("2013-01-01", "2018-12-31")
BEFORE = slice(None, "2012-12-31")
AFTER = slice("2019-01-01", None)


def made_up() -> pd.DataFrame:
    """Month ends 1975 to 2026; a third factor that the gate must not use."""
    index = pd.date_range("1975-01-31", "2026-10-31", freq="ME", name="date")
    noise = np.random.default_rng(1).normal(0.0, 0.02, (len(index), 3))
    frame = pd.DataFrame(noise, index=index, columns=["VAL^AA", "MOM^AA", "VAL"])
    s = np.where(np.arange(72) % 2 == 0, 1.0, -1.0)
    frame.loc[INSIDE, "VAL^AA"] = 0.015 + 0.01 * s
    frame.loc[INSIDE, "MOM^AA"] = 0.005 + 0.03 * s
    return frame


def to_long(frame: pd.DataFrame) -> pd.DataFrame:
    """The layout of the clean AQR tables: date index, columns series and value."""
    n, k = frame.shape
    return pd.DataFrame(
        {"series": np.tile(np.array(frame.columns, dtype=object), n),
         "value": frame.to_numpy(dtype=float).reshape(n * k)},
        index=pd.DatetimeIndex(np.repeat(frame.index.to_numpy(), k), name="date"))


@pytest.fixture
def world(tmp_path, monkeypatch):
    """``world(name, change)``: a throw-away project root with the frozen pre-registration and
    a made-up AQR table; ``change`` edits the table. Nothing real is read or written."""

    def make(name="base", change=None) -> Path:
        root = tmp_path / name / "nlroot"
        folder = root / "docs" / "research" / "next-level" / "prereg"
        folder.mkdir(parents=True)
        shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / "xs_premia.md", folder)
        monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
        monkeypatch.setenv("QUANTDESK_EXT", str(tmp_path / name / "ext"))
        pre = prereg.load("xs_premia")
        with registry.locked_csv(prereg.frozen_path(), prereg.FROZEN_HEADER) as table:
            table.append([{"id": pre.id, "sha256": pre.sha256, "terms_sha256": pre.terms_sha256,
                           "commit": "test", "time": "test", "amendment": ""}])
        frame = made_up()
        if change is not None:
            frame = change(frame)
        gate.data_file().parent.mkdir(parents=True)
        to_long(frame).to_parquet(gate.data_file())
        return root

    return make


def test_hand_computed_answer(world):
    root = world()
    out = gate.run()
    assert out["months"] == 72
    assert (out["first_month"], out["last_month"]) == ("2013-01", "2018-12")
    assert out["sharpe"] == pytest.approx(math.sqrt(3 * 71 / 72), abs=1e-12)
    assert out["mean_monthly"] == pytest.approx(0.01, abs=1e-15)
    assert out["sd_monthly"] == pytest.approx(0.02 * math.sqrt(72 / 71), abs=1e-15)
    unit = math.sqrt(71 / 72) * math.sqrt(12)
    assert out["parts"]["VAL^AA"]["sharpe"] == pytest.approx(0.015 / 0.01 * unit, abs=1e-12)
    assert out["parts"]["MOM^AA"]["sharpe"] == pytest.approx(0.005 / 0.03 * unit, abs=1e-12)
    assert out["interval"]["lo"] <= out["sharpe"] <= out["interval"]["hi"]
    assert out["interval"]["n_boot"] == 2000
    assert out["threshold"] == 0.2 and out["passed"] is True
    saved = root / "docs" / "research" / "next-level" / "results" / "xs_premia" / "gate.json"
    assert json.loads(saved.read_text()) == out


def test_one_registry_row_and_no_second_read(world):
    root = world()
    out = gate.run()
    rows = registry.read()
    assert len(rows) == 1
    row = rows.iloc[0]
    assert (row["team"], row["candidate"], row["hypothesis_id"]) == ("T4", "xs_premia", "gate")
    assert row["purpose"] == "robustness"
    assert row["period"] == "2013-01-31:2018-12-31"
    assert row["dataset"] == "ext/aqr value_and_momentum_everywhere_factors_monthly"
    assert row["note"].startswith(gate.NOTE)
    assert row["result_sharpe"] == pytest.approx(out["sharpe"], abs=1e-6)
    with pytest.raises(RuntimeError, match="read once"):
        gate.run()
    (root / "docs" / "research" / "next-level" / "results" / "xs_premia" / "gate.json").unlink()
    with pytest.raises(RuntimeError, match="read once"):
        gate.run()
    assert len(registry.read()) == 1


def test_fetch_cuts_at_end(world):
    world()
    data = gate.fetch(None, pd.Timestamp("2018-12-31"))
    for table in (data["prices"], data["rf"], data["extra"]["parts"]):
        assert table.index.max() == pd.Timestamp("2018-12-31")
    assert list(data["extra"]["parts"].columns) == ["VAL^AA", "MOM^AA"]
    assert (data["rf"] == 0).all()


def _numbers(out: dict) -> dict:
    return {k: v for k, v in out.items() if k != "registry_row"}


def test_values_outside_the_window_change_nothing(world):
    def edit(frame):
        frame.loc[AFTER, :] = 9.9
        frame.loc[BEFORE, :] = -0.7
        frame.loc["2019-03-31", "VAL^AA"] = np.nan
        frame.loc["1990-06-30", "MOM^AA"] = np.nan
        frame.loc["2012-12-31", "VAL^AA"] = 5.0
        return frame

    world("base")
    base = gate.run()
    world("changed", edit)
    assert _numbers(gate.run()) == _numbers(base)


def test_a_value_inside_the_window_does_change_it(world):
    def edit(frame):
        frame.loc["2018-12-31", "MOM^AA"] += 0.05
        return frame

    world("changed", edit)
    assert abs(gate.run()["sharpe"] - math.sqrt(3 * 71 / 72)) > 0.01


@pytest.mark.parametrize("edit", [
    lambda f: f.mask((f.index == "2015-06-30")[:, None] & (f.columns == "MOM^AA")[None, :]),
    lambda f: f.drop(pd.Timestamp("2015-06-30")),
    lambda f: f.drop(pd.Timestamp("2018-12-31")),
], ids=["missing value", "missing month", "series ends early"])
def test_incomplete_window_stops_before_any_row(world, edit):
    root = world("broken", edit)
    with pytest.raises(ValueError):
        gate.run()
    assert len(registry.read()) == 0
    assert not list(root.rglob("gate.json"))


def test_below_the_threshold_stops(world):
    def edit(frame):
        frame.loc[INSIDE, ["VAL^AA", "MOM^AA"]] -= 0.009  # combined mean 0.001
        return frame

    world("weak", edit)
    out = gate.run()
    assert out["sharpe"] == pytest.approx(0.001 / 0.02 * math.sqrt(71 / 72 * 12), abs=1e-12)
    assert out["sharpe"] < 0.2 and out["passed"] is False


def test_threshold_is_strict():
    assert gate.passed(0.2)
    assert not gate.passed(0.2 - 1e-12)
    assert not gate.passed(-1.0)
