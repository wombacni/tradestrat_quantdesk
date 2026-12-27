# ruff: noqa: E501
"""SL2, ev25 country by country with the paper's months abroad (first two of a quarter newsy). Rule as the desk coded it."""

import numpy as np
import pandas as pd
from sl import CUT, EXT, log, ols, tstat

NEWSY = [1, 2, 4, 5, 7, 8, 10, 11]
DEV = set("aus aut bel can che deu dnk esp fin fra gbr grc hkg irl isr ita jpn nld nor nzl prt sgp swe".split())
d = pd.read_parquet(
    EXT / "jkp/clean/all_countries_mkt_monthly_vw_cap.parquet",
    columns=["location", "date", "ret", "n_stocks"],
    filters=[("date", "<=", CUT)],
)
d = d[(d["location"] != "usa") & (d["n_stocks"] >= 30)]
w = d.pivot(index="date", columns="location", values="ret").sort_index()
w.index = w.index.to_period("M")
w = w.loc[:, w.notna().sum() >= 240].where(lambda x: x.abs() < 0.6)


def one(m, months=NEWSY, cost=5e-4):
    m = m.dropna()
    nw = m.index.month.isin(months)
    s = m[nw].rolling(len(months)).sum().reindex(m.index).ffill()
    s.index = m.index + 1
    z = (s - s.expanding(60).mean()) / s.expanding(60).std()
    z = z.where(~z.index.month.isin(months), -z).dropna()
    on = z.expanding(60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True) > 1 / 3
    on = on[z.expanding(60).count() >= 60].astype(float)
    y = m.reindex(on.index)
    k = y.notna()
    on, y, zz = on[k], y[k], z.reindex(on.index)[k]
    net = on * y - on.diff().abs().fillna(0) * cost
    return pd.DataFrame({"net": net, "mkt": y, "on": on, "z": zz})


def tell(cols, tag, months=NEWSY):
    got = {c: one(w[c], months) for c in cols}
    got = {c: g for c, g in got.items() if len(g) >= 120}
    gain = pd.DataFrame({c: g["net"] - g["on"].mean() * g["mkt"] for c, g in got.items()})
    x = gain[gain.notna().sum(axis=1) >= 5].mean(axis=1)
    slope = []
    for g in got.values():
        b, _ = ols(g["mkt"], g["z"].to_numpy()[:, None])
        slope.append(b[1])
    book = pd.DataFrame({c: g["net"] for c, g in got.items()}).reindex(x.index).mean(axis=1)
    mkt = pd.DataFrame({c: g["mkt"] for c, g in got.items()}).reindex(x.index).mean(axis=1)
    v, u = (1 + book).cumprod(), (1 + mkt).cumprod()
    h = x.index < pd.Period("2008-01")
    log(
        "ev25",
        tag,
        f"{x.index[0]} to {x.index[-1]}",
        f"{len(got)} countries, exposure {np.mean([g['on'].mean() for g in got.values()]):.2f}; gain over the same exposure {x.mean() * 12:+.2%} a year (t {tstat(x, 3):.1f}), "
        f"to 2007 {x[h].mean() * 12:+.2%}, from 2008 {x[~h].mean() * 12:+.2%}; positive in {sum(gain.mean() > 0)}; slope above zero in {sum(s > 0 for s in slope)}; "
        f"equal mix over bills: rule {v.iloc[-1] ** (12 / len(v)) - 1:.1%}, loss {(v / v.cummax() - 1).min():.0%}, held {u.iloc[-1] ** (12 / len(u)) - 1:.1%}, {(u / u.cummax() - 1).min():.0%}",
    )
    return gain


g = tell(list(w), "SL2 all countries, paper's months")
tell([c for c in w if c in DEV], "SL2 developed countries, paper's months")
print((g.mean() * 12).sort_values().round(3).to_dict())
