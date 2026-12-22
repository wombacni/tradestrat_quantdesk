"""Independent re-implementation of the ETF reversal family and vix_term_regime (audit task B).

Plain pandas/numpy, nothing imported from quantdesk. Rules taken from docs/STRATEGIES.md 3c,
docs/research/realism-lag1.md, docs/research/vix-plan.md (S1), config/research/*.yaml and meta.json.

Run:  QUANTDESK_STORE=.../data/store python scripts/nl/audit/rederive_reversal.py [first|all]
'first' = text-only pass and the comparison with the records; 'all' adds the second pass, the lag-1
robustness rows, the trade decomposition, the event study and the data checks.
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
STORE = Path(os.environ.get("QUANTDESK_STORE", ROOT / "data" / "store"))
SNAP = ROOT / "history" / "snapshots"
OUT = ROOT / "docs" / "research" / "next-level" / "audit"

INDEX4 = ["SPY", "QQQ", "IWM", "DIA"]
SECTORS = ["XLK", "XLF", "XLE", "XLV", "XLI", "XLY", "XLP", "XLU", "XLB"]
COUNTRIES = ["EWJ", "EWG", "EWU", "EWZ", "FXI", "EFA", "EEM"]
BONDS = ["TLT", "IEF", "LQD", "HYG", "GLD", "SLV"]
FRESH = SECTORS + COUNTRIES + BONDS
BOOK = INDEX4 + SECTORS + COUNTRIES
FOUR_BP = {"IWM", "EWU", "EWG", "EWJ", "IEF", "HYG"}
GRID_TH = [0.1, 0.15, 0.2, 0.25, 0.3]
GRID_EXIT = ["next_close", "above_prior_high", "ibs_gt_0.5", "max_3d"]
GRID_REG = ["none", "spy_above_200d", "vix_above_1y_median"]
END = pd.Timestamp("2026-12-11")
ANN = 252.0

_cache: dict = {}
# Second pass only (detail taken from the original code): the original ETF scripts read ^VIX in the
# same panel as the ETFs, so the calendar is the union (close forward-filled, high/low missing).
VIX_DATES_IN_CALENDAR = False


def cost_of(t: str) -> float:
    return (4.0 if t in FOUR_BP else 2.0) / 1e4


def load(t: str) -> pd.DataFrame:
    if t not in _cache:
        d = pd.read_parquet(STORE / "daily" / f"{t}.parquet").sort_index()
        _cache[t] = d[~d.index.duplicated()].loc[:END]
    return _cache[t]


def calendar() -> pd.DatetimeIndex:
    idx = load("SPY").index
    return idx.union(load("_iVIX").index) if VIX_DATES_IN_CALENDAR else idx


def closes(t: str) -> pd.Series:
    c = load(t)["close"].reindex(calendar())
    return c.ffill(limit=5) if VIX_DATES_IN_CALENDAR else c


def tbill(idx: pd.DatetimeIndex) -> pd.Series:
    """Daily T-bill return: DTB3 known at the previous close, /252."""
    r = pd.read_csv(STORE / "meta" / "rates.csv", parse_dates=["date"]).set_index("date")["dtb3"]
    r = r.reindex(r.index.union(idx)).ffill().reindex(idx)
    return r.shift(1).bfill() / 100.0 / ANN


def panel(tickers, field):
    idx = calendar()
    return pd.DataFrame({t: load(t)[field].reindex(idx) for t in tickers}, index=idx)


def returns_panel(tickers):
    idx = calendar()
    return pd.DataFrame({t: closes(t).pct_change(fill_method=None) for t in tickers}, index=idx)


def ibs_of(t: str) -> pd.Series:
    d = load(t)
    rng = d["high"] - d["low"]
    return ((d["close"] - d["low"]) / rng.where(rng > 0)).reindex(calendar())


# ------------------------------------------------------------------ engine
def run(weights: pd.DataFrame, rets: pd.DataFrame, costs: dict, mult: float = 1.0):
    """weights[t] = target decided/filled at close t; it earns from t+1. Cost is booked on t."""
    w = weights.fillna(0.0)
    held = w.shift(1).fillna(0.0)
    c = pd.Series({k: costs[k] * mult for k in w.columns})
    gross = (held * rets[w.columns].fillna(0.0)).sum(axis=1)
    traded = (w - held).abs()
    cost = traded.mul(c, axis=1).sum(axis=1)
    return pd.DataFrame(
        {
            "ret": gross - cost,
            "ret_gross": gross,
            "exposure": held.abs().sum(axis=1),
            "n_pos": (held.abs() > 0).sum(axis=1),
            "turnover": traded.sum(axis=1),
        }
    )


def path(weights, tickers, mult2=True):
    rets = returns_panel(tickers)
    costs = {t: cost_of(t) for t in tickers}
    a = run(weights, rets, costs, 1.0)
    a["ret_2x"] = run(weights, rets, costs, 2.0)["ret"]
    return a


# ------------------------------------------------------------------ signals
def a1_weights(tickers, th=0.2, lag=0):
    sig = pd.DataFrame({t: (ibs_of(t) < th).astype(float) for t in tickers})
    return (sig / len(tickers)).shift(lag).fillna(0.0)


def book_weights(lag=0, min_periods=60):
    r = returns_panel(BOOK)
    vol = r.rolling(60, min_periods=min_periods).std()
    sig = pd.DataFrame({t: (ibs_of(t) < 0.2).astype(float) for t in BOOK})
    w = (0.0025 / vol).clip(upper=0.5) * sig
    w = w.replace([np.inf, -np.inf], np.nan).fillna(0.0)
    s = w.sum(axis=1)
    w = w.div(s.where(s > 1.0, 1.0), axis=0)
    return w.shift(lag).fillna(0.0)


def regime_mask(name: str) -> pd.Series:
    idx = calendar()
    if name == "none":
        return pd.Series(True, index=idx)
    if name == "spy_above_200d":
        c = closes("SPY")
        return (c > c.rolling(200, min_periods=200).mean()).reindex(idx, fill_value=False)
    v = load("_iVIX")["close"]
    m = v > v.rolling(252, min_periods=252).median()
    return m.reindex(idx, method="ffill").fillna(False).astype(bool)


def state_machine(ibs, close, high, th, exit_rule, reg):
    """1 = long after the close of t. Entry: ibs<th and regime; a fresh entry restarts the count."""
    n = len(ibs)
    out = np.zeros(n)
    pos, held = 0, 0
    for i in range(n):
        entry = bool(ibs[i] < th) and bool(reg[i])
        if pos:
            held += 1
        if entry:
            pos, held = 1, 0
        elif pos:
            above = i > 0 and close[i] > high[i - 1]
            if exit_rule == "next_close":
                done = True
            elif exit_rule == "above_prior_high":
                done = above
            elif exit_rule == "ibs_gt_0.5":
                done = bool(ibs[i] > 0.5)
            else:  # max_3d
                done = above or held >= 3
            if done:
                pos, held = 0, 0
        out[i] = pos
    return out


def variant_weights(th, exit_rule, regime, lag=0, tickers=INDEX4, ibs_override=None, start=None):
    idx = calendar()
    reg = regime_mask(regime).to_numpy()
    cols = {}
    for t in tickers:
        ib = (ibs_override[t] if ibs_override is not None else ibs_of(t)).reindex(idx)
        c = closes(t)
        h = load(t)["high"].reindex(idx)
        i0 = 0 if start is None else idx.searchsorted(pd.Timestamp(start))
        st = np.zeros(len(idx))
        st[i0:] = state_machine(
            ib.to_numpy()[i0:], c.to_numpy()[i0:], h.to_numpy()[i0:], th, exit_rule, reg[i0:]
        )
        cols[t] = st / len(INDEX4)
    return pd.DataFrame(cols, index=idx).shift(lag).fillna(0.0)


# ------------------------------------------------------------------ statistics
def sharpe(x) -> float:
    x = np.asarray(x, float)
    s = x.std(ddof=1)
    return float(x.mean() / s * np.sqrt(ANN)) if s > 0 else 0.0


def cagr(x) -> float:
    x = np.asarray(x, float)
    return float(np.prod(1 + x) ** (ANN / len(x)) - 1)


def max_dd(x) -> float:
    eq = np.concatenate([[1.0], np.cumprod(1 + np.asarray(x, float))])
    return float((eq / np.maximum.accumulate(eq) - 1).min())


def boot_ci(x, n_boot=2000, mean_block=21, seed=12345):
    """Stationary block bootstrap (Politis-Romano) percentile interval of the annualised Sharpe."""
    x = np.asarray(x, float)
    n = len(x)
    rng = np.random.default_rng(seed)
    stats = np.empty(n_boot)
    for b0 in range(0, n_boot, 500):
        m = min(500, n_boot - b0)
        new = rng.random((m, n)) < 1.0 / mean_block
        new[:, 0] = True
        starts = rng.integers(0, n, size=(m, n))
        pos = np.arange(n)
        last = np.maximum.accumulate(np.where(new, pos, 0), axis=1)
        idx = (np.take_along_axis(starts, last, axis=1) + pos - last) % n
        s = x[idx]
        stats[b0 : b0 + m] = s.mean(axis=1) / s.std(axis=1, ddof=1) * np.sqrt(ANN)
    lo, hi = np.percentile(stats, [2.5, 97.5])
    return float(lo), float(hi)


def nw_alpha(y, x, lags=None):
    """OLS y = a + b x with Newey-West (Bartlett) errors. Returns annualised alpha, t, beta."""
    y = np.asarray(y, float)
    x = np.asarray(x, float)
    n = len(y)
    if lags is None:
        lags = int(np.floor(4 * (n / 100.0) ** (2.0 / 9.0)))
    X = np.column_stack([np.ones(n), x])
    xtx = np.linalg.inv(X.T @ X)
    b = xtx @ (X.T @ y)
    u = X * (y - X @ b)[:, None]
    S = u.T @ u
    for k in range(1, lags + 1):
        g = u[k:].T @ u[:-k]
        S += (1 - k / (lags + 1)) * (g + g.T)
    V = xtx @ S @ xtx
    return {
        "alpha_ann": float(b[0] * ANN),
        "alpha_t_nw": float(b[0] / np.sqrt(V[0, 0])),
        "beta": float(b[1]),
        "lags": lags,
    }


def cluster_ols(y, d, dates):
    """OLS y = a + b d with errors clustered by date. d=None gives the mean only."""
    y = np.asarray(y, float)
    X = np.ones((len(y), 1)) if d is None else np.column_stack([np.ones(len(y)), d])
    xtx = np.linalg.pinv(X.T @ X)
    b = xtx @ (X.T @ y)
    u = X * (y - X @ b)[:, None]
    g = pd.DataFrame(u).groupby(np.asarray(dates)).sum().to_numpy()
    G = len(g)
    if G < 3:
        return float(b[-1]), None
    V = xtx @ (g.T @ g) @ xtx * G / (G - 1)
    se = np.sqrt(V[-1, -1])
    return float(b[-1]), (float(b[-1] / se) if se > 0 else None)


# ------------------------------------------------------------------ records and comparison
def record(run_id, sid, name="returns.csv") -> pd.DataFrame:
    return pd.read_csv(SNAP / run_id / sid / name, parse_dates=["date"]).set_index("date")


def compare(mine: pd.DataFrame, rec: pd.DataFrame, windows: dict, col="ret", rcol=None) -> dict:
    rcol = rcol or col
    common = rec.index.intersection(mine.index)
    a = mine.loc[common, col].astype(float)
    b = rec.loc[common, rcol].astype(float)
    diff = (a - b).abs()
    out = {
        "n_record": int(len(rec)),
        "n_common": int(len(common)),
        "record_days_missing_in_mine": int(len(rec.index.difference(mine.index))),
        "corr": float(np.corrcoef(a, b)[0, 1]),
        "max_abs_diff": float(diff.max()),
        "days_off_gt_1bp": int((diff > 1e-4).sum()),
        "first_day_off": str(diff[diff > 1e-4].index[0].date()) if (diff > 1e-4).any() else None,
        "windows": {},
    }
    if col == "ret":
        if "exposure" in rec and "exposure" in mine:
            e = (mine.loc[common, "exposure"] - rec.loc[common, "exposure"]).abs()
            out["exposure_days_off"] = int((e > 1e-6).sum())
        if "ret_2x" in rec and "ret_2x" in mine:
            out["ret_2x_max_abs_diff"] = float(
                (mine.loc[common, "ret_2x"] - rec.loc[common, "ret_2x"]).abs().max()
            )
    for k, f in windows.items():
        m = f(rec.loc[common])
        if m.sum() < 30:
            continue
        out["windows"][k] = {
            "n": int(m.sum()),
            "sharpe_mine": sharpe(a[m]),
            "sharpe_record": sharpe(b[m]),
            "cagr_mine": cagr(a[m]),
            "cagr_record": cagr(b[m]),
        }
    return out


def years(a, b):
    return lambda df: (df.index >= f"{a}-01-01") & (df.index <= f"{b}-12-31")


EVAL_WINDOWS = {
    "2008-2026": years(2008, 2026),
    "2008-2016": years(2008, 2016),
    "2017-2026": years(2017, 2026),
}
FLAG_WINDOWS = {
    "headline": lambda df: (df["oos"] == 1) & (df["holdout"] == 0),
    "holdout": lambda df: df["holdout"] == 1,
    "all_oos": lambda df: df["oos"] == 1,
}


# ------------------------------------------------------------------ walk-forward (meanrev_etf_opt)
def grid():
    return [(i, j, k) for i in range(5) for j in range(4) for k in range(3)]


def plateau_pick(scores: dict) -> tuple:
    best, bv = None, -np.inf
    for key in sorted(scores):
        vals = [scores[key]]
        for ax in range(len(key)):
            for step in (-1, 1):
                nb = list(key)
                nb[ax] += step
                if tuple(nb) in scores:
                    vals.append(scores[tuple(nb)])
        v = float(np.mean(vals))
        if v > bv + 1e-12:
            best, bv = key, v
    return best


def opt_walkforward(switch_bps=4.0, embargo=5, sel_ddof=1, stitch_weights=False):
    idx = calendar()
    variants, wts, wparts = {}, {}, []
    for key in grid():
        i, j, k = key
        w = variant_weights(GRID_TH[i], GRID_EXIT[j], GRID_REG[k])
        variants[key], wts[key] = path(w, INDEX4), w
    start = idx.searchsorted(pd.Timestamp("2008-01-01"))
    pieces, folds, prev = [], [], None
    for y in range(2011, 2027):
        test = idx[idx.year == y]
        t0 = idx.searchsorted(test[0])
        train = idx[start : t0 - embargo]
        scores = {
            key: float(
                v.loc[train, "ret"].mean() / v.loc[train, "ret"].std(ddof=sel_ddof) * np.sqrt(ANN)
            )
            for key, v in variants.items()
        }
        pick = plateau_pick(scores)
        piece = variants[pick].loc[test].copy()
        if prev is not None and prev != pick:
            g_old = variants[prev].loc[idx[t0 - 1], "exposure"]
            g_new = piece["exposure"].iloc[0]
            chg = switch_bps / 1e4 * 0.5 * (g_old + g_new)
            piece.iloc[0, piece.columns.get_loc("ret")] -= chg
            piece.iloc[0, piece.columns.get_loc("ret_2x")] -= 2 * chg
        prev = pick
        i, j, k = pick
        folds.append(
            {
                "year": y,
                "ibs_entry": GRID_TH[i],
                "exit": GRID_EXIT[j],
                "regime": GRID_REG[k],
                "train": [str(train[0].date()), str(train[-1].date())],
                "train_sharpe": scores[pick],
                "test_sharpe": sharpe(piece["ret"]),
            }
        )
        pieces.append(piece)
        wparts.append(wts[pick].loc[test])
    if stitch_weights:  # one book holding the chosen weights; boundary turnover pays the ETF cost
        wp = pd.concat(wparts)
        return path(wp, INDEX4), folds
    return pd.concat(pieces), folds


# ------------------------------------------------------------------ 15:40 variant
def intraday_ibs(t: str, cutoff="15:40", half_day_cutoff=None):
    """IBS at the cutoff from 1-minute bars. Bars are labelled by their START minute, so the last
    complete bar before 15:40 is 15:39. half_day_cutoff (e.g. '12:40') is used on 13:00 closes;
    None = the literal rule (all bars labelled before 15:40, i.e. the whole half day)."""
    key = ("intra", t, cutoff, half_day_cutoff)
    if key in _cache:
        return _cache[key]
    d = pd.concat(
        [pd.read_parquet(p) for p in sorted((STORE / "intraday" / t).glob("*.parquet"))]
    ).sort_index()
    d = d[~d.index.duplicated()].astype("float64")
    day = d.index.normalize()
    hhmm = d.index.hour * 60 + d.index.minute
    last_label = pd.Series(hhmm, index=day).groupby(level=0).max()
    half = last_label[last_label < 14 * 60].index
    cut = int(cutoff[:2]) * 60 + int(cutoff[3:])
    keep = (hhmm >= 9 * 60 + 30) & (hhmm < cut)
    if half_day_cutoff:
        hc = int(half_day_cutoff[:2]) * 60 + int(half_day_cutoff[3:])
        keep &= ~(day.isin(half) & (hhmm >= hc))
    s = d[keep]
    g = s.groupby(s.index.normalize())
    hi, lo, last = g["high"].max(), g["low"].min(), g["close"].last()
    rng = hi - lo
    out = ((last - lo) / rng.where(rng > 0)).rename(t)
    out.attrs["half_days"] = int(len(half))
    _cache[key] = out
    return out


def book_1540(half_day_cutoff=None, start="2016-01-04", warm_from_daily=False):
    idx = calendar()
    ib = {}
    for t in ["SPY", "QQQ"]:
        s = intraday_ibs(t, half_day_cutoff=half_day_cutoff).reindex(idx)
        if warm_from_daily:
            s = s.where(idx >= start, ibs_of(t))
        ib[t] = s
    w = variant_weights(
        0.15, "ibs_gt_0.5", "none", tickers=["SPY", "QQQ"], ibs_override=ib,
        start=None if warm_from_daily else start,
    )
    return path(w, ["SPY", "QQQ"]).loc[start:]


def book_2etf(lag):
    w = variant_weights(0.15, "ibs_gt_0.5", "none", lag=lag, tickers=["SPY", "QQQ"])
    return path(w, ["SPY", "QQQ"])


# ------------------------------------------------------------------ VIX term structure (S1)
def cash_returns():
    idx = calendar()
    bil = load("BIL")["close"].pct_change().reindex(idx)
    shy = load("SHY")["close"].pct_change().reindex(idx)
    return bil.where(bil.notna(), shy).fillna(0.0)


def vix_ratio():
    idx = load("SPY").index
    a, b = load("_iVIX")["close"], load("_iVIX3M")["close"]
    return (a / b).dropna().reindex(idx)


def vix_path(th, lag=1, spy_bp=5.0, cash_bp=1.0, mult=1.0, ffill=True, cost_shift=0,
             ffill_limit=None):
    idx = calendar()
    r = vix_ratio()
    if ffill:
        r = r.ffill(limit=ffill_limit)
    sig = (r.shift(lag) <= th).astype(float)
    w = sig.where(r.shift(lag).notna(), 0.0)
    spy = load("SPY")["close"].pct_change().reindex(idx).fillna(0.0)
    cash = cash_returns()
    held = w.shift(1).fillna(0.0)
    dw = (w - held).abs()
    cost = (dw * (spy_bp + cash_bp) / 1e4 * mult).shift(cost_shift).fillna(0.0)
    gross = held * spy + (1 - held) * cash
    return pd.DataFrame({"ret": gross - cost, "ret_gross": gross, "exposure": held, "turnover": dw})


def vix_walkforward(mult=1.0, embargo=5, train_start="2006-07-21", **kw):
    idx = calendar()
    ths = [0.95, 1.00, 1.05]
    v = {i: vix_path(th, mult=mult, **kw) for i, th in enumerate(ths)}
    v1 = {i: vix_path(th, **kw) for i, th in enumerate(ths)}  # selection always on 1x
    s0 = idx.searchsorted(pd.Timestamp(train_start))

    def pick_on(train):
        sc = {(i,): sharpe(v1[i].loc[train, "ret"]) for i in v1}
        return plateau_pick(sc)[0], {ths[i]: sharpe(v1[i].loc[train, "ret"]) for i in v1}

    pieces, folds, prev = [], [], None
    for y in range(2010, 2022):
        test = idx[idx.year == y]
        t0 = idx.searchsorted(test[0])
        train = idx[s0 : t0 - embargo]
        p, sc = pick_on(train)
        piece = v[p].loc[test].copy()
        piece["oos"], piece["holdout"] = 1, 0
        folds.append({"year": y, "th": ths[p], "train_sharpes": sc,
                      "train": [str(train[0].date()), str(train[-1].date())],
                      "test_sharpe": sharpe(piece["ret"])})
        pieces.append(piece)
        prev = p
    dev = idx[s0 : idx.searchsorted(pd.Timestamp("2022-01-01"))]
    frozen, sc = pick_on(dev)
    ho = v[frozen].loc["2022-01-01":].copy()
    ho["oos"], ho["holdout"] = 1, 1
    pieces.append(ho)
    out = pd.concat(pieces)
    chosen = {"th": ths[frozen], "dev_sharpes": sc, "switched_into_holdout": prev != frozen}
    return out, folds, chosen


# ------------------------------------------------------------------ first pass
def first_pass():
    res = {"assumptions": [
        "ret_t = w_{t-1}.r_t - cost.|w_t - w_{t-1}|: cost booked on the day of the fill "
        "(text silent)",
        "gross weights compared with targets (no drift inside a position)",
        "IBS undefined when high = low: no entry, state kept for path exits",
        "walk-forward: Sharpe ddof=1, ties to the first grid cell, switch charge = 4bp x half of "
        "(old + new gross) on the first test day; 2x path uses the 1x fold choices",
        "15:40: bars labelled by start minute, bars < 15:40 (last = 15:39); half days use "
        "every bar before 15:40, i.e. the whole day (literal reading)",
        "15:40 state starts flat on 2016-01-04",
        "VIX ratio forward-filled on the SPY calendar; cash = BIL, SHY before BIL's first return",
        "VIX cost 5bp+1bp on |dw|; training window from 2006-07-21 (first date of the "
        "record's folds)",
    ]}
    # meanrev_index_etf / fresh / book (lag 0 records)
    idx4 = path(a1_weights(INDEX4), INDEX4)
    res["meanrev_index_etf"] = compare(
        idx4, record("local-2026-12", "meanrev_index_etf"), EVAL_WINDOWS
    )
    fresh = path(a1_weights(FRESH), FRESH)
    res["meanrev_etf_fresh"] = compare(
        fresh, record("local-2026-12-14", "meanrev_etf_fresh"), EVAL_WINDOWS
    )
    book = path(book_weights(), BOOK)
    res["meanrev_etf_book"] = compare(
        book, record("local-2026-12-14", "meanrev_etf_book"), EVAL_WINDOWS
    )
    # meanrev_etf_opt
    wf, folds = opt_walkforward()
    rec = record("local-2026-12-14", "meanrev_etf_opt")
    res["meanrev_etf_opt_walkforward_lag0"] = compare(wf, rec, FLAG_WINDOWS)
    pub = json.loads((SNAP / "local-2026-12-14/meanrev_etf_opt/folds.json").read_text())
    same = sum(
        (f["ibs_entry"], f["exit"], f["regime"])
        == (p["params"]["ibs_entry"], p["params"]["exit"], p["params"]["regime"])
        for f, p in zip(folds, pub, strict=False)
    )
    res["meanrev_etf_opt_walkforward_lag0"]["folds_same_choice"] = f"{same}/{len(pub)}"
    res["meanrev_etf_opt_walkforward_lag0"]["folds_mine"] = folds
    l1 = path(variant_weights(0.15, "ibs_gt_0.5", "none", lag=1), INDEX4)
    rec1 = record("local-2026-12-21-lag1", "meanrev_etf_opt")
    res["meanrev_etf_opt_lag1"] = compare(l1, rec1, FLAG_WINDOWS)
    # 15:40
    r1540 = record("local-2026-12-21-lag1", "meanrev_etf_opt", "returns_1540.csv")
    r1540 = r1540.assign(holdout=(r1540.index >= "2022-01-01").astype(int))
    w15 = {"2016-2021": years(2016, 2021), "2022-2026": years(2022, 2026)}
    m = book_1540()
    res["meanrev_1540"] = compare(m, r1540, w15, col="ret")
    for lag in (0, 1):
        res[f"meanrev_1540_twoetf_lag{lag}"] = compare(
            book_2etf(lag).loc["2016-01-04":], r1540, w15, col="ret", rcol=f"ret_lag{lag}"
        )
    # vix
    vx, vfolds, frozen = vix_walkforward()
    vx2, _, _ = vix_walkforward(mult=2.0)
    vx["ret_2x"] = vx2["ret"]
    recv = record("local-2026-12-21", "vix_term_regime")
    res["vix_term_regime"] = compare(vx, recv, FLAG_WINDOWS)
    res["vix_term_regime"]["folds_mine"] = vfolds
    res["vix_term_regime"]["frozen_mine"] = frozen
    return res




# ------------------------------------------------------------------ second pass
def second_pass():
    """Same rules with the details that only the original code states."""
    global VIX_DATES_IN_CALENDAR
    res = {"details_taken_from_code": [
        "calendar: ^VIX is read in the same panel as the ETFs (scripts/research_meanrev.py:418, "
        "scripts/research_meanrev_ext.py:81), so VIX holiday rows become trading days; close is "
        "forward-filled 5 rows, high/low are not",
        "book volatility needs 20 observations, not 60 (meanrev_index.py risk_weights); it also "
        "includes the zero returns of the phantom days",
        "14 Dec walk-forward record = the chosen weights stitched and backtested as one book "
        "(research_meanrev_ext.py run_opt), not the stitched returns with a 4 bp switch charge",
        "15:40: early closes cut 20 minutes before the close, i.e. 12:40 "
        "(realism_lag1.py intraday_frames); this one was found from the data before the code was "
        "read, by testing 12:40 against the record",
        "VIX: ratio inputs forward-filled 2 rows, cost booked on the first day the new weight "
        "earns (vix_signals.path_returns), not on the fill day",
    ]}
    VIX_DATES_IN_CALENDAR = True
    try:
        res["meanrev_index_etf"] = compare(
            path(a1_weights(INDEX4), INDEX4),
            record("local-2026-12", "meanrev_index_etf"), EVAL_WINDOWS)
        res["meanrev_etf_fresh"] = compare(
            path(a1_weights(FRESH), FRESH),
            record("local-2026-12-14", "meanrev_etf_fresh"), EVAL_WINDOWS)
        res["meanrev_etf_book"] = compare(
            path(book_weights(min_periods=20), BOOK),
            record("local-2026-12-14", "meanrev_etf_book"), EVAL_WINDOWS)
        wf, _ = opt_walkforward(stitch_weights=True)
        res["meanrev_etf_opt_walkforward_lag0"] = compare(
            wf, record("local-2026-12-14", "meanrev_etf_opt"), FLAG_WINDOWS)
        res["meanrev_etf_opt_lag1"] = compare(
            path(variant_weights(0.15, "ibs_gt_0.5", "none", lag=1), INDEX4),
            record("local-2026-12-21-lag1", "meanrev_etf_opt"), FLAG_WINDOWS)
        sens = json.loads(
            (SNAP / "local-2026-12-14/meanrev_etf_opt/sensitivity.json").read_text())
        gap_is, gap_oos = [], []
        for row in sens["rows"]:
            q = row["params"]
            net = path(variant_weights(q["ibs_entry"], q["exit"], q["regime"]), INDEX4)["ret"]
            gap_is.append(abs(sharpe(net.loc["2008-01-01":"2021-12-31"]) - row["is"]))
            gap_oos.append(abs(sharpe(net.loc["2022-01-01":"2026-12-31"]) - row["oos"]))
        res["meanrev_etf_opt_grid_table"] = {
            "cells": len(sens["rows"]), "max_abs_sharpe_diff_2008_2021": float(max(gap_is)),
            "max_abs_sharpe_diff_2022_2026": float(max(gap_oos))}
    finally:
        VIX_DATES_IN_CALENDAR = False
    r1540 = record("local-2026-12-21-lag1", "meanrev_etf_opt", "returns_1540.csv")
    r1540 = r1540.assign(holdout=(r1540.index >= "2022-01-01").astype(int))
    w15 = {"2016-2021": years(2016, 2021), "2022-2026": years(2022, 2026)}
    res["meanrev_1540"] = compare(book_1540(half_day_cutoff="12:40"), r1540, w15)
    kw = {"ffill_limit": 2, "cost_shift": 1}
    vx, vfolds, frozen = vix_walkforward(**kw)
    vx2, _, _ = vix_walkforward(mult=2.0, **kw)
    vx["ret_2x"] = vx2["ret"]
    res["vix_term_regime"] = compare(
        vx, record("local-2026-12-21", "vix_term_regime"), FLAG_WINDOWS)
    pub = json.loads((SNAP / "local-2026-12-21/vix_term_regime/folds.json").read_text())
    n_same = sum(f["th"] == p["params"]["th"] for f, p in zip(vfolds, pub, strict=True))
    res["vix_term_regime"]["folds_same_choice"] = f"{n_same}/{len(pub)}"
    res["vix_term_regime"]["max_fold_train_sharpe_diff"] = float(max(
        abs(f["train_sharpes"][f["th"]] - p["train_metric"])
        for f, p in zip(vfolds, pub, strict=True)))
    res["vix_term_regime"]["frozen_mine"] = frozen
    s1 = json.loads((SNAP / "local-2026-12-21/vix_term_regime/sensitivity.json").read_text())
    res["vix_term_regime"]["grid_table_max_abs_sharpe_diff"] = float(max(
        abs(frozen["dev_sharpes"][row["params"]["th"]] - row["is"]) for row in s1["rows"]))
    return res


# ------------------------------------------------------------------ step 3: lag 1
STAT_WINDOWS = {"2008-2026": ("2008-01-01", "2026-12-31"),
                "2008-2016": ("2008-01-01", "2016-12-31"),
                "2017-2026": ("2017-01-01", "2026-12-31")}
RECORDS3 = {
    "meanrev_index_etf": (INDEX4, lambda lag: a1_weights(INDEX4, lag=lag)),
    "meanrev_etf_fresh": (FRESH, lambda lag: a1_weights(FRESH, lag=lag)),
    "meanrev_etf_book": (BOOK, lambda lag: book_weights(lag=lag)),
}


def perf(ret, exposure, rf, spy, ci=True):
    total = np.asarray(ret, float)
    with_cash = total + np.clip(1 - np.asarray(exposure, float), 0, None) * np.asarray(rf, float)
    excess = with_cash - np.asarray(rf, float)
    out = {
        "n": int(len(total)),
        "sharpe_excess": sharpe(excess),
        "sharpe_total_no_cash": sharpe(total),
        "cagr_no_cash": cagr(total),
        "cagr_with_cash": cagr(with_cash),
        "max_dd_with_cash": max_dd(with_cash),
        "avg_exposure": float(np.mean(exposure)),
        **nw_alpha(excess, np.asarray(spy, float) - np.asarray(rf, float)),
    }
    if ci:
        out["sharpe_excess_ci95"] = boot_ci(excess)
        out["sharpe_total_ci95"] = boot_ci(total)
    return out


def lag_rows():
    idx = calendar()
    rf = tbill(idx)
    spy = load("SPY")["close"].pct_change().reindex(idx).fillna(0.0)
    res, series, registry = {}, {}, []
    for sid, (tickers, make) in RECORDS3.items():
        res[sid] = {}
        for lag in (0, 1):
            p = path(make(lag), tickers).loc["2008-01-01":]
            if lag == 1:
                series[sid] = p
            for mult in (1, 2):
                col = "ret" if mult == 1 else "ret_2x"
                for wname, (a, b) in STAT_WINDOWS.items():
                    q = p.loc[a:b]
                    st = perf(q[col], q["exposure"], rf.loc[q.index], spy.loc[q.index])
                    st["turnover_per_year"] = float(q["turnover"].mean() * ANN)
                    res[sid][f"lag{lag}_{mult}x_{wname}"] = st
                    registry.append({
                        "candidate": sid,
                        "hypothesis_id": f"audit-B-lag{lag}",
                        "params": f"IBS<0.2 next close; lag={lag}; cost={mult}x"
                                  + ("; risk 0.25%/vol60 cap 0.5" if "book" in sid else ""),
                        "dataset": "store daily (NYSE days only)",
                        "period": wname,
                        "purpose": "robustness",
                        "result_sharpe": round(st["sharpe_excess"], 4),
                        "note": "excess Sharpe, idle cash at T-bill; total-return Sharpe without "
                                f"cash {st['sharpe_total_no_cash']:.4f}",
                    })
    return res, series, registry


# ------------------------------------------------------------------ trade decomposition
def trades_of(state: pd.Series):
    s = state.to_numpy()
    i, n = 0, len(s)
    while i < n:
        if s[i] > 0 and (i == 0 or s[i - 1] == 0):
            k = i
            while k < n and s[k] > 0:
                k += 1
            if k < n:  # closed trade: entry at close i, exit at close k
                yield i, k
            i = k
        else:
            i += 1


def decomposition():
    """Lag-0 trade = a (signal close to next open) + b (next open to next close) + c (later), in
    log returns. The lag-1 trade on the same signals = c + d (the day after the lag-0 exit)."""
    idx = calendar()
    out = {}
    for sid, (tickers, make) in RECORDS3.items():
        w0 = make(0)
        rows = []
        for t in tickers:
            d = load(t)
            c, o = d["close"].reindex(idx).to_numpy(), d["open"].reindex(idx).to_numpy()
            for e, x in trades_of((w0[t] > 0).astype(float)):
                if idx[e] < pd.Timestamp("2008-01-01") or x + 1 >= len(idx):
                    continue
                rows.append({
                    "ticker": t, "date": idx[e], "days": x - e, "size": float(w0[t].iloc[e]),
                    "cost": cost_of(t),
                    "a": np.log(o[e + 1] / c[e]), "b": np.log(c[e + 1] / o[e + 1]),
                    "c": np.log(c[x] / c[e + 1]), "d": np.log(c[x + 1] / c[x]),
                    "g0": c[x] / c[e] - 1, "g1": c[x + 1] / c[e + 1] - 1,
                })
        tr = pd.DataFrame(rows)

        def summarise(q):
            bp = 1e4
            return {
                "trades": int(len(q)), "avg_days": float(q["days"].mean()),
                "a_close_to_next_open_bp": float(q["a"].mean() * bp),
                "b_next_open_to_next_close_bp": float(q["b"].mean() * bp),
                "c_later_bp": float(q["c"].mean() * bp),
                "d_day_after_lag0_exit_bp": float(q["d"].mean() * bp),
                "lag0_gross_bp": float(q["g0"].mean() * bp),
                "lag0_net_bp": float((q["g0"] - 2 * q["cost"]).mean() * bp),
                "lag1_gross_bp": float(q["g1"].mean() * bp),
                "lag1_net_bp": float((q["g1"] - 2 * q["cost"]).mean() * bp),
                "share_of_lag0_log_return_in_a": float(
                    q["a"].sum() / q[["a", "b", "c"]].sum().sum()),
                "share_of_lag0_log_return_in_a_plus_b": float(
                    q[["a", "b"]].sum().sum() / q[["a", "b", "c"]].sum().sum()),
                "size_weighted_lag0_gross_bp": float(
                    (q["g0"] * q["size"]).sum() / q["size"].sum() * bp),
                "size_weighted_lag1_gross_bp": float(
                    (q["g1"] * q["size"]).sum() / q["size"].sum() * bp),
            }

        out[sid] = {
            "2008-2026": summarise(tr),
            "2008-2016": summarise(tr[tr["date"] <= "2016-12-31"]),
            "2017-2026": summarise(tr[tr["date"] >= "2017-01-01"]),
        }
        if sid == "meanrev_index_etf":
            out[sid]["per_etf"] = {t: summarise(tr[tr["ticker"] == t]) for t in tickers}
    return out


# ------------------------------------------------------------------ step 4: event study
PERIODS = {"2000-2007": ("2000-01-01", "2007-12-31"), "2008-2016": ("2008-01-01", "2016-12-31"),
           "2017-2026": ("2017-01-01", "2026-12-31"), "all": ("2000-01-01", "2026-12-31")}
OUTCOMES = ["d1", "overnight", "intraday", "d2", "d3"]
INDEX_OF = {"SPY": "_iGSPC", "QQQ": "_iNDX", "IWM": "_iRUT", "DIA": "_iDJI"}


def vix_state() -> pd.Series:
    """VIX(t-1) above its trailing 252-day median (window ending at t-1). NaN while unknown."""
    v = load("_iVIX")["close"].reindex(load("SPY").index).ffill(limit=2)
    med = v.rolling(252, min_periods=252).median()
    hi = (v > med).astype(float).where(med.notna())
    return hi.shift(1)


def events(t: str, ibs: pd.Series | None = None, th=0.15) -> pd.DataFrame:
    d = load(t)
    ib = ibs_of(t) if ibs is None else ibs.reindex(d.index)
    ib = ib.reindex(d.index)
    c, o = d["close"], d["open"]
    f = pd.DataFrame(index=d.index)
    f["etf"] = t
    f["sig"] = (ib < th).astype(float)
    f["d1"] = c.shift(-1) / c - 1
    f["overnight"] = o.shift(-1) / c - 1
    f["intraday"] = c.shift(-1) / o.shift(-1) - 1
    f["d2"] = c.shift(-2) / c.shift(-1) - 1
    f["d3"] = c.shift(-3) / c.shift(-2) - 1
    f["vix_hi"] = vix_state().reindex(d.index)
    return f


def cell(q: pd.DataFrame, outcome: str) -> dict:
    q = q.dropna(subset=[outcome])
    s = q[q["sig"] == 1]
    if len(s) < 10:
        return {"n_signal": int(len(s))}
    mean, t = cluster_ols(s[outcome], None, s.index)
    diff, tdiff = cluster_ols(q[outcome], q["sig"].to_numpy(), q.index)
    return {"n_signal": int(len(s)), "n_signal_dates": int(s.index.nunique()),
            "mean_bp": mean * 1e4, "t_clustered": t,
            "unconditional_bp": float(q[outcome].mean() * 1e4),
            "signal_minus_other_bp": diff * 1e4, "t_diff_clustered": tdiff}


def event_tables(long: pd.DataFrame) -> dict:
    out = {}
    for who in [*INDEX4, "pooled"]:
        q0 = long if who == "pooled" else long[long["etf"] == who]
        out[who] = {}
        for per, (a, b) in PERIODS.items():
            q1 = q0[(q0.index >= a) & (q0.index <= b)]
            for state, q in (("any_vix", q1), ("vix_high", q1[q1["vix_hi"] == 1]),
                             ("vix_low", q1[q1["vix_hi"] == 0])):
                out[who][f"{per}|{state}"] = {o: cell(q, o) for o in OUTCOMES}
    return out


def independent_days(long: pd.DataFrame) -> dict:
    out = {}
    all_days = load("SPY").index
    for per, (a, b) in PERIODS.items():
        q = long[(long.index >= a) & (long.index <= b)].dropna(subset=["d1"])
        s = q[q["sig"] == 1]
        dates = pd.DatetimeIndex(sorted(s.index.unique()))
        pos = all_days.searchsorted(dates)
        episodes = int(1 + (np.diff(pos) > 5).sum()) if len(pos) else 0
        u = s["d1"] - s["d1"].mean()
        clustered = float((u.groupby(s.index).sum() ** 2).sum())
        deff = clustered / float((u ** 2).sum())
        piv = q[q.index.isin(dates)].pivot_table(index=q[q.index.isin(dates)].index,
                                                 columns="etf", values="d1")
        cm = piv.corr().to_numpy()
        out[per] = {"etf_signal_observations": int(len(s)),
                    "distinct_signal_dates": int(len(dates)),
                    "etfs_per_signal_date": float(len(s) / len(dates)),
                    "design_effect": deff, "effective_observations": float(len(s) / deff),
                    "episodes_gap_over_5_days": episodes,
                    "avg_pair_corr_d1_on_signal_dates": float(
                        cm[np.triu_indices_from(cm, 1)].mean())}
    return out


def concentration(by_date: pd.Series) -> dict:
    """by_date: profit per date (sum of simple returns, no compounding)."""
    tot = float(by_date.sum())
    top = by_date.sort_values(ascending=False)
    yr = by_date.groupby(by_date.index.year).sum()
    return {"total_sum_of_returns": tot, "n_dates": int(len(by_date)),
            "best10_share": float(top.head(10).sum() / tot),
            "worst10_share": float(top.tail(10).sum() / tot),
            "total_without_best10": float(tot - top.head(10).sum()),
            "share_2008": float(yr.get(2008, 0.0) / tot),
            "share_2020": float(yr.get(2020, 0.0) / tot),
            "share_2008_and_2020": float((yr.get(2008, 0.0) + yr.get(2020, 0.0)) / tot),
            "best_year": int(yr.idxmax()), "best_year_share": float(yr.max() / tot),
            "negative_years": [int(y) for y in yr[yr < 0].index]}


def cents(price: pd.Series) -> pd.Series:
    """Distance of a price from a whole cent, in cents."""
    return (price * 100 - (price * 100).round()).abs()


def data_checks() -> dict:
    out = {"per_etf": {}, "index_cross_check": {}, "minute_cross_check": {}}
    for t in INDEX4:
        d = load(t)
        ib = (d["close"] - d["low"]) / (d["high"] - d["low"]).where(d["high"] > d["low"])
        raw_f = d["close_raw"] / d["close"]
        row = {}
        for per, (a, b) in PERIODS.items():
            m = (d.index >= a) & (d.index <= b)
            x, i = d[m], ib[m]
            tol = 1e-6 * x["close"]
            sig = i < 0.15
            # would rounding the adjusted prices to cents flip the signal?
            r = x[["high", "low", "close"]].round(2)
            ir = (r["close"] - r["low"]) / (r["high"] - r["low"]).where(r["high"] > r["low"])
            row[per] = {
                "days": int(m.sum()),
                "frac_ibs_exactly_0": float((i == 0).mean()),
                "frac_ibs_exactly_1": float((i == 1).mean()),
                "frac_signal_days_with_ibs_0": float((i[sig] == 0).mean()),
                "days_high_eq_low": int((x["high"] <= x["low"]).sum()),
                "days_close_outside_high_low": int(
                    ((x["close"] > x["high"] + tol) | (x["close"] < x["low"] - tol)).sum()),
                "days_open_outside_high_low": int(
                    ((x["open"] > x["high"] + tol) | (x["open"] < x["low"] - tol)).sum()),
                "frac_open_equals_previous_close": float(
                    (((x["open"] / d["close"].shift(1)[m]) - 1).abs() < 1e-6).mean()),
                "frac_raw_high_on_a_cent": float((cents(x["high"] * raw_f[m]) < 0.05).mean()),
                "median_range_over_close": float(((x["high"] - x["low"]) / x["close"]).median()),
                "signal_flips_if_adjusted_prices_rounded_to_cents": float(
                    (sig != (ir < 0.15)).mean()),
            }
        out["per_etf"][t] = row
        ix = load(INDEX_OF[t]).reindex(d.index)
        iib = (ix["close"] - ix["low"]) / (ix["high"] - ix["low"]).where(ix["high"] > ix["low"])
        agree = {}
        for per, (a, b) in PERIODS.items():
            m = (d.index >= a) & (d.index <= b) & ib.notna() & iib.notna()
            agree[per] = {"ibs_corr": float(np.corrcoef(ib[m], iib[m])[0, 1]),
                          "signal_agreement": float(((ib[m] < 0.15) == (iib[m] < 0.15)).mean()),
                          "index_days_high_eq_low": int(
                              (ix["high"] <= ix["low"])[(d.index >= a) & (d.index <= b)].sum())}
        out["index_cross_check"][t] = agree
    for t in ("SPY", "QQQ"):
        full = intraday_ibs(t, cutoff="16:00")
        d = load(t)
        ib = ((d["close"] - d["low"]) / (d["high"] - d["low"])).reindex(full.index)
        m = ib.notna() & full.notna()
        out["minute_cross_check"][t] = {
            "from": str(full.index[m][0].date()), "days": int(m.sum()),
            "ibs_corr": float(np.corrcoef(ib[m], full[m])[0, 1]),
            "signal_agreement": float(((ib[m] < 0.15) == (full[m] < 0.15)).mean()),
            "half_days": int(full.attrs.get("half_days", 0)),
        }
    return out


def event_study() -> tuple[dict, list]:
    long = pd.concat([events(t) for t in INDEX4]).sort_index()
    out = {"signal": "IBS(t) < 0.15; returns in bp, gross of cost; t-statistics clustered by date",
           "tables": event_tables(long), "independent_days": independent_days(long)}
    registry = []

    def book(q, col):
        s = q.dropna(subset=[col])
        x = (s["sig"] * s[col] * 0.25).groupby(s.index).sum()
        return x

    for per, (a, b) in PERIODS.items():
        q = long[(long.index >= a) & (long.index <= b)]
        for col in ("d1", "d2"):
            registry.append({
                "candidate": "reversal_event_study", "hypothesis_id": "audit-B-diagnosis",
                "params": f"IBS<0.15, one-day hold of {col}, 4 ETF slots, gross, no cash",
                "dataset": "store daily SPY QQQ IWM DIA", "period": per, "purpose": "robustness",
                "result_sharpe": round(sharpe(book(q, col)), 4),
                "note": "diagnosis, gross of cost"
                        + (" (day 2 = what lag 1 would earn)" if col == "d2" else ""),
            })
    for per, (a, b) in PERIODS.items():
        q = long[(long.index >= a) & (long.index <= b)]
        for state, flag in (("vix_high", 1), ("vix_low", 0)):
            for col in ("d1", "d2"):
                z = q.copy()
                z["sig"] = z["sig"] * (z["vix_hi"] == flag)
                registry.append({
                    "candidate": "reversal_event_study", "hypothesis_id": "audit-B-diagnosis",
                    "params": f"IBS<0.15 and {state}, one-day hold of {col}, gross",
                    "dataset": "store daily SPY QQQ IWM DIA", "period": per,
                    "purpose": "robustness", "result_sharpe": round(sharpe(book(z, col)), 4),
                    "note": "diagnosis split, gross of cost",
                })
    for t in INDEX4:
        registry.append({
            "candidate": "reversal_event_study", "hypothesis_id": "audit-B-diagnosis",
            "params": f"IBS<0.15, one-day hold, {t} alone, gross", "dataset": "store daily",
            "period": "2000-2026", "purpose": "robustness",
            "result_sharpe": round(sharpe(long[long["etf"] == t].dropna(subset=["d1"]).pipe(
                lambda z: z["sig"] * z["d1"])), 4),
            "note": "diagnosis, gross of cost",
        })
    conc = {}
    for nm, lo in (("2000-2026", "2000-01-01"), ("2008-2026", "2008-01-01")):
        q = long[long.index >= lo]
        conc[f"event_d1_{nm}"] = concentration(book(q, "d1"))
        conc[f"event_d2_{nm}"] = concentration(book(q, "d2"))
    for lag in (0, 1):
        p = path(a1_weights(INDEX4, lag=lag), INDEX4).loc["2008-01-01":]
        conc[f"A1_net_1x_lag{lag}_2008-2026"] = concentration(p["ret"])
    p = path(variant_weights(0.15, "ibs_gt_0.5", "none", lag=1), INDEX4).loc["2011-01-01":]
    conc["opt_frozen_net_1x_lag1_2011-2026"] = concentration(p["ret"])
    out["profit_concentration"] = conc

    # robustness of the early data: drop suspicious days / take the signal from the index bar
    checks = {}
    clean = long.copy()
    bad = pd.concat([ibs_of(t).isin([0.0, 1.0]).rename(t) for t in INDEX4], axis=1)
    for t in INDEX4:
        days = bad.index[bad[t]]
        clean = clean[~((clean["etf"] == t) & clean.index.isin(days))]
    idx_sig = []
    for t in INDEX4:
        ix = load(INDEX_OF[t])
        iib = (ix["close"] - ix["low"]) / (ix["high"] - ix["low"]).where(ix["high"] > ix["low"])
        idx_sig.append(events(t, ibs=iib))
    idx_sig = pd.concat(idx_sig).sort_index()
    variants = (("without_days_with_ibs_0_or_1", clean), ("signal_from_the_index_bar", idx_sig))
    for name, q0 in variants:
        checks[name] = {}
        for who in [*INDEX4, "pooled"]:
            q1 = q0 if who == "pooled" else q0[q0["etf"] == who]
            checks[name][who] = {}
            for per, (a, b) in PERIODS.items():
                q = q1[(q1.index >= a) & (q1.index <= b)]
                checks[name][who][per] = cell(q, "d1")
                if who == "pooled":
                    registry.append({
                        "candidate": "reversal_event_study", "hypothesis_id": "audit-B-datacheck",
                        "params": f"IBS<0.15 one-day hold, {name}",
                        "dataset": "store daily SPY QQQ IWM DIA (and index bars)", "period": per,
                        "purpose": "robustness",
                        "result_sharpe": round(sharpe(book(q, "d1")), 4),
                        "note": "data check, gross of cost",
                    })
    out["early_data_checks"] = checks
    out["data_checks"] = data_checks()
    return out, registry


# ------------------------------------------------------------------ step 5: what records measure
def record_bases() -> dict:
    """Headline Sharpe on total returns (as published) against excess returns, and the effect of
    the phantom holiday rows."""
    idx = load("SPY").index
    rf = tbill(idx)
    out = {}
    specs = [
        ("meanrev_index_etf", "local-2026-12", ("2008-01-01", "2026-12-31")),
        ("meanrev_etf_fresh", "local-2026-12-14", ("2008-01-01", "2026-12-31")),
        ("meanrev_etf_book", "local-2026-12-14", ("2008-01-01", "2026-12-31")),
        ("meanrev_etf_opt", "local-2026-12-14", ("2011-01-01", "2021-12-31")),
        ("meanrev_etf_opt", "local-2026-12-21-lag1", ("2011-01-01", "2021-12-31")),
        ("vix_term_regime", "local-2026-12-21", ("2010-01-01", "2021-12-31")),
    ]
    spy_all = load("SPY")["close"].pct_change()
    cash = cash_returns().reindex(idx)
    for sid, rid, (a, b) in specs:
        rec = record(rid, sid)
        hol = rec.index.difference(idx)
        q = rec.loc[a:b]
        q = q[q.index.isin(idx)]
        r = q["ret"]
        if sid == "vix_term_regime":
            ex = r - cash.reindex(q.index)
            total = r
        else:
            total = r
            ex = r - q["exposure"] * rf.reindex(q.index)  # idle cash at T-bill, minus T-bill
        out[f"{rid}/{sid}"] = {
            "window": [a, b],
            "sharpe_total_as_published": sharpe(total),
            "sharpe_excess": sharpe(ex),
            "spy_sharpe_total": sharpe(spy_all.reindex(q.index)),
            "spy_sharpe_excess": sharpe(spy_all.reindex(q.index) - rf.reindex(q.index)),
            "alpha_vs_spy": nw_alpha(ex, spy_all.reindex(q.index) - rf.reindex(q.index)),
            "holiday_rows_in_record": [str(x.date()) for x in hol],
            "sum_of_ret_on_holiday_rows": float(rec.loc[hol, "ret"].sum()) if len(hol) else 0.0,
        }
    s1 = record("local-2026-12-21", "vix_term_regime")
    for nm, m in (("dev_2010_2021", s1["holdout"] == 0), ("holdout_2022_2026", s1["holdout"] == 1)):
        q = s1[m]
        out[f"vix_alpha_{nm}"] = {
            "vs_spy": nw_alpha(q["ret"] - cash.reindex(q.index),
                               spy_all.reindex(q.index) - cash.reindex(q.index)),
            "sharpe_excess": sharpe(q["ret"] - cash.reindex(q.index)),
            "spy_sharpe_excess": sharpe(spy_all.reindex(q.index) - cash.reindex(q.index)),
        }
    # agreement of the 15:40 positions with the same-close positions (published: 86%)
    idx2 = load("SPY").index
    ib = {t: intraday_ibs(t, half_day_cutoff="12:40").reindex(idx2) for t in ("SPY", "QQQ")}
    w15 = variant_weights(0.15, "ibs_gt_0.5", "none", tickers=["SPY", "QQQ"], ibs_override=ib,
                          start="2016-01-04").loc["2016-01-04":]
    w0 = variant_weights(0.15, "ibs_gt_0.5", "none", tickers=["SPY", "QQQ"]).loc["2016-01-04":]
    out["position_agreement_1540_vs_same_close"] = float(((w15 > 0) == (w0 > 0)).to_numpy().mean())
    # VIX S1: is the deflated Sharpe informative? same formula on SPY and the matched blend
    rec = record("local-2026-12-21", "vix_term_regime").loc[:"2021-12-31"]
    spy_r = spy_all.reindex(rec.index)
    w = float(rec["exposure"].mean())
    blend = w * spy_r + (1 - w) * cash.reindex(rec.index)
    sens = json.loads((SNAP / "local-2026-12-21/vix_term_regime/sensitivity.json").read_text())
    trials = [row["is"] for row in sens["rows"]]
    out["vix_dsr_context"] = {
        "avg_exposure": w,
        "deflated_sharpe_strategy": deflated_sharpe(rec["ret"], trials, 106),
        "deflated_sharpe_spy_buy_and_hold": deflated_sharpe(spy_r, trials, 106),
        "deflated_sharpe_matched_blend": deflated_sharpe(blend, trials, 106),
        "deflated_sharpe_of_strategy_minus_blend": deflated_sharpe(rec["ret"] - blend, trials, 106),
        "sharpe_strategy_minus_blend": sharpe(rec["ret"] - blend),
        "in_market_days_with_ret_equal_to_spy": float(
            ((rec["ret"] - spy_r).abs() < 1e-7).mean()),
    }
    return out


def deflated_sharpe(r, trial_sharpes_annual, n_trials):
    """Bailey & Lopez de Prado (2014), written from the paper."""
    from scipy.stats import kurtosis, norm, skew

    r = np.asarray(r, float)
    sr = r.mean() / r.std(ddof=1)
    var = np.var(np.asarray(trial_sharpes_annual, float) / np.sqrt(ANN))
    g = 0.5772156649015329
    sr0 = np.sqrt(var) * ((1 - g) * norm.ppf(1 - 1 / n_trials)
                          + g * norm.ppf(1 - 1 / (n_trials * np.e)))
    den = np.sqrt(1 - skew(r) * sr + (kurtosis(r, fisher=False) - 1) / 4 * sr**2)
    return float(norm.cdf((sr - sr0) * np.sqrt(len(r) - 1) / den))


def first_pass_registry(fp) -> list:
    """Configurations the first pass computed that are not exact reproductions."""
    rows = []
    for key, label in (("meanrev_1540", "15:40 rule, early-close days use the whole day (literal)"),
                       ("meanrev_etf_opt_walkforward_lag0", "walk-forward stitched as returns")):
        for w, s in fp[key]["windows"].items():
            rows.append({"candidate": "meanrev_etf_opt", "hypothesis_id": "audit-B-firstpass",
                         "params": label, "dataset": "store daily / 1-minute", "period": w,
                         "purpose": "robustness", "result_sharpe": round(s["sharpe_mine"], 4),
                         "note": "first-pass variant; total-return Sharpe without cash"})
    return rows


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else "all"
    OUT.mkdir(parents=True, exist_ok=True)
    res = {"task": "B: independent re-implementation, reversal family and vix_term_regime",
           "store_end": str(END.date()),
           "conventions": "Sharpe = mean/std(ddof=1)*sqrt(252); CAGR = prod(1+r)^(252/n)-1; "
                          "bootstrap = stationary, mean block 21 days, 2000 draws, seed 12345; "
                          "Newey-West Bartlett, lags floor(4(n/100)^(2/9)); excess = idle cash "
                          "at DTB3 (previous close) minus DTB3",
           "first_pass": first_pass()}
    if mode == "all":
        res["second_pass"] = second_pass()
        res["lag_rows"], series, reg = lag_rows()
        res["trade_decomposition"] = decomposition()
        res["event_study"], reg2 = event_study()
        res["record_bases"] = record_bases()
        res["registry_rows"] = reg + reg2 + first_pass_registry(res["first_pass"])
        cols = {}
        for sid, p in series.items():
            cols[sid] = p["ret"]
            cols[f"{sid}_exposure"] = p["exposure"]
            cols[f"{sid}_2x"] = p["ret_2x"]
        pd.DataFrame(cols).to_csv(OUT / "lag1_reversal_returns.csv", index_label="date",
                                  float_format="%.8g")
    (OUT / "rederive_reversal.json").write_text(json.dumps(res, indent=1, default=float))
    for stage in ("first_pass", "second_pass"):
        for k, v in res.get(stage, {}).items():
            if not isinstance(v, dict) or "corr" not in v:
                continue
            line = {x: v[x] for x in ("corr", "max_abs_diff", "days_off_gt_1bp",
                                      "exposure_days_off", "ret_2x_max_abs_diff",
                                      "folds_same_choice") if x in v}
            print(stage, k, json.dumps(line, default=float))
            for w, s in v["windows"].items():
                print(f"    {w:10s} n={s['n']:5d} sharpe {s['sharpe_mine']:.4f} vs "
                      f"{s['sharpe_record']:.4f}  cagr {s['cagr_mine']:.4%} vs "
                      f"{s['cagr_record']:.4%}")


if __name__ == "__main__":
    main()
