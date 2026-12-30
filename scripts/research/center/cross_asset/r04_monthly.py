# ruff: noqa: E501
"""Round cross_asset-r04, after the skeptic's attack: (1) what the hard fill costs on any line-day of the list, 2015 to
2018, own count; (2) how steady a list is that is drawn up at each month's end, with a lower floor for staying.
Counts and costs only, no signal, no return.

    python r04_monthly.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd
from r04_list import panel


def main(out: Path) -> None:
    t, z = panel(out)
    up, down = [], []
    for o in z.values():
        q = o[(o.index >= "2015-01-01") & (o.index <= "2018-12-31")]
        if len(q) < 3:
            continue
        nxt = (q.mid + q["div"]).shift(-1) / q.price - 1     # tomorrow's middle, the dividend put back
        ok = q.on & nxt.notna() & (nxt.abs() < .2)
        up.append(nxt[ok].clip(lower=0))
        down.append((-nxt[ok]).clip(lower=0))
    u, d = pd.concat(up), pd.concat(down)
    print(f"hard fill, any line-day: buy {100 * u.mean():.2f}% over the close, sell {100 * d.mean():.2f}% under it, a change {100 * (u.mean() + d.mean()):.2f}%; with half a spread a side (0.17 or 0.25) about {100 * (u.mean() + d.mean()) + .4:.2f}%")

    days = pd.DatetimeIndex(sorted(set().union(*[o.index for o in z.values()])))
    days = days[days >= "2014-11-01"]
    ends = days[np.r_[days[1:].month != days[:-1].month, True]][:-1]
    base = {n: o.reindex(days) for n, o in z.items()}
    for name, stay in (("floor 100,000 to come and to stay", 1e5), ("100,000 to come, 50,000 to stay", 5e4)):
        inside: set = set()
        spells: dict = {}
        exits = {"dollars": 0, "price": 0, "unpaid or changed": 0, "ended": 0}
        size = []
        for i, e in enumerate(ends):
            new = set()
            for n, o in base.items():
                k = o.loc[e]
                if pd.isna(k.price):
                    if n in inside:
                        exits["ended"] += 1
                    continue
                floor = stay if n in inside else 1e5
                fine = bool(k.par) and bool(k.paid) and bool(k.steady)
                if fine and k["size"] >= floor:
                    new.add(n)
                elif n in inside:
                    exits["price" if not k.par else "unpaid or changed" if not fine else "dollars"] += 1
            c = pd.Series({n: t.cik[n] for n in new})
            many = c.groupby(c).size()
            use = {n for n in new if many[c[n]] >= 2}
            for q in many[many >= 2].index:
                spells.setdefault(q, []).append(i)
            size.append({"y": (e + pd.Timedelta(days=5)).year, "issuers": int((many >= 2).sum()), "series": len(use)})
            inside = new
        runs = []
        for v in spells.values():
            b = np.split(np.array(v), np.flatnonzero(np.diff(v) > 1) + 1)
            runs += [len(x) for x in b]
        s = pd.DataFrame(size)
        print(f"\n{name}: issuers {s.groupby('y').issuers.median().astype(int).to_dict()}, series {s.groupby('y').series.median().astype(int).to_dict()}")
        print(f"   stretches {len(runs)} at {len(spells)} issuers, middle {int(np.median(runs))} months; lines leaving {exits}")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
