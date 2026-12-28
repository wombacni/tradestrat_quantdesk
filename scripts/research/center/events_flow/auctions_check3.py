# ruff: noqa  (research check; no key, no network)
"""Data-sheet checks left over: 50 values against the second source, jumps against the last close, late openings. To 2021-12-31."""
import numpy as np
import pandas as pd

import auctions_check as a
from data_open import load
from quantdesk import minute_store as ms

src = a.STORE / "ext/alpaca_auctions"
p = pd.concat([pd.read_parquet(f, columns=["label", "date", "side", "t", "x", "p", "s", "c"]) for f in sorted((src / "raw").glob("*.parquet"))], ignore_index=True)
for k in ("label", "date", "side", "t", "x", "c"):
    p[k] = p[k].astype(str)
p["date"] = pd.to_datetime(p.date)
assert p.date.max() <= a.END
lst = a.listing_exchange(p)
op, cl = a.official(p, lst, "o")[0], a.official(p, lst, "c")[0]
d = load()
cx = ms.read_crosses(start="2018-05-01", end=a.END, adjusted=False, official_only=True, store=a.STORE)
cx["label"] = cx.ticker.replace({"MYL": "VTRS"})
j = cx.merge(d[["date", "label", "prevc", "atr_rel"]], on=["date", "label"])
calm = j[(j.open_cross / j.prevc - 1).abs() <= .5 * j.atr_rel]
for name, ref, col, frame in (("opening, days without a gap", calm, "open_cross", op), ("closing", j, "close_cross", cl)):
    s = ref.dropna(subset=[col]).merge(frame[["date", "label", "p"]], on=["date", "label"]).sample(50, random_state=20261228)
    e = (s.p / s[col] - 1).abs() * 1e4
    print(f"50 values, {name}: equal within 0.5 bp {int((e <= .5).sum())}/50, largest difference {e.max():.2f} bp")
m = op.merge(d[(d.grp > 0) & ~d.split_day][["date", "label", "prevc"]], on=["date", "label"])
g = (m.p / m.prevc - 1).abs()
print("official openings more than 40% from the last close (split days out):", int((g > .4).sum()), "of", len(m))
print("official close more than 40% from the previous day's (same label, split days out):", end=" ")
c = cl.sort_values(["label", "date"]).merge(d[["date", "label", "split_day", "grp"]], on=["date", "label"])
r = c.p / c.groupby("label").p.shift(1) - 1
print(int(((r.abs() > .4) & ~c.split_day & (c.grp > 0)).sum()), "of", int((c.grp > 0).sum()))
