# ruff: noqa: E501, B023, B905
"""cross_asset-r08: does the extra volume of a tax sale come back at the same company? Volume only."""
import sys

import numpy as np
import pandas as pd

SCR = sys.argv[1]
ex = pd.read_parquet(SCR + "/cases_expected.parquet")
re = pd.read_parquet(SCR + "/cases_sale.parquet")
for d in (ex, re):
    d["extra"] = 2 * d["v0"] / (d["v-1"] + d["v2"])
rows = []
r = {c: g.set_index("date").extra for c, g in re.groupby("cik")}
for c, d, h, e, sd, adv in zip(ex.cik, ex.date, ex.hit, ex.extra, ex.x1, ex.adv, strict=True):
    past = []
    for mo in (3, 12):
        t = d - pd.DateOffset(months=mo)
        s = r.get(c)
        if s is not None:
            near = s[(s.index >= t - pd.Timedelta(days=4)) & (s.index <= t + pd.Timedelta(days=4))]
            past += list(near.dropna())
    rows.append((c, d, h, e, np.mean(past) if past else np.nan, abs(sd), adv))
z = pd.DataFrame(rows, columns=["cik", "date", "hit", "extra", "past", "absx", "adv"]).dropna(subset=["past", "extra"])
z = z[z.date >= "2016-01-01"]
z["fifth"] = pd.qcut(z.past, 5, labels=False) + 1
g = z.groupby("fifth")
print("expected days 2016 to 2021 with a measured earlier sale:", len(z), "a year", round(len(z) / 6))
print(pd.DataFrame({"n": g.size(), "past": g.past.median(), "extra": g.extra.median(), "extra above 1.5": g.extra.apply(lambda x: (x > 1.5).mean()), "hit": g.hit.mean(), "adv_mn": g.adv.median() / 1e6, "companies": g.cik.nunique()}).round(3).to_string())
t = z[z.past > 1.3]
print("earlier extra above 1.3:", len(t), "cases, by year", t.groupby(t.date.dt.year).size().to_dict(), "extra now", round(t.extra.median(), 3), "| with hit", round(t[t.hit].extra.median(), 3), int(t.hit.sum()))
