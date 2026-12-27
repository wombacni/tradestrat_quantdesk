# ruff: noqa  (exploratory search code)
"""IN01 weak-day reversal at 15:40 (18 funds), IN04 late selling paid back overnight, IN02 out after a break."""
from lib import *

F = Funds()
P0 = "2016-02..2021-12"
nxt = F.next_cc.sub(0)
spy1 = F.spy.shift(-1)                                                    # aligned with positions taken at the close of t


def ibs(F, T="15:40"):
    hi, lo, p = F.upto("high", T, "max"), F.upto("low", T, "min"), F.at(T)
    return (p - lo) / (hi - lo)


I = ibs(F)
NEW = [c for c in EQ if c not in ("SPY", "QQQ")]
bill1 = F.bill.shift(-1).fillna(0)


def cap(sig, k=4):
    n = sig.sum(axis=1)
    return sig.astype(float).div(np.maximum(n, k), axis=0)


def hold(I, lo, hi, maxd):
    pos = pd.DataFrame(False, I.index, I.columns)
    age = pd.Series(0, I.columns)
    on = pd.Series(False, I.columns)
    for d in I.index:
        x = I.loc[d]
        on = (on & ~(x > hi) & (age < maxd)) | (x < lo)
        age = (age + 1).where(on, 0)
        pos.loc[d] = on
    return pos


def in01():
    for nm, cols in (("new18", NEW), ("ref SPY,QQQ", ["SPY", "QQQ"])):
        k = 4 if len(cols) > 2 else 2
        A = I[cols] < .2
        o, ra = swing(cap(A, k), nxt, bill1, close_bps(cols), spy1); log("IN01", "A " + nm, P0, o)
        o, _ = swing(cap(hold(I[cols], .2, .5, 5), k), nxt, bill1, close_bps(cols), spy1); log("IN01", "B " + nm, P0, o)
        if k == 4:
            s = F.since("15:40")
            o, _ = swing(cap(A & s[cols].lt(s["SPY"], axis=0)), nxt, bill1, close_bps(cols), spy1); log("IN01", "C " + nm, P0, o)


def in01_years():
    """Look 4 at IN01: the same A at 2 bp a side for all funds, year by year, and without 2020."""
    A = cap(I[NEW] < .2)
    o, r = swing(A, nxt, bill1, pd.Series(2.0, NEW), spy1)
    o["years"] = (r.groupby(r.index.year).sum() * 100).round(1).to_dict()
    x = r[r.index.year != 2020]
    o["without_2020"] = {k: stats(x, spy1)[k] for k in ("ann", "sharpe", "alpha", "alpha_t")}
    log("IN01", "A new18 at 2 bp", P0, o)


def in04():
    r = F.at("15:45")[BIG4] / F.at("15:00")[BIG4] - 1
    z = r / r.rolling(60, min_periods=20).std().shift(1)
    vix = cbind("VIX").shift(1).reindex(F.days)                           # yesterday's close is known
    sig = (z < -1).astype(float) / 4
    n = F.night_to("09:35")[BIG4].sub(bill1, axis=0)
    log("IN04", "A", P0, book(sig, n, 1.0, spy1) | {"bp_all_nights": round(n.mean().mean() * 1e4, 1)})
    o, _ = swing(sig, nxt, bill1, close_bps(BIG4), spy1); log("IN04", "B", P0, o)
    hv = vix > vix.rolling(60).median()
    log("IN04", "C", P0, book(sig.mul(hv, axis=0), n, 1.0, spy1) | {"bp_nights_highvix": round(n[hv].mean().mean() * 1e4, 1)})


def in02():
    """Always in the fund except after a break: out from T to the next close."""
    s = pd.DataFrame({c: F.cc[c].reindex(F.days) for c in ("SPY", "QQQ")})
    sd = s.rolling(20).std().shift(1)
    for f in ("SPY", "QQQ"):
        base = stats(s[f] - F.bill, F.spy)
        log("IN02", f"held {f}", P0, base)
        for v, T in (("A", "12:00"), ("B", "14:00"), ("C", "15:40")):
            z = F.since(T)[f]
            brk = z / sd[f] < -1
            out = brk.shift(1, fill_value=False)                          # out through the whole of the day after
            part = (1 + z) * F.fill(T)[f] / F.at(T)[f] - 1 if v != "C" else s[f]
            r = s[f] - F.bill
            net = r.where(~brk, part - F.bill).where(~out, 0.0)
            # a break seen on a day spent out keeps the book out for one more day; no trade then
            flip = (brk != out).astype(float) * (1 if v == "C" else 1)
            net = net - flip * 2e-4
            av = r - net
            o = stats(net, F.spy) | {"breaks": int(brk.sum()), "given_up_per_break_bp": round(av.sum() / brk.sum() * 1e4, 1),
                                     "dd_of_constant_share_same_vol": round(base["dd"] * net.std() / r.std(), 1)}
            log("IN02", f"{v} {f}", P0, o)


if __name__ == "__main__":
    import sys
    for f in sys.argv[1:] or ("in01", "in04", "in02"):
        globals()[f]()
