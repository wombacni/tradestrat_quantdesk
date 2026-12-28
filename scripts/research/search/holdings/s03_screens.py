# ruff: noqa: E501
"""Screens of the 13F ideas. Ideas, variants and universe are fixed in the head of `build_features.py`, written before.

    <python> scripts/research/search/holdings/s03_screens.py [HO01 HO02 ...]
"""
from __future__ import annotations

import sys

import numpy as np
import pandas as pd
from hlib import CUT, OUT, base, eligible, equal, quarter_of, screen, signal_rows, stocks

N = 50


class Data:
    def __init__(self, dollars: float = 5e6, rule: str = "deadline") -> None:
        s = stocks()
        self.rows = signal_rows(rule)
        self.elig = [eligible(t, dollars) for t in self.rows]
        f = pd.read_parquet(OUT / "feat.parquet")
        self.by = {q: g.set_index("col") for q, g in f.groupby("quarter")}
        self.q = [quarter_of(s["days"][t]) if rule == "deadline" else quarter_of(s["days"][signal_rows()[i]]) for i, t in enumerate(self.rows)]
        r = pd.DataFrame(s["r"])
        self.vol = r.rolling(252, min_periods=30).std().to_numpy()[self.rows]
        self.calm, self.wild = [], []
        for i, t in enumerate(self.rows):
            c, w = np.zeros(r.shape[1], bool), np.zeros(r.shape[1], bool)
            for g in (s["big"][t], ~s["big"][t]):
                m = self.elig[i] & g & np.isfinite(self.vol[i])
                c |= m & (self.vol[i] <= np.nanmedian(self.vol[i][m]))
                w |= m & (self.vol[i] >= np.nanquantile(self.vol[i][m], .8))
            self.calm.append(c)
            self.wild.append(w)
        self._io: list[np.ndarray] | None = None

    def f(self, name: str, back: int = 0) -> list[np.ndarray]:
        return [self.by[q - pd.offsets.QuarterEnd(back)][name].to_numpy(float) for q in self.q]

    def io(self) -> list[np.ndarray]:
        """Shares held by institutions / shares outstanding (filings accepted by the month end before the signal)."""
        if self._io is None:
            s = stocks()
            z = pd.read_parquet("/private/tmp/claude-501/s/458681496549/scratchpad/search/us_stocks/funda.parquet",
                                columns=["date", "cik", "dei", "shares_outstanding_now", "shares_diluted_weighted_now"])
            z = z[z["date"] <= CUT]
            from hlib import _companies
            m = _companies()[0]
            out = []
            for t, held in zip(self.rows, self.f("shares_A"), strict=True):
                day = s["days"][t]
                k = z[z["date"] == z.loc[z["date"] <= day, "date"].max()].set_index("cik")
                v = k[["dei", "shares_outstanding_now", "shares_diluted_weighted_now"]].where(lambda x: x > 1e4).median(axis=1)
                own = m[m["date"] <= day].drop_duplicates("col", keep="last").set_index("col")["cik"]
                so = own.map(v[~v.index.duplicated()]).reindex(np.arange(len(held))).to_numpy(float)
                x = held / so
                out.append(np.where((x > .01) & (x < 1.5), x, np.nan))
            self._io = out
        return self._io

    def rio(self) -> list[np.ndarray]:
        """Nagel 2005: logit of the held share, less what size and its square explain, each quarter."""
        out = []
        for t, x, e, held in zip(self.rows, self.io(), self.elig, self.f("shares_A"), strict=True):
            size = np.log(held / x * stocks()["price"][t])
            y = np.log(np.clip(x, .01, .999) / (1 - np.clip(x, .01, .999)))
            ok = e & np.isfinite(y) & np.isfinite(size)
            a = np.column_stack([np.ones(len(y)), size, size ** 2])
            c = np.linalg.lstsq(a[ok], y[ok], rcond=None)[0]
            out.append(np.where(ok, y - a @ c, np.nan))
        return out


def top(score: list[np.ndarray], masks: list[np.ndarray], n: int = N, floor: float | None = None, rows: list[int] | None = None) -> list[np.ndarray]:
    """Best n by score, ties by dollar volume; with ``floor`` only scores above it. Under 20 names the rest is in T-bills."""
    out = []
    for x, m, t in zip(score, masks, rows or signal_rows(), strict=True):
        x = np.where(m, x, np.nan)
        if floor is not None:
            x = np.where(x > floor, x, np.nan)
        dv = np.nan_to_num(stocks()["dv"][t])
        o = np.lexsort((-dv, -np.nan_to_num(x, nan=-np.inf)))[: min(n, int(np.isfinite(x).sum()))]
        w = np.zeros(len(x))
        w[o] = 1 / max(len(o), 20)
        out.append(w)
    return out


def both(a: list, b: list) -> list:
    return [x & y for x, y in zip(a, b, strict=True)]


def ideas(d: Data) -> dict:
    f, e = d.f, d.elig
    ratio = lambda a, b: [np.where(y > 0, x / np.maximum(y, 1e-9), np.nan) for x, y in zip(a, b, strict=True)]  # noqa: E731
    minus = lambda a, b: [x - y for x, y in zip(a, b, strict=True)]  # noqa: E731
    streak, total = [], []
    for i in range(len(d.rows)):
        z = np.stack([ratio(f("dsh_A", k), f("sh0_A", k))[i] for k in range(4)])
        streak.append(np.where((z > 0).all(axis=0), 1, np.where((z < 0).all(axis=0), -1, 0)))
        total.append(z.sum(axis=0))
    adv = [np.where(n >= 5, v / stocks()["dv"][t], np.nan) for n, v, t in zip(f("n_C"), f("val_C"), d.rows, strict=True)]

    def uncrowded() -> list[np.ndarray]:
        out = []
        for a, m, nw, ex in zip(adv, e, f("new_C"), f("exit_C"), strict=True):
            cut = np.nanquantile(np.where(m, a, np.nan), .8)
            out.append(equal((m & ~((np.nan_to_num(a) >= cut) & (ex > nw))).astype(float)))
        return out

    def block() -> list[np.ndarray]:
        share = [np.where(np.isfinite(x), b / np.maximum(h / x, 1), 0) for b, h, x in zip(f("block_sh"), f("shares_A"), d.io(), strict=True)]
        return [np.where((x >= .05) & (x < .5), x, np.nan) for x in share]

    return {
        "HO01": lambda: [("a best ideas", top(f("best_C"), e)), ("b best ideas few hold", top(ratio(f("best_C"), f("n_A")), e)),
                         ("c best ideas, calm", top(f("best_C"), d.calm))],
        "HO02": lambda: [("a patient consensus tilt", top(f("tilt_P"), e)), ("b patient net additions", top(minus(f("up_P"), f("down_P")), e)),
                         ("c patient consensus, calm", top(f("tilt_P"), d.calm))],
        "HO07": lambda: [("a residual ownership, volatile", top(d.rio(), d.wild)), ("b residual ownership", top(d.rio(), e)),
                         ("c residual ownership, calm", top(d.rio(), d.calm))],
        "HO06": lambda: [("a sold 4 quarters", top([np.where(k == -1, -x, np.nan) for k, x in zip(streak, total, strict=True)], e)),
                         ("b bought 4 quarters", top([np.where(k == 1, x, np.nan) for k, x in zip(streak, total, strict=True)], e))],
        "HO08": lambda: [("a openings at 2%", top(f("open2"), e, floor=0)), ("b openings less exits", top(minus(f("open2"), f("exit2")), e, floor=0))],
        "HO09": lambda: [("a stable owners", top([-x for x in f("owner_churn")], e)), ("b bought by hasty", top(ratio(f("dsh_H"), f("shares_A")), e)),
                         ("c stable owners, calm", top([-x for x in f("owner_churn")], d.calm))],
        "HO05": lambda: [("a most crowded", top(adv, e)), ("b least crowded", top([-x for x in adv], e)), ("c without crowded being sold", uncrowded())],
        "HO04": lambda: [("a breadth of concentrated", top(minus(f("new_C"), f("exit_C")), e)),
                         ("b breadth of all", top(ratio(minus(f("new_A"), f("exit_A")), f("mgrs_A")), e))],
        "HO03": lambda: [("a tilt of good record", top(f("tilt_S"), e)), ("b additions of good record", top(minus(f("up_S"), f("down_S")), e))],
        "HO10": lambda: [("a large owner with conviction", top(block(), e))],
    }


def main() -> None:
    d = Data()
    base(d.rows, d.elig)
    todo = ideas(d)
    for k in sys.argv[1:] or list(todo):
        for name, w in todo[k]():
            screen(k, name, d.rows, w, d.elig)


if __name__ == "__main__":
    main()
