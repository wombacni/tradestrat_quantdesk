# ruff: noqa: E501
"""The 30 return streams on one common basis: daily net returns in EXCESS of the T-bill, NYSE days,
at a timing that can be traded wherever such a path exists.

'evidence' stream per strategy: development days = the walk-forward path of the record (parameters chosen on
earlier years only) where one exists; holdout days = frozen parameters at lag 1. Exceptions are in SPEC.
"""
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ["QUANTDESK_STORE"])
SNAP, AUD = ROOT / "history/snapshots", ROOT / "docs/research/next-level/audit"
A, B, C, D = "local-2026-12", "local-2026-12-14", "local-2026-12-21", "local-2026-12-21-lag1"

# id: (plain name, family, dev run, holdout run, cash, timing, selection, trials, survivorship pts/yr dev, hold)
#  cash: tb = idle cash earns T-bill inside ret; none = earns nothing, long exposure must be financed;
#        ls = long-short, intraday or overlay book, ret is already an excess return
#  timing: ok = tradable as recorded; lag1 = audit's lag-1 path; lag0 = only the untradable path exists
#  selection: wf = walk-forward (design choices leak); is = parameters chosen on the dev window; pre = rule fixed before
SPEC = {
    "mom_rot_ndx100": ("Five strongest Nasdaq-100 stocks, monthly", "momentum", B, D, "tb", "ok", "wf", 36, 2.5, 0.5),
    "mom_rot_sp500": ("Five strongest S&P 500 stocks, monthly", "momentum", B, D, "tb", "ok", "wf", 38, 2.5, 0.5),
    "mom_rot_sectors": ("Three strongest sector and industry ETFs, monthly", "momentum", B, D, "tb", "ok", "wf", 34, 0.5, 0.0),
    "sector_rel_resid_mom": ("Stocks strong against their sector (residual momentum)", "momentum", C, C, "none", "ok", "wf", 30, 1.7, 0.8),
    "sector_rel_high_leaders": ("Stocks near their 52-week high, by sector", "momentum", C, C, "none", "ok", "wf", 30, 1.7, 0.8),
    "dual_momentum_etf": ("Dual momentum: US or foreign shares, else bonds", "trend", B, D, "tb", "ok", "wf", 36, 0.0, 0.0),
    "meanrev_etf_opt": ("Index-ETF reversal after a weak close, tuned (live book)", "index_reversal", D, D, "none", "ok", "is", 72, 0.0, 0.0),
    "meanrev_index_etf": ("Index-ETF reversal, original rule", "index_reversal", None, None, "none", "lag1", "pre", 12, 0.0, 0.0),
    "meanrev_etf_fresh": ("Same reversal rule on 22 other ETFs", "index_reversal", None, None, "none", "lag1", "pre", 13, 0.0, 0.0),
    "meanrev_etf_book": ("Reversal on 20 ETFs, risk sized", "index_reversal", None, None, "none", "lag1", "is", 15, 0.0, 0.0),
    "vix_term_regime": ("SPY or cash by VIX term structure", "vix", C, C, "tb", "ok", "wf", 106, 0.0, 0.0),
    "vix_spike_spy": ("Buy SPY after VIX spikes", "vix", C, C, "tb", "ok", "wf", 106, 0.0, 0.0),
    "vix_vrp_spy": ("SPY or cash by variance risk premium", "vix", C, C, "tb", "ok", "wf", 106, 0.0, 0.0),
    "sector_rel_reversal_monthly": ("Monthly sector-relative reversal", "stock_reversal", C, C, "ls", "ok", "wf", 30, 0.5, 0.2),
    "sector_rel_reversal_event": ("Event-triggered sector-relative reversal", "stock_reversal", C, C, "ls", "ok", "wf", 30, 0.02, 0.01),
    "sector_rel_reversal_conditioned": ("Sector-relative reversal, calm names only", "stock_reversal", C, C, "ls", "ok", "wf", 30, 0.5, 0.2),
    "resid_reversal_sp500": ("Weekly residual reversal, S&P 500", "stock_reversal", A, A, "ls", "lag0", "pre", 10, 0.5, 0.2),
    "pairs_coint": ("Pairs by cointegration", "pairs", A, A, "ls", "lag0", "wf", 41, 0.02, 0.0),
    "pairs_distance": ("Pairs by price distance", "pairs", A, A, "ls", "lag0", "wf", 23, 0.1, 0.03),
    "open_us_orb": ("Opening range breakout, Nasdaq ETF", "intraday", A, A, "ls", "ok", "wf", 185, 0.0, 0.0),
    "open_eu_orb": ("Opening range breakout, DAX at CFD costs", "intraday", A, A, "ls", "ok", "wf", 184, 0.0, 0.0),
    "orb_dax_futures": ("Opening range breakout, DAX at futures costs", "intraday", B, B, "ls", "ok", "wf", 364, 0.0, 0.0),
    "pullback_stocks_st": ("Buy pullbacks in strong S&P 500 stocks, rest in SPY", "swing", A, A, "none", "ok", "wf", 85, 0.3, 0.1),
    "swing_ndx100": ("Momentum swing, Nasdaq-100", "swing", B, B, "tb", "ok", "wf", 101, 0.2, 0.05),
    "swing_sp500": ("Momentum swing, S&P 500", "swing", B, B, "tb", "ok", "wf", 101, 0.2, 0.05),
    "qm_breakout": ("Breakout of tight consolidations", "swing", A, A, "ls", "ok", "wf", 113, 0.05, 0.02),
    "qm_episodic_pivot": ("Big gap on heavy volume", "swing", A, A, "ls", "lag0", "wf", 39, 1.0, 0.5),
    "qm_parabolic_short": ("Short after a parabolic run", "swing", None, None, "ls", "lag1", "is", 29, 0.0, 0.0),
    "portfolio_core": ("Core book: two momentum books and index reversal", "portfolio", None, None, "", "ok", "wf", 554, 0.9, 0.15),
    "portfolio_multi": ("Book of momentum, reversal, DAX and pairs", "portfolio", None, None, "", "lag0", "wf", 554, 0.05, 0.0),
}
HOLD = {k: "2024-01-01" for k in ("open_us_orb", "open_eu_orb", "orb_dax_futures", "qm_breakout", "qm_episodic_pivot", "qm_parabolic_short")}
START = {"meanrev_index_etf": "2008", "resid_reversal_sp500": "2012"}
SPY = pd.read_parquet(STORE / "daily/SPY.parquet")["close"]
QQQ = pd.read_parquet(STORE / "daily/QQQ.parquet")["close"].reindex(SPY.index)
CAL = SPY.index
_r = pd.read_csv(STORE / "meta/rates.csv", parse_dates=["date"]).set_index("date")["dtb3"].astype(float)
RF = (_r.reindex(CAL.union(_r.index)).ffill().reindex(CAL).shift(1) / 100 / 252).fillna(0)
SPYX = SPY.pct_change().fillna(0) - RF
QQQX = QQQ.pct_change(fill_method=None).fillna(0) - RF


def to_nyse(s):
    """Compound returns booked on non-NYSE days into the next NYSE day."""
    i = CAL.searchsorted(s.index)
    ok = i < len(CAL)
    return (1 + s[ok]).groupby(CAL[i[ok]]).prod() - 1


def read(run, sid, name="returns.csv"):
    return pd.read_csv(SNAP / run / sid / name, parse_dates=["date"]).set_index("date")


def excess(d, cash):
    x, e = to_nyse(d["ret"]), d["exposure"] if "exposure" in d else None
    if cash == "tb":
        return x - RF.reindex(x.index)
    if cash == "none":
        e = e.groupby(CAL[np.minimum(CAL.searchsorted(e.index), len(CAL) - 1)]).last()
        return x - e.reindex(x.index).fillna(0).clip(0, 1.5) * RF.reindex(x.index)
    return x


def month_ends(idx):
    p = CAL.searchsorted(idx)
    nxt = CAL[np.minimum(p + 1, len(CAL) - 1)]
    return idx[(idx.month != nxt.month)]


def inv_vol_book(X, window=252, min_obs=126, cap=None, cost=5e-4, groups=None):
    """Month-end inverse-vol weights from returns through the day BEFORE the rebalance (lag 1), summing to 1."""
    vol = X.rolling(window, min_periods=min_obs).std().shift(1)
    vol = vol.where(vol > 1e-5)                              # a stream that did not trade for a year has no weight
    W = 1 / vol.loc[month_ends(X.index)]
    W = W.where(X.notna().loc[W.index])
    W = W.div(W.sum(axis=1), axis=0)
    if cap:
        for _ in range(50):
            over = W.clip(upper=cap)
            room = (W < cap) & W.notna()
            spare = 1 - over.sum(axis=1)
            base = over.where(room)
            W = over.add(base.div(base.sum(axis=1).replace(0, np.nan), axis=0).mul(spare, axis=0), fill_value=0)
            W = W.where(over.notna())
            if (W.max(axis=1) <= cap + 1e-9).all():
                break
        W = W.clip(upper=cap)
    return hold(X, W, cost), W


def hold(X, W, cost=5e-4):
    """Weights set at the close of each row date of W, constant to the next one; cost on weight changes."""
    H = W.fillna(0).reindex(X.index).ffill().shift(1)
    r = (H * X.fillna(0)).sum(axis=1)
    c = W.fillna(0).diff().abs().sum(axis=1).reindex(X.index).fillna(0) * cost
    s = H.abs().sum(axis=1) > 0
    return (r - c)[s.cummax()]


def load_all():
    S, l1 = {}, pd.read_csv(AUD / "lag1_reversal_returns.csv", parse_dates=["date"]).set_index("date")
    for sid, (_, fam, dev, hold_run, cash, *_rest) in SPEC.items():
        if fam == "portfolio":
            continue
        h0 = HOLD.get(sid, "2022-01-01")
        if sid in l1:
            d = l1[[sid, sid + "_exposure"]].set_axis(["ret", "exposure"], axis=1).dropna()
            x = excess(d, cash)
        elif sid == "qm_parabolic_short":
            x = excess(pd.read_csv(AUD / "lag1_parabolic_returns.csv", parse_dates=["date"]).set_index("date"), cash)
        else:
            a, b = read(dev, sid), read(hold_run, sid)
            a = a[a.oos == 1]
            x = pd.concat([excess(a, cash).loc[:pd.Timestamp(h0) - pd.Timedelta(days=1)], excess(b, cash).loc[h0:]])
        S[sid] = x.loc[START.get(sid, "2000"):]
    comp = pd.DataFrame({k: S[k] for k in ("mom_rot_ndx100", "mom_rot_sp500", "meanrev_etf_opt")})
    S["portfolio_core"], _ = inv_vol_book(comp.loc["2010-03":])
    S["portfolio_core"] = S["portfolio_core"].loc["2010-09":]
    comp = comp.assign(dax=S["orb_dax_futures"], pairs=S["pairs_coint"])
    S["portfolio_multi"] = inv_vol_book(comp.loc["2010-03":])[0].loc["2010-09":]
    e = read(D, "meanrev_etf_opt", "returns_1540.csv")
    return {k: S[k] for k in SPEC}, e


if __name__ == "__main__":
    S, e = load_all()
    print(e.head(2))
    for k, x in S.items():
        h = pd.Timestamp(HOLD.get(k, "2022-01-01"))
        f = lambda z: round(z.mean() / z.std() * 252 ** .5, 2)  # noqa: E731
        print(f"{k:34s} {x.index[0].date()} {len(x):5d} dev {f(x[x.index < h]):6.2f} hold {f(x[x.index >= h]):6.2f} vol {x.std()*252**.5:.3f}")
