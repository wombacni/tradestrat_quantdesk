# ruff: noqa: E501
"""Checker's own recomputation of step 1 of the plan cr_new_perp_short (2021 to 2024), from the raw files.

    python r02_newperp.py <folder for the case tables> [second]
    python r02_newperp.py <folder for the case tables> second read     # the one read, 2025 and 2026
    python r02_newperp.py <folder for the case tables> second third read

"third" mends two faults found in comparing the read: the like day of comparison 2 has its
decision inside the period, and a forced closing is booked when its 5-minute bar ends.

"second" mends two faults of the first run, found in the comparison: the move of a day needs a
traded day before it (not a close days old), and the hour of the crash frees the place and books
the exit costs of that hour. Without the word the first figures come out again.

Written from the plan (sections 2 to 10) and the checker's column "I take". No code of newperp/ is used.
Choices where both are silent are marked CHOICE. No file of a month after the period is opened.
Time: hour index i is the bar that opens i hours after 1 Jan 2020; it ends at time i + 1.
"""

from __future__ import annotations

import io
import json
import os
import sys
import zipfile
from functools import cache, lru_cache
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from scipy import stats

ROOT = Path(__file__).resolve().parents[5]
STORE = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive"
UM = STORE / "raw/data/futures/um/monthly"
BOOK = STORE / "reduced/data/futures/um/daily/bookDepth"
ORIGIN = pd.Timestamp("2020-01-01")
ORIGIN_MS = ORIGIN.value // 1_000_000
READ = (
    "read" in sys.argv[2:]
)  # 1 January 2025 to 30 November 2026, on the head's order of 2026-12-29 02:18 UTC
THIRD = "third" in sys.argv[2:]
START = pd.Timestamp("2025-01-01" if READ else "2021-01-01")
END = pd.Timestamp("2026-12-01" if READ else "2025-01-01")
NH = int((END - ORIGIN) / pd.Timedelta("1h"))
ND = NH // 24
LAST_MONTH = "2026-11" if READ else "2024-12"
DEV0 = (START - ORIGIN).days
COLS = [
    "open_time",
    "open",
    "high",
    "low",
    "close",
    "volume",
    "close_time",
    "quote_volume",
    "count",
    "taker_buy_volume",
    "taker_buy_quote_volume",
    "ignore",
]
FEE, SPREAD_TEN, SPREAD_FLOOR, SPREAD_UNKNOWN = 5e-4, 1e-4, 1e-4, 10e-4
ORDER, LEAST_BOOK = 2500.0, 48000.0


def month_of(f: Path) -> str:
    return f.stem[-7:]


def read_zip(f: Path, names: list[str] | None, use: list[str]) -> pd.DataFrame:
    assert month_of(f) <= LAST_MONTH, f
    with zipfile.ZipFile(f) as z:
        raw = z.read(z.namelist()[0])
    head = not raw[:1].isdigit()
    return pd.read_csv(
        io.BytesIO(raw), header=0 if head else None, names=None if head else names, usecols=use
    )


def files(kind: str, sym: str, sub: str = "") -> list[Path]:
    d = UM / kind / sym / sub if sub else UM / kind / sym
    return [f for f in sorted(d.glob("*.zip")) if month_of(f) <= LAST_MONTH]


# ---------------------------------------------------------------- hourly tables, one contract at a time
class Coin:
    def __init__(self, sym: str):
        self.close = np.full(NH, np.nan)
        quote = np.zeros(NH)
        self.traded = np.zeros(NH, bool)
        for f in files("klines", sym, "1h"):
            d = read_zip(f, COLS, ["open_time", "close", "volume", "quote_volume"])
            i = ((d.open_time.to_numpy() - ORIGIN_MS) // 3_600_000).astype(int)
            ok = (i >= 0) & (i < NH)
            i = i[ok]
            self.close[i] = d.close.to_numpy()[ok]
            quote[i] = d.quote_volume.to_numpy()[ok]
            self.traded[i] = d.volume.to_numpy()[ok] > 0
        idx = np.where(self.traded, np.arange(NH), -1)
        self.lasti = np.maximum.accumulate(idx)
        px = np.where(self.lasti >= 0, self.close[np.maximum(self.lasti, 0)], np.nan)
        self.px = px  # last traded close at the end of hour i
        t = self.traded.reshape(ND, 24)
        self.day_traded = t.any(1)
        self.day_full = t.all(1)
        self.day_usd = quote.reshape(ND, 24).sum(1)
        self.days_cum = np.cumsum(self.day_traded)  # days with a trade up to and with day d
        self.day_close = px.reshape(ND, 24)[:, -1]


COINS: dict[str, Coin] = {}


@lru_cache(maxsize=60)
def five(sym: str, month: str):
    """5-minute bars of one month: open time in minutes since the origin, and what is needed."""
    f = UM / "klines" / sym / "5m" / f"{sym}-5m-{month}.zip"
    if month > LAST_MONTH or not f.exists():
        return None
    d = read_zip(
        f,
        COLS,
        [
            "open_time",
            "high",
            "close",
            "volume",
            "quote_volume",
            "taker_buy_volume",
            "taker_buy_quote_volume",
        ],
    )
    m = ((d.open_time.to_numpy() - ORIGIN_MS) // 60_000).astype(int)
    return {"m": m, **{c: d[c].to_numpy(float) for c in d.columns if c != "open_time"}}


def five_window(sym: str, m0: int, m1: int) -> dict:
    """All 5-minute bars with open minute in [m0, m1)."""
    out: dict[str, list] = {}
    t = ORIGIN + pd.Timedelta(minutes=m0)
    last = ORIGIN + pd.Timedelta(minutes=max(m1 - 1, m0))
    for p in pd.period_range(t, last, freq="M"):
        a = five(sym, str(p))
        if a is None:
            continue
        s = (a["m"] >= m0) & (a["m"] < m1)
        for k, v in a.items():
            out.setdefault(k, []).append(v[s])
    if not out:
        return {
            k: np.array([])
            for k in [
                "m",
                "high",
                "close",
                "volume",
                "quote_volume",
                "taker_buy_volume",
                "taker_buy_quote_volume",
            ]
        }
    return {k: np.concatenate(v) for k, v in out.items()}


@cache
def funding(sym: str):
    """Payments by whole hour (stamp floored): sorted hours since the origin and rates."""
    got: dict[int, float] = {}
    for f in files("fundingRate", sym):
        d = read_zip(
            f,
            ["calc_time", "funding_interval_hours", "last_funding_rate"],
            ["calc_time", "last_funding_rate"],
        )
        for t, r in zip(d.calc_time, d.last_funding_rate, strict=True):
            h = int((t - ORIGIN_MS) // 3_600_000)
            got[h] = got.get(h, 0.0) + float(r)
    h = np.array(sorted(got), dtype=int)
    return h, np.array([got[x] for x in h])


def payments(sym: str, after: float, upto: float, p0: float):
    """Hours and amounts (rate x price at the stamp / entry) of the payments with after < h <= upto."""
    h, r = funding(sym)
    s = (h > after) & (h <= upto)
    h, r = h[s], r[s]
    px = COINS[sym].px[np.clip(h - 1, 0, NH - 1)]  # close of the hour that ends at the stamp
    return h, r * px / p0


def half_spread(sym: str, t_hours: float) -> float:
    m1 = int(round(t_hours * 60))
    a = five_window(sym, m1 - 60, m1)
    v, q, bb, bq, c = (
        a[k]
        for k in ["volume", "quote_volume", "taker_buy_volume", "taker_buy_quote_volume", "close"]
    )
    both = (bb > 0) & (v - bb > 1e-9 * np.maximum(v, 1e-30))
    if not both.any():
        return SPREAD_UNKNOWN
    g = (bq[both] / bb[both] - (q[both] - bq[both]) / (v[both] - bb[both])) / 2 / c[both]
    g = g[np.isfinite(g)]
    return max(float(g.mean()), SPREAD_FLOOR) if len(g) else SPREAD_UNKNOWN


def impact(sym: str, t_hours: float, side: int, order: float) -> tuple[float, bool]:
    """1% x order / (2 x dollars within 1% on the side hit); 48,000 dollars where no book is stored."""
    t = ORIGIN + pd.Timedelta(minutes=int(round(t_hours * 60)))
    day = (t - pd.Timedelta("1min")).strftime("%Y-%m-%d")
    f = BOOK / sym / f"{sym}-bookDepth-{day}.parquet"
    usd, stored = LEAST_BOOK, False
    if day[:7] <= LAST_MONTH and f.exists():
        d = pd.read_parquet(f, columns=["bar_end", "percentage", "notional"])
        d = d[(d.percentage == side) & (d.bar_end <= t)]
        if len(d):
            v = float(d.sort_values("bar_end").notional.iloc[-1])
            if v > 0:
                usd, stored = v, True
    return 0.01 * order / (2 * usd), stored


# ---------------------------------------------------------------- one case
def the_ten(listed: list[str], d: int, leave: str) -> list[str]:
    """The ten for the decision at 00:00 of day d."""
    got = []
    for s in listed:
        c = COINS[s]
        if s == leave or d < 30 or not c.day_traded[d - 30 : d].all() or c.days_cum[d - 1] < 60:
            continue
        got.append((-float(np.median(c.day_usd[d - 30 : d])), s))
    return [s for _, s in sorted(got)[:10]]


def hole(i: int, ten: list[str]) -> bool:
    return (not COINS["BTCUSDT"].traded[i]) or sum(not COINS[s].traded[i] for s in ten) >= 3


def walk(sym: str, ten: list[str], first: int, last: int, x: int):
    """First hour in [first, last] without a trade that is no hole. Returns (kind, hour of the close)."""
    c = COINS[sym]
    for i in np.flatnonzero(~c.traded[first : last + 1]) + first:
        if hole(int(i), ten):
            continue
        later = np.flatnonzero(c.traded[i + 1 : min(x + 121, NH)])
        if len(later):
            return "pause", int(i + 1 + later[0]), int(i)
        return "end", int(c.lasti[i]), int(i)
    return None, None, None


def next_five(sym: str, m: int):
    """Close of the 5-minute bar that opens at minute m, or of the next traded one: (price, end in hours)."""
    for width in (60, 7 * 1440):
        a = five_window(sym, m, m + width)
        k = np.flatnonzero(a["volume"] > 0)
        if len(k):
            return float(a["close"][k[0]]), (a["m"][k[0]] + 5) / 60
    return None, None


def simulate(
    sym,
    d,
    ten,
    *,
    maint=0.05,
    margin=1.0,
    shift=0,
    cost_mult=1.0,
    fee=FEE,
    spread_mult=1.0,
    impact_mult=1.0,
    order=ORDER,
    paths=False,
):
    c = COINS[sym]
    f_bar = (d + shift) * 24
    x = f_bar + 168
    if x >= NH:
        return None
    t0, tx = f_bar + 1, x + 1
    if not c.traded[f_bar] and not hole(f_bar, ten):
        return None  # CHOICE: no trade in the fill hour (and no hole): no case
    p0 = float(c.px[f_bar])
    out = {"note": [], "forced": False}

    kind, h_close, h_silent = walk(sym, ten, f_bar + 1, x, x)
    if kind is None:
        te, scan_end, pe = tx, tx, float(c.px[x])
        end_how = "exit"
    elif kind == "pause":
        te, scan_end, pe = h_close + 1, h_silent, float(c.px[h_close])
        end_how = "pause"
        out["note"].append(f"short pause from hour {h_silent}")
    else:
        te, scan_end, pe = h_close + 1, h_close + 1, float(c.px[h_close])
        end_how = "end"
        out["note"].append(f"short ended after hour {h_close}")

    # forced closing on 5-minute highs
    a = five_window(sym, t0 * 60, scan_end * 60)
    fh, fa = payments(sym, t0, scan_end, p0)
    cum = np.concatenate([[0.0], np.cumsum(fa)])
    fbar = cum[np.searchsorted(fh, a["m"] / 60, side="right")]
    hit = np.flatnonzero((a["volume"] > 0) & (a["high"] >= p0 * (1 + margin + fbar) / (1 + maint)))
    forced_at = None
    if len(hit):
        forced_at = a["m"][hit[0]] / 60
    elif end_how == "pause":
        h2, a2 = payments(sym, t0, te, p0)
        if pe >= p0 * (1 + margin + a2.sum()) / (1 + maint):
            forced_at = float(te)
    if forced_at is not None:
        out["forced"] = True
        end_how = "forced"
    out["end_how"] = end_how

    # the short
    hs_in = half_spread(sym, t0)
    imp_in, book_in = impact(sym, t0, -1, order)
    cost_in = cost_mult * fee + cost_mult * spread_mult * hs_in + impact_mult * cost_mult * imp_in
    out["half_spread_in"], out["book_in"] = hs_in, book_in
    if forced_at is not None:
        sp, sf, sc = -margin, 0.0, -cost_in
        t_short = forced_at
    else:
        _, fa2 = payments(sym, t0, te, p0)
        sp, sf = 1 - pe / p0, float(fa2.sum())
        hs_out = half_spread(sym, te) * (2 if end_how == "end" else 1)
        imp_out, _ = impact(sym, te, 1, order)
        out_cost = (
            cost_mult * fee + cost_mult * spread_mult * hs_out + impact_mult * cost_mult * imp_out
        )
        sc = -cost_in - out_cost * pe / p0
        t_short = float(te)
    out.update(short_price=sp, short_funding=sf, short_costs=sc, t0=t0, t_close=t_short, p0=p0)

    # the ten
    lp = lf = lc = 0.0
    n_sell = None
    legs = []
    if forced_at is not None:
        forced_m = int(round(forced_at * 60))
        # after a pause the ten go at that hour; else at the close of the next 5-minute bar
        n_sell = None if (kind == "pause" and forced_at == te) else forced_m + 5
    last_hour = int(np.ceil(t_short)) - 1 if forced_at is not None else te - 1
    for s in ten:
        k = COINS[s]
        q0 = float(k.px[f_bar])
        sell_t, sell_p, sm = None, None, SPREAD_TEN
        kk, hk, _ = walk(s, ten, f_bar + 1, min(last_hour, x), x)
        if kk is not None:
            sell_t, sell_p = hk + 1, float(k.px[hk])
            if kk == "end":
                sm = 2 * SPREAD_TEN
            out["note"].append(f"{s} {kk}")
        elif n_sell is not None:
            sell_p, sell_t = next_five(s, n_sell)
            if sell_p is None:
                sell_t, sell_p, sm = t_short, float(k.px[last_hour]), 2 * SPREAD_TEN
        else:
            sell_t, sell_p = te, float(k.px[te - 1])
        h2, a2 = payments(s, t0, sell_t, q0)
        cin = cost_mult * (fee + spread_mult * SPREAD_TEN)
        cout = cost_mult * (fee + spread_mult * sm)
        lp += 0.1 * (sell_p / q0 - 1)
        lf -= 0.1 * float(a2.sum())
        lc -= 0.1 * (cin + cout * sell_p / q0)
        if len(funding(s)[0]) == 0 or (sell_t - t0 > 9 and len(h2) == 0):
            out["note"].append(f"no funding {s}")
        if paths:
            legs.append((q0, sell_t, sell_p, h2, a2, cin, s))
    fh_all, _ = payments(sym, t0, te, p0)
    if len(fh_all) == 0 and te - t0 > 9:
        out["note"].append("no funding short")
    out.update(long_price=lp, long_funding=lf, long_costs=lc)
    out["price"] = sp + lp
    out["funding"] = sf + lf
    out["costs"] = sc + lc
    out["before"] = sp + lp + sf + lf
    out["net"] = out["before"] + out["costs"]
    out["short_alone"] = sp + sf + sc
    if paths:
        # hourly marks while the case is open: unit result at time t
        late = 1 / 12 - 1e-9 if THIRD and forced_at is not None else 0
        times = np.arange(t0 + 1, int(np.ceil(t_short + late)))
        h2, a2 = payments(sym, t0, te, p0)
        cs = np.concatenate([[0.0], np.cumsum(a2)])
        mark = (1 - c.px[times - 1] / p0) + cs[np.searchsorted(h2, times, side="right")] - cost_in
        for q0, sell_t, sell_p, h3, a3, cin, s in legs:
            cl = np.concatenate([[0.0], np.cumsum(a3)])
            px = np.where(times < sell_t, COINS[s].px[times - 1], sell_p)
            mark += (
                0.1 * (px / q0 - 1)
                - 0.1 * cl[np.searchsorted(h3, np.minimum(times, sell_t), side="right")]
                - 0.1 * cin
            )
        out["marks"] = (times, mark)
    return out


# ---------------------------------------------------------------- statistics
def week(d: int) -> str:
    t = ORIGIN + pd.Timedelta(days=int(d))
    return (t - pd.Timedelta(days=t.weekday())).strftime("%Y-%m-%d")


def cluster(values, weeks) -> dict:
    v = np.asarray(values, float)
    n, m = len(v), float(v.mean())
    g = pd.Series(v - m).groupby(np.asarray(weeks)).sum()
    G = len(g)
    se = float(np.sqrt(G / (G - 1) * (g**2).sum()) / n)
    t = m / se
    return {"n": n, "weeks": G, "mean": m, "se": se, "t": t, "p": float(stats.t.sf(t, G - 1))}


def without_best(v, k=3) -> float:
    return float(np.sort(np.asarray(v))[:-k].mean())


# ---------------------------------------------------------------- account
def account(cases: list[dict], stake=2500.0, crash=None, sims=None, places=5, free=False) -> dict:
    order = sorted(cases, key=lambda r: (r["d"], -r["usd"], r["symbol"]))
    taken, open_until, skipped = [], [], 0
    for r in order:
        open_until = [u for u in open_until if u > r["t0"]]
        if len(open_until) < places:
            early = [
                h + 1 for h in crash or [] if free and r["t0"] < h + 1 <= np.ceil(r["t_close"])
            ]
            open_until.append(early[0] if early else r["t_close"])
            taken.append(r)
        else:
            skipped += 1
    booked = np.zeros(NH + 200)
    open_val = np.zeros(NH + 200)
    crashed = []
    for r in taken:
        times, mark = r["marks"]
        t_close, net = r["t_close"], r["net"]
        if crash:
            hit = [h for h in crash if r["t0"] < h + 1 <= np.ceil(t_close)]
            if hit:
                h = hit[0]  # short at the price before the hour h, long at the price after it
                net = sims(r, h)
                t_close = h + 1
                crashed.append(r["symbol"])
        late = 1 / 12 - 1e-9 if THIRD and r["forced"] else 0
        end = int(np.ceil(t_close + late))
        keep = times < end
        open_val[times[keep]] += stake * mark[keep]
        booked[end] += stake * net
    eq = 25000 + np.cumsum(booked) + open_val
    eq = eq[DEV0 * 24 : NH + 1]
    peak = np.maximum.accumulate(np.maximum(eq, 25000))
    dd = (eq - peak) / peak
    by_year, prev = {}, 25000.0
    for y in range(START.year, (END - pd.Timedelta("1D")).year + 1):
        a = (pd.Timestamp(f"{y}-01-01") - ORIGIN).days * 24 - DEV0 * 24
        b = (min(pd.Timestamp(f"{y + 1}-01-01"), END) - ORIGIN).days * 24 - DEV0 * 24
        seg = eq[a : b + 1]
        pk = np.maximum.accumulate(seg)
        by_year[y] = {
            "money": float((seg[-1] - prev) / 25000),
            "largest_loss_in_year": float(((seg - pk) / pk).min()),
            "largest_loss_from_top": float(dd[a : b + 1].min()),
        }
        prev = seg[-1]
    daily = pd.Series(eq[::24]).diff().dropna() / 25000
    return {
        "symbols": [r["symbol"] for r in taken],
        "taken": len(taken),
        "skipped": skipped,
        "end_equity": float(eq[-1]),
        "money_a_year": float(
            (eq[-1] - 25000) / 25000 / ((END - START).days / (365 if READ else 365.25))
        ),
        "largest_loss": float(dd.min()),
        "sharpe_daily": float(daily.mean() / daily.std() * np.sqrt(365)),
        "years": by_year,
        "crash_closed": len(crashed),
    }, eq


def the_cases(names: pd.DataFrame) -> tuple[list[dict], list[tuple]]:
    # the cases
    cases, dropped = [], []
    for r in names.itertuples():
        if r.symbol not in COINS:
            if files("klines", r.symbol, "1h"):
                dropped.append((r.symbol, "not among the listed contracts"))
            continue
        c = COINS[r.symbol]
        if not c.traded.any():
            continue
        first_day = int(np.argmax(c.traded)) // 24
        full = [k for k in range(first_day, min(first_day + 4, ND)) if c.day_full[k]]
        if not full:
            dropped.append((r.symbol, "no full day"))
            continue
        D = full[0]
        d = D + 1
        if d < DEV0 or d * 24 + 169 > NH:
            dropped.append((r.symbol, "outside the period"))
            continue
        if c.day_usd[D] < 10e6:
            dropped.append((r.symbol, "under 10 million"))
            continue
        known = bool(r.spot_first_month) and r.spot_first_month < r.first_month
        cases.append({"symbol": r.symbol, "d": d, "usd": float(c.day_usd[D]), "known": known})
    cases.sort(key=lambda r: (r["d"], r["symbol"]))
    return cases, dropped


def old_days(cases: list[dict], listed: list[str], second: bool) -> None:
    """Comparison 2: old coins on a like day."""
    used: set = set()
    for r in cases:
        s, D, V = r["symbol"], r["d"] - 1, r["usd"]
        c = COINS[s]
        move = c.day_close[D] / c.day_close[D - 1] - 1
        assert c.day_traded[D - 1]
        r["move"] = float(move)
        best = None
        for o in listed:
            k = COINS[o]
            if o == s:
                continue
            for E in range(max(D - 45, 1), min(D + 46, ND)):
                end_t = (E + 1) * 24 + 169
                if end_t > NH or end_t <= DEV0 * 24 or (o, E) in used or (THIRD and E + 1 < DEV0):
                    continue
                if not k.day_full[E] or k.days_cum[E] < 60 or (second and not k.day_traded[E - 1]):
                    continue
                v = k.day_usd[E]
                if not (V / 2 <= v <= V * 2):
                    continue
                m2 = k.day_close[E] / k.day_close[E - 1] - 1
                if not abs(m2 - move) <= 0.05:
                    continue
                dist = abs(np.log2(v / V)) + abs(m2 - move) / 0.05
                key = (dist, E, o)
                if best is None or key < best:
                    best = key
        r["old_before"] = np.nan
        r["old"] = ""
        if best is None:
            continue
        _, E, o = best
        used.add((o, E))
        v = simulate(o, E + 1, the_ten(listed, E + 1, o))
        if v is not None:
            r["old_before"], r["old_net"], r["old"] = (
                v["before"],
                v["net"],
                f"{o} {(ORIGIN + pd.Timedelta(days=E)).date()}",
            )


def load() -> tuple[list[str], pd.DataFrame]:
    u = pd.read_csv(STORE / "plan/universe.csv", keep_default_na=False)
    u = u[(u.market == "um") & (u.excluded == "") & ~u.symbol.str.contains("SETTLED")]
    stop = set(
        yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())["identity"][
            "not_a_coin"
        ]
    )

    def plain(b):
        for p in ("1000000", "1000", "1M"):
            if b.startswith(p) and len(b) > len(p):
                return b[len(p) :]
        return b

    listed = sorted(
        s
        for s, b in zip(u.symbol, u.base, strict=True)
        if plain(b) not in stop and files("klines", s, "1h")
    )
    names = pd.read_csv(
        ROOT / "scripts/research/center/crypto/newperp/names.csv", keep_default_na=False
    )
    return listed, names[names["in"] == "in"]


def read_main() -> None:
    """The read: the items ordered for the checker and no other form of the rule."""
    outdir = Path(sys.argv[1])
    outdir.mkdir(parents=True, exist_ok=True)
    listed, names = load()
    for s in listed:
        COINS[s] = Coin(s)
    print("contracts loaded", len(listed))
    cases, dropped = the_cases(names)
    done = []
    for r in cases:
        ten = the_ten(listed, r["d"], r["symbol"])
        assert len(ten) == 10, (r, ten)
        res = simulate(r["symbol"], r["d"], ten, paths=True)
        if res is None:
            dropped.append((r["symbol"], "no fill"))
            continue
        r.update(res, ten=ten)
        done.append(r)
    cases = done
    print("cases with a fill", len(cases))
    for r in cases:
        s, d = r["symbol"], r["d"]
        r["loan"] = simulate(s, d, r["ten"], margin=0.5, order=2 * ORDER, paths=True)
        d2 = d + 28
        r["later_before"] = np.nan
        if d2 * 24 + 169 <= NH and COINS[s].traded[d2 * 24]:
            v = simulate(s, d2, the_ten(listed, d2, s))
            if v is not None:
                r["later_before"], r["later_how"], r["later_note"] = (
                    v["before"],
                    v["end_how"],
                    "; ".join(v["note"]),
                )
    old_days(cases, listed, second=True)

    T = pd.DataFrame(
        [
            {
                "symbol": r["symbol"],
                "decision": str((ORIGIN + pd.Timedelta(days=r["d"])).date()),
                "known": r["known"],
                "usd_first_day": r["usd"],
                "net": r["net"],
                "before": r["before"],
                "short_price": r["short_price"],
                "long_price": r["long_price"],
                "funding": r["funding"],
                "costs": r["costs"],
                "end_how": r["end_how"],
                "hours": r["t_close"] - r["t0"],
                "half_spread_in_bp": r["half_spread_in"] * 1e4,
                "book_in": r["book_in"],
                "later_before": r["later_before"],
                "old": r["old"],
                "old_before": r["old_before"],
                "net_loan": r["loan"]["net"],
                "ten": " ".join(r["ten"]),
                "note": "; ".join(r["note"]),
            }
            for r in cases
        ]
    )
    acc, eq = account(cases)
    acc_loan, eq_loan = account([{**r, **r["loan"]} for r in cases], stake=5000.0)
    T["taken"] = T.symbol.isin(acc["symbols"])
    T.to_csv(outdir / "check_cases.csv", index=False)
    days = pd.date_range(START, periods=len(eq[::24]), freq="D")
    pd.DataFrame({"equity_at_00": eq[::24], "loan_at_00": eq_loan[::24]}, days).to_csv(
        outdir / "check_equity.csv"
    )

    wk = np.array([week(r["d"]) for r in cases])
    net = T.net.to_numpy()
    year = T.decision.str[:4].to_numpy()
    sums = pd.Series(net).groupby(wk).sum()
    top = sums.idxmax()
    pair = T.later_before.notna().to_numpy()
    pair2 = T.old_before.notna().to_numpy()
    tenth = (pd.Timestamp("2025-10-10") - ORIGIN).days
    shut = np.array([r["d"] <= tenth < r["d"] + 8 for r in cases])
    main_ = cluster(net, wk)
    w3 = without_best(net)
    word = (
        "AGAINST"
        if main_["mean"] <= 0
        else "CONFIRMED"
        if main_["p"] <= 0.05
        else "WORTH WATCHING"
        if main_["p"] <= 0.10 and w3 > 0
        else "NOT SHOWN"
    )
    for k in ("account", "loan"):
        (acc if k == "account" else acc_loan).pop("symbols")
    out = {
        "word": word,
        "main": main_,
        "without_best3": w3,
        "years": {
            y: {
                **cluster(net[year == y], wk[year == y]),
                "forced": int((T.end_how[year == y] == "forced").sum()),
            }
            for y in ("2025", "2026")
        },
        "split": {
            k: float(T[k].mean())
            for k in ("short_price", "long_price", "funding", "costs", "before")
        },
        "ends": T.end_how.value_counts().to_dict(),
        "lead_same_coins": cluster((T.before - T.later_before).to_numpy()[pair], wk[pair]),
        "lead_old_coins": cluster((T.before - T.old_before).to_numpy()[pair2], wk[pair2]),
        "no_old_coin": T.symbol[~pair2].tolist(),
        "no_later": T.symbol[~pair].tolist(),
        "top_week": [top, float(sums.max()), int((wk == top).sum())],
        "without_top_week": cluster(net[wk != top], wk[wk != top]),
        "open_10_oct": int(shut.sum()),
        "without_open_10_oct": cluster(net[~shut], wk[~shut]),
        "account": acc,
        "account_loan": acc_loan,
        "books_stored": int(T.book_in.sum()),
        "half_spread_bp": float(T.half_spread_in_bp.mean()),
        "loan_forced": int(sum(r["loan"]["forced"] for r in cases)),
        "dropped": dropped,
    }
    (outdir / "check_figures.json").write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps({k: v for k, v in out.items() if k != "dropped"}, default=float))
    print(
        "dropped, not for a first bar before 2025:",
        [(s, w) for s, w in dropped if w != "outside the period"],
    )


def main() -> None:
    outdir = Path(sys.argv[1])
    second = "second" in sys.argv[2:]
    outdir.mkdir(parents=True, exist_ok=True)
    u = pd.read_csv(STORE / "plan/universe.csv", keep_default_na=False)
    u = u[(u.market == "um") & (u.excluded == "") & ~u.symbol.str.contains("SETTLED")]
    stop = set(
        yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())["identity"][
            "not_a_coin"
        ]
    )

    def plain(b):
        for p in ("1000000", "1000", "1M"):
            if b.startswith(p) and len(b) > len(p):
                return b[len(p) :]
        return b

    listed = sorted(
        s
        for s, b in zip(u.symbol, u.base, strict=True)
        if plain(b) not in stop and files("klines", s, "1h")
    )
    names = pd.read_csv(
        ROOT / "scripts/research/center/crypto/newperp/names.csv", keep_default_na=False
    )
    names = names[names["in"] == "in"]
    for s in listed:
        COINS[s] = Coin(s)
    print("contracts loaded", len(listed))

    cases, dropped = the_cases(names)
    print("cases", len(cases))

    done = []
    for r in cases:
        ten = the_ten(listed, r["d"], r["symbol"])
        assert len(ten) == 10, (r, ten)
        res = simulate(r["symbol"], r["d"], ten, paths=True)
        if res is None:
            dropped.append((r["symbol"], "no fill"))
            continue
        r.update(res, ten=ten)
        done.append(r)
    cases = done
    print("cases with a fill", len(cases))

    # variants
    for r in cases:
        s, d, ten = r["symbol"], r["d"], r["ten"]
        for key, kw in {
            "m10": {"maint": 0.10},
            "cost2": {"cost_mult": 2.0},
            "stress": {"fee": 10e-4, "spread_mult": 2.0},
            "late": {"shift": 1},
        }.items():
            v = simulate(s, d, ten, **kw, paths=key in ("m10", "stress", "cost2"))
            r[key] = v
        r["loan"] = simulate(s, d, ten, margin=0.5, order=2 * ORDER, paths=True)
        btc = simulate(s, d, ["BTCUSDT"] * 10, paths=False)
        r["btc_net"] = btc["net"] if btc else np.nan

        # comparison 1: the same coin four weeks later
        d2 = d + 28
        r["later_before"] = np.nan
        if d2 * 24 + 169 <= NH and COINS[s].traded[d2 * 24]:
            t2 = the_ten(listed, d2, s)
            v = simulate(s, d2, t2)
            if v is not None:
                r["later_before"], r["later_net"], r["later_how"] = (
                    v["before"],
                    v["net"],
                    v["end_how"],
                )

    old_days(cases, listed, second)

    # table of cases
    rows = []
    for r in cases:
        rows.append(
            {
                "symbol": r["symbol"],
                "decision": str((ORIGIN + pd.Timedelta(days=r["d"])).date()),
                "known": r["known"],
                "usd_first_day": r["usd"],
                "net": r["net"],
                "short_price": r["short_price"],
                "long_price": r["long_price"],
                "short_funding": r["short_funding"],
                "long_funding": r["long_funding"],
                "short_costs": r["short_costs"],
                "long_costs": r["long_costs"],
                "before": r["before"],
                "short_alone": r["short_alone"],
                "end_how": r["end_how"],
                "t_close_h": r["t_close"] - r["t0"],
                "half_spread_in_bp": r["half_spread_in"] * 1e4,
                "book_in": r["book_in"],
                "later_before": r["later_before"],
                "old": r["old"],
                "old_before": r["old_before"],
                "move": r["move"],
                "net_m10": r["m10"]["net"],
                "net_cost2": r["cost2"]["net"],
                "net_stress": r["stress"]["net"],
                "net_late": r["late"]["net"] if r["late"] else np.nan,
                "btc_net": r["btc_net"],
                "ten": " ".join(r["ten"]),
                "note": "; ".join(r["note"]),
            }
        )
    T = pd.DataFrame(rows)
    T.to_csv(outdir / "check_cases.csv", index=False)

    wk = np.array([week(r["d"]) for r in cases])
    net = T.net.to_numpy()
    year = T.decision.str[:4].to_numpy()
    sums = pd.Series(net).groupby(wk).sum()
    top_week = sums.idxmax()
    pair = T.later_before.notna().to_numpy()
    lead1 = (T.before - T.later_before).to_numpy()[pair]
    pair2 = T.old_before.notna().to_numpy()
    lead2 = (T.before - T.old_before).to_numpy()[pair2]
    oct10 = sum(
        1 for r in cases if r["d"] <= (pd.Timestamp("2025-10-10") - ORIGIN).days < r["d"] + 8
    )
    out = {
        "dropped": dropped,
        "main": cluster(net, wk),
        "D1": float(net.mean()),
        "D2": cluster(lead1, wk[pair]),
        "D2_case_side": float(T.before[pair].mean()),
        "D2_later_side": float(T.later_before[pair].mean()),
        "comparison2": cluster(lead2, wk[pair2]),
        "comparison2_missing": T.symbol[~pair2].tolist(),
        "median": float(np.median(net)),
        "share_won": float((net > 0).mean()),
        "without_best3": without_best(net),
        "top_week": [top_week, float(sums.max()), int((wk == top_week).sum())],
        "without_top_week": cluster(net[wk != top_week], wk[wk != top_week]),
        "open_10_oct_2025": oct10,
        "years": {
            y: {
                **cluster(net[year == y], wk[year == y]),
                "median": float(np.median(net[year == y])),
                "won": float((net[year == y] > 0).mean()),
                "forced": int((T.end_how[year == y] == "forced").sum()),
                "D2": float((T.before - T.later_before)[(year == y) & pair].mean()),
                "pairs": int(((year == y) & pair).sum()),
            }
            for y in ["2021", "2022", "2023", "2024"]
        },
        "known": cluster(net[T.known], wk[T.known]) if T.known.sum() > 1 else None,
        "new": cluster(net[~T.known], wk[~T.known]),
        "split": {
            k: float(T[k].mean())
            for k in [
                "short_price",
                "long_price",
                "short_funding",
                "long_funding",
                "short_costs",
                "long_costs",
                "before",
                "short_alone",
            ]
        },
        "short_alone": cluster(T.short_alone, wk),
        "btc_alone": cluster(T.btc_net, wk),
        "forced": T.symbol[T.end_how == "forced"].tolist(),
        "forced_m10": int(sum(r["m10"]["forced"] for r in cases)),
        "ends": T.end_how.value_counts().to_dict(),
        "listed_notes": {r.symbol: r.note for r in T.itertuples() if r.note},
        "books_stored": int(T.book_in.sum()),
        "maint10": cluster(T.net_m10, wk),
        "cost2": cluster(T.net_cost2, wk),
        "stressed": cluster(T.net_stress, wk),
        "late": cluster(T.net_late.dropna(), wk[T.net_late.notna()]),
        "largest": T.nlargest(10, "net")[["symbol", "decision", "net"]].values.tolist(),
        "smallest": T.nsmallest(10, "net")[["symbol", "decision", "net"]].values.tolist(),
    }

    # hours in which the mean listed coin falls 15% or more
    s_sum, s_n = np.zeros(NH), np.zeros(NH)
    for s in listed:
        k = COINS[s]
        both = np.zeros(NH, bool)
        both[1:] = k.traded[1:] & k.traded[:-1]
        ret = np.zeros(NH)
        ret[1:] = k.close[1:] / k.close[:-1] - 1
        s_sum[both] += ret[both]
        s_n[both] += 1
    mean_move = np.where(s_n > 0, s_sum / np.maximum(s_n, 1), 0.0)
    crash = [int(i) for i in np.flatnonzero(mean_move <= -0.15) if i >= DEV0 * 24]
    out["crash_hours"] = [[str(ORIGIN + pd.Timedelta(hours=i)), float(mean_move[i])] for i in crash]
    print("least mean hour", float(mean_move[DEV0 * 24 :].min()))

    def at_crash(r, h):
        """Short closed at the price before hour h, long legs at the price after it (times end of h-1 and h)."""
        sp = 1 - COINS[r["symbol"]].px[h - 1] / r["p0"]
        _, a = payments(r["symbol"], r["t0"], h, r["p0"])
        total = sp + a.sum() + r["short_costs"]
        if second:  # the entry costs of the short and the exit costs of the hour of the crash
            hs0, hs1 = half_spread(r["symbol"], r["t0"]), half_spread(r["symbol"], h)
            im0 = impact(r["symbol"], r["t0"], -1, ORDER)[0]
            im1 = impact(r["symbol"], h, 1, ORDER)[0]
            total = sp + a.sum() - (FEE + hs0 + im0) - (FEE + hs1 + im1) * (1 - sp)
        for s in r["ten"]:
            q0 = COINS[s].px[r["d"] * 24]
            _, b = payments(s, r["t0"], h + 1, q0)
            q = COINS[s].px[h]
            total += 0.1 * (q / q0 - 1) - 0.1 * b.sum() - 0.1 * (FEE + SPREAD_TEN) * (1 + q / q0)
        return float(total)

    def acct(key, **kw):
        cs = [r if key is None else {**r, **r[key], "d": r["d"]} for r in cases]
        return account(cs, **kw)[0]

    out["account_cost2"] = acct("cost2")

    out["account"], eq = account(cases)
    days = pd.date_range("2021-01-01", periods=len(eq[::24]), freq="D")
    pd.Series(eq[::24], days, name="equity_at_00").to_csv(outdir / "check_equity.csv")
    out["account_m10"] = acct("m10")
    out["account_stressed"] = acct("stress")
    out["account_loan"] = acct("loan", stake=5000.0)
    out["account_crash"] = (
        acct(None, crash=crash, sims=at_crash, free=second)
        if crash
        else "no such hour: as the account"
    )
    out["loan_forced"] = int(sum(r["loan"]["forced"] for r in cases))
    (outdir / "check_figures.json").write_text(json.dumps(out, indent=1, default=float))
    print(
        json.dumps(
            {k: v for k, v in out.items() if k not in ("listed_notes", "dropped")}, default=float
        )
    )


if __name__ == "__main__":
    read_main() if READ else main()
