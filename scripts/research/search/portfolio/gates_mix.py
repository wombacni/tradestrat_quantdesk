# ruff: noqa: E501
"""pf_gates_mix (LT30), US part. Fixed before looking, one form: equal parts of the plain trend, the turning point and the
unemployment gate (pf_lt05), each decided in quarters on sessions 5, 10, 15 and the last; signal through t-1, close of t.
Books: US market and published winners from 1961-04-17, desk books N5 (2007) and S5 (2005), to 2021. 5 bp (winners 10).
Beside it each gate alone in the same form, and for the decision day: the same with the quarters moved by 0 to 4 sessions, and the
whole decision on one session (1 to 20 and the last). The abroad part (two gates) is `gates_abroad.py mix`."""

import check_turn as ct
import lib
import lit
import numpy as np
import pandas as pd
from gates_abroad import BPS  # noqa: F401
from stagger import ANCH, monthly_on, stagger

START = pd.Timestamp("1961-04-17")


def main():
    mk = lib.market()["mkt"]
    n5, s5 = lit.desk()
    u = lit.unemployment(mk.index[mk.index >= "1960-06-01"]).dropna()
    books = {"market": (mk, mk, 5), "W": (lit.winners(), mk, 10), "N5": (n5, lib.fund("QQQ"), 5), "S5": (s5, lib.fund("SPY"), 5)}
    rows, trials = [], []
    for tag, (b, idx, bps) in books.items():
        b = b.loc[START:]
        rf = lib.tbill(b.index)
        under = lit.price_under(idx)
        S = {"trend": 1.0 - under.astype(float), "turn": ct.turn(idx, "turn_out"), "gate": 1.0 - (under & (u.reindex(idx.index).ffill() == 1)).astype(float)}
        kinds = {("quarters", str(sh)): (lambda s, sh=sh: stagger(s, tuple((k - sh) if k else (20 - sh if sh else 0) for k in ANCH))) for sh in range(5)}
        kinds |= {("one day", str(k)): (lambda s, k=k: monthly_on(s, k)) for k in (*range(1, 21), 0)}
        for (kind, a), f in kinds.items():
            E = {g: f(s).reindex(b.index).fillna(1.0) for g, s in S.items()}
            E["mix"] = sum(E.values()) / 3
            for g, e in E.items():
                o, r = lit.judge(b, rf, e, bps)
                rows.append({"book": tag, "form": kind, "anchor": a, "gate": g, **{k: o[k] for k in ("plain_cagr", "plain_mdd", "cagr", "mdd", "const_mdd", "gain", "t", "avg", "sharpe", "plain_sharpe", "turn_a")},
                             "orders": float((e.diff().abs() > 1e-9).sum() / (len(e) / 252)), "worst_year_vs_held": float((r - b).groupby(r.index.year).sum().min() * 100)})
    d = pd.DataFrame(rows)
    d.to_csv(lib.HERE / "gates_mix.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 300)
    pd.set_option("display.max_columns", 40)
    print(d[(d.form == "quarters") & (d.anchor == "0")].drop(columns=["form", "anchor"]).round(3).to_string(index=False))
    t = d.groupby(["book", "form", "gate"], sort=False).agg(cagr_lo=("cagr", "min"), cagr_hi=("cagr", "max"), mdd_worst=("mdd", "min"), mdd_best=("mdd", "max"), gain_lo=("gain", "min"), gain_hi=("gain", "max"), sd_gain=("gain", "std"))
    print(t.round(3).to_string())
    trials += [{"idea": "pf_gates_mix", "variant": f"{x['gate']}, {x['form']} {x['anchor']}", "book": x["book"], "period": "1961 or book start to 2021", "figure": f"cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}, gain {x['gain']:.2f} t {x['t']:.2f}"} for x in rows]
    lib.log_trial(trials)
    assert np.isfinite(d.gain).all()


if __name__ == "__main__":
    main()
