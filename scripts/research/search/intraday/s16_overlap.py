# ruff: noqa  (exploratory search code)
"""IN24 against the desk's weak-close rule (index_reversal_live: SPY and QQQ, 15:40, low close in the day's range)."""
from lib import *
from s12_more import sig
import s01_swing as s1

F = s1.F
r24 = sum((sig(f)[2] * (sig(f)[0] - 2e-4)).reindex(F.days).fillna(0) / 2 for f in ("SPY", "QQQ"))
w = s1.cap(s1.ibs(F)[["SPY", "QQQ"]] < .15, 2)
_, rr = swing(w, F.next_cc, s1.bill1, close_bps(["SPY", "QQQ"]), None)
rr = rr.shift(1).fillna(0)                                                # booked on the day it is earned
a, b = stats(r24, F.spy), stats(rr, F.spy)
X = np.column_stack([np.ones(len(rr)), rr, F.spy]); y = r24.values
be, *_ = np.linalg.lstsq(X, y, rcond=None); u = y - X @ be
t = be / np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (u @ u) / (len(y) - 3))
log("IN24", "overlap with the weak-close rule", "2016-02..2021-12", dict(in24_sharpe=a["sharpe"], weak_close_sharpe=b["sharpe"], corr=round(r24.corr(rr), 2),
    alpha_over_both=round(be[0] * 25200, 2), alpha_t=round(t[0], 2), half_half_sharpe=stats((r24 + rr) / 2)["sharpe"]))
