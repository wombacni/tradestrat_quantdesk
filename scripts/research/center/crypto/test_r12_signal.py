"""crypto-r12: the signal knows nothing later, the hours follow New York's clock, the split is freed
of the whole gain and of beta, and a group put in by hand is found while a pure walk shows none."""

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_signal as s
import r12_split as split


def world(push=0.0, seed=1, n=60, days=200, last=None):
    """A market, coins with different betas, and, if wanted, coins whose America hours drift
    (`push` of an hourly swing) while their other hours take the same away."""
    rng = np.random.default_rng(seed)
    hours = pd.date_range("2021-01-01", periods=days * 24, freq="h")
    market = rng.normal(0, 0.004, len(hours)) + 0.002 * s.window(hours)
    beta = rng.uniform(0.5, 1.5, n)
    g = beta[:, None] * market + rng.normal(0, 0.01, (n, len(hours)))
    trait = rng.normal(0, 1, n)[:, None]
    us = s.window(hours)
    g += push * 0.01 * trait * (us - (~us) * 0.5)
    close = np.exp(np.cumsum(g, axis=1))
    quote = np.full(close.shape, 1e6)
    if last is not None:
        close[:, last:] *= rng.uniform(0.5, 2, close[:, last:].shape)
    d = pd.date_range("2021-01-02", periods=days, freq="D")
    names = [f"C{i}USDT/C{i}/0" for i in range(n)]

    def table(x):
        return pd.DataFrame(x.T, index=d, columns=names)

    c = table(close[:, 23::24])
    one = pd.DataFrame(1.0, index=d, columns=names)
    panel = dict(close=c, quote=one * 2.4e7, buy=one * 1.2e7, funding_day=one * 1e-4, hs=one * 2e-4)
    panel |= dict(oi=one, ls_all=one, ls_top=one)
    return s.World(hours, close, quote, panel)


def test_america_follows_daylight_saving():
    h = pd.date_range("2021-01-04", periods=24, freq="h")
    assert list(h[s.window(h)].hour) == list(range(14, 22))
    h = pd.date_range("2021-07-05", periods=24, freq="h")
    assert list(h[s.window(h)].hour) == list(range(13, 21))


def test_windows_cover_the_week():
    h = pd.date_range("2021-06-07", periods=168, freq="h")
    assert sum(s.window(h, k).sum() for k in (1, 9, 17)) == 168


def test_a_week_is_the_168_hours_before():
    x = np.arange(24 * 10, dtype=float)[None]
    assert s.week_sums(x)[0, 8] == x[0, 24:192].sum()
    assert np.isnan(s.week_sums(x)[0, 6])


def test_nothing_later_is_known():
    at = 150
    a, b = world(), world(last=at * 24)
    np.testing.assert_allclose(a.signal()[: at], b.signal()[: at])
    assert np.nanmax(np.abs(a.signal()[at] - b.signal()[at])) > 0.1


def test_freed_of_whole_gain_and_beta():
    w = world()
    sig = w.signal()
    d = 120
    unit = w.sd[d] * 7**0.5
    assert abs(sig[d] @ (w.whole[d] / unit)) < 1e-8
    assert abs(sig[d] @ (w.beta[d] / unit)) < 1e-8


@pytest.mark.parametrize("push,low,high", [(0.0, -0.05, 0.05), (0.06, 0.1, 0.9)])
def test_group_found_only_where_it_is(push, low, high):
    w = world(push=push, days=400)
    x = w.signal()
    assert low < np.nanmean(split.link(x, split.later(x, 7))) < high


def test_link_is_a_rank_link():
    x = np.array([[1.0, 2, 3, 40, np.nan]])
    assert split.link(x, x**3, 3)[0] == pytest.approx(1)
    assert split.link(x, -x, 3)[0] == pytest.approx(-1)
