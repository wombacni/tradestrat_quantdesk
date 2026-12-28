# ruff: noqa: E501
"""BG07: put/call ratios as a contrarian timing input. Plan in bg.py, written first. `python s3_putcall.py`.
10-day mean of the ratio against its own trailing 252 sessions (so that level changes of the series matter less). Signal at
the close of t, filled at the close of t+1. SPY, 2 bp; idle money in T-bills."""

import bg
import lit
import pandas as pd

pl = bg.pl


def ext(x, q, hi):
    lim = x.rolling(252).quantile(q).shift(1)
    return (x > lim) if hi else (x < lim)


def main():
    spy = bg.etf(tick=["SPY"]).SPY.loc[:"2021"].pct_change().dropna()
    rf = pl.tbill(spy.index)
    ex = spy - rf
    d = pd.read_parquet(bg.EXT / "cboe_putcall/clean/putcall_daily.parquet")
    d["date"] = pd.to_datetime(d["date"])
    assert d.date.max() <= bg.END
    r = {p: d[d["product"] == p].set_index("date").pc_ratio.sort_index() for p in ("total", "equity")}
    vix = pd.read_parquet(bg.STORE / "daily/_iVIX.parquet", columns=["close"]).close.loc[: bg.END]
    lv = (1 + spy).cumprod()
    ten = {p: s.reindex(spy.index).rolling(10, min_periods=8).mean() for p, s in r.items()}
    ten["vix"] = vix.reindex(spy.index).ffill().rolling(10).mean()
    last = str(r["total"].index[-1].date())

    def buy(tag, sig, a, z):
        w = sig.fillna(False).astype(float).shift(2).rolling(10, min_periods=1).max().fillna(0)
        n = (w * ex - w.diff().abs().fillna(0) * 2e-4)[a:z]
        n2 = (w * ex - w.diff().abs().fillna(0) * 4e-4)[a:z]
        x, w = ex[a:z], w[a:z]
        o = bg.stats(n, x)
        s = sig.fillna(False).astype(bool)[a:z]
        start = s & ~s.shift(1, fill_value=False).rolling(10, min_periods=1).max().astype(bool)
        f10 = (lv.shift(-11) / lv.shift(-1) - 1)[a:z]
        by = n.groupby(n.index.year).sum()
        o.update(sharpe_2x=bg.stats(n2)["sharpe"], avg_exposure=round(float(w.mean()), 3), signals_a_year=round(float(start.sum()) / (len(s) / 252), 1), signal_days=int(s.sum()),
                 pct10_after_signal=round(float(f10[s].mean()) * 100, 2), pct10_any=round(float(f10.mean()) * 100, 2), const_ann=bg.stats(w.mean() * x)["ann"], years_up=f"{(by > 0).sum()}/{(by != 0).sum()}")
        for aa, zz in (("1996", "2007"), ("2008", "2021")):
            if len(n[aa:zz]) > 750:
                o[f"alpha_{aa}"] = bg.stats(n[aa:zz], x[aa:zz])["alpha"]
        bg.log("BG07", tag, f"{a}..{z}", o)
        print(f"{tag:42s} {a}..{z}", o)

    def leave(tag, sig, a, z):
        e = (1 - sig.fillna(False).astype(float).shift(2)).fillna(1.0)[a:z]
        b, f = spy[a:z], rf[a:z]
        o, net = lit.judge(b, f, e, 2)
        s = sig.fillna(False).astype(bool)[a:z]
        start = s & ~s.shift(1, fill_value=False).rolling(10, min_periods=1).max().astype(bool)
        row = dict(cagr=round(o["cagr"] * 100, 1), held=round(o["plain_cagr"] * 100, 1), mdd=round(o["mdd"] * 100), held_mdd=round(o["plain_mdd"] * 100), const_mdd=round(o["const_mdd"] * 100), const_cagr=round(o["const_cagr"] * 100, 1),
                   avg=round(float(e.mean()), 2), gain=round(o["gain"], 2), t=round(o["t"], 2), signals_a_year=round(float(start.sum()) / (len(s) / 252), 1))
        bg.log("BG07", tag, f"{a}..{z}", row)
        print(f"{tag:42s} {a}..{z}", row)

    a, z = "1996-10-01", last
    buy("v1 total ratio above its 90th pct, hold 10", ext(ten["total"], 0.9, True), a, z)
    buy("control VIX above its 90th pct, hold 10", ext(ten["vix"], 0.9, True), a, z)
    buy("control SPY under its 10-day mean, hold 10", lv < lv.rolling(10).mean(), a, z)
    leave("v2 out while total ratio under 10th pct", ext(ten["total"], 0.1, False), a, z)
    leave("control out while VIX under 10th pct", ext(ten["vix"], 0.1, False), a, z)
    buy("v3 equity ratio above its 90th pct, hold 10", ext(ten["equity"], 0.9, True), "2004-11-01", z)
    buy("control VIX, years of v3", ext(ten["vix"], 0.9, True), "2004-11-01", z)


if __name__ == "__main__":
    main()
