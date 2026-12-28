# ruff: noqa: E501, E731, B905, I001, F401
"""Checker, crypto-r01, plan cr_fall_goes_on: own case finder, written from the plan alone.

Counts cases under the readings the plan allows. Uses nothing later than the decision at 00:00, apart
from whether a bar exists at the fill and the exit hour (no price of it). No return of the rule.
    QUANTDESK_STORE=... python fall_cases.py
"""

from __future__ import annotations

import os
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ["QUANTDESK_STORE"])
DEV = STORE / "nl_results/crypto_base/dev"
NOT = {"BTCDOM", "DEFI", "FOOTBALL", "BLUEBIRD", "DOTECO", "ALL", "RWUSD", "KGST", "U"}
NEVER = {"BTC", "ETH"}
DEPTHS, DAYS = (0.20, 0.30, 0.40), (1, 2, 3)


class Data:
    def __init__(self):
        coins = pd.read_csv(DEV / "coins.csv", dtype=str, keep_default_na=False)
        um = coins[coins.market == "um"].reset_index(drop=True)
        keep = ~um.asset.isin(NOT)
        self.um = um[keep].reset_index(drop=True)
        ix = np.flatnonzero(keep)
        load = lambda k: np.asarray(np.load(DEV / f"um_60/{k}.npy", mmap_mode="r")[ix], np.float64).T
        self.close, self.quote, self.trades = load("close"), load("quote"), load("trades")
        self.times = pd.date_range("2020-01-01 01:00", "2025-01-01 00:00", freq="1h")
        n_days = len(self.times) // 24
        self.day0 = pd.Timestamp("2020-01-01")          # day k of the arrays ENDS at day0 + k days
        traded = self.trades > 0
        q = self.quote[: n_days * 24].reshape(n_days, 24, -1).sum(axis=1)
        t = traded[: n_days * 24].reshape(n_days, 24, -1).any(axis=1)
        pad = np.zeros((1, q.shape[1]))
        self.q = np.vstack([pad, q])                     # row k: the UTC day that ends at day0 + k
        self.t = np.vstack([pad > 0, t])
        self.traded = traded
        # close at 00:00: the last traded hourly close, carried at most five days
        level = pd.DataFrame(self.close).ffill(limit=120).to_numpy()
        self.c = np.vstack([pad + np.nan, level[23 : n_days * 24 : 24]])
        self.c_exact = np.vstack([pad + np.nan, self.close[23 : n_days * 24 : 24]])
        self.age = np.cumsum(self.t, axis=0)             # days with volume up to the decision
        self.med30 = pd.DataFrame(self.q).rolling(30, min_periods=30).median().to_numpy()
        last6 = pd.DataFrame(traded.astype(float)).rolling(6).sum().to_numpy()
        self.six = np.vstack([pad > 0, last6[23 : n_days * 24 : 24] == 6])
        ret1 = np.full(self.c.shape, np.nan)
        ret1[1:] = self.c[1:] / self.c[:-1] - 1
        ret1[~self.t] = np.nan
        self.sd = pd.DataFrame(ret1).rolling(30, min_periods=20).std().to_numpy()
        lr = np.log1p(ret1)
        self.sdlog = pd.DataFrame(lr).rolling(30, min_periods=20).std().to_numpy()
        self.n_days = n_days

    def date(self, k: int) -> pd.Timestamp:
        return self.day0 + pd.Timedelta(days=int(k))


def tables(d: Data, *, least=60, floor=1e6):
    """Per n: who counts, the fall against the median coin (NaN where unknown)."""
    who, fall, miss = {}, {}, {}
    for n in DAYS:
        w = np.zeros(d.c.shape, bool)
        w[n:] = (d.age[n:] >= least) & (d.med30[:-n] >= floor) & d.six[n:]
        ret = np.full(d.c.shape, np.nan)
        ret[n:] = d.c[n:] / d.c[:-n] - 1
        with np.errstate(invalid="ignore"):
            import warnings

            with warnings.catch_warnings():
                warnings.simplefilter("ignore")
                med = np.nanmedian(np.where(w, ret, np.nan), axis=1)
        f = (1 + ret) / (1 + med[:, None]) - 1
        f[~w] = np.nan
        who[n], fall[n] = w, f
        exact = np.full(d.c.shape, np.nan)
        exact[n:] = d.c_exact[n:] / d.c_exact[:-n] - 1
        miss[n] = w & ~np.isfinite(exact)
    return who, fall, miss


def cases(d: Data, fall, depth: float, *, recursive=True, strict=False) -> np.ndarray:
    """Boolean day x coin. recursive: quiet = no earlier CASE in the five days; else no earlier day
    on which the depth was passed. strict: > depth instead of >= depth."""
    with np.errstate(invalid="ignore"):
        raw = (fall < -depth) if strict else (fall <= -depth)
    raw &= ~d.um.asset.isin(NEVER).to_numpy()[None, :]
    out = np.zeros_like(raw)
    for i in np.flatnonzero(raw.any(axis=0)):
        last = -100
        for k in np.flatnonzero(raw[:, i]):
            if k - last > 5:
                out[k, i] = True
                last = k
            elif not recursive:
                last = k
    return out


def by_year(d: Data, m: np.ndarray, from_="2020-01-01", to="2024-12-31"):
    rows, _ = np.nonzero(m)
    dates = pd.DatetimeIndex([d.date(k) for k in rows])
    return dates


def summary(d: Data, m: np.ndarray) -> str:
    k, i = np.nonzero(m)
    dates = pd.DatetimeIndex(d.day0 + pd.to_timedelta(k, unit="D"))
    keep = dates <= "2024-12-31"
    dates, i = dates[keep], i[keep]
    y = pd.Series(dates.year)
    n = y.value_counts().sort_index()
    sep = pd.Series(dates.unique().year).value_counts().sort_index()
    most = pd.Series(dates).value_counts().max() if len(dates) else 0
    f = lambda s: {int(a): int(b) for a, b in s.items()}
    return f"cases {f(n)} | separate days {f(sep)} | coins {len(set(i))} | most on one day {most}"


def main() -> None:
    d = Data()
    who, fall, miss = tables(d)
    print("== cases by year of the decision day (UTC 00:00), own reading: quiet after the last CASE")
    main_cases = {}
    for n in DAYS:
        for dep in DEPTHS:
            m = cases(d, fall[n], dep)
            main_cases[n, dep] = m
            print(f"{n} days, {int(dep * 100)}%: {summary(d, m)}")
    print("== other readings, total cases 2020 to 2024 per setting (n, depth)")
    who0, fall0, _ = tables(d, floor=0)
    for n in DAYS:
        for dep in (0.2, 0.3):
            a = main_cases[n, dep].sum()
            b = cases(d, fall[n], dep, recursive=False).sum()
            c = cases(d, fall[n], dep, strict=True).sum()
            log = np.log1p(fall[n])
            e = cases(d, log, dep).sum()                       # log fall
            with np.errstate(invalid="ignore"):
                ret = np.full(d.c.shape, np.nan)
                ret[n:] = d.c[n:] / d.c[:-n] - 1
                import warnings

                with warnings.catch_warnings():
                    warnings.simplefilter("ignore")
                    med = np.nanmedian(np.where(who[n], ret, np.nan), axis=1)
                diff = np.where(who[n], ret - med[:, None], np.nan)
            g = cases(d, diff, dep).sum()                      # difference, not ratio
            print(f"{n}d {int(dep * 100)}%: main {a} | quiet after any deep day {b} | '>' not '>=' {c}"
                  f" | log fall {e} | own minus median {g}")

    print("== who counts, mean a day by year")
    dates = pd.DatetimeIndex(d.day0 + pd.to_timedelta(np.arange(d.n_days + 1), unit="D"))
    for n in DAYS:
        s = pd.Series(who[n].sum(axis=1), index=dates)["2020-04-01":"2024-12-31"]
        print(f"  n={n}:", {int(a): round(float(b)) for a, b in s.groupby(s.index.year).mean().items()},
              "smallest on any day", int(s.min()), "| first day with 6 or more:",
              str(dates[np.argmax(who[n].sum(axis=1) >= 6)].date()))
    print("== who counts but has no trade in the hour ending 00:00 of one of the two ends",
          {n: int(miss[n].sum()) for n in DAYS})

    six = [(n, dep) for n in DAYS for dep in (0.2, 0.3)]
    fine = set(pd.read_json(DEV / "um_5/done.json", typ="series")["names"])
    no5 = np.array([c not in fine for c in d.um.coin])
    hour = lambda k, h: k * 24 + h - 1          # row of the bar ending at h:00 of day0 + k
    print("== the six settings of depth, 2020-04-01 to 2024-12-31: what meets no bar or a cap")
    lo, hi = (pd.Timestamp("2020-04-01") - d.day0).days, (pd.Timestamp("2024-12-31") - d.day0).days
    for n, dep in six:
        k, i = np.nonzero(main_cases[n, dep])
        inside = (k >= lo) & (k <= hi)
        early = int((k < lo).sum())
        k, i = k[inside], i[inside]
        fill = np.array([hour(a, 1) for a in k])
        nofill = fill >= len(d.times)
        nofill_bar = int(sum(not d.traded[f, c] for f, c in zip(fill[~nofill], i[~nofill])))
        out = []
        for h in (2, 4, 6):
            ex = np.array([hour(a + h, 1) for a in k])
            past = ex >= len(d.times)
            nobar = sum(not d.traded[x, c] for x, c in zip(ex[~past], i[~past]))
            # cases open at once, stops ignored (an upper bound): taken at day k, open to k+h
            per = np.bincount(k, minlength=d.n_days + 1)
            open_ = np.convolve(per, np.ones(h, int))[: d.n_days + 1]
            out.append(f"hold {h}: exit after the tables {int(past.sum())}, no exit bar {int(nobar)}, "
                       f"days with more than 6 open {int((open_ > 6).sum())}, more than 3 open "
                       f"{int((open_ > 3).sum())}")
        per = pd.Series(k).value_counts()
        print(f"{n}d {int(dep * 100)}%: cases {len(k)} (before April 2020: {early}) | no fill bar "
              f"{nofill_bar} (fill after tables {int(nofill.sum())}) | on coins without 5-min tables "
              f"{int(no5[i].sum())} | days with more than 3 new {int((per > 3).sum())}, cases beyond "
              f"the third {int((per - 3).clip(lower=0).sum())}")
        for line in out:
            print("    " + line)

    # quiet period against the hold: can the same coin be open twice in one setting?
    print("== same coin, same setting, next case within the hold of 6 days (day 6):")
    for n, dep in six:
        m = main_cases[n, dep]
        print(f"  {n}d {int(dep * 100)}%:", int((m[6:] & m[:-6]).sum()))

    # a coin that is a case of several settings on one day / on neighbouring days
    union = np.zeros(d.c.shape, bool)
    count = np.zeros(d.c.shape, int)
    for key in six:
        union |= main_cases[key]
        count += main_cases[key]
    k, i = np.nonzero(union)
    episodes = 0
    for c in set(i):
        ks = np.sort(k[i == c])
        episodes += 1 + int((np.diff(ks) > 5).sum())
    print(f"== units of 'a case': setting-cases {int(count.sum())}, coin-days {int(union.sum())}, "
          f"episodes (gap over 5 days) {episodes}")


if __name__ == "__main__":
    main()
