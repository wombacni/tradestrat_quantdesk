"""The frozen rule of path_shape (docs/research/next-level/prereg/path_shape.md).

At each month end t, for every eligible stock with M0 the month end twelve months before t and Mk
the k-th month end after it, ``CRk = P(Mk) / P(M0) - 1`` for k = 1..12. Each CRk is ranked across
the N eligible stocks, ``x = sqrt(12) ((rank - 0.5) / N - 0.5)``; the features are the twelve x
and the twelve ``q = (x^2 - 1) sqrt(5) / 2``. The target of a month is the same rank transform of
the return from the first close after t to the first close after the next month end.

Fit at the last session F of each year, from 31 Dec 2014, over the M month ends from 31 Jan 2012
whose target ends by F: ``S`` = mean of (1/N) sum z z', ``g`` = mean of (1/N) sum z y,
``w(m) = (S + (m / M) I)^-1 g``. The forecast is ``z'w(m)`` with the latest fit dated on or before
t. Book: keep a holding while it is inside the best 150, fill to 50 from the best not held, 1/50
each; the weights row is dated t and the engine fills it at the next close (lag 1).

The panel, members, eligibility and rule R1 are ``tests_learned_weights_v2.rule.us_market``; the
solver, the book rule, the ranks and the realised returns are imported too. Nothing here reads a
file except the constants; every function works on the panel it is given.
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import yaml
from tests_learned_weights import rule as base
from tests_learned_weights_v2 import rule as v2

CONFIG = yaml.safe_load(
    (Path(__file__).resolve().parents[3] / "config" / "research" / "path_shape.yaml").read_text())
MONTHS = int(CONFIG["months"])
CLOSES = int(CONFIG["closes_needed"])
SKIP, LOOKBACK = int(CONFIG["mom"]["skip"]), int(CONFIG["mom"]["lookback"])
FIRST_TRAINING = pd.Timestamp(CONFIG["first_training_month_end"])
STORE_TRAINING = pd.Timestamp(CONFIG["store_first_training_month_end"])
FIRST_FIT = pd.Timestamp(CONFIG["first_fit"])
BOOK = CONFIG["book"]
BENCH, FOREIGN = base.BENCH, base.FOREIGN
FEATURES = tuple([f"CR{k}" for k in range(1, MONTHS + 1)]
                 + [f"SQ{k}" for k in range(1, MONTHS + 1)])
#: the variants of the same ridge: the headline, the 12 x alone, the longer training history
VARIANTS = {"prior": (FIRST_TRAINING, len(FEATURES)), "linear": (FIRST_TRAINING, MONTHS),
            "store": (STORE_TRAINING, len(FEATURES))}
MOM_ONLY, EQUAL, INDEX = base.MOM_ONLY, base.EQUAL, base.INDEX


def cell_name(prior_months, variant: str = "prior") -> str:
    return f"{variant}_{int(prior_months)}"


@dataclass
class Cross:
    """One month end: its row in the market, the eligible stocks (column positions), the raw
    CR1..CR12, the features (stock x 24) and the ranked 12-1 momentum."""

    row: int
    cols: np.ndarray
    cr: np.ndarray
    z: np.ndarray
    mom: np.ndarray


# ------------------------------------------------------------------------------- the features
def features(cr: np.ndarray) -> np.ndarray:
    """``[x, q]`` of the stock x 12 table of cumulative returns."""
    x = base.unit_rank(cr)
    return np.hstack([x, (x**2 - 1.0) * math.sqrt(5.0) / 2.0])


def cross_sections(market: base.Market) -> list[Cross]:
    """Every month end with twelve month ends behind it: the stocks that are ``ok`` and have a
    close on each of the last 253 sessions (the carried closes of rule R1 where the market has
    them) and on the thirteen month ends."""
    level = getattr(market, "feature_close", None)
    level = market.close if level is None else level
    has = np.cumsum(np.isfinite(level), axis=0)
    out = []
    for d in range(MONTHS, len(market.decisions)):
        i = int(market.decisions[d])
        ends = market.decisions[d - MONTHS : d + 1]
        if i < CLOSES - 1:
            continue
        count = has[i] - (has[i - CLOSES] if i >= CLOSES else 0)
        use = market.ok[d] & (count == CLOSES) & np.isfinite(level[ends]).all(axis=0)
        cols = np.flatnonzero(use)
        if not len(cols):
            continue
        cr = (level[ends[1:]][:, cols] / level[ends[0], cols] - 1.0).T
        mom = level[i - SKIP, cols] / level[i - LOOKBACK, cols] - 1.0
        out.append(Cross(row=i, cols=cols, cr=cr, z=features(cr), mom=base.unit_rank(mom)))
    return out


# ---------------------------------------------------------------------------------- the fit
def moments(market: base.Market, crosses: list[Cross]) -> list[dict]:
    """Per month end whose target exists: ``{"row", "end", "S", "g"}`` with ``end`` the row the
    target's return ends on (the first close after the next month end)."""
    last = base.filled(market.close)
    decisions = market.decisions
    out = []
    for c in crosses:
        d = int(np.searchsorted(decisions, c.row))
        if d + 1 >= len(decisions) or decisions[d + 1] + 1 >= len(market.days):
            continue
        end = int(decisions[d + 1]) + 1
        ret = base.forward_return(market.close, last, c.row + 1, end, c.cols)
        have = np.isfinite(ret)
        if have.sum() < 2:
            continue
        z, y = c.z[have], base.unit_rank(ret[have])
        out.append({"row": c.row, "end": end, "S": z.T @ z / len(y), "g": z.T @ y / len(y)})
    return out


def fits(market: base.Market, crosses: list[Cross], priors, table: list[dict] | None = None,
         variant: str = "prior") -> list[dict]:
    """One entry per fit date: ``{"row", "date", "months", "first_month", "last_month",
    "mean_rank_correlation", "weights": {m: w}}``."""
    start, size = VARIANTS[variant]
    table = moments(market, crosses) if table is None else table
    out = []
    for i in market.decisions:
        day = market.days[i]
        if day.month != 12 or day < FIRST_FIT:
            continue
        use = [t for t in table if market.days[t["row"]] >= start and t["end"] <= i]
        if not use:
            continue
        s = np.mean([t["S"][:size, :size] for t in use], axis=0)
        g = np.mean([t["g"][:size] for t in use], axis=0)
        out.append({"row": int(i), "date": day, "months": len(use),
                    "first_month": market.days[use[0]["row"]],
                    "last_month": market.days[use[-1]["row"]],
                    "mean_rank_correlation": dict(zip(FEATURES[:size], g.tolist(), strict=True)),
                    "weights": {m: v2.solve(s, g, float(m) / len(use)) for m in priors}})
    return out


def weights_table(fitted: list[dict]) -> pd.DataFrame:
    """The fits as a table: index fit date, columns (prior months, feature)."""
    rows = {f["date"]: {(m, FEATURES[k]): v for m, w in f["weights"].items()
                        for k, v in enumerate(w)} for f in fitted}
    out = pd.DataFrame.from_dict(rows, orient="index").sort_index()
    out.columns = pd.MultiIndex.from_tuples(out.columns, names=["prior_months", "feature"])
    return out


# ---------------------------------------------------------------------------- the forecasts
def forecasts(market: base.Market, crosses: list[Cross], tables: dict[str, pd.DataFrame],
              priors) -> list[tuple[Cross, dict]]:
    """Per month end from the first fit on: the forecasts of every variant in ``tables`` and
    momentum, each aligned with ``cross.cols``."""
    out = []
    for c in crosses:
        scores = {}
        for variant, table in tables.items():
            row = base.latest_weights(table, market.days[c.row]) if len(table) else None
            if row is None:
                break
            for m in priors:
                w = row[m]
                size = VARIANTS[variant][1]
                scores[cell_name(m, variant)] = \
                    c.z[:, :size] @ w.reindex(FEATURES[:size]).to_numpy(dtype=float)
        else:
            scores[MOM_ONLY] = c.mom.copy()
            out.append((c, scores))
    return out


def lists(market: base.Market, scored, name: str, enter=None, keep=None):
    return base.lists(market, scored, name, BOOK["names"] if enter is None else enter,
                      BOOK["keep"] if keep is None else keep)


# -------------------------------------------------------------------------------- the books
def us_books(panel, priors, bench: str = BENCH) -> tuple[dict[str, pd.DataFrame], dict]:
    """Every book of the US test (rows dated the month end) and the parts the readings need."""
    market = v2.us_market(panel, bench)
    crosses = cross_sections(market)
    table = moments(market, crosses)
    fitted = {v: fits(market, crosses, priors, table, v) for v in VARIANTS}
    tables = {v: weights_table(f) if f else pd.DataFrame() for v, f in fitted.items()}
    scored = forecasts(market, crosses, tables, priors)
    columns = panel.prices.columns
    at = columns.get_indexer(market.names)
    index = market.days[[c.row for c, _ in scored]]
    books: dict[str, pd.DataFrame] = {}
    held: dict[str, list] = {}
    for name in (*[cell_name(m, v) for v in VARIANTS for m in priors], MOM_ONLY):
        held[name] = lists(market, scored, name) if scored else []
        rows = []
        for _, cols in held[name]:
            w = np.zeros(len(columns))
            w[at[cols]] = 1.0 / BOOK["names"]
            rows.append(w)
        books[name] = base.frame_of(index, columns, rows)
    rows = []
    for c, _ in scored:
        w = np.zeros(len(columns))
        w[at[c.cols]] = 1.0 / len(c.cols)
        rows.append(w)
    books[EQUAL] = base.frame_of(index, columns, rows)
    only = np.zeros(len(columns))
    only[columns.get_loc(bench)] = 1.0
    books[INDEX] = base.frame_of(index[:1], columns, [only] if len(index) else [])
    return books, {"market": market, "crosses": crosses, "moments": table, "fits": fitted,
                   "tables": tables, "scored": scored, "held": held}


def probe_signal(panel, priors=(60, 240, 960), bench: str = BENCH) -> pd.DataFrame:
    """What the look-ahead probe compares: every book and every forecast value."""
    books, model = us_books(panel, tuple(priors), bench)
    return base.side_by_side({**books, **base.forecast_frames(model, panel.prices.columns)})


# ------------------------------------------------------------------------------ the readings
def with_momentum(market: base.Market, scored, priors) -> pd.DataFrame:
    """Per month end: the rank correlation of each cell's forecast with 12-1 momentum. No return
    enters."""
    rows = {market.days[c.row]: {cell_name(m): base.spearman(s[cell_name(m)], s[MOM_ONLY])
                                 for m in priors} for c, s in scored}
    return pd.DataFrame.from_dict(rows, orient="index")


def rank_correlations(scored, realised, priors, variants=tuple(VARIANTS)) -> pd.DataFrame:
    """Per month (indexed by the day its return ends): the rank correlation with the realised
    return of every cell, of each variant's mean over the penalties (``learned``, ``linear``,
    ``store``) and of momentum; the same after the month's regression on momentum (``_ex_mom``);
    ``n``: stocks."""
    label = {"prior": "learned", "linear": "linear", "store": "store"}
    rows = {}
    for (_, scores), got in zip(scored, realised, strict=True):
        if got is None:
            continue
        day, ret = got
        mom = scores[MOM_ONLY]
        row = {"n": int(np.isfinite(ret).sum()), MOM_ONLY: base.spearman(mom, ret)}
        for variant in variants:
            raw, ex = [], []
            for m in priors:
                score = scores[cell_name(m, variant)]
                raw.append(base.spearman(score, ret))
                ex.append(base.spearman(base.without(score, mom), ret)
                          if len(mom) > 2 else float("nan"))
                row[cell_name(m, variant)] = raw[-1]
            row[label[variant]] = float(np.mean(raw))
            row[f"{label[variant]}_ex_mom"] = float(np.mean(ex))
        rows[day] = row
    return pd.DataFrame.from_dict(rows, orient="index")


def holdings_position(model: dict, names, use: np.ndarray | None = None) -> dict:
    """What a book buys: the mean over the months of the mean position of its holdings on each
    CR (0 lowest, 1 highest, 0.5 the average eligible stock). No return enters."""
    scored = model["scored"]
    use = np.ones(len(scored), dtype=bool) if use is None else np.asarray(use, dtype=bool)
    out = {}
    for name in names:
        rows = []
        for (c, _), (_, cols), wanted in zip(scored, model["held"][name], use, strict=True):
            if not wanted or not cols:
                continue
            place = {int(col): k for k, col in enumerate(c.cols)}
            inside = [place[col] for col in cols if col in place]
            share = base.unit_rank(c.cr) / math.sqrt(12.0) + 0.5
            rows.append(share[inside].mean(axis=0))
        if rows:
            out[name] = dict(zip(FEATURES[:MONTHS], np.mean(rows, axis=0).tolist(), strict=True))
    return out


# ------------------------------------------------------------------------- the foreign books
def foreign_books(panel, table: pd.DataFrame, priors) -> tuple[dict[str, pd.DataFrame], dict]:
    """The five markets with the US weights of ``table`` (latest fit on or before t): per country
    a tenth of the eligible names, kept inside the best three tenths, each country one fifth; all
    filled on the first day after the month ends on which every exchange is open."""
    markets = base.foreign_markets(panel)
    months = base.common_fill_rows(panel, markets)
    scored = {}
    for code, market in markets.items():
        wanted = {rows[code] for rows, _ in months}
        crosses = [c for c in cross_sections(market) if c.row in wanted]
        scored[code] = forecasts(market, crosses, {"prior": table}, priors)
    months = [(rows, fill) for rows, fill in months
              if all(any(c.row == rows[code] for c, _ in scored[code]) for code in markets)]
    for code in markets:
        wanted = {rows[code] for rows, _ in months}
        scored[code] = [(c, s) for c, s in scored[code] if c.row in wanted]
    columns = panel.prices.columns
    index = panel.prices.index[[fill - 1 for _, fill in months]]
    enter = base.share_of(float(FOREIGN["enter_share"]))
    keep = base.share_of(float(FOREIGN["keep_share"]))
    books = {}
    for name in (*[cell_name(m) for m in priors], MOM_ONLY, EQUAL):
        rows = [np.zeros(len(columns)) for _ in months]
        for code, market in markets.items():
            at = columns.get_indexer(market.names)
            held = [(c.row, list(c.cols)) for c, _ in scored[code]] if name == EQUAL \
                else lists(market, scored[code], name, enter, keep)
            for k, (_, cols) in enumerate(held):
                if cols:
                    rows[k][at[cols]] = 1.0 / len(markets) / len(cols)
        books[name] = base.frame_of(index, columns, rows)
    return books, {"markets": markets, "months": months, "scored": scored}


def foreign_tables(panel, parts: dict, priors) -> dict:
    """Per country the monthly rank correlations with the return from one common fill day to the
    next; ``pooled``: per month the equal mean of the five."""
    markets, months, scored = parts["markets"], parts["months"], parts["scored"]
    ends = panel.prices.index[[fill for _, fill in months]]
    by_country = {}
    for code, market in markets.items():
        own = np.searchsorted(market.rows, [fill for _, fill in months])
        realised = base.realised_returns(market, scored[code], fill_rows=own)
        ranks = rank_correlations(scored[code], realised, priors, variants=("prior",))
        at = {market.days[own[k + 1]]: ends[k + 1] for k in range(len(months) - 1)}
        by_country[code] = ranks.rename(index=at)
    common = sorted(set.intersection(*[set(t.index) for t in by_country.values()]))
    pooled = sum(by_country[c].loc[common] for c in markets) / len(markets)
    return {"by_country": by_country, "pooled": pooled}


# --------------------------------------------------------------------------- the industries
def industry_table(returns: pd.DataFrame, weights: pd.DataFrame, priors) -> pd.DataFrame:
    """Monthly rank correlations on industry portfolios with one set of US weights (the first fit
    of ``weights``): inputs compounded from the twelve monthly returns to t, the forecast read
    against the return of month t+1 (lag 0, indexed by that month). Momentum: months t-11 to
    t-1."""
    first = weights.iloc[0]
    w = {m: first[m].reindex(FEATURES).to_numpy(dtype=float) for m in priors}
    values = returns.to_numpy(dtype=float)
    rows = {}
    for t in range(MONTHS - 1, len(values) - 1):
        window = values[t - MONTHS + 1 : t + 1]
        ahead = values[t + 1]
        cols = np.flatnonzero(np.isfinite(window).all(axis=0) & np.isfinite(ahead))
        if len(cols) < 10:
            continue
        cr = (np.cumprod(1.0 + window[:, cols], axis=0) - 1.0).T
        mom = base.unit_rank(np.prod(1.0 + window[:-1, cols], axis=0) - 1.0)
        z = features(cr)
        cells = [base.spearman(z @ w[m], ahead[cols]) for m in priors]
        rows[returns.index[t + 1]] = {
            "n": len(cols), "learned": float(np.mean(cells)),
            MOM_ONLY: base.spearman(mom, ahead[cols]),
            **{cell_name(m): v for m, v in zip(priors, cells, strict=True)}}
    return pd.DataFrame.from_dict(rows, orient="index")
