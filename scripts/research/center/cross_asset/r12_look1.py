# ruff: noqa: E501
"""Round cross_asset-r12, look 1: does the purchase of the index funds pay who bought after the listing? ICE years, learning
half: from the close of session 1 to the close of the index day, lead over older papers of its kind, before cost.

Index day: the first month end at which the paper is at least two sessions old (bought at session 1, held one session at the
least); a paper whose first month end falls on session 0 or 1 has its index day a month later (volume says the same).
Cases whose index day lies after 2021 are left out.

    python r12_look1.py count <scratch>     dates only
    python r12_look1.py trial <scratch>     invented prices, with and without a planted lead
    python r12_look1.py run <scratch>       the look, once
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
START = pd.Timestamp("2019-11-01")


def cases(w: L.World) -> pd.DataFrame:
    s = w.s
    ends = np.array(sorted(s.get_loc(x) for x in pd.Series(s, index=s).groupby([s.year, s.month]).max()))
    n = w.t[w.t.new & (w.t["first"] >= START)]
    rows = []
    for k in n.index:
        p = int(w.p0[k])
        first_end = ends[ends >= p][0]
        later = ends[ends >= p + 2]
        rows.append({"ticker": k, "a": p + 1, "b": int(later[0]) if len(later) else -1, "first_end_age": int(first_end - p)})
    c = pd.DataFrame(rows)
    c["alive"] = [b > 0 and bool(w.live[b, w.col[k]]) for k, b in zip(c.ticker, c.b, strict=True)]
    c["day"] = [s[b] if b > 0 else pd.NaT for b in c.b]
    return c


def joined_days(c: pd.DataFrame) -> pd.DataFrame:
    """An index day with fewer than three papers is joined to the index day before it (the first one to the next)."""
    c = c.copy()
    while True:
        n = c.groupby("day").size().sort_index()
        small = n[n < 3]
        if small.empty or len(n) == 1:
            return c
        d = small.index[0]
        i = n.index.get_loc(d)
        c.loc[c.day == d, "day"] = n.index[i - 1] if i else n.index[1]


def measure(w: L.World, c: pd.DataFrame, without: dict | None = None) -> pd.DataFrame:
    rows = [w.case(r.ticker, r.a, r.b, None if without is None else without[r.a]) for r in c.itertuples()]
    m = pd.DataFrame(rows)
    m["day"] = c.day.to_numpy()
    return m


def tell(m: pd.DataFrame, x: str = "lead") -> str:
    a, e, k = L.by_day(m, x)
    b, f = L.by_paper(m, x)
    return f"each index day alike {100 * a:+.2f}% (error {100 * e:.2f}, {k} days); each paper alike {100 * b:+.2f}% (error {100 * f:.2f}, {len(m)} papers)"


def invented(w: L.World, rng: np.random.Generator, c: pd.DataFrame, lead: float) -> pd.DataFrame:
    """Made-up closes on the true dates: a market of 0.3% a day, a swing shared by new papers, own moves of 0.5%, the
    planted lead spread evenly from session 1 to the index day."""
    n, k = w.close.shape
    r = rng.normal(0, .003, n)[:, None] + rng.normal(0, .005, (n, k))
    shared = rng.normal(0, .0015, n)
    for q in c.itertuples():
        j = w.col[q.ticker]
        r[q.a + 1:q.b + 1, j] += lead / (q.b - q.a) + shared[q.a + 1:q.b + 1]
    return pd.DataFrame(25 * np.exp(np.cumsum(r - r.mean(axis=0), axis=0) * 1.0), index=w.close.index, columns=w.close.columns)


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    c0 = cases(w)
    c = joined_days(c0[c0.alive])
    if what == "count":
        print("new papers of the ICE years in the learning half:", len(c0), "| index day in 2021 or before and alive there:", len(c), "| left out (index day after 2021, or ended before):", int((~c0.alive).sum()))
        u = c0[c0.alive]
        print("first month end on session 0 or 1, index day a month later:", int((u.first_end_age < 2).sum()), "| on session 2, held one session only:", int(((u.first_end_age == 2)).sum()))
        h = u.b - u.a
        print("sessions held, tenths 10 25 50 75 90:", h.quantile([.1, .25, .5, .75, .9]).astype(int).tolist())
        print("papers by index day, as they fall:", {str(k.date()): int(v) for k, v in u.groupby("day").size().items()})
        print("after joining days of fewer than three papers:", c.day.nunique(), "days", c.groupby("day").size().tolist())
        print("kinds:", w.t.group.reindex(c.ticker).value_counts().to_dict())
        y = [len(w.yard(a, w.groups[w.col[k]])) for k, a in zip(c.ticker, c.a, strict=True)]
        print("older papers in the yardstick, fewest and middle, preferred:", *np.quantile([v for v, k in zip(y, c.ticker, strict=True) if w.t.group[k] == "pfd"], [0, .5]), "| bonds:", *np.quantile([v for v, k in zip(y, c.ticker, strict=True) if w.t.group[k] == "etd"], [0, .5]))
        pay = [any((w.paid.get(k, np.array([], int)) > a) & (w.paid.get(k, np.array([], int)) <= b)) for k, a, b in zip(c.ticker, c.a, c.b, strict=True)]
        none = [k not in w.paid for k in c.ticker]
        print("cases with a payment in the window:", int(sum(pay)), "| papers without any payment on file or mended:", int(sum(none)))
        return
    if what == "trial":
        rng = np.random.default_rng(12)
        for lead in (0.0, 0.005):
            got, far = [], 0
            for _ in range(40):
                w.px = invented(w, rng, c, lead).to_numpy()
                keep, w.cash = w.cash, np.zeros_like(w.cash)
                m = measure(w, c)
                w.cash = keep
                a, e, _k = L.by_day(m)
                got.append(a)
                far += abs(a) > 2 * e
            print(f"planted {100 * lead:.1f}%: found in the mean {100 * np.mean(got):+.2f}%, scatter of 40 worlds {100 * np.std(got):.2f}, beyond two errors in {far} of 40; over 0.27% in {sum(g > .0027 for g in got)}, over 0.5% in {sum(g > .005 for g in got)}")
        return
    if what != "run":
        raise SystemExit("count, trial or run")
    done = out / "look1.parquet"
    if done.exists():
        raise SystemExit("look 1 has been taken")
    h = pd.read_parquet(out / "fund_holdings.parquet")
    h = h[h.fund == "PFF"]
    key = w.t.cusips.str.split().explode().str.strip(",")
    held = {d: set(key.index[key.isin(g.cusip)]) for d, g in h.groupby("report_date")}
    without = {}
    for a in c.a.unique():
        d = [x for x in held if x <= w.s[a]]
        without[a] = held[max(d)]
    m = measure(w, c, without)
    y = L.ten_year().reindex(w.s).ffill().to_numpy()
    m["rate"] = y[m.b] - y[m.a]
    m["kind"] = w.t.group.reindex(m.ticker).to_numpy()
    m["age"] = m.b - m.a + 1
    m.to_parquet(done)
    print("LOOK 1. ICE years, learning half, close of session 1 to close of the index day, before cost")
    print("HEADLINE, lead over older papers:", tell(m))
    g = m.groupby("day").lead.mean()
    print(f"without its best index day: {100 * g.drop(g.idxmax()).mean():+.2f}%; without its worst {100 * g.drop(g.idxmin()).mean():+.2f}%; days above zero {(g > 0).sum()} of {len(g)}")
    print("by index day, lead % (papers):", ", ".join(f"{d:%Y-%m} {100 * v:+.2f} ({int((m.day == d).sum())})" for d, v in g.items() if (m.day == d).sum() >= 5), "| days of fewer than five papers are not printed")
    print("beside it, no looks of their own")
    print("  own return:", tell(m, "own"))
    print("  older papers:", tell(m, "yard"))
    print("  lead over older papers PFF does not hold:", tell(m, "lead2"), "| fewest of them", int(m.older2.min()))
    print("  change of the ten-year yield over the window, mean of the days, points:", round(m.groupby("day").rate.mean().mean(), 3), "| link of a day's lead with it:", round(float(g.corr(m.groupby("day").rate.mean())), 2))
    print(f"  middle case {100 * m.lead.median():+.2f}%; cases above zero {(m.lead > 0).mean():.0%}; scatter of a case {100 * m.lead.std():.2f}; cases with a payment in the window {int(m.payment_in_window.sum())}")


if __name__ == "__main__":
    main()
