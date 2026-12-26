# ruff: noqa  (exploratory search code)
"""Session trades on funds: IN08 trend day, IN09 last half hour, IN14 gap, IN16 midday, IN21 afternoon after a break."""
import sys

from lib import *

F = Funds()
PER = "2016-02..2021-12"
sd = F.cc.rolling(20).std().shift(1).reindex(F.days)                      # daily sd, known the evening before
ALL = EQ
end = "15:55"                                                             # sold about 15:56 at the bid side


def go(idea, var, w, T1, T2, early=False, note="", extra=None):
    ret = F.fill(T2)[w.columns] / F.fill(T1)[w.columns] - 1
    o = book(w, ret, intraday_bps(w.columns, early), F.spy)
    m = (ret * np.sign(w).abs().where(w != 0)).stack()
    o["fund_days"] = int((w != 0).sum().sum())
    if extra:
        o.update(extra)
    log(idea, var, PER, o, note)
    return o


def eqw(sig, k):
    n = sig.abs().sum(axis=1)
    return sig.astype(float).div(np.maximum(n, k), axis=0)


def in08():
    T = "11:00"
    z = (F.since(T) / sd)[ALL]
    s = z.where((z > .5) & (F.at(T)[ALL] > F.vwap(T)[ALL]))
    top = (s.rank(axis=1, ascending=False) <= 3)
    go("IN08", "A three strongest", eqw(top, 3), T, end)
    go("IN08", "B SPY QQQ", eqw(s[["SPY", "QQQ"]].notna(), 2), T, end)
    w = eqw(top, 3); w["SPY"] = w["SPY"] - w.sum(axis=1)
    go("IN08", "C strongest minus SPY", w, T, end)


def in09():
    c = ["QQQ", "IWM", "SMH", "XBI"]
    z = (F.since("15:30") / sd)[c]
    for v, k in (("A over 1 sd", 1), ("B over 2 sd", 2)):
        go("IN09", v, eqw(np.sign(z).where(z.abs() > k, 0), 4), "15:30", end)
    w = -eqw(np.sign(z).where(z.abs() > 1, 0), 4)
    o, _ = swing(w, F.next_cc, F.bill.shift(-1).fillna(0), pd.Series(2.0, c), F.spy.shift(-1))
    log("IN09", "C fade the next day", PER, o)


def in14():
    g = (F.x("open", 0) + F.div.reindex(F.days)[F.t["open"].columns]) / F.prev[F.t["open"].columns] - 1
    z = (g / g.rolling(60, min_periods=20).std().shift(1))[ALL]
    s = np.sign(z).where(z.abs() > 1, 0)
    for nm, c in (("big four", BIG4), ("others", [x for x in ALL if x not in BIG4])):
        go("IN14", f"A follow to 12:00, {nm}", eqw(s[c], 4), "09:35", "12:00", True)
        go("IN14", f"B follow to the close, {nm}", eqw(s[c], 4), "09:35", end, True)
        r = (z[c] < -1) & (F.at("10:00")[c] > F.x("open", 0)[c])
        go("IN14", f"C gap down reclaimed, {nm}", eqw(r, 4), "10:00", end, True)


def in16():
    d = F.at("12:00") / F.vwap("12:00") - 1
    z = (d / d.rolling(60, min_periods=20).std().shift(1))[ALL]
    s = -np.sign(z).where(z.abs() > 1, 0)
    path = F.t["close"].groupby(level="date").apply(lambda x: x.iloc[:30].diff().abs().sum()).reindex(F.days)[ALL]
    eff = (F.at("12:00")[ALL] - F.x("open", 0)[ALL]).abs() / path
    for nm, c in (("big four", BIG4), ("others", [x for x in ALL if x not in BIG4])):
        go("IN16", f"A fade to 15:00, {nm}", eqw(s[c], 4), "12:00", "15:00")
        go("IN16", f"B fade to the close, {nm}", eqw(s[c], 4), "12:00", end)
        go("IN16", f"C two-sided morning, {nm}", eqw(s[c].where(eff[c].lt(eff[c].rolling(60, min_periods=20).median()), 0), 4), "12:00", end)


def in21():
    """Afternoon after a break lower: short view = what a holder avoids by stepping out until the close."""
    for T in ("11:00", "12:00", "13:00"):
        z = (F.since(T) / sd)[ALL]
        for nm, c in (("SPY QQQ", ["SPY", "QQQ"]), ("other 16 funds", [x for x in ALL if x not in ("SPY", "QQQ")])):
            go("IN21", f"{T} out until the close, {nm}", -eqw(z[c] < -1, min(4, len(c))), T, end)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in08", "in09", "in14", "in16", "in21"):
        globals()[f]()
