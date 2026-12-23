"""The frozen rule of turnover_continuation as pure functions
(docs/research/next-level/prereg/turnover_continuation.md).

The panel, the market and the universe U(t) are those of ``reversal_lowturn`` (imported
unchanged); this module adds the 21-session turnover TO1 and the two-step sort.

Timing: a weights row is dated t (the last planned NYSE session of a month) and uses nothing after
t; the engine fills it at the close of the next session (lag 1).
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_reversal_lowturn import rule as base

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "turnover_continuation.yaml")
    .read_text())
BENCH = CONFIG["bench"]
SESSIONS = int(CONFIG["signal"]["turnover_sessions"])
MIN_OBS = int(CONFIG["signal"]["turnover_min_observations"])
MOM_FROM = int(CONFIG["signal"]["momentum_from"])
MOM_TO = int(CONFIG["signal"]["momentum_to"])
BEST = float(CONFIG["book"]["best_fraction"])
DAY = base.DAY

#: books that are a grid over the turnover cut (one run per cell), and single ones
GRID_BOOKS = ("book", "base", "plain", "momentum", "value_weighted", "industry", "control")
BOOKS = (*GRID_BOOKS, "spy")


def turnover_1m(volume: np.ndarray, cum: np.ndarray, shares: float, filed_row: int,
                t: int) -> float:
    """TO1: mean over the sessions t-20..t with volume of shares traded over shares outstanding,
    on the share basis of the filing day. NaN with fewer than 14 sessions."""
    lo = max(0, t - SESSIONS + 1)
    v = volume[lo : t + 1]
    with np.errstate(invalid="ignore"):
        use = np.isfinite(v) & (v > 0)
    if int(use.sum()) < MIN_OBS:
        return float("nan")
    basis = shares * cum[lo : t + 1][use] / cum[filed_row]
    return float(np.mean(v[use] / basis))


def share_count(m: base.Market, j: int, cik: int, t: int) -> tuple[float, int] | None:
    """``(N, filed row)`` of the latest share count filed by the close of t (age as in
    reversal_lowturn), or None."""
    counted = m.shares.get(cik)
    day = m.days[t].to_datetime64()
    a = -1 if counted is None else int(np.searchsorted(counted[0], day, side="right")) - 1
    age = int(base.TURNOVER["share_count_max_age_days"]) * DAY
    if a < 0 or day - counted[0][a] > age:
        return None
    filed_row = max(0, int(m.days.searchsorted(counted[0][a], side="right")) - 1)
    return float(counted[1][a]), filed_row


def momentum(level: np.ndarray, t: int) -> float:
    """P(t-21)/P(t-252) - 1; NaN unless every close from t-252 to t is there."""
    if t < MOM_FROM or not np.isfinite(level[t - MOM_FROM : t + 1]).all():
        return float("nan")
    return float(level[t - MOM_TO] / level[t - MOM_FROM] - 1.0)


def sector_of(m: base.Market, cik: int, t: int) -> float:
    spans = m.industry[cik]
    k = int(np.searchsorted(spans[0], m.days[t].to_datetime64(), side="right")) - 1
    return float(spans[2][k])


@dataclass
class Month:
    """Decision row ``t``: the names of U with a TO1 (positions among the market's stocks)."""

    row: int
    cols: np.ndarray
    to1: np.ndarray
    r: np.ndarray          # P(t)/P(t-21) - 1
    irr: np.ndarray        # R minus the mean R of the peers
    mom: np.ndarray        # P(t-21)/P(t-252) - 1 (NaN: history not full)
    cap: np.ndarray        # N on the share basis of t, times the raw close
    tech: np.ndarray
    counts: dict


def month_of(m: base.Market, c: base.Cross, tech_code: float) -> Month:
    t = c.row
    n = len(c.cols)
    to1, mom, cap = np.full(n, np.nan), np.full(n, np.nan), np.full(n, np.nan)
    tech = np.zeros(n, dtype=bool)
    for k, j in enumerate(c.cols):
        cik = int(m.cik[t][j])
        counted = share_count(m, int(j), cik, t)
        if counted is None:
            continue
        shares, filed_row = counted
        to1[k] = turnover_1m(m.volume[:, j], m.cum[:, j], shares, filed_row, t)
        cap[k] = shares * m.cum[t, j] / m.cum[filed_row, j] * m.raw[t, j]
        mom[k] = momentum(m.level[:, j], t)
        tech[k] = sector_of(m, cik, t) == tech_code
    keep = np.isfinite(to1)
    counts = {"universe_of_parent": n, "without_to1": int((~keep).sum()),
              "universe": int(keep.sum()), "technology": int(tech[keep].sum()),
              "without_full_year": int((~np.isfinite(mom[keep])).sum())}
    return Month(t, c.cols[keep], to1[keep], c.r[keep], c.irr[keep], mom[keep], cap[keep],
                 tech[keep], counts)


def months_of(m: base.Market, crosses: list, tech_code: float) -> list[Month]:
    return [month_of(m, c, tech_code) for c in crosses]


def tech_code_of(industry: pd.DataFrame) -> float:
    """The sector number of technology, from the industry table's ``tech`` column."""
    codes = industry.loc[industry["tech"] > 0, "sector"].unique()
    return float(codes[0]) if len(codes) == 1 else float("nan")


def build(panel, bench: str = BENCH) -> tuple[base.Market, list, list[Month]]:
    """``(market, reversal_lowturn's cross sections, months)``."""
    m = base.market_of(panel, bench)
    crosses = base.cross_sections(m)
    return m, crosses, months_of(m, crosses, tech_code_of(panel.extra["industry"]))


# ----------------------------------------------------------------------------------- the books
def highest(names: np.ndarray, values: np.ndarray, count: int) -> np.ndarray:
    """Positions of the ``count`` highest values, ties by name."""
    return base.ordered(names, -values, count)


def high_turnover(names: np.ndarray, to1: np.ndarray, cut: float) -> np.ndarray:
    """Positions of the ceil(c x |U|) stocks with the highest TO1."""
    return highest(names, to1, base.ceil_share(cut, len(to1)))


def low_turnover(names: np.ndarray, to1: np.ndarray, cut: float) -> np.ndarray:
    return base.ordered(names, to1, base.ceil_share(cut, len(to1)))


def pick(names: np.ndarray, mo: Month, kind: str, cut: float) -> np.ndarray:
    """Positions (into the month's universe) of one book; ``names``: of those positions."""
    if not len(names):
        return np.zeros(0, dtype=int)
    high = high_turnover(names, mo.to1, cut)
    n = base.ceil_share(BEST, len(high))
    if kind == "base":
        return high
    if kind in ("book", "value_weighted"):
        return high[highest(names[high], mo.r[high], n)]
    if kind == "control":
        return high[base.ordered(names[high], mo.r[high], n)]
    if kind == "industry":
        return high[highest(names[high], mo.irr[high], n)]
    if kind == "plain":
        return highest(names, mo.r, n)
    if kind == "momentum":
        has = np.flatnonzero(np.isfinite(mo.mom))
        return has[highest(names[has], mo.mom[has], min(n, len(has)))]
    raise ValueError(f"unknown book {kind!r}")


def without_tech(mo: Month) -> Month:
    k = ~mo.tech
    return Month(mo.row, mo.cols[k], mo.to1[k], mo.r[k], mo.irr[k], mo.mom[k], mo.cap[k],
                 mo.tech[k], mo.counts)


def weights_of(m: base.Market, months: list[Month], kind: str = "book", turnover_cut: float = 0.2,
               drop_tech: bool = False) -> pd.DataFrame:
    """Weights frame (decision date x instrument), reset at every fill."""
    rows, values = [], []
    for mo in months:
        if drop_tech:
            mo = without_tech(mo)
        row = np.zeros(len(m.instruments))
        if kind == "spy":
            if not len(mo.cols):
                continue
            row[m.instruments.get_loc(m.bench)] = 1.0
        else:
            chosen = pick(m.names[mo.cols], mo, kind, turnover_cut)
            if not len(chosen):
                continue
            if kind == "value_weighted":
                share = mo.cap[chosen] / mo.cap[chosen].sum()
            else:
                share = np.full(len(chosen), 1.0 / len(chosen))
            row[m.column[mo.cols[chosen]]] = share
        rows.append(mo.row)
        values.append(row)
    index = m.days[rows] if rows else pd.DatetimeIndex([], name=m.days.name)
    return pd.DataFrame(np.array(values).reshape(len(rows), len(m.instruments)), index=index,
                        columns=m.instruments)


def signal(panel, *, kind: str = "book", turnover_cut: float = 0.2, bench: str = BENCH,
           drop_tech: bool = False) -> pd.DataFrame:
    """The weights of one book, for the engine and the look-ahead probe."""
    m, _, months = build(panel, bench)
    return weights_of(m, months, kind, turnover_cut, drop_tech)
