# ruff: noqa: E501
"""The one screen of `ca_club_coins`, as planned on rounds/cross_asset-r02.md before any figure. No settings, no variants.

    QUANTDESK_STORE=... python club_screen.py
"""

import os
import re
import zipfile
from math import erfc, sqrt
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"], "ext")
BASE = STORE / "crypto_archive/raw/data/spot/monthly/klines"
H = pd.Timedelta(hours=1)


def bars(coin):
    out = []
    for f in sorted((BASE / f"{coin}USDT" / "5m").glob("*.zip")):
        if re.search(r"-5m-(\d{4})-", f.name)[1] <= "2024":
            with zipfile.ZipFile(f) as z, z.open(z.namelist()[0]) as h:
                out.append(pd.read_csv(h, header=None, usecols=[0, 5, 7, 9, 10]))
    x = pd.concat(out)
    x.index = pd.to_datetime(x[0], unit="ms")
    x = x[~x.index.duplicated()].sort_index()
    x = x.rename(columns={5: "vol", 7: "usd", 9: "buy", 10: "buy_usd"}).drop(columns=0)
    sell, sell_usd = x.vol - x.buy, x.usd - x.buy_usd
    x["half"] = (((x.buy_usd / x.buy) / (sell_usd / sell) - 1) / 2).where((x.buy > 0) & (sell > 0))
    return x


def hour(x, start):
    """Average price, dollars and half-spread of the hour that begins at `start`."""
    w = x.loc[start : start + H - pd.Timedelta(seconds=1)]
    v = w.vol.sum()
    return (w.usd.sum() / v if v > 0 else np.nan), w.usd.sum(), w.half.mean()


def lump(x, week):
    x = pd.Series(np.asarray(x), index=np.asarray(week)).dropna()
    k = (x - x.mean()).groupby(level=0).sum()
    se = sqrt((k**2).sum() * len(k) / (len(k) - 1)) / len(x)
    return x.mean(), se, 0.5 * erfc(x.mean() / se / sqrt(2))


def line(name, x, week):
    m, se, p = lump(x, week)
    print(f"{name:46s} cases {len(x):5d} | mean {m * 100:+.2f}% | error {se * 100:.2f} | p {p:.3f} | median {np.nanmedian(x) * 100:+.2f}% | above zero {np.nanmean(np.asarray(x) > 0) * 100:.0f}%")


def main():
    m = pd.read_csv(STORE / "ca_football/clean/matches.csv", parse_dates=["utc"])
    m["utc"] = m.utc.dt.tz_localize(None)
    m = m[~m.off]
    rows, lost = [], {"too young": 0, "no trade at entry": 0}
    for coin, g in m.groupby("coin"):
        x = bars(coin)
        year_half = x.half.groupby(x.index.year).mean()
        kicks = g.utc.sort_values().to_numpy()
        for r in g[(g.utc >= "2021-01-01") & (g.utc <= "2024-12-31 23:59")].itertuples():
            a = r.utc - 48 * H
            if a < x.index[0] + pd.Timedelta(days=7):
                lost["too young"] += 1
                continue
            p0, _, h0 = hour(x, a)
            before = hour(x, a - H)[1]
            if not p0 > 0:
                lost["no trade at entry"] += 1
                continue
            b = r.utc - H
            p1, out, h1 = hour(x, b)
            while not p1 > 0:
                b += H
                p1, out, h1 = hour(x, b)
            h0, h1 = (max(h, 0) if h == h else year_half[r.utc.year] for h in (h0, h1))
            quiet = []
            for k in range(-60, 61):
                s = a + pd.Timedelta(days=k)
                if s < x.index[0] or s + 48 * H > x.index[-1]:
                    continue
                if ((kicks >= (s - 24 * H).to_datetime64()) & (kicks <= (s + 72 * H).to_datetime64())).any():
                    continue
                q0, q1 = hour(x, s)[0], hour(x, s + 47 * H)[0]
                if q0 > 0 and q1 > 0:
                    quiet.append(q1 / q0 - 1)
            rows.append({"coin": coin, "kick": r.utc, "entry": a, "exit": b, "sort": r.sort, "match": f"{r.home} v {r.away}", "p0": p0, "p1": p1, "gross": p1 / p0 - 1, "spread": h0 + h1,
                         "before": before, "out": out, "quiet": np.mean(quiet) if quiet else np.nan, "windows": len(quiet)})
    e = pd.DataFrame(rows).sort_values(["entry", "coin"]).reset_index(drop=True)
    e["net"] = e.gross - e.spread - 0.0010
    e["net10"] = e.gross - e.spread - 0.0020
    e["lead"] = e.gross - e.quiet
    week = e.kick.dt.strftime("%G-%V")
    print("cases", len(e), "left out", lost)
    print("== Years")
    for y, g in e.groupby(e.kick.dt.year):
        line(f"{y} net", g.net, week[g.index])
    print("== The ten largest and the ten smallest cases, net %")
    s = e.sort_values("net")
    for g in (s.tail(10).iloc[::-1], s.head(10)):
        print("; ".join(f"{r.coin} {r.kick:%Y-%m-%d} {r.net * 100:+.0f}" for r in g.itertuples()))
    print("== All")
    line("MAIN: net, 5 bp a side and the hour's spread", e.net, week)
    line("before costs", e.gross, week)
    line("net at 10 bp a side", e.net10, week)
    line("net without the ten largest", s.net.iloc[:-10], week[s.index[:-10]])
    line("same coin without a match, before costs", e.quiet, week)
    line("COMPARISON: case minus the same coin", e.lead, week)
    print("windows a case, median", e.windows.median(), "cases without one", int((e.windows == 0).sum()), "| cost of a round trip, mean bp", round((e.gross - e.net).mean() * 1e4, 1))
    line("Europe's cups, net", e.net[e["sort"] == "europe"], week[e["sort"] == "europe"])
    print("== Coins, net mean %", (e.groupby("coin").net.mean() * 100).round(2).to_dict())
    print("== Money: 25,000 dollars, five places, each its own stake")
    busy, took = [], []
    for r in e.itertuples():
        busy = [t for t in busy if t > r.entry]
        if len(busy) < 5:
            busy.append(r.exit + H)
            took.append(r.Index)
    t = e.loc[took].copy()
    t["stake"] = np.minimum(5000, 0.1 * t.before)
    t["gain"] = t.stake * t.net
    print("cases taken", len(t), "stake, median", round(t.stake.median()), "full stake in", round((t.stake >= 5000).mean() * 100), "% | stake above a tenth of the selling hour in", round((t.stake > 0.1 * t.out).mean() * 100), "%")
    print("mean weighed by stake %", round(t.gain.sum() / t.stake.sum() * 100, 2), "| dollars by year", t.groupby(t.kick.dt.year).gain.sum().round().to_dict(), "| a year on 25,000 %", round(t.gain.sum() / 4 / 250, 1))
    day = t.groupby(t.exit.dt.normalize()).gain.sum().cumsum() + 25000
    print("largest loss from a high, closed positions %", round((1 - day / day.cummax().clip(lower=25000)).max() * 100, 1))
    out = STORE / "ca_football/clean/club_screen_cases.parquet"
    e.to_parquet(out)


if __name__ == "__main__":
    main()
