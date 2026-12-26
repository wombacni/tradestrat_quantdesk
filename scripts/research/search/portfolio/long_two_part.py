# ruff: noqa: E501
"""The two-part idea on 60 years: half the published winners (top tenth by 12-2 return, 1% a year charged for
trading), half 10-year Treasuries, reset at month ends, with and without the market filter turn_out on the winners.
The desk's own sleeves reach back to 2006 only. Fixed before the look: these two variants, against the US market, the
winners alone and 60/40 of market and Treasuries. 1963-01 to 2021-12."""

import check_turn
import lib
import numpy as np
import pandas as pd
import practice
import screen_risk as sr


def mix(cols, w0):
    X, me = pd.concat(cols, axis=1).to_numpy(), sr.month_ends(cols[0].index).to_numpy()
    w0, out = np.array(w0), []
    w = w0.copy()
    for t, x in enumerate(X):
        r = w @ x
        w = w * (1 + x) / (1 + r)
        if me[t]:
            r -= np.abs(w - w0).sum() * 5e-4
            w = w0.copy()
        out.append(r)
    return pd.Series(out, cols[0].index)


mk = lib.market()
b = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")["ret"]
W = lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"] - 0.01 / 252
days = W.loc["1963-01-02":"2021-12-31"].index
b = b.reindex(days).fillna(0.0)  # a day without a bond quote carries no return
rf, m = mk["rf"].loc[days], mk["mkt"].loc[days]
e = sr.monthly(check_turn.turn(mk["mkt"], "turn_out"), 1.0).loc[days]
Wd = W.loc[days]
Wf = e * Wd + (1 - e) * rf - e.diff().abs().fillna(0) * 10 / 1e4
S = {
    "market": m,
    "winners": Wd,
    "winners, filter": Wf,
    "60/40": mix([m, b], [0.6, 0.4]),
    "half winners, half Treasuries": mix([Wd, b], [0.5, 0.5]),
    "the same with the filter": mix([Wf, b], [0.5, 0.5]),
}
rows = []
for k, r in S.items():
    row = {"book": k, **lib.summary(r, rf)}
    if k not in ("market",):
        o = practice.owner(r, m, rf, n=1000)
        row |= {x: o[x] for x in ("p both", "p return", "p loss")}
        q = r * 1.5 - 0.5 * rf - 0.5 * lib.SPREAD / 252
        row |= {"cagr 1.5x": lib.cagr(q), "mdd 1.5x": lib.max_dd(q)}
    for a, z in (("1963", "1981"), ("1982", "1999"), ("2000", "2021")):
        row |= {f"cagr {a}": lib.cagr(r.loc[a:z]), f"mdd {a}": lib.max_dd(r.loc[a:z])}
    rows.append(row)
d = pd.DataFrame(rows)
pd.set_option("display.width", 250)
print(d.round(3).to_string(index=False))
d.to_csv(lib.HERE / "long_two_part.csv", index=False, float_format="%.4f")
lib.log_trial(
    [
        {
            "idea": "pf_long_two_part",
            "variant": x["book"],
            "book": "published",
            "period": "1963 to 2021",
            "figure": f"sharpe {x['sharpe']:.2f}, cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}",
        }
        for x in rows[2:]
    ]
)
