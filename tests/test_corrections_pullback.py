"""scripts/corrections/pullback.py: SPY bought with unused money is a position, the walk-forward
uses no later data and its stitched path carries the switch charge. Synthetic prices only."""

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from quantdesk import evidence as ev
from quantdesk import validation as va
from quantdesk.data import synthetic_prices
from quantdesk.strategies import pullback as pb

ROOT = Path(__file__).resolve().parents[1]
_spec = importlib.util.spec_from_file_location(
    "corrections_pullback", ROOT / "scripts" / "corrections" / "pullback.py")
pl = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(pl)

STOCKS = list("ABCDEF")
PARAMS = {"top_pct": 0.5, "score": "mom_6", "trigger": "breakout", "lag": 1, "slots": 3,
          "fail_days": 5, "trend_filter": "none", "idle_asset": "SPY", "spike_guard": False,
          "universe": STOCKS}
GRID = {"fail_days": [2, 5, 10, 20]}


@pytest.fixture(autouse=True)
def _world(monkeypatch, tmp_path):
    monkeypatch.setattr(ev, "tbill", lambda ix: pd.Series(1e-4, index=pd.DatetimeIndex(ix)))
    monkeypatch.setattr(pl, "WORK", tmp_path / "work")


def prices():
    return synthetic_prices(STOCKS + ["SPY"], start="2000-01-01", end="2007-12-31")


def lab(px: pd.DataFrame) -> "pl.Lab":
    """The script's Lab on synthetic prices instead of the store."""
    out = object.__new__(pl.Lab)
    uni = pb.Universe(eligible=pd.DataFrame(True, index=px.index, columns=STOCKS),
                      volume=pd.DataFrame(1e6, index=px.index, columns=STOCKS))
    out.lab = SimpleNamespace(px=px, uni=uni)
    out.index, out.data, out.digest, out.use_cache = px.index, "test", "d", False
    out.cfg = {"cost_bps": 5.0}
    out.spy = px["SPY"].pct_change(fill_method=None).fillna(0.0)
    return out


def config() -> dict:
    settings = {**va.load_settings(ROOT / "config" / "strategies.yaml"), "expanding": True,
                "train_years": 1}
    return {"params": PARAMS, "grid": GRID, "settings": settings,
            "combos": [{"fail_days": v} for v in GRID["fail_days"]]}


def test_spy_bought_with_unused_money_is_a_position():
    px = prices()
    res = lab(px).run(PARAMS)
    path = res["path"]
    late = px.index[400:]
    np.testing.assert_allclose(path.long.loc[late], 1.0, atol=1e-9)
    np.testing.assert_allclose(path.interest().loc[late], 0.0, atol=1e-12)
    np.testing.assert_allclose(path.gross - path.cost, res["ret"], atol=1e-15)
    assert res["stock_gross"].max() > 0 and (res["stock_gross"] <= 1 + 1e-9).all()


def test_walk_forward_uses_no_later_data_and_its_path_matches():
    px = prices()
    cfg = config()
    lab1 = lab(px)
    runs = pl.runs_of(lab1, cfg)
    wf, path = pl.walk(runs, cfg, lab1, pl.plain_ret)
    np.testing.assert_allclose(path.gross - path.cost, wf.returns + lab1.spy.loc[wf.returns.index],
                               atol=1e-12)

    cut = px.index[1500]
    bumped = px.copy()
    bumped.loc[cut:] *= np.linspace(0.6, 1.7, len(bumped.loc[cut:]))[:, None]
    lab2 = lab(bumped)
    _, path2 = pl.walk(pl.runs_of(lab2, cfg), cfg, lab2, pl.plain_ret)
    before = path.index[path.index < cut]
    assert len(before) > 500
    for a, b in ((path.gross, path2.gross), (path.cost, path2.cost), (path.long, path2.long)):
        pd.testing.assert_series_equal(a.loc[before], b.loc[before])


def test_information_ratio_windows_split_at_the_held_out_year():
    ix = pd.bdate_range("2004-01-01", "2023-12-31")
    rng = np.random.default_rng(0)
    spy = pd.Series(rng.normal(0, 0.01, len(ix)), ix)
    active = pd.Series(rng.normal(np.where(ix.year < 2022, 1e-3, -1e-3), 1e-3), ix)
    out = pl.irs(spy + active, spy + active - 1e-4, spy)
    assert out["2004-2021"]["ir"] > 1 and out["2022 on"]["ir"] < -1
    assert out["2004-2021"]["ir_double_cost"] < out["2004-2021"]["ir"]
