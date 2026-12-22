"""Robustness: double cost, leverage of the low-vol book, rank stability of the 24 variants, 2022+ start-of-selection check."""
from lib import *
import json
src = open(OUT + "/a2_books.py").read().split("B, info, W = {}")[0]; exec(src)
cols = U["core3+dec4"]; J = {}
R2, E = R[cols].copy(), pd.DataFrame(index=R.index, columns=cols, dtype=float)
for c in cols[:3]:
    p, _, _ = ev.load_path(c); R2[c] = p.ret(2.).reindex(R.index).where(R[c].notna()); E[c] = p.long.reindex(R.index)
def two(sid, fs, q=None):
    L = []
    for f in fs:
        d = pd.read_parquet(NL + f) if f.endswith("parquet") else pd.read_csv(NL + f, low_memory=False)
        if q: d = d.query(q)
        if "date" in d: d = d.set_index("date")
        elif not isinstance(d.index, pd.DatetimeIndex): d = d.set_index(d.columns[0])
        d.index = pd.DatetimeIndex(pd.to_datetime(d.index)); d["expo"] = d["long"] if "long" in d else d["exposure"] if "exposure" in d else d["held_BTC"] + d["held_ETH"]; L.append(d[["net_2x", "expo"]])
    d = pd.concat(L); d = d[~d.index.duplicated()].sort_index().reindex(R.index); R2[sid] = d["net_2x"]; E[sid] = d["expo"]
two("xa_trend", ["xa_trend/dev_daily.parquet", "xa_trend/locked_daily.parquet"], "series=='average'")
two("tsy_eom", ["tsy_eom/dev_daily.csv", "tsy_eom/locked_daily.csv"])
two("muni_cef_january", ["muni_cef_january/dev_daily.csv", "muni_cef_january/locked_daily.csv"], "path=='grid_average'")
two("crypto_trend", ["crypto_trend/sleeve_on_sessions.parquet", "crypto_trend/locked/sleeve_on_sessions.parquet"])
WIN = {"dev": (S0, DEV_END), "2022on": (H0, END), "all": (S0, END)}
for how in ("ERC", "EW", "IV"):
    T = targets(R[cols], how); b1 = pf.run_book(R[cols], T, 5.); b2 = pf.run_book(R2[cols], T, 10.); long = (b1["weights"] * E.fillna(0)).sum(axis=1)
    print(how, "base", {w: round(sr(ex(b1["ret"].loc[a:b])), 2) for w, (a, b) in WIN.items()}, "double cost", {w: round(sr(ex(b2["ret"].loc[a:b])), 2) for w, (a, b) in WIN.items()}, "avg long", round(long.loc[S0:].mean(), 2), "avg weights 2022on", b1["weights"].loc[H0:].mean().round(3).to_dict())
    for w, (a, b) in WIN.items(): J[f"{how}_2x_{w}"] = sr(ex(b2["ret"].loc[a:b]))
    if how == "ERC":
        y = ex(b1["ret"].loc[S0:END]); L = .10 / (y.loc[:DEV_END].std() * 252**.5)
        z = L * y - .015 / 252 * (L * long.reindex(y.index) - 1).clip(lower=0); z2 = L * y - .015 / 252 * (L - 1)
        print("lever to 10% dev vol: L", round(L, 2), "max gross", round((L * long).loc[S0:].max(), 2), {w: (round(sr(z.loc[a:b]), 2), round(float(z.loc[a:b].mean() * 252), 3), round(sr(z2.loc[a:b]), 2), round(dd(z.loc[a:b] + rf.loc[a:b]), 3)) for w, (a, b) in WIN.items()})
        J["L"] = L; J["maxgross"] = float((L * long).loc[S0:].max()); [J.update({f"lev_{w}_lt": sr(z.loc[a:b]), f"lev_{w}_bk": sr(z2.loc[a:b])}) for w, (a, b) in WIN.items()]
T = pd.read_csv(OUT + "/t3_books.csv", index_col=0); print("rank corr dev vs 2022on over 24:", T.dev_sr.corr(T.ho_sr, method="spearman"), "mean dev/ho", T.dev_sr.mean(), T.ho_sr.mean()); J["rank"] = float(T.dev_sr.corr(T.ho_sr, method="spearman"))
s = pd.DataFrame({c: [sr(ex(R[c].loc[a:b])) for a, b in WIN.values()] for c in cols}, index=WIN).T; print(s.round(2))
json.dump(J, open(OUT + "/a4.json", "w"), indent=1)
