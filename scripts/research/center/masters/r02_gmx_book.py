"""Step 1b of `ma_gmx_accounts`: holding times, orders and SCATTER of a follower's book, no result.

The followed accounts are drawn at RANDOM among those busy in the month before. Returns are centred
within each month before anything is measured, their mean is never printed. Binance hourly prices of
the development tables, which end in 2024. Prints statistics over many accounts only.
"""

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/crypto_base/dev"
START = pd.Timestamp("2023-08-01")
FIRST, LAST = pd.Period("2023-10", "M"), pd.Period("2024-12", "M")
CAPITAL, SMALLEST = 25_000, 50  # dollars; smaller changes of a coin are not traded
DRAWS, SEED = 60, 20261229
DELAYS = [1, 2, 24]  # whole hours after the hour in which the account traded


def load(folder, markets):
    book = pd.read_parquet(Path(folder) / "PositionChange.parquet")
    book["size"] = book.sizeDeltaUsd.astype(float) / 1e30
    book["when"] = pd.to_datetime(book.timestamp, unit="s")
    book["month"] = book.when.dt.to_period("M")
    book["up"] = book.type == "increase"
    names = {m["marketTokenAddress"].lower(): m["symbol"].split("/")[0] for m in markets}
    book["coin"] = book.market.str.lower().map(names)
    book = book.sort_values("timestamp", kind="stable")
    book["signed"] = book["size"] * np.where(book.up, 1, -1)
    open_now = book.groupby(["account", "market", "isLong"])["signed"].cumsum()
    book["left"] = open_now.where(open_now > 1, 0.0)
    return book


def holding(book, dead):
    """Life of a position from zero to zero, by account, market and side."""
    keys = ["account", "market", "isLong"]
    ended = (book.left == 0) & ~book.up
    life = ended.groupby([book[k] for k in keys]).transform(
        lambda s: s.shift(fill_value=False).cumsum()
    )
    whole = (
        book.assign(life=life, ended=ended)
        .groupby([*keys, "life"])
        .agg(
            first=("when", "first"),
            last=("when", "last"),
            ended=("ended", "last"),
            size=("left", "max"),
            month=("month", "last"),
        )
    )
    done = whole[whole.ended & (whole["size"] > 0)]
    hours = (done["last"] - done["first"]).dt.total_seconds() / 3600
    print("closed positions", len(done), "still open at the end", int((~whole.ended).sum()))
    for name, part in (("all", done["size"] > 0), ("1,000 dollars and more", done["size"] >= 1000)):
        h = hours[part]
        limits = {"5 min": 1 / 12, "1 h": 1, "2 h": 2, "24 h": 24, "7 days": 168}
        text = {k: round(float((h < v).mean()), 2) for k, v in limits.items()}
        print(
            " ",
            name,
            len(h),
            "| middle life, hours",
            round(h.median(), 1),
            "| share ended within",
            text,
        )
    print(
        "liquidations", len(dead), "=", round(len(dead) / len(done), 3), "of the closed positions"
    )
    size = dead.sizeDeltaUsd.astype(float) / 1e30
    large = int((size >= 1000).sum())
    print("  of 1,000 dollars and more", large, "=", round(large / (done["size"] >= 1000).sum(), 3))


def prices():
    coins = pd.read_csv(STORE / "coins.csv")
    coins = coins[coins.market == "um"].reset_index(drop=True)
    close = np.load(STORE / "um_60/close.npy", mmap_mode="r")
    times = pd.date_range(end="2025-01-01", periods=close.shape[1], freq="h")
    keep = times >= START
    latest = coins.sort_values("first").groupby("asset").tail(1).sort_index()  # after a token swap
    table = np.array(close[latest.index][:, keep]).T
    return pd.DataFrame(table, index=times[keep], columns=list(latest.asset))


def weights(part, hours):
    """Share of the stake in each coin at each full hour: signed, gross one while in the market."""
    part = part.assign(side=np.where(part.isLong, 1, -1))
    table = {}
    for (coin, _, side), g in part.groupby(["coin", "market", "side"]):
        at = g.groupby(g.when.dt.ceil("h")).left.last()
        table.setdefault(coin, []).append(side * at.reindex(hours, method="ffill").fillna(0.0))
    net = pd.DataFrame({c: sum(v) for c, v in table.items()})
    gross = net.abs().sum(axis=1)
    return net.div(gross.where(gross > 0), axis=0).fillna(0.0)


def main(folder, markets_file):
    book = load(folder, json.loads(Path(markets_file).read_text()))
    dead = pd.read_parquet(Path(folder) / "TradeAction.parquet")
    print("accounts", book.account.nunique(), "changes", len(book))
    print(
        "market without a name today, share of volume",
        round(book["size"][book.coin.isna()].sum() / book["size"].sum(), 3),
    )
    holding(book, dead)

    month = (
        book.groupby(["month", "account"])
        .agg(closes=("up", lambda u: int((~u).sum())), volume=("size", "sum"))
        .reset_index()
    )
    busy = month[(month.closes >= 5) & (month.volume >= 1e4)]
    count = busy.groupby("month").size()
    print(
        "busy accounts in the sample a month",
        count.groupby(count.index.year).mean().round(0).to_dict(),
    )

    price = prices()
    known = {}
    for c in book.coin.dropna().unique():
        plain = c[1:] if c.startswith("k") else c
        known[c] = plain if plain in price.columns else None
    volume = book.groupby("coin")["size"].sum()
    print(
        "share of volume in BTC and ETH",
        round(volume.reindex(["BTC", "ETH"]).sum() / volume.sum(), 2),
        "| coins without a price",
        round(volume[[c for c in volume.index if not known[c]]].sum() / volume.sum(), 3),
    )
    book = book[book.coin.map(known).notna()].assign(coin=lambda b: b.coin.map(known))
    used = sorted(book.coin.unique())
    change = price[used].pct_change(fill_method=None).fillna(0.0).clip(-0.9, 3)
    hours = price.index
    cache, rng = {}, np.random.default_rng(SEED)
    pools = {
        m: busy[busy.month == m - 1].account.to_numpy()
        for m in pd.period_range(FIRST, LAST, freq="M")
    }
    print(
        "pool to draw from, smallest and largest month",
        min(map(len, pools.values())),
        max(map(len, pools.values())),
    )
    by_account = dict(tuple(book.groupby("account")))
    bitcoin = change["BTC"]

    for many in (10, 30):
        out = []
        for _ in range(DRAWS):
            total = np.zeros((len(hours), len(used)))
            for m, pool in pools.items():
                rows = np.flatnonzero((hours >= m.start_time) & (hours <= m.end_time))
                for a in rng.choice(pool, min(many, len(pool)), replace=False):
                    if a not in cache:
                        got = (
                            weights(by_account[a], hours)
                            if a in by_account
                            else pd.DataFrame(index=hours)
                        )
                        cache[a] = (
                            np.array([used.index(c) for c in got.columns], dtype=int),
                            got.to_numpy(dtype=np.float32),
                        )
                    where, w = cache[a]
                    if len(where):
                        total[np.ix_(rows, where)] += w[rows] / min(many, len(pool))
            held = np.zeros_like(
                total
            )  # what the follower holds: changes under the smallest order wait
            now = np.zeros(len(used))
            orders = np.zeros(len(hours))
            traded = np.zeros(len(hours))
            for t in range(len(hours)):
                step = total[t] - now
                go = (np.abs(step) * CAPITAL >= SMALLEST) | ((total[t] == 0) & (now != 0))
                orders[t], traded[t] = go.sum(), np.abs(step[go]).sum()
                now = np.where(go, total[t], now)
                held[t] = now
            live = (hours >= FIRST.start_time) & (hours <= LAST.end_time)
            days = live.sum() / 24
            line = {
                "orders a day": orders[live].sum() / days,
                "traded a day, share of account": traded[live].sum() / days,
                "gross": np.abs(held[live]).sum(axis=1).mean(),
            }
            for delay in DELAYS:
                late = np.vstack([np.zeros((delay + 1, len(used))), held[: -delay - 1]])
                gain = pd.Series((late * change.to_numpy()).sum(axis=1), index=hours)[live]
                day = pd.DataFrame({"book": gain, "btc": bitcoin[live]}).resample("D").sum()
                day = day - day.groupby(day.index.to_period("M")).transform("mean")
                slope = (day.book * day.btc).sum() / (day.btc**2).sum()
                rest = day.book - slope * day.btc
                line[f"swing a year, {delay} h"] = day.book.std() * 365**0.5
                line[f"swing without bitcoin, {delay} h"] = rest.std() * 365**0.5
            out.append(line)
        out = pd.DataFrame(out)
        print(f"\nbook of {many} accounts drawn at random, {DRAWS} draws: middle, 10 and 90 in 100")
        print(out.quantile([0.5, 0.1, 0.9]).T.round(3).to_string())


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
