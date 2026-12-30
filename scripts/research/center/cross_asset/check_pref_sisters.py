"""Independent recount of the screen cross_asset-r04 (preferred sisters), from the plan alone.

Choices where the plan is open are arguments of `Rule`; the defaults are the checker's readings,
written down before the quant's code or output was opened. Every input is cut at 2018-12-31.
Statistics only are printed.
"""

import json
import os
import sys
from dataclasses import asdict, dataclass, replace

import numpy as np
import pandas as pd

SCRATCH = "/private/tmp/claude-501/s/873273256953/scratchpad/cross_asset"
OUT = f"{SCRATCH}/checker_result"
STORE = os.environ["QUANTDESK_STORE"]
CUT = pd.Timestamp("2018-12-31")


@dataclass(frozen=True)
class Rule:
    gap: str = "pair"  # pair: held against candidate; score: difference of cheapness
    same_on_both: bool = True  # the same candidate has to pass on both sessions
    size_at: str = "trade"  # dollars deciding the half spread: at t-1 ("trade") or at the draw
    hard_both_books: bool = True  # worse fill also for the yardstick
    hard_extra_half: bool = True  # second half spread a side at the hard fill
    hard_worse: bool = True  # worse of close and next middle at the hard fill
    hard_entry_only: bool = False  # worse price and extra half spread on buys only
    ended_cost: bool = False  # charge a sale on a line that ended
    leave_reinvest: bool = True  # yardstick puts a leaving line into its sisters
    ran_in: int = 1  # number of lists drawn before January 2015 (floor to stay)
    set_at: str = "first"  # new list filled at the month's first close, or the last close before it


def load():
    lines = pd.read_parquet(f"{SCRATCH}/r04_lines.parquet")
    lines = lines[(lines.kind == "pfd") & lines.cik.notna()]
    st = pd.read_parquet(f"{SCRATCH}/r04_stocks.parquet")
    st["date"] = pd.to_datetime(st.date)
    st = st[(st.date <= CUT) & (st.date >= "2013-01-01") & st.ticker.isin(lines.ticker)]
    n = st.groupby("ticker").size()
    st = st[st.ticker.isin(n[n >= 63].index)]
    dv = pd.read_parquet(f"{SCRATCH}/r04_dividends.parquet")
    dv = dv[(dv.date <= CUT) & dv.ticker.isin(st.ticker)]
    ses = pd.DatetimeIndex(np.sort(st.date.unique()))

    def wide(col):
        return st.pivot(index="date", columns="ticker", values=col).reindex(ses)

    px = wide("closeunadj")
    close = wide("close")
    mid = (wide("high") + wide("low")) / 2 * px / close
    dollars = close * wide("volume")
    names = list(px.columns)
    col = {x: i for i, x in enumerate(names)}
    div = np.zeros(px.shape)
    where = ses.searchsorted(dv.date.values)
    for (tk, value), k in zip(dv[["ticker", "value"]].values, where, strict=True):
        if k < len(ses):
            div[k, col[tk]] += value
    cik = lines.set_index("ticker").cik.astype(str)

    # state of the dividends at each close
    fresh = np.zeros(px.shape, bool)  # last dividend at most 100 days ago
    steady = np.zeros(px.shape, bool)
    for tk, g in dv.sort_values(["ticker", "date"]).groupby("ticker"):
        i = col[tk]
        dates, values = g.date.values, g["value"].values
        count = dates.searchsorted(ses.values, side="right")
        ok = {}
        for k in range(1, len(values) + 1):
            rest = values[1:k] if k > 1 else values[:1]
            m = np.median(rest)
            off = int((np.abs(rest / m - 1) > 0.02 + 1e-9).sum())
            ok[k] = off <= (1 if len(rest) >= 4 else 0)
        for t in range(len(ses)):
            k = count[t]
            if k:
                fresh[t, i] = (ses[t] - pd.Timestamp(dates[k - 1])).days <= 100
                steady[t, i] = ok[k]
    lastdiv = np.full(px.shape, np.nan)
    lastdiv[div > 0] = div[div > 0]
    lastdiv = pd.DataFrame(lastdiv).ffill().values

    def value_of(price):
        step = np.log((price + pd.DataFrame(div, ses, names)) / price.shift(1))
        v = step.fillna(0).cumsum()
        return v.where(price.notna()).values

    notfile = set(dv.ticker[dv.how != "file"])
    med = dollars.rolling(63, min_periods=21).median().values
    return dict(
        ses=ses,
        names=names,
        issuer=[cik[x] for x in names],
        px=px.values,
        mid=mid.values,
        div=div,
        dollars=dollars.values,
        med=med,
        fresh=fresh,
        steady=steady,
        lastdiv=lastdiv,
        v={"close": value_of(px), "mid": value_of(mid)},
        allfile=np.array([x not in notfile for x in names]),
        cache={},
    )


def pair_gap(d, i, j, on):
    """Gap of line i against sister j at every session (NaN below 60 shared sessions)."""
    a, b = (i, j) if i < j else (j, i)
    key = (on, a, b)
    if key not in d["cache"]:
        x = pd.Series(d["v"][on][:, a] - d["v"][on][:, b]).dropna()
        g = x - x.rolling(126, min_periods=60).mean()
        full = g.reindex(range(len(d["ses"]))).ffill().values
        d["cache"][key] = full
    g = d["cache"][key]
    return g if i < j else -g


def cheapness(d, members, t, on):
    """Mean gap of each line to its listed sisters at the close of t."""
    out = {}
    for i in members:
        g = [pair_gap(d, i, j, on)[t] for j in members if j != i]
        g = [x for x in g if x == x]
        if g:
            out[i] = float(np.mean(g))
    return out


def draws(d, rule, keep):
    """Month starts from 2015 and the line test used at each draw."""
    ses = d["ses"]
    month = ses.to_period("M")
    first = [k for k in range(1, len(ses)) if month[k] != month[k - 1]]
    if rule.set_at == "last":
        first = [k - 1 for k in first]
        pos = next(n for n, k in enumerate(first) if ses[k + 1] >= pd.Timestamp("2015-01-01"))
    else:
        pos = next(n for n, k in enumerate(first) if ses[k] >= pd.Timestamp("2015-01-01"))
    return first[pos - rule.ran_in :], first[pos]


def line_test(d, t, floor_low, keep):
    px = d["px"][t]
    floor = np.where(floor_low, 50_000.0, 100_000.0)
    with np.errstate(invalid="ignore"):
        ok = (px >= 10) & (px <= 35) & (d["med"][t] >= floor)
    return ok & d["fresh"][t] & d["steady"][t] & keep


def monthly_lists(d, rule, keep):
    """Simulate the list: draws, hysteresis and departures inside the month."""
    firsts, start = draws(d, rule, keep)
    alive = ~np.isnan(d["px"])
    n = len(d["ses"])
    lead = 1 if rule.set_at == "last" else 2  # sessions from the draw to the fill
    on = np.zeros(len(d["names"]), bool)
    lists, newlist = {}, {}
    marks = set(firsts)
    pending = None
    for t in range(firsts[0] - 2, n):
        if t + lead in marks:  # t is the last close but one of its month
            pending = line_test(d, t, on, keep) & alive[t]
        if t in marks:
            on = pending & alive[t] & d["fresh"][t - 1] & d["steady"][t - 1]
            newlist[t] = True
        else:
            on = on & alive[t] & d["fresh"][t - 1] & d["steady"][t - 1]
        lists[t] = on.copy()
    return firsts, start, lists


def half(d, i, t):
    return 0.0017 if d["med"][t, i] > 300_000 else 0.0025


def fill_cost(d, rule, i, t, buy, mode, on, book, draw):
    """Cost of one side as a share of the traded value."""
    if mode == "free":
        return 0.0
    hs = half(d, i, t - 1 if rule.size_at == "trade" else draw)
    if mode == "head" or (not book and not rule.hard_both_books):
        return hs
    if rule.hard_entry_only and not buy:
        return hs
    cost = hs * (2 if rule.hard_extra_half else 1)
    price = d["px"][t, i]
    if rule.hard_worse and t + 1 < len(d["ses"]) and d["mid"][t + 1, i] == d["mid"][t + 1, i]:
        nxt = d["mid"][t + 1, i] + d["div"][t + 1, i]
        cost += max(0.0, nxt / price - 1) if buy else max(0.0, 1 - nxt / price)
    return cost


def run_a(d, rule, mode="head", on="close", keep=None, out_issuers=()):
    """Variant (a) and its yardstick. mode: free, head, hard."""
    keep = np.ones(len(d["names"]), bool) if keep is None else keep
    keep = keep & np.array([x not in out_issuers for x in d["issuer"]])
    firsts, start, lists = monthly_lists(d, rule, keep)
    price = d["px"] if on == "close" else d["mid"]
    ses, iss = d["ses"], d["issuer"]
    n = len(ses)
    cap = {"book": 1.0, "yard": 1.0}
    cash = {"book": {}, "yard": {}}  # issuer -> idle money
    hold_y = {}  # issuer -> {line: value}
    hold_b = {}  # issuer -> [line, value]
    values, contrib, month_rows = [], {}, []
    count = dict(free=0, forced=0, ended=0, start=0, free_old=0, nogap=0)
    since = {}
    cases = []
    draw = start
    for t in range(start, n):
        before = dict(cap)
        pnl = {"book": {}, "yard": {}}

        def book_pnl(kind, who, x, store=pnl):
            store[kind][who] = store[kind].get(who, 0.0) + x

        # mark to market, pay out ended lines
        if t > start:
            for who, pos in hold_y.items():
                for i in list(pos):
                    if price[t, i] == price[t, i]:
                        new = pos[i] * (price[t, i] + d["div"][t, i]) / price[t - 1, i]
                        book_pnl("yard", who, new - pos[i])
                        pos[i] = new
                    else:
                        v = pos.pop(i)
                        back = v * (0.7 if price[t - 1, i] < 15 else 1.0)
                        if rule.ended_cost:
                            back *= 1 - fill_cost(d, rule, i, t - 1, False, mode, on, False, draw)
                        book_pnl("yard", who, back - v)
                        cash["yard"][who] = cash["yard"].get(who, 0.0) + back
            for who, (i, v) in list(hold_b.items()):
                if price[t, i] == price[t, i]:
                    new = v * (price[t, i] + d["div"][t, i]) / price[t - 1, i]
                    book_pnl("book", who, new - v)
                    hold_b[who][1] = new
                else:
                    back = v * (0.7 if price[t - 1, i] < 15 else 1.0)
                    if rule.ended_cost:
                        back *= 1 - fill_cost(d, rule, i, t - 1, False, mode, on, True, draw)
                    book_pnl("book", who, back - v)
                    cash["book"][who] = cash["book"].get(who, 0.0) + back
                    del hold_b[who]
                    count["ended"] += 1
        onlist = lists[t]
        groups = {}
        for i in np.flatnonzero(onlist):
            groups.setdefault(iss[i], []).append(int(i))
        new_month = t in firsts

        def cost(i, buy, book, t=t, draw=draw):
            return fill_cost(d, rule, i, t, buy, mode, on, book, draw)

        if new_month:
            draw = t - (1 if rule.set_at == "last" else 2)
            usable = {}
            for who, m in groups.items():
                if len(m) >= 2:
                    if cheapness(d, m, t - 1, on):
                        usable[who] = sorted(m)
                    else:
                        count["nogap"] += 1
            total_y = sum(sum(p.values()) for p in hold_y.values()) + sum(cash["yard"].values())
            total_b = sum(v for _, v in hold_b.values()) + sum(cash["book"].values())
            if t == start:
                total_y = total_b = 1.0
            stake_y, stake_b = total_y / len(usable), total_b / len(usable)
            debt = {"book": 0.0, "yard": 0.0}  # costs of lines no holding carries on
            month_rows.append(dict(date=ses[t], issuers=len(usable),
                                   lines=sum(len(m) for m in usable.values())))
            for who in set(hold_y) | set(usable):
                old = hold_y.get(who, {})
                target = {i: stake_y / len(usable[who]) for i in usable.get(who, [])}
                new = {}
                for i in set(old) | set(target):
                    delta = target.get(i, 0.0) - old.get(i, 0.0)
                    paid = abs(delta) * cost(i, delta > 0, False)
                    book_pnl("yard", who, -paid)
                    if i in target:
                        new[i] = target[i] - paid
                    else:
                        debt["yard"] += paid
                if new:
                    hold_y[who] = new
                else:
                    hold_y.pop(who, None)
            for who in set(hold_b) | set(usable):
                m = usable.get(who)
                held = hold_b.get(who)
                if m is None:
                    if held:
                        paid = held[1] * cost(held[0], False, True)
                        book_pnl("book", who, -paid)
                        debt["book"] += paid
                        del hold_b[who]
                    continue
                c = cheapness(d, m, t - 1, on)
                line = held[0] if held else None
                target = line if line in m else min(c, key=c.get)
                if held and target == line:
                    target = switch(d, rule, m, line, t, on) or line
                    if target != line:
                        count["free"] += 1
                        count["free_old"] += t - since[who] > 126
                elif held:
                    count["forced"] += 1
                else:
                    count["start"] += 1
                if held and target == line:
                    delta = stake_b - held[1]
                    paid = abs(delta) * cost(line, delta > 0, True)
                else:
                    paid = stake_b * cost(target, True, True)
                    if held:
                        paid += held[1] * cost(line, False, True)
                        cases.append((t, line, target))
                    since[who] = t
                book_pnl("book", who, -paid)
                hold_b[who] = [target, stake_b - paid]
            cash = {k: {"": -x} for k, x in debt.items()}
        else:
            # lines that left the list are sold at this close
            for who, pos in hold_y.items():
                gone = [i for i in pos if not onlist[i]]
                if not gone:
                    continue
                rest = [i for i in pos if onlist[i]]
                for i in gone:
                    v = pos.pop(i)
                    paid = v * cost(i, False, False)
                    money = v - paid
                    book_pnl("yard", who, -paid)
                    if rest and rule.leave_reinvest:
                        for j in rest:
                            part = money / len(rest)
                            fee = part * cost(j, True, False)
                            book_pnl("yard", who, -fee)
                            pos[j] += part - fee
                    else:
                        cash["yard"][who] = cash["yard"].get(who, 0.0) + money
            for who, (line, v) in list(hold_b.items()):
                m = groups.get(who, [])
                if not onlist[line]:
                    paid = v * cost(line, False, True)
                    if m:
                        c = cheapness(d, m, t - 1, on)
                        target = min(c, key=c.get) if c else m[0]
                        fee = (v - paid) * cost(target, True, True)
                        hold_b[who] = [target, v - paid - fee]
                        book_pnl("book", who, -paid - fee)
                        cases.append((t, line, target))
                        since[who] = t
                    else:
                        cash["book"][who] = cash["book"].get(who, 0.0) + v - paid
                        book_pnl("book", who, -paid)
                        del hold_b[who]
                    count["forced"] += 1
                    continue
                target = switch(d, rule, m, line, t, on)
                if target is None:
                    continue
                paid = v * cost(line, False, True)
                fee = (v - paid) * cost(target, True, True)
                book_pnl("book", who, -paid - fee)
                hold_b[who] = [target, v - paid - fee]
                count["free"] += 1
                count["free_old"] += t - since[who] > 126
                since[who] = t
                cases.append((t, line, target))
        cap["yard"] = before["yard"] + sum(pnl["yard"].values())
        cap["book"] = before["book"] + sum(pnl["book"].values())
        for side, held_value in (("yard", sum(sum(p.values()) for p in hold_y.values())),
                                 ("book", sum(x for _, x in hold_b.values()))):
            assert abs(held_value + sum(cash[side].values()) - cap[side]) < 1e-9, (side, ses[t])
        for who in set(pnl["book"]) | set(pnl["yard"]):
            x = pnl["book"].get(who, 0.0) / before["book"]
            x -= pnl["yard"].get(who, 0.0) / before["yard"]
            contrib[who] = contrib.get(who, 0.0) + x
        values.append((ses[t], cap["book"], cap["yard"]))
    v = pd.DataFrame(values, columns=["date", "book", "yard"]).set_index("date")
    return dict(values=v, contrib=contrib, count=count, months=pd.DataFrame(month_rows),
                changes=cases)


def switch(d, rule, members, line, t, on):
    """The line to change into at the close of t, or None (signal from t-2 and t-1)."""
    if len(members) < 2:
        return None
    now = cheapness(d, members, t - 1, on)
    if not now:
        return None
    best = min(now, key=now.get)
    if best == line:
        return None
    for s in (t - 1, t - 2):
        c = now if s == t - 1 else cheapness(d, members, s, on)
        cand = best
        if not rule.same_on_both:
            if not c:
                return None
            cand = min(c, key=c.get)
        if cand == line:
            return None
        if rule.gap == "pair":
            g = pair_gap(d, line, cand, on)[s]
        else:
            g = c.get(line, np.nan) - c.get(cand, np.nan)
        if not g > 0.02:
            return None
    return best


def monthly(v):
    m = v[v.index >= "2015-01-01"].resample("ME").last()
    return m / m.shift(1).fillna(1.0) - 1


def boot_error(x, block=3, draws_n=10_000, seed=1):
    """Error of the yearly mean from circular blocks of months."""
    rng = np.random.default_rng(seed)
    x = np.asarray(x)
    n = len(x)
    k = int(np.ceil(n / block))
    starts = rng.integers(0, n, (draws_n, k))
    idx = (starts[:, :, None] + np.arange(block)) % n
    means = x[idx.reshape(draws_n, -1)[:, :n]].mean(axis=1)
    fixed = x[: n // block * block].reshape(-1, block).mean(axis=1)
    return float(means.std() * 12), float(fixed.std(ddof=1) / np.sqrt(len(fixed)) * 12)


def lead_of(res):
    r = monthly(res["values"])
    x = r.book - r.yard
    boot, fixed = boot_error(x)
    years = {int(y): round(float(g.mean() * 1200), 3) for y, g in x.groupby(x.index.year)}
    return dict(lead=float(x.mean() * 1200), se_boot=boot * 100, se_blocks=fixed * 100,
                years=years)


def bills():
    r = pd.read_csv(f"{STORE}/meta/rates.csv", parse_dates=["date"]).set_index("date").dtb3
    return r[r.index <= CUT] / 100


def book_stats(series, ses_first=None):
    """Return a year, swing, largest loss, ratio over T-bills of a daily value series from 1."""
    series = series[series.index >= "2015-01-01"]
    rf = bills().reindex(series.index, method="ffill").shift(1).bfill()
    days = series.index.to_series().diff().dt.days.fillna(1)
    bill = (1 + rf * days / 365).cumprod()
    m = series.resample("ME").last()
    r = m / m.shift(1).fillna(1.0) - 1
    bm = bill.resample("ME").last()
    ex = r - (bm / bm.shift(1).fillna(1.0) - 1)
    full = np.concatenate([[1.0], series.values])
    years = (series.index[-1] - pd.Timestamp("2014-12-31")).days / 365.25
    full_d = pd.Series(np.concatenate([[1.0], series.values]))
    day = full_d.pct_change().dropna().values
    exd = day - (bill / bill.shift(1).fillna(1.0) - 1).values
    return dict(ratio_daily=float(exd.mean() / exd.std(ddof=1) * np.sqrt(252)),
                swing_daily=float(day.std(ddof=1) * np.sqrt(252) * 100),
                cagr252=float(series.iloc[-1] ** (252 / len(series)) - 1) * 100,
                cagr=float(series.iloc[-1] ** (1 / years) - 1) * 100,
                swing=float(r.std() * np.sqrt(12) * 100),
                maxdd=float((full / np.maximum.accumulate(full) - 1).min() * 100),
                ratio=float(ex.mean() * 12 / (ex.std() * np.sqrt(12))),
                bill_cagr=float(bill.iloc[-1] ** (1 / years) - 1) * 100)


def funds(tickers):
    f = pd.read_parquet(f"{STORE}/ext/sharadar/clean/funds.parquet",
                        columns=["ticker", "date", "closeadj"],
                        filters=[("ticker", "in", tickers)])
    f["date"] = pd.to_datetime(f.date)
    f = f[(f.date <= CUT) & (f.date >= "2013-01-01")]
    return f.pivot(index="date", columns="ticker", values="closeadj")


def run_bc(d, rule, variant="b", pff_side=0.0017):
    """Stretched lines against PFF sold short."""
    firsts, start, lists = monthly_lists(d, rule, np.ones(len(d["names"]), bool))
    ses, iss, px, div = d["ses"], d["issuer"], d["px"], d["div"]
    pff = funds(["PFF"]).PFF.reindex(ses).ffill().values
    rf = bills().reindex(ses, method="ffill").values
    dol = pd.DataFrame(d["dollars"])
    five = dol.rolling(5, min_periods=5).mean().values
    cash = 1.0
    pos = {}  # issuer -> case
    done, values = [], []
    equity = 1.0
    for t in range(start, len(ses)):
        days = (ses[t] - ses[t - 1]).days
        if t > start:
            cash *= 1 + rf[t - 1] * days / 365
        for c in pos.values():
            i = c["line"]
            if not c["paid"]:
                if px[t, i] == px[t, i]:
                    c["long"] *= (px[t, i] + div[t, i]) / px[t - 1, i]
                else:
                    c["long"] *= 0.7 if px[t - 1, i] < 15 else 1.0
                    c["paid"] = True
                    cash += c["long"]
            new = c["short"] * pff[t] / pff[t - 1]
            fee = c["short"] * 0.01 * days / 365
            cash -= new - c["short"] + fee
            c["short"] = new
            c["fee"] += fee
        onlist = lists[t]
        groups = {}
        for i in np.flatnonzero(onlist):
            groups.setdefault(iss[i], []).append(int(i))
        if t in firsts:  # an issuer with one line is off a new list
            alone = {w for w, m in groups.items() if len(m) < 2}
        else:
            alone = set()
        left = set()
        for who, c in list(pos.items()):
            i = c["line"]
            out = c["paid"] or not onlist[i] or who in alone or t - c["t"] >= 40
            if not out:
                now = cheapness(d, groups[who], t - 1, "close").get(i)
                out = now is not None and now >= c["gap"] / 3
            if not out:
                continue
            paid = c["short"] * pff_side
            if not c["paid"]:
                fee_l = c["long"] * half(d, i, t - 1)
                paid += fee_l
                cash += c["long"]
            cash -= paid
            c["cost"] += paid
            done.append(c)
            del pos[who]
            left.add(who)
        equity = cash + sum(c["long"] for c in pos.values() if not c["paid"])
        cands = []
        for who, m in groups.items():
            if len(m) < 2 or who in pos or who in left:
                continue
            a, b = cheapness(d, m, t - 1, "close"), cheapness(d, m, t - 2, "close")
            ok = [i for i in a if a[i] < -0.025 and b.get(i, 0) < -0.025]
            if variant == "c":
                ok = [i for i in ok if calm(d, five, m, i, t - 1)]
            if ok:
                i = min(ok, key=a.get)
                cands.append((a[i], who, i))
        for gap, who, i in sorted(cands):
            if len(pos) >= 20:
                break
            stake = equity / 20
            fee_l, fee_s = stake * half(d, i, t - 1), stake * pff_side
            cash -= stake + fee_l + fee_s
            equity -= fee_l + fee_s
            pos[who] = dict(line=i, t=t, gap=gap, stake=stake, long=stake, short=stake,
                            cost=fee_l + fee_s, fee=0.0, paid=False)
        equity = cash + sum(c["long"] for c in pos.values() if not c["paid"])
        values.append((ses[t], equity))
    still = list(pos.values())
    s = pd.Series(dict(values))
    allc = done + still
    before, after = [], []
    for c in allc:
        short_pl = c["short"] - c["stake"]
        gross = (c["long"] - c["stake"] - short_pl) / c["stake"]
        before.append(gross)
        after.append(gross - (c["cost"] + c["fee"]) / c["stake"])
    out = book_stats(s)
    out.update(cases=len(allc), open_at_end=len(still),
               gain_before=float(np.mean(before) * 100), gain_after=float(np.mean(after) * 100))
    return out


def calm(d, five, members, i, s):
    """Volume in this line alone and no close above 25 plus one dividend in 21 sessions."""
    def ratio(j):
        return five[s, j] / d["med"][s, j]

    if not ratio(i) >= 1.5:
        return False
    if any(ratio(j) >= 1.5 for j in members if j != i):
        return False
    return not np.nanmax(d["px"][s - 20 : s + 1, i]) > 25 + d["lastdiv"][s, i]


def report_a(d, rule):
    out = {}
    base = {}
    for mode in ("free", "head", "hard"):
        base[mode] = run_a(d, rule, mode)
        out[mode] = lead_of(base[mode])
    m = base["head"]["months"]
    real = m[m.date.dt.year >= 2015]
    ever = base["head"]["contrib"]
    out["issuers"] = dict(min=int(real.issuers.min()), max=int(real.issuers.max()),
                          mean=float(real.issuers.mean()), lines=float(real.lines.mean()),
                          distinct=len(ever))
    out["counts"] = {k: int(v) for k, v in base["head"]["count"].items()}
    out["books"] = {f"{mode}_{side}": book_stats(base[mode]["values"][side])
                    for mode in ("free", "head", "hard") for side in ("book", "yard")}
    top = sorted(ever, key=ever.get, reverse=True)[:3]
    drop = {}
    for mode in ("free", "head", "hard"):
        drop[f"no_top3_{mode}"] = lead_of(run_a(d, rule, mode, out_issuers=top))
        drop[f"mid_{mode}"] = lead_of(run_a(d, rule, mode, on="mid"))
        drop[f"allfile_{mode}"] = lead_of(run_a(d, rule, mode, keep=d["allfile"]))
    only = run_a(d, rule, "head", keep=d["allfile"])
    drop["allfile_issuers"] = float(only["months"].issuers.mean())
    drop["top3_share_points"] = float(sum(ever[x] for x in top) / 4 * 100)
    out["drop"] = drop
    return out, base


def main():
    os.makedirs(OUT, exist_ok=True)
    d = load()
    rule = Rule()
    what = sys.argv[1] if len(sys.argv) > 1 else "a"
    if what == "his":  # everything again on the quant's two readings that the words support
        r = replace(rule, set_at="last", ran_in=0, hard_extra_half=False)
        out, base = report_a(d, r)
        out["rule"] = asdict(r)
        for mode, res in base.items():
            res["values"].to_csv(f"{OUT}/his_{mode}_daily.csv")
        for v in ("b", "c"):
            for p in (0.0017, 0.0002):
                out[f"{v}_pff{int(p * 1e4)}"] = run_bc(d, r, v, p)
        name = "his"
    elif what == "a":
        out, base = report_a(d, rule)
        out["rule"] = asdict(rule)
        for mode, res in base.items():
            res["values"].to_csv(f"{OUT}/a_{mode}_daily.csv")
        name = "a"
    elif what == "bc":
        out = {f"{v}_pff{int(p * 1e4)}": run_bc(d, rule, v, p)
               for v in ("b", "c") for p in (0.0017, 0.0002)}
        name = "bc"
    else:  # readings of the hard fill and of open sentences, after the figures were saved
        variants = json.loads(sys.argv[2])
        out = {}
        for label, change in variants.items():
            r = replace(rule, **change)
            keep = d["allfile"] if label.endswith("allfile") else None
            res = {mode: run_a(d, r, mode, keep=keep) for mode in ("free", "head", "hard")}
            out[label] = {mode: round(lead_of(x)["lead"], 3) for mode, x in res.items()}
            out[label]["hard_years"] = lead_of(res["hard"])["years"]
            out[label]["books"] = {m: {side: {k: round(z, 3) for k, z in
                                              book_stats(res[m]["values"][side]).items()}
                                       for side in ("book", "yard")} for m in ("head", "hard")}
            out[label]["free_changes"] = res["head"]["count"]["free"]
            out[label]["forced"] = res["head"]["count"]["forced"]
        name = what
    with open(f"{OUT}/{name}.json", "w") as f:
        json.dump(out, f, indent=1, default=float)
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
