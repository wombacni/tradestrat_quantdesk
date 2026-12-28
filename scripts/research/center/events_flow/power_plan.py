# ruff: noqa  (exploratory research code)
"""Counts and errors for the plan ef_gap_auction: orders chosen on the last price seen by 9:27, four limits (0.75, 1, 1.25, 1.5 ATR), a quarter each.
No return of an event stock: errors come from stand-ins (stocks of the same list and day without a gap), scaled by the unsigned day range. To 2021-12-31."""
import contextlib, io, os, sys
from pathlib import Path
import numpy as np, pandas as pd
sys.path.insert(0, str(Path(__file__).parent)); os.chdir(Path(__file__).resolve().parents[4])
from data_counts_lib import cases_base
K = (.75, 1., 1.25, 1.5)
with contextlib.redirect_stdout(io.StringIO()):
    d, x, days = cases_base()
x = x[x.res.isna()] if "res" in x else x
assert x.date.max() <= pd.Timestamp("2021-12-31")
p = pd.read_parquet(Path(os.environ["QUANTDESK_STORE"]) / "nl_results/center/ef_r01/pre.parquet", columns=["date", "label", "pre_last"])
x = x.merge(p, on=["date", "label"], how="left")
x["g"] = (x.d_open / x.prevc - 1) / x.atr_rel
x["m"] = (x.pre_last / x.prevc - 1) / x.atr_rel
x["rng2"] = (np.log(x.d_high / x.d_low) / x.atr_rel) ** 2
x["ra"] = (x.d_close / x.d_open - 1) / x.atr_rel
x.loc[x.g.abs() >= .5, "ra"] = np.nan   # event stocks: signed move thrown away
x["res0"] = x.ra - x.groupby(["date", "grp"]).ra.transform("mean")
base = x[x.ra.notna()].rng2.median()
pool = x[x.res0.notna()].groupby(["date", "grp"]).res0.apply(lambda v: v.to_numpy()).to_dict()
D = pd.DatetimeIndex(sorted(x.date.unique())); yrs = len(D) / 252
rng = np.random.default_rng(1)
def legs(cap, sel):
    out = {}
    for s in (-1, 1):
        q = x[(s * x.m >= .75 * K[0])] if sel == "seen" else x[s * x.g >= K[0]]
        q = q.assign(r=(s * (q.m if sel == "seen" else q.g)).groupby(q.date).rank(ascending=False, method="first"))
        n_orders = q.groupby("date").size().reindex(D, fill_value=0)
        if cap: q = q[q.r <= cap]
        q = q.assign(w=sum((s * q.g >= k).astype(float) for k in K) / 4)
        out[s] = (q, n_orders)
    return out
def errs(l, draws=20):
    se = {-1: [], 1: [], 0: []}
    ratio = {s: np.sqrt(l[s][0][l[s][0].w > 0].rng2.median() / base) for s in l}
    for _ in range(draws):
        m = {}
        for s in l:
            q = l[s][0]; q = q[q.w > 0]
            z = np.array([rng.choice(pool[(a, b)]) if len(pool.get((a, b), ())) else np.nan for a, b in zip(q.date, q.grp)])
            y = pd.DataFrame({"d": q.date.to_numpy(), "w": q.w.to_numpy(), "y": z * ratio[s] * q.atr_rel.to_numpy() * 1e4}).dropna()
            y["wy"] = y.w * y.y; g = y.groupby("d")[["w", "wy"]].sum(); m[s] = g.wy / g.w
            se[s].append(m[s].std() / np.sqrt(len(m[s])))
        b = pd.concat(m, axis=1).mean(axis=1); se[0].append(b.std() / np.sqrt(len(b)))
    return {k: round(float(np.mean(v)), 1) for k, v in se.items()}, {s: round(float(r), 2) for s, r in ratio.items()}
for sel in ("seen", "open"):
    for cap in (None, 10, 20):
        if sel == "open" and cap: continue
        l = legs(cap, sel); e, r = errs(l)
        print(f"\nchosen by {'9:27 price' if sel == 'seen' else 'the opening itself (not possible, for comparison)'}, cap a side {cap}")
        for s, nm in ((-1, "long"), (1, "short")):
            q, n = l[s]; f = q[q.w > 0]; u = q.groupby("date").w.sum().reindex(D, fill_value=0)
            nn = n if not cap else np.minimum(n, cap)
            print(f"  {nm}: orders a year {nn.sum()/yrs:.0f} (median {nn.median():.0f}, p90 {nn.quantile(.9):.0f}, most {nn.max()}); filled stocks a year {len(f)/yrs:.0f} on {f.date.nunique()/yrs:.0f} days; full positions a day {u.mean():.2f}; "
                  f"with ten places the account is turned {u.mean()*252/10:.0f} times; lists {(f.groupby('grp').size()/len(f)).round(2).to_dict()}; by year {f.groupby(f.date.dt.year).size().to_dict()}; error by day {e[s]} bp, visible 2.8 err {2.8*e[s]:.1f}; range ratio {r[s]}")
        print("  both legs: error", e[0], "visible", round(2.8 * e[0], 1), " one-sided 5% needs", round(1.645 * e[0], 1), "; 80% power at", round(2.49 * e[0], 1))
print("years", round(yrs, 2))
