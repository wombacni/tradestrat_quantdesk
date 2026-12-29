"""The skeptic's test of the plan `ma_gmx_follow`: made-up accounts, real coin prices to 2024.

Accounts open and close without knowing anything about later prices; the
plan's score, choice, step A, book and word are then run on them. Prices: hourly bars of eight
Binance perpetuals, 2021 to 2024, as they were or with whole blocks of days dealt in another order.
Arguments: number of histories, block of days (0 = as they were), kind of accounts.

`traits <public market list>` reads the real files for counts, traits and scatter centred within
each month only: no mean gain, nobody chosen by gain, nothing after 2024.
Second look, through the program in follow/:
`gates <worlds> <first seed> <mixed, long, own side> <long, short>` and `extremes`.
"""

import heapq
import io
import os
import sys
import types
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd
import r02_follow_count as count
from scipy.stats import norm, rankdata
from scipy.stats import t as student

RAW = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive/raw/data/futures/um/monthly/klines"
COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "DOGEUSDT", "LINKUSDT", "AVAXUSDT", "XRPUSDT", "LTCUSDT"]
LIKED = np.array([0.40, 0.30, 0.12, 0.04, 0.04, 0.04, 0.03, 0.03])
SIDE_COST = np.array([6, 6, 6, 9, 9, 9, 9, 9]) / 1e4
STEPS = 8  # of three hours a day
MONTH = 30
MANY, BEST, STAKE = 440, 50, 0.05
FUNDING = float(os.environ.get("FUNDING", 0))  # a year, paid by longs to shorts
USUAL_PAYS = os.environ.get("USUAL_PAYS", "yes") == "yes"
SKILL = 0.10  # scatter between accounts of the share of right sides, kind "skill" only
DEV, READ = range(6, 21), range(21, 44)  # months of the made-up calendar
if os.environ.get("LATE") == "yes":  # step A on 18 September 2023 to 11 December 2024
    DEV, READ = range(33, 48), range(10, 33)
if os.environ.get("LATE") == "empty":  # the same months, but the book begins empty with them
    DEV, READ = range(33, 48), range(33, 48)


def hourly():
    out = []
    for pair in COINS:
        t, c = [], []
        for year in range(2021, 2025):
            for month in range(1, 13):
                path = RAW / f"{pair}/1h/{pair}-1h-{year}-{month:02d}.zip"
                with zipfile.ZipFile(path) as z:
                    raw = z.read(z.namelist()[0])
                skip = 1 if raw[:1].isalpha() else 0
                a = np.loadtxt(io.BytesIO(raw), delimiter=",", skiprows=skip, usecols=(0, 4))
                t.append(a[:, 0])
                c.append(a[:, 1])
        t, c = np.concatenate(t), np.concatenate(c)
        k = ((t - 1609459200000) // 3600000).astype(int)
        full = np.full(1461 * 24, np.nan)
        full[k] = c
        seen = np.where(np.isnan(full), 0, np.arange(len(full)))
        out.append(full[np.maximum.accumulate(seen)])
    close = np.array(out).T[2::3]  # every third hour
    move = np.zeros_like(close)
    move[1:] = close[1:] / close[:-1] - 1
    return move


def deal(move, block, rng):
    if not block:
        return move
    size = block * STEPS
    parts = [move[i : i + size] for i in range(0, len(move), size)]
    return np.concatenate([parts[i] for i in rng.permutation(len(parts))])


def people(move, kind, rng):
    """Positions (account, entry, exit, coin, side) of MANY accounts, one at a time each."""
    steps = len(move)
    log = np.vstack([np.zeros((1, len(COINS))), np.cumsum(np.log1p(move), axis=0)])[:-1]
    kinds = {"random": [0], "long": [1], "trend": [2], "dip": [3], "mixed": [0, 1, 2, 3]}
    kinds = (kinds | {"skill": [4], "fixed side": [5]})[kind]
    who = np.array(kinds)[np.arange(MANY) % len(kinds)]
    hold = np.exp(rng.normal(np.log(2.5), 0.7, MANY)) * STEPS  # mean life
    hold[who == 1] *= 3
    idle = np.exp(rng.normal(np.log(10), 0.7, MANY)) * STEPS  # mean time without a position
    likes = np.array([rng.dirichlet(LIKED * 3) for _ in range(MANY)])
    longs = rng.beta(3, 1.5, MANY)
    look = rng.choice([3, 7, 14, 28], MANY) * STEPS
    sees = np.clip(rng.normal(0.5, SKILL, MANY), 0, 1)  # planted: share of right sides
    rows = []
    for a in range(MANY):
        k = int(rng.exponential(idle[a])) + look[a]
        while k < steps - 1:
            c = rng.choice(len(COINS), p=likes[a])
            end = min(k + 1 + int(rng.exponential(hold[a])), k + 30 * STEPS, steps - 1)
            past = log[k, c] - log[k - look[a], c]
            up = [rng.random() < longs[a], True, past > 0, past <= 0, None, a % 3 > 0][who[a]]
            if up is None:  # the only kind that knows later prices, on purpose
                up = (log[end, c] > log[k, c]) == (rng.random() < sees[a])
            rows.append((a, k, end, c, 1 if up else -1))
            k = end + 1 + int(rng.exponential(idle[a]))
    return np.array(rows)


def cumulated(move):
    return np.vstack([np.zeros((1, move.shape[1])), np.cumsum(move, axis=0)])


def usual_of(held, back=28):
    """Mean of the days before each day, first axis days."""
    run = np.concatenate([np.zeros((1, *held.shape[1:])), np.cumsum(held, axis=0)])
    d = np.arange(len(held))
    return (run[d] - run[np.maximum(d - back, 0)]) / back


def accounts(rows, move):
    """Daily lead and daily usual result of each account, and gain of each position."""
    days, n = len(move) // STEPS, len(COINS)
    total = cumulated(move)
    day_move = move[: days * STEPS].reshape(days, STEPS, n).sum(axis=1)
    held = np.zeros((days * STEPS + 1, MANY, n), dtype=np.float32)
    a, k, e, c, s = rows.T
    np.add.at(held, (np.minimum(k, days * STEPS), a, c), s)
    np.add.at(held, (np.minimum(e, days * STEPS), a, c), -s)
    held = np.cumsum(held, axis=0)[:-1]
    gain = np.einsum("tac,tc->ta", held, move[: days * STEPS])
    gain = gain.reshape(days, STEPS, MANY).sum(axis=1)
    cost = np.zeros((days, MANY))
    np.add.at(cost, (np.minimum(k // STEPS, days - 1), a), SIDE_COST[c])
    np.add.at(cost, (np.minimum(e // STEPS, days - 1), a), SIDE_COST[c])
    weight = held.reshape(days, STEPS, MANY, n).mean(axis=1)
    usual = np.einsum("dac,dc->da", usual_of(weight), day_move)
    slow = gain - cost - np.einsum("dac,dc->da", usual_of(weight, 180), day_move)
    each = s * (total[e, c] - total[k, c])
    busy = (np.abs(weight).sum(axis=2) > 0) | (np.abs(usual) > 0)
    paid = weight.sum(axis=2) * FUNDING / 365
    usual = usual - (usual_of(weight.sum(axis=2)) * FUNDING / 365 if USUAL_PAYS else 0)
    gain = gain - paid
    each = each - s * (e - k) / STEPS * FUNDING / 365
    return gain - cost - usual, usual, each - 2 * SIDE_COST[c], busy, slow


def score(lead, busy, day):
    out = np.zeros(MANY)
    for months in (2, 4, 6):
        x = lead[max(0, day - months * MONTH) : day]
        on = busy[max(0, day - months * MONTH) : day]
        s2 = (x[on] ** 2).mean()
        out += np.where(on, x, 0).sum(axis=0) / np.sqrt((x**2 * on).sum(axis=0) + 20 * s2) / 3
    return out


def book(rows, chosen, move):
    """Daily gain before costs, cost and lead before costs of one book of 25,000 dollars."""
    days, n = len(move) // STEPS, len(COINS)
    size = MONTH * STEPS
    take = np.zeros(len(rows), dtype=bool)
    for m, who in chosen.items():
        take |= (rows[:, 1] // size == m) & np.isin(rows[:, 0], who)
    step = np.zeros((len(move) + 1, n))
    ends = []
    for _, k, e, c, s in rows[take][np.argsort(rows[take][:, 1], kind="stable")]:
        while ends and ends[0] <= k:
            heapq.heappop(ends)
        if len(ends) >= round(1 / STAKE):
            continue
        heapq.heappush(ends, e)
        step[k, c] += s * STAKE
        step[e, c] -= s * STAKE
    held = np.cumsum(step[:-1], axis=0)[: days * STEPS]
    live = move[: days * STEPS]
    gain = (held * live).sum(axis=1).reshape(days, STEPS).sum(axis=1)
    cost = (np.abs(step[: days * STEPS]) * SIDE_COST).sum(axis=1).reshape(days, STEPS).sum(axis=1)
    day_move = live.reshape(days, STEPS, n).sum(axis=1)
    usual = (usual_of(held.reshape(days, STEPS, n).mean(axis=1)) * day_move).sum(axis=1)
    return gain, cost, gain - usual


def newey(v, lags=4):
    e = v - v.mean()
    var = (e**2).mean()
    for j in range(1, lags + 1):
        var += 2 * (1 - j / (lags + 1)) * (e[j:] * e[:-j]).sum() / len(e)
    return v.mean() / np.sqrt(var / (len(v) - 1))


def month_of(v, months):
    return np.concatenate([v[m * MONTH : (m + 1) * MONTH] for m in months])


def weekly(v):
    return v[: len(v) // 7 * 7].reshape(-1, 7).sum(axis=1)


def centred(v):
    m = v.reshape(-1, MONTH)
    return (m - m.mean(axis=1, keepdims=True)).ravel()


def rank_corr(x, y):
    return np.corrcoef(rankdata(x), rankdata(y))[0, 1]


def one(move, kind, rng):
    rows = people(move, kind, rng)
    lead, usual, each, busy, slow = accounts(rows, move)
    size = MONTH * STEPS
    by_plan, by_day, by_slow, chosen, dealt = [], [], [], {}, {}
    spread, alike, sums = [], [], []
    for m in [*DEV, *READ]:
        first = m * MONTH
        s = score(lead, busy, first)
        order = np.argsort(-s, kind="stable")
        chosen[m] = order[:BEST]
        dealt[m] = rng.choice(MANY, BEST, replace=False)
        if m in DEV:
            inside = rows[:, 1] // size == m
            y = np.bincount(rows[inside, 0], each[inside], MANY)
            y -= usual[first : first + MONTH].sum(axis=0)
            by_plan.append(rank_corr(s, y))
            z = lead[first : first + MONTH].sum(axis=0)
            by_day.append(rank_corr(s, z))
            by_slow.append(rank_corr(s, slow[first : first + MONTH].sum(axis=0)))
            spread.append((y.std(), z.std()))
            alike.append(rank_corr(y, z))
            sums.append((y[chosen[m]].mean() - y.mean(), z[chosen[m]].mean() - z.mean()))
    year = 12 * BEST * STAKE
    extra = {
        "scatter of y plan": np.mean(spread, axis=0)[0],
        "scatter of y daily": np.mean(spread, axis=0)[1],
        "rank corr of the two y": np.mean(alike),
        "50 best less all, a year, y plan": np.mean(sums, axis=0)[0] * year,
        "50 best less all, a year, y daily": np.mean(sums, axis=0)[1] * year,
        "the plan's arithmetic, y plan": np.mean(by_plan) * np.mean(spread, axis=0)[0] * 1.7 * year,
    }
    extra["A daily, usual of 180 days"] = np.mean(by_slow)
    out = extra | {"A plan": np.mean(by_plan), "A daily": np.mean(by_day)}
    out["A plan sd"], out["A daily sd"] = np.std(by_plan, ddof=1), np.std(by_day, ddof=1)
    out["pass A plan"], out["pass A daily"] = out["A plan"] >= 0.03, out["A daily"] >= 0.03
    for name, pick in (("best", chosen), ("dealt", dealt)):
        gain, cost, before = book(rows, pick, move)
        g, c, b = (month_of(v, READ) for v in (gain, cost, before))
        w = weekly(b - c)
        d = month_of(before, DEV)
        out[f"{name} lead before costs, first 15 months"] = d.mean() * 365
        out[f"{name} lead before costs"] = b.mean() * 365
        out[f"{name} cost"] = c.mean() * 365
        out[f"{name} swing"] = b.std() * 365**0.5
        t = newey(w)
        good = student.sf(t, len(w) - 1) <= 0.05
        out[f"{name} SHOWN alone"] = good and (g - c).mean() > 0
        out[f"{name} 5% before costs"] = student.sf(newey(weekly(b)), len(w) - 1) <= 0.05
        out[f"{name} week sd"] = weekly(b).std() * 52**0.5
        out[f"{name} week sd centred in month"] = weekly(centred(b)).std() * 52**0.5
    dev = (month_of(book(rows, chosen, move)[2] - book(rows, chosen, move)[1], DEV)).mean() > 0
    for word in ("plan", "daily"):
        out[f"SHOWN whole way, {word}"] = out[f"pass A {word}"] and dev and out["best SHOWN alone"]
    return out


def traits_of(markets):
    folder = count.STORE / "ext/ma_gmx_accounts"
    pair_of = count.symbols(markets)
    pairs = sorted({p for p in pair_of.values() if p})
    book = count.changes(folder, pair_of, pairs)
    book = book[book.month.isin(count.MONTHS)]
    keys = ["account", "market", "isLong"]
    life = count.lives(book)
    month = (
        book.groupby(["month", "account"])
        .agg(closes=("up", lambda u: int((~u).sum())), volume=("sizeDeltaUsd", "sum"))
        .reset_index()
    )
    real = book[(~book.up) & (book.sizeDeltaUsd > 0)].groupby(["month", "account"]).size()
    busy = month[(month.closes >= 5) & (month.volume >= 1e4)]
    r = real.reindex(pd.MultiIndex.from_frame(busy[["month", "account"]])).fillna(0).to_numpy()
    print(
        "busy by the count's code",
        len(busy),
        "of them under 5 decreases ABOVE ZERO",
        int((r < 5).sum()),
    )
    pools = {}
    for m in count.JUDGED:
        now = set(busy[busy.month == m - 1].account)
        past = life[(life.month < m) & (life.month >= m - 6) & life.account.isin(now)]
        g = past.groupby("account").hours.agg(["size", "median"])
        pools[m] = g.index[(g["size"] >= 5) & (g["median"] >= 12)].to_numpy()
    wanted = set().union(*map(set, pools.values()))
    print(
        "eligible accounts, different ones",
        len(wanted),
        "sum over months",
        sum(map(len, pools.values())),
    )
    z = [len(p) for p in pools.values()]
    print(
        "mean normal score of the best 50, by month",
        [round(float(norm.pdf(norm.isf(50 / n)) / (50 / n)), 2) for n in z],
    )

    b = book[book.account.isin(wanted)].copy()
    g = b.groupby(keys)
    before = g.sizeInUsd.shift(1).fillna(0)
    opens_stated = b.up & (b.sizeDeltaUsd > 0) & (before == 0)
    prev_left = g.left.shift(1).fillna(0)
    opens_sum = b.up & (b.left > 0) & (prev_left == 0)
    print(
        "openings by stated size",
        int(opens_stated.sum()),
        "by running sum",
        int(opens_sum.sum()),
        "stated but missed by the sum",
        int((opens_stated & ~opens_sum).sum()),
    )
    last = b[(b.sizeInUsd == 0) & (b.sizeDeltaUsd > 0) & ~b.up]
    print("full closes", len(last), "running sum above 1 dollar there", int((last.left > 0).sum()))
    raw = b.assign(s=b.sizeDeltaUsd * np.where(b.up, 1, -1)).groupby(keys).s.cumsum()
    print("rows with running sum below -1", int((raw < -1).sum()))
    zero = (b.left == 0) & ~b.up
    lf = zero.groupby([b[k] for k in keys]).cumsum() - zero.astype(int)
    t = b.assign(life=lf)
    f = t.groupby([*keys, "life"]).agg(
        first=("left", "first"), top=("left", "max"), bar=("bar", "first")
    )
    f = f[f.top > 0]
    real_bar = t[t.left > 0].groupby([*keys, "life"]).bar.first()
    print(
        "positions",
        len(f),
        "entry bar before the position existed",
        int((f.bar < real_bar.reindex(f.index)).sum()),
    )

    tr = count.trades(book[book.account.isin(wanted)])
    by = {a: x for a, x in tr.groupby("account")}
    d = tr.exit - tr.entry
    print(
        "follower positions",
        len(tr),
        f"ended by the 30 day rule {(d >= count.LONGEST).mean():.4f}",
        "middle hours",
        d.median() / 12,
    )
    seat = {a: p for a, x in by.items() if (p := count.seated(x)) is not None}
    n_all = n_take = over = cases = carry = only_carry = active = 0
    for m in count.JUDGED:
        lo, hi = count.edge(m), count.edge(m + 1)
        for a in pools[m]:
            p = seat.get(a)
            if p is None:
                continue
            x = by[a]
            n_all += ((x.entry >= lo) & (x.entry < hi)).sum()
            q = p[(p.entry >= lo) & (p.entry < hi)]
            n_take += len(q)
            old = p[(p.entry < lo) & (p.exit > lo)]
            cases += 1
            carry += len(old) > 0
            only_carry += len(old) > 0 and len(q) == 0
            active += len(q) > 0
            if len(q) and len(old):
                w = old.share.abs().sum()
                over += w + 1 / max(1, round(1 / q.share.abs().iloc[0])) > 1 + 1e-9
    print(
        "account-months",
        cases,
        "left out for lack of a place %.3f" % (1 - n_take / n_all),
        "open at the turn %.3f" % (carry / cases),
        "open at the turn and nothing new %.3f" % (only_carry / cases),
        "opens something %.3f" % (active / cases),
        "old positions plus one new exceed the stake %.3f" % (over / cases),
    )

    # one person: at least half (and 5) of the openings within 60 s of another's, same coin and side
    for sec in (60,):
        out = []
        for m in count.JUDGED:
            o = life[life.account.isin(pools[m]) & (life.month >= m - 6) & (life.month < m)]
            o = tr[
                tr.account.isin(pools[m])
                & (tr.entry < count.edge(m))
                & (tr.entry >= count.edge(max(count.MONTHS[0], m - 6)))
            ]
            total = o.groupby("account").size()
            hits = {}
            for _, x in o.sort_values("start").groupby(["coin", "sign"]):
                s, a = x.start.to_numpy(), x.account.to_numpy()
                hi = np.searchsorted(s, s + sec, side="right")
                for i in range(len(s)):
                    for j in range(i + 1, hi[i]):
                        if a[i] != a[j]:
                            hits.setdefault((a[i], a[j]), set()).add(i * 1000003 + s[i])
                            hits.setdefault((a[j], a[i]), set()).add(j * 1000003 + s[j])
            bad = {k[0] for k, v in hits.items() if len(v) >= 5 and len(v) >= total[k[0]] / 2}
            out.append(len(bad))
        print("accounts by month that are a twin of another at", sec, "s", out)

    close, paid = count.prices(pairs)
    start = count.edge(count.JUDGED[0])
    i = [pairs.index(p) for p in ("BTCUSDT", "ETHUSDT", "SOLUSDT")]
    print(
        "funding a year BTC ETH SOL, market data",
        np.round(paid[start:, i].sum(axis=0) / ((count.BARS - start) / 288) * 365, 3),
    )
    sh = tr[tr.sign < 0]
    hit = 0
    for e, x, k in zip(sh.entry, sh.exit, sh.coin, strict=False):
        hit += np.nanmax(close[e : x + 1, k]) >= 1.9 * close[e, k]
    print("shorts", len(sh), "reach 1.9 times the entry", int(hit))
    change = np.zeros_like(close)
    change[1:] = np.nan_to_num(close[1:] / close[:-1] - 1 - paid[1:])
    narrow = np.array([p in ("BTCUSDT", "ETHUSDT", "SOLUSDT") for p in pairs])
    count.FULL = np.cumsum(change, axis=0)
    runs = count.FULL[:: count.DAY]
    lead = {a: count.own_lead(p, runs, narrow)[0] for a, p in seat.items()}
    rng = np.random.default_rng(7)
    same, sc, formula, traits = [], [], [], {"longs": ([], []), "hold": ([], []), "dealt": ([], [])}
    for m in count.JUDGED:
        lo, hi = count.edge(m), count.edge(m + 1)
        dd = slice(lo // count.DAY, hi // count.DAY)
        pool = [a for a in pools[m] if a in seat]
        y1 = np.array([lead[a][dd].sum() for a in pool])
        y2 = []
        for a in pool:
            p = seat[a]
            q = p[(p.entry >= lo) & (p.entry < hi)]
            # usual result of the month = gain of all held in the month - lead
            g = 0.0
            for e, x, k, w in zip(q.entry, q.exit, q.coin, q.share, strict=False):
                g += w * (count.FULL[x, k] - count.FULL[e, k]) - 2 * abs(w) * (
                    count.FEE + (count.NARROW if narrow[k] else count.WIDE)
                )
            h = 0.0
            for e, x, k, w in zip(p.entry, p.exit, p.coin, p.share, strict=False):
                if e < hi and x > lo:
                    h += w * (count.FULL[min(x, hi), k] - count.FULL[max(e, lo), k])
                    h -= (
                        abs(w)
                        * (count.FEE + (count.NARROW if narrow[k] else count.WIDE))
                        * ((lo <= e < hi) + (lo <= x < hi))
                    )
            y2.append(g - (h - lead[a][dd].sum()))
        y2 = np.array(y2)
        y1, y2 = y1 - y1.mean(), y2 - y2.mean()
        same.append(pd.Series(y1).corr(pd.Series(y2), method="spearman"))
        sc.append((y1.std(), y2.std(), (np.quantile(y1, 0.84) - np.quantile(y1, 0.16)) / 2))
        # what a rank correlation of 0.03 brings the 50 best with these scatters (dealt score)
        for rho in (0.03,):
            order = np.sort(y1)
            n = len(order)
            res = []
            for _ in range(4000):
                u = rng.standard_normal(n)
                v = 2 * np.sin(np.pi * rho / 6) * u + np.sqrt(
                    1 - (2 * np.sin(np.pi * rho / 6)) ** 2
                ) * rng.standard_normal(n)
                rk = v.argsort().argsort()
                res.append(order[rk][np.argpartition(-u, 50)[:50]].mean())
            formula.append((np.mean(res), rho * y1.std() * 1.70, len(pool)))
        longs = np.array([(by[a][by[a].entry < lo].sign > 0).mean() for a in pool])
        hold = np.array(
            [(by[a][by[a].entry < lo].exit - by[a][by[a].entry < lo].entry).median() for a in pool]
        )
        for nme, v in (("longs", longs), ("hold", hold), ("dealt", rng.random(len(pool)))):
            for j, y in enumerate((y1, y2)):
                traits[nme][j].append(pd.Series(v).corr(pd.Series(y), method="spearman"))
    print(
        "rank corr of the count's y with the plan's y, mean, least",
        np.mean(same).round(3),
        np.min(same).round(3),
    )
    print("scatter: count's y, plan's y, count's middle 68%", np.mean(sc, axis=0).round(3))
    f = np.array(formula)
    print(
        "gain of the 50 best at rank corr 0.03: simulated a year",
        (f[:, 0].mean() * 30).round(3),
        "formula",
        (f[:, 1].mean() * 30).round(3),
    )
    for k, (a, q) in traits.items():
        print(
            "scatter by month of the rank corr with",
            k,
            f"count's y {np.std(a, ddof=1):.3f} plan's y {np.std(q, ddof=1):.3f}",
        )

    def wk(v):
        return v[: len(v) // 7 * 7].reshape(-1, 7).sum(axis=1)

    def books(pick, name, draws=6):
        rows = []
        for _ in range(draws):
            ch = {m: pick(m) for m in count.JUDGED}
            line, gain, over = count.book_of(ch, seat, change, narrow)
            s = np.zeros(len(over))
            for m, who in ch.items():
                q = slice(count.edge(m) // count.DAY, count.edge(m + 1) // count.DAY)
                s[q.start - start // count.DAY : q.stop - start // count.DAY] = (
                    np.sum([lead[a][q] for a in who], axis=0) * count.STAKE
                )
            L, G, X = count.centred(over), count.centred(gain), count.centred(s)
            rows.append(
                (
                    line["gross"],
                    line["most"],
                    line["net"],
                    line["cost"],
                    G.std() * 365**0.5,
                    L.std() * 365**0.5,
                    wk(L).std() * 52**0.5,
                    X.std() * 365**0.5,
                    np.corrcoef(wk(L), wk(X))[0, 1],
                )
            )
        print(
            name,
            "gross most net cost swing_book swing_lead lead_by_week swing_sum_of_leads corr",
            np.median(rows, axis=0).round(3),
            flush=True,
        )

    P = {m: np.array([a for a in pools[m] if a in seat]) for m in count.JUDGED}

    def trait(fn, sign):
        def pick(m):
            v = np.array([fn(by[a][by[a].entry < count.edge(m)]) for a in P[m]])
            return P[m][np.argsort(-sign * v, kind="stable")[:50]]

        return pick

    books(lambda m: rng.choice(P[m], 50, replace=False), "dealt")
    books(trait(lambda x: (x.sign > 0).mean() + 1e-4 * len(x), 1), "most long", 1)
    books(trait(lambda x: (x.sign > 0).mean(), -1), "most short", 1)
    books(trait(lambda x: len(x), 1), "most positions", 1)
    books(trait(lambda x: x.sign[-20:].mean(), 1), "latest twenty long", 1)
    books(trait(lambda x: x.sign[-20:].mean(), -1), "latest twenty short", 1)
    books(trait(lambda x: (~x.coin.isin(i)).mean(), 1), "most small coins", 1)

    o = b[opens_sum]
    print(
        "size at opening, dollars, median and 95%",
        o.sizeDeltaUsd.quantile([0.5, 0.95]).round().tolist(),
    )
    sh_ = pd.concat(seat.values()).share.abs()
    print(
        "places: median",
        round(1 / sh_.median(), 1),
        f"positions with a stake under 100 dollars {(sh_ * 1250 < 100).mean():.3f}",
    )


def program():
    """The quant's modules in follow/, only read; `short` is his world with short-lived accounts."""
    here = Path(__file__).parent / "follow"
    sys.path.insert(0, str(here))
    import load
    import rules
    import study
    import world

    old, new = "40 + rng.exponential(170, n)", "15 + rng.exponential(70, n)"
    text = (here / "world.py").read_text()
    if old not in text:
        raise SystemExit("world.py has changed")
    short = types.ModuleType("short_world")
    sys.modules["short_world"] = short
    exec(compile(text.replace(old, new), "short_world", "exec"), short.__dict__)
    return load, rules, study, world, short


def first_seen(ch):
    first = np.full(len(ch.ids), 2**62)
    np.minimum.at(first, ch.account, ch.time)
    return first


def gates(worlds, seed, kind, lives):
    """Second look: made-up accounts without skill on REAL prices to 2024, through his program."""
    load, rules, study, world, short = program()
    cal = rules.dev()
    mk = load.load_market(cal)
    maker, slow = (short, 5200) if lives == "short" else (world, 1800)
    out = []
    for i in range(worlds):
        t = maker.rows(cal, maker.Plan(slow=slow), seed + i, mk)
        if kind == "long":
            t["isLong"] = True
        if kind == "own side":
            t["isLong"] = (t.account.to_numpy() // 1_000_003) % 3 > 0
        ch = load.changes_from(x for _, x in maker.by_month(t, cal))
        first = first_seen(ch)
        s = study.Study(study.Accounts(ch, cal), mk)
        young = [
            ((rules.ZERO + cal.first_day(m) * 86400 - first[s.eligible[m]]) / 86400 < 28).mean()
            for m in cal.judged
        ]
        gap = np.mean([np.subtract(*s.best_and_rest(m)) for m in cal.judged])
        lead = s.book().lead(mk)[cal.day(rules.LEAD_FROM) :].mean() * 365
        lasts = s.leads
        counted = np.cumsum(lasts.counts, axis=1) > 0
        begin = np.where(counted.any(axis=1), counted.argmax(axis=1), cal.days)
        early = np.arange(cal.days)[None, :] < (begin + 28)[:, None]
        lasts.net[early], lasts.counts[early] = 0, False
        s.__dict__.pop("ranking", None)
        later = np.mean([np.subtract(*s.best_and_rest(m)) for m in cal.judged])
        out.append((gap, later, lead, np.mean(young)))
    gap, later, lead, young = np.array(out).T
    print(f"{kind}, lives {lives}, {worlds} worlds, younger than 28 days {young.mean():.3f}")
    for name, x in (("as written", gap), ("without the first 28 days of an account", later)):
        error = x.std(ddof=1) / worlds**0.5
        both = ((x >= 0.005) & (lead > 0)).mean()
        print(f"  {name}: gap {x.mean():.5f} error {error:.5f} passes A {(x >= 0.005).mean():.2f}")
        print(f"  A and B {both:.2f}, correlation {np.corrcoef(x, lead)[0, 1]:.2f}")
    print(f"  net lead of the book {lead.mean():.3f}, passes B {(lead > 0).mean():.2f}", flush=True)


def extremes():
    """Second look, real files: eligible, age, and what one account adds to the gap of fifty drawn
    at random, leads centred within the month. No score is computed."""
    load, rules, study, _, _ = program()
    from follow import Places, leads, seated, trades

    cal = rules.dev()
    ch = load.load_changes(cal)
    first = first_seen(ch)
    who = study.Accounts(ch, cal)
    mk = load.load_market(cal)
    coin = rules.markets().contract.map({n: i for i, n in enumerate(mk.names)}).to_numpy()
    t = trades(who.pos, coin, mk)
    table = leads(seated(t, Places(t, cal)), who.ever, mk)
    young, centre = [], []
    for m in cal.judged:
        e, lo, hi = who.eligible[m], cal.first_day(m), cal.first_day(m + 1)
        young.append(((rules.ZERO + lo * 86400 - first[e]) / 86400 < 28).mean())
        y = table.net[table.rows(e)][:, lo:hi].sum(axis=1)
        centre.append((e, y - y.mean()))
    print("eligible by month", [len(e) for e, _ in centre])
    print("younger than 28 days", np.round(young, 2))
    print("largest centred lead of one account, by month", [round(y.max(), 2) for _, y in centre])
    rng, gaps, most = np.random.default_rng(1), [], []
    for _ in range(4000):
        gap, parts = 0.0, {}
        for e, y in centre:
            k = rng.choice(len(e), BEST, replace=False)
            gap += (y[k].mean() - (y.sum() - y[k].sum()) / (len(y) - BEST)) / len(centre)
            for a, v in zip(e[k], y[k], strict=True):
                parts[a] = parts.get(a, 0.0) + v / BEST / len(centre)
        gaps.append(gap)
        most.append(max(parts.values()))
    gaps, most = np.array(gaps), np.array(most)
    on = gaps >= 0.005
    print(f"fifty at random: scatter of the gap {gaps.std():.5f}, passes {on.mean():.3f}")
    print(f"best account adds {np.median(most):.5f}, at most {most.max():.5f}")
    print(f"passes that hang on it {((gaps - most)[on] < 0.005).mean():.2f}")


def main(histories, block, kind):
    real = hourly()
    found = []
    for i in range(histories):
        rng = np.random.default_rng([20261229, i, block])
        found.append(one(deal(real, block, rng), kind, rng))
    print(f"{kind}, {histories} histories, block {block}", flush=True)
    for k in found[0]:
        v = np.array([f[k] for f in found], dtype=float)
        print(f"  {k:44s} mean {v.mean():7.3f}  error {v.std(ddof=1) / len(v) ** 0.5:.3f}")


if __name__ == "__main__":
    if sys.argv[1] == "traits":
        traits_of(sys.argv[2])
        sys.exit()
    if sys.argv[1] == "gates":
        gates(int(sys.argv[2]), int(sys.argv[3]), sys.argv[4], sys.argv[5])
        sys.exit()
    if sys.argv[1] == "extremes":
        extremes()
        sys.exit()
    main(int(sys.argv[1]), int(sys.argv[2]), sys.argv[3])
