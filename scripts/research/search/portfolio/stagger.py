# ruff: noqa: E501
"""pf_stagger: the turning-point market filter decided on four dates of the month, a quarter of the book each.
Fixed before the first look (26 Dec 2026), three variants:
  S1 turn_out, quarters decided on sessions 5, 10, 15 and the last of the month (the job's form)
  S2 turn_out, the whole book decided every fifth session (four chances a month, all money each time)
  S3 the plain 200-day filter (trend_out), quarters as in S1
Signal through t-1, traded at the close of t, as before. Beside it: the monthly form on each of 20 sessions and on the
last one (the spread is the luck in one decision day), and S1 and S3 on each of their five anchors."""

import check_turn as ct
import lib
import numpy as np
import pandas as pd
import screen_risk as sr

ANCH = (5, 10, 15, 0)  # 0 = last session of the month


def monthly_on(sig, k):
    return sr.monthly(sig, 1.0) if k == 0 else ct.phase(sig, k, 1.0)


def stagger(sig, anchors=ANCH):
    return sum(monthly_on(sig, k) for k in anchors) / len(anchors)


def weekly(sig, off=4):
    n = pd.Series(np.arange(len(sig)), sig.index)
    return sig.shift(1).where(n % 5 == off).ffill().shift(1).fillna(1.0)


def stat(book, rf, e, bps):
    out = ct.one(book, rf, e, bps)
    e = e.reindex(book.index).fillna(1.0)
    d = e.diff().abs().fillna(0)
    years = len(book) / 252
    out |= {"order sessions a year": (d > 1e-9).sum() / years, "share moved a year": d.sum() / years}
    return out


def books():
    W = lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc["1928-11-01":]
    n5, s5 = lib.load("ndx5"), lib.load("sp5")
    half = pd.concat([n5, s5], axis=1).loc["2008-03-03":"2018-12-31"].mean(axis=1)
    return {
        "W": (W, lib.market()["mkt"], 10),
        "N5": (n5, lib.fund("QQQ"), 5),
        "S5": (s5, lib.fund("SPY"), 5),
        "half 2008-18": (half, lib.fund("SPY"), 5),
    }


def exposure(idx, variant, shift=0):
    sig = ct.turn(idx, "trend_out" if variant == "S3" else "turn_out")
    if variant == "S2":
        return weekly(sig, (4 + shift) % 5)
    return stagger(sig, tuple((k - shift) if k else (20 - shift if shift else 0) for k in ANCH))


def main():
    pd.set_option("display.width", 250)
    rows = []
    for tag, (b, idx, bps) in books().items():
        rf = lib.tbill(b.index)
        rows.append({"book": tag, "form": "plain", "anchor": "-", "cagr": lib.cagr(b), "mdd": lib.max_dd(b)})
        for name in ("turn_out", "trend_out"):
            s = ct.turn(idx, name)
            for k in (*range(1, 21), 0):
                rows.append({"book": tag, "form": f"monthly {name}", "anchor": str(k), **stat(b, rf, monthly_on(s, k), bps)})
        for v in ("S1", "S2", "S3"):
            for sh in range(5):
                rows.append({"book": tag, "form": v, "anchor": str(sh), **stat(b, rf, exposure(idx, v, sh), bps)})
    d = pd.DataFrame(rows)
    d.to_csv(lib.HERE / "stagger.csv", index=False, float_format="%.4f")
    g = d[d.form != "plain"].groupby(["book", "form"], sort=False)
    t = g.agg(
        cagr=("cagr", "median"), cagr_lo=("cagr", "min"), cagr_hi=("cagr", "max"), mdd=("mdd", "median"), mdd_worst=("mdd", "min"),
        mdd_best=("mdd", "max"), gain=("gain", "median"), gain_lo=("gain", "min"), gain_hi=("gain", "max"), avg=("avg", "mean"),
        const_mdd=("const_mdd", "median"), orders=("order sessions a year", "mean"), moved=("share moved a year", "mean"),
    )
    print(t.round(3).to_string())
    print(d[d.form == "plain"][["book", "cagr", "mdd"]].round(3).to_string(index=False))
    print("fixed anchor (0 / month end)")
    print(d[d.anchor.eq("0") & d.form.str.startswith(("S", "monthly"))][["book", "form", "cagr", "mdd", "const_mdd", "gain", "t", "sharpe", "avg", "order sessions a year", "share moved a year"]].round(3).to_string(index=False))
    # the two-part book (existing calm half) with each form of the filter
    calm = pd.concat([lib.load("rb_core"), lib.load("xa_trend")], axis=1).loc["2008-03-03":"2018-12-31"].mean(axis=1)
    half, idx, _ = books()["half 2008-18"]
    rf = lib.tbill(half.index)
    two = []
    for v in ("none", "monthly", "S1", "S2", "S3"):
        e = None if v == "none" else (sr.monthly(ct.turn(idx, "turn_out"), 1.0) if v == "monthly" else exposure(idx, v))
        x = half if e is None else filtered(half, rf, e, 5)
        r = mix(x, calm)
        two.append({"form": v, **lib.summary(r, rf.loc[r.index])})
    two = pd.DataFrame(two)
    print(two.round(3).to_string(index=False))
    two.to_csv(lib.HERE / "stagger_two_part.csv", index=False, float_format="%.4f")
    rows_t = [
        {"idea": "pf_stagger", "variant": f"{x['form']} anchor {x['anchor']}", "book": x["book"], "period": "dev",
         "figure": f"cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}"}
        for x in rows if x["form"] != "plain"
    ]
    rows_t += [{"idea": "pf_stagger_two", "variant": x["form"], "book": "two part", "period": "2008-03 to 2018",
                "figure": f"cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}"} for x in two.to_dict("records")]
    lib.log_trial(rows_t)


def filtered(book, rf, e, bps):
    e = e.reindex(book.index).fillna(1.0)
    return e * book + (1 - e) * rf.reindex(book.index) - e.diff().abs().fillna(0) * bps / 1e4


def mix(a, c, bps=5):
    """Half a, half c, reset at month ends (as combine.build does)."""
    X = pd.concat([a, c], axis=1).dropna()
    me = sr.month_ends(X.index).to_numpy()
    w0, out = np.array([0.5, 0.5]), []
    w = w0.copy()
    for t, x in enumerate(X.to_numpy()):
        r = w @ x
        w = w * (1 + x) / (1 + r)
        turn = 0.0
        if me[t]:
            turn = np.abs(w - w0).sum()
            w = w0.copy()
        out.append((1 + r) * (1 - turn * bps / 1e4) - 1)
    return pd.Series(out, X.index)


if __name__ == "__main__":
    main()


def two_part_days():
    """The two-part book with the monthly filter on each of the 20 sessions and the last: the spread of the headline."""
    calm = pd.concat([lib.load("rb_core"), lib.load("xa_trend")], axis=1, sort=True).mean(axis=1).loc["2008-03-03":"2018-12-31"]
    half, idx, _ = books()["half 2008-18"]
    rf = lib.tbill(half.index)
    rows = []
    for k in (*range(1, 21), 0):
        r = mix(filtered(half, rf, monthly_on(ct.turn(idx, "turn_out"), k), 5), calm)
        rows.append({"day": k, **lib.summary(r, rf.loc[r.index])})
    d = pd.DataFrame(rows)
    print(d[["cagr", "sharpe", "mdd"]].describe().loc[["min", "50%", "max"]].round(3))
    lib.log_trial([{"idea": "pf_stagger_two", "variant": f"monthly day {x['day']}", "book": "two part", "period": "2008-03 to 2018",
                    "figure": f"cagr {x['cagr']:.3f}, mdd {x['mdd']:.2f}"} for x in rows])
