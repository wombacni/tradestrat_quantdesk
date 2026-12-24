"""How often would the parameters have to move? (plan, section 7, last part). No test.

The events and outcomes of a study are causal, so the map at a cutoff is the study's events whose
window had ended by then (``embargo``); ``tests`` checks this against ``build_map`` at the cutoff.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

from . import durations, stats
from .build import contrast_series
from .core import CONFIG
from .outcomes import ExitStudy

SPEC = CONFIG["frequency"]
WINDOWS = CONFIG["increasing"]["windows"]
SMOOTHERS = CONFIG["increasing"]["smoothers"]
FRAMES, TYPES = CONFIG["frames"], CONFIG["types"]
FALLS = CONFIG["exits"]["fall"]
THRESHOLDS = SPEC["thresholds"]
CHOICES = {"window": WINDOWS, "frame": FRAMES, "fall": FALLS, "threshold": THRESHOLDS}


class MonthlySeries:
    """month x series tables of everything the reading follows. ``wait``: sessions that must pass
    after the signal before a month's last event is complete."""

    def __init__(self, study):
        f, o = study.f, study.o
        self.f = f
        first = CONFIG["first_year"] * 12 + 1
        self.months = np.arange(first, int(f.month.max()) + 1)
        h = CONFIG["contrast_horizon"]
        everything = np.arange(len(f.year)) >= 0
        by = {c.name: c for c in study.cells}
        self.names, columns, self.wait = [], [], []

        def add(key, months, series, wait):
            col = np.full(len(self.months), np.nan)
            col[months - first] = series
            self.names.append(key)
            columns.append(col)
            self.wait.append(wait)

        def mean_of(cell):
            return stats.month_means(o.e2[h][cell.t, cell.i], f.month[cell.t])

        for w in WINDOWS:
            for s in SMOOTHERS:
                cell = by[f"D_63_{s}_{w}"]
                add(("window", w), *contrast_series(study, cell, by[cell.base], o.e2[h],
                                                    everything), h + 1)
        for n in FRAMES:
            for k in TYPES:
                add(("frame", n), *mean_of(by[f"A_{k}_{n}"]), h + 1)
        for value in THRESHOLDS:
            for n in CONFIG["thresholds"]["frames"]:
                name = f"A_R_{n}" if value == 1.0 else f"T_{n}_{value}"
                add(("threshold", value), *mean_of(by[name]), h + 1)
        self.hold = []
        for _, frame, entry in study.exit_entries():
            s = ExitStudy(o, study.line, study.pool, entry.t, entry.i, frame)
            for k in FALLS:
                hold = s.hold[f"fall_{k}"]
                months, series = stats.month_means(s.at(hold)[1], f.month[s.t])
                add(("fall", k), months, series, 253)
                months, series = stats.month_means(hold.astype(float), f.month[s.t])
                add(("hold", k), months, series, 253)
        self.table = np.column_stack(columns)
        self.wait = np.array(self.wait)
        e = durations.episode_days(study)
        self.episodes = np.zeros((len(self.months), 253 * 2 + 1))   # D in half sessions
        np.add.at(self.episodes, (e["month"] - first, np.round(e["d"] * 2).astype(int)), 1.0)
        # the last session of each month, as a row
        rows = np.arange(len(f.month))
        self.last_row = np.array([rows[f.month == m].max() if (f.month == m).any() else -1
                                  for m in self.months])

    def known(self, cutoff_month: int, wait: int, first_month: int) -> np.ndarray:
        """Months whose last signal has its whole window behind it at the cutoff."""
        at = np.flatnonzero(self.months == cutoff_month)[0]
        return ((self.last_row >= 0) & (self.last_row + wait <= self.last_row[at])
                & (self.months >= first_month))

    def values(self, w: np.ndarray, cutoff_month: int, first_month: int) -> dict:
        """draws x choices per setting, for month weights ``w`` (draws x months)."""
        filled = np.where(np.isfinite(self.table), self.table, 0.0)
        there = np.isfinite(self.table).astype(float)
        mean = np.empty((len(w), self.table.shape[1]))
        for wait in np.unique(self.wait):
            own = self.wait == wait
            use = self.known(cutoff_month, int(wait), first_month)
            part = w[:, use].astype(float)
            with np.errstate(invalid="ignore", divide="ignore"):
                mean[:, own] = (part @ filled[use][:, own]) / (part @ there[use][:, own])
        out = {}
        keys = {name: [j for j, k in enumerate(self.names) if k[0] == name]
                for name in ("window", "frame", "threshold", "fall", "hold")}
        for name, options in CHOICES.items():
            cols = []
            for value in options:
                at = [j for j in keys[name] if self.names[j][1] == value]
                if name == "fall":
                    held = [j for j in keys["hold"] if self.names[j][1] == value]
                    cols.append((mean[:, at] / mean[:, held] * 21).mean(axis=1))
                else:
                    cols.append(mean[:, at].mean(axis=1))
            out[name] = np.column_stack(cols)
        use = self.known(cutoff_month, 253, first_month)
        count = np.cumsum(w[:, use].astype(float) @ self.episodes[use], axis=1)
        with np.errstate(invalid="ignore"):
            half = count >= count[:, -1:] / 2
        out["duration"] = np.where(count[:, -1:] > 0, half.argmax(axis=1)[:, None] / 2, np.nan)
        return out


def cutoffs(series: MonthlySeries, every: int) -> list[int]:
    first = pd.Timestamp(SPEC["first"])
    start = first.year * 12 + first.month
    stop = CONFIG["last_year"] * 12 + 12
    return [m for m in range(start, stop + 1, every) if m <= series.months[-1]]


def reading(study, draws: int = SPEC["draws"]) -> tuple[pd.DataFrame, pd.DataFrame]:
    """(estimate and best value per cutoff, the movement figures per frequency)."""
    s = MonthlySeries(study)
    paths, moves = [], []
    n = len(s.months)
    w = stats.weights(n, stats.block_length(252), draws)
    one = np.ones((1, n))
    for window in ("all", "five_years"):
        monthly = cutoffs(s, 1)
        first = {m: (m - 12 * SPEC["years"] + 1 if window == "five_years" else 0) for m in monthly}
        point = {m: s.values(one, m, first[m]) for m in monthly}
        boot = {m: s.values(w, m, first[m]) for m in monthly}
        for name in (*CHOICES, "duration"):
            options = CHOICES.get(name, ["median"])
            for m in monthly:
                values = point[m][name][0]
                sd = np.nanstd(boot[m][name], axis=0)
                best = options[int(np.nanargmax(values))] if np.isfinite(values).any() else None
                for value, x, e in zip(options, values, sd, strict=True):
                    paths.append({"data": window, "cutoff": m, "setting": name, "value": value,
                                  "estimate": x, "error": e, "best": best})
            for label, every in (("yearly", 12), ("quarterly", 3), ("monthly", 1)):
                at = cutoffs(s, every)
                if len(at) < 2:
                    continue
                values = np.array([point[m][name][0] for m in at])
                errors = np.array([np.nanstd(boot[m][name], axis=0) for m in at])
                change = np.array([np.nanstd(boot[b][name] - boot[a][name], axis=0)
                                   for a, b in zip(at[:-1], at[1:], strict=True)])
                step = np.abs(np.diff(values, axis=0))
                row = {"data": window, "setting": name, "frequency": label, "dates": len(at)}
                with np.errstate(invalid="ignore", divide="ignore"):
                    row["movement_ratio"] = _mean(step / errors[:-1])
                    row["ratio_to_error_of_change"] = _mean(step / np.where(change > 0, change,
                                                                            np.nan))
                    row["first_to_last"] = _mean(np.abs(values[-1] - values[0]) / errors[0])
                if name in CHOICES and np.isfinite(values).all():
                    best = values.argmax(axis=1)
                    moved = best[1:] != best[:-1]
                    back = moved[1:] & moved[:-1] & (best[2:] == best[:-2])
                    row |= {"best_changes": int(moved.sum()), "changes_back": int(back.sum()),
                            "best_first": options[best[0]], "best_last": options[best[-1]]}
                moves.append(row)
    return pd.DataFrame(paths), pd.DataFrame(moves)


def _mean(a: np.ndarray) -> float:
    a = a[np.isfinite(a)]
    return float(a.mean()) if len(a) else float("nan")


def tables(study) -> dict:
    paths, moves = reading(study)
    return {"frequency_paths": paths, "frequency": moves}
