# ruff: noqa: E501
"""Steps 2 and 3: net of costs, and losses with the desk's market filter, in euro. Form fixed in plan.yaml."""

import numpy as np
import pandas as pd
from common import CUT, DAILY, EXT, HERE, PLAN, boot, ecb, fifth, french, log, sorted_books

ANCHORS = (5, 10, 15, 0)
K = PLAN["costs"]
TURN = K["turnover"]


def round_trip(k, level, currency=0, tax=0):
    """Basis points for one unit bought and one unit sold."""
    return 2 * (K["half_spread"][level][k] + K["fee"] + currency) + tax


def net():
    b = sorted_books("europe_")
    out = []
    for k in (2, 3):
        for a, z in (("2010", "2021"), ("2016", "2021")):
            d = (b["vw", k]["win"] - b["vw", k]["group"]).loc[a:z]
            m, t, lo, hi, se = boot(d)
            for g, (cur, tax) in PLAN["groups"].items():
                r = {"fifth": k, "period": f"{a}-{z}", "group": g, "gross": m, "error": se}
                for level in ("central", "high"):
                    c = TURN[k] * round_trip(k, level, cur, tax) / 100
                    r |= {f"cost {level}": c, f"net {level}": m - c, f"slow {level}": PLAN["slower_form"]["gross_factor"] * m - PLAN["slower_form"]["turnover_factor"] * c}
                out.append(r)
                log("EM5", f"Europe fifth {k}, costs of: {g}", f"{a}-{z}", f"gross {m:+.1f} (error {se:.1f}); central cost {r['cost central']:.1f}, net {r['net central']:+.1f}; "
                    f"high cost {r['cost high']:.1f}, net {r['net high']:+.1f}; slower form (literature factors, not computed) {r['slow central']:+.1f}, {r['slow high']:+.1f}")
    d = pd.DataFrame(out)
    d.to_csv(HERE / "net.csv", index=False, float_format="%.3f")
    print(d.round(1).to_string(index=False))


def dd(r):
    w = np.cumprod(1 + np.asarray(r))
    return float((w / np.maximum.accumulate(np.maximum(w, 1.0)) - 1).min())


def cagr(r):
    return float(np.exp(np.log1p(np.asarray(r)).mean() * 252) - 1)


def exposure(mkt):
    """pf_stagger S1, as in smid_weekly/p2_losses.py: 1 in, 0 out, four tranches; signal to t-1, traded at the close of t."""
    m = (1 + mkt).cumprod()
    sig = 1.0 - ((m / m.shift(252) < 1) & (m / m.shift(21) < 1)).astype(float)
    p = sig.index.to_period("M")
    n = sig.groupby(p).cumcount() + 1
    last = pd.Series(np.append(p[1:] != p[:-1], False), sig.index)
    return sum(sig.shift(1).where(last if k == 0 else n == k).ffill().shift(1).fillna(1.0) for k in ANCHORS) / 4


def frame(k):
    """Winners, own group, market in euro and euro cash, daily from February 1999."""
    x, c = french(DAILY), fifth(k)
    w = french("europe_25_portfolios_me_prior_12_2__n_firms_monthly")[c] * french("europe_25_portfolios_me_prior_12_2__avg_firm_size_monthly")[c]
    w.index = w.index.to_period("M")
    w = w.reindex(x.index.to_period("M")).set_axis(x.index).where(x[c].notna())
    f = french("europe_3_factors_daily__factors_daily")
    d = pd.DataFrame({"win": x[c[-1]], "group": (x[c] * w).sum(axis=1) / w.sum(axis=1), "market": f["Mkt-RF"] + f["RF"]}).dropna()
    usd = ecb()["USD"].dropna()
    usd = usd.reindex(usd.index.union(d.index)).ffill().reindex(d.index)
    d = ((1 + d).div(1 + usd.pct_change(fill_method=None), axis=0) - 1).loc["1999-02-01":]
    r = pd.read_parquet(EXT / "fx_rates/clean/fred.parquet")
    r = r[(r["series"] == "IRSTCI01EZM156N") & (r.index <= CUT)]["value"].dropna().sort_index()
    d["cash"] = r.reindex(r.index.union(d.index)).ffill().bfill().reindex(d.index) / 25200
    return d


def books(k, filtered=None):
    d = frame(k)
    e = exposure(d["market"]) if filtered is None else filtered
    old = np.asarray(d.index.year < 2010)
    side = np.where(old, 45 if k == 2 else 20, K["half_spread"]["central"][k]) + K["fee"]
    move = e.diff().abs().fillna(0)
    win = d["win"] - 2 * TURN[k] * side / 1e4 / 252
    fund, mkt = d["group"] - 0.003 / 252, d["market"] - 0.001 / 252
    b = {"winners": win, "winners filtered": e * win + (1 - e) * d["cash"] - move * side / 1e4,
         "small fund": fund, "small fund filtered": e * fund + (1 - e) * d["cash"] - move * 10 / 1e4,
         "market": mkt, "market filtered": e * mkt + (1 - e) * d["cash"] - move * 5 / 1e4}
    return pd.DataFrame(b), e, d["cash"]


def losses():
    for k in (2, 3):
        b, e, cash = books(k)
        for a, z in (("2000", "2021"), ("2010", "2021")):
            x, s, f = b.loc[a:z], e.loc[a:z], cash.loc[a:z]
            q = s.mean()
            x = x.assign(**{f"{n} constant": q * x[n] + (1 - q) * f for n in ("winners", "small fund", "market")})
            st = {n: (cagr(v), dd(v), (v - f).mean() / (v - f).std() * 252**0.5) for n, v in x.items()}
            gain = {}
            for n in ("winners", "small fund", "market"):
                g = (1 + x[f"{n} filtered"] - x[f"{n} constant"]).resample("ME").prod() - 1
                gain[n] = boot(g)[:2]
            ok = {n: [st[n][0] >= st[h][0] and st[n][1] >= st[h][1] * 2 / 3 for h in ("market", "small fund")]
                  for n in ("winners", "winners filtered", "small fund filtered", "market filtered")}
            log("EM6", f"fifth {k}, euro, net, mean share {q:.0%}", f"{x.index[0].date()} to {x.index[-1].date()}",
                "; ".join(f"{n} {v[0]:.1%}, loss {v[1]:.0%}, Sharpe {v[2]:.2f}" for n, v in st.items())
                + "; filter against constant share: " + ", ".join(f"{n} {g[0]:+.1f} (t {g[1]:.1f})" for n, g in gain.items())
                + f"; owner's measure [market, small fund]: {ok}", "screen")
            print(f"\nfifth {k} {a}-{z} share in {q:.0%} moves a year {s.diff().abs().sum() / (len(s) / 252):.1f}")
            print(pd.DataFrame(st, index=["cagr", "loss", "sharpe"]).T.round(3).to_string())
            print("gain", gain, "\n", ok)
        for n, (a, z) in PLAN["losses"]["episodes"].items():
            r = (1 + b.loc[a:z]).prod() - 1
            w = {c: dd(b.loc[a:z, c]) for c in b}
            t = ", ".join(f"{c} {r[c]:+.0%} (worst {w[c]:.0%})" for c in b)
            log("EM6", f"fifth {k}, episode {n}", f"{a} to {z}", t)
            print(n, t)


def ahead():
    """Exposure must not change when later days are cut away."""
    m = frame(2)["market"]
    full = exposure(m)
    for d in ("2003-06-13", "2009-03-09", "2020-03-12"):
        part = exposure(m.loc[:d])
        assert np.allclose(part.iloc[:-1], full.loc[:d].iloc[:-1]), d
    print("look-ahead check passed")


def tax():
    """Yearly return a share book needs before tax to match a fund held 20 years (illustration in plan.yaml)."""
    r, n = 0.08, 20
    fund = (1 + r) ** n
    after = (fund - 0.7 * 0.26375 * (fund - 1)) ** (1 / n) - 1
    need = after / (1 - 0.26375)
    print(f"fund {r:.1%} before tax gives {after:.2%} after; a share book taxed yearly needs {need:.2%}: {100 * (need - r):.1f} points more")
    log("EM7", "tax illustration", "20 years at 8%", f"fund after tax {after:.2%}; share book taxed each year needs {need:.2%} before tax, {100 * (need - r):.1f} points more")


if __name__ == "__main__":
    net()
    ahead()
    losses()
    tax()
