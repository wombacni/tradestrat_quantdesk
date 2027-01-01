# ruff: noqa: E501
"""Round cross_asset-r12, look 5: new against like. The lead of new papers from session 20 to session 125 over all older
papers of the kind (known from look B in two parts) and over those of them that stand within half a dollar of 25 at the start.

    python r12_look5.py count|run <scratch>
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_lookb", Path(__file__).with_name("r12_lookb.py"))
B = importlib.util.module_from_spec(spec)
spec.loader.exec_module(B)
L = B.L
LO, HI = 20, 125


def like(w: L.World, a: int, group: str) -> np.ndarray:
    y = w.yard(a, group)
    raw = w.raw.to_numpy()[a, y]
    return y[(raw >= 24.5) & (raw <= 25.5)]


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    names = B.usable(w)
    rows = []
    for k in names:
        p, j = int(w.p0[k]), w.col[k]
        a, b = p + LO, p + HI
        if b >= len(w.s) or not w.live[a, j]:
            continue
        g = w.groups[j]
        z, y = like(w, a, g), w.yard(a, g)
        rows.append({"ticker": k, "a": a, "b": b, "group": g, "month": w.s[p].to_period("M"), "block": L.door.STARTS.searchsorted(w.s[p], side="right"), "near": len(z), "older": len(y),
                     "price": w.raw.to_numpy()[a, j], "above": float((w.raw.to_numpy()[a, y] > 25.5).mean()), "below": float((w.raw.to_numpy()[a, y] < 24.5).mean())})
    c = pd.DataFrame(rows)
    c["self_near"] = c.price.between(24.5, 25.5)
    if what == "count":
        print("cases:", len(c), "| older papers near 25, by kind, fewest and middle:", {g: (int(x.near.min()), int(x.near.median())) for g, x in c.groupby("group")}, "| cases with fewer than ten such papers:", int((c.near < 10).sum()))
        print(f"where the older papers stand at the start, mean: above 25.5 {c.above.mean():.0%}, below 24.5 {c.below.mean():.0%}, between {1 - c.above.mean() - c.below.mean():.0%}")
        print(f"new papers at session 20: above 25.5 {(c.price > 25.5).mean():.0%}, below 24.5 {(c.price < 24.5).mean():.0%}, between {c.self_near.mean():.0%}")
        return
    if what != "run" or (out / "look5.parquet").exists():
        raise SystemExit("count or run; the look is taken once")
    y10 = L.ten_year().reindex(w.s).ffill().to_numpy()
    c = c[c.near >= 10].copy()
    c["own"] = [w.ret(w.col[k], a, b) for k, a, b in zip(c.ticker, c.a, c.b, strict=True)]
    c["all"] = [o - w.ret(w.yard(a, g), a, b).mean() for o, a, b, g in zip(c.own, c.a, c.b, c.group, strict=True)]
    c["like"] = [o - w.ret(like(w, a, g), a, b).mean() for o, a, b, g in zip(c.own, c.a, c.b, c.group, strict=True)]
    c["rate"] = y10[c.b] - y10[c.a]
    c.assign(month=c.month.astype(str)).to_parquet(out / "look5.parquet")
    print("LOOK 5. Learning half, sessions 20 to 125, before cost; each month of listing alike, error over the blocks")
    for name, x in (("lead over all older papers of the kind", "all"), ("HEADLINE, lead over those within half a dollar of 25", "like")):
        a, e = B.mean_error(c, x)
        print(f"{name}: {100 * a:+.2f}% (error {100 * e:.2f}, {a / e:+.1f} errors; {len(c)} papers, {c.month.nunique()} months, {c.block.nunique()} blocks); each paper alike {100 * c[x].mean():+.2f}%, middle {100 * c[x].median():+.2f}%")
    u = c[c.self_near]
    a, e = B.mean_error(u, "like")
    print(f"beside it, new papers that are themselves within half a dollar of 25 at session 20: {100 * a:+.2f}% (error {100 * e:.2f}, {len(u)} papers)")
    g = c.groupby("month")[["all", "like", "rate"]].mean()
    for name, q in (("falling", g[g.rate < 0]), ("rising", g[g.rate >= 0])):
        print(f"beside it, months of listing with a {name} ten-year yield over the window: {len(q)}, yield {q.rate.mean():+.2f} points; lead over all {100 * q['all'].mean():+.2f}%, over like ones {100 * q['like'].mean():+.2f}%")
    print("link of a month's lead with the change of the yield: over all", round(float(g["all"].corr(g.rate)), 2), "| over like ones", round(float(g["like"].corr(g.rate)), 2))


if __name__ == "__main__":
    main()
