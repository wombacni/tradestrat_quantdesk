# ruff: noqa  (exploratory search code)
"""Job 1 of the second agent: is IN24 the desk's 15:40 reversal book seen through another window?
Development only: record returns are cut at 2021-12-31 as they are read."""
from lib import *
from s12_more import sig, E

SNAP = HERE.parents[3] / "history/snapshots/local-2026-12-22"


def record(name):
    d = pd.read_csv(SNAP / name / "returns.csv", parse_dates=["date"]).set_index("date")
    d = d[:CUT]
    return d.ret - d.rf, d.exposure


def in24(cost=4e-4):
    r, on = 0, 0
    for f in ("SPY", "QQQ"):
        ss, nt, dn, up = sig(f)
        r = r + (dn * (ss - cost)).fillna(0) / 2
        on = on + dn.astype(float) / 2
    return r, on


def grid_book():
    """index_reversal_live, eight cells averaged, rebuilt from the 5-minute tables (15:40 price)."""
    F = Funds()
    c = ["SPY", "QQQ"]
    hi, lo, p = F.upto("high", "15:40", "max")[c], F.upto("low", "15:40", "min")[c], F.at("15:40")[c]
    I = (p - lo) / (hi - lo)
    v = cbind("VIX")
    med = (v > v.rolling(252).median()).shift(1).reindex(F.days).fillna(False).astype(bool)
    books = []
    for entry in (.1, .2):
        for ex in ("one", "ibs"):
            for flt in (False, True):
                st, out = np.zeros(2, bool), []
                for x, ok in zip(I.values, med.values):
                    below = x < entry
                    keep = below if ex == "one" else ~(x > .5)
                    st = np.where(np.isnan(x), st, np.where(st, keep, below & (ok or not flt)))
                    out.append(st.copy())
                books.append(np.array(out, float) / 2)
    w = pd.DataFrame(sum(books) / 8, I.index, c)                          # held from close t
    ex_ = F.next_cc[c].sub(F.bill.shift(-1), axis=0)
    g = (w * ex_).sum(axis=1) - w.diff().abs().fillna(w.abs()).sum(axis=1) * 2e-4
    return g.shift(1).fillna(0), w.sum(axis=1).shift(1).fillna(0)         # booked on the day earned


def daily_proxy():
    """The 15:40 rule with the close in place of the 15:40 price (cannot be traded; long history only)."""
    e = etf(("high", "low", "close", "adj_close"), tick=["SPY", "QQQ", "BIL"])
    c = ["SPY", "QQQ"]
    I = ((e["close"] - e["low"]) / (e["high"] - e["low"]))[c]
    st, out = np.zeros(2, bool), []
    for x in I.values:
        st = np.where(np.isnan(x), st, np.where(st, ~(x > .5), x < .15))
        out.append(st.copy())
    w = pd.DataFrame(np.array(out, float) / 2, I.index, c)
    ex = e["adj_close"][c].pct_change(fill_method=None).sub(e["adj_close"]["BIL"].pct_change(fill_method=None).fillna(0), axis=0)
    g = (w.shift(1) * ex).sum(axis=1) - (w.diff().abs().sum(axis=1) * 2e-4).shift(1)
    return g.fillna(0), w.sum(axis=1).shift(1).fillna(0)


def sh(x):
    return x.mean(axis=0) / x.std(axis=0, ddof=1) * 252**.5


def boot(M, pairs, n=10000, block=20, seed=1):
    """Stationary block bootstrap, paired on days: interval of Sharpe(i) - Sharpe(j)."""
    rng = np.random.default_rng(seed)
    T = len(M)
    out = np.empty((n, len(pairs)))
    for k in range(n):
        start = rng.integers(0, T, T)
        new = rng.random(T) < 1 / block
        new[0] = True
        first = np.maximum.accumulate(np.where(new, np.arange(T), 0))
        ix = (start[first] + np.arange(T) - first) % T
        s = sh(M[ix])
        out[k] = [s[i] - s[j] for i, j in pairs]
    return np.percentile(out, [2.5, 97.5], axis=0).T.round(2)


def compare(name, book_r, book_on, a, b, r24, on24, spy):
    idx = book_r[a:b].index
    x, y = book_r[a:b], r24.reindex(idx).fillna(0)
    bo, io = book_on[a:b] > 0, on24.reindex(idx).fillna(0) > 0
    xs, ys = x / x.std(), y / y.std()
    comb = (xs + ys) / 2
    M = np.column_stack([x, y, comb])
    ci = boot(M, [(2, 0), (1, 0)])
    X = np.column_stack([np.ones(len(x)), x, spy.reindex(idx).fillna(0)])
    be, *_ = np.linalg.lstsq(X, y.values, rcond=None)
    u = y.values - X @ be
    se = np.sqrt(np.diag(np.linalg.inv(X.T @ X)) * (u @ u) / (len(y) - 3))
    weekly = (1 + pd.DataFrame({"x": x, "y": y})).resample("W").prod() - 1
    dd = lambda r: stats(r * (.10 / (r.std() * 252**.5)))["dd"]
    ann = lambda r: round(100 * r.mean() * 252 / (r.std() * 252**.5) * .10, 2)
    o = dict(corr_day=round(x.corr(y), 2), corr_week=round(weekly.x.corr(weekly.y), 2),
             in24_days=int(io.sum()), book_days=int(bo.sum()), both=int((io & bo).sum()),
             share_of_in24_in_book=round((io & bo).sum() / io.sum(), 2), share_of_book_in_in24=round((io & bo).sum() / bo.sum(), 2),
             in24_bp_when_book_in=round(y[io & bo].mean() / 1e-4, 1), in24_bp_when_book_out=round(y[io & ~bo].mean() / 1e-4, 1),
             in24_pnl_share_on_book_days=round(y[io & bo].sum() / y[io].sum(), 2),
             sharpe_book=round(sh(x), 2), sharpe_in24=round(sh(y), 2), sharpe_equal_risk=round(sh(comb), 2),
             ci_comb_minus_book=ci[0].tolist(), ci_in24_minus_book=ci[1].tolist(),
             ann_at_10vol=(ann(x), ann(y), ann(comb)), dd_at_10vol=(dd(x), dd(y), dd(comb)),
             alpha_over_book_and_spy_pct=round(be[0] * 25200, 2), alpha_t=round(be[0] / se[0], 2), beta_book=round(be[1], 2), beta_spy=round(be[2], 2))
    yr = pd.DataFrame({"book": x, "in24": y}).groupby(idx.year).sum() * 100
    o["years_book_in24"] = {int(k): (round(v.book, 1), round(v.in24, 1)) for k, v in yr.iterrows()}
    log("IN24", f"against {name}", f"{a}..{b}", o, "job 1, check")


if __name__ == "__main__":
    r24, on24 = in24()
    cc = E["adj_close"]["SPY"].pct_change(fill_method=None)
    bill = E["adj_close"]["BIL"].pct_change(fill_method=None).fillna(0)
    spy = cc - bill.reindex(cc.index).fillna(0)
    rb, eb = record("meanrev_etf_opt_1540")
    # which day does the record's exposure belong to
    held = ((E["adj_close"][["SPY", "QQQ"]].pct_change(fill_method=None).mean(axis=1)) * eb.reindex(cc.index)).reindex(rb.index)
    print("alignment: same day", round(rb.corr(held), 3), "day after", round(rb.corr((E["adj_close"][["SPY","QQQ"]].pct_change(fill_method=None).mean(axis=1) * eb.shift(1).reindex(cc.index)).reindex(rb.index)), 3))
    compare("record meanrev_etf_opt_1540", rb, eb, "2016-01-04", "2021", r24, on24, spy)
    g, ge = grid_book()
    print("grid sharpe", round(sh(g["2016":]), 2))
    compare("index_reversal_live grid (rebuilt)", g, ge, "2016-02", "2021", r24, on24, spy)
    r2, e2 = record("meanrev_etf_opt")
    compare("record meanrev_etf_opt (lag 1, four funds)", r2, e2, "2011", "2021", r24, on24, spy)
    p, pe = daily_proxy()
    compare("daily-close proxy of the 15:40 rule (upper bound)", p, pe, "2001", "2021", r24, on24, spy)
    compare("daily-close proxy of the 15:40 rule (upper bound), 2001-09", p, pe, "2001", "2009", r24, on24, spy)
