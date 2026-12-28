# ruff: noqa  (exploratory search code)
"""Shared tools of the area `pressure`: date x stock tables, costs, events held days or minutes, statistics, trial log."""
import csv, datetime as dt, json, os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq

from quantdesk import us_panel

SCR = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/pressure")
IS = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday_stocks")
STORE = Path(os.environ["QUANTDESK_STORE"])
HERE = Path(__file__).resolve().parent
START, CUT = pd.Timestamp("2017-02-01"), pd.Timestamp("2021-12-31")
KN = np.log([5, 30, 150, 370])


class W:
    """Wide tables, float32, made on demand from base.parquet. Index: full sessions 2016-01 to 2021-12."""

    def __init__(s):
        k = pd.read_parquet(SCR / "base.parquet", columns=["date", "t", "grp", "ok"])
        s.days = pd.DatetimeIndex(sorted(k.date.unique())); s.names = pd.Index(sorted(k.t[k.grp > 0].unique()))
        assert s.days.max() <= CUT
        s.r, s.c = s.days.get_indexer(k.date), s.names.get_indexer(k.t)
        s.sel = s.c >= 0; s.r, s.c = s.r[s.sel], s.c[s.sel]
        s.cache = {}
        s.grp = s.put(k.grp.to_numpy()[s.sel], 0).astype("int8")
        s.isok = s.put(k.ok.to_numpy()[s.sel].astype(float), 0) > 0

    def put(s, v, fill=np.nan):
        a = np.full((len(s.days), len(s.names)), fill, dtype="float32"); a[s.r, s.c] = v
        return a

    def __getitem__(s, n):
        if n not in s.cache:
            v = pd.read_parquet(SCR / "base.parquet", columns=[n])[n].to_numpy()[s.sel]
            if n == "tr":
                a = np.full((len(s.days), len(s.names)), np.nan); a[s.r, s.c] = v
                s.cache[n] = s.finish(a)
            else:
                s.cache[n] = s.put(v.astype("float32"))
        return s.cache[n]

    def finish(s, a):
        """After a series ends the level stays at what a holder got (`by_reason_v1`, paid price where known)."""
        e = pd.read_parquet(STORE / "ext/us_panel/ends.parquet"); e = e[e["last"] <= CUT].set_index("label")
        t = us_panel.load_config()["delisting"]["tables"]["by_reason_v1"]
        pay = e.paid.where(e.paid.notna(), e.reason.map(t)).astype(float)
        for j, n in enumerate(s.names):
            q = np.flatnonzero(np.isfinite(a[:, j]))
            if not len(q): continue
            i = q[-1]
            if i + 1 < len(a) and n in pay.index and s.days[i] >= e["last"][n] - pd.Timedelta(days=5):
                a[i + 1:, j] = a[i, j] * (1 + pay[n])
        return a


def sh(a, k):
    """Value k rows earlier (k>0) or later (k<0)."""
    r = np.full(a.shape, np.nan, dtype="float64" if a.dtype == "float64" else "float32")
    if k > 0: r[k:] = a[:-k]
    elif k < 0: r[:k] = a[-k:]
    else: r[:] = a
    return r


def roll(a, n, how, lag=0, minp=None):
    x = getattr(pd.DataFrame(a).rolling(n, min_periods=minp or int(n * .7)), how)().to_numpy(dtype="float32")
    return sh(x, lag) if lag else x


def rank_in(x, ok, grp):
    """Percent rank inside day and size group among ok."""
    r = np.full(x.shape, np.nan, dtype="float32")
    for g in (1, 2, 3):
        y = np.where(ok & (grp == g), x, np.nan)
        z = pd.DataFrame(y).rank(axis=1, pct=True).to_numpy(dtype="float32")
        r = np.where(grp == g, z, r)
    return r


class Base:
    def __init__(s):
        w = s.w = W()
        s.grp = w.grp
        s.cum = (w["price"] / w["tr"]).astype("float32")                        # split and dividend factor: shares x cum are comparable over time
        s.sig = roll(w["ret"], 60, "std", 1)                                    # known before day t
        s.sig0 = roll(w["ret"], 60, "std")
        s.dv = roll(w["reg_dv"] + w["a_dv"], 20, "median", 1)
        s.susp = ~(w["susp"] == 0)
        i0 = w.days.searchsorted(START)
        s.ok = (s.grp > 0) & (w["price"] >= 5) & (s.dv >= 5e6) & np.isfinite(s.sig) & (s.sig > 0) & np.isfinite(w["ret"])
        s.ok[:i0] = False
        s.okc = s.ok & ~s.susp                                                  # signal needs today's close
        vr = rank_in(s.sig, s.ok, s.grp)
        s.third = np.nan_to_num(np.ceil(vr * 3), nan=0).astype("int8")
        s.i0 = i0

    def cost(s, minute, shift=0):
        """Half-spread in bp at a minute of day t+shift (fit of `intraday_stocks` on the desk's quotes), at least half a cent."""
        c = json.load(open(IS / "cost.json")); b = np.array(c["b"]); w = s.w
        lt = np.log(np.clip(minute, 5, 370)); we = [np.interp(lt, KN, np.eye(4)[i]) for i in range(4)]
        rv = np.log(np.clip(np.nan_to_num(w["R_0935"], nan=1), .3, 30))
        pr = np.where(np.isfinite(w["rawprev"]), w["rawprev"], w["price"])
        dv = np.where(np.isfinite(w["dv20"]), w["dv20"], s.dv)
        at = w["atr"] / w["prevc"]; at = np.where(np.isfinite(at), at, s.sig * 1.2)
        f = sum(we[i] * b[i] for i in range(4)) + b[4] * (np.log(dv) - np.log(1e8)) + b[5] * (np.log(pr) - np.log(50)) + b[6] * (np.log(at) - np.log(.025)) + b[7] * rv + b[8] * rv * we[0]
        f = np.maximum(np.exp(f) * c["smear"], .005 / pr * 1e4).astype("float32")
        return sh(f, -shift) if shift else f

    def fwd(s, h, entry="F1001", first=1):
        """Return from the fill on day t+first to the close of t+h. entry None: filled at the close of t+first."""
        w = s.w; tr = w["tr"]
        r = sh(tr, -h) / sh(tr, -first)
        if entry: r = r * sh(w["price"], -first) / sh(w[entry], -first)
        r = np.where(np.abs(r - 1) > 5, np.nan, r)
        return ((r - 1) * 1e4).astype("float32")


def nw(x, lag):
    """Mean and t of a day series with Newey-West errors."""
    x = np.asarray(x, float); x = x[np.isfinite(x)]
    if len(x) < 20: return np.nan, np.nan
    e = x - x.mean(); v = (e @ e) / len(e)
    for k in range(1, min(lag, len(e) - 1) + 1):
        v += 2 * (1 - k / (lag + 1)) * (e[k:] @ e[:-k]) / len(e)
    return x.mean(), x.mean() / np.sqrt(v / len(e)) if v > 0 else np.nan


def bench(B, r, ev, pool):
    """Mean of r over other stocks of the same day, size group and volatility third (the events left out)."""
    out = np.full(r.shape, np.nan, dtype="float32")
    good = pool & ~ev & np.isfinite(r)
    for g in (1, 2, 3):
        for k in (1, 2, 3):
            m = (B.grp == g) & (B.third == k)
            q = good & m
            n = q.sum(1)
            mu = np.where(n >= 5, np.where(q, r, 0).sum(1, dtype="float64") / np.maximum(n, 1), np.nan)
            out = np.where(m, mu[:, None], out)
    return out


def study(B, idea, var, ev, r, c, h, pool=None, side=1, plain=None, others=None, dfill=None, note="", log=True, show=True):
    """ev: events (day t x stock); r: return in bp of a buyer; c: round trip cost in bp; h: overlap in days for the errors.
    plain: event mask of the plain version of the idea. others: {name: returns with another fill}. dfill: dollars in the fill bar."""
    w = B.w; pool = B.ok if pool is None else pool
    b = bench(B, r, ev, pool)
    e = ev & np.isfinite(r) & np.isfinite(b) & np.isfinite(c)
    if e.sum() < 100:
        o = dict(n=int(e.sum())); print(idea, var, o)
        if log: write(idea, var, o, note + " too few")
        return o
    x, y, cc = side * r, side * (r - b), c
    def day(z, m=e):
        n = m.sum(1); return np.where(n > 0, np.where(m, z, 0).sum(1, dtype="float64") / np.maximum(n, 1), np.nan)
    yrs = (len(w.days) - B.i0) / 252
    dg, dx = day(x), day(y)
    _, tx = nw(dx, h); _, tn = nw(day(y - cc), h); _, tg = nw(dg, h)
    m = lambda z, q=e: float(z[q].mean()) if q.sum() else np.nan
    yr = w.days.year.to_numpy()
    o = dict(n_year=round(e.sum() / yrs), days=int((e.sum(1) > 0).sum()), gross=round(m(x), 1), t_gross=round(tg, 1), excess=round(m(y), 1), excess_day=round(np.nanmean(dx), 1), t_excess=round(tx, 1), cost=round(m(cc), 1),
             net=round(m(x - cc), 1), net_excess=round(m(y - cc), 1), t_net_excess=round(tn, 1), net_excess2x=round(m(y - 2 * cc), 1), median_excess=round(float(np.median(y[e])), 1))
    o["excess_by_year"] = "/".join(f"{m(y, e & (yr == k)[:, None]):.0f}" for k in range(2017, 2022))
    o["excess_big_mid_small"] = "/".join(str(round(m(y, e & (B.grp == g)), 1)) for g in (1, 2, 3))
    o["net_excess_big_mid_small"] = "/".join(str(round(m(y - cc, e & (B.grp == g)), 1)) for g in (1, 2, 3))
    if plain is not None:
        p = plain & ~ev & np.isfinite(r) & np.isfinite(b)
        o["plain_excess"] = round(m(y, p), 1); o["over_plain_t"] = round(nw(dx - day(y, p), h)[1], 1)
    for k, z in (others or {}).items():
        bz = bench(B, z, ev, pool); q = e & np.isfinite(z) & np.isfinite(bz)
        o["excess_" + k] = round(m(side * (z - bz), q), 1)
    if dfill is not None:
        o["fits_5000"] = round(float((dfill[e] * .1 >= 5000).mean()), 2)
    if log: write(idea, var, o, ("short " if side < 0 else "") + note)
    if show: print(f"{idea} {var} {'SHORT ' if side < 0 else ''}{note}\n    ", "; ".join(f"{k}={v}" for k, v in o.items()), flush=True)
    return o


def write(idea, var, o, note="", period="2017-02..2021-12"):
    p = HERE / "trials.csv"; new = not p.exists()
    with open(p, "a", newline="") as f:
        q = csv.writer(f)
        if new: q.writerow(["idea", "variant", "period", "figure", "note", "date"])
        q.writerow([idea, var, period, "; ".join(f"{k}={v}" for k, v in o.items()) if isinstance(o, dict) else o, note.strip(), dt.datetime.now().strftime("%Y-%m-%d %H:%M")])
