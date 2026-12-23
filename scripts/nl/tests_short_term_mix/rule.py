"""The frozen rule of short_term_mix (docs/research/next-level/prereg/short_term_mix.md) as pure
functions. The universe, the groups and the announcement adjustment are those of
``tests_reversal_lowturn.rule``; the monthly returns those of ``tests_same_month_stocks.rule``.

Timing: a weights row is dated t (the last planned NYSE session of a month) and uses nothing after
t; the engine fills it at the close of the next session (lag 1). The holding band makes a row
depend on the rows before it, never on a later one.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_reversal_lowturn import rule as rl
from tests_same_month_stocks import rule as season

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "short_term_mix.yaml")
    .read_text())
BENCH = CONFIG["bench"]
BACK = int(CONFIG["signal"]["return_sessions"])
RISK = int(CONFIG["signal"]["risk_returns"])
YEARS = int(CONFIG["season"]["years"])
MIN_VALUES = int(CONFIG["season"]["min_values"])
NEUTRAL = float(CONFIG["season"]["neutral"])
BUY = float(CONFIG["book"]["buy_share"])
KEEP = float(CONFIG["book"]["keep_share"])
DIGITS = 12                    # equal in exact arithmetic is equal here

PARTS = ("A", "B", "C", "D")   # reversal, industry momentum, seasonality, low own risk
#: books: the score each ranks by, and whether the holding band applies
BOOKS = {"book": ("composite", True), "a": ("A", True), "b": ("B", True), "c": ("C", True),
         "d": ("D", True), "full": ("composite", False), "irr": ("composite_irr", True),
         "all": (None, False), "spy": (None, False)}


# -------------------------------------------------------------------------------- the pieces
def percentile(values: np.ndarray) -> np.ndarray:
    """(rank - 0.5) / n with average ranks for ties, higher is better; NaN stays NaN and is not
    counted in n."""
    x = pd.Series(np.round(np.asarray(values, dtype=float), DIGITS))
    return ((x.rank(method="average") - 0.5) / x.notna().sum()).to_numpy()


def groups_of(industry: np.ndarray, sector: np.ndarray, level: np.ndarray) -> list[np.ndarray]:
    """Per member the mask of its group: 0 industry, 1 sector, 2 all."""
    every = np.ones(len(industry), dtype=bool)
    return [(industry == industry[i]) if level[i] == 0
            else (sector == sector[i]) if level[i] == 1 else every for i in range(len(level))]


def industry_momentum(ret: np.ndarray, industry: np.ndarray, sector: np.ndarray,
                      level: np.ndarray) -> np.ndarray:
    """B: the mean return of the group, the stock included."""
    return np.array([ret[g].mean() for g in groups_of(industry, sector, level)])


def seasonality(month_return: np.ndarray, month: int, cols: np.ndarray) -> np.ndarray:
    """C: ``month`` is the row (month index) of the calendar month after t. x = return minus the
    mean over ``cols`` that have it; C = mean of x for month - 12k, k = 1..10, at least 5 values,
    else NaN. Reads rows before ``month`` - 11 only."""
    rows = [month - 12 * k for k in range(1, YEARS + 1) if 0 <= month - 12 * k < len(month_return)]
    if not rows or not len(cols):
        return np.full(len(cols), np.nan)
    r = month_return[np.ix_(rows, cols)]
    have = np.isfinite(r)
    mean = np.where(have, r, 0.0).sum(axis=1) / np.maximum(have.sum(axis=1), 1)
    x = np.where(have, r - mean[:, None], 0.0)
    n = have.sum(axis=0)
    return np.where(n >= MIN_VALUES, x.sum(axis=0) / np.maximum(n, 1), np.nan)


def own_risk(level: np.ndarray, bench: np.ndarray) -> np.ndarray:
    """D: minus the standard deviation of the residuals of each stock's daily returns regressed,
    with a constant, on the index fund's. ``level``: (21 + 1) x stocks of closes."""
    y = level[1:] / level[:-1] - 1.0
    x = bench[1:] / bench[:-1] - 1.0
    design = np.column_stack([np.ones(len(x)), x])
    beta = np.linalg.lstsq(design, y, rcond=None)[0]
    return -(y - design @ beta).std(axis=0, ddof=2)


# ------------------------------------------------------------------------------ one month end
@dataclass
class Cross:
    """Decision row ``t``: the universe U (column positions among the market's stocks), the raw
    signals, their percentile ranks and the composites."""

    row: int
    cols: np.ndarray
    raw: dict          # A, B, C, D, IRR
    score: dict        # A, B, C (NaN: no value), D, composite, composite_irr
    counts: dict


def scores_of(raw: dict) -> dict:
    ranks = {k: percentile(raw[k]) for k in PARTS}
    c = np.where(np.isfinite(ranks["C"]), ranks["C"], NEUTRAL)
    plain = percentile(-raw["IRR"])
    return {**ranks, "composite": (ranks["A"] + ranks["B"] + c + ranks["D"]) / 4.0,
            "composite_irr": (plain + ranks["B"] + c + ranks["D"]) / 4.0}


@dataclass
class Market:
    base: rl.Market
    month_return: np.ndarray       # month x stock, on the R1 closes
    month_code: np.ndarray         # month index of every row

    def __getattr__(self, name):   # days, names, level, ... of the parent's market
        return getattr(self.base, name)


def market_of(panel, bench: str = BENCH) -> Market:
    base = rl.market_of(panel, bench)
    months = season.months_of(base.days)
    return Market(base, season.month_returns(base.level, months), months.code - months.code[0])


def cross_section(m: Market, t: int) -> Cross:
    cols, ciks, industry, sector, counts = rl._peers(m.base, t)
    if len(cols):                  # residuals need all 22 closes of the index fund too
        bench = m.bench_level[t - RISK : t + 1]
        if not np.isfinite(bench).all():
            cols = cols[:0]
    if not len(cols):
        return Cross(t, cols, {}, {}, {**counts, "universe": 0})
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = m.level[t, cols] / m.level[t - BACK, cols] - 1.0
    irr, level = rl.industry_relative(ret, industry, sector)
    day = m.days[t].to_datetime64()
    adjust = np.zeros(len(cols))
    for k, (j, cik) in enumerate(zip(cols, ciks, strict=True)):
        events = m.events.get(int(cik))
        if events is None:
            continue
        events = events[(events <= day) & (events > day - 45 * rl.DAY)]
        rows = m.days.searchsorted(pd.DatetimeIndex(events), side="left")
        adjust[k] = rl.announcement_return(m.level[:, j], m.bench_level,
                                           rl.window_sessions(rows, t, BACK))
    raw = {"A": -(irr - adjust), "B": industry_momentum(ret, industry, sector, level),
           "C": seasonality(m.month_return, int(m.month_code[t]) + 1, cols),
           "D": own_risk(m.level[t - RISK : t + 1][:, cols], m.bench_level[t - RISK : t + 1]),
           "IRR": irr}
    ok = np.all([np.isfinite(raw[k]) for k in ("A", "B", "D", "IRR")], axis=0)
    cols = cols[ok]
    raw = {k: v[ok] for k, v in raw.items()}
    counts = {**counts, "universe": len(cols), "with_seasonality": int(np.isfinite(raw["C"]).sum()),
              "with_announcement": int((adjust[ok] != 0).sum()),
              "sector_fallback": int((level[ok] == 1).sum()),
              "all_fallback": int((level[ok] == 2).sum())}
    return Cross(t, cols, raw, scores_of(raw), counts)


def cross_sections(m: Market) -> list[Cross]:
    return [cross_section(m, int(t)) for t in m.decisions]


# ----------------------------------------------------------------------------------- the books
def hold(names: np.ndarray, score: np.ndarray, held: set, band: bool = True) -> np.ndarray:
    """Positions held after one month end. The stocks with a score are ordered by it (ties by
    name); the first ceil(0.1 n) are bought; with the band a held name stays while it is in the
    first ceil(0.5 n)."""
    valued = np.flatnonzero(np.isfinite(score))
    order = valued[np.lexsort((names[valued], -np.round(score[valued], DIGITS)))]
    buy = order[: rl.ceil_share(BUY, len(order))]
    if not band:
        return buy
    kept = [i for i in order[: rl.ceil_share(KEEP, len(order))] if names[i] in held]
    return np.array(sorted(set(buy.tolist()) | {int(i) for i in kept}), dtype=int)


def holdings(m: Market, crosses: list[Cross], kind: str) -> list[np.ndarray]:
    """Stock positions of one book at every month end."""
    key, band = BOOKS[kind]
    held: set = set()
    out = []
    for c in crosses:
        if not len(c.cols):
            picked = c.cols
        elif key is None:
            picked = c.cols
        else:
            names = m.names[c.cols]
            picked = c.cols[hold(names, c.score[key], held, band)]
        held = set(m.names[picked].tolist())
        out.append(picked)
    return out


def weights_of(m: Market, crosses: list[Cross], kind: str = "book") -> pd.DataFrame:
    """Weights frame (decision date x instrument): equal weights, reset at every fill."""
    rows, values = [], []
    for c, held in zip(crosses, holdings(m, crosses, kind), strict=True):
        row = np.zeros(len(m.instruments))
        if kind == "spy":
            if not len(c.cols):
                continue
            row[m.instruments.get_loc(m.bench)] = 1.0
        else:
            if not len(held):
                continue
            row[m.column[held]] = 1.0 / len(held)
        rows.append(c.row)
        values.append(row)
    index = m.days[rows] if rows else pd.DatetimeIndex([], name=m.days.name)
    return pd.DataFrame(np.array(values).reshape(len(rows), len(m.instruments)), index=index,
                        columns=m.instruments)


def signal(panel, *, kind: str = "book", bench: str = BENCH) -> pd.DataFrame:
    """The weights of one book, for the engine and the look-ahead probe."""
    m = market_of(panel, bench)
    return weights_of(m, cross_sections(m), kind)
