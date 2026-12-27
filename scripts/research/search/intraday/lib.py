# ruff: noqa  (exploratory search code)
"""Shared tools of the area `intraday`. Development period only: every loader here cuts at 2021-12-31."""
import csv
import datetime as dt
from pathlib import Path

import numpy as np
import pandas as pd

CUT = pd.Timestamp("2021-12-31")
SCR = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/intraday")
EXT = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store/ext")
HERE = Path(__file__).resolve().parent
BIG4 = ["SPY", "QQQ", "IWM", "DIA"]
SECT = "XLK XLF XLE XLV XLY XLP XLI XLB XLU".split()
EQ = BIG4 + ["MDY"] + SECT + ["SMH", "XBI", "KRE", "EEM", "EFA", "FXI"]
B = {f"{(570 + 5 * i) // 60:02d}:{(570 + 5 * i) % 60:02d}": i for i in range(78)}  # clock -> bucket that starts then


class Intra:
    """5-minute tables as date x ticker frames. at(T): last price known at T. fill(T): price one minute after T."""

    def __init__(self, what="funds"):
        d = pd.read_parquet(SCR / f"{what}5.parquet")
        # the daily fund table treats the 2016 spin-off out of XLF as a split; put the minutes on that basis
        x = (d.ticker == "XLF") & (d.date < "2016-09-19")
        d.loc[x, ["open", "high", "low", "close", "pv", "fill"]] /= 1.231
        assert d.date.max() <= CUT
        self.d = d.set_index(["date", "b", "ticker"]).sort_index()
        self.t = {c: self.d[c].unstack("ticker") for c in ("open", "high", "low", "close", "volume", "pv", "fill", "up")}
        self.days = self.t["close"].index.get_level_values(0).unique()

    def x(self, col, T):
        i = B[T] if isinstance(T, str) else T
        return self.t[col].xs(i, level="b").reindex(self.days)

    def at(self, T):
        return self.x("close", (B[T] if isinstance(T, str) else T) - 1)

    def fill(self, T):
        return self.x("fill", T)

    def last(self):
        return self.x("close", 77)

    def upto(self, col, T, how):
        i = B[T] if isinstance(T, str) else T
        t = self.t[col]
        t = t[t.index.get_level_values("b") < i]
        return getattr(t.groupby(level="date"), how)().reindex(self.days)

    def vwap(self, T):
        return self.upto("pv", T, "sum") / self.upto("volume", T, "sum")


def etf(cols=("open", "high", "low", "close", "adj_close", "adj_open", "factor"), tick=None):
    """Daily fund table, wide per column, cut at 2021-12-31."""
    f = [("date", "<=", CUT)] + ([("ticker", "in", list(tick))] if tick else [])
    d = pd.read_parquet(EXT / "etf_daily/clean/daily.parquet", columns=["date", "ticker", *cols], filters=f)
    d = d if "date" in d.columns else d.reset_index()
    assert d.date.max() <= CUT
    return {c: d.pivot(index="date", columns="ticker", values=c) for c in cols}


class Funds(Intra):
    """Intra plus the daily table: official close C, dividend D, all on the split basis of the daily table."""

    def __init__(self):
        super().__init__("funds")
        e = etf(("open", "close", "adj_close", "dividend"), tick=[*self.t["close"].columns, "BIL"])
        self.daily = e
        idx = e["close"].index
        self.C = e["close"].reindex(self.days)
        self.div = e["dividend"].fillna(0)
        self.prev = e["close"].shift(1).reindex(self.days)                # last official close before the day
        self.cc = e["adj_close"].pct_change(fill_method=None)             # total return close to close
        self.next_cc = self.cc.shift(-1).reindex(self.days)               # close of the day to the next close
        self.next_day = pd.Series(idx, idx).shift(-1).reindex(self.days)
        self.bill = self.cc["BIL"].reindex(self.days).fillna(0)
        self.spy = (self.cc["SPY"].reindex(self.days) - self.bill)

    def since(self, T):
        """Return from the last official close to T, dividend included."""
        p = self.at(T)
        return (p + self.div.reindex(self.days)[p.columns]) / self.prev[p.columns] - 1

    def night_to(self, T):
        """From today's official close to the next full session's price at T (NaN if the next day is an early close)."""
        f = self.fill(T)
        nxt = f.reindex(self.next_day).set_axis(self.days)
        dv = self.div.reindex(self.next_day).set_axis(self.days)
        return (nxt + dv[f.columns]) / self.C[f.columns] - 1


def cbind(sym):
    d = pd.read_parquet(EXT / "cboe_indices/clean/indices.parquet")
    d = d if "date" in d.columns else d.reset_index()
    d = d[(d.symbol == sym) & (d.date <= CUT)]
    return d.set_index("date")["close"].sort_index()


def stats(r, spy=None, cost=None, gross=None):
    """r: daily net excess return of the rule over ALL sessions (0 when flat)."""
    r = r.dropna()
    a, v = r.mean() * 252, r.std() * 252**.5
    e = (1 + r).cumprod()
    y = r.groupby(r.index.year).sum()
    o = dict(ann=round(100 * a, 2), vol=round(100 * v, 1), sharpe=round(a / v, 2) if v else np.nan,
             t=round(r.mean() / r.std() * len(r)**.5, 2) if v else np.nan,
             dd=round(100 * (e / e.cummax() - 1).min(), 1), yrs_pos=f"{(y > 0).sum()}/{len(y)}",
             best_year_share=round(y.max() / y.sum(), 2) if y.sum() > 0 else np.nan)
    n = len(r) // 2
    o["halves"] = "/".join(f"{x.mean() / x.std() * 252**.5:.2f}" for x in (r.iloc[:n], r.iloc[n:]) if x.std() > 0)
    if spy is not None:
        s = spy.reindex(r.index).fillna(0)
        X = np.column_stack([np.ones(len(s)), s])
        b, *_ = np.linalg.lstsq(X, r.values, rcond=None)
        u = r.values - X @ b
        se = np.sqrt(np.linalg.inv(X.T @ X)[0, 0] * (u @ u) / (len(s) - 2))
        o.update(beta=round(b[1], 2), alpha=round(100 * 252 * b[0], 2), alpha_t=round(b[0] / se, 2))
    return o


def book(w, ret, bps, spy=None, turn=2.0):
    """w: date x ticker weights of a trade opened and closed within the row; ret: the trade's return per row.
    Gross per trade in bp, stats at bps and 2 x bps a side (bps: number or Series per ticker), break-even a side."""
    w = w.fillna(0).where(ret.notna(), 0)
    g = (w * ret.fillna(0)).sum(axis=1)
    b = pd.Series(bps, index=w.columns) if np.isscalar(bps) else bps.reindex(w.columns)
    to = (w.abs() * turn).sum(axis=1)
    c = (w.abs() * b * turn).sum(axis=1) / 1e4
    on = to > 0
    k = to.sum() / turn
    per = g.sum() / k * 1e4 if k else np.nan
    gd = g[on]
    o = dict(days=int(on.sum()), gross_bp=round(per, 2), t_gross=round(gd.mean() / gd.std() * len(gd)**.5, 2) if len(gd) > 2 else np.nan,
             breakeven_bp=round(per / turn, 2), turnover_y=round(to.mean() * 252, 0))
    n1 = stats(g - c, spy)
    n2 = stats(g - 2 * c)
    o.update({k: v for k, v in n1.items()})
    o["sharpe_2x"] = n2["sharpe"]
    return o


def log(idea, var, period, fig, note=""):
    p = HERE / "trials.csv"
    new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "note", "date"])
        s = "; ".join(f"{k}={v.item() if hasattr(v, 'item') else v}" for k, v in fig.items()) if isinstance(fig, dict) else fig
        w.writerow([idea, var, period, s, note, dt.datetime.now().strftime("%Y-%m-%d %H:%M")])
    import re
    print(idea, var, period, note, "\n   ", re.sub(r"np.float64\(([^)]*)\)", r"\1", s))


def swing(w, fwd, bill, bps, spy=None):
    """w: weights held from this close to the next; cost on the change of weights. fwd: next close-to-close return."""
    w = w.where(fwd[w.columns].notna(), 0).fillna(0)
    ex = fwd[w.columns].fillna(0).sub(bill, axis=0)
    g = (w * ex).sum(axis=1)
    ch = w.diff().abs().fillna(w.abs())
    c = (ch * bps.reindex(w.columns)).sum(axis=1) / 1e4
    held = w.sum(axis=1) > 0
    base = ex.mean(axis=1)
    o = dict(days=int(held.sum()), exposure=round(w.sum(axis=1).mean(), 2),
             bp_day_held=round(g.sum() / w.abs().sum().sum() * 1e4, 1), bp_all_days=round(base.mean() * 1e4, 1),
             t_held_vs_other=round(tdiff(g[held] / w.sum(axis=1)[held], base[~held]), 2), turnover_y=round(ch.sum(axis=1).mean() * 252, 0),
             breakeven_bp=round(g.sum() / ch.sum().sum() * 1e4, 1))
    o.update(stats(g - c, spy))
    o["sharpe_2x"] = stats(g - 2 * c)["sharpe"]
    return o, g - c


def tdiff(a, b):
    a, b = a.dropna(), b.dropna()
    return (a.mean() - b.mean()) / np.sqrt(a.var() / len(a) + b.var() / len(b))


def intraday_bps(cols, early=False):
    """Intraday, a side: 1 bp big index funds, 2 bp other funds (3 before 10:30)."""
    return pd.Series({c: 1.0 if c in BIG4 else (3.0 if early else 2.0) for c in cols})


def close_bps(cols):
    return pd.Series({c: 2.0 if c in BIG4 else 5.0 for c in cols})
