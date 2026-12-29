"""Hourly values of the day files against the archive's raw zips, read with own code."""

import random
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
T = STORE / "nl_results/center/coin_rank_depot/tables"
RAW = STORE / "ext/crypto_archive/raw/data"
random.seed(3)
for day in ("2026-11-03", "2026-11-17", "2026-11-30", "2026-12-10"):
    with np.load(T / f"{day}.npz") as f:
        for m, folder in (("spot", "spot"), ("um", "futures/um")):
            names = [str(n) for n in f[f"{m}_names"]]
            x = np.ascontiguousarray(np.moveaxis(f[f"{m}_x"], 0, -1)).view(np.float32)[..., 0]
            seen = bad = 0
            for i in random.sample(range(len(names)), 60):
                sym = names[i].split("/")[0]
                z = RAW / folder / f"daily/klines/{sym}/1h/{sym}-1h-{day}.zip"
                month = False
                if not z.exists():
                    z = RAW / folder / f"monthly/klines/{sym}/1h/{sym}-1h-{day[:7]}.zip"
                    month = True
                if not z.exists():
                    continue
                with zipfile.ZipFile(z) as zz:
                    d = pd.read_csv(zz.open(zz.namelist()[0]), header=None)
                d = d[pd.to_numeric(d[0], errors="coerce").notna()].astype(float)
                unit = "us" if d[0].iloc[0] > 1e14 else "ms"
                t = pd.to_datetime(d[0].astype("int64"), unit=unit)
                d.index = t
                d = d.reindex(pd.date_range(day, periods=24, freq="h"))
                units = 1.0
                if m == "um":
                    for k, u in (("1000000", 1e6), ("1000", 1e3), ("1M", 1e6)):
                        if sym.startswith(k):
                            units = u
                            break
                on = d[8].fillna(0).to_numpy() > 0
                for row, col, div in (
                    (0, 1, units),
                    (1, 2, units),
                    (2, 3, units),
                    (3, 4, units),
                    (4, 7, 1.0),
                    (6, 8, 1.0),
                ):
                    want = (d[col].to_numpy() / div).astype(np.float32)
                    got = x[row, i]
                    seen += int(on.sum())
                    bad += int((~np.isclose(got[on], want[on], rtol=1e-6)).sum())
            print(day, m, "values compared", seen, "differ", bad)
