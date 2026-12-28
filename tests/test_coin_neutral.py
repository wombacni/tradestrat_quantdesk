# ruff: noqa: E501, F403, F405
"""Books on perpetuals: no look-ahead, neutrality, costs, and the guard before the locked years."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts/research/neutral"))
import crypto_books as cb  # noqa: E402
import crypto_signals as cs  # noqa: E402


def panel(n=30, days=260, seed=1):
    rng = np.random.default_rng(seed)
    ix = pd.date_range("2022-01-01", periods=days, freq="D")
    cols = [f"C{i}" for i in range(n)]
    f = lambda a: pd.DataFrame(a, ix, cols)  # noqa: E731
    c = f(np.exp(np.cumsum(rng.normal(0, .04, (days, 1)) + rng.normal(0, .03, (days, n)), axis=0)))
    q = f(np.exp(rng.normal(18, .3, (days, n))))
    fund = f(rng.normal(1e-4, 3e-4, (days, n)))
    return {"close": c, "fill": c.shift(-1), "fill_last": c * (1 + rng.normal(0, .002, (days, n))), "quote": q,
            "buy": q * rng.uniform(.4, .6, (days, n)), "funding_day": fund, "funding_held": fund.shift(-1).fillna(0),
            "hs": f(np.full((days, n), 3e-4)), "oi": f(np.exp(rng.normal(10, .1, (days, n)))),
            "ls_all": f(np.exp(rng.normal(0, .2, (days, n)))), "ls_top": f(np.exp(rng.normal(0, .2, (days, n))))}


def test_later_values_do_not_move_earlier_weights():
    P = panel()
    cut = P["close"].index[200]
    Q = {k: v.copy() for k, v in P.items()}
    rng = np.random.default_rng(2)
    for v in Q.values():
        v.loc[cut:] *= np.exp(rng.normal(0, .5, v.loc[cut:].shape))
    a, b = cb.raw_weights(P)[0], cb.raw_weights(Q)[0]
    for k in a:
        x, y = cb.scaled(a[k], P, cs.returns(P)), cb.scaled(b[k], Q, cs.returns(Q))
        before = x.index[:200]
        assert x.loc[before].abs().to_numpy().sum() > 0
        np.testing.assert_allclose(x.loc[before], y.loc[before], atol=1e-12)


def test_neutral_book_has_no_money_and_no_beta():
    P = panel()
    _, ok, _, beta, _ = cs.signals(P)
    w = cb.raw_weights(P)[0]["neutral"].iloc[150:]
    assert np.allclose(w.sum(axis=1), 0, atol=1e-9)
    assert np.allclose((w * beta.iloc[150:]).where(ok.iloc[150:]).sum(axis=1), 0, atol=1e-9)
    assert np.allclose(w.abs().sum(axis=1), 1)


def test_costs_and_funding_are_charged():
    P = panel()
    w = pd.DataFrame(0.0, P["close"].index, P["close"].columns)
    w.iloc[100:, 0] = 1.0
    b = cs.book(w, P, cs.returns(P))
    assert b.cost.iloc[100] == pytest.approx(8e-4)
    assert b.cost.iloc[101:].abs().max() == 0
    assert b.funding.iloc[120] == pytest.approx(-P["funding_held"].iloc[120, 0])


def test_raw_reader_refuses_locked_days_without_plan_and_read(monkeypatch, tmp_path):
    monkeypatch.setenv("QUANTDESK_STORE", str(tmp_path))
    import crypto_raw
    base = tmp_path / "docs/research/next-level"
    (base / "prereg").mkdir(parents=True)
    (base / "prereg/frozen.csv").write_text("id\ncoin_neutral,x\n")
    (base / "locked_reads.csv").write_text("timestamp,id,kind\n")
    monkeypatch.setattr(crypto_raw, "ROOT", tmp_path)
    crypto_raw.guard("2025-01-01")
    with pytest.raises(SystemExit):
        crypto_raw.guard("2025-06-01")
