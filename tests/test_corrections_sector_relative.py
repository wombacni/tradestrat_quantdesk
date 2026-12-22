"""Corrected sector-relative books: same positions as the original rules, weights as shares of the
book's value, cost on real trades only, and no use of later data. Synthetic data, no store."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk.strategies import sector_relative as sr

_path = Path(__file__).resolve().parents[1] / "scripts" / "corrections" / "sector_relative.py"
_spec = importlib.util.spec_from_file_location("corrections_sector_relative", _path)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

T, N, G = 640, 120, 3          # 40 names a sector, so that the narrow rules hold something
ETFS = ["E0", "E1", "E2"]


def panel(seed: int = 0, cut: int | None = None):
    """Prices of N stocks, SPY and three sector funds; after row ``cut`` everything is different."""
    rng = np.random.default_rng(seed)
    r = rng.normal(0.0003, 0.015, (T, N + 1 + G))
    gap = rng.random((T, N)) < 0.01
    dv = rng.lognormal(10, 0.5, (T, N))
    if cut is not None:
        other = np.random.default_rng(seed + 100)
        r[cut + 1:] = other.normal(-0.001, 0.05, (T - cut - 1, N + 1 + G))
        gap[cut + 1:] = other.random((T - cut - 1, N)) < 0.2
        dv[cut + 1:] = other.lognormal(12, 1.0, (T - cut - 1, N))
    px = 50 * np.exp(np.cumsum(r, axis=0))
    return px[:, :N], px[:, N], px[:, N + 1:], gap, dv


def ctx(seed: int = 0, cut: int | None = None):
    """A research context as ``research_sector_relative.Ctx`` builds it, from synthetic data."""
    C, spy, E, gap, dv = panel(seed, cut)
    c = m.rsr.Ctx.__new__(m.rsr.Ctx)
    c.idx = pd.bdate_range("2018-01-01", periods=T)
    c.cols = [f"S{i:02d}" for i in range(N)]
    c.C, c.spy, c.E, c.gap, c.dv = C, spy, E, gap, dv
    c.T, c.N = C.shape
    c.elig = np.ones((T, N), dtype=bool)
    c.labels = np.repeat(np.arange(G), N // G)
    c.etfs = ETFS
    c.etf_idx_static = c.labels.copy()
    px = pd.DataFrame(np.column_stack([C, spy]), c.idx, [*c.cols, "SPY"])
    c.rets_cols = list(px.columns)
    c.rets = px.pct_change(fill_method=None)
    c.rets_all = pd.concat([c.rets, pd.DataFrame(E, c.idx, ETFS).pct_change(fill_method=None)],
                           axis=1)
    c.rows = sr.month_end_rows(c.idx)
    c._panel, c._sig = {}, {}
    return c


def params(cand: str) -> dict:
    spec = m.CFG["candidates"][cand]
    first = m.rsr.combos_of(spec["grid"])[0]
    out = {**spec["fixed"], **first}
    if cand == "a1":
        out["q"] = 0.2
    if cand == "b1":
        out["hedge"] = True
    if cand == "a2":
        out["theta"] = 1.5
    return out


@pytest.mark.parametrize("cand", m.CANDS)
def test_later_data_do_not_change_earlier_positions(cand):
    rf = pd.Series(0.0001, ctx().idx)
    base = m.book(ctx(), cand, params(cand), 1, rf)
    assert base.exposure.sum() > 0 and base.cost.sum() > 0
    for cut in (350, 431, 560):
        other = m.book(ctx(cut=cut), cand, params(cand), 1, rf)
        for name in ("gross", "cost", "long", "exposure", "n_pos"):
            a, b = getattr(base, name), getattr(other, name)
            np.testing.assert_allclose(a.iloc[:cut + 1], b.iloc[:cut + 1], atol=1e-12,
                                       err_msg=f"{cand} {name} cut {cut}")


def test_weights_are_the_original_ones_divided_by_the_book_value():
    C, *_ = panel()
    rows = np.array([10, 40, 70, 100])
    tg = np.zeros((4, N))
    tg[0, :5], tg[1, 3:9], tg[2, :4], tg[2, 10:14] = 0.2, 1 / 6, 0.125, -0.125
    old = sr.hold_weights(C, rows, tg, 1)                  # share-like weights on capital 1
    rets = np.vstack([np.zeros(N), C[1:] / C[:-1] - 1])
    out = m.replay(rets, C, rows, tg, 1, np.zeros(T), np.ones(T), cost=0.0, borrow=0.0)
    for j, r in enumerate(rows):
        e = r + 1
        end = rows[j + 1] + 1 if j + 1 < len(rows) else T - 1
        value = 1.0 + (old[e:end] - tg[j]).sum(axis=1)     # book value per 1 at the rebalance
        np.testing.assert_allclose(out["held"][e + 1:end + 1], old[e:end] / value[:, None],
                                   atol=1e-10)


def test_cost_is_paid_on_real_trades_only():
    C, *_ = panel()
    rows = np.array([10, 40])
    tg = np.zeros((2, N))
    tg[:, :10] = 0.1
    rets = np.vstack([np.zeros(N), C[1:] / C[:-1] - 1])
    out = m.replay(rets, C, rows, tg, 1, np.zeros(T), np.ones(T), cost=0.0005, borrow=0.0)
    assert np.nonzero(out["cost"])[0].tolist() == [11, 41]
    drifted = out["held"][41] * (1 + rets[41]) / (1 + out["gross"][41])
    np.testing.assert_allclose(out["cost"][41], 0.0005 * np.abs(tg[1] - drifted).sum(), rtol=1e-9)
    assert abs(out["cost"][11] - 0.0005) < 1e-12


def test_event_book_takes_the_same_trades_as_the_rule():
    c = ctx()
    p = params("a2")
    pan = c.panel()
    z, crash = sr.a2_signals(c.C, pan["ok"], c.labels, p)
    gap = np.zeros_like(c.gap)
    rule = sr.a2_simulate(c.C, c.E, z, crash, gap, pan["ok"], c.etf_idx_static, p, 1)
    events = m.event_rows(c.C, c.E, z, crash, gap, pan["ok"], c.etf_idx_static, p, 1)
    out = m.replay_events(c.rets[c.cols].to_numpy(), c.rets_all[ETFS].to_numpy(), events,
                          p["pos_size"], np.zeros(T), np.ones(T), borrow=0.0)
    held = np.vstack([out["held"][1:, :N], np.zeros(N)])   # weights at each close
    assert (rule[:, :N] > 0).sum() > 20
    np.testing.assert_array_equal(held[:-1] > 0, rule[:-1, :N] > 0)
    entries = [t for t, e in enumerate(events) if e["in"]]
    for t in entries[:20]:
        for i, _ in events[t]["in"]:
            assert held[t, i] == pytest.approx(p["pos_size"])
    quiet = [t for t, e in enumerate(events) if not e["in"] and not e["out"]]
    assert np.all(out["cost"][quiet] == 0.0)


def test_a_dividend_paid_later_does_not_change_the_size_filter(tmp_path, monkeypatch):
    """The research panel on a fake store: 21 million dollars a day, just above the floor. A 10%
    dividend paid later lowers the adjusted close of all earlier days; eligibility and the traded
    value used by the turnover condition of those days must not move."""
    st = m.rsr.st
    idx = pd.bdate_range("2001-01-01", periods=400)
    names = [f"S{i}" for i in range(6)]
    tickers = [*names, *sr.SECTOR_ETF.values(), "SPY", "^VIX"]
    rng = np.random.default_rng(5)
    traded = pd.DataFrame(50 * np.exp(np.cumsum(rng.normal(0, 0.01, (len(idx), len(tickers))),
                                                axis=0)), idx, tickers)
    ex_day = 300

    def read(adjusted):
        def daily(cols=None, start=None, fields=("close",), *a, **k):
            every = {"open": adjusted, "close": adjusted, "close_raw": traded,
                     "volume": 21e6 / traded}
            return {f: every[f][list(cols)] for f in fields}
        return daily

    later = traded.copy()
    later.iloc[:ex_day] *= 0.9
    members = pd.DataFrame({"ticker": names, "start": idx[0], "end": pd.NaT})
    pd.DataFrame({"ticker": names, "sector": next(iter(sr.SECTOR_ETF))}) \
        .to_csv(tmp_path / "universe.csv", index=False)
    monkeypatch.setattr(st, "read_membership", lambda *a, **k: members)
    monkeypatch.setattr(st, "members_on", lambda *a, **k: names)
    monkeypatch.setattr(st, "list_daily", lambda *a, **k: tickers)
    monkeypatch.setattr(st, "meta_dir", lambda *a, **k: tmp_path)
    out = []
    for i, adjusted in enumerate((traded, later)):
        monkeypatch.setattr(st, "read_daily", read(adjusted))
        monkeypatch.setattr(m.rsr, "CACHE", tmp_path / str(i))
        out.append(m.rsr.Ctx())
    assert out[0].elig[60:ex_day].all()
    np.testing.assert_array_equal(out[0].elig, out[1].elig)
    np.testing.assert_allclose(out[0].dv, out[1].dv, rtol=1e-12)
    # the earlier measure, adjusted close x volume, would have dropped every one of those days
    monkeypatch.setattr(st, "dollar_volume", lambda close, close_raw, volume: close * volume)
    monkeypatch.setattr(m.rsr, "CACHE", tmp_path / "earlier")
    assert not m.rsr.Ctx().elig[60:ex_day - 60].any()
