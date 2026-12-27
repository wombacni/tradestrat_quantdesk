# ruff: noqa: E501
"""SL7, DE08: small less large in January, 14 European countries whose series the area de_stocks did not open."""

import pandas as pd
from sl import CUT, EXT, log, tstat

C = "aut bel dnk fin fra grc irl ita nld nor prt esp swe che".split()
d = pd.read_parquet(
    EXT / "jkp/clean/all_countries_all_factors_monthly_vw_cap.parquet",
    columns=["location", "date", "ret", "n_stocks_min"],
    filters=[("name", "==", "market_equity"), ("location", "in", C), ("date", "<=", CUT)],
)
d = d[d["n_stocks_min"] >= 5]
w = d.pivot(index="date", columns="location", values="ret").sort_index()
mix = w.mean(axis=1)


def extra(x, month):
    """Yearly: that month's return less the mean of the year's other months."""
    y = x.index.year
    m = x.index.month == month
    return (x[m].groupby(y[m]).mean() - x[~m].groupby(y[~m]).mean()).dropna() * 1e4


for a, b in (("1987", "2004"), ("2005", "2021"), ("1987", "2021")):
    x = mix.loc[a:b]
    e = extra(x, 1)
    pos = [extra(w[c].dropna().loc[a:b], 1).mean() for c in w]
    others = {m: (round(extra(x, m).mean()), round(tstat(extra(x, m)), 1)) for m in range(2, 13)}
    jan = x[x.index.month == 1] * 1e4
    log(
        "DE08",
        "SL7 small less large, January, equal mix of 14 countries",
        f"{a} to {b}",
        f"January {jan.mean():.0f} bp, extra over other months {e.mean():.0f} (t {tstat(e):.1f}, n {len(e)}, up {(e > 0).mean():.0%}); "
        f"countries above zero {sum(p > 0 for p in pos)} of {len(pos)}; other months (extra, t) {others}",
    )
h = extra(mix.loc["2005":"2021"], 1)
print("2005-2021 halves", h[:8].mean().round(), h[8:].mean().round())
last = extra(mix.loc["2015":"2021"], 1)  # added after the fund check had shown nothing from 2015 on
log("DE08", "SL7 the same, last seven years", "2015 to 2021", f"extra {last.mean():.0f} bp (t {tstat(last):.1f}); by year from 2005 {extra(mix.loc['2005':'2021'], 1).round(0).astype(int).to_dict()}")
