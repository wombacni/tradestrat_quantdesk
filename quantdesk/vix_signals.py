"""VIX signals, overlays and a look-ahead harness (docs/research/vix-plan.md, lag-1 amendment).

Timing (docs/WORKPLAN.md realism rule). A signal function returns ``s_t`` from data through the
close of day ``t`` (lag 0). The weight *decided at the close of t* with lag ``L`` is
``w_t = s_{t-L}``; it is entered at the close of ``t`` and earns the return of day ``t+1``. The
return of day ``d`` therefore uses ``w_{d-1} = s_{d-1-L}``. Lag 1 (the headline) means SPY, VIX and
VIX3M through ``t-1`` only: the VIX closes at 16:15 ET, after the 15:50 market-on-close cutoff.
Lag 0 is only an upper bound that cannot be traded; lag 2 is the robustness check.

Everything here is pure: inputs are a panel of levels (``spy``, ``vix``, ``vix3m``), never returns,
so perturbing the panel perturbs every input the rules can see (:func:`lookahead_violations`).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import store as st

TRADING_DAYS = 252
RULES = ("o1", "o2", "o3", "s1", "s2", "s3")


# ------------------------------------------------------------------------------ data
def load_panel(store=None, start: str = "2000-01-01", end: str | None = None):
    """``(panel, cash_ret)``: SPY close (adjusted), VIX and VIX3M levels on SPY's trading days, and
    the cash return (BIL, SHY before BIL exists). ``end`` truncates (development stage)."""
    close = st.read_daily(["SPY", "^VIX", "^VIX3M", "BIL", "SHY"], start=start, store=store)[
        "close"
    ]
    spy = close["SPY"].dropna()
    idx = spy.index
    panel = pd.DataFrame(
        {
            "spy": spy,
            "vix": close["^VIX"].reindex(idx).ffill(limit=2),
            "vix3m": close["^VIX3M"].reindex(idx).ffill(limit=2),
        }
    )
    bil = close["BIL"].dropna().pct_change().reindex(idx)
    shy = close["SHY"].dropna().pct_change().reindex(idx)
    cash = bil.where(bil.notna() | (idx >= close["BIL"].dropna().index[0]), shy).fillna(0.0)
    cash.name = "cash"
    if end is not None:
        panel, cash = panel.loc[:end], cash.loc[:end]
    return panel, cash


# --------------------------------------------------------------------------- signals
def pct_rank(x: pd.Series, window: int) -> pd.Series:
    """Mid-rank percentile (0-100) of each value within the trailing ``window`` values ending at it
    (ties count half, so a flat series sits at 50)."""
    return x.rolling(window, min_periods=window).apply(_midrank, raw=True) * 100.0


def _midrank(a: np.ndarray) -> float:
    return float(((a < a[-1]).sum() + 0.5 * (a == a[-1]).sum()) / len(a))


def sig_o1(p: pd.DataFrame, th: float, s: float, hyst: float = 0.03) -> pd.Series:
    """m = s while VIX/VIX3M > th; back to 1 only when the ratio falls below th - hyst."""
    r = (p["vix"] / p["vix3m"]).to_numpy()
    m = np.ones(len(r))
    off = False
    for i, v in enumerate(r):
        if np.isfinite(v):
            if not off and v > th:
                off = True
            elif off and v < th - hyst:
                off = False
        m[i] = s if off else 1.0
    return pd.Series(m, index=p.index, name="m")


def sig_o2(p: pd.DataFrame, W: int, q: float, level: float = 0.5) -> pd.Series:
    """m = level when the VIX percentile within the trailing W days is at least q, else 1."""
    pc = pct_rank(p["vix"], int(W))
    return pd.Series(np.where(pc >= q, level, 1.0), index=p.index, name="m")


def sig_o3(ret: pd.Series, L: int, min_obs: int = 252) -> pd.Series:
    """m = min(1, target / sigma_hat); sigma_hat = annualised stdev of the strategy's own returns
    over L days, target = expanding median of sigma_hat (needs ``min_obs`` values, else m = 1)."""
    sig = ret.rolling(int(L), min_periods=int(L)).std() * np.sqrt(TRADING_DAYS)
    target = sig.expanding(min_periods=min_obs).median()
    m = (target / sig).clip(upper=1.0).where(sig > 0, 1.0)
    return m.fillna(1.0).rename("m")


def sig_s1(p: pd.DataFrame, th: float) -> pd.Series:
    """1 (long SPY) when VIX/VIX3M <= th, else 0 (cash); NaN before VIX3M exists (not live)."""
    r = p["vix"] / p["vix3m"]
    return (r <= th).astype(float).where(r.notna()).rename("w")


def sig_s2(p: pd.DataFrame, W: int, q: float, H: int) -> pd.Series:
    """1 for H trading days after a day on which the VIX percentile (trailing W) is >= q; events
    restart the clock. The weight decided at t (lag 0) holds SPY over the next H days only if an
    event happened in the H days ending at t."""
    pc = pct_rank(p["vix"], int(W))
    ev = (pc >= q).astype(float).where(pc.notna())
    return ev.rolling(int(H), min_periods=1).max().rename("w")


def sig_s3(p: pd.DataFrame, RW: int, c: float, min_hist: int = 756) -> pd.Series:
    """Month-end signal, held for the next month: 1 if the expanding percentile of the variance
    risk premium VIX^2/252 - mean squared SPY daily return over RW days is >= c, else 0. NaN until
    ``min_hist`` VRP values exist."""
    r = p["spy"].pct_change()
    vrp = (p["vix"] / 100.0) ** 2 / TRADING_DAYS - (r**2).rolling(
        int(RW), min_periods=int(RW)
    ).mean()
    pr = vrp.expanding(min_periods=min_hist).apply(_midrank, raw=True)
    month = p.index.to_period("M")
    last_of_month = pd.Series(month[:-1] != month[1:], index=p.index[:-1]).reindex(
        p.index, fill_value=False
    )
    flag = (pr >= c).astype(float).where(pr.notna())
    return flag.where(last_of_month).ffill().rename("w")


def signal(
    rule: str, p: pd.DataFrame, params: dict, ret: pd.Series | None = None, cfg: dict | None = None
) -> pd.Series:
    """Lag-0 signal of ``rule`` with ``params`` (grid keys of config/research/vix.yaml)."""
    cfg = cfg or {}
    if rule == "o1":
        return sig_o1(p, params["th"], params["s"], cfg.get("hysteresis", 0.03))
    if rule == "o2":
        return sig_o2(p, params["W"], params["q"], cfg.get("level", 0.5))
    if rule == "o3":
        return sig_o3(ret, params["L"], cfg.get("min_obs", 252))
    if rule == "s1":
        return sig_s1(p, params["th"])
    if rule == "s2":
        return sig_s2(p, params["W"], params["q"], params["H"])
    if rule == "s3":
        return sig_s3(p, params["RW"], params["c"], cfg.get("min_hist", 756))
    raise ValueError(f"unknown rule {rule!r}")


def decided(
    rule: str,
    p: pd.DataFrame,
    params: dict,
    lag: int,
    ret: pd.Series | None = None,
    cfg: dict | None = None,
) -> pd.Series:
    """Weight decided at the close of t: ``w_t = s_{t-lag}``."""
    return signal(rule, p, params, ret, cfg).shift(int(lag))


def held(w: pd.Series, fill: float = 1.0) -> pd.Series:
    """Weight in force during day d (earning its return): the one decided at the close of d-1.
    Missing values (signal not live yet) become ``fill``."""
    return w.shift(1).fillna(fill)


# ------------------------------------------------------------------------- returns
def path_returns(
    asset_ret: pd.Series,
    cash_ret: pd.Series,
    w_held: pd.Series,
    cost_bps: float = 0.0,
    cost_mult: float = 1.0,
) -> pd.DataFrame:
    """Return of ``w`` in the asset and ``1 - w`` in cash, less ``cost_bps`` per side on
    |change in w| (charged on the day the new weight starts to earn; no cost on the first day).
    The result is indexed like ``w_held``.

    Columns: ``ret`` (net at ``cost_mult`` x cost), ``ret_gross``, ``ret_2x`` (double the base cost,
    whatever ``cost_mult``), ``exposure`` (= w), ``turnover`` (|change in w|)."""
    idx = w_held.index
    w = w_held
    asset = asset_ret.reindex(idx)
    cash = cash_ret.reindex(idx).fillna(0.0)
    gross = w * asset + (1.0 - w) * cash
    turn = w.diff().abs().fillna(0.0)
    c = cost_bps / 1e4
    return pd.DataFrame(
        {
            "ret": gross - turn * c * cost_mult,
            "ret_gross": gross,
            "ret_2x": gross - turn * c * 2.0,
            "exposure": w,
            "turnover": turn,
        }
    )


# --------------------------------------------------------------------- folds / stats
def calendar_folds(
    index: pd.DatetimeIndex, first_year: int, last_date: str, embargo: int = 5
) -> list[dict]:
    """Calendar-year test folds from ``first_year`` to ``last_date`` (half-open row positions);
    training is everything before the test start less ``embargo`` rows (expanding)."""
    folds = []
    end = pd.Timestamp(last_date)
    for y in range(first_year, end.year + 1):
        lo = index.searchsorted(pd.Timestamp(f"{y}-01-01"))
        hi = index.searchsorted(min(pd.Timestamp(f"{y + 1}-01-01"), end + pd.Timedelta(days=1)))
        if hi - lo >= 21 and lo - embargo >= 126:
            folds.append(
                {"year": y, "train_hi": lo - embargo, "test_lo": int(lo), "test_hi": int(hi)}
            )
    return folds


def paired_sharpe_ci(
    a: pd.Series,
    b: pd.Series,
    n_boot: int = 5000,
    block: float = 21.0,
    ci: float = 0.95,
    seed: int = 0,
) -> dict:
    """Paired stationary block bootstrap of the Sharpe difference ``a - b`` (same days)."""
    from .validation import annual_sharpe, stationary_bootstrap_indices

    d = pd.concat([a, b], axis=1).dropna()
    x, y = d.iloc[:, 0].to_numpy(), d.iloc[:, 1].to_numpy()
    n = len(d)
    out = {"diff": float(annual_sharpe(x) - annual_sharpe(y)), "lo": None, "hi": None, "n_obs": n}
    if n < 30:
        return out
    rng = np.random.default_rng(seed)

    def sh(m):
        sd = m.std(axis=1, ddof=1)
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.where(sd > 0, m.mean(axis=1) / sd, 0.0) * np.sqrt(TRADING_DAYS)

    parts = []
    for s0 in range(0, n_boot, 500):
        ix = stationary_bootstrap_indices(n, min(500, n_boot - s0), block, rng)
        parts.append(sh(x[ix]) - sh(y[ix]))
    diff = np.concatenate(parts)
    al = (1 - ci) / 2
    out.update(lo=float(np.quantile(diff, al)), hi=float(np.quantile(diff, 1 - al)))
    return out


def max_drawdown(r: pd.Series) -> float:
    r = r.dropna()
    if r.empty:
        return 0.0
    eq = (1 + r).cumprod()
    return float((eq / np.maximum.accumulate(np.r_[1.0, eq.to_numpy()])[1:] - 1).min())


def cagr(r: pd.Series) -> float:
    r = r.dropna()
    if len(r) < 2:
        return float("nan")
    tot = float((1 + r).prod())
    return tot ** (TRADING_DAYS / len(r)) - 1 if tot > 0 else -1.0


# ------------------------------------------------------------ look-ahead harness
def lookahead_violations(
    fn,
    p: pd.DataFrame,
    lag: int,
    ret: pd.Series | None = None,
    dates=None,
    n_dates: int = 15,
    seed: int = 0,
) -> list:
    """Dates ``t`` where the weight decided at the close of ``t`` changes when every input at rows
    after ``t - lag`` is replaced by garbage. ``fn(panel, ret) -> lag-0 signal``; an empty list
    means no look-ahead. For lag 1 that is every row from ``t`` on, as the plan asks: the weight
    at the close of t may not see SPY, VIX or VIX3M of day t. Inputs: panel levels (and ``ret``)."""
    rng = np.random.default_rng(seed)
    base = fn(p, ret).shift(lag)
    n = len(p)
    if dates is None:
        pos = np.sort(
            rng.choice(np.arange(max(lag, 1) + 30, n), size=min(n_dates, n - 31), replace=False)
        )
    else:
        pos = np.array([p.index.get_loc(pd.Timestamp(d)) for d in dates])
    bad = []
    for i in pos:
        j = i - lag + 1  # first row the weight at i may not see
        q = p.copy()
        k = len(q) - j
        for col in q.columns:
            q.iloc[j:, q.columns.get_loc(col)] = q[col].iloc[j:].to_numpy() * rng.uniform(
                0.3, 3.0, k
            )
        r2 = None
        if ret is not None:
            r2 = ret.copy()
            r2.iloc[j:] = rng.normal(0, 0.05, k)
        w2 = fn(q, r2).shift(lag)
        a, b = base.iloc[i], w2.iloc[i]
        if not (np.isclose(a, b) or (pd.isna(a) and pd.isna(b))):
            bad.append(p.index[i])
    return bad
