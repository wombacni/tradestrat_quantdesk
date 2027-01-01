# ruff: noqa: E501
"""Round cross_asset-r12, breaking question (c), continued: can the missing payments be put back? The method of round 4
(r04_repair.py: month and day after which the price falls most, size from the mean fall) tried on small bonds, new papers and
short lives with the payments on file hidden; then applied. The first payment of a new paper is odd: its size is reckoned from
the days since the first price, tried on papers whose payments are on file.

The moves of the price are read by the program to find payments; printed are only hits and misses. What it uses is the whole
life of a paper: it mends the record of what was paid, and may never feed a signal.

    python r12_repair.py <scratch folder>
"""
from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
spec = importlib.util.spec_from_file_location("r04_repair", HERE / "r04_repair.py")
r04 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(r04)
FALL = r04.FALL
T, LEAD = 5, 1.5


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25].set_index("ticker")
    d = pd.read_parquet(out / "days.parquet", columns=["ticker", "date", "closeunadj"])
    d = d[d.ticker.isin(t.index) & (d.closeunadj > 0)]
    by = {n: g.set_index("date") for n, g in d.groupby("ticker") if len(g) >= 126}
    a = pd.read_parquet(out / "actions.parquet")
    a = a[(a.action == "dividend") & (a.value > 0) & a.ticker.isin(t.index)].sort_values("date")
    everything = a                            # the checker's find: payments of papers with less than half a year of days stay in the table
    a = a[a.ticker.isin(by)]
    paid = {n: g for n, g in a.groupby("ticker")}
    ex = r04.excess(by, paid)
    print("papers of 25 dollars with half a year of days:", len(by), "| without any payment on file:", len(by) - len(paid), {k: int(sum(t.kind[n] == k for n in by if n not in paid)) for k in ("pfd", "etd", "cefpfd")})

    rows = []
    for n, g in paid.items():
        gap = g.date.diff().dt.days.median()
        if len(g) < 6 or not 80 < gap < 100 or (np.abs(g.value / g.value.median() - 1) < .02).mean() < .8:
            continue
        x = ex[n].reindex(by[n].index)
        x = x.iloc[:630]                              # the first two and a half years, a new paper's case
        real = g[(g.date > x.index[3]) & (g.date <= x.index[-1])]
        if len(real) < 2:
            continue
        pos, size, tv, lead = r04.pattern(-x)
        rp = np.searchsorted(x.index.to_numpy(), real.date.to_numpy())
        near = np.array([np.min(np.abs(pos - r)) if len(pos) else 99 for r in rp])
        made = sum(np.min(np.abs(rp - p)) > 5 for p in pos)
        true = float((real.value.to_numpy() / by[n].closeunadj.to_numpy()[np.minimum(rp, len(x) - 1)])[1:].mean())
        rows.append({"kind": t.kind[n], "new": t.new[n], "ok": tv >= T and lead >= LEAD, "n": len(rp), "found": (near <= 5).sum(), "one": (near <= 1).sum(), "made": made, "size": size / FALL / true})
    z = pd.DataFrame(rows)
    print("\ntrial, payments hidden, bar of round 4 (t 5, lead 1.5)")
    for name, u in {"preferred": z[z.kind == "pfd"], "small bonds": z[z.kind == "etd"], "new papers": z[z.new], "new small bonds": z[z.new & (z.kind == "etd")]}.items():
        q = u[u.ok]
        print(f"  {name}: papers {len(u)}, pass the bar {u.ok.mean():.0%}; right month and day in {(q.found / q.n > .8).mean():.0%}, payments within one day {q.one.sum() / q.n.sum():.0%}, within five {q.found.sum() / q.n.sum():.0%}, invented {q.made.sum() / (q.n.sum() + q.made.sum()):.0%}; size found over true, 5 25 50 75 95 in 100: {q['size'].quantile([.05, .25, .5, .75, .95]).round(2).tolist()}")

    # papers with no payment on file, and (the skeptic's find) papers whose payments on file stop long before their end:
    # there the part after the last payment is mended by itself
    made, w = [], []
    stop = {n: g.date.max() for n, g in paid.items() if (by[n].index[-1] - g.date.max()).days > 130}
    for n in sorted((set(by) - set(paid)) | set(stop)):
        idx = by[n].index
        if n in stop:
            idx = idx[idx > stop[n] + pd.Timedelta(days=30)]
        if len(idx) < 126:
            w.append({"n": n, "kind": t.kind[n], "new": t.new[n], "ok": False, "stop": n in stop, "years": len(idx) / 252})
            continue
        x = ex[n].reindex(idx)
        pos, size, tv, lead = r04.pattern(-x)
        ok = tv >= T and lead >= LEAD and .008 < size / FALL < .035
        w.append({"n": n, "kind": t.kind[n], "new": t.new[n], "ok": ok, "stop": n in stop, "years": len(x) / 252})
        if ok:
            v = size / FALL * float(by[n].closeunadj.reindex(idx).median())
            made += [{"ticker": n, "date": idx[p], "value": v} for p in pos]
    w = pd.DataFrame(w)
    print("\npapers without any payment on file, and papers whose payments stop more than 130 days before their end (stop): mended of all\n" + w.groupby(["stop", "new", "kind"]).ok.agg(["sum", "size"]).to_string())
    print("years of life, mended", round(w[w.ok].years.median(), 1), "| not", round(w[~w.ok].years.median(), 1))

    # first payment: accrued since the issue
    one = []
    for n, g in paid.items():
        if not t.new[n]:
            continue
        g = g[g.date >= t["first"][n]]
        gap = g.date.diff().dt.days.median()
        if len(g) < 4 or not 80 < gap < 100:
            continue
        one.append(((g.date.iloc[0] - t["first"][n]).days, g.value.iloc[0] / g.value.iloc[1:].median()))
    o = pd.DataFrame(one, columns=["days", "share"])
    o = o[o.share.between(.05, 2.5)]
    for off in (0, 10, 15, 20, 25, 30):
        e = o.share - (o.days + off) / 91.3
        print(f"first payment as (days since first price + {off:>2}) / 91.3 of a usual one: middle error {e.median():+.2f}, half of the papers within {e.sub(e.median()).abs().median():.2f} of a payment")
    e = (o.share - (o.days + 20) / 91.3).abs()
    print(f"papers: {len(o)}; the first payment fits an issue some days before the first price within 0.1 of a payment (nine days): {(e < .1).mean():.0%}, within 0.2: {(e < .2).mean():.0%}")

    new = t[t.new]
    fine = set(pd.read_parquet(out / "payments.parquet").query("first_ok").index)
    rep = set(w.n[w.ok])
    print("\nNEW papers of 25 dollars:", len(new), "| first payment on file by day 130:", len(fine), "| repaired:", len(rep & set(new.index)), "| together by kind and year")
    use = new.assign(use=new.index.isin(fine | rep))
    print(pd.concat({"usable": use[use.use].groupby([use["first"].dt.year, "kind"]).size().unstack(), "all": use.groupby([use["first"].dt.year, "kind"]).size().unstack()}, axis=1).fillna(0).astype(int).to_string())
    x = use[use.end.notna()]
    print("usable among those that ended before 2022:", f"{x.use.mean():.0%};", "others:", f"{use[use.end.isna()].use.mean():.0%}")
    # older papers: usable on a day means a payment, on file or mended, in the 130 calendar days before it
    pay = pd.concat([everything[["ticker", "date", "value"]].assign(how="file"), pd.DataFrame(made).assign(how="mended")], ignore_index=True).sort_values("date")
    pay.to_parquet(out / "payments_mended.parquet")
    grid = pd.date_range("2015-01-31", "2021-12-31", freq="ME")
    rows = []
    for how, q in {"on file": pay[pay.how == "file"], "with mended ones": pay}.items():
        ds = {n: g.date.to_numpy() for n, g in q.groupby("ticker")}
        for n in by:
            st, en = by[n].index[0], by[n].index[-1]
            for m in grid:
                if en < m or (t.new[n] and (m - st).days < 365) or (not t.new[n] and m < st):
                    continue
                v = ds.get(n)
                k = np.searchsorted(v, m.to_datetime64(), side="right") if v is not None else 0
                rows.append((how, n, t.kind[n], m, k > 0 and (m - pd.Timestamp(v[k - 1])).days <= 130))
    u = pd.DataFrame(rows, columns=["how", "n", "kind", "m", "ok"])
    u["years"] = np.where(u.m < "2019-02-01", "S&P years", "from February 2019")
    u["kind"] = u.kind.replace("cefpfd", "pfd")
    print("\nOLDER papers (before 2015, or listed more than a year ago) at month ends: % with a payment in the 130 days before; usable papers a month end, middle and fewest")
    g = u.groupby(["years", "kind", "how"])
    c = u[u.ok].groupby(["years", "kind", "how", "m"]).size().groupby(["years", "kind", "how"])
    print(pd.DataFrame({"%": (100 * g.ok.mean()).round(), "middle": c.median(), "fewest": c.min()}).to_string())
    pd.DataFrame(made).to_parquet(out / "found_payments.parquet")
    w.to_parquet(out / "repair.parquet")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
