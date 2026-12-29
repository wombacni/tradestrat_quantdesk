# ruff: noqa: E501
"""models-r02, the skeptic: what the comparison with the panel does not see, counted on the stored tables to 2024 by half-year, so that the same counts
of 2025 and 2026 have something to stand beside. Quality of the data only, no return of any rule.   python scripts/research_center.py run -- python .../r02_v2_quality.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path[:0] = [str(Path(__file__).resolve().parents[1] / x) for x in ("week_rank_v2", "week_rank")]
import v2_raw as raw  # noqa: E402
import wr_inputs as wi  # noqa: E402

out = {}
um, spot = wi.coins("um"), wi.coins("spot")
grid = {m: raw.tables.grid(m, 60) for m in ("um", "spot")}
for y in (2022, 2023, 2024):
    for h in (1, 7):
        s = pd.Timestamp(year=y, month=h, day=1)
        e = s + pd.DateOffset(months=6)
        t, live = {}, {}
        for m in ("um", "spot"):
            a, z = (int(grid[m].searchsorted(x, side="right")) for x in (s, e))
            t[m] = {k: np.array(wi.table(m, k)[:, a:z]) for k in ("open", "high", "low", "close", "trades", "hs", *(("funding",) if m == "um" else ()))}
            live[m] = np.nan_to_num(t[m]["trades"]) > 0
        r = {}
        for m in ("um", "spot"):
            x, on = t[m], live[m]
            n = on.sum()
            r[f"{m}: bars whose high or low do not hold open and close"] = float((on & ((x["high"] < np.fmax(x["open"], x["close"])) | (x["low"] > np.fmin(x["open"], x["close"])))).sum() / n)
            both = on[:, 1:] & on[:, :-1]
            r[f"{m}: opens more than 2% from the last close"] = float((both & (np.abs(x["open"][:, 1:] / x["close"][:, :-1] - 1) > .02)).sum() / both.sum())
            r[f"{m}: hours with trade without a half-spread"] = float((on & ~np.isfinite(x["hs"])).sum() / n)
            r[f"{m}: middle half-spread, bp"] = float(np.nanmedian(np.where(on, x["hs"], np.nan)) * 1e4)
        d = live["um"].reshape(len(um), -1, 24)
        paid = (np.nan_to_num(t["um"]["funding"]).reshape(d.shape) != 0).any(2)
        full = d.all(2)
        r["um: full coin-days without a funding stamp"] = float((full & ~paid).sum() / full.sum())
        apart = total = 0
        for i, asset in enumerate(um["asset"]):
            for j in np.flatnonzero(spot["asset"] == asset):
                both = live["um"][i, 23::24] & live["spot"][j, 23::24]
                k = both[1:] & both[:-1]
                p, q = (np.diff(np.log(t[m]["close"][x, 23::24])) for m, x in (("um", i), ("spot", j)))
                total += k.sum()
                apart += (np.abs(p - q)[k] > .03).sum()
        r["day's move of perpetual and spot more than 3 points apart"] = float(apart / total)
        a, z = (int(grid["um"].searchsorted(x, side="right")) for x in (s, e))
        c = raw.stored_columns("um", a, z, ("oi", "ls_all", "ls_top"))
        fine = um["coin"].isin(raw.tables.fine_coins("um")).to_numpy()
        for k, x in c.items():
            r[f"um: hours with trade without {k}"] = float((live["um"] & ~np.isfinite(x))[fine].sum() / live["um"][fine].sum())
        out[f"{y} {'I' if h == 1 else 'II'}"] = r
print(pd.DataFrame(out).map(lambda v: f"{v:.5f}" if v < 1 else f"{v:.2f}").to_string())
