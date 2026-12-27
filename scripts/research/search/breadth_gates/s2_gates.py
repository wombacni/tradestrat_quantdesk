# ruff: noqa: E501
"""BG03 to BG06 and BG08: breadth as an exit or way back, against the plain trend and the turning point on the same days.
Plan in bg.py, written first. `python s2_gates.py`."""

import bg
import check_turn as ct
import lit
import numpy as np
import pandas as pd
from breadth import daily_members
from stagger import stagger

pl = bg.pl
RNG = np.random.default_rng(27)


def falls(r, down=0.14, up=0.20):
    """(high day, low day) of every fall of at least `down`, over once the level is `up` above its low."""
    lv, out = (1 + r).cumprod().to_numpy(), []
    hi = lo = 0
    bear = False
    for i, x in enumerate(lv):
        if not bear:
            if x >= lv[hi]:
                hi = i
            elif x <= lv[hi] * (1 - down):
                bear, lo = True, i
        elif x <= lv[lo]:
            lo = i
        elif x >= lv[lo] * (1 + up):
            out.append((r.index[hi], r.index[lo]))
            bear, hi = False, lo + int(np.argmax(lv[lo : i + 1]))
    if bear:
        out.append((r.index[hi], r.index[lo]))
    return out


def boot_sum(x, win, n=20000):
    """95% interval of the yearly mean of daily differences x, resampling calendar windows of three years."""
    g = x.groupby(win)
    s, c = g.sum().to_numpy(), g.size().to_numpy()
    k = RNG.integers(0, len(s), (n, len(s)))
    b = s[k].sum(1) / c[k].sum(1) * 25200
    return [round(float(q), 2) for q in np.quantile(b, [0.025, 0.975])]


def states(idx_r, b):
    """In (1) or out (0) from data through each day. b: breadth table on the same days."""
    under = lit.price_under(idx_r)
    b = b.reindex(idx_r.index)
    lv = (1 + idx_r).cumprod()
    ad = b.adnet.fillna(0).cumsum()
    ad_under = ad < ad.rolling(200).mean()
    nh = b.nhnl.rolling(10).mean() < 0
    weak200 = b.below200 > 0.5
    out = lambda x: 1.0 - x.fillna(False).astype(float)  # noqa: E731
    return {
        "trend": out(under),
        "turn": ct.turn(idx_r, "turn_out"),
        "BG03 v1 200d share <50%": out(weak200),
        "BG03 v2 50d share <50%": out(b.below50 > 0.5),
        "BG03 v3 trend and 200d share": out(under & weak200),
        "BG04 v1 highs less lows": out(nh),
        "BG04 v2 trend and highs less lows": out(under & nh),
        "BG05 v1 AD line under 200d": out(ad_under),
        "BG05 v2 AD divergence": out(ad_under & (lv > lv.rolling(200).mean())),
    }


def thrusts(b):
    """Days on which the thrust is complete (known at that close)."""
    z = b.advfrac.ewm(span=10, adjust=False).mean()
    v1 = (z > 0.615) & (z.shift(1) <= 0.615) & (z.rolling(10).min() < 0.40)
    a = 1 - b.below50
    v2 = (a > 0.5) & (a.shift(1) <= 0.5) & (a.rolling(20).min() < 0.15)
    return {"BG06 v1 Zweig": v1, "BG06 v2 50d share": v2}


def evaluate(tag, book, idx_r, E, bps, a, z="2021-12-31"):
    b = book.loc[a:z].dropna()
    rf = pl.tbill(b.index)
    fs = falls(idx_r.loc[b.index])
    win = pd.Series(((b.index.year - 2000) // 3).to_numpy(), b.index)
    E = {g: e.reindex(b.index).ffill().fillna(1.0) for g, e in E.items()}
    net = {g: lit.run(b, rf, e, bps) for g, e in E.items()}
    lossf = lambda x: np.array([float(np.log1p(x[(b.index > hi) & (b.index <= lo)]).sum() * 100) for hi, lo in fs])  # noqa: E731
    print(f"\n== {tag}: {b.index[0].date()} to {b.index[-1].date()}, held {pl.cagr(b) * 100:.1f}% a year, largest loss {pl.max_dd(b) * 100:.0f}%, falls of the index of 14% or more: {len(fs)}")
    print("   ", [(str(h.date()), str(lo.date())) for h, lo in fs])
    for g, e in E.items():
        r = net[g]
        c = pl.blend(b, rf, e.mean())
        o, _ = lit.judge(b, rf, e, bps)
        saved = lossf(r) - lossf(c)
        out = e < 0.5
        spells = int((out & ~out.shift(1, fill_value=False).rolling(21, min_periods=1).max().astype(bool)).sum())
        row = dict(cagr=round(o["cagr"] * 100, 1), cagr_2x=round(o["cagr_2x"] * 100, 1), held=round(o["plain_cagr"] * 100, 1), mdd=round(o["mdd"] * 100), held_mdd=round(o["plain_mdd"] * 100),
                   const_cagr=round(o["const_cagr"] * 100, 1), const_mdd=round(o["const_mdd"] * 100), sharpe=round(o["sharpe"], 2), held_sharpe=round(o["plain_sharpe"], 2),
                   avg=round(o["avg"], 2), gain=round(o["gain"], 2), gain_ci=boot_sum(r - c, win), spells_out=spells, years=round(len(b) / 252, 1),
                   saved_per_fall=round(float(saved.mean()), 1), falls_helped=f"{int((saved > 0).sum())}/{len(fs)}", saved_falls=[round(float(v)) for v in saved])
        if g not in ("trend",):
            d = r - net["trend"]
            row["less_trend"] = round(float(d.mean() * 25200), 2)
            row["less_trend_ci"] = boot_sum(d, win)
            row["saved_more_than_trend_per_fall"] = round(float((saved - (lossf(net["trend"]) - lossf(pl.blend(b, rf, E["trend"].mean())))).mean()), 1)
            row["days_differ_from_trend"] = round(float(((e - E["trend"]).abs() > 0.49).mean()), 3)
        bg.log(g.split()[0] if g[:2] == "BG" else "control", f"{g}, book {tag}", f"{b.index[0].date()}..{b.index[-1].date()}", row, "control" if g[:2] != "BG" else "")
        print(f"{g:34s}", row)


def main():
    px = bg.etf(tick=["SPY", "QQQ"]).loc[:"2021"]
    spy, qqq = px.SPY.pct_change().dropna(), px.QQQ.dropna().pct_change().dropna()
    bsp, bnd = daily_members("sp500"), daily_members("ndx100")
    ssp = states(spy, bsp)
    n5, s5 = pl.load("ndx5"), pl.load("sp5")

    def stg(S, names=None):
        return {g: stagger(s) for g, s in S.items() if names is None or g in names}

    E = stg(ssp)
    evaluate("SPY", spy, spy, E, 2, "2001-02-01")
    few = ["trend", "turn", "BG03 v1 200d share <50%", "BG03 v2 50d share <50%", "BG03 v3 trend and 200d share"]
    evaluate("S5 momentum", s5, spy, {g: E[g] for g in few}, 5, "2005-01-01")
    sq = states(qqq, bnd)
    evaluate("N5 momentum (Nasdaq breadth)", n5, qqq, stg(sq, few), 5, "2008-01-02")
    # way back after a thrust
    over = {}
    base = E["trend"]
    fwd = {h: (1 + spy).cumprod().shift(-h - 1) / (1 + spy).cumprod().shift(-1) - 1 for h in (63, 126, 252)}
    for g, t in thrusts(bsp).items():
        t = t.reindex(spy.index).fillna(False).astype(bool)
        days = t[t].loc["2001-02":"2021"].index
        first = []
        for d in days:
            if not first or (spy.index.get_loc(d) - spy.index.get_loc(first[-1])) > 63:
                first.append(d)
        o = {"thrusts": [str(d.date()) for d in first], **{f"mean_{h}d_after_%": round(float(fwd[h].reindex(first).mean() * 100), 1) for h in fwd},
             **{f"mean_{h}d_any_%": round(float(fwd[h].loc["2001-02":"2021"].mean() * 100), 1) for h in fwd}}
        bg.log("BG06", f"{g}: forward returns after the first day of each cluster", "2001..2021", o)
        print(g, o)
        on = t.astype(float).rolling(126, min_periods=1).max().shift(2).fillna(0)
        over[g] = np.maximum(base, on.reindex(base.index).fillna(0))
    evaluate("SPY, way back", spy, spy, {"trend": E["trend"], "turn": E["turn"], **over}, 2, "2001-02-01")
    # BG08 stress vote
    v = {k: pd.read_parquet(bg.STORE / "daily" / f"{k}.parquet", columns=["close"])["close"].loc[:bg.END] for k in ("_iVIX", "_iVIX3M")}
    inv = (v["_iVIX"].reindex(spy.index).ffill() > v["_iVIX3M"].reindex(spy.index).ffill()).fillna(False)
    first = v["_iVIX3M"].index[0]
    votes = (1 - ssp["trend"]) + (1 - ssp["BG03 v1 200d share <50%"]) + inv.astype(float)
    evaluate("SPY, from VIX3M", spy, spy, {"trend": E["trend"], "turn": E["turn"], "BG08 stress vote": stagger(1 - votes / 3), "BG08 control: VIX curve alone": stagger(1 - inv.astype(float))}, 2, str((first + pd.Timedelta(days=60)).date()))


if __name__ == "__main__":
    main()
