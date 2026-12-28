# ruff: noqa: E501, E731, B905, I001, B007, B019, B023, UP031, UP033
"""Checker, crypto-r01: independent recomputation of step 1 of cr_fall_goes_on, written from the plan.

Uses the desk's development tables, the raw 5-minute zips where those have no coin, and the book files.
Nothing of 2025 or later is opened. Nothing under falls/ is imported or read.
    QUANTDESK_STORE=... python fall_step1.py            (main run, stress line, the list of 30)
"""

from __future__ import annotations

import io
import os
import zipfile
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
ARCH = STORE / "ext/crypto_archive"
OUT = STORE / "nl_results/center/crypto/falls_check"
NOT = {"BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "DOTECO", "ALL", "RWUSD", "KGST", "U"}
T0 = pd.Timestamp("2020-01-01")
END = pd.Timestamp("2025-01-01")                       # nothing after this moment
FIRST, LAST = pd.Timestamp("2022-01-01"), pd.Timestamp("2024-12-31")
NH = int((END - T0) / pd.Timedelta("1h"))              # row h: bar that ends at T0 + (h+1) hours
NM = NH * 12                                           # row m: bar that ends at T0 + (m+1) * 5 minutes
ND = NH // 24
SETTINGS = [(n, d, h) for n in (1, 2, 3) for d in (0.2, 0.3) for h in (2, 4, 6)]
FEE, CASE_SHARE, COLLAPSE = 5e-4, 0.10, {"LUNAUSDT/LUNA_CLASSIC", "LUNAUSDT/LUNA2", "FTT", "SRM", "ANC", "RAY"}


def hrow(day: int, hour: int) -> int:
    """Row of the hourly bar that ends at `hour`:00 of date T0 + day."""
    return day * 24 + hour - 1


def tm(mrow: int) -> int:
    """End of a 5-minute row in minutes after T0."""
    return (mrow + 1) * 5


class Data:
    def __init__(self):
        c = pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False)
        um = c[c.market == "um"].reset_index(drop=True)
        load = lambda k: np.array(np.load(DEV / f"um_60/{k}.npy"), np.float64)
        A = {k: load(k) for k in ("open", "high", "close", "quote", "trades", "funding", "hs")}
        names = list(um.coin)
        # ...SETTLED pieces: copies are dropped by the builder; what is left joins the contract of the plain symbol
        # that ended at most one hour before the piece
        keep = ~um.asset.isin(NOT).to_numpy()
        self.joined = []
        for i, r in um.iterrows():
            if "SETTLED" not in r.symbol:
                continue
            plain = r.symbol.replace("SETTLED", "")
            on = np.flatnonzero(A["trades"][i] > 0)
            for j in np.flatnonzero(um.symbol.to_numpy() == plain):
                his = np.flatnonzero(A["trades"][j] > 0)
                before = his[his < on[0]]
                if len(before) and on[0] - before[-1] <= 2:      # ended at most one hour before
                    for k in ("open", "high", "close", "quote", "trades", "funding", "hs"):
                        A[k][j][on] = A[k][i][on]
                    keep[i] = False
                    self.joined.append((r.coin, um.coin[j], len(on)))
                    break
        ix = np.flatnonzero(keep)
        self.um = um.iloc[ix].reset_index(drop=True)
        self.names = [names[i] for i in ix]
        self.N = len(ix)
        for k, v in A.items():
            setattr(self, k, v[ix])                        # coin x hour
        self.on = self.trades > 0
        self.btc = self.names.index("BTCUSDT/BTC/0")
        self.eth = self.names.index("ETHUSDT/ETH/0")
        self.no_case = np.zeros(self.N, bool)
        self.no_case[[self.btc, self.eth]] = True
        self.hour_exists = self.on[self.btc]
        self.cf = pd.DataFrame(self.close.T).ffill().to_numpy().T          # last traded close
        cf5 = pd.DataFrame(self.close.T).ffill(limit=120).to_numpy().T     # for returns: at most five days old
        # days: row k = the UTC day that ends at 00:00 of date T0 + k
        q = self.quote[:, : ND * 24].reshape(self.N, ND, 24).sum(2)
        t = self.on[:, : ND * 24].reshape(self.N, ND, 24).any(2)
        self.q = np.concatenate([np.zeros((self.N, 1)), q], 1)
        self.t = np.concatenate([np.zeros((self.N, 1), bool), t], 1)
        self.c = np.concatenate([np.full((self.N, 1), np.nan), cf5[:, 23 : ND * 24 : 24]], 1)
        self.age = self.t.cumsum(1)
        self.med30 = pd.DataFrame(self.q.T).rolling(30, min_periods=30).median().to_numpy().T
        r1 = np.full(self.c.shape, np.nan)
        r1[:, 1:] = self.c[:, 1:] / self.c[:, :-1] - 1
        r1[~self.t] = np.nan
        self.sd = pd.DataFrame(r1.T).rolling(30, min_periods=20).std().to_numpy().T
        # 5 minutes
        done = pd.read_json(DEV / "um_5/done.json", typ="series")["names"]
        self.row5 = {n: i for i, n in enumerate(done)}
        self.m_high = np.load(DEV / "um_5/high.npy", mmap_mode="r")
        self.m_close = np.load(DEV / "um_5/close.npy", mmap_mode="r")
        self.m_open = np.load(DEV / "um_5/open.npy", mmap_mode="r")
        self.raw5_used = set()

    # ------------------------------------------------------------------- 5-minute bars of one coin
    @lru_cache(maxsize=400)
    def five(self, i: int):
        name = self.names[i]
        if name in self.row5:
            r = self.row5[name]
            o, h, c = (np.array(x[r], np.float64) for x in (self.m_open, self.m_high, self.m_close))
        else:
            o, h, c = self.raw_five(i)
            self.raw5_used.add(name)
        # joined SETTLED hours have no 5-minute rows in the desk's table
        for piece, into, _ in self.joined:
            if into == name:
                ro, rh, rc = self.raw_five_symbol(piece.split("/")[0])
                fill = ~np.isfinite(c) & np.isfinite(rc)
                o[fill], h[fill], c[fill] = ro[fill], rh[fill], rc[fill]
        nxt = np.where(np.isfinite(c), np.arange(NM), NM)
        nxt = np.minimum.accumulate(nxt[::-1])[::-1]       # first traded bar at or after m
        return o, h, c, nxt

    def raw_five_symbol(self, symbol: str):
        o, h, c = (np.full(NM, np.nan) for _ in range(3))
        for f in sorted((ARCH / "raw/data/futures/um").glob(f"*/klines/{symbol}/5m/*.zip")):
            date = f.stem.split("-5m-")[1]
            if date >= "2025":
                continue
            with zipfile.ZipFile(f) as z:
                body = z.read(z.namelist()[0])
            head = 0 if body[:9] == b"open_time" else None
            d = pd.read_csv(io.BytesIO(body), header=head)
            v = d.to_numpy()
            start = v[:, 0].astype(np.int64)
            start = np.where(start > 10**14, start // 1000, start)
            row = (start - int(T0.value // 10**6)) // 300000
            ok = (row >= 0) & (row < NM) & (v[:, 8].astype(float) > 0)
            o[row[ok]], h[row[ok]], c[row[ok]] = v[ok, 1], v[ok, 2], v[ok, 4]
        return o, h, c

    def raw_five(self, i: int):
        o, h, c = self.raw_five_symbol(self.um.symbol[i])
        hours = np.repeat(self.on[i], 12)                   # keep the life's own hours
        for x in (o, h, c):
            x[~hours] = np.nan
        return o, h, c


# ----------------------------------------------------------------------------------------- cases
def counts_and_falls(D: Data):
    who, fall = {}, {}
    he = D.hour_exists
    days = np.arange(D.c.shape[1])
    six = np.zeros(D.c.shape, bool)
    for k in range(5, ND + 1):
        rows = [hrow(k, 0) - j for j in range(6)]
        rows = [r for r in rows if r >= 0 and he[r]]
        six[:, k] = D.on[:, rows].all(1)
    for n in (1, 2, 3):
        begin = np.zeros(D.c.shape, bool)
        for k in days[n + 1 :]:
            r = hrow(k - n, 0)
            begin[:, k] = D.on[:, r] if he[r] else True
        med = np.full(D.c.shape, np.nan)
        med[:, n:] = D.med30[:, :-n]
        w = (D.age >= 60) & (med >= 1e6) & six & begin
        ret = np.full(D.c.shape, np.nan)
        ret[:, n:] = D.c[:, n:] / D.c[:, :-n] - 1
        m = np.full(D.c.shape[1], np.nan)
        for k in days:
            v = ret[w[:, k], k]
            v = v[np.isfinite(v)]
            if len(v):
                m[k] = np.median(v)
        who[n] = w & np.isfinite(ret)
        fall[n] = (1 + ret) / (1 + m) - 1                   # for every coin; `who` says where it may be used
    return who, fall


def find_cases(D: Data, who, fall):
    cases = {}
    for n in (1, 2, 3):
        for dep in (0.2, 0.3):
            with np.errstate(invalid="ignore"):
                raw = who[n] & (fall[n] <= -dep) & ~D.no_case[:, None]
            out = np.zeros_like(raw)
            for i in np.flatnonzero(raw.any(1)):
                last = -100
                for k in np.flatnonzero(raw[i]):
                    if k - last > 5:
                        out[i, k] = True
                        last = k
            cases[n, dep] = out
    return cases


class Matcher:
    def __init__(self, D: Data, who, fall, cases):
        self.D, self.who, self.fall = D, who, fall
        self.any_case = np.zeros(D.c.shape, bool)
        for m in cases.values():
            self.any_case |= m
        with np.errstate(invalid="ignore"):
            self.fallen = (fall[1] < -0.10) | (fall[2] < -0.10) | (fall[3] < -0.10)

    @lru_cache(maxsize=None)
    def get(self, i: int, k: int, n: int, h: int):
        """(five matched coins or None, number of candidates)."""
        D = self.D
        open_ = self.any_case[:, max(k - h, 0) : k + 1].any(1)
        ok = self.who[n][:, k] & ~self.fallen[:, k] & ~open_ & ~D.no_case
        ok[i] = False
        with np.errstate(invalid="ignore", divide="ignore"):
            f1 = np.log(D.med30[:, k - n])
            f2 = np.log(D.sd[:, k - n])
        ok &= np.isfinite(f1) & np.isfinite(f2)
        cand = np.flatnonzero(ok)
        if len(cand) < 5 or not np.isfinite(f1[i]) or not np.isfinite(f2[i]):
            return None, len(cand)
        d = np.hypot((f1[cand] - f1[i]) / f1[cand].std(), (f2[cand] - f2[i]) / f2[cand].std())
        order = cand[np.argsort(d, kind="stable")]
        order = [j for j in order if D.on[j, hrow(k, 1)]]     # no fill bar: the next nearest
        if len(order) < 5:
            return None, len(cand)
        return tuple(int(j) for j in order[:5]), len(cand)


# ----------------------------------------------------------------------------------------- paths
def mean_coin_falls(D: Data, who) -> np.ndarray:
    """Hourly rows on which the mean of those who count fell 15% or more from the close before."""
    out = []
    for r in range(1, NH):
        k = (r + 1) // 24 if (r + 1) % 24 else (r + 1) // 24 - 1       # date of the day in which the bar lies
        m = who[1][:, k] & D.on[:, r] & D.on[:, r - 1]
        if m.sum() >= 5 and (D.close[m, r] / D.close[m, r - 1] - 1).mean() <= -0.15:
            out.append(r)
    return np.array(out, int)


def next_pause(D: Data, i: int, a: int, b: int):
    """First pause of the coin in the hourly rows (a, ...], starting at or before b. Returns
    (first missing row, first traded row after it or None for an end of the contract)."""
    r = a + 1
    while r <= min(b, NH - 1):
        if not D.on[i, r] and D.hour_exists[r]:
            later = np.flatnonzero(D.on[i, r : r + 121])
            if len(later):
                return r, r + int(later[0])
            if r + 121 < NH:
                return r, None
            return None                                      # the table ends inside the gap
        r += 1
    return None


def exit_of_case(D: Data, i: int, k: int, h: int, stress_rows):
    """How the case of coin i, decided on day k with hold h, ends. Times in minutes after T0."""
    r0 = hrow(k, 1)
    entry = D.close[i, r0]
    r1 = min(hrow(k + h, 1), NH - 1)                          # past the data: the last bar
    o5, h5, c5, nxt = D.five(i)
    level = 1.2 * entry
    m0, m1 = r0 * 12 + 12, r1 * 12 + 11                       # 5-minute rows that end in (fill, exit]
    pause = next_pause(D, i, r0, r1)
    ev = dict(kind="time", t=(r1 + 1) * 60, price=D.cf[i, r1], t5=(r1 + 1) * 60, five_row=r1, five_kind="close")
    if pause:
        a, b = pause
        if b is None:                                         # contract taken off
            last = int(np.flatnonzero(D.on[i, :a])[-1])
            if last <= r1:
                ev = dict(kind="end", t=(last + 1) * 60, price=D.close[i, last], five_row=last, five_kind="close")
                ev["t5"] = ev["t"]
                m1 = min(m1, last * 12 + 11)
        else:                                                 # pause up to five days: first price after it
            ev = dict(kind="pause", t=b * 60 + 5, price=D.open[i, b], five_row=b, five_kind="open")
            ev["t5"] = ev["t"]
            m1 = a * 12 - 1
    # stop on 5-minute bars; the hourly high where 5-minute bars are missing
    stop = None
    seg = h5[m0 : m1 + 1]
    with np.errstate(invalid="ignore"):
        hit = np.flatnonzero(seg >= level)
    if len(hit):
        stop = (m0 + int(hit[0]), float(seg[hit[0]]))
    miss = np.flatnonzero(~np.isfinite(c5[m0 : m1 + 1])) + m0
    for rr in np.unique(miss // 12):
        if D.on[i, rr] and D.high[i, rr] >= level and (stop is None or rr * 12 + 11 < stop[0]):
            stop = (int(rr * 12 + 11), float(D.high[i, rr]))
            break
    if stop is None and ev["kind"] == "pause":                # the first bar after a pause may itself reach the stop
        b = pause[1]
        s = h5[b * 12 : b * 12 + 1]
        if len(s) and np.isfinite(s[0]) and s[0] >= level:
            stop = (b * 12, float(s[0]))
    if stop is not None:
        m, high = stop
        nx = int(nxt[m + 1]) if m + 1 < NM else NM
        nclose = c5[nx] if nx < NM else c5[m]
        paid = max(high, nclose) if np.isfinite(nclose) else high
        ev = dict(kind="stop", t=tm(m), price=float(paid), m=m, five_row=(nx if nx < NM else m),
                  five_kind="m", t5=tm(nx if nx < NM else m), jump=bool(np.isfinite(o5[m]) and o5[m] >= level))
    # stress: every open short closed at the earlier close, the five sold at the later one
    if stress_rows is not None and len(stress_rows):
        for r in stress_rows:
            if r <= r0 or r > r1:
                continue
            te, tl = r * 60, (r + 1) * 60                     # end of the earlier and of the later bar
            if ev["t"] <= te:
                break                                         # closed before the hour began
            ev = dict(kind="stress", t=te, price=D.cf[i, r - 1], five_row=r, five_kind="close", t5=tl)
            break
    ev["entry"] = entry
    return ev


def hs_at(D: Data, i: int, row: int, mult: float) -> float:
    v = D.hs[i, row]
    return (v if np.isfinite(v) else 20e-4) * mult


@lru_cache(maxsize=2000)
def book_day(symbol: str, day: str):
    f = ARCH / f"reduced/data/futures/um/daily/bookDepth/{symbol}/{symbol}-bookDepth-{day}.parquet"
    if day >= "2025" or not f.exists():
        return None
    t = pd.read_parquet(f)
    t = t[t.percentage.abs() == 1]
    return {s: (g.bar_end.to_numpy(), g.notional.to_numpy()) for s, g in t.groupby("percentage")}


def depth_usd(D: Data, i: int, minute: int, buy: bool):
    """Dollars within 1% on the side that is taken, last minute before the fill; (value, from the book)."""
    t = T0 + pd.Timedelta(minutes=minute)
    for day in (t, t - pd.Timedelta(days=1)):
        b = book_day(D.um.symbol[i], str(day.date()))
        side = 1 if buy else -1
        if b is None or side not in b:
            continue
        x, y = b[side]
        p = np.searchsorted(x, np.datetime64(t), side="right") - 1
        if p >= 0:
            if (t - pd.Timestamp(x[p])) <= pd.Timedelta(minutes=10) and y[p] > 0:
                return float(y[p]), True
            break
    return 36000.0, False


# ------------------------------------------------------------------------------------------- run
def book_of_cases(D: Data, cases, matcher, *, first=FIRST, last=LAST, stress_rows=None):
    """Every case that is taken, per setting, with caps; and the list of those not taken."""
    k0, k1 = (first - T0).days, (last - T0).days
    taken, left = [], []
    for s, (n, dep, h) in enumerate(SETTINGS):
        m = cases[n, dep]
        open_until = []                                       # minute of the short's exit
        for k in range(k0, k1 + 1):
            now = (k * 24 + 1) * 60
            open_until = [t for t in open_until if t > now]
            today = np.flatnonzero(m[:, k])
            today = sorted(today, key=lambda i: -D.med30[i, k - n])
            new = 0
            for i in today:
                i = int(i)
                if not D.on[i, hrow(k, 1)]:
                    left.append((s, i, k, "no fill bar"))
                    continue
                five, _ = matcher.get(i, k, n, h)
                if five is None:
                    left.append((s, i, k, "fewer than five candidates"))
                    continue
                if new >= 3:
                    left.append((s, i, k, "cap of three a day"))
                    continue
                if len(open_until) >= 6:
                    left.append((s, i, k, "60 per cent open"))
                    continue
                ev = exit_of_case(D, i, k, h, stress_rows)
                open_until.append(ev["t"])
                new += 1
                taken.append(dict(s=s, i=i, k=k, five=five, **ev))
    return taken, left


def fills(D: Data, taken):
    """Every order: (case, leg, coin, buy?, minute, price, notional per unit of setting money, hs row, hs factor)."""
    out = []
    for c, x in enumerate(taken):
        i, k = x["i"], x["k"]
        r0, t0 = hrow(k, 1), (k * 24 + 1) * 60
        e = x["entry"]
        out.append((c, "short", i, False, t0, e, CASE_SHARE, r0, 1.0, True))
        forced = x["kind"] == "stop" and x["price"] >= 1.45 * e
        x["forced"] = forced
        if x["kind"] == "stop":
            hr = x["m"] // 12 - 1
        elif x["kind"] == "stress":
            hr = x["five_row"] - 1
        elif x["kind"] == "pause":
            hr = x["five_row"] - 1
        else:
            hr = x["five_row"]
        if not forced:
            out.append((c, "short", i, True, x["t"], x["price"], CASE_SHARE * x["price"] / e, hr,
                        2.0 if x["kind"] == "end" else 1.0, False))
        x["legs"] = []
        for j in x["five"]:
            ej = D.close[j, r0]
            price, t5, row = None, x["t5"], x["five_row"]
            # the matched coin's own end before the case's exit
            limit = row // 12 if x["five_kind"] == "m" else row
            on = np.flatnonzero(D.on[j, r0 : limit + 1]) + r0
            lastrow = int(on[-1])
            ended = lastrow < limit and (not D.on[j, lastrow + 1 : lastrow + 121].any()) and lastrow + 121 < NH
            if ended:
                price, t5, hrj = D.close[j, lastrow], (lastrow + 1) * 60, lastrow
            elif x["five_kind"] == "m":                       # next 5-minute bar after the stop
                _, _, c5, nxt = D.five(j)
                m = int(nxt[row]) if row < NM else NM
                if m < NM and tm(m) - tm(row) <= 7200:
                    price, t5 = c5[m], tm(m)
                else:
                    before = np.flatnonzero(np.isfinite(c5[: row + 1]))
                    price = c5[before[-1]]
                hrj = row // 12 - 1
            elif x["five_kind"] == "open":
                price = D.open[j, row] if D.on[j, row] else D.cf[j, row - 1]
                hrj = row - 1
            else:
                price = D.cf[j, row]
                hrj = row - 1 if x["kind"] == "stress" else row
            out.append((c, "long", j, True, t0, ej, CASE_SHARE / 5, r0, 1.0, True))
            out.append((c, "long", j, False, t5, price, CASE_SHARE / 5 * price / ej, hrj, 1.0, False))
            x["legs"].append((j, ej, price, t5))
    return out


def day_of_minute(t: int) -> int:
    """Decision day whose 24 hours (01:00, 01:00] hold the moment."""
    return (t - 61) // 1440


def account(D: Data, taken, *, usd=100_000.0, fee=FEE, spread=1.0, previous_hour=False):
    """Daily parts per case in units of one setting's money: dict of arrays (case x day)."""
    k0 = (FIRST - T0).days
    days = (LAST - FIRST).days + 1
    n = len(taken)
    P = {key: np.zeros((n, days)) for key in ("s_price", "s_fund", "s_cost", "l_price", "l_fund", "l_cost")}

    def add(key, c, k, v):
        P[key][c, min(max(k - k0, 0), days - 1)] += v

    orders = fills(D, taken)
    total = {}
    setting_money = usd / 18
    for c, leg, i, buy, t, price, notional, hr, hsf, entry in orders:
        total[(i, buy, t)] = total.get((i, buy, t), 0.0) + notional * setting_money
    from_book = 0
    for c, leg, i, buy, t, price, notional, hr, hsf, entry in orders:
        if previous_hour:                                     # second reading: the last whole hour, the hour of the fill left out, at every fill
            hr = (t - 5) // 60 - 1
        dep, got = depth_usd(D, i, t, buy)
        from_book += got
        impact = 0.01 * total[(i, buy, t)] / (2 * dep)
        cost = notional * (fee + hs_at(D, i, hr, spread * hsf) + impact)
        day = t // 1440 if entry else day_of_minute(t)
        add("s_cost" if leg == "short" else "l_cost", c, day, -cost)
    for c, x in enumerate(taken):
        i, k = x["i"], x["k"]
        t0 = (k * 24 + 1) * 60

        def path(j, e, price, t_exit, key, sign, size, forced=False):
            prev, d = e, k
            while True:
                mark_t = ((d + 1) * 24 + 1) * 60
                if mark_t >= t_exit:
                    value = price
                    if not forced:
                        add(key + "_price", c, d, sign * size * (value - prev) / e)
                    break
                value = D.cf[j, hrow(d + 1, 1)]
                if not forced:
                    add(key + "_price", c, d, sign * size * (value - prev) / e)
                prev, d = value, d + 1
            if forced:                                        # the margin is lost, no more
                add(key + "_price", c, day_of_minute(t_exit), -0.5 * size)
            # funding in (fill, exit]
            a, b = t0 // 60, t_exit // 60                     # hour stamps; row = stamp hour - 1
            rows = np.arange(a, min(b, NH))
            f = D.funding[j, rows]
            for r, rate in zip(rows[f != 0], f[f != 0]):
                add(key + "_fund", c, day_of_minute((int(r) + 1) * 60), -sign * size * rate * D.cf[j, r] / e)

        path(i, x["entry"], x["price"], x["t"], "s", -1, CASE_SHARE, x["forced"])
        for j, ej, price, t5 in x["legs"]:
            path(j, ej, price, t5, "l", 1, CASE_SHARE / 5)
    P["from_book"] = from_book / max(len(orders), 1)
    return P


# ------------------------------------------------------------------------------------ statistics
def draws(x: np.ndarray, block=14, n=10000, seed=20261228):
    rng = np.random.default_rng(seed)
    T = len(x)
    nb = int(np.ceil(T / block))
    starts = rng.integers(0, T, (n, nb))
    idx = ((starts[:, :, None] + np.arange(block)) % T).reshape(n, -1)[:, :T]
    return x[idx].mean(1)


def stats(x: np.ndarray) -> dict:
    path = np.cumsum(x)
    peak = np.maximum.accumulate(np.maximum(path, 0))
    return dict(money=x.mean() * 365, dev=x.std(ddof=1) * 365**0.5, loss=float((peak - path).max()),
                sharpe=x.mean() / x.std(ddof=1) * 365**0.5 if x.std() > 0 else np.nan)


def run(D, cases, matcher, **kw):
    stress_rows = kw.pop("stress_rows", None)
    taken, left = book_of_cases(D, cases, matcher, stress_rows=stress_rows)
    P = account(D, taken, **kw)
    s = np.array([x["s"] for x in taken])
    short = P["s_price"] + P["s_fund"] + P["s_cost"]
    long = P["l_price"] + P["l_fund"] + P["l_cost"]
    return taken, left, P, short, long, s


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    D = Data()
    print("joined SETTLED pieces:", D.joined)
    who, fall = counts_and_falls(D)
    cases = find_cases(D, who, fall)
    matcher = Matcher(D, who, fall, cases)
    dates = pd.date_range(FIRST, LAST)
    taken, left, P, short, long, s = run(D, cases, matcher)
    pair = short + long
    daily = pair.sum(0) / 18
    st = stats(daily)
    bs = draws(daily)
    p = float((bs <= 0).mean())
    print(f"\n== main form, 100,000 dollars, 5 bp: money a year {st['money']*100:.2f}%  deviation {st['dev']*100:.2f}%  "
          f"largest loss {st['loss']*100:.2f}%  Sharpe {st['sharpe']:.3f}  p {p:.4f}  90% {np.percentile(bs,5)*36500:.2f} to {np.percentile(bs,95)*36500:.2f}%")
    yr = dates.year.to_numpy()
    for y in (2022, 2023, 2024):
        t = stats(daily[yr == y])
        print(f"   {y}: money a year {t['money']*100:.2f}%  dev {t['dev']*100:.2f}%  loss {t['loss']*100:.2f}%")
    sh, lo = short.sum(0) / 18, long.sum(0) / 18
    for tag, x in (("short alone", sh), ("five alone", lo)):
        t = stats(x)
        print(f"   {tag}: money a year {t['money']*100:.2f}%  dev {t['dev']*100:.2f}%  loss {t['loss']*100:.2f}%")
    for key in ("s_price", "s_fund", "s_cost", "l_price", "l_fund", "l_cost"):
        print(f"   part {key}: {P[key].sum()/18/len(daily)*36500:.2f}% a year")
    ncase = len(taken)
    stops = sum(x["kind"] == "stop" for x in taken)
    print(f"entries {ncase}, a setting a year {ncase/18/3:.1f}; stopped {stops} ({stops/ncase*100:.1f}%), forced "
          f"{sum(x['forced'] for x in taken)}, opened above stop {sum(x.get('jump', False) for x in taken)}; kinds "
          f"{pd.Series([x['kind'] for x in taken]).value_counts().to_dict()}")
    print("coin-days", len({(x['i'], x['k']) for x in taken}), "| book used on share of fills", round(P["from_book"], 3))
    print("not taken:", pd.Series([v[3] for v in left]).value_counts().to_dict())
    # conditions
    names = [D.names[x["i"]] for x in taken]
    coll = np.array([(D.um.asset[x["i"]] in COLLAPSE) or D.um.asset[x["i"]].startswith("LUNA") for x in taken])
    w_coll = pair[~coll].sum(0) / 18
    print("collapse coins among cases:", sorted({names[c] for c in range(ncase) if coll[c]}), int(coll.sum()))
    by = pd.DataFrame({"i": [x["i"] for x in taken], "k": [x["k"] for x in taken], "net": pair.sum(1) / 18})
    g = by.groupby(["i", "k"]).net.sum().sort_values(ascending=False)
    best = list(g.index[:3])
    drop = np.array([(x["i"], x["k"]) in best for x in taken])
    w_best = pair[~drop].sum(0) / 18
    print("three best cases:", [(D.names[i], str((T0 + pd.Timedelta(days=int(k))).date()), round(float(g[(i, k)]) * 100, 3)) for i, k in best])
    sm = [(pair[s == a].sum(0)).mean() * 365 for a in range(18)]
    print("18 settings (days, depth, hold: money a year %, entries, stopped %, largest loss %):")
    for a, (n, dep, h) in enumerate(SETTINGS):
        m = s == a
        t = stats(pair[m].sum(0))
        st_ = sum(taken[c]["kind"] == "stop" for c in np.flatnonzero(m))
        print(f"   {n} {dep:.0%} {h}: {t['money']*100:7.2f}  {int(m.sum()):4d}  {st_/max(m.sum(),1)*100:5.1f}  {t['loss']*100:6.2f}")
    srows = mean_coin_falls(D, who)
    srows = srows[(srows >= hrow((FIRST - T0).days, 1))]
    print("stress hours 2022-2024:", [str(T0 + pd.Timedelta(hours=int(r) + 1)) for r in srows])
    t2, _, _, sh2, lo2, _ = run(D, cases, matcher, stress_rows=srows)
    stress_daily = (sh2 + lo2).sum(0) / 18
    conds = [("1 net mean > 0, p <= 0.10", st["money"] > 0 and p <= 0.10, f"{st['money']*100:.2f}%, p {p:.4f}"),
             ("2 largest loss <= 50%", st["loss"] <= 0.5, f"{st['loss']*100:.2f}%"),
             ("3 without five collapses > 0", w_coll.mean() > 0, f"{w_coll.mean()*36500:.2f}%"),
             ("4 without three best cases > 0", w_best.mean() > 0, f"{w_best.mean()*36500:.2f}%"),
             ("5 2024 alone > 0", daily[yr == 2024].mean() > 0, f"{daily[yr==2024].mean()*36500:.2f}%"),
             ("6 settings above zero >= 12", sum(v > 0 for v in sm) >= 12, f"{sum(v > 0 for v in sm)} of 18"),
             ("7 stress line > 0", stress_daily.mean() > 0, f"{stress_daily.mean()*36500:.2f}%")]
    print("conditions of step 1:")
    for name, ok, v in conds:
        print(f"   {name}: {'holds' if ok else 'MISS'}  ({v})")
    print("stress exits:", sum(x["kind"] == "stress" for x in t2))
    # beside it
    for tag, kw in (("10,000 dollars", dict(usd=10_000)), ("10 bp and 2x spread", dict(fee=10e-4, spread=2.0))):
        _, _, _, a_, b_, _ = run(D, cases, matcher, **kw)
        x = (a_ + b_).sum(0) / 18
        print(f"beside: {tag}: money a year {x.mean()*36500:.2f}%")
    # second reading of the half-spread (the quant's), beside the first one
    P2 = account(D, taken, previous_hour=True)
    x2 = sum(P2[k] for k in ("s_price", "s_fund", "s_cost", "l_price", "l_fund", "l_cost")).sum(0) / 18
    t = stats(x2)
    print(f"second reading, half-spread of the hour before every fill: money a year {t['money']*100:.2f}%  largest loss {t['loss']*100:.2f}%  Sharpe {t['sharpe']:.3f}  2024 {x2[yr == 2024].mean()*36500:.2f}%")
    pd.DataFrame({"date": dates, "net": x2}).to_parquet(OUT / "step1_daily_check_spread2.parquet", index=False)
    # fill prices: hourly against 5 minutes
    bad, miss = [], 0
    for x in taken:
        for j, row in [(x["i"], hrow(x["k"], 1))] + [(j, hrow(x["k"], 1)) for j in x["five"]]:
            c5 = D.five(j)[2][row * 12 + 11]
            if not np.isfinite(c5):
                miss += 1
            elif abs(c5 / D.close[j, row] - 1) > 0.001:
                bad.append((D.names[j], row))
    print(f"entry fills: hourly against 5-minute differ by more than 0.1%: {len(bad)}, 5-minute bar missing: {miss}; raw 5m read for {sorted(D.raw5_used)}")
    pd.DataFrame({"date": dates, "net": daily, "short": sh, "five": lo, "stress": stress_daily,
                  "without_collapses": w_coll, "without_best3": w_best}).to_parquet(OUT / "step1_daily_check.parquet", index=False)
    table = pd.DataFrame([dict(n=SETTINGS[x["s"]][0], depth=SETTINGS[x["s"]][1], hold=SETTINGS[x["s"]][2], coin=D.names[x["i"]],
                               day=T0 + pd.Timedelta(days=int(x["k"])), kind=x["kind"], forced=x["forced"],
                               exit=T0 + pd.Timedelta(minutes=int(x["t"])), five=";".join(D.names[j] for j in x["five"]),
                               short=short[c].sum(), long=long[c].sum(), **{k: P[k][c].sum() for k in ("s_price", "s_fund", "s_cost", "l_price", "l_fund", "l_cost")})
                          for c, x in enumerate(taken)])
    table.to_parquet(OUT / "step1_cases_check.parquet", index=False)
    pd.DataFrame([(SETTINGS[a][0], SETTINGS[a][1], SETTINGS[a][2], D.names[i], T0 + pd.Timedelta(days=int(k)), why) for a, i, k, why in left],
                 columns=["n", "depth", "hold", "coin", "day", "why"]).to_parquet(OUT / "step1_left_check.parquet", index=False)
    rises(D, taken, left, cases)


# ----------------------------------------------------------------------------- the list of thirty
def rises(D: Data, taken, left, cases) -> None:
    """The 30 largest rises within six days after a day with a fall of 20%, made from the bars alone."""
    k0, k1 = (FIRST - T0).days, (LAST - T0).days
    deep = {}
    for n in (1, 2, 3):
        for k in range(k0, k1 + 1):
            r, begin = hrow(k, 0), hrow(k - n, 0)
            hours = [r - j for j in range(6) if D.hour_exists[r - j]]
            ok = (D.t[:, : k + 1].sum(1) >= 60) & D.on[:, hours].all(1)
            if D.hour_exists[begin]:
                ok &= D.on[:, begin]
            ok &= np.median(D.q[:, k - n - 29 : k - n + 1], 1) >= 1e6
            ret = D.c[:, k] / D.c[:, k - n] - 1
            ok &= np.isfinite(ret)
            rel = (1 + ret) / (1 + np.median(ret[ok])) - 1
            for i in np.flatnonzero(ok & (rel <= -0.2) & ~D.no_case):
                deep.setdefault((int(i), k), []).append((n, float(rel[i])))
    rows = []
    for (i, k), why in deep.items():
        r0 = hrow(k, 1)
        if not D.on[i, r0]:
            rows.append((np.nan, i, k, why, None))
            continue
        h5 = D.five(i)[1]
        seg = h5[r0 * 12 + 12 : min(hrow(k + 6, 1) * 12 + 12, NM)]
        if not np.isfinite(seg).any():
            continue
        m = int(np.nanargmax(seg)) + r0 * 12 + 12
        rows.append((float(h5[m] / D.close[i, r0] - 1), i, k, why, m))
    nofill = [x for x in rows if x[4] is None]
    rows = sorted([x for x in rows if x[4] is not None], key=lambda x: -x[0])
    top, seen = [], []
    for x in rows:                                            # one line for one rise of one coin
        if any(x[1] == j and abs(x[2] - k) < 6 for j, k in seen):
            continue
        top.append(x)
        seen.append((x[1], x[2]))
        if len(top) == 30:
            break
    d = lambda k: str((T0 + pd.Timedelta(days=int(k))).date())
    print(f"\n== own list: coin-days with a fall of 20%: {len(deep)}, without a fill bar {len(nofill)} "
          f"{[(D.names[x[1]], d(x[2])) for x in nofill]}")
    print("30 largest rises within six days (rise from the 01:00 close to the highest 5-minute high)")
    for q, (up, i, k, why, m) in enumerate(top, 1):
        peak = tm(m)
        mine = [x for x in taken if x["i"] == i and x["k"] == k]
        cs = [(n, dp) for n, dp in cases if cases[n, dp][i, k]]
        lf = pd.Series([v[3] for v in left if v[1] == i and v[2] == k]).value_counts().to_dict()
        # cases of this coin, from any day, that are still held when the rise begins
        t0 = (k * 24 + 1) * 60
        held = [x for x in taken if x["i"] == i and (x["k"] * 24 + 1) * 60 <= t0 < x["t"]]
        inpeak = [x for x in taken if x["i"] == i and (x["k"] * 24 + 1) * 60 < peak <= x["t"]]
        stopped = [x for x in taken if x["i"] == i and x["kind"] == "stop" and t0 - 6 * 1440 < x["t"] <= t0 + 6 * 1440 and x["k"] <= k]
        state = f"case {['%d/%d%%' % (n, dp * 100) for n, dp in cs]}, taken {len(mine)} of {len(cs) * 3}" if cs else "no new case (quiet days after an earlier case)"
        earlier = sorted({d(x["k"]) for x in held if x["k"] < k})
        print(f"{q:2d} {D.names[i]:26s} {d(k)} fall {min(v for _, v in why)*100:5.0f}% rise {up*100:5.0f}% | {state}"
              f"{' | not taken: ' + str(lf) if lf else ''} | held from earlier days {earlier} ({len([x for x in held if x['k'] < k])}) | "
              f"short open at the peak {len(inpeak)}, stopped within 6 days {len(stopped)}")


if __name__ == "__main__":
    main()
