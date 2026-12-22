"""The two-variable statistics of ``pairs_vecm`` for many pairs at once, numpy only.

Each function reproduces one statsmodels call (proof: ``verify_stats.py``):

``adf``          ``adfuller(x, maxlag=..., regression="c", autolag="BIC")``
``var_bic``      ``VAR(xy).select_order(maxlags=...)``, trend "c", the BIC of every order
``reduced_rank`` ``coint_johansen`` / ``VECM(xy, k_ar_diff=k, coint_rank=1, ...).fit()``

A *window* is an array ``values`` (days x series) of log prices without gaps; ``pairs`` is an
array (P x 2) of column numbers, the first is x, the second y. Call once per group (sector): the
cost grows with the square of the number of series in the call.

How it is fast. All cross products of one group come from one matrix product per sample
(``pair_moments``), and each pair's small matrix is cut out of it. The regressions are solved
by a batched Cholesky factorisation with the regressors in the order of the lags, so that one
factorisation gives every lag order. Levels enter once, as the level of t-1, and everything else
as differences: that keeps the matrices well conditioned. With ``Lb``, ``Lc`` the blocks of that
factor and ``Q = Lc^-1 Lb``, the squared canonical correlations are ``mu / (1 + mu)`` with ``mu``
the eigenvalues of ``Q'Q``, so the trace statistic is ``T sum log(1 + mu)`` without any
subtraction of nearly equal numbers.

A series or pair whose moment matrix is singular (a flat price, two identical series) gets NaN
everywhere; every filter of the rule is false for NaN.
"""

from __future__ import annotations

import math

import numpy as np

# MacKinnon (1994) response surface of the Dickey-Fuller distribution, one series, constant: the
# numbers of ``statsmodels.tsa.adfvalues`` (tau_max_c, tau_min_c, tau_star_c, tau_c_smallp,
# tau_c_largep, each at N = 1).
TAU_MAX, TAU_MIN, TAU_STAR = 2.74, -18.83, -1.61
TAU_SMALL_P = (2.1659, 1.4412, 3.8269e-2)
TAU_LARGE_P = (1.7339, 9.3202e-1, -1.2745e-1, -1.0368e-2)

#: a Cholesky pivot below this share of its diagonal element is rounding noise: singular
SINGULAR = 1e-13

_erfc = np.frompyfunc(math.erfc, 1, 1)


# ------------------------------------------------------------------------------ distributions
def erfc(x) -> np.ndarray:
    return np.asarray(_erfc(np.asarray(x, dtype=float)), dtype=float)


def normal_cdf(x) -> np.ndarray:
    return 0.5 * erfc(-np.asarray(x, dtype=float) / math.sqrt(2.0))


def two_sided_p(t) -> np.ndarray:
    """2 (1 - Phi(|t|)), the p-value of statsmodels' VECM."""
    return erfc(np.abs(np.asarray(t, dtype=float)) / math.sqrt(2.0))


def mackinnon_p(stat) -> np.ndarray:
    """MacKinnon's approximate p-value of an ADF statistic with constant (``mackinnonp``)."""
    s = np.asarray(stat, dtype=float)
    small = np.polyval(TAU_SMALL_P[::-1], s)
    large = np.polyval(TAU_LARGE_P[::-1], s)
    p = normal_cdf(np.where(s <= TAU_STAR, small, large))
    p = np.where(s > TAU_MAX, 1.0, np.where(s < TAU_MIN, 0.0, p))
    return np.where(np.isnan(s), np.nan, p)


# ------------------------------------------------------------------------------ helpers
def _window(values) -> np.ndarray:
    y = np.asarray(values, dtype=float)
    if y.ndim == 1:
        y = y[:, None]
    if y.ndim != 2 or not np.isfinite(y).all():
        raise ValueError("a window is days x series of finite numbers")
    return y


def _pairs(pairs, n_series: int) -> np.ndarray:
    p = np.asarray(pairs, dtype=np.intp).reshape(-1, 2)
    if len(p) and (p.min() < 0 or p.max() >= n_series):
        raise ValueError("pairs are column numbers of the window")
    return p


def cholesky(m: np.ndarray) -> np.ndarray:
    """Lower Cholesky factors of a stack (N x d x d); NaN where a matrix is singular."""
    try:
        low = np.linalg.cholesky(m)
    except np.linalg.LinAlgError:
        low = np.full(m.shape, np.nan)
        for i in range(len(m)):
            try:
                low[i] = np.linalg.cholesky(m[i])
            except np.linalg.LinAlgError:
                pass
    pivot = np.diagonal(low, axis1=1, axis2=2) ** 2
    scale = np.diagonal(m, axis1=1, axis2=2)
    with np.errstate(invalid="ignore"):
        low[~(pivot > SINGULAR * scale).all(axis=1)] = np.nan
    return low


# ------------------------------------------------------------------------------ ADF
def default_adf_maxlag(n: int) -> int:
    """The ``maxlag`` of ``adfuller`` when none is given (constant only)."""
    return min(n // 2 - 2, int(np.ceil(12.0 * np.power(n / 100.0, 1 / 4.0))))


def _adf_factor(y: np.ndarray, dy: np.ndarray, lags: int, level_last: bool) -> tuple:
    """Cholesky factor per series of the centred moments of the ADF regression with ``lags``
    lagged differences on its own sample t = lags+1 .. n-1, and the number of observations."""
    n = len(y)
    level = y[lags : n - 1]
    lagged = [dy[lags - j : n - 1 - j] for j in range(1, lags + 1)]
    columns = [*lagged, level] if level_last else [level, *lagged]
    x = np.stack([*columns, dy[lags : n - 1]], axis=0).transpose(2, 1, 0)   # series x t x term
    x = x - x.mean(axis=1, keepdims=True)
    return cholesky(x.transpose(0, 2, 1) @ x), n - 1 - lags


def adf(values, maxlag: int | None = 10) -> dict[str, np.ndarray]:
    """ADF test with constant of every column, lags by BIC: ``statistic``, ``lag``, ``pvalue``.

    As ``adfuller``: the lag is chosen on the common sample of ``maxlag``, the statistic is
    then computed on the full sample of the chosen lag. ``maxlag=None``: statsmodels' default.
    """
    y = _window(values)
    n, m = y.shape
    maxlag = default_adf_maxlag(n) if maxlag is None else int(maxlag)
    if not 0 <= maxlag <= n // 2 - 2:
        raise ValueError(f"maxlag {maxlag} does not fit a window of {n} days")
    dy = np.diff(y, axis=0)

    low, obs = _adf_factor(y, dy, maxlag, level_last=False)
    row = low[:, -1, :] ** 2                              # the dependent's row of the factor
    ssr = np.cumsum(row[:, ::-1], axis=1)[:, ::-1][:, 1:]     # column l: after level + l lags
    with np.errstate(invalid="ignore", divide="ignore"):
        bic = obs * np.log(ssr / obs) + np.log(obs) * (np.arange(maxlag + 1) + 2)
    lag = np.argmin(np.where(np.isnan(bic), np.inf, bic), axis=1)

    statistic = np.full(m, np.nan)
    for chosen in np.unique(lag):
        which = np.flatnonzero(lag == chosen)
        low, obs = _adf_factor(y[:, which], dy[:, which], int(chosen), level_last=True)
        with np.errstate(invalid="ignore", divide="ignore"):
            statistic[which] = (low[:, -1, -2] * math.sqrt(obs - chosen - 2) / low[:, -1, -1])
    return {"statistic": statistic, "lag": lag, "pvalue": mackinnon_p(statistic)}


# ------------------------------------------------------------------------------ pair moments
def pair_moments(values, pairs, terms, first: int, constant: bool = True) -> tuple:
    """Cross-product matrix of every pair over the days t = ``first`` .. n-1.

    ``terms``: list of ``("level", j)`` (the price of t-j) and ``("diff", j)`` (the change into
    t-j). Each term is a block of two (x, then y). ``constant``: the columns are centred over
    the sample, which is the same as a constant in every regression. Returns (P x 2b x 2b, T).
    """
    y = _window(values)
    p = _pairs(pairs, y.shape[1])
    used, local = np.unique(p, return_inverse=True)
    local = local.reshape(-1, 2)
    y = y[:, used]
    rows = np.arange(first, len(y))
    if not len(rows) or first < max(lag + (kind == "diff") for kind, lag in terms):
        raise ValueError(f"the sample from day {first} has no room for these lags")
    blocks = []
    for kind, lag in terms:
        if kind == "level":
            blocks.append(y[rows - lag])
        elif kind == "diff":
            blocks.append(y[rows - lag] - y[rows - lag - 1])
        else:
            raise ValueError(f"unknown term {kind!r}")
    x = np.concatenate(blocks, axis=1)
    if constant:
        x = x - x.mean(axis=0)
    full = x.T @ x
    index = (np.arange(len(terms))[None, :, None] * len(used) + local[:, None, :])
    index = index.reshape(len(p), 2 * len(terms))
    return full[index[:, :, None], index[:, None, :]], len(rows)


# ------------------------------------------------------------------------------ VAR order
def var_bic(values, pairs, maxlags: int = 10) -> np.ndarray:
    """BIC of the VAR with constant in levels, P x (maxlags+1): column p is order p.

    All orders on the sample t = maxlags .. n-1, as ``select_order``. Order 0 (constant only)
    is there because statsmodels has it; the rule starts at 1.
    """
    terms = [("level", 1), *[("diff", j) for j in range(1, maxlags)], ("diff", 0)]
    moments, obs = pair_moments(values, pairs, terms, first=maxlags)
    low = cholesky(moments)
    tail = low[:, -2:, :]                               # the two dependents
    squares = np.stack([tail[:, 0] ** 2, tail[:, 0] * tail[:, 1], tail[:, 1] ** 2], axis=1)
    rest = np.cumsum(squares[:, :, ::-1], axis=2)[:, :, ::-1]
    cross = np.empty((len(low), 3, maxlags + 1))
    cross[:, :, 1:] = rest[:, :, 2 : 2 * maxlags + 1 : 2]     # p uses the first 2p columns
    # order 0: the price of t is level of t-1 plus the change into t
    level, change = slice(0, 2), slice(2 * maxlags, 2 * maxlags + 2)
    zero = (moments[:, level, level] + moments[:, level, change]
            + moments[:, change, level] + moments[:, change, change])
    cross[:, :, 0] = np.stack([zero[:, 0, 0], zero[:, 0, 1], zero[:, 1, 1]], axis=1)
    cross[np.isnan(low[:, 0, 0])] = np.nan
    with np.errstate(invalid="ignore", divide="ignore"):
        logdet = np.log(cross[:, 0] * cross[:, 2] - cross[:, 1] ** 2) - 2 * math.log(obs)
    return logdet + math.log(obs) / obs * (4 * np.arange(maxlags + 1) + 2)


def var_order(bic: np.ndarray, min_order: int = 1) -> np.ndarray:
    """The order with the lowest BIC among ``min_order`` and above (ties: the lower order).
    ``min_order=0`` is what ``select_order(...).bic`` returns. A singular pair gets -1."""
    rest = bic[:, min_order:]
    order = np.argmin(np.where(np.isnan(rest), np.inf, rest), axis=1) + min_order
    return np.where(np.isnan(rest).all(axis=1), -1, order)


# ------------------------------------------------------------------------------ Johansen, VECM
def _reduced_rank_one(values, pairs, k: int, constant: bool, same_day: bool) -> dict:
    """``reduced_rank`` for pairs that share the number ``k`` of lagged differences."""
    level = ("level", 0 if same_day else 1)
    terms = [*[("diff", j) for j in range(1, k + 1)], level, ("diff", 0)]
    moments, obs = pair_moments(values, pairs, terms, first=k + 1, constant=constant)
    low = cholesky(moments)
    la, lb, lc = low[:, -4:-2, -4:-2], low[:, -2:, -4:-2], low[:, -2:, -2:]
    with np.errstate(invalid="ignore", divide="ignore"):
        q0 = lb[:, 0] / lc[:, 0, 0, None]                             # rows of Lc^-1 Lb
        q1 = (lb[:, 1] - lc[:, 1, 0, None] * q0) / lc[:, 1, 1, None]
        g11 = q0[:, 0] ** 2 + q1[:, 0] ** 2
        g22 = q0[:, 1] ** 2 + q1[:, 1] ** 2
        g12 = q0[:, 0] * q0[:, 1] + q1[:, 0] * q1[:, 1]
        mu1 = 0.5 * (g11 + g22 + np.hypot(g11 - g22, 2 * g12))
        mu2 = (q0[:, 0] * q1[:, 1] - q0[:, 1] * q1[:, 0]) ** 2 / mu1
        trace = obs * np.stack([np.log1p(mu1) + np.log1p(mu2), np.log1p(mu2)], axis=1)

        # eigenvector of the larger eigenvalue, from the row that does not cancel
        first = g11 >= g22
        v1 = np.where(first, mu1 - g22, g12)
        v2 = np.where(first, g12, mu1 - g11)
        norm = np.hypot(v1, v2)
        v1, v2 = v1 / norm, v2 / norm
        raw_y = v2 / la[:, 1, 1]                                      # solve La' raw = v
        raw_x = (v1 - la[:, 1, 0] * raw_y) / la[:, 0, 0]
        beta2 = raw_y / raw_x
        alpha = (lb[:, :, 0] * v1[:, None] + lb[:, :, 1] * v2[:, None]) * raw_x[:, None]
        other = lb[:, :, 1] * v1[:, None] - lb[:, :, 0] * v2[:, None]   # Lb v-perpendicular
        variance = np.stack([lc[:, 0, 0] ** 2 + other[:, 0] ** 2,
                             lc[:, 1, 0] ** 2 + lc[:, 1, 1] ** 2 + other[:, 1] ** 2],
                            axis=1) / obs
        se_alpha = np.sqrt(variance) * np.abs(raw_x)[:, None]
        level_y = la[:, 1, 0] ** 2 + la[:, 1, 1] ** 2                 # y's level, partialled
        se_beta2 = 1.0 / np.sqrt(level_y * obs * raw_x ** 2 * mu1)
    return {"trace": trace, "beta2": beta2, "se_beta2": se_beta2,
            "p_beta2": two_sided_p(beta2 / se_beta2), "alpha": alpha, "se_alpha": se_alpha,
            "p_alpha": two_sided_p(alpha / se_alpha), "nobs": np.full(len(low), obs)}


def reduced_rank(values, pairs, k, constant: bool = True, same_day=False) -> dict:
    """Johansen trace statistics and the rank-1 VECM of every pair.

    ``k``: lagged differences, one number or one per pair. The sample is t = k+1 .. n-1.
    ``constant``: True is statsmodels' ``deterministic="co"`` (also the constant of
    ``coint_johansen(det_order=0)``), False is ``"n"``, on the price level as it is.
    ``same_day``: the level of t in place of t-1 (bool or one per pair).

    Returns ``trace`` (P x 2: rank 0, rank <= 1), ``beta2`` (the cointegrating vector is
    [1, beta2], so the rule's hedge ratio is -beta2), ``alpha`` (P x 2: x, y), their standard
    errors and two-sided p-values, and ``nobs``.
    """
    y = _window(values)
    p = _pairs(pairs, y.shape[1])
    lags = np.broadcast_to(np.asarray(k, dtype=int), len(p))
    day = np.broadcast_to(np.asarray(same_day, dtype=bool), len(p))
    out = {name: np.full((len(p), 2), np.nan)
           for name in ("trace", "alpha", "se_alpha", "p_alpha")}
    out |= {name: np.full(len(p), np.nan) for name in ("beta2", "se_beta2", "p_beta2")}
    out["nobs"] = np.zeros(len(p), dtype=int)
    for lag, flag in sorted(set(zip(lags.tolist(), day.tolist(), strict=True))):
        if lag < 0:
            continue                                                  # singular VAR: order -1
        which = np.flatnonzero((lags == lag) & (day == flag))
        for name, value in _reduced_rank_one(y, p[which], lag, constant, flag).items():
            out[name][which] = value
    return out


def johansen_trace(values, pairs, k, literal: bool = False) -> np.ndarray:
    """Trace statistics (P x 2). Textbook form: level of t-1, constant, ``k`` lagged
    differences. ``literal=True``: ``coint_johansen(xy, det_order=0, k_ar_diff=k)``, which for
    k = 0 takes the level of the same day (``lx = endog[:T-k][1:]``); for k >= 1 the two are
    the same regression."""
    same_day = np.asarray(k) == 0 if literal else False
    return reduced_rank(values, pairs, k, same_day=same_day)["trace"]
