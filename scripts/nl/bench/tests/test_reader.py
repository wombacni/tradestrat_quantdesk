"""The dress rehearsal catches what only the locked rules forbid, before the read is spent."""
import json
from dataclasses import replace

import pandas as pd
import pytest
from bench import engine, guard, prereg, reader, registry, rehearse
from conftest import git


def book(panel, params, purpose=None):
    """Equal weights, monthly; one registry row."""
    p = panel.prices
    days = p.groupby(p.index.to_period("M")).tail(1).index
    w = pd.DataFrame(1 / p.shape[1], index=days, columns=p.columns)
    info = engine.RunInfo("4C", "demo", "H1", purpose or panel.kind, params)
    return engine.run_weights(panel, w, engine.Costs(bps=2.0), cash="tbill", info=info)


def good(panel):
    r = book(panel, {"lookback": 63, "top": 1})
    book(panel, {"book": "SPY", "grid": dict(panel.grid)})
    return {"days": len(r.daily)}


def no_cell(panel):
    """The fault of trend_factor and reversal_open_funds: a comparison row outside the grid."""
    good(panel)
    book(panel, {"book": "SPY"})


def test_a_correct_run_passes_and_leaves_no_trace(make_prereg, nl_root):
    make_prereg()
    rows = rehearse.rehearse("demo", good)
    assert list(rows["purpose"]) == ["locked", "locked"]
    assert rows["period"].iloc[0].startswith("2018-01-01")
    assert list(rehearse.rehearse("demo", good, "early")["dataset"].unique()) == ["old_ds"]
    assert registry.read().empty and prereg.locked_reads("demo") == []


@pytest.mark.parametrize("run, says", [
    (no_cell, "cell of the frozen grid"),
    (lambda p: book(p, {"lookback": 63, "top": 1}, "dev"), "takes purpose"),
    (lambda p: book(p, {"lookback": 5, "top": 1}), "cell of the frozen grid"),
    (lambda p: None, "no registry row"), (lambda p: p.prices["SPY"], "KeyError")])
def test_what_would_stop_the_read_stops_the_rehearsal(make_prereg, run, says):
    make_prereg()
    with pytest.raises(rehearse.RehearsalFailed, match=says):
        rehearse.rehearse("demo", run)


def test_real_prices_are_refused(make_prereg):
    make_prereg()
    data = rehearse.made_up(prereg.load("demo"))
    data["prices"] = data["prices"].rename(columns={"SYN0": "SPY"})
    with pytest.raises(rehearse.RehearsalFailed, match="made-up"):
        rehearse.rehearse("demo", good, data=data)


def fetch(start, end):
    d = rehearse.made_up(prereg.load("demo"), seed=5)
    return {**d, "prices": d["prices"].add_prefix("X_")}


def test_check_reads_nothing_and_the_read_happens_once(make_prereg, git_root, capsys):
    sha = make_prereg()
    read = reader.Read(id="demo", run=good, fetch=fetch, code=["code.py"])
    args = ["--reader", "someone else", "--hash", sha]
    assert reader.main(read, [*args, "--check"]) == {}
    assert prereg.locked_reads("demo") == [] and not read.output.exists()
    out = reader.main(read, args)
    assert json.loads(read.output.read_text())["days"] == out["days"] > 500
    assert len(prereg.locked_reads("demo")) == 1 and len(registry.read()) == 2
    with pytest.raises(SystemExit, match="already read"):
        reader.main(read, args)


def test_a_fault_leaves_the_read_unspent(make_prereg, git_root):
    sha = make_prereg()
    read = reader.Read(id="demo", run=no_cell, fetch=fetch, code=["code.py"])
    with pytest.raises(SystemExit, match="cell of the frozen grid"):
        reader.main(read, ["--reader", "someone else", "--hash", sha])
    (git_root / "code.py").write_text("x = 2\n")
    ok = replace(read, run=good)
    with pytest.raises(SystemExit, match="uncommitted code"):
        reader.main(ok, ["--reader", "someone else", "--hash", sha])
    git(git_root, "commit", "-qam", "code")
    with pytest.raises(SystemExit, match="not the frozen"):
        reader.main(ok, ["--reader", "someone else", "--hash", "0" * 64])
    with pytest.raises(SystemExit, match="universe too small"):
        reader.main(replace(ok, ready=lambda: ["universe too small"]),
                    ["--reader", "someone else", "--hash", sha])
    assert prereg.locked_reads("demo") == []


def test_data_that_changed_since_development_stop_the_read(make_prereg, git_root, monkeypatch):
    sha = make_prereg()
    read = reader.Read(id="demo", run=good, fetch=fetch, code=["code.py"], datasets=["us_panel"])
    monkeypatch.setattr(reader, "data_versions", lambda names: {"us_panel": "us_panel@22222222"})
    reader.write_json(read.folder / "result.json",
                      {"data_versions": {"us_panel": "us_panel@11111111"}})
    with pytest.raises(SystemExit, match="development ran on us_panel@11111111"):
        reader.main(read, ["--reader", "someone else", "--hash", sha, "--check"])


def test_the_panel_of_the_rehearsal_has_the_settings_of_the_read(make_prereg):
    sha = make_prereg()
    seen = []
    rehearse.rehearse("demo", lambda p: (seen.append(p), good(p)))
    real = guard.locked_panel("demo", sha, fetch, "someone else")
    for f in ("kind", "dataset", "grid", "ppy", "execution", "candidate", "eval_start",
              "eval_end"):
        assert getattr(seen[0], f) == getattr(real, f), f
