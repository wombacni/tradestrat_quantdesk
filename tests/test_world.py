import numpy as np
import pandas as pd
import pytest
import yaml

from quantdesk import world
from quantdesk.data import load_ohlcv


@pytest.fixture
def cfg():
    return yaml.safe_load(open("config/market.yaml"))


def test_parse_fred():
    s = world.parse_fred("observation_date,DGS10\n2026-12-09,4.10\n2026-12-10,.\n2026-12-11,4.15\n")
    assert list(s.values) == [4.10, 4.15]
    assert s.index[-1] == pd.Timestamp("2026-12-11")


def test_parse_bundesbank_skips_headers_and_gaps():
    text = (
        ',"BBSIS.D.I.ZST.ZI.EUR.S1311.B.A604.R10XX.R.A.A._Z._Z.A",FLAGS\n'
        "unit,% p.a.,\n"
        "2026-12-09,2.61,\n"
        "2026-12-10,.,No value available\n"
        "2026-12-11,2.58,\n"
    )
    s = world.parse_bundesbank(text)
    assert list(s.values) == [2.61, 2.58]


def test_yield_stats_in_basis_points():
    idx = pd.bdate_range("2025-01-01", periods=300)
    y = pd.Series(4.0 + np.r_[np.zeros(299), 0.10], index=idx)
    y.iloc[:150] += np.random.default_rng(1).normal(0, 0.01, 150)
    st = world.yield_stats(y, 0.94)
    assert st["chg_1d"] == pytest.approx(10.0)
    assert st["sigma_day"] > 0


def test_build_world_synthetic(cfg):
    priced = [t for items in cfg["world"].values() for t, m in items.items() if "yield" not in m]
    close = load_ohlcv(priced, "2019-01-01", source="synthetic")["close"]
    yields = {k: (world.synthetic_yield(k, "2019-01-01"), "synthetic")
              for items in cfg["world"].values() for k, m in items.items() if "yield" in m}
    board, rows, charts = world.build_world(cfg, close, yields, cfg["volatility"])
    assert [c["name"] for c in board] == list(cfg["world"])
    assert set(rows) == set(priced) == set(charts)
    assert all(not i.get("missing") for c in board for i in c["items"])
    bonds = next(c for c in board if c["name"] == "Bonds")
    assert all(i["kind"] == "yield" and i["chg_1d"] is not None for i in bonds["items"])


def test_missing_yield_is_flagged(cfg):
    board, _, _ = world.build_world(cfg, pd.DataFrame(), {}, cfg["volatility"])
    assert all(i["missing"] for c in board for i in c["items"])


def test_parse_treasury():
    text = 'Date,"1 Mo","2 Yr","10 Yr"\n12/11/2026,4.1,3.95,4.20\n12/10/2026,4.1,3.90,N/A\n'
    s = world.parse_treasury(text, "2 Yr")
    assert s.index[-1] == pd.Timestamp("2026-12-11") and s.iloc[-1] == 3.95
    assert len(world.parse_treasury(text, "10 Yr")) == 1
    assert world.parse_treasury(text, "7 Yr").empty
