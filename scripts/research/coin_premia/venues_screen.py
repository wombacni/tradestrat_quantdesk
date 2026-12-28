# ruff: noqa: E501
"""Funding between two exchanges, development years. Form: config/research/coin_premia.yaml, `venues`.

Weights are decided with data to 00:00 of day d-1 and filled at 00:00 of day d (lag 1). A pair is one dollar long and one
dollar short; the money behind it is one dollar.
"""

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
V = CFG["venues"]
STORE = Path(os.environ["QUANTDESK_STORE"])
PANEL = STORE / "nl_results/coin_neutral/panel/h00"


def load(end: str, other: str = "bybit", first: str = "2021-01-02") -> dict[str, pd.DataFrame]:
    """Both sides on 00:00 UTC. `funding_day` at d is what was paid after d-1 00:00 up to and including d 00:00."""
    bn = {k: pd.read_parquet(PANEL / f"{k}.parquet").loc[:end] for k in ("close", "quote", "funding_day")}
    px, usd, fund = {}, {}, {}
    for p in sorted((STORE / f"ext/{other}_perps").glob("*_day.parquet")):
        n = p.name.removesuffix("_day.parquet")
        if not p.with_name(f"{n}_funding.parquet").exists():
            continue
        d = pd.read_parquet(p)
        f = pd.read_parquet(p.with_name(f"{n}_funding.parquet")).rate
        px[n], usd[n] = d.close, d.turnover
        fund[n] = f.groupby((f.index - pd.Timedelta(seconds=5)).floor("D") + pd.Timedelta(days=1)).sum()
    by = {"close": pd.DataFrame(px), "quote": pd.DataFrame(usd), "funding_day": pd.DataFrame(fund)}
    names = sorted(set(bn["close"].columns) & set(px))
    days = bn["close"].index[bn["close"].index >= first]
    P = {f"bn_{k}": v.reindex(index=days, columns=names) for k, v in bn.items()}
    P |= {f"by_{k}": v.reindex(index=days, columns=names) for k, v in by.items()}
    return P


def pairs(P: dict, signal_days: int, enter: float, leave: float) -> pd.DataFrame:
    """+1: long Bybit and short Binance; -1 the reverse. Known at 00:00 of the row's day; not lagged yet."""
    u = V["universe"]
    ok = pd.DataFrame(True, P["bn_close"].index, P["bn_close"].columns)
    for x in ("bn", "by"):
        ok &= P[f"{x}_quote"].rolling(u["median_days"]).median() >= u["least_usd_day"]
        ok &= P[f"{x}_close"].notna()
    gap = (P["bn_close"] / P["by_close"] - 1).abs()
    ok &= gap.rolling(30, min_periods=20).median() < 0.02                        # the same coin in the same unit
    diff = (P["bn_funding_day"].fillna(0) - P["by_funding_day"].fillna(0)).rolling(signal_days).mean() * 365
    a, o, s = diff.to_numpy(), ok.to_numpy(), np.zeros(diff.shape)
    for t in range(1, len(a)):
        old = s[t - 1]
        stay = (old != 0) & (old * a[t] > leave) & o[t]
        s[t] = np.where(stay, old, np.where(o[t] & (np.abs(a[t]) > enter), np.sign(a[t]), 0))
    return pd.DataFrame(s, diff.index, diff.columns)


def book(P: dict, s: pd.DataFrame, mult: float = 1.0) -> pd.DataFrame:
    n = s.abs().sum(axis=1)
    w = s.div(np.maximum(n, 1 / V["most_a_coin"]), axis=0)
    h = w.shift(1).fillna(0)                                                     # held from 00:00 of d to 00:00 of d+1
    r = {x: (P[f"{x}_close"].ffill(limit=3).shift(-1) / P[f"{x}_close"].ffill(limit=3) - 1).fillna(0) for x in ("bn", "by")}
    price = (h * (r["by"] - r["bn"])).sum(axis=1)
    fund = (h * (P["bn_funding_day"].shift(-1).fillna(0) - P["by_funding_day"].shift(-1).fillna(0))).sum(axis=1)
    side = sum(V["fee_bp_side"] + V["half_spread_bp"][x] for x in ("binance", "bybit")) * 1e-4 * mult
    turn = h.diff().abs().sum(axis=1)
    cost = turn * side
    return pd.DataFrame({"net": price + fund - cost, "price": price, "funding": fund, "cost": cost, "turn": turn,
                         "names": (h != 0).sum(axis=1), "used": h.abs().sum(axis=1)})


def main() -> None:
    end = CFG["periods"]["dev"][1]
    P = load(end)
    print("coins on both", P["bn_close"].shape[1], P["bn_close"].index[0].date(), P["bn_close"].index[-1].date())
    d = (P["bn_funding_day"] - P["by_funding_day"]) * 365
    print("size of the funding difference a year, median and 90% of coin-days, by year:",
          {y: (round(np.nanmedian(g.abs()), 3), round(np.nanquantile(g.abs(), 0.9), 3)) for y, g in d.groupby(d.index.year)})
    rows = []
    for k in V["grid"]["signal_days"]:
        for e in V["grid"]["enter_apr"]:
            s = pairs(P, k, e, V["exit_apr"])
            for m in (1, 2):
                b = book(P, s, m)
                x = b.net
                eq = x.cumsum()
                rows.append({"days": k, "enter": e, "cost_x": m, "sharpe": sr(x), "t": nwt(x), "net_yr": x.mean() * 365,
                             "fund_yr": b.funding.mean() * 365, "price_yr": b.price.mean() * 365,
                             "cost_yr": b.cost.mean() * 365, "vol": x.std() * 365**0.5, "worst_day": x.min(),
                             "max_loss": (eq - eq.cummax()).min(), "names": b.names.mean(), "used": b.used.mean(),
                             **{str(y): g.sum() for y, g in x.groupby(x.index.year)}})
                if (k, e, m) == (V["signal_days"], V["enter_apr"], 1):
                    b.to_parquet(STORE / "nl_results/coin_neutral/venues_dev.parquet")
    pd.set_option("display.width", 250, "display.max_columns", 40)
    print(pd.DataFrame(rows).round(3).to_string(index=False))


if __name__ == "__main__":
    main()
