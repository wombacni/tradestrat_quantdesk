"""Blind re-implementation of tsy_eom from the frozen text (team T1, worker 3).

Development period only (2002-08-01 to 2018-12-31); every input is cut at END on loading.
Not a day loop: every session starts as a T-bill day, then each window overwrites its own
stretch with the ratios of a two-bucket NAV (ETF bucket and bill bucket, never rebalanced).

Run: python scripts/nl/reimpl_tsy_eom/reimpl.py
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(REPO / "scripts" / "nl" / "data"), str(REPO)]

import common  # noqa: E402
from loaders_xasset import load_etf_panel  # noqa: E402

from quantdesk.feeds.calendar import is_session  # noqa: E402
from quantdesk.strategies.momentum_rotation import tbill_daily  # noqa: E402

START = pd.Timestamp("2002-08-01")
END = pd.Timestamp("2018-12-31")
KS = (2, 3, 4, 5)
LEGS = {"IEF": (1.00, 5.0), "TLT": (0.50, 2.0)}  # weight at entry, cost per side in bp
OUT = HERE / "out"


def planned_sessions(first, last) -> pd.DatetimeIndex:
    """NYSE sessions as known in advance: the repository calendar, Juneteenth open before 2022."""
    days = []
    for d in pd.bdate_range(first, last):
        june = pd.Timestamp(d.year, 6, 19)
        # NYSE has closed for Juneteenth only since 2022; calendar.py applies it to every year
        observed = june + pd.Timedelta(days={5: -1, 6: 1}.get(june.weekday(), 0))
        if is_session("XNYS", d.date()) or (d.year < 2022 and d == observed):
            days.append(d)
    return pd.DatetimeIndex(days)


def order_dates(planned: pd.DatetimeIndex, actual: pd.DatetimeIndex, k: int,
                months) -> pd.DataFrame:
    """Planned and filled buy and sale date of every month; not traded if buy would not precede."""
    rows = []
    month_of = planned.to_period("M")
    for m in months:
        i = np.flatnonzero(month_of == m)[-1]  # position of tau(m) in the planned calendar
        assert i >= k, "planned calendar starts too late"
        buy_plan, sell_plan = planned[i - k], planned[i]
        assert sell_plan <= actual[-1], "price data end before the planned sale"
        # an order planned for a closed day fills at the close of the next open session
        b, s = actual.searchsorted(buy_plan), actual.searchsorted(sell_plan)
        traded = bool(b < s)
        rows.append({"k": k, "month": str(m), "planned_buy": buy_plan, "planned_sell": sell_plan,
                     "buy": actual[b] if traded else pd.NaT,
                     "sell": actual[s] if traded else pd.NaT, "traded": traded})
    return pd.DataFrame(rows)


def cell_returns(price: pd.Series, rf: pd.Series, orders: pd.DataFrame, weight: float,
                 bps: float) -> pd.DataFrame:
    """Daily net returns at single and double cost of one cell, on the sessions of ``price``."""
    idx = price.index
    r = price.pct_change().to_numpy()
    bill = rf.to_numpy()
    net = {1: bill.copy(), 2: bill.copy()}  # key: cost multiplier
    last = -1
    for o in orders[orders["traded"]].itertuples():
        b, s = idx.get_loc(o.buy), idx.get_loc(o.sell)
        assert b > last, "windows overlap"
        last = s
        # buckets per unit of NAV after the purchase, on sessions b+1 .. s
        etf = weight * np.cumprod(1.0 + r[b + 1 : s + 1])
        cash = (1.0 - weight) * np.cumprod(1.0 + bill[b + 1 : s + 1])
        nav = np.r_[1.0, etf + cash]
        assert np.isfinite(nav).all()
        day = nav[1:] / nav[:-1] - 1.0
        buy_cost = weight * bps / 1e4
        sell_cost = etf[-1] / nav[-1] * bps / 1e4  # traded value = drifted weight
        for mult, x in net.items():
            x[b] = (1.0 + bill[b]) * (1.0 - mult * buy_cost) - 1.0
            x[b + 1 : s + 1] = day
            x[s] = (1.0 + day[-1]) * (1.0 - mult * sell_cost) - 1.0
    return pd.DataFrame({"net": net[1], "net_2x": net[2]}, index=idx)


def sharpe(x: pd.Series) -> float:
    return float(x.mean() / x.std(ddof=1) * np.sqrt(252))


def load_inputs() -> tuple[pd.DataFrame, pd.Series]:
    """IEF and TLT total-return prices on SPY sessions and the daily T-bill, cut at END."""
    price = load_etf_panel("adj_close", ["SPY", "IEF", "TLT"], end=str(END.date()))
    price = price[price["SPY"].notna()]  # session = date with a SPY price
    price = price.loc[price["IEF"].first_valid_index() :, ["IEF", "TLT"]]
    assert price.notna().all().all(), "IEF or TLT missing on a session"
    rates = pd.read_csv(common.ext_root().parent / "meta" / "rates.csv",
                        parse_dates=["date"], index_col="date")["dtb3"].loc[:END]
    return price, tbill_daily(rates, price.index)


def main() -> None:
    price, rf = load_inputs()
    planned = planned_sessions("2002-07-01", END)
    months = pd.period_range(START, END, freq="M")
    orders = {k: order_dates(planned, price.index, k, months) for k in KS}
    cells = {f"{etf}_k{k}": cell_returns(price[etf], rf, orders[k], w, bps)
             for etf, (w, bps) in LEGS.items() for k in KS}
    cells["avg"] = sum(cells.values()) / len(cells)  # mean of the 8 daily returns

    daily = {"tbill": rf}
    for name, c in cells.items():
        daily[f"{name}_net"] = c["net"]
        daily[f"{name}_net_2x"] = c["net_2x"]
        daily[f"{name}_excess"] = c["net"] - rf
        daily[f"{name}_excess_2x"] = c["net_2x"] - rf
    daily = pd.DataFrame(daily).loc[START:END]

    OUT.mkdir(exist_ok=True)
    daily.to_csv(OUT / "daily.csv", index_label="date", float_format="%.12g")
    pd.concat(orders.values()).to_csv(OUT / "dates.csv", index=False, date_format="%Y-%m-%d")

    print(f"sessions {len(daily)}: {daily.index[0].date()} to {daily.index[-1].date()}")
    print(f"{'cell':8s} {'windows':>7s} {'sharpe':>8s} {'sharpe_2x':>9s}")
    for name in cells:
        n = int(orders[int(name[-1])]["traded"].sum()) if name != "avg" else len(months)
        s1, s2 = sharpe(daily[f"{name}_excess"]), sharpe(daily[f"{name}_excess_2x"])
        print(f"{name:8s} {n:7d} {s1:8.4f} {s2:9.4f}")


if __name__ == "__main__":
    main()
