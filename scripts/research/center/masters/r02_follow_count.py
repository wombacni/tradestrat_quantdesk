"""Before the plan of `ma_gmx_follow`: who could be followed, orders, cost and SCATTER. No result.

Reads the position changes to 31 December 2024 and Binance 5-minute closes and funding of the same
months; files of later months are refused by name. Books are drawn at RANDOM from the eligible
accounts. Returns are centred within each month before they are measured, no mean is printed, and
nothing that links past and later gain is computed. Statistics over many accounts only.
"""

import heapq
import io
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
RAW = STORE / "ext/crypto_archive/raw/data/futures/um/monthly"
FIRST, LAST = pd.Period("2023-08", "M"), pd.Period("2024-12", "M")
MONTHS = pd.period_range(FIRST, LAST, freq="M")
JUDGED = pd.period_range("2023-10", LAST, freq="M")
STEP = 300  # seconds of a bar
WAIT = 60  # seconds between an account's fill and the earliest close at which the follower fills
CAPITAL, SMALLEST = 25_000, 100
FEE, NARROW, WIDE = 5e-4, 1e-4, 4e-4  # half-spreads: BTC, ETH and SOL; all other coins
LONGEST = 30 * 86400 // STEP  # a position is held at most 30 days
LEAST = {"all": 0, "2 h": 2, "12 h": 12, "24 h": 24}
DAY = 86400 // STEP
DRAWS = 12
STAKE = 0.05  # of the account for each followed account
FULL = None  # running sum of the coins' changes, set in main
BEGIN = int(FIRST.start_time.timestamp())
BARS = (
    int(((LAST + 1).start_time.timestamp() - BEGIN) // STEP) + 1
)  # close of bar k = BEGIN + k*STEP


def symbols(markets_file):
    """Market address to Binance contract, from the frozen list."""
    t = pd.read_csv(markets_file)
    return dict(zip(t.market, t.contract, strict=True))


def one(kind, pair, month):
    if month > LAST:
        raise SystemExit("locked month")
    middle = "/5m/" if kind == "klines" else "/"
    tag = "5m" if kind == "klines" else "fundingRate"
    path = RAW / f"{kind}/{pair}{middle}{pair}-{tag}-{month}.zip"
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    head = 0 if raw[:1].isalpha() else None
    return pd.read_csv(io.BytesIO(raw), header=head)


def prices(pairs):
    close = np.full((BARS, len(pairs)), np.nan)
    paid = np.zeros((BARS, len(pairs)))  # funding rate booked at the bar's close
    for j, pair in enumerate(pairs):
        for month in MONTHS:
            t = one("klines", pair, month)
            if t is not None:
                k = (t.iloc[:, 0].to_numpy() // 1000 - BEGIN) // STEP + 1
                ok = (k >= 0) & (k < BARS)
                close[k[ok], j] = t.iloc[:, 4].to_numpy()[ok]
            f = one("fundingRate", pair, month)
            if f is not None:
                k = np.rint((f.iloc[:, 0].to_numpy() / 1000 - BEGIN) / STEP).astype(int)
                ok = (k >= 0) & (k < BARS)
                np.add.at(paid[:, j], k[ok], f.iloc[:, 2].to_numpy()[ok])
    known = pd.DataFrame(close).ffill().to_numpy()
    return known, paid


def changes(folder, pair_of, pairs):
    book = pd.concat([pd.read_parquet(p) for p in sorted(Path(folder).glob("changes_*.parquet"))])
    book = book.sort_values(["timestamp", "block"], kind="stable").reset_index(drop=True)
    book["month"] = pd.to_datetime(book.timestamp, unit="s").dt.to_period("M")
    up = (book.type == "increase").to_numpy()
    signed = book.sizeDeltaUsd * np.where(up, 1, -1)
    group = book.groupby(["account", "market", "isLong"]).ngroup().to_numpy()
    book["left"] = running(group, signed.to_numpy())
    book["up"] = up
    book["coin"] = book.market.map(pair_of).map({p: i for i, p in enumerate(pairs)})
    book["bar"] = -(-(book.timestamp + WAIT - BEGIN) // STEP)  # first close at least WAIT later
    return book


def running(group, signed):
    """Open size after each change: never below zero, zero under 1 dollar or 1% of its largest."""
    size, top = np.zeros(group.max() + 1), np.zeros(group.max() + 1)
    out = np.zeros(len(group))
    for n, (g, v) in enumerate(zip(group.tolist(), signed.tolist(), strict=True)):
        now = max(size[g] + v, 0.0)
        top[g] = max(top[g], now)
        if v < 0 and now < max(1.0, 0.01 * top[g]):
            now = 0.0
        if now == 0.0:
            top[g] = 0.0
        size[g] = out[n] = now
    return out


def lives(book):
    """Closed positions, zero to zero: account, month of the end, hours."""
    keys = ["account", "market", "isLong"]
    zero = (book.left == 0) & ~book.up
    done = zero.groupby([book[k] for k in keys]).cumsum() - zero.astype(int)
    t = (
        book.assign(zero=zero, life=done)
        .groupby([*keys, "life"])
        .agg(
            start=("timestamp", "first"),
            end=("timestamp", "last"),
            zero=("zero", "last"),
            top=("left", "max"),
            month=("month", "last"),
        )
    )
    t = t[t.zero & (t.top > 0)].reset_index()
    t["hours"] = (t.end - t.start) / 3600
    return t[["account", "month", "hours", "start", "end"]]


def trades(book):
    """What a follower does for each position of each account: bars of entry and exit.

    In at the first close at least WAIT after the account opened from zero, out at the first close
    at least WAIT after it had cut the position below half of its largest size so far.
    """
    keys = ["account", "market", "isLong"]
    zero = (book.left == 0) & ~book.up
    done = zero.groupby([book[k] for k in keys]).cumsum() - zero.astype(int)
    t = book[["account", "market", "isLong", "left", "bar", "coin", "timestamp"]].assign(life=done)
    by = [*keys, "life"]
    t["top"] = t.groupby(by).left.cummax()
    first = t.groupby(by).agg(
        coin=("coin", "first"),
        entry=("bar", "first"),
        top=("top", "max"),
        start=("timestamp", "first"),
    )
    out = t[t.left < t.top / 2].groupby(by).bar.first()
    first["exit"] = out.reindex(first.index).fillna(BARS - 1).astype(int)
    first = first[(first.top > 0)].reset_index()
    first["exit"] = np.minimum(first.exit, first.entry + LONGEST).clip(upper=BARS - 1)
    first["sign"] = np.where(first.isLong, 1, -1)
    first = first[first.coin.notna() & (first.exit > first.entry)]
    return first.astype({"coin": int}).sort_values("entry", kind="stable")


def usual_places(t, bar):
    """Usual number of positions open at once when one is opened, six months before a bar."""
    past = t[(t.entry < bar) & (t.entry >= bar - 183 * DAY)]
    if past.empty:
        return 1
    a, b = past.entry.to_numpy(), past.exit.to_numpy()
    open_now = ((a[None, :] <= a[:, None]) & (b[None, :] > a[:, None])).sum(axis=1)
    return max(1, int(np.ceil(np.median(open_now))))


def edge(period):
    return int(period.start_time.timestamp() - BEGIN) // STEP


def seated(t):
    """Positions of one account that a follower takes, with their share of its stake.

    One list, made forward in time: places of the month of entry, open positions keep theirs.
    """
    places = {m: usual_places(t, edge(m)) for m in MONTHS}
    month = np.searchsorted([edge(m) for m in MONTHS], t.entry.to_numpy(), side="right") - 1
    ends, shares = [], np.zeros(len(t))
    for n, (a, b, m) in enumerate(zip(t.entry, t.exit, month, strict=True)):
        ends = [(e, w) for e, w in ends if e > a]
        free = places[MONTHS[m]]
        if len(ends) < free and sum(w for _, w in ends) + 1 / free <= 1 + 1e-9:
            ends.append((b, 1 / free))
            shares[n] = 1 / free
    kept = t[shares > 0]
    return kept.assign(share=kept.sign * shares[shares > 0]) if len(kept) else None


def own_lead(p, runs, narrow):
    """Daily net lead of the follower of one account over its own usual weights, stake one."""
    days, coins = runs.shape[0] - 1, runs.shape[1]
    held, gain = np.zeros((days, coins)), np.zeros(days)
    for a, b, c, w in zip(p.entry, p.exit, p.coin, p.share, strict=True):
        price = np.r_[a, np.arange(a // DAY + 1, (b - 1) // DAY + 1) * DAY, b]
        d = price[:-1] // DAY
        held[d, c] += w * np.diff(price) / DAY
        gain[d] += w * np.diff(FULL[price, c])
        fee = abs(w) * (FEE + (NARROW if narrow[c] else WIDE))
        gain[a // DAY] -= fee
        gain[min(b // DAY, days - 1)] -= fee
    run = np.vstack([np.zeros((1, coins)), np.cumsum(held, axis=0)])
    low = np.maximum(np.arange(days) - 28, 0)
    usual = (run[np.arange(days)] - run[low]) / 28
    return gain - (usual * np.diff(runs, axis=0)).sum(axis=1), np.abs(held).sum(axis=1) > 0


def book_of(chosen, by_account, change, narrow):
    """One book: chosen[m] lists accounts; positions opened in month m are followed to their end."""
    coins = change.shape[1]
    step = np.zeros((BARS + 1, coins))
    parts = []
    for m, accounts in chosen.items():
        first, last = edge(m), edge(m + 1)
        for a in accounts:
            p = by_account[a]
            parts.append(p[(p.entry >= first) & (p.entry < last)])
    every = pd.concat(parts).sort_values("entry", kind="stable")
    ends, full, missed = [], 0.0, 0
    for a, b, c, w in zip(every.entry, every.exit, every.coin, every.share, strict=True):
        while ends and ends[0][0] <= a:
            full -= heapq.heappop(ends)[1]
        if full + abs(w) * STAKE > 1 + 1e-9:
            missed += 1
            continue
        heapq.heappush(ends, (b, abs(w) * STAKE))
        full += abs(w) * STAKE
        step[a, c] += w * STAKE
        step[b, c] -= w * STAKE
    target = np.cumsum(step[:-1], axis=0)
    move_bar = np.flatnonzero(np.abs(step[:-1]).sum(axis=1) > 1e-12)
    filled = np.zeros_like(target)
    now, orders, traded, cost = np.zeros(coins), 0, 0.0, np.zeros(BARS)
    for k in move_bar:
        move = target[k] - now
        go = np.abs(move) * CAPITAL >= SMALLEST
        orders += int(go.sum())
        traded += float(np.abs(move[go]).sum())
        cost[k] = (np.abs(move) * go * (FEE + np.where(narrow, NARROW, WIDE))).sum()
        filled[k] = np.where(go, move, 0.0)
        now = now + filled[k]
    held = np.cumsum(filled, axis=0)
    start = edge(JUDGED[0])
    gain = (held[:-1] * change[1:]).sum(axis=1)[start:]
    days = len(gain) // DAY
    run = np.vstack([np.zeros((1, coins)), np.cumsum(held, axis=0)])
    usual = np.zeros(days)
    each = change[1:][start:].reshape(days, DAY, coins).sum(axis=1)
    for d in range(days):
        k = start + d * DAY
        low = max(start, k - 28 * DAY)
        if k > low:
            usual[d] = ((run[k] - run[low]) / (k - low) * each[d]).sum()
    gain = gain.reshape(days, DAY).sum(axis=1)
    live = held[start:]
    return (
        dict(
            orders=orders / days,
            traded=traded / days,
            cost=cost.sum() / days * 365,
            gross=np.abs(live).sum(axis=1).mean(),
            most=np.abs(live).sum(axis=1).max(),
            net=live.sum(axis=1).mean(),
        ),
        gain,
        gain - usual,
    )


def centred(v):
    day = pd.period_range(JUDGED[0].start_time, periods=len(v), freq="D")
    month = day.asfreq("M")
    v = pd.Series(v)
    v = v - v.groupby(np.asarray(month.astype(str))).transform("mean")
    return v.to_numpy()


def error(v):
    """Error of a yearly figure over the 15 months, by whole weeks (days inside a week added)."""
    v = v[: len(v) // 7 * 7].reshape(-1, 7).sum(axis=1)
    return float(np.sqrt((v**2).sum()) / (len(v) * 7) * 365)


def main(folder, markets_file):
    pair_of = symbols(markets_file)
    pairs = sorted({p for p in pair_of.values() if p})
    book = changes(folder, pair_of, pairs)
    book = book[book.month.isin(MONTHS)]
    share = book.sizeDeltaUsd[book.coin.isna()].sum() / book.sizeDeltaUsd.sum()
    print("changes", len(book), "accounts", book.account.nunique())
    print("volume in coins without a contract at Binance", round(share, 4))
    life = lives(book)
    print("closed positions", len(life), "middle life h", round(life.hours.median(), 1))

    month = (
        book.groupby(["month", "account"])
        .agg(closes=("up", lambda u: int((~u).sum())), volume=("sizeDeltaUsd", "sum"))
        .reset_index()
    )
    busy = month[(month.closes >= 5) & (month.volume >= 1e4)]
    pools = {}
    for m in JUDGED:
        now = set(busy[busy.month == m - 1].account)
        past = life[(life.month < m) & (life.month >= m - 6) & life.account.isin(now)]
        g = past.groupby("account").hours.agg(["size", "median"])
        g = g[g["size"] >= 5]
        for name, least in LEAST.items():
            pools[name, m] = g.index[g["median"] >= least].to_numpy()
    table = pd.DataFrame({n: {m: len(pools[n, m]) for m in JUDGED} for n in LEAST})
    print("eligible accounts by least middle holding time of the last six months:")
    print(table.to_string())

    # one person with many accounts: openings within ten seconds of another eligible account
    copy = []
    for m in JUDGED[2::4]:
        pool = pools["12 h", m]
        t = life[life.account.isin(pool) & (life.month >= m - 6) & (life.month < m)]
        t = t.sort_values("start")
        s = t.start.to_numpy()
        near = np.zeros(len(t), dtype=bool)
        a = t.account.to_numpy()
        for shift in (1, 2, 3):
            hit = (np.abs(s[shift:] - s[:-shift]) <= 10) & (a[shift:] != a[:-shift])
            near[shift:] |= hit
            near[:-shift] |= hit
        copy.append(float((t.assign(near=near).groupby("account").near.mean() >= 0.5).mean()))
    print(
        "eligible (12 h) accounts with half their openings within 10 s of another's:",
        np.round(copy, 3),
    )

    all_trades = trades(book)
    wanted = set().union(*(set(v) for v in pools.values()))
    raw = {a: g for a, g in all_trades[all_trades.account.isin(wanted)].groupby("account")}
    by_account = {a: p for a, g in raw.items() if (p := seated(g)) is not None}
    close, paid = prices(pairs)
    change = np.zeros_like(close)
    change[1:] = np.nan_to_num(close[1:] / close[:-1] - 1 - paid[1:])
    narrow = np.array([p in ("BTCUSDT", "ETHUSDT", "SOLUSDT") for p in pairs])
    print("coins", len(pairs), "bars", BARS)
    global FULL
    FULL = np.cumsum(change, axis=0)
    runs = FULL[::DAY]
    lead = {}
    for a in set().union(*(set(pools["12 h", m]) for m in JUDGED)) & set(by_account):
        lead[a] = own_lead(by_account[a], runs, narrow)
    # Scatter of a month's rank correlation between a trait that is NOT past gain and the lead
    found = {"dealt at random": [], "share of longs": [], "middle holding time": [], "volume": []}
    rng = np.random.default_rng(20261229)
    active, spread, top = [], [], {}
    volume = busy.set_index(["month", "account"]).volume
    for m in JUDGED:
        pool = [a for a in pools["12 h", m] if a in lead]
        d = slice(edge(m) // DAY, edge(m + 1) // DAY)
        y = pd.Series({a: lead[a][0][d].sum() for a in pool})
        active.append(np.mean([lead[a][1][d].any() for a in pool]))
        spread.append((y - y.mean()).std())
        past = {a: raw[a][raw[a].entry < edge(m)] for a in pool}
        traits = {
            "dealt at random": pd.Series(rng.random(len(pool)), index=pool),
            "share of longs": pd.Series({a: (t.sign > 0).mean() for a, t in past.items()}),
            "middle holding time": pd.Series(
                {a: (t.exit - t.entry).median() for a, t in past.items()}
            ),
            "volume": pd.Series({a: volume[m - 1, a] for a in pool}),
        }
        for name, x in traits.items():
            found[name].append(x.corr(y, method="spearman"))
            for way, order in (("most", -x), ("least", x)):
                best = order.sort_values(kind="stable").index[:50]
                gap = y[best].mean() - y.drop(best).mean()
                top.setdefault(f"{name}, {way}", []).append(gap)
    print(
        "chosen month: share of the pool that opens or holds anything",
        np.mean(active).round(2),
        "| scatter of a month's lead between accounts",
        np.mean(spread).round(3),
    )
    for name, v in found.items():
        print(
            "  scatter of the monthly rank correlation,", name, round(float(np.std(v, ddof=1)), 3)
        )

    print("scatter of a month's gap: mean lead of fifty accounts less that of the rest of the pool")
    for name, v in top.items():
        print(" ", name, round(float(np.std(v, ddof=1)), 4))

    if len(sys.argv) < 4:
        return
    series = {}
    for form in ("all", "12 h", "24 h"):
        for many in (25, 50, 100):
            out = []
            for _ in range(DRAWS):
                chosen = {}
                for m in JUDGED:
                    pool = np.array([a for a in pools[form, m] if a in by_account])
                    chosen[m] = rng.choice(pool, min(many, len(pool)), replace=False)
                line, gain, over = book_of(chosen, by_account, change, narrow)
                for name, v in (("book", centred(gain)), ("lead", centred(over))):
                    line[f"swing {name}"] = v.std() * 365**0.5
                    line[f"error {name}"] = error(v)
                series.setdefault((form, many), []).append((centred(gain), centred(over)))
                out.append(line)
            mid = pd.DataFrame(out).median().round(3).to_dict()
            print(form, many, mid, flush=True)
    np.save(Path(sys.argv[3]), np.array(series["12 h", 50]))  # centred, for the chances


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
