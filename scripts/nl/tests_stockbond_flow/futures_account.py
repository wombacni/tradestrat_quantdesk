"""The futures account of the replication: one country, local currency, excess returns (rf = 0),
fractional contracts, and the average over countries.

Why not ``bench.futures.run_futures``: its inputs are contract prices on the account's calendar,
so a roll of the source on a dropped date and an unlinkable roll cannot be represented. This is the
same day loop on the same-contract returns of ``data.market_table``; on data without dropped dates
it gives run_futures' returns (tested on synthetic data).

Costs per contract and side: 1 x SpreadCost x Pointsize + PerBlock, that is, for notional ``w``
(fraction of NAV) traded at price p: |w| x (SpreadCost + PerBlock / Pointsize) / p. A roll is
charged on both sides. No borrow and no financing.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import rule


def side_cost_points(spec: dict) -> float:
    """Cost per side in price points: one tick plus the fee per contract in points."""
    return spec["tick_size"] + spec["fee"] / spec["multiplier"]


def country_account(dates: pd.DatetimeIndex, returns: np.ndarray, tables: list, specs: list,
                    orders: rule.Orders, lag: int = 1) -> pd.DataFrame:
    """Daily path of one [stock, bond] account. ``tables``: ``data.market_table`` of both markets
    on ``dates``; ``orders``: from ``rule.band_orders``, a row of day d fills at d + lag."""
    for t in tables:
        if not t.index.equals(dates):
            raise ValueError("market tables must be on the account's dates")
    price = np.column_stack([t["price"].to_numpy(float) for t in tables])
    roll_to = np.column_stack([t["roll_to"].to_numpy(float) for t in tables])
    gaps = np.column_stack([t["gap_rolls"].to_numpy(float) for t in tables])
    points = [side_cost_points(s) for s in specs]
    n = len(dates)
    pre, cost, turnover = np.zeros(n), np.zeros(n), np.zeros(n)
    held = np.zeros((n, 2))  # weights at the start of the day
    w = np.zeros(2)
    for i in range(n):
        held[i] = w
        pre[i] = float(w @ returns[i])
        if not 1 + pre[i] > 0:
            raise ValueError(f"account at or below zero on {dates[i].date()}")
        drifted = w * (1.0 + returns[i]) / (1.0 + pre[i])
        order = i - lag >= 0 and orders.ordered[i - lag]
        new = drifted.copy()
        for m in range(2):
            p, q, d = price[i, m], roll_to[i, m], drifted[m]
            if gaps[i, m] and d:  # rolls made on dropped dates: both sides of each
                cost[i] += 2 * gaps[i, m] * abs(d) * points[m] / p
                turnover[i] += 2 * gaps[i, m] * abs(d)
            if np.isfinite(q):    # roll at this close: the old contract out, the new one in
                want = orders.target[i - lag, m] if order else d * q / p  # same contracts
                cost[i] += (abs(d) / p + abs(want) / q) * points[m]
                turnover[i] += abs(d) + abs(want)
            else:
                want = orders.target[i - lag, m] if order else d
                cost[i] += abs(want - d) * points[m] / p
                turnover[i] += abs(want - d)
            new[m] = want
        if not 1 - 2 * cost[i] > 0:
            raise ValueError(f"trading costs eat the account on {dates[i].date()}")
        w = new / (1.0 - cost[i])
    net = (1 + pre) * (1 - cost) - 1
    return pd.DataFrame({"pre": pre, "cost": cost, "net": net,
                         "net_2x": (1 + pre) * (1 - 2 * cost) - 1, "turnover": turnover,
                         "exposure": np.abs(held).sum(axis=1), "stock": held[:, 0],
                         "bond": held[:, 1]}, index=dates)


def pool(accounts: dict[str, pd.DataFrame], starts: dict[str, pd.Timestamp],
         calendar: pd.DatetimeIndex) -> pd.DataFrame:
    """Equal average of the countries that have started (``starts``: their first fill day); a
    started country without a session returns 0; before the first start the average is 0.
    ``cost`` is set so that (1 + pre)(1 - cost) - 1 is the mean of the countries' net returns
    (and at double cost the mean of their double-cost returns)."""
    columns = ["pre", "net", "turnover", "exposure", "paid"]
    accounts = {n: a.assign(paid=a["cost"] * (1.0 + a["pre"])) for n, a in accounts.items()}
    total = pd.DataFrame(0.0, index=calendar, columns=columns)
    count = pd.Series(0, index=calendar)
    for name, account in accounts.items():
        start = starts[name]
        if start is None:
            continue
        on = calendar >= start
        total.loc[on] += account[columns].reindex(calendar[on]).fillna(0.0)
        count.loc[on] += 1
    out = total.div(count.where(count > 0, 1), axis=0)
    # mean of cost x (1 + pre), never below 0: net = pre - paid, net at double cost = pre - 2 paid
    out["cost"] = out.pop("paid") / (1.0 + out["pre"])
    out["net_2x"] = (1 + out["pre"]) * (1 - 2 * out["cost"]) - 1
    out["countries"] = count
    return out
