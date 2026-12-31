# ruff: noqa: E501
"""crypto-r10, single trades: which fills are looked at, by lot, and the size of their files. Opens no trade file.

    python r10_draw.py        notes/crypto-r10_draw.csv, one row per drawn fill; the lot does not see any result

Groups: crowd = 20 of the hours with over 50 fills in the market, ten fills of each by lot; lone = 20 of the hours with
fewer than 4, all their fills; fault_may = the bids of 19 May 2021, 12:00, 13:00 and 14:00; fault_feb = the bids of
22 February 2021, 14:00: ten fills of each hour by lot. The fault hours are not in the lot of the crowd hours.
Sizes: the public listing of the archive, one call a file."""
import re
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd
import r10_look as r

LIST = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision?prefix="
FAULT = {"fault_may": ["2021-05-19 12:00", "2021-05-19 13:00", "2021-05-19 14:00"], "fault_feb": ["2021-02-22 14:00"]}
HOURS, EACH, SEED = 20, 10, 20261231


def draw() -> pd.DataFrame:
    f = pd.concat([pd.read_parquet(r.OUT / f"look{h}.parquet", columns=["hour", "bar", "sale", "ended", "coin", "name", "in_hour"]).assign(half=h) for h in (1, 2)], ignore_index=True)
    f = f.sort_values(["hour", "name"]).reset_index(drop=True)
    rng, special, out = np.random.default_rng(SEED), {r.at(t): g for g, x in FAULT.items() for t in x}, []
    free = f[~f.hour.isin(list(special))]
    crowd = np.sort(rng.choice(free[free.in_hour > 50].hour.unique(), HOURS, replace=False))
    lone = np.sort(rng.choice(free[free.in_hour < 4].hour.unique(), HOURS, replace=False))
    for group, hours in (("crowd", crowd), ("lone", lone), *((g, [h for h, k in special.items() if k == g]) for g in FAULT)):
        for h in hours:
            x = f[f.hour == h]
            if len(x) > EACH:
                x = x.iloc[np.sort(rng.choice(len(x), EACH, replace=False))]
            out.append(x.assign(group=group))
    d = pd.concat(out, ignore_index=True)
    d["symbol"] = d.name.str.split("/").str[0]
    d["day"], d["sale_day"] = (((r.ZERO + pd.to_timedelta(d[k] * 5, unit="min")).dt.strftime("%Y-%m-%d")) for k in ("hour", "sale"))
    d["hour_utc"] = (r.ZERO + pd.to_timedelta(d.hour * 5, unit="min")).dt.strftime("%Y-%m-%d %H:%M")
    return d


def size(symbol: str, day: str) -> int:
    key = f"data/futures/um/daily/aggTrades/{symbol}/{symbol}-aggTrades-{day}.zip"
    with urllib.request.urlopen(LIST + urllib.parse.quote(key), timeout=60) as a:
        m = re.search(rb"<Key>" + re.escape(key.encode()) + rb"</Key>.*?<Size>(\d+)</Size>", a.read(), re.S)
    time.sleep(0.25)
    return int(m.group(1)) if m else 0


def main() -> None:
    d = draw()
    files = pd.concat([d[["symbol", "day"]], d[["symbol", "sale_day"]].set_axis(["symbol", "day"], axis=1)]).drop_duplicates()
    if (files.day >= "2025-01-01").any():
        raise SystemExit("a file of a closed year")
    files["bytes"] = [size(s, x) for s, x in files.itertuples(index=False)]
    b = files.set_index(["symbol", "day"]).bytes
    d["bytes_day"] = [b[(s, x)] for s, x in zip(d.symbol, d.day, strict=True)]
    d["bytes_sale_day"] = [0 if x == y else b[(s, y)] for s, x, y in zip(d.symbol, d.day, d.sale_day, strict=True)]
    d[["group", "half", "hour_utc", "in_hour", "symbol", "day", "sale_day", "bytes_day", "bytes_sale_day"]].to_csv(r.NOTES / "crypto-r10_draw.csv", index=False)
    print(d.groupby("group").agg(hours=("hour", "nunique"), fills=("name", "size"), half1=("half", lambda x: (x == 1).sum())))
    print(len(files), "files,", round(files.bytes.sum() / 1e9, 2), "GB; largest", round(files.bytes.max() / 1e6), "MB; not in the listing", int((files.bytes == 0).sum()), files[files.bytes == 0].values.tolist())


if __name__ == "__main__":
    main()
