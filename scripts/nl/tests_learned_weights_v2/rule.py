"""The frozen rule of learned_weights_v2 (docs/research/next-level/prereg/learned_weights_v2.md):
what differs from the parent ``tests_learned_weights.rule``. Everything else is the parent's and
is imported from there (features, ranks, targets, forecasts, lists, readings, foreign books).

**The one change: the estimator.** With the parent's S and g of a fit over M training months,

    w(m) = (S + (m / M) I)^-1 g        m = 60, 240, 960

the minimum over all w of ``w'Sw - 2 g'w + (m / M) |w|^2``: ridge shrunk towards zero, no sign
constraint, no prior scale, no fallback. The published sign stays inside the rank z, so a negative
weight means the data reverse it. The composite is still ``z'1``.

**Rule R1 (delisted-set series only, features and eligibility only).** A session without a close
takes the values of the series' last close (total-return level, as-traded close, traded dollar
volume) if that lies at most two sessions back. It looks backwards only. Targets, realised
returns and fills use the closes as they are (no close on the fill day: the name leaves that
month's target and reading, and the engine skips its order).

Rule R2 (unrecorded splits) changes the price level itself and lives in ``data.py``.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import yaml
from tests_learned_weights import rule as base
from tests_ndx_leaders import stock_join

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "learned_weights_v2.yaml")
    .read_text())
R1_BACK = int(CONFIG["r1"]["max_sessions_back"])
NAMES, K, BENCH, BOOK = base.NAMES, base.K, base.BENCH, base.BOOK
COMPOSITE, MOM_ONLY, EQUAL, INDEX = base.COMPOSITE, base.MOM_ONLY, base.EQUAL, base.INDEX
cell_name = base.cell_name


# ----------------------------------------------------------------------------------- rule R1
def from_delisted_set(names) -> np.ndarray:
    """Which columns are series of the delisted set (``<symbol>.dl``, ``<symbol>.dl#2`` ...)."""
    return np.array([stock_join.SUFFIX in str(n) for n in names], dtype=bool)


def carry(close: np.ndarray, others: tuple[np.ndarray, ...], columns: np.ndarray,
          back: int = R1_BACK) -> tuple[list[np.ndarray], np.ndarray]:
    """Rule R1 on day x stock arrays. In the ``columns`` marked True a session without a close
    takes, in ``close`` and in every array of ``others``, the value of the session of the series'
    last close, if that lies at most ``back`` sessions back. Returns the new arrays (``close``
    first) and the mask of the carried cells. Only rows up to a session decide its value."""
    n = len(close)
    has = np.isfinite(close)
    at = np.arange(n)[:, None]
    last = np.maximum.accumulate(np.where(has, at, -1), axis=0)
    take = ~has & (last >= 0) & (at - last <= back) & np.asarray(columns, dtype=bool)[None, :]
    rows, cols = np.nonzero(take)
    out = []
    for table in (close, *others):
        new = np.array(table, dtype=float, copy=True)
        new[rows, cols] = table[last[rows, cols], cols]
        out.append(new)
    return out, take


@dataclass
class Market(base.Market):
    """The parent's market with the closes the features see (``feature_close``: rule R1 applied)
    and the mask of the carried cells. ``close`` stays as the data has it: targets, realised
    returns and fills use it."""

    feature_close: np.ndarray | None = None
    carried: np.ndarray | None = None


def us_market(panel, bench: str = BENCH) -> Market:
    """The parent's S&P 500 market (same members, price floor and liquidity rule) after rule R1:
    the as-traded close and the traded dollar volume that eligibility reads, and the level the
    features read, are carried over short holes of delisted-set series."""
    days = panel.prices.index
    members = panel.extra["member"]
    names = [c for c in panel.prices.columns if c != bench and c in members.columns]
    table = lambda key: panel.extra[key].reindex(index=days, columns=names) \
        .to_numpy(dtype=float)                                              # noqa: E731
    (level, raw, dollar), take = carry(panel.prices[names].to_numpy(dtype=float),
                                       (table("close_raw"), table("dollar_volume")),
                                       from_delisted_set(names))
    frame = lambda values: pd.DataFrame(values, index=days, columns=names)  # noqa: E731
    seen = SimpleNamespace(prices=panel.prices, extra={**panel.extra, "close_raw": frame(raw),
                                                       "dollar_volume": frame(dollar)})
    market = base.us_market(seen, bench)
    if list(market.names) != names:
        raise RuntimeError("the parent's market has other columns than rule R1 was applied to")
    return Market(days=market.days, names=market.names, close=market.close, bench=market.bench,
                  decisions=market.decisions, ok=market.ok, member=market.member,
                  rows=market.rows, feature_close=level, carried=take)


def cross_sections(market: base.Market) -> list[base.Cross]:
    """Every month end with its eligible stocks, the features from the carried closes (a market
    without them, as abroad, is the parent's)."""
    feature_close = getattr(market, "feature_close", None)
    if feature_close is None:
        return base.cross_sections(market)
    values = base.feature_values(replace(market, close=feature_close))
    out = []
    for d, i in enumerate(market.decisions):
        cols = np.flatnonzero(market.ok[d] & np.isfinite(values[d]).all(axis=1))
        out.append(base.Cross(row=int(i), cols=cols, z=base.unit_rank(values[d][cols])))
    return out


# ------------------------------------------------------------------------------- the estimator
def solve(s: np.ndarray, g: np.ndarray, lam: float) -> np.ndarray:
    """``(S + lam I)^-1 g``, ``lam`` = m / M: the weights of one fit. No constraint."""
    return np.linalg.solve(np.asarray(s, dtype=float) + float(lam) * np.eye(len(g)),
                           np.asarray(g, dtype=float))


def fits(market: base.Market, crosses: list[base.Cross], priors) -> list[dict]:
    """One entry per fit date (the last session of a year, from the parent's first fit date):
    ``{"row", "date", "months", "mean_rank_correlation", "weights": {m: w}}``. Training months
    and moments are the parent's (months whose session t+64 is on or before the fit date)."""
    table = base.moments(market, crosses)
    out = []
    for c in crosses:
        day = market.days[c.row]
        if day.month != 12 or day < base.FIRST_FIT:
            continue
        use = [(s, g) for row, s, g in table if row + base.HORIZON + 1 <= c.row]
        if not use:
            continue
        s = np.mean([u[0] for u in use], axis=0)
        g = np.mean([u[1] for u in use], axis=0)
        out.append({"row": c.row, "date": day, "months": len(use),
                    "mean_rank_correlation": dict(zip(NAMES, g.tolist(), strict=True)),
                    "weights": {m: solve(s, g, float(m) / len(use)) for m in priors}})
    return out


# ------------------------------------------------------------------------------------ the books
def us_books(panel, priors, bench: str = BENCH) -> tuple[dict[str, pd.DataFrame], dict]:
    """Every book of the US test as a weights frame (rows dated the month end), and the parts the
    readings need. The parent's book rule on the forecasts of this version."""
    market = us_market(panel, bench)
    crosses = cross_sections(market)
    fitted = fits(market, crosses, priors)
    table = base.weights_table(fitted) if fitted else pd.DataFrame()
    scored = base.forecasts(market, crosses, table, priors)
    columns = panel.prices.columns
    at = columns.get_indexer(market.names)
    index = market.days[[c.row for c, _ in scored]]
    share = 1.0 / BOOK["names"]
    books: dict[str, pd.DataFrame] = {}
    held: dict[str, list] = {}
    for name in (*[cell_name(m) for m in priors], COMPOSITE, MOM_ONLY):
        held[name] = base.lists(market, scored, name)
        rows = []
        for _, cols in held[name]:
            w = np.zeros(len(columns))
            w[at[cols]] = share
            rows.append(w)
        books[name] = base.frame_of(index, columns, rows)
    rows = []
    for c, _ in scored:
        w = np.zeros(len(columns))
        if len(c.cols):
            w[at[c.cols]] = 1.0 / len(c.cols)
        rows.append(w)
    books[EQUAL] = base.frame_of(index, columns, rows)
    only = np.zeros(len(columns))
    only[columns.get_loc(bench)] = 1.0
    books[INDEX] = base.frame_of(index[:1], columns, [only] if len(index) else [])
    return books, {"market": market, "crosses": crosses, "fits": fitted, "table": table,
                   "scored": scored, "held": held}


def probe_signal(panel, priors=(60, 240, 960), bench: str = BENCH) -> pd.DataFrame:
    """What the look-ahead probe compares: every book and every forecast value."""
    books, model = us_books(panel, tuple(priors), bench)
    return base.side_by_side({**books, **base.forecast_frames(model, panel.prices.columns)})


def holdings_ranks(model: dict, use: np.ndarray | None = None) -> dict:
    """What each book buys: the mean over the months (``use``: a mask over them) of the mean
    position of its holdings on each signed metric, as a share from 0 (worst by the published
    sign) to 1 (best); 0.5 is the average eligible stock. No return enters."""
    scored = model["scored"]
    use = np.ones(len(scored), dtype=bool) if use is None else np.asarray(use, dtype=bool)
    out = {}
    for name, lists in model["held"].items():
        rows = []
        for (c, _), (_, cols), wanted in zip(scored, lists, use, strict=True):
            if not wanted or not cols:
                continue
            place = {int(col): k for k, col in enumerate(c.cols)}
            inside = [place[col] for col in cols if col in place]
            if inside:
                rows.append(c.z[inside].mean(axis=0) / np.sqrt(12.0) + 0.5)
        mean = np.mean(rows, axis=0) if rows else np.full(K, np.nan)
        out[name] = dict(zip(NAMES, mean.tolist(), strict=True))
    return out
