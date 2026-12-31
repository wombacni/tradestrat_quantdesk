# ruff: noqa: E501, B023, B905
"""cross_asset-r08: pay day of dividends. Volume, scrambled scatter, chances, account. No signed mean is printed or kept."""
import glob

import numpy as np
import pandas as pd
from scipy.stats import norm

STORE = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
rng = np.random.default_rng(20261231)
li = pd.read_parquet(STORE + "sharadar/panel/lines.parquet")
tk = pd.read_parquet(STORE + "sharadar/clean/tickers.parquet")
p = pd.concat([pd.read_parquet(f"{STORE}sharadar/panel/days/{y}.parquet", columns=["date", "sec", "ret", "price", "usd", "primary"]) for y in (2019, 2020, 2021)])
p["date"] = pd.to_datetime(p.date)
p = p[p.sec.isin(li[li.common & ~li.blank_cheque & ~li.unit].sec)].sort_values(["sec", "date"])
g = p.groupby("sec")
p["adv"] = g.usd.transform(lambda x: x.rolling(20, min_periods=15).mean().shift(2))
p["pp"] = g.price.shift(1)
p["vol"] = p.usd / p.price
p["base"] = g.vol.transform(lambda x: x.rolling(15, min_periods=12).mean().shift(6))
K = range(-3, 5)
for k in K:
    p[f"v{k}"] = g.vol.shift(-k) / p.base
ca = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(STORE + "alpaca_daily/actions/*.parquet"))])
ca = ca[(ca["type"] == "cash_dividends") & ca.payable_date.notna()]
ca = pd.DataFrame({"symbol": ca.symbol, "pay": pd.to_datetime(ca.payable_date), "ex": pd.to_datetime(ca.ex_date), "rate": pd.to_numeric(ca.rate)})
ca = ca[ca.ex < ca.pay].drop_duplicates(["symbol", "pay"])
ca["sec"] = ca.symbol.map(tk[tk.table == "stocks"].drop_duplicates("ticker").set_index("ticker").permaticker)
q = p[(p.adv >= 5e6) & (p.pp >= 5)]
m = ca.dropna(subset=["sec"]).astype({"sec": "int64"}).merge(q, left_on=["sec", "pay"], right_on=["sec", "date"])
m["yld"] = m.rate / m.pp
m = m[(m.date >= "2019-10-01") & (m.date <= "2021-12-31") & (m.yld < 0.2)]
m["q"] = m.date.dt.to_period("Q")
m["high"] = m.groupby("q").yld.transform(lambda x: x >= x.quantile(0.8))
ses = pd.DatetimeIndex(np.sort(p.date.unique()))
pays = {s: ses.searchsorted(x.pay.to_numpy()) for s, x in ca.dropna(subset=["sec"]).groupby("sec")}
q = q[q.date >= "2019-10-01"].assign(q=lambda x: x.date.dt.to_period("Q"), i=lambda x: ses.searchsorted(x.date))


def peers(sel):
    k = m[sel][["sec", "q"]].drop_duplicates()
    z = q.merge(k, on=["sec", "q"])
    far = np.array([np.min(np.abs(pays[s] - i)) > 3 for s, i in zip(z.sec, z.i, strict=True)])
    return z[far].groupby("date").agg(n=("sec", "size"), pr=("ret", "mean"), **{f"p{j}": (f"v{j}", "median") for j in K})


out = {}
for name, sel in (("top fifth", m.high), ("other four fifths", ~m.high)):
    w = m[sel].merge(peers(sel), left_on="date", right_index=True)
    w = w[w.n >= 10]
    print(f"\n== {name}: {len(w)} cases, days {w.date.nunique()}, by year {w.groupby(w.date.dt.year).size().to_dict()}, yield {w.yld.median():.4f}, adv {w.adv.median() / 1e6:.0f}m")
    for lab, u in (("all", w), ("to 50m a day", w[w.adv < 5e7]), ("above", w[w.adv >= 5e7]), ("from 2020-07", w[w.date >= "2020-07-01"])):
        print(f"  volume over peers, median, days -3 to 4, {lab} ({len(u)}):", [round((u[f"v{j}"] / u[f"p{j}"]).median(), 3) for j in K])
    w["x"] = (w.ret - w.pr).clip(-0.9, 0.9)
    place = 2000 / w.adv * 100
    w["cost"] = np.maximum(7, 1 + 50 * np.sqrt(place))
    print(f"  cost for USD 2,000: median {w.cost.median():.1f}, mean {w.cost.mean():.1f} bp")
    for lab, u in (("all", w), ("from 2020-07", w[w.date >= "2020-07-01"])):
        sg = pd.Series(rng.choice([-1, 1], u.date.nunique()), index=np.sort(u.date.unique()))
        r = u.x * u.date.map(sg)
        se = np.sqrt((r.groupby(u.date).sum() ** 2).sum()) / len(r) * 1e4
        dm = r.groupby(u.date).mean()
        sd = dm.std() / np.sqrt(len(dm)) * 1e4
        print(f"  scatter against peers, {lab}: n {len(u)}, sd {r.std():.4f}, error cases equal {se:.1f}, days equal {sd:.1f} bp")
        for size in (58, 29, 31, 15.5):
            net = size - u.cost.mean()
            print(f"     size {size} before cost, {net:.0f} after: seen before cost in {100 * norm.cdf(size / se - 1.645):.0f}, after cost in {100 * norm.cdf(net / se - 1.645):.0f} (days equal {100 * norm.cdf(net / sd - 1.645):.0f}) of 100")
    out[name] = w

w = out["top fifth"]
for n in (5, 10):
    u = w.sort_values(["date", "yld"], ascending=[True, False]).groupby("date").head(n)
    full = u.ret - u.ret.mean()
    d = u.date
    per = len(u) / ((pd.Timestamp("2021-12-31") - pd.Timestamp("2019-10-01")).days / 365)
    print(f"\naccount, {n} places: {len(u)} cases, {per:.0f} a year, {d.nunique() / 2.25:.0f} days a year, mean cost {u.cost.mean():.1f}")
    day = (full / n).groupby(d).sum().to_numpy()
    cnt = (d.groupby(d).size() / n).to_numpy()
    for net in (0.0050, 0.0021, 0.0):
        dd = []
        for _ in range(2000):
            a = np.cumsum(day * rng.choice([-1, 1], len(day)) + cnt * net)
            dd.append((np.maximum.accumulate(np.r_[0, a]) - np.r_[0, a]).max())
        print(f"   net {net * 1e4:.0f} bp a case: {per / n * net * 100:.1f}% a year; largest loss middle {np.median(dd) * 100:.0f}%, one in ten {np.quantile(dd, 0.9) * 100:.0f}% (market kept in, signs scrambled)")
