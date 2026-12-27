# ruff: noqa  (exploratory search code)
"""IN05 session/night parts of stock momentum, IN10 VIX residual, IN11 sessions skipped, IN15 quiet range,
IN17 data mornings, IN18 after the Fed, IN19 month-end hour."""
import sys

from lib import *

PER = "2016-02..2021-12"


def in05():
    from quantdesk import us_panel
    p = us_panel.load("r1000", "2017-02-01", "2021-12-31", lookback=252, extra=["SPY"], fields=("open",), verify=False)
    assert p.close.index.max() <= CUT
    cc = p.close.pct_change(fill_method=None)
    intr = (p.close / p.more["open"] - 1).clip(-.5, .5)
    night = ((1 + cc) / (1 + intr) - 1).clip(-.5, .5)
    li, ln, lc = np.log1p(intr), np.log1p(night), np.log1p(cc.clip(-.9, 3))
    sig = {"A session 12 months": li.rolling(252, min_periods=200).sum(), "B night 1 month": ln.rolling(21, min_periods=18).sum(),
           "C night minus session 1 month": ln.rolling(21, min_periods=18).sum() - li.rolling(21, min_periods=18).sum(),
           "ref plain 12 months": lc.rolling(252, min_periods=200).sum(), "ref plain 1 month": lc.rolling(21, min_periods=18).sum(),
           "ref all members": ln * 0 + 1}
    ok = p.member & ~p.suspect & (p.price > 5)
    ok["SPY"] = False
    fwd = cc.shift(-1)
    spy = cc["SPY"].shift(-1)
    days = cc.index[cc.index >= p.start]
    for v, s in sig.items():
        s = s.shift(1).where(ok)                                          # signal on data to t-1, traded at the close of t
        top = s.rank(axis=1, pct=True) > .8 if "all" not in v else s.notna()
        w = top.astype(float).div(top.sum(axis=1), axis=0)
        keep = pd.Series(range(len(w)), w.index) % 5 == 0
        w = w.where(keep, np.nan).ffill().loc[days]
        w = w.where(fwd.loc[days].notna(), 0)
        g = (w * fwd.loc[days].fillna(0)).sum(axis=1)
        to = w.diff().abs().sum(axis=1)
        net = g - to * 5e-4
        if "all" in v:
            allm = net
        o = stats(net, spy.loc[days]) | {"turnover_y": round(to.mean() * 252, 1)}
        d = net - spy.loc[days]
        o["minus_spy"] = round(d.mean() * 25200, 2); o["ir_spy"] = round(d.mean() / d.std() * 252**.5, 2)
        log("IN05", v, "2017-02..2021-12", o, "returns not in excess of bills")
        sig[v] = net
    for v in list(sig)[:5]:
        d = (sig[v] - allm).dropna()
        yr = (d.groupby(d.index.year).sum() * 100).round(1).to_dict()
        log("IN05", v + " minus all members", "2017-02..2021-12", dict(ann=round(d.mean() * 25200, 2), ir=round(d.mean() / d.std() * 252**.5, 2), years=yr))


def in10():
    e = etf(("open", "close", "adj_close", "adj_open"), tick=["SPY", "BIL"])
    c, o_ = e["adj_close"]["SPY"], e["adj_open"]["SPY"]
    r = c.pct_change()
    v = np.log(cbind("VIX").reindex(r.index)).diff()
    be = v.rolling(250).cov(r) / r.rolling(250).var()
    res = v - v.rolling(250).mean() - be * (r - r.rolling(250).mean())
    z = res / res.rolling(60).std().shift(1)
    oc = (c / o_ - 1).shift(-1)                                           # next session, open to close
    c2 = r.shift(-2)                                                      # traded at the next close, held a day
    for per, a, b in (("1994..2009", "1994", "2009"), ("2010..2021", "2010", "2021")):
        k = slice(a, b)
        for nm, m in (("A next open to close, z>1", oc), ("B next close to close, z>1", c2)):
            x, y = m[k][z[k] > 1], m[k][~(z[k] > 1)]
            log("IN10", nm, per, dict(days=len(x), bp=round(x.mean() * 1e4, 1), other=round(y.mean() * 1e4, 1), t=round(tdiff(x, y), 2)))
        x, y = c2[k][z[k] < -1], c2[k][~(z[k] < -1)]
        log("IN10", "C next close to close, z<-1", per, dict(days=len(x), bp=round(x.mean() * 1e4, 1), other=round(y.mean() * 1e4, 1), t=round(tdiff(x, y), 2)))


def in11():
    e = etf(("adj_close", "adj_open"), tick=["SPY", "QQQ", "BIL"])
    vix = cbind("VIX")
    for f in ("SPY", "QQQ"):
        c, o_ = e["adj_close"][f].dropna(), e["adj_open"][f].dropna()
        nt, ss = o_ / c.shift(1) - 1, c / o_ - 1
        vx = vix.reindex(c.index).ffill()
        cond = {"A VIX below 20-day mean": (vx < vx.rolling(20).mean()).shift(1), "B index above 10-day mean": (c > c.rolling(10).mean()).shift(1),
                "C session before was up": (ss > 0).shift(1)}
        for per, a, b in (("2000..2009", "2000", "2009"), ("2010..2021", "2010", "2021")):
            full = ((1 + nt) * (1 + ss) - 1)[a:b]
            spy = full
            log("IN11", f"{f} held", per, stats(full))
            for v, k in cond.items():
                k = k.fillna(True).astype(bool)
                r = ((1 + nt) * (1 + ss.where(k, 0)) - 1) - (~k) * 2 * 2e-4
                x, y = ss[k][a:b], ss[~k][a:b]
                log("IN11", f"{v} {f}", per, stats(r[a:b], spy) | dict(session_bp_on=round(x.mean() * 1e4, 1), session_bp_off=round(y.mean() * 1e4, 1), t=round(tdiff(x, y), 2)))


def in15():
    F = Funds()
    hi, lo = F.upto("high", 78 - 1, "max")[EQ], F.upto("low", 77, "min")[EQ]
    rg = hi - lo
    nr7 = (rg == rg.rolling(7).min())
    ins = (hi < hi.shift(1)) & (lo > lo.shift(1))
    C, FL = F.t["close"][EQ], F.t["fill"][EQ]
    bill1 = F.bill.shift(-1).fillna(0)
    for v, s in (("A narrowest of 7", nr7), ("B inside day", ins)):
        s = s.shift(1).fillna(False).astype(bool)
        lvl = hi.shift(1)
        rows = []
        for d, p in s.stack().items():
            if not p:
                continue
            day, t = d
            x = C[t].xs(day, level="date")
            b = x.index[(x.values > lvl.at[day, t]) & (x.index < 71)]     # a break seen by 15:30
            if len(b):
                e = FL[t].get((day, b[0] + 1), np.nan)
                rows.append((day, t, F.fill("15:55").at[day, t] / e - 1, F.C.at[day, t] / e * (1 + F.next_cc.at[day, t]) - 1 - bill1[day], F.C.at[day, t] / F.x("open", 0).at[day, t] - 1))
        q = pd.DataFrame(rows, columns=["day", "t", "close", "next", "day_ret"])
        for nm, col, cost in ((v, "close", 4.0), ("C " + v[2:] + ", next close", "next", 7.0)):
            g = q.groupby("day")[col].mean()
            yr = (g.groupby(g.index.year).mean() * 1e4).round(1).to_dict()
            log("IN15", nm, PER, dict(trades=len(q), days=len(g), gross_bp=round(q[col].mean() * 1e4, 2), t_by_day=round(g.mean() / g.std() * len(g)**.5, 2), cost_round_trip_bp=cost, years=yr))


def in17():
    F = Funds()
    ev = pd.read_parquet(EXT / "calendars/clean/events.parquet")
    ev = ev[ev.date <= CUT]
    d = F.days[F.days.isin(ev[ev.event.isin(["CPI", "EMPLOYMENT"])].date)]
    g = F.x("open", 0)[BIG4] / F.prev[BIG4] - 1
    for v, a, b in (("A 09:35 to 12:00", "09:35", "12:00"), ("B 09:35 to the close", "09:35", "15:55"), ("C 10:00 to the close", "10:00", "15:55")):
        x = (np.sign(g) * (F.fill(b)[BIG4] / F.fill(a)[BIG4] - 1)).mean(axis=1)
        on, off = x[x.index.isin(d)], x[~x.index.isin(d)]
        log("IN17", v, PER, dict(days=len(on), gross_bp=round(on.mean() * 1e4, 1), t=round(on.mean() / on.std() * len(on)**.5, 2), other_days_bp=round(off.mean() * 1e4, 1), t_other=round(off.mean() / off.std() * len(off)**.5, 2)))


def in18():
    F = Funds()
    ev = pd.read_parquet(EXT / "calendars/clean/events.parquet")
    d = F.days[F.days.isin(ev[(ev.event == "FOMC_SCHEDULED") & (ev.date <= CUT)].date)]
    for c in ("SPY", "QQQ", "TLT", "GLD"):
        m = F.at("14:30")[c] / F.at("14:00")[c] - 1
        a = (np.sign(m) * (F.fill("15:55")[c] / F.fill("14:35")[c] - 1))[d]
        k = F.C[c] / F.at("14:00")[c] - 1
        b = (-np.sign(k) * F.next_cc[c])[d]
        log("IN18", f"A follow, B next day against, {c}", PER, dict(events=len(d), a_bp=round(a.mean() * 1e4, 1), a_t=round(a.mean() / a.std() * len(a)**.5, 2), b_bp=round(b.mean() * 1e4, 1), b_t=round(b.mean() / b.std() * b.count()**.5, 2)))


def in19():
    F = Funds()
    m = pd.Series(F.cc.index, F.cc.index)
    last = pd.DatetimeIndex(m.groupby([m.dt.year, m.dt.month]).max())
    last = last[last.isin(F.days)]
    mr = F.cc[["SPY", "TLT"]].groupby([F.cc.index.year, F.cc.index.month]).transform(lambda x: (1 + x).cumprod()).shift(1).reindex(F.days)
    rel = (mr["SPY"] - mr["TLT"])[last]
    for v, c, sg in (("A SPY against the month", "SPY", -1), ("B TLT with the month", "TLT", 1)):
        x = sg * np.sign(rel) * (F.C[c] / F.fill("15:00")[c] - 1)[last]
        log("IN19", v, PER, dict(events=len(x), gross_bp=round(x.mean() * 1e4, 1), t=round(x.mean() / x.std() * len(x)**.5, 2)))


if __name__ == "__main__":
    for f in sys.argv[1:] or ("in05", "in10", "in11", "in15", "in17", "in18", "in19"):
        globals()[f]()
