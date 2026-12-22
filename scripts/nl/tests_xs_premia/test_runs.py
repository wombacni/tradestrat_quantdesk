"""Loaders, both engines and the three run scripts of xs_premia on made-up data only (no file of
the store is read; every run writes into a temporary project root)."""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from bench import engine, futures, prereg, registry  # noqa: E402

from tests_xs_premia import (  # noqa: E402
    data,
    futures_rule,
    made_up,
    report,
    rule,
    run_dev,
    run_locked,
    run_shares,
)

NAN = np.nan


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root: no test touches the real registry or read log."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    return root


# --------------------------------------------------------------------------------- loaders
def test_fetch_etf_cuts_at_end_and_keeps_the_extras_on_the_price_dates(monkeypatch):
    index = pd.DatetimeIndex(pd.bdate_range("2004-01-02", periods=8), name="date")

    def load(tickers, start=None, end=None):
        rows = [pd.DataFrame({"ticker": t, "adj_close": 10.0 + i, "close": 20.0 + i,
                              "dividend": 0.5, "split": 0.0}, index=index)
                for i, t in enumerate(tickers)]
        long = pd.concat(rows).sort_index()
        return long if end is None else long.loc[:pd.Timestamp(end)]

    monkeypatch.setattr(data.loaders_xasset, "load_etf_daily", load)
    monkeypatch.setattr(data, "rates", lambda end=None: pd.Series(3.6, index).loc[:end])
    got = data.fetch_etf(None, index[5])
    assert list(got["prices"].columns) == list(data.ETFS) and got["prices"].index[-1] == index[5]
    for frame in got["extra"].values():
        assert frame.index.equals(got["prices"].index)
    assert got["extra"]["close"]["EWJ"].iloc[0] == 21.0
    assert got["rf"].iloc[0] == 0 and got["rf"].iloc[1] == pytest.approx(0.036 / 360 * 3)
    assert data.fetch_etf(index[2], index[5])["prices"].index[0] == index[2]
    spy = data.spy_excess(index[4])
    assert len(spy) == 4 and spy.index[-1] == index[4]


def split_tables():
    """As the source gives it: a 2:1 split on day 3 and a 1:4 on day 5; prices and dividends on
    the basis after both. True prices 100, 102, 104, 53 (= 106 / 2), 54, 220 (= 55 x 4)."""
    index = days = pd.DatetimeIndex(pd.bdate_range("2004-01-02", periods=8), name="date")
    traded = np.array([100.0, 102.0, 104.0, 53.0, 54.0, 220.0, 222.0, 224.0])
    paid = np.array([0.0, 1.0, 0.0, 0.0, 0.5, 0.0, 2.0, 0.0])
    ratio = np.array([0.0, 0.0, 0.0, 2.0, 0.0, 0.25, 0.0, 0.0])
    later = np.array([0.5, 0.5, 0.5, 0.25, 0.25, 1.0, 1.0, 1.0])  # product of later splits
    frame = partial(pd.DataFrame, index=index, columns=["SYN0"])
    return (frame(traded / later), frame(paid / later), frame(ratio), frame(traded),
            frame(paid), days)


def test_as_traded_undoes_the_split_adjustment_also_beyond_the_end():
    close, dividend, split, traded, paid, days = split_tables()
    got = data.as_traded(close.iloc[:4], dividend.iloc[:4], split)  # the 1:4 lies after the end
    pd.testing.assert_frame_equal(got["close"], traded.iloc[:4])
    pd.testing.assert_frame_equal(got["dividends"], paid.iloc[:4])
    assert list(got["splits"]["SYN0"]) == [1.0, 1.0, 1.0, 2.0]
    whole = data.as_traded(close, dividend, split)
    pd.testing.assert_frame_equal(whole["close"], traded)


def test_yield_is_the_same_on_the_split_adjusted_and_the_traded_basis():
    close, dividend, _, traded, paid, _ = split_tables()
    # one share held over both splits receives 1 on day 1, 2 x 0.5 on day 4 and 0.5 x 2 on day 6
    assert dividend.sum().iloc[0] / close.iloc[-1, 0] == pytest.approx(
        (1 * 1 + 2 * 0.5 + 0.5 * 2) / (0.5 * traded.iloc[-1, 0]))


def test_rebuilt_prices_must_give_the_total_returns_of_the_panel():
    close, dividend, split, true_price, paid, _ = split_tables()
    traded = data.as_traded(close, dividend, split)
    # the source's back-adjustment: each distribution reinvested at the previous close
    ratio = split.where(split > 0).fillna(1.0)
    step = (ratio * true_price / (true_price.shift(1) - paid)).fillna(1.0)
    adj = 0.7 * step.cumprod()
    got = run_shares.check_traded(traded, adj)
    assert got["max_abs_return_gap"] < 1e-12 and got["splits"] == 2
    with pytest.raises(ValueError, match="differ from adj_close"):
        run_shares.check_traded(traded, adj * np.linspace(1, 1.01, 8)[:, None])
    traded["dividends"].iloc[3] = 1.0
    with pytest.raises(ValueError, match="split and a dividend"):
        run_shares.check_traded(traded, adj)


# ------------------------------------------------------------------------- futures loader
def test_futures_specs_from_the_source_configuration(tmp_path):
    pd.DataFrame({"Instrument": ["SYN0", "SYN1"], "SpreadCost": [0.25, 0.01]}).to_csv(
        tmp_path / "spreadcosts.csv", index=False)
    terms = pd.DataFrame({"Instrument": ["SYN0", "SYN1"], "Pointsize": [50, 1000],
                          "PerBlock": [2.25, 0.0], "Percentage": [0.0, 0.001],
                          "PerTrade": [0, 0]})
    terms.to_csv(tmp_path / "instrumentconfig.csv", index=False)
    got = futures_rule.futures_specs(["SYN0"], config=tmp_path)["SYN0"]
    assert got == futures.Spec(multiplier=50.0, tick_size=0.25, ticks_per_side=1, fee=2.25)
    with pytest.raises(ValueError, match="not modelled"):
        futures_rule.futures_specs(["SYN1"], config=tmp_path)


def test_futures_data_cuts_at_end_and_drops_weekends():
    frames = made_up.contract_frames(made_up.SYN[:3], days=300)
    saturday = frames["SYN0"].index[10] + pd.Timedelta(days=1)
    while saturday.day_of_week != 5:
        saturday += pd.Timedelta(days=1)
    frames["SYN0"] = pd.concat([frames["SYN0"],
                                frames["SYN0"].iloc[[10]].set_axis([saturday])]).sort_index()
    loaded = made_up.futures_loader(
        frames, (rule.Bucket("a", ("momentum",), made_up.SYN[:3]),))
    end = made_up.days_of(300)[200]
    got = loaded(None, end)
    calendar = got["prices"].index
    assert calendar[-1] == end and saturday not in calendar and len(calendar) == 201
    assert (got["rf"] == 0).all() and got["extra"]["carry_yield"].index.equals(calendar)
    for market in made_up.SYN[:3]:
        assert loaded.contracts[market].index.isin(calendar).all()
        assert loaded.held[market].index.max() == end
    assert all(u["date"] <= str(end.date()) for u in loaded.unlinked)


def test_futures_engine_holds_the_book_weights_as_notional():
    loaded = made_up.futures_loader(made_up.contract_frames(days=700))
    days = made_up.days_of(700)
    panel = made_up.futures_panel(loaded, days[-1])
    weights = futures_rule.signal(panel, "m12", "sd_63", "with_yield", buckets=made_up.BUCKETS)
    free = {m: futures.Spec(multiplier=10.0, tick_size=0.0, ticks_per_side=1, fee=0.0)
            for m in loaded.specs}
    result = futures.run_futures(loaded.contracts, loaded.held, weights, free, rf=panel.rf,
                                 cash="zero", capital=1e5, whole=False, info=None, lag=1,
                                 missing="hold", panel=panel)
    # ordered on d, filled at the close of d+1: the weight is held from d+2 on
    day = weights.index[20]
    i = panel.prices.index.get_loc(day)
    np.testing.assert_allclose(result.held.iloc[i + 2], weights.loc[day], atol=1e-9)
    assert result.diagnostics["n_skipped_orders"] == 0


def test_futures_grid_collects_the_cells():
    loaded = made_up.futures_loader(made_up.contract_frames(days=600))
    days = made_up.days_of(600)
    panel = made_up.futures_panel(loaded, days[-1], eval_start=days[400])
    grid = {"momentum": ["m12"], "vol": ["sd_63", "sd_252"], "signals": ["with_yield"]}
    seen = []
    got = futures_rule.run_grid(panel, loaded, grid, info=None,
                                signal_fn=partial(futures_rule.signal, buckets=made_up.BUCKETS),
                                on_result=lambda cell, r: seen.append(cell["vol"]))
    assert seen == ["sd_63", "sd_252"] and len(got.results) == 2
    np.testing.assert_allclose(got.average.daily["net"],
                               (got.results[0].daily["net"] + got.results[1].daily["net"]) / 2)
    assert (got.average.daily["cost"] > 0).any() and got.average.daily.index[0] == days[400]


# ------------------------------------------------------- the three run scripts, on made-up data
@pytest.fixture
def frozen(nl_root):
    """The real pre-registration, committed and frozen in the temporary root."""
    target = nl_root / "docs" / "research" / "next-level" / "prereg" / "xs_premia.md"
    shutil.copy(ROOT / "docs" / "research" / "next-level" / "prereg" / "xs_premia.md", target)

    def git(*args):
        subprocess.run(["git", "-C", str(nl_root), "-c", "user.name=t", "-c",
                        "user.email=t@example.invalid", "-c", "commit.gpgsign=false", "-c",
                        "core.hooksPath=/dev/null", *args], check=True, capture_output=True)

    git("init", "-q")
    git("add", "-A")
    git("commit", "-q", "-m", "x")
    prereg.freeze("xs_premia", "HEAD")
    return prereg.load("xs_premia")


def made_up_etfs(first, seed=11):
    """A ``fetch`` like the real one, with the real tickers, from ``first``; cut at ``end``."""
    def tables(end):
        days = len(made_up.sessions.planned_sessions(first, end))
        return made_up.etf_tables(days=days, seed=seed, names=data.ETFS, start=first)

    def fetch(start, end):
        assert start is None
        got = tables(end)
        prices = got["adj_close"]
        return {"prices": prices, "rf": pd.Series(0.00008, index=prices.index),
                "extra": {"close": got["close"], "dividend": got["dividend"]}}

    def traded(end):
        got = tables(end)
        return {"close": got["close"], "dividends": got["dividend"],
                "splits": got["close"] * 0 + 1}

    return fetch, traded


def fake_spy(end):
    days = made_up.sessions.planned_sessions("1993-01-29", end)
    return pd.Series(np.random.default_rng(12).normal(0.0004, 0.01, len(days)), days, name="spy")


def fake_factors(end):
    days = made_up.sessions.planned_sessions("1980-01-02", end)
    values = np.random.default_rng(13).normal(0.0002, 0.008, (len(days), 4))
    return pd.DataFrame(values, index=days, columns=list(data.FACTORS))


def patch_reference(monkeypatch):
    monkeypatch.setattr(data, "spy_excess", fake_spy)
    monkeypatch.setattr(data, "us_factors", fake_factors)
    monkeypatch.setattr(report, "code_state", lambda: {"commit": "x" * 40, "uncommitted": [],
                                                       "loaders_sha256": {}})


def rebuilt_equals_saved(folder, label, out, settings_of):
    """The saved files give back every column of the average and of the cells; with the
    finishing library of team T4, where it is present, the engine results themselves."""
    daily = pd.read_parquet(folder / f"{label}_daily.parquet")
    held = pd.read_parquet(folder / f"{label}_held.parquet")
    meta = json.loads((folder / f"{settings_of}_settings.json").read_text())
    keys = list(dict.fromkeys(daily.columns.get_level_values(0)))
    assert keys[0] == "average" and len(keys) == 9 and set(keys) == set(
        held.columns.get_level_values(0))
    assert list(daily["average"].columns) == list(engine.COLUMNS)
    assert meta["settings"]["lag"] == 1 and meta["settings"]["cells"] == 8
    assert meta["dataset"] == out["dataset"] and len(meta["cells"]) == 8
    block = out["from_first_fill"]["path"] if "fill" in label else out["path"]
    assert block["sharpe"] == pytest.approx(
        report.stats.sharpe(daily["average"]["excess"])["sharpe"], abs=1e-12)
    try:
        from finish_t4 import lib
    except ImportError:
        return
    info = engine.RunInfo(**meta["info"])
    grid = lib.rebuild_grid(lib.split_keys(daily), lib.split_keys(held), meta["cells"],
                            meta["settings"], dataset=meta["dataset"], info=info,
                            ppy=meta["ppy"])
    lib.check_path(grid.average.daily, block, label)


def test_run_dev_and_run_shares_on_made_up_data(frozen, tmp_path, monkeypatch):
    patch_reference(monkeypatch)
    fetch, traded = made_up_etfs("2007-01-03")
    monkeypatch.setattr(data, "fetch_etf", fetch)
    monkeypatch.setattr(data, "etf_as_traded", traded)
    dirs = ["--bulky-dir", str(tmp_path / "bulky"), "--numbers-dir", str(tmp_path / "numbers")]
    out = run_dev.main([*dirs, "--probe-cuts", "2"])
    assert out["errors"] == [], out["errors"]
    assert out["window"] == [pd.Timestamp("2009-01-02"), pd.Timestamp("2018-12-31")]
    assert out["alpha_spy"]["n_obs"] == out["n_days"]
    assert set(out["alpha_factors"]["betas"]) == set(data.FACTORS)
    assert out["falsified"]["rule"].startswith("development")
    assert len(out["cells"]) == 8 and len(out["books"]) == 8
    rows = registry.read()
    assert rows.hypothesis_id.tolist() == ["H1"] * 8 and set(rows.purpose) == {"dev"}
    assert registry.own_trials("xs_premia") == 8
    folder = next((tmp_path / "bulky").iterdir())
    for name in ("dev_daily.parquet", "dev_held.parquet", run_dev.ROWS_FILE, "dev.json"):
        assert (folder / name).exists()
    rebuilt_equals_saved(folder, "dev", out, "dev")
    assert (next((tmp_path / "numbers").iterdir()) / "dev.json").exists()

    got = run_shares.main(["--bulky-dir", str(tmp_path / "bulky"),
                           "--numbers-dir", str(tmp_path / "shares")])
    assert got["prices_check"]["max_abs_return_gap"] < 1e-9
    assert got["comparison"]["correlation"] > 0.99
    assert got["window"][0] == pd.Timestamp("2009-01-02")
    rows = registry.read()
    assert rows.purpose.value_counts().to_dict() == {"dev": 8, "robustness": 1}
    assert (next((tmp_path / "shares").iterdir()) / "shares.json").exists()


def test_run_locked_on_made_up_data(frozen, tmp_path, monkeypatch):
    patch_reference(monkeypatch)
    monkeypatch.setattr(data, "fetch_etf", made_up_etfs("2016-01-04")[0])
    frames = made_up.contract_frames(futures_rule.MARKETS, days=9200, start="1988-01-04")
    real = futures_rule.FuturesData

    def made_loader(*given, **named):
        if given or named:  # the preflight's own made-up data
            return real(*given, **named)
        specs = {m: futures.Spec(multiplier=10.0, tick_size=0.01, ticks_per_side=1, fee=2.0)
                 for m in futures_rule.MARKETS}
        return real(load=frames.__getitem__, specs=specs)

    monkeypatch.setattr(futures_rule, "FuturesData", made_loader)
    monkeypatch.setattr(data, "check_sources", lambda **k: {"made": "up"})
    monkeypatch.setattr(run_locked, "check_futures", lambda: {"made": "up"})
    dirs = ["--bulky-dir", str(tmp_path / "bulky"), "--numbers-dir", str(tmp_path / "numbers")]
    args = ["--reader", "tester", "--hash", frozen.sha256, *dirs]

    assert run_locked.main([*args, "--check"]) == {}
    assert prereg.locked_reads() == [] and registry.count_trials() == 0

    out = run_locked.main(args)
    assert list(out) == list(run_locked.SETS)
    assert all(o["errors"] == [] for o in out.values()), [o["errors"] for o in out.values()]
    assert out["locked"]["window"] == [pd.Timestamp("2019-01-02"), pd.Timestamp("2026-12-18")]
    assert out["futures"]["window"][0] == pd.Timestamp("1990-01-02")
    assert out["futures"]["window"][1] == pd.Timestamp("2024-03-28")
    assert out["futures"]["alpha_spy"]["first_day"] == pd.Timestamp("1993-01-29")
    assert out["futures"]["from_first_fill"]["flat_days_before"] == 0
    assert out["futures"]["falsified"]["rule"].startswith("futures")
    assert [r["kind"] for r in prereg.locked_reads()] == ["locked", "replication"]
    rows = registry.read()
    assert rows.purpose.value_counts().to_dict() == {"locked": 8, "replication": 8}
    assert registry.own_trials("xs_premia") is None       # a read is no new trial
    folder = next((tmp_path / "bulky").iterdir())
    assert len(list(folder.glob("futures_cell_*_daily.parquet"))) == 8
    assert len(list(folder.glob("futures_cell_*_held.parquet"))) == 8
    for name in ("locked", "futures", "futures_from_first_fill"):
        rebuilt_equals_saved(folder, name, out["futures" if "fill" in name else name],
                             name.removesuffix("_from_first_fill"))
    assert not (folder / "locked_from_first_fill_daily.parquet").exists()
    with pytest.raises(SystemExit, match="already read"):
        run_locked.main(args)


def test_run_locked_refuses_before_reading(frozen, tmp_path, monkeypatch):
    dirs = ["--bulky-dir", str(tmp_path / "b"), "--numbers-dir", str(tmp_path / "n")]
    with pytest.raises(SystemExit, match="not the frozen"):
        run_locked.main(["--reader", "r", "--hash", "0" * 64, *dirs])
    monkeypatch.setattr(report, "code_state", lambda: {"commit": "x", "uncommitted": ["M f.py"]})
    with pytest.raises(SystemExit, match="uncommitted"):
        run_locked.main(["--reader", "r", "--hash", frozen.sha256, *dirs])
    assert prereg.locked_reads() == []


def test_code_state_pins_the_loaders_by_content():
    got = report.code_state()
    assert set(got["loaders_sha256"]) == set(report.LOADERS)
    assert all(len(v) == 64 for v in got["loaders_sha256"].values())
    assert len(got["commit"]) == 40
