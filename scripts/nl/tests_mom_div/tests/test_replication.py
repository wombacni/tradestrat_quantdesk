"""The French sets on made-up tables only."""

import numpy as np
import pandas as pd
import pytest
import replication as rep

CELLS = list(rep.ME5_CELLS)


def tables(months=4, seed=None):
    index = pd.date_range("2000-01-31", periods=months, freq="ME", name="date")
    if seed is None:
        returns = pd.DataFrame([[0.01 * (k + 1) for k in range(5)]] * months, index=index,
                               columns=CELLS)
        firms = pd.DataFrame(1.0, index=index, columns=CELLS)
        size = pd.DataFrame(100.0, index=index, columns=CELLS)
    else:
        rng = np.random.default_rng(seed)
        returns, firms, size = (pd.DataFrame(rng.uniform(lo, hi, (months, 5)), index=index,
                                             columns=CELLS)
                                for lo, hi in ((-0.05, 0.05), (10, 100), (100, 1000)))
    return returns, firms.copy(), size.copy()


def test_weights_are_size_times_number_of_the_month_before():
    returns, firms, size = tables()
    firms.iloc[0] = [1, 1, 1, 1, 4]          # weights for month 2
    size.iloc[0] = [100, 100, 100, 100, 150]  # last cell: 600 of 1000
    out = rep.winners_minus_big(returns, firms, size)
    assert out.index.tolist() == returns.index[1:].tolist()  # first month lost
    market = (100 * (0.01 + 0.02 + 0.03 + 0.04) + 600 * 0.05) / 1000
    assert out.iloc[0] == pytest.approx(0.05 - market)
    assert out.iloc[1] == pytest.approx(0.05 - 0.03)          # equal weights again


def test_a_cell_without_firms_has_no_weight():
    returns, firms, size = tables()
    firms.iloc[0, 0], size.iloc[0, 0] = 0, np.nan
    returns.iloc[1, 0] = np.nan
    out = rep.winners_minus_big(returns, firms, size)
    assert out.iloc[0] == pytest.approx(0.05 - (0.02 + 0.03 + 0.04 + 0.05) / 4)


def test_missing_months_are_refused():
    returns, firms, size = tables()
    keep = [0, 1, 3]
    with pytest.raises(ValueError, match="months are missing"):
        rep.winners_minus_big(returns.iloc[keep], firms.iloc[keep], size.iloc[keep])


def test_months_are_stamped_with_their_last_weekday():
    index = pd.DatetimeIndex(["2021-01-31", "2021-07-31", "2021-12-31", "2022-04-30"])
    assert rep.last_weekday(index).strftime("%Y-%m-%d").tolist() == [
        "2021-01-29", "2021-07-30", "2021-12-31", "2022-04-29"]


def test_the_set_is_the_equal_mean_of_its_regions():
    parts = {name: tables(months=6, seed=k) for k, name in enumerate("abc")}
    out = rep.set_series(parts)
    singles = [rep.winners_minus_big(*three) for three in parts.values()]
    assert out.to_numpy() == pytest.approx((sum(singles) / 3).to_numpy())
    assert len(out) == 5 and (out.index.day_of_week < 5).all()
    parts["a"] = tuple(t.iloc[1:] for t in parts["a"])
    with pytest.raises(ValueError, match="different months"):
        rep.set_series(parts)


def test_panel_data_holds_the_series_and_levels():
    series = rep.set_series({"us": tables(months=5, seed=9)})
    data = rep.panel_data(series)
    levels = data["prices"][rep.SERIES]
    assert levels.pct_change().iloc[1:].tolist() == pytest.approx(series.iloc[1:].tolist())
    assert (data["rf"] == 0).all()
    pd.testing.assert_series_equal(data["extra"]["series"][rep.SERIES], series)
