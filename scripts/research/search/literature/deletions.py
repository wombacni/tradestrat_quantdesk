# ruff: noqa: E501, I001
"""LT42, index deletions held for years. Docstring written BEFORE any figure was seen (26 Dec 2026). Development only (the
events area's loader, cut at 2021-12-31; dead names from 2016). Events: left the S&P 500, or left the S&P 400 without moving up
to the 500, effective 2016-02 on, still trading the next day, price 3 USD and 5 million USD a day. Bought at the close one
session after the effective day, held to the end of 2021; equal weight, at least 20 slots, rest in bills; 5 bp (large) or
15 bp a side. Variants (the scout's): A against a small value fund (IWN), B against the equal weight of
tradable stocks of the same size band. No variant C."""

import sys

import common  # first: it puts the portfolio area on the path
import lib
import pandas as pd

sys.path.insert(0, str(lib.REPO / "scripts/research/search/events"))
import evlib as e  # noqa: E402

c = e.panel().close
T = len(c)
m = pd.read_csv(e.STORE / "meta/sp500_membership.csv")
m = m[(m["end"] >= "2016-02-01") & (m["end"] <= "2021-12-31")]
A = pd.DataFrame({"label": m.ticker, "date": pd.to_datetime(m.end), "from": "500"})
z = pd.read_parquet(e.STORE / "ext/index_changes_zenodo/clean/changes.parquet")
z = z[(z.date >= "2016-02-01") & (z.date <= e.CUT)]
z = z.assign(date=pd.to_datetime(z.date))
up = z[z.file.str.contains("S&P 500 Comp")].dropna(subset=["added"])
rows = [(r.removed, r.date, "400") for r in z[z.file.str.contains("MidCap 400")].dropna(subset=["removed"]).itertuples()
        if up[(up.added == r.removed) & ((up.date - r.date).abs().dt.days <= 10)].empty]
ev = pd.concat([A, pd.DataFrame(rows, columns=["label", "date", "from"])])
ev["sig"] = e.sig_index(ev.date)
ev["end"] = T - 1
tr, d = e.book(ev, 0, min_names=20)
src = ev.drop_duplicates(["label", "sig"]).set_index(["label", "sig"])["from"]
tr["from"] = [src.get((r.label, r.sig)) for r in tr.itertuples()]
print("raw removals", ev.groupby("from").size().to_dict(), "| usable events", len(tr), tr.groupby("from").size().to_dict(),
      "| by year", tr.groupby(c.index[tr.sig].year).size().to_dict())
tb = e.tbill().reindex(d.index)
rows, log = [], []
bench = {"A small value IWN": lib.fund("IWN"), "B size-matched equal weight": d.bm}
for name, b in bench.items():
    b = b.reindex(d.index).fillna(0)
    for lab, a, z_ in (("2016-2021", "2016", "2021"), ("2016-2018", "2016", "2018"), ("2019-2021", "2019", "2021")):
        x = d.loc[a:z_]
        y = b.loc[a:z_]
        rel = x.net - y
        al, ta, be = e.ols_alpha((x.net - x.tb).to_numpy(), (y - x.tb).to_numpy()[:, None])
        by = rel.groupby(rel.index.year).sum() * 100
        rows.append({"variant": name, "period": lab, "cagr": lib.cagr(x.net), "bench_cagr": lib.cagr(y), "mdd": lib.max_dd(x.net), "bench_mdd": lib.max_dd(y), "vol": x.net.std() * 252**.5,
                     "rel_pct": rel.mean() * 25200, "rel_t": e.tstat(rel), "rel_2x": (x.net2 - y).mean() * 25200, "alpha_pct": al * 100, "alpha_t": ta, "beta": float(be[0]),
                     "best_year": f"{by.idxmax()} {by.max():.0f} of {by.sum():.0f}"})
d_ = pd.DataFrame(rows)
d_.to_csv(common.HERE / "lt42.csv", index=False, float_format="%.4f")
print("mean names held", round(d.n.mean()))
print(d_.round(3).to_string(index=False))
common.log([("LT42", r["variant"], "deletions book", r["period"], f"rel {r['rel_pct']:.1f}%/y (t {r['rel_t']:.2f}), alpha {r['alpha_pct']:.1f} (t {r['alpha_t']:.2f}), events {len(tr)}") for r in rows])
