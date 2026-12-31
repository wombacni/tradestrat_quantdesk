# ruff: noqa: E501, B905
"""crypto-r09: which files are asked for. Uses rate, hour, dollars traded; no price.

    python r09_draw.py      -> <store>/nl_results/center/crypto/r09/files.csv, controls.csv; prints the sums
"""
import os
import urllib.request
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/crypto/r09"
SEED, DAY = 20261231, pd.Timedelta(days=1)
BASE = "https://data.binance.vision/data/futures/um/daily"
MB = {"klines": 0.062, "premiumIndexKlines": 0.032}  # one coin, ten days of August 2023


def calm(t: pd.DataFrame, events: pd.DataFrame) -> pd.DataFrame:
    """Same coin, same hour, |rate| <= 0.02%, 3 to 30 days away: the nearest, earlier first."""
    out = []
    small = t[t.rate.abs() <= 0.0002]
    by = {k: g.stamp.to_numpy() for k, g in small.groupby("plain")}
    for x in events.itertuples():
        s = by.get(x.plain, np.array([], "datetime64[ns]"))
        gap = (pd.Series(s) - x.stamp) / DAY
        for ok in (gap.between(-30, -3), gap.between(3, 30)):
            ok &= (gap % 1).abs() < 1e-6
            if ok.any():
                out.append((x.plain, x.stamp, pd.Series(s)[ok].loc[gap[ok].abs().idxmin()]))
                break
    return pd.DataFrame(out, columns=["plain", "event", "stamp"])


def days(x: pd.DataFrame, before: int = 20) -> pd.DataFrame:
    """coin-days for the window from `before` minutes ahead to 60 minutes after a stamp"""
    a = pd.concat([x.assign(day=(x.stamp - pd.Timedelta(minutes=before)).dt.normalize()),
                   x.assign(day=(x.stamp + pd.Timedelta(minutes=60)).dt.normalize())])
    return a[["symbol", "day"]].drop_duplicates()


def main() -> None:
    t = pd.read_parquet(OUT / "stamps.parquet")
    can = (t.day >= 1e6) & (t.before5 >= 1e5) & t.stamp.between("2021-01-01", "2024-12-31 20:00")
    wide, big = t[can & (t.rate.abs() >= 0.001)], t[can & (t.rate.abs() >= 0.002)]
    c = calm(t[t.stamp >= "2020-12-01"], big)
    c = c[c.stamp < "2024-12-31 20:00"]
    c.to_csv(OUT / "controls.csv", index=False)
    e = days(wide, 480)                          # the running premium needs the whole interval
    k = pd.concat([days(wide), days(c.rename(columns={"plain": "symbol"}))]).drop_duplicates()
    f = pd.concat([e.assign(kind="premiumIndexKlines"), k.assign(kind="klines")])
    f["mb"] = f.kind.map(MB)
    q = t[can & (t.rate.abs() >= 0.003) & t.stamp.between("2023-05-17", "2024-03-29")]
    q = q.sample(frac=1, random_state=SEED).groupby("plain").head(2).head(60)
    print("stamps from 0.1%", len(wide), "from 0.2%", len(big), "with a calm stamp", len(c), "quotes drawn", len(q),
          "contracts", q.plain.nunique(), "2024:", (q.stamp >= "2024").sum(), "negative", (q.rate < 0).sum())
    rows = []
    for x in days(q, 65).itertuples():
        d = f"{x.day:%Y-%m-%d}"
        req = urllib.request.Request(f"{BASE}/bookTicker/{x.symbol}/{x.symbol}-bookTicker-{d}.zip", method="HEAD")
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                size = int(r.headers["Content-Length"]) / 1e6
        except urllib.error.HTTPError as err:
            if err.code != 404:
                raise
            size = np.nan
        rows.append((x.symbol, x.day, "bookTicker", size))
    b = pd.DataFrame(rows, columns=["symbol", "day", "kind", "mb"])
    q[["plain", "stamp"]].to_csv(OUT / "quote_stamps.csv", index=False)
    f = pd.concat([f, b])
    f.to_csv(OUT / "files.csv", index=False)
    print(f.groupby("kind").mb.agg(["size", "count", "sum", "max"]))
    assert f.day.max() < pd.Timestamp("2025-01-01")


if __name__ == "__main__":
    main()
