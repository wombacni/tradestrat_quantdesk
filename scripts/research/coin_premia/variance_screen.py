# ruff: noqa: E501
"""Short variance on Bitcoin and Ether, development years. Form and variants: config/research/coin_premia.yaml, `variance`."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/research/neutral"))
from crypto_signals import nwt, sr  # noqa: E402

CFG = yaml.safe_load((ROOT / "config/research/coin_premia.yaml").read_text())
V = CFG["variance"]
STORE = Path(os.environ["QUANTDESK_STORE"])
N = V["days"]


def load(coin: str, end: str) -> pd.DataFrame:
    d = pd.concat([pd.read_parquet(p) for p in sorted((STORE / "ext/deribit_dvol").glob(f"{coin}_*.parquet"))])
    iv = d.close[~d.index.duplicated()].sort_index()
    iv.index = iv.index + pd.Timedelta(days=1)                     # bar of day D ends at 00:00 of D+1
    px = pd.read_parquet(STORE / "nl_results/coin_neutral/panel/h00/close.parquet", columns=[f"{coin}USDT"])[f"{coin}USDT"]
    out = pd.DataFrame({"iv": iv / 100, "px": px}).loc[:end].dropna()
    return out.asfreq("D").ffill()


def side(d: pd.DataFrame, cost: float) -> pd.DataFrame:
    """Position chosen with data to the day before: +1 sells variance, -1 buys it."""
    r = np.log(d.px).diff()
    rv = lambda k: (r**2).rolling(k).mean().mul(365) ** 0.5  # noqa: E731
    f = (rv(1) + rv(7) + rv(30)) / 3
    rich, cheap = d.iv > f + cost, d.iv < f - cost
    week, dev = r.rolling(7).sum(), r.rolling(90, min_periods=30).std() * 7**0.5
    out = pd.DataFrame({"always": 1.0, "rich": rich * 1.0, "trend_off": (week > -dev) * 1.0,
                        "cheap_buy": rich * 1.0 - cheap * 1.0}, index=d.index)
    return out.shift(1).fillna(0)


def pnl(d: pd.DataFrame, s: pd.Series, cost: float) -> pd.Series:
    """Daily result in units of money for a vega of 1% of money per 10% relative move of implied volatility, all tranches."""
    iv, r2 = d.iv.to_numpy(), (np.log(d.px).diff() ** 2).to_numpy() * 365
    out = np.zeros(len(d))
    for t in np.flatnonzero(s.to_numpy()):
        g = s.iloc[t]
        k = iv[t] - g * cost                                        # seller receives less, buyer pays more
        scale = g / N * 0.1 / (2 * iv[t] ** 2)                      # vega proportional to 1/iv
        e = min(t + N, len(d) - 1)
        left = (N - np.arange(0, e - t + 1)) / N
        run = np.concatenate([[0.0], np.cumsum(r2[t + 1:e + 1])]) / N
        value = k**2 - run - left * iv[t:e + 1] ** 2
        value[0] = k**2 - iv[t] ** 2                                # the cost is paid on the first day
        out[t] += scale * value[0]
        out[t + 1:e + 1] += scale * np.diff(value)
    return pd.Series(out, d.index)


def main() -> None:
    end = CFG["periods"]["dev"][1]
    rows, books = [], {}
    for mult in (0, 1, 2):
        cost = V["cost_vol_points"] / 100 * mult
        for coin in ("BTC", "ETH"):
            d = load(coin, end)
            s = side(d, V["cost_vol_points"] / 100)
            for v in s:
                books[mult, v, coin] = pnl(d, s[v], cost)
        for v in s:
            books[mult, v, "both"] = (books[mult, v, "BTC"] + books[mult, v, "ETH"]) / 2
    for (mult, v, coin), x in books.items():
        eq = (x * 0.15 / (x.std() * 365**0.5)).cumsum()             # at 15% volatility, simple sums
        rows.append({"cost_x": mult, "variant": v, "coin": coin, "sharpe": sr(x), "t": nwt(x, 45),
                     "worst_day_sd": x.min() / x.std(), "max_loss_at_15vol": (eq - eq.cummax()).min(), "skew": x.skew(),
                     **{str(y): sr(g) for y, g in x.groupby(x.index.year)}})
    for coin in ("BTC", "ETH"):
        d = load(coin, end)
        real = (np.log(d.px).diff() ** 2).rolling(N).mean().mul(365) ** 0.5
        gap = (d.iv - real.shift(-N)) * 100
        print(coin, "days", len(d), d.index[0].date(), d.index[-1].date(), "implied less later realised, points:",
              gap.groupby(gap.index.year).mean().round(1).to_dict(), "mean", round(gap.mean(), 1), "median", round(gap.median(), 1),
              "same-day corr of dvol and price moves", round(d.iv.diff().corr(np.log(d.px).diff()), 2))
    pd.set_option("display.width", 200)
    print(pd.DataFrame(rows).round(2).to_string(index=False))
    pd.DataFrame({f"{m}_{v}": books[m, v, "both"] for m in (1, 2) for v in s}).to_parquet(
        STORE / "nl_results/coin_neutral/variance_dev.parquet")


if __name__ == "__main__":
    main()
