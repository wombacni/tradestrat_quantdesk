"""Corrected swing books: same trades and returns as the research code, a cost per day that adds
up, and no use of later data. Synthetic bars, no store."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk import swing

_path = Path(__file__).resolve().parents[1] / "scripts" / "corrections" / "swing.py"
_spec = importlib.util.spec_from_file_location("corrections_swing", _path)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

T, N = 800, 30
OVER = {"setups": ["S4"], "s4_volume": 2.0, "top_pct": 0.5, "stop_atr": 2.5, "fail_days": 5}


def bars(cut: int | None = None, seed: int = 3):
    """Trending random bars with gap days on high volume; after row ``cut`` all is different."""

    def draw(g, n, drift, gap_rate):
        step = g.normal(drift, 0.015, (n, N))
        gap = np.where(g.random((n, N)) < gap_rate, g.uniform(0.05, 0.09, (n, N)), 0.0)
        body = g.normal(0.0, 0.008, (n, N))
        wick = np.abs(g.normal(0.0, 0.008, (n, N, 2)))
        volume = g.lognormal(np.log(1e6), 0.1, (n, N)) * np.where(gap > 0, 4.0, 1.0)
        return step, gap, body, wick, volume

    parts = list(draw(np.random.default_rng(seed), T, 0.001, 0.02))
    if cut is not None:
        for a, b in zip(parts, draw(np.random.default_rng(seed + 50), T - cut - 1, -0.004, 0.2),
                        strict=True):
            a[cut + 1:] = b
    step, gap, body, wick, volume = parts
    close = 50 * np.exp(np.cumsum(step + gap + body, axis=0))
    open_ = close * np.exp(-body)
    frames = {"open": open_, "close": close,
              "high": np.maximum(open_, close) * (1 + wick[..., 0]),
              "low": np.minimum(open_, close) * (1 - wick[..., 1]), "volume": volume}
    idx = pd.bdate_range("2018-01-01", periods=T)
    cols = [f"S{i:02d}" for i in range(N)]
    frames = {k: pd.DataFrame(v, idx, cols) for k, v in frames.items()}
    frames["close_raw"] = frames["close"].copy()
    clean, lock = swing.clean_bars(frames)
    bench = frames["close"].mean(axis=1).to_numpy()
    return swing.Bars.from_frames(clean, lock), np.ones((T, N), dtype=bool), bench


def test_later_data_do_not_change_earlier_trades():
    base = m.run_config(*bars(), OVER)
    assert len(base["trades"]) > 20
    for cut in (420, 555, 700):
        other = m.run_config(*bars(cut), OVER)
        for name in ("cash0", "cost", "held", "n_pos", "sel", "reveals"):
            pd.testing.assert_series_equal(base[name].iloc[:cut + 1], other[name].iloc[:cut + 1],
                                           check_names=False, obj=f"{name} cut {cut}")
        day = base["cash0"].index[cut].strftime("%Y-%m-%d")
        entries = [r["trades"].loc[r["trades"]["entry_date"] <= day, ["symbol", "entry_date"]]
                   .reset_index(drop=True) for r in (base, other)]
        pd.testing.assert_frame_equal(*entries)


def test_parts_match_the_research_code_and_the_cost_split_adds_up():
    b, members, bench = bars()
    theirs = swing.run_swing(b, members, bench, swing.load_params(OVER))
    ours = m.run_config(b, members, bench, OVER)
    np.testing.assert_allclose(ours["cash0"], theirs["ret_cash0"], atol=1e-15)
    np.testing.assert_allclose(ours["exposure_end"], theirs["exposure"], atol=1e-15)
    np.testing.assert_allclose(ours["sel"],
                               theirs["ret_bench_idle"]
                               - np.nan_to_num(np.r_[0.0, bench[1:] / bench[:-1] - 1]),
                               atol=1e-15)
    assert (ours["cost"] >= 0).all() and ours["cost"].sum() > 0
    # the daily cost, turned back into money, is every cost the simulator charged
    p = swing.load_params(OVER)
    orders = swing.build_orders(b, swing.features(b, members, bench, p), bench, p)
    sim = swing.simulate(b, p, orders)
    eq_prev = np.r_[1.0, np.cumprod(1 + sim["ret"])[:-1]]
    assert (ours["cost"] * eq_prev).sum() == pytest.approx(
        sum(q["costs"] for q in sim["trades"] + sim["open"]), rel=1e-12)
    free = m.run_config(b, members, bench, {**OVER, "cost_mult": 0.0})
    assert free["cost"].abs().max() == 0.0
    # a run without cost takes nearly the same trades: the daily cost explains the difference
    unexplained = free["cash0"] - ours["cash0"] - ours["cost"]
    assert abs(unexplained.sum()) < 0.1 * ours["cost"].sum()
    # money held overnight is exactly the positions rebuilt from the trades
    overnight = ours["held"]
    assert (ours["active"].sum(axis=1) - overnight).min() > -1e-9
    quiet = ours["active"].gt(0).sum(axis=1) == ours["n_pos"]      # no entry during the day
    np.testing.assert_allclose(ours["active"].sum(axis=1)[quiet], overnight[quiet], atol=1e-12)


def test_double_cost_is_the_same_path_with_the_cost_taken_twice():
    b, members, bench = bars()
    res = m.run_config(b, members, bench, OVER)
    path = m.path_of(res)
    np.testing.assert_allclose(path.gross - path.cost, res["cash0"], atol=1e-15)
    np.testing.assert_allclose(path.long, res["held"])
    assert path.reveals is not None and (path.reveals != "").any()


def test_grid_and_frozen_settings_are_the_published_ones():
    for u in m.UNIVERSES:
        assert m.frozen(u)["setups"] == ["S4"]
        assert m.adopted(u)["n_design_trials"] == 20
        assert len(m.ms.combos_of(m.ms.grid_for(m.adopted(u)["adopted"]))) == 81


def test_a_later_dividend_and_split_do_not_change_the_size_filter(monkeypatch):
    """The research loader, cut at an end date, on a fake store: 21 million dollars a day. A 10%
    dividend and a 4:1 split both come AFTER the end date; the dollars traded before it, and so
    the eligibility, must be the same as if neither had happened."""
    ms = m.ms
    idx = pd.bdate_range(m.CFG["store_start"], periods=500)
    names = [f"S{i}" for i in range(4)]
    rng = np.random.default_rng(2)
    end, div_day, split_day = 350, 380, 400

    def frame(events: bool, k: int) -> pd.DataFrame:
        price = 50 * np.exp(np.cumsum(np.random.default_rng(k).normal(0, 0.01, len(idx))))
        adjusted, traded = price.copy(), price.copy()
        if events:
            adjusted[:div_day] *= 0.9                   # dividend paid later
            traded[:split_day] *= 4                     # then four times as many shares
        return pd.DataFrame({"open": adjusted, "high": adjusted * 1.01, "low": adjusted * 0.99,
                             "close": adjusted, "close_raw": traded,
                             "volume": 21e6 / price}, idx)

    tickers = [*names, "SPY", "QQQ"]
    keys = {t: int(rng.integers(1_000_000)) for t in tickers}
    members = pd.DataFrame({"ticker": names, "start": idx[0], "end": pd.NaT})
    monkeypatch.setattr(ms.store, "list_daily", lambda *a, **k: tickers)
    monkeypatch.setattr(ms.store, "read_rates", lambda *a, **k: pd.Series(0.0, idx))
    monkeypatch.setattr(ms, "membership", lambda u: members)
    p = swing.load_params({"min_history": 60})
    out = []
    for events in (False, True):
        monkeypatch.setattr(ms.store, "read_daily_one",
                            lambda t, *a, _e=events, **k: frame(_e, keys[t]))
        c = ms.Ctx("sp500", str(idx[end].date()))
        elig = swing.features(c.b, c.members, c.bench_px, p)["elig"]
        out.append((c.b.D, elig))
    assert out[0][1][80:].all()
    np.testing.assert_allclose(out[0][0], out[1][0], rtol=1e-9)
    np.testing.assert_array_equal(out[0][1], out[1][1])
    # the earlier measure, adjusted close x volume, would have dropped them
    monkeypatch.setattr(ms.store, "dollar_volume", lambda close, close_raw, volume: close * volume)
    c = ms.Ctx("sp500", str(idx[end].date()))
    assert not swing.features(c.b, c.members, c.bench_px, p)["elig"][80:].any()
