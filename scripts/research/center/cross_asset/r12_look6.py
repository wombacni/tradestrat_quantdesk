# ruff: noqa: E501
"""Round cross_asset-r12, look 6, link 7: papers that stand clearly above 25 although they can be called, against papers of
the same kind that can be called and stand below 25.

Age: sessions since the first price in the file, a lower bound for papers of before 2015. Callable: at least 4.5 years old by
that bound (nearly all may be called after five years). Price without the accrued payment: price as traded less the usual
payment times the calendar days since the last one / 91.3 (at most one payment).
Above: that price over 25.50, so a call costs the holder 2% or more, more than a quarter's income. Below: 23.50 to 25.00.
Groups are drawn up at the last session of a quarter and held from the close of the next session for a quarter.

    python r12_look6.py count|run <scratch>
"""
from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

spec = importlib.util.spec_from_file_location("ca_r12_look", Path(__file__).with_name("r12_look.py"))
L = importlib.util.module_from_spec(spec)
spec.loader.exec_module(L)
OLD = 4.5


def groups(w: L.World) -> pd.DataFrame:
    """One row a paper and quarter: session of the signal, group, kind."""
    s = w.s
    ends = [s.get_loc(x) for x in pd.Series(s, index=s).groupby([s.year, s.quarter]).max()]
    ends = [i for i in ends if s[i] >= pd.Timestamp("2014-12-31")]
    raw, days = w.raw.to_numpy(), s.to_numpy()
    first = w.t["first"].to_numpy()
    cash = np.diff(w.cash, axis=0, prepend=0)
    rows = []
    for i, nxt in zip(ends[:-1], ends[1:], strict=True):
        for j, n in enumerate(w.t.index):
            if not w.live[i, j] or not w.live[i + 1, j] or not w.recent[i, j] or w.volume.to_numpy()[i, j] <= 0:
                continue
            age = (days[i] - first[j]) / np.timedelta64(1, "D") / 365.25
            p = w.paid[n]
            p = p[p <= i]
            one = np.median(cash[p[-4:], j])
            ago = (days[i] - days[p[-1]]) / np.timedelta64(1, "D")
            clean = raw[i, j] - one * min(ago / 91.3, 1.0)
            rows.append({"i": i, "nxt": nxt, "ticker": n, "j": j, "kind": w.groups[j], "age": age, "clean": clean, "yield": 4 * one / 25, "known": bool(w.t.new.iloc[j] or w.t["first"].iloc[j] < pd.Timestamp("2014-01-01"))})
    q = pd.DataFrame(rows)
    q["callable"] = q.age >= OLD
    q["side"] = np.select([q.clean > 25.5, q.clean.between(23.5, 25.0)], ["above", "below"], "")
    q["quarter"] = [f"{s[i].year}Q{s[i].quarter}" for i in q.i]
    return q


def main() -> None:
    what, out = sys.argv[1], Path(sys.argv[2])
    w = L.World(out)
    q = groups(w)
    if what == "count":
        c = q[q.callable]
        t = c.groupby(["quarter", "side"]).size().unstack(fill_value=0).rename(columns={"": "neither"})
        t["all papers"] = q.groupby("quarter").size()
        print("papers behind the door that are at least 4.5 years old in the file, by quarter's end\n" + t.T.to_string())
        k = c[c.side != ""].groupby(["quarter", "kind", "side"]).size().unstack(fill_value=0)
        print("by kind, middle quarter from 2019Q1 on:", k.loc["2019Q1":].groupby("kind").median().to_dict())
        early = c[c.quarter < "2018Q4"]
        print("before 2018Q4: paper-quarters of certain age", len(early), early.kind.value_counts().to_dict(), early.side.value_counts().to_dict())
        for side in ("above", "below"):
            x = c[c.side == side]
            sets = {k_: set(g.ticker) for k_, g in x.groupby("quarter")}
            ks = sorted(sets)
            lv = [1 - len(sets[a] & sets[b]) / len(sets[a]) for a, b in zip(ks[:-1], ks[1:], strict=True) if len(sets[a]) >= 10]
            print(f"{side}: papers leave the group from quarter to quarter {np.mean(lv):.0%}, so a place changes {4 * np.mean(lv):.1f} times a year; issuers {w.t.cik.reindex(x.ticker.unique()).nunique()}; coupon on face value, middle {x['yield'].median():.1%}; price without the accrued payment, quarters {x.clean.quantile([.25, .5, .75]).round(2).tolist()}")
        x = c[(c.side == "above")]
        gone = [not w.live[min(b, len(w.s) - 1), j] for b, j in zip(x.nxt, x.j, strict=True)]
        print(f"above: end within the quarter {np.mean(gone):.0%} of paper-quarters; below: {np.mean([not w.live[b, j] for b, j in zip(c.nxt[c.side == 'below'], c.j[c.side == 'below'], strict=True)]):.0%}")
        return
    if what == "trial":
        rng = np.random.default_rng(6)
        m0 = factors(w)
        for lead in (0.0, -0.04):
            got, far = [], 0
            for _ in range(40):
                n, k = w.close.shape
                r = rng.normal(0, .004, n)[:, None] * rng.uniform(.5, 1.5, k) + rng.normal(0, .006, (n, k))
                for x in q[q.callable & (q.side == "above")].itertuples():
                    r[x.i + 2:x.nxt + 2, x.j] += lead / 252
                w.px, keep, w.cash = 25 * np.exp(np.cumsum(r, axis=0)), w.cash, np.zeros_like(w.cash)
                a, e, _b = corrected(monthly(w, q), m0)
                w.cash = keep
                got.append(a)
                far += a < -.02 and a < -2 * e
            print(f"planted {100 * lead:.0f} points a year: found in the mean {100 * np.mean(got):+.1f}, scatter of 40 worlds {100 * np.std(got):.1f}; passes the line in {far} of 40")
        return
    if what != "run" or (out / "look6.parquet").exists():
        raise SystemExit("count, trial or run; the look is taken once")
    m, f = monthly(w, q), factors(w)
    m.to_parquet(out / "look6.parquet")
    report(m, f)


def factors(w: L.World) -> pd.DataFrame:
    """Monthly return of PFF with its payments and of a ten-year Treasury (computed), to the end of 2021."""
    store = Path(os.environ["QUANTDESK_STORE"]) / "ext"
    p = pd.read_parquet(store / "sharadar/clean/funds.parquet", columns=["date", "closeadj"], filters=[("ticker", "==", "PFF"), ("date", "<=", L.door.LAST.date()), ("date", ">=", pd.Timestamp("2014-12-01").date())])
    p = p.assign(date=pd.to_datetime(p.date)).set_index("date").closeadj.sort_index().groupby(lambda x: x.to_period("M")).last().pct_change()
    t = pd.read_parquet(store / "ust_gsw/clean/total_return_computed.parquet", filters=[("date", "<=", L.door.LAST)])
    t = t[t.maturity == 10].set_index("date").ret
    t = (1 + t).groupby(lambda x: x.to_period("M")).prod() - 1
    return pd.DataFrame({"pff": p, "bond": t}).dropna()


def monthly(w: L.World, q: pd.DataFrame) -> pd.DataFrame:
    """Return of each group by month, above and below within a kind, kinds weighted by the smaller group; at least three papers
    a group and kind and five a group in all. Equal stakes at the start of the quarter, held to its end; from the close of the
    session after the signal to the close of the session after the next one."""
    s = w.s
    rows = []
    for (i, nxt), g in q[q.callable & (q.side != "")].groupby(["i", "nxt"]):
        if (g.side == "above").sum() < 5 or (g.side == "below").sum() < 5:
            continue
        a, b = i + 1, min(nxt + 1, len(s) - 1)
        cut = [a] + [x for x in range(a + 1, b) if s[x].month != s[x + 1].month] + [b]
        cut = sorted(set(cut))
        val = {}
        for (kind, side), x in g.groupby(["kind", "side"]):
            if len(x) >= 3:
                val[kind, side] = (np.array([(1 + w.ret(x.j.to_numpy(), a, c)).mean() for c in cut]), len(x))
        ks = [k for k in ("pfd", "etd") if (k, "above") in val and (k, "below") in val]
        if not ks:
            continue
        wt = np.array([min(val[k, "above"][1], val[k, "below"][1]) for k in ks], float)
        wt /= wt.sum()
        for n, (c0, c1) in enumerate(zip(cut[:-1], cut[1:], strict=True)):
            r = {side: sum(v * (val[k, side][0][n + 1] / val[k, side][0][n] - 1) for v, k in zip(wt, ks, strict=True)) for side in ("above", "below")}
            rows.append({"month": str(s[c1].to_period("M")) if c1 - c0 > 1 else None, "days": c1 - c0, "quarter": f"{s[a].year}Q{s[a].quarter}", "papers_above": int((g.side == "above").sum()), "papers_below": int((g.side == "below").sum()), **r})
    m = pd.DataFrame(rows)
    return m[m.month.notna()].reset_index(drop=True)


def corrected(m: pd.DataFrame, f: pd.DataFrame, sub: pd.Series | None = None) -> tuple[float, float, np.ndarray]:
    """Above less below, freed of its moves with PFF and with the ten-year bond: a year, its error by quarter, the two slopes."""
    if sub is not None:
        m = m[sub]
    x = f.reindex(pd.PeriodIndex(m.month, freq="M"))
    y = (m.above - m.below).to_numpy()
    X = np.column_stack([np.ones(len(m)), x.pff, x.bond])
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    u = y - X @ b
    g = pd.DataFrame(X * u[:, None]).groupby(m.quarter.to_numpy()).sum().to_numpy()
    k = len(g)
    v = inv @ (g.T @ g) @ inv * k / (k - 1) * (len(m) - 1) / (len(m) - 3)
    return 12 * b[0], 12 * np.sqrt(v[0, 0]), b[1:]


def report(m: pd.DataFrame, f: pd.DataFrame) -> None:
    a, e, b = corrected(m, f)
    d = m.above - m.below
    print("LOOK 6, link 7. Learning half; papers that can be called: above 25.50 less below 25 (without the accrued payment), before cost")
    print(f"HEADLINE, freed of the moves with PFF and the ten-year bond: {100 * a:+.1f} points a year (error {100 * e:.1f}, {a / e:+.1f} errors; {m.quarter.nunique()} quarters, {len(m)} months); slopes on PFF {b[0]:+.2f}, on the bond {b[1]:+.2f}")
    h = d.groupby(m.quarter).sum()
    print(f"beside it, as it stands: {1200 * d.mean():+.1f} points a year, error {400 * h.std(ddof=1) / np.sqrt(len(h)):.1f}; above {1200 * m.above.mean():+.1f}% a year, below {1200 * m.below.mean():+.1f}%; quarters in which above lagged {(h < 0).sum()} of {len(h)}")
    for name, sub in (("without February to May 2020", ~m.month.isin(["2020-02", "2020-03", "2020-04", "2020-05"])), ("from April 2019", m.quarter >= "2019Q2")):
        x, y, _ = corrected(m, f, sub)
        print(f"  {name}, freed: {100 * x:+.1f} (error {100 * y:.1f}, {int(sub.sum())} months)")


if __name__ == "__main__":
    main()
