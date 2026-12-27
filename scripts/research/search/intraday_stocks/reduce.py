# ruff: noqa  (exploratory search code)
"""Reduce the minute archive ONCE to one row per stock and day, development period only (2016-01-04 to 2021-12-31).

CUT: END is passed to the reader; no bar from 2022 on is loaded. Prices split-adjusted; `rawprev` is as traded.
Run: python reduce.py <part> <parts>   (parts run as separate single-thread processes; at most two at a time)

Time index m = minutes after 9:30. A bar m is known at m+1. `P_T` last close known at T, `F0_T` open of the first bar at or after T,
`F1_T` the same one minute later (both missing if there is none within 5 minutes), `V_T` volume so far, `R_T` that volume over its mean
on the 14 sessions before, `W_T` average traded price so far, `H_T`, `L_T` range so far.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms

START, END = "2016-01-04", "2021-12-31"
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday_stocks/parts")
GRID = {"0935": 5, "0945": 15, "1000": 30, "1030": 60, "1100": 90, "1200": 150, "1300": 210, "1400": 270, "1500": 330,
        "1530": 360, "1550": 380}
N = 390
NEAR = 5


def dense(b, days):
    di = days.get_indexer(b.index.normalize())
    m = (b.index.hour * 60 + b.index.minute - 570).to_numpy()
    out = {}
    for c in ("open", "high", "low", "close", "volume"):
        a = np.full((len(days), N), 0.0 if c == "volume" else np.nan)
        a[di, m] = b[c].to_numpy()
        out[c] = a
    return out


def ffill(a):
    i = np.where(np.isnan(a), -1, np.arange(a.shape[1]))
    i = np.maximum.accumulate(i, axis=1)
    r = np.take_along_axis(a, np.maximum(i, 0), 1)
    r[i < 0] = np.nan
    return r


def next_idx(a):
    """Index of the first existing bar at or after m (N if none)."""
    i = np.where(np.isnan(a), N, np.arange(a.shape[1]))
    return np.minimum.accumulate(i[:, ::-1], axis=1)[:, ::-1]


def pick(a, k):
    """a[row, k[row]], NaN where k is out of range."""
    ok = (k >= 0) & (k < N)
    r = np.full(len(k), np.nan)
    r[ok] = a[np.nonzero(ok)[0], k[ok].astype(int)]
    return r


def open_from(O, nx, k, near=NEAR):
    """Open and index of the first bar at or after k, if within `near` minutes."""
    k = np.asarray(k)
    kk = np.full(len(k), N)
    ok = (k >= 0) & (k < N)
    kk[ok] = nx[np.nonzero(ok)[0], k[ok].astype(int)]
    kk = np.where(kk - k <= near, kk, N)
    return pick(O, kk), kk


def first(mask):
    k = mask.argmax(1)
    return np.where(mask.any(1), k, N)


def run_trade(O, H, L, last, k_in, px, stop, side, from_next=False, k_max=None):
    """Exit price, exit bar, stopped? of a trade entered in bar k_in at px. The stop works inside the entry bar as well (entered at its
    open), or from the bar after with from_next. A stop fills at the stop, or at the bar's open if that is worse.
    k_max: leave at the open of the first bar at or after k_max (else at the last close)."""
    m = np.arange(N)[None, :]
    live = m >= (k_in + (1 if from_next else 0))[:, None]
    end_k = np.full(len(k_in), N)
    end_px = last.copy()
    if k_max is not None:
        nx = next_idx(O)
        p, k = open_from(O, nx, k_max, near=30)
        good = k < N
        end_px = np.where(good, p, last)
        end_k = np.where(good, k, N)
    live &= m < end_k[:, None]
    hit = live & ((L <= stop[:, None]) if side > 0 else (H >= stop[:, None]))
    ks = first(hit)
    o = pick(O, ks)
    sp = np.minimum(stop, o) if side > 0 else np.maximum(stop, o)
    # inside the entry bar the open is the entry itself, so the stop level is the fill
    sp = np.where(ks == k_in, stop, sp)
    s = ks < N
    out = np.where(s, sp, end_px)
    out = np.where(np.isnan(px), np.nan, out)
    return out, np.where(s, ks, end_k), s


def one(t, cal, rng):
    b = ms.read_bars(t, START, END, source="alpaca")
    if len(b) < 390 * 20:
        return None
    assert b.index.max() < pd.Timestamp("2022-01-01")
    seg = b["segment"].groupby(b.index.normalize()).first()
    sf = b["split_factor"].groupby(b.index.normalize()).first()
    days = pd.DatetimeIndex(sorted(b.index.normalize().unique()))
    D = dense(b, days)
    del b
    O, H, L, C, V = (D[c] for c in ("open", "high", "low", "close", "volume"))
    Cf, nx = ffill(C), next_idx(O)
    last = Cf[:, -1]
    dh, dl, do = np.nanmax(H, 1), np.nanmin(L, 1), pick(O, nx[:, 0])
    s = lambda x: pd.Series(x)
    prevc = s(last).shift(1)
    tr = np.maximum(dh, prevc.fillna(-np.inf)) - np.minimum(dl, prevc.fillna(np.inf))
    atr = s(tr).rolling(14).mean().shift(1).to_numpy()
    vol = V.sum(1)
    tp = (H + L + C) / 3
    pv = np.nan_to_num(tp) * V
    cpv, cv = pv.cumsum(1), V.cumsum(1)
    dv = s(cpv[:, -1])
    r = pd.DataFrame({"date": days, "t": t})
    r["early"] = days.isin(cal.index[cal["early_close"]])
    r["seg"] = (seg.to_numpy() != np.r_[seg.to_numpy()[:1], seg.to_numpy()[:-1]])
    r["prevc"], r["rawprev"] = prevc, prevc * np.r_[np.nan, sf.to_numpy()[:-1]]
    r["atr"], r["rawatr"] = atr, atr * sf.to_numpy()
    r["av14"] = s(vol).rolling(14).mean().shift(1)
    r["dv20"] = dv.rolling(20).median().shift(1)
    r["gapdays"] = pd.Series(days).diff().dt.days
    r["open"], r["high"], r["low"], r["close"], r["volume"] = do, dh, dl, last, vol
    r["prevo"], r["prevh"], r["prevl"] = s(do).shift(1), s(dh).shift(1), s(dl).shift(1)
    r["vr1"] = (s(vol) / s(vol).rolling(20).mean().shift(1)).shift(1)       # yesterday's volume against the 20 days before it
    r["hi60_1"] = s(last).rolling(60).max().shift(2)                        # highest close of the 60 days before yesterday
    r["prevc2"], r["atr_1"] = s(last).shift(2), s(atr).shift(1)
    r["o5"], r["h5"], r["l5"], r["c5"] = pick(O, np.zeros(len(days), int)), np.nanmax(np.c_[H[:, :5], np.full(len(days), -1e9)], 1), np.nanmin(np.c_[L[:, :5], np.full(len(days), 1e9)], 1), Cf[:, 4]
    cH, cL = np.fmax.accumulate(H, 1), np.fmin.accumulate(L, 1)
    for n, k in GRID.items():
        r["P_" + n] = Cf[:, k - 1]
        r["F0_" + n], _ = open_from(O, nx, np.full(len(days), k))
        r["F1_" + n], _ = open_from(O, nx, np.full(len(days), k + 1))
        r["V_" + n] = cv[:, k - 1]
        r["R_" + n] = cv[:, k - 1] / s(cv[:, k - 1]).rolling(14).mean().shift(1)
        r["W_" + n] = np.where(cv[:, k - 1] > 0, cpv[:, k - 1] / np.maximum(cv[:, k - 1], 1), np.nan)
        r["H_" + n], r["L_" + n] = cH[:, k - 1], cL[:, k - 1]
    n1 = s(r["F1_0935"]).shift(-1).to_numpy()
    r["next_0936"], r["next_seg"] = n1, s(r["seg"]).shift(-1).fillna(True).astype(bool)

    # ---------------- IS01 opening range
    side = np.sign(r.c5 - r.o5).fillna(0).to_numpy()
    mm = np.arange(N)[None, :]
    win = (mm >= 5) & (mm <= 375)
    trig = np.where(side > 0, first(win & (H > r.h5.to_numpy()[:, None])), np.where(side < 0, first(win & (L < r.l5.to_numpy()[:, None])), N))
    r["orb_side"], r["orb_k"] = side, trig
    lev = np.where(side > 0, r.h5, r.l5)
    ot = pick(O, trig)
    rest = np.where(side > 0, np.maximum(lev, ot), np.minimum(lev, ot))
    n_1, k1 = open_from(O, nx, trig + 1)
    n_2, k2 = open_from(O, nx, trig + 2)
    # placebo: the break times of this stock on other days, same direction, same stop
    has = trig < N
    perm = trig.copy()
    perm[has] = rng.permutation(trig[has])
    pl, kp = open_from(O, nx, perm + 1)
    for name, px, k, mult, nxt in (("A", rest, trig, .10, True), ("Aw", rest, trig, .10, False), ("B", n_1, k1, .10, False), ("B2", n_2, k2, .10, False),
                                   ("C", n_1, k1, .50, False), ("PB", pl, kp, .10, False), ("PC", pl, kp, .50, False)):
        px = np.where(has, px, np.nan)
        res = np.full(len(px), np.nan); kx = np.full(len(px), N); st = np.zeros(len(px), bool)
        for sd in (1, -1):
            q = side == sd
            if q.any():
                e, x, z = run_trade(O[q], H[q], L[q], last[q], k[q], px[q], px[q] - sd * mult * atr[q], sd, from_next=nxt)
                res[q], kx[q], st[q] = e, x, z
        r["orb_in_" + name], r["orb_out_" + name], r["orb_kx_" + name], r["orb_st_" + name] = px, res, kx, st
    # Aw: the stop is checked in the entry bar too, whatever came first (worst case)

    # ---------------- IS12 sudden moves within five minutes, 10:00 to 15:00
    ch = np.full_like(Cf, np.nan)
    ch[:, 5:] = Cf[:, 5:] - Cf[:, :-5]
    ok = (mm >= 30) & (mm < 330) & ~np.isnan(C)
    for nme, mult in (("5", .5), ("10", 1.0)):
        for sd, lab in ((1, "dn"), (-1, "up")):
            k = first(ok & (-sd * ch >= mult * atr[:, None]))
            i, ki = open_from(O, nx, k + 1)
            j, _ = open_from(O, nx, k + 2)
            x30, _ = open_from(O, nx, np.where(ki < N, ki + 30, N), near=30)
            q = f"dr{nme}{lab}_"
            r[q + "k"], r[q + "sig"], r[q + "in"], r[q + "in2"], r[q + "x30"] = k, pick(Cf, k), i, j, x30
            u = np.where(k < N, (k + 2 + rng.random(len(k)) * np.maximum(385 - k - 2, 1)).astype(int), N)
            pli, plk = open_from(O, nx, u)
            r[q + "pl"], r[q + "plx30"] = pli, open_from(O, nx, np.where(plk < N, plk + 30, N), near=30)[0]

    # ---------------- IS03 first pullback after an opening drive (5-minute bars from 10:00)
    R5 = lambda a, f: f(a.reshape(len(a), 78, 5), axis=2)
    with np.errstate(all="ignore"):
        h5b, l5b = R5(np.where(np.isnan(H), -np.inf, H), np.max), R5(np.where(np.isnan(L), np.inf, L), np.min)
    c5b = Cf[:, 4::5]
    drive = Cf[:, 29] - do
    r["drive"] = drive
    for sd, lab in ((1, "up"), (-1, "dn")):
        q = f"pb{lab}_"
        go = np.nonzero((sd * drive >= .5 * atr) & ~np.isnan(atr))[0]
        kin = np.full(len(days), N); st = np.full(len(days), np.nan)
        for i in go:
            hh = (h5b[i] if sd > 0 else -l5b[i]); ll = (l5b[i] if sd > 0 else -h5b[i]); cc = sd * c5b[i]
            dr, mid = sd * drive[i], sd * do[i] + .5 * sd * drive[i]
            top, low, touched = hh[:6].max(), np.inf, False
            for j in range(6, 54):                                   # bars 10:00 to 13:55
                if cc[j] < mid:
                    break
                if not touched:
                    top = max(top, hh[j])
                if ll[j] <= top - .25 * dr:
                    touched = True
                if touched:
                    low = min(low, ll[j])
                    if cc[j] > hh[j - 1] and np.isfinite(hh[j - 1]):
                        kin[i] = (j + 1) * 5; st[i] = sd * low; break
        px, k = open_from(O, nx, kin)
        p2, _ = open_from(O, nx, np.where(kin < N, kin + 1, N))
        bad = ~(sd * (px - st) > 0)
        px = np.where(bad, np.nan, px)
        e, kx, z = run_trade(O, H, L, last, k, px, st, sd)
        e60, _, _ = run_trade(O, H, L, last, k, px, st, sd, k_max=np.where(k < N, k + 60, N))
        r[q + "k"], r[q + "in"], r[q + "in2"], r[q + "out"], r[q + "out60"], r[q + "st"] = kin, px, p2, e, e60, z
        u = np.where(kin < N, (30 + rng.random(len(kin)) * 240).astype(int), N)      # random entry 10:00 to 14:00, same stop distance
        pp, kp = open_from(O, nx, u)
        pp = np.where(np.isnan(px), np.nan, pp)
        r[q + "pl"] = pp
        r[q + "plout"], _, _ = run_trade(O, H, L, last, kp, pp, pp - (px - st), sd)

    # ---------------- IS08 C: first minute close over yesterday's high
    k = first((mm < 330) & (C > r.prevh.to_numpy()[:, None]))
    r["ph_k"] = k
    r["ph_in"], _ = open_from(O, nx, k + 1)
    r["ph_in2"], _ = open_from(O, nx, k + 2)
    u, _ = open_from(O, nx, np.where(k < N, (6 + rng.random(len(k)) * 320).astype(int), N))
    r["ph_pl"] = u
    r = r[~r.early & (r.date >= "2016-02-01")]
    f = r.select_dtypes("float64").columns
    r[f] = r[f].astype("float32")
    for c in r.select_dtypes("int64").columns:
        r[c] = r[c].astype("int16")
    return r


if __name__ == "__main__":
    part, parts = int(sys.argv[1]), int(sys.argv[2])
    OUT.mkdir(parents=True, exist_ok=True)
    cal = ms.sessions(START, END, source="alpaca")
    cov = ms.coverage(source="alpaca")
    names = sorted(cov.index[(cov["group"] != "etf") & (cov["first"] < "2021-12-01")]) + ["SPY"]
    names = names[part::parts]
    if len(sys.argv) > 3:
        names = names[:int(sys.argv[3])]
    buf, j = [], 0
    np.seterr(all="ignore")
    import time, warnings
    warnings.filterwarnings("ignore")
    t0 = time.time()
    for i, t in enumerate(names):
        try:
            x = one(t, cal, np.random.default_rng([7, part, i]))
        except KeyError as e:
            print(t, "no bars"); continue
        if x is not None:
            buf.append(x)
        if len(buf) >= 100 or i == len(names) - 1:
            pd.concat(buf, ignore_index=True).to_parquet(OUT / f"p{part}_{j:03d}.parquet"); buf = []; j += 1
            print(i + 1, len(names), round(time.time() - t0), flush=True)
