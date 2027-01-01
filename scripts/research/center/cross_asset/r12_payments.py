# ruff: noqa: E501
"""Round cross_asset-r12, breaking question (c): are the coupons and first payments of new papers in the file? Dates and
sizes of payments only, no price.

    python r12_payments.py <scratch folder>
"""
from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd


def main(out: Path) -> None:
    t = pd.read_parquet(out / "papers.parquet")
    t = t[t.par25].set_index("ticker")
    a = pd.read_parquet(out / "actions.parquet")
    v = a[(a.action == "dividend") & (a.value > 0)].sort_values(["ticker", "date"])
    n = t[t.new].copy()
    end21 = pd.Timestamp("2021-12-31")
    n["till"] = n.end.fillna(end21)
    n["life"] = (n.till - n["first"]).dt.days
    f = v.merge(n[["first"]], left_on="ticker", right_index=True)
    f = f[f.date >= f["first"]]
    g = f.groupby("ticker")
    n["wait"] = (g.date.first() - n["first"]).dt.days
    n["count"] = g.size().reindex(n.index).fillna(0)
    n["ended"] = n.end.notna()
    for days in (100, 130, 200):
        x = n[n.life >= days]
        ok = x.wait <= days
        print(f"alive {days} calendar days or longer: {len(x)}; first payment on file by then {ok.mean():.1%} (preferred {ok[x.kind == 'pfd'].mean():.0%}, small bonds {ok[x.kind == 'etd'].mean():.0%}, funds' preferred {ok[x.kind == 'cefpfd'].mean():.0%})")
    x = n[n.life >= 130].assign(ok=lambda q: q.wait <= 130)
    print("\nnot by day 130, % by year of the first price and by whether the paper ended before 2022")
    print((100 * (1 - x.groupby([x["first"].dt.year, "ended"]).ok.mean().unstack())).round().to_string())
    print("papers", x.groupby([x["first"].dt.year, "ended"]).size().unstack().to_string())
    none = x[x["count"] == 0]
    late = x[(x["count"] > 0) & ~x.ok]
    print("\nof those not by day 130:", int((~x.ok).sum()), "| no payment at all before 2022:", len(none), "| first one later:", len(late), "| days to it, quarters:", late.wait.quantile([.25, .5, .75]).round().tolist())

    # later quarters and doubles
    w = f.sort_values(["ticker", "date"]).copy()
    w["gap"] = w.groupby("ticker").date.diff().dt.days
    c = w.groupby("ticker").gap.agg(["median", "size"])
    q = c.index[(c["median"].between(80, 100)) & (c["size"] >= 4)]
    u = w[w.ticker.isin(q) & w.gap.notna()]
    print(f"\nquarterly payers with four payments or more: {len(q)}; gaps between payments: about a quarter {u.gap.between(75, 110).mean():.1%}, under 20 days (doubles) {(u.gap < 20).mean():.2%}, twice a quarter or more (holes) {(u.gap > 150).mean():.2%}")
    mo = c.index[c["median"].between(25, 35)]
    print("monthly payers:", len(mo), "| half-yearly:", int(c["median"].between(170, 195).sum()))
    dup = a[(a.action == "dividend")].duplicated(["ticker", "date"]).sum()
    print("two rows on one day:", int(dup))

    # older papers, the comparison
    o = t[~t.new & ((t.end.isna()) | (t.end > "2015-06-30"))]
    has = v[v.date >= "2015-01-01"].groupby("ticker").size().reindex(o.index).fillna(0)
    print(f"\nolder papers alive in the middle of 2015: {len(o)}; without any payment on file from 2015 on: {(has == 0).mean():.0%} (ended before 2022: {(has == 0)[o.end.notna()].mean():.0%}, others {(has == 0)[o.end.isna()].mean():.0%})")
    n["first_ok"] = (n.wait <= 130)
    n[["kind", "first", "end", "wait", "first_ok"]].to_parquet(out / "payments.parquet")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
