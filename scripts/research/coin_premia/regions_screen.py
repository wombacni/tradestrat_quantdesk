# ruff: noqa: E501
"""Pressure from Korea (Upbit) and the United States (Coinbase), coin against coin. Settings: coin_premia.yaml, `regions`."""

from __future__ import annotations

import os
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "scripts/research/neutral"))
from crypto_signals import banded, book, load, nwt, returns, signals, sr, weights, z  # noqa: E402

CFG = yaml.safe_load((ROOT / "config/research/coin_premia.yaml").read_text())
STORE = Path(os.environ["QUANTDESK_STORE"])


def region(where: str, P: dict, folder: str = "daily") -> tuple[pd.DataFrame, pd.DataFrame]:
    """Log price gap to Binance less the day's median, and log volume share; columns as in the panel."""
    c, q = P["close"], P["quote"]
    px, usd = {}, {}
    for n in c.columns:
        unit = re.match(r"^(1M|10+)?", n).group(0)
        k = {"": 1.0, "1M": 1e6}.get(unit) or float(unit)
        f = STORE / "ext" / f"{where}_{folder}" / f"{re.sub(r'USDT.*$', '', n)[len(unit):]}.parquet"
        if f.exists():
            d = pd.read_parquet(f)
            px[n], usd[n] = d.close * k, d.money
    gap = np.log(pd.DataFrame(px).reindex(index=c.index, columns=c.columns) / c)
    gap = gap.sub(gap.median(axis=1), axis=0)
    gap = gap.where(gap.abs().rolling(30, min_periods=5).median() < 0.05)       # another coin of the same name
    vol = pd.DataFrame(usd).reindex(index=c.index, columns=c.columns).where(gap.notna())
    share = np.log(vol.where(vol > 0) / q.where(q > 0))
    return gap, share.sub(share.median(axis=1), axis=0)


def scores(P: dict, folder: str = "daily") -> dict[str, pd.DataFrame]:
    out = {}
    for tag, where, sign, days in (("kr", "upbit", -1, 7), ("us", "coinbase", 1, 3)):
        gap, share = region(where, P, folder)
        out[f"{tag}_premium"] = sign * gap.rolling(days, min_periods=days).mean()
        out[f"{tag}_share"] = sign * (share.rolling(7, min_periods=7).mean() - share.shift(7).rolling(60, min_periods=40).mean())
    return out


def four(P: dict, ok: pd.DataFrame, folder: str = "daily") -> tuple[pd.DataFrame, dict]:
    """The four signals ranked over the coins that have them, and their equal-weight mean."""
    raw = {k: v.where(ok) for k, v in scores(P, folder).items()}
    Z = {k: z(v.where(v.notna().sum(axis=1) >= CFG["regions"]["least_names"])) for k, v in raw.items()}
    have = pd.concat(Z.values()).notna().groupby(level=0).any()
    return (sum(v.fillna(0) for v in Z.values()) / 4).where(ok & have), Z


def main() -> None:
    end = CFG["periods"]["dev"][1]
    P = load(STORE / "nl_results/coin_neutral/panel/h00", end)
    _, ok, vol, beta, _ = signals(P)
    R = returns(P)
    raw = {k: v.where(ok) for k, v in scores(P).items()}
    print("coins with a score a day:", {k: v.notna().sum(axis=1).groupby(v.index.year).mean().round(0).to_dict() for k, v in raw.items()})
    Z = {k: z(v.where(v.notna().sum(axis=1) >= CFG["regions"]["least_names"])) for k, v in raw.items()}
    Z["ALL4"] = (sum(v.fillna(0) for v in Z.values()) / 4).where(ok & pd.concat(Z.values()).notna().groupby(level=0).any())
    rows, nets = {}, {}
    for k, v in Z.items():
        w = weights(v, vol, beta, ok & v.notna())
        for nm, rate, band in (("daily", 1, 0), ("slow", 0.2, 0.5)):
            b = book(banded(w, ok, rate, band), P, R).loc["2021-04-01":pd.Timestamp(end) - pd.Timedelta(days=2)]
            nets[f"{k}_{nm}"] = b.net
            rows[f"{k} {nm}"] = {"gross SR": sr(b.price + b.funding), "price SR": sr(b.price), "net SR": sr(b.net),
                                 "net2x": sr(b.net - b.cost), "t gross": nwt(b.price + b.funding), "t net": nwt(b.net),
                                 "cost bp/d": b.cost.mean() * 1e4, "vol": b.net.std() * 365**0.5,
                                 **{str(y): sr(g) for y, g in b.net.groupby(b.index.year)}}
    pd.set_option("display.width", 220)
    print(pd.DataFrame(rows).T.round(2).to_string())
    pd.DataFrame(nets).to_parquet(STORE / "nl_results/coin_neutral/regions_dev.parquet")


if __name__ == "__main__":
    main()
