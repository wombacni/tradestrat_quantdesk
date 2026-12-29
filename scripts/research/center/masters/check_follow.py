"""Checker's own rebuild of step A of the plan ma_gmx_follow, from the plan text alone.

Prints statistics over many accounts only; writes no table by account. Opens no file of 2025 or
2026. Run through scripts/research_center.py run -- python <this file> [names of mends].

With no argument it gives the figures saved before the department's were opened. Each mend below
is a place where the second comparison showed two readings; "all" switches every one on.
  peak     the largest size is looked at after each block, not inside it
  together openings on one bar are all counted as open when the places are measured
  month    the places of a position go by the month of the account's block, not of our entry bar
  weights  a day's mean weight is over the closes 00:00 to 23:55, the time the position is held
  funding  funding in the usual weights is valued at the price of the stamp
"stepb" builds the book of section 5 with every mend on; CHECK_DAILY names a file for its days.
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

ROOT = Path(__file__).resolve().parents[4]
STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext"
ARCHIVE = STORE / "crypto_archive/raw/data/futures/um/monthly"
# no other file is opened
MONTHS = [str(p) for p in pd.period_range("2023-08", "2024-12", freq="M")]
BASE = int(pd.Timestamp("2023-08-01").timestamp())
END = int(pd.Timestamp("2025-01-01").timestamp())
BARS = (END - BASE) // 300
DAYS = BARS // 288
TEST = [pd.Timestamp(f"{m}-01") for m in MONTHS if m >= "2023-10"] + [pd.Timestamp("2025-01-01")]
FEE = 5e-4
NAMES = {"peak", "together", "month", "weights", "funding"}
STEP_B = "stepb" in sys.argv[1:]  # the book of section 5, with every mend on
MEND = NAMES if STEP_B or "all" in sys.argv[1:] else NAMES & set(sys.argv[1:])
TIGHT = {"BTCUSDT", "ETHUSDT", "SOLUSDT"}


def day_of(ts: pd.Timestamp) -> int:
    return min(max((int(ts.timestamp()) - BASE) // 86400, 0), DAYS)


def read_zip(path: Path) -> np.ndarray | None:
    if not path.exists():
        return None
    with zipfile.ZipFile(path) as z:
        text = z.read(z.namelist()[0]).decode()
    skip = 0 if text[0].isdigit() else 1
    return pd.read_csv(io.StringIO(text), header=None, skiprows=skip).to_numpy(dtype=object)


class Coin:
    """5-minute closes, their running sum, funding and the daily change of one contract."""

    def __init__(self, name: str) -> None:
        self.cost = FEE + (1e-4 if name in TIGHT else 4e-4)
        px = np.full(BARS, np.nan)
        vol = np.zeros(BARS)
        fund = np.zeros(BARS)
        rate = np.zeros(BARS)
        for m in MONTHS:
            k = read_zip(ARCHIVE / f"klines/{name}/5m/{name}-5m-{m}.zip")
            if k is not None:
                t = k[:, 0].astype(np.int64) // 1000
                i = (t - BASE) // 300
                px[i] = k[:, 4].astype(float)
                vol[i] = k[:, 5].astype(float)
            f = read_zip(ARCHIVE / f"fundingRate/{name}/{name}-fundingRate-{m}.zip")
            if f is not None:
                t = np.round(f[:, 0].astype(np.int64) / 60000).astype(np.int64) * 60
                i = (t - BASE) // 300 - 1  # the bar that ends at the stamp
                ok = (i >= 0) & (i < BARS)
                rate[i[ok]] = f[ok, 2].astype(float)
        traded = np.nonzero(vol > 0)[0]
        self.last = int(traded[-1]) if len(traded) else -1
        if self.last >= BARS - 288:  # still alive at the end of the data
            self.last = BARS - 1
        px[self.last + 1 :] = np.nan  # flat bars after a delisting are no bars
        rate[self.last + 1 :] = 0.0
        self.px = px
        mark = pd.Series(px).ffill().to_numpy()
        self.mark = np.nan_to_num(mark)
        self.cum = np.concatenate([[0.0], np.cumsum(self.mark)])
        fund[:] = rate * self.mark
        self.fundcum = np.concatenate([[0.0], np.cumsum(fund)])
        end = self.mark[287::288]
        start = np.concatenate([[0.0], end[:-1]])
        with np.errstate(divide="ignore", invalid="ignore"):
            chg = np.where(start > 0, end / start - 1.0, 0.0)
        if "funding" in MEND:
            with np.errstate(divide="ignore", invalid="ignore"):
                paid = np.where(start > 0, fund.reshape(DAYS, 288).sum(axis=1) / start, 0.0)
            self.move = chg - paid
        else:
            self.move = chg - rate.reshape(DAYS, 288).sum(axis=1)


def load_changes() -> pd.DataFrame:
    cols = ["account", "block", "timestamp", "market", "isLong", "type", "sizeDeltaUsd"]
    files = [STORE / f"ma_gmx_accounts/changes_{m}.parquet" for m in MONTHS]
    d = pd.concat([pd.read_parquet(f, columns=cols) for f in files], ignore_index=True)
    d = d[d.sizeDeltaUsd > 0].copy()
    d["dec"] = d.type.str.lower().str.startswith("dec")
    d["market"] = d.market.str.lower()
    return d.sort_values(["account", "market", "isLong", "block", "dec"], kind="stable")


def episodes(d: pd.DataFrame) -> pd.DataFrame:
    """Flat-to-flat positions by the running sum of section 2, point 2."""
    out: list[list] = []
    rows = list(zip(
        d.account.tolist(), d.market.tolist(), d.isLong.tolist(), d.block.tolist(),
        d.timestamp.tolist(), d.dec.tolist(), d.sizeDeltaUsd.tolist(), strict=True,
    ))
    n = len(rows)
    key = None
    pos = peak = 0.0
    cur: list | None = None
    for j, (a, m, s, blk, ts, dec, usd) in enumerate(rows):
        if (a, m, s) != key:
            if cur is not None:
                out.append(cur)
            key = (a, m, s)
            pos = peak = 0.0
            cur = None
        if "peak" in MEND:
            if j == 0 or rows[j - 1][3] != blk or rows[j - 1][:3] != (a, m, s):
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
        elif "peak" not in MEND:
            if cur is None:
                # account, market, side, open time, open block, exit time, close time
                cur = [a, m, s, ts, blk, None, None]
            pos += usd
            peak = max(peak, pos)  # CHOICE: the peak inside a block counts
        block_ends = j + 1 == n or rows[j + 1][3] != blk or rows[j + 1][:3] != (a, m, s)
        if not block_ends:
            continue
        if "peak" in MEND:
            pos = max(pos, 0.0)
            top = max(peak, pos)
            if less > 0.0 and (pos < 1.0 or pos < 0.01 * top):
                pos = 0.0
            if before == 0.0 and pos > 0.0:
                cur = [a, m, s, ts, blk, None, None]
            peak = max(peak, pos)
        if cur is not None:
            if cur[5] is None and pos < 0.5 * peak:
                cur[5] = ts
            if pos == 0.0:
                cur[6] = ts
                if cur[5] is None:
                    cur[5] = ts
                out.append(cur)
                cur = None
        if pos == 0.0:
            peak = 0.0
    if cur is not None:
        out.append(cur)
    cols = ["account", "market", "side", "open_t", "block", "exit_t", "close_t"]
    return pd.DataFrame(out, columns=cols)


def fill_bar(ts: float, wait: int = 60) -> int:
    """First bar ending at least `wait` seconds after the block."""
    return int((int(ts) + wait - BASE + 299) // 300) - 1


def candidates(eps: pd.DataFrame, coins: dict, markets: dict, wait: int = 60) -> list[tuple]:
    """Follower positions before places: entry bar, block, market, side, exit bar, contract."""
    out = []
    for r in eps.itertuples(index=False):
        name = markets.get(r.market)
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
        if kx > coin.last and coin.last < BARS - 1:
            kx = coin.last
        if kx <= ke:
            continue
        out.append((ke, int(r.block), r.market, bool(r.side), kx, name, int(r.open_t)))
    out.sort()
    return out


def places_by_month(cands: list[tuple]) -> np.ndarray:
    """Places of each month from the 183 days before, followed with unlimited places."""
    opened: list[tuple[int, int]] = []
    open_exits: list[int] = []
    for c in cands:
        ke, kx = c[0], c[4]
        open_exits = [x for x in open_exits if x > ke]
        open_exits.append(kx)
        opened.append((ke, len(open_exits)))
    if "together" in MEND:
        entries = np.array([c[0] for c in cands], dtype=np.int64)
        exits = np.sort(np.array([c[4] for c in cands], dtype=np.int64))
        now = np.searchsorted(entries, entries, "right") - np.searchsorted(exits, entries, "right")
        opened = list(zip(entries.tolist(), now.tolist(), strict=True))
    res = np.ones(len(MONTHS) + 1, dtype=int)
    for i, m in enumerate(MONTHS):
        first = (int(pd.Timestamp(f"{m}-01").timestamp()) - BASE) // 300  # first bar of the month
        low = first - 183 * 288
        counts = [n for ke, n in opened if low <= ke < first]
        if counts:
            res[i] = max(1, int(np.ceil(np.median(counts))))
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


def daily_lead(pos: list[tuple], coins: dict) -> tuple[np.ndarray, np.ndarray]:
    """Daily lead of one follower with a stake of 1, and the days that enter the score."""
    names = sorted({p[5] for p in pos})
    pnl = np.zeros(DAYS)
    on = np.zeros(DAYS, dtype=bool)
    lead = np.zeros(DAYS)
    for name in names:
        coin = coins[name]
        w = np.zeros(DAYS)
        orders: dict[int, float] = {}
        for ke, _, _, side, kx, nm, _, stake in pos:
            if nm != name:
                continue
            closed = kx < BARS
            qty = (1.0 if side else -1.0) * stake / coin.px[ke]
            orders[ke] = orders.get(ke, 0.0) + qty
            if closed:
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
            pnl[k // 288] -= abs(q) * coin.mark[k] * coin.cost
        c = np.concatenate([[0.0], np.cumsum(w)])
        usual = (c[:DAYS] - c[np.maximum(np.arange(DAYS) - 28, 0)]) / 28.0
        usual[np.abs(usual) < 1e-12] = 0.0
        lead -= usual * coin.move
        on |= usual != 0.0
    lead += pnl
    return lead, on


def main() -> None:
    with open(ROOT / "scripts/research/center/masters/follow/markets.csv") as f:
        markets = {r["market"].lower(): r["contract"] for r in csv.DictReader(f)}
    d = load_changes()
    used = sorted({markets[m] for m in d.market.unique() if m in markets})
    coins = {n: Coin(n) for n in used}
    eps = episodes(d)
    eps = eps.astype({"exit_t": float, "close_t": float})

    closed = eps.dropna(subset=["close_t"])
    closed = closed.assign(life=closed.close_t - closed.open_t)[["account", "close_t", "life"]]
    month_key = pd.to_datetime(d.timestamp, unit="s").dt.strftime("%Y-%m")
    act = d.assign(month=month_key).groupby(["month", "account"]).agg(
        dec=("dec", "sum"), usd=("sizeDeltaUsd", "sum")
    )

    eligible: dict[pd.Timestamp, np.ndarray] = {}
    for m in TEST[:-1]:
        prev = (m - pd.DateOffset(months=1)).strftime("%Y-%m")
        a = act.loc[prev]
        busy = a[(a.dec >= 5) & (a.usd >= 10_000)].index
        lo = (m - pd.DateOffset(months=6)).timestamp()
        six = closed[(closed.close_t >= lo) & (closed.close_t < m.timestamp())]
        g = six.groupby("account").life.agg(["size", "median"])
        holds = g[(g["size"] >= 5) & (g["median"] >= 12 * 3600)].index
        eligible[m] = np.sort(busy.intersection(holds).to_numpy())

    everyone = np.unique(np.concatenate(list(eligible.values())))
    bar_month = pd.to_datetime(BASE + 300 * np.arange(BARS), unit="s")
    month_of_bar = (bar_month.year - 2023) * 12 + bar_month.month - 8
    month_of_bar = np.asarray(month_of_bar)
    lead: dict[int, np.ndarray] = {}
    days_on: dict[int, np.ndarray] = {}
    mine = eps[eps.account.isin(set(everyone.tolist()))]
    lists: dict[int, tuple] = {}
    for acc, g in mine.groupby("account", sort=False):
        cands = candidates(g, coins, markets)
        places = places_by_month(cands)
        pos = followed(cands, places, month_of_bar)
        lead[acc], days_on[acc] = daily_lead(pos, coins)
        if STEP_B:
            lists[acc] = (cands, pos, places)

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
        y = x[:, day_of(m) : day_of(TEST[i + 1])].sum(axis=1)
        order = np.lexsort((ids, -score))
        top, rest = order[:50], order[50:]
        gap = y[top].mean() - y[rest].mean()
        rank = pd.Series(score).rank().corr(pd.Series(y).rank())
        monthly.append((m.strftime("%Y-%m"), len(ids), y[top].mean(), y[rest].mean(), gap, rank))
        fifths = np.array_split(order[::-1], 5)  # worst score first
        by_fifth.append([y[f].mean() for f in fifths])
        for j in top:
            contrib[int(ids[j])] = contrib.get(int(ids[j]), 0.0) + (y[j] - y[rest].mean()) / 50 / 15
        tables.append((ids, order, y))

    if STEP_B:
        chosen = [[int(a) for a in ids[order[:50]]] for ids, order, _ in tables]
        step_b(chosen, lists, mine, coins, markets, month_of_bar)
        return

    worst = max(contrib, key=contrib.get)
    without = []
    for ids, order, y in tables:
        keep = order[ids[order] != worst]
        without.append(y[keep[:50]].mean() - y[keep[50:]].mean())

    totals: dict[int, float] = {}
    for ids, order, y in tables:
        for j in order[:50]:
            totals[int(ids[j])] = totals.get(int(ids[j]), 0.0) + y[j]
    richest = max(totals, key=totals.get)
    other = []
    for ids, order, y in tables:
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
        "rows_above_zero": int(len(d)),
        "gate_passed": bool(t.gap.mean() >= 0.005),
    }
    print(json.dumps(res, indent=1, default=float))


# ------------------------------------------------------------------ step B: the book of the 50

CAPITAL = 25_000.0
STAKE = 1_250.0
FIRST_DAY = day_of(pd.Timestamp("2023-10-01"))
GATE_DAY = day_of(pd.Timestamp("2023-10-29"))


def month_key(ts: int) -> int:
    """Number of the calendar month of a block; August 2023 is 0."""
    t = pd.Timestamp(ts, unit="s")
    return (t.year - 2023) * 12 + t.month - 8


def book_positions(chosen: list, lists: dict) -> tuple[list, dict]:
    """The chosen accounts' listed positions opened in the month, then the limit of 25,000."""
    wanted = []
    no_place = opened = 0
    for i, accounts in enumerate(chosen):
        m = i + 2  # October 2023 is month number 2
        for rank, acc in enumerate(accounts):
            cands, pos, _ = lists[acc]
            mine = [p for p in pos if month_key(p[6]) == m]
            every = sum(1 for c in cands if month_key(c[6]) == m)
            opened += every
            no_place += every - len(mine)
            # entry bar, block, rank, market, exit bar, contract, side, dollars
            wanted += [(p[0], p[1], rank, p[2], p[4], p[5], p[3], STAKE * p[7]) for p in mine]
    wanted.sort()
    open_now: list[tuple[int, float]] = []
    taken, no_room = [], 0
    for w in wanted:
        ke, kx = w[0], w[4]
        open_now = [(x, u) for x, u in open_now if x > ke]  # exits first
        if sum(u for _, u in open_now) + w[7] > CAPITAL + 1e-6:
            no_room += 1
            continue
        open_now.append((kx, w[7]))
        taken.append(w)
    counts = {
        "opened": opened, "no_place": no_place, "no_room": no_room, "followed": len(taken),
    }
    return taken, counts


def run_book(taken: list, coins: dict, cost_times: float = 1.0) -> dict:
    """One net position a contract; an order below 100 dollars waits unless the target is zero."""
    names = sorted({w[5] for w in taken})
    where = {n: i for i, n in enumerate(names)}
    events: dict[int, list] = {}
    stake_at = np.zeros(BARS + 1)
    for ke, _, _, _, kx, name, side, usd in taken:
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
    orders = 0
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
                    orders += 1
                held[c] = target[c]
        since = k
    after[:, since:] = held[:, None]

    gross = np.zeros(BARS)
    paid = np.zeros(BARS)
    bench = np.zeros(DAYS)
    weight_abs = np.zeros(BARS)
    for c, name in enumerate(names):
        coin = coins[name]
        before = np.concatenate([[0.0], after[c, :-1]])
        move = np.concatenate([[0.0], np.diff(coin.mark)])
        move[before == 0.0] = 0.0
        gross += before * move
        paid += before * np.diff(coin.fundcum)
        value = after[c] * coin.mark
        weight_abs += np.abs(value)
        # the day's closes 00:00 to 23:55: bars 288d-1 to 288d+286
        shifted = np.concatenate([[0.0], value[:-1]])
        w = shifted.reshape(DAYS, 288).mean(axis=1) / CAPITAL
        cum = np.concatenate([[0.0], np.cumsum(w)])
        usual = (cum[:DAYS] - cum[np.maximum(np.arange(DAYS) - 28, 0)]) / 28.0
        usual[np.abs(usual) < 1e-12] = 0.0
        bench += usual * coin.move
    daily = (gross - paid - fee).reshape(DAYS, 288).sum(axis=1)
    return {
        "net": daily,
        "lead": daily / CAPITAL - bench,
        "bench": bench,
        "fee": fee.reshape(DAYS, 288).sum(axis=1),
        "funding": paid.reshape(DAYS, 288).sum(axis=1),
        "orders": orders,
        "stakes": np.cumsum(stake_at[:BARS]),
        "gross_net_position": weight_abs,
    }


def weekly(lead: np.ndarray, first: int) -> dict:
    """Whole weeks from Monday; Newey-West, 4 lags, weights 1 - l/5."""
    start = pd.Timestamp("2023-08-01") + pd.Timedelta(days=first)
    first += (7 - start.dayofweek) % 7
    n = (DAYS - first) // 7
    w = lead[first : first + 7 * n].reshape(n, 7).sum(axis=1)
    e = w - w.mean()
    s = e @ e + 2 * sum((1 - lag / 5) * (e[lag:] @ e[:-lag]) for lag in range(1, 5))
    error = np.sqrt(s) / n
    return {
        "weeks": n, "a_year": w.mean() * 365 / 7, "error_a_year": error * 365 / 7,
        "t": w.mean() / error,
    }


def figures(r: dict) -> dict:
    net = r["net"][FIRST_DAY:]
    days = len(net)
    year = 365 / days
    path = CAPITAL + np.concatenate([[0.0], np.cumsum(net)])
    lead = r["lead"]
    dates = pd.date_range("2023-08-01", periods=DAYS)
    half = pd.Series(r["net"], index=dates)[FIRST_DAY:]
    half = half.groupby([half.index.year, (half.index.month - 1) // 6 + 1]).sum() / CAPITAL
    bars = slice(288 * FIRST_DAY, BARS)
    return {
        "days": days,
        "money_a_year": net.sum() * year / CAPITAL,
        "largest_loss": float((path - np.maximum.accumulate(path)).min()) / CAPITAL,
        "swing": net.std(ddof=1) / CAPITAL * 365**0.5,
        "money_at_work_stakes": r["stakes"][bars].mean() / CAPITAL,
        "money_at_work_net_position": r["gross_net_position"][bars].mean() / CAPITAL,
        "orders_a_day": r["orders"] / days,
        "fee_and_spread_a_year": r["fee"][FIRST_DAY:].sum() * year / CAPITAL,
        "funding_paid_a_year": r["funding"][FIRST_DAY:].sum() * year / CAPITAL,
        "usual_weights_a_year": r["bench"][FIRST_DAY:].mean() * 365,
        "lead_a_year_from_29_oct": lead[GATE_DAY:].mean() * 365,
        "lead_a_year_whole_span": lead[FIRST_DAY:].mean() * 365,
        "whole_weeks": weekly(lead, FIRST_DAY),
        "money_by_half_year": {f"{y}H{h}": v for (y, h), v in half.items()},
    }


def step_b(chosen, lists, mine, coins, markets, month_of_bar) -> None:
    taken, counts = book_positions(chosen, lists)
    main_run = run_book(taken, coins)
    everyone = {a for accounts in chosen for a in accounts}
    hour: dict[int, tuple] = {}
    for acc, g in mine[mine.account.isin(everyone)].groupby("account", sort=False):
        cands = candidates(g, coins, markets, wait=3600)
        places = lists[acc][2]  # places of the main form
        hour[acc] = (cands, followed(cands, places, month_of_bar), places)
    taken_hour, counts_hour = book_positions(chosen, hour)
    res = {
        "main": {**figures(main_run), **counts},
        "costs_twice": figures(run_book(taken, coins, 2.0)),
        "one_hour": {**figures(run_book(taken_hour, coins)), **counts_hour},
    }
    print(json.dumps(res, indent=1, default=float))
    out = os.environ.get("CHECK_DAILY")
    if out:  # the book's daily result, no account in it
        dates = pd.date_range("2023-08-01", periods=DAYS)
        t = pd.DataFrame(
            {"date": dates, "net_usd": main_run["net"], "lead": main_run["lead"],
             "usual": main_run["bench"]}
        )
        t.iloc[FIRST_DAY:].to_csv(out, index=False)


if __name__ == "__main__":
    main()
