"""Common screen of the us_stocks area: monthly signals, trade at the next session's close, daily
drifting book, benchmarks with the same names. Reads only the scratch files of build_data.py, which
stop at 2021-12-31.
"""

from __future__ import annotations

import csv
import datetime as dt
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks")
HERE = Path(__file__).resolve().parent
TRIALS = HERE / "trials.csv"
START = {"S": "2016-12-30", "R": "2016-12-30", "L": "2010-06-30", "L05": "2005-01-31"}
SECTORS = ("CONC", "COND", "ENER", "FINS", "FUND", "GOVT", "HLTH", "INDU", "MATR", "REAL", "SHEL",
           "TECH", "TLCM", "UNCL", "UTIL")


def lagged(x, n):
    out = np.full_like(x, np.nan)
    out[n:] = x[:-n]
    return out


class Sample:
    """One universe. All tables are month x stock, a row holding what was public at that close."""

    def __init__(self, tag: str):
        self.tag = tag
        z = np.load(OUT / f"panel_{tag[0]}.npz")
        self.days = pd.DatetimeIndex(z["days"])
        assert self.days[-1] <= pd.Timestamp("2021-12-31")
        self.names = z["names"]
        self.close, self.price, self.dollars = z["close"], z["price"], z["dollars"]
        self.member, self.cik, self.sector = z["member"], z["cik"], z["sector"].copy()
        self.split, self.suspect, self.rf, self.funds = (z["split"], z["suspect"], z["rf"],
                                                         z["funds"])
        self.fund_names, self.pay, self.strict, self.sub = (list(z["fund_names"]), z["pay"],
                                                            z["strict"], z["sub"])
        if tag[0] in "SR":                    # smid.company_tables numbers sectors by its config
            to = np.array([SECTORS.index(k) for k in (
                "CONC", "COND", "ENER", "FINS", "FUND", "HLTH", "INDU", "MATR", "REAL", "TECH",
                "TLCM", "UTIL")] + [-1])       # the order of config/research/rs_smid.yaml
            self.sector = to[self.sector]
        m = self.days.year * 12 + self.days.month
        rows = np.flatnonzero(np.r_[m[1:] != m[:-1], False])
        self.rows = rows[self.days[rows] >= pd.Timestamp(START[tag])]
        self.dates = self.days[self.rows]
        filled = pd.DataFrame(self.close).ffill(limit=5).to_numpy()
        with np.errstate(all="ignore"):
            self.ret = filled[1:] / filled[:-1] - 1
        self.ret = np.vstack([np.full(filled.shape[1], np.nan), self.ret])
        self.filled = filled
        last = np.array([np.flatnonzero(np.isfinite(c))[-1] if np.isfinite(c).any() else -1
                         for c in self.close.T])
        self.last = last
        self.dv63 = pd.DataFrame(self.dollars).rolling(63, min_periods=40).median().to_numpy()

    # ------------------------------------------------------------------------ eligibility
    @cached_property
    def ok(self) -> np.ndarray:
        """Member, priced, liquid, not suspect on the signal or the fill day; one share class."""
        r, f = self.rows, self.rows + 1
        good = (self.member[r] & (self.price[r] >= 5) & (self.dv63[r] >= 3e6)
                & ~self.suspect[r] & ~self.suspect[f] & np.isfinite(self.close[r])
                & np.isfinite(self.close[f]))
        for i, t in enumerate(r):
            cols = np.flatnonzero(good[i] & np.isfinite(self.cik[t]))
            order = np.lexsort((-self.dv63[t, cols], self.cik[t, cols]))
            own = self.cik[t, cols][order]
            twin = np.r_[False, own[1:] == own[:-1]][:len(own)]
            good[i, cols[order][twin]] = False
        return good

    @cached_property
    def sec(self) -> np.ndarray:
        return self.sector[self.rows]

    # --------------------------------------------------------------------------- prices
    @cached_property
    def vol(self) -> np.ndarray:
        """252-day volatility (at least 120 days)."""
        return pd.DataFrame(self.ret).rolling(252, min_periods=120).std().to_numpy()[self.rows]

    def past(self, long: int, skip: int) -> np.ndarray:
        with np.errstate(all="ignore"):
            return (lagged(self.filled, skip) / lagged(self.filled, long) - 1)[self.rows] \
                if skip else (self.filled / lagged(self.filled, long) - 1)[self.rows]

    @cached_property
    def mom(self) -> np.ndarray:
        return self.past(251 if self.tag in "SR" else 252, 21)

    # ------------------------------------------------------------------------- filings
    def by_company(self, table: pd.DataFrame, column: str) -> np.ndarray:
        """month x stock of a (date, cik) table."""
        w = table.pivot(index="date", columns="cik", values=column)
        w = w.reindex(self.dates)
        col = {c: j for j, c in enumerate(w.columns)}
        v, cik = w.to_numpy(float), self.cik[self.rows]
        out = np.full(cik.shape, np.nan)
        for i in range(len(cik)):
            j = np.array([col.get(c, -1) for c in cik[i]])
            out[i] = np.where(j >= 0, v[i, j], np.nan)
        return out

    @cached_property
    def funda(self) -> pd.DataFrame:
        return pd.read_parquet(OUT / "funda.parquet")

    def f(self, column: str) -> np.ndarray:
        cache = self.__dict__.setdefault("_f", {})
        if column not in cache:
            cache[column] = self.by_company(self.funda, column)
        return cache[column]

    @cached_property
    def shares(self) -> np.ndarray:
        """Shares in millions of the day's basis: diluted average, checked against the cover count
        and profit / EPS; moved from the filing's basis to the day's by the splits between."""
        a, b, c = (self.f(k) for k in ("shares_diluted_weighted_now", "dei",
                                       "shares_outstanding_now"))
        with np.errstate(all="ignore"):
            cand = np.stack([a, b, c])
            cand = np.where(cand > 1e4, cand, np.nan)
            mid = np.nanmedian(cand, axis=0)
            use = np.where(np.abs(np.log(cand[0] / mid)) < np.log(2), cand[0], mid)
        acc = self.by_company(self.funda.assign(a=self.funda["accepted"].astype("int64")), "a")
        unit = self.funda["accepted"].dtype.name
        day = pd.to_datetime(np.nan_to_num(acc).ravel().astype("int64"),
                             unit="s" if "[s]" in unit else "us" if "[us]" in unit else "ns")
        at = np.clip(self.days.searchsorted(day), 0, len(self.days) - 1).reshape(acc.shape)
        cols = np.arange(acc.shape[1])
        return use * self.split[self.rows] / self.split[at, cols[None, :]]

    @cached_property
    def mcap(self) -> np.ndarray:
        return self.shares * self.price[self.rows]

    # ------------------------------------------------------------------------- the book
    def cost(self, row: int, double: float = 1.0) -> np.ndarray:
        v = self.dv63[row]
        return double * 1e-4 * np.where(v >= 1e8, 5.0, np.where(v >= 1.5e7, 15.0, 20.0))

    def run(self, weights: list[np.ndarray], double: float = 1.0, free: bool = False,
            strict: bool = False) -> dict:
        """``weights``: one vector per signal month, traded at the close of the next session.
        Missing weight sits in T-bills."""
        n = len(self.days)
        net = np.full(n, np.nan)
        old = np.zeros(len(self.names))
        turn, paid, held = [], [], []
        pay = self.strict if strict else self.pay
        for i, w in enumerate(weights):
            a = self.rows[i] + 1
            b = self.rows[i + 1] + 1 if i + 1 < len(self.rows) else n - 1
            move = np.abs(w - old)
            c = 0.0 if free else float((move * np.nan_to_num(self.cost(self.rows[i], double),
                                                             nan=20e-4 * double)).sum())
            turn.append(move.sum() / 2)
            paid.append(c)
            held.append(int((w > 0).sum()))
            cols = np.flatnonzero(w > 0)
            r = np.nan_to_num(self.ret[a + 1:b + 1, cols])
            for k, j in enumerate(cols):              # the day after the last price
                e = self.last[j] + 1
                if a + 1 <= e <= b and np.isfinite(pay[j]):
                    r[e - a - 1, k] = pay[j]
            g = np.cumprod(1 + r, axis=0)
            cash = (1 - w.sum()) * np.cumprod(1 + self.rf[a + 1:b + 1])
            level = g @ w[cols] + cash
            step = level / np.r_[1.0, level[:-1]] - 1
            step[0] = (1 + step[0]) * (1 - c) - 1
            net[a + 1:b + 1] = step
            old = np.zeros(len(self.names))
            old[cols] = w[cols] * g[-1] / level[-1]
        first = self.rows[0] + 2
        years = (n - first) / 252
        return {"r": pd.Series(net[first:], index=self.days[first:]),
                "turnover": sum(turn[1:]) / years, "cost": sum(paid) / years,
                "names": float(np.mean(held))}

    def equal(self, mask: np.ndarray) -> list[np.ndarray]:
        return [m / max(m.sum(), 1) for m in mask.astype(float)]

    def top(self, score: np.ndarray, n: int = 40, keep: int = 80,
            mask: np.ndarray | None = None) -> list[np.ndarray]:
        """Best ``n`` by score, a holding stays while among the best ``keep``."""
        ok = self.ok if mask is None else self.ok & mask
        s = np.where(ok, score, np.nan)
        prev: np.ndarray = np.array([], int)
        out = []
        for row in s:
            order = np.argsort(-np.nan_to_num(row, nan=-np.inf), kind="stable")
            order = order[: int(np.isfinite(row).sum())]
            stay = [j for j in order[:keep] if j in set(prev)][:n]
            new = [j for j in order if j not in set(stay)][: n - len(stay)]
            pick = np.array(stay + new, int)
            w = np.zeros(len(row))
            if len(pick):
                w[pick] = 1 / n
            prev = pick
            out.append(w)
        return out

    # ------------------------------------------------------------------------- benchmarks
    @cached_property
    def bench(self) -> pd.Series:
        return self.run(self.equal(self.ok), free=True)["r"]

    @cached_property
    def bucket(self) -> np.ndarray:
        """Volatility fifth among the eligible, -1 without."""
        r = rank(np.where(self.ok, self.vol, np.nan))
        return np.where(np.isfinite(r), np.minimum((np.nan_to_num(r) * 5).astype(int), 4), -1)

    def same_vol(self, weights: list[np.ndarray]) -> pd.Series:
        """Equal weight inside volatility fifths, the fifths weighted as in the book."""
        out = []
        for i, w in enumerate(weights):
            v = np.zeros(len(w))
            for k in range(5):
                own = self.bucket[i] == k
                v[own] = w[own].sum() / max(own.sum(), 1)
            out.append(v * w.sum() / max(v.sum(), 1e-12))
        return self.run(out, free=True)["r"]


# ------------------------------------------------------------------------------------ scores
def rank(x: np.ndarray) -> np.ndarray:
    """0 to 1 per row."""
    r = pd.DataFrame(x).rank(axis=1)
    return ((r - 0.5).div(r.count(axis=1), axis=0)).to_numpy()


def within(x: np.ndarray, group: np.ndarray, least: int = 8) -> np.ndarray:
    """Rank 0 to 1 inside each group of the row."""
    out = np.full(x.shape, np.nan)
    for i in range(len(x)):
        for g in np.unique(group[i]):
            own = (group[i] == g) & np.isfinite(x[i])
            if own.sum() >= least:
                r = pd.Series(x[i, own]).rank().to_numpy()
                out[i, own] = (r - 0.5) / own.sum()
    return out


def mean_of(*parts, least: int = 1) -> np.ndarray:
    s = np.stack(parts)
    n = np.isfinite(s).sum(axis=0)
    return np.where(n >= least, np.nansum(s, axis=0) / np.maximum(n, 1), np.nan)


# --------------------------------------------------------------------------------- statistics
def nw_t(x: np.ndarray, lags: int = 3) -> float:
    x = x[np.isfinite(x)]
    e = x - x.mean()
    s = (e @ e) / len(x)
    for k in range(1, lags + 1):
        s += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / len(x)
    return float(x.mean() / np.sqrt(s / len(x)))


def monthly(r: pd.Series) -> pd.Series:
    return (1 + r).groupby([r.index.year, r.index.month]).prod() - 1


def drawdown(r: pd.Series) -> float:
    v = np.r_[1.0, (1 + r).cumprod().to_numpy()]
    return float((v / np.maximum.accumulate(v) - 1).min())


def cagr(r: pd.Series) -> float:
    return float((1 + r).prod() ** (252 / len(r)) - 1)


def against(r: pd.Series, b: pd.Series, rf: pd.Series) -> dict:
    x, y, f = monthly(r), monthly(b), monthly(rf)
    d = (x - y).to_numpy()
    ex, ey = (x - f).to_numpy(), (y - f).to_numpy()
    beta = np.cov(ex, ey)[0, 1] / ey.var(ddof=1)
    a = ex - beta * ey
    return {"active": d.mean() * 12, "te": d.std(ddof=1) * 12 ** 0.5, "t": nw_t(d),
            "beta": beta, "alpha": a.mean() * 12, "alpha_t": nw_t(a), "d": pd.Series(d, x.index)}


def screen(s: Sample, idea: str, variant: str, weights: list[np.ndarray], note: str = "",
           save: bool = True) -> dict:
    """Run, print one line, add one row to trials.csv."""
    a, b2 = s.run(weights), s.run(weights, double=2)
    r, rf = a["r"], pd.Series(s.rf, index=s.days).reindex(a["r"].index)
    b = against(r, s.bench, rf)
    v = against(r, s.same_vol(weights), rf)
    spy = pd.Series(s.funds[:, 0], index=s.days).pct_change().reindex(r.index)
    m = against(r, spy, rf)
    d = b["d"]
    half = len(d) // 2
    years = d.groupby(level=0).sum()
    gain = years.drop(years.idxmax()).mean()
    ex = monthly(r) - monthly(rf)
    out = {"cagr": cagr(r), "vol": r.std() * 252 ** 0.5,
           "sharpe": ex.mean() / ex.std() * 12 ** 0.5, "mdd": drawdown(r),
           "turnover": a["turnover"], "names": a["names"], "active": b["active"], "te": b["te"],
           "t": b["t"], "beta": b["beta"], "alpha": b["alpha"], "alpha_t": b["alpha_t"],
           "active_2x": against(b2["r"], s.bench, rf)["active"], "vs_vol": v["active"],
           "vs_vol_t": v["t"], "vs_spy": m["active"], "spy_alpha": m["alpha"],
           "spy_alpha_t": m["alpha_t"], "h1": d.iloc[:half].mean() * 12,
           "h2": d.iloc[half:].mean() * 12, "years_up": f"{int((years > 0).sum())}/{len(years)}",
           "ex_best_year": gain}
    fig = (f"net {out['cagr']:.1%} vol {out['vol']:.1%} Sharpe {out['sharpe']:.2f} loss "
           f"{out['mdd']:.0%} turn {out['turnover']:.1f}x n {out['names']:.0f}; vs EW "
           f"{out['active']:+.1%} (t {out['t']:.1f}) 2x cost {out['active_2x']:+.1%}, beta "
           f"{out['beta']:.2f} alpha {out['alpha']:+.1%} (t {out['alpha_t']:.1f}); vs same vol "
           f"{out['vs_vol']:+.1%} (t {out['vs_vol_t']:.1f}); SPY {out['vs_spy']:+.1%} alpha "
           f"{out['spy_alpha']:+.1%} (t {out['spy_alpha_t']:.1f}); halves {out['h1']:+.1%} "
           f"{out['h2']:+.1%}, years {out['years_up']}, without best {out['ex_best_year']:+.1%}")
    print(f"{idea}{variant} {s.tag:3s} {fig} {note}", flush=True)
    if save:
        new = not TRIALS.exists()
        with TRIALS.open("a", newline="") as fh:
            w = csv.writer(fh)
            if new:
                w.writerow(["idea", "variant", "period", "figure", "date"])
            w.writerow([idea, f"{variant} {note}".strip(),
                        f"{s.tag} {r.index[0].date()} to {r.index[-1].date()}", fig,
                        dt.date.today().isoformat()])
    out["r"], out["years"] = r, years
    return out


def base_line(s: Sample) -> None:
    rf = pd.Series(s.rf, index=s.days).reindex(s.bench.index)
    ex = monthly(s.bench) - monthly(rf)
    print(f"{s.tag}: {len(s.rows)} months, eligible {s.ok.sum(axis=1).mean():.0f}; EW "
          f"{cagr(s.bench):.1%} vol {s.bench.std() * 252 ** .5:.1%} Sharpe "
          f"{ex.mean() / ex.std() * 12 ** .5:.2f} loss {drawdown(s.bench):.0%}")
    for k, name in enumerate(s.fund_names):
        r = pd.Series(s.funds[:, k], index=s.days).pct_change().reindex(s.bench.index)
        ex = monthly(r) - monthly(rf)
        print(f"   {name} {cagr(r):.1%} vol {r.std() * 252 ** .5:.1%} Sharpe "
              f"{ex.mean() / ex.std() * 12 ** .5:.2f} loss {drawdown(r):.0%}")
