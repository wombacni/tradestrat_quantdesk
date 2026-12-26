# ruff: noqa: E501, B023, B007
"""Screens of five ideas from the published work (areas/literature.md), 26 Dec 2026. Variants fixed before looking.
lt03  conditional volatility targeting (Bongaerts, Kang, van Dijk 2020, text): V1 cap 2, V2 cap 1, V3 plain targeting cap 2
lt05  growth-trend gate (unemployment above its 12-month mean AND price below its 10-month mean): U1 gate, U2 price alone
lt06  sleeve weights a + b / market volatility (DeMiguel and others 2024): D1 cap 2, D2 b = 0 (unconditional), D3 cap 1
lt08  momentum trades filled at the close of T-10, T-3 or the month end (T = last session)
lt04  managed-futures fund as the calm half: M1 WTMF, M2 FMF, M3 three quarters existing and a quarter of the two
Signals through t-1, traded at the close of t. Development only: cut at 2021-12-31 before anything is computed.
Run: python lit.py [lt03 lt05 lt06 lt08 lt04]"""

import sys

import check_turn as ct
import lib
import numpy as np
import pandas as pd
import screen_risk as sr
from scipy.optimize import minimize
from stagger import mix

END = pd.Timestamp("2021-12-31")


def winners():
    return lib.french("10_portfolios_prior_12_2_daily__vw_returns_daily")["Hi PRIOR"].loc["1928-11-01":]


def desk():
    return lib.load("ndx5"), lib.load("sp5")


def calm_half():
    return pd.concat([lib.load("rb_core"), lib.load("xa_trend")], axis=1, sort=True).mean(axis=1).loc["2008-03-03":"2018-12-31"]


def run(book, rf, e, bps):
    """Net return of holding share e of the book, the rest in T-bills, above 1 financed."""
    turn = e.diff().abs().fillna(0)
    return e * book + (1 - e) * rf - (e - 1).clip(lower=0) * lib.SPREAD / 252 - turn * bps / 1e4


def judge(book, rf, e, bps, subs=()):
    r, r2, k = run(book, rf, e, bps), run(book, rf, e, 2 * bps), e.mean()
    c = lib.blend(book, rf, k)
    g = lib.stats.mean_t(r - c)
    d = (r - c).groupby(r.index.year).sum()
    out = {**lib.summary(r, rf), "cagr_2x": lib.cagr(r2), "avg": k, "turn_a": e.diff().abs().mean() * 252,
           "plain_cagr": lib.cagr(book), "plain_mdd": lib.max_dd(book), "plain_sharpe": lib.sharpe(book, rf),
           "const_cagr": lib.cagr(c), "const_mdd": lib.max_dd(c), "gain": g["mean_ann"] * 100, "t": g["t"],
           "best_year": f"{d.idxmax()} {d.max() * 100:.1f} of {d.sum() * 100:.1f}",
           "owner": bool(lib.cagr(r) >= lib.cagr(book) and lib.max_dd(r) >= lib.max_dd(book) * 2 / 3)}
    for a, z in subs:
        x = (r - c).loc[a:z]
        if len(x) > 500:
            out[f"gain_{a}"] = x.mean() * 25200
    return out, r


def report(idea, rows, period_key="period"):
    d = pd.DataFrame(rows)
    d.to_csv(lib.HERE / f"{idea}.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 300)
    pd.set_option("display.max_columns", 60)
    print(d.round(3).to_string(index=False))
    lib.log_trial([{"idea": f"pf_{idea}", "variant": r["variant"], "book": r["book"], "period": r[period_key],
                    "figure": f"cagr {r['cagr']:.3f}, mdd {r['mdd']:.2f}, sharpe {r['sharpe']:.2f}"
                    + (f", gain {r['gain']:.2f} t {r['t']:.2f}" if "gain" in r else "")} for r in rows])


def span(x):
    return f"{x.index[0].date()} {x.index[-1].date()}"


# ---------------------------------------------------------------- lt03
def vol_states(r, years):
    """Exposure series of V1, V2, V3 and the first day with enough history."""
    ix = r.index
    ends = np.flatnonzero(sr.month_ends(ix).to_numpy())
    vols, e = [], {v: pd.Series(np.nan, ix) for v in ("V1", "V2", "V3")}
    x = r.to_numpy()
    first_m = ix[0].to_period("M")
    for i in ends:
        m = ix[i].to_period("M")
        lo = ix.searchsorted(m.to_timestamp())
        day = x[lo:i]  # the month without its last session
        if len(day) < 10:
            continue
        v = day.std(ddof=1)
        past = np.array(vols)
        vols.append(v)
        if (m - first_m).n < 12 * years or i + 1 >= len(ix):
            continue
        target = x[:i].std(ddof=1)
        high, low = v > np.quantile(past, 0.8), v < np.quantile(past, 0.2)
        k = target / v
        at = ix[i + 1]
        e["V1"][at] = min(k, 2.0) if (high or low) else 1.0
        e["V2"][at] = min(k, 1.0) if (high or low) else 1.0
        e["V3"][at] = min(k, 2.0)
    start = e["V1"].first_valid_index()
    return {v: s.ffill().loc[start:] for v, s in e.items()}


def lt03():
    mk = lib.market()
    n5, s5 = desk()
    books = {"W": (winners(), 10, 10), "market": (mk["mkt"], 5, 10), "SPY": (lib.fund("SPY"), 5, 10),
             "N5": (n5, 5, 2), "S5": (s5, 5, 2)}
    rows = []
    for tag, (b, bps, years) in books.items():
        if (b.index[-1] - b.index[0]).days < 365 * (years + 3):
            print(tag, "starts", b.index[0].date(), ": history too short for", years, "years; 2 years used")
            years = 2
        for v, e in vol_states(b, years).items():
            bb = b.loc[e.index]
            out, _ = judge(bb, lib.tbill(bb.index), e, bps, (("1928", "1962"), ("1963", "1991"), ("1992", "2021"), ("2009", "2021")))
            rows.append({"book": tag, "variant": v, "period": span(bb), "years_needed": years,
                         "share_high_low": float((e.resample("ME").last() != 1).mean()), **out})
    report("lt03", rows)


# ---------------------------------------------------------------- lt05
def unemployment(days):
    """True where, with the releases out on that day, the last first-printed rate is above the mean of the last twelve."""
    sys.path.insert(0, str(lib.REPO / "scripts" / "nl"))
    f = pd.read_parquet(lib.STORE / "ext/calendars/clean/first_releases.parquet")
    f = f[f.series == "UNRATE"].sort_values("period").drop_duplicates("period")
    av = pd.to_datetime(f.available, utc=True).dt.tz_convert("America/New_York").dt.tz_localize(None).dt.normalize()
    keep = av <= END
    per, val, av = f.period[keep].to_numpy(), f.value[keep].to_numpy(), av[keep].to_numpy()
    out = pd.Series(np.nan, days)
    for d in days:
        k = av <= d.to_datetime64()
        if k.sum() >= 12:
            last = val[k][np.argsort(per[k])][-12:]
            out[d] = float(last[-1] > last.mean())
    return out


def price_under(idx):
    """Month-end rule read daily: level under the mean of itself and the nine month ends before."""
    lv = (1 + idx).cumprod()
    me = lv.where(sr.month_ends(lv.index))
    prev = me.dropna().rolling(9).sum().reindex(lv.index).ffill().shift(1)
    return (lv < (prev + lv) / 10) & prev.notna()


def lt05():
    mk = lib.market()
    n5, s5 = desk()
    half = pd.concat([n5, s5], axis=1, sort=True).loc["2008-03-03":END].mean(axis=1)
    spy = lib.fund("SPY")
    u = unemployment(mk.index[mk.index >= "1960-06-01"]).dropna()
    books = {"market": (mk["mkt"], mk["mkt"], 5), "SPY": (spy, spy, 5), "W": (winners(), mk["mkt"], 10),
             "N5": (n5, lib.fund("QQQ"), 5), "S5": (s5, spy, 5), "half": (half, spy, 5)}
    rows = []
    for tag, (b, idx, bps) in books.items():
        under = price_under(idx)
        days = b.index[b.index >= u.index[0] + pd.Timedelta(days=40)].intersection(under.index)
        for v in ("U1 gate", "U2 price alone"):
            out_ = under & (u.reindex(idx.index).ffill() == 1) if v == "U1 gate" else under
            e = sr.monthly(1.0 - out_.astype(float), 1.0).reindex(b.index).fillna(1.0).loc[days]
            bb = b.loc[days]
            res, _ = judge(bb, lib.tbill(days), e, bps, (("1961", "1985"), ("1986", "2006"), ("2007", "2021")))
            sw = float(e.diff().abs().sum() / (len(e) / 252))
            rows.append({"book": tag, "variant": v, "period": span(bb), "switches_a": sw, **res})
        t = ct.turn(idx, "turn_out")
        res, _ = judge(b.loc[days], lib.tbill(days), sr.monthly(t, 1.0).reindex(b.index).fillna(1.0).loc[days], bps)
        print(tag, "turning point, same days (already looked at): cagr", round(res["cagr"], 3), "mdd", round(res["mdd"], 2), "gain", round(res["gain"], 2))
    report("lt05", rows)


# ---------------------------------------------------------------- lt06
def monthly_of(r):
    return (1 + r).groupby(r.index.to_period("M")).prod() - 1


def weights(ex, sig, cost, conditional, cap, gamma=5.0, first=120):
    """ex: monthly excess returns (months x 2). sig[m]: market volatility of month m. Weight of month m+1 from
    coefficients estimated on months through m-1."""
    X, R, inv = ex.to_numpy(), None, 1 / sig.to_numpy()
    scale = np.median(inv[:first])
    z = inv / scale
    W = np.full_like(X, np.nan)
    x0 = np.r_[np.full(2, 0.5), np.zeros(2)]
    coef = []
    for m in range(first, len(X) - 1):
        zz, R = z[: m - 1], X[1:m]  # pairs (volatility of month s, return of s+1), s+1 <= m-1

        def loss(p):
            a, b = p[:2], p[2:] if conditional else 0 * p[2:]
            w = a + np.outer(zz, b)
            y = (w * R).sum(1)
            tc = cost * np.sqrt(np.diff(w, axis=0) ** 2 + 1e-10).sum(1).mean()
            return -(y.mean() - gamma / 2 * y.var() - tc) * 100

        x0 = minimize(loss, x0, bounds=[(0, None)] * 4, method="L-BFGS-B").x
        w = x0[:2] + (x0[2:] if conditional else 0) * z[m]
        W[m + 1] = w * min(1.0, cap / max(w.sum(), 1e-12))
        coef.append(x0.copy())
    print("mean coefficients a1 a2 b1 b2", np.mean(coef, 0).round(3), "share b=0:", np.mean(np.array(coef)[:, 2:] < 1e-6, 0).round(2))
    return pd.DataFrame(W, ex.index, ex.columns).dropna()


def book_of(W, R, rf, bps):
    """Daily book: monthly target weights W (index of months), drifting inside the month."""
    days = R.index[R.index.to_period("M").isin(W.index)]
    Rv, f, months = R.loc[days].to_numpy(), rf.loc[days].to_numpy(), days.to_period("M")
    out, turns, inv, w, cur = np.empty(len(days)), 0.0, np.empty(len(days)), np.zeros(2), None
    for i, m in enumerate(months):
        cost = 0.0
        if m != cur:
            target = W.loc[m].to_numpy()
            turn = np.abs(target - w).sum() if cur is not None else 0.0
            cost, turns, w, cur = turn * bps / 1e4, turns + turn, target.copy(), m
        s = w.sum()
        r = w @ Rv[i] + (1 - s) * f[i] - max(s - 1, 0) * lib.SPREAD / 252
        out[i], inv[i] = r - cost, s
        w = w * (1 + Rv[i]) / (1 + r)
    return pd.Series(out, days), turns / (len(days) / 252), pd.Series(inv, days)


def lt06():
    mk = lib.market()
    bond = pd.read_parquet(lib.STORE / "ext/long_history/clean/ust10_return_from_yield.parquet")["ret"]
    days = winners().loc["1963-01-02":END].index
    R = pd.DataFrame({"mom": winners().loc[days] - 0.01 / 252, "calm": bond[bond.index <= END].reindex(days).fillna(0.0)})
    rf, m = mk["rf"].loc[days], mk["mkt"].loc[days]
    mrf = monthly_of(rf)
    ex = pd.DataFrame({c: monthly_of(R[c]) - mrf for c in R})
    sig = m.groupby(days.to_period("M")).apply(lambda s: s.iloc[:-1].std())
    n5, s5 = desk()
    D = pd.DataFrame({"mom": pd.concat([n5, s5], axis=1, sort=True).loc["2008-03-03":"2018-12-31"].mean(axis=1), "calm": calm_half()}).dropna()
    rows = []
    for name, (cond, cap) in {"D1 by volatility, cap 2": (True, 2.0), "D2 constant weights, cap 2": (False, 2.0), "D3 by volatility, cap 1": (True, 1.0)}.items():
        W = weights(ex, sig, 5e-4, cond, cap)
        for tag, RR in (("long proxy", R), ("desk two-part", D)):
            f = lib.tbill(RR.index)
            r, turn, inv = book_of(W, RR, f, 5)
            r2, _, _ = book_of(W, RR, f, 10)
            half = mix(RR["mom"].loc[r.index], RR["calm"].loc[r.index])
            fr = f.loc[r.index]
            # the same average weights held constant, month by month
            cw = pd.DataFrame(np.tile(W.loc[r.index.to_period("M").unique()].mean().to_numpy(), (len(W), 1)), W.index, W.columns)
            c, _, _ = book_of(cw, RR, f, 5)
            g = lib.stats.mean_t(r - c)
            h = lib.summary(half, fr)
            row = {"book": tag, "variant": name, "period": span(r), **lib.summary(r, fr), "cagr_2x": lib.cagr(r2),
                   "exposure": inv.mean(), "turn_a": turn, "w_mom": W.loc[r.index.to_period("M").unique(), "mom"].mean(),
                   "const_cagr": lib.cagr(c), "const_mdd": lib.max_dd(c), "const_sharpe": lib.sharpe(c, fr),
                   "gain": g["mean_ann"] * 100, "t": g["t"], "half_cagr": h["cagr"], "half_mdd": h["mdd"], "half_sharpe": h["sharpe"],
                   "owner": bool(lib.cagr(r) >= h["cagr"] and lib.max_dd(r) >= h["mdd"] * 2 / 3)}
            for a, z in (("1973", "1989"), ("1990", "2007"), ("2008", "2021")):
                if len(r.loc[a:z]) > 500:
                    row[f"dS_{a}"] = lib.sharpe(r.loc[a:z], fr.loc[a:z]) - lib.sharpe(c.loc[a:z], fr.loc[a:z])
            rows.append(row)
    report("lt06", rows)


# ---------------------------------------------------------------- lt08
def lt08():
    sys.path.insert(0, str(lib.REPO / "scripts" / "nl" / "audit"))
    import rederive_momentum as rm

    rm.LAST_DAY = END  # the loader cuts the calendar here before anything is computed
    rm.STORE = lib.STORE
    books = rm.Books(rm.SECOND_PASS)
    assert books.panels["ndx100"].cal[-1] <= END
    rows, paths = [], {}
    for sid, tag, start, sym in (("mom_rot_ndx100", "N5", "2007-03-01", "QQQ"), ("mom_rot_sp500", "S5", "2005-01-03", "SPY")):
        for v, k in (("month end", 0), ("T-10 (before the window)", -10), ("T-3 (after it)", -3)):
            paths[tag, v] = books.run(sid, lag=1, offset=k)[0].ret.loc[start:END]
    for v in ("month end", "T-10 (before the window)", "T-3 (after it)"):
        paths["half 2008-21", v] = pd.concat([paths["N5", v], paths["S5", v]], axis=1, sort=True).loc["2008-03-03":END].mean(axis=1)
    for (tag, v), r in paths.items():
        base = paths[tag, "month end"]
        rf = lib.tbill(r.index)
        g = lib.stats.mean_t(r - base) if v != "month end" else {"mean_ann": 0.0, "t": 0.0}
        row = {"book": tag, "variant": v, "period": span(r), **lib.summary(r, rf), "gain": g["mean_ann"] * 100, "t": g["t"]}
        for a, z in (("2005", "2012"), ("2013", "2021"), ("2017", "2021")):
            row[f"diff_{a}"] = (r - base).loc[a:z].mean() * 25200
        rows.append(row)
    report("lt08", rows)


# ---------------------------------------------------------------- lt04
def lt04():
    d = pd.read_parquet(lib.STORE / "ext/etf_daily/clean/daily.parquet", columns=["ticker", "adj_close"],
                        filters=[("ticker", "in", ["WTMF", "FMF"])])
    d = d[d.index <= END]
    px = d.set_index("ticker", append=True)["adj_close"].unstack()
    F = px.pct_change(fill_method=None)
    n5, s5 = desk()
    half = pd.concat([n5, s5], axis=1, sort=True).loc["2008-03-03":END].mean(axis=1)
    mom = run(half, lib.tbill(half.index), sr.monthly(ct.turn(lib.fund("SPY"), "turn_out"), 1.0).reindex(half.index).fillna(1.0), 5)
    calm = calm_half()
    rows = []
    for name, sym, a in (("M1 WTMF", "WTMF", "2011-02-01"), ("M2 FMF", "FMF", "2013-09-01"), ("M3 existing 3/4, funds 1/4", None, "2013-09-01")):
        ends = ("2018-12-31",) if sym is None else ("2018-12-31", "2021-12-31")
        for z in ends:
            days = mom.loc[a:z].index
            if sym is None:
                sleeve = (0.75 * calm + 0.25 * F[["WTMF", "FMF"]].mean(axis=1)).reindex(days)
            else:
                sleeve = F[sym].reindex(days)
            print(name, z, "missing fund days", int(sleeve.isna().sum()))
            sleeve = sleeve.fillna(0.0)
            rf = lib.tbill(days)
            alts = {name: sleeve, "T-bills (same days)": rf}
            if z <= "2018-12-31":
                alts["existing half (same days)"] = calm.reindex(days)
            for k, s in alts.items():
                book = mix(mom.loc[days], s)
                rows.append({"book": f"two part, {name} span to {z[:4]}", "variant": k, "period": span(book), **lib.summary(book, rf),
                             "sleeve_cagr": lib.cagr(s), "sleeve_mdd": lib.max_dd(s), "sleeve_corr": float(s.corr(mom.loc[days])) if s.std() > 1e-3 else np.nan})
    report("lt04", rows)


if __name__ == "__main__":
    for name in sys.argv[1:] or ["lt03", "lt05", "lt06", "lt08", "lt04"]:
        print("=====", name)
        globals()[name]()
