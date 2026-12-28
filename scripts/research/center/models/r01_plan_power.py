# ruff: noqa: E501, E702
"""models-r01, planning of ml_setting_persistence: which measure of a lasting ranking can the sample decide?

Second moments only, as in r01_power.py: every setting's series is demeaned when it is built, no mean is printed or
stored. Yearly blocks of the demeaned returns get a random sign common to all units; true Sharpe ratios are planted.
Differences to r01_power.py: one market once (no mini and micro contracts beside the full one), signal on the close before
the fill day, costs, every setting at equal risk by its own past volatility, and a planted spread that is exact in
the sample instead of on average.
"""
import os
import sys
import warnings
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[3] / "nl" / "data"))
import loaders_xasset as lx  # noqa: E402

warnings.filterwarnings("ignore")
S = Path(os.environ["QUANTDESK_STORE"]) / "ext"
LB = [1, 3, 6, 9, 12, 18, 24]
K = len(LB)
END = "2021-12-31"
FUT = {"Ags": "OJ SOYOIL SUGAR11 COTTON2 COCOA OATIES SOYMEAL LIVECOW CORN WHEAT LEANHOG FEEDCOW CANOLA SOYBEAN RICE REDWHEAT MILK",
       "Metals": "SILVER PLAT GOLD PALLAD COPPER", "Energy": "HEATOIL GASOILINE GASOIL CRUDE_W BRENT_W GAS_US",
       "FX": "CAD CHF GBP JPY AUD MXP BRE ZAR EUR", "Bond": "US20 US10 US5 GILT EURIBOR CAD10",
       "Equity": "SP500 FTSE100 HANG IBEX FTSE250 NASDAQ"}
DEV = "aus aut bel can che deu dnk esp fin fra gbr hkg irl ita jpn nld nor nzl prt sgp swe".split()


def periods(r):
    """Daily returns to (return from fill to fill, index at the close before the fill day), by month."""
    r = r.loc[:END]
    idx = (1 + r.fillna(0)).cumprod().where(r.notna().cumsum() > 0)
    seen = r.notna().rolling(25, min_periods=1).sum() > 5
    idx = idx.where(seen)
    last = pd.Series(r.index, r.index).groupby(r.index.to_period("M")).last()
    pos = r.index.get_indexer(last)
    fill = idx.iloc[pos].set_axis(last.index)
    sig = idx.iloc[np.maximum(pos - 1, 0)].set_axis(last.index)
    return fill / fill.shift(1) - 1, sig


def book(kind, r, bps):
    """Net return per setting at equal risk; one row a month."""
    ret, sig = periods(r)
    mvol = ret.rolling(36, min_periods=24).std().shift(1)
    out = {}
    for lb in LB:
        past = sig / sig.shift(lb) - 1
        if kind == "RS":
            ok = past.notna()
            n = ok.sum(axis=1)
            w = past.rank(axis=1, pct=True).gt(2 / 3)
            w = w.div(w.sum(axis=1), axis=0) - ok.div(n, axis=0)
            w = w.where(n >= 6)
        else:
            w = np.sign(past) / mvol
            w = w.div(w.notna().sum(axis=1), axis=0)
        w = w.replace([np.inf, -np.inf], np.nan)
        live = w.notna().any(axis=1)
        w = w.fillna(0)
        nxt = ret.shift(-1).fillna(0)
        gross = (w * nxt).sum(axis=1)
        drift = (w * (1 + nxt)).shift(1).fillna(0)
        cost = ((w - drift).abs() * bps / 1e4).sum(axis=1)
        x = (gross - cost).where(live)
        x.index = x.index + 1                                   # the month in which it is earned
        v = x.rolling(36, min_periods=24).std().shift(2) * np.sqrt(12)
        out[lb] = x / v
    return pd.DataFrame(out).loc[:pd.Period(END, "M")].dropna()


def units():
    f = pd.read_parquet(S / "french/clean/49_industry_portfolios_daily__vw_returns_daily.parquet").reset_index()
    f = f.pivot(index="date", columns="series", values="value")
    ff = pd.read_parquet(S / "french/clean/f-f_research_data_factors_daily__factors_daily.parquet").reset_index()
    rf = ff[ff.series.eq("RF")].set_index("date")["value"].reindex(f.index).ffill().fillna(0)
    U = {"RS industries": book("RS", f, 5), "TS industries": book("TS", f.sub(rf, axis=0), 5)}
    c = pd.read_parquet(S / "jkp/clean/all_countries_mkt_daily_vw_cap.parquet")
    c = c[c.location.isin(DEV) & (c.n_stocks >= 20)].pivot_table(index="date", columns="location", values="ret").loc["1986":]
    c = c[c.index.dayofweek < 5].clip(-.25, .25)
    c = c.loc[:, c.loc[:END].notna().sum() > 2500]
    U["RS countries"], U["TS countries"] = book("RS", c, 5), book("TS", c, 5)
    j = pd.read_parquet(S / "jkp/clean/usa_all_factors_daily_vw_cap.parquet", columns=["name", "date", "ret"])
    j = j.pivot_table(index="date", columns="name", values="ret").loc["1950":]
    U["RS factors"], U["TS factors"] = book("RS", j, 5), book("TS", j, 5)
    full = pd.read_parquet(S / "futures_proxies/clean/carver_multiple.parquet")
    R = {}
    for m in " ".join(FUT.values()).split():
        x = lx.roll_safe_returns(full[full.market.eq(m)].sort_index()).loc[:END]
        R[m] = x[~x.index.duplicated()].clip(-.25, .25)
    R = pd.DataFrame(R)
    R = R[R.index.dayofweek < 5]
    for g, m in FUT.items():
        U[f"TS futures {g}"] = book("TS", R[m.split()], 2 if g in ("FX", "Bond") else 5)
    U["RS futures commodities"] = book("RS", R[" ".join(FUT[g] for g in ("Ags", "Metals", "Energy")).split()], 5)
    U["RS futures FX"] = book("RS", R[FUT["FX"].split()], 2)
    Z = {}
    for k, d in U.items():
        n = len(d) // 12
        d = d.iloc[len(d) - 12 * n:]                            # whole calendar years, ending 2021
        d = d - d.mean()                                        # the mean ends here
        Z[k] = d / d.std() / np.sqrt(12)
    return Z


class Sim:
    """Yearly blocks. X[u] = years x settings, demeaned; first[u] = calendar position of its first year."""

    def __init__(self, Z, base=.3):
        self.names = list(Z)
        self.X = [d.to_numpy().reshape(-1, 12, K).sum(1) for d in Z.values()]
        self.C = [np.corrcoef(d.T) for d in Z.values()]
        self.Y = max(len(x) for x in self.X)
        self.rho = [c.mean() for c in self.C]
        self.smooth = float(np.mean([base * (1 / np.sqrt(r) - 1) for r in self.rho]))
        self.L = [np.linalg.cholesky(c + 1e-6 * np.eye(K)) for c in self.C]
        self.Lm = np.linalg.cholesky(np.mean(self.C, 0) + 1e-6 * np.eye(K))

    def truth(self, rng, R, tau, length, shared):
        """True deviations, R x years x settings per unit; the realised mean spread is exactly tau."""
        out = []
        n = self.Y // max(length, 1) + 3 if length else 1
        zs = rng.standard_normal((R, n, K)) @ self.Lm.T
        ph = rng.integers(0, length, R) if length else np.zeros(R, int)
        for u, x in enumerate(self.X):
            z = zs if shared else rng.standard_normal((R, n, K)) @ self.L[u].T
            p = ph if shared else (rng.integers(0, length, R) if length else ph)
            z = z - z.mean(2, keepdims=True)
            cal = np.arange(self.Y - len(x), self.Y)
            reg = ((cal[None] + p[:, None]) // length) if length else np.zeros((R, len(cal)), int)
            out.append(np.take_along_axis(z, reg[..., None], 1))
        ms = np.mean([(z ** 2).sum(2).mean(1) / (K - 1) for z in out], 0)
        return [tau * z / np.sqrt(ms)[:, None, None] for z in out]

    def run(self, R, tau=0., length=0, shared=False, seed=1, drop=()):
        rng = np.random.default_rng(seed)
        s = rng.choice([-1., 1.], (R, self.Y))
        T = self.truth(rng, R, tau, length, shared)
        use = [u for u, n in enumerate(self.names) if not any(d in n for d in drop)]
        res = {}
        acc = {}
        for u in use:
            x = self.X[u]; n = len(x)
            D = x[None] * s[:, self.Y - n:, None] + T[u]
            info = D - D.mean(2, keepdims=True)
            G = np.einsum("ryk,rzk->ryz", info, info) / (K - 1)
            dist = np.abs(np.subtract.outer(np.arange(n), np.arange(n)))
            h = n // 2
            acc.setdefault("split half", []).append((G[:, :h, h:].mean((1, 2)), n))
            for m in (3, 5, 10, 15, 20, 99):
                w = (dist >= 1) & (dist <= m)
                acc.setdefault(f"pairs 1-{m}", []).append((G[:, w].mean(1), n))
            for a in (5, 10):
                b = n // a
                B = info[:, n - a * b:].reshape(R, b, a, K).mean(2)
                acc.setdefault(f"blocks of {a}, next", []).append(((B[:, 1:] * B[:, :-1]).sum(2).mean(1) / (K - 1), n))
            cs = np.concatenate([np.zeros((R, 1, K)), np.cumsum(D, 1)], 1)
            t = np.arange(10, n)
            for name, past in (("info all past", cs[:, t]), ("info last 10", cs[:, t] - cs[:, t - 10])):
                pick = past.argmax(2)
                acc.setdefault(name, []).append((np.take_along_axis(info[:, t], pick[..., None], 2)[..., 0].mean(1), n))
        for k, v in acc.items():
            a = np.array([q[0] for q in v]); w = np.array([q[1] for q in v], float)
            res[k] = a.mean(0)
            if "info" not in k:
                res[k + " *y"] = (a * w[:, None]).sum(0) / w.sum()
        return pd.DataFrame(res)


TRUTHS = [("constant, own", 0, False), ("constant, shared", 0, True), ("20 years, own", 20, False), ("20 years, shared", 20, True),
          ("10 years, own", 10, False), ("10 years, shared", 10, True), ("5 years, own", 5, False)]

if __name__ == "__main__":
    Z = units()
    M = Sim(Z)
    for k, d in Z.items():
        print(f"{k:26s} {d.index[0].year} {len(d) // 12:3d} years, corr of settings {np.corrcoef(d.T)[np.triu_indices(K, 1)].mean():.2f}")
    R = 1500
    null = M.run(R, seed=5)
    print("smoothing at 0.3:", round(M.smooth, 3), "| noise of info:", null[["info all past", "info last 10"]].std().round(3).to_dict())
    grid = np.array([0, .04, .07, .1, .13, .16, .2, .25, .3, .4])
    stats = [f"pairs 1-{m} *y" for m in (3, 5, 10, 15, 99)]
    runs = {(n, t): M.run(R, t, le, sh, seed=11 + i) for i, (n, le, sh) in enumerate(TRUTHS) for t in grid}
    for chooser in ("info last 10", "info all past"):
        be = {}
        for n, _, _ in TRUTHS:
            g = np.maximum.accumulate([runs[n, t][chooser].mean() for t in grid])
            be[n] = float(np.interp(M.smooth, g, grid)) if g[-1] > M.smooth else np.nan
        print("\nchooser", chooser, "break-even spread", {k: round(v, 3) for k, v in be.items()})
        for c in stats:
            print(f"  {c:14s} mean of the measure at break-even x1000", {n: round(1000 * float(np.interp(be[n], grid, [runs[n, t][c].mean() for t in grid])), 1) for n in be if be[n] == be[n]})
