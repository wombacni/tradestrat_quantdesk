"""models-r10: what the twelve looks share. The rules R1 to R12 of notes/models-r10_sheets.md.

`judge` is the only place that says pass or no pass. A look runs once: `release` refuses unless the
program, this file and the sheets are committed unchanged and the card has no row in trials.csv.
"""

from __future__ import annotations

import csv
import json
import os
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parent
SHEETS = ROOT / "docs/research/center/departments/models/notes/models-r10_sheets.md"
TRIALS = HERE / "trials.csv"
US_END, COIN_END = pd.Timestamp("2021-12-31"), pd.Timestamp("2024-12-31")
SEED = 20261231

# R6, bp a side: large, middle, small shares by the first year of a span
SIDE = {
    1999: (20, 35, 60),
    2001: (12, 20, 35),
    2003: (5, 8, 15),
    2006: (3.5, 5.5, 12),
    2008: (6, 10, 22),
    2010: (3, 5, 11),
}
# scaled mean half spread in per cent by dollars a day in prices of 2021 (models-r05_thin_counts.md)
THIN_EDGES = [2.5e5, 5e5, 1e6, 2e6]
THIN = {
    1999: (1.33, 0.95, 0.71, 0.55),
    2001: (0.89, 0.68, 0.61, 0.49),
    2003: (0.28, 0.23, 0.20, 0.19),
    2008: (0.23, 0.20, 0.18, 0.16),
    2012: (0.24, 0.17, 0.14, 0.11),
    2016: (0.27, 0.21, 0.18, 0.15),
}
THIN_LEAST = 0.42


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def span(table: dict, year: int):
    if year < min(table):
        raise ValueError(f"no cost on file for {year}")
    return table[max(y for y in table if y <= year)]


def side_cost(year: int, rank, usd21) -> np.ndarray:
    """Cost of one side as a share of the money traded (R6). `rank` by dollars traded among all
    common shares, `usd21` dollars a day in prices of 2021."""
    rank, usd21 = np.asarray(rank, float), np.asarray(usd21, float)
    a, b, c = span(SIDE, year)
    out = np.where(rank <= 500, a, np.where(rank <= 1000, b, c)) / 1e4
    thin = np.asarray(span(THIN, year))[np.searchsorted(THIN_EDGES[:-1], usd21, side="right")]
    return np.where(usd21 < 2e6, np.maximum(thin, THIN_LEAST) / 100, out)


# ---------------------------------------------------------------- bills and yardsticks
def bill_days(days: pd.DatetimeIndex) -> pd.Series:
    """What a T-bill earns from the session before to each session. The rate is the one that was
    public at the session before."""
    sys.path.insert(0, str(ROOT / "scripts/nl/data"))
    import loaders_xasset

    rate = loaders_xasset.load_fred("DGS3MO")["DGS3MO"].dropna()
    return bill_from(rate, days)


def bill_from(rate: pd.Series, days: pd.DatetimeIndex) -> pd.Series:
    r = rate.sort_index().reindex(days, method="ffill").shift(1)
    gap = pd.Series(days, days).diff().dt.days
    return (r / 100 * gap / 365).fillna(0.0)


def fund_days(ticker: str, days: pd.DatetimeIndex | None = None) -> pd.Series:
    """Daily total return of a fund to the end of 2021 (Sharadar)."""
    f = pd.read_parquet(
        store() / "ext/sharadar/clean/funds.parquet",
        columns=["date", "closeadj"],
        filters=[("ticker", "==", ticker), ("date", "<=", US_END.date())],
    )
    x = pd.Series(f.closeadj.to_numpy(float), pd.DatetimeIndex(f.date)).sort_index()
    if days is not None:
        x = x.reindex(days)
    return x.pct_change(fill_method=None)


# ---------------------------------------------------------------- accounts
def places(start, end, room: int, at_once=None, seed: int = SEED) -> np.ndarray:
    """Which cases get one of `room` places (R9). `start` and `end` are sortable numbers; a place is
    free again for a case that starts at or after the end. Cases of one moment (`at_once`, else the
    start) are drawn by lot when they are more than the free places."""
    start, end = np.asarray(start), np.asarray(end)
    moment = start if at_once is None else np.asarray(at_once)
    lot = np.random.default_rng(seed).random(len(start))
    order = np.lexsort((lot, moment))
    taken, busy = np.zeros(len(start), bool), []
    for i in order:
        busy = [e for e in busy if e > start[i]]
        if len(busy) < room:
            busy.append(end[i])
            taken[i] = True
    return taken


def held(ret: np.ndarray, col, first, last, stake) -> np.ndarray:
    """Daily gain of positions bought at the close of `first` and left at the close of `last` (rows
    of `ret`, a day x share matrix without gaps): a fixed number of shares worth `stake` at entry,
    negative for a short sale. Returns one number a day, the sum over all positions."""
    out = np.zeros(len(ret))
    for c, a, b, s in zip(col, first, last, stake, strict=True):
        level = np.cumprod(1 + ret[a + 1 : b + 1, c])
        out[a + 1 : b + 1] += s * np.diff(level, prepend=1.0)
    return out


def monthly(daily: pd.Series, first: str, last: str) -> pd.Series:
    """Gains of a fixed stake summed by calendar month; months without a position are zero (R1)."""
    x = daily.loc[first:last]
    m = x.groupby(x.index.to_period("M")).sum()
    return m.reindex(pd.period_range(first, last, freq="M"), fill_value=0.0)


# ---------------------------------------------------------------- the verdict
def intercept(y: np.ndarray, x: np.ndarray | None, lags: int) -> tuple[float, float, float, int]:
    """Mean of y, or what is left of it at x = 0; its error; the slope; degrees of freedom."""
    n = len(y)
    X = np.ones((n, 1)) if x is None else np.column_stack([np.ones(n), x])
    k = X.shape[1]
    inv = np.linalg.inv(X.T @ X)
    b = inv @ X.T @ y
    u = y - X @ b
    if lags:
        g = X * u[:, None]
        s = g.T @ g
        for j in range(1, lags + 1):
            c = g[j:].T @ g[:-j]
            s += (1 - j / (lags + 1)) * (c + c.T)
        v = inv @ s @ inv * n / (n - k)
    else:
        v = inv * (u @ u) / (n - k)
    return b[0], float(np.sqrt(v[0, 0])), float(b[1]) if k > 1 else 0.0, n - k


def judge(
    lead, yard=None, hurts: float = np.nan, active: int = 0, a_year: float = 12, lags: int = 0
):
    """R4. `lead`: the tested lead by period after costs; `yard`: the yardstick's lead for a book
    that is only long; `hurts`: how far the rule lies above its comparison (plain mean); `active`:
    periods with a position. Passed: t above the one-sided 5% point and `hurts` above zero."""
    y = np.asarray(lead, float)
    x = None if yard is None else np.asarray(yard, float)
    assert np.isfinite(y).all() and (x is None or np.isfinite(x).all()), "a gap in the series"
    out = {
        "periods": len(y),
        "active": int(active),
        "years": len(y) / a_year,
        "hurts": float(hurts),
    }
    if not np.any(y):
        return out | {"ratio": 0.0, "t": 0.0, "passed": False, "note": "never a position"}
    a, se, slope, df = intercept(y, x, lags)
    rest = y if x is None else y - slope * x
    crit = float(stats.t.ppf(0.95, df))
    least = 12 if a_year == 12 else 0
    return out | {
        "lead_a_year": a * a_year,
        "ratio": float(a / rest.std(ddof=1) * np.sqrt(a_year)),
        "t": a / se,
        "needs": crit,
        "slope": slope,
        "first_line": bool(a / se > crit),
        "passed": bool(a / se > crit and hurts > 0 and active >= least),
    }


def drop(daily: pd.Series) -> float:
    """Largest fall of an account of 1 with a fixed stake, as a share of the money at the top."""
    level = 1 + daily.cumsum()
    return float((level / np.maximum(level.cummax(), 1.0) - 1).min())


def without_best_year(lead: pd.Series, yard: pd.Series | None = None) -> float:
    """Lead a year without the calendar year that brought most."""
    rest = lead if yard is None else lead - intercept(lead.to_numpy(), yard.to_numpy(), 0)[2] * yard
    y = rest.groupby(rest.index.year).sum()
    return float(y.drop(y.idxmax()).mean()) if len(y) > 1 else np.nan


# ---------------------------------------------------------------- one run a card
def release(card: str, program: str, further: str = "") -> str:
    """Stops the run unless everything it rests on is committed and the card was never computed."""
    git = ["git", "-C", str(ROOT)]
    files = [str(SHEETS), str(HERE / "r10_common.py"), str(Path(program).resolve())]
    dirty = subprocess.run(
        [*git, "status", "--porcelain", "--", *files], capture_output=True, text=True
    )
    if dirty.returncode or dirty.stdout.strip():
        sys.exit(f"not committed, no run:\n{dirty.stdout}{dirty.stderr}")
    seen = [
        r for r in csv.DictReader(TRIALS.open()) if r["round"] == "models-r10" and r["idea"] == card
    ]
    if any(r["purpose"] == "look" for r in seen) and not further:
        sys.exit(f"{card} has had its look; a further one needs --further '<the fault>'")
    return subprocess.run(
        [*git, "rev-parse", "HEAD"], capture_output=True, text=True
    ).stdout.strip()


def record(card: str, commit: str, years: str, data: str, result: dict, further: str = "") -> None:
    """Statistics into the notes, one row into trials.csv."""
    result = {"card": card, "commit": commit, "further": further, **result}
    f = SHEETS.parent / "models-r10_looks.jsonl"
    with f.open("a") as h:
        h.write(json.dumps(result, default=float) + "\n")
    t = result["tested"]
    word = "pass" if t["passed"] else "no pass"
    lead = 100 * t.get("lead_a_year", 0)
    row = [
        f"{datetime.now(UTC):%Y-%m-%d %H:%M:%S}",
        "models-r10",
        "lead",
        card,
        further or "one form, sheet of 31 December 2026",
        data,
        years,
        "look",
        word,
        f"lead {lead:.1f} points a year, ratio {t['ratio']:.2f}, t {t['t']:.2f}",
    ]
    with TRIALS.open("a", newline="") as h:
        csv.writer(h, lineterminator="\n").writerow(row)
    print(json.dumps(result, indent=1, default=float))


def mode(argv: list[str], cards: list[str]) -> tuple[str, bool, str]:
    """`<card> --count` prints counts, `<card> --run` takes the one look."""
    if len(argv) < 2 or argv[0] not in cards or argv[1] not in ("--count", "--run"):
        sys.exit(f"usage: <{'|'.join(cards)}> --count | --run [--further '<the fault>']")
    further = argv[argv.index("--further") + 1] if "--further" in argv else ""
    return argv[0], argv[1] == "--run", further
