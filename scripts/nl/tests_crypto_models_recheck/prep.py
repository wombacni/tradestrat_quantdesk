"""Recheck of crypto_models, step 1: own outcomes on the test decisions of 2022 to 2024.

Own code: nothing of ``crypto_base``, ``tests_crypto_map`` or ``tests_crypto_models`` is imported.
Universe, size classes and betas are those the recheck of the map built with its own code
(``tests_crypto_map_recheck/prep.py``: ``spot_days.npz``); the fill rules come from the same file.

    export QUANTDESK_STORE=<main checkout>/data/store
    export RECHECK_MAP=<working folder of the map's recheck> RECHECK_WORK=<folder>
    python scripts/nl/tests_crypto_models_recheck/prep.py

Row t of an hourly table is the hour that ended at start + (t + 1) hours. A decision on row t is
filled at the open of hour t + 2, one full hour later.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tests_crypto_map_recheck"))
from prep import START, TABLES, carried, change, due, outcome, table  # noqa: E402

WORK, MAP = Path(os.environ["RECHECK_WORK"]), Path(os.environ["RECHECK_MAP"])
HOLDS = (4, 24, 168)
FIRST, LAST = pd.Timestamp("2022-01-01"), pd.Timestamp("2025-01-01")


def decisions(outage: np.ndarray) -> tuple[np.ndarray, pd.DatetimeIndex]:
    """Every four hours from 00:00 UTC, not in a standstill of the exchange or the hour after."""
    n = len(outage)
    t = np.arange(3, n, 4)
    time = START["spot"] + pd.to_timedelta(t + 1, "h")
    keep = np.asarray((time >= FIRST) & (time < LAST)) & ~outage[t]
    return t[keep], time[keep]


def main() -> None:
    WORK.mkdir(parents=True, exist_ok=True)
    coins = pd.read_csv(TABLES / "coins.csv", dtype=str, keep_default_na=False)
    spot = coins[coins["market"] == "spot"].reset_index(drop=True)
    um = coins[coins["market"] == "um"].reset_index(drop=True)
    d = np.load(MAP / "spot_days.npz")
    t, time = decisions(d["outage"])
    day = (t + 1) // 24 - 1
    n, k = len(spot), len(t)
    out = {f"{a}{h}": np.full((k, n), np.nan, np.float32) for a in ("f", "g") for h in HOLDS}
    out |= {x: np.full((k, n), np.nan, np.float32) for x in ("hs", "hs_late", "vol", "past24",
                                                             "past168", "past672", "imb24")}
    out |= {f"p{h}": np.full((k, n), np.nan, np.float32) for h in HOLDS}
    out["p_hs"] = np.full((k, n), np.nan, np.float32)
    shift = int((START["um"] - START["spot"]) / pd.Timedelta(hours=1))
    for j in range(n):
        o, c, trades, hs, q, b = (np.array(table("spot", x)[j]) for x in (
            "open", "close", "trades", "hs", "quote", "buy"))
        on = trades > 0
        if not d["use"][day, j].any():
            continue
        last = np.flatnonzero(on)[-1]
        got, good = due(o, on, c, hs, last < len(c) - 1 - 120, 24)
        for h in HOLDS:
            out[f"f{h}"][:, j] = outcome(got, good, None, h, 2)[t]
            out[f"g{h}"][:, j] = outcome(got, good, None, h, 3)[t]
        out["hs"][:, j] = hs[np.minimum(t + 1, len(hs) - 1)]
        out["hs_late"][:, j] = hs[np.minimum(t + 2, len(hs) - 1)]
        level = carried(c, on)
        with np.errstate(all="ignore"):
            r = pd.Series(np.log(level)).diff()
            both = pd.Series(np.nan_to_num(q)), pd.Series(np.nan_to_num(b))
            q24, b24 = (x.rolling(24).sum().to_numpy() for x in both)
            out["imb24"][:, j] = (2 * b24 / q24 - 1)[t]
        out["vol"][:, j] = (r.rolling(720, min_periods=240).std() * np.sqrt(24)).to_numpy()[t]
        for m in (24, 168, 672):
            out[f"past{m}"][:, j] = change(level, m)[t]
        # the perpetual of the same asset; of several the one that traded in the last 24 hours
        for i in um.index[um["asset"] == spot["asset"][j]]:
            po, pc, pk, phs, fund = (np.array(table("um", x)[i]) for x in (
                "open", "close", "trades", "hs", "funding"))
            p_on, at = pk > 0, t - shift
            if not p_on.any():
                continue
            last = np.flatnonzero(p_on)[-1]
            got, good = due(po, p_on, pc, phs, last < len(pc) - 1 - 120, 24)
            live = pd.Series(p_on.astype(float)).rolling(24).sum().to_numpy()[at] > 0
            free = live & np.isnan(out["p_hs"][:, j])
            paid = np.cumsum(np.nan_to_num(fund), dtype=float)
            for h in HOLDS:
                out[f"p{h}"][free, j] = outcome(got, good, paid, h, 2)[at][free]
            out["p_hs"][free, j] = np.nan_to_num(phs[np.minimum(at + 1, len(phs) - 1)])[free]
    use = d["use"][day] & np.isfinite(out["vol"])
    np.savez(WORK / "decisions.npz", t=t, time=time.to_numpy(), day=day, use=use,
             cls=d["cls"][day], beta=d["beta"][day], sigma=d["sigma"][day],
             names=spot["coin"].to_numpy(dtype=str), btc=int(d["btc"]), **out)
    print(len(t), "decisions,", int(use.sum()), "rows,", int(use.any(axis=0).sum()), "coins")


if __name__ == "__main__":
    main()
