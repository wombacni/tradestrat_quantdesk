# ruff: noqa: E501
"""Round cross_asset-r04: what the gaps could be worth. Three steps, none a return of a rule on real prices:
(1) fit the shape of the gap's moves (bounce, two pulls back, a part that stays) to the design years;
(2) books drawn by lot on real prices, for their swing only (one random series an issuer against all of the issuer's);
(3) a made-up market with that shape: hold the cheapest series, pay the spread, against holding all.

    python r04_chances.py <scratch folder>
"""
from __future__ import annotations

import sys
from math import erf, sqrt
from pathlib import Path

import numpy as np
import pandas as pd
from r04_classes import DESIGN as CLASS_DESIGN
from r04_classes import LAGS, variogram
from r04_preferreds import DESIGN, load, spread
from scipy.optimize import nnls

H = np.array(LAGS, float)
HL = [2, 5, 10, 20, 40, 80, 160]


def fit(v: np.ndarray) -> dict:
    """v in %^2: v(h) = 2 noise + sum 2 s_k (1 - 2^(-h/HL)) + q h, all parts not below zero, relative errors."""
    cols = [np.full(len(H), 2.0)] + [2 * (1 - 0.5 ** (H / k)) for k in HL] + [H]
    a = np.column_stack(cols) / v[:, None]
    x, _ = nnls(a, np.ones(len(H)))
    return {"noise": x[0], "pull": dict(zip(HL, x[1:-1], strict=True)), "stay": x[-1], "miss": float(np.abs(a @ x - 1).max())}


def show(name: str, v: np.ndarray, f: dict) -> None:
    pull = {k: round(float(s), 3) for k, s in f["pull"].items() if s > 1e-4}
    print(f"{name}: noise {sqrt(f['noise']):.2f}%  pulls (half-life: sd %) { {k: round(sqrt(s), 2) for k, s in pull.items()} }  stays {sqrt(f['stay'] * 252):.2f}% a year  worst miss {f['miss']:.0%}")


def market(f: dict, issuers: list[int], years: float, rng, half: bool) -> list[np.ndarray]:
    """Per issuer: true log values of each series against the issuer, and the noise beside it, in %. Each series carries
    half of a pair's variance. half: half of each pull becomes a part that stays."""
    n = int(years * 252) + 260
    out = []
    for m in issuers:
        true = np.cumsum(rng.normal(0, sqrt(f["stay"] / 2), (n, m)), 0)
        for k, s in f["pull"].items():
            if s <= 1e-6:
                continue
            a = 0.5 ** (1 / k)
            part = s / 2 * (0.5 if half else 1)
            e = rng.normal(0, 1, (n, m))
            x = np.empty((n, m))
            x[0] = e[0] * sqrt(part)
            c = sqrt(part * (1 - a * a))
            for i in range(1, n):
                x[i] = a * x[i - 1] + c * e[i]
            true += x
            if half:
                true += np.cumsum(rng.normal(0, sqrt(s / 2 * 0.5 * (1 - a * a)), (n, m)), 0)
        out.append((true, rng.normal(0, sqrt(f["noise"] / 2), (n, m))))
    return out


def book(mk: list, look: int, need: float, cost: float) -> tuple[np.ndarray, float]:
    """Hold the series that is cheapest against its own mean of `look` days; change when another is `need` % cheaper.
    Signal to t-1, filled at t's true price, cost % of the stake a change. Daily lead over all series of the issuer."""
    lead, changes, days = [], 0, 0
    for true, noise in mk:
        seen = true + noise
        c = np.cumsum(np.vstack([np.zeros(seen.shape[1]), seen]), 0)
        n = len(seen)
        dev = np.full(seen.shape, np.nan)
        dev[look:] = seen[look:] - (c[look + 1:] - c[1:n - look + 1]) / look
        r = np.diff(true, axis=0)
        held = 0
        y = np.zeros(n)
        for t in range(260, n - 1):
            s = dev[t - 1]
            best = int(np.argmin(s))
            pay = 0.0
            if s[held] - s[best] > need:
                held, pay = best, cost
                changes += 1
            y[t + 1] = r[t, held] - r[t].mean() - pay
        lead.append(y[261:])
        days += n - 261
    return np.mean(lead, 0), changes / days * 252


def chance(ir: float, years: float) -> int:
    z = ir * sqrt(years) - 1.645
    return round(100 * 0.5 * (1 + erf(z / sqrt(2))))


def main(out: Path) -> None:
    rng = np.random.default_rng(4)
    t, by = load(out)
    t = t[t.kind == "pfd"]
    groups = {c: [n for n in g.ticker if n in by] for c, g in t.groupby("cik")}
    rows, sp = [], []
    for names in groups.values():
        tot = {h: [0.0, 0] for h in LAGS}
        for i in range(len(names)):
            for j in range(i + 1, len(names)):
                x = by[names[i]].join(by[names[j]], suffixes=("_a", "_b"), how="inner")
                x = x[x.index <= DESIGN]
                if len(x) < 63:
                    continue
                thin = pd.concat([x.close_a * x.volume_a, x.close_b * x.volume_b], axis=1).min(axis=1)
                size = thin.rolling(63, min_periods=21).median()
                ok = x.closeunadj_a.between(10, 35) & x.closeunadj_b.between(10, 35) & (size >= 1e5)
                if ok.sum() < 40:
                    continue
                for h, (v, n) in variogram(np.log(x.closeadj_a / x.closeadj_b), ok).items():
                    tot[h][0] += v
                    tot[h][1] += n
        if tot[1][1]:
            rows.append({h: 1e4 * v / n if n else np.nan for h, (v, n) in tot.items()})
        for n in names:
            x = by[n]
            x = x[x.index <= pd.Timestamp("2021-12-31")]
            for y, g in x.groupby(x.index.year):
                u = (g.close * g.volume).median()
                if len(g) > 100 and u >= 1e5 and 10 < g.closeunadj.median() < 35:
                    sp.append((y, u, spread(g)))
    z = pd.DataFrame(rows)
    sp = pd.DataFrame(sp, columns=["y", "u", "s"])
    print("spread estimate of preferreds from 100,000 dollars a day, quartiles in %, by year")
    print((100 * sp.groupby("y").s.quantile([.25, .5, .75]).unstack()).round(2).tail(8).to_string())
    print("issuers in the fit", len(z))
    fits = {}
    for name, v in (("mean issuer", z.mean()), ("middle issuer", z.median()), ("mean without the 10 wildest", z.loc[z[21].rank() <= len(z) - 10].mean())):
        f = fit(v.to_numpy(float))
        show("preferreds, " + name, v.to_numpy(float), f)
        fits[name] = f

    # (2) books drawn by lot, 2015 to 2018, swing only
    sds = []
    ret, use = {}, {}
    for c, names in groups.items():
        cols, oks = {}, {}
        for n in names:
            x = by[n]
            x = x[(x.index >= "2014-10-01") & (x.index <= DESIGN)]
            if len(x) < 80:
                continue
            cols[n] = np.log(x.closeadj).diff().clip(-.3, .3)
            oks[n] = ((x.close * x.volume).rolling(63, min_periods=21).median() >= 1e5) & x.closeunadj.between(10, 35)
        if len(cols) >= 2:
            ret[c], use[c] = pd.DataFrame(cols), pd.DataFrame(oks).astype("boolean").fillna(False).astype(bool)
    count = []
    for draw in range(40):
        leads = []
        for c in ret:
            u = use[c].to_numpy()
            r = np.where(u, ret[c].to_numpy(), np.nan)
            pick = np.argsort(rng.random(r.shape[1]))
            order = r[:, pick]
            ok = u.sum(1) >= 2
            first = np.where(~np.isnan(order), np.arange(order.shape[1])[None, :], 99).min(1)
            got = np.where(first < 99, order[np.arange(len(order)), np.minimum(first, order.shape[1] - 1)], np.nan)
            with np.errstate(all="ignore"):
                m = np.nanmean(np.where(ok[:, None], r, 0.0), axis=1)
            s = pd.Series(np.where(ok, got - m, np.nan), ret[c].index)
            leads.append(s[s.index >= "2015-01-01"])
        w = pd.concat(leads, axis=1, sort=True)
        if draw == 0:
            count = w.notna().sum(axis=1).groupby(w.index.year).median().to_dict()
        b = w.mean(axis=1)
        month = b.groupby(b.index.to_period("M")).sum()
        sds.append(100 * month.std() * sqrt(12))
    print("\nissuers with two or more usable series (100,000 dollars a day), middle day by year:", count)
    print("swing a year of the lead of a book drawn by lot (one series an issuer against all of it), monthly, middle and 90th:", np.round(np.quantile(sds, [.5, .9]), 2))

    # (3) the made-up market
    issuers = [2] * 32 + [3] * 14 + [4] * 8 + [6] * 6
    print("\nmade-up market, 60 issuers, lead over holding all series, % a year; ratio = lead over its swing; swing raised by half for what issuers share")
    for name, f in fits.items():
        for half in (False, True):
            mk = market(f, issuers, 12, rng, half)
            for look, need in ((126, 1.5), (126, 2.5), (126, 4.0)):
                parts = []
                for cost in (0.0, 0.4, 0.8):
                    d, n = book(mk, look, need, cost)
                    mu, sd = d.mean() * 252, d.std() * sqrt(252) * 1.5
                    parts.append(f"cost {cost}: {mu:+.2f} swing {sd:.2f} ratio {mu / sd:+.2f} chance 3y {chance(mu / sd, 3)} 4y {chance(mu / sd, 4)}")
                print(f"{name:28s} {'half' if half else 'full'} change when {need}% cheaper, {n:.1f} changes a year | " + " | ".join(parts))

    # share classes: link of the first year above 0.8, thinner line above 250,000 dollars
    p = pd.read_parquet(out / "r04_class_pairs.parquet")
    p = p[p.use & (p.corr_first > 0.8)]
    s = pd.read_parquet(out / "r04_stocks.parquet")
    s = s[s.ticker.isin(set(p.a) | set(p.b))].copy()
    s["date"] = pd.to_datetime(s.date)
    bt = {k: g.set_index("date").sort_index() for k, g in s.groupby("ticker")}
    rows, year = [], {}
    for r in p.itertuples():
        x = bt[r.a].join(bt[r.b], suffixes=("_a", "_b"), how="inner")
        size = pd.concat([x.close_a * x.volume_a, x.close_b * x.volume_b], axis=1).min(axis=1).rolling(63, min_periods=21).median()
        for y, g in (size >= 2.5e5).groupby(size.index.year):
            year[y] = year.get(y, 0) + int(g.mean() > .5)
        ok = (size >= 2.5e5) & (x.index <= CLASS_DESIGN)
        if ok.sum() < 126:
            continue
        rows.append({h: 1e4 * v / n if n else np.nan for h, (v, n) in variogram(np.log(x.closeadj_a / x.closeadj_b), ok).items()})
    z = pd.DataFrame(rows)
    print("\nshare classes with a first-year link above 0.8 and 250,000 dollars in the thinner line, by year:", dict(sorted(year.items())))
    print("pairs in the fit", len(z))
    for name, v in (("mean pair", z.mean()), ("middle pair", z.median())):
        v = v.to_numpy(float)
        f = fit(v)
        show("classes, " + name, v, f)
        for half in (False, True):
            mk = market(f, [2] * 15, 12, rng, half)
            for need in (1.5, 3.0):
                parts = []
                for cost in (0.0, 0.2, 0.4):
                    d, n = book(mk, 126, need, cost)
                    mu, sd = d.mean() * 252, d.std() * sqrt(252) * 1.2
                    parts.append(f"cost {cost}: {mu:+.2f} swing {sd:.2f} ratio {mu / sd:+.2f} chance 11y {chance(mu / sd, 11)}")
                print(f"{name:12s} {'half' if half else 'full'} change when {need}% cheaper, {n:.1f} changes a year | " + " | ".join(parts))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
