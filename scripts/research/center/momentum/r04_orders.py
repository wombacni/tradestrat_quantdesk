# ruff: noqa: E501, B023, B905
"""momentum-r04, step 3: the computed order of the funds against what is traded late in the day.

order(share, day) = sum over funds of L x (L - 1) x net assets of the evening before x the share's day move.
L measured by month (r04_funds), size from r04_sizes. Up to 31 December 2024. Prints counts, volumes and
UNSIGNED noise only: no return after a signal, no mean of any later return, no day with a name and a move.
"""

import os
import sys

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms

OUT = sys.argv[1]
S = os.environ["QUANTDESK_STORE"] + "/ext/"
A, B = "2022-07-14", "2024-12-31"


def late(share):
    """dollars traded 15:30-16:00, 15:40-16:00, whole session; prices at 15:40 and 15:50; the 16:00-16:05 bars (auction print)"""
    try:
        b = ms.read_bars(share, A, B, session="all", adjusted=False, source="alpaca")
    except Exception as e:  # noqa: BLE001
        print("  no minute bars:", share, type(e).__name__)
        return None
    cal = ms.sessions(A, B, source="alpaca")
    full = set(pd.to_datetime(cal.index[~cal.early_close.astype(bool)]).normalize())
    d = b.index.normalize()
    b = b[d.isin(full)]
    d, m = b.index.normalize(), b.index.hour * 60 + b.index.minute
    usd = b.close * b.volume
    reg = (m >= 570) & (m < 960)
    o = pd.DataFrame(
        {
            "half": usd[(m >= 930) & (m < 960)].groupby(d[(m >= 930) & (m < 960)]).sum(),
            "day": usd[reg].groupby(d[reg]).sum(),
            "post5": usd[(m >= 960) & (m < 965)].groupby(d[(m >= 960) & (m < 965)]).sum(),
        }
    )
    for lab, x in (("p1540", 940), ("p1550", 950), ("p1600", 960)):
        k = reg & (m < x)
        o[lab] = b.close[k].groupby(d[k]).last()
    # Roll spread from the minutes 15:30-15:59, in bp
    k = (m >= 930) & (m < 960)
    r = np.log(b.close[k]).groupby(d[k]).diff()
    c = pd.DataFrame({"r": r, "l": r.groupby(d[k]).shift()}).dropna()
    cv = c.groupby(c.index.normalize()).apply(lambda g: g.r.cov(g.l))
    o["roll"] = 2e4 * np.sqrt((-cv).clip(lower=0))
    return o


def main():
    Z = pd.read_pickle(OUT + "/sizes.pkl")
    Z = Z[Z.way.eq("volume")].reset_index(drop=True)
    M = pd.read_pickle(OUT + "/mult.pkl")
    M = M[M["corr"].abs() > 0.9].set_index(["fund", "month"]).mult
    Z["month"] = Z.date.dt.to_period("M")
    Z = Z.sort_values(["fund", "date"])
    Z["L"] = M.reindex(pd.MultiIndex.from_frame(Z[["fund", "month"]])).values
    Z["L"] = Z.groupby("fund").L.transform(lambda x: x.ffill().bfill())
    Z["na0"] = Z.groupby("fund").na.shift()
    Z["k"] = Z.L * (Z.L - 1) * Z.na0
    Z["fl"] = Z.L * Z.flow
    K = (
        Z.groupby(["share", "date"])
        .agg(k=("k", "sum"), fl=("fl", "sum"), na=("na0", "sum"))
        .reset_index()
    )
    ps = pd.read_pickle(OUT + "/ps.pkl")
    ps = ps.sort_values(["ticker", "date"])
    ps["move"] = ps.groupby("ticker").closeadj.pct_change(fill_method=None)
    ps["usd"] = ps.close * ps.volume
    ps["c0"] = ps.groupby("ticker").closeunadj.shift()
    X = K.merge(
        ps.rename(columns={"ticker": "share"})[
            ["share", "date", "move", "usd", "closeunadj", "closeadj"]
        ],
        on=["share", "date"],
    )
    parts = []
    for s in sorted(X.share.unique()):
        o = late(s)
        if o is not None:
            o["share"] = s
            parts.append(o.reset_index(names="date"))
    W = pd.concat(parts)
    try:
        C = ms.read_crosses(sorted(X.share.unique()), A, B, adjusted=False)
    except Exception:  # noqa: BLE001
        have = [t for t in X.share.unique() if t in ms.tickers()]
        C = ms.read_crosses(have, A, B, adjusted=False)
    C["date"] = pd.to_datetime(C.date)
    C["auct"] = C.close_cross * C.close_size
    X = X.merge(W, on=["share", "date"], how="left").merge(
        C.rename(columns={"ticker": "share"})[["share", "date", "auct"]],
        on=["share", "date"],
        how="left",
    )
    X["order"] = (X.k * X.move).abs()
    X = X.sort_values(["share", "date"])
    for c in ("half", "auct", "usd", "post5"):
        X[c + "20"] = X.groupby("share")[c].transform(
            lambda x: x.shift().rolling(20, min_periods=10).median()
        )
    z = X[X.auct.notna() & X.post5.notna()]
    print(
        "auction (Databento) / dollars of 16:00-16:05 on the tape: median",
        (z.auct / z.post5).median().round(2),
        "5-95",
        (z.auct / z.post5).quantile([0.05, 0.95]).round(2).tolist(),
        "shares",
        z.share.nunique(),
    )
    X["auc"], X["auc20"] = X.auct.fillna(X.post5), X.auct20.fillna(X.post520)
    X.to_pickle(OUT + "/orders.pkl")
    full = X[X.half.notna()]
    print(
        "share-days with bars",
        len(full),
        "days",
        full.date.nunique(),
        "shares",
        full.share.nunique(),
    )
    for lab, c in (
        ("last half hour, that day", "half"),
        ("last half hour, median of 20 days before", "half20"),
        ("closing auction, that day", "auc"),
        ("auction, median 20 days before", "auc20"),
        ("whole day, that day", "usd"),
    ):
        print("\norder against", lab)
        for t in (0.02, 0.05, 0.10, 0.20, 0.50):
            h = full[full.order / full[c] > t]
            y = h.groupby(h.date.dt.year).date.nunique().to_dict()
            top = h.share.value_counts()
            print(
                f"  >{int(t * 100):2d}%: share-days {len(h):5d}  separate days {h.date.nunique():4d} {y}  shares {h.share.nunique():2d}  top three {top.head(3).to_dict()}"
            )
    print("\nby share: size $m and shares of traded dollars, last half year of 2024, days' medians")
    q = full[full.date >= "2024-07-01"]
    g = q.groupby("share").agg(
        na=("na", "median"),
        k=("k", "median"),
        half=("half", "median"),
        auc=("auc", "median"),
        day=("usd", "median"),
        days=("date", "nunique"),
        roll_bp=("roll", "median"),
    )
    g["order_1pct_of_half_%"] = 100 * g.k * 0.01 / g.half
    g["order_1pct_of_auc_%"] = 100 * g.k * 0.01 / g.auc
    for c in ("na", "k", "half", "auc", "day"):
        g[c] = (g[c] / 1e6).round(0)
    print(g.sort_values("order_1pct_of_half_%", ascending=False).round(2).to_string())
    print(
        "\nfor days with order > 5% of the usual last half hour (half20), month by month: share-days / separate days"
    )
    h = full[full.order / full.half20 > 0.05]
    print(
        h.groupby(h.date.dt.to_period("M"))
        .agg(n=("share", "size"), d=("date", "nunique"), s=("share", "nunique"))
        .T.to_string()
    )
    print("\nunsigned noise in bp (standard deviation, not a mean, no sign against the order):")
    X["r40c"] = np.log(X.p1600 / X.p1540) * 1e4
    X["m40"] = X.p1540 / X.groupby("share").closeunadj.shift() - 1
    full = X[X.half.notna()]
    X["nx"] = X.groupby("share").closeadj.shift(-1) / X.closeadj - 1
    X.loc[X.date >= "2024-12-31", "nx"] = np.nan
    f2 = X[X.half.notna()]
    for t in (0, 0.02, 0.05, 0.10, 0.20):
        h = f2[f2.order / f2.half20 > t]
        print(
            f"  order >{int(t * 100):2d}% of half20: n {len(h):5d} days {h.date.nunique():4d}  sd 15:40-16:00 {h.r40c.std():6.0f}  next day close-close {1e4 * h.nx.std():6.0f}"
        )
    h = f2[(f2.order / f2.half20 > 0.05)]
    e = (h.m40 - h.move).abs() / h.move.abs()
    print(
        "move known at 15:40 against the full move on those days: relative error median",
        round(e.median(), 3),
        "90th",
        round(e.quantile(0.9), 3),
        "(split days excluded:",
        int((h.m40.abs() > 0.5).sum()),
        ")",
    )
    print(
        "flow order L x flow of a day (spread by volume) against rebalancing order, same days, median ratio",
        (h.fl.abs() / h.order).median().round(2),
        "90th",
        (h.fl.abs() / h.order).quantile(0.9).round(2),
    )


if __name__ == "__main__":
    main()
