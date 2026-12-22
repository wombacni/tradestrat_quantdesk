"""The whole path on made-up files with the real schemas: loaders, guard, engine, registry.

The data store and the project root are temporary (the fixture below), so nothing real is read, no
real registry or locked-read log written.
"""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[4]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import guard, prereg, registry, validate  # noqa: E402
from tests_eq_composite import composite as c  # noqa: E402
from tests_eq_composite import data, run_dev, run_locked  # noqa: E402

DAYS = pd.date_range("1995-01-31", "2025-12-31", freq="ME", name="date")
COUNTRIES = data.COUNTRIES


@pytest.fixture(autouse=True)
def isolated(tmp_path, monkeypatch):
    """(temporary project root, temporary ``ext`` data folder): nothing real can be touched.
    Kept here and not in a conftest.py: the bench tests import their own by that name."""
    root, ext = tmp_path / "nlroot", tmp_path / "ext"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    ext.mkdir()
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    monkeypatch.setenv("QUANTDESK_EXT", str(ext))
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path / "store"))
    return root, ext


def _save(ext, dataset, name, frame):
    path = ext / dataset / "clean" / f"{name}.parquet"
    path.parent.mkdir(parents=True, exist_ok=True)
    frame.to_parquet(path)


def make_store(ext, seed=0, shock_after=None):
    """Made-up files. ``shock_after``: every return after that date is changed."""
    rng = np.random.default_rng(seed)
    n = len(DAYS)
    later = np.zeros(n, bool) if shock_after is None else DAYS > pd.Timestamp(shock_after)

    def draw(mean=0.007, sd=0.04):
        x = rng.normal(mean, sd, n)
        return np.where(later, -x - 0.01, x)

    def long(keys: dict, values, **more):
        return pd.DataFrame({**keys, "date": DAYS.as_unit("ms"), "ret": values, **more})

    names = list(c.JKP_SIGNS)
    _save(ext, "jkp", "portfolios__usa_all_factors_monthly_vw_cap", pd.concat(
        [long({"location": "usa", "name": s, "pf": p}, draw(), n=100, freq="monthly",
              weighting="vw_cap") for s in names for p in (1, 2, 3)], ignore_index=True))
    _save(ext, "jkp", "usa_mkt_monthly_vw_cap", long(
        {"location": "usa", "name": "mkt"}, draw(0.006), direction=np.nan))
    _save(ext, "jkp", "all_countries_all_factors_monthly_vw_cap", pd.concat(
        [long({"location": k, "name": s}, draw(0.002, 0.02), direction=c.JKP_SIGNS[s],
              n_stocks=100) for k in (*COUNTRIES, "usa") for s in names], ignore_index=True))
    _save(ext, "osap", "ports_decilesvw", pd.concat(
        [long({"signalname": s, "port": p}, draw(0.01))
         for s in c.OSAP_SIGNALS for p in ("01", "08", "09", "10", "LS")], ignore_index=True))

    def french(name, series_):
        frame = pd.concat([pd.DataFrame({"date": DAYS, "series": k, "value": v})
                           for k, v in series_.items()]).set_index("date")
        _save(ext, "french", name, frame)

    rf = np.full(n, 0.002)
    french("f-f_research_data_factors__factors_monthly",
           {"Mkt-RF": draw(0.006), "SMB": draw(0, 0.02), "HML": draw(0, 0.02), "RF": rf})
    french("f-f_research_data_5_factors_2x3__factors_monthly",
           {"Mkt-RF": draw(0.006), "SMB": draw(0, 0.02), "HML": draw(0, 0.02),
            "RMW": draw(0, 0.02), "CMA": draw(0, 0.02), "RF": rf})
    french("f-f_momentum_factor__factors_monthly", {"Mom": draw(0, 0.03)})
    spy = pd.DataFrame({"ticker": "SPY", "adj_close": 100 * np.cumprod(1 + draw(0.008))},
                       index=DAYS)
    _save(ext, "etf_daily", "daily", spy)


def make_root(root):
    """The frozen pre-registration as it is in the project, in the temporary root."""
    for name in ("eq_composite.md", "frozen.csv"):
        shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / name,
                    root / "docs" / "research" / "next-level" / "prereg" / name)


def test_nothing_runs_without_go(capsys):
    assert run_dev.main([]) == 2
    assert run_locked.main(["--reader", "x", "--frozen-hash", "y"]) == 2
    assert not registry.registry_path().exists() and not prereg.locked_reads_path().exists()


def test_development_then_one_locked_and_one_replication_read(isolated, capsys):
    root, ext = isolated
    make_root(root)
    make_store(ext)
    assert run_dev.main(["--go"]) == 0
    out = ext.parent / "nl_results" / "eq_composite"
    rows = registry.read()
    assert len(rows) == 12 and set(rows["purpose"]) == {"dev"} and set(rows["team"]) == {"T3"}
    assert set(rows["period"]) == {"2006-01-31:2018-12-31"}
    dev = json.loads((out / "dev_stats.json").read_text())
    assert len(dev["cells"]) == 12 and dev["average"]["months"] == 156
    assert dev["lookahead_probe"]["passed"] and dev["lookahead_probe"]["reacts"]
    tier = json.loads((out / "dev_tier.json").read_text())
    assert tier["tier"] == "C" and tier["n_trials_own"] == 12
    assert dev["average"]["alpha_t_lower"] == pytest.approx(
        tier["criteria"]["3"]["numbers"]["alpha_t_benchmark"])

    # one cell, recomputed from the files with plain pandas
    osap = pd.read_parquet(ext / "osap" / "clean" / "ports_decilesvw.parquet")
    wide = osap.pivot_table(index=["date"], columns=["signalname", "port"], values="ret")
    groups = [pd.concat([wide[s][list(c.OSAP_LONG)].mean(axis=1) for s in c.GROUPS[g].osap],
                        axis=1).mean(axis=1) for g in c.PRICE_FIVE]
    french = pd.read_parquet(ext / "french" / "clean"
                             / "f-f_research_data_factors__factors_monthly.parquet")
    market = french[french["series"] == "Mkt-RF"]["value"] + 0.002
    active = pd.concat(groups, axis=1).mean(axis=1).to_numpy() - market.to_numpy()
    active = pd.Series(active, index=DAYS)["2006-01-01":"2018-12-31"]
    saved = pd.read_csv(out / "dev_active.csv", index_col=0, parse_dates=True)
    key = c.combo_key({"groups": "price_five", "source": "osap", "reset": "monthly"})
    np.testing.assert_allclose(saved[key].to_numpy(), active.to_numpy(), atol=1e-10)
    net = (1 + active.to_numpy() + 0.002) * (1 - 0.0003) - 1 - 0.002  # pre = active + rf
    cell = [x for x in dev["cells"] if (x["groups"], x["source"], x["reset"])
            == ("price_five", "osap", "monthly")][0]
    assert cell["net_active_ann"] == pytest.approx(net.mean() * 12, abs=1e-9)

    # ---- the reader
    frozen = prereg.load("eq_composite").sha256
    with pytest.raises(guard.GuardError, match="did not"):
        run_locked.main(["--go", "--reader", "1C proposal", "--frozen-hash", frozen,
                         "--only", "replication"])
    assert run_locked.main(["--go", "--reader", "reader-9", "--frozen-hash", frozen]) == 0
    reads = prereg.locked_reads("eq_composite")
    assert [r["kind"] for r in reads] == ["locked", "replication"]
    rows = registry.read()
    assert (rows["purpose"] == "locked").sum() == 12
    assert (rows["purpose"] == "replication").sum() == 6
    assert registry.own_trials("eq_composite") == 12  # the reads are no new trials
    locked = json.loads((out / "locked_stats.json").read_text())
    assert locked["average"]["months"] == 84 and locked["development_reproduced"]["ok"]
    assert set(locked["falsifier_locked"]) >= {"below_half_of_the_development_return",
                                               "below_half_of_the_thresholds"}
    rep = json.loads((out / "replication_stats.json").read_text())
    assert rep["average"]["months"] == 240 and len(rep["cells"]) == 6
    assert rep["countries_per_month"] == [11, 11]
    assert rep["signals_per_country_month"] == [21, 21]
    assert json.loads((out / "replication_missing.json").read_text()) == []
    bar = json.loads((out / "tier_with_locked_and_replication.json").read_text())
    assert bar["tier"] == "C"
    with pytest.raises(guard.GuardError, match="already read"):
        run_locked.main(["--go", "--reader", "reader-9", "--frozen-hash", frozen,
                         "--only", "locked"])


def test_returns_after_2018_cannot_reach_the_development_results(isolated):
    root, ext = isolated
    make_root(root)
    cells = validate.grid_cells(prereg.load("eq_composite").grid)
    make_store(ext)
    a = run_dev.build(guard.dev_panel("eq_composite", data.fetch_main), cells)
    make_store(ext, shock_after="2018-12-31")
    panel = guard.dev_panel("eq_composite", data.fetch_main)
    assert panel.prices.index.max() == pd.Timestamp("2018-12-31")
    assert all(x.index.max() <= pd.Timestamp("2018-12-31") for x in panel.extra.values())
    b = run_dev.build(panel, cells)
    for name in ("composite", "market", "active"):
        pd.testing.assert_frame_equal(a[name], b[name])


def test_a_direction_that_differs_from_the_frozen_table_is_refused(isolated):
    _, ext = isolated
    make_store(ext)
    path = ext / "jkp" / "clean" / "all_countries_all_factors_monthly_vw_cap.parquet"
    frame = pd.read_parquet(path)
    frame.loc[frame["name"] == "beta_60m", "direction"] = 1
    frame.to_parquet(path)
    with pytest.raises(ValueError, match="beta_60m"):
        data.country_factors()


def test_preflight_on_the_made_up_files(isolated, capsys):
    root, ext = isolated
    make_root(root)
    make_store(ext)
    out = run_locked.preflight()
    assert out["jkp_port_months_2019_2025"] == [84, 84]
    assert out["osap_decile_months_2019_2025"] == [84, 84]
    assert out["country_signal_months_2006_2025"] == [240, 240]
    assert not prereg.locked_reads_path().exists() and not registry.registry_path().exists()
