"""The frozen rule of reversal_lowturn (docs/research/next-level/prereg/reversal_lowturn.md) as
pure functions. Nothing here loads data except the constants.

Timing: a weights row is dated t (the last planned NYSE session of a month) and uses nothing after
t; the engine fills it at the close of the next session (lag 1).

Extras of a panel (see ``data.py``): ``member``, ``close_raw``, ``dollar_volume`` (date x stock),
``split_cum`` (date x stock, product of the split ratios up to the day), ``cik`` (decision date x
stock), ``shares`` / ``industry`` / ``events`` (tables with a column ``available``).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_learned_weights.rule import month_end_rows
from tests_learned_weights_v2.rule import carry, from_delisted_set

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "reversal_lowturn.yaml")
    .read_text())
BENCH = CONFIG["bench"]
ELIGIBLE, SIGNAL, TURNOVER = CONFIG["eligibility"], CONFIG["signal"], CONFIG["turnover"]
EVENTS = CONFIG["events"]
WORST = float(CONFIG["book"]["worst_fraction"])
BACK = int(SIGNAL["return_sessions"])
DAY = np.timedelta64(1, "D")

#: books with a turnover cut, and without one
CUT_BOOKS = ("book", "low", "plain", "control")
BOOKS = (*CUT_BOOKS, "all", "spy")


def ceil_share(share: float, n: int) -> int:
    return int(math.ceil(round(share * n, 9)))


def ordered(names: np.ndarray, values: np.ndarray, count: int) -> np.ndarray:
    """Positions of the ``count`` smallest values, ties by name."""
    return np.lexsort((names, values))[:count]


# ------------------------------------------------------------------------- pieces of the signal
def industry_relative(ret: np.ndarray, industry: np.ndarray, sector: np.ndarray,
                      min_group: int = int(SIGNAL["min_group"])
                      ) -> tuple[np.ndarray, np.ndarray]:
    """``(IRR, level)`` for the members of P: R minus the mean R of the others in the group. The
    group is the industry if P holds at least ``min_group`` of it, else the sector (same
    threshold), else all of P. ``level``: 0 industry, 1 sector, 2 all of P."""
    out = np.full(len(ret), np.nan)
    level = np.full(len(ret), 2, dtype=int)
    for i in range(len(ret)):
        group = industry == industry[i]
        level[i] = 0
        if group.sum() < min_group:
            group, level[i] = sector == sector[i], 1
            if group.sum() < min_group:
                group, level[i] = np.ones(len(ret), dtype=bool), 2
        others = group.sum() - 1
        if others > 0:
            out[i] = ret[i] - (ret[group].sum() - ret[i]) / others
    return out, level


def window_sessions(event_rows: np.ndarray, t: int, back: int = BACK,
                    half: int = int(SIGNAL["event_window"])) -> np.ndarray:
    """The rows in t-back+1..t that lie within ``half`` sessions of a known reaction day
    (``event_rows`` <= t only)."""
    known = np.asarray(event_rows, dtype=int)
    known = known[(known <= t) & (known + half >= t - back + 1)]
    if not len(known):
        return known
    rows = np.unique(known[:, None] + np.arange(-half, half + 1)[None, :])
    return rows[(rows >= t - back + 1) & (rows <= t)]


def announcement_return(close: np.ndarray, bench: np.ndarray, rows: np.ndarray) -> float:
    """X: the stock's compound return over ``rows`` minus the index fund's; 0 if empty."""
    if not len(rows):
        return 0.0
    stock = np.prod(close[rows] / close[rows - 1])
    index = np.prod(bench[rows] / bench[rows - 1])
    return float(stock - index)


def daily_turnover(volume: np.ndarray, cum: np.ndarray, shares: float, filed_row: int,
                   t: int) -> tuple[float, int]:
    """Mean over the sessions t-62..t with volume of shares traded over shares outstanding, both on
    the share basis of the filing day. ``volume``: as traded; ``cum``: product of the split ratios
    up to each row. ``(nan, n)`` with fewer than 42 sessions."""
    lo = max(0, t - int(TURNOVER["sessions"]) + 1)
    v = volume[lo : t + 1]
    with np.errstate(invalid="ignore"):
        use = np.isfinite(v) & (v > 0)
    n = int(use.sum())
    if n < int(TURNOVER["min_observations"]):
        return float("nan"), n
    basis = shares * cum[lo : t + 1][use] / cum[filed_row]
    return float(np.mean(v[use] / basis)), n


# ------------------------------------------------------------------------------- the market
@dataclass
class Market:
    days: pd.DatetimeIndex
    names: np.ndarray            # the stocks
    column: np.ndarray           # their positions among the panel's instruments
    instruments: pd.Index
    bench: str
    level: np.ndarray            # total-return close after R1 (day x stock)
    close: np.ndarray            # total-return close as the data has it (fills, forward returns)
    raw: np.ndarray              # as-traded close after R1
    dollar: np.ndarray           # traded dollar volume after R1
    volume: np.ndarray           # shares traded as traded (no carry)
    cum: np.ndarray
    member: np.ndarray
    bench_level: np.ndarray
    cik: dict                    # decision row -> CIK per stock (NaN: none)
    shares: dict                 # CIK -> (filed, count), sorted by filing date
    industry: dict               # CIK -> (start, industry, sector)
    events: dict                 # CIK -> reaction days, sorted
    decisions: np.ndarray


def _by_cik(table: pd.DataFrame, columns: list[str]) -> dict:
    table = table.dropna(subset=["cik", "available"])
    table = table.assign(cik=table["cik"].astype("int64")).sort_values(["cik", "available"],
                                                                       kind="stable")
    out = {}
    for cik, group in table.groupby("cik", sort=False):
        out[int(cik)] = tuple(group[c].to_numpy(dtype=float) if c != "available"
                              else group[c].to_numpy().astype("datetime64[ns]") for c in columns)
    return out


def market_of(panel, bench: str = BENCH) -> Market:
    days = panel.prices.index
    member = panel.extra["member"]
    names = [c for c in panel.prices.columns if c != bench and c in member.columns]
    table = lambda key: panel.extra[key].reindex(index=days, columns=names) \
        .to_numpy(dtype=float)                                              # noqa: E731
    close = panel.prices[names].to_numpy(dtype=float)
    raw, dollar = table("close_raw"), table("dollar_volume")
    with np.errstate(invalid="ignore", divide="ignore"):
        volume = np.where(raw > 0, dollar / raw, np.nan)
    (level, raw_carried, dollar_carried), _ = carry(close, (raw, dollar),
                                                    from_delisted_set(names))
    first = pd.Timestamp(CONFIG["first_decision"])
    if days[0].year > 2011:          # made-up panels may start later
        first = days[0]
    decisions = np.array([i for i in month_end_rows(days) if days[i] >= first], dtype=int)
    ciks = panel.extra["cik"].reindex(index=days[decisions], columns=names).to_numpy(dtype=float)
    return Market(
        days=days, names=np.array(names, dtype=str),
        column=panel.prices.columns.get_indexer(names), instruments=panel.prices.columns,
        bench=bench, level=level, close=close, raw=raw_carried, dollar=dollar_carried,
        volume=volume, cum=np.nan_to_num(table("split_cum"), nan=1.0),
        member=table("member") > 0.5,
        bench_level=panel.prices[bench].ffill().to_numpy(dtype=float),
        cik={int(i): ciks[k] for k, i in enumerate(decisions)},
        shares=_by_cik(panel.extra["shares"], ["available", "n"]),
        industry=_by_cik(panel.extra["industry"], ["available", "industry", "sector"]),
        events={c: v[0] for c, v in _by_cik(panel.extra["events"], ["available"]).items()},
        decisions=decisions)


# ------------------------------------------------------------------------------ one month end
@dataclass
class Cross:
    """Decision row ``t``: the universe U (column positions among the market's stocks) with
    turnover TO, the signal S, its industry-relative part IRR and the plain return R."""

    row: int
    cols: np.ndarray
    to: np.ndarray
    s: np.ndarray
    irr: np.ndarray
    r: np.ndarray
    counts: dict


def _peers(m: Market, t: int) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, dict]:
    """P(t): ``(stock positions, CIK, industry, sector)`` and the counts of who fails what."""
    span = int(ELIGIBLE["dollar_volume_days"])
    ciks = m.cik[t]
    empty = np.zeros(0, dtype=int)
    if t + 1 < max(span, BACK + 1):
        return empty, empty, empty, empty, {}
    window = m.dollar[t - span + 1 : t + 1]
    full = np.isfinite(window).all(axis=0)
    median = np.full(len(m.names), np.nan)
    median[full] = np.median(window[:, full], axis=0)
    with np.errstate(invalid="ignore"):
        liquid = (m.member[t] & (m.raw[t] > float(ELIGIBLE["min_close_raw"]))
                  & (median > float(ELIGIBLE["min_dollar_volume"]))
                  & np.isfinite(m.level[t - BACK : t + 1]).all(axis=0))
    day = m.days[t].to_datetime64()
    cols, out_cik, industry, sector = [], [], [], []
    for j in np.flatnonzero(liquid & np.isfinite(ciks)):
        cik = int(ciks[j])
        spans = m.industry.get(cik)
        if spans is None:
            continue
        k = int(np.searchsorted(spans[0], day, side="right")) - 1
        if k < 0 or not np.isfinite(spans[1][k]):
            continue
        cols.append(j)
        out_cik.append(cik)
        industry.append(spans[1][k])
        sector.append(spans[2][k])
    counts = {"members": int(m.member[t].sum()), "price_and_volume": int(liquid.sum()),
              "no_cik": int((liquid & ~np.isfinite(ciks)).sum()),
              "no_industry": int((liquid & np.isfinite(ciks)).sum()) - len(cols),
              "peers": len(cols)}
    return (np.array(cols, dtype=int), np.array(out_cik), np.array(industry), np.array(sector),
            counts)


def cross_section(m: Market, t: int) -> Cross:
    cols, ciks, industry, sector, counts = _peers(m, t)
    none = np.zeros(0)
    if not len(cols):
        return Cross(t, cols, none, none, none, none, counts)
    with np.errstate(invalid="ignore", divide="ignore"):
        ret = m.level[t, cols] / m.level[t - BACK, cols] - 1.0
    irr, level = industry_relative(ret, industry, sector)
    day = m.days[t].to_datetime64()
    age = int(TURNOVER["share_count_max_age_days"]) * DAY
    event_age = int(EVENTS["max_age_days"]) * DAY
    keep, to, adjust = [], [], []
    missing = {"no_share_count": 0, "no_event": 0, "few_volume_days": 0, "outside_turnover": 0}
    for k, (j, cik) in enumerate(zip(cols, ciks, strict=True)):
        counted = m.shares.get(int(cik))
        a = -1 if counted is None else int(np.searchsorted(counted[0], day, side="right")) - 1
        if a < 0 or day - counted[0][a] > age:
            missing["no_share_count"] += 1
            continue
        filed_row = max(0, int(m.days.searchsorted(counted[0][a], side="right")) - 1)
        events = m.events.get(int(cik), np.zeros(0, dtype="datetime64[ns]"))
        events = events[events <= day]
        if not len(events) or day - events[-1] > event_age:
            missing["no_event"] += 1
            continue
        value, _ = daily_turnover(m.volume[:, j], m.cum[:, j], float(counted[1][a]), filed_row, t)
        if not np.isfinite(value):
            missing["few_volume_days"] += 1
            continue
        if not float(TURNOVER["min"]) <= value <= float(TURNOVER["max"]):
            missing["outside_turnover"] += 1
            continue
        recent = events[events > day - 45 * DAY]
        rows = m.days.searchsorted(pd.DatetimeIndex(recent), side="left")
        inside = window_sessions(rows, t)
        keep.append(k)
        to.append(value)
        adjust.append(announcement_return(m.level[:, j], m.bench_level, inside))
    keep = np.array(keep, dtype=int)
    counts.update(missing, universe=len(keep),
                  sector_fallback=int((level[keep] == 1).sum()),
                  all_peers_fallback=int((level[keep] == 2).sum()),
                  with_announcement=int(sum(x != 0 for x in adjust)))
    s = irr[keep] - np.array(adjust)
    ok = np.isfinite(s)
    return Cross(t, cols[keep][ok], np.array(to)[ok], s[ok], irr[keep][ok], ret[keep][ok], counts)


def cross_sections(m: Market) -> list[Cross]:
    return [cross_section(m, int(t)) for t in m.decisions]


# ----------------------------------------------------------------------------------- the books
def low_turnover(names: np.ndarray, to: np.ndarray, cut: float) -> np.ndarray:
    """Positions (into the universe) of the ceil(c x |U|) stocks with the lowest turnover."""
    return ordered(names, to, ceil_share(cut, len(to)))


def select(m: Market, c: Cross, kind: str, cut: float) -> np.ndarray:
    """Stock positions of one book at one month end."""
    if not len(c.cols):
        return c.cols
    if kind == "all":
        return c.cols
    names = m.names[c.cols]
    low = low_turnover(names, c.to, cut)
    n = ceil_share(WORST, len(low))
    if kind == "low":
        pick = low
    elif kind == "book":
        pick = low[ordered(names[low], c.s[low], n)]
    elif kind == "control":
        pick = low[ordered(names[low], -c.s[low], n)]
    elif kind == "plain":
        pick = ordered(names, c.irr, n)
    else:
        raise ValueError(f"unknown book {kind!r}")
    return c.cols[pick]


def weights_of(m: Market, crosses: list[Cross], kind: str = "book",
               turnover_cut: float = 0.2) -> pd.DataFrame:
    """Weights frame (decision date x instrument): equal weights, reset at every fill."""
    rows, values = [], []
    for c in crosses:
        row = np.zeros(len(m.instruments))
        if kind == "spy":
            if not len(c.cols):
                continue
            row[m.instruments.get_loc(m.bench)] = 1.0
        else:
            held = select(m, c, kind, turnover_cut)
            if not len(held):
                continue
            row[m.column[held]] = 1.0 / len(held)
        rows.append(c.row)
        values.append(row)
    index = m.days[rows] if rows else pd.DatetimeIndex([], name=m.days.name)
    return pd.DataFrame(np.array(values).reshape(len(rows), len(m.instruments)), index=index,
                        columns=m.instruments)


def signal(panel, *, kind: str = "book", turnover_cut: float = 0.2,
           bench: str = BENCH) -> pd.DataFrame:
    """The weights of one book, for the engine and the look-ahead probe."""
    m = market_of(panel, bench)
    return weights_of(m, cross_sections(m), kind, turnover_cut)


# --------------------------------------------------------------- forward returns (evaluation)
def forward_returns(m: Market, start: int, stop: int, cols: np.ndarray,
                    delisting: float) -> np.ndarray:
    """Return from the close of row ``start`` to the last close on or before row ``stop``. A
    series that ended (engine's definition) inside the window takes ``delisting`` on top; no close
    on ``start``: NaN."""
    part = m.close[start : stop + 1, cols]
    has = np.isfinite(part)
    last = len(part) - 1 - np.argmax(has[::-1], axis=0)
    out = part[last, np.arange(len(cols))] / part[0] - 1.0
    whole = np.isfinite(m.close[:, cols])
    final = len(m.close) - 1 - np.argmax(whole[::-1], axis=0)
    ended = (final < len(m.close) - 6) & (final < stop)
    out = np.where(ended, (1.0 + out) * (1.0 + delisting) - 1.0, out)
    return np.where(has[0], out, np.nan)
