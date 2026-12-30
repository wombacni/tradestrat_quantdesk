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


def run_a(d: Data, cfg: dict, mult: float = 1.0, hard: bool = False, lot: tuple | None = None, skip: tuple = ()) -> Run:
    """Book (row 0) and yardstick (row 1). `mult` times half a spread; `hard` adds the next day's middle if worse.
    lot = (rng, {issuer: rows}): on these rows, and whenever a line has to be picked, a line by lot."""
    T, L, I = len(d.cal), len(d.issuer), len(d.members)
    ends = month_ends(d.cal, cfg["window"]["start"])
    lst = lists(d, ends, cfg)
    t0 = ends[0]
    cb = d.hs * mult + (d.xbuy if hard else 0)
    cs = d.hs * mult + (d.xsell if hard else 0)
    need = cfg["signal"]["need"]
    v, wait = np.zeros((2, L)), np.zeros((2, I))        # wait: money of an ended or left line
    pool = np.ones(2)                                   # money while no issuer is on the list
    nav, base = np.full((2, T), np.nan), np.full((2, T), np.nan)
    ret, cost, setting = np.zeros((2, T, I)), np.zeros((2, T, I)), np.zeros((2, T))
    held, since = np.full((T + 1, I), -1), np.full((T + 1, I), -1)
    on, h, h0 = np.zeros(L, bool), np.full(I, -1), np.full(I, -1)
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
                ret[b, t] = np.bincount(d.issuer, new[b] - v[b], minlength=I)
            v = new
        paid = np.zeros((2, I))
        trade = t < T - 1
        if trade and t in lst:
            want = lst[t].copy()
            for i in range(I):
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
            gone = np.setdiff1d(np.arange(I), d.issuer[want])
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
                paid[b] += np.bincount(d.issuer, fee, minlength=I)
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
        now = v.sum(1) + wait.sum(1) + pool
        nav[:, t] = now
        if t in lst and trade and t > t0:
            money = now.copy()
    for u in log:
        if u[4] in ("start", "forced", "free", "exit") and u[0] in lst:
            orders[0] += (u[2] >= 0) + (u[3] >= 0)
    return Run(nav, base, ret, cost, setting, held[:T], since[:T], log, orders, turn, count, odd)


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
    T, L, I = len(d.cal), len(d.issuer), len(d.members)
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
