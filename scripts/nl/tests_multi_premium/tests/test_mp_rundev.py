"""run_dev.py from end to end on made-up data: the adapters, the guard's panel, the probe, every
registered run, the saved files and the statistics computed from them alone."""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench import engine, guard, probes, registry

from tests_multi_premium import CANDIDATE, adapters, inputs, report, rule, run_dev
from tests_multi_premium.tests import world

PREREG = Path(__file__).resolve().parents[4] / "docs" / "research" / "next-level" / "prereg"
READ_PARQUET = pd.read_parquet   # kept before the autouse fixture closes it


def toy_factors(days) -> pd.DataFrame:
    rng = np.random.default_rng(11)
    return pd.DataFrame(rng.normal(0, 0.005, (len(days), 7)), days, list(run_dev.FACTOR_NAMES))


class Probe:
    """Stands for the bench's probe, which takes minutes on the book's many frames; the book's
    signal is probed for look-ahead in test_mp_timing."""

    def __init__(self, ok=True):
        self.ok, self.cells = ok, []

    def __call__(self, signal, panel, params, **_):
        assert signal is rule.signal
        self.cells.append(params)
        return self

    def message(self):
        return "stand-in"


def toy_panel():
    sleeves = adapters.Sleeves(world.loaders())
    return guard.dev_panel(CANDIDATE, inputs.fetch_of(sleeves.adapters(), sleeves.rf))


@pytest.fixture
def sleeve_preregs(nl_root):
    for name in ("rb_core", "xa_trend", "mom_div", "crypto_trend", "tsy_eom",
                 "muni_cef_january"):
        shutil.copy(PREREG / f"{name}.md", nl_root / "docs" / "research" / "next-level" / "prereg")


def test_the_whole_development_run(tmp_path, monkeypatch, sleeve_preregs):
    monkeypatch.setattr(pd, "read_parquet", READ_PARQUET)   # reads only the run's own files
    monkeypatch.setattr(report, "N_BOOT", 100)
    probe = Probe()
    monkeypatch.setattr(probes, "lookahead", probe)
    panel = toy_panel()
    folder = tmp_path / "dev"
    meta = run_dev.execute(panel, folder, factors=lambda: toy_factors(panel.prices.index),
                           say=lambda _: None)

    assert all(p["ok"] for p in meta["probe"]) and len(meta["probe"]) == 4
    assert len(probe.cells) == 4
    assert meta["eval_start"] == "2009-01-02" and meta["eval_end"] == "2018-12-31"
    runs = report.runs_in(folder)
    assert {"grid", "sixty_forty", "spy", "k1_alone", "k4_share_cost", "without_rb_core",
            "without_xa_trend", "without_mom_div", "without_crypto_trend", "without_tsy_eom",
            "without_muni_cef_january", "without_gold", "passed_only", "passed_only_core",
            "shares_whole", "shares_whole_n30", "shares_fractional"} <= set(runs)
    grid = report.read_daily(folder, "grid")
    cells = [k for k in grid if k != report.AVERAGE]
    assert len(cells) == 4
    np.testing.assert_allclose(grid["average"]["net"], sum(grid[k]["net"] for k in cells) / 4)
    # nothing passed: T-bills alone, and beside it K1 as core
    nothing = report.read_daily(folder, "passed_only")["average"]
    np.testing.assert_allclose(nothing["excess"], 0.0, atol=1e-15)
    assert report.read_daily(folder, "passed_only_core")["average"]["excess"].abs().max() > 0
    # without gold no cell holds gold
    held = READ_PARQUET(folder / "held_without_gold.parquet")
    assert "GLD" not in held.columns
    assert "GLD" in READ_PARQUET(folder / "held_grid.parquet").columns
    units = READ_PARQUET(folder / "units_shares_whole.parquet").set_index("date")
    etf = units.drop(columns=inputs.CRYPTO, errors="ignore")
    assert (etf == etf.round()).to_numpy().all()
    orders = meta["orders_per_month"]
    assert 0 < orders["whole"] <= orders["fractional"] and orders["whole_n30"] > 0

    # one registry line per cell and run; the hypothesis itself only for the grid
    rows = registry.read()
    mine = rows[rows["candidate"] == CANDIDATE]
    assert set(mine.loc[mine["hypothesis_id"] == "H1", "purpose"]) == {"dev"}
    assert (mine["hypothesis_id"] == "H1").sum() == 4
    assert set(mine.loc[mine["hypothesis_id"] == "extra", "purpose"]) == {"robustness"}
    extras = mine[mine["hypothesis_id"] == "extra"]
    # one line per cell of the nine other rosters and the K4 cost, one per single path
    assert len(extras) == 4 * 10 + 6
    n_rows = len(mine)

    def no_data(*args, **kwargs):
        raise AssertionError("the statistics must not run the engine")

    monkeypatch.setattr(engine, "simulate_cells", no_data)
    monkeypatch.setattr(guard, "dev_panel", no_data)
    out = report.stats_of(folder)
    assert len(registry.read()) == len(rows) and len(mine) == n_rows
    book = out["paths"]["grid"]["average"]
    assert {"sharpe", "sharpe_2x", "cagr", "volatility", "drawdown", "turnover", "year_table",
            "subperiods", "best_10_days", "exposure_mean", "exposure_max", "debit_days",
            "min_detectable"} <= set(book)
    assert out["paths"]["passed_only"]["average"]["sharpe"] is None
    assert set(out["against"]) == {"sixty_forty", "SPY", "k1_alone"}
    assert "mix_gain" in out["against"]["SPY"] and "mix_gain" not in out["against"]["k1_alone"]
    assert out["deflated_sharpe"]["own"]["n_trials"] > 4
    assert out["deflated_sharpe"]["grid_only"]["n_trials"] == 4
    # from the files, against a direct computation on the panel
    days = panel.prices.index[panel.prices.index >= "2009-01-02"]
    spy = (panel.prices["SPY"].pct_change() - panel.rf).loc[days]
    assert out["against"]["SPY"]["difference"]["sharpe_b"] == pytest.approx(
        spy.mean() / spy.std() * np.sqrt(252), abs=1e-12)
    assert out["against"]["SPY"]["correlation"] == pytest.approx(
        grid["average"]["excess"].corr(spy), abs=1e-12)
    common = panel.extra["net"].loc[days].dropna().sub(panel.rf, axis=0).dropna()
    assert out["sleeves"]["correlations"]["matrix"]["rb_core"]["xa_trend"] == pytest.approx(
        common["rb_core"].corr(common["xa_trend"]), abs=1e-12)
    # the mix is judged from the day on which its weights are the rule's
    assert out["against"]["SPY"]["mix_from"] > "2009-12-31"
    assert out["against"]["SPY"]["mix_gain"]["n_obs"] < len(days)
    assert out["pbo"] == "not applicable (4 cells)" and 0 <= out["plateau_share"] <= 1
    matrix = out["sleeves"]["correlations"]
    assert matrix["sleeves"] == 6 and 1 <= matrix["effective_number_of_bets"] <= 6
    assert matrix["first"] == "2015-01-02"  # crypto is the youngest
    share = out["sleeves"]["shares"]
    assert sum(v["risk_contribution"] for v in share.values()) == pytest.approx(1.0)
    assert share["rb_core"]["average_share"] + share["xa_trend"]["average_share"] \
        + share["mom_div"]["average_share"] + share["crypto_trend"]["average_share"] \
        == pytest.approx(1.0, abs=2e-3)
    assert share["tsy_eom"]["average_share"] is None
    assert share["tsy_eom"]["overlay_multiple"] == 0.5
    assert out["paths"]["k1_alone"]["average"]["turnover"] is None
    own = panel.extra["net_2x"].loc[days, "rb_core"]
    np.testing.assert_allclose(report.read_daily(folder, "k1_alone")["average"]["net_2x"], own)
    assert set(out["factor_regression"]["betas"]) == set(run_dev.FACTOR_NAMES)
    assert out["confirmatory"]["against"] == "SPY"
    assert len(out["cap"]) == 4
    assert json.loads((folder / "stats.json").read_text())["falsifier_1_this_period"]


def test_a_failed_probe_stops_before_anything_is_run(tmp_path, monkeypatch, sleeve_preregs):
    monkeypatch.setattr(probes, "lookahead", Probe(ok=False))
    panel = toy_panel()
    with pytest.raises(SystemExit, match="look-ahead probe failed"):
        run_dev.execute(panel, tmp_path / "dev",
                        factors=lambda: toy_factors(panel.prices.index), say=lambda _: None)
    assert not list((tmp_path / "dev").iterdir()) and not len(registry.read())
