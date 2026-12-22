"""Hand-calculated checks of ``reimpl.py`` on toy prices, and one real January in dollar terms.

Run: ``pytest -q scripts/nl/reimpl_muni_cef_january/test_reimpl.py`` (``-s`` shows the ledger).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))

import reimpl as R  # noqa: E402

RF = 0.0001


def test_eligibility_edges_and_no_look_ahead():
    days = pd.bdate_range("2006-01-02", periods=300)
    names = ["N250", "N249", "P500", "P499", "DVLOW", "WIN60", "WIN31", "AFTER", "GONE"]
    raw = pd.DataFrame(10.0, index=days, columns=names)
    vol = pd.DataFrame(100_000.0, index=days, columns=names)
    s = 279  # signal day = F_in - 1
    raw.iloc[: s - 250, 0] = np.nan  # 251 closes through s: 250 returns
    raw.iloc[: s - 249, 1] = np.nan  # 250 closes: 249 returns
    raw["P500"], raw["P499"] = 5.0, 4.99
    vol["P499"] = 1_000_000.0
    vol["DVLOW"] = 49_999.0  # 499,990 USD
    first = s - 59  # first of the 60 sessions through s
    vol.iloc[:first, 5] = 0.0
    vol.iloc[first: first + 30, 5] = 40_000.0  # 30 days 400,000 and 30 days 600,000
    vol.iloc[first + 30:, 5] = 60_000.0
    vol.iloc[:first, 6] = 10_000_000.0
    vol.iloc[first: first + 31, 6] = 40_000.0  # 31 days 400,000, 29 days 600,000
    vol.iloc[first + 31:, 6] = 60_000.0
    vol.iloc[: s + 1, 7] = 1.0  # liquid only after the signal day
    raw.iloc[s:, 8] = np.nan
    table = R.eligibility(raw.copy(), raw, vol, days[s])
    assert table.loc["N250", "n_returns"] == 250 and table.loc["N249", "n_returns"] == 249
    assert table.loc["P500", "dollar_volume"] == 500_000.0
    assert table.loc["WIN60", "dollar_volume"] == 500_000.0
    assert table.loc["WIN31", "dollar_volume"] == 400_000.0
    assert sorted(table.index[table["eligible"]]) == ["N250", "P500", "WIN60"]


def test_losers_odd_n_ties_and_missing_base():
    base, signal = pd.Timestamp("2006-12-29"), pd.Timestamp("2007-12-28")
    raw = pd.DataFrame({"A": [10.0, 9.0], "B": [20.0, 19.0], "C": [40.0, 38.0],
                        "D": [10.0, 10.1], "E": [10.0, 10.3], "F": [np.nan, 5.0]},
                       index=[base, signal])
    five = ["E", "C", "A", "D", "B"]
    # -10%, -5% (B and C tie, B first), +1%, +3%: floor(5/2) = 2
    assert R.select_names(five, raw, signal, base, "ytd_losers") == ["A", "B"]
    assert R.select_names(five, raw, signal, base, "all") == ["A", "B", "C", "D", "E"]
    six = [*five, "F"]
    assert R.select_names(six, raw, signal, base, "ytd_losers") == ["A", "B", "C"]
    assert R.select_names(six, raw, signal, base, "ytd_losers", n_with_base=True) == ["A", "B"]
    assert R.select_names(["A"], raw, signal, base, "ytd_losers") == []


def test_window_dates():
    days = pd.bdate_range("2006-01-02", "2008-01-31")  # no holidays in this toy calendar
    five = R.window_dates(days, 2008, 4)
    last = R.window_dates(days, 2008, 0)
    stamp = pd.Timestamp
    assert five["f_in"] == stamp("2007-12-25") and five["signal"] == stamp("2007-12-24")
    assert last["f_in"] == stamp("2007-12-31") and last["signal"] == stamp("2007-12-28")
    assert five["f_out"] == last["f_out"] == stamp("2008-01-31")
    assert five["base"] == stamp("2006-12-29")


def _toy_path(hedge):
    days = pd.bdate_range("2007-12-24", periods=5)
    returns = pd.DataFrame({"X": [0.5, 0.02, 0.0, 0.01, 0.3],
                            "Y": [0.5, -0.01, 0.0, 0.01, 0.3],
                            "MUB": [0.5, 0.01, -0.02, 0.0, 0.3]}, index=days)
    orders = {days[0]: R.target_vector(returns.columns, ["X", "Y"], hedge),
              days[3]: np.zeros(3)}
    return R.simulate(returns, pd.Series(RF, index=days), orders)


def test_hedged_path_against_a_dollar_ledger():
    p = _toy_path(1.0)
    # day 0: T-bill on cash, then buy 1.0 and short 1.0 at 15 bp: cost 0.003
    assert p["net"].iloc[0] == pytest.approx(1.0001 * 0.997 - 1, abs=1e-15)
    assert p["net_2x"].iloc[0] == pytest.approx(1.0001 * 0.994 - 1, abs=1e-15)
    # day 1, per 1.0 of NAV: X 0.5 +2%, Y 0.5 -1%, MUB short 1.0 +1%, borrow on 1.0
    nav1 = 1 + 0.010 - 0.005 - 0.010 - 1.0 * 0.005 / 252
    assert p["net"].iloc[1] == pytest.approx(nav1 - 1, abs=1e-15)
    # day 2: longs 1.005 against NAV 0.99498, the difference is financed; short 1.01 falls 2%
    debit = 1.005 - nav1
    financing = debit * (RF + 0.025 / 252)
    nav2 = nav1 + 1.01 * 0.02 - financing - 1.01 * 0.005 / 252
    assert p["financing"].iloc[2] * nav1 == pytest.approx(financing, abs=1e-15)
    assert p["net"].iloc[2] == pytest.approx(nav2 / nav1 - 1, abs=1e-15)
    # day 3: cash NAV - 1.005 earns the T-bill, longs +1%, then sell everything
    nav3 = nav2 + (nav2 - 1.005) * RF + 1.005 * 0.01 - 0.9898 * 0.005 / 252
    traded = 0.51 * 1.01 + 0.495 * 1.01 + 0.9898
    assert p["net"].iloc[3] == pytest.approx((nav3 - traded * 0.0015) / nav2 - 1, abs=1e-15)
    assert p["net_2x"].iloc[3] == pytest.approx((nav3 - traded * 0.0030) / nav2 - 1, abs=1e-15)
    # day 4: all cash again, the +30% of the instruments is not earned
    assert p["net"].iloc[4] == pytest.approx(RF, abs=1e-15)


def test_unhedged_path_is_buy_and_hold():
    p = _toy_path(0.0)
    held = 0.5 * (1.02 * 1.0 * 1.01) + 0.5 * (0.99 * 1.0 * 1.01)  # no rebalancing
    expected = 1.0001 * (1 - 0.0015) * held * (1 - 0.0015)
    assert np.prod(1 + p["net"].iloc[:4]) == pytest.approx(expected, abs=1e-14)
    assert p["borrow"].abs().sum() == 0 and p["financing"].abs().sum() < 1e-15


def test_statistics_and_bill_convention():
    days = pd.DatetimeIndex(["2008-01-03", "2008-01-04", "2008-01-07"])
    rates = pd.Series([3.6, 7.2, 1.0], index=days)
    bills = R.tbill_daily(rates, days)
    # Friday earns Thursday's 3.6% for 1 day, Monday Friday's 7.2% for 3 days, act/360
    assert bills.tolist() == pytest.approx([0.0, 0.0001, 0.0006])
    assert R.window_excess(pd.Series([0.01, -0.02], index=days[:2]),
                           pd.Series([0.001, 0.001], index=days[:2]), days[0],
                           days[1]) == pytest.approx(1.01 * 0.98 - 1.001 ** 2)
    mean, t = R.mean_t(pd.Series([1.0, 2.0, 3.0]))
    assert (mean, t) == pytest.approx((2.0, 2.0 * np.sqrt(3)))
    assert R.sharpe(pd.Series([1.0, 2.0, 3.0])) == pytest.approx(2.0 * np.sqrt(252))


def _raw_file(ticker):
    frame = pd.read_parquet(R.STORE / "daily" / f"{ticker}.parquet",
                            columns=["close", "close_raw", "volume"])
    return frame.loc[R.HISTORY_START:R.DEV_END].astype("float64")  # the files hold float32


@pytest.mark.skipif(not (R.STORE / "daily" / "MUB.parquet").exists(), reason="no data store")
def test_january_2009_by_hand():
    """January 2009, fifth_last: eligibility and ranking from the raw files with plain loops,
    then the hedged ytd_losers cell and the unhedged all cell as dollar ledgers."""
    panels, rf = R.load_data()
    cells, picks = R.run(panels, rf)
    sessions = list(_raw_file("SPY").index)
    december = [d for d in sessions if (d.year, d.month) == (2008, 12)]
    f_in, signal = december[-5], december[-6]
    f_out = [d for d in sessions if (d.year, d.month) == (2009, 1)][-1]
    base = [d for d in sessions if d.year == 2007][-1]
    print(f"\nsignal {signal.date()} fill in {f_in.date()} fill out {f_out.date()} "
          f"base {base.date()}")

    eligible, ytd = [], {}
    for name in R.PRIMARY:
        x = _raw_file(name).loc[:signal]
        if x.empty or x.index[-1] != signal:
            continue
        returns = int(x["close"].notna().sum()) - 1
        dollar = sorted(x["close_raw"].iloc[-60:] * x["volume"].iloc[-60:])
        median = (dollar[29] + dollar[30]) / 2
        price = x["close_raw"].iloc[-1]
        if returns >= 250 and price >= 5 and median >= 500_000:
            eligible.append(name)
            ytd[name] = price / x["close_raw"].loc[base] - 1
    losers = sorted(sorted(ytd, key=lambda n: (ytd[n], n))[: len(eligible) // 2])
    ranked = sorted(ytd, key=lambda n: (ytd[n], n))
    print(f"eligible {len(eligible)}, losers {len(losers)}; price return in 2008:")
    print("  " + ", ".join(f"{n} {ytd[n]:+.4f}" for n in ranked))
    row = picks[(picks["january"] == 2009) & (picks["entry"] == "fifth_last")]
    row = row.set_index("selection")
    assert row.loc["all", "eligible"].split() == sorted(eligible)
    assert row.loc["ytd_losers", "selected"].split() == losers

    days = [d for d in sessions if f_in <= d <= f_out]
    prices = {n: _raw_file(n)["close"] for n in [*eligible, "MUB"]}
    for cell, names, hedge in (("ytd_losers__fifth_last__h1", losers, 1.0),
                               ("all__fifth_last__h0", sorted(eligible), 0.0)):
        nav = (1 + rf[f_in]) * (1 - (1 + hedge) * 0.0015)
        shares = {n: nav / len(names) / prices[n][f_in] for n in names}
        short = hedge * nav / prices["MUB"][f_in]
        path = [nav - 1]
        for before, day in zip(days[:-1], days[1:], strict=True):
            held = sum(shares[n] * prices[n][before] for n in names)
            owed = short * prices["MUB"][before]
            new = nav + sum(shares[n] * (prices[n][day] - prices[n][before]) for n in names)
            new -= short * (prices["MUB"][day] - prices["MUB"][before])
            new += max(0.0, nav - held) * rf[day]
            new -= max(0.0, held - nav) * (rf[day] + 0.025 / 252)
            new -= owed * 0.005 / 252
            if day == f_out:
                gross = sum(shares[n] * prices[n][day] for n in names)
                new -= (gross + short * prices["MUB"][day]) * 0.0015
            path.append(new / nav - 1)
            nav = new
        bills = np.prod([1 + rf[d] for d in days])
        relative = np.mean([prices[n][f_out] / prices[n][f_in] for n in names])
        print(f"{cell}: {len(names)} names, mean price relative {relative:.6f}, MUB "
              f"{prices['MUB'][f_out] / prices['MUB'][f_in]:.6f}, NAV {nav:.6f}, T-bill "
              f"{bills:.6f}, window excess {nav - bills:+.6f}")
        assert np.allclose(path, cells[cell]["net"].loc[f_in:f_out], rtol=0, atol=1e-10)
        if hedge == 0.0:  # closed form: entry cost, buy and hold, exit cost
            assert nav == pytest.approx((1 + rf[f_in]) * (1 - 0.0015) * relative
                                        * (1 - 0.0015), abs=1e-12)
