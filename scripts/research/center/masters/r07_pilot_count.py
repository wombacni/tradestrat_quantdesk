# ruff: noqa: E501
"""masters-r07: could the US trial with coarser price steps (October 2016 to September 2018, companies drawn by lot) test the reason?

Counts and errors only. A company's gain and the gap between the groups are never printed: the mean of the whole span is taken
out of every daily gap before its swing is measured. Prices are read by program, no row is shown.
"""
import os

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

R = os.environ["QUANTDESK_STORE"] + "/ext/sharadar/clean/"
names = pq.read_schema(R + "stocks.parquet").names
print("columns:", names)
key = "permaticker" if "permaticker" in names else "ticker"
d = pd.read_parquet(R + "stocks.parquet", columns=[key, "date", "close", "closeadj", "closeunadj", "volume"], filters=[("date", ">=", pd.Timestamp("2014-10-01")), ("date", "<=", pd.Timestamp("2018-12-31"))])
d["date"] = pd.to_datetime(d.date)
d["usd"] = d.close * d.volume
d["nickel"] = ((d.closeunadj * 100).round() % 5 == 0) & ((d.closeunadj * 100 - (d.closeunadj * 100).round()).abs() < 1e-6)
w0, w1 = ("2015-09-01", "2016-08-31"), ("2016-12-01", "2018-09-27")
a = d[d.date.between(*w0)].groupby(key).agg(n=("close", "size"), nick=("nickel", "mean"), px=("closeunadj", "median"), usd=("usd", "median"), sh=("volume", "median"))
b = d[d.date.between(*w1)].groupby(key).agg(n1=("close", "size"), nick1=("nickel", "mean"))
t = a.join(b, how="inner")
t = t[(t.n > 200) & (t.n1 > 100)]
print("companies with prices before and in the trial:", len(t))
print("share of closes on five cents in the trial, spread:", np.histogram(t.nick1, bins=[0, .1, .15, .2, .25, .3, .4, .6, .8, .9, .95, .98, 1.01]))
pilot = t.index[(t.nick1 > 0.95) & (t.nick < 0.6)]
elig = t[(t.px >= 2) & (t.sh * 1 < 1e6) & (t.usd < 5e7)]
ctrl = elig.index[elig.nick1 < 0.4]
print("read as coarse step:", len(pilot), "| comparable with one cent:", len(ctrl), "| dollars a day, middle:", round(t.usd[pilot].median() / 1e6, 1), round(t.usd[ctrl].median() / 1e6, 1), "million; price", round(t.px[pilot].median(), 1), round(t.px[ctrl].median(), 1))
for lo in (0, 1e6, 5e6):
    P, C = [m for m in pilot if t.usd[m] > lo], [m for m in ctrl if t.usd[m] > lo]
    q = d[d[key].isin(set(P) | set(C))].pivot_table(index="date", columns=key, values="closeadj")
    r = np.log(q).diff().clip(-0.25, 0.25)
    r = r.sub(r.mean(axis=1), axis=0)
    c = r.fillna(0).cumsum()
    sg = r.abs().ewm(com=80, min_periods=60).mean() * 1.25
    g = 0
    for tau in (5, 10, 20, 50):
        s = c.ewm(com=tau).mean() - c.ewm(com=4 * tau).mean()
        g = g + (s / s.ewm(com=16 * tau).std()).clip(-2, 2).shift(2) / sg.shift(2) * r / 4
    g = g[w1[0]:w1[1]]
    x = g[P].mean(axis=1) - g[C].mean(axis=1)
    x = x - x.mean()
    err = x.std() * 252**0.5 / (len(x) / 252) ** 0.5
    step = np.log((0.05 / t.px[P]) / (0.01 / t.px[P])).median()
    tk = lambda ix, ti, sg=sg: float((ti / t.px[ix] / sg[ix][w1[0]:w1[1]].mean()).median())  # noqa: E731
    print(f"above {lo / 1e6:.0f} million a day: {len(P)} and {len(C)}; error of the gap {err:.2f} a year in a company's own swings; step over a day's swing {tk(P, .05):.3f} and {tk(C, .01):.3f} (futures: large 0.023, small 0.008); log ratio {step:.2f}")
