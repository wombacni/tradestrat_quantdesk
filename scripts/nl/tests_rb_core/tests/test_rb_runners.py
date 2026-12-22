"""The runners end to end on made-up data: a frozen copy of the pre-registration in a throw-away
git root, the guard's panel construction with faked reads (nothing is read from the real data and
``locked_panel`` / ``replication_panel`` are never called)."""

import json
import shutil
import subprocess
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from bench import guard, prereg, registry
from rb_toy import etf_data, sessions, synthetic_contracts
from tests_rb_core import (
    analyse,
    check_data,
    load,
    rule,
    run_dev,
    run_locked,
    run_probe,
    run_replication,
    stages,
)

REAL = Path(__file__).resolve().parents[4] / "docs" / "research" / "next-level" / "prereg"


def git(root, *args):
    subprocess.run(["git", "-C", str(root), "-c", "user.name=t", "-c",
                    "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c",
                    "core.hooksPath=/dev/null", *args], check=True, capture_output=True)


@pytest.fixture
def pre(isolated, monkeypatch):
    """rb_core.md, committed and frozen in the throw-away root; fewer bootstrap draws."""
    shutil.copy(REAL / "rb_core.md", prereg.path_of("rb_core"))
    git(isolated, "init", "-q")
    git(isolated, "add", "-A")
    git(isolated, "commit", "-q", "-m", "prereg")
    prereg.freeze("rb_core", "HEAD")
    monkeypatch.setattr(analyse, "N_BOOT", 200)
    return prereg.require_frozen("rb_core")[0]


def rows(purpose=None) -> pd.DataFrame:
    frame = registry.read()
    return frame if purpose is None else frame[frame.purpose == purpose]


@pytest.fixture
def developed(pre, monkeypatch):
    monkeypatch.setattr(load, "fetch_etf", lambda start, end: etf_data("2021-12-31"))
    run_dev.main()
    return pre


def check_books(books, universe):
    """What must hold in every stage."""
    average = books["rule"]["average"]
    cells = [p for k, p in books["rule"].items() if k != "average"]
    np.testing.assert_allclose(average.daily["net"], sum(p.daily["net"] for p in cells)
                               / len(cells), rtol=0, atol=1e-14)
    np.testing.assert_allclose(average.orders, sum(p.orders for p in cells) / len(cells),
                               rtol=0, atol=1e-14)
    assert all((p.orders[universe.gold] == 0).all() for p in books["no_gold"].values())
    for path in (*cells, books["bench_60_40"]["single"]):
        np.testing.assert_allclose(path.orders.sum(axis=1), 1.0, rtol=1e-12)
        assert path.orders.index.equals(average.orders.index)


def test_dev_run_registers_and_stores_everything(developed):
    folder = stages.results_dir()
    frame = rows()
    assert (frame.purpose == "dev").all() and (frame.team == "T2").all() and len(frame) == 14
    h1 = frame[frame.hypothesis_id == "H1"]
    assert sorted(json.loads(p)["vol"] for p in h1.params) == ["sd_252"] * 2 + ["sd_63"] * 2 \
        + ["sd_756"] * 2
    extra = frame[frame.hypothesis_id == "extra"]
    assert len(extra) == 8 and extra.note.str.startswith("extra, no evidence").all()
    assert sorted({json.loads(p)["book"] for p in extra.params}) == [
        "bench_60_40", "bench_60_bills", "no_gold"]

    books = stages.load(stages.private_dir(), "dev", stages.private_dir())
    stored = pd.read_parquet(stages.private_dir() / "dev_daily.parquet")
    assert "stock" not in set(stored.book)
    assert (stages.private_dir() / "dev_stock_leg.parquet").exists()
    assert set(books) == {"rule", "no_gold", "bench_60_40", "bench_60_bills", "stock"}
    assert len(books["rule"]) == len(books["no_gold"]) == 7
    check_books(books, rule.ETF)
    average = books["rule"]["average"]
    days = average.daily.index
    assert days[0] == pd.Timestamp("2005-12-01") and days[-1] == pd.Timestamp("2018-12-31")
    assert average.orders.index[0] == pd.Timestamp("2005-11-30")
    # held at the start of the day after a fill (F+1) = the order of the day before it (F-1)
    panel_dates = etf_data("2018-12-31")["prices"].index
    held_at = panel_dates.get_indexer(average.orders.index) + 2
    inside = held_at < len(panel_dates)
    assert inside.sum() > 150 and (~inside).sum() == 1  # 2018-12-31 ends a month: never filled
    np.testing.assert_allclose(average.held.loc[panel_dates[held_at[inside]]],
                               average.orders[inside], rtol=0, atol=1e-13)

    cell = '{"assets": "four", "vol": "sd_63"}'
    three = '{"assets": "three", "vol": "sd_63"}'
    four_orders, three_orders = books["rule"][cell].orders, books["rule"][three].orders
    before = four_orders.index < pd.Timestamp(run_dev.COMMODITY_ENTRY)
    pd.testing.assert_frame_equal(four_orders[before], three_orders[before])
    assert (four_orders.loc[~before, "DBC"] > 0).all()
    assert (books["bench_60_40"]["single"].orders[["SPY", "IEF"]] == [0.6, 0.4]).all().all()

    monthly = pd.read_csv(stages.private_dir() / "dev_monthly.csv", index_col="month")
    assert len(monthly) == 157 and monthly.index[0] == "2005-12"  # to 2018-12
    np.testing.assert_allclose((1 + monthly["average_net"]).prod(),
                               (1 + average.daily["net"]).prod(), rtol=1e-12)
    first = books["bench_60_40"]["single"].daily["excess"].loc["2006-03"]
    assert monthly.loc["2006-03", "bench_60_40_excess"] == pytest.approx((1 + first).prod() - 1)

    summary = json.loads((folder / "dev_summary.json").read_text())
    assert summary["tier_inputs"]["n_trials"] == 14
    assert summary["rule"]["average"]["sharpe"] == pytest.approx(
        summary["tier_inputs"]["sharpe"])
    assert summary["pbo"]["applies"] is False and 0 <= summary["plateau_share"] <= 1
    assert set(summary["rule"]["average"]["difference"]) == {"bench_60_40", "bench_60_bills"}
    assert json.loads((folder / "dev_checks.json").read_text())[
        "commodity_entry_decided"] == "2007-02-28"


def test_the_probe_finds_no_look_ahead(pre):
    panel = guard.dev_panel("rb_core", lambda start, end: etf_data("2021-12-31"))
    out = run_probe.probe_all(panel, rule.ETF, pre.dev_start, pre.grid)
    assert len(out) == 12
    assert all(one["ok"] and not one["warnings"] for one in out), out


@pytest.fixture
def fake_locked(developed, monkeypatch):
    """``guard.locked_panel`` replaced: the guard's own panel construction on made-up data,
    without a read-log entry. Returns the list of calls."""
    pre, calls = developed, []

    def fake(prereg_id, frozen_hash, fetch, reader):
        calls.append(reader)
        return guard._build(pre, etf_data("2021-12-31"), kind="locked", dataset=pre.dataset,
                            start=pre.locked_start, end=pre.locked_end, ppy=pre.ppy,
                            grid=dict(pre.grid), execution=pre.execution)

    monkeypatch.setattr(guard, "locked_panel", fake)
    monkeypatch.setattr(load, "ready_etf", lambda: None)
    return calls


def test_locked_run(developed, fake_locked):
    with pytest.raises(RuntimeError, match="frozen pre-registration's hash"):
        run_locked.main(["--reader", "reader X", "--frozen-hash", "0" * 64])
    with pytest.raises(SystemExit):
        run_locked.main(["--reader", "reader X"])
    assert fake_locked == []  # refused before any read

    args = ["--reader", "reader X", "--frozen-hash", developed.sha256]
    summary = run_locked.main(args)
    assert fake_locked == ["reader X"]
    with pytest.raises(RuntimeError, match="locked files exist"):
        run_locked.main(args)
    assert fake_locked == ["reader X"]
    locked = rows("locked")
    assert len(locked) == 14 and locked.note.str.contains("reader X").all()
    assert summary["period"]["first"] == "2019-01-02"
    joint = summary["development_plus_locked"]["rule"]
    assert joint["includes_zero"] == (joint["lo"] <= 0 <= joint["hi"])
    books = stages.load(stages.private_dir(), "locked", stages.private_dir())
    check_books(books, rule.ETF)
    stored = json.loads((stages.results_dir() / "locked_summary.json").read_text())
    run_locked.main(["--analyse-only"])
    again = json.loads((stages.results_dir() / "locked_summary.json").read_text())
    assert again["rule"]["average"]["sharpe"] == stored["rule"]["average"]["sharpe"]
    assert again["development_plus_locked"] == stored["development_plus_locked"]
    assert fake_locked == ["reader X"]


def test_a_read_is_refused_before_it_is_logged_when_the_data_is_not_there(developed,
                                                                          monkeypatch):
    calls = []
    monkeypatch.setattr(guard, "locked_panel", lambda *a: calls.append(a))
    monkeypatch.setattr(guard, "replication_panel", lambda *a: calls.append(a))
    for main, extra in ((run_locked.main, []), (run_replication.main, ["--set", "uk"])):
        with pytest.raises(RuntimeError, match="missing data files"):
            main([*extra, "--reader", "reader X", "--frozen-hash", developed.sha256])
    assert calls == []


def toy_us(start=None, end=None) -> dict:
    market_days = sessions("1977-06-01", "1984-12-31")
    market = pd.Series(np.random.default_rng(3).normal(3e-4, 0.009, len(market_days)),
                       market_days)

    def table(seed, first, last, size, spread):
        frame = synthetic_contracts(market_days[(market_days >= first) & (market_days <= last)],
                                    seed, 60)
        return load.market_table(frame, spread=spread, per_block=1.7, pointsize=size)

    return load.replication_data(load.us_legs(
        market, table(1, "1977-06-01", "1982-12-31", 1000.0, 0.016),
        table(2, "1982-08-30", "1984-12-31", 1000.0, 0.008),
        table(3, "1977-06-01", "1984-12-31", 100.0, 0.096)))


def toy_uk(start=None, end=None) -> dict:
    calendar = pd.bdate_range("1983-06-01", "1988-12-30")
    legs = {}
    for seed, (name, size) in enumerate((("FTSE100", 10.0), ("GILT", 1000.0), ("GOLD", 100.0))):
        dates = calendar.delete(np.arange(40, len(calendar), 97 + seed))  # days without price
        frame = synthetic_contracts(dates, seed, 61)
        legs[name] = load.onto_calendar(
            load.market_table(frame, spread=0.05, per_block=1.7, pointsize=size), calendar)
    return load.replication_data(legs)


@pytest.fixture
def fake_replication(pre, monkeypatch):
    calls, toys = [], {"us_before_etfs": toy_us, "uk": toy_uk}

    def fake(prereg_id, frozen_hash, name, fetch, reader):
        calls.append(name)
        one = {r.name: r for r in pre.replication}[name]
        return guard._build(pre, toys[name](), kind="replication", dataset=one.dataset,
                            start=one.start, end=one.end, ppy=one.ppy, grid=dict(one.grid),
                            execution=one.execution)

    monkeypatch.setattr(guard, "replication_panel", fake)
    monkeypatch.setattr(load, "ready_replication", lambda: None)
    return calls


def test_replication_runs(pre, fake_replication):
    folder, private = stages.results_dir(), stages.private_dir()
    with pytest.raises(RuntimeError, match="hash"):
        run_replication.main(["--set", "uk", "--reader", "r", "--frozen-hash", "f" * 64])
    assert fake_replication == []
    for name in ("us_before_etfs", "uk"):
        args = ["--set", name, "--reader", "reader X", "--frozen-hash", pre.sha256]
        assert not (folder / "replication_falsification.json").exists()
        summary = run_replication.main(args)
        with pytest.raises(RuntimeError, match="exist already"):
            run_replication.main(args)
        assert "year_table" not in summary["benchmarks"]["stock"]
        assert summary["events"]["by_book"]["bench_60_40"]["single"]["rolls"] > 10
    assert fake_replication == ["us_before_etfs", "uk"]

    frame = rows("replication")
    assert len(frame) == 16  # per set: 3 cells, 3 without gold, 2 benchmarks
    assert set(frame.dataset) == {r.dataset for r in pre.replication}
    assert frame.result_sharpe.notna().all()
    # daily series and events only in the data store; only summaries in the repository
    assert sorted(p.name for p in folder.iterdir()) == [
        "replication_falsification.json", "replication_uk_summary.json",
        "replication_us_before_etfs_summary.json"]
    assert len(list(private.glob("*.parquet"))) == 8  # four files per set
    assert len(list(private.glob("*_events.json"))) == 2
    for name, universe in (("us_before_etfs", rule.US_BEFORE_ETFS), ("uk", rule.UK)):
        books = stages.load(private, name, private)
        check_books(books, universe)
        assert len(books["rule"]) == 4
        assert (books["rule"]["average"].daily["rf"] == 0).all()
    us = stages.load(private, "us_before_etfs", private)
    assert us["rule"]["average"].daily.index[0] == pd.Timestamp("1979-07-02")
    uk = stages.load(private, "uk", private)
    assert uk["rule"]["average"].daily.index[0] == pd.Timestamp("1985-06-03")

    before = (folder / "replication_uk_summary.json").read_text()
    run_replication.main(["--set", "uk", "--analyse-only"])
    after = json.loads((folder / "replication_uk_summary.json").read_text())
    assert after["rule"]["average"]["sharpe"] == json.loads(before)["rule"]["average"]["sharpe"]


def test_falsifier_is_read_strictly(isolated):
    folder = stages.results_dir()
    folder.mkdir(parents=True)

    def write(name, rule_sharpe, bench):
        run_dev.write_json(folder / f"replication_{name}_summary.json", {
            "rule": {"average": {"sharpe": rule_sharpe}},
            "benchmarks": {"bench_60_40": {"sharpe": bench}}})

    write("a", 0.6, 0.5)
    assert run_replication.write_falsification(folder, ["a", "b"]) is None
    write("b", 0.4, 0.5)
    out = run_replication.write_falsification(folder, ["a", "b"])
    assert out["above_in_at_least_one"] and not out["above_in_both"]
    assert out["falsified_strict_reading_c2"]


def test_data_check_dry_run(pre):
    for one, universe, fetch in zip(pre.replication, (rule.US_BEFORE_ETFS, rule.UK),
                                    (toy_us, toy_uk), strict=True):
        report = check_data.replication_report(one, universe, fetch, "inverse_vol")
        assert report["dry_run_on_random_returns"]["ran"]
        assert all(leg["returns_through_first_decision"] >= 252
                   for leg in report["legs"].values())
    assert not registry.registry_path().exists()  # a dry run registers nothing
