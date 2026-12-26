# ruff: noqa  (exploratory search code)
"""IN22 sit out the session after an up session (found as the mirror of IN11 C, so SPY and QQQ are seen data).
Sold at the opening auction, bought back at the closing auction; decision in the evening, one a day."""
import sys

from lib import *

E = etf(("adj_close", "adj_open"), tick=EQ + ["VTI", "RSP", "EWJ", "EWG", "EWU", "IYR", "TLT", "GLD", "HYG", "BIL"])


def parts(f):
    c, o = E["adj_close"][f].dropna(), E["adj_open"][f].dropna()
    return o / c.shift(1) - 1, c / o - 1


def rule(f, thr=0.0, a="2010", b="2021", bps=2.0):
    nt, ss = parts(f)
    sd = ss.rolling(60, min_periods=20).std()
    off = (ss > thr * sd).shift(1, fill_value=False)
    full = (1 + nt) * (1 + ss) - 1
    r = (1 + nt) * (1 + ss.where(~off, 0)) - 1 - off * 2 * bps / 1e4
    return full[a:b], r[a:b], ss[a:b], off[a:b]


def show(f, thr, a, b, bps, var):
    full, r, ss, off = rule(f, thr, a, b, bps)
    bill = E["adj_close"]["BIL"].pct_change().reindex(full.index).fillna(0) if a >= "2010" else 0 * full
    h, s = stats(full - bill), stats(r - bill, full - bill)
    q = off.mean()
    mix = full - bill - q * ss                                            # the same share of every session left out, free of cost
    o = dict(held_ann=h["ann"], held_sharpe=h["sharpe"], held_dd=h["dd"], ann=s["ann"], vol=s["vol"], sharpe=s["sharpe"], dd=s["dd"], halves=s["halves"],
             alpha=s["alpha"], alpha_t=s["alpha_t"], constant_sharpe=stats(mix)["sharpe"], constant_dd=stats(mix)["dd"], skipped=round(q, 2),
             skipped_bp=round(ss[off].mean() * 1e4, 1), kept_bp=round(ss[~off].mean() * 1e4, 1), t=round(tdiff(ss[off], ss[~off]), 2))
    log("IN22", f"{var} {f} at {bps:g} bp", f"{a}..{b}", o)
    return o


if __name__ == "__main__":
    for f in ("QQQ", "SPY"):
        for a, b in (("2000", "2009"), ("2010", "2021")):
            show(f, 0, a, b, 2.0, "A up")
            show(f, .5, a, b, 2.0, "B up over 0.5 sd")
    for f in ["IWM", "DIA", "MDY"]:
        for a, b in (("2001", "2009"), ("2010", "2021")):
            show(f, 0, a, b, 2.0, "A up")
    for a, b in (("2001", "2009"), ("2010", "2021")):
        rows = {}
        for f in SECT + ["SMH", "KRE", "XBI", "EEM", "EFA", "FXI", "VTI", "RSP", "EWJ", "EWG", "EWU", "IYR", "TLT", "GLD", "HYG"]:
            nt, ss = parts(f)
            if ss.index[0] > pd.Timestamp(a + "-12-31"):
                continue
            ss = ss[a:b]
            off = (ss > 0).shift(1, fill_value=False)
            rows[f] = (round(ss[off].mean() * 1e4, 1), round(ss[~off].mean() * 1e4, 1), round(tdiff(ss[off], ss[~off]), 1))
        log("IN22", "A up, other funds: bp after up / after down / t", f"{a}..{b}", rows)
