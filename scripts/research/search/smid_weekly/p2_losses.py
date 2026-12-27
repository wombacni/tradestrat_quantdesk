# ruff: noqa: E501
"""Second pass, step 4: losses of small winners, and the desk's turning-point filter in four tranches (pf_stagger S1) on them.
Form fixed in p2_plan.yaml. Signal to the close of t-1, traded at the close of t, earns from t+1."""

import numpy as np
import pandas as pd
from lib import STORE, blocks, log
from p2_bridge import OUT, fifth, fr
from p2_published import PLAN, REG, cost, load

ANCH = (5, 10, 15, 0)
TURN = pd.read_csv(OUT / "p2_turnover.csv").set_index(["weights", "fifth"])["turnover"]


def dd(r):
    w = np.cumprod(1 + np.asarray(r))
    return float((w / np.maximum.accumulate(np.maximum(w, 1.0)) - 1).min())


def cagr(r, n=252):
    return float(np.exp(np.log1p(np.asarray(r)).mean() * n) - 1)


def exposure(mkt):
    """1 in, 0 out, mean of four tranches decided on sessions 5, 10, 15 and the last of the month."""
    m = (1 + mkt).cumprod()
    sig = 1.0 - ((m / m.shift(252) < 1) & (m / m.shift(21) < 1)).astype(float)
    p = sig.index.to_period("M")
    n = sig.groupby(p).cumcount() + 1
    last = pd.Series(np.append(p[1:] != p[:-1], False), sig.index)
    return sum(sig.shift(1).where(last if k == 0 else n == k).ffill().shift(1).fillna(1.0) for k in ANCH) / 4


def daily(reg, k):
    """Winners, own group (value weights of the month) and market, daily."""
    name = "25_portfolios_me_prior_12_2_daily__vw_returns_daily" if reg == "us" else REG[reg] + "25_portfolios_me_prior_250_20_daily__vw_returns_daily"
    x, c = fr(name), fifth(k)
    p = REG[reg] + "25_portfolios_me_prior_12_2__"
    w = fr(p + "n_firms_monthly")[c] * fr(p + "avg_firm_size_monthly")[c]
    w.index = w.index.to_period("M")
    w = w.reindex(x.index.to_period("M")).set_axis(x.index).where(x[c].notna())
    f = fr("f-f_research_data_factors_daily__factors_daily" if reg == "us" else REG[reg] + "3_factors_daily__factors_daily")
    d = pd.DataFrame({"win": x[c[-1]], "group": (x[c] * w).sum(axis=1) / w.sum(axis=1)})
    return d.dropna(), f["Mkt-RF"] + f["RF"], f["RF"]


def bps(reg, ix, k):
    if reg != "us":
        return np.full(len(ix), cost(reg, "", k) / 1e4)
    y = ix.year
    c = PLAN["cost_bp_a_side"]
    return np.select([y <= 1962, y <= 1993, y <= 2009], [c["1927-1962"][k - 1], c["1963-1993"][k - 1], c["1994-2009"][k - 1]], c["2010-2021"][k - 1]) / 1e4


def table(reg, k, spans):
    d, mkt, rf = daily(reg, k)
    e = exposure(mkt)
    ix = d.index.intersection(e.index)
    ix = ix[ix >= ("1928-11-01" if reg == "us" else "1992-07-01")]
    d, e, m, f = d.loc[ix], e.loc[ix], mkt.loc[ix], rf.loc[ix]
    c = bps(reg, ix, k)
    drag = 2 * TURN["vw", k] * c / 252
    move = e.diff().abs().fillna(0).to_numpy()
    for a, b in spans:
        s = slice(a, b)
        for gross in (True, False):
            z = 0.0 if gross else 1.0
            win = d["win"] - z * drag
            fil = e * win + (1 - e) * f - z * move * c
            gf = e * d["group"] + (1 - e) * f - z * move * c
            mean = e.loc[s].mean()
            con = mean * win + (1 - mean) * f
            r = {"winners": win, "filtered": fil, "constant": con, "group": d["group"], "group filtered": gf, "market": m}
            r = {q: v.loc[s].to_numpy() for q, v in r.items()}
            i = f.loc[s].index
            g = r["filtered"] - r["constant"]
            t = g.mean() * 252 / blocks(g, i, 2000)
            ok = [cagr(r["filtered"]) >= cagr(r[q]) and dd(r["filtered"]) >= dd(r[q]) * 2 / 3 for q in ("market", "group")]
            fig = "; ".join(f"{q} {cagr(v):.1%}, loss {dd(v):.0%}, Sharpe {(v - f.loc[s]).mean() / (v - f.loc[s]).std() * 252 ** 0.5:.2f}" for q, v in r.items())
            log("P2 filter", f"{reg}, fifth {k}, value weighted, {'gross' if gross else 'net'}", f"{i[0].date()} to {i[-1].date()}",
                f"{fig}; mean share {mean:.0%}; filter against constant {g.mean() * 252:+.1%} (t {t:.1f}); owner's measure against market {ok[0]}, group {ok[1]}", "check")


def main():
    t, mkt, _, _ = load("us")
    for k in (1, 2, 3, 5):
        x = t["vw", k].join(mkt.rename("market"))
        parts = []
        for e in PLAN["drawdown"]["episodes"]:
            a, b = e.split(" to ")
            r = (1 + x.loc[a:b]).prod() - 1
            parts.append(f"{a}..{b} {r['win']:+.0%}/{r['group']:+.0%}/{r['market']:+.0%}")
        ls = [f"{a}-2021 {dd(x.loc[str(a):, 'win']):.0%}/{dd(x.loc[str(a):, 'group']):.0%}/{dd(x.loc[str(a):, 'market']):.0%}" for a in (1927, 1963, 1994, 2010)]
        rel = (1 + x["win"]).cumprod() / (1 + x["group"]).cumprod()
        under = (rel / rel.cummax() - 1)
        log("P2 losses", f"us, fifth {k}, winners/own group/market, month ends, value weighted, gross", "1927 to 2021",
            "largest loss " + ", ".join(ls) + "; episodes " + ", ".join(parts) + f"; worst run behind the own group {under.min():.0%} (low {under.idxmin():%Y-%m}), from 1994 {(rel.loc['1994':] / rel.loc['1994':].cummax() - 1).min():.0%}", "check")
        d, _, _ = daily("us", k)
        a = (1 + d).resample("ME").prod() - 1
        z = a["win"] - a["group"]
        y = (x["win"] - x["group"]).reindex(z.index)
        print("daily-formed against monthly-formed advantage", {p: (round(z.loc[p:q].mean() * 1200, 1), round(y.loc[p:q].mean() * 1200, 1)) for p, q in (("1963", "1993"), ("1994", "2009"), ("2010", "2021"))})
    for k in (2, 3, 5):
        table("us", k, [("1928", "2021"), ("1963", "2021"), ("1994", "2021"), ("2010", "2021")])
    for reg in ("europe", "japan", "asia_pacific"):
        table(reg, 2, [("1992", "2021"), ("2010", "2021")])


if __name__ == "__main__":
    assert STORE.is_dir()
    main()
