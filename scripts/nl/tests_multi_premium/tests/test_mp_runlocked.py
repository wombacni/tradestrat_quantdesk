"""run_locked.py from end to end on made-up data: the locked read (check-only, a deviation that
stops it, the run, falsifier 1) and the replication (K2 without registry against the bench, the
overlap check, the combination, falsifier 2). Every file is in a temporary store."""

import json
import shutil
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench import engine, futures, guard, prereg, probes, registry
from tests_rb_core import load as rb_load
from tests_xa_trend import settings as xa_settings
from tests_xa_trend import stages as xa_stages
from tests_xa_trend.tests import made_up

from tests_multi_premium import (
    CANDIDATE,
    adapters,
    checks,
    inputs,
    report,
    run_dev,
    run_locked,
    saved,
)
from tests_multi_premium.tests import world
from tests_multi_premium.tests.test_mp_rundev import Probe, toy_factors

PREREG = Path(__file__).resolve().parents[4] / "docs" / "research" / "next-level" / "prereg"
SLEEVE_IDS = ("rb_core", "xa_trend", "mom_div", "crypto_trend", "tsy_eom", "muni_cef_january")
READ_PARQUET = pd.read_parquet   # kept before the autouse fixture closes it
AVERAGE = "average"


@pytest.fixture(autouse=True)
def store(nl_root, tmp_path, monkeypatch):
    """The frozen sleeves in the throw-away root, a throw-away store, files readable."""
    for name in SLEEVE_IDS:
        shutil.copy(PREREG / f"{name}.md", nl_root / "docs" / "research" / "next-level" / "prereg")
    folder = tmp_path / "store"
    monkeypatch.setenv("QUANTDESK_STORE", str(folder))
    monkeypatch.setattr(pd, "read_parquet", READ_PARQUET)
    monkeypatch.setattr(report, "N_BOOT", 100)
    return folder / "nl_results"


@pytest.fixture
def long_world():
    # on random coins the two histories of the crypto sleeve differ (on the real ones they give
    # the same returns, dev_checks.json), so here there is one history
    world.horizon("2026-12-31", coins_from="2013-10-07")
    yield
    world.horizon()


def frozen_hash() -> str:
    return prereg.load(CANDIDATE).sha256


# ------------------------------------------------------------------- the sleeve teams' files
def write_long(path: Path, parts: list[tuple[dict, pd.DataFrame]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    pd.concat([f.rename_axis("date").reset_index().assign(**tag) for tag, f in parts],
              ignore_index=True).to_parquet(path, index=False)


def write_team_files(root: Path, sleeves: adapters.Sleeves) -> None:
    """Development and locked paths of every sleeve, in each team's layout."""
    book_end = pd.Timestamp(prereg.load(CANDIDATE).locked_end)
    nets = {}
    for name in checks.SLEEVES:
        pre = prereg.load(saved.candidate_of(name))
        dev = checks.our_net(sleeves, name, pd.Timestamp(pre.dev_end))
        late = checks.our_net(sleeves, name, book_end)
        nets[name] = {
            "dev": {k: v.loc[pd.Timestamp(pre.dev_start):pd.Timestamp(pre.dev_end)]
                    for k, v in dev.items()},
            "locked": {k: v.loc[pd.Timestamp(pre.locked_start):] for k, v in late.items()}}
    for period in saved.PERIODS:
        rows = [({"book": book, "cell": k}, v.rename("net").to_frame())
                for name, book in (("rb_core", "rule"), ("rb_core_no_gold", "no_gold"))
                for k, v in nets[name][period].items()]
        write_long(root / "rb_core" / f"{period}_daily.parquet", rows)
        write_long(root / "xa_trend" / f"{period}_daily.parquet",
                   [({"series": k if k == AVERAGE else f"cell:{k}"}, v.rename("net").to_frame())
                    for k, v in nets["xa_trend"][period].items()])
        files = saved.locate("mom_div", period)
        for path, key in zip(files, [*saved.cell_keys("mom_div"), AVERAGE], strict=True):
            path.parent.mkdir(parents=True, exist_ok=True)
            nets["mom_div"][period][key].rename("net").rename_axis("date").reset_index() \
                .to_parquet(path, index=False)
        path = saved.locate("crypto_trend", period)[0]
        path.parent.mkdir(parents=True, exist_ok=True)
        pd.DataFrame({(k, "net"): v for k, v in nets["crypto_trend"][period].items()}) \
            .rename_axis("date").to_parquet(path)
    for name in ("tsy_eom", "muni_cef_january"):
        (root / name).mkdir(parents=True, exist_ok=True)
        pd.DataFrame(nets[name]["dev"]).rename_axis("date").to_parquet(
            root / name / "dev_net.parquet")
    nets["tsy_eom"]["locked"][AVERAGE].rename("net").rename_axis("date").to_csv(
        root / "tsy_eom" / "locked_daily.csv", float_format="%.17g")
    pd.concat([v.rename("net").rename_axis("date").reset_index()
               .assign(path="grid_average" if k == AVERAGE else k)
               for k, v in nets["muni_cef_january"]["locked"].items()])[
        ["date", "path", "net"]].to_csv(root / "muni_cef_january" / "locked_daily.csv",
                                        index=False, float_format="%.17g")


def test_the_locked_read(store, nl_root, monkeypatch, long_world):
    sleeves = adapters.Sleeves(world.loaders())
    write_team_files(store, sleeves)
    monkeypatch.setattr(probes, "lookahead", Probe())
    monkeypatch.setattr(run_dev, "load_factors", lambda end: toy_factors(
        world.sessions()[world.sessions() <= end]))

    # without the development run of the book nothing starts
    with pytest.raises(SystemExit, match="meta.json"):
        run_locked.locked_run("reader", frozen_hash(), sleeves=sleeves, say=lambda _: None)
    panel = guard.dev_panel(CANDIDATE, inputs.fetch_of(sleeves.adapters(), sleeves.rf))
    dev = run_locked.folder_of("dev")
    run_dev.execute(panel, dev, factors=lambda: toy_factors(panel.prices.index),
                    say=lambda _: None)
    report.stats_of(dev)

    found = run_locked.check_only(False, frozen_hash(), sleeves=sleeves, say=lambda _: None)
    assert found["problems"] == [] and found["reads_so_far"] == []
    assert set(found["development_gaps"]) == set(checks.SLEEVES)
    assert max(found["development_gaps"].values()) <= 1e-9
    assert all({"sha256", "columns", "first", "last"} <= set(f) for f in found["files"])
    assert not prereg.locked_reads_path().exists()      # checking logs nothing
    wrong = run_locked.check_only(False, "0" * 64, sleeves=sleeves, say=lambda _: None)
    assert any("frozen-hash" in p for p in wrong["problems"])
    with pytest.raises(SystemExit, match="hash"):
        run_locked.locked_run("reader", "0" * 64, sleeves=sleeves)

    # a saved locked value off by 1e-6: the read is logged, the run stops before any result
    path = store / "xa_trend" / "locked_daily.parquet"
    good = path.read_bytes()
    table = pd.read_parquet(path)
    table.loc[table.index[100], "net"] += 1e-6
    table.to_parquet(path, index=False)
    folder = run_locked.folder_of("locked")
    with pytest.raises(SystemExit, match="xa_trend locked: net differs by 1.00e-06"):
        run_locked.locked_run("reader", frozen_hash(), sleeves=sleeves, say=lambda _: None)
    assert not list(folder.glob("daily_*.parquet"))
    assert (folder / "inputs" / "prices.parquet").exists()
    assert (folder / "inputs" / "mom_div" / "held_after_close_3.parquet").exists()
    assert len(pd.read_csv(prereg.locked_reads_path())) == 1
    with pytest.raises(guard.GuardError, match="read once"):
        run_locked.locked_run("reader", frozen_hash(), sleeves=sleeves, say=lambda _: None)

    # the test starts over with the right file and no logged read
    path.write_bytes(good)
    prereg.locked_reads_path().unlink()
    shutil.rmtree(folder)
    out = run_locked.locked_run("reader", frozen_hash(), sleeves=sleeves, say=lambda _: None)
    assert set(out) >= {"development", "locked", "met"}
    assert out["met"] == (not (out["development"]["above"] and out["locked"]["above"]))
    assert {"lo", "hi", "diff"} <= set(out["locked"]["difference"])
    checked = json.loads((folder / "sleeve_checks.json").read_text())
    assert max(one[p]["gap"] for one in checked.values() for p in one) <= 1e-9
    assert all(one["locked"]["unchecked_days"] == 0 for one in checked.values())
    rows = json.loads((folder / "dev_orders.json").read_text())
    assert len(rows) == 4 and all(r["gap"] <= 1e-9 for r in rows.values())
    days = report.read_daily(folder, "grid")[AVERAGE].index
    assert str(days[0].date()) == "2019-01-02" and str(days[-1].date()) == "2026-12-11"
    assert not (folder / "daily_shares_whole.parquet").exists()
    meta = json.loads((folder / "meta.json").read_text())
    assert meta["probe"] == [] and meta["reader"] == "reader" and meta["kind"] == "locked"
    assert "confirmatory" not in json.loads((folder / "stats.json").read_text())
    mine = registry.read()
    mine = mine[(mine["candidate"] == CANDIDATE) & (mine["purpose"] == "locked")]
    assert (mine["hypothesis_id"] == "H1").sum() == 4 and (mine["hypothesis_id"] == "extra").any()
    # again: the files are there
    with pytest.raises(SystemExit, match="result files exist"):
        run_locked.locked_run("reader", frozen_hash(), sleeves=sleeves)
    assert run_locked.locked_statistics(folder)["met"] == out["met"]   # from the files alone


# ------------------------------------------------------------------------------ replication
def toy_legs(end) -> dict:
    """The data of rb_core's replication set in its shape: MKT, BOND, GOLD excess returns."""
    days = pd.bdate_range("1977-01-03", "1988-12-30", name="date")
    days = days[days <= pd.Timestamp(end)]
    rng = np.random.default_rng(21)
    legs = {}
    for name in ("MKT", "BOND", "GOLD"):
        legs[name] = pd.DataFrame(
            {"ret": rng.normal(3e-4, 0.008, len(days)), "priced": True, "side": 5e-4,
             "roll": False, "roll_old": np.nan, "roll_new": np.nan, "ratio": 1.0,
             "unlinked": False}, index=days)
    return rb_load.replication_data(legs)


def toy_futures(end) -> dict:
    """Made-up contract files under the names of futures set 1, through xa_trend's loaders."""
    markets = xa_settings.load_settings().universes[run_locked.K2_SET].markets
    days = pd.bdate_range("1983-01-03", "1988-12-30")
    days = days[days <= pd.Timestamp(end)]
    read = made_up.reader(days, markets)
    data = run_locked.xa_load.futures_fetch(markets, markets[0], read)(None, days[-1])
    contracts, held = run_locked.xa_load.contract_frames(markets, data["prices"].index, read)
    return {**data, "contracts": contracts, "held": held, "specs": made_up.specs(markets)}


def test_k2_without_registry_is_the_benchs_run():
    settings = xa_settings.load_settings()
    names = settings.universes[run_locked.K2_SET].markets
    data = toy_futures("1986-06-30")
    view = type("View", (), {"prices": data["prices"], "rf": data["rf"]})
    targets = xa_stages.futures_orders(view, settings, run_locked.K2_SET, "long",
                                       rule="moving_average", speed="fast")
    start, end = 400, len(data["prices"]) - 1
    mine = run_locked.futures_daily(data, targets, names, capital=settings.capital, start=start,
                                    end=end)
    made = {m: f"SYN{m}" for m in names}
    bench = futures.run_futures(
        {made[m]: data["contracts"][m] for m in names}, {made[m]: data["held"][m] for m in names},
        targets.rename(columns=made), {made[m]: data["specs"][m] for m in names},
        rf=data["rf"], cash="zero", capital=settings.capital, whole=False, info=None, lag=1,
        missing="hold", register=False)
    pd.testing.assert_frame_equal(mine, bench.daily.loc[mine.index], check_freq=False,
                                  rtol=0, atol=1e-15)
    assert mine["net"].abs().max() > 0 and len(registry.read()) == 0


def write_replication_files(store: Path, cut: str = "1986-12-31") -> None:
    """The teams' replication paths; rb_core's set ends before the combination does."""
    one = run_locked.k1_paths(toy_legs("1988-12-30"))
    write_long(store / "rb_core" / f"{run_locked.K1_SET}_daily.parquet",
               [({"book": "rule", "cell": k}, v.loc[:cut]) for k, v in one.items()])
    two = run_locked.k2_paths(toy_futures("1988-12-30"))
    write_long(store / "xa_trend" / f"replication_{run_locked.K2_SET}_daily.parquet",
               [({"series": k if k == AVERAGE else f"cell:{k}"}, v) for k, v in two.items()])


def test_the_replication(store):
    sources = {"k1": toy_legs, "k2": toy_futures}
    missing = run_locked.check_only(True, frozen_hash(), ready=lambda: None, say=lambda _: None)
    assert len(missing["problems"]) == 2
    write_replication_files(store)
    found = run_locked.check_only(True, frozen_hash(), ready=lambda: None, say=lambda _: None)
    assert found["problems"] == []
    assert not prereg.locked_reads_path().exists()

    falsifier = run_locked.replication_run("reader", frozen_hash(), sources=sources,
                                           say=lambda _: None)
    folder = run_locked.folder_of("replication")
    checked = json.loads((folder / "overlap_checks.json").read_text())
    assert checked["k1"]["gap"] <= 1e-9 and checked["k2"]["gap"] <= 1e-9
    assert checked["k1"]["unchecked_days"] > 0 and checked["k2"]["unchecked_days"] == 0
    assert falsifier["met"] == (not falsifier["book"] > falsifier["sixty_forty"])
    stats = json.loads((folder / "stats.json").read_text())
    assert set(stats["paths"]) == {"book", "share_cost", "sixty_forty", "k1_alone", "k2_alone"}
    book = stats["paths"]["book"]
    assert set(book) == {AVERAGE, *map(engine.combo_key, [{"vol": "sd_252"}, {"vol": "sd_756"}])}
    assert book[AVERAGE]["first"] == "1985-07-01" and book[AVERAGE]["turnover"] is None
    daily = report.read_daily(folder, "book")[AVERAGE]
    costly = report.read_daily(folder, "share_cost")[AVERAGE]
    assert (daily["net"] - costly["net"]).sum() > 0
    np.testing.assert_allclose(daily["rf"], 0.0)
    shares = stats["shares"]["sd_252"]
    assert 0 < shares["rb_core"] < 1 and shares["rb_core"] + shares["xa_trend"] == \
        pytest.approx(1.0, abs=0.05)
    mine = registry.read()
    assert set(mine["purpose"]) == {"replication"} and set(mine["candidate"]) == {CANDIDATE}
    assert (mine["hypothesis_id"] == "H1").sum() == 2
    assert run_locked.replication_stats(folder)["falsifier_2"] == falsifier


def test_a_replication_path_that_differs_stops_the_run(store):
    write_replication_files(store)
    path = store / "rb_core" / f"{run_locked.K1_SET}_daily.parquet"
    table = pd.read_parquet(path)
    table.loc[table.index[50], "net"] += 1e-6
    table.to_parquet(path, index=False)
    with pytest.raises(SystemExit, match="k1: net differs by 1.00e-06"):
        run_locked.replication_run("reader", frozen_hash(),
                                   sources={"k1": toy_legs, "k2": toy_futures},
                                   say=lambda _: None)
    folder = run_locked.folder_of("replication")
    assert not list(folder.glob("daily_*.parquet")) and len(registry.read()) == 0
    assert (folder / "inputs" / "k1.parquet").exists()
    with pytest.raises(guard.GuardError, match="read once"):
        run_locked.replication_run("reader", frozen_hash(),
                                   sources={"k1": toy_legs, "k2": toy_futures},
                                   say=lambda _: None)
