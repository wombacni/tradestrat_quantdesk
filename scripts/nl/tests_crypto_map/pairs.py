"""Family P: a coin that has moved away from Bitcoin and Ether, or from its twin, on 4-hour closes.

Everything at a close t uses data to t: the two betas (last 60 days), the running sum of the
residual and its z over 20 days, the twin chosen on the first of the month.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from crypto_base import world as wd
from crypto_base.readings import HEADLINE
from crypto_base.settings import CONFIG as BASE
from crypto_base.stats import deals_wanted

from . import measure as ms
from .middle_long import Bench, _against_volatility, _events_plain, _kept
from .settings import CONFIG, C, Cell, bars, minutes

P, Q = C["P"], CONFIG["quiet"]
PER = 6                                                     # 4-hour bars a day


def windows(x: np.ndarray, n: int) -> np.ndarray:
    """Sum over the last n rows (rows before the first count as nothing)."""
    c = np.concatenate([np.zeros((1, *x.shape[1:])), np.cumsum(x, axis=0, dtype=float)])
    rows = np.arange(len(x))
    return c[rows + 1] - c[np.maximum(rows + 1 - n, 0)]


def two_betas(b: Bench) -> tuple[np.ndarray, np.ndarray]:
    """Trailing betas to Bitcoin and Ether on the 4-hour rows."""
    r = wd.ratio(b.b.level[3::4], 1)
    return residuals(r, r[:, b.btc], r[:, b.eth], BASE["beta"]["days"] * PER,
                     BASE["beta"]["least"], True)


def residuals(r: np.ndarray, btc: np.ndarray, eth: np.ndarray, n: int, least: int,
              betas: bool = False):
    """4-hour return less the trailing betas to Bitcoin and Ether, fitted together (``betas``: the
    two betas instead)."""
    ok = np.isfinite(r) & (np.isfinite(btc) & np.isfinite(eth))[:, None]
    y = np.where(ok, r, 0.0).astype(float)
    a = np.where(ok, np.nan_to_num(btc)[:, None], 0.0).astype(float)
    b = np.where(ok, np.nan_to_num(eth)[:, None], 0.0).astype(float)
    m = windows(ok.astype(float), n)
    sa, sb, sy = windows(a, n), windows(b, n), windows(y, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        aa, bb, ab = (windows(p, n) - q / m for p, q in ((a * a, sa * sa), (b * b, sb * sb),
                                                         (a * b, sa * sb)))
        ay, by = windows(a * y, n) - sa * sy / m, windows(b * y, n) - sb * sy / m
        det = aa * bb - ab * ab
        b1, b2 = (ay * bb - by * ab) / det, (by * aa - ay * ab) / det
    good = (m >= least) & np.isfinite(b1) & np.isfinite(b2)
    if betas:
        return np.where(good, b1, np.nan), np.where(good, b2, np.nan)
    return np.where(good & ok, y - b1 * a - b2 * b, np.nan)


def z_of(level: np.ndarray, n: int) -> np.ndarray:
    """Last value less the mean of the last n, over their deviation; NaN with a gap inside."""
    ok = np.isfinite(level)
    first = np.where(ok.any(axis=0), np.argmax(ok, axis=0), 0)
    x = np.where(ok, level - level[first, np.arange(level.shape[1])], 0.0)
    m, s, t = windows(ok.astype(float), n), windows(x, n), windows(x * x, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        sd = np.sqrt(np.maximum(t / n - (s / n) ** 2, 0.0))
        out = (x - s / n) / sd
    return np.where((m == n) & ok & (sd > 1e-9), out, np.nan)


def onset(z: np.ndarray, limit: float) -> np.ndarray:
    """The first close beyond the limit (below it, for a negative one)."""
    with np.errstate(invalid="ignore"):
        beyond = z < limit if limit < 0 else z > limit
        inside = np.isfinite(z) & ~beyond
    out = np.zeros(z.shape, dtype=bool)
    out[1:] = beyond[1:] & inside[:-1]
    return out


def quiet_days(level: np.ndarray) -> np.ndarray:
    """Bitcoin's daily closes: a quiet market on each day (plan, family P)."""
    x = pd.Series(level).astype(float)
    move = np.abs(np.log(x / x.shift(Q["move_days"])))
    vol = np.log(x / x.shift(1)).rolling(Q["vol_days"]).std()
    past = {"min_periods": Q["least"]}
    still = move < move.rolling(Q["past_days"], **past).median()
    wild = vol > vol.rolling(Q["past_days"], **past).quantile(1 - Q["wild_share"])
    known = move.rolling(Q["past_days"], **past).median().notna() & vol.rolling(
        Q["past_days"], **past).median().notna()
    calm = (still & ~wild & known).astype(float)
    return (calm.rolling(Q["of"]).sum() >= Q["at_least"]).to_numpy()


class Spreads:
    """The 4-hour tables of family P. Row q is the close at hour row 4q + 3."""

    def __init__(self, b: Bench):
        self.b = b
        level = b.b.level[3::4]
        r = wd.ratio(level, 1)
        n, least = BASE["beta"]["days"] * PER, BASE["beta"]["least"]
        self.length = P["spread_days"] * PER
        self.res = residuals(r, r[:, b.btc], r[:, b.eth], n, least)
        run = np.where(np.isfinite(self.res), np.cumsum(np.nan_to_num(self.res), axis=0), np.nan)
        self.z = z_of(run, self.length)
        with np.errstate(invalid="ignore", divide="ignore"):
            self.log = np.log(level.astype(float))
        self.at = (b.rows - 3) // 4                         # decisions fall on these rows
        self.others = np.ones(b.b.n, dtype=bool)
        self.others[[b.btc, b.eth]] = False
        self.silence = minutes(P["silence"]) // 240
        self.quiet = quiet_days(b.w.days_of(b.hourly).level[:, b.btc])[b.v.day]

    # ------------------------------------------------------------------ form 1
    def alone(self, end: str) -> tuple[np.ndarray, np.ndarray]:
        hit = onset(self.z, -P["z"] if end == "behind" else P["z"])[self.at]
        return ms.once(hit & self.b.v.use & self.others, self.silence)

    # ------------------------------------------------------------------ form 2
    def months(self) -> list[tuple[int, int]]:
        """(position of the first decision of a month among the decisions, one after its last)."""
        t = self.b.b.times[self.b.rows]
        m = (t.year * 12 + t.month).to_numpy()
        cut = np.r_[0, np.flatnonzero(np.diff(m)) + 1, len(m)]
        return [(int(a), int(z)) for a, z in zip(cut, cut[1:], strict=False)
                if t[a].day == 1]                       # its first decision, midnight or later

    def half_year(self) -> np.ndarray:
        first = self.b.b.times[np.minimum(self.b.b.first, len(self.b.b.times) - 1)]
        return (first.year * 2 + (first.month > 6)).to_numpy()

    def pairs(self, everyone: bool = True, grouped: bool = True) -> dict:
        """Events of every coin against every partner of its size class, month by month, and which
        partner was its twin. ``everyone`` False: twins only. ``grouped`` False: the twin may be any
        coin of the size class, whenever it was listed."""
        born, n, v = self.half_year(), P["twin_days"] * PER, self.b.v
        parts, twins = [], []
        for a, z in self.months():
            cols = np.flatnonzero(v.use[a] & self.others)
            q = self.at[a]
            if q + 1 < n or not len(cols):
                continue
            x = self.res[q + 1 - n: q + 1, cols]
            x = np.where(np.isfinite(x), x, 0.0)
            x = x - x.mean(axis=0)
            sd = np.sqrt((x * x).sum(axis=0))
            corr = (x.T @ x) / np.maximum(np.outer(sd, sd), 1e-30)
            np.fill_diagonal(corr, -1)
            cls = v.cls[a, cols]
            tied = cls[:, None] == cls
            if grouped:
                tied &= born[cols][:, None] == born[cols]
            best = np.argmax(np.where(tied, corr, -1), axis=1)
            twin = np.where(np.where(tied, corr, -1)[np.arange(len(cols)), best]
                            >= P["twin_least"], best, -1)
            for g in range(3):
                mine = np.flatnonzero(cls == g)
                if len(mine) < 2:
                    continue
                if everyone:
                    i, j = (k.ravel() for k in np.meshgrid(mine, mine, indexing="ij"))
                else:
                    i, j = mine, twin[mine]
                keep = (i != j) & (j >= 0) & (twin[i] >= 0)      # coins without a twin sit out
                i, j = i[keep], j[keep]
                if not len(i):
                    continue
                rows = slice(q - self.length, self.at[z - 1] + 1)
                gap = self.log[rows][:, cols[i]] - self.log[rows][:, cols[j]]
                # decisions lost to a standstill leave holes among the 4-hour rows
                hit = onset(z_of(gap, self.length), -P["z"])[self.length:][self.at[a:z] - q]
                hit &= v.use[a:z][:, cols[i]]
                e, k = ms.once(hit, self.silence)
                parts.append(np.column_stack([e + a, cols[i][k], cols[j][k],
                                              np.full(len(k), a), twin[i][k] == j[k]]))
                twins.append(np.column_stack([np.full(len(i), a), cols[i], cols[j],
                                              twin[i] == j]))
        shape = np.zeros((0, 5), dtype=int)
        e = np.concatenate(parts) if parts else shape
        t = np.concatenate(twins) if twins else np.zeros((0, 4), dtype=int)
        return {"events": e.astype(int), "pairs": t.astype(int)}


def random_partners(b: Bench, found: dict, e: np.ndarray, runs: int, seed: int) -> np.ndarray:
    """The estimate, ``runs`` times, when every coin gets a random partner of its class each month
    instead of its twin."""
    ev, pairs, size = found["events"], found["pairs"], b.clock.size
    code = {tuple(p[:3]): k for k, p in enumerate(pairs.tolist())}
    of = np.array([code[a, i, j] for _, i, j, a, _ in ev.tolist()], dtype=int)
    x = e[ev[:, 0], ev[:, 1]].astype(float)
    ok = np.isfinite(x)
    unit = b.clock.unit[ev[:, 0]]
    order = np.argsort(of[ok], kind="stable")
    of, unit, x = of[ok][order], unit[ok][order], x[ok][order]
    first = np.searchsorted(of, np.arange(len(pairs) + 1))
    # pairs of one coin and month lie together
    key = pairs[:, 0] * 100000 + pairs[:, 1]
    by = np.argsort(key, kind="stable")
    _, start, count = np.unique(key[by], return_index=True, return_counts=True)
    rng, got = np.random.default_rng([BASE["seed"], seed]), np.full(runs, np.nan)
    for r in range(runs):
        pick = by[start + (rng.random(len(start)) * count).astype(int)]
        a, n = first[pick], first[pick + 1] - first[pick]
        at = np.repeat(a - np.r_[0, np.cumsum(n)[:-1]], n) + np.arange(n.sum())
        c = np.bincount(unit[at], minlength=size)
        s = np.bincount(unit[at], weights=x[at], minlength=size)
        w = np.minimum(c, BASE["stats"]["events_a_unit"])
        if w.sum():
            got[r] = (s / np.maximum(c, 1) * w).sum() / w.sum()
    got = got[np.isfinite(got)]
    return got


def run(w, cells: list[Cell], keep=False, runs: int = 500, **variant) -> dict[str, ms.Result]:
    """The eight cells of family P, on the spot market."""
    mine = [c for c in cells if c.letter == "P"]
    if not mine or w.spot is None:
        return {}
    b = Bench(w, "spot", "middle", **variant)
    if not len(b.rows) or min(b.btc, b.eth) < 0:
        return {c.name: ms.Result(c, [b.clock.sample() for _ in c.readings]) for c in mine}
    s, v, back = Spreads(b), b.v, bars(P["back"], "middle")
    found = s.pairs()
    twin = found["events"][found["events"][:, 4] == 1]
    out = {}
    for c in mine:
        if c.family == "P1":
            r, k = s.alone(c.of["end"])
        elif c.family == "P2" or c.of["of_kind"] == "twins":
            r, k = twin[:, 0], twin[:, 1]
        else:
            r, k = s.alone("behind")
        arm = np.where(s.quiet[r], 0, 1) if c.family == "P3" else None
        es = [v.reading(x, c.h, back) for x in c.readings]
        got = ms.Result(c, [ms.events(b.clock, r, k, e, v.use, v.cls, arm, seed=i)
                            for i, e in enumerate(es)])
        got.vol = _against_volatility(b.clock, v, r, k, c.h, arm)
        got.beside = _events_plain(b, b.clock, v, r, k, c.h, arm)
        if c.family == "P2":
            for i, e in enumerate(es):
                x = random_partners(b, found, e, deals_wanted() or runs, i)
                got.samples[i].given = (float(x.mean()), float(x.std())) if len(x) else (0.0, 0.0)
                got.samples[i].drawn = x if deals_wanted() else None
        out[c.name] = _kept(got, b, v, r, k, es[0], keep, arm)
    b.forget()
    return out


def beside(w) -> dict:
    """Never counted for a pass: both legs on perpetuals after 10 bp a side, half-spread and funding
    (long the laggard, short its twin, or short Bitcoin and Ether by the betas), and twins without
    the condition of a common half-year. Means over events."""
    out: dict = {}
    b = Bench(w, "spot", "middle")
    if len(b.rows) and min(b.btc, b.eth) >= 0:
        s = Spreads(b)
        for name, grouped in (("twins", True), ("twins_any_listing_date", False)):
            e = s.pairs(False, grouped)["events"]
            for h in P["h"]:
                x = b.v.eb(bars(h, "middle"))[e[:, 0], e[:, 1]]
                out[f"{name}_{h}"] = {"events": int(np.isfinite(x).sum()),
                                      "eb": float(np.nanmean(x)) if len(x) else np.nan}
    if w.um is None:
        return out
    b = Bench(w, "um", "middle")
    if not len(b.rows) or min(b.btc, b.eth) < 0:
        return out
    s, v = Spreads(b), b.v
    e = s.pairs(False)["events"]
    r1, k1 = s.alone("behind")
    b1, b2 = two_betas(b)
    for h in P["h"]:
        n = bars(h, "middle")
        f, cost = v.f(n), 2 * HEADLINE + v.spreads(n)
        x = f[e[:, 0], e[:, 1]] - f[e[:, 0], e[:, 2]] - cost[e[:, 0], e[:, 1]] \
            - cost[e[:, 0], e[:, 2]]
        out[f"two_legs_twins_{h}"] = {"events": int(np.isfinite(x).sum()),
                                      "after_costs": float(np.nanmean(x)) if len(x) else np.nan}
        if len(r1):
            wb, we = b1[s.at[r1], k1], b2[s.at[r1], k1]
            x = f[r1, k1] - wb * f[r1, b.btc] - we * f[r1, b.eth] - cost[r1, k1] \
                - np.abs(wb) * cost[r1, b.btc] - np.abs(we) * cost[r1, b.eth]
            out[f"two_legs_bitcoin_ether_{h}"] = {"events": int(np.isfinite(x).sum()),
                                                  "after_costs": float(np.nanmean(x))}
    return out


def coverage(w) -> dict:
    """Counts only: quiet days by year, coins with a twin on the first of each month."""
    d = w.days_of(w.spot)
    btc = d.col(w.code(BASE["bitcoin"]))
    quiet = quiet_days(d.level[:, btc])
    year = (d.times - pd.Timedelta(days=1)).year
    phases = int((np.diff(quiet.astype(int), prepend=0) == 1).sum())
    return {"quiet_days_by_year": {int(y): int(quiet[year == y].sum()) for y in np.unique(year)},
            "quiet_phases": phases}


__all__ = ["Spreads", "beside", "coverage", "quiet_days", "run"]
