"""Data checks of `ma_gmx_accounts` (protocol section 7). Prints finished statistics only.

No gain or loss of any account is computed, no direction and no return of anything, and nothing
about a single account is printed. Binance bars are read to November 2026 and no later.
Arguments: the public market list of GMX (JSON), the frozen list `follow/markets.csv`.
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
MONTHS = [str(m) for m in pd.period_range("2023-08", "2026-11", freq="M")]
KEY = ["account", "market", "isLong"]
PERIODS = ["2023-24", "2025", "2026"]


def period(timestamp):
    year = pd.to_datetime(timestamp, unit="s").dt.year
    return year.map({2023: PERIODS[0], 2024: PERIODS[0], 2025: "2025", 2026: "2026"})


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
    print("exact duplicate rows", int(d.duplicated().sum()))
    when = period(d.timestamp)
    spans = {"2023-24": ("2023-08-01", "2024-12-31"), "2025": ("2025-01-01", "2025-12-31")}
    spans["2026"] = ("2026-01-01", "2026-11-30")
    for name in PERIODS:
        part = d[when == name]
        print(
            f"-- {name}: rows {len(part)} accounts {part.account.nunique()}"
            f" markets {part.market.nunique()}"
        )
        print(
            "types",
            part.type.value_counts().to_dict(),
            "missing values",
            int(part.isna().sum().sum()),
        )
        print(
            "share of rows sharing block, account, market, side",
            part.duplicated([*KEY, "block"], keep=False).mean(),
        )
        times = np.sort(part.timestamp.unique())
        first, last = spans[name]
        hours = pd.date_range(first, f"{last} 23:00", freq="h")
        seen = pd.DatetimeIndex(pd.to_datetime(times, unit="s")).floor("h").unique()
        print(
            "first", pd.to_datetime(times[0], unit="s"), "last", pd.to_datetime(times[-1], unit="s")
        )
        print("hours without a row", len(hours.difference(seen)), "of", len(hours))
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
    print("\n== 2. sizes (positions carried over from the start of the data)")
    up = d.type == "increase"
    signed = d.sizeDeltaUsd.where(up, -d.sizeDeltaUsd)
    keys = [d[k] for k in KEY]
    tol = 0.01 + 1e-9 * d.sizeInUsd.abs()
    previous = d.sizeInUsd.groupby(keys).shift(fill_value=0.0)
    after_holds = (previous + signed - d.sizeInUsd).abs() <= tol
    following = d.sizeInUsd.groupby(keys).shift(-1)
    before_holds = (d.sizeInUsd + signed - following).abs() <= tol
    running = signed.groupby(keys).cumsum()
    flags = match_positions(d, signed)
    full = d.sizeInUsd <= 0.01
    first = d.groupby(KEY, sort=False).cumcount() == 0
    no_zero = first & ((d.sizeInUsd - signed).abs() > tol)
    flat = full & ~flags.beside
    episode = flat.groupby(keys).cumsum() - flat.astype(int)
    by = [*keys, episode]
    mixed = (flags.beside | flags.unmatched).groupby(by).transform("any")
    starts = d.groupby(by, sort=False).cumcount() == 0
    month = pd.to_datetime(d.timestamp, unit="s").dt.strftime("%Y-%m")
    print(
        "changes that continue no known position, by month",
        flags.unmatched.groupby(month).sum().to_dict(),
    )
    when = period(d.timestamp)
    for name in PERIODS:
        m = when == name
        print(f"-- {name}")
        for column in ("sizeDeltaUsd", "sizeInUsd", "executionPrice", "sizeDeltaInTokens"):
            zero = int((d[column][m] == 0).sum())
            print(column, "zero", zero, zero / m.sum(), "negative", int((d[column][m] < 0).sum()))
        print("decreases with size 0 after", full[m & ~up].mean())
        print("after-change reading holds", after_holds[m].mean())
        print("before-change reading holds", before_holds[m & following.notna()].mean())
        low = running[m] < -1
        groups = d[m].groupby(KEY, sort=False).ngroups
        low_groups = d[m][low].groupby(KEY).ngroups
        print(
            "running sum below -1: rows",
            int(low.sum()),
            low.mean(),
            "groups",
            low_groups,
            "of",
            groups,
        )
        off = full & (running.abs() > 1)
        print(
            "full closes",
            int(full[m].sum()),
            "running sum not zero",
            int(off[m].sum()),
            off[m].sum() / full[m].sum(),
        )
        single = off & ~flags.beside
        print(
            "  of these with no second position",
            int(single[m].sum()),
            single[m].sum() / full[m].sum(),
        )
        unmatched = int(flags.unmatched[m].sum())
        print("continue no known position", unmatched, unmatched / m.sum())
        print("groups first seen here that do not start from zero", int(no_zero[m].sum()))
        print("changes with a second position open", flags.beside[m].mean())
        print(
            "episodes starting here with two or a break",
            mixed[m & starts].mean(),
            "of",
            int(starts[m].sum()),
        )
        print(
            "rows in such episodes",
            mixed[m].mean(),
            "size",
            d.sizeDeltaUsd[m & mixed].sum() / d.sizeDeltaUsd[m].sum(),
        )
        any_group = mixed[m].groupby([k[m] for k in keys]).transform("any")
        print(
            "groups with any",
            any_group.groupby([k[m] for k in keys]).first().mean(),
            "their rows",
            any_group.mean(),
        )
        end = (
            pd.DataFrame({"run": running[m], "size": d.sizeInUsd[m]})
            .groupby([k[m] for k in keys])
            .last()
        )
        print(
            "open at the end by running sum",
            (end.run.abs() > 1).mean(),
            "by stated size",
            (end["size"] > 0.01).mean(),
        )


def names(path):
    listed = json.loads(Path(path).read_text())
    listed = listed if isinstance(listed, list) else listed["markets"]
    return {m["marketTokenAddress"].lower(): m["symbol"].split("/")[0] for m in listed}


def bars(pair):
    """5-minute bars of a perpetual, months to November 2026 only."""
    parts = []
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
    ms = out.open.where(out.open < 1e14, out.open // 1000)
    return out.set_index((ms // 300_000).astype(np.int64))[["high", "low", "close"]]


def prices(d, frozen, symbol):
    print("\n== 3. prices against Binance, frozen list", len(frozen), "markets")
    contract = d.market.map(frozen)
    slot = d.timestamp // 300
    close, high, low = (np.full(len(d), np.nan) for _ in range(3))
    early, late = close.copy(), close.copy()
    for pair, rows in d.groupby(contract).indices.items():
        b = bars(pair)
        if b is None:
            continue
        at = slot.to_numpy()[rows]
        found = b.reindex(at)
        close[rows], high[rows], low[rows] = found.close, found.high, found.low
        early[rows], late[rows] = b.close.reindex(at - 12), b.close.reindex(at + 12)
    close = pd.Series(close, index=d.index)
    # dollars per smallest unit times 1e30; the decimals are one power of ten a market
    raw = d.executionPrice.where(d.executionPrice > 0) / 1e30
    power = np.log10(close / raw).groupby(d.market).median().round()
    price = raw * 10 ** d.market.map(power)
    gap = (price / close - 1).abs() * 1e4
    ok = gap.notna()
    outside = ((price < low) | (price > high)).where(ok)
    when = period(d.timestamp)
    total = d.sizeDeltaUsd.groupby(when).sum()
    print("size, billion", (total / 1e9).round(2).to_dict())
    for name in PERIODS:
        m = when == name
        g = gap[m]
        print(
            f"-- {name}: listed rows {int(contract[m].notna().sum())} compared {int(g.count())}"
            f" contracts {contract[m & ok].nunique()}"
        )
        print("median bp", g.median(), "p95", g.quantile(0.95), "p99", g.quantile(0.99))
        print(
            "outside low-high",
            outside[m].mean(),
            "over 100 bp",
            (g.dropna() > 100).mean(),
            "over 500 bp",
            int((g > 500).sum()),
        )
        for other, label in ((early, "earlier"), (late, "later")):
            shifted = (price / pd.Series(other, index=d.index) - 1).abs() * 1e4
            print("median bp against the bar one hour", label, shifted[m].median())
        stale = (price.groupby(d.market).diff() == 0) & (d.timestamp.groupby(d.market).diff() > 0)
        print("price equal to the previous one at another time", stale[m].mean())

        missing = m & contract.notna() & close.isna()
        part = d.sizeDeltaUsd[missing].groupby(contract[missing]).sum() / total[name]
        print("no bar: rows", int(missing.sum()), "share of size", part.sum())
        for pair, share in part.sort_values(ascending=False).items():
            here = missing & (contract == pair)
            span = pd.to_datetime(d.timestamp[here].agg(["min", "max"]), unit="s").dt.date
            print(
                f"   no bar {pair} rows {int(here.sum())} of {int((m & (contract == pair)).sum())}"
                f" share of size {share:.6f} from {span['min']} to {span['max']}"
            )
        outer = m & contract.isna()
        part = (
            d.sizeDeltaUsd[outer].groupby(d.market[outer].map(symbol).fillna("unknown")).sum()
            / total[name]
        )
        print(
            "== 4. not in the frozen list: markets",
            d.market[outer].nunique(),
            "rows",
            outer.sum() / m.sum(),
            "share of size",
            part.sum(),
        )
        print("  ", part.sort_values(ascending=False).head(15).round(5).to_dict())
        print(
            "  not in today's list: size share",
            d.sizeDeltaUsd[m & d.market.map(symbol).isna()].sum() / total[name],
        )

    month = pd.to_datetime(d.timestamp, unit="s").dt.strftime("%Y-%m")
    for label, by in (("year", when), ("month", month)):
        t = gap[ok].groupby([contract[ok], by[ok]]).agg(["count", "median"])
        print(f"markets with median gap over 500 bp by {label}:")
        print(t[t["median"] > 500].round(1).to_string())
        t = t[(t["count"] >= 20) & (t["median"] > 100)]
        print(f"over 100 bp by {label}, 20 changes or more:")
        print(t.round(1).to_string())
    t = gap[ok].groupby([contract[ok], when[ok]]).median().unstack()
    n = gap[ok].groupby([contract[ok], when[ok]]).count().unstack()
    print("median bp by contract and year\n", t.round(1).to_string())
    print("changes compared by contract and year\n", n.to_string())


def accounts(d):
    print("\n== 5. accounts by the period first seen")
    when = period(d.timestamp)
    first = when.groupby(d.account).transform("first")
    for name in PERIODS[1:]:
        m = when == name
        t = pd.DataFrame({"first": first[m], "account": d.account[m]}).groupby("first").account
        print(name, "rows", t.size().to_dict(), "accounts", t.nunique().to_dict())


def main():
    d = load()
    coverage(d)
    sizes(d)
    symbol = names(sys.argv[1])
    listed = pd.read_csv(sys.argv[2])
    prices(d, dict(zip(listed.market.str.lower(), listed.contract, strict=True)), symbol)
    accounts(d)


if __name__ == "__main__":
    sys.exit(main())
