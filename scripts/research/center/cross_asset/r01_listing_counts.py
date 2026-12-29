# ruff: noqa: E501, B007
# counts only: when a coin first trades at Upbit/Coinbase/Kraken against the first bar of its Binance perpetual. No returns.
import glob
import os
import re

import pandas as pd

S = "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext/"
R = S + "crypto_archive/raw/data/futures/um"
perp = {}
for root, _, fs in os.walk(R):
    for f in fs:
        m = re.match(r"([A-Z0-9]+)USDT-1d-(\d{4}-\d{2})", f)
        if m:
            perp.setdefault(m[1], []).append(m[2])
print("perps with 1d files", len(perp))
if not perp:
    for root, d, fs in os.walk(R):
        print(root, d[:4], fs[:3])
        if root.count("/") > R.count("/") + 4:
            break
first = {re.sub(r"^1000+", "", k): min(v) for k, v in perp.items()}
for d in ["upbit_daily_full", "coinbase_daily_full", "kraken_daily"]:
    rows = []
    for p in glob.glob(S + d + "/*.parquet"):
        x = pd.read_parquet(p, columns=["close"])
        c = os.path.basename(p)[:-8]
        c = re.sub(r"^1000+", "", c)
        a = x.index.min()
        a = a.tz_localize(None) if a.tzinfo else a
        pf = first.get(c)
        rows.append((c, a, pd.Timestamp(pf + "-01") if pf else pd.NaT))
    t = pd.DataFrame(rows, columns=["c", "a", "p"])
    t = t[t.a > "2021-01-10"]
    t["age"] = (t.a - t.p).dt.days
    t["y"] = t.a.dt.year
    print(d)
    print(
        pd.DataFrame(
            {
                "all": t.groupby("y").size(),
                "perp>=30d before": t[t.age >= 60].groupby("y").size(),
                "within60": t[(t.age < 60) & (t.age > -30)].groupby("y").size(),
                "later/no perp": t[(t.age <= -30) | t.p.isna()].groupby("y").size(),
            }
        )
        .fillna(0)
        .astype(int)
    )
