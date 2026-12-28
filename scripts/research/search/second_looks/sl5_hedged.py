# ruff: noqa: E501
"""SL5, US39 b on published portfolios: calm and cash-profitable thirds with the market sold short, 1953 to June 2017."""

import numpy as np
import pandas as pd
from sl import CUT, EXT, bills, fmt, line, log, ols

d = pd.read_parquet(
    EXT / "jkp/clean/portfolios__usa_all_factors_daily_vw_cap.parquet",
    columns=["name", "pf", "date", "ret"],
    filters=[("name", "in", ["cop_at", "ivol_capm_252d"]), ("date", "<=", CUT)],
)
d["pf"] = d["pf"].astype(float).astype(int)
p = d.pivot_table(index="date", columns=["name", "pf"], values="ret")
m = pd.read_parquet(
    EXT / "jkp/clean/usa_mkt_daily_vw_cap.parquet", columns=["date", "ret"], filters=[("date", "<=", CUT)]
).set_index("date")["ret"]
if p[("ivol_capm_252d", 1)].std() > p[("ivol_capm_252d", 3)].std():
    raise SystemExit("third 1 is not the calm one")
book = (p[("cop_at", 3)] + p[("ivol_capm_252d", 1)]) / 2 - 0.01 / 252  # over T-bills, 1% a year for turnover
x = pd.concat([book, m], axis=1, keys=["b", "m"]).dropna()
rf = bills(x.index)
beta = x["b"].rolling(252).cov(x["m"]) / x["m"].rolling(252).var()
last = x.index.to_series().groupby(x.index.to_period("M")).transform("max") == x.index
use = beta.where(last).ffill().shift(2)
h = x["b"] - use * x["m"] - use * 0.005 / 252 - use.diff().abs().fillna(0) * 2e-4
t = pd.read_parquet(EXT / "ust_gsw/clean/total_return_computed.parquet").reset_index()
t = t[(t["maturity"] == 10) & (t["date"] <= CUT)].set_index("date")["ret"]
ten = (t.reindex(x.index) - rf).dropna()
month = lambda s: (1 + s).groupby(s.index.to_period("M")).prod() - 1  # noqa: E731


def tell(tag, a, b):
    q, k = h.loc[a:b].dropna(), x["m"].loc[a:b]
    k = k.reindex(q.index)
    c, tt = ols(q.to_numpy(), k.to_numpy()[:, None], 21)
    mq, mk = month(q), month(k)
    bad = mk < -0.05
    y = ten.reindex(q.index)
    mix = {n: line((v + k) / 2) for n, v in {"book": q, "bills": 0 * q}.items()}
    extra = ""
    if y.notna().mean() > 0.95:
        y = y.fillna(0)
        extra = f"; 10-year Treasuries {fmt(line(y))}, in the bad months {month(y)[bad].mean():+.1%}, half with market {fmt(line((y + k) / 2))}"
    log(
        "US39 b",
        tag,
        f"{q.index[0].date()} to {q.index[-1].date()}",
        f"over bills {fmt(line(q))}, alpha {c[0] * 252:+.1%} (t {tt[0]:.1f}), beta {c[1]:.2f}, corr {mq.corr(mk):.2f}, beta sold {use.loc[a:b].mean():.2f}; "
        f"months with the market under -5% (n {bad.sum()}): {mq[bad].mean():+.1%}; half with market {fmt(mix['book'])}, with bills {fmt(mix['bills'])}, market {fmt(line(k))}{extra}",
    )
    return q


tell("SL5 published thirds, hedged", "1953-01-01", "2017-06-30")
for a, b in (("1953-01-01", "1971-12-31"), ("1972-01-01", "1989-12-31"), ("1990-01-01", "2004-12-31"), ("2005-01-01", "2017-06-30")):
    tell("SL5 by period", a, b)
tell("SL5 years of the first find", "2017-07-01", "2021-12-31")
q = h.dropna()
for n, a, b in (("1973-74", "1973-01-11", "1974-10-03"), ("Oct 1987", "1987-10-01", "1987-10-30"), ("2000-02", "2000-03-24", "2002-10-09"), ("2007-09", "2007-10-09", "2009-03-09"), ("rebound 2009", "2009-03-10", "2009-12-31"), ("1999", "1999-01-01", "2000-03-23")):
    print(n, f"book {np.prod(1 + q.loc[a:b]) - 1:+.1%} market {np.prod(1 + x['m'].loc[a:b]) - 1:+.1%}")
