# ruff: noqa  (exploratory search code)
"""Clock rules: IS02, IS04, IS05, IS06, IS07, IS09, IS10. F1 fills (one minute after the decision), F0 beside it. Exit: last bar's close.
Comparison `others`: mean of the same trade over all other eligible stocks of the day in the same liquidity third."""
import sys
import numpy as np, pandas as pd
from lib import *

M = {"0935": 5, "0945": 15, "1000": 30, "1030": 60, "1100": 90, "1200": 150, "1300": 210, "1400": 270, "1500": 330, "1530": 360, "1550": 380}
T = ["1000", "1030", "1200", "1400", "1530", "1550"]
C = ["open", "prevo", "prevc2", "atr_1", "vr1", "hi60_1", "next_0936", "next_seg", "F1_0935", "F0_0935", "ph_k", "ph_in", "ph_in2", "prevh"] + [f"{a}_{t}" for t in T for a in ("P", "F0", "F1", "R", "W", "H", "L")]


def trade(d, idea, var, q, by, sd, tin, tout="close", n=SLOTS, asc=False, note="", log=True, hedge=None):
    """q: boolean rows; by: ranking when more than n; sd: +1/-1; tin: decision time; tout: 'close', 'next' or a time."""
    x = cap(d[q].assign(_b=by[q]), "_b", n, asc)
    if len(x) < 30: print(idea, var, "only", len(x)); return
    out = {"close": "close", "next": "next_0936"}.get(tout, f"F1_{tout}")
    pin = x[f"F1_{tin}"] if tin != "close" else x["close"]
    if tout == "next": x = x[~x.next_seg]; pin = pin.reindex(x.index)
    base = d.assign(_r=(d[out] / (d[f"F1_{tin}"] if tin != "close" else d["close"]) - 1) * 1e4 * sd)
    if tout == "next": base.loc[base.next_seg, "_r"] = np.nan
    oth = matched(base, x, "_r")
    k0 = M[tin] + 1 if tin != "close" else 385
    k1 = {"close": 385, "next": 6}.get(tout) or M[tout] + 1
    return report(idea, var, x, pd.Series(float(sd), x.index), pin, x[out], k0, k1, other=oth, delay=None, note=note + f"F0 gross {np.nanmean(sd * (x[out] / x['F0_' + tin] - 1)) * 1e4:.1f}" if tin != "close" else note, log=log)


if __name__ == "__main__":
    d = load(C); a = d.atr
    print("rows", len(d), "a day", len(d) / d.date.nunique(), "MB", d.memory_usage().sum() / 1e6)
    gap = (d.open - d.prevc) / a; e = lambda t: (d["P_" + t] - d.prevc) / a; op = (d["P_1000"] - d.open) / a
    pos = lambda t: (d["P_" + t] - d["L_" + t]) / (d["H_" + t] - d["L_" + t])
    spy = pd.concat([pd.read_parquet(p, columns=["date", "t", "open", "close", "P_1030", "F1_1030"], filters=[("t", "==", "SPY")]) for p in sorted((SCR / "parts").glob("*.parquet"))]).set_index("date")
    print("\n=== IS02 gaps with volume")
    nw = d.R_1000 >= 3
    trade(d, "IS02", "A gap up held, long", nw & (gap >= 1) & (op > 0), gap, 1, "1000"); trade(d, "IS02", "A gap down held, short", nw & (gap <= -1) & (op < 0), -gap, -1, "1000")
    trade(d, "IS02", "B gap down turned, long", nw & (gap <= -1) & (op > 0), -gap, 1, "1000"); trade(d, "IS02", "B gap up turned, short", nw & (gap >= 1) & (op < 0), gap, -1, "1000")
    trade(d, "IS02", "C earnings, gap up held, long", nw & d.earn & (gap >= 1) & (op > 0), gap, 1, "1000"); trade(d, "IS02", "C earnings, gap down held, short", nw & d.earn & (gap <= -1) & (op < 0), -gap, -1, "1000")
    print("\n=== IS06 losers into the close")
    trade(d, "IS06", "A 20 losers 15:31 to close", e("1530") < 0, e("1530"), 1, "1530", asc=True); trade(d, "IS06", "B 20 losers 14:01 to close", e("1400") < 0, e("1400"), 1, "1400", asc=True)
    trade(d, "IS06", "C 20 losers 15:51 to next 9:36", e("1550") < 0, e("1550"), 1, "1550", "next", asc=True); trade(d, "IS06", "A mirror, 20 winners short 15:31", e("1530") > 0, e("1530"), -1, "1530")
    print("\n=== IS07 afternoon goes on")
    for t, v in (("1200", "A"), ("1400", "B")):
        trade(d, "IS07", f"{v} long {t}", (d["R_" + t] >= 3) & (e(t) >= .5) & (pos(t) >= .8), d["R_" + t], 1, t); trade(d, "IS07", f"{v} short {t}", (d["R_" + t] >= 3) & (e(t) <= -.5) & (pos(t) <= .2), d["R_" + t], -1, t)
    print("\n=== IS05 first half hour and last half hour")
    for v, q, z in (("A", a > 0, e("1000")), ("B", d.R_1000 >= 3, e("1000")), ("C", a > 0, e("1530"))):
        big = z.abs().where(q).groupby(d.date).rank(ascending=False) <= 20
        trade(d, "IS05", f"{v} long side", big & (z > 0), z, 1, "1530"); trade(d, "IS05", f"{v} short side", big & (z < 0), -z, -1, "1530")
    print("\n=== IS04 yesterday's move")
    y = (d.prevc - d.prevc2) / d.atr_1
    trade(d, "IS04", "A 20 losers of yesterday, 9:36 to close", y < 0, y, 1, "0935", asc=True); trade(d, "IS04", "B 20 winners of yesterday short, 9:36 to close", y > 0, y, -1, "0935")
    trade(d, "IS04", "C losers of yesterday bought at today's close, to next 9:36", y < 0, y, 1, "close", "next", asc=True)
    f = d.assign(y=pd.cut(y, [-99, -2, -1, -.5, 0, .5, 1, 2, 99]), night=(d.open / d.prevc - 1) * 1e4, ses=(d.close / d.F1_0935 - 1) * 1e4)
    f["night"] -= f.groupby("date").night.transform("mean"); f["ses"] -= f.groupby("date").ses.transform("mean")
    print(f.groupby("y")[["night", "ses"]].agg(["mean", "size"]).round(1)); write("IS04", "table: night and session by yesterday's move, less the day's mean", str(f.groupby("y")[["night", "ses"]].mean().round(1).to_dict()))
    print("\n=== IS08 day after a high-volume breakout")
    b = (d.prevc > d.hi60_1) & (d.vr1 >= 3) & (y >= 1)
    trade(d, "IS08", "A 9:36 to close", b, d.vr1, 1, "0935"); trade(d, "IS08", "B over the last close at 10:00", b & (d.P_1000 > d.prevc), d.vr1, 1, "1000")
    x = cap(d[b & (d.ph_k < 330)], "vr1"); report("IS08", "C after a break of the breakout day's high", x, pd.Series(1., x.index), x.ph_in, x.close, np.clip(x.ph_k + 1, 5, 385), 385, delay=x.ph_in2)
    print("\n=== IS09 lunch return to the average price")
    w = (d.P_1200 - d.W_1200) / a; q1 = d.R_1200 < 1.5; q3 = d.R_1200 >= 3
    for v, q, o in (("A quiet, to 14:00", q1, "1400"), ("B quiet, to close", q1, "close"), ("C busy, to 14:00", q3, "1400")):
        trade(d, "IS09", f"{v}, long", q & (w <= -.5), w, 1, "1200", o, asc=True); trade(d, "IS09", f"{v}, short", q & (w >= .5), w, -1, "1200", o)
    print("\n=== IS10 strong in a falling market")
    sm = d.date.map(spy.P_1030 / spy.open - 1); so = (d.P_1030 - d.open) / a; sr = d.date.map(spy.close / spy.F1_1030 - 1)
    trade(d, "IS10", "A long 10:31 to close", (sm <= -.003) & (so >= .5) & (d.R_1030 >= 2), d.R_1030, 1, "1030"); trade(d, "IS10", "A mirror, weak in a rising market, short", (sm >= .003) & (so <= -.5) & (d.R_1030 >= 2), d.R_1030, -1, "1030")
    d["close"] = d.close - d.F1_1030 * sr
    trade(d, "IS10", "B long less SPY", (sm <= -.003) & (so >= .5) & (d.R_1030 >= 2), d.R_1030, 1, "1030"); trade(d, "IS10", "B mirror less SPY, short", (sm >= .003) & (so <= -.5) & (d.R_1030 >= 2), d.R_1030, -1, "1030")
