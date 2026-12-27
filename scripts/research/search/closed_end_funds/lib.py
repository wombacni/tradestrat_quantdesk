# ruff: noqa: E501
"""Closed-end fund screens: data, engine, statistics.

Locked period: every file is cut at 2021-12-31 as it is read, before anything is computed.
Data: ext/cef_universe/living.csv (313 funds alive on 2026-12-22: SURVIVORS ONLY), ext/cef_daily.
"""

import os
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ.get("QUANTDESK_STORE", "data/store"))
EXT = STORE / "ext"
END = pd.Timestamp("2021-12-31")
START = pd.Timestamp("2003-01-01")
HERE = Path(__file__).parent
BENCH = {
    "municipal": ("MUB", "IEF"),
    "other_taxable_income": ("AGG", "IEF"),
    "high_yield_or_high_income": ("HYG", "AGG"),
    "loans_and_clo": ("BKLN", "HYG", "AGG"),
    "preferred": ("PFF", "AGG"),
    "convertible": ("CWB", "SPY"),
    "non_us_or_global": ("EFA",),
    "equity": ("SPY",),
    "sector_equity": ("SPY",),
    "unclassified": ("SPY",),
}


def _read(kind, s):
    d = pd.read_csv(EXT / "cef_daily/raw" / kind / f"{s}.csv", parse_dates=["date"])
    d = d[d.date <= END]
    d = d[d.Close > 0].drop_duplicates("date")
    return d.set_index("date").sort_index()


def load():
    u = pd.read_csv(EXT / "cef_universe/living.csv")
    etf = pd.read_parquet(
        EXT / "etf_daily/clean/daily.parquet",
        columns=["adj_close", "ticker"],
        filters=[
            ("ticker", "in", ["SPY", "IEF", "AGG", "HYG", "MUB", "BKLN", "PFF", "CWB", "EFA"]),
            ("date", "<=", END),
        ],
    )
    etf = etf.reset_index().pivot(index="date", columns="ticker", values="adj_close")
    cal = etf.SPY.dropna().index
    cal = cal[cal >= "1999-01-01"]
    fixes = pd.read_csv(EXT / "cef_daily/nav_split_fixes.csv")  # split dates and factors only
    cols = {k: {} for k in ("close", "adj", "vol", "div", "nav")}
    for r in u.itertuples():
        p, n = _read("price", r.ticker), _read("nav", r.nav_symbol)
        if len(p) < 60 or len(n) < 60:
            continue
        nav = n.Close.copy()
        for f in fixes[fixes.ticker == r.ticker].itertuples():
            x = np.log(p.Close / nav).dropna()
            off = ((x + np.log(f.factor)).abs() < x.abs()) & (x.index < f.split_date)
            off = off.reindex(nav.index).ffill().fillna(False).astype(bool)
            nav[off] /= f.factor
        cols["close"][r.ticker] = p.Close
        cols["adj"][r.ticker] = p["Adj Close"]
        cols["vol"][r.ticker] = p.Volume
        cols["div"][r.ticker] = p.Dividends
        cols["nav"][r.ticker] = nav
    d = {k: pd.DataFrame(v).reindex(cal) for k, v in cols.items()}
    d["cal"] = cal
    u = u.set_index("ticker").loc[d["close"].columns]
    d["cls"] = u.asset_class_guess
    d["sponsor"] = u.sponsor.str.replace(r" \(.*\)", "", regex=True)
    close, adj = d["close"], d["adj"].ffill(limit=10)
    ret = adj.pct_change(fill_method=None)
    d["ret"] = ret.where(ret.abs() < 0.6).fillna(0.0)
    nav = d["nav"].ffill(limit=3)
    disc = close.ffill(limit=3) / nav - 1
    d["disc"] = disc.where((disc > -0.5) & (disc < 1.0))
    navret = (nav + d["div"].fillna(0)) / nav.shift() - 1
    d["navret"] = navret.where(navret.abs() < 0.25)
    adv = (close * d["vol"]).rolling(60, min_periods=40).median()
    d["adv"] = adv
    d["elig"] = (
        (close >= 3) & (adv >= 250_000) & d["disc"].notna() & (close.notna().cumsum() >= 252)
    )
    # conservative half-spread a side: 15 bp from USD 1M median daily volume, 30 bp below
    d["half"] = pd.DataFrame(
        np.where(adv >= 1_000_000, 0.0015, 0.0030), index=cal, columns=close.columns
    )
    er = etf.reindex(cal).pct_change(fill_method=None)
    d["etf"] = er
    b = {}
    for c, names in BENCH.items():
        s = er[names[0]]
        for alt in names[1:]:
            s = s.fillna(er[alt])
        b[c] = s.fillna(0.0)
    d["bench"] = pd.DataFrame(b)
    ff = pd.read_parquet(EXT / "french/daily.parquet", columns=["rf"])
    d["rf"] = ff.rf[ff.index <= END].reindex(cal).ffill().fillna(0.0)
    return d


def rebal_days(cal, freq):
    s = pd.Series(cal, index=cal)
    return pd.DatetimeIndex(s.groupby(cal.to_period(freq)).last().values)


def quantile_weights(d, score, days, q=0.2, groups=None, elig=None):
    """Lowest-score q of the eligible funds, within groups (small groups pooled), equal weight."""
    elig = d["elig"] if elig is None else elig
    groups = d["cls"] if groups is None else groups
    out = {}
    for t in days:
        s = score.loc[t].where(elig.loc[t]).dropna()
        if len(s) < 10:
            out[t] = pd.Series(dtype=float)
            continue
        g = groups.reindex(s.index)
        n = g.map(g.value_counts())
        g = g.where(n >= 5, "pooled")
        rank = s.groupby(g).rank(pct=True, method="first")
        pick = rank[rank <= q].index
        out[t] = pd.Series(1.0 / len(pick), index=pick) if len(pick) else pd.Series(dtype=float)
    return out


def run(d, targets, lag=1, cost_mult=1.0):
    """targets: {signal day: weights}. Traded at the close lag sessions later; drift in between.
    Returns (net daily return, bench daily return at the book's class mix, one-way turnover a year, mean names)."""
    cal, R = d["cal"], d["ret"].values
    cols = d["ret"].columns
    H, B = d["half"].values, d["bench"][d["cls"].values].values
    etfb = d["rf"].values
    pos = {cal.get_loc(t) + lag: w for t, w in targets.items() if cal.get_loc(t) + lag < len(cal)}
    w = np.zeros(len(cols))
    net, bench, turn, names = np.zeros(len(cal)), np.zeros(len(cal)), np.zeros(len(cal)), []
    for i in range(len(cal)):
        gross = w @ R[i]
        cash = 1 - w.sum()
        net[i] = gross + cash * etfb[i]
        bench[i] = w @ B[i] + cash * etfb[i]
        w = w * (1 + R[i]) / (1 + net[i])
        if i in pos:
            new = pos[i].reindex(cols).fillna(0.0).values
            dw = np.abs(new - w)
            net[i] -= cost_mult * (dw @ H[i])
            turn[i] = dw.sum() / 2
            names.append((new > 0).sum())
            w = new
    out = pd.DataFrame({"net": net, "bench": bench, "turn": turn}, index=cal)
    out = out[out.index >= START]
    return out, float(np.mean(names)) if names else 0.0


def nw_t(x, lags=10):
    x = np.asarray(x, float)
    x = x[np.isfinite(x)]
    e = x - x.mean()
    v = e @ e / len(x)
    for k in range(1, lags + 1):
        v += 2 * (1 - k / (lags + 1)) * (e[k:] @ e[:-k]) / len(x)
    return x.mean() / np.sqrt(v / len(x)) if v > 0 else np.nan


def stats(d, r, start=None):
    r = r[r.index >= (start or START)]
    ex = r - d["rf"].reindex(r.index)
    eq = (1 + r).cumprod()
    return {
        "ret": eq.iloc[-1] ** (252 / len(r)) - 1,
        "vol": r.std() * 252**0.5,
        "sr": ex.mean() / ex.std() * 252**0.5,
        "dd": (eq / eq.cummax() - 1).min(),
    }


def alpha(d, r, ew):
    """Daily regression of excess return on SPY, IEF, HYG, EW of the same funds (from 2007-05)."""
    X = pd.concat(
        [d["etf"][["SPY", "IEF", "HYG"]].sub(d["rf"], axis=0), (ew - d["rf"]).rename("ew")], axis=1
    )
    y = (r - d["rf"]).rename("y")
    z = pd.concat([y, X], axis=1).dropna().loc[START:]
    A = np.column_stack([np.ones(len(z)), z.iloc[:, 1:].values])
    b = np.linalg.lstsq(A, z.y.values, rcond=None)[0]
    res = z.y.values - A @ b
    return b[0] * 252, nw_t(res + b[0])


def summary(d, out, ew):
    r = out.net
    s = stats(d, r)
    ew = ew.reindex(r.index)
    x = r - ew
    xb = r - out.bench
    s["turn"] = out.turn.sum() / (len(out) / 252)
    s["vs_ew"], s["t_ew"] = x.mean() * 252, nw_t(x)
    s["vs_bench"], s["t_bench"] = xb.mean() * 252, nw_t(xb)
    s["alpha"], s["t_alpha"] = alpha(d, r, ew)
    for a, b in (("03", "09"), ("10", "15"), ("16", "21")):
        s[f"ew_{a}_{b}"] = x.loc[f"20{a}" : f"20{b}"].mean() * 252
    y = x.groupby(x.index.year).sum()
    s["best_year"], s["best_share"] = int(y.idxmax()), y.max() / y.sum() if y.sum() > 0 else np.nan
    s["years_pos"] = f"{int((y > 0).sum())}/{len(y)}"
    return s


def log(idea, variant, period, figures):
    f = HERE / "trials.csv"
    row = pd.DataFrame(
        [
            {
                "idea": idea,
                "variant": variant,
                "period": period,
                "figures": figures,
                "date": "2026-12-27",
            }
        ]
    )
    row.to_csv(f, mode="a", header=not f.exists(), index=False)


def fmt(s):
    return (
        f"ret {s['ret']:.1%} vol {s['vol']:.1%} SR {s['sr']:.2f} DD {s['dd']:.0%} turn {s['turn']:.1f} | "
        f"vsEW {s['vs_ew']:+.1%} (t {s['t_ew']:.1f}) vsIdx {s['vs_bench']:+.1%} (t {s['t_bench']:.1f}) "
        f"alpha {s['alpha']:+.1%} (t {s['t_alpha']:.1f}) | subEW {s['ew_03_09']:+.1%} {s['ew_10_15']:+.1%} "
        f"{s['ew_16_21']:+.1%} | yrs+ {s['years_pos']} best {s['best_year']} {s['best_share']:.0%}"
    )
