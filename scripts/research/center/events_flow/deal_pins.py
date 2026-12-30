# ruff: noqa: E501
"""Screen of events_flow-r03: takeover targets seen from price and volume alone (`ef_deal_pins`, forms A, B, C), 1999 to 2009.

Plan: docs/research/center/departments/events_flow/rounds/events_flow-r03.md. Settings: config/research/ef_deal_pins.yaml.
Readings: docs/research/center/departments/events_flow/notes/events_flow-r03_build.md. Prints statistics only.

    deal_pins.py count   signals of the 18 settings and the pairs, kept in $SCRATCH; must find 997 and 326. No return.
    deal_pins.py run     once: everything of the plan, into the notes, the store's result folder and trials.csv.

A case is one position by itself: its value at each close from the purchase on, a stake being 1 (`gross`), and the costs paid
on the way (`costs`). The book only decides which cases find a place and how much money they get.
"""
from __future__ import annotations

import importlib.util
import json
import os
import sys
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
NOTES = ROOT / "docs/research/center/departments/events_flow/notes"
CFG = yaml.safe_load((ROOT / "config/research/ef_deal_pins.yaml").read_text())


def _module(name: str):
    spec = importlib.util.spec_from_file_location(name, HERE / f"{name}.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


c3 = _module("r03_count3")
c1 = c3.c1
c2 = _module("r03_count2")
panel = c1.panel
SAME = ["days", "collapse", "rng"]
FREE = set(CFG["endings"]["takeovers"])
TABLES = ("headline", "to 30%", "reason_v1", "last price paid")


# ------------------------------------------------------------------------------------------------ data, cut at the loader
def load(end: str | None = None) -> dict:
    """As `r03_count.load`, but no day after the end of the screen is read, and with the endings booked by then."""
    end = pd.Timestamp(end or CFG["end"])
    if end > pd.Timestamp(CFG["end"]):
        raise ValueError("later days are closed for this screen")
    lines = pd.read_parquet(panel.folder() / "lines.parquet").sort_values("sec", ignore_index=True)
    lines = lines[lines.common & ~lines.unit].reset_index(drop=True)[["sec", "company"]]
    secs = lines.sec.to_numpy()
    kinds = {"ret": (np.nan, np.float32), "usd": (np.nan, np.float32), "price": (np.nan, np.float32), "mark": (8, np.uint8), "primary": (False, bool)}
    parts = []
    for y in range(CFG["first_year"], end.year + 1):
        x = panel.load(list(kinds), f"{y}-01-01", str(min(end, pd.Timestamp(f"{y}-12-31")).date()))
        x = x[np.isin(x.sec, secs)]
        dates = np.unique(x.date.to_numpy())
        r, c = np.searchsorted(dates, x.date.to_numpy()), np.searchsorted(secs, x.sec.to_numpy())
        out = {}
        for k, (fill, tp) in kinds.items():
            a = np.full((len(dates), len(secs)), fill, tp)
            a[r, c] = x[k].to_numpy()
            out[k] = a
        parts.append((dates, out))
    d = {k: np.concatenate([p[1][k] for p in parts]) for k in kinds}
    d["dates"] = np.concatenate([p[0] for p in parts])
    d["lines"] = lines
    e = pd.read_parquet(panel.folder() / "ends.parquet")
    e = e[e.book <= d["dates"][-1]]
    d["ends"] = e[["sec", "last", "reason", "payment", "paid_share", "sharadar_strict_v1", "sharadar_reason_v1"]].reset_index(drop=True)
    return d


def factors(dates: np.ndarray) -> pd.DataFrame:
    f = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/french/daily.parquet", columns=["mkt_rf", "smb", "hml", "rf"])
    f = f.reindex(pd.DatetimeIndex(dates))
    if f.isna().any().any():
        raise ValueError("a session without factors")
    return f


def prepare(d: dict) -> dict:
    """The last row of each line and what its ending pays, by table. Adds to `d` what the cases need."""
    there = np.isfinite(d["price"])
    n = len(there)
    d["z"] = np.where(there.any(0), n - 1 - np.argmax(there[::-1], axis=0), -1)
    e = d["ends"].set_index("sec")
    sec = d["lines"].sec.to_numpy()
    e = e.reindex(sec)
    ended = (d["z"] >= 0) & (d["z"] < n - 1)
    if e.reason[ended].isna().any():
        raise ValueError(f"{int(e.reason[ended].isna().sum())} lines stop without an ending on file")
    if (pd.to_datetime(e["last"][ended]).to_numpy().astype("datetime64[D]") != d["dates"][d["z"][ended]].astype("datetime64[D]")).any():
        raise ValueError("an ending on another day than the last price")
    d["reason"] = np.where(ended, e.reason, "")
    d["raw_pay"] = np.where((e.reason == "paid") & (e.payment == "known"), e.paid_share - 1, np.nan)
    near = np.abs(d["raw_pay"]) <= CFG["endings"]["payment_within"] + 1e-9
    paid, strict = d["reason"] == "paid", e.sharadar_strict_v1.to_numpy()
    d["end"] = {"headline": np.where(paid, np.where(near, d["raw_pay"], 0.0), strict), "to 30%": strict,
                "reason_v1": np.where(paid, np.where(near, d["raw_pay"], 0.0), e.sharadar_reason_v1), "last price paid": np.where(paid, 0.0, strict)}
    d["free"] = np.isin(d["reason"], list(FREE))
    d["side"] = np.where(d["dates"] <= np.datetime64(CFG["cost"]["until"]), CFG["cost"]["side_early"], CFG["cost"]["side_late"])
    d["tradable"] = there & ((d["mark"] & 24) == 0)             # somebody traded, on an exchange
    d["s0"] = int(np.searchsorted(d["dates"], np.datetime64(CFG["start"])))
    return d


# ------------------------------------------------------------------------------------------------ signals
def pins(d: dict, **setting) -> pd.DataFrame:
    x = c1.signals(d, c1.BASE | CFG["pins"] | setting)
    return x[~x.again & (x.year >= pd.Timestamp(CFG["start"]).year)].reset_index(drop=True)


def pairs(d: dict) -> pd.DataFrame:
    s = CFG["pairs"]
    x = c3.candidates(d, s["jump"])
    if not len(x):
        return x
    x = c3.first_only(x[(x["corr"] >= s["link"]) & ((x.before <= s["before"]) | x.before.isna()) & (x.rest <= s["rest"] * x.sd0)])
    return x[x.year >= pd.Timestamp(CFG["start"]).year].reset_index(drop=True)


def middle(d: dict) -> np.ndarray:
    """The market's middle share, as in `r03_count.signals`."""
    ok = d["primary"] & ((d["mark"] & 16) == 0) & (d["price"] >= 1)
    with np.errstate(all="ignore"):
        return np.nanmedian(np.where(ok, np.clip(d["ret"], -0.5, 0.5), np.nan), axis=1)


def quiet_closes(d: dict) -> pd.DataFrame:
    """The rule of `ev01` without its filing: a jump, then closes that stay within 2.5% for three more sessions."""
    s, ret, m = CFG["ev01"], d["ret"], middle(d)
    ok = d["primary"] & ((d["mark"] & 16) == 0)
    rows = []
    for j, c in zip(*np.nonzero(ret - m[:, None] >= s["jump"]), strict=True):
        t = j + s["after"]
        if j < c1.BEFORE + 1 or t >= len(ret) or not ok[j, c] or not ok[t, c] or np.isnan(ret[j - c1.BEFORE:t + 1, c]).any():
            continue
        w = ret[j + 1:t + 1, c]
        path = np.cumprod(np.r_[1.0, 1 + w])
        usd = float(np.median(d["usd"][j:t + 1, c]))
        if (path.max() / path.min() - 1 > s["rng"] or (w - m[j + 1:t + 1]).max() >= s["jump"] or (d["mark"][j:t + 1, c] & 8).any()
                or d["price"][t, c] < s["price"] or usd < s["usd"]):
            continue
        rows.append((c, j, t, usd))
    x = pd.DataFrame(rows, columns=["c", "j", "t", "usd"]).sort_values(["c", "t"], ignore_index=True)
    again = (x.c == x.c.shift()) & (x.t - x.t.shift() < 250)
    return x[~again & (x.t >= d["s0"])].reset_index(drop=True)


def falls(d: dict, x: pd.DataFrame) -> tuple[np.ndarray, np.ndarray]:
    """Per day and pin: down 2 to 10% while alive; and whether the pins are falling together that day."""
    s, n = CFG["second"], len(d["dates"])
    below = np.full((n, len(x)), np.nan, np.float32)
    back = s["sessions"] - 1
    for k, (c, t, e) in enumerate(zip(x.c, x.t, c2.open_until(x, d), strict=True)):
        e = min(e, n - 1)
        p = np.cumprod(1 + np.nan_to_num(d["ret"][t - back:e + 1, c]))
        mid = pd.Series(p).rolling(s["middle"]).median().shift(1).to_numpy()
        below[t + 1:e + 1, k] = (p / mid - 1)[back + 1:]
    have = np.isfinite(below).sum(1)
    with np.errstate(invalid="ignore"):
        share = np.where(have >= s["alive"], (below <= -s["others"]).sum(1) / np.maximum(have, 1), 0)
        return (below <= -s["low"]) & (below > -s["high"]), share >= s["share"]


# ------------------------------------------------------------------------------------------------ cases
@dataclass
class Case:
    kind: str
    c: int
    t: int                       # signal, at this close
    usd: float
    b: int = -1                  # bought at this close; -1: never
    s: int = -1                  # last close held (the last price, or the sale)
    how: str = ""                # ending, sale, open
    gross: np.ndarray = field(default_factory=lambda: np.zeros(0))       # value at each close from b, stake 1
    costs: np.ndarray = field(default_factory=lambda: np.zeros(0))       # costs paid so far, without the purchase
    entry: float = 0.0           # cost of the purchase
    pay: float = 0.0             # what the booked payment of a takeover adds, stake 1
    end: float = 0.0             # what any ending adds, stake 1
    pin: int = -1                # which pin (row of the signals)


def bought(d: dict, t: int, lines: list[int]) -> int:
    for b in range(t + 1, min(t + 1 + CFG["book"]["wait_for_trade"], len(d["dates"]))):
        if all(d["tradable"][b, c] for c in lines):
            return b
    return -1


def sale_day(d: dict, c: int, b: int, hold: int) -> int:
    """The first close from b + hold on at which the line trades; past the data: never."""
    days = np.flatnonzero((d["mark"][b + hold:d["z"][c] + 1, c] & 8) == 0)
    return b + hold + int(days[0]) if len(days) else 10 ** 9


def path(d: dict, c: int, b: int, s: int) -> np.ndarray:
    r = d["ret"][b + 1:s + 1, c].astype(float)
    if np.isnan(r).any():
        raise ValueError("a held day without a return")
    return np.cumprod(np.r_[1.0, 1 + r])


def single(d: dict, kind: str, c: int, t: int, usd: float, hold: int, table: str = "headline", pin: int = -1) -> Case:
    q = Case(kind, c, t, usd, pin=pin)
    q.b = b = bought(d, t, [c])
    if b < 0:
        return q
    n, z, sell = len(d["dates"]), int(d["z"][c]), sale_day(d, c, b, hold)
    q.entry = d["side"][b]
    if sell <= z:
        q.how, q.s = "sale", sell
        g = path(d, c, b, sell)
        q.costs = np.zeros(len(g))
        q.costs[-1] = g[-1] * d["side"][sell]
    elif z < n - 1:
        q.how, q.s = "ending", z
        g = path(d, c, b, z)
        q.end = g[-1] * d["end"][table][c]
        q.pay = q.end if d["free"][c] else 0.0
        g = np.r_[g, g[-1] + q.end]
        q.costs = np.zeros(len(g))
        if not d["free"][c]:
            q.costs[-1] = g[-1] * d["side"][z + 1]
    else:
        q.how, q.s = "open", n - 1
        g = path(d, c, b, n - 1)
        q.costs = np.zeros(len(g))
    q.gross = g
    return q


def pair(d: dict, c: int, p: int, slope: float, t: int, usd: float, rf: np.ndarray, fund: bool = False, table: str = "headline") -> Case:
    """Target bought, partner sold short for `slope` times the stake; numbers of shares never change. `fund`: bills on the proceeds."""
    q = Case("pair", c, t, usd)
    q.b = b = bought(d, t, [c, p])
    if b < 0:
        return q
    h = min(slope, CFG["pairs"]["slope_cap"])
    n, zc, zp, side = len(d["dates"]), int(d["z"][c]), int(d["z"][p]), d["side"]
    q.entry = side[b] * (1 + h)
    sell = sale_day(d, c, b, CFG["book"]["hold"])
    s = min(sell, zc, zp)
    f, g = path(d, c, b, s), path(d, p, b, s)
    loan = np.r_[0.0, np.cumsum(h * g[:-1]) * CFG["pairs"]["loan_a_year"] / 252]
    v = f - h * (g - 1) - loan + (h * np.r_[0.0, np.cumsum(rf[b + 1:s + 1])] if fund else 0)
    costs = np.zeros(len(v))
    against = h * g[-1] * max(0.0, d["end"][table][p]) if zp == s and zp < n - 1 and s != sell else 0.0    # never a gain from the partner's ending
    q.s = s
    if s == sell or (zp == s and zc > s and s < n - 1):
        q.how = "sale"
        v[-1] -= against
        costs[-1] = side[s] * (f[-1] + h * g[-1])
    elif zc == s and s < n - 1:
        q.how = "ending"
        costs[-1] = side[s] * h * g[-1]
        q.end = f[-1] * d["end"][table][c]
        q.pay = q.end if d["free"][c] else 0.0
        v = np.r_[v, v[-1] + q.end - against]
        costs = np.r_[costs, costs[-1] + (0 if d["free"][c] else side[s + 1] * (f[-1] + q.end))]
    else:
        q.how = "open"
    q.gross, q.costs = v, costs
    return q


def cases_a(d: dict, x: pd.DataFrame, table: str = "headline", kind: str = "pin") -> list[Case]:
    return [single(d, kind, c, t, u, CFG["book"]["hold"], table, k) for k, (c, t, u) in enumerate(zip(x.c, x.t, x.usd, strict=True))]


def cases_b(d: dict, y: pd.DataFrame, rf: np.ndarray, fund: bool = False, table: str = "headline") -> list[Case]:
    return [pair(d, c, p, h, t, u, rf, fund, table) for c, p, h, t, u in zip(y.c, y.b, y.slope, y.t, y.usd, strict=True)]


def once(d: dict, a: list[Case], b: list[Case]) -> list[Case]:
    """A company counts once: of two signals within 250 sessions the first; on one day the pin."""
    company, seen, out = d["lines"].company.to_numpy(), {}, []
    for q in sorted(a + b, key=lambda q: (q.t, q.kind != "pin", -q.usd)):
        k = company[q.c]
        if k in seen and q.t - seen[k] < CFG["book"]["hold"]:
            continue
        seen[k] = q.t
        out.append(q)
    return out


# ------------------------------------------------------------------------------------------------ the book
def book(d: dict, cases: list[Case], rf: np.ndarray, mult: float = 1.0, fall: tuple | None = None, bills_only: set | None = None) -> dict:
    """Twenty places, idle cash in bills. `fall`: second stakes for pins that fall together. `bills_only`: these cases keep their
    place but earn the bill rate and cost nothing. Returns the daily series and one row a case with its fate."""
    n, s0, cap, sec = len(d["dates"]), d["s0"], CFG["book"]["places"], CFG["second"]
    grown = np.cumprod(1 + rf)
    due: dict[int, list[int]] = {}
    cases, fate, wanted = list(cases), {}, []

    def queue(i: int) -> None:
        q = cases[i]
        if q.b < 0:
            fate[i] = "no trade"
        else:
            due.setdefault(q.b, []).append(i)

    for i in range(len(cases)):
        queue(i)
    value, held, long, cost, pnl, places = (np.zeros(n) for _ in range(6))
    value[:s0] = 1.0
    cash, least, rows, last_second = 1.0, 1.0, {}, {}
    now: list[list] = []                                     # [case, stake, value]
    for i in range(s0, n):
        cash *= 1 + rf[i]
        stay = []
        for p in now:
            q, k = cases[p[0]], i - cases[p[0]].b
            new = p[1] * (grown[i] / grown[q.b] if bills_only and p[0] in bills_only else q.gross[k] - mult * q.costs[k])
            pnl[i] += new - p[2]
            p[2] = new
            if q.how == "ending" and k == len(q.gross) - 1:       # money of an ending: free from the session after the last price
                cash += new
                rows[p[0]]["out"] = new
            else:
                stay.append(p)
        now = stay
        for j in sorted(due.get(i, []), key=lambda j: (cases[j].t, -cases[j].usd)):
            q = cases[j]
            if len(now) >= cap:
                fate[j] = "no place"
                continue
            one = 0.0 if bills_only and j in bills_only else mult * q.entry
            stake = min(value[i - 1] / cap, max(cash, 0.0) / (1 + one))
            if stake <= 1e-9:
                fate[j] = "no cash"
                continue
            cash -= stake * (1 + one)
            cost[i] += stake * one
            fate[j] = "placed"
            rows[j] = {"stake": stake, "account": value[i - 1], "out": np.nan, "entry": stake * one}
            now.append([j, stake, stake])
        least = min(least, cash)
        stay, sold = [], 0.0
        for p in now:
            q = cases[p[0]]
            if q.how == "sale" and i == q.s:                      # sold at this close: place and money are free from the next session
                sold += p[2]
                rows[p[0]]["out"] = p[2]
            else:
                stay.append(p)
        places[i] = len(now)
        now = stay
        cash += sold
        held[i] = sum(p[2] for p in now)
        value[i] = cash + held[i]
        if fall is not None and fall[1][i]:
            for p in list(now):
                q = cases[p[0]]
                if q.kind == "pin" and fall[0][i, q.pin] and i - last_second.get(q.pin, -10 ** 9) > sec["pause"]:
                    last_second[q.pin] = i
                    usd = float(np.nanmedian(d["usd"][i - sec["sessions"] + 1:i + 1, q.c]))
                    cases.append(single(d, "second", q.c, i, usd, sec["hold"], pin=q.pin))
                    wanted.append(len(cases) - 1)
                    queue(len(cases) - 1)
    for p in now:
        rows[p[0]]["out"] = p[2]
    out = []
    for i, q in enumerate(cases):
        r = rows.get(i, {})
        dead = bool(r) and q.how == "ending"
        x = {"kind": q.kind, "pin": q.pin, "c": q.c, "t": q.t, "b": q.b, "s": q.s, "how": q.how, "fate": fate.get(i, "after the end"), "reason": d["reason"][q.c] if q.how == "ending" else "",
             "taken": q.how == "ending" and bool(d["free"][q.c]), "days": q.s - q.b if q.b >= 0 else 0, "raw_pay": d["raw_pay"][q.c] if q.how == "ending" else np.nan, **r}
        if q.b >= 0:
            x["gain"] = q.gross[-1] - mult * (q.costs[-1] + q.entry) - 1
            x["bills"] = grown[min(q.b + len(q.gross) - 1, n - 1)] / grown[q.b] - 1
            x["over"] = x["gain"] - x["bills"]
            x["pay_add"], x["end_add"] = q.pay, q.end
        if r:
            x["money"] = r["out"] - r["stake"] - r["entry"]
            x["part"] = x["money"] / r["account"]
            x["late"] = q.b - q.t > 1
            x["turn"] = r["stake"] * (1 + (0 if dead or q.how == "open" else q.gross[-1]))
        out.append(x)
    net = np.zeros(n)
    net[s0:] = value[s0:] / value[s0 - 1:-1] - 1
    long[s0 + 1:] = held[s0:-1]
    base = np.where(long > 0, long, np.nan)
    on = (pnl - np.r_[0.0, cost[:-1]]) / base
    share = np.divide(held, value)
    return {"net": net[s0:], "value": value[s0:], "invested": share[s0:], "on": on[s0:], "rf": rf[s0:], "dates": d["dates"][s0:], "places": places[s0:],
            "cases": pd.DataFrame(out), "least_cash": least, "wanted": wanted}


def equal_stakes(d: dict, cases: list[Case], rf: np.ndarray) -> dict:
    """Every case bought, all at the same share of the account each day, purchases and sales charged, the renewal not."""
    n, s0 = len(d["dates"]), d["s0"]
    total, count, after, fees = np.zeros(n), np.zeros(n), np.zeros(n), np.zeros(n)
    for q in cases:
        if q.b < 0:
            continue
        v = q.gross - q.costs
        k = np.arange(q.b + 1, q.b + len(v))
        total[k] += v[1:] / v[:-1].clip(1e-12) - 1
        count[k] += 1
        after[q.b:q.s + (q.how != "sale")] += 1
        fees[q.b] += q.entry
    net = np.where(count > 0, total / np.maximum(count, 1), rf) - fees / np.maximum(after, 1)
    return {"net": net[s0:], "rf": rf[s0:], "dates": d["dates"][s0:], "count": count[s0:]}


def calm_shares(d: dict, x: pd.DataFrame, cases: list[Case], rf: np.ndarray) -> tuple[list[Case], int]:
    """For each pin the five shares nearest in swing and dollars without a jump, over the pin's own days, as one case of the same shape."""
    s, m = CFG["calm"], middle(d)
    ok = d["primary"] & ((d["mark"] & 16) == 0)
    out, short = [], 0
    for q, t in zip(cases, x.t, strict=True):
        z = Case("calm", q.c, q.t, q.usd, pin=q.pin)
        out.append(z)
        if q.b < 0:
            continue
        a = t - s["sessions"] + 1
        w = d["ret"][a:t + 1]
        far = d["ret"][t - s["no_jump"] + 1:t + 1]
        usd = np.median(d["usd"][a:t + 1], axis=0)
        with np.errstate(invalid="ignore"):
            good = (ok[t] & (d["price"][t] >= s["price"]) & np.isfinite(far).all(0) & ~(d["mark"][a:t + 1] & 8).any(0) & (usd >= s["usd"])
                    & ((far - m[t - s["no_jump"] + 1:t + 1, None]).max(0) < s["jump"]))
        good[q.c] = True
        pool = np.flatnonzero(good)
        me = int(np.searchsorted(pool, q.c))
        rank = [pd.Series(v).rank().to_numpy() for v in (w[:, pool].std(0), usd[pool])]
        gap = sum(np.abs(r - r[me]) for r in rank)
        gap[me] = np.inf
        near = pool[np.argsort(gap, kind="stable")[:s["nearest"]]]
        length = len(q.gross)
        gross, costs, entry, used = np.zeros(length), np.zeros(length), 0.0, 0
        for c in near:
            if not d["tradable"][q.b, c]:
                continue
            one = until(d, int(c), q, rf)
            gross, costs, entry, used = gross + one[0], costs + one[1], entry + d["side"][q.b], used + 1
        short += used < s["nearest"]
        if used:
            z.b, z.s, z.how, z.gross, z.costs, z.entry = q.b, q.s, q.how, gross / used, costs / used, entry / used
    return out, short


def until(d: dict, c: int, q: Case, rf: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """One share from the pin's purchase to the pin's last close; what ends or is sold earlier lies in bills until the case is over."""
    length, z = len(q.gross), int(d["z"][c])
    last = min(q.s, z)
    v = path(d, c, q.b, last)
    fee = 0.0
    if z < q.s:
        v = np.r_[v, v[-1] * (1 + d["end"]["headline"][c])]
        fee = 0.0 if d["free"][c] else v[-1] * d["side"][z + 1]
    elif q.how != "open":
        fee = v[-1] * d["side"][last]
    k = len(v)
    gross, costs = np.zeros(length), np.zeros(length)
    gross[:k] = v
    costs[k - 1:] = fee
    for i in range(k, length):
        gross[i] = gross[i - 1] * (1 + rf[q.b + i])
    return gross, costs


# ------------------------------------------------------------------------------------------------ figures
def monthly(r: np.ndarray, dates: np.ndarray, how: str = "mul") -> pd.Series:
    x = pd.Series(r, pd.DatetimeIndex(dates).to_period("M"))
    return (1 + x).groupby(level=0).prod() - 1 if how == "mul" else x.groupby(level=0).sum()


def excess(net: np.ndarray, rf: np.ndarray, dates: np.ndarray) -> pd.Series:
    ok = np.isfinite(net)
    return monthly(net[ok], dates[ok]) - monthly(rf[ok], dates[ok])


def line(y: np.ndarray, x: np.ndarray, lags: int) -> tuple[np.ndarray, np.ndarray]:
    """Least squares with a constant first; errors by Newey and West."""
    n = len(y)
    a = np.column_stack([np.ones(n), x])
    inv = np.linalg.inv(a.T @ a)
    beta = inv @ a.T @ y
    u = a * (y - a @ beta)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    return beta, np.sqrt(np.diag(inv @ s @ inv) * n / (n - a.shape[1]))


def lagged(x: pd.Series, k: int = 1) -> np.ndarray:
    return x.shift(k).to_numpy()


def lines_of(res: dict, fr: pd.DataFrame) -> dict:
    """Point 8. `fr` starts before the book does, so the month before and the days before are on file."""
    dates, nw = res["dates"], CFG["newey_west"]
    y = excess(res["net"], res["rf"], dates)
    bills = monthly(fr.rf.to_numpy(), fr.index)
    f = pd.DataFrame({"mkt": monthly((fr.mkt_rf + fr.rf).to_numpy(), fr.index) - bills, "smb": monthly(fr.smb.to_numpy(), fr.index), "hml": monthly(fr.hml.to_numpy(), fr.index)})
    share = pd.Series(res["invested"], pd.DatetimeIndex(dates)).reindex(fr.index).fillna(0).shift(1).fillna(0)
    f["own"] = monthly(fr.mkt_rf.to_numpy() * share.to_numpy(), fr.index)
    f["up"], f["down"] = f.mkt.clip(lower=0), f.mkt.clip(upper=0)
    out = {}
    for name, cols in {"market, month and month before (decides)": ["mkt"], "with size and value": ["mkt", "smb", "hml"], "market times invested share": ["own"], "falling and rising months apart": ["down", "up"]}.items():
        x = np.column_stack([v for k in cols for v in (f[k].reindex(y.index).to_numpy(), pd.Series(lagged(f[k]), f.index).reindex(y.index).to_numpy())])
        b, e = line(y.to_numpy(), x, nw["months"])
        out[name] = {"intercept": b[0], "error": e[0], "t": b[0] / e[0], "slopes": {f"{k}{w}": round(float(b[1 + 2 * i + j]), 3) for i, k in enumerate(cols) for j, w in enumerate(("", " before"))},
                     "sum t": {k: round(float(b[1 + 2 * i] / e[1 + 2 * i]), 1) for i, k in enumerate(cols)}}
    day = pd.DatetimeIndex(dates)
    x = np.column_stack([fr.mkt_rf.shift(k).reindex(day).to_numpy() for k in range(nw["day_lags"] + 1)])
    b, e = line(res["net"] - res["rf"], x, nw["days"])
    out["daily, five days before too (a month = 21 days)"] = {"intercept": 21 * b[0], "error": 21 * e[0], "t": b[0] / e[0], "slopes": {"market, all days together": round(float(b[1:].sum()), 3)}, "sum t": {}}
    return out


def head(res: dict) -> dict:
    """The figures of one book on the money of the whole account."""
    m = excess(res["net"], res["rf"], res["dates"])
    n, sd = len(m), m.std()
    years = n / 12
    g = np.random.default_rng(CFG["interval"]["seed"])
    k = CFG["interval"]["block_months"]
    at = (g.integers(0, n, (CFG["interval"]["draws"], -(-n // k)))[:, :, None] + np.arange(k)).reshape(CFG["interval"]["draws"], -1)[:, :n] % n
    z = m.to_numpy()[at]
    with np.errstate(all="ignore"):
        boot = z.mean(1) / z.std(1, ddof=1) * np.sqrt(12)
    v = np.cumprod(1 + res["net"])
    top = np.maximum.accumulate(np.r_[1.0, v])[1:]
    return {"mean": m.mean(), "error": sd / np.sqrt(n), "t": m.mean() / (sd / np.sqrt(n)) if sd > 0 else np.nan, "swing": sd, "sharpe": m.mean() / sd * np.sqrt(12) if sd > 0 else np.nan,
            "low": np.nanpercentile(boot, 2.5), "high": np.nanpercentile(boot, 97.5), "months": n, "end": v[-1], "a year": v[-1] ** (1 / years) - 1, "loss": (v / top - 1).min(), "m": m}


def span(m: pd.Series, a: int, b: int) -> pd.Series:
    return m[(m.index.year >= a) & (m.index.year <= b)]


def clustered(v: np.ndarray, group: np.ndarray) -> tuple[float, float, int]:
    v = np.asarray(v, float)
    g = pd.Series(v - v.mean()).groupby(np.asarray(group)).sum()
    return float(v.mean()), float(np.sqrt((g ** 2).sum()) / len(v)), len(g)


# ------------------------------------------------------------------------------------------------ the one run
def p(x: float, k: int = 3) -> str:
    return f"{100 * x:.{k}f}%"


class Out:
    def __init__(self) -> None:
        self.text: list[str] = []
        self.rows: list[tuple] = []

    def __call__(self, *a) -> None:
        s = " ".join(str(v) for v in a)
        self.text.append(s)
        print(s, flush=True)

    def row(self, idea: str, params: str, result: str, purpose: str = "screen", note: str = "") -> None:
        self.rows.append((idea, params, purpose, result, note))


def brief(name: str, h: dict) -> str:
    return f"{name}: {p(h['mean'])} a month over bills, error {p(h['error'])}, t {h['t']:.2f}, Sharpe {h['sharpe']:.2f}, swing {p(h['swing'], 2)}, {p(h['a year'], 2)} a year, largest loss {p(h['loss'], 1)}"


def book_text(say: Out, name: str, d: dict, res: dict, dbl: dict, fr: pd.DataFrame) -> dict:
    h, h2 = head(res), head(dbl)
    k = res["cases"]
    got = k[k.fate == "placed"]
    on = excess(res["on"], res["rf"], res["dates"])
    say(f"\n=== Form {name} ===")
    say(brief("On the whole account", h))
    say(f"Sharpe 95% interval {h['low']:.2f} to {h['high']:.2f}; months {h['months']}; best three months left out: {p(h['m'].sort_values()[:-3].mean())} a month")
    say(brief("At double cost", h2))
    say(f"On invested money only: {p(on.mean())} a month over bills, error {p(on.std() / np.sqrt(len(on)))}, t {on.mean() / on.std() * np.sqrt(len(on)):.2f}, months with a position {len(on)}")
    mk = np.cumprod(1 + (fr.mkt_rf + fr.rf).loc[res["dates"][0]:].to_numpy())
    bl = np.cumprod(1 + res["rf"])
    say(f"100,000 dollars became {1e5 * h['end']:,.0f}; bills {1e5 * bl[-1]:,.0f} ({p(bl[-1] ** (12 / h['months']) - 1, 2)} a year); market {1e5 * mk[-1]:,.0f} ({p(mk[-1] ** (12 / h['months']) - 1, 2)} a year, largest loss {p((mk / np.maximum.accumulate(np.r_[1, mk])[1:] - 1).min(), 1)})")
    years = h["months"] / 12
    say(f"Invested share of the account {p(res['invested'].mean(), 1)}, places used {res['places'].mean():.1f} of 20, all taken on {p((res['places'] >= 20).mean(), 0)} of days; purchases and sales {(got.turn / got.account).sum() / years:.2f} times the account a year")
    say(f"Signals {len(k)}, placed {len(got)} ({len(got) / years:.0f} a year); {k.fate.value_counts().to_dict()}; bought later than the next close {int(got.late.sum())}; open at the end {int((got.how == 'open').sum())}; least cash {res['least_cash']:.6f}; stakes under a twentieth {int((got.stake < got.account / 20 * 0.999).sum())}")
    by = pd.DatetimeIndex(d["dates"][k.t]).year
    say("Signals without a place, by year:", pd.Series(by[(k.fate == "no place").to_numpy()]).value_counts().sort_index().to_dict(), "for want of cash:", int((k.fate == "no cash").sum()))
    yr = pd.DatetimeIndex(res["dates"]).year
    mm = (fr.mkt_rf + fr.rf).loc[res["dates"][0]:].to_numpy()
    say("Year: return, bills, market; mean a month over bills; invested share")
    for y in sorted(set(yr)):
        w = yr == y
        say(f"  {y}: {p(np.prod(1 + res['net'][w]) - 1, 2)}, {p(np.prod(1 + res['rf'][w]) - 1, 2)}, {p(np.prod(1 + mm[w]) - 1, 2)}; {p(span(h['m'], y, y).mean())}; {p(res['invested'][w].mean(), 0)}")
    for a, b in CFG["spans"]:
        s = span(h["m"], a, b)
        if len(s):
            say(f"  {a} to {b}: {p(s.mean())} a month over bills, t {s.mean() / s.std() * np.sqrt(len(s)):.2f}")
    mkt = monthly(mm, res["dates"]) - monthly(res["rf"], res["dates"])
    say("Three worst months, over bills, with the market's:", "; ".join(f"{i}: {p(v, 2)} (market {p(mkt[i], 2)})" for i, v in h["m"].sort_values()[:3].items()))
    say("Lines (intercept a month):")
    h["lines"] = lines_of(res, fr)
    for n, v in h["lines"].items():
        say(f"  {n}: {p(v['intercept'])}, error {p(v['error'])}, t {v['t']:.2f}; slopes {v['slopes']}")
    done = got[got.how != "open"]
    say(f"Gain a case after costs, over bills: mean {p(got.over.mean(), 2)}, middle {p(got.over.median(), 2)}, swing {p(got.over.std(), 1)}; above zero {p((got.over > 0).mean(), 0)}; cases ended {len(done)}")
    best = got.sort_values("part")
    say("Ten best cases, after costs:", ", ".join(p(v, 1) for v in best.gain[::-1][:10]), "| ten worst:", ", ".join(p(v, 1) for v in best.gain[:10]))
    say(f"  their part of the account, sums: best {p(best.part[-10:].sum(), 1)}, worst {p(best.part[:10].sum(), 1)}, all {p(best.part.sum(), 1)}")
    h.update(double=h2, on=on.mean(), cases=len(got), signals=len(k))
    return h


def conditions(say: Out, name: str, h: dict, near: float) -> list[bool]:
    b = CFG["bars"]
    first = next(iter(h["lines"].values()))["intercept"]
    late = span(h["m"], 2002, 2009).mean()
    met = [bool(v) for v in (h["mean"] >= b["mean"], h["double"]["mean"] > 0, first > 0, late > 0, near >= b["neighbours"])]
    say(f"\nWhat drops form {name} (each must be met):")
    for (t, v), ok in zip((("1. at least 0.10% a month over bills after costs", h["mean"]), ("2. above zero at double cost", h["double"]["mean"]), ("3. the part beyond the market above zero", first),
                           ("4. 2002 to 2009 alone above zero", late), ("5. mean of the 17 neighbours at least 0.067%", near)), met, strict=True):
        say(f"  {t}: {p(v)} {'met' if ok else 'NOT MET'}")
    say(f"  Sharpe ratio {h['sharpe']:.2f} against {b['sharpe']} for a frozen plan: {'reached' if h['sharpe'] >= b['sharpe'] else 'not reached'}; 2% a year over bills: {p((1 + h['mean']) ** 12 - 1, 2)}")
    return met


def short(h: dict) -> str:
    return f"{p(h['mean'])} a month over bills, t {h['t']:.2f}, Sharpe {h['sharpe']:.2f}"


def report(d: dict, fr: pd.DataFrame, sig: dict, y: pd.DataFrame, ev: pd.DataFrame, say: Out) -> dict:
    """Everything of the plan, in its order. `sig`: signals by setting (days, collapse, rng)."""
    d = prepare(d)
    rf = fr.rf.to_numpy()
    key = tuple(CFG["pins"][k] for k in SAME)
    x = sig[key]
    kept: dict = {}
    # the three forms
    a = cases_a(d, x)
    b = cases_b(d, y, rf)
    fall = falls(d, x)
    A, A2 = book(d, a, rf), book(d, a, rf, 2)
    ha = book_text(say, "A, pins held to the payment (the headline)", d, A, A2, fr)
    near_a, near_c, counts = {}, {}, {}
    for s, v in sig.items():
        if s == key:
            continue
        ca = cases_a(d, v)
        near_a[s] = head(book(d, ca, rf))["mean"]
        near_c[s] = head(book(d, once(d, ca, b), rf, fall=falls(d, v)))["mean"]
        counts[s] = len(v)
    na, nc = float(np.mean(list(near_a.values()))), float(np.mean(list(near_c.values())))
    ma = conditions(say, "A", ha, na)
    say(f"\nThe 17 neighbours of A: mean {p(na)} a month over bills, ratio to the headline {na / ha['mean']:.2f} (decides nothing); least {p(min(near_a.values()))}, most {p(max(near_a.values()))}")
    for days in CFG["neighbours"]["days"]:
        g = [v for s, v in near_a.items() if s[0] == days]
        say(f"  {days} sessions: mean {p(np.mean(g))} of {len(g)} settings, signals {min(counts[s] for s in counts if s[0] == days)} to {max(counts[s] for s in counts if s[0] == days)}")
    say("  each (sessions, part of the old swing, closes within): " + "; ".join(f"{s}: {p(v)}" for s, v in near_a.items()))
    say.row("ef_deal_pins", "form A, headline: 15 sessions, a quarter, 3%", f"{short(ha)}; double cost {p(ha['double']['mean'])}; conditions met {ma}")
    say.row("ef_deal_pins", "17 neighbours of form A: 10, 15, 20 sessions x 1/4, 1/3 x 2, 3, 5%", f"mean {p(na)} a month over bills", "check", "17 looks, one row by the plan")

    # endings
    k = A["cases"]
    got = k[k.fate == "placed"].copy()
    say("\n=== Endings of form A ===")
    say("Placed cases by ending:", got.reason.replace("", "none").value_counts().to_dict(), "| all signals bought:", k[k.b >= 0].reason.replace("", "none").value_counts().to_dict())
    whole = got.part.sum()
    w = got.stake / got.account
    add = w * got.pay_add
    say(f"Payment of takeovers against the last price, sum over all cases as a share of the account: up {p(add[add > 0].sum(), 2)} in {int((add > 0).sum())} cases, down {p(add[add < 0].sum(), 2)} in {int((add < 0).sum())}, together {p(add.sum(), 2)} = {add.sum() / whole:.2f} of the whole gain of all cases after costs ({p(whole, 2)}; over bills {p((w * got.over).sum(), 2)})")
    far = got.raw_pay.abs() > CFG["endings"]["payment_within"] + 1e-9
    say(f"Payments further than 5% from the last price, booked at the last price: up {int((far & (got.raw_pay > 0)).sum())}, down {int((far & (got.raw_pay < 0)).sum())}; their sum would have been {p((w[far] * got.raw_pay[far]).sum(), 2)} of the account at the stake")
    odd = (got.how == "ending") & ~got.taken
    say(f"Endings that are no takeover: {int(odd.sum())}, sum of what the table takes {p((w * got.end_add)[odd].sum(), 2)} of the account = {p((w * got.end_add)[odd].sum() / ha['months'])} a month")
    for t, what in (("to 30%", "payments believed to 30%"), ("reason_v1", "sharadar_reason_v1, payments to 5%"), ("last price paid", "every takeover at its last price")):
        h = head(book(d, cases_a(d, x, t), rf))
        say(brief(f"  {what}", h))
        say.row("ef_deal_pins", f"form A, endings: {what}", short(h), "check")
        if t == "last price paid" and h["mean"] < CFG["bars"]["mean"]:
            say("  READS: HANGS ON THE ENDINGS (under 0.10% a month with every takeover at its last price)")
    say("\n=== Taken over or not (form A, placed) ===")
    for name, g in (("taken over", got[got.taken]), ("not taken over", got[~got.taken & (got.how != "open")]), ("open on the last day", got[got.how == "open"])):
        if len(g):
            say(f"  {name}: {len(g)} cases, {p(g.days.sum() / got.days.sum(), 0)} of holding days, mean gain after costs {p(g.gain.mean(), 2)}, over bills {p(g.over.mean(), 2)}, middle days {g.days.median():.0f}, sum of the account {p(g.part.sum(), 1)}")

    # without the ten best
    ten = set(got.sort_values("part").index[-10:])
    h = head(book(d, a, rf, bills_only=ten))
    say(brief("\nWithout the ten best cases (their places earn bills)", h))
    say.row("ef_deal_pins", "form A without the ten best cases", short(h), "check")

    # form B
    B, B2 = book(d, b, rf), book(d, b, rf, 2)
    hb = book_text(say, "B, target against partner (decides nothing; long and short together up to twice the stake)", d, B, B2, fr)
    kb = B["cases"]
    say(f"Placed pairs ended by: target {int(((kb.fate == 'placed') & (kb.how == 'ending')).sum())}, partner first {int(((kb.fate == 'placed') & (kb.how == 'sale') & (kb.days < CFG['book']['hold'])).sum())}, sold after 250 sessions {int(((kb.fate == 'placed') & (kb.how == 'sale') & (kb.days >= CFG['book']['hold'])).sum())}")
    fund = head(book(d, cases_b(d, y, rf, fund=True), rf))
    say(brief("Second line, bills less 0.5% on the proceeds of the short", fund))
    say.row("ef_deal_pairs", "form B: link 0.95, new, calm; short of the partner", f"{short(hb)}; double cost {p(hb['double']['mean'])}")
    say.row("ef_deal_pairs", "form B, bills less 0.5% on the proceeds", short(fund), "check", "second line of the plan")

    # form C
    both = once(d, a, b)
    C, C2 = book(d, both, rf, fall=fall), book(d, both, rf, 2, fall=fall)
    hc = book_text(say, "C, one book of A, B and second stakes", d, C, C2, fr)
    mc = conditions(say, "C", hc, nc)
    say(f"  neighbours of C: mean {p(nc)}, ratio {nc / hc['mean']:.2f}; C less A {p((1 + hc['mean']) ** 12 - (1 + ha['mean']) ** 12, 2)} a year (the mix of pins and pairs)")
    kc = C["cases"]
    say("  placed by kind", kc[kc.fate == "placed"].kind.value_counts().to_dict(), "signals by kind", kc.kind.value_counts().to_dict(), "dropped because the company was signalled before", len(a) + len(b) - len(both))
    plain = head(book(d, both, rf))
    say(brief("C without second stakes", plain))
    s2 = kc[kc.kind == "second"]
    say("Second stakes by themselves:")
    for name, g in (("wanted and bought or buyable", s2[s2.b >= 0]), ("placed", s2[s2.fate == "placed"])):
        if len(g):
            wk = pd.DatetimeIndex(d["dates"][g.t]).to_period("W").astype(str)
            m, e, nwk = clustered(g.over.to_numpy(), wk)
            say(f"  {name}: {len(g)} in {nwk} weeks, mean gain a case after costs {p(g.gain.mean(), 2)}, over bills {p(m, 2)}, error by week {p(e, 2)}, t {m / e if e else np.nan:.2f}")
    say(f"  wanted {len(s2)}, {s2.fate.value_counts().to_dict()}, by year {pd.Series(pd.DatetimeIndex(d['dates'][s2.t]).year).value_counts().sort_index().to_dict()}")
    say.row("ef_pins_fall_together", "form C: pins, pairs and second stakes in twenty places", f"{short(hc)}; double cost {p(hc['double']['mean'])}; neighbours {p(nc)}; conditions met {mc}")
    say.row("ef_pins_fall_together", "form C without second stakes", short(plain), "check")
    say.row("ef_pins_fall_together", "second stakes by themselves", f"wanted {len(s2)}, placed {int((s2.fate == 'placed').sum())}, mean over bills of the placed {p(s2[s2.fate == 'placed'].over.mean(), 2)}" if len(s2) else "none", "check")

    # point 7
    say("\n=== Checks of point 7 ===")
    q = equal_stakes(d, a, rf)
    h = head(q)
    say(brief(f"All pins at equal stakes, fully invested, renewal not charged ({q['count'].mean():.1f} held on average, days without any {int((q['count'] == 0).sum())})", h))
    say.row("ef_deal_pins", "all pins at equal stakes, renewed daily before the cost of renewal", short(h), "check")
    e = cases_a(d, ev, kind="quiet")
    E = book(d, e, rf)
    h = head(E)
    ge = E["cases"]
    dead = ge[(ge.b >= 0) & (ge.how != "open")]
    say(brief(f"Rule of ev01 without its filing ({len(ev)} signals, placed {int((ge.fate == 'placed').sum())}, taken over within the holding {p(dead.taken.mean(), 0)})", h))
    v = next(iter(lines_of(E, fr).values()))
    say(f"  beyond the market {p(v['intercept'])}, t {v['t']:.2f}, slopes {v['slopes']}")
    say.row("ef_deal_pins", "rule of ev01 without its filing: jump 10%, closes within 2.5% for three sessions", short(h), "check")
    calm, missing = calm_shares(d, x, a, rf)
    K = book(d, calm, rf)
    h = head(K)
    kk = K["cases"]
    say(brief(f"Calm shares without a jump, in the places and on the days of the pins (fewer than five for {missing} pins)", h))
    v = next(iter(lines_of(K, fr).values()))
    say(f"  beyond the market {p(v['intercept'])}, t {v['t']:.2f}, slopes {v['slopes']}")
    for name, ix in (("all signals", (k.b >= 0) & (kk.b >= 0)), ("placed", (k.fate == "placed") & (kk.b >= 0))):
        diff = (k.over - kk.over)[ix].to_numpy()
        m, er, _ = clustered(diff, pd.DatetimeIndex(d["dates"][k.b[ix]]).to_period("M").astype(str))
        say(f"  {name}: {int(ix.sum())} cases, pin over bills {p(k.over[ix].mean(), 2)}, its five calm shares {p(kk.over[ix].mean(), 2)}, difference {p(m, 2)}, error by month of purchase {p(er, 2)}, t {m / er if er else np.nan:.2f}")
    say.row("ef_deal_pins", "five calm shares without a jump over each pin's own days, a comparison and no book", short(h), "check")
    kept.update(A=(A, A2), B=(B, B2), C=(C, C2), ha=ha, hb=hb, hc=hc, near=near_a)
    big = [np.abs(d["ret"][r.b + 1:r.s + 1, r.c]).max() if r.s > r.b else 0 for r in got.itertuples()]
    spiky = [(d["mark"][r.b:r.s + 1, r.c] & 2).any() for r in got.itertuples()]
    say(f"\nPrices nobody could trade: cases of A with a day of 50% or more {int((np.array(big) >= 0.5).sum())}, with a price that came back the next day {int(np.sum(spiky))}; bought at the last price on file {int((got.how.eq('ending') & (got.days == 0)).sum())}")
    return kept


def all_settings() -> list[tuple]:
    g = CFG["neighbours"]
    return [(a, b, c) for a in g["days"] for b in g["collapse"] for c in g["rng"]]


def scratch() -> Path:
    return Path(os.environ["SCRATCH"])


def count() -> None:
    """Signals only. Finds the counts of the plan again, and that a signal does not change when the data stop at 2004."""
    d = prepare(load())
    ex, out = CFG["expect"], {}
    print("sessions", len(d["dates"]), "last day", str(d["dates"][-1])[:10], "lines", d["ret"].shape[1], "endings on file", len(d["ends"]))
    x = pins(d)
    y = pairs(d)
    hit, together = falls(d, x)
    first = np.zeros_like(hit)
    for k in range(hit.shape[1]):
        last = -99
        for i in np.flatnonzero(hit[:, k]):
            if i - last > 20:
                first[i, k], last = True, i
    i = np.nonzero(first)[0]
    j = i[together[i]]
    weeks = len(set(pd.to_datetime(d["dates"][j]).to_period("W")))
    out = {"pins": len(x), "pairs": len(y), "falls": len(i), "falls_together": len(j), "weeks_together": weeks}
    print("found", out, "expected", ex)
    cut = load("2004-12-31")
    n = len(cut["dates"])
    same = [pins(cut)[["c", "j", "t"]].equals(x[x.t < n][["c", "j", "t"]].reset_index(drop=True)), pairs(cut)[["c", "j", "t", "b"]].equals(y[y.t < n][["c", "j", "t", "b"]].reset_index(drop=True))]
    print("signals the same when the data stop at the end of 2004 (pins, pairs)", same)
    if out != ex or not all(same):
        sys.exit("STOP: the counts are not found again")
    x.to_parquet(scratch() / "pins_15_0.25_0.03.parquet")
    y.to_parquet(scratch() / "pairs.parquet")
    quiet_closes(d).to_parquet(scratch() / "ev01.parquet")
    for s in all_settings():
        f = scratch() / f"pins_{s[0]}_{s[1]}_{s[2]}.parquet"
        if not f.exists():
            z = pins(d, **dict(zip(SAME, s, strict=True)))
            z.to_parquet(f)
            print(s, len(z), flush=True)
    (scratch() / "counts.json").write_text(json.dumps(out))


def run() -> None:
    final = NOTES / "events_flow-r03_final_print.txt"
    if final.exists():
        sys.exit("the run was made; it is made once")
    if json.loads((scratch() / "counts.json").read_text()) != CFG["expect"]:
        sys.exit("the counts are not the plan's")
    d = load()
    fr = factors(d["dates"])
    sig = {s: pd.read_parquet(scratch() / f"pins_{s[0]}_{s[1]}_{s[2]}.parquet") for s in all_settings()}
    say = Out()
    say("Screen ef_deal_pins (events_flow-r03), forms A, B, C, 1999 to 2009; plan and readings in the notes of the round. Statistics only.")
    try:
        kept = report(d, fr, sig, pd.read_parquet(scratch() / "pairs.parquet"), pd.read_parquet(scratch() / "ev01.parquet"), say)
    finally:
        final.write_text("\n".join(say.text) + "\n")
    folder = Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ef_deal_pins"
    folder.mkdir(parents=True)
    for f in "ABC":
        r, r2 = kept[f]
        pd.DataFrame({"net": r["net"], "net_double_cost": r2["net"], "bills": r["rf"], "invested": r["invested"], "on_invested": r["on"]}, index=pd.DatetimeIndex(r["dates"], name="date")).to_parquet(folder / f"daily_{f}.parquet")
        k = r["cases"].copy()
        k["sec"] = d["lines"].sec.to_numpy()[k.c]
        for q in ("t", "b", "s"):
            k[f"{q}_date"] = [d["dates"][v] if v >= 0 else np.datetime64("NaT") for v in k[q]]
        k.drop(columns="c").to_parquet(folder / f"cases_{f}.parquet")
    write_rows(say.rows, "ext/sharadar/panel, ext/french/daily", "1999-01 to 2009-12")


def write_rows(rows: list[tuple], data: str, period: str) -> None:
    now = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
    q = [{"timestamp": now, "round": "events_flow-r03", "member": "quant", "idea": i, "params": a, "dataset": data, "period": period, "purpose": u, "result": r, "note": n} for i, a, u, r, n in rows]
    pd.DataFrame(q).to_csv(HERE / "trials.csv", mode="a", header=False, index=False, lineterminator="\r\n")


if __name__ == "__main__":
    {"count": count, "run": run}[sys.argv[1]]()
