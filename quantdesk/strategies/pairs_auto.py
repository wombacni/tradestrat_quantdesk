"""Pairs with automatic discovery: formation / trading periods after Gatev, Goetzmann &
Rouwenhorst (2006).

Every ``step_months`` (1 = Gatev's monthly-staggered overlapping portfolios, 6 = one
portfolio at a time) a new portfolio is formed at a month end F:

1. **Candidates** as of F, from information up to F only: tickers eligible on F (local store:
   point-in-time S&P 500 members with raw close >= ``min_price`` and median dollar volume >=
   ``min_dollar_volume``, plus curated ETFs and share-class twins) with a complete price history
   over the formation window (the ``formation_months`` calendar months ending at F). Pairs are
   formed only inside a group (sector, ETF theme) or from the explicit pair list (twins).
2. **Selection**
   - ``method: coint``: per group, a cheap pre-filter on the correlation of daily log returns
     (at least ``prefilter_min_corr``, at most ``prefilter_max_per_group`` pairs), then an
     Engle-Granger test on log prices (OLS of the alphabetically first leg on the second,
     ADF with ``adf_lags`` lags and no constant on the residual, MacKinnon p-value). Multiple
     testing control across all tests of F: Benjamini-Hochberg at ``fdr_alpha``
     (``selection: fdr``) or a t-statistic cut-off (``selection: tstat``, ``t_threshold``).
     Survivors need a formation-window half-life in [``min_half_life``, ``max_half_life``], a
     hedge ratio in [``beta_min``, ``beta_max``] and a spread volatility of at least
     ``min_sigma_bps`` per unit of gross exposure; ranked by the t-statistic.
   - ``method: distance``: Gatev's baseline. Prices normalised to 1 at the start of the
     formation window; pairs ranked by the sum of squared deviations (SSD); same
     ``min_sigma_bps`` floor (removes near-identical index trackers).
   The top ``max_pairs`` are traded in the following ``trade_months`` months.
3. **Trading** with everything fixed at F: hedge ratio, spread mean and sigma (no rolling
   re-estimation). Coint spread = log A - beta log B - alpha; distance spread = A/A_F - B/B_F
   (Gatev re-normalises at the start of trading, so its mean is 0). Enter at |z| >= ``entry_z``
   (long the cheap leg, short the rich one), exit when the spread is back within ``exit_z`` of
   its mean, a time stop after ``time_stop_hl_mult`` x the formation half-life (and/or
   ``max_hold_days``), an optional ``stop_z``. A pair stopped out (time or z stop) is not
   re-opened in the same window. All positions close on the last day of the window; a leg
   without a price closes the pair at the last available price.
4. **Sizing**: each portfolio gets 1 / n_overlapping of the capital, split into ``max_pairs``
   equal slots (unused slots stay in cash: committed capital). A pair trade puts
   ``gross_per_pair`` x slot gross into its legs (1 : beta in dollars for coint, 1 : 1 for
   distance) and then holds the shares, so weights move only with prices. Total gross is
   capped at ``max_gross``.

Decisions use closes up to t only; the engine applies weights at t to t+1 returns.

Without a ``Universe`` (the daily Pages job, synthetic data) the groups come from
``params["groups"]`` (or one group of every column) and explicit pairs from
``params["explicit_pairs"]``; no price / liquidity / membership filter is applied then.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import warnings
from collections import OrderedDict
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.stats import norm

from .base import StrategyOutput, month_end_dates

SUMMARY = ("Finds its own pairs. Every month it looks back one year, picks stocks from the same "
           "sector (and related ETFs) whose prices moved together and kept snapping back, and "
           "trades them for the next six months: when the gap between the two opens wide, buy "
           "the cheap one and short the expensive one, close when the gap is back to normal or "
           "after a time limit. Hedge ratio and normal gap are fixed when the pair is chosen.")

REFERENCES = [
    {"authors": "Gatev, Goetzmann & Rouwenhorst", "year": 2006,
     "venue": "Review of Financial Studies",
     "title": "Pairs Trading: Performance of a Relative-Value Arbitrage Rule",
     "url": "https://doi.org/10.1093/rfs/hhj020",
     "takeaway": "12-month formation, 6-month trading, top pairs by minimum distance, open at "
                 "2 sigma, close on crossing; about 11% a year 1962-2002. The design and the "
                 "distance baseline come from here."},
    {"authors": "Do & Faff", "year": 2010, "venue": "Financial Analysts Journal",
     "title": "Does Simple Pairs Trading Still Work?", "url": "https://doi.org/10.2469/faj.v66.n4.1",
     "takeaway": "Distance-method profits fell after 2002, survive mainly in turbulent markets "
                 "and within industries."},
    {"authors": "Do & Faff", "year": 2012, "venue": "Journal of Financial Research",
     "title": "Are Pairs Trading Profits Robust to Trading Costs?",
     "url": "https://doi.org/10.1111/j.1475-6803.2012.01317.x",
     "takeaway": "After commissions, market impact and short fees, pairs trading is only "
                 "marginally profitable after 2002."},
    {"authors": "Rad, Low & Faff", "year": 2016, "venue": "Quantitative Finance",
     "title": ("The Profitability of Pairs Trading Strategies: "
               "Distance, Cointegration and Copula Methods"),
     "url": "https://doi.org/10.1080/14697688.2016.1164337",
     "takeaway": "Cointegration selection is about as profitable as distance and more robust "
                 "in volatile periods; all methods weaken after costs."},
    {"authors": "Engle & Granger", "year": 1987, "venue": "Econometrica",
     "title": "Co-Integration and Error Correction: Representation, Estimation, and Testing",
     "url": "https://doi.org/10.2307/1913236",
     "takeaway": "The two-step cointegration test used for selection (MacKinnon p-values)."},
    {"authors": "Benjamini & Hochberg", "year": 1995,
     "venue": "Journal of the Royal Statistical Society B",
     "title": "Controlling the False Discovery Rate",
     "url": "https://doi.org/10.1111/j.2517-6161.1995.tb02031.x",
     "takeaway": "Thousands of pair tests per formation date: control the share of false "
                 "discoveries instead of testing each pair at 5%."},
    {"authors": "Krauss", "year": 2017, "venue": "Journal of Economic Surveys",
     "title": "Statistical Arbitrage Pairs Trading Strategies: Review and Outlook",
     "url": "https://doi.org/10.1111/joes.12153",
     "takeaway": "Survey of distance, cointegration, time-series and ML pair selection."},
]

LN2 = math.log(2.0)
_ROOT = Path(__file__).resolve().parents[2]

DEFAULTS: dict = {
    "method": "coint", "formation_months": 12, "trade_months": 6, "step_months": 1,
    "min_formation_days": 200,
    "prefilter_min_corr": 0.5, "prefilter_max_per_group": 200, "adf_lags": 1,
    "selection": "fdr", "fdr_alpha": 0.05, "t_threshold": -4.0,
    "min_half_life": 2.0, "max_half_life": 40.0, "beta_min": 0.2, "beta_max": 5.0,
    "min_sigma_bps": 20.0, "max_pairs": 20,
    "entry_z": 2.0, "exit_z": 0.0, "time_stop_hl_mult": 2.0, "max_hold_days": None,
    "stop_z": None, "gross_per_pair": 2.0, "max_gross": 2.0,
    "min_price": 5.0, "min_dollar_volume": 5e6, "distance_keep": 1000,
    "pair_types": ["stock", "etf", "twin"],
}


def _p(params: dict) -> dict:
    return {**DEFAULTS, **{k: v for k, v in params.items() if v is not None or k in DEFAULTS}}


# ---------------------------------------------------------------------------- universe
@dataclass
class Universe:
    """Candidate structure from outside the price frame (local store).

    ``groups``: ticker -> group (sector, ``ETF:<theme>``); tickers without a group are not
    paired except through ``pairs``. ``pairs``: explicit candidate pairs (share-class twins).
    ``eligible``: optional bool frame (dates x tickers); the row at or before a formation date
    says who may be used then (membership, price, liquidity). Missing tickers = not eligible.
    """
    groups: dict[str, str]
    pairs: list[tuple[str, str]] = field(default_factory=list)
    eligible: pd.DataFrame | None = None
    description: str = ""

    @property
    def key(self) -> str:
        h = hashlib.blake2b(digest_size=12)
        h.update(json.dumps([sorted(self.groups.items()), sorted(map(list, self.pairs))]).encode())
        if self.eligible is not None:
            e = self.eligible
            h.update(json.dumps([list(map(str, e.columns)), [str(d) for d in e.index]]).encode())
            h.update(np.ascontiguousarray(e.to_numpy(dtype=bool)).tobytes())
        return h.hexdigest()


def universe_from_params(params: dict, columns) -> Universe:
    """Fallback without a store: ``groups`` from config (or one group of all columns)."""
    cols = list(columns)
    groups: dict[str, str] = {}
    cfg = params.get("groups")
    if cfg:
        for g, members in cfg.items():
            for t in members:
                if t in cols:
                    groups.setdefault(t, str(g))
    else:
        bench = params.get("exclude") or []
        groups = {t: "all" for t in cols if t not in bench}
    pairs = [(a, b) for a, b in (params.get("explicit_pairs") or []) if a in cols and b in cols]
    return Universe(groups=groups, pairs=pairs,
                    description="config groups" if cfg else "one group of all tickers")


def share_class_twins(tickers) -> list[tuple[str, str]]:
    """Share-class twins in a ticker list: same root after a ``-X`` class suffix (BRK-A/BRK-B,
    LEN/LEN-B), one ticker plus one letter (GOOG/GOOGL, FOX/FOXA, Z/ZG) or the same stem with a
    different final class letter (LBRDA/LBRDK). Meant for curated lists such as
    ``extra_tickers``, not for a whole exchange."""
    ts = sorted(dict.fromkeys(tickers))
    out = []
    for i, a in enumerate(ts):
        for b in ts[i + 1:]:
            ra, rb = re.sub(r"-[A-Z]$", "", a), re.sub(r"-[A-Z]$", "", b)
            plain_a, plain_b = "-" not in a, "-" not in b
            twin = (ra == rb) and a != b
            if not twin and plain_a and plain_b:
                s, t = sorted((a, b), key=len)
                twin = (len(t) == len(s) + 1 and t.startswith(s)) or (
                    len(a) == len(b) >= 4 and a[:-1] == b[:-1])
            if twin:
                out.append((a, b))
    return out


def etf_themes(data_config: str | Path | None = None) -> dict[str, str]:
    """ETF -> theme from the comment headers of the ``etfs:`` list in config/data.yaml
    (``# broad US``, ``# SPDR sectors``, ``# bonds`` ...)."""
    p = Path(data_config) if data_config else _ROOT / "config" / "data.yaml"
    if not p.exists():
        return {}
    out, theme, inside = {}, "etf", False
    for line in p.read_text().splitlines():
        if re.match(r"^etfs:\s*$", line):
            inside = True
            continue
        if inside and re.match(r"^\S", line):        # next top-level key
            break
        if not inside:
            continue
        m = re.match(r"^\s*#\s*(.+?)\s*$", line)
        if m:
            theme = m.group(1)
            continue
        m = re.match(r"^\s*-\s*\"?([^\"#\s]+)\"?", line)
        if m:
            out[m.group(1)] = theme
    return out


# ------------------------------------------------------------------- formation schedule
def formation_schedule(index: pd.DatetimeIndex, params: dict) -> list[dict]:
    """Formation dates (month ends) with row positions of the formation and trading windows.

    Formation window: the ``formation_months`` calendar months ending with F's month
    (``f_lo..f_hi`` inclusive, f_hi = row of F). Trading window: the next ``trade_months``
    calendar months (``t_lo..t_hi`` inclusive), cut at the end of the data (``live``).
    """
    p = _p(params)
    fm, tm, step = int(p["formation_months"]), int(p["trade_months"]), int(p["step_months"])
    idx = pd.DatetimeIndex(index)
    if len(idx) < 2:
        return []
    months = idx.to_period("M")
    first = months[0]
    out = []
    for f in month_end_dates(idx):
        per = f.to_period("M")
        if per.ordinal % step:
            continue
        start = per - (fm - 1)
        if start <= first and not (start == first and idx[0].day <= 7):
            continue
        f_hi = int(idx.get_loc(f))
        f_lo = int(np.searchsorted(months.asi8, start.ordinal, side="left"))
        if f_hi - f_lo + 1 < int(p["min_formation_days"]) or f_hi + 1 >= len(idx):
            continue
        end = per + tm
        t_hi = int(np.searchsorted(months.asi8, end.ordinal, side="right")) - 1
        out.append({"date": f, "f_lo": f_lo, "f_hi": f_hi, "t_lo": f_hi + 1, "t_hi": t_hi,
                    "live": idx[-1] < end.end_time.normalize()})
    return out


def n_overlap(params: dict) -> int:
    p = _p(params)
    return max(1, math.ceil(int(p["trade_months"]) / int(p["step_months"])))


# ------------------------------------------------------------------- statistics (batched)
def _mackinnon_p(t: np.ndarray) -> np.ndarray:
    """MacKinnon (1994/2010) asymptotic p-value of the Engle-Granger t-statistic, constant
    term, two variables: statsmodels' ``mackinnonp(t, "c", N=2)``, vectorised."""
    t = np.asarray(t, dtype=float)
    try:
        from statsmodels.tsa.adfvalues import (
            _tau_largeps,
            _tau_maxs,
            _tau_mins,
            _tau_smallps,
            _tau_stars,
        )
    except ImportError:  # private names moved: fall back to the scalar function
        from statsmodels.tsa.adfvalues import mackinnonp
        return np.array([mackinnonp(x, regression="c", N=2) for x in t])
    n = 1  # N - 1
    small = np.asarray(_tau_smallps["c"][n])[::-1]
    large = np.asarray(_tau_largeps["c"][n])[::-1]
    out = np.where(t <= _tau_stars["c"][n], norm.cdf(np.polyval(small, t)),
                   norm.cdf(np.polyval(large, t)))
    out = np.where(t > _tau_maxs["c"][n], 1.0, out)
    out = np.where(t < _tau_mins["c"][n], 0.0, out)
    return np.where(np.isfinite(t), out, np.nan)


def adf_tstat(e: np.ndarray, lags: int = 1) -> np.ndarray:
    """ADF t-statistic without constant on each column of ``e`` (T x P), ``lags`` lagged
    differences: the regression statsmodels' ``coint`` runs on the residual."""
    e = np.asarray(e, dtype=float)
    d = np.diff(e, axis=0)
    p = int(lags)
    y = d[p:]                                     # (n, P)
    xs = [e[p:-1]] + [d[p - k:len(d) - k] for k in range(1, p + 1)]
    X = np.stack(xs, axis=2)                      # (n, P, k)
    n, k = y.shape[0], X.shape[2]
    xtx = np.einsum("npi,npj->pij", X, X)
    xty = np.einsum("npi,np->pi", X, y)
    with np.errstate(all="ignore"):
        inv = np.linalg.pinv(xtx)
        b = np.einsum("pij,pj->pi", inv, xty)
        resid = y - np.einsum("npi,pi->np", X, b)
        s2 = (resid ** 2).sum(axis=0) / max(n - k, 1)
        se = np.sqrt(s2 * inv[:, 0, 0])
        return b[:, 0] / se


def half_life(s: np.ndarray) -> np.ndarray:
    """AR(1) half-life of each column (days): Delta s = c + lambda s_{t-1};
    hl = -ln 2 / ln(1 + lambda); inf when the series does not revert."""
    s = np.asarray(s, dtype=float)
    x, y = s[:-1], np.diff(s, axis=0)
    xm, ym = x - x.mean(axis=0), y - y.mean(axis=0)
    with np.errstate(all="ignore"):
        lam = (xm * ym).sum(axis=0) / (xm ** 2).sum(axis=0)
        phi = 1.0 + lam
        return np.where((phi > 0) & (phi < 1), -LN2 / np.log(phi), np.inf)


def bh_reject(p: np.ndarray, alpha: float) -> np.ndarray:
    """Benjamini-Hochberg step-up: boolean mask of rejected nulls at FDR ``alpha``."""
    p = np.asarray(p, dtype=float)
    m = len(p)
    out = np.zeros(m, dtype=bool)
    if m == 0:
        return out
    q = np.where(np.isfinite(p), p, 1.0)
    order = np.argsort(q, kind="stable")
    ok = q[order] <= alpha * np.arange(1, m + 1) / m
    if ok.any():
        out[order[: int(np.nonzero(ok)[0].max()) + 1]] = True
    return out


# --------------------------------------------------------------------------- formation
def _candidate_pairs(P: np.ndarray, rows: slice, cols: np.ndarray, gid: np.ndarray,
                     explicit: list[tuple[int, int]], p: dict, prefilter: bool,
                     order: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """Within-group pairs and explicit pairs, leg A = alphabetically first (``order`` =
    alphabetical rank of each column).
    With ``prefilter``: return-correlation floor and per-group cap."""
    A, B, C = [], [], []
    win = P[rows]
    for g in np.unique(gid[cols]):
        if g < 0:
            continue
        m = cols[gid[cols] == g]
        if len(m) < 2:
            continue
        iu, ju = np.triu_indices(len(m), 1)
        if prefilter:
            r = np.diff(np.log(win[:, m]), axis=0)
            with np.errstate(all="ignore"):
                c = np.corrcoef(r.T)[iu, ju]
            keep = np.nonzero(np.nan_to_num(c, nan=-1) >= float(p["prefilter_min_corr"]))[0]
            cap = int(p["prefilter_max_per_group"])
            if len(keep) > cap:
                keep = keep[np.argsort(-c[keep], kind="stable")[:cap]]
            A.append(m[iu[keep]])
            B.append(m[ju[keep]])
            C.append(c[keep])
        else:
            A.append(m[iu])
            B.append(m[ju])
            C.append(np.full(len(iu), np.nan))
    have = set(cols.tolist())
    seen = set(zip(np.concatenate(A).tolist(), np.concatenate(B).tolist(), strict=True)) \
        if A else set()
    ex = [(a, b) for a, b in explicit if a in have and b in have and (a, b) not in seen]
    if ex:
        A.append(np.array([a for a, _ in ex]))
        B.append(np.array([b for _, b in ex]))
        C.append(np.full(len(ex), np.nan))
    if not A:
        z = np.zeros(0, dtype=int)
        return z, z, np.zeros(0)
    A, B = np.concatenate(A).astype(int), np.concatenate(B).astype(int)
    swap = order[A] > order[B]                     # leg A = alphabetically first ticker
    A[swap], B[swap] = B[swap], A[swap].copy()
    return A, B, np.concatenate(C).astype(float)


def _form_coint(P, L, f, cols, gid, explicit, p, order) -> dict:
    rows = slice(f["f_lo"], f["f_hi"] + 1)
    a, b, corr = _candidate_pairs(P, rows, cols, gid, explicit, p, True, order)
    n_cand = _n_candidates(cols, gid, explicit)
    if len(a) == 0:
        return {"n_candidates": n_cand, "n_tests": 0, "a": a, "b": b}
    Y, X = L[rows][:, a], L[rows][:, b]
    xm, ym = X - X.mean(axis=0), Y - Y.mean(axis=0)
    with np.errstate(all="ignore"):
        beta = (xm * ym).sum(axis=0) / (xm ** 2).sum(axis=0)
    alpha = Y.mean(axis=0) - beta * X.mean(axis=0)
    e = Y - alpha - beta * X
    t = adf_tstat(e, int(p["adf_lags"]))
    sigma = e.std(axis=0, ddof=1)
    return {"n_candidates": n_cand, "n_tests": len(a), "a": a, "b": b, "corr": corr,
            "beta": beta, "alpha": alpha, "sigma": sigma, "t": t, "pvalue": _mackinnon_p(t),
            "half_life": half_life(e)}


def _form_distance(P, L, f, cols, gid, explicit, p, order) -> dict:
    rows = slice(f["f_lo"], f["f_hi"] + 1)
    a, b, _ = _candidate_pairs(P, rows, cols, gid, explicit, p, False, order)
    n_cand = _n_candidates(cols, gid, explicit)
    if len(a) == 0:
        return {"n_candidates": n_cand, "n_tests": 0, "a": a, "b": b}
    win = P[rows]
    with np.errstate(all="ignore"):               # columns that are not candidates may be NaN
        norm_ = win / win[0]
    # SSD and spread sigma from column moments (no T x pairs matrix for ~20k pairs)
    sq = (norm_ ** 2).sum(axis=0)
    ssd = np.empty(len(a))
    sig = np.empty(len(a))
    T = norm_.shape[0]
    mu = norm_.mean(axis=0)
    chunk = 20000
    for s in range(0, len(a), chunk):
        ia, ib = a[s:s + chunk], b[s:s + chunk]
        cross = np.einsum("ti,ti->i", norm_[:, ia], norm_[:, ib])
        ssd[s:s + chunk] = sq[ia] + sq[ib] - 2 * cross
        var = (ssd[s:s + chunk] / T - (mu[ia] - mu[ib]) ** 2) * T / (T - 1)
        sig[s:s + chunk] = np.sqrt(np.maximum(var, 0))
    keep = np.argsort(ssd, kind="stable")[: int(p["distance_keep"])]
    a, b, ssd, sig = a[keep], b[keep], ssd[keep], sig[keep]
    spread = norm_[:, a] - norm_[:, b]
    return {"n_candidates": n_cand, "n_tests": len(keep), "a": a, "b": b, "ssd": ssd,
            "sigma": sig, "beta": np.ones(len(a)), "half_life": half_life(spread)}


def _n_candidates(cols, gid, explicit) -> int:
    g = gid[cols]
    g = g[g >= 0]
    _, counts = np.unique(g, return_counts=True)
    return int((counts * (counts - 1) // 2).sum()) + len(explicit)


def choose(stats: dict, params: dict) -> dict:
    """Apply the trading-independent filters to one formation's statistics and rank.
    Returns the selected rows (at most ``max_pairs``) and the counts at each step."""
    p = _p(params)
    n = stats["n_tests"]
    out = {"n_candidates": stats["n_candidates"], "n_tests": n, "n_survivors": 0,
           "n_eligible": 0, "sel": np.zeros(0, dtype=int)}
    if n == 0:
        return out
    beta = stats["beta"]
    if p["method"] == "coint":
        if p["selection"] == "fdr":
            sig = bh_reject(stats["pvalue"], float(p["fdr_alpha"]))
        elif p["selection"] == "tstat":
            sig = np.nan_to_num(stats["t"], nan=0.0) <= float(p["t_threshold"])
        else:
            raise ValueError(f"unknown selection {p['selection']!r}")
        hl = stats["half_life"]
        unit = stats["sigma"] / (1 + np.abs(beta))
        ok = (sig & (hl >= float(p["min_half_life"])) & (hl <= float(p["max_half_life"]))
              & (beta >= float(p["beta_min"])) & (beta <= float(p["beta_max"]))
              & (unit >= float(p["min_sigma_bps"]) / 1e4))
        idx = np.nonzero(ok)[0]
        idx = idx[np.argsort(stats["t"][idx], kind="stable")]
        out["n_survivors"] = int(sig.sum())
    else:
        unit = stats["sigma"] / 2
        ok = unit >= float(p["min_sigma_bps"]) / 1e4
        idx = np.nonzero(ok)[0]
        idx = idx[np.argsort(stats["ssd"][idx], kind="stable")]
        out["n_survivors"] = int(ok.sum())
    types = p.get("pair_types")
    if types is not None and set(types) != set(PAIR_TYPES):
        idx = idx[np.isin(stats["type"][idx], list(types))]
    out["n_eligible"] = len(idx)
    out["sel"] = idx[: int(p["max_pairs"])]
    return out


PAIR_TYPES = ("stock", "etf", "twin")


def _pair_types(a: np.ndarray, b: np.ndarray, cols: list[str], uni: Universe) -> np.ndarray:
    """``twin`` for explicit pairs, ``etf`` when leg A's group is an ETF theme
    (``ETF:...``), else ``stock``."""
    ex = {tuple(sorted(pr)) for pr in uni.pairs}
    out = []
    for i, j in zip(a.tolist(), b.tolist(), strict=True):
        x, y = cols[i], cols[j]
        if tuple(sorted((x, y))) in ex:
            out.append("twin")
        elif str(uni.groups.get(x, "")).startswith("ETF:"):
            out.append("etf")
        else:
            out.append("stock")
    return np.array(out, dtype=object)


# ---------------------------------------------------------------------------- cache
_CACHE: OrderedDict = OrderedDict()
_CACHE_SIZE = 6
_SEL_KEYS = ("method", "formation_months", "trade_months", "step_months", "min_formation_days",
             "prefilter_min_corr", "prefilter_max_per_group", "adf_lags", "distance_keep")


def _fingerprint(prices: pd.DataFrame) -> str:
    h = hashlib.blake2b(digest_size=16)
    h.update(json.dumps([list(map(str, prices.columns)), str(prices.index[0]),
                         str(prices.index[-1]), len(prices)]).encode())
    h.update(np.ascontiguousarray(prices.to_numpy(dtype=float)).tobytes())
    h.update(prices.index.asi8.tobytes())
    return h.hexdigest()


def formation_stats(prices: pd.DataFrame, params: dict, universe: Universe | None = None
                    ) -> tuple[list[dict], list[dict]]:
    """Schedule and per-formation statistics; cached on (prices, universe, selection params),
    so a grid over trading parameters (entry/exit, FDR level, max pairs) reuses them."""
    p = _p(params)
    uni = universe if universe is not None else universe_from_params(p, prices.columns)
    key = (_fingerprint(prices), uni.key, json.dumps({k: p[k] for k in _SEL_KEYS}, default=str))
    if key in _CACHE:
        _CACHE.move_to_end(key)
        return _CACHE[key]
    cols = list(prices.columns)
    P = prices.to_numpy(dtype=float)
    with np.errstate(all="ignore"):
        L = np.log(np.where(P > 0, P, np.nan))
    names = sorted(set(uni.groups.values()))
    gmap = {g: i for i, g in enumerate(names)}
    gid = np.array([gmap.get(uni.groups.get(c), -1) for c in cols])
    pos = {c: i for i, c in enumerate(cols)}
    explicit = [tuple(sorted((pos[a], pos[b]))) for a, b in uni.pairs if a in pos and b in pos]
    in_pair = np.zeros(len(cols), dtype=bool)
    for a, b in explicit:
        in_pair[[a, b]] = True
    elig = None
    if uni.eligible is not None:
        elig = uni.eligible.reindex(columns=cols, fill_value=False).astype(bool).sort_index()
    order = np.argsort(np.argsort(np.array(cols, dtype=str), kind="stable"), kind="stable")
    sched = formation_schedule(prices.index, p)
    form = _form_coint if p["method"] == "coint" else _form_distance
    stats = []
    for f in sched:
        rows = slice(f["f_lo"], f["f_hi"] + 1)
        ok = np.isfinite(L[rows]).all(axis=0) & ((gid >= 0) | in_pair)
        if elig is not None:
            k = elig.index.searchsorted(f["date"], side="right") - 1
            ok &= elig.iloc[k].to_numpy() if k >= 0 else False
        c = np.nonzero(ok)[0]
        st = form(P, L, f, c, gid, explicit, p, order)
        st["type"] = _pair_types(st["a"], st["b"], cols, uni)
        stats.append(st)
    _CACHE[key] = (sched, stats)
    while len(_CACHE) > _CACHE_SIZE:
        _CACHE.popitem(last=False)
    return sched, stats


# ---------------------------------------------------------------------------- trading
EXIT_REASONS = ("mean_cross", "time_stop", "window_end", "stop_z", "no_price")


def simulate(prices: pd.DataFrame, params: dict, universe: Universe | None = None) -> dict:
    """Weights (T x N ndarray), the trade log and per-formation diagnostics."""
    p = _p(params)
    sched, stats = formation_stats(prices, p, universe)
    P = prices.to_numpy(dtype=float)
    T, N = P.shape
    W = np.zeros((T, N))
    slot = 1.0 / (n_overlap(p) * int(p["max_pairs"]))
    gross = float(p["gross_per_pair"])
    coint = p["method"] == "coint"

    # one column per (formation, selected pair), padded to the longest trading window
    cols_a, cols_b, beta, alpha, sig, hl, t0, t1, fidx, rank, ptype = ([] for _ in range(11))
    formations = []
    for k, (f, st) in enumerate(zip(sched, stats, strict=True)):
        ch = choose(st, p)
        sel = ch["sel"]
        formations.append({"date": f["date"], **{x: ch[x] for x in (
            "n_candidates", "n_tests", "n_survivors", "n_eligible")}, "n_selected": len(sel)})
        if f["t_lo"] > f["t_hi"]:
            continue
        for r, j in enumerate(sel):
            cols_a.append(st["a"][j])
            cols_b.append(st["b"][j])
            ptype.append(st["type"][j])
            beta.append(st["beta"][j])
            alpha.append(st["alpha"][j] if coint else 0.0)
            sig.append(st["sigma"][j])
            hl.append(st["half_life"][j])
            t0.append(f["t_lo"])
            t1.append(f["t_hi"])
            fidx.append(k)
            rank.append(r)
    C = len(cols_a)
    trades = []
    if C:
        ca, cb = np.array(cols_a), np.array(cols_b)
        beta, alpha, sig, hl = map(np.asarray, (beta, alpha, sig, hl))
        t0, t1 = np.array(t0), np.array(t1)
        H = int((t1 - t0).max()) + 1
        h = np.arange(H)[:, None]
        rows = np.minimum(t0[None, :] + h, T - 1)
        inwin = (t0[None, :] + h) <= t1[None, :]
        pa, pb = P[rows, ca[None, :]], P[rows, cb[None, :]]
        pa = np.where(inwin, pa, np.nan)
        pb = np.where(inwin, pb, np.nan)
        with np.errstate(all="ignore"):
            if coint:
                z = (np.log(pa) - beta * np.log(pb) - alpha) / sig
                ga, gb = gross / (1 + beta), gross * beta / (1 + beta)
            else:
                base_a, base_b = P[t0 - 1, ca], P[t0 - 1, cb]      # formation end F
                z = (pa / base_a - pb / base_b) / sig
                ga = gb = np.full(C, gross / 2)
        last = np.where(inwin, h, -1).max(axis=0)                  # last row of each window
        window_closes = (t1 <= T - 1) & ~np.array([sched[i]["live"] for i in fidx])
        mult = p["time_stop_hl_mult"]
        maxh = np.full(C, np.inf)
        if mult is not None:
            maxh = np.minimum(maxh, np.ceil(float(mult) * np.where(np.isfinite(hl), hl, np.inf)))
        if p["max_hold_days"] is not None:
            maxh = np.minimum(maxh, float(p["max_hold_days"]))
        entry_z, exit_z = float(p["entry_z"]), float(p["exit_z"])
        stop_z = None if p["stop_z"] is None else float(p["stop_z"])

        pos = np.zeros(C)
        held = np.zeros(C)
        retired = np.zeros(C, dtype=bool)
        ent_h = np.full(C, -1)
        ent_a, ent_b = np.full(C, np.nan), np.full(C, np.nan)
        last_a, last_b = np.full(C, np.nan), np.full(C, np.nan)
        ent_z = np.zeros(C)
        WA, WB = np.zeros((H, C)), np.zeros((H, C))

        def close(mask, hh, reason, pxa, pxb):
            for c in np.nonzero(mask)[0]:
                ret = pos[c] * (ga[c] * (pxa[c] / ent_a[c] - 1) - gb[c] * (pxb[c] / ent_b[c] - 1))
                trades.append((c, int(ent_h[c]), hh, reason, float(ret), float(ent_z[c])))

        for hh in range(H):
            a_now, b_now, zh = pa[hh], pb[hh], z[hh]
            live = inwin[hh]
            valid = live & np.isfinite(a_now) & np.isfinite(b_now)
            # rows past a window's end (padding, or past the data for a live window) do nothing
            is_open = (pos != 0) & live
            held[is_open] += 1
            # a leg without a price: close at the last available prices
            gone = is_open & ~valid
            close(gone, hh, "no_price", last_a, last_b)
            pos[gone] = 0
            retired |= gone
            is_open = (pos != 0) & live
            ending = is_open & (hh == last) & window_closes
            stopped = np.zeros(C, dtype=bool) if stop_z is None else \
                is_open & ~ending & (np.abs(zh) >= stop_z)
            crossed = is_open & ~ending & ~stopped & (
                ((pos > 0) & (zh >= -exit_z)) | ((pos < 0) & (zh <= exit_z)))
            timed = is_open & ~ending & ~stopped & ~crossed & (held >= maxh)
            for mask, why in ((ending, "window_end"), (stopped, "stop_z"),
                              (crossed, "mean_cross"), (timed, "time_stop")):
                if mask.any():
                    close(mask, hh, why, a_now, b_now)
                    pos[mask] = 0
            retired |= stopped | timed
            # entries (not on the window's last day, not after a stop in this window)
            can = (pos == 0) & ~retired & valid & (hh < last) & (np.abs(zh) >= entry_z)
            if stop_z is not None:
                can &= np.abs(zh) < stop_z
            if can.any():
                pos[can] = -np.sign(zh[can])
                held[can] = 0
                ent_h[can] = hh
                ent_a[can], ent_b[can] = a_now[can], b_now[can]
                ent_z[can] = zh[can]
            is_open = pos != 0
            last_a = np.where(valid, a_now, last_a)
            last_b = np.where(valid, b_now, last_b)
            with np.errstate(all="ignore"):
                WA[hh] = np.where(is_open, pos * slot * ga * a_now / ent_a, 0.0)
                WB[hh] = np.where(is_open, -pos * slot * gb * b_now / ent_b, 0.0)
        # trades still open at the end of the data
        open_now = pos != 0
        for c in np.nonzero(open_now)[0]:
            hh = int(last[c])
            ret = pos[c] * (ga[c] * (last_a[c] / ent_a[c] - 1) - gb[c] * (last_b[c] / ent_b[c] - 1))
            trades.append((c, int(ent_h[c]), None, "open", float(ret), float(ent_z[c])))
        valid_rows = inwin & np.isfinite(WA) & np.isfinite(WB)
        rr, cc = np.nonzero(valid_rows)
        tr = t0[cc] + rr
        np.add.at(W, (tr, ca[cc]), WA[rr, cc])
        np.add.at(W, (tr, cb[cc]), WB[rr, cc])
        z_last = np.where(np.isfinite(z), z, np.nan)
    g = np.abs(W).sum(axis=1)
    cap = float(p["max_gross"])
    over = g > cap
    if over.any():
        W[over] *= (cap / g[over])[:, None]

    names = list(prices.columns)
    idx = prices.index
    log = []
    for c, eh, xh, why, ret, ez in trades:
        k = fidx[c]
        ent = t0[c] + eh
        ext = None if xh is None else t0[c] + xh
        log.append({"formation": sched[k]["date"], "a": names[cols_a[c]], "b": names[cols_b[c]],
                    "rank": rank[c], "side": "long_a" if ez < 0 else "short_a",
                    "entry": idx[ent], "exit": None if ext is None else idx[ext],
                    "days": int((ext if ext is not None else t0[c] + last[c]) - ent),
                    "reason": why, "ret": ret, "entry_z": ez, "beta": float(beta[c]),
                    "half_life": float(hl[c]), "sigma": float(sig[c]),
                    "type": str(ptype[c])})
    log.sort(key=lambda t: (t["entry"], t["a"], t["b"]))
    active = []
    if C:
        for c in range(C):
            if sched[fidx[c]]["live"] and last[c] >= 0 and t0[c] + last[c] == T - 1:
                zz = z_last[last[c], c]
                active.append({"formation": sched[fidx[c]]["date"], "a": names[cols_a[c]],
                               "b": names[cols_b[c]], "beta": float(beta[c]),
                               "half_life": float(hl[c]), "z": float(zz),
                               "position": int(pos[c])})
    return {"weights": W, "trades": log, "formations": formations, "active": active,
            "slot": slot, "n_portfolios": n_overlap(p)}


# ------------------------------------------------------------------ local-store universe
KNOWN_BIASES = [
    "Survivorship: the store has no delisted stocks. Point-in-time S&P 500 members that later "
    "delisted are missing from the candidates; for pairs this drops legs that collapsed, which "
    "a long-loser / short-winner strategy would have held, so results are likely biased up.",
    "Sector map is today's iShares (IWV) classification, not point in time.",
    "Yahoo adjusted prices (splits and dividends back-adjusted with today's factors). The "
    "liquidity floor uses the split-adjusted price without dividend adjustment x volume; with a "
    "source that has no raw close it would use adjusted close x volume, which later dividends "
    "shrink.",
    "Ticker reuse in old S&P 500 membership data: an old member's ticker can map to a "
    "different, current company in the store.",
    "No short-borrow fees, no hard-to-borrow constraints, no cash yield on unused capital or "
    "short proceeds; costs are the engine's per-turnover rate only.",
    "Engine costs are charged on the daily weight change, which includes the price drift of "
    "held legs (no actual trade): a small overstatement of costs.",
]


def research_data(params: dict, source: str = "local", start: str = "2000-01-01",
                  store=None) -> tuple[pd.DataFrame, Universe | None, dict]:
    """Prices and the candidate universe for a research run (``scripts/run_validation.py``).

    ``local``: point-in-time S&P 500 members (sector from the store's universe file), curated
    ETFs grouped by their theme in config/data.yaml, share-class twins from ``extra_tickers``;
    eligibility at each month end = member (stocks) and raw close >= ``min_price`` and median
    dollar volume over the formation window >= ``min_dollar_volume``. Other sources: the
    config's tickers and groups (no eligibility filter).
    """
    import yaml

    from .. import store as st
    from ..data import load_prices

    p = _p(params)
    if source != "local":
        px = load_prices(tickers(params), start, source=source).ffill(limit=5)
        return px, None, {"universe": "config groups", "n_tickers": int(px.shape[1])}

    uni = st.read_universe(store)
    mem = st.read_membership(store)
    have = set(st.list_daily(store))
    dcfg = yaml.safe_load((_ROOT / "config" / "data.yaml").read_text())
    themes = {t: f"ETF:{g}" for t, g in etf_themes().items() if t in have}
    twins = [(a, b) for a, b in share_class_twins(dcfg.get("extra_tickers") or [])
             if a in have and b in have]
    sector = {r.ticker: r.sector for r in uni.itertuples() if r.type == "stock" and r.sector}
    members = sorted(set(mem["ticker"]) & have)
    load = sorted(set(members) | set(themes) | {t for pr in twins for t in pr})
    panel = st.read_daily(load, start=start, fields=("close", "close_raw", "volume"),
                          store=store)
    close = panel["close"].sort_index()
    close = close.loc[:, close.notna().any()]
    px = close.ffill(limit=5)
    cols = list(px.columns)
    groups = {t: sector[t] for t in cols if t in sector}
    groups.update({t: g for t, g in themes.items() if t in cols})

    # eligibility at month ends (information up to that date only)
    ends = month_end_dates(px.index)
    raw = panel["close_raw"].reindex(index=px.index, columns=cols)
    dvol = st.dollar_volume(panel["close"], panel["close_raw"], panel["volume"]) \
        .reindex(index=px.index, columns=cols)
    fm = int(p["formation_months"])
    pos = px.index.get_indexer(ends)
    elig = np.zeros((len(ends), len(cols)), dtype=bool)
    is_stock = np.array([t not in themes for t in cols])
    twin_set = {t for pr in twins for t in pr}
    is_twin = np.array([t in twin_set for t in cols])
    rawv, dv = raw.to_numpy(), dvol.to_numpy()
    cover = []
    for k, (d, i) in enumerate(zip(ends, pos, strict=True)):
        lo = px.index.searchsorted(d - pd.DateOffset(months=fm), side="right")
        with warnings.catch_warnings():               # all-NaN columns: not yet listed
            warnings.simplefilter("ignore", RuntimeWarning)
            med = np.nanmedian(dv[lo:i + 1], axis=0)
        liquid = (rawv[i] >= float(p["min_price"])) & (med >= float(p["min_dollar_volume"]))
        on = set(st.members_on(d, mem))
        member = np.array([t in on for t in cols])
        elig[k] = liquid & ((member & is_stock) | ~is_stock | is_twin)
        n_on = len(on)
        with_data = sum(1 for t in on if t in px.columns and np.isfinite(px.at[d, t]))
        cover.append({"date": d, "members": n_on, "with_price": with_data,
                      "with_sector": sum(1 for t in on if t in px.columns
                                         and np.isfinite(px.at[d, t]) and t in sector)})
    eligible = pd.DataFrame(elig, index=ends, columns=cols)
    cov = pd.DataFrame(cover)
    cov["year"] = cov["date"].dt.year
    by_year = cov.groupby("year")[["members", "with_price", "with_sector"]].mean()
    by_year["share_with_price"] = by_year["with_price"] / by_year["members"]
    by_year["share_with_sector"] = by_year["with_sector"] / by_year["members"]
    info = {
        "universe": ("point-in-time S&P 500 members (sector = today's iShares IWV "
                     "classification), curated ETFs grouped by theme (config/data.yaml), "
                     "share-class twins from extra_tickers"),
        "n_tickers": len(cols), "n_member_tickers_ever": int(mem["ticker"].nunique()),
        "n_member_tickers_in_store": len(members), "n_etfs": len(themes),
        "n_twin_pairs": len(twins), "twins": [f"{a}/{b}" for a, b in twins],
        "membership_coverage_by_year": by_year.round(3).reset_index().to_dict("records"),
    }
    desc = f"{len(groups)} grouped tickers, {len(twins)} twin pairs, store eligibility"
    return px, Universe(groups=groups, pairs=twins, eligible=eligible, description=desc), info


# ------------------------------------------------------------------------ interface
def tickers(params: dict) -> list[str]:
    out = {t for members in (params.get("groups") or {}).values() for t in members}
    out |= {t for pair in (params.get("explicit_pairs") or []) for t in pair}
    return sorted(out)


def rules(params: dict) -> list[dict]:
    p = _p(params)
    if p["method"] == "coint":
        sel = (f"Benjamini-Hochberg FDR {p['fdr_alpha']:.0%}" if p["selection"] == "fdr"
               else f"t <= {p['t_threshold']}")
        pick = [
            {"step": "Pre-filter", "label": "Return correlation within the group",
             "value": f">= {p['prefilter_min_corr']} · max {p['prefilter_max_per_group']} "
                      "pairs per group"},
            {"step": "Select", "label": "Engle-Granger on log prices, all tests of the date",
             "value": f"{sel} · half-life {p['min_half_life']:g}-{p['max_half_life']:g} d · "
                      f"beta {p['beta_min']:g}-{p['beta_max']:g}"},
        ]
        stop = (f"{p['time_stop_hl_mult']:g} x half-life" if p["time_stop_hl_mult"] is not None
                else "-")
    else:
        pick = [{"step": "Select", "label": "Distance: sum of squared deviations of "
                 "normalised prices", "value": "smallest first"}]
        stop = f"{p['max_hold_days']} d" if p["max_hold_days"] is not None else "-"
    return [
        {"step": "Universe", "label": "Same-sector stocks, ETF themes, share-class twins",
         "value": f"price >= ${p['min_price']:g} · median $ volume >= "
                  f"${p['min_dollar_volume'] / 1e6:g}M (local store)"},
        {"step": "Windows", "label": "Formation · trading · new portfolio every",
         "value": f"{p['formation_months']} m · {p['trade_months']} m · {p['step_months']} m"},
        *pick,
        {"step": "Cap", "label": "Pairs per portfolio",
         "value": f"top {p['max_pairs']} · spread sigma >= {p['min_sigma_bps']:g} bp"},
        {"step": "Entry", "label": "Spread z (mean, sigma, hedge fixed at formation)",
         "value": f"|z| >= {p['entry_z']}"},
        {"step": "Exit", "label": "Mean crossing · time stop · z stop · window end",
         "value": f"|z| <= {p['exit_z']} · {stop} · "
                  f"{p['stop_z'] if p['stop_z'] is not None else '-'} · {p['trade_months']} m"},
        {"step": "Sizing", "label": "Committed capital per pair slot",
         "value": f"1/({n_overlap(p)} x {p['max_pairs']}) · gross {p['gross_per_pair']:g}x "
                  f"slot · cap {p['max_gross']:g}"},
    ]


def trade_stats(trades: list[dict]) -> dict:
    closed = [t for t in trades if t["reason"] != "open"]
    n = len(closed)
    reasons = {r: sum(t["reason"] == r for t in closed) for r in EXIT_REASONS}
    rets = np.array([t["ret"] for t in closed])
    return {"trades": n, "open": len(trades) - n,
            "win_rate": float((rets > 0).mean()) if n else None,
            "avg_ret": float(rets.mean()) if n else None,
            "avg_days": float(np.mean([t["days"] for t in closed])) if n else None,
            "exit_share": {r: (v / n if n else None) for r, v in reasons.items()}}


def validation_report(out: StrategyOutput, bt, cost_bps: float) -> dict:
    """Trade and formation statistics of a ``run(..., detail=True)`` for the result snapshot.

    Trade returns are per unit of slot capital, before costs (``ret``) and after an estimated
    round-trip cost of 2 x gross_per_pair x cost (``ret_net``). ``drift_turnover_share``: the
    part of the engine's turnover that is price drift of held legs, not trading.
    """
    x = out.extras
    tl = pd.DataFrame(x.get("trade_log") or [])
    fl = pd.DataFrame(x.get("formation_log") or [])
    rep: dict = {}
    if len(tl):
        closed = tl[tl["reason"] != "open"].copy()
        gross_pp = 2.0 * float(_gross_from(out))
        closed["ret_net"] = closed["ret"] - gross_pp * cost_bps / 1e4
        closed["year"] = pd.to_datetime(closed["exit"]).dt.year
        reasons = closed["reason"].value_counts()
        rep["trades"] = {
            "round_trips": int(len(closed)), "open_at_end": int((tl["reason"] == "open").sum()),
            "win_rate_gross": float((closed["ret"] > 0).mean()),
            "win_rate_net": float((closed["ret_net"] > 0).mean()),
            "avg_ret_gross": float(closed["ret"].mean()),
            "avg_ret_net": float(closed["ret_net"].mean()),
            "median_ret_gross": float(closed["ret"].median()),
            "avg_holding_days": float(closed["days"].mean()),
            "median_holding_days": float(closed["days"].median()),
            "exit_share": {r: float(reasons.get(r, 0) / len(closed)) for r in EXIT_REASONS},
            "avg_ret_by_exit": {r: float(closed.loc[closed["reason"] == r, "ret"].mean())
                                for r in EXIT_REASONS if (closed["reason"] == r).any()},
            "distinct_pairs": int(closed[["a", "b"]].drop_duplicates().shape[0]),
            "by_type": {k: {"n": int(len(g)), "avg_ret_gross": float(g["ret"].mean()),
                            "avg_ret_net": float(g["ret_net"].mean()),
                            "win_rate_gross": float((g["ret"] > 0).mean()),
                            "sum_ret_net": float(g["ret_net"].sum()),
                            "avg_holding_days": float(g["days"].mean())}
                        for k, g in closed.groupby("type")},
            "per_year": closed.groupby("year").agg(
                n=("ret", "size"), avg_ret_gross=("ret", "mean"),
                win_rate=("ret", lambda r: float((r > 0).mean()))).round(4)
            .reset_index().to_dict("records"),
            "top_pairs": (closed.assign(pair=closed["a"] + "/" + closed["b"])
                          .groupby("pair")["ret"].agg(["size", "sum"])
                          .sort_values("size", ascending=False).head(15).round(4)
                          .reset_index().to_dict("records")),
        }
        ent = tl["entry"].notna().sum() + tl["exit"].notna().sum()
        trade_turn = float(ent) * gross_pp / 2 * float(x.get("slot", 0))
        eng = float(bt.turnover.sum())
        rep["turnover"] = {"engine_total": eng, "trades_only_est": trade_turn,
                           "drift_turnover_share": (1 - trade_turn / eng) if eng > 0 else None}
    if len(fl):
        rep["formations"] = {
            "n": int(len(fl)),
            **{f"{c}_{s}": float(getattr(fl[c], s)()) for c in
               ("n_candidates", "n_tests", "n_survivors", "n_eligible", "n_selected")
               for s in ("mean", "median", "min", "max")},
            "share_with_zero_survivors": float((fl["n_survivors"] == 0).mean()),
            "survivors_by_year": fl.assign(year=pd.to_datetime(fl["date"]).dt.year)
            .groupby("year")[["n_tests", "n_survivors", "n_selected"]].mean().round(1)
            .reset_index().to_dict("records"),
        }
        rep["formations_table"] = fl.to_dict("records")
    return rep


def _gross_from(out: StrategyOutput) -> float:
    return float(out.extras.get("gross_per_pair", DEFAULTS["gross_per_pair"]))


def _d(x) -> str | None:
    return None if x is None or pd.isna(x) else pd.Timestamp(x).strftime("%Y-%m-%d")


def run(prices: pd.DataFrame, params: dict, universe: Universe | None = None,
        detail: bool = False) -> StrategyOutput:
    sim = simulate(prices, params, universe)
    w = pd.DataFrame(sim["weights"], index=prices.index, columns=prices.columns)
    st = trade_stats(sim["trades"])
    p = _p(params)
    pair = lambda t: f"{t['a']}/{t['b']}"  # noqa: E731
    extras = {
        "kind": "pairs_auto", "method": p["method"],
        "n_trades": st["trades"] + st["open"],          # pair round trips (open ones too)
        "stats": st, "slot": sim["slot"], "n_portfolios": sim["n_portfolios"],
        "gross_per_pair": float(p["gross_per_pair"]), "max_pairs": int(p["max_pairs"]),
        "bands": {"entry": p["entry_z"], "exit": p["exit_z"], "stop": p["stop_z"]},
        "formations": [{**f, "date": _d(f["date"])} for f in sim["formations"][-12:]],
        "active": [{**a, "pair": pair(a), "formation": _d(a["formation"])}
                   for a in sorted(sim["active"], key=lambda a: -abs(a["z"]))[:40]],
        "trades": [{"pair": pair(t), "entry": _d(t["entry"]), "exit": _d(t["exit"]),
                    "days": t["days"], "ret": t["ret"], "reason": t["reason"],
                    "side": t["side"]} for t in sim["trades"][-20:][::-1]],
    }
    if detail:
        extras["trade_log"] = [{**t, "formation": _d(t["formation"]), "entry": _d(t["entry"]),
                                "exit": _d(t["exit"])} for t in sim["trades"]]
        extras["formation_log"] = [{**f, "date": _d(f["date"])} for f in sim["formations"]]
    return StrategyOutput(weights=w, extras=extras)
