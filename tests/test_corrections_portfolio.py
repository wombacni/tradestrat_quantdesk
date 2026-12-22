"""The corrected strategy books (scripts/corrections/portfolio.py) on synthetic parts, no store."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
for p in (ROOT / "scripts", ROOT / "scripts" / "corrections"):
    sys.path.insert(0, str(p))

import portfolio as P  # noqa: E402

from quantdesk import evidence as ev  # noqa: E402

KEYS = ["mom_ndx", "mom_sp", "etf_rev", "dax_orb", "pairs"]
DAYS = pd.bdate_range("2012-01-02", "2016-12-30")


@pytest.fixture(autouse=True)
def flat_rates(monkeypatch):
    rates = pd.Series(2.0, index=pd.bdate_range("2010-01-01", "2018-01-01"))
    monkeypatch.setattr(ev.store, "read_rates", lambda *a, **k: rates)


def make_part(seed, vol, days=DAYS):
    rng = np.random.default_rng(seed)
    n = len(days)
    expo = pd.Series((rng.random(n) < 0.7).astype(float), index=days)
    gross = pd.Series(rng.normal(0.0003, vol, n), index=days) * expo
    cost = expo.diff().abs().fillna(0.0) * 5e-4
    return ev.BookPath(gross, cost, expo.copy(), expo, expo.copy())


def make_parts(vols=(0.02, 0.015, 0.006, 0.008, 0.001)):
    parts = {k: make_part(i, v) for i, (k, v) in enumerate(zip(KEYS, vols, strict=True))}
    return parts, {k: pd.Series(1, index=DAYS) for k in KEYS}


def cut_after(path, when):
    """The same path with every number after ``when`` replaced."""
    late = path.index > when
    g = path.gross.copy()
    g[late] = -g[late] * 3 + 0.01
    one = pd.Series(1.0, index=path.index)
    long = path.long.where(~late, one)
    expo = path.exposure.where(~late, one)
    return ev.BookPath(g, path.cost.where(~late, 0.002), long, expo, path.n_pos.where(~late, one))


def test_book_is_the_weighted_parts_less_rebalancing_cost_and_double_cost():
    parts, oos = make_parts()
    bk = P.build_book(parts, oos, "P2")          # raises when the identity is off by > 1e-9
    path, W = bk["path"], bk["weights"]
    R = pd.DataFrame({k: parts[k].ret() for k in KEYS}).reindex(path.index)
    want = (W * R).sum(axis=1) - bk["turnover"] * 5e-4
    assert float((path.ret() - want).abs().max()) < 1e-12
    np.testing.assert_allclose(W.sum(axis=1), 1.0)
    # double cost doubles the parts' costs and the rebalancing cost
    part_cost = sum(W[k] * parts[k].cost.reindex(path.index) for k in KEYS)
    np.testing.assert_allclose(path.ret() - path.ret(2.0), part_cost + bk["turnover"] * 5e-4,
                               atol=1e-15)


def test_weights_and_path_ignore_later_data():
    parts, oos = make_parts()
    base = P.build_book(parts, oos, "P2")
    when = pd.Timestamp("2015-06-15")
    other = P.build_book({k: cut_after(p, when) for k, p in parts.items()}, oos, "P2")
    pd.testing.assert_series_equal(base["path"].ret().loc[:when], other["path"].ret().loc[:when])
    pd.testing.assert_frame_equal(base["weights"].loc[:when], other["weights"].loc[:when])


def test_weights_do_not_use_the_decision_day():
    parts, oos = make_parts()
    d = P.pf.month_ends(DAYS)[20]
    before = DAYS[DAYS.get_loc(d) - 1]
    other = {k: cut_after(p, before) if k == "mom_ndx" else p for k, p in parts.items()}

    def target(ps, lag):
        R = P.part_matrix(ps, oos, lambda p: p.ret())
        E = P.part_matrix(ps, oos, lambda p: p.exposure)
        return P.month_targets(R, E, "P2", lag=lag)[0].loc[d]

    pd.testing.assert_series_equal(target(parts, 1), target(other, 1))
    assert not np.allclose(target(parts, 0), target(other, 0))


def test_a_part_that_did_not_trade_for_a_year_gets_no_weight():
    parts, oos = make_parts()
    zero = pd.Series(0.0, index=DAYS)
    parts["pairs"] = ev.BookPath(zero.copy(), zero.copy(), zero.copy(), zero.copy(), zero.copy())
    R = P.part_matrix(parts, oos, lambda p: p.ret())
    E = P.part_matrix(parts, oos, lambda p: p.exposure)
    T, dropped = P.month_targets(R, E, "P2")
    assert dropped > 0 and (T["pairs"] == 0).all()
    np.testing.assert_allclose(T.sum(axis=1)[T.sum(axis=1) > 0], 1.0)


def test_days_without_a_session_move_into_the_next_session():
    days = pd.DatetimeIndex(["2024-01-02", "2024-01-03", "2024-01-04", "2024-01-08"])
    sessions = pd.DatetimeIndex(["2024-01-02", "2024-01-04", "2024-01-05", "2024-01-08"])
    s = lambda *v: pd.Series(v, index=days, dtype=float)  # noqa: E731
    path = ev.BookPath(s(0.01, 0.02, 0.03, -0.01), s(0.001, 0.002, 0.003, 0.0),
                       s(0, 0, 0, 0), s(1, 0, 1, 1), s(1, 0, 1, 1))
    out, flags = P.on_sessions(path, pd.Series(1, index=days), sessions)
    assert list(out.index) == list(sessions)
    np.testing.assert_allclose(out.gross, [0.01, 1.02 * 1.03 - 1, 0.0, -0.01])
    np.testing.assert_allclose(out.cost, [0.001, 0.005, 0.0, 0.0])
    np.testing.assert_allclose(out.exposure, [1, 1, 0, 1])
    assert flags.tolist() == [1, 1, 1, 1]
