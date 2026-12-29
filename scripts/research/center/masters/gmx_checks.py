"""Data checks of `ma_gmx_accounts` (protocol section 7). Prints finished statistics only.

No gain or loss of any account is computed and nothing about a single account is printed. Binance
bars are read to December 2024 and no later. Argument: the public market list of GMX (JSON).
"""

import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
FOLDER = STORE / "ext/ma_gmx_accounts"
BARS = STORE / "ext/crypto_archive/raw/data/futures/um/monthly/klines"
MONTHS = [str(m) for m in pd.period_range("2023-08", "2024-12", freq="M")]
RENAMED = {"RENDER": ["RNDR"], "POL": ["MATIC"], "S": ["FTM"]}
KEY = ["account", "market", "isLong"]


def load():
    parts = []
    for month in MONTHS:
        part = pd.read_parquet(FOLDER / f"changes_{month}.parquet")
        start, end = pd.Period(month).start_time, (pd.Period(month) + 1).start_time
        time = pd.to_datetime(part.timestamp, unit="s")
        print(
            f"{month} rows {len(part)} outside_month {int(((time < start) | (time >= end)).sum())}"
            f" time_steps_back {int((part.timestamp.diff() < 0).sum())}"
            f" block_steps_back {int((part.block.diff() < 0).sum())}"
        )
        parts.append(part)
    d = pd.concat(parts, ignore_index=True)
    # the files are in the order of time (whole seconds) and text id, not of the chain: several
    # blocks share a second, so the block is what puts changes in order
    again = d.sort_values("block", kind="stable")
    print("two times within one block", int((d.groupby("block").timestamp.nunique() > 1).sum()))
    print("time steps back in block order", int((again.timestamp.diff() < 0).sum()))
    return again.reset_index(drop=True)


def coverage(d):
    print("\n== 1. rows", len(d), "accounts", d.account.nunique(), "markets", d.market.nunique())
    print("types", d.type.value_counts().to_dict(), "missing values", int(d.isna().sum().sum()))
    print(
        "exact duplicate rows", int(d.duplicated().sum()), "in", int(d.duplicated(keep=False).sum())
    )
    times = np.sort(d.timestamp.unique())
    first, last = pd.to_datetime(times[[0, -1]], unit="s")
    hours = pd.date_range("2023-08-01", "2024-12-31 23:00", freq="h")
    seen = pd.DatetimeIndex(pd.to_datetime(times, unit="s")).floor("h").unique()
    empty = hours.difference(seen)
    later = empty[empty >= first]
    print("first", first, "last", last)
    print("hours without a row", len(empty), "of", len(hours), "after first row", len(later))
    print("days without a row", len(hours.floor("D").unique().difference(seen.floor("D"))))
    gap = np.diff(times)
    at = int(gap.argmax())
    print("longest gap minutes", gap[at] / 60, "from", pd.to_datetime(times[at], unit="s"))
    print("gaps over 1 h", int((gap > 3600).sum()))


def match_positions(d, signed):
    """Follow the size the chain states: each change must continue one open position or open one."""
    group = d.groupby(KEY, sort=False).ngroup().to_numpy()
    order = np.lexsort((np.arange(len(d)), group))
    g, block = group[order], d.block.to_numpy()[order]
    after = d.sizeInUsd.to_numpy()[order]
    before = after - signed.to_numpy()[order]
    unmatched = np.zeros(len(d), bool)
    beside = np.zeros(len(d), bool)  # another position of the same group open at this change
    starts = np.flatnonzero(np.r_[True, (g[1:] != g[:-1]) | (block[1:] != block[:-1])])
    open_sizes, current = [], -1
    for lo, hi in zip(starts, np.r_[starts[1:], len(d)], strict=True):
        if g[lo] != current:
            current, open_sizes = g[lo], []
        todo = list(range(lo, hi))
        while todo:
            for i in todo:
                tol = 0.01 + 1e-9 * abs(after[i])
                near = [j for j, s in enumerate(open_sizes) if abs(s - before[i]) <= tol]
                if near or abs(before[i]) <= tol:
                    break
            else:  # nothing continues: take the first and the nearest open position
                i = todo[0]
                unmatched[i] = True
                near = []
                if open_sizes:
                    near = [int(np.argmin([abs(s - before[i]) for s in open_sizes]))]
            todo.remove(i)
            if near:
                open_sizes.pop(near[0])
            beside[i] = bool(open_sizes)
            if after[i] > 0.01:
                open_sizes.append(after[i])
    out = pd.DataFrame({"unmatched": unmatched, "beside": beside}, index=d.index[order])
    return out.sort_index()


def sizes(d):
    print("\n== 2. sizes")
    for column in ("sizeDeltaUsd", "sizeInUsd", "executionPrice", "sizeDeltaInTokens"):
        zero, neg = d[column] == 0, d[column] < 0
        by = d.type[zero].value_counts().to_dict()
        print(column, "zero", int(zero.sum()), by, "negative", int(neg.sum()))
    up = d.type == "increase"
    signed = d.sizeDeltaUsd.where(up, -d.sizeDeltaUsd)
    keys = [d[k] for k in KEY]
    tol = 0.01 + 1e-9 * d.sizeInUsd.abs()
    previous = d.sizeInUsd.groupby(keys).shift(fill_value=0.0)
    following = d.sizeInUsd.groupby(keys).shift(-1)
    print("after-change reading holds", ((previous + signed - d.sizeInUsd).abs() <= tol).mean())
    has = following.notna()
    print(
        "before-change reading holds", ((d.sizeInUsd + signed - following).abs() <= tol)[has].mean()
    )
    running = signed.groupby(keys).cumsum()
    low = running < -1
    groups = d.groupby(KEY, sort=False).ngroups
    print("groups", groups, "running sum below -1: rows", int(low.sum()), low.mean())
    print(
        "groups ever below -1", int(low.groupby(keys).any().sum()), low.groupby(keys).any().mean()
    )
    full = d.sizeInUsd <= 0.01
    off = full & (running.abs() > 1)
    print(
        "full closes",
        int(full.sum()),
        "where running sum is not zero",
        int(off.sum()),
        off.sum() / full.sum(),
    )
    print("decreases with size 0 after", (full & ~up).sum() / (~up).sum())
    end = pd.DataFrame({"run": running, "size": d.sizeInUsd}).groupby(keys).last()
    print(
        "groups still open at the end by running sum",
        (end.run.abs() > 1).mean(),
        "by stated size",
        (end["size"] > 0.01).mean(),
    )
    print(
        "group-blocks with more than one change: share of rows",
        d.duplicated([*KEY, "block"], keep=False).mean(),
    )

    flags = match_positions(d, signed)
    print(
        "changes that continue no known position",
        int(flags.unmatched.sum()),
        flags.unmatched.mean(),
    )
    print("changes made while a second position of the group is open", flags.beside.mean())
    first = d.groupby(KEY, sort=False).cumcount() == 0
    opened_before = first & ((d.sizeInUsd - signed).abs() > tol) & (up | ~full)
    print(
        "first change of a group does not start from zero",
        int((first & ((d.sizeInUsd - signed).abs() > tol)).sum()),
    )
    print("of these, size left open", int(opened_before.sum()))
    single = full & ~flags.beside & (running.abs() > 1)
    print(
        "flat by stated size but running sum not zero", int(single.sum()), single.sum() / full.sum()
    )
    by_month = pd.to_datetime(d.timestamp, unit="s").dt.strftime("%Y-%m")
    print("unmatched by month", flags.unmatched.groupby(by_month).sum().to_dict())
    print("unmatched by type", d.type[flags.unmatched].value_counts().to_dict())
    # an episode runs from flat to flat, flat meaning no position of the group is open
    flat = full & ~flags.beside
    episode = flat.groupby(keys).cumsum() - flat.astype(int)
    by = [*keys, episode]
    mixed = (flags.beside | flags.unmatched).groupby(by).transform("any")
    number = d.groupby(by, sort=False).ngroups
    print("episodes", number, "with two positions or a break", mixed.groupby(by).first().mean())
    print(
        "their share of rows",
        mixed.mean(),
        "of volume",
        d.sizeDeltaUsd[mixed].sum() / d.sizeDeltaUsd.sum(),
    )
    any_group = mixed.groupby(keys).transform("any")
    print(
        "groups with any: share of groups",
        any_group.groupby(keys).first().mean(),
        "rows",
        any_group.mean(),
    )


def names(path):
    listed = json.loads(Path(path).read_text())
    listed = listed if isinstance(listed, list) else listed["markets"]
    return {m["marketTokenAddress"].lower(): m["symbol"].split("/")[0] for m in listed}


def bars(coin):
    """5-minute bars of the perpetual of a coin, months to December 2024 only."""
    stems = [coin[1:] if coin.startswith("k") else coin, *RENAMED.get(coin, [])]
    pairs = [f"1000{s}USDT" if coin.startswith("k") else f"{s}USDT" for s in stems]
    parts = []
    for pair in pairs:
        for month in MONTHS:
            path = BARS / pair / "5m" / f"{pair}-5m-{month}.zip"
            if not path.exists():
                continue
            with zipfile.ZipFile(path) as z, z.open(z.namelist()[0]) as f:
                raw = pd.read_csv(
                    f, header=None, usecols=[0, 2, 3, 4], names=range(12), low_memory=False
                )
            raw = raw.apply(pd.to_numeric, errors="coerce").dropna()
            raw.columns = ["open", "high", "low", "close"]
            parts.append(raw)
    if not parts:
        return None
    out = pd.concat(parts).drop_duplicates("open")
    return out.set_index((out.open // 300_000).astype(int))[["high", "low", "close"]]


def prices(d, symbol):
    print("\n== 3. prices against Binance")
    d = d[["market", "timestamp", "executionPrice"]].copy()
    d["coin"] = d.market.map(symbol)
    for column in ("bin", "low", "high", "early", "late"):
        d[column] = np.nan
    scale_of = {}
    for coin, rows in d[d.coin.notna()].groupby("coin"):
        b = bars(coin)
        if b is None:
            continue
        slot = rows.timestamp // 300
        d.loc[rows.index, "bin"] = b.close.reindex(slot).to_numpy()
        d.loc[rows.index, "low"] = b.low.reindex(slot).to_numpy()
        d.loc[rows.index, "high"] = b.high.reindex(slot).to_numpy()
        d.loc[rows.index, "early"] = b.close.reindex(slot - 12).to_numpy()
        d.loc[rows.index, "late"] = b.close.reindex(slot + 12).to_numpy()
    # dollars per smallest unit times 1e30; the decimals are one power of ten a market
    raw = d.executionPrice.where(d.executionPrice > 0) / 1e30
    power = np.log10(d.bin / raw)
    scale_of = power.groupby(d.market).median().round()
    price = raw * 10 ** d.market.map(scale_of)
    print(
        "decimals by coin",
        scale_of.groupby(scale_of.index.map(symbol))
        .agg(lambda s: sorted(set(s.dropna())))
        .to_dict(),
    )
    gap = (price / d.bin - 1).abs() * 1e4
    outside = (price < d.low) | (price > d.high)
    ok = gap.notna()
    print("compared", int(ok.sum()), "of", len(d), "coins", d.coin[ok].nunique())
    print(
        "median bp", gap[ok].median(), "p95", gap[ok].quantile(0.95), "p99", gap[ok].quantile(0.99)
    )
    print(
        "outside low-high",
        outside[ok].mean(),
        "gap over 100 bp",
        (gap[ok] > 100).mean(),
        "over 500 bp",
        int((gap > 500).sum()),
    )
    for column, label in (("early", "bar one hour earlier"), ("late", "bar one hour later")):
        print("median bp against", label, ((price / d[column] - 1).abs() * 1e4).median())
    month = pd.to_datetime(d.timestamp, unit="s").dt.strftime("%Y-%m")
    for label, by in (("month", month), ("coin", d.coin)):
        t = pd.DataFrame({"gap": gap, "out": outside.where(ok)}).groupby(by)
        table = pd.DataFrame(
            {
                "n": t.gap.count(),
                "med": t.gap.median(),
                "p95": t.gap.quantile(0.95),
                "out": t.out.mean(),
            }
        )
        print(f"by {label}\n{table.round(3).to_string()}")
    far = gap > 500
    day = pd.to_datetime(d.timestamp, unit="s").dt.strftime("%Y-%m-%d")
    print("over 500 bp by coin", d.coin[far].value_counts().head(8).to_dict())
    print("over 500 bp by day", day[far].value_counts().head(8).to_dict())
    stale = (price.groupby(d.market).diff() == 0) & (d.timestamp.groupby(d.market).diff() > 0)
    print("price equal to the previous one at another time", stale.mean())


def volume_shares(d, symbol):
    year = pd.to_datetime(d.timestamp, unit="s").dt.year
    total = d.sizeDeltaUsd.groupby(year).sum()
    coin = d.market.map(symbol)
    print("\nvolume by year, billion", (total / 1e9).round(2).to_dict())
    have = {}
    for name in coin.dropna().unique():
        b = bars(name)
        have[name] = set() if b is None else set(b.index)
    listed = [s in have.get(c, ()) for c, s in zip(coin, d.timestamp // 300, strict=True)]
    missing = coin.notna() & ~pd.Series(listed, index=d.index)
    print("== 3b. no Binance perpetual bar at the time of the change")
    for y in total.index:
        part = d.sizeDeltaUsd[missing & (year == y)].groupby(coin).sum() / total[y]
        print(y, "share", part.sum(), part.sort_values(ascending=False).round(5).to_dict())
    print("never a Binance bar to 2024-12", sorted(c for c, v in have.items() if not v))
    print("== 4. markets not in today's list")
    unknown = coin.isna()
    print("markets", d.market[unknown].nunique(), "rows", unknown.mean())
    for y in total.index:
        print(y, "share of volume", d.sizeDeltaUsd[unknown & (year == y)].sum() / total[y])
    print(
        (d.sizeDeltaUsd[unknown].groupby(d.market.str[:8]).sum() / d.sizeDeltaUsd.sum()).to_dict()
    )
    share = d.sizeDeltaUsd.groupby(coin).sum() / d.sizeDeltaUsd.sum()
    print("largest coins by volume", share.sort_values(ascending=False).head(10).round(4).to_dict())


def main():
    d = load()
    coverage(d)
    sizes(d)
    symbol = names(sys.argv[1])
    prices(d, symbol)
    volume_shares(d, symbol)


if __name__ == "__main__":
    sys.exit(main())
