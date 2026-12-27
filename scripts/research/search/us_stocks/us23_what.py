# ruff: noqa: E501
"""What US23 c holds: sectors, size, risk, valuation, spreads, order sizes; and what luck of dates, neighbouring
settings and fewer names does to it (the spread is the luck in the headline, not a search)."""

import sys
import warnings

import numpy as np
import pandas as pd
from us23_compare_lib import his, scores
from us23_scrutiny import month, ols
from v2_core import NOT, OUT, Panel, cost

warnings.filterwarnings("ignore")
sys.path[:0] = ["scripts/nl/data", "."]
import loaders_factors as lf  # noqa: E402

P = {t: Panel(t) for t in "SR"}


def chars(x):
    cap = x["shares"] * x["price"]
    return pd.DataFrame(
        {
            "cap_m": cap / 1e6,
            "adv_m": x["adv"] / 1e6,
            "vol": x["vol"] * 252**0.5,
            "price": x["price"],
            "earn_yield": x["net_income"] / cap,
            "cash_yield": x["cash"] * x["total_assets"] / cap,
            "book_mkt": x["total_equity"] / cap,
            "sales_yield": x["revenue"] / cap,
            "cash": x["cash"],
            "growth": x["revenue"] / x["revenue_ago"] - 1,
            "mom": x["mom"],
            "r1y": x["r1y"],
            "asset_growth": x["total_assets"] / x["total_assets_ago"] - 1,
        }
    )


print(
    "=== characteristics, median name, average over months; book / non-financial universe / calm half"
)
for tag, p in P.items():
    b = his(p)
    rows, sec, dear, bps, small, prices = [], [], [], [], [], []
    for t, h in b.items():
        x = scores(p, t)
        x = x[~x["sector"].isin(NOT) & x["q"].notna()]
        c = chars(x)
        hh = [j for j in h if j in c.index]
        rows.append(pd.concat([c.loc[hh].median(), c.median(), c[x["v"] <= 0.5].median()], axis=1))
        sec.append(
            pd.concat(
                [
                    x.loc[hh, "sector"].value_counts(normalize=True),
                    x["sector"].value_counts(normalize=True),
                ],
                axis=1,
            ).fillna(0)
        )
        r = c.rank(pct=True).loc[hh].median()
        r.name = p.days[t]
        dear.append(r)
        bps.append(np.mean(cost(x.loc[hh, "adv"])) * 1e4)
        small.append(np.percentile(x.loc[hh, "adv"], 10) / 1e6)
        prices.append(np.percentile(x.loc[hh, "price"], [50, 90, 100]))
    m = pd.concat(rows, keys=range(len(rows))).groupby(level=1).mean()
    m.columns = ["book", "universe", "calm"]
    print(tag)
    print(m.round(3).T.to_string())
    s = pd.concat(sec, keys=range(len(sec))).groupby(level=1).sum() / len(sec)
    s.columns = ["book", "universe"]
    print((s * 100).round(1).T.to_string())
    d = pd.DataFrame(dear)
    print("rank of the median holding in the universe by year (0.5 = average)")
    print(
        d.groupby(d.index.year)[
            ["cash_yield", "earn_yield", "book_mkt", "sales_yield", "cap_m", "vol", "mom"]
        ]
        .mean()
        .round(2)
        .to_string()
    )
    print(
        "average cost charged, bp a side",
        round(np.mean(bps), 1),
        "; thinnest tenth, dollar volume",
        round(np.mean(small), 1),
        "million; share price median, 90%, highest",
        np.round(np.mean(prices, axis=0)),
    )
    ind = pd.concat(
        [
            scores(p, t)
            .loc[[j for j in h if j in scores(p, t).index], "industry"]
            .value_counts(normalize=True)
            for t, h in list(b.items())[::6]
        ]
    ).groupby(level=0).sum() / len(list(b)[::6])
    print("largest industries", (ind.sort_values(ascending=False).head(8) * 100).round(1).to_dict())

print("\n=== published factors, monthly")
ff = lf.french_us_factors("daily", "all").loc[:"2021-12-31"]
aq = pd.concat([lf.aqr_factor(k, "daily") for k in ("bab", "qmj")], axis=1).loc[:"2021-12-31"]
z = pd.read_parquet(OUT / "scrutiny.parquet")
fm = month(pd.concat([ff, aq], axis=1).loc["2017-01-05":"2021-12-31"].fillna(0))
for tag in ("S", "R", "S+R"):
    x = z[tag]
    m = month(x)
    for k in ("book", "neutral", "ewnf"):
        for lab, cs in (
            ("FF5+mom", ["mkt_rf", "smb", "hml", "rmw", "cma", "mom"]),
            ("mkt,smb,hml,mom,bab,qmj", ["mkt_rf", "smb", "hml", "mom", "bab", "qmj"]),
        ):
            a, to, tn, lo, hi, be = ols(m[k] - m["rf"], fm[cs])
            print(
                f"  {tag} {k:8s} {lab}: alpha {a:+.1%} [{lo:+.1%}, {hi:+.1%}] t {to:.1f} loadings {dict(zip(cs, np.round(be, 2), strict=True))}"
            )
