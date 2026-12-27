# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Replication on years the fund screens of batch5 did not contain. Chosen by one rule after batch5: every variant with the
sign of its thesis (or, ev52 B, no thesis) and |t| above 2 for which older data exist; same window, no change, fixed before this run.
ev38: small minus large (French SMB, daily) into the end of June, 1984 (first year of the Russell 2000) to 2003, when the lists changed on
the last session of June. ev49: US market (French, above T-bills) November to April, 1927-1992. ev52 B: US market, 5 sessions after
the tax day, 1955-1992. Also ev38 on IWM minus its beta to SPY, and ev44 C on XOP minus its beta to XLE (is it only market risk?)."""
import batch5 as b
import newsy2 as n2

f = n2.d
smb, mk = f["SMB"], f["Mkt-RF"]
E1 = lambda ix: [(i - 4, i) for i in b.ends(ix) if ix[i].month == 6]  # noqa: E731
b.show("ev38", "history of A: SMB last 5 sessions of June", "x-y", E1, y=smb["1984":"2003"])
b.show("ev38", "history of C: SMB whole June", "x-y", b.months([6]), y=smb["1984":"2003"])
b.show("ev49", "history of A: US market November to April", "x", b.months([11, 12, 13, 14, 15, 16]), y=mk["1927":"1992"])
b.show("ev52", "history of B: US market 5 sessions after tax day", "x", b.around(b.taxd(), 1, 5), y=mk["1955":"1992"])


def resid(p, q):
    x, z = b.fund(p) - b.rate(b.fund(p).index), b.fund(q) - b.rate(b.fund(q).index)
    x, z = x.align(z, "inner")
    be = (x.rolling(250).cov(z) / z.rolling(250).var()).shift(2)
    return (x - be * z).dropna()


d = b.day("RUSSELL_RECONSTITUTION_CLOSE")
b.show("ev38", "check of A: IWM less its beta to SPY", "x-y", b.around(d, -4, 0), y=resid("IWM", "SPY"))
b.show("ev44", "check of C: XOP less its beta to XLE", "x-y", b.months([2, 3, 4]), y=resid("XOP", "XLE"))

# placebo, added after the lines above were seen (one more look): is June special, or do small companies gain at every quarter end?
Q = lambda ix: [(i - 4, i) for i in b.ends(ix) if ix[i].month in (3, 9, 12)]  # noqa: E731
b.show("ev38", "placebo: SMB last 5 sessions of March, Sept, Dec, 1984-2003", "x-y", Q, y=smb["1984":"2003"])
b.show("ev38", "placebo: IWM-SPY last 5 sessions of March, Sept, Dec, 2004-2021", "x-y", Q, y=b.ser("IWM-SPY")["2004":])
