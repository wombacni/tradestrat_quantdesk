# ruff: noqa: E501
"""crypto-r11: the bill on made-up prices with a known answer. No file of the store is opened."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r11_bill as r  # noqa: E402

T = pd.date_range("2021-01-01", "2021-07-01", freq="min", inclusive="left")
HALF = 0.0010  # half the spread: 10 bp


def bars(path: np.ndarray, seed: int = 1, per_minute: float = 0.4, half: float = HALF, inverse: bool = False) -> pd.DataFrame:
    """Single trades at the ask or the bid around `path` (log price of the money), summed to minutes; thin on purpose."""
    rng = np.random.default_rng(seed)
    buys, sells = rng.poisson(per_minute / 2, len(path)), rng.poisson(per_minute / 2, len(path))
    ask, bid = np.exp(path + half), np.exp(path - half)
    if inverse:  # quoted as money per dollar: who buys the money sells the base
        buys, sells, ask, bid = sells, buys, 1 / bid, 1 / ask
    d = pd.DataFrame({"vol": 10.0 * (buys + sells), "quote": 10.0 * (buys * ask + sells * bid), "n": buys + sells, "buy_vol": 10.0 * buys, "buy_quote": 10.0 * buys * ask}, index=T)
    return d[d.n > 0]


def mine(g: pd.DataFrame) -> pd.DataFrame:
    return g.loc["2021-01-08":"2021-06-18"]


@pytest.mark.parametrize("inverse", [False, True])
def test_bounce_alone_opens_no_gap(inverse):
    d = bars(np.zeros(len(T)), inverse=inverse)
    g = mine(r.gaps(d, inverse))
    assert np.isfinite(g.to_numpy()).mean() > 0.8
    assert r.level(g, 0.5) < 2 * HALF / 4 and r.level(g, 0.8) < 2 * HALF / 4
    assert r.spread(r.weekend(d), inverse).median() == pytest.approx(2 * HALF, rel=0.01)


@pytest.mark.parametrize("inverse", [False, True])
def test_gap_put_in_by_hand_comes_back(inverse):
    days, close = r.spans()
    path = np.zeros(len(T))
    for c in close:
        path[(T >= c) & (T < c + pd.Timedelta("2D"))] = 0.0080
    g = mine(r.gaps(bars(path, inverse=inverse), inverse))
    assert np.nanmedian(g) == pytest.approx(0.0080, abs=0.0003)


def test_closing_hour_follows_daylight_saving():
    days, close = r.spans()
    at = dict(zip(days.strftime("%Y-%m-%d"), close.strftime("%H:%M"), strict=True))
    assert at["2021-01-08"] == "22:00" and at["2021-06-04"] == "21:00" and (days.day_of_week == 4).all()


def frame(x):
    return pd.DataFrame(np.full((3, 2), x))


def test_split_takes_away_usdt_and_group_news():
    names = r.LARGE + ["USDTTRY", "USDTBRL", "USDTZAR"] + r.DOLLARS
    usdt = {p: frame(0.01) for p in names}
    assert all(np.allclose(v, 0) for v in r.split(usdt).values())  # USDT alone: nothing to act on
    news = {p: frame(0.01 if p in r.LARGE else 0.0) for p in names}
    assert all(np.allclose(r.split(news)[p], 0) for p in names if p != "USDCUSDT")  # news for the large group
    own = {p: frame(0.02 if p == "USDTBRL" else 0.0) for p in names}
    got = r.split(own)
    assert np.allclose(got["USDTBRL"], 0.02) and np.allclose(got["EURUSDT"], 0)


def test_later_prices_do_not_matter():
    rng = np.random.default_rng(3)
    d = bars(np.cumsum(rng.normal(0, 1e-4, len(T))), seed=4)
    cut = pd.Timestamp("2021-03-21 20:00")  # a Sunday
    a, b = r.gaps(d, False), r.gaps(d[d.index < cut], False)
    pd.testing.assert_frame_equal(a.loc["2021-01-08":"2021-03-19"], b.loc["2021-01-08":"2021-03-19"])
