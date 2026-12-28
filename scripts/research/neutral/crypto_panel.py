# ruff: noqa: E501, F403, F405
"""Daily panel of perpetuals (00:00 UTC) cut from the shared crypto tables. Development years only."""
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
h = {k: np.load(S / f"um_60/{k}.npy", mmap_mode="r") for k in ("close", "quote", "buy", "funding", "hs")}
H = int(sys.argv[2]) if len(sys.argv) > 2 else 0            # decision hour, UTC; the "day" ends then
if H:
    h = {k: v[:, H:43848 - 24 + H] for k, v in h.items()}
n, T = h["close"].shape
D = T // 24
names = pd.read_csv(S / "coins.csv").query("market=='um'")
days = pd.date_range("2020-01-02", periods=D, freq="D")   # bar end 00:00 of the day after


def frame(a):
    return pd.DataFrame(a.T.astype("float64"), index=days, columns=names.coin.to_numpy())


c = np.asarray(h["close"])
cf = pd.DataFrame(c.T).ffill(limit=24).to_numpy().T
frame(cf[:, 23::24]).to_parquet(OUT / "close.parquet")
fill = np.full((n, D), np.nan)
fill[:, :-1] = cf[:, 24::24]                              # close of the hour after the decision
frame(fill).to_parquet(OUT / "fill.parquet")
last = pd.DataFrame(c.T).ffill().to_numpy().T             # last price ever, to close a dead position
lf = np.full((n, D), np.nan)
lf[:, :-1] = last[:, 24::24]
frame(lf).to_parquet(OUT / "fill_last.parquet")
for k in ("quote", "buy"):
    frame(np.asarray(h[k]).reshape(n, D, 24).sum(axis=2)).to_parquet(OUT / f"{k}.parquet")
f = np.nan_to_num(np.asarray(h["funding"]))
frame(f.reshape(n, D, 24).sum(axis=2)).to_parquet(OUT / "funding_day.parquet")
g = np.zeros((n, D))                                      # funding paid by a position held fill(d) -> fill(d+1)
cs = np.cumsum(f, axis=1)
g[:, :-2] = cs[:, 48::24][:, : D - 2] - cs[:, 24::24][:, : D - 2]
frame(g).to_parquet(OUT / "funding_held.parquet")
frame(np.asarray(h["hs"])[:, 23::24]).to_parquet(OUT / "hs.parquet")
import json  # noqa: E402

fine = json.loads((S / "um_5/done.json").read_text())["names"]
for k in ("oi", "ls_all", "ls_top"):
    a = np.load(S / f"um_5/{k}.npy", mmap_mode="r")[:, 12 * H:][:, 287::288][:, :D]
    pd.DataFrame(np.asarray(a).T.astype("float64"), index=days, columns=fine).to_parquet(OUT / f"{k}.parquet")
print(n, D, days[0], days[-1], "coins with a close per year:",
      frame(cf[:, 23::24]).notna().groupby(days.year).any().sum(axis=1).to_dict())
print("funding per day bp", (frame(f.reshape(n, D, 24).sum(axis=2)).where(frame(cf[:, 23::24]).notna()).stack().mean() * 1e4).round(2),
      "median half-spread", float(np.nanmedian(np.asarray(h["hs"])[:, 23::24])))
