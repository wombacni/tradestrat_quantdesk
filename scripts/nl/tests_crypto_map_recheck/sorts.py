"""Independent recomputation and probes of the tests that sort coins (T2, T3, B1, B2, B4, K1b, K2,
K6)."""

from __future__ import annotations

import copy
import sys

import numpy as np
import pandas as pd
from common import (
    UNIT_BLOCK,
    WORK,
    Rows,
    average,
    bootstrap_p,
    by_unit,
    deals_p,
    mean,
    readings,
    tile,
)

BP = 1e4


def fifths(x, use, least=20, group=5):
    t = tile(x, use, 5)
    top, low = t == 4, t == 0
    ok = ((t >= 0).sum(axis=1) >= least) & (top.sum(axis=1) >= group) & (low.sum(axis=1) >= group)
    return top & ok[:, None], low & ok[:, None]


class Case:
    """A cell: rows, first and second group, coins in use, outcome, own past return."""

    def __init__(self, name):
        self.name = name
        fam, level = name.split("_")[:2]
        self.h = {"H24h": 24, "H72h": 72, "H7d": 7, "H28d": 28}[name.split("_")[-1]]
        self.unit_kind = "week" if level == "M" else "month"
        perp = fam == "B4"
        first = "2021-01-01" if perp else "2020-03-01"
        self.r = r = Rows("um" if perp else "spot", 4 if level == "M" else 24, first)
        self.arm = None
        if level == "M":
            self.f, self.later = r.hourly(f"f{self.h}"), r.hourly(f"g{self.h}")
            self.price = r.hourly(f"p{self.h}")
            self.hs = r.hourly("hs")
        else:
            self.f, self.price = self.daily(1)
            self.later = self.daily(2)[0]
            self.hs = r.d["hs"][r.day]
        self.unit = r.units(self.unit_kind)
        self.build(fam, name, level)

    def daily(self, delay):
        d, day = self.r.d, self.r.day
        fill, ok = d["fill"].astype(float), d["fill_ok"]
        n, h = len(fill), self.h
        f = np.full((len(day), fill.shape[1]), np.nan)
        k = day + delay + h < n
        a, b = day[k] + delay, day[k] + delay + h
        p = np.where(ok[a], fill[b] / fill[a] - 1, np.nan)
        f[k] = p
        g = f.copy()
        if self.r.m == "um":
            paid = np.cumsum(np.nan_to_num(d["funding"]), axis=0)
            f[k] = p - (paid[b] - paid[a])
        return f, g

    def lag_level(self, n):
        d, day = self.r.d["level"].astype(float), self.r.day
        out = np.full((len(day), d.shape[1]), np.nan)
        k = day >= n
        out[k] = d[day[k]] / d[day[k] - n] - 1
        return out

    def build(self, fam, name, level):
        """``x``: the signal. ``pick(x, rows)``: the two groups. ``pool``: the coins that the
        readings compare with, as in the run."""
        r, long = self.r, level == "L"
        self.past = self.lag_level(1) if long else r.hourly("past24")
        self.pool, self.pick = r.use, self.outer_fifths
        self.small = r.use & (r.cls == 2) & r.small_years()[:, None]
        if fam == "B4":
            if "funding" in name:
                self.x = r.hourly("fund72")
                self.past = self.lag_level(3) if long else self.past72()
            else:
                self.x = r.hourly("ls_all")
                if "top" in name:
                    with np.errstate(all="ignore"):
                        self.x = r.hourly("ls_top") / self.x
            self.pool = r.use & np.isfinite(self.x)
        elif name.startswith("T2_M_n24h"):
            self.x = self.past
        elif fam in ("B1", "B2"):
            self.pool = r.use.copy()
            z = (r.time >= "2022-07-08") & (r.time < "2023-03-24")
            self.pool[z, r.btc] = False
            if long:
                self.past, self.x = self.lag_level(7), self.week_balance()
            else:
                self.x = r.hourly("imb24")
            if fam == "B2":
                self.fallen = tile(self.past, self.pool, 3) == 0
                self.pick = self.thirds_of_the_fallen
        elif fam == "T3":
            past = self.lag_level(28)
            self.x = past - r.d["beta_btc"][r.day] * past[:, [r.btc]]
            btc = pd.Series(r.d["level"][:, r.btc].astype(float))
            m50 = btc.rolling(50).mean()
            self.arm = np.where(m50.notna(), np.where(btc > m50, 0, 1), -1)[r.day]
        elif fam == "K2":
            self.x, self.pick = self.past, self.three
        elif fam == "K1b":
            large = mean(self.past, r.use & (r.cls == 0))
            q = pd.Series(large).rolling(180 * 6, min_periods=180 * 6)
            self.high = large >= q.quantile(0.8).to_numpy()
            self.x, self.pick = self.past - r.beta * large[:, None], self.latest_fifth
        elif fam == "K6":
            day = self.r.d["level"].astype(float)
            one = np.full(day.shape, np.nan)
            with np.errstate(all="ignore"):
                one[1:] = day[1:] / day[:-1] - 1
            self.x = pd.DataFrame(one).rolling(28).max().to_numpy()[r.day]
            self.pool, self.pick = self.small, self.small_fifths
        self.top, self.low = self.pick(self.x, np.arange(len(r.t)))

    def week_balance(self):
        d, day = self.r.d, self.r.day
        buy, all_ = (pd.DataFrame(d[k]).fillna(0).rolling(7).sum().to_numpy()[day]
                     for k in ("buy", "quote"))
        with np.errstate(all="ignore"):
            return np.where(all_ > 0, 2 * buy / all_ - 1, np.nan)

    def outer_fifths(self, x, k):
        use = (self.pool if self.name[:2] in ("B1",) else self.r.use)[k] & np.isfinite(x)
        return fifths(x, use)

    def small_fifths(self, x, k):
        return fifths(x, self.small[k] & np.isfinite(x), 15, 3)

    def thirds_of_the_fallen(self, x, k):
        t = tile(x, self.pool[k] & self.fallen[k], 3)
        top, low = t == 2, t == 0
        ok = (self.pool[k] & np.isfinite(x)).sum(axis=1) >= 20
        ok &= (top.sum(axis=1) >= 5) & (low.sum(axis=1) >= 5)
        return top & ok[:, None], low & ok[:, None]

    def three(self, x, k):
        use = self.small[k] & np.isfinite(x)
        v = pd.DataFrame(np.where(use, x, np.nan))
        rank = v.rank(axis=1, method="first", ascending="worst" in self.name).to_numpy()
        ok = (use.sum(axis=1) >= 15)[:, None]
        top = (rank <= 3) & ok
        return top, use & ~top & ok

    def latest_fifth(self, x, k):
        """Small coins that lag their beta most while large coins had a top-fifth day."""
        use = self.small[k] & self.high[k][:, None] & np.isfinite(x)
        t = tile(x, use, 5)
        ok = ((t >= 0).sum(axis=1) >= 15) & ((t == 0).sum(axis=1) >= 3)
        top = (t == 0) & ok[:, None]
        return top, use & ~top & ok[:, None]

    def past72(self):
        lev = self.r.hourly("past24").astype(float)
        out = np.full(lev.shape, np.nan)
        t = self.r.t
        at = {v: i for i, v in enumerate(t)}
        a = np.array([at.get(v - 24, -1) for v in t])
        b = np.array([at.get(v - 48, -1) for v in t])
        ok = (a >= 0) & (b >= 0)
        out[ok] = (1 + lev[ok]) * (1 + lev[a[ok]]) * (1 + lev[b[ok]]) - 1
        return out

    # ------------------------------------------------------------------------------ figures
    def gap(self, e, top=None, low=None):
        top, low = self.top if top is None else top, self.low if low is None else low
        return mean(e, top) - mean(e, low)

    def value(self, e, keep=None, top=None, low=None):
        x = self.gap(e, top, low)
        if self.arm is None:
            return average(self.unit, x, keep)
        a, b = (self.arm == k if keep is None else (self.arm == k) & keep for k in (0, 1))
        return average(self.unit, x, a) - average(self.unit, x, b)

    def parts(self, e):
        x = self.gap(e)
        if self.arm is None:
            return [by_unit(self.unit, x)]
        return [by_unit(self.unit, np.where(self.arm == k, x, np.nan)) for k in (0, 1)]


NAMES = {
    "B4": ("eb", "e2"),
    "T2": ("e1", "eb"),
    "T3": ("e1", "eb"),
    "B1": ("eb", "e2"),
    "B2": ("eb", "e2"),
    "K6": ("e1", "eb"),
    "K2": ("e1", "eb"),
    "K1b": ("e1", "eb"),
}


def check(name: str, deals: int = 500) -> dict:
    c = Case(name)
    r = c.r
    e = readings(r, c.f, c.pool, c.past)
    two = NAMES[name.split("_")[0]]
    out = {"cell": name}
    boot, deal = [], []
    for n in two:
        out[n] = c.value(e[n]) * BP
        p, se = bootstrap_p(c.parts(e[n]), UNIT_BLOCK[c.unit_kind])
        boot.append(p)
        out[f"t_{n}"] = c.value(e[n]) / se
        if c.arm is None and deals:
            v, use = e[n].astype(np.float32), c.pool & np.isfinite(e[n])
            deal.append(deals_p(c.unit, c.top, c.low, v, use, r.cls, deals)[1])
    out["p_blocks"] = max(boot)
    out["p_deals"] = max(deal) if deal else np.nan
    main = e[two[0]]
    s = np.sign(out[two[0]])
    # which side it comes from: the better group (held long) and the worse one
    good, bad = (c.top, c.low) if s > 0 else (c.low, c.top)
    ones = np.ones(len(c.unit), bool) if c.arm is None else c.arm == (0 if s > 0 else 1)
    out["better_group_vs_class"] = average(c.unit, mean(e["e1"], good), ones) * BP
    out["worse_group_vs_class"] = average(c.unit, mean(e["e1"], bad), ones) * BP
    out["better_group_raw"] = average(c.unit, mean(e["raw"], good), ones) * BP
    out["worse_group_raw"] = average(c.unit, mean(e["raw"], bad), ones) * BP
    out["trip_cost_spot"] = 2 * (10 + average(c.unit, mean(c.hs, good), ones) * BP)
    # probes
    ep = readings(r, c.price, c.pool, c.past)[two[0]]
    out["price_only"] = c.value(ep) * BP
    out["one_bar_later"] = c.value(readings(r, c.later, c.pool, c.past)[two[0]]) * BP
    out["same_volatility"] = c.value(e["vol"]) * BP
    for g, k in enumerate(("large", "middle", "small")):
        mine = r.cls == g
        out[k] = c.value(main, top=c.top & mine, low=c.low & mine) * BP
    year = r.time.year.to_numpy()
    for y in range(2020, 2025):
        out[f"y{y}"] = c.value(main, keep=year == y) * BP
    # without the best month, without the best 1% of coin-moments (in the direction of the find)
    month = np.asarray(r.time.year * 12 + r.time.month)
    left = {m: c.value(main, keep=month != m) for m in np.unique(month)}
    out["without_best_month"] = min(left.values(), key=lambda v: s * v) * BP
    v = np.concatenate([(s * main)[c.top], (-s * main)[c.low]])
    cut = np.nanquantile(v, 0.99)
    sign = np.where(c.top, s, np.where(c.low, -s, 0))
    with np.errstate(invalid="ignore"):
        out["without_best_1pct"] = c.value(np.where(sign * main > cut, np.nan, main)) * BP
        wide = np.nanquantile(np.abs(main[c.top | c.low]), 0.99)
        out["without_both_1pct"] = c.value(np.where(np.abs(main) > wide, np.nan, main)) * BP
        out["cut_at_both_1pct"] = c.value(np.clip(main, -wide, wide)) * BP
    out["events"] = int(c.top.any(axis=1).sum())
    if name.startswith("K6"):                   # the plan's eb: net of all eligible coins
        out["eb_against_all_coins"] = c.value(c.f - r.beta * mean(c.f, r.use)[:, None]) * BP
    return out | placebos(c, main, out[two[0]] / BP)


def placebos(c: Case, e: np.ndarray, est: float, runs: int = 100) -> dict:
    """The signal moved in time by a random 30 to 700 days; and whole signal histories handed to
    other coins, which keeps how lasting the signal of a coin is. One decision a day is enough."""
    k = np.arange(len(c.unit))
    c = copy.copy(c)
    if c.unit_kind == "week":
        k = np.flatnonzero(c.r.time.hour == 0)
        c.x, c.unit, e = c.x[k], c.unit[k], e[k]
    rng, n = np.random.default_rng(11), len(c.x)
    moved, swapped = [], []
    for _ in range(runs):
        moved.append(np.roll(c.x, int(rng.integers(30, min(700, n - 30))), axis=0))
        moved[-1] = c.value(e, None, *c.pick(moved[-1], k))
        swapped.append(c.value(e, None, *c.pick(c.x[:, rng.permutation(c.x.shape[1])], k)))
    a, b = np.array(moved), np.array(swapped)
    return {
        "moved_mean": a.mean() * BP,
        "moved_sd": a.std() * BP,
        "p_moved": float((1 + (np.abs(a) >= abs(est)).sum()) / (1 + runs)),
        "swapped_mean": b.mean() * BP,
        "swapped_sd": b.std() * BP,
        "p_swapped": float((1 + (np.abs(b) >= abs(est)).sum()) / (1 + runs)),
    }


CELLS = (
    "B4_M_all_ratio_H24h",
    "B4_M_all_ratio_H72h",
    "B4_L_all_ratio_H7d",
    "B4_M_top_over_all_H24h",
    "B4_M_funding_H24h",
    "B4_M_funding_H72h",
    "B4_L_funding_H7d",
    "T3_L_filter_n28d_H7d",
    "K1b_M_H24h",
    "K2_M_best_H24h",
    "K2_M_best_H72h",
    "K2_M_worst_H24h",
    "K2_M_worst_H72h",
    "B1_L_n7d_H28d",
    "B2_M_fallen_n24h_H24h",
    "B2_M_fallen_n24h_H72h",
    "K6_L_lottery_H28d",
    "T2_M_n24h_H24h",
    "B1_M_n24h_H24h",
)

if __name__ == "__main__":
    for cell in sys.argv[1:] or CELLS:
        got = check(cell)
        path = WORK / "sorts.csv"
        old = pd.read_csv(path) if path.exists() else pd.DataFrame()
        if len(old):
            old = old[old["cell"] != cell]
        pd.concat([old, pd.DataFrame([got])]).to_csv(path, index=False)
        print(
            cell,
            {k: round(v, 4) if isinstance(v, float) else v for k, v in got.items()},
            flush=True,
        )
