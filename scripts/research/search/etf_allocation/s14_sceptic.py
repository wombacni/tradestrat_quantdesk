# ruff: noqa: E501
"""The sceptic's checks of EA36 (second agent): parts a, b, c. No new form of the rule.

python s14_sceptic.py a b c      data cut at 2021-12-31 in lib.py; lag 1; 5 bp a side."""
import itertools
import sys

import numpy as np
import pandas as pd
from lib import RNG_SEED, alpha_t, cagr, maxdd, rebalance_days, sharpe, simulate, trial
from s06_checks import H, funds, long_proxies
from s08_days import days
from s11_style2 import LG, LV, r, share


def boot(x, b, rf, n=2000, block=63):
    """Paired circular block bootstrap: 95% intervals of the difference in mean return a year and in Sharpe."""
    rng = np.random.default_rng(RNG_SEED)
    a = np.column_stack([x - rf.reindex(x.index), b.reindex(x.index) - rf.reindex(x.index)])
    m, k = len(a), int(np.ceil(len(a) / block))
    R, S = [], []
    for _ in range(n):
        z = a[(rng.integers(0, m, k)[:, None] + np.arange(block)).ravel()[:m] % m]
        R.append((z[:, 0] - z[:, 1]).mean() * 252)
        q = z.mean(0) / z.std(0) * 252**0.5
        S.append(q[0] - q[1])
    return np.percentile(R, [2.5, 97.5]), np.percentile(S, [2.5, 97.5])


def nw(y, X, lags=21):
    """OLS with Newey-West errors: coefficients (constant first, a year) and t values."""
    X = np.column_stack([np.ones(len(y)), X])
    xi = np.linalg.inv(X.T @ X)
    co = xi @ X.T @ y
    u = (y - X @ co)[:, None] * X
    s = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        s += (1 - k / (lags + 1)) * (g + g.T)
    t = co / np.sqrt(np.diag(xi @ s @ xi))
    co[0] *= 252
    return co, t


def sets():
    for lab, (q, f), a, b, st in [("long 1979", long_proxies(), LG, LV, "1979-07-01"), ("funds 2008", funds(), r.IWF, r.IWD, "2008-04-30")]:
        yield lab, q.assign(A=a.reindex(q.index), B=b.reindex(q.index)), f, a, b, st


def weights(q, a, b, look=63, avg=100):
    P = (1 + q[H].fillna(0)).cumprod().where(q[H].notna())
    w = (P / P.shift(look)).rank(axis=1, ascending=False, method="first").le(2).astype(float).where(P.shift(look).notna()) * .2
    s = share(a, b, (avg,)).reindex(q.index)
    w["A"], w["B"] = .6 * s, .6 * (1 - s)
    return w


def book(t, q, f, st, wd=4, **k):
    return simulate(t.where(days(q.index, wd) & t.notna().all(axis=1)).loc[st:], q, f, **k)


if __name__ == "__main__":
    for lab, q, f, a, b, st in sets():
        w = weights(q, a, b)
        x, _, ex = book(w, q, f, st)
        own = ex.loc[x.index[5]:].mean()
        C = lambda d, q=q, w=w: pd.DataFrame(d, index=q.index).reindex(columns=w.columns).fillna(0.0)  # noqa: E731
        fx = {**dict.fromkeys(H, .08), "A": .3, "B": .3}
        if "a" in sys.argv:
            print("==", lab, "average weights held:", own.round(3).to_dict())
            T = {"EA36": w, "style switch, hedges fixed": w.assign(**dict.fromkeys(H, .08)), "hedges rotate, styles half each": w.assign(A=.3, B=.3),
                 "own fixed weights": C(fx), "own average weights": C(own.to_dict()), "60/40 stocks, bonds": pd.DataFrame({"S": .6, "BOND": .4}, index=q.index), "stocks": pd.DataFrame({"S": 1.0}, index=q.index)}
            X = {k: book(t, q, f, st)[0] for k, t in T.items()}
            d = X["EA36"].index
            for v in X.values():
                d = d.intersection(v.index)
            X = {k: v.loc[d] for k, v in X.items()}

            def line(nm, x, b, f=f, lab=lab):
                (r1, r2), (s1, s2) = boot(x, b, f)
                al, t, _ = alpha_t(x, b, f, 21)
                e = (x - b).mean() * 252
                print(f"   {nm:52s} {cagr(x):.1%} SR {sharpe(x, f):.2f} dd {maxdd(x):.0%} | minus {cagr(b):.1%} {sharpe(b, f):.2f} {maxdd(b):.0%}: return {e:+.1%} [{r1:+.1%}, {r2:+.1%}] SR {sharpe(x, f) - sharpe(b, f):+.2f} [{s1:+.2f}, {s2:+.2f}] alpha {al:.1%} t {t:.1f}")
                trial("EA36", f"sceptic {lab}: {nm}", dict(start=str(x.index[0].date()), end=str(x.index[-1].date()), ret=cagr(x), sr=sharpe(x, f), mdd=maxdd(x), b_sr=sharpe(b, f), b_mdd=maxdd(b), alpha=al, t=t), f"return difference {e:+.3f} [{r1:+.3f}, {r2:+.3f}], Sharpe [{s1:+.2f}, {s2:+.2f}]")

            for k in list(T)[1:]:
                line(f"EA36 against {k}", X["EA36"], X[k])
            line("style switch against own fixed", X["style switch, hedges fixed"], X["own fixed weights"])
            line("rotating hedges against own fixed", X["hedges rotate, styles half each"], X["own fixed weights"])
            z = "2009-07-01" if lab.startswith("funds") else "2000-01-01"
            for k in ("own average weights", "own fixed weights", "60/40 stocks, bonds"):
                line(f"from {z[:7]}: against {k}", X["EA36"].loc[z:], X[k].loc[z:])
            hd = w[H] * 2.5
            hx, _, _ = book(hd, q, f, st)
            hb, _, _ = book(pd.DataFrame(.2, index=q.index, columns=H), q, f, st)
            line("the 40% alone (at 100%) against five held", hx, hb.loc[hx.index])
            sx, _, _ = book(w[["A", "B"]] / .6, q, f, st)
            sb, _, _ = book(pd.DataFrame(.5, index=q.index, columns=["A", "B"]), q, f, st)
            line("the switch alone against half and half", sx, sb.loc[sx.index])
        if "b" in sys.argv:
            d = x.index
            P = (1 + q[[*fx]].fillna(0)).cumprod().where(q[[*fx]].notna())
            up = (P / P.shift(252)).gt(P["BIL"] / P["BIL"].shift(252), axis=0).astype(float).where(P.shift(252).notna())
            t = up * pd.Series(fx)
            t["BIL"] = 0.0
            tr, _, _ = simulate(t.where(rebalance_days(q.index, "M") & up.drop(columns="BIL").notna().all(axis=1)), q, f)
            d = d.intersection(tr.index)
            E = q.sub(f, axis=0).reindex(d).fillna(0)
            y = (x - f).reindex(d).to_numpy()
            F = E[["S", "BOND", "USD", "GOLD", "COMM"]].assign(TREND=(tr - f).reindex(d), GMV=(q.A - q.B).reindex(d))
            print("==", lab, d[0].date(), f"plain trend book: SR {sharpe(tr.loc[d], f):.2f} ret {cagr(tr.loc[d]):.1%} dd {maxdd(tr.loc[d]):.0%}, correlation with EA36 {np.corrcoef(y, F.TREND)[0, 1]:.2f}")
            for cols in (["S"], ["S", "BOND", "USD"], ["S", "BOND", "USD", "GOLD", "COMM"], ["S", "BOND", "USD", "TREND"], ["S", "BOND", "USD", "GOLD", "COMM", "GMV", "TREND"]):
                co, t = nw(y, F[cols].to_numpy())
                R2 = 1 - np.var(y - np.column_stack([np.ones(len(y)), F[cols]]) @ np.r_[co[0] / 252, co[1:]]) / np.var(y)
                print(f"   alpha {co[0]:.1%} t {t[0]:.1f} R2 {R2:.2f} | " + " ".join(f"{c} {v:.2f} ({s:.0f})" for c, v, s in zip(cols, co[1:], t[1:], strict=True)))
                trial("EA36", f"sceptic {lab}: on {'+'.join(cols)}", dict(start=str(d[0].date()), end=str(d[-1].date()), alpha=co[0], t=t[0]), "regression, 21 lags")
        if "c" in sys.argv:
            base = {wd: book(C(fx), q, f, st, wd)[0] for wd in range(5)}
            m6 = {wd: book(pd.DataFrame({"S": .6, "BOND": .4}, index=q.index), q, f, st, wd)[0] for wd in range(5)}
            rows = []
            for wd, lk, av in itertools.product(range(5), (42, 63, 84), (50, 100, 150)):
                y, _, _ = book(weights(q, a, b, lk, av), q, f, st, wd)
                al, t, _ = alpha_t(y, base[wd], f, 21)
                a6, t6, _ = alpha_t(y, m6[wd], f, 21)
                rows.append(dict(wd=wd, look=lk, avg=av, ret=cagr(y), sr=sharpe(y, f), mdd=maxdd(y), own=al, t_own=t, d60=sharpe(y, f) - sharpe(m6[wd].reindex(y.index), f), t60=t6))
                trial("EA36", f"sceptic {lab}: weekday {wd}, hedge {lk}, style {av}", dict(start=str(y.index[0].date()), end=str(y.index[-1].date()), ret=cagr(y), sr=sharpe(y, f), mdd=maxdd(y), alpha=al, t=t), "spread, not a search; alpha against own fixed weights")
            z = pd.DataFrame(rows)
            hdl = z[(z.wd == 4) & (z.look == 63) & (z.avg == 100)].iloc[0]
            print("==", lab, "headline", hdl.round(3).to_dict())
            print(z.drop(columns=["wd", "look", "avg"]).describe().loc[["min", "25%", "50%", "75%", "max"]].round(3).to_string())
            print("   headline rank from the top among 45 by Sharpe:", int((z.sr > hdl.sr).sum() + 1), "; by setting:", z.groupby(["look", "avg"]).sr.mean().round(2).to_dict(), "; by weekday:", z.groupby("wd").sr.mean().round(2).to_dict())
