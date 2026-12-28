# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01, plan cr_fall_goes_on: what the tables hold, read before the freeze.

No return of the rule is computed. All tables end on 31 December 2024.
    QUANTDESK_STORE=... python fall_data_checks.py
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"


def main() -> None:
    coins = pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False)
    um = coins[coins.market == "um"].reset_index(drop=True)
    fine = pd.read_json(DEV / "um_5/done.json", typ="series")["names"]
    h = {k: np.load(DEV / f"um_60/{k}.npy", mmap_mode="r")
         for k in ("close", "quote", "trades", "funding", "hs")}
    times = pd.date_range("2020-01-01 01:00", "2025-01-01 00:00", freq="1h")
    assert h["close"].shape == (len(um), len(times))

    traded = np.asarray(h["trades"]) > 0
    quote = np.asarray(h["quote"])
    close = np.asarray(h["close"])
    print("hourly: trades>0 and quote==0:", int((traded & ~(quote > 0)).sum()),
          "| quote>0 and trades==0:", int((~traded & (quote > 0)).sum()),
          "| trades>0 without close:", int((traded & ~np.isfinite(close)).sum()),
          "| close without trades:", int((~traded & np.isfinite(close)).sum()))

    missing = [n for n in um.coin if n not in set(fine)]
    print("perpetual lives:", len(um), "| with 5-minute tables:", len(fine), "| without:", len(missing))
    print("  without:", missing)

    # hourly against 5-minute close at every 01:00 (the fill hour) and every traded hour
    c5 = np.load(DEV / "um_5/close.npy", mmap_mode="r")
    col = {n: i for i, n in enumerate(um.coin)}
    at01 = np.flatnonzero(times.hour == 1)
    bad01 = no5 = bad_all = no5_all = total01 = 0
    worst, examples = 0.0, []
    for k, name in enumerate(fine):
        i = col[name]
        five = np.asarray(c5[k])[11::12]
        both = traded[i] & np.isfinite(five)
        diff = np.where(both, np.abs(five / np.where(traded[i], close[i], 1) - 1), 0)
        no5_all += int((traded[i] & ~np.isfinite(five)).sum())
        bad_all += int((diff > 1e-3).sum())
        total01 += int(traded[i][at01].sum())
        bad01 += int((diff[at01] > 1e-3).sum())
        miss = at01[traded[i][at01] & ~np.isfinite(five[at01])]
        no5 += len(miss)
        examples += [(name, str(times[r])) for r in miss]
        worst = max(worst, float(diff.max()))
    print(f"fill hour 01:00: coin-hours {total01}, 5-min close of 01:00 missing {no5}, "
          f"differs >0.1% {bad01}")
    print("  first without a 5-min bar:", examples[:8])
    print(f"all hours: hourly traded without the 5-min bar ending the hour {no5_all}, "
          f"differs >0.1% {bad_all}, largest difference {worst:.4f}")

    hs = np.asarray(h["hs"])
    nan_hs = traded & ~np.isfinite(hs)
    print("half-spread NaN on traded hours:", int(nan_hs.sum()), "of", int(traded.sum()),
          "| of these on coins without 5-min tables:",
          int(sum(nan_hs[col[n]].sum() for n in missing)))

    fu = np.asarray(h["funding"])
    print("funding: NaN", int(np.isnan(fu).sum()), "| non-zero stamps by hour of day (UTC):",
          pd.Series(times.hour[np.nonzero(fu)[1]]).value_counts().sort_index().to_dict())
    days = len(times) // 24
    per_day = (fu[:, : days * 24].reshape(len(um), days, 24) != 0).sum(axis=2)
    print("  coin-days with more than 3 non-zero stamps:", int((per_day > 3).sum()),
          "| with more than 6:", int((per_day > 6).sum()))

    for name in ("depth",):
        x = np.load(DEV / f"um_5/{name}.npy", mmap_mode="r")
        lo, hi, n = np.inf, -np.inf, 0
        for k in range(len(fine)):
            v = np.asarray(x[k])
            v = v[np.isfinite(v)]
            if len(v):
                lo, hi, n = min(lo, v.min()), max(hi, v.max()), n + 1
        print(f"um_5/{name}: coins with a value {n}, smallest {lo:.4f}, largest {hi:.4f}")

    # lives: SETTLED copies and pieces that trade on the same hours
    for sym in um.symbol[um.symbol.str.endswith("SETTLED")].unique():
        base = sym.replace("SETTLED", "")
        a = traded[[col[n] for n in um.coin[um.symbol == sym]]].any(axis=0)
        b = traded[[col[n] for n in um.coin[um.symbol == base]]].any(axis=0)
        print(f"{sym}: traded hours {int(a.sum())}, also traded under {base}: {int((a & b).sum())}")

    print("asset names with LUNA/FTT/SRM/ANC/RAY:",
          um[um.asset.str.contains("LUNA|FTT|^SRM|^ANC|^RAY")][["coin"]].coin.tolist())


if __name__ == "__main__":
    main()
