import csv
import json
import os
import subprocess
import sys
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest
from bench import registry

from quantdesk.validation import combo_key

NL = str(Path(__file__).resolve().parents[2])
PERIOD = ("2000-01-03", "2017-12-29")


def info(**changes):
    base = {"team": "3B", "candidate": "cand", "hypothesis_id": "H1", "purpose": "dev",
            "params": {"b": 2, "a": 1}, "note": ""}
    return SimpleNamespace(**{**base, **changes})


def lines():
    return registry.registry_path().read_text().split("\n")


def test_paths_follow_the_environment(nl_root, monkeypatch):
    assert registry.registry_path() == nl_root.resolve() / "docs/research/next-level/registry.csv"
    monkeypatch.delenv("QUANTDESK_NL_ROOT")
    assert registry.root() == Path(__file__).resolve().parents[4]


def test_header_is_the_existing_one_and_rows_are_one_line():
    registry.record_run(info(note='a "quoted", note'), "ds", PERIOD, 0.5, "two\nlines")
    text = lines()
    assert text[0] == ("timestamp,team,candidate,hypothesis_id,params,dataset,period,purpose,"
                       "result_sharpe,note")
    assert len(text) == 3 and text[2] == ""
    row = next(csv.reader([text[1]]))
    assert row[4] == '{"a": 1, "b": 2}' == combo_key({"b": 2, "a": 1})
    assert row[6] == "2000-01-03:2017-12-29" and row[8] == "0.500000"
    assert row[9] == 'a "quoted", note; two lines'
    assert row[0].endswith("Z")


def test_numpy_params_and_failed_runs():
    registry.record_run(info(params={"n": np.int64(3), "x": np.float64(0.5)}), "ds", PERIOD,
                        float("nan"), "crashed")
    frame = registry.read()
    assert json.loads(frame["params"][0]) == {"n": 3, "x": 0.5}
    assert np.isnan(frame["result_sharpe"][0])
    assert registry.count_trials() == 1 and registry.trial_sharpes() == []


@pytest.mark.parametrize("change, dataset", [
    ({"purpose": "test"}, "ds"), ({"candidate": ""}, "ds"), ({"team": " "}, "ds"),
    ({}, "synthetic"), ({}, ""),
])
def test_bad_rows_are_refused_and_nothing_is_written(change, dataset):
    with pytest.raises(registry.RegistryError):
        registry.record_many([(info(), "ds", PERIOD, 1.0), (info(**change), dataset, PERIOD, 1.0)])
    assert not registry.registry_path().exists()


def test_a_wrong_header_or_a_broken_line_stops_the_writer():
    path = registry.registry_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("timestamp,team\n")
    with pytest.raises(registry.RegistryError, match="header"):
        registry.record_run(info(), "ds", PERIOD, 1.0)
    path.write_text(",".join(registry.HEADER) + "\nbroken,line\n")
    with pytest.raises(registry.RegistryError, match="line 2"):
        registry.record_run(info(), "ds", PERIOD, 1.0)


def test_missing_final_newline_does_not_glue_rows():
    registry.record_run(info(), "ds", PERIOD, 1.0)
    path = registry.registry_path()
    path.write_text(path.read_text().rstrip("\n"))
    registry.record_run(info(params={"a": 2}), "ds", PERIOD, 2.0)
    assert len(registry.read()) == 2


def test_counting_and_invalid_marking():
    registry.record_many([
        (info(params={"a": 1}), "ds", PERIOD, 1.0),
        (info(params={"a": 2}), "ds", PERIOD, 2.0),
        (info(params={"a": 1}), "ds", PERIOD, 1.5),                  # the same look again
        (info(params={"a": 1}, purpose="robustness"), "ds2", PERIOD, 0.1),
        (info(candidate="other"), "ds", PERIOD, 3.0),
    ])
    assert registry.count_trials() == 4 and registry.count_trials("cand") == 3
    assert sorted(registry.trial_sharpes("cand")) == [0.1, 1.5, 2.0]
    before = registry.registry_path().read_text()

    assert registry.mark_invalid({"candidate": "cand", "params": {"a": 1}, "dataset": "ds"},
                                 "look-ahead bug") == 2
    after = registry.registry_path().read_text()
    assert after.startswith(before)  # nothing edited
    frame = registry.read()
    assert frame["invalid"].tolist() == [True, False, True, False, False, False]
    marker = frame.iloc[-1]
    assert marker["purpose"] == "invalid" and marker["note"] == "look-ahead bug"
    assert json.loads(marker["params"]) == {"invalidates": [1, 3]}
    assert registry.count_trials("cand") == 3  # invalid ones still count
    assert sorted(registry.trial_sharpes("cand")) == [0.1, 2.0]
    with pytest.raises(registry.RegistryError, match="no valid row"):
        registry.mark_invalid({"params": {"a": 1}, "dataset": "ds"}, "again")
    with pytest.raises(registry.RegistryError, match="reason"):
        registry.mark_invalid({"candidate": "cand"}, " ")
    with pytest.raises(registry.RegistryError, match="selector"):
        registry.mark_invalid({}, "all")


def test_four_processes_lose_and_break_nothing():
    code = """
import sys
sys.path.insert(0, sys.argv[1])
from types import SimpleNamespace
from bench import registry
for i in range(200):
    info = SimpleNamespace(team="t", candidate="c" + sys.argv[2], hypothesis_id="h",
                           purpose="dev", params={"i": i}, note="n, " * 40)
    registry.record_run(info, "ds", ("2000-01-01", "2001-01-01"), i / 100)
"""
    procs = [subprocess.Popen([sys.executable, "-c", code, NL, str(k)], env=os.environ.copy())
             for k in range(4)]
    assert [p.wait(timeout=50) for p in procs] == [0, 0, 0, 0]
    frame = registry.read()  # raises on a broken line or header
    assert len(frame) == 800 and registry.count_trials() == 800
    for k in range(4):
        mine = frame[frame["candidate"] == f"c{k}"]
        assert [json.loads(x)["i"] for x in mine["params"]] == list(range(200))
