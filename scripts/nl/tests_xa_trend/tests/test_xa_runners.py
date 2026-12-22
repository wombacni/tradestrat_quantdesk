"""The three runners end to end, in temporary roots, on made-up data only.

The one-time guard functions are replaced by stand-ins: the real ``locked_panel`` and
``replication_panel`` are never called.
"""

import json
import shutil
from types import SimpleNamespace

import made_up
import numpy as np
import pandas as pd
import pytest
from bench import engine, futures, prereg, registry
from tests_xa_trend import ROOT, load, run_dev, run_locked, run_replication, stages

FROZEN = ROOT / "docs" / "research" / "next-level" / "prereg"


@pytest.fixture
def nl_root(tmp_path):
    """A temporary research folder holding the frozen pre-registration."""
    folder = tmp_path / "nl" / "docs" / "research" / "next-level" / "prereg"
    folder.mkdir(parents=True)
    for name in ("xa_trend.md", "frozen.csv"):
        shutil.copy(FROZEN / name, folder / name)
    return folder.parent


def made_up_etfs(monkeypatch, start: str, end: str):
    """Loader and T-bill file replaced: made-up prices under whatever tickers are asked for."""
    days = made_up.nyse_days(start, end)

    def panel(field, tickers, start=None, end=None):
        assert field == "adj_close"
        prices = made_up.walks(days, list(tickers), seed=5)
        return prices if end is None else prices[prices.index <= pd.Timestamp(end)]

    rates = pd.Series(2.0, index=pd.bdate_range("2005-01-03", days[-1]))

    def fred(series, as_of_available):
        assert series == "DTB3" and not as_of_available
        return pd.DataFrame({series: rates})

    monkeypatch.setattr(load.loaders_xasset, "load_etf_panel", panel)
    monkeypatch.setattr(load.loaders_xasset, "load_fred", fred)
    monkeypatch.setattr(load.store, "read_rates", lambda: rates.iloc[:-6])  # the store lags


def few_draws(monkeypatch, module, settings):
    monkeypatch.setattr(module, "load_settings", lambda: settings)


def test_development_run(monkeypatch, nl_root, tmp_path):
    made_up_etfs(monkeypatch, "2006-01-03", "2019-03-29")
    settings = made_up.dataclasses.replace(made_up.REAL, n_boot=50)
    few_draws(monkeypatch, run_dev, settings)
    summary = run_dev.main()
    folder = nl_root / "results" / "xa_trend"
    private = tmp_path / "nl_results" / "xa_trend"
    assert {p.name for p in folder.iterdir()} == {"dev_stats.json"}
    assert {p.name for p in private.iterdir()} == {
        "dev_daily.parquet", "dev_held.parquet", "dev_contributions.parquet",
        "dev_base.parquet", "dev_meta.json", "dev_monthly.csv"}
    daily = pd.read_parquet(private / "dev_daily.parquet")
    assert len(pd.read_csv(private / "dev_monthly.csv")) == 132
    assert daily["date"].min() == pd.Timestamp("2008-01-02")
    assert daily["date"].max() == pd.Timestamp("2018-12-31")
    rows = registry.read()
    assert (rows["team"] == "T2").all() and set(rows["purpose"]) == {"dev"}
    assert rows["hypothesis_id"].value_counts().to_dict() == {"extra": 16, "H1": 12}
    assert registry.own_trials("xa_trend") == 28
    assert summary["dsr"]["own"]["n_trials"] == 28
    # the bench's own development numbers and the ones of the analysis must be the same
    bench, mine = summary["bench"], summary["average"]
    assert bench["sharpe"] == pytest.approx(mine["sharpe"])
    assert bench["alpha_t_benchmark"] == pytest.approx(mine["vs_static"]["alpha"]["t_alpha"])
    assert bench["mix_gain"] == pytest.approx(mine["vs_base"]["mix_gain"]["diff"])
    assert bench["dsr"] == pytest.approx(summary["dsr"]["own"]["dsr"])
    assert bench["n_trials"] == 28 and bench["plateau_share"] == summary["plateau_share"]
    assert summary["dsr"]["grid_only"]["n_trials"] == 12
    alpha, a9 = mine["vs_base"]["alpha"], summary["confirmatory_p"]
    assert a9["t"] == pytest.approx(alpha["t_alpha"]) and a9["against"] == "SPY"
    assert a9["p"] == pytest.approx(alpha["p_alpha"] / 2 if alpha["t_alpha"] > 0
                                    else 1 - alpha["p_alpha"] / 2)
    assert summary["falsifiers"]["1_not_above_static_in_futures"] is None
    assert json.loads((folder / "dev_stats.json").read_text())["n_cells"] == 12


def stand_in_guard(seen: list, start: int):
    """``dev_panel`` / ``locked_panel`` / ``replication_panel`` that only know made-up data."""

    def build(pre, fetch, end, grid):
        data = fetch(None, pd.Timestamp(end))
        return made_up.panel(data["prices"], data["rf"], grid=grid, start=start)

    def dev_panel(prereg_id, fetch):
        seen.append(("dev", prereg_id))
        pre = prereg.load(prereg_id)
        return build(pre, fetch, pre.dev_end, None)

    def locked_panel(prereg_id, frozen_hash, fetch, reader):
        seen.append(("locked", prereg_id, frozen_hash, reader))
        pre = prereg.load(prereg_id)
        return build(pre, fetch, pre.locked_end, dict(pre.grid))

    def replication_panel(prereg_id, frozen_hash, name, fetch, reader):
        seen.append(("replication", prereg_id, frozen_hash, name, reader))
        pre = prereg.load(prereg_id)
        one = next(r for r in pre.replication if r.name == name)
        return build(pre, fetch, one.end, dict(one.grid))

    return SimpleNamespace(dev_panel=dev_panel, locked_panel=locked_panel,
                           replication_panel=replication_panel)


def costs_for_made_up_names(monkeypatch, module):
    """The pre-registered costs name the real ETFs; made-up names get 5 bp."""

    def costs(bps, **more):
        return engine.Costs(bps={**bps, "*": 5.0}, **more)

    monkeypatch.setattr(module, "engine", SimpleNamespace(Costs=costs))


def as_strict_as_on_one_time_data(monkeypatch, kind: str, grid: dict, seen: list):
    """The made-up panels are "synthetic", which the engines accept unchecked. Put every run
    through the check the engines apply to ``kind`` data too: a run they would refuse would waste
    the one read."""
    real = engine.check_run
    view = SimpleNamespace(kind=kind, candidate="xa_trend", grid=grid,
                           assert_unchanged=lambda: None)

    def check(panel, info, register, infos=None):
        real(view, info, True, infos)
        seen.extend([info] if infos is None else infos)
        return real(panel, info, register, infos)

    monkeypatch.setattr(engine, "check_run", check)
    monkeypatch.setattr(futures, "check_run", check)


def on_made_up_markets(monkeypatch, module, seen, start):
    few_draws(monkeypatch, module, made_up.settings(n_boot=50))
    monkeypatch.setattr(stages, "check_prereg", lambda settings, pre: None)
    monkeypatch.setattr(module, "guard", stand_in_guard(seen, start))


def test_locked_run_on_made_up_data(monkeypatch, nl_root, tmp_path):
    seen = []
    made_up_etfs(monkeypatch, "2022-01-03", "2026-12-21")
    on_made_up_markets(monkeypatch, run_locked, seen, 600)
    costs_for_made_up_names(monkeypatch, run_locked)
    runs = []
    grid = dict(prereg.load("xa_trend").grid)
    as_strict_as_on_one_time_data(monkeypatch, "locked", grid, runs)
    summary = run_locked.main(["--reader", "a reader", "--hash", "abc"])
    assert {r.purpose for r in runs} == {"locked"}
    assert [r.hypothesis_id for r in runs].count("extra") == 16 and len(runs) == 28
    assert seen == [("locked", "xa_trend", "abc", "a reader")]
    folder = nl_root / "results" / "xa_trend"
    assert {p.name for p in folder.iterdir()} == {"locked_stats.json"} and "dsr" not in summary
    assert (tmp_path / "nl_results" / "xa_trend" / "locked_daily.parquet").exists()
    assert json.loads((folder / "locked_stats.json").read_text())["n_cells"] == 12


def test_nothing_is_read_once_if_the_data_do_not_reach_the_end(monkeypatch, nl_root):
    seen = []
    made_up_etfs(monkeypatch, "2022-01-03", "2026-12-11")     # the period ends on 18 December
    on_made_up_markets(monkeypatch, run_locked, seen, 600)
    costs_for_made_up_names(monkeypatch, run_locked)
    with pytest.raises(ValueError, match="the period ends 2026-12-18"):
        run_locked.main(["--reader", "a reader", "--hash", "abc"])
    assert seen == []                                          # the guard was never asked


def made_up_futures(monkeypatch, tmp_path):
    names = ["SYNSP", *made_up.MARKETS]
    config = tmp_path / "config"
    config.mkdir()
    pd.DataFrame({"Instrument": names, "SpreadCost": 0.01}).to_csv(
        config / "spreadcosts.csv", index=False)
    pd.DataFrame({"Instrument": names, "Pointsize": 10.0, "PerBlock": 0.5, "Percentage": 0.0,
                  "PerTrade": 0.0}).to_csv(config / "instrumentconfig.csv", index=False)
    monkeypatch.setattr(load, "carver_config", lambda: config)


def test_replication_run_on_made_up_data(monkeypatch, nl_root, tmp_path):
    seen = []
    made_up_futures(monkeypatch, tmp_path)
    on_made_up_markets(monkeypatch, run_replication, seen, 450)
    folder = nl_root / "results" / "xa_trend"
    folder.mkdir(parents=True)
    (folder / "dev_stats.json").write_text(json.dumps(
        {"cells_positive": 12,
         "average": {"vs_base": {"mix_gain": {"diff": 0.1}}}}))
    runs = []
    grid = dict(prereg.load("xa_trend").replication[0].grid)
    as_strict_as_on_one_time_data(monkeypatch, "replication", grid, runs)
    # made-up files that end where each set ends, as the check before the read demands
    spans = {"futures_before_etfs": ("2003-01-02", "2006-12-29"),
             "futures_many_markets": ("2020-01-02", "2024-03-28")}
    for name in run_replication.SETS:
        read = made_up.reader(pd.bdate_range(*spans[name]), ["SYNSP", *made_up.MARKETS])
        monkeypatch.setattr(load, "read_market", read)
        summary = run_replication.main(["--reader", "a reader", "--hash", "abc", "--set", name])
    assert {r.purpose for r in runs} == {"replication"} and len(runs) == 2 * 15
    assert [s[3] for s in seen] == list(run_replication.SETS)
    assert summary["n_cells"] == 6 and summary["rolls"]["counts"]["static"]["rolls"] > 0
    private = tmp_path / "nl_results" / "xa_trend"
    assert (private / "replication_futures_many_markets_daily.parquet").exists()
    assert not list(folder.glob("replication_*.parquet"))       # no futures series in the repo
    assert {p.name for p in folder.glob("*.json")} == {
        "dev_stats.json", "falsifiers.json", "replication_futures_before_etfs_stats.json",
        "replication_futures_many_markets_stats.json"}
    weights = pd.read_parquet(private / "replication_futures_before_etfs_held.parquet")
    assert set(weights["kind"]) == {"held", "order"}
    assert np.isfinite(weights.select_dtypes("number").fillna(0.0).to_numpy()).all()
