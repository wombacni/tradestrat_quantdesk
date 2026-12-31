# ruff: noqa: E501
"""masters-r07: what new evidence on trend and the price step could decide. Counts and chances only.

No mean of any book, no sign and no lead is printed: each market's (and each book's) mean of the year is taken out before
a swing or an error is measured. Rows after 31 December 2021 are dropped at reading. Speeds 5, 10, 20, 50 averaged.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

ROOT = Path(os.environ["QUANTDESK_STORE"]) / "ext/futures_proxies"
FIRST, LAST = "2010-01-01", "2021-12-31"
sc = pd.read_csv(ROOT / "raw/carver/csvconfig/spreadcosts.csv").set_index("Instrument").SpreadCost
ic = pd.read_csv(ROOT / "raw/carver/csvconfig/instrumentconfig.csv").set_index("Instrument")
# second listings of the same underlying (the more liquid line is kept)
TWIN = """CORN_mini WHEAT_mini SOYBEAN_mini COTTON2 GICS BBCOMM EURIBOR JGB-SGX-mini JGB-mini US20_x HIGHYIELD_x SP500_micro IBEX_mini
NASDAQ_micro HANG_mini DOW_mini AEX_mini EUROSTX-LARGE KOSPI_mini RUSSELL CAD_micro CHF_micro GBP_micro JPY_mini AUD_micro EUR_mini EUR_micro
CNH-onshore SGD_mini KRWUSD_mini TWD-mini GOLD-mini GOLD_micro COPPER-micro COPPER-mini GASOILINE_micro CRUDE_W_micro CRUDE_W_mini GAS_US_mini
CRUDE_ICE HEATOIL-ICE GAS-PEN GAS-LAST BRENT-LAST VIX_mini EUROSTX200-LARGE US-REALESTATE""".split()
# our name of each market that stands among the source's 101 (its appendix A)
SOURCE = """US10 CAD10 US2 US5 AEX AUD BOBL BRENT_W BUND BRE BUXL CAC CANOLA CAD CHF IRON COPPER CORN CRUDE_W SOYOIL SOYMEAL DAX DOW EUR EUROSTX
FEEDCOW OAT FTSE100 FTSECHINAA FTSETAIWAN GASOIL GBP GILT GOLD HANG HEATOIL REDWHEAT HANGENT IBEX BTP BTP3 JGB JPY KR10 KOSPI KRWUSD KR3 LIVECOW
COCOA_LDN ROBUSTA LEANHOG SUGAR_WHITE BOVESPA MIB NIKKEI MSCIASIA MSCISING MXP GAS_US COCOA COFFEE COTTON OJ NASDAQ SUGAR11 NZD PALLAD PLAT
MILLWHEAT GASOILINE RUSSELL_mini SHATZ SILVER SMI SOYBEAN SPI200 SP400 SP500 US20 TOPIX US30 US10U WHEAT""".split()
REPEAT = ["NIKKEI400", "SOFR", "CAD5", "EURO600"]  # weekly link of 0.90 to 0.99 with a market of the source (checker)
STEPS = sorted({m * 10.0**e for e in range(-9, 4) for m in (1, 2, 2.5, 5)} | {2.0**-k for k in range(0, 10)}, reverse=True)
TAUS = (5, 10, 20, 50)
YEARS = 12.0  # 2010 to 2021
DAYS = 261  # rows a year: weekdays
# Detection stumbles where the file holds middles of quotes or converted prices. Step by first year, set by hand from the good years around it.
FIX = {"AUD": {0: 1e-4, 2021: 5e-5}, "NZD": {0: 1e-4, 2021: 5e-5}, "CHF": {0: 1e-4}, "BRE": {0: 1e-4, 2012: 5e-5}, "DX": {0: 5e-3}, "GBPEUR": {0: 5e-5}, "KOSPI": {0: 0.05},
       "KR3": {0: 0.01}, "KR10": {0: 0.01}, "LIVECOW": {0: 0.025}, "MXP": {0: 2.5e-5, 2014: 1e-5}, "SILVER": {0: 5e-3}, "US2": {0: 1 / 128, 2019: 1 / 256}, "US20": {0: 1 / 64, 2009: 1 / 32},
       "US30": {0: 1 / 32}, "VIX": {0: 0.05}, "DAX": {0: 0.5}, "FTSECHINAA": {0: 5.0, 2015: 2.5, 2020: 1.0}}


def tick(p):
    p = p.dropna().abs()
    if len(p) < 60:
        return np.nan
    for b in STEPS:
        if b < p.median() / 20 and ((p / b - (p / b).round()).abs() < 1e-3).mean() > 0.9:
            return b
    return np.nan


def load():
    d = pd.read_parquet(ROOT / "clean/carver_multiple.parquet", filters=[("date", "<=", pd.Timestamp(LAST))]).reset_index()
    d["date"] = pd.to_datetime(d.date).dt.normalize()
    d = d[d.date.dt.day_of_week < 5]  # rows stamped on a weekend belong to no trading day; the next change spans them
    chg, px, tk, info = {}, {}, {}, {}
    for m, g in d.groupby("market"):
        if m in TWIN or m not in sc.index or m not in ic.index:
            continue
        g = g.set_index("date").sort_index()
        g = g[~g.index.duplicated(keep="last")]
        pv = g.shift(1)
        same = g.price_contract == pv.price_contract
        rolled = ~same & (g.price_contract == pv.forward_contract)
        c = g.price - pv.price.where(same, pv.forward.where(rolled))
        if c[FIRST:].count() < 750:
            continue
        chg[m], px[m] = c, g.price
        t = g.price.groupby(g.index.year).apply(tick)
        t = t.where(t > 0).ffill().bfill()
        if m in FIX:
            t = pd.Series([FIX[m][max(k for k in FIX[m] if k <= y)] for y in t.index], index=t.index)
        tk[m] = t
        sw = c[FIRST:].std()
        info[m] = dict(cls=ic.AssetClass[m], years=round(c[FIRST:].count() / 252, 1), half_spread=sc[m] / sw if sc[m] > 0 else np.nan,
                       still=(c[FIRST:] == 0).mean(), step=float(tk[m].reindex(range(2010, 2022)).median()) / sw, source=m in SOURCE)
    return pd.DataFrame(chg), pd.DataFrame(px).ffill(limit=5), pd.DataFrame(tk), pd.DataFrame(info).T.infer_objects()


def signal(c):
    """Average of the four speeds and a day's swing, both known at the close of the row's day."""
    p = c.cumsum()
    s = 0
    for tau in TAUS:
        x = p.ewm(com=tau).mean() - p.ewm(com=4 * tau).mean()
        s = s + (x / x.ewm(com=16 * tau).std()).clip(-2, 2) / len(TAUS)
    return s, c.abs().ewm(com=80, min_periods=60).mean() * 1.25


def books(chg):
    """Daily gain of a stake of s / swing, average of the four speeds; signal through t-1, filled at the close of t."""
    out, swing = {}, {}
    for m in chg:
        s, sg = signal(chg[m].dropna())  # the market's own days, so that a holiday elsewhere never shortens the lag
        out[m], swing[m] = (s / sg).shift(2) * chg[m].dropna(), sg
    return pd.DataFrame(out).reindex(chg.index), pd.DataFrame(swing).reindex(chg.index).ffill(limit=5)


def noyear(x):
    return x - x.groupby(x.index.year).transform("mean")


def chance(size, err):
    return norm.cdf(size / err - norm.ppf(0.95))


if __name__ == "__main__":
    pd.set_option("display.width", 220)
    chg, px, tk, info = load()
    info["ok"] = (info.half_spread < 0.06) & (info.still < 0.10) & info.step.notna()
    print("markets with three years in 2010 to 2021, twins out:", len(info), "| cheap and moving:", int(info.ok.sum()))
    print("source's 101 names found here:", len(set(SOURCE) & set(info.index)), "of", len(SOURCE), "names matched by hand")
    print("not usable:", ", ".join(info.index[~info.ok & ~info.source]), "| in the source but not usable here:", ", ".join(info.index[~info.ok & info.source]))
    u = info[info.ok].copy()
    mid = u[u.source].step.median()
    u["large"] = u.step > mid
    print(f"middle step of the source's own markets here: {mid:.4f} of a day's swing")
    print(u.groupby(["source", "cls", "large"]).size().unstack(fill_value=0))
    print("new and large:", u[~u.source & u.large][["cls", "years", "half_spread", "still", "step"]].round(3).to_string())
    print("new and small:", ", ".join(u.index[~u.source & ~u.large]))

    # ---- own step over time
    days = chg[FIRST:].index
    yr = pd.Series(days.year, index=days)
    step = pd.DataFrame({m: yr.map(tk[m]).to_numpy(float) for m in u.index}, index=days)
    ch = {m: {int(y): (float(a), float(b)) for y, a, b in zip(tk.index[1:], tk[m].to_numpy()[:-1], tk[m].to_numpy()[1:], strict=True) if y > 2008 and a > 0 and b > 0 and abs(np.log(b / a)) > 0.3} for m in u.index}
    print("\nyears in which the grid of prices changes (read off the prices, not off a rule book):")
    for m, v in ch.items():
        if v:
            print("  ", m, "source" if u.source[m] else "new", v)
    g, sg = books(chg[u.index])
    g, sg = g[FIRST:], sg[FIRST:]
    g = g.where(sg.notna())
    lp = np.log(step / px[u.index].reindex(days).abs().where(lambda x: x > 0))  # step in parts of the price
    lv = np.log(step / sg)                                                    # step in days' swings
    lp, lv = lp.shift(2), lv.shift(2)
    ow = lp - lp.mean()
    ov = lv - lv.mean()
    print(f"own movement over 2010 to 2021, deviation of the log, middle market: step/price {ow.std().median():.2f}, step/swing {ov.std().median():.2f}")
    L, S = u.index[u.source & u.large], u.index[u.source & ~u.large]
    on = g.notna().groupby(g.index.year).transform("mean") > 0.5
    e = g.apply(noyear).fillna(0)
    dev = lambda x: noyear(x).std() * DAYS**0.5  # noqa: E731
    bL, bS = e[L].sum(axis=1), e[S].sum(axis=1)
    yrs = YEARS
    print("rows a year:", round(len(days) / yrs))
    print(f"\nrebuild on the source's markets: large {len(L)}, small {len(S)}, link of the halves {bL.corr(bS):.2f}")
    # the source's size, carried into gain of one market a year: ratio 1.05 of the large half, 0.06 of the small one
    mean = lambda ix: (e[ix] * on[ix]).sum(axis=1) / on[ix].sum(axis=1)  # noqa: E731
    muL, muS = 1.05 * dev(mean(L)), 0.06 * dev(mean(S))
    gap = lv[L].mean().mean() - lv[S].mean().mean()
    b = (muL - muS) / gap
    print(f"gap of the halves in log step/swing {gap:.2f}; a market earns {muL:.2f} a year (large) and {muS:.2f} (small) in units of its own swing; slope {b:.2f} per log unit")
    rows = {}

    def put(name, w, size):
        """w: stakes by market and day; size: what the source's reading gives this book a year."""
        x = (w * e).sum(axis=1)
        err = dev(x) * yrs**0.5 / yrs
        rows[name] = dict(size=size, error=err, full=chance(size, err), half=chance(size / 2, err), forty=chance(0.4 * size, err), fifth=chance(0.2 * size, err))

    one = on.astype(float)
    wl = one * 0
    wl[L], wl[S] = one[L].div(one[L].sum(axis=1), axis=0), -one[S].div(one[S].sum(axis=1), axis=0)
    put("rebuild: large less small", wl, muL - muS)
    N, M = u.index[~u.source & u.large], u.index[~u.source & ~u.large]
    for nm, ix in (("new markets, large: earns more than nothing", N), ("the same without rates", [m for m in N if u.cls[m] != "Bond"]), ("the same without the four that repeat a source market", [m for m in N if m not in REPEAT])):
        w = one * 0
        w[ix] = one[ix].div(one[ix].sum(axis=1).clip(lower=1), axis=0)
        put(nm, w, muL)
    w = one * 0
    w[N], w[M] = one[N].div(one[N].sum(axis=1).clip(lower=1), axis=0), -one[M].div(one[M].sum(axis=1).clip(lower=1), axis=0)
    put("new markets: large less small", w, float((w[N] * muL).sum(axis=1).mean() + (w[M] * muS).sum(axis=1).mean()))

    def slope(name, z, cols, dayout=False):
        """Slope of the gain on z; the size is what slope b gives. dayout: the day's middle of z is taken out as well."""
        z = z[cols].where(g[cols].notna())
        if dayout:
            z = z.sub(z.mean(axis=1), axis=0)
            z = z - z.mean()
        w = pd.DataFrame(0.0, index=e.index, columns=e.columns)
        w[cols] = z.fillna(0)
        put(name, w, b * float((w[cols] ** 2).sum(axis=1).mean()) * 1.0)

    slope("own step/price over time, all markets", ow, u.index)
    slope("the same, each day's mean out", ow, u.index, True)
    slope("own step/price, new markets only", ow, N.union(M))
    slope("own step/swing over time (asked by the source by calm and wild days)", ov, u.index, True)
    # inside each class: own class mean out, market against market
    cl = lv.mean().groupby(u.cls).transform("mean")
    zc = pd.DataFrame({m: lv[m] * 0 + (lv[m].mean() - cl[m]) for m in u.index})
    slope("inside the classes, market against market, all", zc, u.index)
    slope("inside the classes, new markets only", zc, N.union(M))
    R = pd.DataFrame(rows).T
    print("\nchance in 100 (one-sided, 5 in 100) at the source's size, at half, at 0.4 (its own size inside the classes, read off its Fig. 21), at a fifth")
    print(R.assign(**{c: (R[c] * 100).round(0) for c in ("full", "half", "forty", "fifth")}).round(2).to_string())
    # years nobody read: the published curves of the source end in the middle of 2024, the second file on 23 September 2025
    for nm, y in (("closed years 2022 to March 2024, new markets (counted by days only)", 2.2), ("after the source's curves, July 2024 to September 2025, 40 markets of the second file", 1.2)):
        print(f"{nm}: {y} years, error of a ratio {y**-.5:.2f}, chance at 1.05 {chance(1.05, y**-.5):.0%}, at half {chance(.525, y**-.5):.0%}")
    # only the exchange's own changes of the step
    ev = [(m, y) for m, v in ch.items() for y in v]
    print("\nchanges of the step by the exchange:", len(ev), "in", len({m for m, _ in ev}), "markets")
    w = pd.DataFrame(0.0, index=e.index, columns=e.columns)
    for m in {m for m, _ in ev}:
        z = np.log(step[m])
        w[m] = (z - z.mean()).where(g[m].notna()).fillna(0)
    x = (w * e).sum(axis=1)
    err = dev(x) / yrs**0.5
    size = b * float((w**2).sum(axis=1).mean())
    print(f"slope on these alone: size {size:.2f}, error {err:.2f}, chance {chance(size, err):.0%}, at half {chance(size / 2, err):.0%}")
