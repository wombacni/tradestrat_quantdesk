"""Per-candidate checks (staleness, sanity, outliers, distributions, futures rolls) and the
deviation measures. Pure functions; thresholds come from config/data_sources.yaml."""

from __future__ import annotations

import math

import pandas as pd

from . import calendar
from .schema import Quote

GRACE_MIN = 15


def _utc(ts) -> pd.Timestamp:
    ts = pd.Timestamp(ts)
    return ts.tz_localize("UTC") if ts.tzinfo is None else ts.tz_convert("UTC")


def is_stale(q: Quote, now, ttl_min: float, mic: str | None = None, grace_min: float = GRACE_MIN,
             official: bool = False) -> bool:
    """Open market: older than ttl + vendor delay + grace. Closed market: not from the last session.
    Official daily feeds: more than one business day behind the last session."""
    now = _utc(now)
    mic = mic or q.mic or "XNYS"
    if official:
        last = pd.Timestamp(calendar.last_session(mic, now))
        return pd.Timestamp(q.session_date) < last - pd.offsets.BDay(1)
    if calendar.is_open(mic, now):
        if not q.ts_utc:
            return True
        age = (now - _utc(q.ts_utc)).total_seconds() / 60
        return age > ttl_min + q.delay_min + grace_min
    last = pd.Timestamp(calendar.last_session(mic, now))
    return pd.Timestamp(q.session_date or "1970-01-01") < last


def sane(q: Quote) -> bool:
    if not (q.price and q.price > 0 and math.isfinite(q.price)):
        return False
    if q.asset_class in ("yield", "rate"):
        return -2 <= q.price <= 20
    if q.asset_class == "fx" and q.prev_close:
        return abs(q.price / q.prev_close - 1) <= 0.20
    return True


def zscore(q: Quote, sigma_daily: float | None) -> float | None:
    """ln(price / prev_close) over the EWMA daily volatility (same lambda as market.py)."""
    if not q.prev_close or not sigma_daily or sigma_daily <= 0:
        return None
    return math.log(q.price / q.prev_close) / sigma_daily


def is_outlier(z: float | None, limit: float = 6.0) -> bool:
    return z is not None and abs(z) > limit


def dev_bp(a: float, b: float, kind: str = "level") -> float:
    """Basis points: relative for prices and returns, absolute x100 for yields and rates."""
    if kind == "yield":
        return abs(a - b) * 100
    if kind == "return":
        return abs(a - b) * 1e4
    return abs(a / b - 1) * 1e4


def etf_live_tol_bp(sigma_daily: float | None, minutes_apart: float, floor: float = 8.0) -> float:
    """max(8 bp, 2 sigma_d sqrt(dt / 390 min))."""
    if not sigma_daily:
        return floor
    return max(floor, 2 * sigma_daily * math.sqrt(max(minutes_apart, 0) / 390) * 1e4)


def comparable(a: Quote, b: Quote, window_min: float = 10.0) -> bool:
    """Compare only quotes of one session; live quotes must be within ``window_min`` minutes."""
    if a.session_date and b.session_date and a.session_date != b.session_date:
        return False
    if a.is_final and b.is_final:
        return True
    if a.ts_utc and b.ts_utc:
        return abs((_utc(a.ts_utc) - _utc(b.ts_utc)).total_seconds()) <= window_min * 60
    return False


# ----------------------------------------------------------------------- distributions
def distribution_check(price: float, prev_close: float, proxy_ret: float | None, beta: float,
                       resid_sigma: float, month: int, months: list[int],
                       z: float | None = None) -> dict | None:
    """Ex-distribution suspected on a live day whose adjustment has not arrived yet.

    With a proxy: residual r_fund - beta * r_proxy below -max(1 %, 5 sigma_resid). Without: a
    z-score below -4 in a distribution month. Returns {"est_amount", "residual"} or None."""
    r = price / prev_close - 1
    if proxy_ret is not None:
        resid = r - beta * proxy_ret
        if resid < -max(0.01, 5 * resid_sigma):
            return {"est_amount": round(-resid * prev_close, 4), "residual": resid}
        return None
    if z is not None and z < -4 and month in months:
        return {"est_amount": round(prev_close - price, 4), "residual": r}
    return None


def total_return_1d(price: float, prev_close: float, dividend: float = 0.0) -> float:
    return (price + dividend) / prev_close - 1


def ols_beta(r_fund: pd.Series, r_proxy: pd.Series) -> tuple[float, float]:
    """(beta, residual sigma) of daily returns over the common dates (1-year window cached)."""
    df = pd.concat([r_fund, r_proxy], axis=1).dropna().iloc[-252:]
    if len(df) < 30:
        return 1.0, float(df.iloc[:, 0].std()) if len(df) > 2 else 0.01
    x, y = df.iloc[:, 1].values, df.iloc[:, 0].values
    beta = float((x * y).sum() - len(x) * x.mean() * y.mean()) / float(
        (x * x).sum() - len(x) * x.mean() ** 2)
    resid = y - beta * x
    return beta, float(resid.std(ddof=1))


def roll_suspected(fut_ret: float, proxy_ret: float | None, limit: float = 0.02) -> bool:
    """Continuous front-month future jumps while its spot or ETF proxy does not."""
    return proxy_ret is not None and abs(fut_ret - proxy_ret) > limit


def adjustment_mismatch(td_factor: float, yahoo_factor: float, limit: float = 0.002) -> bool:
    """close_adj / close_raw of the same date from two vendors differ by more than 0.2 %."""
    return abs(td_factor / yahoo_factor - 1) > limit
