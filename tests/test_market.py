import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import market as mkt
from quantdesk.data import load_intraday, load_ohlcv


@pytest.fixture(scope="module")
def cfg():
    with open("config/market.yaml") as f:
        return yaml.safe_load(f)


def test_ewma_sigma_matches_constant_vol():
    rng = np.random.default_rng(0)
    r = pd.Series(rng.normal(0, 0.01, 4000), index=pd.bdate_range("2000-01-03", periods=4000))
    sig = mkt.ewma_sigma(r)
    assert sig.iloc[-500:].mean() == pytest.approx(0.01, rel=0.1)


def test_sigma_moves_use_previous_day_sigma():
    r = pd.Series([0.0] * 30 + [0.05], index=pd.bdate_range("2024-01-01", periods=31))
    r.iloc[:30] = np.random.default_rng(1).normal(0, 0.01, 30)
    sig = mkt.ewma_sigma(r)
    moves = mkt.sigma_moves(r, sig)
    # today's shock must not inflate the sigma it is measured against
    assert moves.iloc[-1] == pytest.approx(0.05 / sig.iloc[-2])
    assert moves.iloc[-1] > 2


def test_two_sigma_rate_close_to_normal_for_gaussian_returns():
    rng = np.random.default_rng(2)
    r = pd.Series(rng.normal(0, 0.01, 20000), index=pd.bdate_range("1950-01-02", periods=20000))
    moves = mkt.sigma_moves(r, mkt.ewma_sigma(r)).dropna()
    assert (moves.abs() > 2).mean() == pytest.approx(0.0455, abs=0.01)


def test_quadrants():
    assert mkt.quadrant(101, 101) == "Leading"
    assert mkt.quadrant(101, 99) == "Weakening"
    assert mkt.quadrant(99, 99) == "Lagging"
    assert mkt.quadrant(99, 101) == "Improving"


def test_percentile_rank():
    assert mkt.percentile_rank(pd.Series(range(100)), 49) == pytest.approx(0.5)


def test_build_market_synthetic(cfg):
    tickers = [t for g in cfg["groups"].values() for t in g]
    daily = load_ohlcv(tickers, "2019-01-01", source="synthetic")
    intra = load_intraday([*cfg["sectors"], "SPY"], source="synthetic")
    payload, charts = mkt.build_market(cfg, daily, intra)
    assert len(payload["assets"]) == len(tickers)
    assert {s["ticker"] for s in payload["sectors"]} == set(cfg["sectors"])
    shares = [s["share"] for s in payload["sectors"]]
    assert sum(shares) == pytest.approx(1.0)
    for p in payload["rotation"]:
        assert np.isfinite([p["x"], p["y"]]).all()
        assert p["quadrant"] in {"Leading", "Weakening", "Lagging", "Improving"}
    assert payload["intraday"]["leaders"] and payload["intraday"]["laggards"]
    spy = next(a for a in payload["assets"] if a["ticker"] == "SPY")
    assert spy["rv_low"] < spy["rv_mean"] < spy["rv_high"]
    cone = charts["SPY"]["cone"]
    assert all(u > lo for u, lo in zip(cone["up2"], cone["lo2"], strict=True))
