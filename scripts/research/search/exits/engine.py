# ruff: noqa: E501
"""Books with exit rules. Decisions at the close of t use closes to t-1 only (lag 1). Rules and books: plan.yaml."""

import csv
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "portfolio"))
import lib as pf  # noqa: E402, F401  (series of the portfolio area, cut at 2021)

PLAN = yaml.safe_load((HERE / "plan.yaml").read_text())
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/exits")
CUT = pd.Timestamp(PLAN["cut"])


class Panel:
    def __init__(self, tag=None, close=None):
        if tag:
            z = np.load(OUT / f"{tag}.npz")
            self.days, self.names = pd.DatetimeIndex(z["days"]), z["names"]
            raw, self.open, self.high, self.low = (z[k] for k in ("close", "open", "high", "low"))
            self.member, pay = z["member"], z["pay"]
            if z["suspect"].any():  # five whole-market days are wrongly flagged: the flag is ignored where over 20% carry it
                s = z["suspect"] & (z["suspect"].sum(1) < 0.2 * np.isfinite(raw).sum(1))[:, None]
                raw = np.where(s, np.nan, raw)
        else:  # industries: closes only
            self.days, self.names, raw = close.index, close.columns, close.to_numpy()
            self.open = self.high = self.low = np.full(raw.shape, np.nan)
            self.member, pay = np.isfinite(raw), np.zeros(raw.shape[1])
        assert self.days[-1] <= CUT
        self.setup(raw, pay)

    def setup(self, raw, pay):
        self.raw = raw
        c = pd.DataFrame(raw)
        self.c = c.ffill().to_numpy()
        self.has = np.isfinite(raw)
        r = c.ffill().pct_change(fill_method=None).to_numpy()
        self.r = np.nan_to_num(r)
        self.last = np.array([np.flatnonzero(h)[-1] if h.any() else -1 for h in self.has.T])
        for j, i in enumerate(self.last):  # what a holder got after the last price
            if 0 <= i < len(raw) - 1:
                self.r[i + 1, j] = pay[j]
        prev = np.vstack([self.c[:1], self.c[:-1]])
        with np.errstate(all="ignore"):
            hi, lo = np.fmax(self.high, prev), np.fmin(self.low, prev)
            tr = np.where(np.isfinite(self.high) & np.isfinite(self.low), hi - lo, np.abs(self.c - prev) * ATR_OF_MOVE)
        self.atr = pd.DataFrame(tr).rolling(22, min_periods=15).mean().to_numpy()
        self.vol = c.pct_change(fill_method=None).rolling(63, min_periods=40).std().to_numpy()
        self.ma = {k: pd.DataFrame(self.c).rolling(k, min_periods=k).mean().to_numpy() for k in (50, 100)}
        top = c.ffill().rolling(126, min_periods=100).max().to_numpy()
        at = np.where(self.c >= top, np.arange(len(c))[:, None], -1)
        self.high_at = np.maximum.accumulate(at, axis=0)  # day of the latest 126-session closing high
        p = self.days.to_period("M")
        self.month_end = np.append(p[1:] != p[:-1], True)
        self.nth = pd.Series(1, self.days).groupby(p).cumsum().to_numpy()

    def score(self, look, skip):
        s = np.full(self.c.shape, np.nan)
        s[look:] = self.raw[look - skip : len(self.raw) - skip] / self.raw[: len(self.raw) - look] - 1
        return s


ATR_OF_MOVE = 1.65  # true range per absolute close-to-close move; replaced by the ratio measured on the stocks (run.py)


def rank(p, s, i):
    """Members with a score and a price on day i, best first."""
    ok = np.flatnonzero(p.member[i] & np.isfinite(s[i]) & p.has[i])
    return ok[np.argsort(-s[i, ok], kind="stable")]


def weights(p, book, i, chosen):
    if book["weights"] == "inv_vol":
        v = 1 / p.vol[i, chosen]
        v = np.where(np.isfinite(v), v, np.nanmean(v))
        return v / v.sum() * len(chosen) / book["n"]
    return np.full(len(chosen), 1 / book["n"])


def simulate(p, book, s, rf, start, rule=None, fill="next_close", bps=5, weekly=False):
    """Daily frame (net, gross, held = share invested during the day, turn) and the list of exits."""
    rule = rule or {"kind": "none"}
    k, n = rule["kind"], book["n"]
    i0 = int(p.days.searchsorted(pd.Timestamp(start)))
    first = np.flatnonzero(p.month_end[:i0])[-1]
    w = np.zeros(p.c.shape[1])
    entry, peak, ref = np.full((3, len(w)), np.nan)
    waiting = {}  # d3: name -> weight it left with
    rows, exits, buys = [], [], []
    for t in range(first, len(p.days)):
        held = np.flatnonzero(w)
        share, turn = w.sum(), 0.0
        r = p.r[t].copy()
        out_now = []
        if k == "fixed" and fill != "next_close" and len(held):  # a price within day t
            for j in held:
                stop = ref[j] * (1 - rule["level"])
                if np.isfinite(p.low[t, j]) and p.low[t, j] <= stop:
                    o = p.open[t, j] if np.isfinite(p.open[t, j]) else stop
                    x = stop if fill == "stop_price" else min(stop, o)
                    r[j] = x / p.c[t - 1, j] - 1
                    out_now.append((j, x))
        g = float(w[held] @ r[held]) + (1 - share) * rf[t]
        w[held] *= (1 + r[held]) / (1 + g)
        for j, x in out_now:
            turn += w[j]
            exits.append((t, j, x))
            w[j] = 0.0
        for j in held:  # series that ended yesterday: the money is cash now
            if t > p.last[j]:
                w[j] = 0.0
        i = t - 1  # what is known
        new = w.copy()
        gone, bought = [], []
        if p.month_end[t] or (weekly and p.nth[t] in (5, 10, 15)):
            order = rank(p, s, i)
            order = order[p.last[order] >= t]
            if k == "time":  # stale holdings lose their place to the next name
                stale = [j for j in np.flatnonzero(w) if i - p.high_at[i, j] >= rule["sessions"]]
                order = order[~np.isin(order, stale)]
            chosen = order[:n]
            tgt = np.zeros(len(w))
            tgt[chosen] = weights(p, book, i, chosen) if len(chosen) else 0
            waiting = {}
            if k == "mean":
                under = [j for j in chosen if p.c[i, j] < p.ma[rule["window"]][i, j]]
                if rule["reentry"] == "daily":
                    waiting = {j: tgt[j] for j in under}
                gone = [j for j in under if w[j] > 0]
                tgt[under] = 0
            bought = [j for j in np.flatnonzero(tgt) if w[j] == 0]
            if k == "time":
                gone = [j for j in stale if j in rank(p, s, i)[:n]]
            new = tgt
            if rule.get("ref") == "month":
                ref[np.flatnonzero(tgt)] = p.c[t, np.flatnonzero(tgt)]
        elif k in ("fixed", "chandelier", "mean"):
            h = [j for j in np.flatnonzero(w)]
            if k == "fixed" and fill == "next_close":
                gone = [j for j in h if p.c[i, j] <= ref[j] * (1 - rule["level"])]
            elif k == "chandelier":
                gone = [j for j in h if p.c[i, j] < peak[j] - rule["atr"] * p.atr[i, j]]
            elif k == "mean":
                m = p.ma[rule["window"]][i]
                gone = [j for j in h if p.c[i, j] < m[j]]
                if rule["reentry"] == "daily":
                    for j in [j for j in waiting if p.c[i, j] >= m[j] and p.has[t, j] and p.last[j] > t]:
                        new[j] = min(waiting.pop(j), max(0.0, 1 - new.sum()))
                        bought.append(j)
                    waiting |= {j: w[j] for j in gone}
            free = new[gone].sum()
            new[gone] = 0
            stay = np.flatnonzero(new)
            if rule.get("freed") == "spread" and free > 0 and len(stay):
                new[stay] *= 1 + free / new[stay].sum()
        elif k == "replace" and p.nth[t] in (5, 10, 15):
            h = np.flatnonzero(w)
            gain = p.c[i, h] / entry[h] - 1
            worst = h[np.argsort(gain, kind="stable")][: max(1, round(rule["share"] * n))]
            gone = [j for j in worst if not rule["only_losers"] or p.c[i, j] < entry[j]]
            order = rank(p, s, i)
            order = [j for j in order if w[j] == 0 and p.last[j] >= t][: len(gone)]
            gone = gone[: len(order)]
            free = new[gone].sum()
            new[gone] = 0
            new[order] = free / max(len(order), 1)
            bought = list(order)
        turn += np.abs(new - w).sum()
        for j in gone:
            exits.append((t, j, p.c[t, j]))
        for j in bought:
            entry[j] = peak[j] = ref[j] = p.c[t, j]
            buys.append((t, j, p.c[t, j]))
        w = new
        live = np.flatnonzero(w)
        peak[live] = np.fmax(peak[live], p.c[t, live])  # used from t+1 on
        if t >= i0:
            rows.append(((1 + g) * (1 - turn * bps / 1e4) - 1, g, share, turn))
    d = pd.DataFrame(rows, columns=["net", "gross", "held", "turn"], index=p.days[i0:])
    return d, exits, buys


def whipsaw(p, exits, buys, start, end):
    a, b = p.days.searchsorted(pd.Timestamp(start)), p.days.searchsorted(pd.Timestamp(end), "right")
    x = [e for e in exits if a <= e[0] < b]
    by = {}
    for t, j, c in buys:
        by.setdefault(j, []).append((t, c))
    back = [(c1 > c) for t, j, c in x for t1, c1 in [next(((u, v) for u, v in by.get(j, []) if t < u <= t + 63), (None, None))] if t1]
    later = [p.c[min(t + 21, len(p.c) - 1), j] > c for t, j, c in x if t + 21 < b]
    return {"exits": len(x), "bought_back": len(back), "back_higher": float(np.mean(back)) if back else np.nan, "higher_21": float(np.mean(later)) if later else np.nan}


def turning_point(mkt):
    """pf_stagger S1: share invested, four tranches on sessions 5, 10, 15 and the last."""
    m = (1 + mkt).cumprod()
    sig = 1.0 - ((m / m.shift(252) < 1) & (m / m.shift(21) < 1)).astype(float)
    q = sig.index.to_period("M")
    n = sig.groupby(q).cumcount() + 1
    last = pd.Series(np.append(q[1:] != q[:-1], False), sig.index)
    return sum(sig.shift(1).where(last if k == 0 else n == k).ffill().shift(1).fillna(1.0) for k in (5, 10, 15, 0)) / 4


def book_rule(plain, rule):
    """Share of the book held (1 or a half) from the loss of the plain book's own value; signal t-1, traded at t."""
    v = (1 + plain).cumprod().to_numpy()
    top, on, since, s = v[0], True, 0, []
    for i, x in enumerate(v):
        top = max(top, x)
        if on and x / top - 1 < -rule["loss"]:
            on, since = False, i
        elif not on and ((rule["back"] == "high" and x >= top) or (rule["back"] != "high" and i - since >= rule["back"])):
            on = True
            top = x if rule["back"] != "high" else top
        s.append(1.0 if on else 0.5)
    return pd.Series(s, plain.index).shift(2).fillna(1.0)


def monthly(d):
    return (1 + d).groupby(d.index.to_period("M")).prod() - 1


def boot(x, draws=10_000, seed=0):
    """Mean of monthly differences x 12 with the wider of two block bootstraps; t = mean over the larger error."""
    x = np.asarray(x)
    n, best = len(x), None
    rng = np.random.default_rng(seed)
    for b in (1, 3):
        m = int(np.ceil(n / b))
        at = (rng.integers(0, n, (draws, m))[:, :, None] + np.arange(b)).reshape(draws, -1)[:, :n] % n
        z = x[at].mean(1) * 1200
        if best is None or z.std() > best[0]:
            best = (z.std(), *np.percentile(z, [2.5, 97.5]))
    return {"gain": x.mean() * 1200, "lo": best[1], "hi": best[2], "t": x.mean() * 1200 / best[0] if best[0] > 0 else 0.0}


def share(d_rule, plain, rf):
    """The plain book at the rule's average invested share, rest in T-bills."""
    k = float(d_rule["held"].mean() / plain["held"].mean())
    return k, k * plain["net"] + (1 - k) * rf


def log_trials(rows):
    p = HERE / "trials.csv"
    cols = ["idea", "variant", "book", "period", "figure", "date"]
    old = p.exists()
    seen = {tuple(r[c] for c in cols[:5]) for r in csv.DictReader(p.open())} if old else set()
    with p.open("a", newline="") as f:
        w = csv.DictWriter(f, cols)
        if not old:
            w.writeheader()
        for r in rows:
            r = {c: str(r[c]) for c in cols[:5]}
            if tuple(r.values()) not in seen:
                w.writerow(r | {"date": str(date.today())})
