"""Checker's own rebuild of the plan ma_gmx_follow: step A, step B and the read.

Prints statistics over many accounts only; writes no table by account. Without "read" it opens no
file of 2025 or 2026; it never opens one of December 2026. Run through
scripts/research_center.py run -- python <this file> [names of mends | stepb | read].

With no argument it gives the step A figures saved before the department's were opened. Each mend
below is a place where the second comparison showed two readings; "all" switches every one on.
  peak     the largest size is looked at after each block, not inside it
  together openings on one bar are all counted as open when the places are measured
  month    the places of a position go by the month of the account's block, not of our entry bar
  weights  a day's mean weight is over the closes 00:00 to 23:55, the time the position is held
  funding  funding in the usual weights is valued at the price of the stamp
"stepb" builds the book of section 5, "read" that of section 6; both with every mend on.
CHECK_DAILY names a file for the book's days.

A contract has no bar where it did not trade for more than a day (readings 7 and 17): nothing is
opened there, and a position held into such a stretch closes at the last traded close.
"""

from __future__ import annotations

import csv
import io
import json
import os
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import t as student

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
ARCHIVE = STORE / "crypto_archive/raw/data/futures/um/monthly"
READ = "read" in sys.argv[1:]
# no other file is opened
MONTHS = [str(p) for p in pd.period_range("2023-08", "2026-11" if READ else "2024-12", freq="M")]
BASE = int(pd.Timestamp("2023-08-01").timestamp())
AFTER = pd.Timestamp("2026-12-01" if READ else "2025-01-01")
END = int(AFTER.timestamp())
BARS = (END - BASE) // 300
DAYS = BARS // 288
TEST = [pd.Timestamp(f"{m}-01") for m in MONTHS if m >= "2023-10"] + [AFTER]
FEE = 5e-4
NAMES = {"peak", "together", "month", "weights", "funding"}
STEP_B = "stepb" in sys.argv[1:]
MEND = NAMES if READ or STEP_B or "all" in sys.argv[1:] else NAMES & set(sys.argv[1:])
TIGHT = {"BTCUSDT", "ETHUSDT", "SOLUSDT"}
CAPITAL = 25_000.0
STAKE = 1_250.0


def day_of(ts: pd.Timestamp) -> int:
    return min(max((int(ts.timestamp()) - BASE) // 86400, 0), DAYS)


def read_zip(path: Path, columns: list[int]) -> np.ndarray | None:
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as z:
        raw = z.read(z.namelist()[0])
    skip = 0 if raw[:1].isdigit() else 1
    table = pd.read_csv(io.BytesIO(raw), header=None, skiprows=skip, usecols=columns)
    return table.to_numpy(float)


class Coin:
    """5-minute closes, their running sum, funding and the daily change of one contract."""

    def __init__(self, name: str) -> None:
        self.cost = FEE + (1e-4 if name in TIGHT else 4e-4)
        px = np.full(BARS, np.nan)
        traded = np.zeros(BARS, dtype=bool)
        rate = np.zeros(BARS)
        for m in MONTHS:
            k = read_zip(ARCHIVE / f"klines/{name}/5m/{name}-5m-{m}.zip", [0, 4, 5])
            if k is not None:
                i = (k[:, 0].astype(np.int64) // 1000 - BASE) // 300
                px[i] = k[:, 1]
                traded[i] = k[:, 2] > 0
            f = read_zip(ARCHIVE / f"fundingRate/{name}/{name}-fundingRate-{m}.zip", [0, 2])
            if f is not None:
                t = np.round(f[:, 0] / 60000).astype(np.int64) * 60
                i = (t - BASE) // 300 - 1  # the bar that ends at the stamp
                ok = (i >= 0) & (i < BARS)
                rate[i[ok]] = f[ok, 1]
        # stretches without a trade longer than a day are no bars
        dead = np.zeros(BARS, dtype=bool)
        edges = np.concatenate([[-1], np.flatnonzero(traded), [BARS]])
        for j in np.flatnonzero(np.diff(edges) > 288):
            dead[edges[j] + 1 : edges[j + 1]] = True
        self.starts = np.flatnonzero(dead & ~np.concatenate([[False], dead[:-1]]))
        px[dead] = np.nan
        rate[dead] = 0.0
        self.px = px
        self.mark = np.nan_to_num(pd.Series(px).ffill().to_numpy())
        self.cum = np.concatenate([[0.0], np.cumsum(self.mark)])
        fund = rate * self.mark
        self.fundcum = np.concatenate([[0.0], np.cumsum(fund)])
        end = self.mark[287::288]
        start = np.concatenate([[0.0], end[:-1]])
        start[1:][dead[287::288][:-1]] = 0.0  # no change across a stretch without a market
        with np.errstate(divide="ignore", invalid="ignore"):
            chg = np.where(start > 0, end / start - 1.0, 0.0)
        if "funding" in MEND:
            with np.errstate(divide="ignore", invalid="ignore"):
                paid = np.where(start > 0, fund.reshape(DAYS, 288).sum(axis=1) / start, 0.0)
            self.move = chg - paid
        else:
            self.move = chg - rate.reshape(DAYS, 288).sum(axis=1)


def load_changes() -> tuple[dict, list[str]]:
    """Changes of a size above zero, sorted by account, market, side, block, increases first."""
    cols = ["account", "block", "timestamp", "market", "isLong", "type", "sizeDeltaUsd"]
    number: dict[str, int] = {}
    parts: list[list] = []
    for m in MONTHS:
        t = pd.read_parquet(STORE / f"ma_gmx_accounts/changes_{m}.parquet", columns=cols)
        t = t[t.sizeDeltaUsd > 0]
        code, names = pd.factorize(t.market)
        local = [number.setdefault(n.lower(), len(number)) for n in names]
        parts.append([
            t.account.to_numpy(np.int64), t.block.to_numpy(np.int64),
            t.timestamp.to_numpy(np.int64), np.array(local, np.int16)[code],
            t.isLong.to_numpy(bool), t.type.str.lower().str.startswith("dec").to_numpy(bool),
            t.sizeDeltaUsd.to_numpy(float),
        ])
        del t
    keys = ["account", "block", "ts", "market", "long", "dec", "usd"]
    d = {k: np.concatenate([p[i] for p in parts]) for i, k in enumerate(keys)}
    del parts
    addresses = sorted(number)
    rank = np.zeros(len(number), np.int16)
    for i, a in enumerate(addresses):
        rank[number[a]] = i
    d["market"] = rank[d["market"]]
    order = np.lexsort((d["dec"], d["block"], d["long"], d["market"], d["account"]))
    for k in keys:
        d[k] = d[k][order]
    return d, addresses


def episodes(d: dict) -> pd.DataFrame:
    """Flat-to-flat positions by the running sum of section 2, point 2."""
    a, m, s, blk = d["account"], d["market"], d["long"], d["block"]
    n = len(a)
    group = np.ones(n, bool)
    group[1:] = (a[1:] != a[:-1]) | (m[1:] != m[:-1]) | (s[1:] != s[:-1])
    first = group.copy()
    first[1:] |= blk[1:] != blk[:-1]
    last = np.concatenate([first[1:], [True]])
    opened: list[int] = []
    exits: list[float] = []
    closes: list[float] = []
    nan = float("nan")
    pos = peak = before = less = 0.0
    cur = -1  # row of the opening of the position held
    cut = nan

    def done(close: float) -> None:
        opened.append(cur)
        exits.append(cut)
        closes.append(close)

    netted = "peak" in MEND
    step = 500_000
    for lo in range(0, n, step):
        cols = (group, first, last, d["ts"], d["dec"], d["usd"])
        rows = zip(*(c[lo : lo + step].tolist() for c in cols), strict=True)
        for j, (new, start, end, ts, dec, usd) in enumerate(rows, lo):
            if new:
                if cur >= 0:
                    done(nan)
                pos = peak = 0.0
                cur = -1
            if netted:
                if start:
                    before, less = pos, 0.0
                if dec:
                    pos -= usd
                    less += usd
                else:
                    pos += usd
            elif dec:
                pos = max(pos - usd, 0.0)
                if pos < 1.0 or pos < 0.01 * peak:
                    pos = 0.0
            else:
                if cur < 0:
                    cur, cut = j, nan
                pos += usd
                peak = max(peak, pos)  # first choice: the peak inside a block counts
            if not end:
                continue
            if netted:
                pos = max(pos, 0.0)
                if less > 0.0 and (pos < 1.0 or pos < 0.01 * max(peak, pos)):
                    pos = 0.0
                if before == 0.0 and pos > 0.0:
                    cur, cut = j, nan
                peak = max(peak, pos)
            if cur >= 0:
                if cut != cut and pos < 0.5 * peak:
                    cut = float(ts)
                if pos == 0.0:
                    done(float(ts))
                    cur = -1
            if pos == 0.0:
                peak = 0.0
    if cur >= 0:
        done(nan)
    at = np.array(opened, np.int64)
    return pd.DataFrame({
        "account": a[at], "market": m[at], "side": s[at], "open_t": d["ts"][at],
        "block": blk[at], "exit_t": np.array(exits), "close_t": np.array(closes),
    })


def fill_bar(ts: float, wait: int = 60) -> int:
    """First bar ending at least `wait` seconds after the block."""
    return int((int(ts) + wait - BASE + 299) // 300) - 1


def candidates(eps: pd.DataFrame, coins: dict, contract: list, wait: int = 60) -> list[tuple]:
    """Follower positions before places: entry bar, block, market, side, exit bar, contract."""
    out = []
    for r in eps.itertuples(index=False):
        name = contract[r.market]
        if name is None:
            continue
        coin = coins[name]
        ke = fill_bar(r.open_t, wait)
        if ke >= BARS or np.isnan(coin.px[ke]):
            continue
        kx = ke + 30 * 288
        if not pd.isna(r.exit_t):
            kx = min(kx, fill_bar(r.exit_t, wait))
        if not r.side:
            hit = np.nonzero(coin.px[ke + 1 : min(kx + 1, BARS)] >= 1.9 * coin.px[ke])[0]
            if len(hit):
                kx = min(kx, ke + 1 + int(hit[0]))
        i = np.searchsorted(coin.starts, ke, "right")
        if i < len(coin.starts):
            kx = min(kx, int(coin.starts[i]) - 1)  # last traded bar before the stretch
        if kx <= ke:
            continue
        out.append((ke, int(r.block), int(r.market), bool(r.side), kx, name, int(r.open_t)))
    out.sort()
    return out


def places_by_month(cands: list[tuple]) -> np.ndarray:
    """Places of each month from the 183 days before, followed with unlimited places."""
    opened: list[tuple[int, int]] = []
    if "together" in MEND:
        entries = np.array([c[0] for c in cands], dtype=np.int64)
        exits = np.sort(np.array([c[4] for c in cands], dtype=np.int64))
        now = np.searchsorted(entries, entries, "right") - np.searchsorted(exits, entries, "right")
        opened = list(zip(entries.tolist(), now.tolist(), strict=True))
    else:
        open_exits: list[int] = []
        for c in cands:
            open_exits = [x for x in open_exits if x > c[0]]
            open_exits.append(c[4])
            opened.append((c[0], len(open_exits)))
    res = np.ones(len(MONTHS) + 1, dtype=int)
    entry = np.array([o[0] for o in opened], np.int64)
    count = np.array([o[1] for o in opened], np.int64)
    for i, m in enumerate(MONTHS):
        first = (int(pd.Timestamp(f"{m}-01").timestamp()) - BASE) // 300  # first bar of the month
        lo, hi = np.searchsorted(entry, [first - 183 * 288, first], "left")
        if hi > lo:
            res[i] = max(1, int(np.ceil(np.median(count[lo:hi]))))
    return res


def followed(cands: list[tuple], places: np.ndarray, month_of_bar: np.ndarray) -> list[tuple]:
    open_now: list[tuple[int, float]] = []
    out = []
    for c in cands:
        ke, kx = c[0], c[4]
        open_now = [(x, s) for x, s in open_now if x > ke]
        bar = (c[6] - BASE) // 300 if "month" in MEND else ke
        p = int(places[month_of_bar[bar]])
        stake = 1.0 / p
        if len(open_now) >= p or sum(s for _, s in open_now) + stake > 1.0 + 1e-9:
            continue
        open_now.append((kx, stake))
        out.append((*c, stake))
    return out


def daily_lead(pos: list[tuple], coins: dict) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Daily lead of one follower with a stake of 1, the days that enter the score, the costs."""
    by_coin: dict[str, list] = {}
    for p in pos:
        by_coin.setdefault(p[5], []).append(p)
    pnl = np.zeros(DAYS)
    cost = np.zeros(DAYS)
    on = np.zeros(DAYS, dtype=bool)
    lead = np.zeros(DAYS)
    for name in sorted(by_coin):
        coin = coins[name]
        w = np.zeros(DAYS)
        orders: dict[int, float] = {}
        for ke, _, _, side, kx, _, _, stake in by_coin[name]:
            qty = (1.0 if side else -1.0) * stake / coin.px[ke]
            orders[ke] = orders.get(ke, 0.0) + qty
            if kx < BARS:
                orders[kx] = orders.get(kx, 0.0) - qty
            stop = min(kx, BARS - 1)
            for day in range(ke // 288, stop // 288 + 1):
                a = max(288 * day - 1, ke)
                b = min(288 * day + 287, stop)
                pnl[day] += qty * (coin.mark[b] - coin.mark[a])
                # funding at stamps held before the orders of that bar: entry < bar <= exit
                lo = max(288 * day, ke + 1)
                hi = min(288 * day + 287, stop)
                if hi >= lo:
                    pnl[day] -= qty * (coin.fundcum[hi + 1] - coin.fundcum[lo])
                on[day] = True
                if "weights" not in MEND:
                    lo = max(288 * day, ke)
                    hi = min(288 * day + 287, kx - 1, BARS - 1)
                    if hi >= lo:
                        w[day] += qty * (coin.cum[hi + 1] - coin.cum[lo]) / 288.0
            if "weights" in MEND:
                end = min(kx - 1, BARS - 1)
                for day in range((ke + 1) // 288, min((end + 1) // 288, DAYS - 1) + 1):
                    lo = max(288 * day - 1, ke)
                    hi = min(288 * day + 286, end)
                    if hi >= lo:
                        w[day] += qty * (coin.cum[hi + 1] - coin.cum[lo]) / 288.0
        for k, q in orders.items():
            cost[k // 288] += abs(q) * coin.mark[k] * coin.cost
        c = np.concatenate([[0.0], np.cumsum(w)])
        usual = (c[:DAYS] - c[np.maximum(np.arange(DAYS) - 28, 0)]) / 28.0
        usual[np.abs(usual) < 1e-12] = 0.0
        lead -= usual * coin.move
        on |= usual != 0.0
    lead += pnl - cost
    return lead, on, cost


# ------------------------------------------------------------------ the book of the 50


def month_key(ts: int) -> int:
    """Number of the calendar month of a block; August 2023 is 0."""
    t = pd.Timestamp(ts, unit="s")
    return (t.year - 2023) * 12 + t.month - 8


def book_positions(chosen: list, lists: dict, from_day: int = 0) -> tuple[list, dict]:
    """The chosen accounts' listed positions opened in the month, then the limit of 25,000.
    The counts are of positions entered from `from_day` on."""
    wanted = []
    every_at: list[int] = []
    listed_at: list[int] = []
    for i, accounts in enumerate(chosen):
        m = i + 2  # October 2023 is month number 2
        for rank, acc in enumerate(accounts):
            cands, pos, _ = lists[acc]
            mine = [p for p in pos if month_key(p[6]) == m]
            every_at += [c[0] for c in cands if month_key(c[6]) == m]
            listed_at += [p[0] for p in mine]
            # entry bar, block, rank, market, exit bar, contract, side, dollars
            wanted += [(p[0], p[1], rank, p[2], p[4], p[5], p[3], STAKE * p[7]) for p in mine]
    wanted.sort()
    open_now: list[tuple[int, float]] = []
    taken, no_room = [], 0
    for w in wanted:
        ke, kx = w[0], w[4]
        open_now = [(x, u) for x, u in open_now if x > ke]  # exits first
        if sum(u for _, u in open_now) + w[7] > CAPITAL + 1e-6:
            no_room += ke >= 288 * from_day
            continue
        open_now.append((kx, w[7]))
        taken.append(w)
    low = 288 * from_day
    opened = sum(k >= low for k in every_at)
    counts = {
        "opened": opened,
        "no_place": opened - sum(k >= low for k in listed_at),
        "no_room": int(no_room),
        "followed": sum(w[0] >= low for w in taken),
    }
    return taken, counts


def run_book(taken: list, coins: dict, cost_times: float = 1.0, close_end: bool = False) -> dict:
    """One net position a contract; an order below 100 dollars waits unless the target is zero."""
    names = sorted({w[5] for w in taken})
    where = {n: i for i, n in enumerate(names)}
    events: dict[int, list] = {}
    stake_at = np.zeros(BARS + 1)
    for ke, _, _, _, kx, name, side, usd in taken:
        if close_end:
            if ke >= BARS - 1:
                continue
            kx = min(kx, BARS - 1)  # what is open at the end is closed at the last bar
        qty = (1.0 if side else -1.0) * usd / coins[name].px[ke]
        events.setdefault(ke, []).append((where[name], qty, 1))
        stake_at[ke] += usd
        if kx < BARS:
            events.setdefault(kx, []).append((where[name], -qty, -1))
            stake_at[kx] -= usd
    target = np.zeros(len(names))
    held = np.zeros(len(names))
    number = np.zeros(len(names), dtype=int)
    after = np.zeros((len(names), BARS))  # holding after the orders of each bar
    fee = np.zeros(BARS)
    orders = np.zeros(BARS)
    since = 0
    for k in sorted(events):
        after[:, since:k] = held[:, None]
        for c, qty, step in events[k]:
            target[c] += qty
            number[c] += step
        target[number == 0] = 0.0
        for c in np.nonzero(held != target)[0]:
            coin = coins[names[c]]
            diff = target[c] - held[c]
            usd = abs(diff) * coin.mark[k]
            if target[c] == 0.0 or usd >= 100.0:
                if usd > 1e-6:
                    fee[k] += usd * coin.cost * cost_times
                    orders[k] += 1
                held[c] = target[c]
        since = k
    after[:, since:] = held[:, None]

    gross = np.zeros(BARS)
    paid = np.zeros(BARS)
    bench = np.zeros(DAYS)
    weight_abs = np.zeros(BARS)
    to_close = np.zeros(BARS)  # cost of closing everything at a bar
    for c, name in enumerate(names):
        coin = coins[name]
        before = np.concatenate([[0.0], after[c, :-1]])
        move = np.concatenate([[0.0], np.diff(coin.mark)])
        move[before == 0.0] = 0.0
        gross += before * move
        paid += before * np.diff(coin.fundcum)
        value = after[c] * coin.mark
        weight_abs += np.abs(value)
        to_close += np.abs(value) * coin.cost
        # the day's closes 00:00 to 23:55: bars 288d-1 to 288d+286
        shifted = np.concatenate([[0.0], value[:-1]])
        w = shifted.reshape(DAYS, 288).mean(axis=1) / CAPITAL
        cum = np.concatenate([[0.0], np.cumsum(w)])
        usual = (cum[:DAYS] - cum[np.maximum(np.arange(DAYS) - 28, 0)]) / 28.0
        usual[np.abs(usual) < 1e-12] = 0.0
        bench += usual * coin.move
    bar_net = gross - paid - fee
    daily = bar_net.reshape(DAYS, 288).sum(axis=1)
    return {
        "bar_net": bar_net,
        "to_close": to_close,
        "net": daily,
        "lead": daily / CAPITAL - bench,
        "bench": bench,
        "fee": fee.reshape(DAYS, 288).sum(axis=1),
        "funding": paid.reshape(DAYS, 288).sum(axis=1),
        "orders": orders.reshape(DAYS, 288).sum(axis=1),
        "stakes": np.cumsum(stake_at[:BARS]),
        "gross_net_position": weight_abs,
    }


def weekly(lead: np.ndarray, first: int, stop: int = DAYS) -> dict:
    """Whole weeks from Monday; Newey-West, 4 lags, weights 1 - l/5; one-sided p."""
    start = pd.Timestamp("2023-08-01") + pd.Timedelta(days=first)
    first += (7 - start.day_of_week) % 7
    n = (stop - first) // 7
    w = lead[first : first + 7 * n].reshape(n, 7).sum(axis=1)
    e = w - w.mean()
    s = e @ e + 2 * sum((1 - lag / 5) * (e[lag:] @ e[:-lag]) for lag in range(1, 5))
    error = np.sqrt(s) / n
    t = w.mean() / error
    return {
        "weeks": n, "a_year": w.mean() * 365 / 7, "error_a_year": error * 365 / 7,
        "t": t, "p_one_sided": float(student.sf(t, n - 1)),
    }


def figures(r: dict, first: int, stop: int = DAYS) -> dict:
    """The figures of the days from `first` up to `stop`."""
    net = r["net"][first:stop]
    days = len(net)
    year = 365 / days
    path = CAPITAL + np.concatenate([[0.0], np.cumsum(net)])
    lead = r["lead"]
    bars = slice(288 * first, 288 * stop)
    return {
        "days": days,
        "money_sum": net.sum() / CAPITAL,
        "money_a_year": net.sum() * year / CAPITAL,
        "largest_loss": float((path - np.maximum.accumulate(path)).min()) / CAPITAL,
        "swing": net.std(ddof=1) / CAPITAL * 365**0.5,
        "money_at_work_stakes": r["stakes"][bars].mean() / CAPITAL,
        "money_at_work_net_position": r["gross_net_position"][bars].mean() / CAPITAL,
        "orders_a_day": r["orders"][first:stop].sum() / days,
        "fee_and_spread_a_year": r["fee"][first:stop].sum() * year / CAPITAL,
        "funding_paid_a_year": r["funding"][first:stop].sum() * year / CAPITAL,
        "usual_weights_a_year": r["bench"][first:stop].mean() * 365,
        "lead_a_year_by_days": lead[first:stop].mean() * 365,
        "whole_weeks": weekly(lead, first, stop),
    }


def one_hour(chosen, lists, mine, coins, contract, month_of_bar, from_day=0) -> tuple[list, dict]:
    """The book one hour after the block; choice and places of the main form."""
    everyone = {a for accounts in chosen for a in accounts}
    hour: dict[int, tuple] = {}
    for acc, g in mine[mine.account.isin(everyone)].groupby("account", sort=False):
        cands = candidates(g, coins, contract, wait=3600)
        places = lists[acc][2]
        hour[acc] = (cands, followed(cands, places, month_of_bar), places)
    return book_positions(chosen, hour, from_day)


def step_b(chosen, lists, mine, coins, contract, month_of_bar) -> None:
    first, gate = day_of(pd.Timestamp("2023-10-01")), day_of(pd.Timestamp("2023-10-29"))
    taken, counts = book_positions(chosen, lists)
    main_run = run_book(taken, coins)
    taken_hour, _ = one_hour(chosen, lists, mine, coins, contract, month_of_bar)
    res = {}
    for name, r in (
        ("main", main_run),
        ("costs_twice", run_book(taken, coins, 2.0)),
        ("one_hour", run_book(taken_hour, coins)),
    ):
        res[name] = figures(r, first) | {"lead_a_year_from_29_oct": r["lead"][gate:].mean() * 365}
    res["main"] |= counts
    print(json.dumps(res, indent=1, default=float))
    save_days(main_run, first)


def save_days(r: dict, first: int) -> None:
    out = os.environ.get("CHECK_DAILY")
    if out:  # the book's daily result, no account in it
        dates = pd.date_range("2023-08-01", periods=DAYS)
        t = pd.DataFrame(
            {"date": dates, "net_usd": r["net"], "lead": r["lead"], "usual": r["bench"]}
        )
        t.iloc[first:].to_csv(out, index=False)


def loan(taken: list, coins: dict, first: int) -> dict:
    """Stakes doubled on 25,000 from `first`; all closed for good when the equity is at or below
    5% of the positions held (reading 50)."""
    doubled = [(*w[:7], 2 * w[7]) for w in taken]
    r = run_book(doubled, coins, close_end=True)
    lo = 288 * first
    equity = CAPITAL + np.cumsum(r["bar_net"][lo:])
    gross = r["gross_net_position"][lo:]
    hit = np.flatnonzero((gross > 0) & (equity <= 0.05 * gross))
    closed = None
    if len(hit):
        k = lo + int(hit[0])
        closed = str(pd.Timestamp(BASE + 300 * (k + 1), unit="s"))
        r["bar_net"][k] -= r["to_close"][k]
        r["bar_net"][k + 1 :] = 0.0
        r["net"] = r["bar_net"].reshape(DAYS, 288).sum(axis=1)
    out = figures(r, first)
    if closed is not None:  # what is measured on positions or weights ends with the closing
        out = {k: out[k] for k in ("days", "money_sum", "money_a_year", "largest_loss")}
    out["closed_by_force"] = closed
    out["most_positions_held_over_capital"] = gross.max() / CAPITAL
    out["least_equity_share"] = float(equity.min() / CAPITAL) if closed is None else None
    return out


def the_read(tables, lists, mine, coins, contract, month_of_bar) -> None:
    first = day_of(pd.Timestamp("2025-01-01"))
    turn = day_of(pd.Timestamp("2026-01-01"))
    chosen = [[int(a) for a in t[0][t[1][:50]]] for t in tables]
    taken, counts = book_positions(chosen, lists, first)
    main_run = run_book(taken, coins, close_end=True)
    taken_hour, counts_hour = one_hour(chosen, lists, mine, coins, contract, month_of_bar, first)
    runs = {
        "main": main_run,
        "costs_twice": run_book(taken, coins, 2.0, close_end=True),
        "one_hour": run_book(taken_hour, coins, close_end=True),
    }
    res: dict = {}
    for name, r in runs.items():
        res[name] = {
            "both_years": figures(r, first),
            "2025": figures(r, first, turn),
            "2026": figures(r, turn),
        }
    res["main"]["counts"] = counts
    res["one_hour"]["counts"] = counts_hour
    res["loan"] = loan(taken, coins, first)
    a = res["main"]["both_years"]
    lead, money = a["whole_weeks"], a["money_sum"]
    if lead["a_year"] <= 0:
        res["word"] = "AGAINST"
    elif lead["p_one_sided"] <= 0.05 and money > 0:
        res["word"] = "SHOWN"
    else:
        res["word"] = "NOT SHOWN"
    res["step_a_new_months"] = step_a_new(tables)
    print(json.dumps(res, indent=1, default=float))
    save_days(main_run, day_of(pd.Timestamp("2023-10-01")))


def step_a_new(tables) -> dict:
    """Described only: step A's figures for the months of 2025 and 2026. The choice is always by the
    score after costs; "before" is the same months' lead without fee and half-spread."""
    rows = []
    fifths: dict[str, list] = {"after": [], "before": []}
    for i, m in enumerate(TEST[:-1]):
        if m < pd.Timestamp("2025-01-01"):
            continue
        ids, order, y, y_before, rank, rank_before = tables[i]
        row = {"month": m.strftime("%Y-%m"), "eligible": len(ids)}
        for name, v in (("after", y), ("before", y_before)):
            row[f"best_{name}"] = v[order[:50]].mean()
            row[f"rest_{name}"] = v[order[50:]].mean()
            row[f"gap_{name}"] = row[f"best_{name}"] - row[f"rest_{name}"]
            row[f"corr_{name}"] = rank if name == "after" else rank_before
            fifths[name].append([v[f].mean() for f in np.array_split(order[::-1], 5)])
        rows.append(row)
    t = pd.DataFrame(rows)
    means = {c: t[c].mean() for c in t.columns if c != "month"}
    errors = {c: t[c].std(ddof=1) / np.sqrt(len(t)) for c in t.columns if c.startswith("gap")}
    return {
        "months": rows,
        "mean": means,
        "error_of_mean": errors,
        "fifths_worst_to_best": {k: np.mean(v, axis=0).tolist() for k, v in fifths.items()},
    }


# ------------------------------------------------------------------ everything


def main() -> None:
    with open(ROOT / "scripts/research/center/masters/follow/markets.csv") as f:
        listed = {r["market"].lower(): r["contract"] for r in csv.DictReader(f)}
    d, addresses = load_changes()
    contract = [listed.get(a) for a in addresses]
    rows_above_zero = len(d["ts"])
    used = sorted({contract[i] for i in np.unique(d["market"]) if contract[i]})
    coins = {n: Coin(n) for n in used}

    # busy: decreases and dollars of the calendar month
    edges = [int(pd.Timestamp(f"{m}-01").timestamp()) for m in MONTHS]
    month = np.searchsorted(edges, d["ts"], "right") - 1
    act = pd.DataFrame(
        {"month": month, "account": d["account"], "dec": d["dec"], "usd": d["usd"]}
    ).groupby(["month", "account"]).agg(dec=("dec", "sum"), usd=("usd", "sum"))
    del month
    act = act[(act.dec >= 5) & (act.usd >= 10_000)]
    keep = np.isin(d["account"], act.index.get_level_values("account").unique().to_numpy())
    for k in d:
        d[k] = d[k][keep]
    eps = episodes(d)
    del d

    closed = eps.dropna(subset=["close_t"])
    closed = closed.assign(life=closed.close_t - closed.open_t)[["account", "close_t", "life"]]
    eligible: dict[pd.Timestamp, np.ndarray] = {}
    for m in TEST[:-1]:
        prev = (m.year - 2023) * 12 + m.month - 8 - 1
        busy = act.loc[prev].index
        lo = (m - pd.DateOffset(months=6)).timestamp()
        six = closed[(closed.close_t >= lo) & (closed.close_t < m.timestamp())]
        g = six.groupby("account").life.agg(["size", "median"])
        holds = g[(g["size"] >= 5) & (g["median"] >= 12 * 3600)].index
        eligible[m] = np.sort(busy.intersection(holds).to_numpy())

    everyone = np.unique(np.concatenate(list(eligible.values())))
    bar_month = pd.to_datetime(BASE + 300 * np.arange(BARS), unit="s")
    month_of_bar = np.asarray((bar_month.year - 2023) * 12 + bar_month.month - 8, np.int16)
    del bar_month
    lead: dict[int, np.ndarray] = {}
    days_on: dict[int, np.ndarray] = {}
    costs: dict[int, np.ndarray] = {}
    mine = eps[eps.account.isin(set(everyone.tolist()))]
    del eps
    for acc, g in mine.groupby("account", sort=False):
        cands = candidates(g, coins, contract)
        pos = followed(cands, places_by_month(cands), month_of_bar)
        lead[acc], days_on[acc], costs[acc] = daily_lead(pos, coins)

    monthly = []
    by_fifth = []
    contrib: dict[int, float] = {}
    tables = []
    for i, m in enumerate(TEST[:-1]):
        ids = eligible[m]
        x = np.stack([lead[a] for a in ids])
        on = np.stack([days_on[a] for a in ids])
        scores = []
        for back in (2, 4, 6):
            lo, hi = day_of(m - pd.DateOffset(months=back)), day_of(m)
            xs = np.where(on[:, lo:hi], x[:, lo:hi], 0.0)
            s2 = float((xs**2).sum() / on[:, lo:hi].sum())
            scores.append(xs.sum(axis=1) / np.sqrt((xs**2).sum(axis=1) + 20 * s2))
        score = np.mean(scores, axis=0)
        span = slice(day_of(m), day_of(TEST[i + 1]))
        y = x[:, span].sum(axis=1)
        y_before = y + np.array([costs[a][span].sum() for a in ids])
        order = np.lexsort((ids, -score))
        top, rest = order[:50], order[50:]
        gap = y[top].mean() - y[rest].mean()
        rank = pd.Series(score).rank().corr(pd.Series(y).rank())
        monthly.append((m.strftime("%Y-%m"), len(ids), y[top].mean(), y[rest].mean(), gap, rank))
        fifths = np.array_split(order[::-1], 5)  # worst score first
        by_fifth.append([y[f].mean() for f in fifths])
        for j in top:
            contrib[int(ids[j])] = contrib.get(int(ids[j]), 0.0) + (y[j] - y[rest].mean()) / 50 / 15
        rank_before = pd.Series(score).rank().corr(pd.Series(y_before).rank())
        tables.append((ids, order, y, y_before, rank, rank_before))
    del lead, days_on, costs

    if STEP_B or READ:
        chosen_ever = {int(a) for t in tables for a in t[0][t[1][:50]]}
        lists: dict[int, tuple] = {}
        for acc, g in mine[mine.account.isin(chosen_ever)].groupby("account", sort=False):
            cands = candidates(g, coins, contract)
            places = places_by_month(cands)
            lists[acc] = (cands, followed(cands, places, month_of_bar), places)
        if READ:
            the_read(tables, lists, mine, coins, contract, month_of_bar)
        else:
            chosen = [[int(a) for a in t[0][t[1][:50]]] for t in tables]
            step_b(chosen, lists, mine, coins, contract, month_of_bar)
        return

    worst = max(contrib, key=contrib.get)
    without = []
    for ids, order, y, *_ in tables:
        keep = order[ids[order] != worst]
        without.append(y[keep[:50]].mean() - y[keep[50:]].mean())
    totals: dict[int, float] = {}
    for ids, order, y, *_ in tables:
        for j in order[:50]:
            totals[int(ids[j])] = totals.get(int(ids[j]), 0.0) + y[j]
    richest = max(totals, key=totals.get)
    other = []
    for ids, order, y, *_ in tables:
        best = order[:50][ids[order[:50]] != richest]
        other.append(y[best].mean() - y[order[50:]].mean())

    t = pd.DataFrame(monthly, columns=["month", "eligible", "top50", "rest", "gap", "rank_corr"])
    res = {
        "months": t.to_dict("records"),
        "eligible_min_median_max": [
            int(t.eligible.min()), float(t.eligible.median()), int(t.eligible.max()),
        ],
        "mean_top50": t.top50.mean(),
        "mean_rest": t.rest.mean(),
        "mean_gap": t.gap.mean(),
        "se_gap": t.gap.std(ddof=1) / np.sqrt(len(t)),
        "mean_rank_corr": t.rank_corr.mean(),
        "fifths_worst_to_best": np.mean(by_fifth, axis=0).tolist(),
        "mean_gap_without_top_account": float(np.mean(without)),
        "gap_without_richest_of_the_50_nobody_moves_up": float(np.mean(other)),
        "same_account_both_ways": bool(richest == worst),
        "mends": sorted(MEND),
        "rows_above_zero": int(rows_above_zero),
        "gate_passed": bool(t.gap.mean() >= 0.005),
    }
    print(json.dumps(res, indent=1, default=float))


if __name__ == "__main__":
    main()
