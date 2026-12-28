# ruff: noqa: E501
"""Common code of the smid_weekly area: panel, weekly tranche books, statistics, trials.csv.

Everything is loaded with end 2021-12-31. Signal on the close of day t, fill at the close of t+1.
"""

from __future__ import annotations

import csv
import datetime as dt
import os
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

from quantdesk import us_panel

STORE = Path(os.environ["QUANTDESK_STORE"])
OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/smid_weekly")
TRIALS = Path(__file__).resolve().parent / "trials.csv"
END = "2021-12-31"
FUNDS = ["SPY", "IWM", "IJH", "IJR"]


def build() -> None:
    """Panel tables without anything after END, once, to the scratch folder."""
    p = us_panel.load(["sp400", "sp600", "r2000", "r1000"], start="2016-01-05", end=END, lookback=1,
                      extra=FUNDS)
    assert p.close.index[-1] <= pd.Timestamp(END)
    names = [c for c in p.close.columns if c not in FUNDS]
    days = p.close.index
    m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet",
                        columns=["index", "label", "date", "known_from", "cik", "industry"],
                        filters=[("date", "<=", pd.Timestamp(END))])
    m = m[m["label"].isin(names) & (m["known_from"] <= pd.Timestamp(END))]
    spans = us_panel.member_days(m[["index", "date", "label", "known_from"]], days)
    col = pd.Index(names)
    on = {}
    for k, tag in (("S&P MidCap 400", "m400"), ("S&P SmallCap 600", "m600"),
                   ("Russell 2000", "m2000"), ("Russell 1000", "m1000")):
        a = np.zeros((len(days), len(names)), bool)
        s = spans[k]
        for j, x, y in zip(col.get_indexer(s["label"]), s["start"], s["stop"], strict=True):
            a[x:y, j] = True
        on[tag] = a & p.price[names].notna().to_numpy()
    info = m.sort_values("known_from")
    inds = sorted(info["industry"].dropna().unique())
    ind = np.full((len(days), len(names)), -1, np.int16)
    cik = np.full((len(days), len(names)), -1, np.int64)
    at = days.searchsorted(info["known_from"], "right")     # from the session after it was public
    code = info["industry"].map({k: i for i, k in enumerate(inds)}).fillna(-1).astype(int)
    for j, t, i, c in zip(col.get_indexer(info["label"]), at, code, info["cik"].fillna(-1),
                          strict=True):
        ind[t:, j], cik[t:, j] = i, int(c)
    pay = p.delisting("by_reason_v1")
    strict = p.delisting("strict_v1")
    np.savez(OUT / "panel.npz", days=days.values, names=np.array(names, dtype=str),
             close=p.close[names].to_numpy(np.float64), price=p.price[names].to_numpy(np.float32),
             volume=p.volume[names].to_numpy(np.float64), suspect=p.suspect[names].to_numpy(),
             funds=p.close[FUNDS].to_numpy(np.float64), ind=ind, cik=cik,
             pay=np.array([pay.get(n, np.nan) for n in names], float),
             strict=np.array([strict.get(n, np.nan) for n in names], float),
             inds=np.array(inds, dtype=str), version=p.version, **on)


def rates(days) -> np.ndarray:
    r = pd.read_csv(STORE / "meta/rates.csv", parse_dates=[0], index_col=0).loc[:END]["dtb3"]
    return (r.reindex(days, method="ffill").bfill() / 100 / 252).to_numpy()


def roll(x: np.ndarray, n: int, how: str = "mean", least: int | None = None) -> np.ndarray:
    return getattr(pd.DataFrame(x).rolling(n, min_periods=least or n), how)().to_numpy()


def lag(x: np.ndarray, n: int) -> np.ndarray:
    out = np.full_like(x, np.nan, dtype=float)
    out[n:] = x[: len(x) - n]
    return out


class Data:
    def __init__(self, strict: bool = False, cut: int | None = None):
        z = np.load(OUT / "panel.npz")
        n = len(z["days"])
        for k in z.files:                              # ``cut``: only the first days (look-ahead test)
            a = z[k]
            setattr(self, k, a[:cut] if a.ndim and len(a) == n else a)
        self.days = pd.DatetimeIndex(self.days)
        assert self.days[-1] <= pd.Timestamp(END)
        n, w = self.close.shape
        have = np.isfinite(self.close)
        self.last = np.where(have.any(0), n - 1 - have[::-1].argmax(0), -1)
        level = pd.DataFrame(self.close).ffill().to_numpy()
        with np.errstate(all="ignore"):
            r = level[1:] / level[:-1] - 1
        r = np.vstack([np.full(w, np.nan), r])
        self.level = level
        self.raw = np.where(have, r, np.nan)          # signals: only days with a close
        ret = np.nan_to_num(r)
        for j in range(w):                             # the day after the last price
            e = self.last[j] + 1
            pay = self.strict[j] if strict else self.pay[j]
            if 0 < e < n and np.isfinite(pay):
                ret[e, j] = pay
        self.ret = ret
        self.rf = rates(self.days)
        self.smid = self.m400 | self.m600 | self.m2000
        # the flag marks almost every stock on five days: ignored there
        share = (self.suspect & self.smid).sum(1) / np.maximum(self.smid.sum(1), 1)
        self.whole = share > 0.3
        self.bad = self.suspect & ~self.whole[:, None]
        self.dollars = self.price * self.volume
        self.dv = roll(self.dollars, 63, "median", 40)
        good = have & (self.price >= 5) & (self.dv >= 3e6) & ~self.bad & (self.volume > 0)
        self.good = self._one_class(good)
        self.ok = self.good & self.smid

    def _one_class(self, good: np.ndarray) -> np.ndarray:
        out = good.copy()
        for t in range(len(good)):
            c = np.flatnonzero(good[t] & (self.cik[t] >= 0))
            o = c[np.lexsort((-self.dv[t, c], self.cik[t, c]))]
            k = self.cik[t, o]
            out[t, o[1:][k[1:] == k[:-1]]] = False
        return out

    @cached_property
    def group(self) -> np.ndarray:
        """0 S&P 400, 1 S&P 600, 2 Russell 2000 outside both."""
        return np.where(self.m400, 0, np.where(self.m600, 1, 2))

    @cached_property
    def cost(self) -> np.ndarray:
        v = np.nan_to_num(self.dv)
        return 1e-4 * np.where(v >= 1e8, 5.0, np.where(v >= 1.5e7, 15.0, 20.0))

    def fund(self, name: str) -> pd.Series:
        return pd.Series(self.funds[:, FUNDS.index(name)], index=self.days).pct_change()

    @cached_property
    def eq(self) -> np.ndarray:
        """Daily return of the equal weight of the stocks eligible the evening before."""
        w = np.vstack([np.zeros(self.ok.shape[1], bool), self.ok[:-1]])
        return (self.ret * w).sum(1) / np.maximum(w.sum(1), 1)

    # ------------------------------------------------------------------ weekly tranche books
    def fills(self, weekday: int) -> np.ndarray:
        """Fill days: the last session of each week not later than the weekday (0 Monday)."""
        d = self.days
        monday = (d - pd.to_timedelta(d.weekday, unit="D")).values
        x = pd.DataFrame({"m": monday, "w": d.weekday, "i": range(len(d))})
        a = x[x["w"] <= weekday].groupby("m")["i"].max()
        b = x.groupby("m")["i"].min()
        return a.reindex(b.index).fillna(b).astype(int).to_numpy()

    def tranche(self, pick, fills: np.ndarray, start: int, end: int):
        """One tranche: at each fill the whole tranche moves to ``pick(signal day)`` (weights)."""
        n = len(self.days)
        gross, cost, turn = np.zeros(n), np.zeros(n), 0.0
        w = np.zeros(self.ret.shape[1])
        names = []
        for i, f in enumerate(fills):
            b = fills[i + 1] if i + 1 < len(fills) else end
            new = pick(f - 1)
            new = np.where((self.last >= f) & ~self.bad[f] & np.isfinite(self.close[f]), new, 0.0)
            s = new.sum()
            new = new / s if s > 0 else new
            move = np.abs(new - w)
            cost[f] = (move * self.cost[f - 1]).sum()
            turn += move.sum() / 2
            c = np.flatnonzero(new)
            names.append(len(c))
            if len(c) and b > f:
                g = np.cumprod(1 + self.ret[f + 1:b + 1, c], axis=0) * new[c]
                lev = g.sum(1)
                gross[f + 1:b + 1] = lev / np.r_[1.0, lev[:-1]] - 1
                w = np.zeros_like(w)
                w[c] = g[-1] / lev[-1]
            else:
                gross[f + 1:b + 1] = self.rf[f + 1:b + 1]
                w = np.zeros_like(w)
        return gross, cost, turn, float(np.mean(names))

    def book(self, pick, weeks: int, start: int, weekdays=range(5)) -> dict:
        """``pick(t)`` -> weights on data to the close of t. Mean of weekday x tranche books."""
        end = len(self.days) - 1
        cache: dict[int, np.ndarray] = {}

        def p(t):
            if t not in cache:
                cache[t] = pick(t)
            return cache[t]

        by, costs, turns, names = [], [], [], []
        first = None
        for d in weekdays:
            f = self.fills(d)
            f = f[(f > start) & (f < end)]
            g_, c_ = [], []
            for k in range(weeks):
                g, c, t, m = self.tranche(p, f[k::weeks], start, end)
                g_.append(g)
                c_.append(c)
                turns.append(t)
                names.append(m)
            first = max(first or 0, f[weeks - 1] + 1)
            by.append(np.mean(g_, 0))
            costs.append(np.mean(c_, 0))
        ix = self.days[first:]
        g = pd.DataFrame(np.array(by).T[first:], index=ix)
        c = pd.DataFrame(np.array(costs).T[first:], index=ix)
        years = len(ix) / 252
        return {"gross": g, "cost": c, "turn": float(np.mean(turns)) / years,
                "names": float(np.mean(names)), "first": first}


# -------------------------------------------------------------------------------- statistics
def blocks(x: np.ndarray, ix: pd.DatetimeIndex, runs: int = 2000, seed: int = 1) -> float:
    """Standard error of the yearly mean: months drawn in blocks of 1 and 3, the larger."""
    s = pd.Series(x, ix)
    g = s.groupby([ix.year, ix.month])
    a, n = g.sum().to_numpy(), g.size().to_numpy()
    rng = np.random.default_rng(seed)
    out = []
    for b in (1, 3):
        k = int(np.ceil(len(a) / b))
        st = rng.integers(0, len(a), (runs, k))
        idx = ((st[..., None] + np.arange(b)) % len(a)).reshape(runs, -1)[:, : len(a)]
        out.append((a[idx].sum(1) / n[idx].sum(1)).std(ddof=1) * 252)
    return max(out)


def nw(y, x, lags: int = 10):
    y = np.asarray(y, float)
    X = np.column_stack([np.ones(len(y)), np.asarray(x, float)])
    b = np.linalg.lstsq(X, y, rcond=None)[0]
    u = X * (y - X @ b)[:, None]
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    inv = np.linalg.inv(X.T @ X)
    se = np.sqrt(np.diag(inv @ s @ inv))
    return b[0] * 252, b[0] / se[0], b[1:]


def cagr(r) -> float:
    r = np.asarray(r)
    return float(np.prod(1 + r) ** (252 / len(r)) - 1)


def loss(r) -> float:
    v = np.r_[1.0, np.cumprod(1 + np.asarray(r))]
    return float((v / np.maximum.accumulate(v) - 1).min())


def sharpe(r, rf) -> float:
    e = np.asarray(r) - np.asarray(rf)
    return float(e.mean() / e.std(ddof=1) * 252 ** 0.5) if e.std() > 0 else 0.0


def log(idea: str, variant: str, period: str, figure: str, kind: str = "screen") -> None:
    new = not TRIALS.exists()
    with TRIALS.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "kind", "date"])
        w.writerow([idea, variant, period, figure, kind, dt.date.today().isoformat()])
    print(f"{idea} {variant} [{kind}] {period}: {figure}", flush=True)


_BENCH: dict = {}


def universe_book(d: Data, weeks: int, start: int) -> pd.Series:
    """Equal weight of all eligible stocks through the same machine, no cost."""
    for held, w, s, book in _BENCH.setdefault("books", []):  # the object itself is kept: no address as a key
        if held is d and w == weeks and s == start:
            return book
    book = d.book(lambda t: d.ok[t].astype(float), weeks, start)["gross"].mean(axis=1)
    _BENCH["books"].append((d, weeks, start, book))
    return book


def screen(d: Data, idea: str, variant: str, pick, weeks: int, start: int,
           kind: str = "screen") -> dict:
    b = d.book(pick, weeks, start)
    ix = b["gross"].index
    g, c = b["gross"].mean(axis=1), b["cost"].mean(axis=1)
    net = g - c
    u = universe_book(d, weeks, start).reindex(ix)
    act = net - u
    se = blocks(act.to_numpy(), ix)
    m = act.mean() * 252
    rf = pd.Series(d.rf, d.days).reindex(ix)
    a, at, beta = nw(net - rf, (u - rf).to_numpy()[:, None])
    iwm = d.fund("IWM").reindex(ix)
    y = act.groupby(ix.year).mean() * 252
    wd = ((b["gross"] - b["cost"]).sub(u, axis=0)).mean() * 252
    no20 = act[ix.year != 2020].mean() * 252
    cost_year = c.mean() * 252
    even = (g - u).mean() * 252 / (cost_year or np.nan)
    out = {"net": net, "gross": g, "u": u, "act": act, "t": m / se, "m": m, "se": se, "b": b}
    fig = (f"net {cagr(net):.1%}, universe {cagr(u):.1%}, IWM {cagr(iwm):.1%}; gross active "
           f"{(g - u).mean() * 252:+.1%}, net active {m:+.1%} (t {m / se:.1f}), double cost "
           f"{m - cost_year:+.1%}; detectable {2.8 * se:.1%}; beta {beta[0]:.2f}, alpha {a:+.1%} "
           f"(t {at:.1f}); turnover {b['turn']:.0f}x, cost {cost_year:.1%}, gross/cost {even:.1f}; "
           f"names {b['names']:.0f}; loss {loss(net):.0%} against {loss(u):.0%}; Sharpe "
           f"{sharpe(net, rf):.2f} against {sharpe(u, rf):.2f}; years "
           + " ".join(f"{k}:{v:+.0%}" for k, v in y.items())
           + f"; without 2020 {no20:+.1%}; weekdays {wd.min():+.1%} to {wd.max():+.1%}")
    log(idea, variant, f"{ix[0].date()} to {ix[-1].date()}", fig, kind)
    return out


def by_index(d: Data, idea: str, variant: str, pick, weeks: int, start: int,
             kind: str = "check") -> None:
    """The same picks inside each list against the equal weight of that list, before cost; the whole
    book's gross t; the net figure at the 75th percentile of the measured half-spreads."""
    parts = []
    for g, name in ((0, "400"), (1, "600"), (2, "R2000 rest")):
        key = ("g", g, weeks, start)
        if key not in _BENCH:
            _BENCH[key] = d.book(lambda t, g=g: (d.ok[t] & (d.group[t] == g)).astype(float),
                                 weeks, start)["gross"].mean(axis=1)
        b = d.book(lambda t, g=g: pick(t) * (d.group[t] == g), weeks, start)
        r = b["gross"].mean(axis=1)
        a = r - _BENCH[key].reindex(r.index)
        m, se = a.mean() * 252, blocks(a.to_numpy(), a.index)
        c = b["cost"].mean(axis=1).mean() * 252
        parts.append(f"{name} {m:+.1%} (t {m / se:.1f}, cost {c:.1%}, n {b['names']:.0f})")
    old = d.cost
    v = np.nan_to_num(d.dv)
    d.__dict__["cost"] = 1e-4 * np.where(v >= 4e7, 5.8, np.where(v >= 1.5e7, 6.6, 11.0))
    b = d.book(pick, weeks, start)
    d.__dict__["cost"] = old
    g = b["gross"].mean(axis=1)
    a = g - universe_book(d, weeks, start).reindex(g.index)
    n = a - b["cost"].mean(axis=1)
    fig = (f"gross active {a.mean() * 252:+.1%} (t {a.mean() * 252 / blocks(a.to_numpy(), a.index):.1f}); at "
           f"measured spreads (75th percentile) {n.mean() * 252:+.1%} (t "
           f"{n.mean() * 252 / blocks(n.to_numpy(), n.index):.1f}); gross by list: " + "; ".join(parts))
    log(idea, variant, f"{g.index[0].date()} to {g.index[-1].date()}", fig, kind)


if __name__ == "__main__":
    build()
