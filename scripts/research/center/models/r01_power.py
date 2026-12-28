# ruff: noqa: E501, E702
"""models-r01, scouting: what could a comparison of 'choose' against 'average' show?

Second moments only. Every series is demeaned per setting before anything is computed from it and no mean,
Sharpe ratio or sign of a rule's result is printed or stored. The power comes from a wild bootstrap: twelve-month
blocks of the demeaned returns get a random sign, the same for all units, so that dependence between settings, units
and months stays and any real performance is gone; true Sharpe ratios are then planted.
"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "nl" / "data"))
import loaders_xasset as lx  # noqa: E402

LB = [1, 3, 6, 9, 12, 18, 24]
END = "2021-12-31"
MIN_TRAIN = 120  # months a unit must have before its first choice


def french(table):
    import os
    d = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/french/clean" / f"{table}.parquet").reset_index()
    return d.pivot(index="date", columns="series", values="value").sort_index().loc[:END]


def jkp(file, name):
    import os
    d = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/jkp/clean" / f"{file}.parquet")
    d = d.pivot_table(index="date", columns=name, values="ret").sort_index().loc[:END]
    return d


def futures():
    import os
    inst = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies/clean/carver_instruments.parquet")
    out = {}
    full = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies/clean/carver_multiple.parquet")
    for m, d in full.groupby("market"):
        r = lx.roll_safe_returns(d.sort_index()).loc[:END].dropna()
        if len(r) < 2500 or r.index[0] > pd.Timestamp("2000-01-01"):
            continue
        r = r.clip(-.25, .25)
        k = r.resample("ME").count()
        out[m] = ((1 + r).resample("ME").prod() - 1).where(k >= 12)
    cls = inst.set_index("Instrument")["AssetClass"]
    return pd.DataFrame(out), cls


def past(R, lb):
    return np.log1p(R.clip(lower=-.95)).rolling(lb, min_periods=lb).sum()


def rel_strength(R):
    """Top third minus the equal-weight group, one column a look-back."""
    out = {}
    for lb in LB:
        s = past(R, lb).shift(1)
        n = s.notna().sum(axis=1)
        w = s.rank(axis=1, pct=True).gt(2 / 3)
        w = w.div(w.sum(axis=1), axis=0) - s.notna().div(n, axis=0)
        out[lb] = (w * R).sum(axis=1).where(n >= 6)
    return pd.DataFrame(out)


def trend(R):
    """Sign of the past return, each market at equal volatility, mean over the group."""
    vol = R.rolling(36, min_periods=24).std().shift(1)
    out = {}
    for lb in LB:
        p = (np.sign(past(R, lb).shift(1)) / vol * R)
        out[lb] = p.mean(axis=1).where(p.notna().sum(axis=1) >= 1)
    return pd.DataFrame(out)


def units():
    U = {}
    ind = french("49_industry_portfolios__vw_returns_monthly")
    U["RS US industries"] = rel_strength(ind)
    U["TS US industries"] = trend(ind)
    c = jkp("all_countries_mkt_monthly_vw_cap", "location")
    c = c.loc[:, c.notna().sum() >= 240].drop(columns=["usa"], errors="ignore")
    c = c.loc["1986":]
    U["RS countries"] = rel_strength(c)
    U["TS countries"] = trend(c)
    f = jkp("usa_all_factors_monthly_vw_cap", "name")
    f = f.loc["1952":]
    U["RS US factors"] = rel_strength(f)
    U["TS US factors"] = trend(f)
    F, cls = futures()
    grp = cls.reindex(F.columns).replace({"OilGas": "Energy", "Metals": "Metals"})
    print("futures by class", grp.value_counts().to_dict(), F.index.min().date(), file=sys.stderr)
    for g, cols in F.columns.groupby(grp).items():
        if len(cols) >= 3:
            U[f"TS futures {g}"] = trend(F[cols])
        if len(cols) >= 8:
            U[f"RS futures {g}"] = rel_strength(F[cols])
    Z = {}
    for k, d in U.items():
        d = d.dropna()
        if len(d) < MIN_TRAIN + 120:
            continue
        d = d - d.mean()          # the only place where a mean exists; it is removed and never shown
        Z[k] = d / d.std() / np.sqrt(12)   # unit yearly volatility
    return Z


def sims(Z, tau, base, drift, reps=300, seed=1, common=False, mixed=False):
    """Mean over units of the Sharpe difference, per replication, for the ways of choosing."""
    rng = np.random.default_rng(seed)
    idx = pd.date_range(min(d.index[0] for d in Z.values()), END, freq="ME")
    block = np.arange(len(idx)) // 12
    names = ["choice-average", "choice-typical", "rolling10-average", "shrunk-average", "average-typical",
             "persistent variance (split half)", "gain a year per unit of trust",
             "one choice for all units-average", "fixed 12 months-average",
             "fixed 12-average, years outside its study"]
    res = np.zeros((reps, len(names)))
    prep = {}
    for u, d in Z.items():
        X = d.reindex(idx).to_numpy()
        ok = np.where(~np.isnan(X[:, 0]))[0]
        prep[u] = (X[ok[0]:], ok[0], np.linalg.cholesky(np.corrcoef(d.T) + 1e-6 * np.eye(len(LB))))
    for r in range(reps):
        sign = rng.choice([-1.0, 1.0], block[-1] + 1)[block]
        z0 = rng.standard_normal((40, len(LB)))
        per, half, lams, gains, keep = [], [], [], [], []
        on = rng.random(len(prep)) < .5          # mixed: only half of the units have a true spread
        for i, (X, a, Lc) in enumerate(prep.values()):
            T = len(X)
            e = z0 if common else rng.standard_normal((40, len(LB)))
            z = (e @ Lc.T)
            z = z - z.mean(1, keepdims=True)
            z = z / np.sqrt((1 - np.corrcoef(X.T, rowvar=True).mean()) or 1)   # E of the spread = tau
            regime = (np.arange(T) // (12 * drift)) if drift else np.zeros(T, int)
            mu = base + tau * (on[i] if mixed else 1) * z[regime]
            Y = X * sign[a:, None] + mu / 12
            Y = np.nan_to_num(Y)
            keep.append((Y, a))
            cs, cq = np.cumsum(Y, 0), np.cumsum(Y ** 2, 0)
            avg = Y.mean(1)
            starts = np.arange(MIN_TRAIN, T - 11, 12)
            h = T // 2
            d1, d2 = (v.mean(0) / v.std(0) * np.sqrt(12) for v in (Y[:h], Y[h:]))
            half.append(((d1 - d1.mean()) * (d2 - d2.mean())).sum() / (len(LB) - 1))
            c1, c10, sh, av, ty = [], [], [], [], []
            C = np.corrcoef(X.T)
            for s in starts:
                n = s
                m = cs[s - 1] / n
                sr = m / np.sqrt(cq[s - 1] / n - m ** 2) * np.sqrt(12)
                w = np.zeros(len(LB)); w[sr.argmax()] = 1
                m10 = (cs[s - 1] - (cs[s - 121] if s > 120 else 0)) / 120
                s10 = m10 / np.sqrt((cq[s - 1] - (cq[s - 121] if s > 120 else 0)) / 120 - m10 ** 2)
                w10 = np.zeros(len(LB)); w10[s10.argmax()] = 1
                noise = (1 - C.mean()) * len(LB) / (len(LB) - 1) * 12 / n   # sampling variance of the spread
                lam = max(0.0, 1 - noise / max(sr.var(ddof=1), 1e-9))
                y = Y[s:s + 12]
                lams.append(lam); gains.append((y @ w).sum() - avg[s:s + 12].sum())
                c1.append(y @ w); c10.append(y @ w10); av.append(avg[s:s + 12]); ty.append(y)
                sh.append(y @ (lam * w + (1 - lam) / len(LB)))
            def S(v):
                v = np.concatenate(v)
                return v.mean(0) / v.std(0) * np.sqrt(12)
            A = S(av)
            typ = S(ty).mean()
            per.append([S(c1) - A, S(c1) - typ, S(c10) - A, S(sh) - A, A - typ])
        slope = np.polyfit(lams, gains, 1)[0] if np.std(lams) > 0 else 0.0
        # pooled: each January the setting with the best mean Sharpe over all units with enough history
        pool, fix, fixout = [], [], []
        pick = {}
        for t in range(MIN_TRAIN, len(idx) - 11, 12):
            sc = [Y[:t - a].mean(0) / Y[:t - a].std(0) for Y, a in keep if t - a >= MIN_TRAIN]
            if sc:
                pick[t] = int(np.mean(sc, 0).argmax())
        for u, (Y, a) in zip(prep, keep, strict=True):
            p, av = [], []
            for t, k in pick.items():
                if t - a >= MIN_TRAIN:
                    p.append(Y[t - a:t - a + 12, k]); av.append(Y[t - a:t - a + 12].mean(1))
            p, av = np.concatenate(p), np.concatenate(av)
            pool.append((p.mean() / p.std() - av.mean() / av.std()) * np.sqrt(12))
            yr = idx.year[a:]
            lo, hi = (1965, 1989) if u.startswith("RS") else (1985, 2009)
            for m, box in ((yr > 0, fix), ((yr < lo) | (yr > hi), fixout)):
                f, v = Y[m, LB.index(12)], Y[m].mean(1)
                box.append((f.mean() / f.std() - v.mean() / v.std()) * np.sqrt(12))
        res[r] = [*np.mean(per, 0), np.mean(half), slope, np.mean(pool), np.mean(fix), np.mean(fixout)]
    return pd.DataFrame(res, columns=names)


if __name__ == "__main__":
    Z = units()
    rows = []
    D = {}
    for k, d in Z.items():
        C = np.corrcoef(d.T)
        a = d.mean(axis=1)
        a = a / a.std() / np.sqrt(12)
        te = d.sub(a, axis=0)
        D[k] = te
        rows.append((k, d.index[0].year, round(len(d) / 12), C[np.triu_indices(len(LB), 1)].mean(),
                     (te.std() * np.sqrt(12)).mean()))
    t = pd.DataFrame(rows, columns=["unit", "from", "years", "corr of settings", "gap vol, setting v average"])
    print(t.round(2).to_string())
    # effective number of independent units: same setting, same months, correlation of the gaps between units
    ks = list(D)
    M = np.array([[np.mean([D[i][lb].corr(D[j][lb]) for lb in LB]) for j in ks] for i in ks])
    M = np.nan_to_num(M, nan=0.0)
    print("mean correlation of gaps between units", round(M[np.triu_indices(len(ks), 1)].mean(), 3),
          "largest", round(np.sort(M[np.triu_indices(len(ks), 1)])[-3:].mean(), 2),
          "| effective units", round(len(ks) ** 2 / M.sum(), 1), "of", len(ks))
    reps = int(sys.argv[1]) if len(sys.argv) > 1 else 200
    runs = [(0, 0, 0), (.05, 0, 0), (.1, 0, 0), (.15, 0, 0), (.2, 0, 0), (.1, 10, 0), (.2, 10, 0), (.2, 0, 1), (.3, 0, 1)]
    runs = [(*r, 0) for r in runs] + [(.1, 0, 0, 1), (.2, 0, 0, 1), (.1, 10, 0, 1)]
    for tau, drift, mixed, common in runs:
        r = sims(Z, tau, .3, drift, reps, mixed=bool(mixed), common=bool(common))
        print(f"planted spread {tau:.2f}", "same ranking in all units" if common else "", "new every 10 y" if drift else "constant", "in half of the units" if mixed else "")
        for c in r:
            print(f"    {c:42s} mean {r[c].mean():+.4f}  se {r[c].std():.4f}  smallest seen at 80% {2.8 * r[c].std():.4f}")
