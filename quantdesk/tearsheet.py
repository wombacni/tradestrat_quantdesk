"""Tearsheets: turn one strategy's ``returns.csv`` (plus benchmark daily returns) into a JSON-safe
dict for the dashboard, and compare strategies with each other.

Pure functions, no I/O, no network. The entry points are :func:`build_tearsheet` (one strategy)
and :func:`cross_strategy` (correlation matrix and risk/return scatter). The schema is documented
in docs/DASHBOARD.md ("lab.json and lab/<id>.json").

Conventions (all numbers):

- Returns, drawdowns, alphas and capture ratios are decimals (0.05 = 5%); never percent.
- Annualisation uses 252 trading days. ``sharpe`` and ``sortino`` use the total return; where
  the record holds the T-bill return (column ``rf``) ``sharpe_excess`` is the Sharpe ratio above
  the T-bill, which is the headline of records with ``sharpe_basis`` = ``excess``.
  CAGR is ``prod(1 + r) ** (252 / n_days) - 1``.
- A "month" is a calendar month of the daily series (partial first and last months are included
  as they are); a "year" is a calendar year.
- Dates are ISO strings (``YYYY-MM-DD``); unavailable values are ``None`` (JSON ``null``).
- Bootstrap intervals use ``validation.sharpe_ci`` (stationary block bootstrap, seed 0).
"""

from __future__ import annotations

import math

import numpy as np
import pandas as pd

from . import validation

TD = 252
SCHEMA_VERSION = 2
MIN_DAYS = 20  # a block with fewer days is reported as unavailable
SPARK_POINTS = 52
STRESS_WINDOWS = (
    ("2000-03", "2002-10", "Dot-com bear market"),
    ("2007-10", "2009-03", "Global financial crisis"),
    ("2011-05", "2011-10", "US debt ceiling and euro crisis"),
    ("2015-08", "2016-02", "China devaluation and oil slump"),
    ("2018-10", "2018-12", "Q4 2018 sell-off"),
    ("2020-02", "2020-03", "Covid crash"),
    ("2022-01", "2022-10", "2022 rate shock"),
)
MONTH_NAMES = ("Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec")
SURVIVORSHIP_NOTE = (
    "Stock-level results before 2010 are survivorship-biased (the data has no "
    "delisted stocks); the block since 2010 is the more reliable one."
)


# ------------------------------------------------------------------------ JSON safety
def json_safe(obj, nd: int = 6):
    """Recursively convert to plain JSON types: numpy -> python, NaN/inf -> None, floats rounded
    to ``nd`` decimals, timestamps -> ISO dates, tuples/arrays -> lists."""
    if obj is None or isinstance(obj, (str, bool)):
        return obj
    if isinstance(obj, (np.bool_,)):
        return bool(obj)
    if isinstance(obj, (int, np.integer)):
        return int(obj)
    if isinstance(obj, (float, np.floating)):
        f = float(obj)
        return round(f, nd) if math.isfinite(f) else None
    if isinstance(obj, (pd.Timestamp, np.datetime64)):
        t = pd.Timestamp(obj)
        return None if pd.isna(t) else t.strftime("%Y-%m-%d")
    if isinstance(obj, dict):
        return {str(k): json_safe(v, nd) for k, v in obj.items()}
    if isinstance(obj, (list, tuple, np.ndarray, pd.Index)):
        return [json_safe(v, nd) for v in obj]
    if isinstance(obj, pd.Series):
        return [json_safe(v, nd) for v in obj.tolist()]
    return str(obj)


def _f(x) -> float | None:
    """A finite float or None."""
    try:
        v = float(x)
    except (TypeError, ValueError):
        return None
    return v if math.isfinite(v) else None


def _iso(ts) -> str | None:
    return None if ts is None or pd.isna(ts) else pd.Timestamp(ts).strftime("%Y-%m-%d")


# ---------------------------------------------------------------------- basic series maths
def growth(r: pd.Series) -> pd.Series:
    """Growth of 1 unit; the first value already includes the first day's return."""
    return (1.0 + r).cumprod()


def cagr(r: pd.Series) -> float | None:
    n = len(r)
    if n == 0:
        return None
    tot = float(np.prod(1.0 + r.to_numpy(dtype=float)))
    return _f(tot ** (TD / n) - 1.0) if tot > 0 else None


def drawdown_series(r: pd.Series) -> pd.Series:
    """Underwater curve: equity / running peak - 1, the peak starting at 1 before the first day."""
    eq = growth(r).to_numpy()
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    return pd.Series(eq / peak - 1.0, index=r.index)


def monthly_returns(r: pd.Series) -> pd.Series:
    """Compounded return of every calendar month, indexed by month end."""
    if r.empty:
        return pd.Series(dtype=float)
    return np.expm1(np.log1p(r).resample("ME").sum())


def yearly_returns(r: pd.Series) -> pd.Series:
    if r.empty:
        return pd.Series(dtype=float)
    return np.expm1(np.log1p(r).groupby(r.index.year).sum())


def align_benchmark(b: pd.Series, index: pd.DatetimeIndex) -> pd.Series:
    """Benchmark daily returns on ``index``. Days the benchmark did not trade (other holidays)
    carry the compounded return since its previous observation, so nothing is dropped; days before
    the benchmark starts are 0."""
    b = b.dropna()
    if b.empty:
        return pd.Series(0.0, index=index)
    eq = (1.0 + b).cumprod()
    allx = eq.index.union(index)
    e = eq.reindex(allx).ffill().reindex(index)
    out = e.pct_change()
    first = index[0]
    prev = eq.loc[: first - pd.Timedelta(days=1)]
    out.iloc[0] = (
        (e.iloc[0] / prev.iloc[-1] - 1.0)
        if len(prev) and pd.notna(e.iloc[0])
        else (float(b.get(first, 0.0)))
    )
    return out.fillna(0.0)


def downsample_positions(index: pd.DatetimeIndex) -> np.ndarray:
    """Positions of the last trading day of every ISO week; always includes the last position."""
    if len(index) == 0:
        return np.array([], dtype=int)
    iso = index.isocalendar()
    wk = (iso["year"].astype(int) * 100 + iso["week"].astype(int)).to_numpy()
    last = np.r_[wk[1:] != wk[:-1], True]
    return np.flatnonzero(last)


# --------------------------------------------------------------------------- headline stats
def perf_stats(
    r: pd.Series,
    exposure: pd.Series | None = None,
    ci: bool = False,
    n_boot: int = 1000,
    rf: pd.Series | None = None,
) -> dict:
    """Headline statistics of one daily return series (keys documented in docs/DASHBOARD.md)."""
    r = r.dropna()
    n = len(r)
    keys = (
        "start",
        "end",
        "n_days",
        "years",
        "total_return",
        "cagr",
        "vol_ann",
        "sharpe",
        "sharpe_lo95",
        "sharpe_hi95",
        "sharpe_excess",
        "sharpe_excess_lo95",
        "sharpe_excess_hi95",
        "sortino",
        "max_drawdown",
        "max_drawdown_start",
        "max_drawdown_trough",
        "calmar",
        "best_day",
        "worst_day",
        "best_month",
        "worst_month",
        "positive_months_share",
        "skew_daily",
        "excess_kurtosis_daily",
        "var95_daily",
        "cvar95_daily",
        "avg_exposure",
        "time_in_market",
        "time_in_market_basis",
    )
    out: dict = dict.fromkeys(keys)
    out["n_days"] = n
    if n < 2:
        return out
    x = r.to_numpy(dtype=float)
    sd = x.std(ddof=1)
    mu = x.mean()
    dd = drawdown_series(r)
    trough = dd.idxmin()
    at_peak = np.flatnonzero(dd.loc[:trough].to_numpy() >= -1e-12)
    peak_pos = int(at_peak[-1]) if len(at_peak) else 0  # no peak day: the initial 1.0, i.e. day 1
    down = np.sqrt(np.mean(np.minimum(x, 0.0) ** 2)) * math.sqrt(TD)
    cg = cagr(r)
    mdd = float(dd.min())
    m = monthly_returns(r)
    var = float(np.quantile(x, 0.05))
    out.update(
        start=_iso(r.index[0]),
        end=_iso(r.index[-1]),
        years=n / TD,
        total_return=float(np.prod(1.0 + x) - 1.0),
        cagr=cg,
        vol_ann=float(sd * math.sqrt(TD)),
        sharpe=validation.annual_sharpe(r),
        sortino=float(mu * TD / down) if down > 0 else None,
        max_drawdown=mdd,
        max_drawdown_start=_iso(r.index[peak_pos]) if mdd < 0 else None,
        max_drawdown_trough=_iso(trough) if mdd < 0 else None,
        calmar=(cg / abs(mdd)) if (cg is not None and mdd < 0) else None,
        best_day=float(x.max()),
        worst_day=float(x.min()),
        best_month=_f(m.max()) if len(m) else None,
        worst_month=_f(m.min()) if len(m) else None,
        positive_months_share=float((m > 0).mean()) if len(m) else None,
        skew_daily=_f(pd.Series(x).skew()) if n > 2 else None,
        excess_kurtosis_daily=_f(pd.Series(x).kurt()) if n > 3 else None,
        var95_daily=var,
        cvar95_daily=float(x[x <= var].mean()),
    )
    if exposure is not None and exposure.reindex(r.index).notna().any():
        e = exposure.reindex(r.index).dropna()
        out["avg_exposure"] = float(e.mean())
        out["time_in_market"] = float((e > 1e-9).mean())
        out["time_in_market_basis"] = "exposure"
    else:
        out["time_in_market"] = float((x != 0).mean())
        out["time_in_market_basis"] = "nonzero_return"
    if ci:
        c = validation.sharpe_ci(r, n_boot=n_boot)
        out["sharpe_lo95"], out["sharpe_hi95"] = c.get("lo"), c.get("hi")
    if rf is not None and rf.reindex(r.index).notna().all():
        x_ = r - rf.reindex(r.index)
        out["sharpe_excess"] = validation.annual_sharpe(x_)
        if ci:
            c = validation.sharpe_ci(x_, n_boot=n_boot)
            out["sharpe_excess_lo95"], out["sharpe_excess_hi95"] = c.get("lo"), c.get("hi")
    return out


def relative_stats(
    r: pd.Series, b: pd.Series, n_boot: int = 1000, rf: pd.Series | None = None
) -> dict | None:
    """Strategy ``r`` against benchmark ``b`` (same index). None when fewer than MIN_DAYS days.
    With the T-bill return ``rf`` the alpha regression uses excess returns (``alpha_basis`` =
    ``excess``); without it interest on idle cash would count as alpha (``total``)."""
    d = pd.concat([r, b], axis=1, keys=["r", "b"]).dropna()
    n = len(d)
    if n < MIN_DAYS:
        return None
    x, y = d["r"].to_numpy(float), d["b"].to_numpy(float)
    xt, yt = x, y
    on_excess = rf is not None and rf.reindex(d.index).notna().all()
    if on_excess:
        f = rf.reindex(d.index).to_numpy(float)
        x, y = x - f, y - f
    vb = y.var(ddof=1)
    beta = float(np.cov(x, y, ddof=1)[0, 1] / vb) if vb > 0 else None
    out: dict = {"n_days": n, "beta": beta, "alpha_basis": "excess" if on_excess else "total"}
    if beta is not None:
        a = x.mean() - beta * y.mean()
        resid = x - a - beta * y
        sxx = float(((y - y.mean()) ** 2).sum())
        s2 = float((resid**2).sum() / (n - 2)) if n > 2 else float("nan")
        se = (
            math.sqrt(s2 * (1.0 / n + y.mean() ** 2 / sxx))
            if sxx > 0 and s2 == s2
            else float("nan")
        )
        out["alpha_ann"] = _f(a * TD)
        out["alpha_t"] = _f(a / se) if se == se and se > 1e-9 else None  # 0: perfect fit
    else:
        out["alpha_ann"] = out["alpha_t"] = None
    x, y = xt, yt
    act = d["r"] - d["b"]
    te = float(act.std(ddof=1) * math.sqrt(TD))
    out["tracking_error_ann"] = te
    out["active_return_ann"] = float(act.mean() * TD)
    out["excess_cagr"] = (
        None if cagr(d["r"]) is None or cagr(d["b"]) is None else cagr(d["r"]) - cagr(d["b"])
    )
    if te > 0:
        c = validation.sharpe_ci(act, n_boot=n_boot)
        out["information_ratio"] = _f(c.get("sharpe"))
        out["information_ratio_lo95"], out["information_ratio_hi95"] = c.get("lo"), c.get("hi")
    else:
        out["information_ratio"] = out["information_ratio_lo95"] = out["information_ratio_hi95"] = (
            None
        )
    up, dn = y > 0, y < 0
    out["up_capture"] = _f(x[up].mean() / y[up].mean()) if up.any() and y[up].mean() != 0 else None
    out["down_capture"] = (
        _f(x[dn].mean() / y[dn].mean()) if dn.any() and y[dn].mean() != 0 else None
    )
    out["correlation"] = _f(np.corrcoef(x, y)[0, 1]) if x.std() > 0 and y.std() > 0 else None
    ms, mb = monthly_returns(d["r"]), monthly_returns(d["b"])
    out["n_months"] = len(ms)
    out["months_beating_share"] = float((ms > mb).mean()) if len(ms) else None
    ys, yb = yearly_returns(d["r"]), yearly_returns(d["b"])
    out["n_years"] = len(ys)
    out["years_beating_share"] = float((ys > yb).mean()) if len(ys) else None
    return out


# ------------------------------------------------------------------------------ the tables
def drawdown_episodes(r: pd.Series, top: int = 5) -> list[dict]:
    """The ``top`` deepest drawdown episodes (peak to recovery to a new high), deepest first."""
    r = r.dropna()
    n = len(r)
    if n == 0:
        return []
    eq = growth(r).to_numpy()
    peak = np.maximum.accumulate(np.r_[1.0, eq])[1:]
    dd = eq / peak - 1.0
    dates = r.index
    eps, i = [], 0
    while i < n:
        if dd[i] < -1e-12:
            s = i
            j = s
            while j < n and dd[j] < -1e-12:
                j += 1
            k = s + int(np.argmin(dd[s:j]))
            start = dates[s - 1] if s > 0 else dates[0]
            end = dates[j] if j < n else None
            stop = end if end is not None else dates[-1]
            eps.append(
                {
                    "start": _iso(start),
                    "trough": _iso(dates[k]),
                    "recovery": _iso(end),
                    "recovered": end is not None,
                    "depth": float(dd[k]),
                    "length_days": int((stop - start).days),
                    "days_to_trough": int((dates[k] - start).days),
                    "days_to_recover": int((end - dates[k]).days) if end is not None else None,
                }
            )
            i = j
        else:
            i += 1
    eps.sort(key=lambda e: e["depth"])
    return eps[:top]


def calendar_year_table(r: pd.Series, b: pd.Series | None, ew: pd.Series | None) -> list[dict]:
    ys = yearly_returns(r)
    yb = yearly_returns(b) if b is not None else None
    ye = yearly_returns(ew) if ew is not None else None
    counts = r.groupby(r.index.year).size()
    first, last = int(r.index[0].year), int(r.index[-1].year)
    rows = []
    for y, v in ys.items():
        bv = _f(yb.get(y)) if yb is not None else None
        ev = _f(ye.get(y)) if ye is not None else None
        rows.append(
            {
                "year": int(y),
                "strategy": _f(v),
                "benchmark": bv,
                "bench_ew": ev,
                "excess_vs_benchmark": None if bv is None else _f(v - bv),
                "n_days": int(counts[y]),
                "partial": bool(y in (first, last) and counts[y] < 240),
            }
        )
    return rows


def monthly_grid(r: pd.Series) -> dict:
    """Year x month grid of compounded monthly returns (None where the month has no data)."""
    m = monthly_returns(r)
    years = sorted({int(d.year) for d in m.index})
    grid = [[None] * 12 for _ in years]
    for d, v in m.items():
        grid[years.index(int(d.year))][int(d.month) - 1] = _f(v)
    yt = yearly_returns(r)
    return {
        "months": list(MONTH_NAMES),
        "years": years,
        "returns": grid,
        "year_total": [_f(yt.get(y)) for y in years],
    }


def monthly_histogram(rs: pd.Series, rb: pd.Series | None) -> dict:
    """Counts of monthly returns in common bins (strategy and benchmark)."""
    ms = monthly_returns(rs)
    mb = monthly_returns(rb) if rb is not None else pd.Series(dtype=float)
    allv = pd.concat([ms, mb])
    if allv.empty:
        return {"bin_width": None, "bins": []}
    span = float(allv.max() - allv.min())
    w = 0.02 if span > 0.2 else 0.01
    lo = math.floor(float(allv.min()) / w) * w
    hi = math.ceil(float(allv.max()) / w) * w
    if hi <= lo:
        hi = lo + w
    edges = np.round(np.arange(lo, hi + w / 2, w), 10)
    cs, _ = np.histogram(ms.to_numpy(), bins=edges)
    cb, _ = (
        np.histogram(mb.to_numpy(), bins=edges) if len(mb) else (np.zeros(len(edges) - 1, int), 0)
    )
    bins = [
        {
            "bin_lo": float(edges[i]),
            "bin_hi": float(edges[i + 1]),
            "strategy_count": int(cs[i]),
            "benchmark_count": int(cb[i]) if len(mb) else None,
        }
        for i in range(len(edges) - 1)
    ]
    return {"bin_width": w, "bins": bins}


def _ann_from_months(m: pd.Series) -> float | None:
    if m.empty:
        return None
    tot = float(np.prod(1.0 + m.to_numpy()))
    return _f(tot ** (12.0 / len(m)) - 1.0) if tot > 0 else None


def _regime_row(label: str, mask: pd.Series, ms: pd.Series, mb: pd.Series) -> dict:
    s, b = ms[mask], mb[mask]
    return {
        "regime": label,
        "n_months": int(mask.sum()),
        "strategy_ann_return": _ann_from_months(s),
        "benchmark_ann_return": _ann_from_months(b),
        "strategy_hit_rate": float((s > 0).mean()) if len(s) else None,
        "benchmark_hit_rate": float((b > 0).mean()) if len(b) else None,
        "strategy_avg_month": _f(s.mean()) if len(s) else None,
        "benchmark_avg_month": _f(b.mean()) if len(b) else None,
    }


def regimes(r: pd.Series, b: pd.Series) -> dict:
    """Performance by market regime. Monthly: benchmark up vs down months, high vs low benchmark
    volatility (realised daily volatility of the month above or below the median month).
    Stress windows: total return and worst drawdown inside each named window."""
    ms, mb = monthly_returns(r), monthly_returns(b)
    mb = mb.reindex(ms.index)
    vol = b.groupby(pd.Grouper(freq="ME")).std().reindex(ms.index) * math.sqrt(TD)
    med = float(vol.median()) if vol.notna().any() else float("nan")
    out = {"direction": [], "volatility": [], "volatility_median_ann": _f(med), "stress": []}
    if len(ms) >= 6:
        out["direction"] = [
            _regime_row("benchmark up months", mb > 0, ms, mb),
            _regime_row("benchmark down months", mb <= 0, ms, mb),
        ]
        if vol.notna().any():
            out["volatility"] = [
                _regime_row("high benchmark volatility", vol > med, ms, mb),
                _regime_row("low benchmark volatility", vol <= med, ms, mb),
            ]
    for s, e, name in STRESS_WINDOWS:
        lo = pd.Timestamp(s + "-01")
        hi = pd.Timestamp(e + "-01") + pd.offsets.MonthEnd(0)
        rw, bw = r.loc[lo:hi], b.loc[lo:hi]
        row = {
            "window": name,
            "start": _iso(lo),
            "end": _iso(hi),
            "covered": False,
            "n_days": len(rw),
            "strategy_return": None,
            "benchmark_return": None,
            "strategy_max_drawdown": None,
            "benchmark_max_drawdown": None,
        }
        # covered: the series starts by the window start (within 10 days) and has most of its days
        expected = len(pd.bdate_range(lo, hi))
        if (
            len(rw)
            and r.index[0] <= lo + pd.Timedelta(days=10)
            and r.index[-1] >= hi - pd.Timedelta(days=10)
            and len(rw) >= 0.8 * expected
        ):
            row.update(
                covered=True,
                strategy_return=_f(np.prod(1 + rw) - 1),
                benchmark_return=_f(np.prod(1 + bw) - 1),
                strategy_max_drawdown=_f(drawdown_series(rw).min()),
                benchmark_max_drawdown=_f(drawdown_series(bw).min()),
            )
        out["stress"].append(row)
    return out


# ---------------------------------------------------------------------------------- curves
def _rolling_return(r: pd.Series, w: int = TD) -> pd.Series:
    return np.expm1(np.log1p(r).rolling(w).sum())


def _rolling_sharpe(r: pd.Series, w: int = TD) -> pd.Series:
    sd = r.rolling(w).std()
    return (r.rolling(w).mean() / sd.where(sd > 0)) * math.sqrt(TD)


WEEKLY = "weekly, last trading day of the week"


def weekly_curves(c: dict) -> dict:
    """Daily curves cut to the weekly points (used where the daily file would be too large)."""
    n = len(c["dates"])
    pos = downsample_positions(pd.DatetimeIndex(c["dates"]))

    def cut(v):
        if isinstance(v, dict):
            return {k: cut(x) for k, x in v.items()}
        return [v[i] for i in pos] if isinstance(v, list) and len(v) == n else v

    return {**cut(c), "sampling": WEEKLY + " (the daily points would make the file too large)"}


def cost_paths(df: pd.DataFrame, blocks: dict) -> dict:
    """Headline figures of the same path before costs, after costs and at double cost, per period.
    ``missing`` names the paths that the record has no daily returns for."""
    have = {k: c for k, c in (("gross", "ret_gross"), ("net", "ret"), ("double", "ret_2x"))
            if c in df.columns and df[c].notna().any()}
    keys = ("total_return", "cagr", "vol_ann", "sharpe_excess", "sharpe", "max_drawdown")
    rf = df["rf"] if "rf" in df.columns else None
    periods = {}
    for name, b in blocks.items():
        if b["available"]:
            part = df.loc[b["start"]:b["end"]]
            periods[name] = {k: {x: v for x, v in perf_stats(part[c], rf=rf).items() if x in keys}
                             for k, c in have.items()}
    return {"periods": periods, "missing": [k for k in ("gross", "net", "double") if k not in have]}


def curves(
    r: pd.Series,
    b: pd.Series | None,
    ew: pd.Series | None,
    r2x: pd.Series | None,
    oos_start,
    holdout_start,
    gross: pd.Series | None = None,
    daily: bool = False,
) -> dict:
    """Curves on one date axis: weekly (the last trading day of each week, last point exact) or,
    with ``daily`` (private build), every day. ``gross``: the returns before costs."""
    pos = np.arange(len(r)) if daily else downsample_positions(r.index)

    def pick(s: pd.Series | None, nd: int = 4):
        if s is None:
            return None
        return [None if not math.isfinite(v) else round(float(v), nd) for v in s.to_numpy()[pos]]

    out = {
        "dates": [_iso(d) for d in r.index[pos]],
        "sampling": "daily" if daily else WEEKLY,
        "oos_start": _iso(oos_start),
        "holdout_start": _iso(holdout_start),
        "growth": {
            "strategy": pick(growth(r)),
            "benchmark": pick(growth(b)) if b is not None else None,
            "bench_ew": pick(growth(ew)) if ew is not None else None,
            "strategy_2x_cost": pick(growth(r2x)) if r2x is not None else None,
            **({"strategy_gross": pick(growth(gross))} if gross is not None else {}),
        },
        "drawdown": {
            "strategy": pick(drawdown_series(r)),
            "benchmark": pick(drawdown_series(b)) if b is not None else None,
        },
        "rolling_return_12m": {
            "strategy": pick(_rolling_return(r)),
            "benchmark": pick(_rolling_return(b)) if b is not None else None,
        },
        "rolling_sharpe_12m": {
            "strategy": pick(_rolling_sharpe(r), 2),
            "benchmark": pick(_rolling_sharpe(b), 2) if b is not None else None,
        },
        "rolling_excess_return_12m": pick(_rolling_return(r) - _rolling_return(b))
        if b is not None
        else None,
    }
    return out


# ----------------------------------------------------------------------------- trades block
def trades_block(
    trades: pd.DataFrame, scope_note: str | None = None, recent: int = 20
) -> dict | None:
    if trades is None or len(trades) == 0:
        return None
    t = trades.copy()
    has_ret = "ret" in t.columns and t["ret"].notna().any()
    has_r = "r_multiple" in t.columns and t["r_multiple"].notna().any()
    basis = "ret" if has_ret else "r_multiple"
    x = t[basis].astype(float)
    ed, xd = pd.to_datetime(t["entry_date"]), pd.to_datetime(t["exit_date"])
    days = (
        t["days"].astype(float)
        if "days" in t.columns and t["days"].notna().any()
        else (xd - ed).dt.days.astype(float)
    )
    win, loss = x > 0, x < 0
    span_years = max((xd.max() - ed.min()).days / 365.25, 1e-9)
    aw = _f(x[win].mean()) if win.any() else None
    al = _f(x[loss].mean()) if loss.any() else None
    out: dict = {
        "scope_note": scope_note,
        "basis": basis,
        "basis_note": "per-trade net return on the trade's own capital"
        if basis == "ret"
        else "trade result in units of initial risk (R); no per-trade return available",
        "n_trades": int(len(t)),
        "trades_per_year": float(len(t) / span_years),
        "first_entry": _iso(ed.min()),
        "last_exit": _iso(xd.max()),
        "win_rate": float(win.mean()),
        "avg_win": aw,
        "avg_loss": al,
        "payoff_ratio": _f(aw / abs(al)) if aw is not None and al not in (None, 0) else None,
        "expectancy": _f(x.mean()),
        "median_trade": _f(x.median()),
        "best_trade": _f(x.max()),
        "worst_trade": _f(x.min()),
        "avg_holding_days_winners": _f(days[win].mean()) if win.any() else None,
        "avg_holding_days_losers": _f(days[loss].mean()) if loss.any() else None,
        "avg_holding_days": _f(days.mean()),
    }
    if has_r:
        rm = t["r_multiple"].astype(float).dropna()
        edges = np.arange(-3.0, 6.5, 0.5)  # clipped at -3R and +6R
        cnt, _ = np.histogram(rm.clip(edges[0] + 1e-9, edges[-1] - 1e-9), bins=edges)
        out["r_multiple"] = {
            "n": int(len(rm)),
            "mean": _f(rm.mean()),
            "median": _f(rm.median()),
            "share_at_least_1r": float((rm >= 1).mean()),
            "share_at_least_3r": float((rm >= 3).mean()),
            "p10": _f(rm.quantile(0.1)),
            "p90": _f(rm.quantile(0.9)),
            "bins": [
                {"bin_lo": float(edges[i]), "bin_hi": float(edges[i + 1]), "count": int(cnt[i])}
                for i in range(len(cnt))
            ],
            "bins_note": "values below -3R are counted in the first bin, above +6R in the last",
        }
    if "exit_reason" in t.columns:
        g = t.assign(_x=x).groupby(t["exit_reason"].fillna("unknown"))
        out["exit_reasons"] = sorted(
            [
                {
                    "exit_reason": str(k),
                    "count": int(len(v)),
                    "share": float(len(v) / len(t)),
                    "avg_result": _f(v["_x"].mean()),
                    "win_rate": float((v["_x"] > 0).mean()),
                }
                for k, v in g
            ],
            key=lambda e: -e["count"],
        )
    cols = [
        c
        for c in (
            "id",
            "symbol",
            "side",
            "entry_date",
            "exit_date",
            "days",
            "entry_price",  # private trade logs only (quantdesk.private_overlay)
            "exit_price",
            "weight",
            "cost",
            "ret",
            "r_multiple",
            "exit_reason",
            "setup",
        )
        if c in t.columns
    ]
    rec = t.assign(_ed=xd).sort_values(["_ed", "entry_date"], ascending=False).head(recent)
    out["recent"] = [
        {c: (None if pd.isna(v) else v) for c, v in row.items()}
        for row in rec[cols].to_dict("records")
    ]
    return out


# --------------------------------------------------------------- sensitivity / folds / costs
def sensitivity_views(sens: dict | None, folds: list | None = None) -> dict | None:
    """Pass-through of sensitivity.json plus a 2-D grid per pair of axes (other axes averaged),
    and in-sample vs out-of-sample points."""
    if not sens or not sens.get("rows"):
        return None
    axes = {k: list(v) for k, v in (sens.get("axes") or {}).items()}
    rows = sens["rows"]
    multi = [k for k, v in axes.items() if len(v) >= 2]
    chosen = sens.get("chosen") or {}

    def key(v):
        return json_safe(v)

    grids = []
    for i, ax in enumerate(multi):
        for ay in multi[i + 1 :]:
            xs, ys = axes[ax], axes[ay]
            cells = [[[] for _ in xs] for _ in ys]
            oos_cells = [[[] for _ in xs] for _ in ys]
            for r in rows:
                p = r.get("params", {})
                try:
                    xi = next(k for k, v in enumerate(xs) if key(v) == key(p.get(ax)))
                    yi = next(k for k, v in enumerate(ys) if key(v) == key(p.get(ay)))
                except StopIteration:
                    continue
                if _f(r.get("is")) is not None:
                    cells[yi][xi].append(float(r["is"]))
                if _f(r.get("oos")) is not None:
                    oos_cells[yi][xi].append(float(r["oos"]))
            cx = next((k for k, v in enumerate(xs) if key(v) == key(chosen.get(ax))), None)
            cy = next((k for k, v in enumerate(ys) if key(v) == key(chosen.get(ay))), None)
            grids.append(
                {
                    "x_axis": ax,
                    "y_axis": ay,
                    "x_values": xs,
                    "y_values": ys,
                    "is_mean": [[_f(np.mean(c)) if c else None for c in row] for row in cells],
                    "n_rows": [[len(c) for c in row] for row in cells],
                    "oos_mean": [[_f(np.mean(c)) if c else None for c in row] for row in oos_cells]
                    if any(c for row in oos_cells for c in row)
                    else None,
                    "chosen_x_index": cx,
                    "chosen_y_index": cy,
                }
            )
    isv = [float(r["is"]) for r in rows if _f(r.get("is")) is not None]
    both = [
        {"params": r["params"], "is": float(r["is"]), "oos": float(r["oos"])}
        for r in rows
        if _f(r.get("is")) is not None and _f(r.get("oos")) is not None
    ]
    chosen_is = next(
        (
            float(r["is"])
            for r in rows
            if _f(r.get("is")) is not None and json_safe(r["params"]) == json_safe(chosen)
        ),
        None,
    )
    return {
        "metric": sens.get("metric"),
        "period": sens.get("period"),
        "axes": axes,
        "chosen": chosen,
        "n_trials_total": sens.get("n_trials_total"),
        "n_rows": len(rows),
        "rows": rows,
        "grids": grids,
        "is_vs_oos_points": both or None,
        "is_summary": {
            "min": _f(min(isv)),
            "median": _f(np.median(isv)),
            "max": _f(max(isv)),
            "share_positive": float(np.mean([v > 0 for v in isv])),
            "chosen": chosen_is,
            "chosen_percentile": (
                float(np.mean([v <= chosen_is for v in isv])) if chosen_is is not None else None
            ),
        }
        if isv
        else None,
    }


def folds_view(folds: list | None) -> dict | None:
    if not folds:
        return None
    pts = [
        {
            "test_start": f["test"][0],
            "test_end": f["test"][1],
            "train_metric": _f(f.get("train_metric")),
            "test_metric": _f(f.get("test_metric")),
            "params": f.get("params"),
        }
        for f in folds
    ]
    tr = [p["train_metric"] for p in pts if p["train_metric"] is not None]
    te = [p["test_metric"] for p in pts if p["test_metric"] is not None]
    return {
        "folds": folds,
        "points": pts,
        "n_folds": len(folds),
        "mean_train_metric": _f(np.mean(tr)) if tr else None,
        "mean_test_metric": _f(np.mean(te)) if te else None,
        "share_positive_test": float(np.mean([v > 0 for v in te])) if te else None,
        "n_param_changes": int(
            sum(1 for a, b in zip(pts, pts[1:], strict=False) if a["params"] != b["params"])
        ),
    }


def _crossing(xs: list[float], ys: list[float]) -> dict:
    """x where y crosses zero, by linear interpolation (extrapolated from the last two points
    when every level is positive)."""
    if not ys or ys[0] is None:
        return {"breakeven": None, "extrapolated": False, "note": "no data"}
    if ys[0] <= 0:
        return {
            "breakeven": None,
            "extrapolated": False,
            "note": "already zero or negative at the lowest cost level",
        }
    for i in range(1, len(xs)):
        if ys[i] is not None and ys[i] <= 0 < ys[i - 1]:
            x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
            return {
                "breakeven": float(x0 + (x1 - x0) * y0 / (y0 - y1)),
                "extrapolated": False,
                "note": "interpolated between two measured cost levels",
            }
    if len(xs) >= 2 and ys[-1] is not None and ys[-2] is not None and ys[-1] < ys[-2]:
        x0, x1, y0, y1 = xs[-2], xs[-1], ys[-2], ys[-1]
        return {
            "breakeven": float(x1 + (x1 - x0) * y1 / (y0 - y1)),
            "extrapolated": True,
            "note": "extrapolated linearly beyond the highest measured cost level",
        }
    return {"breakeven": None, "extrapolated": False, "note": "does not fall with cost"}


def costs_view(costs: list | None) -> dict | None:
    if not costs:
        return None
    key = (
        "bps_per_side" if all(_f(c.get("bps_per_side")) is not None for c in costs) else "cost_mult"
    )
    rows = sorted((c for c in costs if _f(c.get(key)) is not None), key=lambda c: c[key])
    if not rows:
        return None
    xs = [float(c[key]) for c in rows]
    be = {m: _crossing(xs, [_f(c.get(m)) for c in rows]) for m in ("sharpe", "cagr")}
    return {
        "x_key": key,
        "x_label": "basis points per side"
        if key == "bps_per_side"
        else "multiple of the base cost",
        "levels": rows,
        "breakeven_sharpe": be["sharpe"],
        "breakeven_cagr": be["cagr"],
    }


# ----------------------------------------------------------------------- build tearsheet
def _oos_mask(df: pd.DataFrame, period=None) -> pd.Series:
    """Headline-period days. Rule (docs/RESULTS.md): ``oos == 1`` and ``holdout == 0``; where no day
    has ``holdout == 1`` use ``oos == 1``; where no day outside the holdout has ``oos == 1`` (frozen
    or in-sample parameters) all days outside the holdout. ``period``
    is accepted for compatibility and ignored: the flags decide."""
    if "oos" in df.columns and (df["oos"] == 1).any():
        m = df["oos"] == 1
        if "holdout" in df.columns and (df["holdout"] == 1).any():
            m = m & (df["holdout"] != 1)
            if not m.any():  # nothing but the holdout is unseen: the headline is in sample
                m = df["holdout"] != 1
        return m
    return pd.Series(True, index=df.index)


# honesty fields of a summary (docs/RESULTS.md) that travel to the site unchanged
SUMMARY_EXTRA = (
    "lag",
    "tradable",
    "not_tradable_reason",
    "sharpe_basis",
    "excess_sharpe",
    "total_sharpe",
    "alpha_ann",
    "alpha_t",
    "beta",
    "in_sample",
    "selection",
    "out_of_sample",
    "execution",
    "cash_convention",
    "daily_file",
    "upper_bound",
    "audit",
    "correction",
    "supersedes",
    "against_base",
    "deflated_sharpe_basis",
    "deflated_sharpe_trial_spread",
    "deflated_sharpe_null_variance",
)
WITHHELD_NOTE = (
    "For long stretches this book holds a single security, so its daily returns would give away "
    "that security's prices. The data licence does not allow that: only finished statistics are "
    "shown, no curve and no monthly table."
)

_META_KEYS = (
    "command",
    "known_biases",
    "data_source",
    "returns_source",
    "trades_scope",
    "cost_note",
    "cash",
    "git_sha",
    "git_commit",
    "run_date",
    "run_at",
    "universe",
)


def _block(
    name: str,
    label: str,
    df: pd.DataFrame,
    b: pd.Series | None,
    ew: pd.Series | None,
    ci_bench: bool,
    n_boot: int,
    note: str | None = None,
) -> dict:
    if len(df) < MIN_DAYS:
        return {
            "name": name,
            "label": label,
            "available": False,
            "note": note,
            "n_days": len(df),
            "start": None,
            "end": None,
            "strategy": None,
            "benchmark": None,
            "bench_ew": None,
            "relative": None,
        }
    r = df["ret"]
    expo = df["exposure"] if "exposure" in df.columns else None
    rf = df["rf"] if "rf" in df.columns else None
    bb = b.reindex(r.index) if b is not None else None
    ee = ew.reindex(r.index).dropna() if ew is not None else None
    return {
        "name": name,
        "label": label,
        "available": True,
        "note": note,
        "n_days": len(r),
        "start": _iso(r.index[0]),
        "end": _iso(r.index[-1]),
        # the headline block uses the project default (2000 resamples, seed 0), so its interval is
        # identical to the lo/hi in summary.json when the summary was made the same way
        "strategy": perf_stats(
            r, expo, ci=True, n_boot=2000 if name == "oos" else n_boot, rf=rf
        ),
        "benchmark": perf_stats(bb, ci=ci_bench, n_boot=n_boot, rf=rf) if bb is not None else None,
        "bench_ew": perf_stats(ee, ci=ci_bench, n_boot=n_boot, rf=rf)
        if ee is not None and len(ee) >= 2
        else None,
        "relative": (
            relative_stats(r, bb, 2000 if name == "oos" else n_boot, rf) if bb is not None else None
        ),
    }


def build_tearsheet(
    rec: dict,
    bench: pd.Series | None,
    benchmark_info: dict | None = None,
    n_boot: int = 1000,
    full: bool = False,
) -> dict:
    """The tearsheet of one strategy.

    ``rec``: result of ``report.read_record`` (needs ``summary`` and ``returns``).
    ``bench``: daily returns of the benchmark (None: relative blocks are null).
    ``benchmark_info``: dict merged into the ``benchmark`` entry (id, label, source, synthetic,
    is_default, reason).
    ``full`` (private build): daily points, the path before costs, and figures at all three costs.
    """
    s, df = rec["summary"], rec["returns"].sort_index().copy()
    r = df["ret"]
    period = s.get("period")
    oos = _oos_mask(df, period)
    hold = df["holdout"] == 1 if "holdout" in df.columns else pd.Series(False, index=df.index)
    ew = (
        df["bench_ew"].dropna()
        if "bench_ew" in df.columns and df["bench_ew"].notna().any()
        else None
    )
    b = align_benchmark(bench, r.index) if bench is not None and len(bench) else None
    ew_al = ew.reindex(r.index) if ew is not None else None
    r2x = df["ret_2x"] if "ret_2x" in df.columns and df["ret_2x"].notna().any() else None

    gross = (df["ret_gross"] if full and "ret_gross" in df.columns and df["ret_gross"].notna().any()
             else None)

    in_sample = "oos" in df.columns and not ((df["oos"] == 1) & ~hold).any()
    reads = (s.get("holdout") or {}).get("read_count")
    hold_note = (
        f"kept out of the design, but read {int(reads)} times since, so no longer untouched"
        if reads and reads > 1
        else "read once after the design was frozen"
    )
    blocks = {
        "full": _block("full", "Full period", df, b, ew_al, True, n_boot),
        "oos": _block(
            "oos",
            "In sample" if in_sample else "Out of sample",
            df[oos],
            b,
            ew_al,
            True,
            n_boot,
            "the parameters were chosen on these years: not a test on unseen data"
            if in_sample
            else str(s["out_of_sample"])
            if s.get("out_of_sample")
            else "walk-forward test days (the headline period)"
            if "oos" in df.columns
            else "no out-of-sample flag in returns.csv: all days treated as out of sample",
        ),
        "holdout": _block(
            "holdout",
            "Holdout",
            df[hold],
            b,
            ew_al,
            False,
            n_boot,
            hold_note,
        ),
        "since_2010": _block(
            "since_2010",
            "2010 onward",
            df.loc["2010-01-01":],
            b,
            ew_al,
            False,
            n_boot,
            SURVIVORSHIP_NOTE,
        ),
    }
    headline = "oos" if blocks["oos"]["available"] else "full"
    bi = {
        "id": None,
        "label": None,
        "source": None,
        "synthetic": False,
        "is_default": False,
        "available": b is not None,
        "reason": None if b is not None else "benchmark not available",
        **(benchmark_info or {}),
    }
    bi["available"] = b is not None

    first_oos = df.index[oos][0] if oos.any() else None
    first_hold = df.index[hold][0] if hold.any() else None
    sub = df[oos] if oos.any() else df
    bsub = b.reindex(sub.index) if b is not None else None
    reg = regimes(sub["ret"], bsub) if bsub is not None and len(sub) >= 60 else None
    meta = rec.get("meta") or {}
    meta_out = {k: meta[k] for k in _META_KEYS if k in meta and meta[k] is not None}
    if "known_biases" in meta_out:
        meta_out["known_biases"] = (
            [str(x) for x in meta_out["known_biases"]]
            if isinstance(meta_out["known_biases"], list)
            else [str(meta_out["known_biases"])]
        )
    notes = []
    if "oos" not in df.columns:
        notes.append("returns.csv has no oos column: all days treated as out of sample.")
    if b is None:
        notes.append(f"Benchmark unavailable ({bi.get('reason')}): relative statistics are null.")
    if bi.get("synthetic"):
        notes.append("Benchmark prices are synthetic: relative statistics are not real.")
    if bi.get("is_default"):
        notes.append("The summary names no benchmark; SPY is used as the default reference.")
    if "exposure" not in df.columns:
        notes.append(
            "No exposure column: time in market is the share of days with a non-zero "
            "return and average exposure is not available."
        )
    scope = meta.get("trades_scope")
    out = {
        "schema_version": SCHEMA_VERSION,
        "id": s["id"],
        "info": {
            k: s.get(k)
            for k in (
                "id",
                "name",
                "family",
                "universe",
                "stage",
                "benchmark",
                "verdict",
                "verdict_text",
                "metric",
                "point",
                "lo",
                "hi",
                "double_cost",
                "deflated_sharpe",
                "n_trials",
                "period",
                "source",
                "run_date",
                "caveats",
                "holdout",
                *SUMMARY_EXTRA,
            )
        },
        "meta": meta_out,
        "benchmark": bi,
        "windows": {
            "full": [_iso(df.index[0]), _iso(df.index[-1])],
            "oos": [_iso(df.index[oos][0]), _iso(df.index[oos][-1])] if oos.any() else None,
            "holdout": [_iso(df.index[hold][0]), _iso(df.index[hold][-1])] if hold.any() else None,
            "headline_period": period,
            "oos_start": _iso(first_oos),
            "holdout_start": _iso(first_hold),
        },
        "headline_block": headline,
        "periods": blocks,
        "curves": curves(r, b, ew_al, r2x, first_oos, first_hold, gross=gross, daily=full),
        "tables": {
            "calendar_years": calendar_year_table(r, b, ew_al),
            "monthly_grid": monthly_grid(r),
            "drawdowns": drawdown_episodes(r, 5),
            "monthly_histogram": monthly_histogram(r, b),
        },
        "regimes": reg,
        "trades": trades_block(rec.get("trades"), scope),
        "sensitivity": sensitivity_views(rec.get("sensitivity")),
        "folds": folds_view(rec.get("folds")),
        "costs": costs_view(rec.get("costs")),
        "data_notes": notes,
        **({"cost_paths": cost_paths(df, blocks)} if full else {}),
    }
    return json_safe(out)


def without_daily(ts: dict, note: str | None = None) -> dict:
    """A tearsheet without anything from which a daily or monthly path could be rebuilt: keeps the
    statistics per period, calendar years and drawdown episodes, drops the curves, the monthly
    grid and the monthly histogram."""
    out = {**ts, "curves": None, "daily_withheld": True, "withheld_note": note or WITHHELD_NOTE}
    out["tables"] = {**ts["tables"], "monthly_grid": None, "monthly_histogram": None}
    if ts.get("regimes"):
        out["regimes"] = {**ts["regimes"], "stress": []}
    out["data_notes"] = [*ts.get("data_notes", []), note or WITHHELD_NOTE]
    return out


# ---------------------------------------------------------------------------- spark/index
def oos_series(rec: dict) -> pd.Series | None:
    """The headline-period daily returns of a record (None when there is no returns table)."""
    df = rec.get("returns")
    if df is None or "ret" not in df.columns:
        return None
    m = _oos_mask(df.sort_index(), (rec.get("summary") or {}).get("period"))
    x = df.sort_index()["ret"][m]
    return x if len(x) else None


def sparkline(r: pd.Series | None, n: int = SPARK_POINTS) -> list[float] | None:
    """``n`` evenly spaced points of the growth of 1 over ``r``; the last point is exact."""
    if r is None or len(r) < 2:
        return None
    g = growth(r).to_numpy()
    pos = np.unique(np.round(np.linspace(0, len(g) - 1, min(n, len(g)))).astype(int))
    return [round(float(g[i]), 4) for i in pos]


# ------------------------------------------------------------------------- cross strategy
def cross_strategy(
    oos: dict[str, pd.Series],
    names: dict[str, str] | None = None,
    bench: dict[str, pd.Series] | None = None,
    min_overlap: int = 60,
    stats_only: dict[str, dict] | None = None,
    rf: pd.Series | None = None,
) -> dict:
    """Correlation matrix of out-of-sample daily returns on common dates and a risk/return
    scatter. ``oos``: id -> daily headline-period returns; ``bench``: {"SPY": ..., "QQQ": ...}
    reference series (the points use the union span of the strategies)."""
    names = names or {}
    ids = sorted(oos)
    n = len(ids)
    corr = [[None] * n for _ in range(n)]
    ov = [[0] * n for _ in range(n)]
    for i in range(n):
        for j in range(n):
            a, c = oos[ids[i]], oos[ids[j]]
            d = pd.concat([a, c], axis=1, join="inner").dropna()
            ov[i][j] = int(len(d))
            if i == j:
                corr[i][j] = 1.0 if len(d) >= 2 and d.iloc[:, 0].std() > 0 else None
            elif len(d) >= min_overlap and d.iloc[:, 0].std() > 0 and d.iloc[:, 1].std() > 0:
                corr[i][j] = _f(np.corrcoef(d.iloc[:, 0], d.iloc[:, 1])[0, 1])
    pts = []
    for sid in ids:
        r = oos[sid]
        st = perf_stats(r, rf=rf)
        pts.append(
            {
                "id": sid,
                "name": names.get(sid, sid),
                "kind": "strategy",
                "oos_cagr": st["cagr"],
                "oos_vol_ann": st["vol_ann"],
                "oos_sharpe": st["sharpe"],
                "oos_sharpe_excess": st["sharpe_excess"],
                "oos_max_drawdown": st["max_drawdown"],
                "start": st["start"],
                "end": st["end"],
                "n_days": st["n_days"],
            }
        )
    for sid, st in sorted((stats_only or {}).items()):  # records without a daily file
        pts.append(
            {
                "id": sid,
                "name": names.get(sid, sid),
                "kind": "strategy",
                "oos_cagr": st.get("cagr"),
                "oos_vol_ann": st.get("vol_ann"),
                "oos_sharpe": st.get("sharpe"),
                "oos_sharpe_excess": st.get("sharpe_excess"),
                "oos_max_drawdown": st.get("max_drawdown"),
                "start": st.get("start"),
                "end": st.get("end"),
                "n_days": st.get("n_days"),
            }
        )
    refs = []
    if ids and bench:
        lo = min(oos[i].index[0] for i in ids)
        hi = max(oos[i].index[-1] for i in ids)
        for k in ("SPY", "QQQ"):
            if k in bench:
                x = bench[k].loc[lo:hi].dropna()
                if len(x) >= MIN_DAYS:
                    st = perf_stats(x, rf=rf)
                    refs.append(
                        {
                            "id": k,
                            "name": k,
                            "kind": "reference",
                            "oos_cagr": st["cagr"],
                            "oos_vol_ann": st["vol_ann"],
                            "oos_sharpe": st["sharpe"],
                            "oos_sharpe_excess": st["sharpe_excess"],
                            "oos_max_drawdown": st["max_drawdown"],
                            "start": st["start"],
                            "end": st["end"],
                            "n_days": st["n_days"],
                        }
                    )
    return json_safe(
        {
            "correlation": {
                "ids": ids,
                "names": [names.get(i, i) for i in ids],
                "matrix": corr,
                "overlap_days": ov,
                "min_overlap_days": min_overlap,
                "basis": "daily returns on the dates both strategies have a headline-period return",
            },
            "risk_return": {
                "points": pts + refs,
                "reference_period": [
                    _iso(min(oos[i].index[0] for i in ids)),
                    _iso(max(oos[i].index[-1] for i in ids)),
                ]
                if ids
                else None,
            },
        }
    )
