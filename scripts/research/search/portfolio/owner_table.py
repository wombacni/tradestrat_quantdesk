# ruff: noqa: E501
"""pf_owner_table: worst calendar month and longest time under water of each surviving book, development data only.
No new variant: the books are those of combine.py, stagger.py, calm.py and long_two_part.py."""

import check_turn as ct
import combine
import lib
import numpy as np
import pandas as pd
import screen_risk as sr
import yaml
from stagger import exposure, filtered, mix


def facts(name, r):
    r = r.dropna()
    m = (1 + r).resample("ME").prod() - 1
    w = (1 + r).cumprod()
    under = w < np.maximum(w.cummax(), 1.0) - 1e-12
    longest, start, last, open_ = pd.Timedelta(0), None, r.index[0], False
    for t, u in under.items():
        if u:
            start = start or last
            if t - start > longest:
                longest, a = t - start, start
        else:
            start, last = None, t
    open_ = bool(under.iloc[-1])
    return {"book": name, "from": r.index[0].date(), "to": r.index[-1].date(), "cagr": lib.cagr(r), "loss": lib.max_dd(r),
            "worst month": m.min(), "month": str(m.idxmin().date())[:7], "months under water": longest.days / 30.44,
            "under from": str(a.date())[:7], "still under at end": open_}


def main():
    n5, s5 = lib.load("ndx5"), lib.load("sp5")
    half = pd.concat([n5, s5], axis=1, sort=True).loc["2008-03-03":"2021-12-31"].mean(axis=1)
    rf = lib.tbill(half.index)
    spy = lib.fund("SPY")
    m1 = filtered(half, rf, sr.monthly(ct.turn(spy, "turn_out"), 1.0), 5)
    calm = pd.concat([lib.load("rb_core"), lib.load("xa_trend")], axis=1, sort=True).mean(axis=1)
    rows = [
        facts("momentum, plain", half),
        facts("momentum, monthly filter", m1),
        facts("momentum, filter in quarters", filtered(half, rf, exposure(spy, "S1"), 5)),
        facts("two-part, rb_core + xa_trend", mix(m1, calm)),
        facts("two-part, T-bills", mix(m1, rf)),
        facts("two-part, gold", mix(m1, lib.fund("GLD"))),
    ]
    cfg = yaml.safe_load((lib.HERE / "books.yaml").read_text())
    for name, a in (("five_equal", "2008-03-03"), ("core_rebuilt_eq", "2017-02-01")):
        one = cfg["books"][name]
        rows.append(facts(name, combine.build(one, one.get("window", cfg["window"]))[0].loc[a:]))
    mk = lib.market()
    W = lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"] - 0.01 / 252
    days = W.loc["1963-01-02":"2021-12-31"].index
    e = sr.monthly(ct.turn(mk["mkt"], "turn_out"), 1.0).loc[days]
    Wf = e * W.loc[days] + (1 - e) * mk["rf"].loc[days] - e.diff().abs().fillna(0) * 10 / 1e4
    ust = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")["ret"]
    rows.append(facts("long two-part (published data)", mix(Wf, ust.reindex(days).fillna(0.0))))
    B = combine.bench(half.index)
    rows += [facts("SPY 2008-21", B["SPY"].dropna()), facts("QQQ 2008-21", B["QQQ"].dropna())]
    rows += [facts("SPY 2008-18", B["SPY"].loc[:"2018-12-31"])]
    d = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(d.round(3).to_string(index=False))
    d.to_csv(lib.HERE / "owner_table.csv", index=False, float_format="%.4f")


if __name__ == "__main__":
    main()
