"""Second person's proof of the coin ranking depot, November 2026: steps 1 to 12 by the plan's text,
own code. Reads only: depot day files, the read's stored forecasts, raw monthly funding files.
Nothing after 30 November 2026 (day files up to that date only).

Choices where the plan is silent: log returns for volatility; beta of the last ended day, at least
120 four-hour returns, clipped then shrunk; market = coins with a forecast that day; two perpetuals
of a coin: alphabetical first; a coin is "ended" if it never trades again in the data to
1 December."""

import pickle
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store")
D = STORE / "nl_results/center/coin_rank_depot/tables"
READ = STORE / "nl_results/center/ml_coin_week_rank_v2"
RAW = STORE / "ext/crypto_archive/raw/data/futures/um/monthly/fundingRate"
OUT = Path(sys.argv[1])
OUT.mkdir(parents=True, exist_ok=True)
H = pd.Timedelta("1h")
FIRST_DEC = pd.Timestamp(sys.argv[2])
SPOT_F = (
    "open",
    "high",
    "low",
    "close",
    "quote",
    "buy",
    "trades",
    "hs",
    "first5_buy",
    "first5_quote",
)
UM_F = (
    "open",
    "high",
    "low",
    "close",
    "quote",
    "buy",
    "trades",
    "hs",
    "funding",
    "oi",
    "ls_all",
    "ls_top",
)
LOAD_FROM, LAST_DAY = pd.Timestamp("2026-06-20"), pd.Timestamp("2026-11-30")

days = pd.date_range(LOAD_FROM, LAST_DAY)
T = pd.date_range(days[0] + H, days[-1] + 24 * H, freq="h")
parts = []
for d in days:
    with np.load(D / f"{d:%Y-%m-%d}.npz") as f:
        p = {}
        for m in ("spot", "um"):
            x = np.ascontiguousarray(np.moveaxis(f[f"{m}_x"], 0, -1)).view(np.float32)[..., 0]
            p[m] = ([str(s) for s in f[f"{m}_names"]], x)
        parts.append(p)


def table(m, fields, want):
    names = sorted({n for p in parts for n in p[m][0]})
    at = {n: i for i, n in enumerate(names)}
    out = {k: np.full((len(T), len(names)), np.nan, np.float32) for k in want}
    for i, p in enumerate(parts):
        nm, x = p[m]
        cols = [at[n] for n in nm]
        for k in want:
            out[k][24 * i : 24 * i + 24, cols] = x[fields.index(k)].T
    return names, at, out


snames, sat, S = table("spot", SPOT_F, ("close", "trades"))
unames, uat, U = table("um", UM_F, ("open", "high", "low", "close", "trades", "hs"))


def asset(n):
    return n.split("/")[1]


fc = np.load(READ / "read/forecasts.npz")
ftimes = pd.DatetimeIndex(fc["times"])
fnames = [str(n) for n in fc["names"]]
fm, fi = fc["m"], fc["i"]
M = {k: fc[k] for k in ("M0", "M1", "M2")}
ok3 = np.isfinite(M["M0"]) & np.isfinite(M["M1"]) & np.isfinite(M["M2"])
noise = np.random.default_rng([20261225, 77, 0]).random((len(ftimes), len(fnames)))

# volatility and beta from spot
level = pd.DataFrame(S["close"]).where(pd.DataFrame(S["trades"]) > 0).ffill()
ret1 = np.log(level).diff()
vol = ret1.rolling(720, min_periods=240).std()
# 4-hour returns at ends 04..24; rows of T whose hour is a multiple of 4
four = np.flatnonzero(T.hour % 4 == 0)
r4 = level.iloc[four].pct_change(fill_method=None).to_numpy()
t4 = T[four]
rows_of = {}
for k in range(len(fm)):
    if ok3[k]:
        rows_of.setdefault(int(fm[k]), []).append(k)
day4 = (t4 - 4 * H).normalize()
market = np.full(len(t4), np.nan)
elig_day = {}
for d in pd.unique(day4):
    w = np.flatnonzero(ftimes == pd.Timestamp(d) + 4 * H)
    if len(w):
        elig_day[pd.Timestamp(d)] = [
            sat[fnames[fi[k]]] for k in rows_of[int(w[0])] if fnames[fi[k]] in sat
        ]
for j, d in enumerate(day4):
    cols = elig_day.get(pd.Timestamp(d))
    if cols:
        v = r4[j, cols]
        v = v[np.isfinite(v)]
        if len(v):
            market[j] = v.mean()
beta_cache = {}


def beta_at(last_end):  # beta after the day ending at last_end (00:00)
    if last_end not in beta_cache:
        j = int(np.flatnonzero(t4 == last_end)[0])
        y = r4[j - 359 : j + 1]
        x = market[j - 359 : j + 1][:, None]
        ok = np.isfinite(y) & np.isfinite(x)
        n = ok.sum(0)
        yy = np.where(ok, y, 0)
        xx = np.where(ok, np.nan_to_num(x), 0)
        with np.errstate(all="ignore"):
            b = ((xx * yy).sum(0) - xx.sum(0) * yy.sum(0) / n) / (
                (xx * xx).sum(0) - xx.sum(0) ** 2 / n
            )
        b = np.where((n >= 120) & np.isfinite(b), b, 1.0)
        b = np.clip(b, 0, 3)
        b = b + 0.25 * (1 - b)
        beta_cache[last_end] = b.astype(np.float32)
    return beta_cache[last_end]


def ranks(x):  # -1..1, ties share the mean
    x = np.asarray(x)
    ok = np.isfinite(x)
    out = np.full(len(x), np.nan)
    r = pd.Series(x[ok]).rank(method="average").to_numpy() - 1
    out[ok] = 2 * r / max(ok.sum() - 1, 1) - 1
    return out.astype(np.float32)


um_of = {}
for n in unames:
    um_of.setdefault(asset(n), []).append(uat[n])
traded_u = np.nan_to_num(U["trades"]) > 0
cum = np.vstack([np.zeros(traded_u.shape[1]), np.cumsum(traded_u, 0)])


def decide(t):
    w = np.flatnonzero(ftimes == t)
    if not len(w):
        return {}, [], []
    m = int(w[0])
    ks = rows_of[m]
    names = [fnames[fi[k]] for k in ks]
    row = int(T.get_loc(t))
    cols = np.array([sat[n] for n in names])
    mix = np.mean([ranks(M[z][ks]) for z in ("M0", "M1", "M2")], axis=0).astype(np.float32)
    y = ranks(mix).astype(float) + 1e-5 * (noise[m, fi[ks]] - 0.5)
    y = ranks_f(y)
    v = ranks(VOL[row, cols])
    last_end = t.normalize()
    b = ranks(beta_at(last_end)[cols])
    A = np.column_stack(
        [np.ones(len(ks)), np.nan_to_num(v), np.nan_to_num(v * v), np.nan_to_num(b)]
    )
    coef = np.linalg.solve(A.T @ A + 1e-8 * np.eye(4), A.T @ y)
    score = (y - A @ coef).astype(np.float32)
    pick = []
    for n in names:
        p = -1
        for j in um_of.get(asset(n), []):
            if cum[row + 1, j] - cum[row - 23, j] > 0:
                p = j
                break
        pick.append(p)
    s4 = [i for i in range(len(ks)) if pick[i] >= 0 and np.isfinite(U["hs"][row, pick[i]])]
    order = sorted(s4, key=lambda i: score[i])
    cnt = len(order)
    long, short = [], []
    if cnt >= 20:
        for r, i in enumerate(order):
            q = r * 5 // cnt
            if q == 4:
                long.append(pick[i])
            if q == 0:
                short.append(pick[i])
    side = {names[i]: (unames[pick[i]] if i in set(s4) else "") for i in range(len(ks))}
    sd = {}
    lo, sh = set(long), set(short)
    for i, n in enumerate(names):
        sd[n] = (
            side[n],
            None if i not in set(s4) else (1 if pick[i] in lo else -1 if pick[i] in sh else 0),
            float(score[i]),
        )
    return sd, long, short


def ranks_f(y):  # the ordered rank is used as it is (no second ranking)
    return y


VOL = vol.to_numpy(np.float32)


# ------------------------------------------------------------------ prices of perpetuals, funding
close_u = pd.DataFrame(U["close"]).where(pd.DataFrame(traded_u))
MARK = close_u.ffill().to_numpy(float)
ON = traded_u
OPEN, HIGH, LOW, HS = (U[k].astype(float) for k in ("open", "high", "low", "hs"))
FUND = np.zeros(MARK.shape)
for i, n in enumerate(unames):
    sym = n.split("/")[0]
    for mon in ("2026-09", "2026-10", "2026-11"):
        f = RAW / sym / f"{sym}-fundingRate-{mon}.zip"
        if not f.exists():
            continue
        with zipfile.ZipFile(f) as z:
            raw = pd.read_csv(z.open(z.namelist()[0]))
        ts = pd.to_datetime(raw["calc_time"], unit="ms").dt.round("h")
        k = T.get_indexer(ts)
        FUND[k[k >= 0], i] = raw["last_funding_rate"].to_numpy()[k >= 0]
END = np.full(len(unames), 10**9)
for i in range(len(unames)):
    w = np.flatnonzero(ON[:, i])
    if len(w) and w[-1] < len(T) - 1:
        END[i] = w[-1] + 1


# ------------------------------------------------------------------ the money, plan steps 6 to 12
class Book:
    def __init__(s):
        s.free = 1.0
        s.pos = {}  # coin -> [units, mean entry, booked funding]
        s.parts = []  # dicts coin->units, exit row
        s.wait = []  # (fill row, exit row, {coin: money})
        s.lost = []

    def worth(s, j, p):
        u, e, f = s.pos[j]
        return abs(u) * e + u * (p - e) + f

    def equity(s, mark):
        return s.free + sum(s.worth(j, mark[j]) for j in s.pos)


def used_up(pos, lo, hi):
    u, e, f = pos
    if u < 0:
        return hi >= e * (2 + f / (abs(u) * e)) / 1.05 - 1e-12 * 0
    return lo <= -f / (abs(u) * 0.95)


def lose(b, j, k):
    b.lost.append((T[k], unames[j], "long" if b.pos[j][0] > 0 else "short"))
    del b.pos[j]
    for p in b.parts:
        p["u"].pop(j, None)
    for w in b.wait:
        w[2].pop(j, None)


def change(pos, free, target, price, rate):
    """books target units of one coin at price; returns (new pos or None, change of free money)"""
    u, e, f = pos or (0.0, 0.0, 0.0)
    du = target - u
    cost = abs(du) * price * rate
    delta = -cost
    if u != 0 and (target == 0 or u * target < 0):
        delta += abs(u) * e + u * (price - e) + f
        u, e, f = 0.0, 0.0, 0.0
    if abs(target) > abs(u):
        add = abs(target) - abs(u)
        delta -= add * price
        e = (abs(u) * e + add * price) / abs(target)
        u = target
    elif abs(target) < abs(u):
        frac = (abs(u) - abs(target)) / abs(u)
        delta += frac * (abs(u) * e + u * (price - e) + f)
        f *= 1 - frac
        u = target
    return ((u, e, f) if target != 0 else None), delta, cost


def run(orders, start, stop):
    """orders: row -> (long list, short list). Returns equity at the end of each row."""
    b = Book()
    eq = np.ones(stop)
    scaled = []
    short_cash = []
    for k in range(start, stop):

        def rate(j, k=k):
            return 5e-4 + (HS[k - 1, j] if np.isfinite(HS[k - 1, j]) else 20e-4)

        for j in list(b.pos):  # ended coins
            if END[j] <= k:
                u, e, f = b.pos[j]
                p = MARK[k - 1, j]
                last = int(np.flatnonzero(ON[:k, j])[-1])
                hs = HS[last, j] if np.isfinite(HS[last, j]) else 20e-4
                b.free += b.worth(j, p) - abs(u) * p * 3 * (5e-4 + hs)
                del b.pos[j]
                for pt in b.parts:
                    pt["u"].pop(j, None)
        for j in list(b.pos):  # the open
            if ON[k, j] and used_up(b.pos[j], OPEN[k, j], OPEN[k, j]):
                lose(b, j, k)
        due = [p for p in b.parts if p["x"] <= k]
        come = [w for w in b.wait if w[0] == k]
        if due or come:
            for p in due:
                for j in list(p["u"]):
                    if ON[k, j]:
                        del p["u"][j]
            b.parts = [p for p in b.parts if p["u"]]
            new = []
            for w in come:
                units = {}
                for j, money in w[2].items():
                    if ON[k, j]:
                        units[j] = units.get(j, 0) + money / OPEN[k, j]
                new.append({"u": units, "x": w[1]})

            def targets(share, new=new):
                t = {}
                for p in b.parts:
                    for j, u in p["u"].items():
                        t[j] = t.get(j, 0) + u
                for p in new:
                    for j, u in p["u"].items():
                        t[j] = t.get(j, 0) + u * share
                for j in b.pos:
                    t.setdefault(j, 0.0)
                return t

            def book(share, k=k, rate=rate, targets=targets):
                free, res = b.free, {}
                for j, target in targets(share).items():
                    if not ON[k, j]:
                        continue
                    if abs(target) < 1e-12 / max(OPEN[k, j], 1e-12):
                        target = 0.0
                    pos, d, c = change(b.pos.get(j), free, target, OPEN[k, j], rate(j))
                    free += d
                    res[j] = pos
                return free, res

            share = 1.0
            if come and book(1.0)[0] < -1e-12:
                lo, hi = 0.0, 1.0
                for _ in range(40):
                    mid = (lo + hi) / 2
                    if book(mid)[0] >= 0:
                        lo = mid
                    else:
                        hi = mid
                share = lo
                scaled.append((T[k], share))
            b.free, res = book(share)
            for j, pos in res.items():
                if pos is None:
                    b.pos.pop(j, None)
                else:
                    b.pos[j] = pos
            for p in new:
                p["u"] = {j: u * share for j, u in p["u"].items()}
                if p["u"] and share > 0:
                    b.parts.append(p)
            b.wait = [w for w in b.wait if w[0] != k]
            if b.free < -1e-12:
                short_cash.append((T[k], b.free))
        for j in list(b.pos):  # the bar
            if ON[k, j] and used_up(b.pos[j], LOW[k, j], HIGH[k, j]):
                lose(b, j, k)
        for j in list(b.pos):  # funding
            if FUND[k, j]:
                u, e, f = b.pos[j]
                real = max(-u * MARK[k, j] * FUND[k, j], -b.worth(j, MARK[k, j]))
                b.pos[j] = (u, e, f + real)
        eq[k] = b.equity(MARK[k])
        if k in orders:
            long, short = orders[k]
            if long and short:
                money = {}
                for j in long:
                    money[j] = money.get(j, 0) + eq[k] / 84 / len(long)
                for j in short:
                    money[j] = money.get(j, 0) - eq[k] / 84 / len(short)
                b.wait.append((k + 2, k + 2 + 168, money))
    return eq, b, scaled, short_cash


if __name__ == "__main__":
    decs = pd.date_range(FIRST_DEC, "2026-11-30 20:00", freq="4h")
    made, orders = {}, {}
    for t in decs:
        sd, long, short = decide(t)
        made[t] = sd
        if sd:
            orders[int(T.get_loc(t))] = (long, short)
    start = int(T.get_loc(FIRST_DEC))
    eq, b, scaled, sc = run(orders, start, len(T))
    ends = [int(T.get_loc(d)) for d in pd.date_range("2026-11-01", "2026-12-01", freq="D")]
    ret = pd.Series(
        eq[ends[1:]] / eq[ends[:-1]] - 1, index=pd.date_range("2026-11-01", "2026-11-30")
    )
    d = pd.read_parquet(READ / "daily_check_and_read.parquet")
    d = d[(d["part"] == "read") & (d["form"] == "stakes")].set_index("date")["net"]
    r = d.reindex(ret.index)
    print(
        "days",
        len(ret),
        "corr",
        np.corrcoef(ret, r)[0, 1],
        "max abs diff",
        np.abs(ret - r).max(),
        "mean abs",
        np.abs(ret - r).mean(),
    )
    worst = (ret - r).abs().sort_values(ascending=False).head(5)
    print(pd.DataFrame({"mine": ret[worst.index], "read": r[worst.index]}).to_string())
    print("lost in Nov:", [(str(a), n, s) for a, n, s in b.lost if a >= pd.Timestamp("2026-11-01")])
    print("scaled parts:", len(scaled), "free<0:", len(sc))
    net = {unames[j]: b.pos[j][0] * MARK[-1, j] / eq[-1] for j in b.pos}
    print(
        "positions at end:",
        len(net),
        "long",
        sum(v > 0 for v in net.values()),
        "short",
        sum(v < 0 for v in net.values()),
    )
    pickle.dump(
        {"made": made, "ret": ret, "read": r, "net": net, "eq": pd.Series(eq, T)},
        open(OUT / f"mine_{FIRST_DEC:%m%d}.pkl", "wb"),
    )
    ret.to_frame("mine").assign(read=r).to_csv(OUT / f"daily_{FIRST_DEC:%m%d}.csv")
