# ruff: noqa: E501
"""momentum-r05: what can be counted WITHOUT any page view (none is loaded). Coins to 31 December 2024 only.

A. Coins a week with a price and enough trade, spot and perpetual, by year; how many of them are gone by the end of 2024.
B. Swing of weekly books DRAWN BY LOT, n coins long and n short, every stake fully paid (half the money a side), for several n and pools.
   No signal, no past return and no ranking enters the draw, and only the scatter is printed: no mean, no sum, no sign.
C. Arithmetic: the chance to see a rule and to show a Sharpe ratio of 0.75, by number of coins that have an article.

    QUANTDESK_STORE=... python scripts/research/center/momentum/r05_count.py"""
import os
from math import sqrt
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

S = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
FIRST = {"spot": pd.Timestamp("2017-08-01"), "um": pd.Timestamp("2020-01-01")}
FLOOR, HISTORY, DRAWS = 10e6, 60, 400       # dollars a day (middle of 28 days), days of bars, books by lot
REAL = 19.88 / 15.84                        # crypto-r05: a real ranking of the crowd swung this much more than orders by lot
SIDE = 6.8                                  # bp a side: fee 5 and half the spread, crypto-r05
rng = np.random.default_rng(20261230)


def daily(kind):
    names = pd.read_csv(S / "coins.csv").query("market == @kind").reset_index(drop=True)
    close, quote = (np.load(S / f"{kind}_60/{k}.npy", mmap_mode="r") for k in ("close", "quote"))
    assert len(names) == close.shape[0]
    days = pd.date_range(FIRST[kind] + pd.Timedelta(days=1), periods=close.shape[1] // 24)      # the bar that ends at 00:00 of this day
    assert days[-1] == pd.Timestamp("2025-01-01")
    c = pd.DataFrame(np.asarray(close[:, 23::24]).T, index=days, columns=names.coin)
    q = pd.DataFrame(np.nansum(np.asarray(quote).reshape(len(names), -1, 24), axis=2).T, index=days, columns=names.coin)
    return names, c, q


def pool(c, q, floor=FLOOR):
    return c.notna() & (c.notna().cumsum() >= HISTORY) & (q.rolling(28).median() >= floor)


STILL = {"USDC", "BUSD", "TUSD", "FDUSD", "DAI", "PAX", "USDP", "UST", "USTC", "EUR", "GBP", "AUD", "USDS", "USDSB", "SUSD", "PAXG", "WBTC", "WBETH", "BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "AEUR", "EURI"}
out = {}
for kind in ("spot", "um"):
    names, c, q = daily(kind)
    keep = ~names.asset.isin(STILL).to_numpy()
    c, q, names = c.loc[:, keep], q.loc[:, keep], names[keep]
    last = c.apply(lambda s: s.last_valid_index())
    gone = last < pd.Timestamp("2024-12-28")
    mondays = c.index[c.index.day_of_week == 0]
    print(f"\n{kind}: {len(names)} coins ever, {int(gone.sum())} without a price at the end of 2024")
    rows = []
    for floor in (2e6, 10e6, 50e6):
        ok = pool(c, q, floor).loc[mondays]
        n = ok.sum(axis=1)
        dead = (ok & gone).sum(axis=1)
        for y in range(2018 if kind == "spot" else 2020, 2025):
            m = n.index.year == y
            rows.append((y, f"{floor / 1e6:.0f}m", f"{n[m].median():.0f}", f"{100 * dead[m].sum() / max(n[m].sum(), 1):.0f}%"))
    t = pd.DataFrame(rows, columns=["year", "dollars a day", "coins a week", "of these gone by end of 2024"])
    print(t.pivot(index="year", columns="dollars a day").to_string())
    out[kind] = (c, pool(c, q))

print("\nB. Swing a year of a weekly book by lot, fully paid (half long, half short), perpetuals, % (scatter only)")
c, ok = out["um"]
filled = c.ffill(limit=4)
mondays = c.index[(c.index.day_of_week == 0) & (c.index >= "2021-01-01")][:-1]
week = (filled.ffill().shift(-7) / filled - 1).loc[mondays]
okm = ok.loc[mondays] & week.notna()
swing = {}
for top in (None, 100, 60, 30):
    line = {}
    for n in (5, 8, 13, 20, 33):
        x = np.full((DRAWS, len(mondays)), np.nan)
        for j, d in enumerate(mondays):
            w = week.loc[d][okm.loc[d]].to_numpy()
            size = len(w) if top is None else min(top, len(w))
            w = rng.permutation(w)[:size]                      # a random subset stands for "the coins that have an article"
            if size < 2 * n:
                continue
            for k in range(DRAWS):
                p = rng.permutation(size)
                x[k, j] = (w[p[:n]].mean() - w[p[n:2 * n]].mean()) / 2
        good = np.isfinite(x[0])
        if good.mean() < .6:
            line[n] = "-"
            continue
        y = mondays.year.to_numpy()[good]
        z = pd.DataFrame(x[:, good].T).groupby(y).transform(lambda s: s - s.mean())
        s = 100 * float(np.sqrt((z ** 2).mean().mean() * 52))
        line[n] = f"{s:.1f}"
        swing[(top, n)] = s
    print(f"  pool {'all' if top is None else top:>4}: " + "  ".join(f"{n} a side {v}" for n, v in line.items()))

DAILY = 15.84 / swing[(None, 13)]           # crypto-r05: a book of the same width in seven daily parts swung this much less than one weekly part
cost = 52 * 2 * SIDE / 100
print(f"\nC. Coins, fully paid, weekly. Swing by lot x {REAL:.2f} (a real ranking) x {DAILY:.2f} (seven daily parts). Whole book turned each week at {SIDE} bp a side: {cost:.1f}% a year")
print("   N coins with an article AND a perpetual above the floor; split = winners' third, its thirds long and short; whole = best against worst fifth of all N by one score")
for form, share in (("split", 1 / 9), ("whole", 1 / 5)):
    for coins in (38, 60, 100, 150):
        n = max(3, round(coins * share))
        s = float(np.interp(1 / sqrt(n), [1 / sqrt(k) for k in (33, 20, 13, 8, 5)], [swing[(None, k)] for k in (33, 20, 13, 8, 5)])) if n >= 5 else swing[(None, 5)] * sqrt(5 / n)
        s *= REAL * DAILY
        need = lambda sr: 2 * (sr * s + cost) / 52  # noqa: E731, B023
        line = f"  {form} N {coins:3d}, {n:2d} a side: swing {s:4.1f}%"
        for wk in (1.0, .5):                                    # % a week, long less short, before costs
            net = wk / 2 * 52 - cost
            sr = net / s
            line += f" | {wk:.1f}% a week: net {net:4.1f}%, Sharpe {sr:4.2f}, seen {100 * norm.cdf(sr * 2 - 1.645):3.0f}, shows 0.75 {100 * norm.cdf((sr - .75) * 2):3.0f}, 2025-26 {100 * norm.cdf(sr * sqrt(1.9) - 1.645):3.0f}"
        print(line + f" | needed for a true Sharpe of 1: {need(1):.1f}% a week")

print("\nD. Shares 2015-07 to 2021 (6.5 years), monthly, winners' fifth of 2,300 names split by attention, 50 a side at least; swing 8.0% for a dollar each side by lot (models-r05)")
for twist in (1.0, 1.5):
    for mo in (.89, .30, .15):                                 # % a month: Hou, Peng, Xiong (turnover, 1964-2005); upper end of the scout's judgement; half of it
        gross, trade, fee = 12 * mo, 24 * .6 * .07, 1.2         # 60% of a side bought a month (assumed), 0.07% a side, fee on the short side
        net, sw = (gross - 2 * trade - fee) / 2, 8.0 * twist / 2
        sr = net / sw
        print(f"  swing x {twist}: {mo:.2f}% a month -> net {net:4.1f}% a year fully paid, swing {sw:.1f}%, Sharpe {sr:5.2f}, seen {100 * norm.cdf(sr * sqrt(6.5) - 1.645):3.0f}, shows 0.75 {100 * norm.cdf((sr - .75) * sqrt(6.5)):3.0f}")

print("\nE. Largest loss in four years, made-up weeks with fat tails (t with 4 degrees, 4,000 worlds), additive fixed stakes: middle; 1 in 10")
for name, s, net in (("coins, split, N 60, 1.0% a week", 27.1, 18.9), ("the same, 0.5%", 27.1, 5.9), ("coins, split, N 38, 1.0%", 35.4, 18.9), ("the same, 0.5%", 35.4, 5.9), ("shares, 0.30% a month", 6.0, .2), ("shares, 0.89%", 6.0, 3.7)):
    w = np.cumsum(rng.standard_t(4, (4000, 208)) / sqrt(2) * s / sqrt(52) + net / 52, axis=1)
    dd = (np.maximum.accumulate(np.maximum(w, 0), axis=1) - w).max(axis=1)
    print(f"  {name}: {np.median(dd):.0f}%; {np.quantile(dd, .9):.0f}% of the stake money")
