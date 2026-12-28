# ruff: noqa: E501
"""BG01: IN42's washout rule on other data. Plan in bg.py, written first. `python s1_in42.py`."""

import bg
import numpy as np
import pandas as pd
from breadth import daily_members, panel_members

SEC = "XLK XLF XLE XLV XLY XLP XLI XLB XLU".split()


def book(sig, ret, bps):
    """sig at the close of t; held from the close of t+1, three overlapping thirds. ret: daily excess return of the index."""
    w = sig.reindex(ret.index).fillna(False).astype(float).shift(2).rolling(3, min_periods=1).mean().fillna(0)
    cost = w.diff().abs().fillna(0) * bps / 1e4
    return w * ret - cost, w * ret - 2 * cost, w


def one(tag, variant, sig, ret, bps, a, z, extra=None):
    n, n2, w = book(sig, ret, bps)
    n, n2, w, x = n[a:z], n2[a:z], w[a:z], ret[a:z]
    o = bg.stats(n, x)
    o["sharpe_2x"] = bg.stats(n2)["sharpe"]
    o["avg_exposure"] = round(float(w.mean()), 3)
    o["const_same_exposure_ann"] = bg.stats(w.mean() * x)["ann"]
    s = sig.reindex(ret.index).fillna(False).astype(bool)[a:z]
    f3 = (ret.shift(-2) + ret.shift(-3) + ret.shift(-4)) / 3
    f3 = f3[a:z]
    o["signal_days"] = int(s.sum())
    o["per_year"] = round(float(s.sum()) / (len(s) / 252), 1)
    o["episodes_a_year"] = round(float((s & ~s.shift(1, fill_value=False).rolling(3, min_periods=1).max().astype(bool)).sum()) / (len(s) / 252), 1)
    o["bp_day_after"] = round(float(f3[s].mean()) * 1e4, 1)
    o["bp_day_all"] = round(float(f3.mean()) * 1e4, 1)
    by = n.groupby(n.index.year).sum()
    o["years_up"] = f"{(by > 0).sum()}/{(by != 0).sum()}"
    o["best_year_share"] = round(float(by.max() / by.sum()), 2) if by.sum() > 0 else None
    lv = (1 + n).cumprod()
    o["max_dd"] = round(float((lv / lv.cummax().clip(lower=1) - 1).min()) * 100, 1)
    if extra:
        o.update(extra)
    bg.log("BG01", f"{tag}: {variant}", f"{a}..{z}", o)
    print(tag, variant, a, z, o)
    return n


def parts(tag, washed, plain, up, ret, a, z):
    f3 = ((ret.shift(-2) + ret.shift(-3) + ret.shift(-4)) / 3)[a:z]
    w, p, u = (k.reindex(ret.index).fillna(False).astype(bool)[a:z] for k in (washed, plain, up))
    o = {nm: (int(k.sum()), round(float(f3[k].mean()) * 1e4, 1)) for nm, k in {"both": w & p, "index under, breadth not washed": p & ~w, "washed, index not under": w & ~p, "uptrend days": u}.items()}
    bg.log("BG01", f"{tag}: split (days, bp a day after)", f"{a}..{z}", o, "check")
    print(tag, a, z, o)


def diff_boot(x, y, block=20, n=5000):
    """95% interval of Sharpe(x) - Sharpe(y), paired blocks."""
    rng = np.random.default_rng(1)
    M = np.column_stack([x, y.reindex(x.index)])
    T = len(M)
    out = []
    for _ in range(n):
        i = (rng.integers(0, T - block, T // block)[:, None] + np.arange(block)).ravel()
        s = M[i].mean(0) / M[i].std(0)
        out.append((s[0] - s[1]) * 252**0.5)
    return [round(float(q), 2) for q in np.quantile(out, [0.025, 0.975])]


def run_set(tag, ret, idx_level, share, thr, bps, a, z, periods=(), variant="v1 share 8/9", with_plain=True):
    up = idx_level > idx_level.rolling(200).mean()
    plain = (idx_level < idx_level.rolling(10).mean()) & up
    washed = (share.reindex(idx_level.index) >= thr - 1e-9) & up
    n = one(tag, variant, washed, ret, bps, a, z, {"threshold": round(float(thr), 3)})
    if with_plain:
        p = one(tag, "plain: index under its 10-day mean, uptrend", plain, ret, bps, a, z)
        ci = diff_boot(n, p)
        bg.log("BG01", f"{tag}: {variant} less plain, 95% of Sharpe difference", f"{a}..{z}", ci, "check")
        print("  diff", ci)
    parts(f"{tag}: {variant}", washed, plain, up, ret, a, z)
    for aa, zz in periods:
        one(tag, f"{variant}, sub-period", washed, ret, bps, aa, zz)
    return n


def main():
    px = bg.etf(tick=["SPY", "QQQ", "IWM", *SEC]).loc["1999-01-01":]
    rf = bg.pl.tbill(px.index)
    ex = px.pct_change(fill_method=None).sub(rf, axis=0)
    # the engine must give IN42 back (3.5% a year, Sharpe 0.76)
    nine = (px[SEC] < px[SEC].rolling(10).mean()).sum(axis=1) / 9
    run_set("IN42 again (nine sector funds -> SPY)", ex.SPY, px.SPY, nine, 8 / 9, 2, "2001", "2021")
    # members
    b = daily_members("sp500")
    up = px.SPY > px.SPY.rolling(200).mean()
    rate = float(((nine >= 8 / 9 - 1e-9) & up)["2001":"2021"].sum() / up["2001":"2021"].sum())
    thr = float(b.below10.reindex(px.index)[up]["2001":"2021"].quantile(1 - rate))
    run_set("S&P 500 members -> SPY", ex.SPY, px.SPY, b.below10, 8 / 9, 2, "2001", "2021", (("2001", "2009"), ("2010", "2021")))
    run_set("S&P 500 members -> SPY", ex.SPY, px.SPY, b.below10, thr, 2, "2001", "2021", (("2001", "2009"), ("2010", "2021")), "v2 same frequency as IN42")
    # the same members with the dead ones, 2017-21, and how far the survivors' measure is from it
    f = panel_members("sp500")
    j = pd.concat([b.below10, f.below10], axis=1, keys=["surv", "full"]).dropna()
    o = dict(corr=round(float(j.corr().iloc[0, 1]), 4), mean_gap=round(float((j.full - j.surv).mean()), 4), washed_days_surv=int((j.surv >= 8 / 9).sum()), washed_days_full=int((j.full >= 8 / 9).sum()),
             both=int(((j.surv >= 8 / 9) & (j.full >= 8 / 9)).sum()))
    bg.log("BG01", "check: survivors' breadth against all members, share below 10-day mean", "2017..2021", o, "check")
    print(o)
    run_set("S&P 500 all members (us_panel) -> SPY", ex.SPY, px.SPY, f.below10, 8 / 9, 2, "2017-02", "2021")
    run_set("S&P 500 survivors -> SPY, same years", ex.SPY, px.SPY, b.below10, 8 / 9, 2, "2017-02", "2021", with_plain=False)
    # Nasdaq-100
    q = daily_members("ndx100")
    a = str(q.index[0].date())
    upq = px.QQQ > px.QQQ.rolling(200).mean()
    a = max(a, "2007-01-01")
    thrq = float(q.below10.reindex(px.index)[upq][a:"2021"].quantile(1 - float(((nine >= 8 / 9 - 1e-9) & up)[a:"2021"].sum() / up[a:"2021"].sum())))
    run_set("Nasdaq-100 members -> QQQ", ex.QQQ, px.QQQ, q.below10, 8 / 9, 2, a, "2021")
    run_set("Nasdaq-100 members -> QQQ", ex.QQQ, px.QQQ, q.below10, thrq, 2, a, "2021", variant="v2 same frequency as IN42")
    # small companies
    s = panel_members("sp600")
    run_set("S&P 600 members -> IWM", ex.IWM, px.IWM, s.below10, 8 / 9, 5, "2017-02", "2021")
    upi = px.IWM > px.IWM.rolling(200).mean()
    thrs = float(s.below10.reindex(px.index)[upi]["2017":"2021"].quantile(1 - float(((nine >= 8 / 9 - 1e-9) & up)["2017":"2021"].sum() / up["2017":"2021"].sum())))
    run_set("S&P 600 members -> IWM", ex.IWM, px.IWM, s.below10, thrs, 5, "2017-02", "2021", variant="v2 same frequency as IN42", with_plain=False)
    # industries, the years the rule never saw
    mk = bg.pl.market()
    for k, v in ((10, "v1 share 8/9 (10 industries)"), (30, "v3 share 8/9 (30 industries)")):
        ind = bg.pl.french(f"{k}_industry_portfolios_daily__vw_returns_daily")
        assert ind.shape[1] == k and ind.index.max() <= bg.END
        lv = (1 + ind).cumprod()
        sh = (lv < lv.rolling(10).mean()).sum(axis=1) / k
        level, x = (1 + mk.mkt).cumprod(), mk.mkt - mk.rf
        run_set(f"French {k} industries -> US market", x, level, sh, 8 / 9, 2, "1927-07", "2000", (("1927-07", "1949"), ("1950", "1975"), ("1976", "2000")), v, with_plain=k == 10)
        run_set(f"French {k} industries -> US market, 2001-21", x, level, sh, 8 / 9, 2, "2001", "2021", variant=v, with_plain=False)


if __name__ == "__main__":
    main()
