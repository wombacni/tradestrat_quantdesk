"""Coin-days above the turnover floor without a half-spread (ruling S1). Counts only.

    export QUANTDESK_STORE=<main checkout>/data/store
    python docs/research/lines/crypto/pending/missing_spreads.py

Reads the development tables (they end on 31 December 2024) coin by coin, in about 0.5 GB. Prints
no price and no return. "Above the floor": rules 1 to 3 of the map's plan, before the volume
filters, so the counts can only be too large. "While held": any
hour with trades in the 29 days after.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[5]
sys.path[:0] = [str(ROOT / "scripts" / "nl"), str(ROOT)]

from crypto_base import tables  # noqa: E402
from crypto_base.settings import CONFIG  # noqa: E402

E, HOLD = CONFIG["eligible"], 29        # the longest holding time, 28 days, and the day of the fill


def one_market(m: str) -> dict:
    where, coins = tables.folder() / f"{m}_60", tables.coin_table().query("market == @m")
    t = {k: np.load(where / f"{k}.npy", mmap_mode="r") for k in ("quote", "trades", "hs")}
    fine = tables.fine_coins(m)
    year = (tables.grid(m, 1440) - pd.Timedelta(days=1)).year.to_numpy()     # stamp: end of the day
    hs_day = np.load(tables.folder() / f"{m}_5" / "hs_day.npy", mmap_mode="r")
    if not len(t["hs"]) == len(t["quote"]) == len(coins):
        raise SystemExit(f"{m}: the table of spreads does not lie on the hourly coins")
    n = {"above_the_floor": 0, "no_spread_at_the_signal": 0, "no_spread_while_held": 0,
         "no_daily_estimate_in_30_days": 0, "new_listings_above_the_floor": 0,
         "new_listings_without_a_spread": 0}
    ever = {}
    for i, name in enumerate(coins["coin"]):
        quote, trades = (np.asarray(t[k][i], dtype=float) for k in ("quote", "trades"))
        q, k = quote.reshape(-1, 24).sum(axis=1), trades.reshape(-1, 24).sum(axis=1)
        on, hs = trades > 0, np.isfinite(np.asarray(t["hs"][i]))
        roll = pd.DataFrame({"q": q, "k": k, "d": k > 0}).rolling(E["days"])
        silent = pd.Series(~on).rolling(E["hours"]).sum().to_numpy()[23::24]
        ok = ((roll["d"].sum() == E["days"]) & (roll["q"].median() >= E["dollar_volume"])
              & (roll["k"].median() >= E["trades_a_day"])).to_numpy()
        ok = ok & on[23::24] & (silent <= E["hours_without_trade"] * E["hours"])
        lack = on & ~hs                                       # an hour with trades and no spread
        c = np.r_[0, np.cumsum(lack)]
        d = np.flatnonzero(ok)
        n["above_the_floor"] += len(d)
        n["no_spread_at_the_signal"] += int((~hs[23::24][d]).sum())
        end = np.minimum(24 * (d + 1 + HOLD), len(lack))
        n["no_spread_while_held"] += int((c[end] - c[24 * d + 23] > 0).sum())
        if name in fine:
            est = pd.Series(np.isfinite(hs_day[fine.index(name)])).rolling(30, min_periods=1).sum()
            n["no_daily_estimate_in_30_days"] += int((est.to_numpy()[d] == 0).sum())
        else:
            n["no_daily_estimate_in_30_days"] += len(d)
        if on.any() and m == "spot":                        # K3 waives the 30 days of history
            a = int(np.argmax(on)) // 24
            for days in (1, 7):
                if a > 0 and a + days <= len(q) and np.median(q[a: a + days]) >= E["dollar_volume"]:
                    n["new_listings_above_the_floor"] += 1
                    z = min(24 * (a + days + HOLD), len(lack))
                    n["new_listings_without_a_spread"] += int(c[z] - c[24 * (a + days) - 1] > 0)
        for y in np.unique(year[d]):
            ever.setdefault(int(y), set()).add(name)
    return {**n, "coins_above_the_floor_by_year": {y: len(v) for y, v in sorted(ever.items())},
            "coins_ever_above_the_floor_up_to": {y: len(set().union(*(v for z, v in ever.items()
                                                                    if z <= y)))
                                                 for y in sorted(ever)}}


if __name__ == "__main__":
    print(json.dumps({m: one_market(m) for m in ("spot", "um")}, indent=1))
