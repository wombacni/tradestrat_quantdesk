# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Sceptic's checks of ev25 (second pass, fixed before the run). The coded rule is unchanged.
1 What the rule is made of: exposure in newsy and other months, where the gain over the market at the same exposure comes
  from, what is left beside a 12-month trend rule (regression on the market and the trend rule).
2 Two placebo calendars: the same rule with 'newsy' shifted by one and by two months (diagnostic, two looks).
3 The paper's own rule (Guo, working paper of 3 Dec 2021, appendix C.1, read in full there): signal = sum of the last four
  newsy-month returns minus its expanding mean, sign turned for newsy months; weight = expanding constrained regression
  coefficient x signal; long and short, about market neutral. Same US data; one look. Weight known at month end; the headline trades at
  the close of the month's first session. Abroad the paper's newsy 'month' is the first TWO months of a quarter, its other
  month the third: the first pass used the US months for Europe, Japan and Asia-Pacific, which is not the paper's test."""
import evlib as e
import newsy2 as n2
import numpy as np
import pandas as pd

A = lambda s: s.mean() * 25200  # noqa: E731
SH = lambda s: s.mean() / s.std() * 252 ** .5  # noqa: E731
r, x, rf, per = n2.r, n2.x, n2.rf, n2.per
ix = r.index
NW = [1, 4, 7, 10]


def rule(months):
    m = n2.m
    nw = m.index.month.isin(months)
    s = m[nw].rolling(4).sum().reindex(m.index).ffill()
    s.index = m.index + 1
    z = (s - s.expanding(60).mean()) / s.expanding(60).std()
    z = z.where(~z.index.month.isin(months), -z).dropna()
    return n2.daily(z.expanding(60).apply(lambda v: (v[:-1] < v[-1]).mean(), raw=True) > 1 / 3)


def net(q, lo="1937", hi="2021", c=5):
    q = q[lo:hi].fillna(0)
    return q * x[lo:hi] - q.diff().abs().fillna(0) * c / 1e4, q


def line(nm, q, lo, hi):
    n, p = net(q, lo, hi)
    a, t, b = e.ols_alpha(n.to_numpy(), x[lo:hi].to_numpy()[:, None])
    fx = n - p.mean() * x[lo:hi]
    s = f"exposure {p.mean():.2f}; excess {A(n):.1f}%/y Sharpe {SH(n):.2f}; minus market at same exposure {A(fx):.1f}%/y t {e.tstat(fx, 20):.2f}; alpha {a*100:.1f}% t {t:.2f}"
    print(nm, lo, hi, s)
    return s


if __name__ == "__main__":
    q = rule(NW)
    assert (q.fillna(0) == n2.rules["newsy rule"].fillna(0)).all()
    n, p = net(q)
    isn = p.index.month.isin(NW)
    gain = (p - p.mean()) * x["1937":]
    print("exposure newsy", p[isn].mean().round(2), "other", p[~isn].mean().round(2))
    print("market excess %/y in newsy", A(x["1937":][isn]), "other", A(x["1937":][~isn]))
    for nm, k in (("newsy", isn), ("other", ~isn)):
        z = x["1937":][k]; o = p[k] == 0
        print(nm, "market bp/day when in", z[~o].mean() * 1e4, "out", z[o].mean() * 1e4, "t", (z[~o].mean() - z[o].mean()) / np.sqrt(z[~o].var() / (~o).sum() + z[o].var() / o.sum()),
              "contribution to gain over same exposure %/y", gain[k].sum() / len(gain) * 25200)
    print("out months by calendar month", (1 - p.groupby(p.index.month).mean()).round(2).to_dict())
    tq = n2.rules["plain 12-month trend"]
    for lo, hi in (("1937", "2021"), ("1937", "1969"), ("1970", "1999"), ("2000", "2021")):
        a_, _ = net(q, lo, hi); b_, _ = net(tq, lo, hi)
        a, t, b = e.ols_alpha(a_.to_numpy(), np.column_stack([x[lo:hi], b_]))
        s = f"alpha on market and 12-month trend rule {a*100:.1f}% t {t:.2f} betas {b.round(2)}"
        print(lo, hi, s); e.log("ev25", "scrutiny: beside the trend rule (same rule)", f"{lo}-{hi}", s)
        e.log("ev25", "scrutiny: against the market at the same exposure (same rule)", f"{lo}-{hi}", line("coded rule", q, lo, hi))
    for sh in (1, 2):
        w = [k + sh for k in NW]
        e.log("ev25", f"scrutiny placebo: newsy months {w}", "1937-2021", line(f"placebo {w}", rule(w), "1937", "2021"))
    # paper's rule
    m = n2.m; ym = (1 + rf).groupby(per).prod() - 1; mx = m - ym

    def paper(m, months, yrs=4, minobs=24):
        nw = m.index.month.isin(months)
        k = yrs * len(months)
        s = m[nw].rolling(k).sum().reindex(m.index).ffill()
        d = s - s.expanding().mean(); d.index = m.index + 1                     # row = month to be forecast
        d = d.where(~d.index.month.isin(months), -d)
        y = m.reindex(d.index) - m.expanding().mean().set_axis(m.index + 1)     # constrained constant
        cov = (y * d).expanding(minobs).sum() / (d ** 2).where(y.notna()).expanding(minobs).sum()
        return (cov.shift(1) * d).dropna()
    w = paper(m, NW, 1)
    pm = (w * mx.reindex(w.index)).dropna()
    s = f"monthly, no cost, no lag: {len(pm)} months, Sharpe {pm.mean()/pm.std()*12**.5:.2f} (paper 0.44 on CRSP 1926-2021)"
    print(s)
    d = n2.daily(w)
    dn = d.dropna()
    lev = x[dn.index].std() / (dn * x[dn.index]).std()                           # the paper's full-sample scaling to market volatility
    for lo, hi in ((str(dn.index[0].year), "2021"), ("1937", "1969"), ("1970", "1999"), ("2000", "2021")):
        p_ = dn[lo:hi] * lev
        g = p_ * x[lo:hi][p_.index[0]:]; n_ = g - p_.diff().abs().fillna(0) * 5e-4
        a, t, b = e.ols_alpha(n_.to_numpy(), x[n_.index].to_numpy()[:, None])
        t_ = f"lag 1, 5 bp, scaled to market volatility: {A(n_):.1f}%/y Sharpe {SH(n_):.2f}; alpha {a*100:.1f}% t {t:.2f} beta {b[0]:.2f}; mean |weight| {p_.abs().mean():.2f}, max {p_.abs().max():.1f}; market Sharpe {SH(x[n_.index]):.2f}"
        print(lo, hi, t_); s += f" | {lo}-{hi} {t_}"
    e.log("ev25", "scrutiny: the paper's own long-short rule on the US data (one look)", "1928-2021", s)
    s = ""
    for nm in ("europe_3_factors", "japan_3_factors", "asia_pacific_ex_japan_3_factors"):
        f = n2.load(nm + "__factors_monthly"); f.index = pd.PeriodIndex(f.index, freq="M")
        tot = f["Mkt-RF"] + f["RF"]
        o = {}
        for lab, mo in (("US months", NW), ("paper: first two months of a quarter", [1, 2, 4, 5, 7, 8, 10, 11])):
            nw = tot.index.month.isin(mo)
            z = tot[nw].rolling(len(mo)).sum().reindex(tot.index).ffill().shift(1)
            k = z.notna(); y = f["Mkt-RF"][k]; z = z[k]; nn = pd.Series(nw, index=tot.index)[k]
            X = np.column_stack([np.ones(len(y)), z, z * nn, nn]).astype(float)
            c = np.linalg.lstsq(X, y, rcond=None)[0]; u = (y - X @ c).to_numpy(); V = np.linalg.inv(X.T @ X); se = np.sqrt(np.diag(V @ ((X * u[:, None]).T @ (X * u[:, None])) @ V))
            o[lab] = f"interaction {c[2]:.3f} t {c[2]/se[2]:.2f}"
        print(nm, o); s += f"{nm} {o['paper: first two months of a quarter']}; "
    e.log("ev25", "scrutiny: abroad with the paper's months (Jan+Feb, Apr+May, ...), its interaction term (paper: negative)", "1991-2021", s)
