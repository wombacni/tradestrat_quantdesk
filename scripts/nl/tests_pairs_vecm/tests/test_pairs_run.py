"""``run_dev.py`` and ``run_locked.py`` end to end on made-up data, through the real guard under
a throw-away project root: every read and registry row lands there."""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, prereg, registry
from pairs_toys import market
from tests_mom_div import nyse_calendar
from tests_pairs_vecm import ROOT, data, evaluate, run_dev, run_locked, simulate

SECTORS = {f"T{k:02d}": label for k, label in enumerate("abc" * 9)}
CELLS = [f"cell_e{e}_{x}_{s}" for e in (1.5, 2.0, 2.5) for x in ("zero", "half")
         for s in ("none", "four")]


def fake_stocks(start, end, root=None):
    return market(nyse_calendar.planned_sessions("2003-01-02", end), SECTORS)


def fake_factors(days, names):
    rng = np.random.default_rng(1)
    return pd.DataFrame(rng.normal(0, 0.005, (len(days), len(names))), index=days,
                        columns=list(names))


@pytest.fixture
def frozen(nl_root, monkeypatch):
    """The real pre-registration, copied into the temporary root; made-up data behind it."""
    real = ROOT / "docs" / "research" / "next-level" / "prereg"
    for name in ("pairs_vecm.md", "frozen.csv"):
        shutil.copy(real / name, nl_root / "docs" / "research" / "next-level" / "prereg" / name)
    assert nl_root.resolve() in Path(prereg.locked_reads_path()).parents
    assert str(evaluate.results_root()).startswith(str(nl_root.parent))
    monkeypatch.setattr(data, "fetch_stocks", fake_stocks)
    monkeypatch.setattr(data, "company_names", lambda root=None: pd.Series({"T00": "X",
                                                                            "T03": "X"}))
    monkeypatch.setattr(evaluate, "french_factors", fake_factors)
    monkeypatch.setattr(evaluate, "N_BOOT", 100)
    return prereg.require_frozen("pairs_vecm")[0]


def test_development_run_saves_the_paths_and_recomputes_without_new_rows(frozen):
    run_dev.main([])
    folder = evaluate.results_root() / "dev"
    assert evaluate.results_root().parts[-2:] == ("nl_results", "pairs_vecm")
    numbers = json.loads((folder / "stats.json").read_text())
    for name in (*CELLS, "grid_average", "distance"):
        daily = pd.read_parquet(folder / "daily" / f"{name}.parquet")
        held = pd.read_parquet(folder / "held" / f"{name}.parquet")
        trades = pd.read_parquet(folder / "trades" / f"{name}.parquet")
        assert {"net", "net_2x", "excess", "turnover", "cost", "borrow"} <= set(daily.columns)
        assert held.index.equals(daily.index) and len(trades) > 20
        assert daily.index[0] == pd.Timestamp("2005-01-03")
        assert daily.index[-1] == pd.Timestamp("2016-12-30")
    assert numbers["bench_against_ledger"] < 1e-9
    assert set(numbers["grid"]) == set(CELLS)
    assert numbers["paths"]["grid_average"]["highest_gross"] <= 1.0 + 0.2
    assert set(numbers["subperiods"]) == {"2005-2008", "2009-2012", "2013-2016"}
    assert set(numbers["alpha"]["grid_average"]) == {"spy", "factors"}
    assert set(numbers["deflated_sharpe"]) >= {"grid_only", "own_registry"}
    assert numbers["tier"]["check"]["tier"] in "ABC"
    assert numbers["tier"]["inputs"]["whole_share_sharpe"] is not None
    assert 0 <= numbers["tier"]["confirmatory_p"]["p"] <= 1
    assert numbers["selection"]["stays_cointegrated"]["pairs"] > 100
    assert numbers["selection"]["same_company_cohort_pairs"]["n"] >= 0
    half = numbers["counts"]["half_literal"]
    assert set(half) == {c for c in CELLS if "_half_" in c}
    assert any(v["trades_not_in_other"] > 0 for v in half.values())
    assert set(numbers["counts"]["stop_blocks_open_positions_only"]) == {
        c for c in CELLS if c.endswith("four")}
    rows = registry.read()
    assert len(rows) == 12 + 1 + 1 + 1                 # cells, average, distance, whole shares
    assert set(rows["team"]) == {"T7"} and set(rows["purpose"]) == {"dev", "robustness"}
    assert (rows["purpose"] == "robustness").sum() == 1
    assert rows["hypothesis_id"].value_counts().to_dict() == {
        "pairs_vecm_grid": 12, "pairs_vecm_grid_average": 1, "distance_method": 1,
        "whole_shares": 1}
    average = rows[rows["hypothesis_id"] == "pairs_vecm_grid_average"]["result_sharpe"].iloc[0]
    assert average == pytest.approx(numbers["paths"]["grid_average"]["sharpe"], abs=1e-6)
    run_dev.main(["--stats-only"])
    again = json.loads((folder / "stats.json").read_text())
    assert len(registry.read()) == len(rows)
    assert again["paths"] == numbers["paths"]
    assert again["tier"]["inputs"] == numbers["tier"]["inputs"]

    # the held weights (C15) are the saved runs, without a registry row
    out = simulate.held_weights(guard.dev_panel("pairs_vecm", fake_stocks))
    for name in CELLS:
        e, x, s = name[len("cell_e"):].split("_")
        key = engine.combo_key({"entry": float(e), "exit": x, "stop": s})
        daily = pd.read_parquet(folder / "daily" / f"{name}.parquet")
        np.testing.assert_allclose(out["net"][key], daily["net"], rtol=0, atol=1e-9)
        weights = pd.read_parquet(folder / "held" / f"{name}.parquet")
        np.testing.assert_allclose(out["cells"][key][weights.columns], weights, atol=1e-6)
    average = pd.read_parquet(folder / "daily" / "grid_average.parquet")
    np.testing.assert_allclose(out["net"]["average"], average["net"], rtol=0, atol=1e-9)
    assert len(registry.read()) == len(rows)


# ------------------------------------------------------------------ the reader's script
def fake_long(start, end, root=None):
    return market(nyse_calendar.planned_sessions("2015-01-02", end),
                  {f"T{k:02d}": label for k, label in enumerate("abc" * 6)})


def fake_funds(start, end, root=None):
    days = nyse_calendar.planned_sessions("2004-01-02", "2009-12-31")
    return market(days, data.fund_groups())


def test_reads_happen_once_and_never_by_the_developer(frozen, monkeypatch):
    monkeypatch.setattr(data, "fetch_stocks", fake_long)
    monkeypatch.setattr(data, "fetch_funds", fake_funds)
    monkeypatch.setattr(run_locked, "check_inputs", lambda pre: {})
    with pytest.raises(SystemExit, match="developed this rule"):
        run_locked.main(["--reader", "team T7", "--hash", frozen.sha256])
    assert not prereg.locked_reads("pairs_vecm")
    run_locked.main(["--reader", "T9", "--hash", frozen.sha256])
    root = evaluate.results_root()
    locked = root / "locked"
    daily = pd.read_parquet(locked / "daily" / "grid_average.parquet")
    assert daily.index[0] == pd.Timestamp("2017-01-03")
    assert daily.index[-1] == pd.Timestamp("2026-12-11")
    numbers = json.loads((locked / "stats.json").read_text())
    assert numbers["kind"] == "locked" and "tier" not in numbers and "subperiods" not in numbers
    assert numbers["bench_against_ledger"] < 1e-9
    assert set(numbers["paths"]) == {*CELLS, "grid_average", "distance", "spy"}
    assert numbers["whole_shares"]["average"]["comparison"]["correlation"] > 0.5
    pairs = pd.read_parquet(locked / "tables" / "pairs.parquet")
    assert pairs["cohort"].min() == pd.Timestamp("2016-08-01")          # Q7
    steps = json.loads((locked / "ladder" / "stats.json").read_text())
    assert set(steps["2016-2024"]["summary"]) == set("abcdefg")
    assert set(steps["today2026_2016-2024"]["summary"]) == set("abc")
    assert set(steps["2025"]["summary"]) == set("abcdefg")
    half_year = pd.read_parquet(locked / "ladder" / "2016-2024_periods.parquet")
    month = pd.read_parquet(locked / "ladder" / "2025_periods.parquet")
    assert half_year["period"].nunique() == 102 and month["period"].nunique() == 4
    funds = json.loads((root / "replication" / "etf_pairs" / "stats.json").read_text())
    assert funds["paths"]["grid_average"]["first"] == "2006-01-03"
    assert "distance" not in funds["paths"] and "whole_shares" not in funds
    first = pd.read_parquet(root / "replication" / "etf_pairs" / "tables" / "pairs.parquet")
    assert first["cohort"].min() == pd.Timestamp("2005-08-01")          # Q7
    groups = data.fund_groups()
    assert all(groups[x] == groups[y] for x, y in zip(first["x"], first["y"], strict=True))
    rows = registry.read()
    assert set(rows["purpose"]) == {"locked", "replication"} and set(rows["team"]) == {"T9"}
    ladder_rows = rows[rows["hypothesis_id"] == "ladder"]
    assert len(ladder_rows) == 14 and set(ladder_rows["note"]) == {"ladder, report only"}
    assert (rows["purpose"] == "locked").sum() == 12 + 1 + 1 + 1 + 14
    assert (rows["purpose"] == "replication").sum() == 12 + 1
    assert [r["kind"] for r in prereg.locked_reads("pairs_vecm")] == ["locked", "replication"]
    # the statistics again from the files: no read, no row
    (locked / "stats.json").unlink()
    run_locked.main(["--stats-only"])
    assert json.loads((locked / "stats.json").read_text())["paths"] == numbers["paths"]
    assert len(registry.read()) == len(rows)
    with pytest.raises(RuntimeError, match="already read"):
        run_locked.main(["--reader", "T9", "--hash", frozen.sha256])


def test_a_failing_ladder_does_not_lose_the_main_runs(frozen, monkeypatch):
    monkeypatch.setattr(data, "fetch_stocks", fake_long)
    monkeypatch.setattr(data, "fetch_funds", fake_funds)
    monkeypatch.setattr(run_locked, "check_inputs", lambda pre: {})

    def broken(*args, **kwargs):
        raise KeyError("made to fail")

    monkeypatch.setattr(run_locked.ladder, "ladder", broken)
    with pytest.raises(RuntimeError, match="ladder"):
        run_locked.main(["--reader", "T9", "--hash", frozen.sha256])
    root = evaluate.results_root()
    assert (root / "locked" / "stats.json").exists()
    assert (root / "replication" / "etf_pairs" / "stats.json").exists()


def test_the_check_before_the_read_reads_no_price(monkeypatch, capsys):
    """On the real store: of the price files only dates and names are asked for."""
    from tests_mom_div import stockpanel

    monkeypatch.delenv("QUANTDESK_STORE")
    monkeypatch.delenv("QUANTDESK_NL_ROOT")
    if not (stockpanel.store_root() / "daily" / "SPY.parquet").exists():
        pytest.skip("no store on this machine")
    real = pd.read_parquet

    def guarded(path, *args, **kwargs):
        if any(part in str(path) for part in ("/daily/", "etf_daily", "/french/")):
            columns = kwargs.get("columns")
            assert columns is not None and set(columns) <= {"date", "ticker", "series"}, path
        return real(path, *args, **kwargs)

    monkeypatch.setattr(pd, "read_parquet", guarded)
    before = len(prereg.locked_reads("pairs_vecm"))
    run_locked.main(["--check-only"])
    assert "inputs checked" in capsys.readouterr().out
    assert len(prereg.locked_reads("pairs_vecm")) == before
