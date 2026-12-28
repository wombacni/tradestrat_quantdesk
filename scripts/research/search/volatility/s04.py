"""VO08 calendar patterns and VO09 jumps, both in SVXY."""

import numpy as np
import pandas as pd
from lib import funds, held, indices, log, report, rf, run, stats, svxy_const

r = funds()
x = indices(r.index)
cash = rf(r.index)
S = "2011-10-07"
days = r.index
series = {"as traded": r.SVXY, "-0.5x throughout": svxy_const(r.SVXY, 0.5)}
rows = []


def one(idea, v, w, sname):
    rr = r.assign(SVXY=series[sname])
    net = run(w, rr, cash, start=S)
    share = float(w.loc[S:].fillna(0).SVXY.mean())
    const = run(held(pd.DataFrame({"SVXY": share}, index=days)), rr, cash, start=S)
    s = stats(const, cash)
    gross = run(w, rr, cash, 0, S)
    on = w.loc[S:, "SVXY"].fillna(0) > 0
    raw = series[sname].loc[S:]
    return report(
        idea,
        f"{v}, {sname}",
        net,
        cash,
        r.SPY,
        w,
        {
            "const_cagr": s["cagr"],
            "const_sr": s["sr"],
            "gross_sr": stats(gross, cash)["sr"],
            "sr_2x": stats(run(w, rr, cash, 2, S), cash)["sr"],
            "bp_on": raw[on].mean() * 1e4,
            "bp_off": raw[~on].mean() * 1e4,
            "feb2018": (1 + net["2018-02-01":"2018-02-28"]).prod() - 1,
        },
    )


# calendar rules are known in advance: the weight is the one held over the return day, no lag
prev = pd.Series(days, days).shift(1)
monday = prev.dt.day_of_week == 4


def third_friday(y, m):
    d = pd.Timestamp(y, m, 1)
    return d + pd.Timedelta(days=(4 - d.day_of_week) % 7 + 14)


fr = [third_friday(y, m) for y in range(2011, 2022) for m in range(1, 13)]
expiry = pd.Series(False, days)
for d in fr:
    expiry[(days >= d - pd.Timedelta(days=4)) & (days <= d)] = True
settle = pd.Series(False, days)
for d in fr[1:] + [third_friday(2022, 1)]:
    i = days.searchsorted(d - pd.Timedelta(days=30), side="right")
    settle.iloc[max(i - 5, 0) : i] = True
for sname in series:
    for v, on in (
        ("v1 weekend", monday),
        ("v2 expiry week", expiry),
        ("v3 five days to settlement", settle),
    ):
        rows.append(one("VO08", v, on.astype(float).to_frame("SVXY"), sname))

jump = x.VIX / x.VIX.shift(1) - 1
ratio = x.VIX / x.VIX3M
hold5 = lambda cut: (jump >= cut).rolling(5, min_periods=1).max()  # noqa: E731
wait, left, pending = np.zeros(len(days)), 0, False
for i, (j, q) in enumerate(zip(jump.values, ratio.values, strict=True)):
    if j >= 0.2:
        pending, left = True, 0
    if pending and q < 1.0:
        pending, left = False, 10
    if left > 0:
        wait[i], left = 1.0, left - 1
for sname in series:
    for v, sig in (
        ("v1 +20% hold 5", hold5(0.2)),
        ("v2 +30% hold 5", hold5(0.3)),
        ("v3 +20% then contango 10", pd.Series(wait, days)),
    ):
        rows.append(one("VO09", v, held(sig.astype(float).to_frame("SVXY")), sname))
log(rows, "vo_calendar_jumps")
print(
    pd.DataFrame(rows)[["variant", "const_sr", "gross_sr", "sr_2x", "bp_on", "bp_off", "feb2018"]]
    .round(2)
    .to_string(index=False)
)
