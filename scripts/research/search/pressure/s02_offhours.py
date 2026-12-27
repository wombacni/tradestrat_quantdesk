# ruff: noqa
"""P05 pre-market moves, P06 after-hours moves, P07 closing auction on the tape, P08 and P10 the official crosses (Nasdaq-100). Variants fixed in pressure.md.
Within-day trades: day t is the trading day, everything used is known by 9:30 of t."""
from lib import *
import sys
B = Base(); w = B.w
np.seterr(all="ignore")
yc = sh(w["price"], 1)
B.ok = (B.grp > 0) & (yc >= 5) & (B.dv >= 5e6) & (B.sig > 0) & np.isfinite(w["last"]); B.ok[:B.i0] = False
noact = w["act"] <= .001                                                    # no split, spin-off or large dividend this morning
ok = B.ok & noact & ~sh(B.susp.astype("float32"), 1).astype(bool)
bp = lambda a, b: ((a / b - 1) * 1e4).astype("float32")
R = {"0931_close": bp(w["last"], w["F0931"]), "0931_1031": bp(w["F1031"], w["F0931"]), "1001_close": bp(w["last"], w["F1001"])}
c_in = B.cost(5); cC, c1 = c_in + B.cost(370), c_in + B.cost(60)
which = sys.argv[1:] or ["P05", "P06", "P07", "P08", "P10"]
late = {"0936": bp(w["last"], w["F0936"]), "1001": bp(w["last"], w["F1001"]), "open": bp(w["last"], w["o930"])}
def go(i, v, e, r, c, h=1, **k): return study(B, i, v, e & ok, r, c, h, pool=ok, dfill=w["D0931"], **k)
if "P05" in which:
    g = (w["pre_last"] / yc - 1) / B.sig; s = w["pre_dv"] / B.dv
    thin, heavy = (s > 0) & (s < .001), s > .02
    dn, up = g <= -.75, g >= .75
    l1 = {"0936": bp(w["F1031"], w["F0936"]), "open": bp(w["F1031"], w["o930"])}
    if "cuts" not in sys.argv: go("P05", "A down thin 9:31-10:31", dn & thin, R["0931_1031"], c1, plain=ok & dn, others=l1)
    if "cuts" not in sys.argv: go("P05", "B down thin 9:31-close", dn & thin, R["0931_close"], cC, plain=ok & dn, others=late)
    if "cuts" not in sys.argv: go("P05", "C up heavy 9:31-close", up & heavy, R["0931_close"], cC, plain=ok & up, others=late)
    if "cuts" not in sys.argv: go("P05", "mirror up thin 9:31-close", up & thin, R["0931_close"], cC, plain=ok & up, others=late, side=-1)
    if "cuts" in sys.argv:                                                  # after the first look: what the one figure that stands out is made of
        m = dn & heavy; ern = w["earn"] > 0; ten = w["pre_last"] / yc - 1 <= -.10
        for nm, q in (("earnings", ern), ("no earnings", ~ern), ("down 10%", ten), ("less than 10%", ~ten)):
            go("P05", "cut: down heavy, " + nm, m & q, R["0931_close"], cC, others=late, side=-1, note="after the first look")
        r5 = (sh(w["tr"], -4) / w["tr"] * w["price"] / w["F1001"] - 1).astype("float32") * 1e4
        go("P05", "cut: down heavy, buyer from 10:01, 5 days", m, r5, B.cost(31) + B.cost(370), h=5, note="after the first look")
        sys.exit()
    go("P05", "mirror down heavy 9:31-close", dn & heavy, R["0931_close"], cC, plain=ok & dn, others=late, side=-1)
if "P06" in which:
    ah = (w["post_last"] / w["price"] - 1) / B.sig0; s = w["post_dv"] / B.dv
    thin, heavy = (s > 0) & (s < .001), s > .01
    # measurement: how much of the evening move is in the next open, and how much is left for the session
    e = sh((np.abs(ah) >= .75).astype("float32"), 1) == 1
    for nm, q in (("thin", thin), ("heavy", heavy)):
        z = e & (sh(q.astype("float32"), 1) == 1) & ok
        x = sh(w["post_last"], 1)[z] / yc[z] - 1; y = w["o930"][z] / yc[z] - 1; k = w["last"][z] / w["o930"][z] - 1
        u = np.isfinite(x) & np.isfinite(y) & np.isfinite(k); x, y, k = (np.clip(a[u], -.3, .3) for a in (x, y, k))
        o = dict(n=int(u.sum()), share_kept_at_open=round(float((x * y).sum() / (x * x).sum()), 2), session_per_evening=round(float((x * k).sum() / (x * x).sum()), 3), same_sign_open=round(float((np.sign(x) == np.sign(y)).mean()), 2))
        print("P06 measure", nm, o); write("P06", "measure " + nm, o)
    f = lambda m: sh(m.astype("float32"), 1) == 1
    go("P06", "A up heavy, next 9:31-close", f((ah >= .75) & heavy), R["0931_close"], cC, plain=ok & f(ah >= .75), others=late)
    go("P06", "B down thin, next 9:31-close", f((ah <= -.75) & thin), R["0931_close"], cC, plain=ok & f(ah <= -.75), others=late)
    r5 = (sh(w["tr"], -4) / w["tr"] * w["price"] / w["F0931"] - 1).astype("float32") * 1e4
    go("P06", "C down heavy, next 9:31, 5 days", f((ah <= -.75) & heavy), r5, cC, h=5, plain=ok & f(ah <= -.75))
def auction(i, ratio, gap, base):
    """ratio, gap: dated by the evening t-1 already shifted to the trading day t."""
    q = rank_in(np.where(base, gap, np.nan), ok & base, B.grp); low = q <= .1
    e = low & (ratio >= 2)
    kw = dict(plain=ok & base & low)
    go(i, "A next 9:31-close", e, R["0931_close"], cC, others=late, **kw)
    go(i, "B auction price to next open (cannot be filled)", e, bp(w["o930"], yc), c_in + sh(B.cost(370), 1), **kw)
    r3 = (sh(w["tr"], -2) / w["tr"] * w["price"] / w["F1001"] - 1).astype("float32") * 1e4
    go(i, "C next 10:01, 3 days", e, r3, B.cost(31) + B.cost(370), h=3, **kw)
if "P07" in which:
    a = w["a_sh"] / (w["reg_sh"] + w["a_sh"])
    auction("P07", sh(a / roll(a, 20, "median", 1), 1), sh((w["a_px"] / w["last"] - 1) / B.sig0, 1), np.isfinite(sh(w["a_px"], 1)))
if "P08" in which or "P10" in which:
    c = pd.read_parquet(STORE / "ext/databento/crosses.parquet"); c = c[(c.date <= CUT) & c.official]
    ri, ci = w.days.get_indexer(c.date), w.names.get_indexer(c.ticker); u = (ri >= 0) & (ci >= 0)
    X = {}
    for n in ("open_cross", "open_size", "close_cross", "close_size"):
        z = np.full(yc.shape, np.nan, dtype="float32"); z[ri[u], ci[u]] = c[n].to_numpy()[u]; X[n] = z
    from quantdesk import universes
    nd = universes.interval_mask(universes.intervals("ndx100"), w.days).reindex(columns=w.names, fill_value=False).to_numpy()
    ok = ok & nd
    if "P08" in which:
        a = X["close_size"] / w["reg_sh"]
        auction("P08", sh(a / roll(a, 20, "median", 1), 1), sh((X["close_cross"] / w["last"] - 1) / B.sig0, 1), np.isfinite(sh(X["close_cross"], 1)))
    if "P10" in which:
        os_ = X["open_size"] * B.cum; big = os_ / roll(os_, 20, "median", 1) >= 3
        d = (X["open_cross"] / w["pre_last"] - 1) / B.sig; g = (X["open_cross"] / yc - 1) / B.sig
        go("P10", "A cross under pre-market, 9:31-10:31", big & (d <= -.25), R["0931_1031"], c1, plain=ok & (d <= -.25))
        go("P10", "B cross over pre-market, 9:31-close", big & (d >= .25), R["0931_close"], cC, plain=ok & (d >= .25), others=late)
        go("P10", "C cross 1 sigma under the close, 9:31-close", big & (g <= -1), R["0931_close"], cC, plain=ok & (g <= -1), others=late)
