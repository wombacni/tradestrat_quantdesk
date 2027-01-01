# ruff: noqa: E501
"""Round cross_asset-r12, look 4: busy less quiet first day on the S&P years of the learning half, close of session 1 to
close of session 20, lead over older papers of the kind, before cost.

Busy: more than 2 million dollars traded in session 0 (the line of look 3, unchanged).

    python r12_look4.py count <scratch>    what goes with a busy first day, no return
    python r12_look4.py run <scratch>      once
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
END = pd.Timestamp("2019-01-20")


def usable(w: L.World, n: pd.DataFrame) -> pd.Series:
    """A first payment, on file or mended, within 130 days of the first price (as in look B)."""
    return pd.Series([k in w.paid and (w.s[w.paid[k].min()] - f).days <= 130 for k, f in n["first"].items()], index=n.index)


def join_small(m: pd.DataFrame) -> pd.DataFrame:
    """A block with fewer than three papers in either group is joined to the block before it (the first to the next)."""
    m = m.copy()
    while True:
        c = m.groupby(["block", "busy"]).size().unstack(fill_value=0)
        small = c.index[(c < 3).any(axis=1)]
        if not len(small) or len(c) == 1:
            return m
        i = c.index.get_loc(small[0])
        m.loc[m.block == small[0], "block"] = c.index[i - 1] if i else c.index[1]


def table(w: L.World, old: bool = False) -> pd.DataFrame:
    """S&P years (old=False), or the ICE cases of look 1 for the comparison of the kinds (count only)."""
    n = w.t[w.t.new & ((w.t["first"] <= END) if not old else (w.t["first"] >= "2019-11-01"))].copy()
    i = w.p0[n.index].astype(int).to_numpy()
    j = np.array([w.col[k] for k in n.index])
    n["usd"] = w.close.to_numpy()[i, j] * w.volume.to_numpy()[i, j]
    n["busy"] = n.usd > 2e6
    n["price0"] = w.raw.to_numpy()[i, j]
    n["p"], n["j"] = i, j
    n["block"] = L.door.STARTS.searchsorted(n["first"], side="right")
    n["papers_of_issuer"] = [int(((w.t.cik == c) & (w.t["first"] <= f)).sum()) for c, f in zip(n.cik, n["first"], strict=True)]
    return n


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    n = table(w)
    if what == "count":
        for name, u in (("S&P years", n), ("ICE years (look 3)", table(w, True))):
            print(f"{name}: papers {len(u)}, busy {u.busy.mean():.0%}")
            print("  busy by kind:", {k: f"{g.busy.mean():.0%} of {len(g)}" for k, g in u.groupby("kind")})
            for b, g in u.groupby("busy"):
                q = g.price0.quantile([.1, .25, .5, .75, .9]).round(2).tolist()
                print(f"  {'busy ' if b else 'quiet'}: papers of the same issuer in the half so far, mean {g.papers_of_issuer.mean():.1f}, first paper of its issuer {(g.papers_of_issuer == 1).mean():.0%}; price of session 0, tenths 10 25 50 75 90: {q}; under 25: {(g.price0 < 25).mean():.0%}; financial {g.sector.eq('Financial Services').mean():.0%}, land {g.sector.eq('Real Estate').mean():.0%}")
        u = join_small(n[usable(w, n)])
        print(f"cases of the look (payments known): {len(u)}; by block after joining small ones, busy and quiet:", ", ".join(f"{L.door.STARTS[b - 1]:%Y-%m} {int(g.busy.sum())}/{int((~g.busy).sum())}" for b, g in u.groupby("block")))
        return
    if what != "run" or (out / "look4.parquet").exists():
        raise SystemExit("count or run; the look is taken once")
    rows = []
    n = n[usable(w, n)]
    for k, r in n.iterrows():
        if not w.live[r.p + 1, r.j]:
            continue
        c = w.case(k, r.p + 1, r.p + 20)
        rows.append({**c, "busy": r.busy, "kind": r.kind, "block": r.block, "price0": r.price0, "first": r["first"], "issuer_papers": r.papers_of_issuer, "usd": r.usd})
    pd.DataFrame(rows).to_parquet(out / "look4.parquet")
    report(pd.read_parquet(out / "look4.parquet"))


def difference(m: pd.DataFrame) -> tuple[float, float, pd.Series]:
    """Busy less quiet within a block of the lot, each block with both groups alike; error from the scatter of the blocks."""
    g = m.groupby(["block", "busy"]).lead.mean().unstack().dropna()
    d = g[True] - g[False]
    return d.mean(), d.std(ddof=1) / np.sqrt(len(d)), d


def report(m: pd.DataFrame) -> None:
    print("LOOK 4. S&P years, learning half, session 1 to 20, before cost; busy less quiet within a block of the lot")
    for name, u in (("HEADLINE, all papers", join_small(m)), ("beside it, preferred shares only", join_small(m[m.kind == "pfd"]))):
        a, e, d = difference(u)
        print(f"{name}: {100 * a:+.2f}% (error {100 * e:.2f}, {len(d)} blocks, above zero {(d > 0).sum()}); papers {int(u.busy.sum())} and {int((~u.busy).sum())}; lead over older papers, each paper alike: busy {100 * u.lead[u.busy].mean():+.2f}%, quiet {100 * u.lead[~u.busy].mean():+.2f}%; middle {100 * u.lead[u.busy].median():+.2f}, {100 * u.lead[~u.busy].median():+.2f}%")


if __name__ == "__main__":
    main()
