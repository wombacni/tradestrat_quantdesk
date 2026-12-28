# ruff: noqa: E501
"""Short 30-day straddles on Bitcoin and Ether, hedged daily, development years. Settings: coin_premia.yaml, `straddle`.

``python straddle_screen.py GAP_BTC GAP_ETH``: volatility at the money below the index, in points.
"""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from scipy.stats import norm
from variance_screen import CFG, STORE, load, nwt, side, sr

C = CFG["straddle"]["cost"]
N = 30


def value(s: np.ndarray, k: float, v: np.ndarray, tau: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """Black-Scholes value and delta of call plus put, no interest."""
    live = tau > 0
    q = v * np.sqrt(np.where(live, tau, 1))
    d1 = np.log(s / k) / q + q / 2
    val = np.where(live, s * (2 * norm.cdf(d1) - 1) - k * (2 * norm.cdf(d1 - q) - 1), np.abs(s - k))
    return val, np.where(live, 2 * norm.cdf(d1) - 1, np.sign(s - k))


def book(d: pd.DataFrame, on: pd.Series, gap: float, spread: float, fee: float, hedge: float) -> pd.DataFrame:
    """Money for a vega of 1% of money per 10% relative move of volatility over all tranches, hedges netted over the book."""
    px, iv = d.px.to_numpy(), d.iv.to_numpy() - gap
    T = len(px)
    price, cost, delta = np.zeros(T), np.zeros(T), np.zeros(T)
    for t in np.flatnonzero(on.to_numpy()):
        k, v0 = px[t], iv[t]
        vega = 2 * k * np.sqrt(N / 365) * norm.pdf(v0 * np.sqrt(N / 365) / 2)     # per 1.00 of volatility
        n = 0.1 / (v0 * vega) / N                                                # straddles sold
        e = min(t + N, T - 1)
        tau = (N - np.arange(e - t + 1)) / 365
        s = px[t : e + 1]
        val, dl = value(s, k, iv[t : e + 1], tau)
        price[t + 1 : e + 1] += n * (-np.diff(val) + dl[:-1] * np.diff(s))
        cost[t] += n * (spread * vega + 2 * fee * k)
        cost[e] += n * fee * k                                                    # delivery of the side in the money
        delta[t:e] += n * dl[:-1]
    cost += np.abs(np.diff(delta, prepend=0)) * px * hedge
    return pd.DataFrame({"net": price - cost, "gross": price, "cost": cost}, d.index)


def main() -> None:
    gaps = {"BTC": float(sys.argv[1]) / 100, "ETH": float(sys.argv[2]) / 100}
    end = CFG["periods"]["dev"][1]
    rows, keep = [], {}
    for v in ("always", "rich"):
        for sp in CFG["straddle"]["stress"]["half_spread_points"]:
            got = {}
            for c in ("BTC", "ETH"):
                d = load(c, end)
                got[c] = book(d, side(d.assign(iv=d.iv - gaps[c]), 0.015)[v], gaps[c], sp / 100, C["option_fee_of_underlying"], C["hedge_bp"] * 1e-4)
            got["both"] = (got["BTC"] + got["ETH"]) / 2
            for c, b in got.items():
                x = b.net.iloc[1:]
                f = 0.15 / (x.std() * 365**0.5)
                eq = (x * f).cumsum()
                rows.append({"variant": v, "half spread": sp, "coin": c, "sharpe": sr(x), "gross": sr(b.gross.iloc[1:]), "t": nwt(x, 45), "worst day sd": x.min() / x.std(),
                             "max loss at 15%": (eq - eq.cummax()).min(), "cost points": b.cost.sum() / (0.1 / N * (1 / (load(c, end).iv - gaps[c])).sum()) * 100 if c != "both" and v == "always" else np.nan,
                             **{str(y): sr(g) for y, g in x.groupby(x.index.year)}})
                keep[f"{v}_{sp}_{c}"] = b.net
    pd.set_option("display.width", 220)
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    x = keep["always_0.4_both"]
    T = pd.read_parquet(STORE / "nl_results/coin_neutral/books.parquet").trend
    A = pd.read_parquet(STORE / "nl_results/coin_premia/full/kraken_check.parquet").coinbase_both
    M = pd.DataFrame({"short vol": x, "trend": T, "America": A}).loc["2021-04-25":end].fillna(0)
    print("correlation by day and by month\n", M.corr().round(2).to_string(), "\n", M.resample("ME").sum().corr().round(2).to_string())
    U = M / (M.std() * 365**0.5) * 0.1
    print("equal risk: trend and America", round(sr(U.trend + U.America), 2), "with short volatility", round(sr(U.sum(axis=1)), 2), "with a third of it", round(sr(U.trend + U.America + U["short vol"] / 3), 2))
    pd.DataFrame(keep).to_parquet(STORE / "nl_results/coin_premia/dev/straddle.parquet")


if __name__ == "__main__":
    main()
