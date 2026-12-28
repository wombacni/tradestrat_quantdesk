"""Best stock of the past months: ranking and holding use no later data, dead stocks are paid."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def run(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    spec = importlib.util.spec_from_file_location("best_stock_run",
                                                  ROOT / "scripts/research/best_stock/run.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


def made_up(days=900, n=8, seed=1):
    ix = pd.bdate_range("2018-01-01", periods=days)
    rng = np.random.default_rng(seed)
    c = pd.DataFrame(100 * np.exp(np.cumsum(rng.normal(0, 0.02, (days, n)), 0)), ix,
                     [f"S{i}" for i in range(n)])
    return {"close": c, "member": c.notna(), "bench": c.mean(axis=1), "cash": c.S0 * 0,
            "paid": {"S1": -0.5}}


def test_a_book_does_not_change_when_later_prices_do(run):
    d, e = made_up(), made_up()
    e["close"] = e["close"].copy()
    e["close"].iloc[600:] *= np.exp(np.random.default_rng(9).normal(0, 0.3, (300, 8)))
    a = pd.Timestamp("2019-01-01")
    x, y = (run.book(run.Market(q), 6, 3, 2, a, q["close"].index[-1], 0) for q in (d, e))
    cut = d["close"].index[599]
    pd.testing.assert_series_equal(x[0].loc[:cut], y[0].loc[:cut])
    assert [t[:2] for t in x[1] if t[0] <= cut] == [t[:2] for t in y[1] if t[0] <= cut]


def test_bought_at_the_next_close_and_a_dead_stock_pays_the_loss(run):
    d = made_up()
    d["close"].iloc[:, 1] = np.linspace(50, 900, 900)                # S1 always ranks first
    d["close"].iloc[500:, 1] = np.nan
    d["member"] = d["close"].notna()
    mk = run.Market(d)
    v, log = run.book(mk, 6, 12, 1, pd.Timestamp("2019-01-01"), mk.days[-1], 0, cost=0.0)
    first = log[0][0]
    at = mk.days.get_loc(first)
    assert log[0][1] == ["S1"] and mk.days[at - 1].month != first.month
    held = v.loc[mk.days[499]] / v.iloc[0]
    assert np.isclose(held, d["close"].iloc[499, 1] / d["close"].iloc[at, 1])
    assert np.isclose(v.loc[mk.days[500]] / v.loc[mk.days[499]], 0.5)
