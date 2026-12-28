# ruff: noqa: E501
"""Plan `coin_premia`: no use of later data, gains of the carry pair by hand, locked years stay shut."""

import importlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
HERE = ROOT / "scripts/research/coin_premia"


@pytest.fixture
def mods(tmp_path, monkeypatch):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    for p in (HERE, ROOT / "scripts/research/neutral"):
        monkeypatch.syspath_prepend(str(p))
    for m in ("venues_screen", "engine_screen", "regions_screen"):
        sys.modules.pop(m, None)
    yield importlib.import_module("engine_screen"), importlib.import_module("regions_screen")
    for m in ("venues_screen", "engine_screen", "regions_screen"):
        sys.modules.pop(m, None)


def market(days=260, coins=12, seed=3):
    rng = np.random.default_rng(seed)
    ix = pd.date_range("2021-01-02", periods=days)
    names = [f"C{i}USDT" for i in range(coins)]
    px = pd.DataFrame(np.exp(np.cumsum(rng.normal(0, 0.03, (days, coins)), 0)) * 10, ix, names)
    fund = pd.DataFrame(np.abs(rng.normal(0.0012, 0.0012, (days, coins))), ix, names)
    P = {"bn_close": px, "spot_close": px.copy(), "by_close": px * np.nan}
    P |= {f"{x}_quote": px * 0 + 5e7 for x in ("bn", "spot", "by")}
    P |= {"bn_funding_day": fund, "spot_funding_day": px * 0, "by_funding_day": px * np.nan}
    P["side"] = {k: px * 0 + 1e-4 for k in ("spot", "bn", "by")}
    P["bill"] = pd.Series(0.0, ix)
    return P


def cut(P, n):
    return {k: ({a: b.iloc[:n] for a, b in v.items()} if isinstance(v, dict) else v.iloc[:n])
            for k, v in P.items()}


def test_carry_does_not_use_later_data(mods):
    eng, _ = mods
    P = market()
    full = eng.run(P, pairs=[("spot", "bn")])
    part = eng.run(cut(P, 200), pairs=[("spot", "bn")])
    assert full.used.max() > 0
    pd.testing.assert_frame_equal(full.loc[part.index[:-1]], part.iloc[:-1])


def test_carry_earns_the_funding_and_nothing_from_the_price(mods):
    eng, _ = mods
    P = market()
    P["bn_funding_day"] = P["bn_funding_day"] * 0 + 0.001
    b = eng.run(P, pairs=[("spot", "bn")])
    assert b.price.abs().max() < 1e-12
    late = b.iloc[60:]
    # ten or more coins at a tenth or less of the capital; 0.75 of a pair for each dollar of capital
    assert np.allclose(late.funding, 0.001 / (1 + 0.3333) * late.used)
    assert np.allclose(late.net, late.funding - late.cost)


def test_regions_do_not_use_later_data(mods, tmp_path):
    _, reg = mods
    P = market(coins=8)
    panel = {"close": P["bn_close"], "quote": P["bn_quote"]}
    rng = np.random.default_rng(5)
    for w in ("upbit", "coinbase"):
        (tmp_path / "ext" / f"{w}_daily").mkdir(parents=True)
        for n in panel["close"]:
            c = panel["close"][n]
            pd.DataFrame({"close": c * np.exp(rng.normal(0, 0.004, len(c))),
                          "money": 1e6 * np.exp(rng.normal(0, 0.5, len(c)))}).to_parquet(
                tmp_path / "ext" / f"{w}_daily" / f"{n.replace('USDT', '')}.parquet")
    full = reg.scores(panel)
    part = reg.scores({k: v.iloc[:200] for k, v in panel.items()})
    for k in full:
        assert part[k].notna().any().any()
        pd.testing.assert_frame_equal(full[k].iloc[:200], part[k], check_freq=False)


def test_locked_years_need_the_plan_and_the_entry(monkeypatch, tmp_path):
    base = tmp_path / "docs/research/next-level"
    (base / "prereg").mkdir(parents=True)
    (base / "prereg/frozen.csv").write_text("id\ncoin_premia,x\n")
    (base / "locked_reads.csv").write_text("time\n")
    code = (f"import sys; sys.path.insert(0, {str(HERE)!r}); import spot_raw; from pathlib import Path;"
            f"spot_raw.ROOT = Path({str(tmp_path)!r}); spot_raw.guard('2024-12-31'); print('open');"
            "spot_raw.guard('2025-06-01')")
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
    assert "open" in r.stdout and r.returncode == 1 and "locked" in r.stderr


def test_short_straddle_earns_the_gap_and_uses_no_later_data(mods, monkeypatch):
    for m in ("read", "options_read", "straddle_screen", "variance_screen"):
        sys.modules.pop(m, None)
    o = importlib.import_module("options_read")
    ix = pd.date_range("2023-01-01", periods=400)
    rng = np.random.default_rng(0)
    px = pd.Series(100 * np.exp(np.cumsum(rng.normal(0, 0.5 / 365**0.5, 400))), ix)
    q = pd.DataFrame({"bid": 0.6, "mid": 0.6}, ix)
    a = o.book(q, px, px * 0)
    # sold at 60, moves of 50 a year: vega of 0.1 / 0.6 for each month of holding, ten points
    assert abs(a.gross.mean() * 365 - 0.1 / 0.6 * 0.10 * 365 / 30) < 0.12
    b = o.book(q.iloc[:200], px.iloc[:200], px.iloc[:200] * 0)
    np.testing.assert_allclose(a.gross.iloc[:199], b.gross.iloc[:199], atol=1e-12)
    for m in ("read", "options_read", "straddle_screen", "variance_screen"):
        sys.modules.pop(m, None)
