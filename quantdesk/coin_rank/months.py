"""True funding, by the month: the archive has it early in the month after. Until then the day files
hold the estimate from the premium index (``coin_demand.tables.provisional``).

``<month>.npz``: the contracts, the hours between their last payments, and every payment as (hour of
the month, contract, rate). A stamp of 00:00 on the first belongs to the month that begins.

``from.csv`` says from which day on a month's file is used in a decision: the first day whose tables
are taken after it was published. A day that is decided late sees what it would have seen in time.
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd

H, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
RUN = 12 * H                                           # the job runs at noon of the day after


@dataclass
class Month:
    symbols: list
    every: np.ndarray
    rate: np.ndarray                                   # hour of the month x contract


def hours(month: str) -> pd.DatetimeIndex:
    a = pd.Timestamp(month)
    return pd.date_range(a, a + pd.offsets.MonthBegin(1), freq="h", inclusive="left")


def write(folder: Path, month: str, got: dict[str, tuple[int, pd.Series]]) -> Path:
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{month}.npz"
    if out.exists():
        raise FileExistsError(out.name)
    names, grid = sorted(got), hours(month)
    at, of, rate = [], [], []
    for i, s in enumerate(names):
        r = got[s][1]
        k = grid.get_indexer(r.index)
        at += k[k >= 0].tolist()
        of += [i] * int((k >= 0).sum())
        rate += r.to_numpy()[k >= 0].tolist()
    part = out.with_suffix(".part.npz")
    np.savez_compressed(part, symbols=np.array(names, dtype=str), at=np.array(at, np.int16),
                        every=np.array([got[s][0] for s in names], np.int16),
                        of=np.array(of, np.int16), rate=np.array(rate, np.float32))
    part.replace(out)
    return out


def there(folder: Path) -> list[str]:
    return sorted(f.stem for f in folder.glob("????-??.npz"))


def read(folder: Path, month: str) -> Month:
    with np.load(folder / f"{month}.npz", allow_pickle=False) as f:
        names = [str(s) for s in f["symbols"]]
        rate = np.zeros((len(hours(month)), len(names)), dtype=np.float32)
        rate[f["at"], f["of"]] = f["rate"]
        return Month(names, f["every"], rate)


@dataclass(frozen=True)
class Terms:
    """How a contract pays: hours between two payments, and the interest rate of eight hours in the
    exchange's formula: 0.01%, but nothing for a few (Bitcoin's is 0.01%, that of BNB is zero)."""

    every: int
    interest: float = 1e-4


def note(folder: Path, month: str, published: pd.Timestamp) -> None:
    """Once. The tables of a day are taken at noon of the next, so a file that came out before that
    noon counts for the day."""
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / "from.csv"
    new = not out.exists()
    if not new and f"\n{month}," in out.read_text(encoding="utf-8"):
        return
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["month", "published", "from"])
        w.writerow([month, f"{published:%Y-%m-%dT%H:%M}", f"{first_day(published):%Y-%m-%d}"])


def first_day(published: pd.Timestamp) -> pd.Timestamp:
    return (published - DAY - RUN).normalize() + DAY


def noted(folder: Path) -> dict[str, pd.Timestamp]:
    """Months that came since the depot began -> the first day whose decisions use them."""
    if not (folder / "from.csv").exists():
        return {}
    with open(folder / "from.csv", newline="", encoding="utf-8") as f:
        got = {r["month"]: pd.Timestamp(r["from"]) for r in csv.DictReader(f)}
    return {m: d for m, d in got.items() if m in there(folder)}


def usable(folder: Path, day: pd.Timestamp) -> list[str]:
    """Months whose file a decision on the tables of ``day`` may use. One without a note was laid in
    before the depot began."""
    start = noted(folder)
    return [m for m in there(folder) if m not in start or start[m] <= day]


def terms(folder: Path, day: pd.Timestamp | None = None) -> dict[str, Terms]:
    """The terms of each contract by the newest month that names it: its interest is zero if more
    of its payments were exactly zero than exactly the base rate. ``day``: as they were known when
    the files of this day were taken."""
    out = {}
    for m in there(folder) if day is None else usable(folder, day - DAY):
        with np.load(folder / f"{m}.npz", allow_pickle=False) as f:
            rate, of, hours_ = f["rate"], f["of"], f["every"].astype(int)
            base = np.isclose(rate, 1e-4 * hours_[of] / 8, atol=1e-9, rtol=0)
            zero, usual = (np.bincount(of, x, len(hours_)) for x in (rate == 0, base))
            out |= {str(s): Terms(int(e), 0.0 if z > u else 1e-4) for s, e, z, u in zip(
                f["symbols"], hours_, zero, usual, strict=True) if e}
    return out


def lay_over(funding: np.ndarray, times: pd.DatetimeIndex, symbols: list, folder: Path,
             only: list[str] | None = None) -> np.ndarray:
    """``funding`` (hour x coin) with the true payments of the months that are there. A contract
    without a file keeps the estimate."""
    out, own = funding.copy(), pd.Index(times.strftime("%Y-%m"))
    for m in there(folder) if only is None else only:
        rows = np.flatnonzero(own == m)
        if not len(rows):
            continue
        month = read(folder, m)
        at = pd.Series(np.arange(len(month.symbols)), month.symbols).reindex(symbols).to_numpy()
        k = np.flatnonzero(np.isfinite(at))
        hour = ((times[rows] - pd.Timestamp(m)) / H).to_numpy().astype(int)
        out[np.ix_(rows, k)] = month.rate[np.ix_(hour, at[k].astype(int))]
    return out
