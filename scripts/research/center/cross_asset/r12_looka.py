# ruff: noqa: E501
"""Round cross_asset-r12, look A: what follows the purchase. S&P years, learning half, preferred shares listed at least five
sessions before the list was fixed, at their first index day; lead over older preferred shares afterwards.

    python r12_looka.py count|run <scratch>
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import pandas as pd


def by_path(name: str):
    spec = importlib.util.spec_from_file_location(f"ca_{name}", Path(__file__).with_name(f"{name}.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


one, two = by_path("r12_look1"), by_path("r12_look2")
L = one.L


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    days = two.index_days(w.s)
    n = w.t[w.t.new & (w.t.kind == "pfd")]
    rows = []
    for k in n.index:
        p = int(w.p0[k])
        nxt = [i for i, r in sorted(days.items()) if r >= p + 5]
        first = [i for i in sorted(days) if i >= p]
        if nxt and first and nxt[0] == first[0] and w.live[nxt[0], w.col[k]]:
            rows.append({"ticker": k, "i": nxt[0], "day": w.s[nxt[0]]})
    c = one.joined_days(pd.DataFrame(rows))
    print("papers", len(c), "| index days", c.day.nunique(), c.groupby("day").size().tolist())
    if what == "count":
        return
    if what != "run" or (out / "looka.parquet").exists():
        raise SystemExit("count or run; the look is taken once")
    keep = []
    print("LOOK A. Lead over older preferred shares after the index day, before cost")
    for lo, hi in ((0, 10), (10, 30)):
        m = pd.DataFrame([w.case(r.ticker, r.i + lo, r.i + hi) for r in c.itertuples()])
        m["day"] = c.day.to_numpy()
        m = m.dropna(subset=["lead"])
        g = m.groupby("day").lead.mean()
        print(f"  sessions {lo} to {hi} after it:", one.tell(m), f"; days above zero {(g > 0).sum()} of {len(g)}")
        keep.append(m.assign(lo=lo))
    pd.concat(keep).to_parquet(out / "looka.parquet")


if __name__ == "__main__":
    main()
