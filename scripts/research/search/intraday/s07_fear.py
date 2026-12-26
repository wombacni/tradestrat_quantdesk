# ruff: noqa  (exploratory search code)
"""IN24 reversal only while fear is high (Nagel 2012: the pay for providing liquidity rises with the VIX),
IN25 continuation within the day only while fear is high (Gao and others 2018: stronger on volatile days).
The VIX used is the close of the day BEFORE the signal day (its close comes at 16:15)."""
import sys

from lib import *
import s06_after_down as d

vix = cbind("VIX")
PER = (("2001", "2009"), ("2010", "2021"))


def cond(idx):
    v = vix.reindex(vix.index.union(idx)).ffill()
    med = v.rolling(252).median()
    return {"VIX over 20": (v > 20), "VIX over its 1-year median": (v > med), "VIX not over 20": (v <= 20)}


def in24():
    w = d.w_b()                                                           # yesterday's session down over 0.5 sd
    for nm, k in cond(w.index).items():
        k = k.reindex(w.index).shift(1).fillna(False).astype(bool)        # row = trade day; the evening before is known
        for a, b in PER:
            g = d.run(nm, w.mul(k, axis=0), a, b)
    # the swing form: weak close at 15:40, held one day, all 18 equity funds
    F = Funds()
    import s01_swing as s1
    I = s1.ibs(F)[EQ]
    sig = s1.cap(I < .2)
    for nm, k in cond(F.days).items():
        k = k.reindex(F.days).shift(1).fillna(False).astype(bool)
        for lab, bp in (("5 bp", close_bps(EQ)), ("2 bp", pd.Series(2.0, EQ))):
            o, r = swing(sig.mul(k, axis=0), F.next_cc, s1.bill1, bp, F.spy.shift(-1))
            o["years"] = (r.groupby(r.index.year).sum() * 100).round(1).to_dict()
            log("IN24", f"weak close at 15:40, {nm}, {lab}", "2016-02..2021-12", o)


def in25():
    F = Funds()
    sd = F.cc.rolling(20).std().shift(1).reindex(F.days)
    c = BIG4
    g = F.x("open", 0)[c] / F.prev[c] - 1
    zg = g / g.rolling(60, min_periods=20).std().shift(1)
    d12 = F.at("12:00")[c] / F.vwap("12:00")[c] - 1
    zn = d12 / d12.rolling(60, min_periods=20).std().shift(1)
    zr = (F.since("15:30") / sd)[c]
    for nm, k in cond(F.days).items():
        k = k.reindex(F.days).shift(1).fillna(False).astype(bool)
        for v, z, T in (("A gap followed 09:35 to the close", zg, "09:35"), ("B side of the average price at 12:00", zn, "12:00"), ("C move to 15:30", zr, "15:30")):
            w = (np.sign(z).where(z.abs() > 1, 0) / 4).mul(k, axis=0)
            ret = F.fill("15:55")[c] / F.fill(T)[c] - 1
            o = book(w, ret, 1.0, F.spy)
            n = (w * ret).sum(axis=1) - w.abs().sum(axis=1) * 2e-4
            o["years"] = (n.groupby(n.index.year).sum() * 100).round(1).to_dict()
            log("IN25", f"{v}, {nm}", "2016-02..2021-12", o)


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in24", "in25"):
        globals()[f]()
