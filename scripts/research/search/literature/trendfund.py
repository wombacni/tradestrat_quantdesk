# ruff: noqa: E501, I001
"""LT45, measurement only. Docstring written BEFORE any figure was seen (26 Dec 2026). Development only, cut at 2021-12-31.
A  the published Trendpilot rule (Pacer tracker sheet: 200-day mean of the total-return index; five closes above: all in;
   five below, from all in: half; mean lower than five sessions before: bills; 20% under the mean: half until five closes above;
   effective at the close of the day after the trigger) simulated on SPY, IJH, QQQ, less 0.60% fee, against PTLC, PTMC, PTNQ.
   Where price and mean-slope rules collide, the five closes above win (my reading of the sheet).
   Added after the first run (tracking was half the index through 2021): from 2020-10-15 to the end of development the trigger was
   two-sided (Pacer's announcement of 1 Oct 2020): 20% ABOVE the mean also means half, until five closes below the mean.
B  the desk's trend, turning point and unemployment gate (quarters, lag 1, 5 bp) on SPY, same days, beside PTLC with its
   fee added back."""

import common  # first: it puts the portfolio area on the path
import gates
import lib
import lit
import pandas as pd
from stagger import stagger

END = pd.Timestamp("2021-12-31")
FEE = 0.006 / 252


def pacer(r, two_sided=True):
    lv = (1 + r).cumprod()
    sma = lv.rolling(200).mean()
    above = (lv > sma).rolling(5).sum() == 5
    below = ((lv < sma) & sma.notna()).rolling(5).sum() == 5
    down = sma < sma.shift(5)
    deep = lv < 0.8 * sma
    high = (lv > 1.2 * sma) & (lv.index >= "2020-10-15") & two_sided
    s, locked, out = 1.0, "", []
    for a, b, dn, dp, hp in zip(above, below, down, deep, high, strict=True):
        if dp:
            s, locked = 0.5, "low"
        elif hp:
            s, locked = 0.5, "high"
        elif locked == "high":
            if b:
                locked = ""
        elif a:
            s, locked = 1.0, ""
        elif not locked:
            if dn:
                s = 0.0
            elif b and s == 1.0:
                s = 0.5
        out.append(s)
    return pd.Series(out, r.index).shift(2).fillna(1.0)  # state at close t-2 earns day t


def main():
    d = pd.read_parquet(lib.STORE / "ext/etf_daily/clean/daily.parquet", columns=["ticker", "adj_close"],
                        filters=[("ticker", "in", ["PTLC", "PTMC", "PTNQ", "IJH", "SPY", "QQQ"])])
    d = d[d.index <= END]
    R = d.assign(ticker=d.ticker.astype(str)).set_index("ticker", append=True)["adj_close"].unstack()
    for s in ("PTMC", "PTNQ"):  # not in the clean table (thin), read raw, cut on reading
        x = pd.read_parquet(lib.STORE / f"ext/etf_daily/raw/{s}.parquet", columns=["Adj Close"])["Adj Close"]
        x.index = pd.DatetimeIndex(x.index).tz_localize(None).normalize()
        R = R.join(x[x.index <= END].rename(s), how="left")
    R = R.pct_change(fill_method=None)
    rows, log = [], []

    def add(tag, x, fund, what):
        x, f = x.loc[fund.index], fund
        gap = lib.cagr(x) - lib.cagr(f)
        by = ((1 + x).groupby(x.index.year).prod() - (1 + f).groupby(f.index.year).prod()) * 100
        rows.append({"pair": tag, "what": what, "from": str(f.index[0].date()), "sim_cagr": lib.cagr(x), "fund_cagr": lib.cagr(f), "gap_pts": gap * 100, "sim_mdd": lib.max_dd(x), "fund_mdd": lib.max_dd(f),
                     "tracking_vol": (x - f).std() * 252**0.5, "corr": x.corr(f), "gap_by_year": " ".join(f"{y}:{v:+.1f}" for y, v in by.items())})
        log.append(("LT45", what, tag, f"{f.index[0].date()} 2021-12-31", f"sim {lib.cagr(x):.3f} fund {lib.cagr(f):.3f} gap {gap * 100:.2f}"))

    for fund, idx in (("PTLC", "SPY"), ("PTMC", "IJH"), ("PTNQ", "QQQ")):
        r = R[idx].dropna()
        if r.index[0] > pd.Timestamp("2014-06-01"):
            raise ValueError(idx)
        f = R[fund].dropna().iloc[5:]
        rf = lib.tbill(r.index)
        e = pacer(r)
        sim = e * r + (1 - e) * rf - e.diff().abs().fillna(0) * 1 / 1e4 - FEE
        add(f"{fund} on {idx}", sim, f, "A published rule with the Oct 2020 upper trigger")
        add(f"{fund} on {idx}", r - FEE, f, "held, less the same fee (reference)")
        print(fund, "mean share simulated", round(e.loc[f.index].mean(), 3))
    spy = R["SPY"].dropna()
    long = lib.fund("SPY")
    mk = lib.market()["mkt"]
    u = lit.unemployment(mk.index[mk.index >= "1960-06-01"]).dropna()
    S = gates.states(long, u, gates.monthly_macro())
    f = R["PTLC"].dropna().iloc[5:] + FEE
    rf = lib.tbill(long.index)
    for g in ("trend", "turn", "unemp"):
        e = stagger(S[g]).reindex(spy.index).fillna(1.0)
        add("desk on SPY vs PTLC gross", e * spy + (1 - e) * rf.reindex(spy.index) - e.diff().abs().fillna(0) * 5 / 1e4, f, f"B {g}")
    t = pd.DataFrame(rows)
    t.to_csv(common.HERE / "lt45.csv", index=False, float_format="%.4f")
    pd.set_option("display.width", 320)
    print(t.round(3).to_string(index=False))
    common.log(log)


if __name__ == "__main__":
    main()
