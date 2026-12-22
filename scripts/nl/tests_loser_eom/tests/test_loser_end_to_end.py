"""``run_dev.py``, ``run_mechanics.py`` and ``run_locked.py`` on made-up data only, under a
throw-away project root: every read and registry row lands there. The pre-registration is the
real, frozen one."""

import json
import shutil

import loser_data
import loser_eval
import numpy as np
import pandas as pd
import pytest
import run_dev
import run_locked
import run_mechanics
import stockpanel
from loser_toy import ROOT, sessions


def fake_fetch(start, end, *, corrected=True):
    days = sessions("2000-01-03", str(pd.Timestamp(end).date()))
    rng = np.random.default_rng(5)
    # one long path, so that the same days have the same prices whatever the end
    every = sessions("2000-01-03", "2026-12-11")
    returns = rng.normal(0.0003, 0.012, (len(every), 26))
    close = pd.DataFrame(100 * np.cumprod(1 + returns, axis=0), index=every,
                         columns=[f"T{k:02d}" for k in range(25)] + ["SPY"]).loc[days]
    stocks = close.drop(columns="SPY")
    return {"prices": close, "rf": pd.Series(0.00005, index=days, name="rf"),
            "extra": {"member": stocks.notna(), "close_raw": stocks.copy(),
                      "dollar_volume": pd.DataFrame(5e7, index=days, columns=stocks.columns),
                      "dollar_volume_traded": pd.DataFrame(5e7, index=days,
                                                           columns=stocks.columns)}}


def fake_spy(field, tickers, start=None, end=None):
    return fake_fetch(None, end)["prices"][["SPY"]]


def fake_factors(days, names):
    rng = np.random.default_rng(1)
    days = days[days <= "2026-10-30"]
    return pd.DataFrame(rng.normal(0, 0.005, (len(days), len(names))), index=days,
                        columns=list(names))


def fake_jkp(end=None, conf=None):
    days = sessions("1999-12-01", "2025-12-31")
    rng = np.random.default_rng(2)
    countries = run_locked.replication.CONF["emerging_and_canada"]["countries"]
    return pd.concat([pd.DataFrame({"location": c, "ret": rng.normal(0, 0.006, len(days)),
                                    "n_stocks": 300}, index=days) for c in countries])


def fake_market(end=None, conf=None):
    """Every country has 300 stocks except ``bra``, which only the market count lets in."""
    table = fake_jkp()
    return table[["location"]].assign(n_stocks=300)


def fake_jkp_thin_brazil(end=None, conf=None):
    table = fake_jkp()
    table.loc[table["location"] == "bra", "n_stocks"] = 50
    return table


def fake_french(end=None, conf=None):
    days = pd.bdate_range("1963-07-01", "1979-12-31")
    rng = np.random.default_rng(3)
    return (pd.Series(rng.normal(0, 0.011, len(days)), index=days),
            pd.Series(rng.normal(0, 0.008, len(days)), index=days))


@pytest.fixture
def frozen(nl_root, monkeypatch):
    from bench import prereg

    real = ROOT / "docs" / "research" / "next-level" / "prereg"
    for name in ("loser_eom.md", "frozen.csv"):
        shutil.copy(real / name, nl_root / "docs" / "research" / "next-level" / "prereg" / name)
    assert nl_root.resolve() in prereg.locked_reads_path().resolve().parents
    assert str(loser_eval.results_root()).startswith(str(nl_root.parent))
    monkeypatch.setattr(stockpanel, "fetch", fake_fetch)
    monkeypatch.setattr(loser_data.loaders_xasset, "load_etf_panel", fake_spy)
    monkeypatch.setattr(loser_eval, "french_factors", fake_factors)
    monkeypatch.setattr(loser_eval, "N_BOOT", 100)
    monkeypatch.setattr(run_locked.replication, "load_jkp_factor", fake_jkp_thin_brazil)
    monkeypatch.setattr(run_locked.replication, "load_jkp_market", fake_market)
    monkeypatch.setattr(run_locked.replication, "load_french_sides", fake_french)
    monkeypatch.setattr(run_dev, "probe_first", lambda: None)  # probed in its own test
    return prereg.require_frozen("loser_eom")[0]


def registry_rows():
    from bench import registry

    return registry.read()


def test_development_run_saves_and_registers(frozen):
    run_dev.main([])
    folder = loser_eval.results_root() / "dev"
    numbers = json.loads((folder / "stats.json").read_text())
    daily = pd.read_parquet(folder / "daily" / "grid_average.parquet")
    assert daily.index[0] == pd.Timestamp("2005-01-03")
    assert daily.index[-1] == pd.Timestamp("2018-12-31")
    assert set(numbers["deciding"]["subperiods"]) == {"2005-2009", "2010-2014", "2015-2018"}
    assert set(numbers["deciding"]["deflated_sharpe"]) >= {"grid_only", "own_registry"}
    assert set(numbers["falsifier3"]["deciding"]["windows"]) == {"w9_4", "w8_3"}
    assert set(numbers["whole_shares"]) == {"all_cells", "adjvol_all_cells"}
    assert numbers["deciding"]["alpha_t_needed"] == 3.0
    for label in ("deciding", "adjusted_volume"):
        parts = numbers[label]["decomposition_ann"]
        legs = parts.pop("legs")
        excess = parts.pop("excess")
        assert sum(parts.values()) == pytest.approx(excess, abs=1e-12)
        net = excess - parts["tbill"]
        assert legs["spy"] + legs["losers"] + parts["cash_income"] + parts["financing"] \
            == pytest.approx(net, abs=1e-12)
        one = numbers["tier"][label]
        assert one["inputs"]["whole_share_sharpe"] is not None
        assert one["inputs"]["alpha_t_factors"] is not None
        assert one["confirmatory_p"]["against"] == "SPY"
        assert one["confirmatory_p"]["t"] == pytest.approx(one["inputs"]["alpha_t_benchmark"])
        assert one["check"]["criteria"]["5"]["passed"] is None  # nothing locked was read
    rows = registry_rows()
    assert set(rows["purpose"]) == {"dev", "robustness"}
    assert (rows["purpose"] == "dev").sum() == 8 + 1              # cells and whole shares
    assert (rows["purpose"] == "robustness").sum() == 3 * 8 + 1
    assert set(rows["period"]) == {"2005-01-03:2018-12-31"}
    run_dev.main(["--stats-only"])
    assert len(registry_rows()) == len(rows)
    again = json.loads((folder / "stats.json").read_text())
    for label in ("deciding", "adjusted_volume"):
        first, second = numbers["tier"][label]["inputs"], again["tier"][label]["inputs"]
        for key in ("sharpe", "dsr", "pbo", "alpha_t_benchmark", "alpha_t_factors",
                    "whole_share_sharpe"):
            assert first[key] == pytest.approx(second[key]), key


def test_mechanical_checks_write_no_row(frozen):
    run_mechanics.main()
    out = json.loads((loser_eval.results_root() / "mechanics.json").read_text())
    assert out["traded_w9_4"]["months"] == 168
    assert not out["against_mom_filters_traded"]["months_that_differ"]
    assert out["turnover_of_targets"]["cell_decile_equal_w9_4"]["turnover_per_year"] \
        == pytest.approx(48, rel=0.01)
    assert len(registry_rows()) == 0


def test_check_only_reads_nothing_and_the_read_happens_once(frozen, monkeypatch):
    from bench import guard, prereg

    monkeypatch.setattr(run_locked.replication, "check", lambda: {"stub": True})
    run_locked.main(["--check-only"])
    assert not prereg.locked_reads("loser_eom") and len(registry_rows()) == 0
    run_locked.main(["--reader", "T9"])
    root = loser_eval.results_root()
    daily = pd.read_parquet(root / "locked" / "daily" / "grid_average.parquet")
    assert daily.index[0] == pd.Timestamp("2019-01-02")
    assert daily.index[-1] == pd.Timestamp("2026-12-11")
    assert (root / "locked" / "stats.json").exists()
    run_locked.main(["--stats-only"])
    again = json.loads((root / "locked" / "stats.json").read_text())
    assert "falsifier2" not in again and len(prereg.locked_reads("loser_eom")) == 3
    for name in ("emerging_and_canada", "us_before_1980"):
        one = json.loads((root / "replication" / name / "stats.json").read_text())
        assert {"daily", "monthly", "passes_t_1_5"} <= set(one)
    emerging = root / "replication" / "emerging_and_canada"
    one = json.loads((emerging / "stats.json").read_text())
    information = one["information_market_count"]
    assert information["label"].startswith("information") and "passes_t_1_5" not in information
    assert information["markets_per_month"]["min"] == 15
    assert one["markets_per_month"]["max"] == 14  # bra is thin by the factor count
    assert (emerging / "daily_information.parquet").exists()
    rows = registry_rows()
    other = rows[rows["hypothesis_id"] == "loser_eom_emerging_and_canada_market_count"]
    assert len(other) == 1 and "no evidence" in other["note"].iloc[0]
    assert set(rows["purpose"]) == {"locked", "replication"}
    assert len(prereg.locked_reads("loser_eom")) == 3
    with pytest.raises(guard.GuardError):
        run_locked.main(["--reader", "T9", "--only", "locked"])
