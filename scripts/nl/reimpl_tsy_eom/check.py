"""Checks of reimpl.py: toy prices worked out by hand, then real months in a share ledger.

Run after reimpl.py: python scripts/nl/reimpl_tsy_eom/check.py
"""

from __future__ import annotations

import numpy as np
import pandas as pd
import reimpl as R


def close(a: float, b: float, tol: float = 1e-12) -> None:
    assert abs(a - b) <= tol, (a, b)


def toy_returns() -> None:
    """Buy at the close of d1, sell at the close of d3 (k = 2). d1 (+10%) and d4 must not count."""
    idx = pd.bdate_range("2010-03-01", periods=5)
    price = pd.Series([100.0, 110.0, 112.2, 111.078, 150.0], index=idx)  # +10, +2, -1, +35.04 %
    rf = pd.Series([0.001, 0.002, 0.003, 0.004, 0.005], index=idx)  # distinct, to see alignment
    orders = pd.DataFrame({"buy": [idx[1]], "sell": [idx[3]], "traded": [True]})

    # IEF leg: weight 1.00, 5 bp
    x = R.cell_returns(price, rf, orders, 1.00, 5.0)
    hand = [0.001, 1.002 * 0.9995 - 1, 0.02, 0.99 * 0.9995 - 1, 0.005]
    hand2 = [0.001, 1.002 * 0.9990 - 1, 0.02, 0.99 * 0.9990 - 1, 0.005]
    for got, want in zip(x["net"], hand, strict=True):
        close(got, want)
    for got, want in zip(x["net_2x"], hand2, strict=True):
        close(got, want)

    # TLT leg: weight 0.50, 2 bp. After d2: ETF 0.51, bills 0.5015, NAV 1.0115 (weight 0.5042).
    # After d3: ETF 0.5049, bills 0.503506, NAV 1.008406; the sale trades 0.5049.
    x = R.cell_returns(price, rf, orders, 0.50, 2.0)
    d2 = 0.0115
    d3 = 1.008406 / 1.0115 - 1
    sold = 0.5049 / 1.0115  # value sold over NAV of the day before
    hand = [0.001, 1.002 * 0.9999 - 1, d2, d3 - 0.0002 * sold, 0.005]
    hand2 = [0.001, 1.002 * 0.9998 - 1, d2, d3 - 0.0004 * sold, 0.005]
    for got, want in zip(x["net"], hand, strict=True):
        close(got, want)
    for got, want in zip(x["net_2x"], hand2, strict=True):
        close(got, want)
    close(float(x["net"].iloc[3]), -0.003158655462184874)


def toy_calendar() -> None:
    planned = R.planned_sessions("2012-09-01", "2012-10-31")
    actual = planned.drop([pd.Timestamp("2012-10-29"), pd.Timestamp("2012-10-30")])
    want = {2: None, 3: "2012-10-26", 4: "2012-10-25", 5: "2012-10-24"}
    for k, buy in want.items():
        o = R.order_dates(planned, actual, k, [pd.Period("2012-10", "M")]).iloc[0]
        if buy is None:
            assert not o["traded"] and o["planned_buy"] == pd.Timestamp("2012-10-29")
        else:
            assert o["traded"] and o["buy"] == pd.Timestamp(buy)
            assert o["sell"] == pd.Timestamp("2012-10-31")
    year = R.planned_sessions("2018-01-01", "2018-12-31")
    assert pd.Timestamp("2018-06-19") in year and pd.Timestamp("2018-03-30") not in year
    assert pd.Timestamp("2018-12-05") in year  # one-off closure, not in the standing rules


def toy_tbill() -> None:
    idx = pd.DatetimeIndex(["2012-10-25", "2012-10-26", "2012-10-31"])
    rates = pd.Series([1.0, 2.0, 9.0], index=idx)
    rf = R.tbill_daily(rates, idx)
    close(rf.iloc[1], 0.01 * 1 / 360)
    close(rf.iloc[2], 0.02 * 5 / 360)  # rate of the previous session, five calendar days


def ledger(raw: pd.DataFrame, div: pd.DataFrame, rf: pd.Series, etf: str, buy, sell, weight: float,
           bps: float, mult: int = 1, show: bool = False) -> pd.Series:
    """Shares and cash from the raw close and the cash distributions (not adj_close)."""
    days = rf.loc[buy:sell].index
    c = raw[etf]
    nav = (1 + rf[buy]) * (1 - mult * weight * bps / 1e4)  # NAV 1 before the buy day
    out = {buy: nav - 1}
    shares, cash = weight * nav / c[buy], (1 - weight) * nav
    for prev, t in zip(days[:-1], days[1:], strict=True):
        shares *= c[prev] / (c[prev] - div[etf][t])  # distribution reinvested
        cash *= 1 + rf[t]
        value = shares * c[t] + cash
        cost = mult * shares * c[t] * bps / 1e4 if t == sell else 0.0
        out[t] = (value - cost) / nav - 1
        if show:
            print(f"  {t.date()} close {c[t]:9.4f} div {div[etf][t]:.3f} rf {rf[t]:.9f} "
                  f"etf {shares * c[t]:.6f} cash {cash:.6f} cost {cost:.8f} net {out[t]:+.8f}")
        nav = value - cost
    return pd.Series(out)


def real_months() -> None:
    price, rf = R.load_inputs()
    end = str(R.END.date())
    raw = R.load_etf_panel("close", ["IEF", "TLT"], end=end).reindex(price.index)
    div = R.load_etf_panel("dividend", ["IEF", "TLT"], end=end).reindex(price.index).fillna(0.0)
    daily = pd.read_csv(R.OUT / "daily.csv", parse_dates=["date"], index_col="date")
    orders = pd.read_csv(R.OUT / "dates.csv", parse_dates=["buy", "sell"])

    for month, shown in (("2012-10", [("TLT", 3), ("IEF", 4), ("TLT", 5)]),
                         ("2008-12", [("IEF", 3), ("TLT", 5)])):
        print(f"\n{month}")
        print(orders[orders["month"] == month][["k", "planned_buy", "buy", "sell", "traded"]]
              .to_string(index=False))
        for etf, k in shown:
            o = orders[(orders["month"] == month) & (orders["k"] == k)].iloc[0]
            weight, bps = R.LEGS[etf]
            print(f" {etf} k={k}: buy {o['buy'].date()} close {raw[etf][o['buy']]:.4f}")
            ledger(raw, div, rf, etf, o["buy"], o["sell"], weight, bps, show=True)

    # every window of every cell, and every other session, against the file
    worst = 0.0
    for etf, (weight, bps) in R.LEGS.items():
        for k in R.KS:
            for mult, col in ((1, "net"), (2, "net_2x")):
                want = rf.loc[daily.index].copy()
                for o in orders[(orders["k"] == k) & orders["traded"]].itertuples():
                    x = ledger(raw, div, rf, etf, o.buy, o.sell, weight, bps, mult)
                    want.loc[x.index] = x.to_numpy()
                gap = np.abs(daily[f"{etf}_k{k}_{col}"] - want).max()
                worst = max(worst, float(gap))
    assert worst < 5e-6, worst  # Yahoo rounds adj_close
    print(f"\nshare ledger against daily.csv, all cells, all sessions: max gap {worst:.2e}")

    for k in R.KS:
        o = orders[(orders["k"] == k) & orders["traded"]]
        held = [len(rf.loc[b:s]) - 1 for b, s in zip(o["buy"], o["sell"], strict=True)]
        off = int((np.abs(daily[f"TLT_k{k}_net"] - daily["tbill"]) > 1e-10).sum())
        print(f"k={k}: windows {len(o)}, held days {pd.Series(held).value_counts().to_dict()}, "
              f"sessions that are not a pure bill day {off}")


if __name__ == "__main__":
    toy_returns()
    toy_calendar()
    toy_tbill()
    print("toy checks passed")
    real_months()
