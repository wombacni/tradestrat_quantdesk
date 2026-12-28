# ruff: noqa: E501
"""F3: factor momentum long-only, on the long legs of the published portfolios (F3a) and on factor funds (F3b)."""

import numpy as np
import pandas as pd
from lib import CUT, F, X, french, held, jkp, past, report, stats

x = pd.read_excel(F.dataset_dir("jkp") / "raw/factor_details.xlsx").dropna(subset=["abr_jkp", "group"])
group = dict(zip(x["abr_jkp"], x["group"].str.lower(), strict=True))
dirs = jkp("usa_all_factors_monthly_vw_cap").drop_duplicates("name").set_index("name")["direction"]

p = pd.read_parquet(F.dataset_dir("jkp") / "clean/portfolios__usa_all_factors_daily_vw_cap.parquet",
                    columns=["name", "pf", "date", "ret"],
                    filters=[("date", "<=", CUT), ("date", ">=", pd.Timestamp("1962-01-01")), ("pf", "in", [1, 3, 1.0, 3.0])])
p["name"] = p["name"].astype(str)
p = p[p["pf"].astype(int) == np.where(p["name"].map(dirs) > 0, 3, 1)]
legs = p.pivot(index="date", columns="name", values="ret")
del p
rf = F.french_us_factors("daily", "ff3")["rf"].loc[:CUT].reindex(legs.index).fillna(0)
th = legs.T.groupby(legs.columns.map(group)).mean().T.dropna()
m = jkp("usa_mkt_daily_vw_cap")["ret"].reindex(th.index)
print("themes", list(th.columns), "market corr with factor leg mean", round(th.mean(axis=1).corr(m), 3))

PER = {"1964-2021": ("1964", "2021"), "1964-1992": ("1964", "1992"), "1993-2021": ("1993", "2021"),
       "2005-2021": ("2005", "2021"), "2016-2021": ("2016", "2021")}


def book(daily, market, top_n, look, cost, beat=False):
    """Long-only: hold the chosen columns equally; 'beat' takes all that beat the market, else the market."""
    d = daily.copy()
    d["MKT"] = market
    cand = [c for c in d.columns if c != "MKT"]

    def sig():
        q = past(d, look)
        if beat:
            s = q[cand].gt(q["MKT"], axis=0).astype(float)
        else:
            s = q[cand].rank(axis=1, ascending=False).le(top_n).astype(float)
        s["MKT"] = (s.sum(axis=1) == 0).astype(float)
        return s.div(s.sum(axis=1), axis=0).where(q["MKT"].notna())

    w = held(sig, d, "M")[d.columns]
    r = (w * d).sum(axis=1, min_count=1)
    turn = w.diff().abs().sum(axis=1)
    return (r - turn * cost).where(w.notna().all(axis=1)).dropna(), turn.mean() * 252


# total returns: the JKP series are in excess of the T-bill
tot, mt = th.add(rf, axis=0), m + rf
eq = tot.mean(axis=1)
for v, (n, look, beat) in {"V1": (0, 252, True), "V2": (3, 252, False), "V3": (3, 21, False)}.items():
    r, turn = book(tot, mt, n, look, 10e-4, beat)
    print(v, "one-way turnover a year", round(turn / 2, 1))
    report("F3a", f"{v} vs market", r, mt.reindex(r.index), PER)
    report("F3a", f"{v} vs all legs", r, eq.reindex(r.index), PER)
report("F3a", "all legs equal vs market", eq, mt, PER)

# F3b: funds
etf = X.load_etf_panel("adj_close", ["MTUM", "VLUE", "QUAL", "USMV", "IJR", "SPY"], end=str(CUT.date())).dropna()
ret = etf.pct_change().dropna()
funds = ret[["MTUM", "VLUE", "QUAL", "USMV", "IJR"]]
EPER = {"2014-05 to 2021": ("2014-05", "2021"), "2018-2021": ("2018", "2021")}
for v, (n, look, beat) in {"V1": (0, 252, True), "V2": (2, 252, False), "V3": (2, 21, False)}.items():
    r, turn = book(funds, ret["SPY"], n, look, 5e-4, beat)
    r = r["2014-05":]
    print(v, "one-way turnover a year", round(turn / 2, 1))
    report("F3b", f"{v} vs SPY", r, ret["SPY"].reindex(r.index), EPER)
    report("F3b", f"{v} vs equal funds", r, funds.mean(axis=1).reindex(r.index), EPER)
report("F3b", "equal funds vs SPY", funds.mean(axis=1)["2014-05":], ret["SPY"]["2014-05":], EPER)
print({c: round(stats(ret[c]["2014-05":])["ret"], 3) for c in ret})
assert french is not None
