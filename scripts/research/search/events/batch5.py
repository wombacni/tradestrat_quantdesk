# ruff: noqa: E501, E702, E731, E741, B023, B905, B007, F841, SIM105, C416, UP
"""Second pass: calendar and flow effects in FUNDS. All variants fixed here before any figure was seen (26 Dec 2026).
Windows are (first day held, last day held); the order is filled at the close before the first day held. Calendars are
known in advance, so this needs no signal; where a rule uses a price (ev36) the price is one close older than the fill.
Pairs: long minus short, both legs cost 5 bp a side. Figure: mean per window, minus the fund's own average return over as
many days ("extra"), t across windows, halves. Nothing after 2021-12-31.

ev36 quarter-end rebalancing (pensions, balanced funds sell the winner): SPY against TLT, 2002-2021, sign = against the quarter's
     relative move. A last 5 sessions of the quarter; B as A only when the move is larger than the median of its own past;
     C first 5 sessions of the new quarter with the opposite sign (pressure comes back). (stockbond_flow tested month ends.)
ev37 option and volatility-index settlement (dealers' hedges expire): SPY. A 3 sessions to the VIX settlement day; B the 5 sessions after
     the monthly expiry; C the 5 sessions after the quarterly expiry. (Expiry week itself: x_option_expiry_week, nothing.)
ev38 Russell reconstitution (index funds must trade on the last Friday of June): IWM minus SPY, 2004-2021. A 5 sessions to the
     close; B 5 sessions after; C from the first session of June to the close.
ev39 day before exchange holidays (short sellers cover, few sellers): A SPY 1993; B IWM 2000; C QQQ day after the holiday.
ev40 tax-loss selling ends, small companies recover: A IWM minus SPY, last 5 sessions of December and first 5 of January;
     B IWM minus SPY whole January; C IWC minus SPY as A.
ev41 commodity funds roll in sessions 5 to 9 of the month (forced sale of the near contract): A USO sessions 5-9;
     B USL minus USO sessions 5-9; C USL minus USO sessions 1-4 (others go ahead).
ev42 bond premium earned on announcement days (jobs, CPI, Fed): A TLT; B IEF; C TLT on the session before.
ev43 quarterly refunding (three big auctions in a week): TLT 2002-2021. A 5 sessions to the 30-year auction in Feb, May, Aug, Nov; B 10
     sessions after it; C 10 sessions after the other 30-year auctions.
ev44 oil sector before the driving season (refineries change to summer fuel, stocks are built): February to April. A XLE minus SPY; B UGA; C XOP minus XLE.
ev45 gold demand before the Indian wedding season and Christmas: GLD. A September; B September and November (Baur 2013); C January and February.
ev46 retailers before Thanksgiving (attention to holiday sales): A XRT minus SPY, 20 sessions to the day before; B XLY minus SPY same; C XRT minus SPY 20 sessions after.
ev47 Lunar New Year (bonuses paid before, local buyers): EWH, EWT, EWS, EWM, FXI equal weight minus EFA. A 5 sessions before the holiday's eve; B 5 sessions
     after; C EWH alone as A.
ev48 Japan's new financial year (institutions put new money to work in April; books are closed in March): EWJ minus EFA. A April; B last 10 sessions of March; C EWJ alone, April.
ev49 winter half-year (Bouman and Jacobsen 2002; less risk taken in the holiday months): A SPY Nov-Apr; B 17 country funds equal weight Nov-Apr; C SPY Nov-Apr minus
     IEF (as a switch: stocks in winter, bonds in summer).
ev51 municipal bond coupons and redemptions of 1 January, 1 June and 1 July are reinvested: MUB minus half of IEF. A 15 Dec to 31 Jan; B 15 June to 31 August;
     C 20 sessions to the tax day in April (holders sell to pay taxes, expected negative).
ev52 retirement-account deposits before the tax day: A SPY 10 sessions to the tax day; B SPY 5 sessions after.
ev53 pay-day savings plans (15th of the month): A SPY, the 3 sessions from the first session on or after the 15th; B IWM same."""
import sys

import evlib as e
import numpy as np
import pandas as pd

F = {}


def fund(k):
    if k not in F:
        d = pd.read_parquet(e.STORE / "ext/etf_daily/clean/daily.parquet", filters=[("ticker", "==", k)], columns=["adj_close"])
        F[k] = d[d.index <= e.CUT].sort_index()["adj_close"].astype(float).pct_change().dropna()
    return F[k]


def rate(ix):
    x = pd.read_csv(e.STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date").iloc[:, 0]
    return (x / 100 / 252).reindex(ix, method="ffill").fillna(0)


def ser(spec):
    """'SPY' = above T-bills; 'A-B' = pair; a list = equal weight; 'MUB-.5IEF'."""
    if isinstance(spec, list):
        return pd.concat([fund(k) for k in spec], axis=1).mean(axis=1)
    if "-.5" in spec:
        a, b = spec.split("-.5"); a, b = fund(a).align(fund(b), "inner"); return a - .5 * b - .5 * rate(a.index)
    if "-" in spec:
        a, b = spec.split("-"); a, b = fund(a).align(fund(b), "inner"); return a - b
    return fund(spec) - rate(fund(spec).index)


def show(idea, nm, spec, win, sign=None, pair=None, y=None, exp=1):
    y = ser(spec) if y is None else y
    ix = y.index; v = y.to_numpy(); mu = v.mean()
    pair = ("-" in spec if isinstance(spec, str) else False) if pair is None else pair
    c = 10e-4 * (2 if pair else 1)
    R, D, inn = [], [], np.zeros(len(v), bool)
    for j, (a, b) in enumerate(win(ix)):
        if a is None or a < 0 or b >= len(v) or b < a:
            continue
        g = 1 if sign is None else sign[j]
        if not np.isfinite(g) or g == 0:
            continue
        R.append(g * v[a:b + 1].sum() - (0 if sign is not None else mu * (b - a + 1))); D.append((ix[b], g * v[a:b + 1].sum(), b - a + 1)); inn[a:b + 1] = True
    R = np.array(R) * 1e4; G = np.array([d[1] for d in D]) * 1e4; n = len(R); h = n // 2
    t = lambda q: q.mean() / q.std(ddof=1) * len(q) ** .5  # noqa: E731
    yr = (ix[-1] - ix[0]).days / 365.25
    s = (f"{n} windows of {np.mean([d[2] for d in D]):.0f} days; mean {G.mean():.0f} bp, net {G.mean()-c*1e4:.0f}, extra {R.mean():.0f} (t {t(R):.2f}; halves {R[:h].mean():.0f}/{R[h:].mean():.0f}), "
         f"median {np.median(G):.0f}, {np.mean(G > 0):.0%} up, without best two {np.sort(R)[:-2].mean():.0f}; net {(G.mean()-c*1e4)*n/yr/100:.1f}%/y")
    print(f"{idea} {nm:52s} {s}")
    e.log(idea, nm, f"{ix[0].year}-{ix[-1].year}", s)
    return R, D


# windows
M = lambda ix: pd.PeriodIndex(ix, freq="M")  # noqa: E731


def ends(ix):
    p = M(ix); k = np.flatnonzero(p[1:] != p[:-1]); return k                          # last session of each month (complete months)


def around(days, a, b):
    """window from a to b sessions relative to the session of the day (0 = that session)."""
    def f(ix):
        o = []
        for d in days:
            i = ix.searchsorted(pd.Timestamp(d))
            o.append((i + a, i + b) if 0 < i < len(ix) and (ix[i] - pd.Timestamp(d)).days < 5 else (None, 0))
        return o
    return f


def months(ms):
    def f(ix):
        p = pd.Series(range(len(ix)), index=ix); o = []
        for y in range(ix[0].year, ix[-1].year + 1):
            run = []
            for m in ms:
                yy = y + (m > 12); q = p[(ix.year == yy) & (ix.month == (m - 1) % 12 + 1)]
                if len(q) > 15:
                    run.append((q.iloc[0], q.iloc[-1]))
            if len(run) == len(ms):
                o += [(run[0][0], run[-1][1])] if ms == list(range(ms[0], ms[-1] + 1)) else run
        return o
    return f


def dates(a, b):
    """window from month-day a to month-day b (b may lie in the next year)."""
    def f(ix):
        o = []
        for y in range(ix[0].year, ix[-1].year + 1):
            i = ix.searchsorted(pd.Timestamp(y, *a)); j = ix.searchsorted(pd.Timestamp(y + (b < a), *b), side="right") - 1
            if i > 0 and j < len(ix) - 1 and pd.Timestamp(y, *a) > ix[0]:
                o.append((i, j))
        return o
    return f


def sess(a, b):
    def f(ix):
        k = np.r_[-1, ends(ix)]; return [(i + a, i + b) for i in k[1:]]
    return f


EV = pd.read_parquet(e.STORE / "ext/calendars/clean/events.parquet"); EV["date"] = pd.to_datetime(EV["date"]); EV = EV[EV["date"] <= e.CUT]
day = lambda *k: EV[EV["event"].isin(k) & EV["scheduled"].astype(bool)]["date"].drop_duplicates().sort_values()  # noqa: E731


def ev36():
    a, b = fund("SPY").align(fund("TLT"), "inner"); y = a - b; ix = y.index
    k = ends(ix); q = np.array([i for i in k if ix[i].month in (3, 6, 9, 12)])
    st = {i: j for i, j in zip(q[1:], q[:-1])}
    sg, mv = [], []
    for i in q[1:]:
        m = y.iloc[st[i] + 1:i - 5].sum(); mv.append(m); sg.append(-np.sign(m))        # known one close before the fill at i-5
    big = [np.nan if j < 8 else (s if abs(mv[j]) > np.median(np.abs(mv[:j])) else 0) for j, s in enumerate(sg)]
    w = lambda ix: [(i - 4, i) for i in q[1:]]  # noqa: E731
    show("ev36", "A laggard minus leader, last 5 sessions of quarter", "SPY-TLT", w, sg)
    show("ev36", "B as A after moves above the past median", "SPY-TLT", w, big)
    show("ev36", "C leader minus laggard, first 5 sessions after", "SPY-TLT", lambda ix: [(i + 1, i + 5) for i in q[1:]], [-s for s in sg])


def ev37():
    x = pd.read_parquet(e.STORE / "ext/calendars/clean/expiries.parquet"); x["date"] = pd.to_datetime(x["date"]); x = x[x["date"] <= e.CUT]
    mo = x[x["kind"] == "MONTHLY_OPTIONS"]
    show("ev37", "A SPY 3 sessions to VIX settlement", "SPY", around(x[x["kind"] == "VIX_MONTHLY"]["date"], -2, 0))
    show("ev37", "B SPY 5 sessions after monthly expiry", "SPY", around(mo["date"], 1, 5))
    show("ev37", "C SPY 5 sessions after quarterly expiry", "SPY", around(mo[mo["triple_witching"].astype(bool)]["date"], 1, 5))


def ev38():
    d = day("RUSSELL_RECONSTITUTION_CLOSE")
    show("ev38", "A IWM-SPY 5 sessions to the close", "IWM-SPY", around(d, -4, 0))
    show("ev38", "B IWM-SPY 5 sessions after", "IWM-SPY", around(d, 1, 5))
    show("ev38", "C IWM-SPY June to the close", "IWM-SPY", lambda ix: [(ix.searchsorted(pd.Timestamp(z.year, 6, 1)), ix.searchsorted(z)) for z in d])


def ev39():
    h = pd.read_parquet(e.STORE / "ext/calendars/clean/nyse_closures.parquet"); h["date"] = pd.to_datetime(h["date"])
    h = h[(h["type"] == "holiday") & h["scheduled"].astype(bool) & (h["date"] <= e.CUT)]["date"].sort_values()
    pre = lambda ix: [(i - 1, i - 1) for i in ix.searchsorted(h) if i > 1 and i < len(ix)]  # noqa: E731
    post = lambda ix: [(i, i) for i in ix.searchsorted(h) if i > 1 and i < len(ix)]  # noqa: E731
    show("ev39", "A SPY day before holidays", "SPY", pre); show("ev39", "B IWM day before holidays", "IWM", pre)
    show("ev39", "C QQQ day after holidays", "QQQ", post)


def ev40():
    w = lambda ix: [(i - 4, i + 5) for i in ends(ix) if ix[i].month == 12]  # noqa: E731
    show("ev40", "A IWM-SPY last 5 + first 5 sessions", "IWM-SPY", w); show("ev40", "B IWM-SPY January", "IWM-SPY", months([1]))
    show("ev40", "C IWC-SPY last 5 + first 5 sessions", "IWC-SPY", w)


def ev41():
    show("ev41", "A USO sessions 5-9", "USO", sess(5, 9)); show("ev41", "B USL-USO sessions 5-9", "USL-USO", sess(5, 9))
    show("ev41", "C USL-USO sessions 1-4", "USL-USO", sess(1, 4))


def ev42():
    d = day("EMPLOYMENT", "CPI", "FOMC_SCHEDULED")
    show("ev42", "A TLT on jobs, CPI, Fed days", "TLT", around(d, 0, 0)); show("ev42", "B IEF same", "IEF", around(d, 0, 0))
    show("ev42", "C TLT the session before", "TLT", around(d, -1, -1))


def ev43():
    from bondauction import T
    d = T("30-Year"); rf_ = d.dt.month.isin([2, 5, 8, 11])
    show("ev43", "A TLT 5 sessions to refunding 30y auction", "TLT", around(d[rf_], -4, 0))
    show("ev43", "B TLT 10 sessions after it", "TLT", around(d[rf_], 1, 10)); show("ev43", "C TLT 10 sessions after other 30y auctions", "TLT", around(d[~rf_], 1, 10))


def ev44():
    for v, s in zip("ABC", ("XLE-SPY", "UGA", "XOP-XLE")):
        show("ev44", f"{v} {s} February to April", s, months([2, 3, 4]))


def ev45():
    show("ev45", "A GLD September", "GLD", months([9])); show("ev45", "B GLD September and November", "GLD", months([9, 11])); show("ev45", "C GLD January, February", "GLD", months([1, 2]))


def ev46():
    h = [max(d for d in pd.date_range(f"{y}-11-22", f"{y}-11-28") if d.weekday() == 3) for y in range(1998, 2022)]
    show("ev46", "A XRT-SPY 20 sessions to Thanksgiving", "XRT-SPY", around(h, -20, -1)); show("ev46", "B XLY-SPY same", "XLY-SPY", around(h, -20, -1))
    show("ev46", "C XRT-SPY 20 sessions after", "XRT-SPY", around(h, 0, 19))


def ev47():
    # Lunar New Year days (from memory, public calendar)
    L = ("1997-02-07 1998-01-28 1999-02-16 2000-02-05 2001-01-24 2002-02-12 2003-02-01 2004-01-22 2005-02-09 2006-01-29 2007-02-18 2008-02-07 2009-01-26 "
         "2010-02-14 2011-02-03 2012-01-23 2013-02-10 2014-01-31 2015-02-19 2016-02-08 2017-01-28 2018-02-16 2019-02-05 2020-01-25 2021-02-12").split()
    y = ser(["EWH", "EWT", "EWS", "EWM", "FXI"]); y, z = y.align(fund("EFA"), "inner"); y = y - z
    show("ev47", "A five Asian funds minus EFA, 5 sessions before", "x-y", around(L, -6, -2), y=y); show("ev47", "B same, 5 sessions after", "x-y", around(L, 0, 4), y=y)
    show("ev47", "C EWH minus EFA before", "EWH-EFA", around(L, -6, -2))


def ev48():
    show("ev48", "A EWJ-EFA April", "EWJ-EFA", months([4])); show("ev48", "B EWJ-EFA last 10 sessions of March", "EWJ-EFA", lambda ix: [(i - 9, i) for i in ends(ix) if ix[i].month == 3])
    show("ev48", "C EWJ April", "EWJ", months([4]))


def ev49():
    w = months([11, 12, 13, 14, 15, 16])
    show("ev49", "A SPY November to April", "SPY", w)
    y = ser("EWA EWC EWD EWG EWH EWI EWJ EWL EWM EWN EWP EWQ EWS EWU EWW EWT EWY".split()); y = y - rate(y.index)
    show("ev49", "B 17 country funds November to April", "x", w, y=y); show("ev49", "C SPY minus IEF November to April", "SPY-IEF", w)


def ev51():
    tx = pd.read_parquet(e.STORE / "ext/calendars/clean/tax_days.parquet"); print(tx.head(2).to_string())
    s = "MUB-.5IEF"
    show("ev51", "A MUB less half IEF, 15 Dec to 31 Jan", s, dates((12, 15), (1, 31))); show("ev51", "B same, 15 June to 31 August", s, dates((6, 15), (8, 31)))
    show("ev51", "C same, 20 sessions to the tax day", s, around([d for d in taxd()], -19, 0))


def taxd():
    tx = pd.read_parquet(e.STORE / "ext/calendars/clean/tax_days.parquet")
    c = next(c for c in tx.columns if "date" in c or "day" in c); d = pd.to_datetime(tx[c]).drop_duplicates().sort_values()
    return d[(d <= e.CUT) & d.dt.month.between(4, 7) & ~d.dt.month.eq(6)]


def ev52():
    show("ev52", "A SPY 10 sessions to the tax day", "SPY", around(taxd(), -9, 0)); show("ev52", "B SPY 5 sessions after", "SPY", around(taxd(), 1, 5))


def ev53():
    d = [pd.Timestamp(y, m, 15) for y in range(1993, 2022) for m in range(1, 13)]
    show("ev53", "A SPY 3 sessions from the 15th", "SPY", around(d, 0, 2)); show("ev53", "B IWM same", "IWM", around(d, 0, 2))


if __name__ == "__main__":
    for k in sys.argv[1:] or [k for k in dir() if k.startswith("ev") and k[2:].isdigit()]:
        try:
            globals()[k]()
        except Exception as err:
            print(k, "FAILED", repr(err))
