# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01: why own case counts differ from the card's, one reading changed at a time.
Days without a counting coin, fills without a bar, book and lives around the cases. No return of the rule."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from fall_cases import DAYS, DEV, NEVER, STORE, Data, cases, tables

warnings.simplefilter("ignore")


def variant(d, n, depth, *, pop, quiet_case=True, floor_periods=30, six=True):
    """pop: 'counting' (plan), 'counting_no_btc', 'all60' (no floor, no BTC/ETH: the card's)."""
    never = d.um.asset.isin(NEVER).to_numpy()
    med30 = pd.DataFrame(d.q).rolling(30, min_periods=floor_periods).median().to_numpy()
    can = np.zeros(d.c.shape, bool)
    day_ok = d.six if six else d.t
    can[n:] = (d.age[n:] >= 60) & (med30[:-n] >= 1e6) & day_ok[n:]
    ret = np.full(d.c.shape, np.nan)
    ret[n:] = d.c[n:] / d.c[:-n] - 1
    of = {"counting": can, "counting_no_btc": can & ~never,
          "all60": (d.age >= 60) & day_ok & ~never}[pop]
    med = np.nanmedian(np.where(of, ret, np.nan), axis=1)
    fall = np.where(can, (1 + ret) / (1 + med[:, None]) - 1, np.nan)
    return cases(d, fall, depth, recursive=quiet_case)


def per_year(d, m):
    k = np.nonzero(m)[0]
    y = pd.Series((d.day0 + pd.to_timedelta(k, unit="D")).year)
    return [int((y == a).sum()) for a in range(2020, 2025)]


def main():
    d = Data()
    card = {(1, .2): [1, 18, 20, 16, 41], (1, .3): [1, 2, 9, 5, 11], (2, .2): [5, 40, 44, 37, 77],
            (2, .3): [1, 7, 10, 11, 20], (3, .2): [7, 86, 68, 46, 114], (3, .3): [3, 11, 14, 14, 26]}
    steps = [("plan", dict(pop="counting")), ("median without BTC/ETH", dict(pop="counting_no_btc")),
             ("median of all 60-day coins, no floor", dict(pop="all60")),
             ("+ quiet after any deep day", dict(pop="all60", quiet_case=False)),
             ("+ traded that day, not six hours; floor from 25 days",
              dict(pop="all60", quiet_case=False, six=False, floor_periods=25))]
    print("years 2020..2024; card first")
    for key, c in card.items():
        print(f"{key[0]}d {int(key[1] * 100)}%  card {c}")
        for name, kw in steps:
            m = variant(d, *key, **kw)
            got = per_year(d, m)
            print(f"      {name}: {got}" + ("  = card" if got == c else ""))

    who, fall, _ = tables(d)
    dates = d.day0 + pd.to_timedelta(np.arange(d.n_days + 1), unit="D")
    s = pd.Series(who[1].sum(axis=1), index=dates)["2020-04-01":"2024-12-31"]
    all_traded = pd.Series(d.six.sum(axis=1), index=dates)["2020-04-01":"2024-12-31"]
    print("days from April 2020 with fewer than 10 counting:",
          [(str(a.date()), int(b), int(all_traded[a])) for a, b in s[s < 10].items()][:12])
    hole = d.traded.sum(axis=1)
    live = pd.Series(hole, index=d.times)["2020-04-01":]
    allno = live[live == 0]
    print("hours from April 2020 in which no perpetual traded:", len(allno),
          [str(a) for a in allno.index][:6], "...", [str(a) for a in allno.index][-3:])

    six = [(n, dep) for n in DAYS for dep in (0.2, 0.3)]
    m = {k: cases(d, fall[k[0]], k[1]) for k in six}
    lo = (pd.Timestamp("2020-04-01") - d.day0).days
    print("cases without a bar at the exit hour (coin, decision day, hold, later bar within 5 days?)")
    seen = {}
    for key in six:
        for k, i in zip(*np.nonzero(m[key])):
            if k < lo:
                continue
            for h in (2, 4, 6):
                x = (k + h) * 24
                if x < len(d.times) and not d.traded[x, i]:
                    seen.setdefault((d.um.coin[i], str(d.date(k).date()), h),
                                    bool(d.traded[x + 1: x + 121, i].any()))
    halts = sum(seen.values())
    print(f"  distinct (coin, day, hold): {len(seen)}; trading comes back within 5 days: {halts}; "
          f"gone for good: {len(seen) - halts}")
    print("  halts:", [k for k, v in seen.items() if v][:8])

    union = np.zeros(d.c.shape, bool)
    for key in six:
        union |= m[key]
    k, i = np.nonzero(union)
    base = STORE / "ext/crypto_archive/reduced/data/futures/um/daily/bookDepth"
    have, vals = {}, {-1.0: [], 1.0: []}
    for a, c in zip(k, i):
        day = d.date(a)
        if day > pd.Timestamp("2024-12-31"):
            continue
        sym = d.um.symbol[c]
        f = base / sym / f"{sym}-bookDepth-{day.date()}.parquet"
        got = False
        if f.exists():
            b = pd.read_parquet(f)
            for side in vals:
                x = b[(b.percentage == side) & (b.bar_end <= day + pd.Timedelta(hours=1))
                      & (b.bar_end > day + pd.Timedelta(minutes=55))]
                if len(x):
                    vals[side].append((float(x.notional.iloc[-1]), sym, str(day.date())))
                    got = True
        y = have.setdefault(day.year, [0, 0])
        y[0] += 1
        y[1] += got
    print("coin-days of cases, [all, with a book just before 01:00] by year:", have)
    for side, name in ((-1.0, "bid (-1, a sale)"), (1.0, "ask (+1, a buy)")):
        v = np.array([x[0] for x in vals[side]])
        print(f"  {name}: {len(v)} values, median {np.median(v):,.0f}, least {v.min():,.0f} "
              f"{min(vals[side])[1:]}, below 58,000: {(v < 58000).sum()}, zero: {(v <= 0).sum()}")

    # names: two lives of one symbol, two symbols of one asset trading at once
    traded = d.traded
    for asset, g in d.um.groupby("asset"):
        if g.symbol.nunique() > 1:
            cols = {s: traded[:, g.index[g.symbol == s]].any(axis=1) for s in g.symbol.unique()}
            n = sum(cols.values())
            if (n > 1).any():
                print(f"asset {asset}: {list(cols)} trade in the same hours: {int((n > 1).sum())}")

    # open-case and matched candidates: fewest candidates on a case day (not fallen >10% over 1,2,3)
    calm = np.ones(d.c.shape, bool)
    for n in DAYS:
        calm &= ~(fall[n] < -0.10)
    fewest = {}
    for key in six:
        n = key[0]
        for k, i in zip(*np.nonzero(m[key])):
            if k < lo:
                continue
            cand = who[n][k] & calm[k]
            cand[i] = False
            fewest[key] = min(fewest.get(key, 10**6), int(cand.sum()))
    print("fewest matched candidates on a case day, open cases not yet removed:", fewest)
    print("cases by decision month, last days of 2021 and 2024 (exit falls in the next period):")
    for end in ("2021-12-31", "2024-12-31"):
        b = (pd.Timestamp(end) - d.day0).days
        print(f"  decisions in the six days to {end}:", int(sum(x[b - 5: b + 1].sum() for x in m.values())),
              "setting-(n,depth) cases")


if __name__ == "__main__":
    main()
