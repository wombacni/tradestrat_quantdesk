# ruff: noqa: E501
"""Shared code of the `discovery` area: panel cut at a day, rank codes, forward returns, statistics, trials log.

Timing: a feature of day t uses data to the close (or evening) of t; the position is bought at the close of t+1 (lag 1);
the return over h sessions runs from the close of t+1 to the close of t+1+h.
Nothing after the cut of the running stage is ever loaded: `Panel(cut)` passes the cut to every reader.
"""

from __future__ import annotations

import csv
import datetime as dt
import os
from pathlib import Path

import numpy as np
import pandas as pd
import pyarrow.parquet as pq
from scipy import stats

from quantdesk import alpaca_daily, universes, us_panel

STORE = Path(os.environ["QUANTDESK_STORE"])
SEARCH = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search")
OUT = SEARCH / "discovery"
HERE = Path(__file__).resolve().parent
TRIALS = HERE / "trials.csv"

DISCOVER = ("2016-04-04", "2018-12-31")          # signals from the first, exits not after the second
CONFIRM = ("2019-01-02", "2020-06-30")
FINAL = ("2020-07-01", "2021-12-31")
STARTS = {"final": "2017-12-01"}              # the last stage builds on a window (memory); earlier rows come from the second
CUTS = {"discover": DISCOVER[1], "confirm": CONFIRM[1], "final": FINAL[1]}
HORIZONS = (5, 21)
LISTS = ("S&P 500", "S&P 400", "S&P 600", "Russell 2000 rest")
LEVELS = 250                                     # rank codes 0..249, 255 = missing
TOP, BOTTOM = 225, 25                            # top tenth: code >= 225, bottom tenth: code < 25


def roll(x, n, how="mean", least=None):
    return getattr(pd.DataFrame(x).rolling(n, min_periods=least or max(1, int(0.8 * n))), how)().to_numpy()


def lag(x, n):
    out = np.full(x.shape, np.nan)
    if n < len(x):
        out[n:] = x[: len(x) - n]
    return out


# S&P 500 intervals carry today's symbol, the panel the symbol of the time: identity only
OLD = {"META": "FB", "BBWI": "LB", "LUMN": "CTL", "RTX": "UTX", "GEN": "SYMC NLOK", "COR": "ABC", "ELV": "ANTM", "BALL": "BLL",
       "GAP": "GPS", "BNY": "BK", "MRSH": "MMC", "WTW": "WLTW", "RVTY": "PKI", "EG": "RE", "FBIN": "FBHS", "BFH": "ADS",
       "CPAY": "FLT", "TFC": "BBT", "LHX": "HRS", "HWM": "ARNC", "BKR": "BHGE BHI", "CTRA": "COG", "J": "JEC", "KDP": "DPS",
       "CPRI": "KORS", "VTRS": "MYL", "DD": "DWDP", "GL": "TMK", "TNL": "WYN", "LIN": "PX", "APTV": "DLPH",
       "DINO": "HFC", "FOXA": "FOXA@2019"}


class Panel:
    """Everything a stage may know: rows up to the cut, nothing later."""

    def __init__(self, cut: str, trades: bool = True, start: str = "2016-01-05"):
        self.cut = pd.Timestamp(cut)
        assert self.cut <= pd.Timestamp("2021-12-31")
        have = set(pq.read_schema(us_panel.folder(STORE) / "price.parquet").names)
        iv = universes.intervals("sp500", STORE)
        iv = iv[(iv["end"].isna() | (iv["end"] > pd.Timestamp("2016-01-04"))) & (iv["start"] <= self.cut)]
        old = {"RE"} if start != "2016-01-05" else set()                             # a late start misses this old symbol
        p = us_panel.load(["sp400", "sp600", "r2000", "r1000"], start=start, end=cut, lookback=1,
                          extra=["SPY", *sorted((set(iv["ticker"]) | old) & have)], fields=("open", "high", "low"), verify=False)
        assert p.close.index[-1] <= self.cut
        names = [c for c in p.close.columns if c != "SPY"]
        self.names, self.days, self.version = np.array(names, dtype=str), p.close.index, p.version
        self.spy = p.close["SPY"].pct_change().to_numpy()
        self.close, self.price = p.close[names].to_numpy(), p.price[names].to_numpy()
        self.volume = p.volume[names].to_numpy()
        with np.errstate(all="ignore"):                                    # the files hold them on the level of ``close``
            self.open, self.high, self.low = (p.more[k][names].to_numpy() / self.close * self.price for k in ("open", "high", "low"))
        sus = p.suspect[names].to_numpy()
        n, w = self.close.shape
        self._members(names)
        have = np.isfinite(self.close)
        any_ = self.lists >= 0
        whole = (sus & any_).sum(1) / np.maximum(any_.sum(1), 1) > 0.3      # five days on which the flag marks almost all
        self.bad = sus & ~whole[:, None]
        self.level = pd.DataFrame(self.close).ffill().to_numpy()
        with np.errstate(all="ignore"):
            r = np.vstack([np.full(w, np.nan), self.level[1:] / self.level[:-1] - 1])
        self.r = np.where(have, r, np.nan)                                  # for features
        ret = np.nan_to_num(r)
        self.last = np.where(have.any(0), n - 1 - have[::-1].argmax(0), -1)
        pay = p.delisting("by_reason_v1")
        for j, k in enumerate(names):
            e = self.last[j] + 1
            if 0 < e < n and np.isfinite(pay.get(k, np.nan)):
                ret[e, j] = pay[k]
        self.ret = ret                                                      # for outcomes: with the payment of the dead
        self.dollars = self.price * self.volume
        self.dv = roll(self.dollars, 63, "median", 40)
        self.vol63 = roll(self.r, 63, "std", 40)
        good = have & (self.price >= 5) & (self.dv >= 3e6) & ~self.bad & (self.volume > 0) & np.isfinite(self.vol63) & any_
        for t in range(n):                                                  # one share class per company
            c = np.flatnonzero(good[t] & (self.cik[t] >= 0))
            o = c[np.lexsort((-self.dv[t, c], self.cik[t, c]))]
            k = self.cik[t, o]
            good[t, o[1:][k[1:] == k[:-1]]] = False
        self.ok = good
        # split factor: shares today per share at the start (from the panel's own steps)
        with np.errstate(all="ignore"):
            step = (1 + self.r) / (self.price / lag(self.price, 1))
        step = np.where(np.isfinite(step) & (np.abs(np.log(np.where(step > 0, step, 1))) > np.log(1.2)), step, 1.0)
        self.split = np.cumprod(step, axis=0)
        if trades:
            self._trades(names)
        # rows: eligible stock-days, in day order
        self.di, self.sj = np.nonzero(good)
        self.li = self.lists[self.di, self.sj].astype(np.int64)
        v = self.vol63[self.di, self.sj]
        g = self.di.astype(np.int64) * 4 + self.li
        self.third = np.minimum((self._pct(v, g) * 3).astype(int), 2)
        self.g_list, self.g_cell = g, g * 3 + self.third
        self.tie = np.random.default_rng(7).permutation(1_000_000)[[hash_name(k) % 1_000_000 for k in names]][self.sj]

    def _members(self, names):
        days = self.days
        m = pd.read_parquet(STORE / "ext/us_smid_universe/clean/membership.parquet",
                            columns=["index", "label", "date", "known_from", "cik", "industry", "sector"],
                            filters=[("date", "<=", self.cut)])
        m = m[m["label"].isin(names) & (m["known_from"] <= self.cut)]
        spans = us_panel.member_days(m[["index", "date", "label", "known_from"]], days)
        col = pd.Index(names)
        out = np.full((len(days), len(names)), -1, np.int8)
        have = np.isfinite(self.price)

        def put(code, s):
            for j, x, y in zip(col.get_indexer(s["label"]), s["start"], s["stop"], strict=True):
                out[x:y, j] = code
        put(3, spans["Russell 2000"])
        put(2, spans["S&P SmallCap 600"])
        put(1, spans["S&P MidCap 400"])
        big = universes.interval_mask(universes.intervals("sp500", STORE), days)
        for k in big.columns:
            on = big[k].to_numpy(bool)
            for q in [*OLD.get(k, "").split(), k]:                          # the first symbol with a price on the day
                j = col.get_indexer([q])[0]
                if j >= 0:
                    out[on & have[:, j], j] = 0
                    on = on & ~have[:, j]
        out[~have] = -1
        self.lists = out
        info = m.sort_values("known_from")
        at = days.searchsorted(info["known_from"], "right")
        self.inds, self.secs = sorted(info["industry"].dropna().unique()), sorted(info["sector"].dropna().unique())
        self.ind, self.sec = np.full(out.shape, -1, np.int16), np.full(out.shape, -1, np.int16)
        self.cik = np.full(out.shape, -1, np.int64)
        a = info["industry"].map({k: i for i, k in enumerate(self.inds)}).fillna(-1).astype(int)
        b = info["sector"].map({k: i for i, k in enumerate(self.secs)}).fillna(-1).astype(int)
        for j, t, i, s, c in zip(col.get_indexer(info["label"]), at, a, b, info["cik"].fillna(-1), strict=True):
            self.ind[t:, j], self.sec[t:, j], self.cik[t:, j] = i, s, int(c)

    def _trades(self, names):
        """Number of trades and average traded price a day, from the vendor's daily bars."""
        self.trades = np.full(self.close.shape, np.nan)
        self.vwap = np.full(self.close.shape, np.nan)
        for j, k in enumerate(names):
            x = pq.read_table(alpaca_daily.bars_path(k, "raw"), columns=["ts", "trades", "vwap"]).to_pandas()
            d = pd.DatetimeIndex(x["ts"]).tz_localize(None).normalize()
            i = self.days.get_indexer(d)
            u = i >= 0
            self.trades[i[u], j], self.vwap[i[u], j] = x["trades"].to_numpy()[u], x["vwap"].to_numpy()[u]
        gone = ~np.isfinite(self.close)
        self.trades[gone] = np.nan
        self.vwap[gone] = np.nan

    # ------------------------------------------------------------------ ranks
    def _pct(self, v, g, tie=None):
        """Rank inside each group as a share in [0, 1); NaN stays NaN."""
        f = np.isfinite(v)
        i = np.flatnonzero(f)
        keys = (v[i], g[i]) if tie is None else (tie[i], v[i], g[i])
        o = i[np.lexsort(keys)]
        gg = g[o]
        start = np.r_[0, np.flatnonzero(gg[1:] != gg[:-1]) + 1]
        size = np.diff(np.r_[start, len(gg)])
        rank = np.arange(len(gg)) - np.repeat(start, size)
        out = np.full(len(v), np.nan)
        out[o] = (rank + 0.5) / np.repeat(size, size)
        self._size = np.zeros(len(v), int)
        self._size[o] = np.repeat(size, size)
        return out

    def code(self, table, level: bool = False, least: int = 20):
        """Rank codes of a day x stock table over the eligible rows: inside list and volatility third, or inside
        the list alone for features that are themselves a level of risk. Groups under ``least`` names: missing."""
        v = table[self.di, self.sj] if table.ndim == 2 else table
        q = self._pct(np.where(np.isfinite(v), v, np.nan), self.g_list if level else self.g_cell, self.tie)
        q[self._size < (3 * least if level else least)] = np.nan
        return np.where(np.isfinite(q), np.floor(np.nan_to_num(q) * LEVELS), 255).astype(np.uint8)

    # ------------------------------------------------------------------ outcomes
    def forward(self, h):
        """Per eligible row: return over h sessions after a purchase at the close of t+1, less the mean of the
        eligible stocks of the same list; NaN where no purchase is possible or the exit lies after the cut."""
        lev = np.cumprod(1 + self.ret, axis=0)
        n = len(lev)
        out = np.full(lev.shape, np.nan)
        a = lev[1: n - h]
        out[: n - 1 - h] = lev[1 + h:] / a - 1
        fill = np.zeros(lev.shape, bool)
        fill[:-1] = np.isfinite(self.close[1:]) & ~self.bad[1:] & (self.volume[1:] > 0)
        v = np.where(fill, out, np.nan)[self.di, self.sj]
        return v, v - self.group_mean(v, self.g_list)

    @staticmethod
    def group_mean(v, g):
        f = np.isfinite(v)
        s, k = np.bincount(g[f], v[f], minlength=g.max() + 1), np.bincount(g[f], minlength=g.max() + 1)
        with np.errstate(all="ignore"):
            return (s / k)[g]


def hash_name(s: str) -> int:
    h = 2166136261
    for c in s.encode():
        h = (h ^ c) * 16777619 % 2 ** 32
    return h


class Judge:
    """Daily cohorts of a mask over the rows -> mean net return, t from blocks of months, one-sided p."""

    def __init__(self, p: Panel, period, runs: int = 2000, seed: int = 11):
        self.p = p
        a, b = p.days.searchsorted(pd.Timestamp(period[0])), p.days.searchsorted(pd.Timestamp(period[1]), "right")
        self.a, self.b = a, b
        self.f = {h: p.forward(h) for h in HORIZONS}
        self.use = {h: (p.di >= a) & (p.di + 1 + h < b) & np.isfinite(self.f[h][1]) for h in HORIZONS}
        ym = p.days.year * 12 + p.days.month
        self.month = (ym - ym[a]).to_numpy()
        self.months = int(self.month[b - 1]) + 1
        rng = np.random.default_rng(seed)
        self.draw = {}
        m = self.months
        for k in (1, 3):
            st = rng.integers(0, m, (runs, int(np.ceil(m / k))))
            self.draw[k] = ((st[..., None] + np.arange(k)) % m).reshape(runs, -1)[:, :m]

    def cohorts(self, mask, h, y=None):
        """Mean net return per signal day of the rows in ``mask``."""
        y = self.f[h][1] if y is None else y
        i = np.flatnonzero(mask & self.use[h] & np.isfinite(y))
        n = len(self.p.days)
        k = np.bincount(self.p.di[i], minlength=n)
        with np.errstate(all="ignore"):
            return np.where(k >= 5, np.bincount(self.p.di[i], y[i], minlength=n) / k, np.nan), k

    def stat(self, c):
        """Mean over days (bp), t and one-sided p from the larger error of 1- and 3-month blocks."""
        f = np.flatnonzero(np.isfinite(c))
        s = np.bincount(self.month[f], c[f], minlength=self.months)
        n = np.bincount(self.month[f], minlength=self.months)
        used = int((n > 0).sum())
        if used < 10:
            return dict(mean=np.nan, t=np.nan, p=np.nan, months=used, by=None)
        se = 0.0
        for d in self.draw.values():
            k = n[d].sum(1)
            z = s[d].sum(1)[k > 0] / k[k > 0]
            se = max(se, z.std(ddof=1))
        m = s.sum() / n.sum()
        se *= np.sqrt(used / (used - 1))
        t = m / se
        with np.errstate(all="ignore"):
            by = s / n
        return dict(mean=m * 1e4, t=t, p=float(stats.t.sf(t, used - 1)), months=used, by=by)

    def ends(self, code, h, y=None):
        """Both long rules of a feature: buy the top tenth, buy the bottom tenth."""
        out = {}
        for end, mask in (("top", (code >= TOP) & (code < LEVELS)), ("bottom", code < BOTTOM)):
            c, k = self.cohorts(mask, h, y)
            out[end] = {**self.stat(c), "names": float(k[k > 0].mean()) if (k > 0).any() else 0.0}
        return out


def bh(p, q=0.10):
    """Benjamini-Hochberg: which of the p values pass at rate q (NaN never)."""
    p = np.asarray(p, float)
    f = np.flatnonzero(np.isfinite(p))
    o = f[np.argsort(p[f])]
    ok = p[o] <= q * np.arange(1, len(o) + 1) / len(o)
    out = np.zeros(len(p), bool)
    if ok.any():
        out[o[: np.flatnonzero(ok)[-1] + 1]] = True
    return out


def log(rows: list[dict]) -> None:
    """Append to trials.csv: idea, variant, period, figure, kind, date."""
    new = not TRIALS.exists()
    with TRIALS.open("a", newline="") as fh:
        w = csv.writer(fh)
        if new:
            w.writerow(["idea", "variant", "period", "figure", "kind", "date"])
        for r in rows:
            w.writerow([r["idea"], r["variant"], r["period"], r["figure"], r["kind"], dt.datetime.now().isoformat(timespec="minutes")])
