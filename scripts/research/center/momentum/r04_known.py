# ruff: noqa: E501, B023, B905
"""momentum-r04, step 5: the same count with what was known at 15:40 only, late-forming orders, overnight scatter.

Size: last net assets already FILED, rolled by the fund's return and by its change of turnover (geometric mean); a fund
without a filing: its 20-day turnover x the median size/turnover ratio of the filed reports before that day.
Move: last close to 15:40. No direction is revealed (one random sign a day). To 31 December 2024.
"""

import contextlib
import io
import sys

import numpy as np
import pandas as pd
import r04_power as P

from quantdesk import minute_store as ms

OUT = sys.argv[1]


def main():
    X = pd.read_pickle(OUT + "/orders.pkl").sort_values(["share", "date"])
    with contextlib.redirect_stdout(io.StringIO()):
        E = P.size_known(0)
    M = pd.read_pickle(OUT + "/mult.pkl")
    M = M[M["corr"].abs() > 0.9].set_index(["fund", "month"]).mult
    E = E.sort_values(["fund", "date"])
    E["L"] = M.reindex(
        pd.MultiIndex.from_arrays([E.fund, E.date.dt.to_period("M") - 1])
    ).values  # last month's measured multiple
    E["L"] = E.groupby("fund").L.ffill()
    now = M.reset_index().groupby("fund").mult.first()
    E["L"] = E.L.fillna(E.fund.map(now))  # first month: the name of the start
    E["prev"] = E.groupby("fund").mix.shift()
    ratio = (
        (E.mix / E.dv20).replace([np.inf, -np.inf], np.nan).groupby(E.date).median().ffill().shift()
    )
    E["est"] = E.prev.fillna(E.dv20 * E.date.map(ratio).fillna(4.0))
    k = (E.L * (E.L - 1) * E.est).groupby([E.share, E.date]).sum().rename("kk").reset_index()
    X = X.merge(k, on=["share", "date"], how="left")
    X["okn"] = (X.kk * (X.p1540 / X.groupby("share").closeunadj.shift() - 1)).abs()
    X["w"], X["wk"] = X.order / X.half20, X.okn / X.half20
    f = X[X.half20.notna() & X.p1540.notna()].copy()
    print("order known at 15:40 against the rebuilt one")
    for t in (0.05, 0.10, 0.20):
        a, b = f.w > t, f.wk > t
        print(
            f"  over {int(t * 100)}%: rebuilt {a.sum()} known {b.sum()} both {(a & b).sum()}  separate days known {f[b].date.nunique()} {f[b].date.dt.year.value_counts().to_dict()}  shares {f[b].share.value_counts().to_dict()}"
        )
    # price at 14:30
    px = {}
    for s in f.share.unique():
        b = ms.read_bars(
            s, "2022-07-14", "2024-12-31", session="regular", adjusted=False, source="alpaca"
        )
        m = b.index.hour * 60 + b.index.minute
        px[s] = b.close[m < 870].groupby(b.index.normalize()[m < 870]).last()
    p = pd.concat(px, names=["share", "date"]).rename("p1430").reset_index()
    f = f.merge(p, on=["share", "date"], how="left")
    c0 = f.groupby("share").closeunadj.shift()
    f["late"] = (f.kk * (f.p1540 / c0 - f.p1430 / c0)).abs() / f.half20
    f["same"] = np.sign(f.p1540 - f.p1430) == np.sign(f.p1540 - c0)
    f["r"] = np.log(f.closeunadj / f.p1540) * 1e4
    f["dir"] = np.sign(f.p1540 - c0)
    f["on"] = f.groupby("share").closeadj.shift(-1) / f.closeadj - 1
    f["nx"] = f.on * 1e4
    rng = np.random.default_rng(4)

    def line(lab, h, c):
        d = (h[c] * h.dir).groupby(h.date).mean().dropna()
        d = d * rng.choice([-1, 1], len(d))
        e = np.sqrt((d**2).mean() / len(d))
        print(
            f"  {lab:52s} share-days {len(h):4d} days {len(d):3d} sd a day {np.sqrt((d**2).mean()):4.0f} error {e:5.1f} smallest {2.8 * e:5.1f}"
        )

    print("scatter, size and move as known, one random sign a day, bp")
    line("15:40 to auction, order over 5%", f[f.wk > 0.05], "r")
    line("15:40 to auction, order over 10%", f[f.wk > 0.10], "r")
    line("15:40 to auction, order over 20%", f[f.wk > 0.20], "r")
    line(
        "late-forming: over 5%, half of it since 14:30, same way",
        f[(f.wk > 0.05) & (f.late > 0.5 * f.wk) & f.same],
        "r",
    )
    line(
        "early: over 5%, less than a fifth of it since 14:30",
        f[(f.wk > 0.05) & (f.late < 0.2 * f.wk)],
        "r",
    )
    line("auction to next auction, order over 10%", f[f.wk > 0.10], "nx")
    line("auction to next auction, order over 20%", f[f.wk > 0.20], "nx")
    h = f[f.wk > 0.10]
    print(
        "largest unsigned move 15:40 to auction in one share, bp",
        round(h.r.abs().max()),
        "99th pct",
        round(h.r.abs().quantile(0.99)),
    )
    print(
        "share-days a day on days over 10%:",
        h.groupby("date").size().describe()[["mean", "max"]].round(2).to_dict(),
    )


if __name__ == "__main__":
    main()
