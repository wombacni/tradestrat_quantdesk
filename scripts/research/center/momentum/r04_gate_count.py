# ruff: noqa: E501, B905
"""momentum-r04, count for the plan of the gate mo_semis_close. No direction is shown: every day gets one random sign.

Order known at 15:40: SOXL and SOXS net assets and SOXL's share weights from the last report FILED before the day, carried
by price (no flows, no later report). Event: SOXX over 2% from its last close to 15:40. Entry one minute later (open of the
bar 15:41), exit at the official close. Controls: S&P 500 and Nasdaq-100 members of the day outside semiconductors, the
three nearest in the move to 15:40, same direction. 2 January 2020 to 31 December 2021. Early closes left out.
Writes the case table (with returns, unsigned use only) to the scratch folder given as first argument.
"""
import glob
import os
import sys

import numpy as np
import pandas as pd

from quantdesk import minute_store as ms
from quantdesk import universes as un

OUT = sys.argv[1]
S = os.environ["QUANTDESK_STORE"] + "/ext/"
R = S + "sec_nport_holdings/raw/data/"
A, B = "2019-10-01", "2021-12-31"
SEMI = {"3674", "3559"}
SOFT = {"7370", "7371", "7372", "7373", "7374"}


def bars(s, days):
    b = ms.read_bars(s, A, B, session="regular", adjusted=False, source="alpaca")
    m, d = b.index.hour * 60 + b.index.minute, b.index.normalize()
    k = d.isin(days)
    b, m, d = b[k], m[k], d[k]
    o = pd.DataFrame({"p": b.close[m < 940].groupby(d[m < 940]).last()})
    e = b[(m >= 941) & (m < 946)]
    o["entry"] = e.open.groupby(e.index.normalize()).first()
    h = m >= 930
    o["half"] = (b.close * b.volume)[h].groupby(d[h]).sum()
    o["h20"] = o.half.shift().rolling(20, min_periods=10).median()
    return o


def daily(tick, table):
    d = pd.read_parquet(S + f"sharadar/clean/{table}.parquet", columns=["ticker", "date", "close", "closeunadj"],
                        filters=[("ticker", "in", list(tick)), ("date", ">=", pd.Timestamp("2019-09-20").date()), ("date", "<=", pd.Timestamp(B).date())])
    d["date"] = pd.to_datetime(d.date)
    d = d.sort_values(["ticker", "date"])
    d["prev"] = d.groupby("ticker").close.shift() * d.closeunadj / d.close  # last close on today's share basis
    return d.set_index(["ticker", "date"])


def cases(s, D, days):
    o = bars(s, days)
    if s not in D.index.get_level_values(0):
        return None
    o = o.join(D.loc[s][["closeunadj", "prev"]])
    o["mv"] = o.p / o.prev - 1
    o["r"] = 1e4 * np.log(o.closeunadj / o.entry)
    o["share"] = s
    return o.rename_axis("date").reset_index()


def main():
    cal = ms.sessions(A, B, source="alpaca")
    days = pd.DatetimeIndex(cal.index[~cal.early_close.astype(bool)]).normalize()
    have = set(ms.tickers(source="alpaca"))
    F = pd.concat([pd.read_parquet(f, columns=["accession_number", "series_name", "report_date", "filed_date", "net_assets"]) for f in glob.glob(R + "filings/**/*.parquet", recursive=True)])
    F["report_date"], F["filed_date"] = pd.to_datetime(F.report_date), pd.to_datetime(F.filed_date)
    F = F[F.filed_date <= B]
    rep = {x: F[F.series_name.str.contains(f"Direxion Daily Semiconductor {x} 3X", na=False)].sort_values("filed_date").drop_duplicates("report_date", keep="first") for x in ("Bull", "Bear")}
    print("reports", [(a.strftime("%Y-%m-%d"), b.strftime("%Y-%m-%d")) for a, b in zip(rep["Bull"].report_date, rep["Bull"].filed_date)])
    t = pd.read_parquet(S + "sharadar/clean/tickers.parquet", columns=["table", "ticker", "cusips", "siccode"])
    t = t[t.table.eq("stocks")]
    cu = {c: x for x, cs in zip(t.ticker, t.cusips) for c in str(cs).split()}
    sic = dict(zip(t.ticker, t.siccode.astype(str).str[:4]))
    W = {}
    for r in rep["Bull"].itertuples():
        h = pd.concat([pd.read_parquet(f, columns=["accession_number", "cusip", "value_usd", "asset_category"], filters=[("accession_number", "==", r.accession_number)]) for f in glob.glob(R + "holdings/**/*.parquet", recursive=True)])
        h = h[h.asset_category.fillna("").str.upper().str.startswith("EC") & (h.value_usd > 0)]
        w = h.groupby(h.cusip.map(cu)).value_usd.sum()
        if len(w) > 15:
            W[r.report_date] = (r.filed_date, w / w.sum())
    fund = daily(["SOXL", "SOXS", "SOXX", "QQQ"], "funds")
    # carried by price: net assets x price change since the report (split-adjusted close)
    K = pd.Series(0.0, days)
    KI = pd.Series(np.nan, days)
    for x, tk, f in (("Bull", "SOXL", 6), ("Bear", "SOXS", 12)):
        c = fund.loc[tk].close
        for r in rep[x].itertuples():
            at = c.index[c.index <= r.report_date]
            if len(at):
                live = days > r.filed_date
                later = rep[x].filed_date[(rep[x].filed_date > r.filed_date)].min()
                live &= (days <= later) if pd.notna(later) else True
                K[live] += f * r.net_assets * (c.shift().reindex(days[live]) / c[at[-1]]).values
    del KI
    etf = {}
    for s in ("SOXX", "QQQ"):
        etf[s] = cases(s, fund, days).set_index("date")
    ev = days[(etf["SOXX"].mv.reindex(days).abs() > .02) & (K > 0) & (days >= "2020-01-02")]
    print("event days", len(ev), pd.Series(ev.year).value_counts().to_dict(), "of them 20 Feb to 30 Apr 2020:", int(((ev >= "2020-02-20") & (ev <= "2020-04-30")).sum()))
    # members of S&P 500 and Nasdaq-100 on the day
    mem = un.membership("sp500", days).reindex(days).fillna(False).astype(bool)
    nd = un.membership("ndx100", days).reindex(days).fillna(False).astype(bool)
    allm = sorted(set(mem.columns[mem.any()]) | set(nd.columns[nd.any()]))
    semis = sorted(set().union(*[set(w.index) for _, w in W.values()]) & have)
    pool = [s for s in allm if s in have and s not in semis and sic.get(s) not in SEMI]
    D = daily(set(semis) | set(pool), "stocks")
    rows = []
    for s in semis:
        o = cases(s, D, days)
        if o is None:
            continue
        w = pd.Series(np.nan, days)
        for fd, x in sorted(W.values(), key=lambda z: z[0]):
            w[days > fd] = x.get(s, np.nan)
        o["w"] = o.date.map(w)
        rows.append(o[o.date.isin(ev)])
    X = pd.concat(rows)
    X["order"] = X.w * X.date.map(K * etf["SOXX"].mv.reindex(days).abs()) / X.h20
    n0 = len(X)
    X = X.dropna(subset=["w", "order", "r", "mv"]).sort_values(["date", "share"]).reset_index(drop=True)
    print("members ever", len(set().union(*[set(w.index) for _, w in W.values()])), "with bars", len(semis), "cases", len(X), "of", n0, "a day", round(X.groupby("date").size().median(), 1))
    print("order known / usual half hour: median", X.order.median().round(3), "by year", X.groupby(X.date.dt.year).order.median().round(3).to_dict(), "upper half / lower half medians", X[X.order > X.groupby("date").order.transform("median")].order.median().round(3), X[X.order <= X.groupby("date").order.transform("median")].order.median().round(3))
    P = []
    for s in pool:
        o = cases(s, D, days)
        if o is None:
            continue
        m = (mem[s] if s in mem else False) | (nd[s] if s in nd else False)
        o["in"] = o.date.map(pd.Series(m, days)).fillna(False).astype(bool)
        P.append(o[o["in"] & o.date.isin(ev)])
    P = pd.concat(P).dropna(subset=["r", "mv"])
    P["soft"] = P.share.map(sic).isin(SOFT)
    print("pool a day", round(P.groupby("date").size().median()), "software a day", round(P[P.soft].groupby("date").size().median()))
    sgn = np.sign(etf["SOXX"].mv)
    out = []
    for d, g in X.groupby("date"):
        p = P[P.date.eq(d)]
        for r in g.itertuples():
            q = p.iloc[np.argsort((p.mv.values - r.mv).__abs__())[:3]]
            out.append((r.Index, q.r.mean(), np.abs(q.mv - r.mv).max()))
    m = pd.DataFrame(out, columns=["i", "ctl", "gap"]).set_index("i")
    assert m.index.is_unique and len(m) == len(X)
    X = X.join(m)
    X["dir"] = X.date.map(sgn)
    X["q"] = X.date.map(etf["QQQ"].r)
    soft = P[P.soft].groupby("date").agg(sr=("r", "mean"), sm=("mv", "mean"))
    X.to_pickle(OUT + "/gate_cases.pkl")
    soft.to_pickle(OUT + "/gate_soft.pkl")
    print("worst gap in the move between a member and its three controls: median", round(100 * X.gap.median(), 2), "points, 90th", round(100 * X.gap.quantile(.9), 2))
    print("members moving against the index at 15:40:", round((np.sign(X.mv) != X.dir).mean(), 3))
    print("event days on which software moved over 2% the same way", int(((soft.sm.abs() > .02) & (np.sign(soft.sm) == sgn.reindex(soft.index))).sum()))
    report(X)


def series(X):
    X = X.copy()
    big = X.order > X.groupby("date").order.transform("median")
    a = (X.r - 1.2 * X.q).groupby(X.date).mean()
    b = X[big].groupby("date").r.mean() - X[~big].groupby("date").r.mean()
    c = (X.r - X.ctl).groupby(X.date).mean()
    return pd.DataFrame({"main": a, "large_less_small": b, "less_matched": c, "plain": X.groupby("date").r.mean()}), big


def report(X):
    Y, big = series(X)
    n = len(Y)
    rng = np.random.default_rng(4)
    calm = ~((Y.index >= "2020-02-20") & (Y.index <= "2020-04-30"))
    print("\nscatter by day, bp (one random sign a day)")
    for lab, y in (("all", Y), ("without 20 Feb to 30 Apr 2020", Y[calm])):
        for c in Y:
            s = y[c] * rng.choice([-1, 1], len(y))
            e = np.sqrt((s**2).mean() / len(s))
            print(f"  {lab:32s}{c:18s} days {len(s):3d} sd {np.sqrt((s**2).mean()):5.1f} error {e:4.1f} smallest {2.8*e:5.1f}")
    # effect in proportion to the order, or plain momentum shared with the controls
    o = X.order.clip(upper=X.order.quantile(.99))
    sh = pd.DataFrame({"main": o.groupby(X.date).mean(), "large_less_small": o[big].groupby(X.date[big]).mean() - o[~big].groupby(X.date[~big]).mean(), "less_matched": o.groupby(X.date).mean()})
    sh = sh / sh.main.mean()
    cols = ["main", "large_less_small", "less_matched"]
    V, H = Y[cols].values, sh[cols].values
    print("\nhow often would the gate open, of 100 (20,000 draws of day signs)")
    print("   rule 1: main >= 5 and > 1.65 errors, other two above zero, main above zero without spring 2020;  rule 2: also less_matched > 1.65 errors;  rule 3: also both others > 1.65 errors;  rule 4: rule 1 and the mean of the two t values > 1.65/sqrt2")
    for lab, eff, mom in (("nothing", 0, 0), ("order 4 bp", 4, 0), ("order 7 bp", 7, 0), ("order 10 bp", 10, 0), ("plain momentum 7 bp, no order effect", 0, 7), ("momentum 4 and order 4", 4, 4)):
        hit = np.zeros(4)
        for _ in range(20000):
            v = V * rng.choice([-1, 1], n)[:, None] + eff * H + mom * np.array([1, 0, 0])
            m, e = v.mean(0), v.std(0, ddof=1) / np.sqrt(n)
            t = m / e
            one = m[0] >= 5 and t[0] > 1.65 and m[1] > 0 and m[2] > 0 and v[calm][:, 0].mean() > 0
            hit += [one, one and t[2] > 1.65, one and t[2] > 1.65 and t[1] > 1.65, one and (t[1] + t[2]) / 2 > 1.65 / np.sqrt(2)]
        print(f"   {lab:40s}" + "".join(f"{100*h/20000:6.0f}" for h in hit))


if __name__ == "__main__":
    main()
