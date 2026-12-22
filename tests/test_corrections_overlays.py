"""Corrected VIX overlays: the share is applied to the whole base book, and neither the share nor
the yearly choice uses later data. Synthetic data, no store."""

from __future__ import annotations

import importlib.util
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

from quantdesk import evidence as ev

_path = Path(__file__).resolve().parents[1] / "scripts" / "corrections" / "overlays.py"
_spec = importlib.util.spec_from_file_location("corrections_overlays", _path)
m = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(m)

IDX = pd.bdate_range("2004-01-01", "2016-12-30")
CUTS = ("2009-03-13", "2012-07-02", "2015-11-20")


def data(cut: str | None = None, seed: int = 1):
    """A VIX panel and base returns; after ``cut`` everything is different."""
    rng = np.random.default_rng(seed)
    n = len(IDX)
    vix = 18 * np.exp(pd.Series(rng.normal(0, 0.06, n)).ewm(alpha=0.05).mean().to_numpy() * 6)
    ratio = 1 + 0.12 * np.sin(np.arange(n) / 37) + rng.normal(0, 0.03, n)
    ret = rng.normal(0.0004, 0.01, n) * (1 + np.abs(np.sin(np.arange(n) / 90)))
    if cut is not None:
        after = IDX > pd.Timestamp(cut)
        other = np.random.default_rng(seed + 9)
        vix = np.where(after, other.uniform(9, 80, n), vix)
        ratio = np.where(after, other.uniform(0.7, 1.4, n), ratio)
        ret = np.where(after, other.normal(-0.002, 0.04, n), ret)
    panel = pd.DataFrame({"spy": 100.0, "vix": vix, "vix3m": vix / ratio}, index=IDX)
    return panel, pd.Series(ret, IDX)


def combos(rule):
    return m.rv.grid_combos(m.CFG["overlays"][rule]["grid"])


@pytest.mark.parametrize("rule", m.RULES)
def test_later_data_do_not_change_the_share_held(rule):
    panel, ret = data()
    for cut in CUTS:
        panel2, ret2 = data(cut)
        for c in combos(rule):
            a = m.multiplier(rule, c, panel, ret)
            b = m.multiplier(rule, c, panel2, ret2)
            upto = IDX[IDX <= pd.Timestamp(cut)]
            after = IDX[len(upto):][:1]        # the day after the cut: decided before the cut
            pd.testing.assert_series_equal(a.loc[upto.append(after)], b.loc[upto.append(after)])
            assert (a <= 1).all() and (a >= 0).all()
        assert (m.multiplier(rule, combos(rule)[0], panel, ret) < 1).any()


@pytest.mark.parametrize("rule", m.RULES)
def test_the_share_reacts_one_day_after_the_data(rule):
    panel, ret = data()
    c = combos(rule)[0]
    a = m.multiplier(rule, c, panel, ret, lag=1)
    b = m.multiplier(rule, c, panel, ret, lag=0)
    np.testing.assert_allclose(a.iloc[600:], b.shift(1).iloc[600:])


@pytest.mark.parametrize("rule", m.RULES)
def test_later_data_do_not_change_earlier_yearly_choices(rule):
    def rets(cut):
        panel, ret = data(cut)
        out = {}
        for c in combos(rule):
            out[m.va.combo_key(c)] = {
                s: ret * m.multiplier(rule, c, panel, ret + i * 1e-4)
                for i, s in enumerate(m.TARGETS)}
        return out

    base = m.pooled_choice(rule, rets(None))
    for cut in CUTS[1:]:
        other = m.pooled_choice(rule, rets(cut))
        early = [(f["year"], f["params"]) for f in base["folds"] if f["year"] <= int(cut[:4])]
        assert early == [(f["year"], f["params"]) for f in other["folds"]][:len(early)]


def test_the_whole_base_book_is_scaled_and_changes_cost_five_bp():
    idx = IDX[:6]

    def s(v):
        return pd.Series(v, idx, dtype=float)

    base = ev.BookPath(s([0.01] * 6), s([0.001, 0, 0.002, 0, 0, 0]), s([0.8] * 6), s([1.2] * 6),
                       s([3] * 6), pd.Series(["", "A", "", "", "", ""], idx))
    share = s([1, 1, 0.5, 0.5, 0, 1])
    p = m.scaled(base, share)
    np.testing.assert_allclose(p.gross, 0.01 * share)
    np.testing.assert_allclose(p.long, 0.8 * share)
    np.testing.assert_allclose(p.exposure, 1.2 * share)
    np.testing.assert_allclose(p.cost, [0.001, 0, 0.001 + 0.00025, 0, 0.00025, 0.0005])
    assert p.n_pos.tolist() == [3, 3, 3, 3, 0, 3]
    assert p.reveals.tolist() == base.reveals.tolist()
    assert m.OV == pytest.approx(0.0005)


def test_stitch_uses_the_yearly_choice_then_the_frozen_one():
    share = {"a": pd.Series(0.25, IDX), "b": pd.Series(0.75, IDX), "f": pd.Series(1.0, IDX)}
    folds = [{"key": k, "start": pd.Timestamp(f"{y}-01-01"), "end": pd.Timestamp(f"{y + 1}-01-01")}
             for y, k in zip(range(2010, 2022), "ab" * 6, strict=True)]
    out = m.stitch({k: v.reindex(IDX.union(pd.bdate_range("2017-01-02", "2022-06-30")),
                                 fill_value=v.iloc[0]) for k, v in share.items()}, folds, "f")
    assert out.loc["2010"].eq(0.25).all() and out.loc["2011"].eq(0.75).all()
    assert out.loc["2022"].eq(1.0).all() and out.index.is_monotonic_increasing
    assert not out.index.has_duplicates
