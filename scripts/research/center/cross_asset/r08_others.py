# ruff: noqa: E501, B023, B905
"""cross_asset-r08: pay days, listings, reverse splits, closed funds, hourly switches of perpetuals. Counts and one scrambled scatter."""
import glob
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
SCR = sys.argv[1]
rng = np.random.default_rng(20261231)
li = pd.read_parquet(STORE + "sharadar/panel/lines.parquet")
ac = pd.read_parquet(STORE + "sharadar/clean/actions.parquet")
ac["date"] = pd.to_datetime(ac.date)
tk = pd.read_parquet(STORE + "sharadar/clean/tickers.parquet")

p = pd.concat([pd.read_parquet(f"{STORE}sharadar/panel/days/{y}.parquet", columns=["date", "sec", "ret", "price", "usd", "primary"]) for y in range(1999, 2022)])
ok = li[li.common & ~li.blank_cheque & ~li.unit]
p["date"] = pd.to_datetime(p.date)
p = p[p.sec.isin(ok.sec)].sort_values(["sec", "date"])
g = p.groupby("sec")
p["adv"] = g.usd.transform(lambda x: x.rolling(20, min_periods=15).mean().shift(2))
p["pp"] = g.price.shift(1)
p["n"] = g.cumcount()
q = p[(p.adv >= 5e6) & (p.pp >= 5)].copy()
q["x"] = q.ret - q.groupby("date").ret.transform("mean")

# pay days
ca = pd.concat([pd.read_parquet(f) for f in sorted(glob.glob(STORE + "alpaca_daily/actions/*.parquet"))])
ca = ca[(ca["type"] == "cash_dividends") & ca.payable_date.notna()].copy()
for c in ("payable_date", "ex_date"):
    ca[c] = pd.to_datetime(ca[c])
ca = ca[ca.ex_date < ca.payable_date].drop_duplicates(["symbol", "payable_date"])
print("pay days in the feed by year:", ca.groupby(ca.payable_date.dt.year).size().to_dict())
s = tk[tk.table == "stocks"][["ticker", "permaticker"]].drop_duplicates("ticker").set_index("ticker").permaticker
ca["sec"] = ca.symbol.map(s)
m = ca.dropna(subset=["sec"]).astype({"sec": "int64"}).merge(q, left_on=["sec", "payable_date"], right_on=["sec", "date"])
m["yld"] = pd.to_numeric(m.rate) / m.pp
m = m[(m.date >= "2019-10-01") & (m.yld < 0.2)]
m["high"] = m.groupby(m.date.dt.to_period("Q")).yld.transform(lambda x: x >= x.quantile(0.8))
for name, w in (("all", m), ("top fifth by yield", m[m.high])):
    sg = pd.Series(rng.choice([-1, 1], w.date.nunique()), index=np.sort(w.date.unique()))
    r = w.x.clip(-0.9, 0.9) * w.date.map(sg)
    se = np.sqrt((r.groupby(w.date).sum() ** 2).sum()) / len(r)
    late = w[w.date >= "2020-07-01"]
    print(f"pay day, {name}: {w.groupby(w.date.dt.year).size().to_dict()}, days {w.date.nunique()}, median yield {w.yld.median():.4f}, adv {w.adv.median() / 1e6:.0f}m, sd {r.std():.4f}, error {se * 1e4:.1f} bp; from 2020-07 n {len(late)}, sd {late.x.sub(late.x.mean()).std():.4f}")

# listings
bad = ac[ac.action.isin(["spunofffrom", "exchangefrom", "exchangeto", "tickerchangefrom", "spacmerger"])][["ticker", "date"]]
w = q[q.n == 20].merge(li[["sec", "symbol", "first"]], on="sec")
w = w[w["first"] >= "1999-01-01"]
b = {t: x.date.to_numpy() for t, x in bad.groupby("ticker")}
w["odd"] = [any(abs((pd.Timestamp(d) - f).days) <= 7 for d in b.get(t, [])) for t, f in zip(w.symbol, w["first"], strict=True)]
print("listings that pass after 20 sessions:", w[~w.odd].groupby(w["first"].dt.year).size().to_dict())

# reverse splits, funds that end
sp = ac[(ac.action == "split") & (pd.to_numeric(ac.value) < 1)]
print("reverse splits by year:", sp[sp.date >= "2010"].groupby(sp.date.dt.year).size().to_dict())
f = tk[(tk.table == "funds") & tk.category.isin(["ETF", "ETN"]) & (tk.isdelisted == "Y")]
print("funds that ended by year:", pd.to_datetime(f.lastpricedate).dt.year.value_counts().sort_index().loc[2010:].to_dict())

# hourly switches
RAW = Path(STORE + "crypto_archive/raw/data/futures/um/monthly/fundingRate")
parts = []
for d in sorted(RAW.iterdir()):
    if "SETTLED" in d.name:
        continue
    for z in sorted(d.glob("*.zip")):
        with zipfile.ZipFile(z) as h:
            t = pd.read_csv(h.open(h.namelist()[0]))
        t.columns = ["ms", "hours", "rate"]
        parts.append(t.assign(symbol=d.name))
t = pd.concat(parts)
t["at"] = pd.to_datetime(t.ms, unit="ms").dt.round("1h")
t = t.sort_values(["symbol", "at"]).drop_duplicates(["symbol", "at"])
gs = t.groupby("symbol")
t["gap"] = gs["at"].diff().dt.total_seconds() / 3600
t["gp"] = gs.gap.shift(1)
t["rp"] = gs.rate.shift(1)
for name, k in (("to one hour", (t.gap == 1) & t.gp.isin([4, 8])), ("eight to four hours", (t.gap == 4) & (t.gp == 8)), ("back to four or eight", t.gap.isin([4, 8]) & (t.gp == 1))):
    c = t[k]
    y = c.groupby(c["at"].dt.year)
    print(f"switch {name}:", pd.DataFrame({"n": y.size(), "contracts": y.symbol.nunique(), "days": y["at"].apply(lambda x: x.dt.date.nunique()), "last rate below 0": y.rp.apply(lambda x: (x < 0).mean()), "median size of last rate %": y.rp.apply(lambda x: x.abs().median() * 100)}).round(3).to_string(), sep="\n")
