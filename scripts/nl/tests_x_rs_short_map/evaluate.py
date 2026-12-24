"""Outcomes, the 135 cells, placebo and bootstrap p-values, family control and verdicts.

A cell is a list of per-day values: for families A1 and A2 the mean reading of the day's events,
for A3, B and C the difference of two group means of the day. The estimate is the mean over
calendar months of the monthly mean of the days (A1, A2: of the events).
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from . import measures as ms
from .data import Panel
from .settings import CONFIG

LINES, BLOCKS, STATS = CONFIG["lines"], CONFIG["blocks"], CONFIG["stats"]


# ---------------------------------------------------------------------------------- outcomes
def market_steps(panel: Panel) -> np.ndarray:
    """Per day the equal-weight return of the stocks eligible the day before."""
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = panel.close / ms.lagged(panel.close, 1) - 1
    use = np.vstack([np.zeros((1, ret.shape[1]), dtype=bool), panel.eligible[:-1]])
    out = np.zeros(len(ret))
    for t in range(len(ret)):
        v = ret[t, use[t] & np.isfinite(ret[t])]
        out[t] = v.mean() if len(v) else 0.0
    return out


def valued(panel: Panel, kind: str | None = None) -> np.ndarray:
    """The level a holder has: the close while the series lives (carried over days without a
    close), the delisting return on the day after its last close, then the market."""
    kind = kind or CONFIG["delisting"]["headline"]
    level = pd.DataFrame(panel.close).ffill().to_numpy().copy()
    step = market_steps(panel)
    n = len(level)
    for i in np.flatnonzero(panel.end_row < n - 1):
        e = panel.end_row[i]
        level[e + 1, i] = level[e, i] * (1 + panel.pay[kind][i])
        if e + 2 < n:
            level[e + 2:, i] = level[e + 1, i] * np.cumprod(1 + step[e + 2:])
    return level


def forward(panel: Panel, level: np.ndarray, horizon: int, entry: np.ndarray | None = None,
            offset: int = 1) -> np.ndarray:
    """Return from the fill to ``horizon`` sessions after it. Headline: filled at the close of
    t+1 (``offset`` 1). ``entry``: another fill price on row t+offset, on the scale of the close
    of that row (the first price, the 10:00 price); offset 0 with ``entry`` None is the close of
    t. No fill without an unmarked close on the fill day or after the series' last close."""
    n = len(level)
    out = np.full(level.shape, np.nan)
    last = n - offset - horizon
    if last <= 0:
        return out
    rows = np.arange(last)
    fill_close = panel.close[rows + offset]
    ok = np.isfinite(fill_close) & ~panel.suspect[rows + offset]
    ok &= (rows[:, None] + offset) <= panel.end_row[None, :]
    start = level[rows + offset] if entry is None else entry[rows + offset]
    with np.errstate(invalid="ignore", divide="ignore"):
        out[rows] = np.where(ok, level[rows + offset + horizon] / start - 1, np.nan)
    return out


def against(f: np.ndarray, use: np.ndarray, group: np.ndarray) -> np.ndarray:
    """f minus the mean f of the day's used stocks of the same group (the stock itself left out
    where the group has others)."""
    out = np.full(f.shape, np.nan)
    codes = int(group.max()) + 1
    for t in range(len(f)):
        cols = np.flatnonzero(use[t] & np.isfinite(f[t]) & (group[t] >= 0))
        if not len(cols):
            continue
        g, v = group[t, cols], f[t, cols]
        total = np.bincount(g, weights=v, minlength=codes)
        count = np.bincount(g, minlength=codes)
        with np.errstate(invalid="ignore", divide="ignore"):
            out[t, cols] = np.where(count[g] > 1, v - (total[g] - v) / (count[g] - 1), np.nan)
    return out


# ------------------------------------------------------------------------------------- cells
@dataclass
class Cell:
    """``kind`` "events": ``pick`` marks the events, the reading is averaged. ``kind``
    "contrast": mean of the reading over ``pick`` minus over ``other``. ``pool``: the stocks a
    placebo run draws from (events) or deals the two marks among (contrast)."""

    name: str
    family: str
    window: int
    horizon: int
    reading: str
    kind: str
    pick: np.ndarray
    other: np.ndarray | None
    pool: np.ndarray
    sided: int                      # +1, -1: expected sign, one-sided; 0: two-sided
    block: str = ""
    minute: bool = False


@dataclass
class Prepared:
    panel: Panel
    base: ms.Base
    lines: dict
    blocks: dict
    marks: dict
    days: np.ndarray                # rows of the event days
    month: np.ndarray               # month number of every row
    readings: dict = field(default_factory=dict)   # (reading, window, horizon) -> day x stock


def event_rows(panel: Panel) -> np.ndarray:
    first = int(panel.days.searchsorted(pd.Timestamp(CONFIG["first_signal"])))
    return np.arange(first, len(panel.days), LINES["step"])


def prepare(panel: Panel, kind: str | None = None, entry=None, offset: int = 1,
            close=None) -> Prepared:
    b = ms.base(panel)
    level = valued(panel, kind)
    lines = {w: ms.lines(panel, w, close) for w in LINES["windows"]}
    blocks = {w: ms.blocks(panel, b, lines[w]) for w in BLOCKS["windows"]}
    marks = {(w, k): ms.marks(v, k, lines[w].leader) for w in blocks for k, v in blocks[w].items()}
    month = (panel.days.year * 12 + panel.days.month).to_numpy()
    out = Prepared(panel, b, lines, blocks, marks, event_rows(panel), month)
    volgroup = ms.groups_of(b.vol, panel.eligible, CONFIG["volatility"]["groups"])
    for h in LINES["horizons"]:
        f = forward(panel, level, h, entry, offset)
        out.readings["f", 0, h] = f
        out.readings["e1", 0, h] = against(f, panel.eligible, panel.third)
        out.readings["e_vol", 0, h] = against(f, panel.eligible, volgroup)
        for w in LINES["windows"]:
            out.readings["e2", w, h] = against(f, panel.eligible, lines[w].fifth)
    return out


def reading(p: Prepared, name: str, window: int, horizon: int) -> np.ndarray:
    return p.readings[name, window if name == "e2" else 0, horizon]


def cells(p: Prepared) -> list[Cell]:
    out, el = [], p.panel.eligible
    minute = set(BLOCKS["minute"])
    for w in LINES["windows"]:
        ln = p.lines[w]
        both = ln.leader & ln.strong
        for h in LINES["horizons"]:
            out.append(Cell(f"A1_L{w}_H{h}", "A1", w, h, "e1", "events", ln.leader, None, el, 0))
            for r in ("e1", "e2"):
                out.append(Cell(f"A2_L{w}_H{h}_{r}", "A2", w, h, r, "events", both, None, el, 1))
            out.append(Cell(f"A3_L{w}_H{h}", "A3", w, h, "f", "contrast", ln.strong & el,
                            ln.weak & el, el, 1))
    for w in BLOCKS["windows"]:
        leaders = p.lines[w].leader
        for k, sign in BLOCKS["expected"].items():
            if (w, k) not in p.marks:
                continue
            yes, no = p.marks[w, k]
            for h in LINES["horizons"]:
                for s in ([sign] if sign else [1, -1]):
                    tag = "" if sign else ("_up" if s > 0 else "_down")
                    out.append(Cell(f"B_{k}{tag}_L{w}_H{h}", "B", w, h, "e2", "contrast", yes, no,
                                    leaders, s, k, k in minute))
    c = CONFIG["pairs"]
    names = [k for k in c["blocks"] if (c["window"], k) in p.marks]
    leaders = p.lines[c["window"]].leader
    for i, a in enumerate(names):
        for bname in names[i + 1:]:
            (ya, na), (yb, nb) = p.marks[c["window"], a], p.marks[c["window"], bname]
            out.append(Cell(f"C_{a}+{bname}", "C", c["window"], c["horizon"], "e2", "contrast",
                            ya & yb, na & nb, leaders, 1, f"{a}+{bname}",
                            a in minute or bname in minute))
    return out


# -------------------------------------------------------------------------------- statistics
def day_values(c: Cell, r: np.ndarray, rows: np.ndarray, mask: np.ndarray | None = None):
    """Per event day: (sum, count) for events, (difference, 1 or 0) for a contrast."""
    total, count = np.zeros(len(rows)), np.zeros(len(rows))
    for j, t in enumerate(rows):
        ok = np.isfinite(r[t]) if mask is None else np.isfinite(r[t]) & mask[t]
        a = r[t, c.pick[t] & ok]
        if c.kind == "events":
            total[j], count[j] = a.sum(), len(a)
        else:
            b = r[t, c.other[t] & ok]
            if len(a) and len(b):
                total[j], count[j] = a.mean() - b.mean(), 1
    return total, count


def monthly(total: np.ndarray, count: np.ndarray, month: np.ndarray):
    """(months, monthly mean) of the days with a value."""
    months = np.unique(month[count > 0])
    idx = np.searchsorted(months, month[count > 0])
    s = np.bincount(idx, weights=total[count > 0], minlength=len(months))
    n = np.bincount(idx, weights=count[count > 0], minlength=len(months))
    return months, s / n


def placebo(c: Cell, r: np.ndarray, rows: np.ndarray, month: np.ndarray, third: np.ndarray,
            runs: int, rng: np.random.Generator) -> np.ndarray:
    """Estimates of ``runs`` placebo runs. Events: every event keeps its day and takes a random
    pool stock of the same liquidity third. Contrast: the two marks are dealt again among the
    pool stocks of the day that carry either mark... (A3: among all pool stocks)."""
    total = np.zeros((runs, len(rows)))
    count = np.zeros((runs, len(rows)))
    for j, t in enumerate(rows):
        ok = np.isfinite(r[t]) & c.pool[t]
        if c.kind == "events":
            for g in range(3):
                n = int((c.pick[t] & ok & (third[t] == g)).sum())
                v = r[t, ok & (third[t] == g)]
                if n and len(v):
                    draw = v[rng.integers(0, len(v), size=(runs, n))]
                    total[:, j] += draw.sum(axis=1)
                    count[:, j] += n
            continue
        a, b = c.pick[t] & ok, c.other[t] & ok
        v = r[t, a | b]
        na, nb = int(a.sum()), int(b.sum())
        if not (na and nb):
            continue
        order = rng.random((runs, len(v))).argsort(axis=1)
        dealt = v[order]
        total[:, j] = dealt[:, :na].mean(axis=1) - dealt[:, na:na + nb].mean(axis=1)
        count[:, j] = 1
    out = np.full(runs, np.nan)
    m = month[rows]
    for k in range(runs):
        if (count[k] > 0).any():
            out[k] = monthly(total[k], count[k], m)[1].mean()
    return out


def block_bootstrap(series: np.ndarray, draws: int, length: int,
                    rng: np.random.Generator) -> np.ndarray:
    n = len(series)
    if n < 2 * length:
        return np.full(draws, np.nan)
    blocks = int(np.ceil(n / length))
    starts = rng.integers(0, n - length + 1, size=(draws, blocks))
    idx = (starts[:, :, None] + np.arange(length)[None, None, :]).reshape(draws, -1)[:, :n]
    return series[idx].mean(axis=1)


def p_values(estimate: float, runs: np.ndarray, boot: np.ndarray, sided: int) -> dict:
    """One-sided in the expected direction (p = 1 on the wrong side), or two-sided."""
    runs, boot = runs[np.isfinite(runs)], boot[np.isfinite(boot)]
    if not (len(runs) and len(boot) and np.isfinite(estimate)):
        return {"p": np.nan, "p_placebo": np.nan, "p_bootstrap": np.nan, "error": np.nan}
    if sided:
        e, r, b = sided * estimate, sided * runs, sided * boot
        pp = 1.0 if e <= 0 else (1 + (r >= e).sum()) / (1 + len(r))
        pb = 1.0 if e <= 0 else (1 + (b <= 0).sum()) / (1 + len(b))
    else:
        centre = runs.mean()
        pp = (1 + (np.abs(runs - centre) >= abs(estimate - centre)).sum()) / (1 + len(runs))
        pb = min(1.0, 2 * (1 + min((boot <= 0).sum(), (boot >= 0).sum())) / (1 + len(boot)))
    return {"p": max(pp, pb), "p_placebo": pp, "p_bootstrap": pb,
            "error": float(max(runs.std(), boot.std()))}


def benjamini_hochberg(p: np.ndarray, rate: float) -> np.ndarray:
    ok = np.isfinite(p)
    out = np.zeros(len(p), dtype=bool)
    if not ok.any():
        return out
    order = np.flatnonzero(ok)[np.argsort(p[ok], kind="stable")]
    m = int(ok.sum())
    passed = p[order] <= rate * np.arange(1, m + 1) / m
    if passed.any():
        out[order[:np.flatnonzero(passed).max() + 1]] = True
    return out


def without_best_year(months: np.ndarray, series: np.ndarray, sign: float) -> float:
    years = (months - 1) // 12
    best = max(np.unique(years), key=lambda y: sign * series[years == y].sum())
    rest = series[years != best]
    return float(rest.mean()) if len(rest) else np.nan


def evaluate(p: Prepared, runs: int | None = None, draws: int | None = None,
             seed: int | None = None, only=None) -> pd.DataFrame:
    """One row per cell: estimate, p-values, the checks of the verdict and what is shown beside."""
    rng = np.random.default_rng(CONFIG["seed"] if seed is None else seed)
    runs = STATS["placebo_runs"] if runs is None else runs
    draws = STATS["bootstrap_draws"] if draws is None else draws
    rows, month, third = p.days, p.month, p.panel.third
    out = []
    for c in cells(p):
        if only is not None and c.name not in only:
            continue
        r = reading(p, c.reading, c.window, c.horizon)
        total, count = day_values(c, r, rows)
        months, series = monthly(total, count, month[rows])
        if len(series) < 12:
            out.append({"cell": c.name, "family": c.family, "months": len(series)})
            continue
        est = float(series.mean())
        stat = p_values(est, placebo(c, r, rows, month, third, runs, rng),
                        block_bootstrap(series, draws, STATS["block_months"], rng), c.sided)
        sign = np.sign(est) or 1.0
        by_third = []
        for g in range(3):
            t3, c3 = day_values(c, r, rows, third == g)
            by_third.append(float(monthly(t3, c3, month[rows])[1].mean()) if (c3 > 0).any()
                            else np.nan)
        tv, cv = day_values(c, reading(p, "e_vol", c.window, c.horizon), rows)
        same_vol = float(monthly(tv, cv, month[rows])[1].mean()) if (cv > 0).any() else np.nan
        years = (months - 1) // 12
        out.append({
            "cell": c.name, "family": c.family, "block": c.block, "window": c.window,
            "horizon": c.horizon, "reading": c.reading, "sided": c.sided, "minute": c.minute,
            "mean": est, "wide_low": est - 1.96 * stat["error"],
            "wide_high": est + 1.96 * stat["error"], **stat, "months": len(series),
            "events": int(count.sum()) if c.kind == "events" else int((count > 0).sum()),
            "without_best_year": without_best_year(months, series, sign),
            "third_low": by_third[0], "third_mid": by_third[1], "third_high": by_third[2],
            "same_volatility": same_vol,
            **{f"year_{y}": float(series[years == y].mean()) for y in np.unique(years)}})
    return judge(pd.DataFrame(out))


def family_average(p: Prepared, family: str, draws: int) -> dict:
    """Mean over the family's cells of the monthly series, with a wide interval from blocks of
    months (the plan's second way to falsify the owner's claim)."""
    rows, series = p.days, []
    for c in cells(p):
        if c.family == family:
            total, count = day_values(c, reading(p, c.reading, c.window, c.horizon), rows)
            months, x = monthly(total, count, p.month[rows])
            series.append(pd.Series(x, index=months))
    x = pd.concat(series, axis=1).mean(axis=1).to_numpy()
    boot = block_bootstrap(x, draws, STATS["block_months"], np.random.default_rng(CONFIG["seed"]))
    return {"mean": float(x.mean()), "wide_low": float(x.mean() - 1.96 * boot.std()),
            "wide_high": float(x.mean() + 1.96 * boot.std())}


def judge(t: pd.DataFrame) -> pd.DataFrame:
    """Benjamini-Hochberg over all cells, then the verdict words of the plan."""
    t = t.copy()
    if "p" not in t:
        t["verdict"] = "open"
        return t
    t["in_set"] = benjamini_hochberg(t["p"].to_numpy(dtype=float), STATS["false_discovery"])
    sign = np.sign(t["mean"])
    thirds = sum((np.sign(t[k]) == sign).astype(int) for k in ("third_low", "third_mid",
                                                               "third_high"))
    steady = ((np.sign(t["without_best_year"]) == sign) & (thirds >= 2)
              & (np.sign(t["same_volatility"]) == sign))
    t["passes"] = t["in_set"] & steady
    t["verdict"] = np.where(t["passes"], "passes", "open")
    # only two-sided cells (A1) can pass on either side
    t["direction"] = np.where(t["passes"] & (t["sided"] == 0),
                              np.where(sign > 0, "continues", "reverses"), "")
    return t
