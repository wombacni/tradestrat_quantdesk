# ruff: noqa: E501, B007, B023, UP031
"""How closely each European listing followed its US fund, common history to 2021 (month-end to month-end returns;
daily closes are five and a half hours apart, so daily correlation would measure the clock)."""
import exlib as lib
import pandas as pd

fx = lib.usd_per_eur()


def month(s):
    m = s.groupby(s.index.to_period("M")).last()
    return m.pct_change().dropna()


def cagr(s):
    return (s.iloc[-1] / s.iloc[0]) ** (365.25 / (s.index[-1] - s.index[0]).days) - 1


rows = []
for t, u, ccy in lib.PAIRS:
    p, q, nbad = lib.clean(t, u, ccy)
    if len(p) < 250:
        rows.append(dict(eu=t, us=u, start=p.index[0].date(), note="under a year: not compared", dropped=nbad))
        continue
    f = fx.reindex(p.index.union(fx.index)).ffill().reindex(p.index)
    pe = p if ccy == "hedged" else p / f          # euro view of the European line
    ue = q / f                                     # euro view of the US fund
    a, b = month(p), month(q)
    c, d = month(pe), month(ue)
    rows.append(dict(eu=t, us=u, start=p.index[0].date(), months=len(a), dropped=nbad,
                     corr_own=a.corr(b), eu_own=cagr(p), us_usd=cagr(q), gap_own=cagr(p) - cagr(q),
                     corr_eur=c.corr(d), eu_eur=cagr(pe), us_eur=cagr(ue), gap_eur=cagr(pe) - cagr(ue),
                     te=(a - b).std() * 12 ** 0.5,
                     worst_year=(((1 + a).groupby(a.index.year).prod() - (1 + b).groupby(b.index.year).prod()).abs().max())))
d = pd.DataFrame(rows)
d.to_csv(lib.HERE / "tracking.csv", index=False, float_format="%.4f")
pd.set_option("display.width", 250)
print(d.round(3).to_string(index=False))
for r in rows:
    if "corr_own" in r:
        lib.log_trial("exec_tracking", f"{r['eu']} vs {r['us']}", f"{r['start']}..2021-12-30",
                      f"corr {r['corr_own']:.3f}, gap a year {r['gap_own']:+.4f} own ccy")
a = lib.eu("XEON.DE")
b = lib.us("BIL")
f = fx.reindex(b.index.union(fx.index)).ffill().reindex(b.index)
for lab, s in (("XEON in EUR", a), ("BIL in EUR", b / f), ("BIL in USD", b)):
    s = s.loc["2008-01-02":]
    y = s.groupby(s.index.year).last().pct_change().dropna()
    print(lab, "cagr %.4f" % cagr(s), "worst year %.3f best %.3f" % (y.min(), y.max()))
