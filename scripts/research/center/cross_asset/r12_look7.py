# ruff: noqa: E501
"""Round cross_asset-r12, look 7, the last one: the first candidate whole. ICE years, learning half, every new paper, from the
close of session 1 to ten sessions after its index day (as in look 1), lead over older papers of the kind, before cost.

No paper is left out for want of a later payment; whose payment is not on file is valued by its price alone, which can only
lower the lead. Windows that end after 2021 are left out.

    python r12_look7.py count <scratch>            dates and payments only
    python r12_look7.py trial <scratch>            invented prices
    python r12_look7.py run <scratch> <commit>     once; refuses unless that commit holds this very program
"""
from __future__ import annotations

import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_look1", Path(__file__).with_name("r12_look1.py"))
one = importlib.util.module_from_spec(spec)
spec.loader.exec_module(one)
L = one.L
AFTER, LINE = 10, 0.0048


def cases(w: L.World) -> tuple[pd.DataFrame, dict]:
    c = one.cases(w)
    n = {"all": len(c), "index day after 2021": int((c.b < 0).sum())}
    c = c[c.b > 0].copy()
    c["i"], c["b"] = c.b, c.b + AFTER
    n["window ends after 2021"] = int((c.b >= len(w.s)).sum())
    c = c[c.b < len(w.s)]
    n["no price at session 1"] = int(sum(not w.live[a, w.col[k]] for k, a in zip(c.ticker, c.a, strict=True)))
    c = c[[bool(w.live[a, w.col[k]]) for k, a in zip(c.ticker, c.a, strict=True)]]
    return one.joined_days(c.reset_index(drop=True)), n


def passes(m: pd.DataFrame) -> bool:
    a, e, _ = L.by_day(m)
    return a >= LINE and a >= 2 * e and m.lead.mean() > LINE


def committed(commit: str) -> bool:
    here = Path(__file__).resolve()
    git = lambda *a: subprocess.run(["git", "-C", str(here.parent), *a], capture_output=True, check=True).stdout  # noqa: E731
    name = git("ls-files", "--full-name", here.name).decode().strip()
    return bool(name) and git("show", f"{commit}:{name}") == here.read_bytes()


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    c, n = cases(w)
    if what == "count":
        print("new papers of the ICE years in the learning half:", n, "| cases:", len(c))
        g = c.groupby("day").size()
        print(f"index days {len(g)}, papers a day fewest {g.min()}, middle {g.median():.0f}, most {g.max()}; sessions held, tenths 10 50 90:", (c.b - c.a).quantile([.1, .5, .9]).astype(int).tolist())
        print("kinds:", w.t.group.reindex(c.ticker).value_counts().to_dict())
        first = np.array([w.paid[k].min() if k in w.paid else -1 for k in c.ticker])
        known = np.array([p > 0 and (w.s[p] - w.t["first"][k]).days <= 130 for p, k in zip(first, c.ticker, strict=True)])
        inside = known & (first > c.a.to_numpy()) & (first <= c.b.to_numpy())
        more = sum(((w.paid[k] > a) & (w.paid[k] <= b)).sum() > 1 for k, a, b in zip(c.ticker, c.a, c.b, strict=True) if k in w.paid)
        share = inside.sum() / known.sum()
        size = np.median([w.cash[b, w.col[k]] - w.cash[a, w.col[k]] for k, a, b, q in zip(c.ticker, c.a, c.b, inside, strict=True) if q]) / 25
        print(f"first payment known: {known.sum()}, of these inside the window {inside.sum()} ({share:.0%}); more than one payment inside: {more}; first payment unknown: {(~known).sum()}")
        print(f"expected among the unknown: {share * (~known).sum():.0f} payments of {100 * size:.1f}% missing in the window; the lead, each paper alike, is then too low by about {100 * share * (~known).sum() * size / len(c):.2f} points")
        print("papers that end inside the window (carried at the last price):", "fewer than five" if (e := sum(not w.live[b, w.col[k]] for k, b in zip(c.ticker, c.b, strict=True))) < 5 else e)
        print("older papers in the yardstick, fewest:", min(len(w.yard(a, w.groups[w.col[k]])) for k, a in zip(c.ticker, c.a, strict=True)))
        return
    if what == "trial":
        rng = np.random.default_rng(7)
        w.cash = np.zeros_like(w.cash)
        for lead in (0.0, .0048, .01):
            got, ok = [], 0
            for _ in range(60):
                w.px = one.invented(w, rng, c, lead).to_numpy()
                m = one.measure(w, c)
                got.append(L.by_day(m)[0])
                ok += passes(m)
            print(f"planted {100 * lead:.2f}%: found in the mean {100 * np.mean(got):+.2f}%, scatter of 60 worlds {100 * np.std(got):.2f}; meets the line in {ok} of 60")
        return
    if what != "run" or len(sys.argv) < 4 or not committed(sys.argv[3]):
        raise SystemExit("count, trial, or run <scratch> <commit that holds this program>")
    done = out / "look7.parquet"
    if done.exists():
        raise SystemExit("look 7 has been taken")
    m = one.measure(w, c)
    tail = pd.DataFrame([w.case(r.ticker, r.i, r.i + AFTER) for r in c.itertuples()])
    tail["day"] = c.day.to_numpy()
    m.to_parquet(done)
    a, e, k = L.by_day(m)
    print("LOOK 7. ICE years, learning half, close of session 1 to ten sessions after the index day, before cost; program of commit", sys.argv[3])
    print("HEADLINE, lead over older papers:", one.tell(m), f"; {a / e:+.1f} errors")
    print("LINE (0.48% and two errors, and each paper alike above 0.48%):", "MET" if passes(m) else "MISSED")
    g = m.groupby("day").lead.mean()
    x = m.lead.sort_values()
    print("beside it, no looks of their own")
    print("  the ten sessions after the index day alone:", one.tell(tail.dropna(subset=["lead"])))
    print(f"  without the best index day {100 * g.drop(g.idxmax()).mean():+.2f}%; days above zero {(g > 0).sum()} of {k}")
    print("  without the three largest cases:", one.tell(m.drop(x.index[-3:])))
    print("  without the three largest and the three smallest:", one.tell(m.drop(x.index[-3:].append(x.index[:3]))))
    print("  own return:", one.tell(m, "own"))


if __name__ == "__main__":
    main()
