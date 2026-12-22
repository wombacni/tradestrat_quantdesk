"""The loader on a throw-away store, the implied distributions, the whole-share book."""

import numpy as np
import pandas as pd
import pytest
from bench import engine, shares

from tests_muni_cef_january import data, rule, wholeshares
from tests_muni_cef_january.tests import toy

DAYS = toy.sessions("2006-01-03", "2009-03-31")


@pytest.fixture
def store(tmp_path):
    funds = {name: toy.fake_fund(DAYS, seed) for seed, name in enumerate(["SYNA", toy.HEDGE])}
    funds["SYNB"] = toy.fake_fund(DAYS[300:], seed=7)   # listed later
    return toy.write_store(tmp_path / "store", DAYS, funds)


def test_fetch_puts_everything_on_the_spy_sessions(store):
    out = data.fetcher(data.default_sources(store), ["SYNA", "SYNB"], toy.HEDGE)(None, None)
    prices = out["prices"]
    assert prices.index.equals(DAYS) and list(prices.columns) == ["SYNA", "SYNB", toy.HEDGE]
    assert prices["SYNB"].iloc[:300].isna().all() and prices["SYNB"].iloc[300:].notna().all()
    assert set(out["extra"]) == {"close_raw", "volume", "spy"}
    assert out["extra"]["close_raw"].index.equals(DAYS)
    # DTB3 observed the session before, actual days over 360
    gap = (DAYS[5] - DAYS[4]).days
    assert out["rf"].iloc[5] == pytest.approx(0.018 * gap / 360)


def test_a_date_that_is_no_session_is_refused(store):
    frame = pd.read_parquet(store / "daily" / "SYNA.parquet")
    extra = frame.iloc[[10]].set_axis(pd.DatetimeIndex(["2006-07-04"], name="date"))
    pd.concat([frame, extra]).sort_index().to_parquet(store / "daily" / "SYNA.parquet")
    with pytest.raises(data.DataError, match="no SPY session"):
        data.fetcher(data.default_sources(store), ["SYNA"], None)(None, None)


def test_preflight_names_missing_files_and_columns(store):
    sources = data.default_sources(store)
    data.preflight(sources, ["SYNA", "SYNB"])
    frame = pd.read_parquet(store / "daily" / "SYNA.parquet")
    frame.drop(columns="close_raw").to_parquet(store / "daily" / "SYNA.parquet")
    with pytest.raises(data.DataError) as err:
        data.preflight(sources, ["SYNA", "SYNZ"])
    assert "close_raw" in str(err.value) and "SYNZ" in str(err.value)


def test_preflight_finds_date_and_gap_problems_before_a_read(store):
    sources = data.default_sources(store)
    path = store / "daily" / "SYNA.parquet"
    good = pd.read_parquet(path)
    off = good.iloc[[10]].set_axis(pd.DatetimeIndex(["2006-07-04"], name="date"))
    pd.concat([good, off]).sort_index().to_parquet(path)
    with pytest.raises(data.DataError, match="no SPY session"):
        data.preflight(sources, ["SYNA"])
    hole = good.copy()
    hole.iloc[20, hole.columns.get_loc("close_raw")] = np.nan
    hole.to_parquet(path)
    with pytest.raises(data.DataError, match="not missing on the same days"):
        data.preflight(sources, ["SYNA"])
    pd.concat([good, good.iloc[[0]]]).to_parquet(path)
    with pytest.raises(data.DataError, match="sorted and unique"):
        data.preflight(sources, ["SYNA"])
    good.to_parquet(path)
    etf = store / "ext" / "etf_daily" / "clean" / "daily.parquet"
    pd.read_parquet(etf).iloc[:-5].to_parquet(etf)
    with pytest.raises(data.DataError, match="benchmark series misses"):
        data.preflight(sources, ["SYNA"])


def test_implied_distributions_reproduce_the_total_return():
    frame = toy.fake_fund(DAYS, seed=3, paid=0.005).astype(float)
    close, raw = frame[["close"]].set_axis(["SYNA"], axis=1), frame[["close_raw"]]
    raw = raw.set_axis(["SYNA"], axis=1)
    paid, counts = data.implied_dividends(close, raw)
    months = DAYS.to_period("M").nunique() - 1
    assert counts == {"distributions": months, "negative_set_to_zero": 0}
    ex_days = paid.index[paid["SYNA"] > 0]
    planted = (0.005 * raw["SYNA"].shift(1)).loc[ex_days]
    np.testing.assert_allclose(paid.loc[ex_days, "SYNA"], planted, rtol=0.05)
    total = shares.total_return_prices(raw.to_numpy(), paid.to_numpy(), np.ones_like(raw))
    np.testing.assert_allclose(total[1:] / total[:-1], (close / close.shift(1)).iloc[1:],
                               rtol=2e-6)


# --------------------------------------------------------------------------- the whole book
def _engine_book(panel, cells):
    frames = [rule.signal(panel, **c) for c in cells]
    free = engine.Costs(0.0, borrow_bps=0.0, financing_spread=0.0)
    held = [engine.run_weights(panel, f, free, cash="zero", info=None).held for f in frames]
    return frames, held, wholeshares.book_weights(frames, held)


def test_the_book_is_the_average_of_the_cells_without_rebalancing_the_early_ones():
    names = ["SYNA", "SYNB", toy.HEDGE]
    returns = pd.DataFrame(0.0, index=DAYS, columns=names)
    returns.loc["2007-12-27"] = [0.20, 0.0, 0.0]     # after the fifth_last fill of 24 December
    panel = toy.panel(toy.returns_to_prices(returns, 10.0))
    cells = [{"selection": "all", "entry": e, "hedge": 1.0}
             for e in ("fifth_last", "last_session")]
    frames, held, book = _engine_book(panel, cells)
    window = book.loc["2007-12-01":"2008-02-15"]
    assert [str(d.date()) for d in window.index] == ["2007-12-21", "2007-12-28", "2008-01-30"]
    # 21 December: only the fifth_last half orders
    assert window.iloc[0].tolist() == pytest.approx([0.25, 0.25, -0.5])
    # 28 December: the last_session half buys; the other half keeps what it holds, drifted
    drifted = np.array([0.6, 0.5, -1.0]) / 1.1
    want = (np.array([0.5, 0.5, -1.0]) + drifted) / 2
    assert window.iloc[1].tolist() == pytest.approx(want.tolist())
    assert (window.iloc[2] == 0).all()
    assert frames[0].loc["2007-12-21"].tolist() == [0.5, 0.5, -1.0]
    assert held[0].loc["2007-12-28", "SYNA"] == pytest.approx(0.6 / 1.1)


def test_a_position_open_at_the_first_reported_day_is_refused():
    panel = toy.panel(toy.flat(DAYS, ["SYNA"]), eval_start=toy.day("2008-01-10"))
    with pytest.raises(ValueError, match="open on the first reported day"):
        _engine_book(panel, [{"selection": "all", "entry": "last_session", "hedge": 0.0}])
