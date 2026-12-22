"""Tests of the split-factor reconstruction (clarification C11), on synthetic data only.

PYTHONPATH=scripts/nl/data:. pytest -q scripts/nl/reimpl_mom_div
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import reimpl as R  # noqa: E402
import splits  # noqa: E402

DATES = pd.bdate_range("2000-01-03", "2024-12-31")
N_DEV = int((DATES <= pd.Timestamp("2021-12-31")).sum())


def store_like(events: dict[str, float], seed: int = 3):
    """Traded price and volume, and the three store columns a Yahoo-like source would give."""
    rng = np.random.default_rng(seed)
    n = len(DATES)
    price = 40.0 * np.exp(np.cumsum(rng.normal(0.0, 0.01, n)))
    shares = 100.0 * rng.integers(5_000, 50_000, n)
    after = np.ones(n)                                      # product of split ratios after t
    for day, ratio in events.items():
        after[DATES < pd.Timestamp(day)] *= ratio
    dividends = np.ones(n)                                  # quarterly, about 0.6 per cent
    for t in range(40, n, 63):
        dividends[:t] *= 1.0 - rng.uniform(0.0055, 0.0065)
    volume = np.round(shares * after).astype(np.float64)
    close = price / after * dividends
    return price, shares, after, close, price.copy(), volume    # close_raw is the traded price


def test_factor_of_splits_and_spin_off_adjustments_inside_and_after_the_period():
    events = {"2005-02-28": 2.0, "2010-07-02": 1.046, "2016-05-02": 3.0, "2023-06-01": 4.0}
    price, shares, after, close, raw, volume = store_like(events)
    res = splits.split_factor(DATES.to_numpy(), close, raw, volume[:N_DEV])
    np.testing.assert_allclose(res.factor, after[:N_DEV], rtol=1e-5)
    np.testing.assert_allclose(raw[:N_DEV] * volume[:N_DEV] / res.factor,
                               price[:N_DEV] * shares[:N_DEV], rtol=1e-4)
    assert not res.unresolved
    # dividends are steps of the same size as small adjustments and must not count
    inside = [e for e in res.events if pd.Timestamp(e["date"]) < DATES[N_DEV]]
    assert len(inside) == 3


def test_later_splits_do_not_change_the_traded_dollar_volume():
    """Look-ahead test: a split after day t changes the stored volume of t, not the result."""
    out = []
    for events in ({"2012-03-01": 2.0}, {"2012-03-01": 2.0, "2022-08-01": 5.0}):
        _, _, _, close, raw, volume = store_like(events)
        res = splits.split_factor(DATES.to_numpy(), close, raw, volume[:N_DEV])
        out.append((raw[:N_DEV] * volume[:N_DEV] / res.factor, raw[:N_DEV] * volume[:N_DEV]))
    np.testing.assert_allclose(out[0][0], out[1][0], rtol=1e-6)
    assert np.median(out[1][1] / out[0][1]) == pytest.approx(5.0)      # the stored product is not


def test_one_for_fifty_reverse_split_is_found():
    _, _, after, close, raw, volume = store_like({"2006-04-18": 2.0, "2020-04-23": 0.02})
    res = splits.split_factor(DATES.to_numpy(), close, raw, volume[:N_DEV])
    np.testing.assert_allclose(res.factor, after[:N_DEV], rtol=1e-3)


def test_liquidity_filter_takes_the_given_dollar_volume_and_nothing_later():
    dates = pd.bdate_range("2000-01-03", "2003-12-31")
    frames = {t: pd.DataFrame({"close": 50.0, "close_raw": 50.0, "volume": 2e6}, index=dates)
              for t in ("AAA", "BBB")}
    etf, rf = np.ones((len(dates), 4)), np.zeros(len(dates))
    dollars = pd.DataFrame({"AAA": 1e8, "BBB": 1e6}, index=dates)
    i = 600
    later = dollars.copy()
    later.iloc[i + 1:] = later.iloc[i + 1:].to_numpy()[:, ::-1]
    for d in (dollars, later):
        m = R.build_market(dates, frames, rf, etf, d)
        assert [m.tickers[k] for k in R.eligible(m, i, ["AAA", "BBB"])] == ["AAA"]
