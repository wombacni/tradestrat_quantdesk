# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""ev17 follow-up, variants fixed before this run: avoid long Treasuries in the 5 sessions up to and including a 30-year
(10-year) auction, whose day is known a week or more ahead. Cost 5 bp a side (double 10)."""
import evlib as e
import numpy as np
import pandas as pd

a = pd.read_parquet(e.STORE / "ext/calendars/clean/auctions.parquet")
a["auction_date"] = pd.to_datetime(a["auction_date"])
a = a[~a["tips"].astype(bool) & (a["auction_date"] <= e.CUT)]
T = lambda term: a[a["original_term"].astype(str).str.startswith(term)]["auction_date"].drop_duplicates().sort_values()  # noqa: E731
print("30y auctions a year", T("30-Year").dt.year.value_counts().sort_index().to_dict())
z = a[a["original_term"].astype(str).str.startswith("30-Year")]
print("days between announcement and auction", (z["auction_date"] - pd.to_datetime(z["announcement_date"])).dt.days.describe()[["min", "50%"]].to_dict())
gsw = pd.read_parquet(e.STORE / "ext/ust_gsw/clean/total_return_computed.parquet")
print(gsw.head(2))


def fund(tk):
    q = pd.read_parquet(e.STORE / f"daily/{tk}.parquet")
    return (q.set_index("date")["close"] if "date" in q else q["close"]).loc[:"2021-12-31"].astype(float).pct_change().dropna()


def rates():
    x = pd.read_csv(e.STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").iloc[:, 0]
    return x / 100 / 252


def run(name, r, days, pre=5, cost=5, log=True):
    ix = r.index
    s = ix.searchsorted(days)
    s = s[(s >= pre) & (s < len(ix))]
    s = s[ix[s] - days[-len(s):].to_numpy() < np.timedelta64(4, "D")] if len(s) == len(days) else s
    out = np.zeros(len(ix), bool)
    for i in s:
        out[i - pre + 1:i + 1] = True
    me = pd.Series(ix, index=ix).groupby(pd.PeriodIndex(ix, freq="M")).rank(ascending=False).to_numpy() <= 5
    tb = rates().reindex(ix, method="ffill").fillna(0)
    d = lambda f: r[f].mean() * 1e4  # noqa: E731
    t = lambda f, g: (r[f].mean() - r[g].mean()) / np.sqrt(r[f].var() / f.sum() + r[g].var() / g.sum())  # noqa: E731
    pos = pd.Series(~out, index=ix).astype(float)
    tr = pos.diff().abs().fillna(0)
    net = pos * r + (1 - pos) * tb - tr * cost / 1e4
    net2 = net - tr * cost / 1e4
    sh = lambda x: (x - tb).mean() / (x - tb).std() * 252 ** .5  # noqa: E731
    ann = lambda x: ((1 + x).prod() ** (252 / len(x)) - 1) * 100  # noqa: E731
    dd = lambda x: ((1 + x).cumprod() / (1 + x).cumprod().cummax() - 1).min() * 100  # noqa: E731
    diff = net - r
    al, ta, be = e.ols_alpha((net - tb).to_numpy(), (r - tb).to_numpy()[:, None])
    yr = (diff.groupby(ix.year).sum() * 100).round(1)
    txt = (f"{ix[0].date()}..{ix[-1].date()} auctions {len(s)}; pre {d(out):.1f} other {d(~out):.1f} other w/o month end "
           f"{d(~out & ~me):.1f} bp, t {t(out, ~out):.2f} / {t(out, ~out & ~me):.2f}; rule {ann(net):.1f}% Sharpe {sh(net):.2f} dd "
           f"{dd(net):.0f} (2x cost {ann(net2):.1f}% {sh(net2):.2f}) | hold {ann(r):.1f}% {sh(r):.2f} dd {dd(r):.0f}; alpha {al*100:.2f} t {ta:.2f}")
    print("\n", name, txt, "\n   by year", yr.to_dict())
    if log:
        e.log("ev17", name, f"{ix[0].year}-{ix[-1].year}", txt)


g = gsw if "date" not in gsw else gsw.set_index("date")
if "maturity" in g or "years" in g:
    k = "maturity" if "maturity" in g else "years"
    g = g.reset_index().pivot(index="date", columns=k, values=[c for c in g.columns if "ret" in c][0])
g.index = pd.to_datetime(g.index)
c30 = [c for c in g.columns if "30" in str(c)][0]
c10 = [c for c in g.columns if "10" in str(c)][0]
if __name__ == "__main__":
    tlt, ief = fund("TLT"), fund("IEF")
    run("S1 TLT out before 30y auctions", tlt, T("30-Year"))
    run("S1 sub 2002-2011", tlt[:"2011"], T("30-Year"))
    run("S1 sub 2012-2021", tlt["2012":], T("30-Year"))
    run("S3 IEF out before 10y auctions", ief, T("10-Year"))
    run("R1 replication: computed 30y bond before the fund", g[c30].dropna()[:"2002-07-29"], T("30-Year"))
    run("R2 replication: computed 10y bond before the fund", g[c10].dropna()["1980":"2002-07-29"], T("10-Year"))
