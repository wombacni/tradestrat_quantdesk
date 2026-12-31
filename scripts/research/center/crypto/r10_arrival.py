# ruff: noqa: E501
"""crypto-r10: how many bids of the look arrived with the price already below them (opening price of the hour's first bar
under the bid)? 2021 to 2024 only. python r10_arrival.py > notes/crypto-r10_arrival.txt"""
import numpy as np
import pandas as pd
import r10_look as r

for h in (1, 2):
    start, stop = (r.at(x) for x in r.CFG["halves"][h])
    w = r.world(stop)
    g, _, may, _ = r.gather(w, start, stop)
    g = r.add_sales(g, w, stop)
    picks = r.lots(g, may, start, r.CFG["draws"], r.CFG["seed"] + h)
    f = pd.read_parquet(r.OUT / f"look{h}.parquet")
    n = np.bincount(np.concatenate(picks), minlength=len(f)) / len(picks)
    f["at"] = [w["bars"](i)[0]["open"][b] for i, b in zip(f.coin, f.hour, strict=True)] / f.bid - 1
    usd = n * f.net * r.CFG["stake"]
    print(f"half {h}: fills {len(f)}, a lot's {n.sum():.0f}, dollars {usd.sum():.0f}")
    for lab, k in (("price already under the bid on arrival", f["at"] < 0), ("more than 5% under", f["at"] < -0.05), ("bid over 1.15 times the price", f["at"] < 1 / 1.15 - 1)):
        kept = [p[~k.to_numpy()[p]] for p in picks]
        fig = r.figure(*r.per_event(f.net.to_numpy(), f.event.to_numpy(), kept, int(f.event.max()) + 1))
        print(f"  {lab}: fills {int(k.sum())}, a lot's {n[k].sum():.1f}, hours {f.hour[k].nunique()}, their dollars {usd[k].sum():.0f}, lowest price against the bid {f['at'][k].min() if k.any() else 0:.0%}; mean per event without them {fig:.2%}")
