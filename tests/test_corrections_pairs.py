"""scripts/corrections/pairs.py: a weight decided at the close of t earns from t+2, no choice and
no trade uses later data, the stitched path is the walk-forward. Synthetic prices only."""

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest
from test_pairs_auto import BASE, _world

from quantdesk import evidence as ev
from quantdesk import validation as va
from quantdesk.strategies import pairs_auto

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "corrections_pairs", ROOT / "scripts" / "corrections" / "pairs.py")
pr = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pr)

PARAMS = {**BASE, "step_months": 1, "prefilter_min_corr": 0.5}
GRID = {"entry_z": [1.5, 2.0, 2.5]}


@pytest.fixture(autouse=True)
def _bills(monkeypatch):
    monkeypatch.setattr(ev, "tbill", lambda ix: pd.Series(1e-4, index=pd.DatetimeIndex(ix)))


def config() -> dict:
    settings = {**va.load_settings(ROOT / "config" / "strategies.yaml"), "expanding": True,
                "train_years": 1}
    return {"params": PARAMS, "grid": GRID, "settings": settings, "cost_bps": 5.0,
            "combos": [{"entry_z": v} for v in GRID["entry_z"]]}


def test_weight_of_close_t_earns_from_the_second_day_after():
    px = _world(seed=7)
    w = pairs_auto.run(px, PARAMS).weights
    assert (w != 0).any().any()
    path = pr.book(px, None, PARAMS, lag=1, cost_bps=5.0)
    held = w.shift(2).fillna(0.0)
    expected = (held * px.pct_change().fillna(0.0)).sum(axis=1)
    np.testing.assert_allclose(path.gross, expected, atol=1e-12)
    same = pr.book(px, None, PARAMS, lag=0, cost_bps=5.0)
    np.testing.assert_allclose(path.exposure.iloc[1:], same.exposure.iloc[:-1], atol=1e-12)
    # short proceeds earn nothing, the long legs use up cash
    np.testing.assert_allclose(path.interest(), (1 - path.long) * 1e-4, atol=1e-12)


def test_walk_forward_path_uses_no_later_data_and_matches_its_returns():
    px = _world(n_days=1100, seed=7)
    cfg = config()
    wf, path = pr.walk(pr.books(px, None, cfg, lag=1), cfg, pr.excess)
    wf_plain, path_plain = pr.walk(pr.books(px, None, cfg, lag=1), cfg, pr.plain)
    np.testing.assert_allclose(pr.plain(path_plain), wf_plain.returns, atol=1e-15)

    cut = px.index[800]
    bumped = px.copy()
    rng = np.random.default_rng(0)
    bumped.loc[cut:] *= np.exp(rng.normal(0, 0.05, bumped.loc[cut:].shape)).cumprod(axis=0)
    wf2, path2 = pr.walk(pr.books(bumped, None, cfg, lag=1), cfg, pr.excess)
    before = path.index[path.index < cut]
    assert len(before) > 100
    for a, b in ((path.gross, path2.gross), (path.cost, path2.cost),
                 (path.exposure, path2.exposure)):
        pd.testing.assert_series_equal(a.loc[before], b.loc[before])
    folds = wf.folds[wf.folds["test_start"] < cut]
    assert len(folds) >= 2
    assert list(folds["params"]) == list(wf2.folds["params"].iloc[:len(folds)])


def test_prices_are_put_on_the_exchange_calendar(monkeypatch):
    days = pd.bdate_range("2026-01-02", periods=10)
    stored = pd.DataFrame({"A": np.arange(10.0)}, index=days)
    monkeypatch.setattr(pr.store, "read_daily", lambda *a, **k: {"close": stored})
    monkeypatch.setattr(pr.ev, "nyse_days", lambda: days.delete(4))     # day 4: a holiday
    with pr.nyse_only():
        got = pr.store.read_daily()["close"]
    assert days[4] not in got.index and len(got) == 9
    assert len(pr.store.read_daily()["close"]) == 10                    # restored afterwards
