# ruff: noqa: E501
"""Shared code of the search area ``portfolio``: series of the desk's records, cut at the end of their
development period BEFORE anything is computed, book-keeping of looks (trials.csv) and statistics.

Never returns a row after the record's own ``dev_end``, nor after the search's hard limits (stocks and funds
2021-12-31, family crypto 2024-12-31). Uses the desk's bench statistics (scripts/nl/bench/stats.py).
"""

from __future__ import annotations

import csv
import os
import sys
from datetime import date
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[3]
# the store of the main checkout is found from a worktree too
STORE = Path(
    os.environ.get("QUANTDESK_STORE")
    or next(
        (p / "data/store" for p in (REPO, *REPO.parents) if (p / "data/store/daily").is_dir()),
        REPO / "data/store",
    )
)
SCRATCH = Path("/private/tmp/claude-501/s/458681496549/scratchpad/search/portfolio")
HARD = {"crypto": pd.Timestamp("2024-12-31")}
HARD_DEFAULT = pd.Timestamp("2021-12-31")
SPREAD = 0.025  # financing above the T-bill, protocol amendment A1

sys.path.insert(0, str(REPO / "scripts" / "nl"))
from bench import stats  # noqa: E402, F401


def records() -> dict:
    return yaml.safe_load((HERE / "records.yaml").read_text())


def _path(text: str) -> Path:
    kind, _, rest = text.partition(":")
    return {"store": STORE, "repo": REPO}[kind] / rest


def load(rid: str, table: dict | None = None) -> pd.Series:
    """Daily net total return of one record, development period only."""
    table = table or records()
    one = table[rid]
    end = min(pd.Timestamp(one["dev_end"]), HARD.get(one.get("family"), HARD_DEFAULT))
    if "splice" in one:
        parts = one["splice"]
        out = []
        for i, (src, start) in enumerate(parts):
            s = load(src, table).loc[start:]
            if i + 1 < len(parts):
                s = s[s.index < pd.Timestamp(parts[i + 1][1])]
            out.append(s)
        s = pd.concat(out)
    else:
        p = _path(one["file"])
        d = pd.read_parquet(p) if p.suffix == ".parquet" else pd.read_csv(p)
        if "date" in one:
            d = d.assign(**{one["date"]: pd.to_datetime(d[one["date"]])}).set_index(one["date"])
        d.index = pd.to_datetime(d.index)
        d = d.sort_index().loc[:end]  # the cut comes first
        for k, v in one.get("where", {}).items():
            d = d[d[k] == v]
        col = tuple(one["col"].split("/")) if "/" in one["col"] else one["col"]
        s = d[col]
        if "avg_by" in one:
            s = s.groupby(level=0).mean()
        if one.get("rf_add"):
            s = s + tbill(s.index)
    s = s.astype(float).dropna().loc[one.get("start") : end]
    if not s.index.is_monotonic_increasing or not s.index.is_unique:
        raise ValueError(f"{rid}: dates not increasing or not unique")
    if s.index[-1] > end:
        raise ValueError(f"{rid}: rows after the development period")
    return s.rename(rid)


def french(name: str) -> pd.DataFrame:
    d = pd.read_parquet(STORE / "ext/french/clean" / f"{name}.parquet")
    d = d[d.index <= HARD_DEFAULT]
    return d.set_index("series", append=True)["value"].unstack()


def market() -> pd.DataFrame:
    """US market total return and T-bill, daily, July 1926 on (French)."""
    f = french("f-f_research_data_factors_daily__factors_daily")
    return pd.DataFrame({"mkt": f["Mkt-RF"] + f["RF"], "rf": f["RF"]})


def tbill(index) -> pd.Series:
    rf = market()["rf"]
    return rf.reindex(rf.index.union(index)).ffill().reindex(index)


def fund(sym: str) -> pd.Series:
    """Daily total return of a US fund (the daily store's close is adjusted for dividends)."""
    c = pd.read_parquet(STORE / "daily" / f"{sym}.parquet", columns=["close"])["close"]
    return c[c.index <= HARD_DEFAULT].pct_change(fill_method=None).dropna().rename(sym)


def cagr(r) -> float:
    r = np.asarray(r)
    return float(np.exp(np.log1p(r).mean() * 252) - 1)


def max_dd(r) -> float:
    w = np.cumprod(1 + np.asarray(r))
    return float((w / np.maximum.accumulate(np.maximum(w, 1.0)) - 1).min())


def sharpe(r, rf) -> float:
    x = np.asarray(r) - np.asarray(rf)
    return float(x.mean() / x.std(ddof=1) * 252**0.5)


def summary(r: pd.Series, rf: pd.Series) -> dict:
    return {
        "cagr": cagr(r),
        "vol": float(r.std() * 252**0.5),
        "sharpe": sharpe(r, rf),
        "mdd": max_dd(r),
    }


def same_loss_share(book: pd.Series, rf: pd.Series, target_mdd: float) -> float:
    """Constant share of the plain book (rest in T-bills, above 1 financed) with this largest loss."""
    lo, hi = 0.0, 2.0
    for _ in range(40):
        k = (lo + hi) / 2
        if max_dd(blend(book, rf, k)) < target_mdd:
            hi = k
        else:
            lo = k
    return (lo + hi) / 2


def blend(book, rf, k):
    return k * book + (1 - k) * rf - max(k - 1, 0) * SPREAD / 252


def log_trial(rows: list[dict]) -> None:
    """One row per variant looked at. Rows with the same idea, variant, book and period are not repeated."""
    p = HERE / "trials.csv"
    cols = ["idea", "variant", "book", "period", "figure", "date"]
    old = list(csv.DictReader(p.open())) if p.exists() else []
    seen = {tuple(r[c] for c in cols[:4]) for r in old}
    with p.open("a", newline="") as f:
        w = csv.DictWriter(f, cols)
        if not old:
            w.writeheader()
        for r in rows:
            if tuple(str(r[c]) for c in cols[:4]) not in seen:
                w.writerow({**{c: r[c] for c in cols[:5]}, "date": str(date.today())})
