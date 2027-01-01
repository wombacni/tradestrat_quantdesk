# ruff: noqa: E501
"""Round cross_asset-r12, look B: the way of a new paper from its listing, lead over older papers of its kind, learning half.

    python r12_lookb.py count|run <scratch>
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_look", Path(__file__).with_name("r12_look.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
WINDOWS = [(1, 5), (5, 20), (20, 62), (62, 125), (125, 250)]


def usable(w: L.World) -> pd.Index:
    """New papers with a first payment, on file or mended, within 130 days of the first price."""
    n = w.t[w.t.new]
    return pd.Index([k for k in n.index if k in w.paid and (w.s[w.paid[k].min()] - n["first"][k]).days <= 130])


def leads(w: L.World, names, lo: int, hi: int) -> pd.DataFrame:
    rows = []
    for k in names:
        p = int(w.p0[k])
        if p + hi >= len(w.s) or not w.live[p + lo, w.col[k]]:
            continue
        r = w.case(k, p + lo, p + hi)
        r["month"] = w.s[p].to_period("M")
        r["block"] = L.door.STARTS.searchsorted(w.s[p], side="right")
        rows.append(r)
    return pd.DataFrame(rows)


def mean_error(m: pd.DataFrame, x: str = "lead") -> tuple[float, float]:
    """Each month of listing alike; error from the sums over the blocks of the lot."""
    g = m.groupby("month").agg(v=(x, "mean"), block=("block", "first"))
    a = g.v.mean()
    e = (g.v - a).groupby(g.block).sum()
    return a, np.sqrt((e**2).sum() * len(e) / (len(e) - 1)) / len(g)


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    u = usable(w)
    if what == "count":
        n = w.t[w.t.new]
        print("new papers in the learning half:", len(n), "| with payments:", len(u), "|", w.t.group[u].value_counts().to_dict())
        for lo, hi in WINDOWS + [(1, 62)]:
            print(f"  sessions {lo} to {hi}: cases", sum(int(w.p0[k]) + hi < len(w.s) and w.live[int(w.p0[k]) + lo, w.col[k]] for k in u))
        return
    if what != "run" or (out / "lookb.parquet").exists():
        raise SystemExit("count or run; the look is taken once")
    print("LOOK B. Learning half, lead over older papers of the kind, before cost; each month of listing alike, error over 14 blocks")
    keep = []
    for name, names in (("all", u), ("preferred shares", u[w.t.group[u] == "pfd"]), ("small bonds", u[w.t.group[u] == "etd"])):
        for lo, hi in WINDOWS if name == "all" else [(1, 62)]:
            m = leads(w, names, lo, hi)
            a, e = mean_error(m)
            b = m.groupby("month").lead.mean().groupby(m.groupby("month").block.first()).mean()
            print(f"  {name}, sessions {lo} to {hi}: {100 * a:+.2f}% (error {100 * e:.2f}, {a / e:+.1f} errors; {len(m)} papers, {m.month.nunique()} months); blocks above zero {(b > 0).sum()} of {len(b)}; each paper alike {100 * m.lead.mean():+.2f}%, middle {100 * m.lead.median():+.2f}%; own {100 * mean_error(m, 'own')[0]:+.2f}%")
            keep.append(m.assign(name=name, lo=lo, hi=hi))
    k = pd.concat(keep)
    k["month"] = k.month.astype(str)
    k.to_parquet(out / "lookb.parquet")


if __name__ == "__main__":
    main()
