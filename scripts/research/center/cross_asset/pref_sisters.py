# ruff: noqa: E501
"""Screen of round cross_asset-r04 (ca_pref_sisters): of several 25-dollar preferred shares of one issuer hold always the
one cheapest against its sisters (a); stretched ones against PFF (b, c). Plan and settings: rounds/cross_asset-r04.md,
"second version", and config/research/ca_pref_sisters.yaml. 2015 to 2018 only. Statistics only: no name, no price.

    python pref_sisters.py <scratch folder>          the one run on real data
    python pref_sisters_trials.py                    made-up lines with known answers

Order of a session t: returns to the close of t; trades at the close of t on signals through t-1; lines whose last day is t
are paid out. The list is drawn at the last close but one of a month and traded at the last close.
"""
from __future__ import annotations

import os
import sys
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [str(HERE), str(ROOT / "scripts/nl"), str(ROOT)]
from r04_list import line  # noqa: E402

CFG = yaml.safe_load((ROOT / "config/research/ca_pref_sisters.yaml").read_text())


# ------------------------------------------------------------------ inputs
def limit(cfg: dict) -> pd.Timestamp:
    end, last = pd.Timestamp(cfg["window"]["end"]), pd.Timestamp(cfg["window"]["latest_allowed"])
    if end > last or end > pd.Timestamp("2018-12-31"):
        raise SystemExit("the end lies after 31 Dec 2018: 2019 to 2021 is read once, on the head's written order")
    return end


@dataclass
class Data:
    cal: pd.DatetimeIndex
    issuer: np.ndarray            # issuer number of each line
    real: np.ndarray              # T x L, the line has a row that day
    price: np.ndarray             # price used for signal, return and fill (last price, or middle of the range)
    grow: np.ndarray              # (price + dividend) / price of the row before
    size: np.ndarray
    fine: np.ndarray              # price 10 to 35, paid, steady
    keeps: np.ndarray             # paid and steady
    last: np.ndarray              # last row
    ended: np.ndarray
    cut: np.ndarray               # share taken off at the end
    hs: np.ndarray                # half a spread by the size known the day before
    xbuy: np.ndarray              # hard fill: what the next day's middle adds when buying, selling
    xsell: np.ndarray
    busy: np.ndarray
    lowok: np.ndarray             # (c) no close of 21 sessions above par plus a dividend
    usd: np.ndarray
    cpn: np.ndarray
    close: np.ndarray
    members: list = field(default_factory=list)
    dev: list = field(default_factory=list)


def gaps(v: np.ndarray, look: int, least: int) -> np.ndarray:
    """dev[t, i, j]: value i less value j, less its mean over the last `look` shared sessions."""
    n, m = v.shape
    out = np.full((n, m, m), np.nan)
    for i in range(m):
        for j in range(i + 1, m):
            d = v[:, i] - v[:, j]
            ok = np.isfinite(d)
            s = pd.Series(d[ok])
            q = (s - s.rolling(look, min_periods=least).mean()).to_numpy()
            out[ok, i, j], out[ok, j, i] = q, -q
    return out


def prepare(raw: dict, divs: dict, cik: dict, cal: pd.DatetimeIndex, cfg: dict, use: str = "last") -> Data:
    """raw[name]: rows by day with high, low, close, volume, closeunadj; divs[name]: date, value. All cut before."""
    names = sorted(n for n, x in raw.items() if len(x) >= cfg["list"]["min_days"])
    codes = {c: k for k, c in enumerate(sorted({cik[n] for n in names}))}
    T, L = len(cal), len(names)
    e, c = cfg["endings"], cfg["costs"]
    b = cfg["stretched"]
    f = {k: np.full((T, L), np.nan) for k in ("price", "grow", "size", "value", "xbuy", "xsell", "busy", "usd", "cpn", "close")}
    g = {k: np.zeros((T, L), bool) for k in ("real", "fine", "keeps", "lowok")}
    last, ended, cut = np.zeros(L, int), np.zeros(L, bool), np.zeros(L)
    for k, n in enumerate(names):
        o = line(raw[n], divs.get(n))
        p = o.price if use == "last" else o.mid
        o["p"] = p
        o["grow"] = ((p + o["div"]) / p.shift(1)).fillna(1.0)
        o["value"] = np.log(o.grow).cumsum()
        nxt = (o.mid + o["div"]).shift(-1) / p - 1
        o["xbuy"], o["xsell"] = nxt.clip(lower=0).fillna(0.0), (-nxt).clip(lower=0).fillna(0.0)
        o["busy"] = o.usd.rolling(b["busy_sessions"]).mean() / o["size"]
        one = o["div"].where(o["div"] > 0).ffill()
        o["lowok"] = o.price.rolling(b["high_sessions"]).max() <= b["par"] + one
        o["cpn"] = one * 4 / 25
        o["fine"] = o.par & o.paid & o.steady
        o["keeps"] = o.paid & o.steady
        o = o[o.index >= cal[0]]
        if not len(o):
            last[k] = -1
            continue
        at = cal.get_indexer(o.index)
        if (at < 0).any():
            raise ValueError("a day outside the calendar")
        g["real"][at, k] = True
        for a, z in (("price", "p"), ("grow", "grow"), ("size", "size"), ("value", "value"), ("xbuy", "xbuy"), ("xsell", "xsell"), ("busy", "busy"), ("usd", "usd"), ("cpn", "cpn"), ("close", "price")):
            f[a][at, k] = o[z].to_numpy(float)
        for a in ("fine", "keeps", "lowok"):
            g[a][at, k] = o[a].fillna(False).to_numpy(bool)
        last[k] = at[-1]
        ended[k] = at[-1] < T - 1
        x = o.p.iloc[-1]
        cut[k] = 0.0 if e["par_low"] <= x <= e["par_high"] or x >= e["bad_under"] else e["bad_cut"]
    size0 = pd.DataFrame(f["size"]).ffill().shift(1).to_numpy()
    hs = np.where(size0 > c["big_usd"], c["half_spread_big"], c["half_spread_small"])
    d = Data(cal, np.array([codes[cik[n]] for n in names], int), g["real"], pd.DataFrame(f["price"]).ffill().to_numpy(), np.nan_to_num(f["grow"], nan=1.0), f["size"], g["fine"], g["keeps"], last, ended, cut,
             hs, np.nan_to_num(f["xbuy"]), np.nan_to_num(f["xsell"]), f["busy"], g["lowok"], f["usd"], f["cpn"], f["close"])
    for i in range(len(codes)):
        q = np.flatnonzero(d.issuer == i)
        d.members.append(q)
        d.dev.append(gaps(f["value"][:, q], cfg["signal"]["look"], cfg["signal"]["look_min"]) if len(q) > 1 else None)
    return d


def month_ends(cal: pd.DatetimeIndex, start: str) -> np.ndarray:
    """Rows of the last session of each month, from the one before `start`; the last session of all is no fill day."""
    m = cal.year * 12 + cal.month
    e = np.flatnonzero(np.r_[m[1:] != m[:-1], False])
    s = int(np.searchsorted(cal, pd.Timestamp(start)))
    return e[e >= s - 1]


def lists(d: Data, ends: np.ndarray, cfg: dict) -> dict:
    """{fill row: lines on the list}, drawn a session before the fill. The first list knows no line that stays."""
    out, inside = {}, np.zeros(len(d.issuer), bool)
    for t in ends:
        s = t - 1
        floor = np.where(inside, cfg["list"]["stay_usd"], cfg["list"]["come_usd"])
        inside = d.real[s] & d.fine[s] & (np.nan_to_num(d.size[s]) >= floor)
        k = np.bincount(d.issuer[inside], minlength=len(d.members))
        out[t] = inside & (k[d.issuer] >= cfg["list"]["min_lines"])
    return out


def score(d: Data, i: int, s: int, on: np.ndarray) -> np.ndarray:
    """Cheapness: mean of the gaps of each line of issuer i to its sisters on the list, at the close of s."""
    q = d.members[i]
    k = on[q]
    a = d.dev[i][s][np.ix_(k, k)]
    n = np.isfinite(a).sum(1)
    out = np.full(len(q), np.nan)
    out[k] = np.where(n > 0, np.nansum(a, 1) / np.maximum(n, 1), np.nan)
    return out


# ------------------------------------------------------------------ (a) and its yardstick
@dataclass
class Run:
    nav: np.ndarray               # by session, book and yardstick (2 x T)
    base: np.ndarray              # money at the start of the month
    ret: np.ndarray               # 2 x T x issuers, gain before costs, share of `base`
    cost: np.ndarray              # same, all costs
    size: np.ndarray              # 2 x T, costs of setting stakes only
    held: np.ndarray              # T x issuers, line held during session t (-1 none)
    since: np.ndarray             # row of the last pick of that line
    log: list
    orders: np.ndarray            # orders of changes, of setting stakes, for the book
    turn: float
    n: list
    odd: dict
    on: np.ndarray                # T x L, lines on the list after the close of t


def run_a(d: Data, cfg: dict, mult: float = 1.0, hard: bool = False, lot: tuple | None = None, skip: tuple = ()) -> Run:
    """Book (row 0) and yardstick (row 1). `mult` times half a spread; `hard` adds the next day's middle if worse.
    lot = (rng, {issuer: rows}): on these rows, and whenever a line has to be picked, a line by lot."""
    T, L, N = len(d.cal), len(d.issuer), len(d.members)
    ends = month_ends(d.cal, cfg["window"]["start"])
    lst = lists(d, ends, cfg)
    t0 = ends[0]
    cb = d.hs * mult + (d.xbuy if hard else 0)
    cs = d.hs * mult + (d.xsell if hard else 0)
    need = cfg["signal"]["need"]
    v, wait = np.zeros((2, L)), np.zeros((2, N))        # wait: money of an ended or left line
    listed = np.zeros((T, L), bool)
    pool = np.ones(2)                                   # money while no issuer is on the list
    nav, base = np.full((2, T), np.nan), np.full((2, T), np.nan)
    ret, cost, setting = np.zeros((2, T, N)), np.zeros((2, T, N)), np.zeros((2, T))
    held, since = np.full((T + 1, N), -1), np.full((T + 1, N), -1)
    on, h, h0 = np.zeros(L, bool), np.full(N, -1), np.full(N, -1)
    log, orders, turn, count = [], np.zeros(2), 0.0, []
    odd = {"no gap, issuer left out": 0, "no row at the fill": 0, "largest gap not over twice, another was": 0}
    money, now = np.ones(2), np.ones(2)
    rng, when = lot if lot else (None, None)

    def pick(i: int, s: int, t: int, a: np.ndarray) -> int:
        q = d.members[i]
        can = a[q] & d.real[t, q]
        if rng is not None:
            return int(q[rng.choice(np.flatnonzero(can))]) if can.any() else -1
        z = np.where(can, score(d, i, s, a), np.nan)
        return int(q[np.nanargmin(z)]) if np.isfinite(z).any() else -1

    def free(i: int, s: int, t: int, a: np.ndarray) -> int:
        """The line to change to, or -1."""
        q = d.members[i]
        k = int(np.flatnonzero(q == h[i])[0])
        if rng is not None:
            return pick(i, s, t, a) if t in when.get(i, ()) else -1
        x, y = np.where(a[q], d.dev[i][s][k], np.nan), np.where(a[q], d.dev[i][s - 1][k], np.nan)
        if not np.isfinite(x).any():
            return -1
        j = int(np.nanargmax(x))
        if x[j] > need and y[j] > need:
            if d.real[t, q[j]] and d.real[t, h[i]]:
                return int(q[j])
            odd["no row at the fill"] += 1
        elif ((x > need) & (y > need)).any():
            odd["largest gap not over twice, another was"] += 1
        return -1

    for t in range(t0, T):
        s = t - 1
        held[t], since[t] = h, h0
        if t > t0:
            new = v * d.grow[t]
            for b in (0, 1):
                ret[b, t] = np.bincount(d.issuer, new[b] - v[b], minlength=N)
            v = new
        paid = np.zeros((2, N))
        trade = t < T - 1
        if trade and t in lst:
            want = lst[t].copy()
            for i in range(N):
                if i in skip:
                    want[d.members[i]] = False
            goal = np.zeros((2, L))
            for i in np.unique(d.issuer[want]):
                q = d.members[i]
                old = h[i]
                to = free(i, s, t, want) if old >= 0 and want[old] else pick(i, s, t, want)
                if old >= 0 and want[old]:
                    if to >= 0 and to != old:
                        log.append((t, i, old, to, "free"))
                    to = to if to >= 0 else old
                elif to < 0:
                    odd["no gap, issuer left out"] += 1
                    want[q] = False
                    if old >= 0:
                        log.append((t, i, old, -1, "exit"))
                    h[i] = -1
                    continue
                else:
                    log.append((t, i, old, to, "forced" if old >= 0 or wait[0, i] > 0 else "start"))
                if to != h[i]:
                    h0[i] = t
                h[i] = to
                goal[0, to] = 1.0
                goal[1, q[want[q]]] = 1.0 / want[q].sum()
            gone = np.setdiff1d(np.arange(N), d.issuer[want])
            for i in gone:
                if h[i] >= 0:
                    log.append((t, i, h[i], -1, "exit"))
                    h[i] = -1
            n = goal[0].sum()
            count.append((t, int(n), int(want.sum())))
            for b in (0, 1):
                have = v[b].sum() + wait[b].sum() + pool[b]
                k = have
                for _ in range(6):
                    x = goal[b] * k / max(n, 1)
                    diff = x - v[b]
                    fee = np.where(diff > 0, cb[t] * diff, -cs[t] * diff)
                    k = have - fee.sum()
                if b == 0:
                    picked = np.zeros(L, bool)
                    for u in log[::-1]:
                        if u[0] != t:
                            break
                        picked[[w for w in u[2:4] if w >= 0]] = True
                    orders[1] += ((np.abs(diff) > 1e-12) & ~picked).sum()
                    turn += np.abs(diff).sum() / have
                    setting[0, t] = fee[~picked].sum()
                paid[b] += np.bincount(d.issuer, fee, minlength=N)
                v[b] = goal[b] * k / max(n, 1)
                wait[b] = 0.0
                pool[b] = 0.0 if n else k
            on = want
        elif trade:
            gone = on & (d.last < s)
            on[gone] = False
            leave = on & d.real[s] & ~d.keeps[s]
            on[leave] = False
            for m in np.flatnonzero(leave):               # yardstick: into the sisters left, in equal parts
                i = d.issuer[m]
                q = d.members[i]
                x = v[1, m]
                got = x * (1 - cs[t, m])
                to = q[on[q] & d.real[t, q]]
                v[1, m] = 0
                fee = x - got
                if len(to):
                    y = got / len(to) / (1 + cb[t, to])
                    v[1, to] += y
                    fee = x - y.sum()
                else:
                    wait[1, i] += got
                paid[1, i] += fee
            for i in np.flatnonzero(h >= 0):
                q = d.members[i]
                old = h[i]
                if d.last[old] < t:
                    continue                                # ended, paid out below on its last day
                if not on[old]:
                    to, kind = pick(i, s, t, on) if on[q].any() else -1, "forced"
                    if to < 0 and on[q].sum() == 1:        # one line left: no gap to measure, it is the only one
                        z = int(q[on[q]][0])
                        to = z if d.real[t, z] else -1
                elif on[q].sum() >= 2:
                    to, kind = free(i, s, t, on), "free"
                    if to < 0 or to == old:
                        continue
                else:
                    continue
                x = v[0, old]
                got = x * (1 - cs[t, old])
                v[0, old] = 0
                if to >= 0:
                    y = got / (1 + cb[t, to])
                    v[0, to] += y
                    paid[0, i] += x - y
                    turn += (x + y) / now[0]
                    orders[0] += 2
                else:
                    wait[0, i] += got
                    paid[0, i] += x - got
                    turn += x / now[0]
                    orders[0] += 1
                log.append((t, i, old, to, kind))
                h[i], h0[i] = to, t
        for m in np.flatnonzero(d.ended & (d.last == t)):
            i = d.issuer[m]
            for b in (0, 1):
                x = v[b, m]
                if x > 0:
                    wait[b, i] += x * (1 - d.cut[m])
                    ret[b, t, i] -= x * d.cut[m]
                    v[b, m] = 0
            if h[i] == m:
                log.append((t, i, m, -1, "ended"))
                h[i] = -1
        base[:, t] = money
        ret[:, t] /= money[:, None]
        cost[:, t] = paid / money[:, None]
        setting[:, t] /= money
        listed[t] = on
        now = v.sum(1) + wait.sum(1) + pool
        nav[:, t] = now
        if t in lst and trade and t > t0:
            money = now.copy()
    for u in log:
        if u[4] in ("start", "forced", "free", "exit") and u[0] in lst:
            orders[0] += (u[2] >= 0) + (u[3] >= 0)
    return Run(nav, base, ret, cost, setting, held[:T], since[:T], log, orders, turn, count, odd, listed)


def monthly(r: Run, d: Data) -> pd.DataFrame:
    """Return of book and yardstick by month; the buying-in of the first close counts to the first month."""
    t0 = int(np.flatnonzero(np.isfinite(r.nav[0]))[0])
    k = d.cal[t0:].to_period("M")
    k = k.where(np.arange(len(k)) > 0, k[1])
    x = (r.ret - r.cost).sum(2)[:, t0:]
    return pd.DataFrame({"book": x[0], "yard": x[1]}).groupby(np.asarray(k)).sum()


def lead(r: Run, d: Data) -> float:
    m = monthly(r, d)
    return float(1200 * (m.book - m.yard).mean())


def daily(nav: np.ndarray, d: Data) -> pd.Series:
    t0 = int(np.flatnonzero(np.isfinite(nav))[0])
    x = np.r_[1.0, nav[t0 + 1:]]
    return pd.Series(x[1:] / x[:-1] - 1, d.cal[t0 + 1:])


# ------------------------------------------------------------------ (b) and (c)
@dataclass
class Fund:
    grow: np.ndarray
    xbuy: np.ndarray
    xsell: np.ndarray


def run_b(d: Data, pff: Fund, bill: np.ndarray, cfg: dict, narrow: bool = False, mult: float = 1.0, hard: bool = False) -> dict:
    """Stretched lines against PFF. bill[t]: gain of T-bills from the close of t-1 to that of t."""
    T, L = len(d.cal), len(d.issuer)
    q = cfg["stretched"]
    ends = month_ends(d.cal, cfg["window"]["start"])
    lst = lists(d, ends, cfg)
    cb, cs = d.hs * mult + (d.xbuy if hard else 0), d.hs * mult + (d.xsell if hard else 0)
    fb = cfg["costs"]["half_spread_pff"] * mult + pff.xbuy * hard
    fs = cfg["costs"]["half_spread_pff"] * mult + pff.xsell * hard
    cash, open_, done = 1.0, {}, []
    on = np.zeros(L, bool)
    nav, work, side = np.full(T, np.nan), np.zeros(T), np.zeros(T)
    last = 1.0
    odd = {"no free place": 0, "again within five sessions": 0}
    closed_at: dict = {}
    for t in range(ends[0], T):
        s = t - 1
        if t > ends[0]:
            cash *= 1 + bill[t]
            for p in open_.values():
                p["v"] *= d.grow[t, p["m"]] if p["alive"] else 1.0
                p["g"] *= d.grow[t, p["m"]] if p["alive"] else 1.0
                f = p["short"] * (pff.grow[t] - 1)
                fee = p["short"] * q["fee_short"] / 252
                p["short"] += f
                p["pot"] -= fee
                p["fee"] += fee
                side[t] -= f + fee
        trade = t < T - 1
        shut = set()
        if trade:
            if t in lst:
                on = lst[t].copy()
            else:
                on[on & (d.last < s)] = False
                on[on & d.real[s] & ~d.keeps[s]] = False
            sc = {}
            for i in np.unique(d.issuer[on]):
                if on[d.members[i]].sum() >= 2:
                    sc[i] = (score(d, i, s, on), score(d, i, s - 1, on))
            for i, p in list(open_.items()):
                m = p["m"]
                k = int(np.flatnonzero(d.members[i] == m)[0])
                x = sc[i][0][k] if i in sc else np.nan
                why = "ended" if not p["alive"] else "off the list" if not on[m] else "gap" if np.isfinite(x) and x >= p["gap"] * q["out_share"] else "time" if t - p["t"] >= q["max_sessions"] else ""
                if not why:
                    continue
                got = p["v"] * (1 - (cs[t, m] if p["alive"] else 0.0))
                buy = p["short"] * (1 + fb[t])
                side[t] -= p["short"] * fb[t]
                cash += got + p["pot"] - buy
                done.append({"i": i, "in": p["t"], "out": t, "why": why, "after": (got + p["pot"] - buy - p["stake"]) / p["stake"], "before": p["g"] - 1 - (p["short"] / p["short0"] - 1), "long": p["g"] - 1, "gap": p["gap"]})
                del open_[i]
                shut.add(i)
                closed_at[i] = t
            cand = []
            for i, (x, y) in sc.items():
                if i in open_ or i in shut or not np.isfinite(x).any():
                    continue
                ok = (x < -q["need"]) & (y < -q["need"])
                mm = d.members[i]
                if narrow:
                    z = np.where(on[mm], np.nan_to_num(d.busy[s, mm], nan=np.inf), -np.inf)
                    ok &= (z >= q["busy"]) & ((z >= q["busy"]).sum() == 1) & np.isfinite(z) & d.lowok[s, mm]
                ok &= d.real[t, mm]
                if ok.any():
                    k = int(np.nanargmin(np.where(ok, x, np.nan)))
                    cand.append((x[k], i, int(mm[k])))
            cand.sort()
            room = q["places"] - len(open_)
            odd["no free place"] += max(len(cand) - room, 0)
            for gap, i, m in cand[:room]:
                stake = min(last / q["places"], cash)
                val = stake / (1 + cb[t, m])
                cash -= stake
                open_[i] = {"m": m, "t": t, "gap": gap, "stake": stake, "v": val, "g": 1.0, "short": val, "short0": val, "pot": val * (1 - fs[t]), "alive": True, "fee": 0.0}
                side[t] -= val * fs[t]
                odd["again within five sessions"] += t - closed_at.get(i, -99) <= 5
        for p in open_.values():
            m = p["m"]
            if p["alive"] and d.ended[m] and d.last[m] == t:
                p["v"] *= 1 - d.cut[m]
                p["g"] *= 1 - d.cut[m]
                p["alive"] = False
        inv = sum(p["v"] for p in open_.values())
        nav[t] = cash + inv + sum(p["pot"] - p["short"] for p in open_.values())
        work[t] = inv / nav[t]
        side[t] /= last
        last = nav[t]
    return {"nav": nav, "work": work, "side": side, "cases": pd.DataFrame(done), "open": len(open_), "odd": odd}


# ------------------------------------------------------------------ the one run on real data
def load(out: Path, cfg: dict) -> tuple:
    """Everything is cut at the window's end in the filter of the read itself."""
    end = limit(cfg)
    clean = Path(os.environ["QUANTDESK_STORE"]) / "ext/sharadar/clean"
    t = pd.read_parquet(out / "r04_lines.parquet", columns=["ticker", "kind", "cik"])
    t = t[(t.kind == "pfd") & t.cik.notna()].set_index("ticker")
    d = pd.read_parquet(out / "r04_stocks.parquet", filters=[("date", "<=", end.date())])
    d = d[d.ticker.isin(t.index)].assign(date=lambda x: pd.to_datetime(x.date))
    v = pd.read_parquet(out / "r04_dividends.parquet", filters=[("date", "<=", end)])
    f = pd.read_parquet(clean / "funds.parquet", columns=["ticker", "date", "high", "low", "close", "closeadj"], filters=[("ticker", "in", ["PFF", "SPY", "IEF"]), ("date", "<=", end.date())])
    f["date"] = pd.to_datetime(f.date)
    from data.loaders_xasset import load_fred
    rate = load_fred("DTB3", end=str(end.date()))["DTB3"].dropna()
    for x in (d.date, v.date, f.date, rate.index):
        if x.max() > end:
            raise SystemExit("data after the end of the window")
    raw = {k: g.set_index("date").sort_index() for k, g in d.groupby("ticker")}
    divs = {k: g for k, g in v.groupby("ticker")}
    cal = pd.DatetimeIndex(sorted(f.date[(f.ticker == "SPY") & (f.date >= cfg["window"]["calendar_from"])]))
    funds = {k: g.set_index("date").sort_index().reindex(cal) for k, g in f.groupby("ticker")}
    known = rate.reindex(cal, method="ffill").shift(1).to_numpy() / 100     # the rate known the day before
    days = np.r_[np.nan, np.diff(cal.to_numpy()).astype("timedelta64[D]").astype(float)]
    bill = np.nan_to_num((1 / (1 - known * 91 / 360)) ** (days / 91) - 1)
    bad = set(v[v.how != "file"].ticker)
    return raw, divs, t.cik.to_dict(), cal, funds, bill, bad


def pack(x: pd.Series, bill: pd.Series) -> str:
    from bench import stats
    w = (1 + x).cumprod()
    e = x - bill
    b = stats.bootstrap_sharpe(e)
    lo, hi = b.get("lo", np.nan), b.get("hi", np.nan)
    return f"{100 * (w.iloc[-1] ** (252 / len(x)) - 1):6.2f}% a year | swing {100 * x.std() * 252 ** .5:5.2f}% | largest loss {100 * min((w / w.cummax() - 1).min(), w.min() - 1):6.2f}% | ratio over T-bills {e.mean() / e.std() * 252 ** .5:5.2f} ({lo:.2f} to {hi:.2f}) | 10,000 became {10000 * w.iloc[-1]:,.0f}"


def blocks(m: np.ndarray, cfg: dict) -> np.ndarray:
    """Means of drawn months, circular blocks, points a year."""
    k, n = cfg["test"]["block_months"], len(m)
    rng = np.random.default_rng(cfg["test"]["seed"])
    at = rng.integers(0, n, (cfg["test"]["draws"], int(np.ceil(n / k))))
    i = ((at[:, :, None] + np.arange(k)) % n).reshape(len(at), -1)[:, :n]
    return 1200 * m[i].mean(1)


def count(d: Data, cfg: dict) -> None:
    ends = month_ends(d.cal, cfg["window"]["start"])
    lst = lists(d, ends, cfg)
    r = []
    blind = 0
    for t, on in lst.items():
        iss = np.unique(d.issuer[on])
        blind += sum(not np.isfinite(score(d, i, t - 1, on)).any() for i in iss)
        r.append({"y": d.cal[t + 1].year, "issuers": len(iss), "lines": int(on.sum())})
    r = pd.DataFrame(r)
    print("list in force, middle month of the year: issuers", r.groupby("y").issuers.median().to_dict(), "lines", r.groupby("y").lines.median().to_dict())
    print("issuer-months on the list without any gap to measure:", blind, "of", r.issuers.sum())
    k = np.any(list(lst.values()), axis=0)
    gap = [(~d.real[max(d.last[m] - 1000, 0):d.last[m] + 1, m] & (np.cumsum(d.real[max(d.last[m] - 1000, 0):d.last[m] + 1, m]) > 0)).sum() for m in np.flatnonzero(k)]
    print("lines ever on the list", int(k.sum()), "| of these with sessions missing between first and last day", int(np.sum(np.array(gap) > 0)), "sessions", int(np.sum(gap)))
    print("listed lines ended by 31 Dec 2018:", int((k & d.ended).sum()), "| with the 30% taken off", int((k & (d.cut > 0) & d.ended).sum()), "| last day in the last five sessions", int((k & d.ended & (d.last > len(d.cal) - 7)).sum()))


def main(out: Path, only_count: bool) -> None:
    cfg = CFG
    raw, divs, cik, cal, funds, bill, bad = load(out, cfg)
    d = prepare(raw, divs, cik, cal, cfg)
    print(f"cross_asset-r04, screen on preferred sisters, {cfg['window']['start']} to {cal[-1].date()} (last day of any input)")
    count(d, cfg)
    if only_count:
        return
    c = cfg["test"]
    T = len(cal)
    r = run_a(d, cfg)
    r0, r2, rh = run_a(d, cfg, 0.0), run_a(d, cfg, 2.0), run_a(d, cfg, hard=True)
    rm = run_a(prepare(raw, divs, cik, cal, cfg, "mid"), cfg)
    dfile = prepare({k: x for k, x in raw.items() if k not in bad}, divs, cik, cal, cfg)
    rf = run_a(dfile, cfg)
    own = (r.ret - r.cost)[0].sum(0) - (r.ret - r.cost)[1].sum(0)
    top = tuple(np.argsort(-own)[:cfg["drop"]["without_top"]])
    rt = run_a(d, cfg, skip=top)
    m = monthly(r, d)
    L = (m.book - m.yard).to_numpy()
    z = blocks(L, cfg)
    a, h, w, md, fl = lead(r, d), lead(rh, d), lead(rt, d), lead(rm, d), lead(rf, dfile)
    word = {True: "FIRES", False: "does not fire"}
    print("\nA. DROP LINES (lead, book less yardstick, points a year: mean of the 48 monthly differences times 12)")
    print(f"1. headline cost {a:+.2f} (needs {cfg['drop']['lead_min']}); hard fill {h:+.2f} (needs above 0): {word[a < cfg['drop']['lead_min'] or h <= 0]}")
    print(f"2. without the three issuers that gave most {w:+.2f}: {word[w <= 0]}")
    print(f"3. signal and fill on the middle of the range {md:+.2f}: {word[md <= 0]}")
    print(f"4. only lines with all dividends on file {fl:+.2f} (issuers a month {np.mean([x[1] for x in rf.n]):.0f}): {word[fl <= 0]}")
    print(f"lead: error {z.std():.2f} (months in blocks of three, {c['draws']} draws), 90% range {np.quantile(z, .05):+.2f} to {np.quantile(z, .95):+.2f}, share of draws at or under zero {(z <= 0).mean():.4f}")
    lh = monthly(rh, d)
    zh = blocks((lh.book - lh.yard).to_numpy(), cfg)
    print(f"hard fill: error {zh.std():.2f}, share of draws at or under zero {(zh <= 0).mean():.4f}")
    print(f"before costs {lead(r0, d):+.2f}; at twice the spread {lead(r2, d):+.2f}; without its three best months {1200 * np.sort(L)[:-3].mean():+.2f}; months above zero {(L > 0).sum()} of {len(L)}")
    yc = 100 * r.cost.sum((1, 2)) / 4
    hc = 100 * rh.cost.sum((1, 2)) / 4
    print(f"costs, points a year: book {yc[0]:.2f} (of it setting stakes equal {100 * r.size[0].sum() / 4:.2f}), yardstick {yc[1]:.2f}; at the hard fill {hc[0]:.2f} and {hc[1]:.2f}")

    rfs = pd.Series(bill, cal)[r_index(r, d)]
    px = pd.DataFrame({k: x.closeadj for k, x in funds.items()})
    fr = px.pct_change().loc[rfs.index]
    mix = reset(fr[["SPY", "IEF"]], [.6, .4])
    print("\nB. (a) AS A WHOLE BOOK, daily figures, costs in; the funds without costs")
    series = {"book (a)": daily(r.nav[0], d), "yardstick": daily(r.nav[1], d), "book (a), hard fill": daily(rh.nav[0], d), "yardstick, hard fill": daily(rh.nav[1], d), "PFF": fr.PFF, "60% SPY, 40% IEF": mix, "SPY": fr.SPY, "T-bills": rfs}
    for k, x in series.items():
        print(f"{k:22s} " + (pack(x, rfs) if k != "T-bills" else f"{100 * ((1 + x).prod() ** (252 / len(x)) - 1):6.2f}% a year"))
    kinds = pd.Series([u[4] for u in r.log]).value_counts()
    iy = np.mean([x[1] for x in r.n]) * 4
    forced = sum(u[4] == "forced" and u[2] >= 0 for u in r.log)
    print(f"issuers a month {iy / 4:.1f} (from {min(x[1] for x in r.n)} to {max(x[1] for x in r.n)}), lines in the yardstick {np.mean([x[2] for x in r.n]):.0f}")
    print(f"changes a year: free {kinds.get('free', 0) / 4:.0f} ({kinds.get('free', 0) / iy:.2f} an issuer), forced {forced / 4:.0f}; a new line after an ended one {(kinds.get('forced', 0) - forced) / 4:.0f}; issuers coming on {kinds.get('start', 0) / 4:.0f}, going {kinds.get('exit', 0) / 4:.0f}; held lines ended {kinds.get('ended', 0) / 4:.0f}")
    print(f"orders a year: {r.orders[0] / 4:.0f} for changes, comers and goers; {r.orders[1] / 4:.0f} small ones that set the stakes equal each month; turnover {r.turn / 4:.1f} times the book a year (buying and selling added)")
    print("not regular:", r.odd)

    x = funds["PFF"]
    g = x.closeadj / x.closeadj.shift(1)
    nx = (g - (x.close - (x.high + x.low) / 2) / x.close.shift(1)).shift(-1) - 1
    pff = Fund(g.fillna(1).to_numpy(), nx.clip(lower=0).fillna(0).to_numpy(), (-nx).clip(lower=0).fillna(0).to_numpy())
    print("\nC. STRETCHED LINES AGAINST PFF, return on the whole capital, T-bills on the rest")
    res = {}
    for name, narrow in (("(b)", False), ("(c)", True)):
        for how, hard in (("headline cost", False), ("hard fill", True)):
            q = run_b(d, pff, bill, cfg, narrow, hard=hard)
            res[name, how] = q
            y = daily(q["nav"], d)
            print(f"{name} {how:14s} {pack(y, rfs)}")
        q = res[name, "headline cost"]
        e = q["cases"]
        t0 = int(np.flatnonzero(np.isfinite(q["nav"]))[0])
        if len(e):
            hh = res[name, "hard fill"]["cases"]
            se = e.after.std() / np.sqrt(len(e))
            print(f"    closed cases {len(e)} in {e.i.nunique()} issuers, by year of entry { {int(k): int(v) for k, v in e.groupby(cal.year[e['in']]).size().items()} }, open at the end {q['open']}; ended by {e.why.value_counts().to_dict()}; {q['odd']}")
            print(f"    mean gain a case against PFF: before costs {100 * e.before.mean():+.2f}%, after {100 * e.after.mean():+.2f}% (error, cases taken as separate, {100 * se:.2f}), hard fill {100 * hh.after.mean():+.2f}%; the line alone {100 * e.long.mean():+.2f}%; held {(e.out - e['in']).mean():.0f} sessions; gains above zero after costs {(e.after > 0).mean():.0%}")
            print(f"    capital at work: mean {q['work'][t0:].mean():.1%}, most {q['work'].max():.0%}; the PFF side alone (move, fee, spread) {100 * q['side'][t0 + 1:].sum() / 4:+.2f} points a year of the capital")

    print("\nD. SHOWN BESIDE, DECIDING NOTHING")
    yr = m.index.year
    print("lead by year, points: headline", {int(y): _two(1200 * L[yr == y].mean(), 2) for y in sorted(set(yr))}, "| hard fill", {int(y): _two(1200 * (lh.book - lh.yard)[yr == y].mean(), 2) for y in sorted(set(yr))}, "| before costs", {int(y): _two(1200 * (lambda q: (q.book - q.yard)[yr == y].mean())(monthly(r0, d)), 2) for y in sorted(set(yr))})
    n16 = pd.Period("2016-11")
    nf = sum(u[4] == "free" and cal[u[0]].to_period("M") == n16 for u in r.log)
    print(f"November 2016: lead {100 * (m.book - m.yard)[n16]:+.2f}% in the month, {nf} free changes; lead of the four years without it {1200 * np.delete(L, list(m.index).index(n16)).mean():+.2f}")
    print(f"issuers: {len(own[own != 0])} ever in the book, {(own > 0).sum()} gave more than nothing; the three best gave {100 * own[list(top)].sum() / 4:+.2f} of {a:+.2f} points a year, the three worst {100 * np.sort(own)[:3].sum() / 4:+.2f}")

    G = 100 * (r.ret[0] - r.ret[1]) / 4                      # points a year before costs, by session and issuer
    t0 = int(np.flatnonzero(np.isfinite(r.nav[0]))[0])
    act = r.held >= 0
    act[:t0 + 1] = False
    hm = np.where(act, r.held, 0)
    rows = np.arange(T)[:, None]
    prev = np.maximum(rows - 1, 0)
    ff = {k: pd.DataFrame(getattr(d, k)).ffill().to_numpy() for k in ("close", "size", "cpn")}
    price, size, cpn = (ff[k][prev, hm] for k in ("close", "size", "cpn"))
    kind = {(u[0], u[1]): u for u in r.log if u[3] >= 0}
    what = np.full(act.shape, "", dtype=object)
    thin = np.full(act.shape, np.nan)
    for t, i in zip(*np.nonzero(act), strict=True):
        u = kind[r.since[t, i], i]
        what[t, i] = u[4]
        thin[t, i] = np.nanmin([d.usd[u[0], k] for k in u[2:4] if k >= 0] + [np.inf])
    sis = np.full(act.shape, np.nan)
    for i, q in enumerate(d.members):
        k = r.on[:, q]
        cc = np.where(k, ff["cpn"][:, q], np.nan)
        nn = np.isfinite(cc).sum(1)
        sis[:, i] = np.r_[np.nan, (np.nansum(cc, 1) / np.maximum(nn, 1))[:-1]]
    age = rows - r.since
    left = np.where(d.ended[hm], d.last[hm] - rows, 10 ** 6)
    tot = act.sum()

    def part(name: str, k: np.ndarray) -> None:
        k = k & act
        print(f"  {name:46s} {k.sum() / tot:5.0%} of the time, lead {G[k].sum():+5.2f} points a year; a stake kept there all year {25200 * iy / 4 * ((r.ret[0] - r.ret[1])[k].mean() if k.any() else np.nan):+6.2f}")

    print(f"where the lead before costs was made ({G.sum():+.2f} points a year in all):")
    for a_, b_ in (("held since the first list or the issuer's coming", what == "start"), ("held since a forced change", what == "forced"), ("held since a free change", what == "free"),
                   ("last change up to 126 sessions ago", age <= 126), ("last change older than 126 sessions", age > 126), ("within 90 sessions of its end (known only later)", left <= 90), ("not so", left > 90),
                   ("line above 25 dollars", price > 25), ("line at or under 25 dollars", price <= 25), ("over 300,000 dollars a day", size > 3e5), ("up to 300,000 dollars a day", size <= 3e5),
                   ("coupon under the sisters' mean", cpn < sis - .0005), ("coupon as the sisters", np.abs(cpn - sis) <= .0005), ("coupon above the sisters' mean", cpn > sis + .0005),
                   ("taken on a day with under 50,000 dollars", thin < 5e4), ("taken on a day with under 20,000 dollars", thin < 2e4)):
        part(a_, b_)
    print(f"  money waiting after an ended line: {G[t0 + 1:][~act[t0 + 1:]].sum():+.2f} points a year")
    fr_ = [u for u in r.log if u[4] == "free"]
    us = np.array([np.nanmin([d.usd[u[0], u[2]], d.usd[u[0], u[3]]]) for u in fr_])
    print(f"  free changes by year { {int(k): int(v) for k, v in pd.Series([cal[u[0]].year for u in fr_]).value_counts().sort_index().items()} }; the thinner line traded under 50,000 dollars that day in {(us < 5e4).mean():.1%}, under 20,000 in {(us < 2e4).mean():.1%}")
    usual = np.array([d.hs[u[0], u[2]] + d.hs[u[0], u[3]] for u in fr_])
    more = np.array([d.xsell[u[0], u[2]] + d.xbuy[u[0], u[3]] for u in fr_])
    print(f"  a free change costs {100 * usual.mean():.2f}% at the headline and {100 * (usual + more).mean():.2f}% at the hard fill (middle {100 * np.median(usual + more):.2f}%; the plan reckoned with 0.40 and 0.75)")
    big = np.sort(G[t0 + 1:].ravel())
    print(f"  the 20 best issuer-days gave {big[-20:].sum():+.2f}, the 20 worst {big[:20].sum():+.2f} of {G.sum():+.2f} points a year")
    rng = np.random.default_rng(c["seed"])
    lots, hits = [], []
    for _ in range(c["lot_books"]):
        when: dict = {}
        for u in fr_:
            when.setdefault(u[1], set()).add(u[0] + int(rng.integers(c["lot_shift"][0], c["lot_shift"][1] + 1)))
        q = run_a(d, cfg, lot=(rng, when))
        lots.append(lead(q, d))
        hits.append(sum(u[4] == "free" for u in q.log) / 4)
    lots = np.array(lots)
    print(f"100 books by lot, headline cost: lead middle {np.median(lots):+.2f}, 5th to 95th {np.quantile(lots, .05):+.2f} to {np.quantile(lots, .95):+.2f}, best {lots.max():+.2f}; as good as the rule or better {(lots >= a).sum()}; free changes a year {np.mean(hits):.0f}")

    to = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ca_pref_sisters"
    to.mkdir(parents=True, exist_ok=True)
    day = pd.DataFrame({"book_a": series["book (a)"], "yardstick": series["yardstick"], "book_a_hard": series["book (a), hard fill"], "yardstick_hard": series["yardstick, hard fill"],
                        "b": daily(res["(b)", "headline cost"]["nav"], d), "b_hard": daily(res["(b)", "hard fill"]["nav"], d), "c": daily(res["(c)", "headline cost"]["nav"], d), "c_hard": daily(res["(c)", "hard fill"]["nav"], d),
                        "PFF": fr.PFF, "mix": mix, "SPY": fr.SPY, "bills": rfs})
    day.to_parquet(to / "daily.parquet")
    mon = (1 + day).groupby(day.index.to_period("M")).prod() - 1
    mon.index = mon.index.astype(str)
    mon.to_parquet(to / "monthly.parquet")
    print("\nseries of the books, no securities: nl_results/center/ca_pref_sisters of the store,", len(day), "sessions,", len(mon), "months")


def _two(x: float, _n: int = 2) -> float:
    return round(float(x), 2)


def r_index(r: Run, d: Data) -> pd.DatetimeIndex:
    return d.cal[int(np.flatnonzero(np.isfinite(r.nav[0]))[0]) + 1:]


def reset(x: pd.DataFrame, w: list) -> pd.Series:
    """Fixed parts, set again at each month's last close, no costs."""
    out = []
    for _, g in x.groupby(x.index.to_period("M")):
        v = ((1 + g).cumprod() * w).sum(axis=1)
        out.append(v / v.shift(1).fillna(1.0) - 1)
    return pd.concat(out)


if __name__ == "__main__":
    main(Path(sys.argv[1]), "--count" in sys.argv)
