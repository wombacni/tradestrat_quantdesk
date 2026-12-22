"""The mechanics of ``run_dev.py`` and ``run_locked.py`` on made-up data only, under a
throw-away project root: every read and registry row lands there."""

import json
import shutil
from pathlib import Path

import evaluate
import numpy as np
import nyse_calendar as cal
import pandas as pd
import pytest
import replication
import run_dev
import run_locked
import stockpanel
from conftest import ROOT, toy_data

CELLS = [f"cell_{s}_n{n}" for s in ("raw", "raw_plus_residual") for n in (30, 50, 100)]


def fake_fetch(start, end, **kwargs):
    days = cal.planned_sessions("2000-01-03", end)
    data = toy_data(days, n_stocks=25, seed=11, prefix="T")
    data["extra"]["dollar_volume"]["T00"] = 1.9e7  # the two series disagree about one name
    return data


def fake_factors(days, names):
    rng = np.random.default_rng(1)
    days = days[days <= "2026-10-30"]
    return pd.DataFrame(rng.normal(0, 0.005, (len(days), len(names))), index=days,
                        columns=list(names))


def fake_tables(name, end=None):
    first, last = {"big_winners_outside_us": ("1990-11-30", "2026-10-31"),
                   "big_winners_us_before_2005": ("1927-01-31", "2004-12-31")}[name]
    index = pd.date_range(first, last, freq="ME", name="date")
    out = {}
    for k, part in enumerate(replication.SETS[name]):
        rng = np.random.default_rng(k)
        returns, firms, size = (
            pd.DataFrame(rng.uniform(lo, hi, (len(index), 5)), index=index,
                         columns=list(replication.ME5_CELLS))
            for lo, hi in ((-0.04, 0.05), (10, 90), (100, 900)))
        out[part] = (returns, firms, size)
    return out


@pytest.fixture
def frozen(nl_root, monkeypatch):
    """The real pre-registration, copied into the temporary root; made-up data behind it."""
    from bench import prereg

    real = ROOT / "docs" / "research" / "next-level" / "prereg"
    for name in ("mom_div.md", "frozen.csv"):
        shutil.copy(real / name, nl_root / "docs" / "research" / "next-level" / "prereg" / name)
    assert nl_root.resolve() in Path(prereg.locked_reads_path()).parents
    assert str(evaluate.results_root()).startswith(str(nl_root.parent))
    monkeypatch.setattr(stockpanel, "fetch", fake_fetch)
    monkeypatch.setattr(stockpanel, "fetch_uncorrected", fake_fetch)
    monkeypatch.setattr(evaluate, "french_factors", fake_factors)
    monkeypatch.setattr(evaluate, "N_BOOT", 100)
    monkeypatch.setattr(replication, "load_tables", fake_tables)
    return prereg.require_frozen("mom_div")[0]


def registry_rows():
    from bench import registry

    return registry.read()


def test_development_run_saves_the_paths_and_recomputes_without_new_rows(frozen):
    run_dev.main([])
    folder = evaluate.results_root() / "dev"
    assert evaluate.results_root().parts[-2:] == ("nl_results", "mom_div")
    numbers = json.loads((folder / "stats.json").read_text())
    for prefix in ("", "adjvol_"):
        for name in (*CELLS, "grid_average"):
            daily = pd.read_parquet(folder / "daily" / f"{prefix}{name}.parquet")
            held = pd.read_parquet(folder / "held" / f"{prefix}{name}.parquet")
            assert {"net", "excess", "turnover", "cost"} <= set(daily.columns)
            assert held.index.equals(daily.index)
            assert daily.index[0] == pd.Timestamp("2005-01-03")
            assert daily.index[-1] == pd.Timestamp("2021-12-31")
            assert ("T00" in held.columns) == (prefix == "")  # only the traded series lets it in
    assert set(numbers["variants"]) == {"delisting0", "uncorrected", "validonly"}
    assert numbers["adjusted"]["variants"] == {}
    residual = [c for c in CELLS if "residual" in c]
    other = {f"validonly_{n}" for n in (*residual, "grid_average")}
    assert {n for n in numbers["paths"] if n.startswith("validonly_")} == other
    both = {*CELLS, "grid_average", "benchmark_ew"}
    assert set(numbers["paths"]) >= both | {f"adjvol_{n}" for n in both} | {"five_name", "spy"}
    assert numbers["deciding"] == "traded"
    assert numbers["eligible_by_year"]["2006"]["traded"] == 25
    assert numbers["eligible_by_year"]["2006"]["adjusted"] == 24
    assert numbers["eligible_by_year"]["2006"]["only_traded"] == 1
    for block in (numbers, numbers["adjusted"]):
        assert set(block["subperiods"]) == {"2005-2009", "2010-2021", "2019-2021"}
        assert block["alpha"]["grid_average"]["lower_t"] <= block["alpha"]["grid_average"][
            "spy"]["t_alpha"]
        assert set(block["deflated_sharpe"]) >= {"grid_only", "own_registry"}
    assert set(numbers["whole_shares"]) == {"all_cells", "n30", "adjvol_all_cells",
                                            "adjvol_n30"}
    bar = numbers["tier"]
    for version in ("traded", "adjusted"):
        inputs = bar[version]["inputs"]
        assert inputs["whole_share_sharpe"] is not None
        assert inputs["alpha_t_benchmark"] is not None and inputs["dsr"] is not None
        assert inputs["sharpe"] == pytest.approx(
            numbers["paths"][("" if version == "traded" else "adjvol_") + "grid_average"][
                "sharpe"])
        assert bar[version]["check"]["tier"] in "ABC"
        assert 0 <= bar[version]["confirmatory_p"]["p"] <= 1
    assert set(bar["passed_in_both"]) == {str(n) for n in range(1, 10)}
    assert bar["passed_in_both"]["5"] is None             # no locked read yet
    rows = registry_rows()
    assert set(rows["purpose"]) == {"dev", "robustness"}
    assert (rows["purpose"] == "dev").sum() == 2 * (6 + 2)        # grids and share books
    assert (rows["purpose"] == "robustness").sum() == 2 + 1 + 6 + 6 + 3
    assert rows["params"].str.contains('"volume": "traded"').sum() == 6 + 1 + 6 + 6 + 3 + 2
    assert rows["params"].str.contains('"residual_rank": "all_eligible"').sum() == 12 + 12 + 4
    assert rows["params"].str.contains('"residual_rank": "valid_only"').sum() == 3
    saved = json.loads((folder / "meta.json").read_text())
    assert saved["prereg_sha256"] == frozen.sha256
    run_dev.main(["--stats-only"])
    again = json.loads((folder / "stats.json").read_text())
    assert len(registry_rows()) == len(rows)
    assert again["paths"] == numbers["paths"]
    assert again["tier"]["traded"]["inputs"] == bar["traded"]["inputs"]

    # the held weights for multi_premium are the saved runs, without a registry row
    from bench import engine, guard
    from tests_mom_div import held

    out = held.held_weights(guard.dev_panel("mom_div", fake_fetch))
    for signal in ("raw", "raw_plus_residual"):
        for n in (30, 50, 100):
            key, name = engine.combo_key({"signal": signal, "n": n}), f"cell_{signal}_n{n}"
            daily = pd.read_parquet(folder / "daily" / f"{name}.parquet")
            np.testing.assert_allclose(out["net"][key], daily["net"], rtol=0, atol=1e-9)
            weights = pd.read_parquet(folder / "held" / f"{name}.parquet")
            np.testing.assert_allclose(out["cells"][key][weights.columns], weights, atol=1e-6)
    average = pd.read_parquet(folder / "daily" / "grid_average.parquet")
    np.testing.assert_allclose(out["net"]["average"], average["net"], rtol=0, atol=1e-9)
    assert len(registry_rows()) == len(rows)


def test_reads_happen_once_and_never_by_the_developer(frozen, monkeypatch):
    monkeypatch.setattr(run_locked, "check_inputs", lambda pre: None)
    with pytest.raises(SystemExit, match="developed this rule"):
        run_locked.main(["--reader", "team T3", "--hash", frozen.sha256])
    run_locked.main(["--reader", "T9", "--hash", frozen.sha256])
    root = evaluate.results_root()
    locked = pd.read_parquet(root / "locked" / "daily" / "grid_average.parquet")
    assert locked.index[0] == pd.Timestamp("2022-01-03")
    assert locked.index[-1] == pd.Timestamp("2026-12-11")
    numbers = json.loads((root / "locked" / "stats.json").read_text())
    assert "residual_against_raw" in numbers and "five_name" in numbers
    assert "residual_against_raw" in numbers["adjusted"] and "tier" not in numbers
    assert set(numbers["whole_shares"]) == {"all_cells", "n30", "adjvol_all_cells",
                                            "adjvol_n30"}
    for name in ("adjvol_grid_average", "adjvol_benchmark_ew", "benchmark_ew",
                 "delisting0_grid_average"):
        assert (root / "locked" / "daily" / f"{name}.parquet").exists()
    assert not list((root / "locked" / "daily").glob("validonly_*"))  # development only
    assert json.loads((root / "locked" / "eligibility.json").read_text())["2023"]["adjusted"] == 24
    for name, first, months in (("big_winners_outside_us", "2010-01-29", 202),
                                ("big_winners_us_before_2005", "1927-02-28", 935)):
        one = json.loads((root / "replication" / name / "stats.json").read_text())
        assert one["evaluated"]["first"] == first
        assert one["evaluated"]["n_months"] == months
    outside = json.loads((root / "replication" / "big_winners_outside_us" / "stats.json")
                         .read_text())
    assert outside["shown_only"]["last"] == "2009-12-31"
    rows = registry_rows()
    assert set(rows["purpose"]) == {"locked", "replication"}
    assert (rows["team"] == "T9").all()
    with pytest.raises(RuntimeError, match="already read"):
        run_locked.main(["--reader", "T9", "--hash", frozen.sha256])


def test_the_check_before_the_read_reads_no_result(frozen, monkeypatch):
    import loaders_factors
    import loaders_xasset

    days = cal.planned_sessions("2000-01-03", "2026-12-11")
    monkeypatch.setattr(stockpanel, "calendar", lambda end, root=None: days)
    monkeypatch.setattr(loaders_xasset, "load_etf_panel",
                        lambda *a, **k: pd.DataFrame(1.0, index=days,
                                                     columns=list(stockpanel.FACTOR_ETFS)))
    monkeypatch.setattr(stockpanel.store, "read_rates",
                        lambda root=None: pd.Series(1.0, index=days))
    monkeypatch.setattr(loaders_factors, "french_us_factors",
                        lambda *a: pd.DataFrame(columns=list(frozen.factors)))
    tables = {f: t for name in replication.SETS
              for f, t in zip(replication.SETS[name].values(), fake_tables(name).values(),
                              strict=True)}
    monkeypatch.setattr(loaders_factors, "load_french",
                        lambda file, table: tables[file][replication.TABLES.index(table)])
    run_locked.check_inputs(frozen)
    assert len(registry_rows()) == 0
