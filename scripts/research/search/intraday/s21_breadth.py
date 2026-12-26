# ruff: noqa  (exploratory search code)
"""Checks on N2 A (breadth washout in an uptrend, hold SPY 3 days): idle money at the T-bill rate before BIL, the
plain version (SPY itself under its 10-day mean), overlap with IN24 and the reversal book, price at 15:40, years."""
import s20_days as s
from s20_days import *
from s18_book import daily_proxy, record, in24, boot

f = pd.read_parquet(EXT / "fx_rates/clean/fred.parquet")
f = f.reset_index() if "date" not in f.columns else f
col = "series_id" if "series_id" in f.columns else "series"
tb = f[(f[col] == "DTB3") & (f.date <= CUT)].set_index("date")["value"] / 100 / 252
tb = tb.reindex(s.c.index).ffill().fillna(0)
s.bill = s.r["BIL"].fillna(tb)
s.ex = s.r.sub(s.bill, axis=0)
ex, c = s.ex, s.c


def fig(n, held, g):
    on = held.abs().sum(axis=1) > 0
    o = stats(n, ex.SPY)
    o.update(days_held=int(on.sum()), bp_day_held=round(g.sum() / held.abs().sum().sum() * 1e4, 1), sharpe_2001_09=stats(n[:"2009"])["sharpe"], sharpe_2010_21=stats(n["2010":])["sharpe"])
    return o


S = s.signals()
w, h = S["N2 A"]
n, held, g = run(w, h, 1)
o = fig(n, held, g)
o["years"] = {int(k): round(100 * v.sum(), 1) for k, v in n.groupby(n.index.year)}
log("IN42", "check: N2 A with T-bill (DTB3) before BIL", "2001..2021", o, "check")

up = c.SPY > c.SPY.rolling(200).mean()
plain = spyw((c.SPY < c.SPY.rolling(10).mean()) & up)
n0, h0, g0 = run(plain, 3, 1)
log("IN42", "comparison: SPY itself under its 10-day mean, uptrend, hold 3", "2001..2021", fig(n0, h0, g0), "plain version")
# breadth on the days the plain rule does not fire, and the reverse
below = (c[SEC] < c[SEC].rolling(10).mean()).sum(axis=1)
wide, own = (below >= 8) & up, (c.SPY < c.SPY.rolling(10).mean()) & up
f3 = (ex.SPY.shift(-2) + ex.SPY.shift(-3) + ex.SPY.shift(-4)) / 3           # days t+2..t+4: lag 1
cut = lambda k: f3["2001":"2021"][k.reindex(f3["2001":"2021"].index)]
log("IN42", "check: bp a day after the signal (lag 1), days", "2001..2021",
    {nm: (int(k["2001":"2021"].sum()), round(cut(k).mean() * 1e4, 1)) for nm, k in {"both": wide & own, "SPY under, breadth not washed": own & ~wide, "washed, SPY not under": wide & ~own, "all uptrend days": up}.items()}, "check")

r24, on24 = in24()
r24 = r24.reindex(n.index).fillna(0)
pr, pe = daily_proxy()
rec, ree = record("meanrev_etf_opt_1540")
for nm, b, e, a in (("book proxy 2001-21", pr, pe, "2001"), ("record 1540, 2016-21", rec, ree, "2016-01-04")):
    x = b[a:"2021"]; y = n.reindex(x.index).fillna(0)
    X = np.column_stack([np.ones(len(x)), x, ex.SPY.reindex(x.index).fillna(0)])
    be = np.linalg.lstsq(X, y.values, rcond=None)[0]; u = y.values - X @ be
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (u @ u) / (len(y) - 3))
    comb = (x / x.std() + y / y.std()) / 2
    M = np.column_stack([x, y, comb])
    ci = boot(M, [(2, 0)])
    hy = held.sum(axis=1).reindex(x.index) > 0; bo = e.reindex(x.index) > 0
    log("IN42", f"check: N2 A against {nm}", f"{a}..2021", dict(corr=round(x.corr(y), 2), corr_in24=round(y.corr(r24.reindex(x.index)), 2), share_days_in_book=round((hy & bo).sum() / hy.sum(), 2),
        alpha_over_book_and_spy=round(be[0] * 25200, 2), alpha_t=round(be[0] / se[0], 2), sharpe_book=round(x.mean() / x.std() * 252**.5, 2), sharpe_comb=round(comb.mean() / comb.std() * 252**.5, 2), ci_comb_minus_book=ci[0].tolist()), "check")

# price at 15:40, filled at that close
F = Funds()
p = F.at("15:40")[["SPY", *SEC]]
hist = F.C[["SPY", *SEC]]
dc = etf(("close",), tick=["SPY", *SEC])["close"][["SPY", *SEC]]                                            # split basis, dividends not put back
m9 = dc.rolling(9).sum().shift(1).reindex(F.days)
below = (p < (m9 + p) / 10)[SEC].sum(axis=1)
m199 = dc.SPY.rolling(199).sum().shift(1).reindex(F.days)
sig = (below >= 8) & (p.SPY > (m199 + p.SPY) / 200)
w40 = spyw(sig.reindex(c.index).fillna(False))
n4, h4, g4 = run(w40, 3, 0, "2016-02-01", "2021")
n1, h1, g1 = run(w, 3, 1, "2016-02-01", "2021")
log("IN42", "N2 A, 15:40 price filled at that close", "2016-02..2021-12", fig(n4, h4, g4) | {"same_years_lag1_sharpe": stats(n1)["sharpe"]}, "labelled 15:40 form")

# against the plain version, paired block bootstrap
ci = boot(np.column_stack([n, n0]), [(0, 1)])
log("IN42", "check: N2 A minus the plain version, 95% interval of the Sharpe difference", "2001..2021", dict(ci=ci[0].tolist()), "check")
