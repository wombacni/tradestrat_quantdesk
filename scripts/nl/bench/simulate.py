"""Simulated markets and strategies with a KNOWN truth, to calibrate the acceptance bar.

Conventions of DESIGN.md: decimal simple daily returns, ``rf[t]`` earned from the close of t-1 to
the close of t, weights dated t use data through the close of t, filled at the close of t+lag.
Sharpe = mean / std of EXCESS returns, times sqrt(252). Nothing here reads real data.

Market model (all in excess of the T-bill)::

    e_m[t] = sigma[t] z[t]                 z: standardised skewed Student-t, cut at 12 sd
    sigma[t]^2 = omega + (alpha + gamma 1(e<0)) e[t-1]^2 + beta sigma[t-1]^2       (GJR-GARCH,
                                           capped, mean restored to the configured variance)
    h[t] = sigma[t]^2 / E[sigma^2]
    e_i[t] = b_i e_m[t] + sqrt(1 - c + c h[t]) (s_i F_k[t] + d_i u_i[t])     F, u: Student-t
    x[t] = phi x[t-1] + sqrt(1 - phi^2) e[t]       (same filter for all: factor structure holds)
    r_i[t] = b_i mu + x_i[t] + rf[t]

``c < 1`` lets the market part of the variance grow more than the rest, so correlations rise in
stress. E[h] = 1, so every asset has the configured volatility. Without the two cuts this GARCH
has no fourth moment and produces days below -100%.

Strategy families (12 cells each, 4 x 3 grid)
---------------------------------------------
True edge before costs is zero (true alpha for ``beta_only``) for these reasons:

* ``random_timing``, ``random_rotation``: weights are functions of noise that is independent of
  all returns, so E[w r] = E[w] E[r], and E[r excess] = 0 (no premium in their world).
* ``price_rules``: weights depend on past returns, but with mu = 0 and phi = 0 the excess returns
  are martingale differences (E[r[t] | past] = 0), so E[w[t-2] r[t]] = 0 although vol clusters.
* ``beta_only``: independent noise again, in a market with a premium: E[w r] = E[w] b mu, which is
  exactly beta times the market premium, so alpha = 0 while the Sharpe is positive.

The TRUE net Sharpe after costs is (E[edge] - E[drag]) / sd(excess) * sqrt(252), where drag is
trading cost + borrow + financing + the T-bill not earned on short proceeds. It is below zero for
the first three families. E[edge] is known exactly (0, or exposure x beta x premium); E[drag] and
sd come from a very long independent simulation (:func:`population`).
"""

from __future__ import annotations

import json
import math
from dataclasses import dataclass
from functools import cache, lru_cache

import numpy as np
import pandas as pd
from scipy import integrate, stats
from scipy.signal import lfilter

PPY = 252
BURN_IN = 750          # days dropped so that the GARCH and rate processes are stationary
WARMUP = 320           # days of history a rule gets before its first counted day (252 + 63 + lag)
POP_PATHS = 600        # size of the long simulation behind the population moments
POP_DAYS = 2520
POP_SEED = 990_001
Z_MAX = 12.0           # innovations are cut at this many sd (binds about once in 10^5 days)
H_MAX = 30.0           # the market variance is capped at about 34 x its mean (vol about 100%)

DEFAULT_PARAMS: dict = {
    "mkt_vol": 0.175,              # annual
    "premium_sharpe": 0.4,         # annual Sharpe of the market premium (0 = no premium)
    "phi": -0.05,                  # first-order autocorrelation of daily returns
    "nu": 7.0,                     # degrees of freedom, market innovations
    "xi": 0.9,                     # Fernandez-Steel skew (1 = symmetric, < 1 = left tail)
    "garch_alpha": 0.0,
    "garch_gamma": 0.16,
    "garch_beta": 0.90,
    "idio_nu": 5.0,
    "vol_common": 0.6,             # c: share of non-market variance that follows market vol
    "asset_kind": "sector_etf",    # or "stock"
    "rf_max": 0.05,                # annual T-bill stays inside (0, rf_max)
    "rf_half_life": 750.0,         # days
    "rf_scale": 1.5,               # stationary sd of the latent rate state (logit units)
}

# total annual volatility, correlation with the market, share of the residual that is sector
ASSET_KINDS = {
    "sector_etf": {"vol": (0.18, 0.25), "corr": (0.68, 0.88), "sector_share": 1.0, "n_sec": None},
    "stock": {"vol": (0.25, 0.45), "corr": (0.40, 0.65), "sector_share": 0.35, "n_sec": 8},
}

FAMILIES = {
    "random_timing": ("long_flat", "long_short"),
    "random_rotation": ("top_k",),
    "price_rules": ("tsmom", "ma", "tsmom_ls", "ma_ls"),
    "beta_only": ("timing", "rotation"),
}

TIMING_HALF_LIFE = 21.0        # half-life of the latent timing signal, days
TIMING_COMMON = 0.5            # share of the latent signal that all assets share
ROTATION_EVERY = 21            # rotation rules trade every this many days


# ---------------------------------------------------------------------------- parameters

def make_params(**overrides) -> dict:
    """:data:`DEFAULT_PARAMS` with overrides; an unknown key is an error."""
    unknown = sorted(set(overrides) - set(DEFAULT_PARAMS))
    if unknown:
        raise KeyError(f"unknown market parameter: {unknown}")
    p = {**DEFAULT_PARAMS, **overrides}
    if p["asset_kind"] not in ASSET_KINDS:
        raise ValueError(f"asset_kind must be one of {sorted(ASSET_KINDS)}")
    if not abs(p["phi"]) < 1:
        raise ValueError("phi must lie inside (-1, 1)")
    return p


def asset_names(n_assets: int) -> list[str]:
    return [f"SYN{i + 1:03d}" for i in range(n_assets)]


def universe(n_assets: int, params: dict) -> dict:
    """Fixed per-asset constants (no randomness: the same true process for every sample)."""
    kind = ASSET_KINDS[params["asset_kind"]]
    frac = (np.arange(n_assets) + 0.5) / n_assets
    vol = kind["vol"][0] + (kind["vol"][1] - kind["vol"][0]) * frac
    corr = kind["corr"][0] + (kind["corr"][1] - kind["corr"][0]) * ((frac * 7.0 + 0.3) % 1.0)
    n_sec = min(kind["n_sec"] or n_assets, n_assets)
    resid = vol * np.sqrt(1.0 - corr**2)
    share = kind["sector_share"]
    return {"vol": vol, "corr": corr, "beta": corr * vol / params["mkt_vol"],
            "sector": np.arange(n_assets) % n_sec, "n_sectors": n_sec,
            "sector_load": resid * math.sqrt(share), "idio_load": resid * math.sqrt(1.0 - share)}


@cache
def garch_moments(nu: float, xi: float) -> tuple[float, float, float, float]:
    """Mean and sd of the raw skewed t, then E[z^2 1(z<0)] and E[z^4 1(z<0)] after scaling."""
    m1 = (2 * math.sqrt(nu) * math.gamma((nu + 1) / 2)
          / ((nu - 1) * math.sqrt(math.pi) * math.gamma(nu / 2)))
    mean = m1 * (xi - 1 / xi)
    sd = math.sqrt(nu / (nu - 2) * (xi**2 - 1 + xi**-2) - mean**2)
    c = 2 / (xi + 1 / xi)

    def dens(x):                       # density of the raw skewed variable
        return c * stats.t.pdf(x / xi if x >= 0 else x * xi, nu)

    out = []
    for k in (2, 4):
        def f(x, k=k):
            return ((x - mean) / sd) ** k * dens(x)

        lo, hi = min(mean, 0.0), max(mean, 0.0)      # split at the kink of the density
        val = integrate.quad(f, -np.inf, lo)[0]
        if mean > 0:
            val += integrate.quad(f, lo, hi)[0]
        out.append(val)
    return mean, sd, out[0], out[1]


def persistence(params: dict) -> float:
    """alpha + gamma E[z^2 1(z<0)] + beta: must be below 1 for a finite variance."""
    k2 = garch_moments(params["nu"], params["xi"])[2]
    return params["garch_alpha"] + params["garch_gamma"] * k2 + params["garch_beta"]


def _garch(z: np.ndarray, pers: float, alpha: float, gamma: float, beta: float) -> np.ndarray:
    """Capped GJR variance (days, paths) in units of the uncapped mean, from innovations z."""
    factor = beta + (alpha + gamma * (z < 0)) * z**2       # v[t+1] = 1-pers + factor[t] v[t]
    out = np.empty(z.shape)
    v = np.ones(z.shape[1])
    for t in range(z.shape[0]):
        out[t] = v
        v = np.minimum((1 - pers) + factor[t] * v, H_MAX)
    return out


@cache
def _capped_mean(nu, xi, alpha, gamma, beta, pers) -> float:
    """Mean of the capped variance in units of the uncapped one (about 0.87 at the defaults),
    from 20 million simulated days with a fixed seed; used to restore the configured level."""
    rng = np.random.default_rng(np.random.SeedSequence(POP_SEED + 1))
    total = 0.0
    for _ in range(4):
        v = _garch(_skew_t(rng, nu, xi, (BURN_IN + 5000, 1000)), pers, alpha, gamma, beta)
        total += v[BURN_IN:].mean() / 4
    return float(total)


# ---------------------------------------------------------------------------- market

def _std_t(rng: np.random.Generator, nu: float, size) -> np.ndarray:
    return np.clip(rng.standard_t(nu, size) * math.sqrt((nu - 2) / nu), -Z_MAX, Z_MAX)


def _skew_t(rng: np.random.Generator, nu: float, xi: float, size) -> np.ndarray:
    mean, sd, _, _ = garch_moments(nu, xi)
    mag = np.abs(rng.standard_t(nu, size))
    up = rng.random(size) < xi**2 / (1 + xi**2)
    return np.clip((np.where(up, xi * mag, -mag / xi) - mean) / sd, -Z_MAX, Z_MAX)


def _ar1(e: np.ndarray, phi: float, axis: int) -> np.ndarray:
    """x[t] = phi x[t-1] + sqrt(1-phi^2) e[t]: same variance as e when e is uncorrelated."""
    return lfilter([math.sqrt(1 - phi**2)], [1.0, -phi], e, axis=axis)


def simulate_paths(n_paths: int, n_days: int, n_assets: int, rng: np.random.Generator,
                   params: dict) -> dict:
    """Independent paths as arrays: asset excess (paths, days, assets), market excess and rf
    (paths, days), factors (paths, days, 1 + sectors), sigma (paths, days; daily)."""
    p, uni = params, universe(n_assets, params)
    total = n_days + BURN_IN
    pers = persistence(p)
    if not pers < 1:
        raise ValueError(f"GARCH persistence {pers:.4f} is not below 1")
    var_m = p["mkt_vol"] ** 2 / PPY
    z = _skew_t(rng, p["nu"], p["xi"], (total, n_paths))
    a, g, b = p["garch_alpha"], p["garch_gamma"], p["garch_beta"]
    h = _garch(z, pers, a, g, b) / _capped_mean(p["nu"], p["xi"], a, g, b, pers)
    sigma2 = h * var_m                                    # E[h] = 1
    full_m = (np.sqrt(sigma2) * z).T                      # market innovations (paths, days)
    h = h.T
    scale = np.sqrt(1 - p["vol_common"] + p["vol_common"] * h)
    n_sec = uni["n_sectors"]
    sec = _std_t(rng, p["idio_nu"], (n_paths, total, n_sec))
    idio = _std_t(rng, p["idio_nu"], (n_paths, total, n_assets))
    resid = (sec[:, :, uni["sector"]] * uni["sector_load"] + idio * uni["idio_load"])
    resid *= scale[:, :, None] / math.sqrt(PPY)
    market = _ar1(full_m, p["phi"], 1)[:, BURN_IN:]
    assets = _ar1(full_m[:, :, None] * uni["beta"] + resid, p["phi"], 1)[:, BURN_IN:]
    # sector factors have the size of the sector part of an average asset (zero premium)
    sec_vol = float(np.mean(uni["sector_load"]))
    sectors = _ar1(sec * scale[:, :, None] * (sec_vol / math.sqrt(PPY)), p["phi"], 1)[:, BURN_IN:]
    mu = p["premium_sharpe"] * p["mkt_vol"] / PPY
    market = market + mu
    assets = assets + uni["beta"] * mu
    return {"excess": assets, "market_excess": market, "rf": _rf_paths(n_paths, n_days, rng, p),
            "factors": np.concatenate([market[:, :, None], sectors], axis=2),
            "sigma": np.sqrt(sigma2).T[:, BURN_IN:]}


def _rf_paths(n_paths: int, n_days: int, rng: np.random.Generator, p: dict) -> np.ndarray:
    """Daily T-bill rate, slowly varying inside (0, rf_max) a year."""
    a = 0.5 ** (1 / p["rf_half_life"])
    start = rng.standard_normal(n_paths) * p["rf_scale"]
    shocks = rng.standard_normal((n_paths, n_days)) * p["rf_scale"] * math.sqrt(1 - a**2)
    y, _ = lfilter([1.0], [1.0, -a], shocks, axis=1, zi=(a * start)[:, None])
    return p["rf_max"] / (1 + np.exp(-y)) / PPY


def calendar(n_days: int, start_year: int = 2000) -> pd.DatetimeIndex:
    """Exactly 252 weekdays in every calendar year, so that year tables hold full years."""
    years = math.ceil(n_days / PPY)
    days = [pd.bdate_range(f"{y}-01-01", f"{y}-12-31")[:PPY]
            for y in range(start_year, start_year + years)]
    return pd.DatetimeIndex(np.concatenate(days)[:n_days], name="date")


def simulate_market(n_days: int, n_assets: int, seed, *, params: dict,
                    batch: int | None = None) -> dict:
    """One market: total returns (date x SYN001...), market, T-bill, factors.

    ``params`` comes from :func:`make_params`. With ``batch`` the values are numpy arrays with a
    leading path dimension instead of pandas objects."""
    rng = np.random.default_rng(_fresh(seed))
    raw = simulate_paths(batch or 1, n_days, n_assets, rng, params)
    names, rf = asset_names(n_assets), raw["rf"]
    out = {"returns": raw["excess"] + rf[:, :, None], "excess": raw["excess"],
           "market": raw["market_excess"] + rf, "market_excess": raw["market_excess"], "rf": rf,
           "factors": raw["factors"], "sigma": raw["sigma"], "names": names,
           "betas": universe(n_assets, params)["beta"], "params": dict(params)}
    if batch is not None:
        return out
    idx = calendar(n_days)
    facs = ["MKT"] + [f"SEC{k + 1:02d}" for k in range(raw["factors"].shape[2] - 1)]
    for key in ("returns", "excess"):
        out[key] = pd.DataFrame(out[key][0], index=idx, columns=names)
    for key in ("market", "market_excess", "rf", "sigma"):
        out[key] = pd.Series(out[key][0], index=idx, name=key)
    out["factors"] = pd.DataFrame(out["factors"][0], index=idx, columns=facs)
    out["betas"] = pd.Series(out["betas"], index=names)
    return out


# ---------------------------------------------------------------------------- stylised facts

def stylised_facts(returns: pd.DataFrame | pd.Series, market: pd.Series | None = None) -> dict:
    """Distribution facts of daily returns, the same code for real and simulated data.

    ``per_series``: one row per column. ``corr_*``: mean pairwise correlation inside months, calm
    (lower half of the market's monthly volatility) against stressed (top tenth). ``market``
    defaults to the cross-sectional mean. No strategy, no performance of any rule."""
    frame = returns.to_frame() if isinstance(returns, pd.Series) else returns
    rows = {}
    for name, col in frame.items():
        x = col.dropna()
        a = x.abs()
        eq = (1 + x).cumprod()
        row = {"vol": x.std() * math.sqrt(PPY), "skew": x.skew(), "kurt": x.kurt()}
        row.update({f"ac{k}": x.autocorr(k) for k in (1, 5, 20)})
        row.update({f"abs_ac{k}": a.autocorr(k) for k in (1, 5, 20, 60)})
        row["lev1"] = float(np.corrcoef(x.to_numpy()[:-1], a.to_numpy()[1:])[0, 1])
        row["worst"] = x.min()
        row["maxdd"] = float((eq / np.maximum(eq.cummax(), 1.0) - 1).min())
        rows[name] = row
    out = {"per_series": pd.DataFrame(rows).T}
    mkt = frame.mean(axis=1) if market is None else market.reindex(frame.index)
    month = frame.index.to_period("M") if isinstance(frame.index, pd.DatetimeIndex) \
        else np.arange(len(frame)) // 21
    mvol = mkt.groupby(month).std()
    calm, stress = mvol[mvol <= mvol.quantile(0.5)].index, mvol[mvol >= mvol.quantile(0.9)].index
    out["stress_vol_ratio"] = float(mvol[stress].mean() / mvol[calm].mean())
    if frame.shape[1] > 1:
        iu = np.triu_indices(frame.shape[1], 1)
        per_month = {m: np.nanmean(g.corr().to_numpy()[iu])
                     for m, g in frame.groupby(month) if len(g) >= 15}
        per_month = pd.Series(per_month)
        out["corr_calm"] = float(per_month.reindex(calm).mean())
        out["corr_stress"] = float(per_month.reindex(stress).mean())
        out["corr_full"] = float(np.nanmean(frame.corr().to_numpy()[iu]))
    return out


# ---------------------------------------------------------------------------- strategies

def check_variant(family: str, variant: str) -> None:
    if family not in FAMILIES or variant not in FAMILIES[family]:
        raise ValueError(f"unknown family/variant {family}/{variant}: {FAMILIES}")


def cell_grid(family: str, variant: str) -> list[dict]:
    """The 12 cells, first parameter outermost (4 values x 3 values)."""
    check_variant(family, variant)
    if variant in ("long_flat", "timing"):
        a, b = ("smooth", [1, 10, 42, 84]), ("threshold", [-0.5, 0.0, 0.5])
    elif variant == "long_short":
        a, b = ("smooth", [1, 10, 21, 42]), ("threshold", [-0.25, 0.0, 0.25])
    elif variant in ("top_k", "rotation"):
        a, b = ("half_life", [5, 10, 21, 42]), ("top_frac", [0.1, 0.2, 0.4])
    else:
        a, b = ("lookback", [63, 126, 189, 252]), ("smooth", [1, 21, 63])
    return [{a[0]: x, b[0]: y} for x in a[1] for y in b[1]]


def cell_key(cell: dict) -> str:
    """Column name of a cell, the same key as ``quantdesk.validation.combo_key``."""
    return json.dumps(cell, sort_keys=True)


def _trailing_mean(x: np.ndarray, n: int) -> np.ndarray:
    """Mean of x[t-n+1 .. t] along axis 1; uses fewer values at the very start."""
    c = np.cumsum(x, axis=1)
    out = c.copy()
    out[:, n:] -= c[:, :-n]
    count = np.minimum(np.arange(1, x.shape[1] + 1), n)
    return out / count.reshape((1, -1) + (1,) * (x.ndim - 2))


def raw_noise(n_paths: int, n_days: int, n_assets: int,
              rng: np.random.Generator) -> np.ndarray:
    """White noise (paths, days, assets + 1) behind the latent signals; the last column is the
    component that all assets share."""
    return rng.standard_normal((n_paths, n_days, n_assets + 1))


def _timing_signal(noise: np.ndarray) -> np.ndarray:
    a = 0.5 ** (1 / TIMING_HALF_LIFE)
    mix = (math.sqrt(TIMING_COMMON) * noise[:, :, -1:]
           + math.sqrt(1 - TIMING_COMMON) * noise[:, :, :-1])
    return _ar1(mix, a, 1)


def _smoothed_sd(n: int) -> float:
    """Stationary sd of the n-day mean of the unit-variance timing signal."""
    a = 0.5 ** (1 / TIMING_HALF_LIFE)
    k = np.arange(1, n)
    return math.sqrt(n + 2 * float(((n - k) * a**k).sum())) / n


def top_counts(n_assets: int) -> dict:
    """Assets held by each ``top_frac`` of the rotation grid: three DIFFERENT numbers."""
    out, last = {}, 0
    for frac in (0.1, 0.2, 0.4):
        last = max(round(frac * n_assets), last + 1)
        out[frac] = last
    if last >= n_assets:
        raise ValueError("a rotation grid needs at least 4 assets")
    return out


def family_weights(family: str, variant: str, excess: np.ndarray | None,
                   noise: np.ndarray | None) -> np.ndarray:
    """Target weights (paths, cells, days, assets), row t from data through the close of t.

    ``excess`` (paths, days, assets) is used by ``price_rules`` only, ``noise`` (from
    :func:`raw_noise`) by the others only: no family can mix them by accident."""
    cells = cell_grid(family, variant)
    base = excess if family == "price_rules" else noise[:, :, :-1]
    n_paths, n_days, n = base.shape
    out = np.empty((n_paths, len(cells), n_days, n))
    if family == "price_rules":
        logp = np.cumsum(np.log1p(excess), axis=1)
        short = variant.endswith("_ls")
        raw = {}
        for i, cell in enumerate(cells):
            look = cell["lookback"]
            if look not in raw:
                if variant.startswith("tsmom"):
                    diff = np.zeros_like(logp)
                    diff[:, look:] = logp[:, look:] - logp[:, :-look]
                else:
                    price = np.exp(logp)
                    diff = price - _trailing_mean(price, look)
                    diff[:, :look] = 0.0
                sig = np.where(diff > 0, 1.0, -1.0 if short else 0.0)
                sig[:, :look] = 0.0                      # not enough history yet: flat
                raw[look] = sig
            out[:, i] = _trailing_mean(raw[look], cell["smooth"]) / n
    elif variant in ("top_k", "rotation"):
        scores, held = {}, (np.arange(n_days) // ROTATION_EVERY) * ROTATION_EVERY
        counts = top_counts(n)
        for i, cell in enumerate(cells):
            h = cell["half_life"]
            if h not in scores:
                x = _ar1(noise[:, :, :-1], 0.5 ** (1 / h), 1)[:, held]     # last rebalance day
                scores[h] = np.argsort(np.argsort(-x, axis=2), axis=2)     # 0 = best
            k = counts[cell["top_frac"]]
            out[:, i] = (scores[h] < k) / k
    else:
        u = _timing_signal(noise)
        short = variant == "long_short"
        smooth = {}
        for i, cell in enumerate(cells):
            m = cell["smooth"]
            if m not in smooth:
                smooth[m] = _trailing_mean(u, m) / _smoothed_sd(m)
            on = smooth[m] > cell["threshold"]
            out[:, i] = np.where(on, 1.0, -1.0 if short else 0.0) / n
    return out


def _shift(x: np.ndarray, k: int, axis: int) -> np.ndarray:
    if k == 0:
        return x
    out = np.zeros_like(x)
    src = [slice(None)] * x.ndim
    dst = [slice(None)] * x.ndim
    src[axis], dst[axis] = slice(None, -k), slice(k, None)
    out[tuple(dst)] = x[tuple(src)]
    return out


#: an excess return smaller than this is rounding noise of a book that sat in T-bills (as
#: ``engine.FLAT``); left in, a flat year has a tiny volatility and a rolling rule sees it
FLAT = 1e-13


def _excess(net: np.ndarray, rate: np.ndarray) -> np.ndarray:
    diff = net - rate
    return np.where(np.abs(diff) < FLAT, 0.0, diff)


def fast_returns(weights: np.ndarray, returns: np.ndarray, bps, lag: int = 1, *,
                 rf: np.ndarray, borrow_bps=50.0, financing_spread: float = 0.025) -> dict:
    """Daily results of many weight paths at once: weights (..., days, instruments).

    ``returns`` are total returns (broadcast against weights), ``rf`` the daily T-bill rate
    (broadcast against the output, shape (..., days)), ``bps`` per side, scalar or per instrument.
    Row t is filled at the close of t+lag, so day d earns ``weights[d-1-lag] * returns[d]``. At
    the close of d the drifted weight ``held (1+r) / (1+pre)`` is traded to ``weights[d-lag]``.
    Cash, financing, borrow, drift and costs follow engine.py, so the result equals
    ``engine.run_weights`` (to rounding) for a signal with a row on EVERY date. LIMIT: it cannot
    express "no trade, let it drift": a forward-filled row is traded back to target and pays
    for it, unlike a signal that leaves the row out."""
    w = np.asarray(weights, dtype=float)
    if lag < 0:
        raise ValueError("lag must be >= 0")
    if np.isnan(w).any():
        raise ValueError("weights contain NaN: forward-fill 'no trade' rows first")
    r = np.asarray(returns, dtype=float)
    rate = np.asarray(rf, dtype=float)
    filled = _shift(w, lag, -2)
    held = _shift(filled, 1, -2)
    gross = np.einsum("...tn,...tn->...t", held, np.broadcast_to(r, held.shape))
    long = np.maximum(held, 0).sum(-1)
    short = long - held.sum(-1)
    cash_income = np.maximum(0.0, 1 - long) * rate
    financing = np.maximum(0.0, long - 1) * (rate + financing_spread / PPY)
    borrow = np.maximum(-held, 0) @ np.broadcast_to(np.asarray(borrow_bps, float), w.shape[-1:])
    borrow = borrow / 1e4 / PPY
    pre = gross + cash_income - financing - borrow
    drifted = held * (1 + r) / (1 + pre)[..., None]
    trade = np.abs(filled - drifted)
    cost = trade @ np.broadcast_to(np.asarray(bps, float), w.shape[-1:]) / 1e4
    net = (1 + pre) * (1 - cost) - 1
    net_2x = (1 + pre) * (1 - 2 * cost) - 1
    edge = gross - held.sum(-1) * rate          # position x excess return: what skill would earn
    return {"net": net, "net_2x": net_2x, "excess": _excess(net, rate),
            "excess_2x": _excess(net_2x, rate), "edge": edge, "cost": cost, "borrow": borrow,
            "financing": financing, "turnover": trade.sum(-1), "exposure": long + short,
            "short": short}


# ---------------------------------------------------------------------------- truth

def _world(family: str, params: dict) -> dict:
    """The market a family lives in: no premium, except ``beta_only``; price rules see returns
    without autocorrelation (martingale differences)."""
    p = dict(params)
    if family != "beta_only":
        p["premium_sharpe"] = 0.0
    if family == "price_rules":
        p["phi"] = 0.0
    return p


def _draw(family: str, n_paths: int, n_days: int, n_assets: int, rng_market, rng_signal,
          world: dict):
    total = n_days + WARMUP
    mkt = simulate_paths(n_paths, total, n_assets, rng_market, world)
    noise = None if family == "price_rules" else raw_noise(n_paths, total, n_assets, rng_signal)
    return mkt, noise


def _sample(family: str, variant: str, n_paths: int, n_days: int, n_assets: int,
            rng_market, rng_signal, world: dict, bps: float, borrow_bps: float, lag: int) -> dict:
    """Paths, weights and returns including WARMUP days, which are then cut off."""
    mkt, noise = _draw(family, n_paths, n_days, n_assets, rng_market, rng_signal, world)
    w = family_weights(family, variant, mkt["excess"], noise)
    rf = mkt["rf"][:, None, :]
    res = fast_returns(w, mkt["excess"][:, None] + rf[..., None], bps, lag, rf=rf,
                       borrow_bps=borrow_bps)
    cut = {k: v[:, :, WARMUP:] for k, v in res.items()}
    cut["held"] = _shift(w, lag + 1, -2)[:, :, WARMUP:]
    market = {k: mkt[k][:, WARMUP:] for k in ("excess", "market_excess", "rf", "factors")}
    return {**cut, **{f"mkt_{k}": v for k, v in market.items()}}


@lru_cache(maxsize=64)
def _population(family, variant, n_assets, world_items, bps, borrow_bps, lag, n_paths, n_days):
    world = dict(world_items)
    seeds = np.random.SeedSequence([POP_SEED, list(FAMILIES).index(family),
                                    FAMILIES[family].index(variant)]).spawn(2)
    rng_m, rng_s = (np.random.default_rng(s) for s in seeds)
    asset_beta = universe(n_assets, world)["beta"]
    drift = asset_beta * world["premium_sharpe"] * world["mkt_vol"] / PPY
    acc: dict = {}
    count, done = 0, 0
    while done < n_paths:
        k = min(20, n_paths - done)
        s = _sample(family, variant, k, n_days, n_assets, rng_m, rng_s, world, bps,
                    borrow_bps, lag)
        x = np.concatenate([s["excess"], s["excess"].mean(1, keepdims=True)], axis=1)
        drag = s["edge"] - s["excess"]
        drag = np.concatenate([drag, drag.mean(1, keepdims=True)], axis=1)
        mean_edge = s["held"] @ drift
        mean_edge = np.concatenate([mean_edge, mean_edge.mean(1, keepdims=True)], axis=1)
        exposure_beta = s["held"] @ asset_beta
        exposure_beta = np.concatenate(
            [exposure_beta, exposure_beta.mean(1, keepdims=True)], axis=1)
        m = s["mkt_market_excess"][:, None, :]
        for key, val in (("x", x), ("xx", x * x), ("xm", x * m), ("drag", drag),
                         ("edge", mean_edge), ("beta_w", exposure_beta), ("m", m),
                         ("mm", m * m)):
            acc[key] = acc.get(key, 0) + val.sum(axis=(0, 2))
        count += k * n_days
        done += k
    mean = acc["x"] / count
    m_mean = world["premium_sharpe"] * world["mkt_vol"] / PPY
    m_var = world["mkt_vol"] ** 2 / PPY
    sample_m = acc["m"] / count
    sample_m_var = acc["mm"] / count - sample_m**2
    if family == "price_rules":    # positions depend on volatility: only a regression will do
        beta = (acc["xm"] / count - mean * sample_m) / sample_m_var
    else:                          # positions independent of returns: exposure x asset beta
        beta = acc["beta_w"] / count
    # control variate: the market variance is known exactly and the cells' variance moves with
    # it, which removes most of the luck in the volatility state of the long simulation
    var = (acc["xx"] / count - mean**2) * (m_var / sample_m_var)
    out = {"gross_mean": acc["edge"] / count, "cost_mean": acc["drag"] / count,
           "vol": np.sqrt(var), "beta": beta, "market_mean": m_mean,
           "market_vol": math.sqrt(m_var)}
    for v in out.values():
        if isinstance(v, np.ndarray):
            v.setflags(write=False)
    return out


def population(family: str, variant: str, n_assets: int, *, params: dict, bps: float,
               borrow_bps: float = 50.0, lag: int = 1, n_paths: int = POP_PATHS,
               n_days: int = POP_DAYS) -> dict:
    """Population moments per day of the 12 cells and, as a 13th entry, of the grid average.

    ``gross_mean`` is exact (0 without a premium, else the simulated exposure times beta times
    premium); ``cost_mean``, ``vol`` and ``beta`` come from n_paths x n_days days that are
    independent of every candidate. The mean excess return is ``gross_mean - cost_mean``.
    A SAMPLE Sharpe is not centred on the population value. With no edge it averages about
    +0.04 (long-biased rules) or -0.04 (momentum) over 5 years, below 0.02 over 15; planted
    Sharpes of 0.5 to 1 average 5 to 15% above the truth over 10 years (volatility clusters,
    so most samples are calmer than the average one). The mean RETURN is unbiased."""
    check_variant(family, variant)
    world = _world(family, params)
    return _population(family, variant, n_assets, tuple(sorted(world.items())), float(bps),
                       float(borrow_bps), int(lag), int(n_paths), int(n_days))


def target_sharpes(target_sharpe: float, shape: str, grid_shape=(4, 3),
                   best_cell=(0, 0)) -> np.ndarray:
    """True Sharpe of every cell. ``plateau``: all equal. ``hill``: linear fall (grid steps) from
    ``best_cell`` to one third of the target at the farthest corner."""
    i, j = np.indices(grid_shape)
    if shape == "plateau":
        return np.full(i.size, float(target_sharpe))
    if shape != "hill":
        raise ValueError("shape must be 'plateau' or 'hill'")
    dist = np.abs(i - best_cell[0]) + np.abs(j - best_cell[1])
    return (target_sharpe * (1 - 2 / 3 * dist / dist.max())).ravel()


def plant_sharpe(cells_net, cost_mean, target_sharpe: float, *, pop_vol, gross_mean,
                 shape: str = "plateau", grid_shape=(4, 3), best_cell=(0, 0), ppy: int = PPY):
    """Add a constant daily drift so that the POPULATION net Sharpe of each cell is its target.

    ``cells_net``: daily excess returns net of costs, last axis = cells. ``cost_mean``,
    ``pop_vol``, ``gross_mean``: population values per cell and per day (:func:`population`),
    never estimates from ``cells_net``. (A drift fitted to the sample would force every sample
    Sharpe to the target, leaving no sampling error: power would look like 0 or 100%.)
    Returns (shifted returns, {"drift": per day, "true_sharpe": per cell, ...})."""
    pop_vol = np.asarray(pop_vol, float)
    s = target_sharpes(target_sharpe, shape, grid_shape, best_cell)
    drift = s * pop_vol / math.sqrt(ppy) - (np.asarray(gross_mean, float)
                                            - np.asarray(cost_mean, float))
    info = {"drift": drift, "true_sharpe": s, "true_sharpe_mean": float(s.mean()), "shape": shape}
    return cells_net + drift, info


def plant_diversifier(cells_net, market_noise, cost_mean, target_sharpe: float, corr: float, *,
                      pop_vol, pop_beta, market_vol: float, gross_mean, shape: str = "plateau",
                      grid_shape=(4, 3), best_cell=(0, 0), ppy: int = PPY):
    """Plant an edge in a strategy with a chosen population correlation ``corr`` to the market.

    Each cell keeps its part that is independent of the market, gets ``b`` times the market's
    ZERO-MEAN part ``market_noise`` (days,) such that the correlation is ``corr``, and then the
    drift that gives the target net Sharpe. The premium of the benchmark therefore adds nothing
    by itself: the diversifier's mean is fully set by the target."""
    if not -1 < corr < 1:
        raise ValueError("corr must lie inside (-1, 1)")
    pop_vol, pop_beta = np.asarray(pop_vol, float), np.asarray(pop_beta, float)
    resid = np.sqrt(np.maximum(pop_vol**2 - (pop_beta * market_vol) ** 2, 0.0))
    b = corr / math.sqrt(1 - corr**2) * resid / market_vol
    vol = resid / math.sqrt(1 - corr**2)
    m = np.asarray(market_noise, float)[..., None]
    mixed = cells_net + m * (b - pop_beta)
    s = target_sharpes(target_sharpe, shape, grid_shape, best_cell)
    drift = s * vol / math.sqrt(ppy) - (np.asarray(gross_mean, float)
                                        - np.asarray(cost_mean, float))
    info = {"drift": drift, "true_sharpe": s, "true_sharpe_mean": float(s.mean()), "shape": shape,
            "vol": vol, "beta": b, "corr": corr}
    return mixed + drift, info


# ---------------------------------------------------------------------------- candidates

@dataclass
class Segment:
    """One stretch of history of a candidate. All frames are daily, date x cell or x name."""
    excess: pd.DataFrame          # net of costs, minus T-bill: the headline
    excess_2x: pd.DataFrame       # double trading cost
    net: pd.DataFrame             # total net return (excess + rf)
    turnover: pd.DataFrame
    exposure: pd.DataFrame        # sum |weight| held during the day
    market_excess: pd.Series      # the benchmark (SPY stand-in)
    factors: pd.DataFrame         # market and sector factors, excess
    assets: pd.DataFrame          # total returns of the instruments
    rf: pd.Series


@dataclass
class Candidate:
    family: str
    variant: str
    seed_key: tuple
    cells: list
    dev: Segment
    locked: Segment
    replication: Segment
    truth: dict                   # population values, see make_candidate
    settings: dict


def _fresh(seed) -> np.random.SeedSequence:
    """A new SeedSequence equal to ``seed``: spawning from it does not alter the caller's."""
    if isinstance(seed, np.random.SeedSequence):
        return np.random.SeedSequence(seed.entropy, spawn_key=seed.spawn_key)
    return np.random.SeedSequence(seed)


def candidate_seeds(master_seed: int, n: int) -> list[np.random.SeedSequence]:
    """n independent seeds (SeedSequence.spawn) for n independent candidates."""
    return np.random.SeedSequence(master_seed).spawn(n)


def _root(seed, family: str) -> np.random.SeedSequence:
    base = _fresh(seed)
    return np.random.SeedSequence(
        base.entropy, spawn_key=(*base.spawn_key, list(FAMILIES).index(family)))


def segment_seeds(seed, family: str) -> list:
    """The candidate's seeds: (variant pick, development, locked, replication)."""
    return _root(seed, family).spawn(4)


def replay(family: str, n_days: int, n_assets: int, seed, world: dict):
    """Market and latent noise behind one segment of a candidate, warm-up days included: what a
    signal needs to run that segment through engine.py. ``seed`` from :func:`segment_seeds`,
    ``world`` = ``candidate.settings["params"]``. Returns (market arrays, noise), path 0 only."""
    rng_m, rng_s = (np.random.default_rng(s) for s in _fresh(seed).spawn(2))
    return _draw(family, 1, n_days, n_assets, rng_m, rng_s, world)


def _segment(family, variant, n_days, n_assets, seed, world, settings, plant, start_year):
    rng_m, rng_s = (np.random.default_rng(s) for s in seed.spawn(2))
    s = _sample(family, variant, 1, n_days, n_assets, rng_m, rng_s, world, settings["bps"],
                settings["borrow_bps"], settings["lag"])
    keys = [cell_key(c) for c in cell_grid(family, variant)]
    idx = calendar(n_days, start_year)
    excess, excess_2x = s["excess"][0].T, s["excess_2x"][0].T
    market = s["mkt_market_excess"][0]
    rf = s["mkt_rf"][0]
    if plant is not None:
        how, kwargs = plant
        if how == "diversifier":
            mu = settings["bench_mu"]
            excess = plant_diversifier(excess, market, **kwargs)[0]
            excess_2x = plant_diversifier(excess_2x, market, **kwargs)[0]
            market = market + mu
        else:
            excess = plant_sharpe(excess, **kwargs)[0]
            excess_2x = plant_sharpe(excess_2x, **kwargs)[0]

    def frame(x, cols=keys):
        return pd.DataFrame(x, index=idx, columns=cols)

    factors = s["mkt_factors"][0].copy()
    factors[:, 0] = market
    facs = ["MKT"] + [f"SEC{k + 1:02d}" for k in range(factors.shape[1] - 1)]
    return Segment(
        excess=frame(excess), excess_2x=frame(excess_2x), net=frame(excess + rf[:, None]),
        turnover=frame(s["turnover"][0].T), exposure=frame(s["exposure"][0].T),
        market_excess=pd.Series(market, index=idx, name="market_excess"),
        factors=frame(factors, facs),
        assets=frame(s["mkt_excess"][0] + rf[:, None], asset_names(n_assets)),
        rf=pd.Series(rf, index=idx, name="rf"))


def make_candidate(seed, family: str, years_dev: int, years_locked: int = 4,
                   years_replication: int = 15, true_sharpe: float | None = 0.0, *,
                   variant: str | None = None, shape: str = "plateau", n_assets: int = 10,
                   bps: float = 5.0, borrow_bps: float = 50.0, lag: int = 1,
                   diversifier_corr: float | None = None, params: dict | None = None,
                   pop_paths: int = POP_PATHS) -> Candidate:
    """A rule with 12 cells on three independent samples of one true process.

    ``true_sharpe`` is the TRUE net annual Sharpe of each cell (``hill``: of the best cell).
    ``None`` plants nothing: the raw rule, whose true net Sharpe is its cost drag (below zero
    for the no-edge families, positive from beta for ``beta_only``). ``0.0`` is the harshest
    fair null: the rule earns back its costs exactly. ``diversifier_corr`` plants a diversifier
    with that correlation to a benchmark with premium ``params["premium_sharpe"]``.
    ``variant=None`` takes one from the seed and records it. The segments are independent
    draws (locked follows dev on the calendar only).

    ``truth`` (annual units): ``sharpe``, ``vol``, ``alpha``, ``beta`` per cell (index = key),
    ``sharpe_mean`` over cells, and ``average_*`` for the grid-average account, whose true
    Sharpe is HIGHER than the mean cell's because the cells diversify each other."""
    if family not in FAMILIES:
        raise ValueError(f"family must be one of {list(FAMILIES)}")
    root = _root(seed, family)
    pick, dev_s, lock_s, rep_s = segment_seeds(seed, family)
    if variant is None:
        options = FAMILIES[family]
        variant = options[int(np.random.default_rng(pick).integers(len(options)))]
    check_variant(family, variant)
    params = make_params() if params is None else make_params(**params)
    world = _world(family, params)
    if diversifier_corr is not None:
        if family == "beta_only" or true_sharpe is None:
            raise ValueError("a diversifier needs a no-edge family and a number for true_sharpe")
    bench_mu = params["premium_sharpe"] * params["mkt_vol"] / PPY
    pop = population(family, variant, n_assets, params=params, bps=bps, borrow_bps=borrow_bps,
                     lag=lag, n_paths=pop_paths)
    plant, truth = _truth(pop, true_sharpe, shape, diversifier_corr, bench_mu)
    keys = [cell_key(c) for c in cell_grid(family, variant)]
    for k in ("sharpe", "vol", "alpha", "beta"):
        truth[k] = pd.Series(truth[k], index=keys)
    settings = {"bps": bps, "borrow_bps": borrow_bps, "lag": lag, "n_assets": n_assets,
                "true_sharpe": true_sharpe, "shape": shape, "diversifier_corr": diversifier_corr,
                "params": world, "bench_mu": bench_mu, "warmup_days": WARMUP}
    segs = []
    for years, ss, start in ((years_dev, dev_s, 2000), (years_locked, lock_s, 2000 + years_dev),
                             (years_replication, rep_s, 2000 - years_replication)):
        segs.append(_segment(family, variant, years * PPY, n_assets, ss, world, settings, plant,
                             start))
    return Candidate(family, variant, (root.entropy, root.spawn_key), cell_grid(family, variant),
                     *segs, truth=truth, settings=settings)


def _truth(pop: dict, true_sharpe, shape: str, corr, bench_mu: float):
    """What to add to the returns and the population values that result (cells, then average)."""
    n = 12
    mean = pop["gross_mean"][:n] - pop["cost_mean"][:n]
    vol, beta = pop["vol"][:n], pop["beta"][:n]
    m_vol, m_mean = pop["market_vol"], pop["market_mean"]
    plant = None
    drift = np.zeros(n)
    avg_vol, avg_beta = pop["vol"][n], pop["beta"][n]
    if true_sharpe is not None:
        common = {"cost_mean": pop["cost_mean"][:n], "target_sharpe": true_sharpe,
                  "gross_mean": pop["gross_mean"][:n], "shape": shape, "pop_vol": vol}
        if corr is None:
            plant = ("drift", common)
            drift = plant_sharpe(np.zeros(n), **common)[1]["drift"]
        else:
            plant = ("diversifier", {**common, "corr": corr, "pop_beta": beta,
                                     "market_vol": m_vol})
            info = plant_diversifier(np.zeros((1, n)), np.zeros(1), **plant[1])[1]
            drift, m_mean = info["drift"], bench_mu
            avg_resid2 = max(avg_vol**2 - (avg_beta * m_vol) ** 2, 0.0)
            avg_beta = float(info["beta"].mean())
            avg_vol = math.sqrt(avg_resid2 + (avg_beta * m_vol) ** 2)
            vol, beta = info["vol"], info["beta"]
    mean = mean + drift
    avg_mean = pop["gross_mean"][n] - pop["cost_mean"][n] + drift.mean()
    ann = math.sqrt(PPY)
    truth = {"sharpe": mean / vol * ann, "vol": vol * ann,
             "alpha": (mean - beta * m_mean) * PPY, "beta": beta,
             "average_sharpe": float(avg_mean / avg_vol * ann),
             "average_vol": float(avg_vol * ann), "average_beta": float(avg_beta),
             "average_alpha": float((avg_mean - avg_beta * m_mean) * PPY),
             "cost_annual": float(pop["cost_mean"][:n].mean() * PPY),
             "market_sharpe": float(m_mean / m_vol * ann)}
    truth["sharpe_mean"] = float(truth["sharpe"].mean())
    return plant, truth
