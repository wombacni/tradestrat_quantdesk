"""Market overview statistics for the dashboard's home page.

Everything here is descriptive (what is the market doing, how unusual is it),
not a trading signal. Methods and their caveats are documented in docs/MARKET.md.

Volatility
    - EWMA volatility (RiskMetrics, lambda 0.94): adapts within days to a new regime.
    - sigma-move: today's log return divided by yesterday's EWMA daily sigma.
      |move| > 2 is a "2-sigma day". Under a normal distribution ~4.6% of days
      would be; real markets have fat tails, so we also report the empirical rate.
    - Realized volatility (20d) against its own trailing 1-year distribution:
      z-score, percentile, mean +/- 2 standard deviations ("normal range").
    - Volatility cone: realized vol at several horizons vs its historical
      min / quartiles / max (Burghardt & Lane).
    - Bollinger bands (20d, 1 and 2 sigma) on price, and a forward expected-move
      cone price * exp(+/- k * sigma * sqrt(h)) from the current EWMA sigma.

Rotation
    - Relative-rotation map (RRG-style): relative strength vs SPY, its trend
      (RS-Ratio) and the trend's momentum (RS-Momentum), both normalised to 100.
    - Dollar-volume share of each sector vs its 20-day average share (where the
      traded money concentrates today), relative volume, time-of-day adjusted
      intraday relative volume, and an up/down volume balance.
    - Risk-appetite spreads (cyclicals - defensives, growth - value, ...) with
      z-scores of their 5-day move against the past year.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

TD = 252


# ---------------------------------------------------------------- volatility
def ewma_sigma(log_ret: pd.Series, lam: float = 0.94, seed_window: int = 20) -> pd.Series:
    """Daily EWMA volatility; value at t uses returns up to and including t."""
    r = log_ret.dropna()
    if len(r) < seed_window + 1:
        return pd.Series(np.nan, index=log_ret.index)
    var = np.empty(len(r))
    var[:seed_window] = np.nan
    v = float(r.iloc[:seed_window].var())
    for i in range(seed_window, len(r)):
        v = lam * v + (1 - lam) * float(r.iloc[i]) ** 2
        var[i] = v
    return pd.Series(np.sqrt(var), index=r.index).reindex(log_ret.index)


def sigma_moves(log_ret: pd.Series, sigma: pd.Series) -> pd.Series:
    return log_ret / sigma.shift(1)


def realized_vol(log_ret: pd.Series, window: int) -> pd.Series:
    return log_ret.rolling(window).std() * np.sqrt(TD)


def percentile_rank(history: pd.Series, value: float) -> float | None:
    h = history.dropna()
    if h.empty or value is None or not np.isfinite(value):
        return None
    return float((h <= value).mean())


def vol_cone(log_ret: pd.Series, windows: list[int], lookback: int = 5 * TD) -> list[dict]:
    r = log_ret.dropna().iloc[-lookback:]
    out = []
    for w in windows:
        rv = realized_vol(r, w).dropna()
        if rv.empty:
            continue
        out.append({
            "window": w, "current": float(rv.iloc[-1]), "min": float(rv.min()),
            "p25": float(rv.quantile(0.25)), "median": float(rv.median()),
            "p75": float(rv.quantile(0.75)), "max": float(rv.max()),
            "percentile": percentile_rank(rv, rv.iloc[-1]),
        })
    return out


def asset_stats(close: pd.Series, volume: pd.Series | None, cfg: dict) -> tuple[dict, dict]:
    """Return (summary row, chart series) for one asset."""
    c = close.dropna()
    lr = np.log(c).diff()
    lam = cfg["ewma_lambda"]
    sig = ewma_sigma(lr, lam)
    moves = sigma_moves(lr, sig)
    rv = realized_vol(lr, cfg["realized_window"])
    base = cfg["baseline_window"]
    rv_mean = rv.rolling(base).mean()
    rv_std = rv.rolling(base).std()
    last = c.iloc[-1]

    def ret(n):
        return float(c.iloc[-1] / c.iloc[-1 - n] - 1) if len(c) > n else None

    ytd_base = c[c.index.year < c.index[-1].year]
    ytd = float(last / ytd_base.iloc[-1] - 1) if len(ytd_base) else None
    last_moves = moves.iloc[-base:].dropna()
    row = {
        "last": float(last),
        "date": c.index[-1].strftime("%Y-%m-%d"),
        "ret_1d": ret(1), "ret_5d": ret(5), "ret_20d": ret(20), "ret_ytd": ytd,
        "sigma_move": _f(moves.iloc[-1]),
        # EWMA daily sigma and what it means over a week / month (square-root-of-time)
        "sigma_day": _f(sig.iloc[-1]),
        "sigma_week": _f(sig.iloc[-1] * np.sqrt(5)),
        "sigma_month": _f(sig.iloc[-1] * np.sqrt(21)),
        "range_month_1s": [_f(last * np.exp(-sig.iloc[-1] * np.sqrt(21))),
                           _f(last * np.exp(sig.iloc[-1] * np.sqrt(21)))],
        "range_month_2s": [_f(last * np.exp(-2 * sig.iloc[-1] * np.sqrt(21))),
                           _f(last * np.exp(2 * sig.iloc[-1] * np.sqrt(21)))],
        "ewma_vol": _f(sig.iloc[-1] * np.sqrt(TD)),
        "rv": _f(rv.iloc[-1]),
        "rv_mean": _f(rv_mean.iloc[-1]),
        "rv_low": _f(rv_mean.iloc[-1] - 2 * rv_std.iloc[-1]),
        "rv_high": _f(rv_mean.iloc[-1] + 2 * rv_std.iloc[-1]),
        "rv_z": _f((rv.iloc[-1] - rv_mean.iloc[-1]) / rv_std.iloc[-1]),
        "rv_pct_1y": percentile_rank(rv.iloc[-base:], rv.iloc[-1]),
        "rv_pct_5y": percentile_rank(rv.iloc[-5 * base:], rv.iloc[-1]),
        "two_sigma_rate_1y": float((last_moves.abs() > 2).mean()) if len(last_moves) else None,
        "two_sigma_days_1y": int((last_moves.abs() > 2).sum()),
        "two_sigma_days_expected": round(0.0455 * len(last_moves), 1),
        "spark": [round(float(v), 4) for v in c.iloc[-60:].values],
        "above_sma50": bool(last > c.iloc[-50:].mean()) if len(c) >= 50 else None,
        "above_sma200": bool(last > c.iloc[-200:].mean()) if len(c) >= 200 else None,
    }
    # where today's price sits inside the 20d Bollinger band, in sigmas
    bw = cfg["band_window"]
    mid = c.rolling(bw).mean()
    sd = c.rolling(bw).std()
    row["band_z"] = _f((last - mid.iloc[-1]) / sd.iloc[-1])
    if volume is not None and volume.notna().sum() > 25:
        v = volume.reindex(c.index)
        avg = v.shift(1).rolling(20).mean()
        row["rvol"] = _f(v.iloc[-1] / avg.iloc[-1])
        row["dollar_volume"] = _f(v.iloc[-1] * last)

    # chart series, last two years + forward cone
    n = 2 * TD
    idx = c.index[-n:]
    series = {
        "close": c, "mid": mid,
        **{f"up{k}": mid + k * sd for k in cfg["band_sigmas"]},
        **{f"lo{k}": mid - k * sd for k in cfg["band_sigmas"]},
        "move": moves, "rv": rv, "rv_mean": rv_mean,
        "rv_high": rv_mean + 2 * rv_std, "rv_low": (rv_mean - 2 * rv_std).clip(lower=0),
    }
    s_daily = float(sig.iloc[-1])
    h = np.arange(1, cfg["cone_horizon"] + 1)
    future = pd.bdate_range(c.index[-1] + pd.offsets.BDay(1), periods=len(h))
    cone = {
        "dates": [d.strftime("%Y-%m-%d") for d in future],
        **{f"up{k}": (last * np.exp(k * s_daily * np.sqrt(h))).tolist()
           for k in cfg["band_sigmas"]},
        **{f"lo{k}": (last * np.exp(-k * s_daily * np.sqrt(h))).tolist()
           for k in cfg["band_sigmas"]},
    }
    chart = {
        "index": idx, "series": series, "cone": cone,
        "vol_cone": vol_cone(lr, cfg["cone_windows"]),
    }
    return row, chart


def _f(x) -> float | None:
    try:
        x = float(x)
    except (TypeError, ValueError):
        return None
    return x if np.isfinite(x) else None


# ------------------------------------------------------------------ rotation
def rotation_map(close: pd.DataFrame, sectors: list[str], bench: str, cfg: dict) -> list[dict]:
    """RRG-style coordinates. Public approximation of the JdK RS-Ratio / RS-Momentum idea:

    rs        = price / benchmark
    RS-Ratio  = 100 + z( rs / EMA(rs, n) - 1 )          trend of relative strength
    RS-Mom    = 100 + z( RS-Ratio_t - RS-Ratio_{t-lag} ) momentum of that trend
    z-scores use a trailing window per sector, so 100 is each sector's own normal.
    """
    out = []
    zw, lag = cfg["zscore_window"], cfg["momentum_lag"]
    for s in sectors:
        if s not in close or bench not in close:
            continue
        rs = (close[s] / close[bench]).dropna()
        raw = rs / rs.ewm(span=cfg["rs_smoothing"], adjust=False).mean() - 1
        ratio = 100 + (raw - raw.rolling(zw).mean()) / raw.rolling(zw).std()
        roc = ratio - ratio.shift(lag)
        mom = 100 + (roc - roc.rolling(zw).mean()) / roc.rolling(zw).std()
        pts = pd.DataFrame({"x": ratio, "y": mom}).dropna()
        if pts.empty:
            continue
        tail = pts.iloc[::-5].iloc[: cfg["tail_points"]].iloc[::-1]
        x, y = float(pts["x"].iloc[-1]), float(pts["y"].iloc[-1])
        out.append({
            "ticker": s, "x": x, "y": y, "quadrant": quadrant(x, y),
            "tail": [[round(float(a), 3), round(float(b), 3)] for a, b in tail.values],
        })
    return out


def quadrant(x: float, y: float) -> str:
    if x >= 100:
        return "Leading" if y >= 100 else "Weakening"
    return "Improving" if y >= 100 else "Lagging"


def flow_shares(close: pd.DataFrame, volume: pd.DataFrame, sectors: list[str]) -> pd.DataFrame:
    """Each sector's share of total sector dollar volume: today vs 20-day average."""
    cols = [s for s in sectors if s in close and s in volume]
    dv = (close[cols] * volume[cols]).dropna(how="all")
    share = dv.div(dv.sum(axis=1), axis=0)
    today = share.iloc[-1]
    avg = share.iloc[-21:-1].mean()
    return pd.DataFrame({"share": today, "share_avg": avg, "shift": today - avg})


def spread_table(close: pd.DataFrame, spreads: list, groups: dict) -> list[dict]:
    rets = np.log(close).diff()
    out = []
    for name, long_, short_ in spreads:
        lg = groups.get(long_, long_) if isinstance(long_, str) else long_
        sh = groups.get(short_, short_) if isinstance(short_, str) else short_
        lg = [t for t in lg if t in rets]
        sh = [t for t in sh if t in rets]
        if not lg or not sh:
            continue
        s = rets[lg].mean(axis=1) - rets[sh].mean(axis=1)
        s = s.dropna()
        r5 = s.rolling(5).sum()
        hist = r5.iloc[-TD:]
        z5 = (r5.iloc[-1] - hist.mean()) / hist.std() if hist.std() > 0 else np.nan
        out.append({
            "name": name, "long": lg, "short": sh,
            "d1": _f(np.expm1(s.iloc[-1])), "d5": _f(np.expm1(s.iloc[-5:].sum())),
            "d20": _f(np.expm1(s.iloc[-20:].sum())), "z5": _f(z5),
            "series": np.exp(s.iloc[-TD:].cumsum()),
        })
    return out


def regime(close: pd.DataFrame, rows: dict, sectors: list[str], bench: str) -> dict:
    out = {}
    if "^VIX" in close:
        vix = close["^VIX"].dropna()
        out["vix"] = _f(vix.iloc[-1])
        out["vix_pct_1y"] = percentile_rank(vix.iloc[-TD:], vix.iloc[-1])
        out["vix_change_1d"] = _f(vix.iloc[-1] - vix.iloc[-2])
        if "^VIX3M" in close:
            v3 = close["^VIX3M"].dropna()
            out["vix_term"] = _f(vix.iloc[-1] / v3.iloc[-1])
    if bench in rows:
        out["bench_rv"] = rows[bench].get("rv")
        out["bench_rv_pct_1y"] = rows[bench].get("rv_pct_1y")
        out["bench_sigma_move"] = rows[bench].get("sigma_move")
    sec = [s for s in sectors if s in close]
    lr = np.log(close[sec]).diff().dropna(how="all")
    if len(sec) > 2 and len(lr) > 60 + TD:
        def avg_corr(window):
            c = window.corr().values
            return c[np.triu_indices_from(c, 1)].mean()
        hist = [avg_corr(lr.iloc[i - 60:i]) for i in range(len(lr) - TD, len(lr) + 1, 5)]
        cur = avg_corr(lr.iloc[-60:])
        out["avg_corr"] = _f(cur)
        out["avg_corr_pct_1y"] = percentile_rank(pd.Series(hist), cur)
        r20 = close[sec].iloc[-1] / close[sec].iloc[-21] - 1
        out["dispersion_20d"] = _f(r20.std())
    above50 = [r.get("above_sma50") for r in rows.values() if r.get("above_sma50") is not None]
    above200 = [r.get("above_sma200") for r in rows.values() if r.get("above_sma200") is not None]
    out["breadth_50"] = float(np.mean(above50)) if above50 else None
    out["breadth_200"] = float(np.mean(above200)) if above200 else None
    return out


# ------------------------------------------------------------------ intraday
def intraday_stats(intra: dict[str, pd.DataFrame], sectors: list[str], bench: str) -> dict | None:
    close, volume = intra["close"], intra["volume"]
    if close.empty:
        return None
    days = sorted({d.date() for d in close.index})
    if len(days) < 2:
        return None
    today, prev = days[-1], days[-2]
    day_mask = close.index.date == today
    c_today = close[day_mask].ffill()
    prev_close = close[close.index.date == prev].ffill().iloc[-1]
    cum = c_today / prev_close - 1
    names = [s for s in sectors if s in cum]
    if bench not in cum:
        return None
    rel = cum[names].sub(cum[bench], axis=0)

    # time-of-day adjusted relative volume: today's cumulative volume up to the
    # latest bar vs the average cumulative volume up to the same time on prior days
    v = volume.fillna(0)
    n_bars = int(day_mask.sum())
    tod_rvol = {}
    for t in [*names, bench]:
        cur = v.loc[day_mask, t].sum()
        past = []
        for d in days[-21:-1]:
            dm = v.index.date == d
            past.append(v.loc[dm, t].iloc[:n_bars].sum())
        base = np.mean(past) if past else np.nan
        tod_rvol[t] = _f(cur / base) if base and base > 0 else None

    # up/down volume balance: dollar volume on up-bars minus down-bars, over total
    px = close[names + [bench]].ffill()
    dv = px * v[names + [bench]]
    sign = np.sign(px.diff())
    bal = ((sign * dv)[day_mask].sum() / dv[day_mask].sum()).to_dict()

    last_rel = rel.iloc[-1].sort_values()
    return {
        "session": str(today),
        "last_bar": close.index[day_mask][-1].strftime("%H:%M"),
        "bars": n_bars,
        "times": [t.strftime("%H:%M") for t in c_today.index],
        "bench_return": _f(cum[bench].iloc[-1]),
        "rel": {t: [None if pd.isna(x) else round(float(x), 5) for x in rel[t].values]
                for t in names},
        "leaders": list(last_rel.index[::-1][:3]),
        "laggards": list(last_rel.index[:3]),
        "rel_last": {t: _f(x) for t, x in last_rel.items()},
        "tod_rvol": tod_rvol,
        "balance": {t: _f(x) for t, x in bal.items()},
    }


# ------------------------------------------------------------------ narrative
def narrative(sectors_tbl: list[dict], spreads: list[dict], reg: dict, intraday: dict | None,
              names: dict) -> list[dict]:
    """Short, rule-based observations: ``{"kind", "title", "detail"}``.

    Only statistics that cross a threshold produce a note, so a quiet day shows few.
    """
    nm = lambda t: names.get(t, t)  # noqa: E731
    out = []
    ranked = sorted([s for s in sectors_tbl if s.get("rel_1d") is not None],
                    key=lambda s: s["score"], reverse=True)
    if len(ranked) >= 4:
        inflow = [s for s in ranked[:2] if s["score"] > 0]
        outflow = [s for s in ranked[-2:][::-1] if s["score"] < 0]
        if inflow and outflow:
            out.append({
                "kind": "rotation",
                "title": "Rotation into " + " & ".join(nm(s["ticker"]) for s in inflow),
                "detail": ", ".join(f"{nm(s['ticker'])} {s['rel_1d'] * 100:+.1f}%" for s in inflow)
                + " vs S&P 500. Lagging: "
                + ", ".join(f"{nm(s['ticker'])} {s['rel_1d'] * 100:+.1f}%" for s in outflow),
            })
    for sp in spreads:
        if sp.get("z5") is not None and abs(sp["z5"]) >= 1.5:
            legs = sp["name"].split(" vs ")
            winner = legs[0] if sp["z5"] > 0 else (legs[1] if len(legs) > 1 else legs[0])
            out.append({"kind": "spread", "title": f"{sp['name']}: unusual 5-day move",
                        "detail": f"{sp['d5'] * 100:+.1f}% in favour of {winner.lower()}, "
                                  f"{abs(sp['z5']):.1f}σ vs the past year"})
    if reg.get("vix_term") is not None and reg["vix_term"] > 1:
        out.append({"kind": "vol", "title": "VIX curve inverted",
                    "detail": f"Near-term fear above 3-month (ratio {reg['vix_term']:.2f}): "
                              "typical of stress"})
    pct = reg.get("avg_corr_pct_1y")
    if pct is not None and pct > 0.8:
        out.append({"kind": "corr", "title": "Sectors moving together",
                    "detail": "Correlation near a 1-year high: macro news drives the tape"})
    elif pct is not None and pct < 0.2:
        out.append({"kind": "corr", "title": "Sectors moving independently",
                    "detail": "Correlation near a 1-year low: a rotation / stock-picker's market"})
    if intraday:
        hot = [t for t, v in intraday["tod_rvol"].items() if v and v >= 1.5]
        if hot:
            top = hot[0]
            out.append({"kind": "volume",
                        "title": "Heavy trading in " + ", ".join(nm(t) for t in hot[:3]),
                        "detail": f"{nm(top)}: {intraday['tod_rvol'][top]:.1f}× its usual volume "
                                  "for this time of day"})
    return out


# ------------------------------------------------------------------ build
def build_market(cfg: dict, daily: dict[str, pd.DataFrame],
                 intra: dict[str, pd.DataFrame] | None) -> tuple[dict, dict[str, dict]]:
    """Return (market payload, {ticker: per-asset chart payload})."""
    close, volume = daily["close"].sort_index(), daily["volume"].sort_index()
    bench = cfg["benchmark"]
    vcfg = cfg["volatility"]
    names, group_of = {}, {}
    for g, members in cfg["groups"].items():
        for t, n in members.items():
            names[t], group_of[t] = n, g

    rows, charts = {}, {}
    for t in names:
        if t not in close or close[t].dropna().shape[0] < vcfg["baseline_window"] + 30:
            continue
        vol = volume[t] if t in volume and volume[t].notna().any() else None
        row, chart = asset_stats(close[t], vol, vcfg)
        rows[t] = {"ticker": t, "name": names[t], "group": group_of[t], **row}
        charts[t] = chart

    intraday = None
    if intra is not None:
        try:
            intraday = intraday_stats(intra, cfg["sectors"], bench)
        except Exception:  # intraday is best-effort
            intraday = None

    flows = flow_shares(close, volume, cfg["sectors"])
    rmap = {r["ticker"]: r for r in rotation_map(close, cfg["sectors"], bench, cfg["rotation"])}
    b = rows.get(bench, {})
    sectors_tbl = []
    for s in cfg["sectors"]:
        if s not in rows:
            continue
        r = rows[s]

        def rel(k, r=r):
            return r[k] - b[k] if r.get(k) is not None and b.get(k) is not None else None
        sectors_tbl.append({
            "ticker": s, "name": names[s],
            "rel_1d": rel("ret_1d"), "rel_5d": rel("ret_5d"), "rel_20d": rel("ret_20d"),
            "share": _f(flows["share"].get(s)), "shift": _f(flows["shift"].get(s)),
            "rvol": r.get("rvol"),
            "tod_rvol": (intraday or {}).get("tod_rvol", {}).get(s),
            "balance": (intraday or {}).get("balance", {}).get(s),
            "quadrant": rmap.get(s, {}).get("quadrant"),
        })
    # composite "inflow" score: cross-sectional z of relative return + z of volume-share shift
    def z(vals):
        a = np.array([np.nan if v is None else v for v in vals], dtype=float)
        sd = np.nanstd(a)
        return np.zeros_like(a) if not sd else np.nan_to_num((a - np.nanmean(a)) / sd)
    sc = z([s["rel_1d"] for s in sectors_tbl]) + z([s["shift"] for s in sectors_tbl])
    for s, v in zip(sectors_tbl, sc, strict=True):
        s["score"] = float(v)

    groups_lists = {"cyclicals": cfg["cyclicals"], "defensives": cfg["defensives"],
                    "sectors": cfg["sectors"]}
    spreads = spread_table(close, cfg["spreads"], groups_lists)
    reg = regime(close, rows, cfg["sectors"], bench)
    payload = {
        "asof": close.index[-1].strftime("%Y-%m-%d"),
        "benchmark": bench,
        "regime": reg,
        "notes": narrative(sectors_tbl, spreads, reg, intraday, names),
        "assets": list(rows.values()),
        "groups": list(cfg["groups"].keys()),
        "short_names": cfg.get("short_names", {}),
        "sectors": sectors_tbl,
        "rotation": list(rmap.values()),
        "spreads": spreads,
        "intraday": intraday,
        "method": {"ewma_lambda": vcfg["ewma_lambda"], "realized_window": vcfg["realized_window"],
                   "baseline_window": vcfg["baseline_window"], "band_window": vcfg["band_window"]},
    }
    return payload, charts
