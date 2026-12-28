# ruff: noqa: E501
"""Doubts about the two-exchange book: alignment of the payments, measured spreads, who carries it, delay, liquid coins only."""

from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from venues_screen import CFG, PANEL, V, load, nwt, pairs, sr


def costed(P: dict, s: pd.DataFrame, hs: pd.DataFrame, lag: int = 1, fee: float = 5.0) -> tuple[pd.Series, pd.DataFrame]:
    """As `book`, with Binance's measured half-spread, 1.33 times that on Bybit, and results by coin."""
    n = s.abs().sum(axis=1)
    h = s.div(np.maximum(n, 1 / V["most_a_coin"]), axis=0).shift(lag).fillna(0)
    r = {x: (P[f"{x}_close"].ffill(limit=3).shift(-1) / P[f"{x}_close"].ffill(limit=3) - 1).fillna(0) for x in ("bn", "by")}
    f = P["bn_funding_day"].shift(-1).fillna(0) - P["by_funding_day"].shift(-1).fillna(0)
    c = h.diff().abs() * (2 * fee * 1e-4 + hs * 2.33)
    by = h * (r["by"] - r["bn"] + f) - c.fillna(0)
    return by.sum(axis=1), by


def main() -> None:
    P = load(CFG["periods"]["dev"][1])
    b, y = P["bn_funding_day"], P["by_funding_day"]
    for n in ("BTCUSDT", "ETHUSDT", "DOGEUSDT", "GALAUSDT"):
        print(n, "correlation of the daily payments, Bybit moved by -1, 0, +1 days:", [round(b[n].corr(y[n].shift(k)), 3) for k in (-1, 0, 1)],
              "mean a year", round(b[n].mean() * 365, 3), round(y[n].mean() * 365, 3))
    hs = pd.read_parquet(PANEL / "hs.parquet").reindex(index=b.index, columns=b.columns).ffill(limit=5).fillna(20e-4)
    rows, keep = [], {}
    for k, e in ((7, 0.15), (7, 0.30), (14, 0.30)):
        s = pairs(P, k, e, V["exit_apr"])
        q = np.minimum(P["bn_quote"].rolling(30).median(), P["by_quote"].rolling(30).median())
        for name, ss, lag, fee in (("base", s, 1, 5), ("double fee", s, 1, 10), ("one more day late", s, 2, 5),
                                   ("maker 2 bp", s, 1, 2), ("over 20m a day", s.where(q > 2e7, 0), 1, 5), ("over 50m a day", s.where(q > 5e7, 0), 1, 5)):
            x, by = costed(P, ss, hs, lag, fee)
            keep[k, e, name] = by
            rows.append({"days": k, "enter": e, "probe": name, "sharpe": sr(x), "t": nwt(x), "net_yr": x.mean() * 365, "vol": x.std() * 365**0.5,
                         "worst_day": x.min(), **{str(a): g.sum() for a, g in x.groupby(x.index.year)}})
    pd.set_option("display.width", 220)
    print(pd.DataFrame(rows).round(3).to_string(index=False))
    by = keep[7, 0.30, "base"]
    t = by.sum().sort_values()
    print("7 days, 30%: coins with a result", int((t != 0).sum()), "gaining", int((t > 0).sum()), "best five share", round(t[-5:].sum() / t.sum(), 2),
          t[-5:].round(3).to_dict(), "worst", t[:5].round(3).to_dict())
    m = by.sum(axis=1).resample("ME").sum()
    print("months", len(m), "positive", int((m > 0).sum()), "2022 on:", round((m["2022":] > 0).mean(), 2), "median half-spread of held coins, bp",
          round(float(np.nanmedian(hs.where(by != 0))) * 1e4, 2))


if __name__ == "__main__":
    sys.exit(main())
