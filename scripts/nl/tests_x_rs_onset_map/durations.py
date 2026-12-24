"""How long outperformance lasts (plan, section 7): Kaplan-Meier tables, sectors, drift.

An exit counts at its fill. A series that ends while the episode runs is censored in the tables; in
D (tests 1 and 2) the trade ends there, as in the exit cells.
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from . import stats
from .core import CONFIG, lag, rolling_sum
from .outcomes import LINE_EXITS, Line, holding

SPEC = CONFIG["durations"]
LENGTH = SPEC["cap"]


def _curve(time, seen, column, w):
    """rows of ``w`` x sessions 1..LENGTH: the share of episodes still open after k sessions."""
    k = w.shape[1]
    ended = np.zeros((k, LENGTH + 2))
    left = np.zeros((k, LENGTH + 2))
    np.add.at(ended, (column[seen], time[seen]), 1.0)
    np.add.at(left, (column, time), 1.0)
    risk = left[:, ::-1].cumsum(axis=1)[:, ::-1]          # at risk on session k: time >= k
    d, r = w @ ended, w @ risk
    with np.errstate(invalid="ignore", divide="ignore"):
        step = np.where(r > 0, 1.0 - d / np.maximum(r, 1e-12), 1.0)
    curve = np.cumprod(step[:, 1:LENGTH + 1], axis=1)
    return curve


def _figures(curve: np.ndarray) -> np.ndarray:
    out = []
    for share in (0.75, 0.5, 0.25):                       # lower quartile, median, upper quartile
        hit = curve <= share + 1e-12
        out.append(np.where(hit.any(axis=1), hit.argmax(axis=1) + 1.0, np.inf))
    out += [curve[:, m - 1] for m in SPEC["marks"]]
    return np.column_stack(out)


NAMES = ("quartile_1", "median", "quartile_3", *(f"beyond_{m}" for m in SPEC["marks"]))


def kaplan_meier(time, seen, month, draws: int = stats.DRAWS) -> dict:
    if not len(time):
        return {"episodes": 0, "months": 0}
    present, column = np.unique(month, return_inverse=True)
    point = _figures(_curve(time, seen, column, np.ones((1, len(present)))))[0]
    out = {"episodes": len(time), "months": len(present), "censored": float(1 - seen.mean()),
           **{k: float(x) for k, x in zip(NAMES, point, strict=True)}}
    if len(present) >= stats.LEAST and draws:
        w = stats.weights(len(present), stats.block_length(252), draws)
        boot = np.vstack([_figures(_curve(time, seen, column, w[a:a + 1000]))
                          for a in range(0, draws, 1000)])
        ends = np.quantile(boot, [0.025, 0.975], axis=0, method="nearest")
        for j, name in enumerate(NAMES):
            out[f"{name}_low"], out[f"{name}_high"] = float(ends[0, j]), float(ends[1, j])
    return out


def _sector_lines(study):
    """The sector lines over SPY: their own R onsets and the exits on them (a description)."""
    f, rows = study.f, []
    good = np.isfinite(f.sector_mean)
    d = np.where(good, np.log1p(f.sector_mean) - np.log1p(f.r_spy)[:, None], 0.0)
    x = np.cumsum(d, axis=0)
    n = CONFIG["noise"]
    mean = rolling_sum(d, n) / n
    sd = np.sqrt(np.maximum((rolling_sum(d * d, n) / n - mean ** 2) * n / (n - 1), 0))
    known = rolling_sum(good, n) > 0.8 * n
    sd[~known | (sd < 1e-9)] = np.nan
    line = Line(x, sd, np.full(len(f.codes), len(x) - 1))
    quiet = CONFIG["quiet"]["default"]
    start = f.year >= CONFIG["first_year"]
    for frame in (63, 126):
        z = (x - lag(x, frame)) / (sd * np.sqrt(frame))
        with np.errstate(invalid="ignore"):
            state = (z >= CONFIG["run_threshold"], np.isfinite(z))
        t, i = np.nonzero(f.onset(state, quiet) & start[:, None])
        ok = t + 1 < len(x)
        t, i = t[ok], i[ok]
        hold, seen, _ = holding(line, t, i, frame, LENGTH, LINE_EXITS)
        for name in LINE_EXITS:
            got = kaplan_meier(hold[name], seen[name], f.month[t], draws=0)
            rows.append({"frame": frame, "exit": name, "sector": "all", **got})
            for k, code in enumerate(f.codes):
                own = i == k
                got = kaplan_meier(hold[name][own], seen[name][own], f.month[t[own]], draws=0)
                rows.append({"frame": frame, "exit": name, "sector": code, **got})
    return pd.DataFrame(rows)


def episode_days(study) -> dict:
    """D per joint R onset, L = 63: mean over the two exits of min(time to exit, 252)."""
    kind, frame = SPEC["entry"]
    cell = next(c for c in study.cells if c.name == f"A_{kind}_{frame}")
    ok = study.o.pool[cell.t, cell.i] & (cell.t + 1 + 252 < len(study.o.v))
    t, i = cell.t[ok], cell.i[ok]
    hold, _, _ = holding(study.line, t, i, frame, 252, SPEC["pair"])
    d = np.mean([hold[name] for name in SPEC["pair"]], axis=0) if len(t) else np.zeros(0)
    return {"t": t, "i": i, "d": d, "sector": study.f.data.sector[t, i],
            "year": study.f.year[t], "month": study.f.month[t]}


def _sector_statistic(n, total, year_mean, label, k):
    """``n``, ``total``: sector x year; ``label``: the name each group carries in each year."""
    gap = total - n * year_mean[None, :]
    size = np.bincount(label.ravel(), weights=n.ravel(), minlength=k)
    sums = np.bincount(label.ravel(), weights=gap.ravel(), minlength=k)
    return float((sums ** 2 / np.maximum(size, 1e-12)).sum())


def sector_test(study, e: dict) -> dict:
    """Test 1: do sectors differ, year after year? Names shuffled as groups within each year."""
    if not len(e["d"]):
        return {"statistic": np.nan, "p": 1.0, "rank_correlation": np.nan, "differ": False}
    codes, g = np.unique(e["sector"], return_inverse=True)
    years, y = np.unique(e["year"], return_inverse=True)
    n = np.zeros((len(codes), len(years)))
    total = n.copy()
    np.add.at(n, (g, y), 1.0)
    np.add.at(total, (g, y), e["d"])
    year_mean = total.sum(axis=0) / n.sum(axis=0)
    label = np.tile(np.arange(len(codes))[:, None], (1, len(years)))
    real = _sector_statistic(n, total, year_mean, label, len(codes))
    rng = np.random.default_rng([stats.SEED, 7])
    more = 0
    for _ in range(SPEC["shuffles"]):
        shuffled = rng.permuted(label, axis=0)
        more += _sector_statistic(n, total, year_mean, shuffled, len(codes)) >= real - 1e-9
    means = []
    for half in ("search", "held"):
        ok = study.periods.ok(half, 252)[e["t"]]
        count = np.bincount(g[ok], minlength=len(codes))
        with np.errstate(invalid="ignore", divide="ignore"):
            means.append(np.bincount(g[ok], weights=e["d"][ok], minlength=len(codes)) / count)
    good = np.isfinite(means[0]) & np.isfinite(means[1])
    rho = float(spearmanr(means[0][good], means[1][good]).statistic) if good.sum() > 3 else np.nan
    p = (1 + more) / (1 + SPEC["shuffles"])
    return {"statistic": real, "p": p, "rank_correlation": rho,
            "differ": bool(p <= 0.05 and rho > 0),
            "sector_means": {int(c): {"search": float(a), "held": float(b), "episodes": int(k)}
                             for c, a, b, k in zip(codes, *means, n.sum(axis=1), strict=True)}}


def drift_test(e: dict) -> dict:
    """Test 2: mean D of onsets in 2012 to 2017 minus 2005 to 2011, months as the unit."""
    out, boots, means = {}, [], []
    for name, a, b in (("early", 2005, 2011), ("late", 2012, 2017)):
        ok = (e["year"] >= a) & (e["year"] <= b)
        _, series = stats.month_means(e["d"][ok], e["month"][ok])
        if len(series) < stats.LEAST:
            return {"difference": np.nan, "p": 1.0}
        w = stats.weights(len(series), stats.block_length(252))
        order = np.random.default_rng([stats.SEED, a]).permutation(len(w))
        boots.append((w @ series.astype(np.float32) / len(series))[order])
        means.append(series.mean())
        out[name] = float(series.mean())
    diff = means[1] - means[0]
    boot = boots[1] - boots[0]
    low, high = np.quantile(boot, [0.025, 0.975])
    p = (1 + (np.abs(boot - diff) >= abs(diff)).sum()) / (len(boot) + 1)
    years = np.arange(2005, 2018)
    rolling = {f"{y}-{y + 2}": float(np.median(e["d"][(e["year"] >= y) & (e["year"] <= y + 2)]))
               for y in years if y + 2 <= 2017 and ((e["year"] >= y) & (e["year"] <= y + 2)).any()}
    errors = {"three_years": [], "all_years": []}
    by_year = {y: e["d"][e["year"] == y].mean() for y in years if (e["year"] == y).any()}
    for y in range(2008, 2018):
        if y not in by_year:
            continue
        for name, first in (("three_years", y - 3), ("all_years", 2005)):
            past = e["d"][(e["year"] >= first) & (e["year"] < y)]
            if len(past):
                errors[name].append((by_year[y] - past.mean()) ** 2)
    return {**out, "difference": float(diff), "low": float(low), "high": float(high), "p": float(p),
            "rolling_median": rolling,
            "squared_error": {k: float(np.mean(v)) if v else None for k, v in errors.items()}}


def tables(study, draws: int = stats.DRAWS) -> dict:
    f, o, rows = study.f, study.o, []
    entries = [(f"{k}_{n}", n, c.t, c.i) for k, n, c in study.exit_entries()]
    t, i = np.nonzero(f.eligible[study.month_rows])
    for frame in (63, 126):
        entries.append((f"random_{frame}", frame, study.month_rows[t], i))
    for label, frame, t, i in entries:
        ok = o.pool[t, i]
        t, i = t[ok], i[ok]
        parts = [holding(study.line, t[a:a + 5000], i[a:a + 5000], frame, LENGTH, LINE_EXITS)
                 for a in range(0, len(t), 5000)]
        sector = f.data.sector[t, i]
        for name in LINE_EXITS:
            hold = np.concatenate([p[0][name] for p in parts]) if parts else np.zeros(0, int)
            seen = np.concatenate([p[1][name] for p in parts]) if parts else np.zeros(0, bool)
            rows.append({"entry": label, "exit": name, "sector": "all",
                         **kaplan_meier(hold, seen, f.month[t], draws)})
            for code in np.unique(sector):
                own = sector == code
                rows.append({"entry": label, "exit": name, "sector": int(code),
                             **kaplan_meier(hold[own], seen[own], f.month[t[own]], draws)})
    e = episode_days(study)
    return {"durations": pd.DataFrame(rows), "sector_lines": _sector_lines(study),
            "sector_test": sector_test(study, e), "drift_test": drift_test(e)}
