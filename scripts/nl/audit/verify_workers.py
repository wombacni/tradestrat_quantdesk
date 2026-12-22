# ruff: noqa: E501
"""Lead's own spot checks of the workers' key claims (short code, written without reading theirs).

Prints and writes docs/research/next-level/audit/lead_checks.json. Prices: QUANTDESK_STORE.
"""
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import statsmodels.api as sm

ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ["QUANTDESK_STORE"])
SNAP = ROOT / "history/snapshots"
OUT = {}


def px(t):
    return pd.read_parquet(STORE / f"daily/{t}.parquet")


SPY = px("SPY")["close"]
CAL = SPY.index
rf = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date")["dtb3"]
rf = (rf.astype(float).reindex(CAL.union(rf.index)).ffill().reindex(CAL).shift(1) / 100 / 252).fillna(0)


def sr(x):
    x = pd.Series(x).dropna()
    return float(x.mean() / x.std() * 252 ** .5)


def alpha(y, x, lags=10):
    d = pd.concat([y, x], axis=1).dropna()
    m = sm.OLS(d.iloc[:, 0], sm.add_constant(d.iloc[:, 1])).fit(cov_type="HAC", cov_kwds={"maxlags": lags})
    return float(m.params.iloc[0] * 252), float(m.tvalues.iloc[0]), float(m.params.iloc[1])


def ibs_book(tickers, th, lag, cost):
    """IBS < th at the close, hold one day (renewed while the signal repeats), 1/N slots."""
    r, w = {}, {}
    for t in tickers:
        d = px(t).reindex(CAL)
        rng = d.high - d.low
        sig = ((d.close - d.low) / rng.where(rng > 0) < th).astype(float)
        w[t], r[t] = sig / len(tickers), d.close.pct_change(fill_method=None)
    w, r = pd.DataFrame(w).shift(lag).fillna(0), pd.DataFrame(r).fillna(0)
    c = pd.Series({t: cost.get(t, 2) for t in tickers}) / 1e4
    held = w.shift(1).fillna(0)
    return (held * r).sum(axis=1) - (w.diff().abs() * c).sum(axis=1), held.sum(axis=1)


def check_ibs():
    fresh = json.load(open(SNAP / "local-2026-12-14/meanrev_etf_fresh/meta.json"))["costs_bps_per_side"]
    for name, tick, cost in [("index4", ["SPY", "QQQ", "IWM", "DIA"], {"IWM": 4}), ("fresh22", list(fresh), fresh)]:
        for lag in (0, 1):
            r, e = ibs_book(tick, 0.2, lag, cost)
            x = (r - e * rf).loc["2008":]                       # idle cash at T-bill, minus T-bill
            a, t, b = alpha(x, (SPY.pct_change() - rf).loc["2008":])
            OUT[f"{name}_lag{lag}"] = dict(excess_sharpe=sr(x), alpha=a, t=t, beta=b)


def rotation(universe, top, inv_vol, offset, lag=1):
    """6-1 momentum, month-end + offset sessions, drifting shares, 5 bp on real trades, cash at T-bill.
    No ticker renames are applied (so small differences to the record are expected)."""
    mem = pd.read_csv(STORE / f"meta/{universe}_membership.csv", parse_dates=["start", "end"])
    names = [t for t in mem.ticker.unique() if (STORE / f"daily/{t}.parquet").exists()]
    P = pd.DataFrame({t: px(t)["close"].reindex(CAL) for t in names})
    M = pd.DataFrame(False, index=CAL, columns=names)
    for t, s, e in mem.itertuples(index=False):
        if t in M:
            M.loc[(CAL >= s) & (CAL < (e if pd.notna(e) else pd.Timestamp("2200-01-01"))), t] = True
    R = P.pct_change(fill_method=None)
    score = P.shift(21) / P.shift(126) - 1
    vol = R.rolling(63, min_periods=40).std()
    ends = np.flatnonzero(CAL.month[:-1] != CAL.month[1:]) + offset
    ends = {i for i in ends if i < len(CAL) and CAL[i] >= pd.Timestamp("2004-11-01")}
    w, out = pd.Series(dtype=float), np.zeros(len(CAL))
    for i in range(1, len(CAL)):
        r = R.iloc[i].reindex(w.index).fillna(0)
        cash = 1 - w.sum()
        g = (w * r).sum() + cash * rf.iloc[i]
        w = w * (1 + r) / (1 + g)
        if i in ends:
            k = i - lag
            s = score.iloc[k][M.iloc[k] & P.iloc[i].notna()].dropna().nlargest(top)
            v = 1 / vol.iloc[k][s.index] if inv_vol else pd.Series(1.0, s.index)
            new = v / v.sum()
            g -= new.sub(w, fill_value=0).abs().sum() * 5e-4
            w = new
        out[i] = g
    return pd.Series(out, CAL)


def check_rotation():
    for sid, uni, iv in [("mom_rot_sp500", "sp500", True), ("mom_rot_ndx100", "ndx100", False)]:
        rec = pd.read_csv(SNAP / f"local-2026-12-21-lag1/{sid}/returns.csv", parse_dates=["date"]).set_index("date")
        h, ho = rec.index[(rec.oos == 1) & (rec.holdout == 0)], rec.index[rec.holdout == 1]
        o = {"record": [sr(rec.ret[h]), sr(rec.ret[ho])]}
        for k in (0, 4, 8, 12, 16, 20):
            r = rotation(uni, 5, iv, k)
            o[f"k{k}"] = [sr(r[h]), sr(r[ho])]
            if k == 0:
                o["corr_k0"] = float(r.reindex(rec.index).corr(rec.ret))
        OUT[sid + "_offsets"] = o


def check_short():
    """Move of every parabolic-short entry from the entry close to the next close: what lag 1 gives away."""
    t = pd.read_csv(SNAP / "local-2026-12/qm_parabolic_short/trades.csv", parse_dates=["entry_date", "exit_date"])
    d1, later = [], []
    for q in t.itertuples():
        f = STORE / f"daily/{q.symbol}.parquet"
        if not f.exists():
            continue
        c = pd.read_parquet(f, columns=["close"])["close"]
        i = c.index.searchsorted(q.entry_date)
        j = c.index.searchsorted(q.exit_date)
        if i + 1 < len(c):
            d1.append(-(c.iloc[i + 1] / c.iloc[i] - 1))
            later.append(-(c.iloc[min(j, len(c) - 1)] / c.iloc[i + 1] - 1) if j > i + 1 else np.nan)
    OUT["parabolic_short"] = dict(n=len(d1), first_day_mean_short_ret=float(np.mean(d1)),
                                  first_day_median=float(np.median(d1)), later_mean=float(np.nanmean(later)),
                                  share_open_after_day1=float(np.mean(~np.isnan(later))))


def check_data():
    for t, day in [("DHR", "2016-07-05"), ("XRX", "2017-01-03"), ("EXPE", "2011-12-21")]:
        d = px(t)
        OUT[f"adj_{t}"] = dict(adj=float(d.close.pct_change()[day]), raw=float(d.close_raw.pct_change()[day]))


check_ibs(); check_short(); check_data(); check_rotation()  # noqa: E702
(ROOT / "docs/research/next-level/audit/lead_checks.json").write_text(json.dumps(OUT, indent=1))
print(json.dumps(OUT, indent=1))
