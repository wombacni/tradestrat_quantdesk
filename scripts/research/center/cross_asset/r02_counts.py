# ruff: noqa: E501
"""Counts and scatter for the cards of cross_asset-r02. Prints no mean and no sign of any rule.

Coins to 31 Dec 2024, US shares to 31 Dec 2021; later files are not opened. Scatter is centred within each year (lesson 42).
1. Club coins on Binance spot: first day, scatter of a 24-hour and a 48-hour return, and what the coins share on a day.
2. Perpetuals on Binance: coins alive by year, scatter of seven-day returns against the median coin.
3. US shares: index members from 5 dollars and 5 million dollars a day that moved by a tenth or more in a day; scatter of the next 5 and 20 sessions.
4. Error of a neutral weekly book from random rankings (fifths, seven parts), in per cent a year.
"""

import os
import re
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
from r01_scatter import STORE, perps  # noqa: E402

from quantdesk import us_panel  # noqa: E402

CLUBS = ["PSG", "BAR", "JUV", "LAZIO", "PORTO", "SANTOS", "ACM", "CITY", "ATM", "ASR"]


def centred(x, idx):
    return x - x.groupby(idx.year).transform("mean")


def spot(coin):
    parts = []
    base = Path(STORE, "crypto_archive/raw/data/spot/monthly/klines", f"{coin}USDT")
    for f in sorted(base.rglob("*.zip")):
        m = re.search(r"-1h-(\d{4})-\d{2}\.zip$", f.name)
        if m and m[1] <= "2024":
            with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
                x = pd.read_csv(h, header=None, usecols=[0, 4, 7])
            parts.append(pd.DataFrame({"c": x[4].values, "v": x[7].values}, pd.to_datetime(x[0], unit="ms")))
    return pd.concat(parts).sort_index() if parts else None


def clubs():
    day = {}
    for c in CLUBS:
        s = spot(c)
        if s is None:
            print(c, "no hourly file")
            continue
        out = [c, "first", str(s.index[0].date()), "median dollars a day", round(s.v.resample("D").sum().median())]
        for h in (24, 48):
            r = np.log(s.c).diff(h).iloc[h::h].dropna()
            out += [f"scatter {h}h %", round(centred(r, r.index).std() * 100, 1)]
        print(*out)
        day[c] = np.log(s.c.resample("D").last()).diff()
    d = pd.DataFrame(day)
    m = d.sub(d.mean(axis=1), axis=0)
    print("one coin a day %", round(d.stack().std() * 100, 1), "against the other clubs %", round(m.stack().std() * 100, 1),
          "average correlation", round(d.corr().where(~np.eye(d.shape[1], dtype=bool)).stack().mean(), 2))


def coins():
    p = perps()
    print("perpetuals alive by year", p.notna().groupby(p.index.year).any().sum(axis=1).to_dict())
    r = np.log(p.ffill(limit=2)).diff(7).iloc[::7]
    x = r.sub(r.median(axis=1), axis=0).loc["2021":]
    print("coin-weeks", x.notna().groupby(x.index.year).sum().sum(axis=1).to_dict(), "scatter against the median coin %",
          x.stack().groupby(level=0).std().groupby(lambda t: t.year).mean().mul(100).round(1).to_dict())
    d = p.pct_change(fill_method=None).clip(-0.6, 2).loc["2021":]
    vol = []
    for seed in range(40):
        g = np.random.default_rng(seed)
        k = pd.DataFrame(g.random(d.shape), d.index, d.columns).where(p.loc[d.index].notna())
        q = k.rank(axis=1, pct=True)
        w = (q > 0.8).astype(float).div((q > 0.8).sum(axis=1), axis=0) - (q <= 0.2).astype(float).div((q <= 0.2).sum(axis=1), axis=0)
        w = w.rolling(7).mean().shift(1) / 2
        b = (w * d).sum(axis=1)
        vol.append(centred(b, b.index).std() * 365**0.5)
    v = float(np.median(vol))
    print("random neutral weekly book, fully paid (half long, half short): scatter a year %", round(v * 100, 1))
    for years in (1.3, 1.6, 2, 3.5, 5.5):
        print("  years", years, "error %", round(v * 100 / years**0.5, 1), "visible at 80% %", round(2.49 * v * 100 / years**0.5, 1))


def shares():
    p = us_panel.load(["sp400", "sp600", "r1000", "r2000"], start="2017-01-04", end="2021-12-31")
    c, r = p.close, p.close.pct_change(fill_method=None)
    ok = (p.price.shift(1) >= 5) & p.member & (p.dollar_volume.rolling(20, min_periods=10).median().shift(1) >= 5e6)
    for nm, hit in (("down 10%", r <= -0.10), ("up 10%", r >= 0.10)):
        h = hit & ok
        print(nm, "cases", h.groupby(h.index.year).sum().sum(axis=1).to_dict(), "days with one", int(h.any(axis=1).sum()))
        for n in (5, 20):
            f = np.log(c.shift(-n - 1) / c.shift(-1))
            f = f.sub(f.where(p.member).median(axis=1), axis=0).where(h).stack().dropna()
            day = f.index.get_level_values(0)
            f = f - f.groupby(day.year).transform("mean")
            k = f.groupby(day.strftime("%G-%V" if n == 5 else "%Y-%m")).sum()
            print("  next", n, "sessions, scatter %", round(f.std() * 100, 1), "error of the mean, by", "week" if n == 5 else "month",
                  round(float((k**2).sum() ** 0.5) / len(f) * 100, 2), "%")


def main():
    os.environ.setdefault("OMP_NUM_THREADS", "2")
    clubs()
    coins()
    shares()


if __name__ == "__main__":
    main()
