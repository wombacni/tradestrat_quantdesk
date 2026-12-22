"""Statistics of the test bench (PROTOCOL.md sections 4 and 6; DESIGN.md "stats.py").

Conventions, for every function:

- ``x`` is a 1-D array or Series of daily **excess** returns (decimals, simple) unless stated.
- NaN and inf are refused, never dropped. Two pandas inputs must have the same index.
- ``ppy`` is periods a year (252; 365 for crypto). Sharpe = mean / std(ddof=1) * sqrt(ppy).
  Sharpe arguments and results are annualised; PSR / DSR convert to per period inside.
- Results are dicts of floats, strings and lists. An undefined number is NaN (or +-inf) with a
  ``reason``; write records through ``quantdesk.validation.json_safe`` (turns both into null).

Published values checked against: docs/research/next-level/bench/sources_stats.md.
"""

from __future__ import annotations

import math
from collections.abc import Mapping
from functools import lru_cache
from itertools import combinations

import numpy as np
import pandas as pd
from scipy.stats import f as f_dist
from scipy.stats import kurtosis, norm, rankdata, skew
from scipy.stats import t as t_dist

from quantdesk import validation

NOISE = 1e-13  # a daily series that moves less than this is the rounding noise of a flat path
_CHUNK = 250  # bootstrap draws per batch (memory only; part of the random stream)


# ------------------------------------------------------------------------------- inputs

def _clean(x, name: str = "x", min_obs: int = 2) -> np.ndarray:
    """1-D float array; raises on wrong shape, too few observations, NaN or inf."""
    if isinstance(x, pd.DataFrame):
        if x.shape[1] != 1:
            raise ValueError(f"{name}: one series expected, got {x.shape[1]} columns")
        x = x.iloc[:, 0]
    if isinstance(x, pd.Series):
        v = x.to_numpy(dtype=float, na_value=np.nan)
    else:
        v = np.asarray(x, dtype=float)
    if v.ndim != 1:
        raise ValueError(f"{name}: 1-D input expected, got shape {v.shape}")
    bad = ~np.isfinite(v)
    if bad.any():
        i = int(np.argmax(bad))
        where = x.index[i] if isinstance(x, pd.Series) else i
        raise ValueError(f"{name}: {int(bad.sum())} NaN or inf value(s), first at {where!r}; "
                         "nothing is dropped silently")
    if len(v) < min_obs:
        raise ValueError(f"{name}: at least {min_obs} observations needed, got {len(v)}")
    return v


def _varying(v: np.ndarray, name: str = "x") -> np.ndarray:
    if np.ptp(v) <= max(1e-12 * np.abs(v).max(), NOISE):
        raise ValueError(f"{name} is constant: Sharpe ratio and t statistics are undefined")
    return v


def _same_index(a, b, names: str) -> None:
    if len(a) != len(b):
        raise ValueError(f"{names}: lengths differ ({len(a)} and {len(b)})")
    pandas = (pd.Series, pd.DataFrame)
    if isinstance(a, pandas) and isinstance(b, pandas) and not a.index.equals(b.index):
        raise ValueError(f"{names}: indexes differ; align them explicitly first")


def _index_of(x) -> pd.DatetimeIndex | None:
    """The DatetimeIndex of a pandas input (must be strictly increasing), else None."""
    idx = getattr(x, "index", None)
    if not isinstance(idx, pd.DatetimeIndex):
        return None
    if not (idx.is_monotonic_increasing and idx.is_unique):
        raise ValueError("dates must be strictly increasing")
    return idx


def _label(idx: pd.DatetimeIndex | None, i: int | None):
    if i is None:
        return None
    return int(i) if idx is None else idx[i].strftime("%Y-%m-%d")


def _sr(v: np.ndarray, ppy: int) -> float:
    return float(v.mean() / v.std(ddof=1) * math.sqrt(ppy))


# ------------------------------------------------------------------------------- Sharpe

def sharpe(x, ppy: int = 252) -> dict:
    """Annualised Sharpe ratio, mean / std(ddof=1) * sqrt(ppy). A constant series is refused."""
    v = _varying(_clean(x))
    return {"sharpe": _sr(v, ppy), "mean_ann": float(v.mean() * ppy),
            "vol_ann": float(v.std(ddof=1) * math.sqrt(ppy)), "n_obs": len(v), "ppy": ppy}


def lo_standard_error(n_obs: int, sharpe: float = 0.0, ppy: int = 252) -> float:
    """Annualised standard error of a Sharpe ratio for iid returns (Lo 2002, eq. 9).

    Per period SE = sqrt((1 + SR^2 / 2) / T) with the per-period SR; times sqrt(ppy).
    """
    sr = sharpe / math.sqrt(ppy)
    return math.sqrt((1.0 + 0.5 * sr * sr) / n_obs) * math.sqrt(ppy)


# ------------------------------------------------------------------------------- bootstrap

def block_length(x, ppy: int = 252) -> dict:
    """Mean block length of the stationary bootstrap (``ppy`` unused).

    b = (2 G^2 / D)^(1/3) n^(1/3) with D = 2 g(0)^2 (Politis & White 2004, eq. 6 and 9, D as
    corrected by Patton, Politis & White 2009); the larger of b on x (the mean) and on
    (x - mean)^2 (the volatility). Computed by ``quantdesk.validation.politis_white_block``,
    which takes m as in the paper's text; reference code takes m + 1 (see sources_stats.md).
    """
    v = _clean(x)
    sq = (v - v.mean()) ** 2
    on_x = validation.politis_white_block(v) if np.ptp(v) > 0 else 1.0
    on_sq = validation.politis_white_block(sq) if np.ptp(sq) > 1e-9 * sq.max() else 1.0
    return {"block": float(max(on_x, on_sq)), "block_x": float(on_x), "block_x2": float(on_sq),
            "n_obs": len(v), "rule": "politis_white_2009, max of x and (x - mean)^2"}


def draw_blocks(n: int, n_boot: int, mean_block: float,
                rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """Blocks of the stationary bootstrap (Politis & Romano 1994): ``(starts, lengths)``.

    Both are (n_boot, K). Starts are uniform on 0..n-1, lengths geometric with mean
    ``mean_block``; a block wraps around the end of the sample. The last block of a draw is cut
    so that each row sums to exactly n; unused columns have length 0.
    """
    if mean_block < 1:
        raise ValueError("mean_block must be at least 1")
    p = 1.0 / float(mean_block)
    if p >= 1.0:
        lengths = np.ones((n_boot, n), dtype=np.int64)
    else:
        rate = -math.log1p(-p)

        def geometric(cols):  # inversion: P(L = j) = p (1 - p)^(j - 1); faster than rng.geometric
            return (rng.standard_exponential((n_boot, cols)) / rate).astype(np.int64) + 1

        k = int(n * p + 6.0 * math.sqrt(n * p * (1.0 - p))) + 16
        lengths = geometric(k)
        while lengths.sum(axis=1).min() < n:  # rare: add more blocks to every draw
            lengths = np.hstack([lengths, geometric(k // 2 + 1)])
    ends = np.minimum(np.cumsum(lengths, axis=1), n)
    k = int((ends < n).sum(axis=1).max()) + 1
    ends = ends[:, :k]
    return rng.integers(0, n, size=(n_boot, k)), np.diff(ends, axis=1, prepend=0)


def blocks_to_indices(starts: np.ndarray, lengths: np.ndarray, n: int) -> np.ndarray:
    """(n_boot, n) resample indices of blocks from :func:`draw_blocks` (for checks)."""
    rows = [np.concatenate([(s + np.arange(m)) % n for s, m in zip(st, ln, strict=True)])
            for st, ln in zip(starts, lengths, strict=True)]
    return np.stack(rows)


def _cumulative(v: np.ndarray) -> tuple[float, np.ndarray, np.ndarray, float]:
    """Mean, cumulative sums of the demeaned series and of its square (series taken twice, so
    a wrapped block is one difference), and the variance below which a draw is constant.

    Demeaning first keeps sum(y^2) - sum(y)^2 / n free of cancellation.
    """
    mean = float(v.mean())
    y = v - mean
    yy = np.concatenate([y, y])
    return (mean, np.concatenate([[0.0], np.cumsum(yy)]),
            np.concatenate([[0.0], np.cumsum(yy * yy)]), 1e-10 * float(y.var()))


def _block_sharpes(cum: tuple, starts: np.ndarray, lengths: np.ndarray, n: int,
                   ppy: int) -> tuple[np.ndarray, int]:
    """Annualised Sharpe of every draw from block sums; constant draws score 0 (counted)."""
    mean, c1, c2, floor = cum
    stops = starts + lengths
    s1 = (c1.take(stops) - c1.take(starts)).sum(axis=1)
    s2 = (c2.take(stops) - c2.take(starts)).sum(axis=1)
    var = (s2 - s1 * s1 / n) / (n - 1)
    ok = var > floor
    sr = np.zeros(len(var))
    sr[ok] = (mean + s1[ok] / n) / np.sqrt(var[ok]) * math.sqrt(ppy)
    return sr, int((~ok).sum())


def _draws(series: list[np.ndarray], block: float, n_boot: int, seed: int,
           ppy: int) -> tuple[list[np.ndarray], int]:
    """Sharpe draws of every series, all on the same blocks."""
    n = len(series[0])
    rng = np.random.default_rng(seed)
    cums = [_cumulative(v) for v in series]
    out = [np.empty(n_boot) for _ in series]
    degenerate = 0
    for lo in range(0, n_boot, _CHUNK):
        size = min(_CHUNK, n_boot - lo)
        starts, lengths = draw_blocks(n, size, block, rng)
        for k, cum in enumerate(cums):
            out[k][lo:lo + size], bad = _block_sharpes(cum, starts, lengths, n, ppy)
            degenerate += bad
    return out, degenerate


def _interval(draws: np.ndarray, ci: float) -> dict:
    a = (1.0 - ci) / 2.0
    lo, hi = np.quantile(draws, [a, 1.0 - a])
    return {"lo": float(lo), "hi": float(hi), "ci": ci, "se": float(draws.std(ddof=1)),
            "p_le_zero": float((draws <= 0).mean())}


def bootstrap_sharpe(x, n_boot: int = 2000, block: float | None = None, ci: float = 0.95,
                     seed: int = 0, ppy: int = 252) -> dict:
    """Stationary block bootstrap of the Sharpe ratio: percentile interval, standard error and
    share of draws <= 0. ``block=None`` uses :func:`block_length`."""
    v = _varying(_clean(x, min_obs=10))
    b = block_length(v)["block"] if block is None else float(block)
    (draws,), degenerate = _draws([v], b, n_boot, seed, ppy)
    return {"sharpe": _sr(v, ppy), **_interval(draws, ci), "block": b,
            "block_rule": "auto" if block is None else "given", "n_obs": len(v),
            "n_boot": n_boot, "seed": seed, "degenerate_draws": degenerate, "ppy": ppy}


def bootstrap_sharpe_diff(a, b, n_boot: int = 2000, block: float | None = None,
                          ci: float = 0.95, seed: int = 0, ppy: int = 252) -> dict:
    """Paired stationary bootstrap of Sharpe(a) - Sharpe(b): the same blocks for both series.

    ``block=None``: the larger of the two series' :func:`block_length` (reported as ``block_a``,
    ``block_b``). Percentile interval; ``p_le_zero`` is the share of draws with a <= b.
    """
    _same_index(a, b, "a, b")
    va = _varying(_clean(a, "a", 10), "a")
    vb = _varying(_clean(b, "b", 10), "b")
    ba, bb = block_length(va)["block"], block_length(vb)["block"]
    used = max(ba, bb) if block is None else float(block)
    (da, db), degenerate = _draws([va, vb], used, n_boot, seed, ppy)
    sa, sb = _sr(va, ppy), _sr(vb, ppy)
    return {"sharpe_a": sa, "sharpe_b": sb, "diff": sa - sb, **_interval(da - db, ci),
            "block": used, "block_a": ba, "block_b": bb,
            "block_rule": "max of a and b" if block is None else "given", "n_obs": len(va),
            "n_boot": n_boot, "seed": seed, "degenerate_draws": degenerate, "ppy": ppy}


# ------------------------------------------------------------------------------- Newey-West

def default_lags(n_obs: int) -> int:
    """floor(4 (T / 100)^(2/9)), the Newey-West rule of thumb (also statsmodels' default)."""
    return int(math.floor(4.0 * (n_obs / 100.0) ** (2.0 / 9.0)))


def _ols_hac(y: np.ndarray, z: np.ndarray, lags: int | None) -> dict:
    """OLS of y on the columns of z with Newey-West (1987) covariance:

    V = (Z'Z)^-1 S (Z'Z)^-1 * T / (T - k),  S = G0 + sum_{l=1}^L (1 - l/(L+1)) (Gl + Gl'),
    Gl = sum_t u_t u_{t-l} z_t z_{t-l}'. Same as statsmodels cov_type="HAC" with
    ``use_correction=True`` (small-sample factor) and ``use_t=True``.
    """
    n, k = z.shape
    lags = default_lags(n) if lags is None else int(lags)
    if not 0 <= lags < n:
        raise ValueError(f"lags must be in [0, {n - 1}], got {lags}")
    if n <= k + 1:
        raise ValueError(f"{n} observations are too few for {k} regressors")
    if np.linalg.matrix_rank(z) < k:
        raise ValueError("regressors are collinear (or a factor is constant)")
    coef = np.linalg.lstsq(z, y, rcond=None)[0]
    u = y - z @ coef
    if u @ u <= 1e-24 * (y @ y):
        raise ValueError("exact fit (y is a combination of the regressors): no standard errors")
    g = z * u[:, None]
    s = g.T @ g
    for lag in range(1, lags + 1):
        cross = g[lag:].T @ g[:-lag]
        s += (1.0 - lag / (lags + 1.0)) * (cross + cross.T)
    bread = np.linalg.inv(z.T @ z)
    return {"coef": coef, "cov": bread @ s @ bread * n / (n - k), "resid": u, "lags": lags,
            "n": n, "df": n - k}


def _wald(fit: dict, r_mat: np.ndarray, r_val: np.ndarray) -> tuple[float, float]:
    """HAC Wald test of R theta = r as F = W / q with (q, T - k) degrees of freedom."""
    d = r_mat @ fit["coef"] - r_val
    q = len(r_val)
    w = float(d @ np.linalg.solve(r_mat @ fit["cov"] @ r_mat.T, d))
    return w / q, float(f_dist.sf(w / q, q, fit["df"]))


def _factors(x_mat, y) -> tuple[np.ndarray, list[str]]:
    """Factor matrix (T x K) and names, aligned with y."""
    _same_index(y, x_mat, "y, X")
    if isinstance(x_mat, pd.DataFrame):
        cols = [_clean(x_mat.iloc[:, i], str(c)) for i, c in enumerate(x_mat.columns)]
        return np.column_stack(cols), [str(c) for c in x_mat.columns]
    if isinstance(x_mat, pd.Series):
        return _clean(x_mat, "X")[:, None], [str(x_mat.name or "x0")]
    a = np.asarray(x_mat, dtype=float)
    a = a[:, None] if a.ndim == 1 else a
    return (np.column_stack([_clean(a[:, i], f"x{i}") for i in range(a.shape[1])]),
            [f"x{i}" for i in range(a.shape[1])])


def newey_west_alpha(y, X, lags: int | None = None, ppy: int = 252) -> dict:
    """y = alpha + beta' X + u on excess returns with Bartlett HAC errors (see ``_ols_hac``).

    p is two-sided from Student t with T - k degrees of freedom. ``alpha_ann`` = alpha * ppy.
    """
    v = _varying(_clean(y, "y"), "y")
    f_mat, names = _factors(X, y)
    fit = _ols_hac(v, np.column_stack([np.ones(len(v)), f_mat]), lags)
    se = np.sqrt(np.diag(fit["cov"]))
    t = fit["coef"] / se
    u = fit["resid"]
    return {"alpha_ann": float(fit["coef"][0] * ppy), "alpha_per_period": float(fit["coef"][0]),
            "se_alpha_ann": float(se[0] * ppy), "t_alpha": float(t[0]),
            "p_alpha": float(2 * t_dist.sf(abs(t[0]), fit["df"])),
            "betas": {n: float(c) for n, c in zip(names, fit["coef"][1:], strict=True)},
            "t_betas": {n: float(c) for n, c in zip(names, t[1:], strict=True)},
            "r2": float(1.0 - u @ u / ((v - v.mean()) @ (v - v.mean()))),
            "lags": fit["lags"], "n_obs": fit["n"], "p_dist": f"two-sided t({fit['df']})",
            "ppy": ppy}


def mean_t(x, lags: int | None = None, ppy: int = 252) -> dict:
    """Newey-West t of the mean (regression on a constant; small-sample factor T/(T-1))."""
    v = _varying(_clean(x, min_obs=3))
    fit = _ols_hac(v, np.ones((len(v), 1)), lags)
    t = float(fit["coef"][0] / math.sqrt(fit["cov"][0, 0]))
    return {"mean": float(v.mean()), "mean_ann": float(v.mean() * ppy), "t": t,
            "p": float(2 * t_dist.sf(abs(t), fit["df"])), "lags": fit["lags"], "n_obs": len(v),
            "p_dist": f"two-sided t({fit['df']})", "ppy": ppy}


def spanning_test(y, base, lags: int | None = None, ppy: int = 252) -> dict:
    """Does ``y`` add to the ``base`` assets? All series are excess returns.

    Regression y = alpha + beta' base + u, K base series, delta = 1 - sum(beta), HAC errors.

    - ``alpha``: **the test that matters when T-bills can be held and borrowed against**. With a
      riskless asset, adding y raises the maximum Sharpe ratio only if alpha != 0 (the tangency
      portfolio then holds y). Long-only use needs alpha > 0: see ``p_alpha_one_sided``.
    - ``joint``: Huberman & Kandel (1987) spanning, alpha = 0 and delta = 0: does y move the
      frontier of **risky assets only** anywhere. It can reject on delta alone.
    - ``stepdown_delta``: the second step of Kan & Zhou (2012, section 4): delta = 0 given
      alpha = 0, the global minimum-variance portfolio. It rejects for almost any low-volatility
      or low-beta series, including one with no return at all: it is **not** evidence that y
      raises the Sharpe ratio of an investor who has T-bills. The first step is ``alpha``.

    HK and KZ state the test on total returns; under delta = 0 the T-bill rate cancels, so the
    excess-return form tests the same null. ``kz_f1``, ``kz_f2``, ``kz_joint`` are their exact
    F statistics for iid normal errors (eq. 28 and 46-47 with one test asset), for reference.
    """
    v = _varying(_clean(y, "y"), "y")
    x, names = _factors(base, y)
    n, k = x.shape
    z = np.column_stack([np.ones(n), x])
    fit = _ols_hac(v, z, lags)
    fit0 = _ols_hac(v, x, fit["lags"])  # alpha restricted to 0
    a_row = np.eye(k + 1)[:1]
    d_row = np.concatenate([[0.0], np.ones(k)])[None, :]
    f_joint, p_joint = _wald(fit, np.vstack([a_row, d_row]), np.array([0.0, 1.0]))
    f_delta, p_delta = _wald(fit0, np.ones((1, k)), np.array([1.0]))
    se_a = math.sqrt(fit["cov"][0, 0])
    t_a = float(fit["coef"][0] / se_a)
    delta = float(1.0 - fit["coef"][1:].sum())
    t_d = float(delta / math.sqrt((d_row @ fit["cov"] @ d_row.T)[0, 0]))

    # residual sums of squares: free, alpha = 0, alpha = 0 and sum(beta) = 1
    last = x[:, -1]
    rest = x[:, :-1] - last[:, None]
    target = v - last
    u2 = target - rest @ np.linalg.lstsq(rest, target, rcond=None)[0] if k > 1 else target
    rss_u, rss_a, rss_ad = (float(e @ e) for e in (fit["resid"], fit0["resid"], u2))
    exact = {"kz_f1": ((n - k - 1) * (rss_a / rss_u - 1.0), 1, n - k - 1),
             "kz_f2": ((n - k) * (rss_ad / rss_a - 1.0), 1, n - k),
             "kz_joint": ((n - k - 1) / 2.0 * (rss_ad / rss_u - 1.0), 2, n - k - 1)}
    out = {"alpha_ann": float(fit["coef"][0] * ppy), "t_alpha": t_a,
           "p_alpha": float(2 * t_dist.sf(abs(t_a), fit["df"])),
           "p_alpha_one_sided": float(t_dist.sf(t_a, fit["df"])),
           "betas": {m: float(c) for m, c in zip(names, fit["coef"][1:], strict=True)},
           "delta": delta, "t_delta": t_d, "f_joint": f_joint, "p_joint": p_joint,
           "f_stepdown_delta": f_delta, "p_stepdown_delta": p_delta,
           "lags": fit["lags"], "n_obs": n, "ppy": ppy}
    for key, (stat, d1, d2) in exact.items():
        out[key] = float(stat)
        out[key.replace("kz_", "kz_p_")] = float(f_dist.sf(stat, d1, d2))
    return out


# ------------------------------------------------------------------ probabilistic / deflated

def _moments(x) -> tuple[float, int, float, float]:
    """Per-period Sharpe (ddof=1), T, skewness and non-excess kurtosis (moment estimators)."""
    v = _varying(_clean(x, min_obs=30))
    return (float(v.mean() / v.std(ddof=1)), len(v), float(skew(v)),
            float(kurtosis(v, fisher=False)))


def psr_from_moments(sharpe: float, n_obs: int, skewness: float, kurt: float,
                     sr_star: float = 0.0, ppy: int = 252) -> float:
    """Probabilistic Sharpe ratio (Bailey & Lopez de Prado 2012) from annualised Sharpes.

    PSR = Z[(SR - SR*) sqrt(T - 1) / sqrt(1 - g3 SR + (g4 - 1) / 4 SR^2)], SR and SR* per
    period, g4 non-excess (normal = 3).
    """
    sr, star = sharpe / math.sqrt(ppy), sr_star / math.sqrt(ppy)
    if not 1.0 - skewness * sr + (kurt - 1.0) / 4.0 * sr * sr > 0:
        raise ValueError("1 - skew SR + (kurt - 1) / 4 SR^2 is not positive: the skewness and "
                         "kurtosis are inconsistent (kurtosis must be non-excess)")
    return validation.psr_from_stats(sr, n_obs, skewness, kurt, star)


def psr(x, sr_star: float = 0.0, ppy: int = 252) -> dict:
    """P(true Sharpe > ``sr_star``) for the series x; see :func:`psr_from_moments`."""
    sr, n, g3, g4 = _moments(x)
    sr_ann = sr * math.sqrt(ppy)
    return {"psr": psr_from_moments(sr_ann, n, g3, g4, sr_star, ppy), "sharpe": sr_ann,
            "sr_star": float(sr_star), "skew": g3, "kurtosis": g4, "n_obs": n, "ppy": ppy}


def expected_max_sharpe(var: float, n: int, ppy: int = 252) -> dict:
    """Expected best Sharpe of n skill-less trials (Bailey & Lopez de Prado 2014, eq. 6):

    SR0 = sqrt(V) ((1 - g) Z^-1(1 - 1/n) + g Z^-1(1 - 1/(n e))), g = Euler-Mascheroni.
    ``var`` = variance of the **annualised** trial Sharpes; one trial gives 0.
    """
    if not (math.isfinite(var) and var >= 0):
        raise ValueError("var must be a finite, non-negative number")
    if n < 1:
        raise ValueError("n must be at least 1")
    sr0 = validation.expected_max_sharpe(var, int(n))
    return {"sr0": sr0, "sr0_per_period": sr0 / math.sqrt(ppy), "n_trials": int(n),
            "trial_sharpe_var": float(var), "ppy": ppy}


def dsr(x, trial_sharpes=None, n_trials: int | None = None, ppy: int = 252,
        trial_var: float | None = None) -> dict:
    """Deflated Sharpe ratio: PSR with SR* = SR0 of :func:`expected_max_sharpe`.

    ``trial_sharpes``: annualised Sharpes of all trials, the selected one included; ``n_trials``
    overrides their number. V is their **sample** variance (ddof=1): the trials are a sample
    from which the variance of the trial distribution is estimated; ddof=0 would understate it
    by (N-1)/N and lower the hurdle. ``trial_var`` (annualised) overrides V. N = 1: hurdle 0.
    """
    trials = None
    if trial_sharpes is not None:
        trials = _clean(trial_sharpes, "trial_sharpes", 1)
    if n_trials is None and trials is None:
        raise ValueError("give trial_sharpes or n_trials")
    n = len(trials) if n_trials is None else int(n_trials)
    if trial_var is not None:
        var = float(trial_var)
    elif trials is not None and len(trials) > 1:
        var = float(trials.var(ddof=1))
    elif n == 1:
        var = 0.0
    else:
        raise ValueError(f"{n} trials need at least two trial_sharpes (or trial_var) for the "
                         "variance; refusing to set the hurdle to 0")
    sr0 = expected_max_sharpe(var, n, ppy)["sr0"]
    sr, obs, g3, g4 = _moments(x)
    sr_ann = sr * math.sqrt(ppy)
    return {"dsr": psr_from_moments(sr_ann, obs, g3, g4, sr0, ppy), "sharpe": sr_ann,
            "sr0": sr0, "n_trials": n, "trial_sharpe_var": var, "var_ddof": 1, "skew": g3,
            "kurtosis": g4, "n_obs": obs, "ppy": ppy}


def min_track_record_from_moments(sharpe: float, skewness: float, kurt: float,
                                  sr_star: float = 0.0, confidence: float = 0.95,
                                  ppy: int = 252) -> dict:
    """MinTRL = 1 + (1 - g3 SR + (g4 - 1)/4 SR^2) (z_conf / (SR - SR*))^2 observations,
    SR per period (Bailey & Lopez de Prado 2012). Infinite if SR <= SR*."""
    sr, star = sharpe / math.sqrt(ppy), sr_star / math.sqrt(ppy)
    out = {"sharpe": float(sharpe), "sr_star": float(sr_star), "confidence": confidence,
           "ppy": ppy}
    if sr <= star:
        return {**out, "n_obs_required": math.inf, "years_required": math.inf,
                "reason": "the Sharpe ratio does not exceed sr_star"}
    var = 1.0 - skewness * sr + (kurt - 1.0) / 4.0 * sr * sr
    n = 1.0 + var * (float(norm.ppf(confidence)) / (sr - star)) ** 2
    return {**out, "n_obs_required": n, "years_required": n / ppy}


def min_track_record(x, sr_star: float = 0.0, confidence: float = 0.95, ppy: int = 252) -> dict:
    """:func:`min_track_record_from_moments` with the moments of x."""
    sr, n, g3, g4 = _moments(x)
    out = min_track_record_from_moments(sr * math.sqrt(ppy), g3, g4, sr_star, confidence, ppy)
    return {**out, "n_obs": n}


# ------------------------------------------------------------------------------- CSCV / PBO

@lru_cache(maxsize=4)
def _splits(blocks: int) -> np.ndarray:
    """(C(blocks, blocks/2), blocks) indicator matrix of the in-sample blocks."""
    combos = list(combinations(range(blocks), blocks // 2))
    z = np.zeros((len(combos), blocks))
    z[np.repeat(np.arange(len(combos)), blocks // 2), np.ravel(combos)] = 1.0
    z.setflags(write=False)
    return z


def cscv_pbo(M, blocks: int = 16, ppy: int = 252) -> dict:
    """Probability of backtest overfitting by combinatorially symmetric cross-validation
    (Bailey, Borwein, Lopez de Prado & Zhu 2017, algorithm 2.3). M: days x cells, excess returns.

    For every choice of blocks/2 blocks as in-sample: pick the cell with the best in-sample
    Sharpe, rank it among the out-of-sample Sharpes (1 = worst, ties averaged), omega = rank /
    (N + 1), logit = ln(omega / (1 - omega)). ``pbo`` = share of splits with logit <= 0 (the
    median counts as overfit). ``prob_loss`` = share with a negative out-of-sample Sharpe of the
    pick; ``slope``, ``intercept``: OLS of its out-of-sample on its in-sample Sharpe. Several
    cells tied for the best in-sample are averaged. The first T mod blocks rows are dropped.
    A cell that is flat within a half scores Sharpe 0 there.
    """
    a = M.to_numpy(dtype=float) if isinstance(M, pd.DataFrame) else np.asarray(M, dtype=float)
    if a.ndim != 2 or a.shape[1] < 2:
        raise ValueError("M must be days x cells with at least 2 cells")
    if not np.isfinite(a).all():
        raise ValueError("M has NaN or inf; nothing is dropped silently")
    if blocks < 2 or blocks % 2 or blocks > 20:
        raise ValueError("blocks must be even, between 2 and 20")
    size = a.shape[0] // blocks
    if size < 2:
        raise ValueError("fewer than 2 days per block")
    dropped = a.shape[0] - size * blocks
    a = a[dropped:]
    cells = a.shape[1]
    uniq, inverse = np.unique(a, axis=1, return_inverse=True)  # identical cells: exact ties
    mean = uniq.mean(axis=0)
    d = (uniq - mean).reshape(blocks, size, uniq.shape[1])
    s1, s2 = d.sum(axis=1), (d * d).sum(axis=1)
    n = size * blocks // 2
    z = _splits(blocks)

    def half(member: np.ndarray) -> np.ndarray:
        t1, t2 = member @ s1, member @ s2
        var = (t2 - t1 * t1 / n) / (n - 1)
        ok = var > 1e-12 * t2 / n
        sr = np.where(ok, (mean + t1 / n) / np.sqrt(np.where(ok, var, 1.0)), 0.0)
        return np.round(sr * math.sqrt(ppy), 10)[:, inverse.ravel()]

    ins, oos = half(z), half(1.0 - z)
    best = ins.max(axis=1)
    win = ins == best[:, None]
    count = win.sum(axis=1)
    rank = (rankdata(oos, axis=1) * win).sum(axis=1) / count
    loss = ((oos < 0) * win).sum(axis=1) / count
    picked = (oos * win).sum(axis=1) / count
    omega = rank / (cells + 1)
    dx = best - best.mean()
    if dx @ dx > 1e-18 * len(best):
        slope = float(dx @ picked / (dx @ dx))
        intercept = float(picked.mean() - slope * best.mean())
    else:
        slope = intercept = math.nan
    return {"pbo": float((rank <= (cells + 1) / 2).mean()),
            "logit_median": float(np.median(np.log(omega / (1.0 - omega)))),
            "prob_loss": float(loss.mean()), "slope": slope, "intercept": intercept,
            "share_at_median": float((rank == (cells + 1) / 2).mean()), "n_splits": len(z),
            "blocks": blocks, "n_obs_used": size * blocks, "rows_dropped": int(dropped),
            "n_cells": int(cells), "n_distinct_cells": int(uniq.shape[1]), "ppy": ppy}


# ------------------------------------------------------------------- power and multiplicity

def min_detectable_sharpe(x_or_se, power: float = 0.8, alpha: float = 0.05, ppy: int = 252, *,
                          n_boot: int = 2000, block: float | None = None, seed: int = 0) -> dict:
    """Smallest true annualised Sharpe a two-sided test at ``alpha`` detects with ``power``:
    (z_{1-alpha/2} + z_power) * SE.

    A series gives both SE: Lo (2002) at Sharpe 0, sqrt(ppy / T), and the stationary bootstrap.
    A number is read as an annualised standard error.
    """
    factor = float(norm.ppf(1 - alpha / 2) + norm.ppf(power))
    out = {"factor": factor, "power": power, "alpha": alpha, "ppy": ppy}
    if np.ndim(x_or_se) == 0:
        se = float(x_or_se)
        if not (math.isfinite(se) and se > 0):
            raise ValueError("the standard error must be positive")
        return {**out, "se": se, "mds": factor * se}
    boot = bootstrap_sharpe(x_or_se, n_boot=n_boot, block=block, seed=seed, ppy=ppy)
    se_lo = lo_standard_error(boot["n_obs"], 0.0, ppy)
    return {**out, "se_lo": se_lo, "mds_lo": factor * se_lo, "se_bootstrap": boot["se"],
            "mds_bootstrap": factor * boot["se"], "block": boot["block"],
            "n_obs": boot["n_obs"]}


def benjamini_hochberg(pvalues, q: float = 0.10, ppy: int = 252) -> dict:
    """Benjamini & Hochberg (1995): reject the k smallest p-values, k = max{i: p_(i) <= i q / m}
    (``ppy`` unused). Adjusted p_(i) = min_{j >= i} m p_(j) / j, capped at 1.

    ``pvalues``: a mapping (results keyed the same) or an array (lists). ``p_threshold`` is the
    largest rejected p-value, ``critical_value`` = k q / m; both 0 if nothing is rejected.
    """
    keys = list(pvalues.keys()) if isinstance(pvalues, (Mapping, pd.Series)) else None
    if keys is not None and len(set(keys)) != len(keys):
        raise ValueError("p-value names must be unique")
    p = _clean([pvalues[k] for k in keys] if keys is not None else pvalues, "pvalues", 1)
    if p.min() < 0 or p.max() > 1:
        raise ValueError("p-values must lie in [0, 1]")
    if not 0 < q < 1:
        raise ValueError("q must lie in (0, 1)")
    m = len(p)
    order = np.argsort(p, kind="stable")
    ratio = p[order] * m / np.arange(1, m + 1)
    adj = np.empty(m)
    adj[order] = np.minimum(np.minimum.accumulate(ratio[::-1])[::-1], 1.0)
    passed = np.nonzero(p[order] * m <= np.arange(1, m + 1) * q * (1 + 1e-12))[0]
    k = int(passed[-1]) + 1 if len(passed) else 0
    threshold = float(p[order][k - 1]) if k else 0.0
    rejected = (p <= threshold) if k else np.zeros(m, dtype=bool)

    def shape(values, kind):
        vals = [kind(v) for v in values]
        return dict(zip(keys, vals, strict=True)) if keys is not None else vals

    return {"rejected": shape(rejected, bool), "p_adjusted": shape(adj, float),
            "p_threshold": threshold, "critical_value": k * q / m, "n_rejected": k, "m": m, "q": q}


# ------------------------------------------------------------------------------- mixing

def mix_with_base(base, cand, rule: str = "inverse_vol", window: int = 252,
                  rebalance: str | int = "M", weight: float | None = None,
                  ppy: int = 252) -> dict:
    """Excess return of a long-only mix of ``base`` and ``cand`` (``ppy`` unused).

    The return of day t uses weights decided at the close of day t-2 at the latest (lag 1:
    decided at d, traded at the close of d+1, earning from d+2). ``rule="inverse_vol"``: shares
    proportional to 1 / std(ddof=1) of the ``window`` returns ending on the decision day;
    ``"equal"``: 50/50; ``weight`` (the candidate's share) fixes the weights for all days.
    ``rebalance``: "M" = decided on the last day of each month (needs dates), "D" = daily,
    k = every k rows. Until the first decision takes effect: 50/50. Drift between decisions and
    the cost of rebalancing the mix are ignored (weights are held constant).

    Returns ``mix`` (Series), ``weights`` (DataFrame base, cand) and how many days and
    decisions were not set by the rule.
    """
    _same_index(base, cand, "base, cand")
    vb, vc = _clean(base, "base"), _clean(cand, "cand")
    idx = _index_of(base) if _index_of(base) is not None else _index_of(cand)
    n = len(vb)
    share = np.full(n, 0.5)
    warmup, undefined = 0, 0
    if weight is not None:
        if not 0 <= weight <= 1:
            raise ValueError("weight (the candidate's share) must lie in [0, 1]")
        rule = "fixed"
        share[:] = weight
    elif rule == "inverse_vol":
        if window < 2:
            raise ValueError("window must be at least 2")
        if rebalance == "M":
            if idx is None:
                raise ValueError("monthly rebalancing needs a DatetimeIndex")
            month = idx.year * 12 + idx.month
            decisions = np.nonzero(np.append(month[1:] != month[:-1], True))[0]
        elif rebalance == "D":
            decisions = np.arange(n)
        elif isinstance(rebalance, int) and rebalance >= 1:
            decisions = np.arange(window - 1, n, rebalance)
        else:
            raise ValueError("rebalance must be 'M', 'D' or a number of rows")
        sb = pd.Series(vb).rolling(window).std().to_numpy()
        sc = pd.Series(vc).rolling(window).std().to_numpy()
        start, current = n, 0.5
        for d in decisions[decisions >= window - 1]:
            first = int(d) + 2
            if first >= n:
                break
            flat_b = np.ptp(vb[d - window + 1:d + 1]) <= NOISE
            flat_c = np.ptp(vc[d - window + 1:d + 1]) <= NOISE
            if flat_b or flat_c:
                undefined += 1  # a flat series has no inverse volatility: keep the weights
            else:
                current = float((1 / sc[d]) / (1 / sc[d] + 1 / sb[d]))
            share[first:] = current
            start = min(start, first)
        warmup = start
    elif rule != "equal":
        raise ValueError(f"unknown rule {rule!r}")
    mix = (1.0 - share) * vb + share * vc
    index = idx if idx is not None else getattr(base, "index", pd.RangeIndex(n))
    return {"mix": pd.Series(mix, index=index, name="mix"),
            "weights": pd.DataFrame({"base": 1.0 - share, "cand": share}, index=index),
            "rule": rule, "window": window, "rebalance": rebalance, "n_warmup": int(warmup),
            "n_undefined_decisions": int(undefined)}


# ------------------------------------------------------------------------------- description

def _total(v: np.ndarray) -> float:
    return float(np.prod(1.0 + v) - 1.0)


def drawdown(r, ppy: int = 252) -> dict:
    """Largest fall of the compounded wealth from its running peak (start = 1; ``ppy`` unused).

    ``depth`` <= 0. ``peak`` is None if the fall starts from the initial capital, ``recovery``
    None if the peak is not regained. ``longest_underwater_days``: longest run of days that end
    below the previous peak; ``share_underwater``: share of all days that do.
    """
    v = _clean(r, "r", 1)
    idx = _index_of(r)
    wealth = np.cumprod(1.0 + v)
    peak = np.maximum(np.maximum.accumulate(wealth), 1.0)
    dd = wealth / peak - 1.0
    under = dd < -1e-12
    edges = np.flatnonzero(np.diff(np.concatenate([[0], under.astype(int), [0]])))
    longest = int(np.max(edges[1::2] - edges[::2])) if len(edges) else 0
    out = {"depth": 0.0, "peak": None, "trough": None, "recovery": None,
           "longest_underwater_days": longest, "share_underwater": float(under.mean()),
           "n_obs": len(v)}
    if not under.any():
        return out
    trough = int(np.argmin(dd))
    before = np.flatnonzero(~under[:trough])
    after = np.flatnonzero(~under[trough:])
    return {**out, "depth": float(dd[trough]),
            "peak": _label(idx, int(before[-1]) if len(before) else None),
            "trough": _label(idx, trough),
            "recovery": _label(idx, trough + int(after[0]) if len(after) else None)}


def _period(v: np.ndarray, rf: np.ndarray | None, ppy: int) -> dict:
    sd = v.std(ddof=1) if len(v) > 1 else math.nan
    flat = not (len(v) > 1 and np.ptp(v) > 1e-12 * np.abs(v).max())
    total = v if rf is None else v + rf
    return {"return": math.nan if rf is None else _total(total), "excess": _total(v),
            "volatility": float(sd * math.sqrt(ppy)),
            "sharpe": math.nan if flat else _sr(v, ppy),
            "max_drawdown": drawdown(total)["depth"], "days": len(v)}


def _dated(x, what: str) -> tuple[np.ndarray, pd.DatetimeIndex]:
    v = _clean(x, min_obs=1)
    idx = _index_of(x)
    if idx is None:
        raise ValueError(f"{what} needs a Series with a DatetimeIndex")
    return v, idx


def year_table(x, rf=None, ppy: int = 252) -> dict:
    """Per calendar year: compounded ``return`` (x + rf; NaN without ``rf``) and ``excess``,
    ``volatility`` and ``sharpe`` of x, ``max_drawdown`` within the year (of x + rf, or of x
    without ``rf``), ``days``. Keys are the years as strings."""
    v, idx = _dated(x, "year_table")
    cash = None
    if rf is not None:
        _same_index(x, rf, "x, rf")
        cash = _clean(rf, "rf", 1)
    years = idx.year.to_numpy()
    return {str(y): _period(v[years == y], None if cash is None else cash[years == y], ppy)
            for y in np.unique(years)}


def subperiod_table(x, k: int = 3, boundaries=None, ppy: int = 252) -> dict:
    """``k`` consecutive parts of (nearly) equal length, or parts that start at ``boundaries``
    (dates, or row numbers for arrays). Keys "1".."k"; columns as :func:`year_table`."""
    v = _clean(x)
    idx = _index_of(x)
    n = len(v)
    if boundaries is None:
        parts = np.array_split(np.arange(n), k)
    else:
        cuts = ([int(idx.searchsorted(pd.Timestamp(b))) for b in boundaries]
                if idx is not None else [int(b) for b in boundaries])
        if cuts != sorted(cuts):
            raise ValueError("boundaries must increase")
        parts = np.split(np.arange(n), cuts)
    if any(len(p) == 0 for p in parts):
        raise ValueError("a sub-period is empty")
    out = {}
    for i, p in enumerate(parts, 1):
        row = _period(v[p], None, ppy)
        del row["return"]
        out[str(i)] = {"start": _label(idx, int(p[0])), "end": _label(idx, int(p[-1])),
                       "mean_ann": float(v[p].mean() * ppy), **row}
    return out


def year_share(x, ppy: int = 252) -> dict:
    """Largest calendar-year sum of log(1 + x) over the total sum (DESIGN.md I8; ``ppy``
    unused). Above 1 if other years lose; NaN with a reason if the total is not positive."""
    v, idx = _dated(x, "year_share")
    if v.min() <= -1:
        raise ValueError("a return of -100% or less has no logarithm")
    sums = pd.Series(np.log1p(v)).groupby(idx.year.to_numpy()).sum()
    total = float(np.log1p(v).sum())
    out = {"year": str(sums.idxmax()), "largest_year_log": float(sums.max()), "total_log": total}
    if total <= 0:
        return {"year_share": math.nan, **out, "reason": "the total log return is not positive"}
    return {"year_share": float(sums.max() / total), **out}


def window_table(x, labels, ppy: int = 252) -> dict:
    """One bet per window (a January, a month end): ``labels`` names the window of a day, NaN or a
    missing day = outside. Per window the compounded excess return; over windows the mean, its
    plain t (windows are taken as independent), the share that is positive, and the largest
    window's share of the total log excess growth of x (NaN with a reason if that is <= 0).
    ``outside_log``: the log growth outside all windows, 0 for a book that then holds T-bills."""
    v, idx = _dated(x, "window_table")
    names = labels.reindex(idx)
    extra = labels.dropna().index.difference(idx)
    if len(extra):
        raise ValueError(f"{len(extra)} labelled day(s) are not in the series, first {extra[0]}")
    logs = pd.Series(np.log1p(v), index=idx)
    per = logs.groupby(names).sum()
    if len(per) < 2:
        raise ValueError("at least two windows are needed")
    total, returns = float(logs.sum()), np.expm1(per)
    sd = float(returns.std(ddof=1))
    out = {"n_windows": int(len(per)), "returns": {str(k): float(r) for k, r in returns.items()},
           "mean": float(returns.mean()), "share_positive": float((returns > 0).mean()),
           "t": float(returns.mean() / sd * math.sqrt(len(per))) if sd > 0 else math.nan,
           "largest": str(per.idxmax()), "total_log": total,
           "outside_log": float(logs[names.isna()].sum())}
    if total <= 0:
        return {**out, "largest_share": math.nan, "reason": "the total is not positive"}
    return {**out, "largest_share": float(per.max() / total)}


def window_against_rest(x, inside, lags: int | None = None, ppy: int = 252) -> dict:
    """Mean of x on the days where ``inside`` is true minus its mean on the other days, with the
    Newey-West t of the difference (regression on a constant and a window dummy)."""
    v = _clean(x)
    flag = np.asarray(inside, dtype=bool)
    if flag.shape != v.shape or not 0 < flag.sum() < len(v):
        raise ValueError("inside: one true or false per day, with both present")
    fit = newey_west_alpha(x, pd.Series(flag.astype(float), getattr(x, "index", None),
                                        name="inside"), lags, ppy)
    return {"mean_inside": float(v[flag].mean()), "mean_outside": float(v[~flag].mean()),
            "difference": fit["betas"]["inside"], "t": fit["t_betas"]["inside"],
            "days_inside": int(flag.sum()), "lags": fit["lags"], "n_obs": len(v)}


def drop_best_days(x, k: int = 10, ppy: int = 252) -> dict:
    """Compounded total of x with and without its k largest days (``ppy`` unused)."""
    v = _clean(x)
    idx = _index_of(x)
    if not 0 < k < len(v):
        raise ValueError("k must be between 1 and the number of days - 1")
    best = np.argsort(-v, kind="stable")[:k]
    rest = np.delete(v, best)
    return {"total": _total(v), "total_without": _total(rest), "k": k,
            "dropped": [_label(idx, int(i)) for i in np.sort(best)]}


def turnover_year(daily, ppy: int = 252) -> dict:
    """Mean daily turnover times ppy. ``daily``: the turnover series or a frame with a
    ``turnover`` column (engine: sum of |weight traded|, buys plus sells)."""
    t = daily["turnover"] if isinstance(daily, pd.DataFrame) else daily
    v = _clean(t, "turnover", 1)
    idx = _index_of(t)
    out = {"turnover_year": float(v.mean() * ppy), "n_obs": len(v), "ppy": ppy}
    if idx is not None:
        sums = pd.Series(v).groupby(idx.year.to_numpy()).sum()
        out["by_year"] = {str(y): float(s) for y, s in sums.items()}
    return out


def cost_break_even(daily: pd.DataFrame, cost_bps: float | None = None, ppy: int = 252) -> dict:
    """Multiple of the base trading costs at which the mean excess return is zero.

    With 1 + pre = (1 + net) / (1 - cost) the net of k-fold costs is (1 + pre)(1 - k cost) - 1,
    linear in k, so k* = mean(pre - rf) / mean((1 + pre) cost). ``daily``: columns net, cost,
    rf (engine result). ``cost_bps``: the uniform base cost per side, to express k* in bp.
    k* <= 0: loses before trading costs. +inf: no trading costs and a positive mean.
    """
    missing = {"net", "cost", "rf"} - set(daily.columns)
    if missing:
        raise ValueError(f"daily lacks {sorted(missing)}")
    net, cost, rf = (_clean(daily[c], c, 1) for c in ("net", "cost", "rf"))
    if cost.max() >= 1 or cost.min() < 0:
        raise ValueError("cost must lie in [0, 1)")
    pre = (1.0 + net) / (1.0 - cost) - 1.0
    before = float((pre - rf).mean())
    drag = float(((1.0 + pre) * cost).mean())
    out = {"mean_excess_before_costs_ann": before * ppy, "cost_drag_ann": drag * ppy,
           "mean_excess_ann": float((net - rf).mean() * ppy), "ppy": ppy}
    if drag > 0:
        k = before / drag
        if before <= 0:
            out["reason"] = "no positive mean excess return before trading costs"
    else:
        k = math.inf if before > 0 else -math.inf if before < 0 else math.nan
        out["reason"] = "no trading costs were paid"
    out["multiple"] = float(k)
    out["bps_per_side"] = None if cost_bps is None else float(k * cost_bps)
    return out


def top_names_share(contributions, k: int = 5) -> dict:
    """Share of the k largest instrument contributions in the total contribution; also their
    share of the gross gains (sum of the positive contributions)."""
    c = pd.Series(contributions, dtype=float)
    _clean(c, "contributions", 1)
    top = c.sort_values(ascending=False, kind="stable").head(k)
    total, gains = float(c.sum()), float(c[c > 0].sum())
    out = {"top_names": {str(n): float(v) for n, v in top.items()}, "top_sum": float(top.sum()),
           "total": total, "gross_gains": gains, "n_names": int(len(c)), "k": k,
           "share_of_gross_gains": float(top[top > 0].sum() / gains) if gains > 0 else math.nan}
    if total <= 0:
        return {**out, "top_share": math.nan, "reason": "the total contribution is not positive"}
    return {**out, "top_share": float(top.sum() / total)}
