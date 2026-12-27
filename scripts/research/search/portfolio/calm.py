# ruff: noqa: E501
"""pf_calm: a calm half that is not bonds. Momentum half = N5 and S5 half each with the monthly turning-point filter
(the two-part book as screened); calm half = one sleeve, halves reset at month ends, 5 bp. Three sleeves fixed before
the first look (26 Dec 2026), each the whole calm half:
  gold        GLD, held
  goldtrend   GLD held only while its own 12-month return beats the T-bill's (the trend rule on gold)
  trend5      SPY, EFA, VNQ, GLD, DBC, a fifth each; held while its 12-month total return beats the T-bill's,
              else that fifth in T-bills; decided on the last session of the month on data to t-1, traded at its close
  tbill       T-bills only (the yardstick every sleeve has to beat)
Low-volatility equity and managed-futures funds are dropped at idea stage: none existed in 2008 (SPLV 2011, USMV 2011,
WTMF 2011, DBMF 2019). The existing calm half (rb_core and xa_trend, to 2018) beside. Development only (funds end 2021-12-31)."""

import check_turn as ct
import lib
import numpy as np
import pandas as pd
import screen_risk as sr
from stagger import filtered, mix

SLOTS = ("SPY", "EFA", "VNQ", "GLD", "DBC")


def trend(syms, days, bps=5):
    R = pd.concat([lib.fund(s) for s in syms], axis=1, sort=True)
    rfa = lib.tbill(R.index)
    cash = (1 + rfa).cumprod()
    W = {}
    for s in syms:
        p = (1 + R[s]).cumprod()
        sig = ((p / p.shift(252)) > (cash / cash.shift(252))).astype(float)
        W[s] = sr.monthly(sig, 0.0) / len(syms)
    W = pd.DataFrame(W)
    r = (W * R).sum(axis=1) + (1 - W.sum(axis=1)) * rfa - W.diff().abs().sum(axis=1) * bps / 1e4
    return r.reindex(days), W.reindex(days)


def main():
    pd.set_option("display.width", 250)
    n5, s5 = lib.load("ndx5"), lib.load("sp5")
    half = pd.concat([n5, s5], axis=1, sort=True).loc["2008-03-03":"2021-12-31"].mean(axis=1)
    days = half.index
    rf = lib.tbill(days)
    e = sr.monthly(ct.turn(lib.fund("SPY"), "turn_out"), 1.0)
    mom = filtered(half, rf, e, 5)
    S = {
        "existing (rb_core, xa_trend)": pd.concat([lib.load("rb_core"), lib.load("xa_trend")], axis=1, sort=True).mean(axis=1).reindex(days).loc[:"2018-12-31"],
        "tbill": rf,
        "gold": lib.fund("GLD").reindex(days),
        "goldtrend": trend(["GLD"], days)[0],
        "trend5": trend(SLOTS, days)[0],
    }
    spy = lib.fund("SPY").reindex(days)
    stretches = {
        "2008 (from Mar)": ("2008-03-03", "2008-12-31"), "2011": ("2011-01-01", "2011-12-31"), "2015-16": ("2015-01-01", "2016-12-31"),
        "2018": ("2018-01-01", "2018-12-31"), "2020": ("2020-01-01", "2020-12-31"), "2008-18": ("2008-03-03", "2018-12-31"),
        "2008-21": ("2008-03-03", "2021-12-31"),
    }
    books = {k: mix(mom, v.dropna()) for k, v in S.items()}
    rows = []
    for name, book in books.items():
        v = S[name].dropna()
        for lab, (a, z) in stretches.items():
            if pd.Timestamp(z) > v.index[-1] + pd.Timedelta(days=10):
                continue
            r, m, f, x = book.loc[a:z], mom.loc[a:z], rf.loc[a:z], v.loc[a:z]
            rows.append({
                "sleeve": name, "stretch": lab, "book return": (1 + r).prod() - 1, "book loss": lib.max_dd(r),
                "cagr": lib.cagr(r), "sharpe": lib.sharpe(r, f), "sleeve return": (1 + x).prod() - 1, "sleeve loss": lib.max_dd(x),
                "corr with momentum": np.nan if name == "tbill" else x.corr(m), "momentum alone": (1 + m).prod() - 1,
                "momentum loss": lib.max_dd(m), "spy": (1 + spy.loc[a:z]).prod() - 1, "spy loss": lib.max_dd(spy.loc[a:z]),
            })
    d = pd.DataFrame(rows)
    d.to_csv(lib.HERE / "calm_sleeves.csv", index=False, float_format="%.4f")
    for col in ("book return", "book loss", "sleeve return", "corr with momentum", "sharpe", "cagr"):
        print(col)
        print(d.pivot(index="sleeve", columns="stretch", values=col).round(3).to_string())
    print(d[d.sleeve == "tbill"][["stretch", "momentum alone", "momentum loss", "spy", "spy loss"]].round(3).to_string(index=False))
    lib.log_trial([
        {"idea": "pf_calm", "variant": x["sleeve"], "book": "two part", "period": x["stretch"],
         "figure": f"ret {x['book return']:.3f}, loss {x['book loss']:.2f}"}
        for x in rows
    ])


if __name__ == "__main__":
    main()
