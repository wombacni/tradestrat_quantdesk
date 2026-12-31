# ruff: noqa: E501, B905
"""crypto-r09: the supplement. Stamps paid at -0.2% or lower, tradable by what stood 15 minutes ahead, without a rebuilt rate.

    python r09_draw2.py      -> <store>/nl_results/center/crypto/r09/files2.csv
"""
import json

import numpy as np
import pandas as pd
import r09_draw as d
from r09_scatter import DEV


def main() -> None:
    t = pd.read_parquet(d.OUT / "stamps.parquet")
    t = t[t.stamp.between("2021-01-01", "2024-12-31 20:00") & (t.rate <= -0.002) & (t.day >= 1e6)]
    names = {n.split("/")[0]: i for i, n in enumerate(json.loads((DEV / "um_5/done.json").read_text())["names"])}
    q = np.load(DEV / "um_5/quote.npy", mmap_mode="r")
    pos = ((t.stamp - pd.Timestamp("2020-01-01")) / pd.Timedelta("5min")).astype(int)
    t = t[[q[names[s], k - 4] >= 1e5 for s, k in zip(t.plain, pos)]]
    k = pd.read_parquet(d.OUT / "known.parquet")
    have = set(zip(k.plain, k.stamp))
    t = t[[(a, b) not in have for a, b in zip(t.plain, t.stamp)]]
    f = pd.concat([d.days(t, 480).assign(kind="premiumIndexKlines"), d.days(t).assign(kind="klines")])
    f.to_csv(d.OUT / "files2.csv", index=False)
    print(len(t), "stamps", f.groupby("kind").size().to_dict(), t.stamp.dt.year.value_counts().to_dict(), t.hours.value_counts().to_dict())


if __name__ == "__main__":
    main()
