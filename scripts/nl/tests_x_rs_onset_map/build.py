"""``build_map(data, cutoff)``: the whole map from data up to the cutoff only (plan, section 9).

``evaluate`` turns events into the tests of families 1 to 4; the placebo runs call it again with the
events given to other stocks (``placebo_events``).
"""

from __future__ import annotations

from dataclasses import replace

import numpy as np
import pandas as pd

from . import stats
from .core import CONFIG, Cell, Data, Features, cells, lag, rolling_sum, shown
from .outcomes import EXITS, ExitStudy, Line, Outcomes, valued

SAMPLES = ("search", "held", "all", "late")
TESTED = CONFIG["tested_horizons"]
CONTRAST = CONFIG["contrast_horizon"]


class Periods:
    """Which signal days count in which sample at which horizon."""

    def __init__(self, days: pd.DatetimeIndex):
        year = np.asarray(days.year)
        self.n = len(days)
        self.stop = {}
        for half in ("search", "held"):
            stop = np.full(self.n, -1)
            for a, b in CONFIG["halves"][half]:
                inside = (year >= a) & (year <= b)
                if inside.any():
                    stop[inside] = np.flatnonzero(inside).max()
            self.stop[half] = stop
        for name, first in (("all", CONFIG["first_year"]), ("late", 2011)):
            self.stop[name] = np.where(year >= first, self.n - 1, -1)

    def ok(self, sample: str, horizon: int) -> np.ndarray:
        at = np.arange(self.n)
        return at + 1 + horizon <= self.stop[sample]


class Study:
    """Features, outcomes and events of one panel."""

    def __init__(self, data: Data, horizons=None, beside: bool = True):
        self.f = Features(data)
        self.cells = cells(self.f)
        self.shown = shown(self.f)
        self.f.max_cache.clear()
        self.o = Outcomes(self.f, horizons, beside)
        self.periods = Periods(data.days)
        self.line = Line(self.f.x["Z"], self.f.s["Z"], self.f.last)
        self.pool = self.o.pool_path()
        start = self.f.year >= CONFIG["first_year"]
        self.month_rows = np.flatnonzero(self.f.month_end & start)
        self._winners()

    def _winners(self) -> None:
        """Forward winners at month ends: best 5% of the day's stocks by f^M over 252 sessions."""
        rows, w = self.month_rows, CONFIG["winners"]
        fm = np.where(self.o.pool, self.o.fm[w["horizon"]], np.nan)[rows]
        n = np.isfinite(fm).sum(axis=1)
        k = np.ceil(w["share"] * n - 1e-9).astype(int)
        order = np.argsort(np.where(np.isfinite(fm), -fm, np.inf), axis=1, kind="stable")
        rank = np.empty_like(order)
        np.put_along_axis(rank, order, np.arange(fm.shape[1])[None, :], axis=1)
        self.win_known = np.isfinite(fm)
        self.win = self.win_known & (rank < k[:, None])
        with np.errstate(invalid="ignore", divide="ignore"):
            self.win_share = k / n

    # ------------------------------------------------------------------------------ events
    def recent_flag(self, cell: Cell) -> np.ndarray:
        """month end x stock: an event in the 21 sessions to the month end (monthly: on it)."""
        mask = np.zeros(self.f.eligible.shape, dtype=np.float32)
        mask[cell.t, cell.i] = 1.0
        if cell.block not in "EFGH":
            mask = np.cumsum(mask, axis=0)
            mask = mask - lag(mask, CONFIG["winners"]["recent"], 0.0)
        return (mask[self.month_rows] > 0.5) & self.win_known

    def precision(self, cell: Cell) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """(rows, precision minus the unconditional share, flag) at the month ends with a flag."""
        flag = self.recent_flag(cell)
        n = flag.sum(axis=1)
        at = np.flatnonzero(n)
        hit = (flag & self.win).sum(axis=1)
        return self.month_rows[at], hit[at] / n[at] - self.win_share[at], flag

    def exit_entries(self) -> list[tuple[str, int, Cell]]:
        by = {c.name: c for c in self.cells}
        return [(k, n, by[f"A_{k}_{n}"]) for k, n in CONFIG["exits"]["entries"]]


def placebo_events(study: Study, rng: np.random.Generator) -> list[Cell]:
    """Every calendar year the events of a stock go to a random stock of its sector that was
    eligible in that year; dates stay; an event on a day the new stock is not eligible is lost."""
    f = study.f
    n = f.eligible.shape[1]
    to = np.tile(np.arange(n), (int(f.year.max()) + 1, 1))
    for y in np.unique(f.year[f.year >= CONFIG["first_year"]]):
        rows = np.flatnonzero(f.year == y)
        own = f.eligible[rows]
        cols = np.flatnonzero(own.any(axis=0))
        sector = f.data.sector[rows[own[:, cols].argmax(axis=0)], cols]
        for g in np.unique(sector):
            group = cols[sector == g]
            to[y, group] = rng.permutation(group)
    out = []
    for cell in study.cells:
        i = to[f.year[cell.t], cell.i]
        ok = f.eligible[cell.t, i]
        out.append(replace(cell, t=cell.t[ok], i=i[ok]))
    return out


def _monthly(study: Study, values: np.ndarray, t: np.ndarray, ok: np.ndarray):
    use = ok[t]
    return stats.month_means(values[use], study.f.month[t[use]])


def contrast_series(study: Study, cell: Cell, base: Cell, table: np.ndarray, ok: np.ndarray):
    """(months, mean of the flagged minus mean of the other base events)."""
    n = table.shape[1]
    keys = base.t.astype(np.int64) * n + base.i
    flagged = np.isin(keys, cell.t.astype(np.int64) * n + cell.i)
    value = table[base.t, base.i]
    ma, a = _monthly(study, value[flagged], base.t[flagged], ok)
    mb, b = _monthly(study, value[~flagged], base.t[~flagged], ok)
    both, ia, ib = np.intersect1d(ma, mb, return_indices=True)
    return both, a[ia] - b[ib]


def evaluate(study: Study, events: list[Cell], samples=SAMPLES) -> pd.DataFrame:
    """One row per test of families 1 to 4 and sample."""
    o, periods = study.o, study.periods
    by = {c.name: c for c in events}
    rows = []

    def add(family, name, reading, horizon, sample, series, count):
        got = stats.estimate(series, stats.block_length(horizon))
        rows.append({"family": family, "cell": name, "reading": reading, "horizon": horizon,
                     "sample": sample, **got, "events": count})

    for cell in events:
        for h in TESTED:
            for reading, table in (("e1", o.e1[h]), ("e2", o.e2[h])):
                value = table[cell.t, cell.i]
                for sample in samples:
                    ok = periods.ok(sample, h)
                    _, series = _monthly(study, value, cell.t, ok)
                    add(1, cell.name, reading, h, sample, series,
                        int((ok[cell.t] & np.isfinite(value)).sum()))
        if cell.base:
            for sample in samples:
                ok = periods.ok(sample, CONTRAST)
                _, series = contrast_series(study, cell, by[cell.base], o.e2[CONTRAST], ok)
                add(2, cell.name, "contrast e2", CONTRAST, sample, series, int(ok[cell.t].sum()))
        at, lift, flag = study.precision(cell)
        w = CONFIG["winners"]["horizon"]
        for sample in samples:
            ok = periods.ok(sample, w)[at]
            add(3, cell.name, "precision", w, sample, lift[ok], int(flag[np.isin(
                study.month_rows, at[ok])].sum()))
    cap = CONFIG["exits"]["cap"]
    for kind, frame in CONFIG["exits"]["entries"]:
        entry = by[f"A_{kind}_{frame}"]
        s = ExitStudy(o, study.line, study.pool, entry.t, entry.i, frame)
        for name in EXITS:
            _, e1 = s.at(s.hold[name])
            for sample in samples:
                ok = periods.ok(sample, cap)
                _, series = _monthly(study, e1, s.t, ok)
                add(4, f"X_{kind}_{frame}_{name}", "e1", cap, sample, series, int(ok[s.t].sum()))
    return pd.DataFrame(rows)


def judged(table: pd.DataFrame) -> pd.DataFrame:
    """One row per test with the figures of the samples side by side and the verdict."""
    keys = ["family", "cell", "reading", "horizon"]
    wide = table.set_index([*keys, "sample"])[["mean", "low", "high", "p", "p_one", "months",
                                               "events"]].unstack("sample")
    wide.columns = [f"{a}_{b}" for a, b in wide.columns]
    wide = wide.reset_index()
    one = stats.verdicts(wide["p_search"], np.sign(wide["mean_search"]), wide["p_one_held"],
                         np.sign(wide["mean_held"]), wide["family"])
    wide["verdict"], wide["passes_search"] = one
    wide["passes_as_one_family"] = stats.benjamini_hochberg(wide["p_search"].to_numpy(),
                                                            CONFIG["false_discovery"])
    return wide


# --------------------------------------------------------------------------- shown, no test
def curves(study: Study) -> pd.DataFrame:
    """Every cell and momentum row at the six horizons: f^M, f^S, f^b, the random member, e1, e2,
    months and pooled events, and e1, e2 with -30% on the last close of a series that ended."""
    o, periods, rows = study.o, study.periods, []
    harsh = valued(study.f, CONFIG["delisting_beside"])
    for h in o.horizons:
        _, _, h1, h2 = o.excess(harsh, h)
        for cell in [*study.cells, *study.shown]:
            t, i = cell.t, cell.i
            for sample in SAMPLES:
                ok = periods.ok(sample, h)
                row = {"cell": cell.name, "horizon": h, "sample": sample}
                for name, table in (("e1", o.e1[h]), ("e2", o.e2[h]), ("fM", o.fm[h])):
                    value = table[t, i]
                    _, series = _monthly(study, value, t, ok)
                    got = stats.estimate(series, stats.block_length(h))
                    row |= {name: got["mean"], f"{name}_low": got["low"],
                            f"{name}_high": got["high"]}
                    use = ok[t] & np.isfinite(value)
                    row[f"{name}_pooled"] = float(value[use].mean()) if use.any() else np.nan
                    row["events"], row["months"] = int(use.sum()), got["months"]
                for name, table in (("fS", o.fs[h]), ("fb", o.fb[h]), ("e1_harsh", h1),
                                    ("e2_harsh", h2)):
                    _, series = _monthly(study, table[t, i], t, ok)
                    row[name] = float(series.mean()) if len(series) else np.nan
                filled = np.where(np.isfinite(o.fm[h][t, i]), o.base[h][t], np.nan)
                _, series = _monthly(study, filled, t, ok)
                row["random_member"] = float(series.mean()) if len(series) else np.nan
                rows.append(row)
    return pd.DataFrame(rows)


def _random_payoff(study: Study, t: np.ndarray, h: int) -> dict:
    """The payoff figures of all eligible stocks on the event days, each day weighted by its
    events (no interval)."""
    days, n = np.unique(t, return_counts=True)
    pool = np.where(study.o.pool, study.o.fm[h], np.nan)[days]
    good = np.isfinite(pool)
    size = good.sum(axis=1)
    keep = size > 0
    group = np.repeat(np.arange(len(days)), pool.shape[1]).reshape(pool.shape)
    share = np.where(keep, n / np.maximum(size, 1), 0.0)
    got = stats.payoff_draws(pool[good], group[good], share[None, :])[0]
    return {f"random_{k}": float(x) for k, x in zip(stats.PAYOFF, got, strict=True)}


def payoffs(study: Study, draws: int = stats.DRAWS) -> pd.DataFrame:
    """Payoff shape of the entry cells at 126 and 252 sessions and of the exits, 2005 to 2018."""
    o, f, rows = study.o, study.f, []
    for h in (126, 252):
        ok = study.periods.ok("all", h)
        for cell in study.cells:
            use = ok[cell.t] & np.isfinite(o.fm[h][cell.t, cell.i])
            t, i = cell.t[use], cell.i[use]
            beside = _random_payoff(study, t, h) if len(t) else {}
            for name, table in (("fM", o.fm[h]), ("e1", o.e1[h])):
                rows.append({"cell": cell.name, "horizon": h, "value": name,
                             **stats.payoff(table[t, i], f.month[t], stats.block_length(h), draws),
                             **(beside if name == "fM" else {})})
    for kind, frame, entry in study.exit_entries():
        s = ExitStudy(o, study.line, study.pool, entry.t, entry.i, frame)
        for name in EXITS:
            for label, value in zip(("fM", "e1"), s.at(s.hold[name]), strict=True):
                rows.append({"cell": f"X_{kind}_{frame}_{name}", "horizon": 252, "value": label,
                             **stats.payoff(value, f.month[s.t], stats.block_length(252), draws)})
    return pd.DataFrame(rows)


def exit_table(study: Study) -> pd.DataFrame:
    """The readings of section 6 per exit cell and sample."""
    rows, f = [], study.f
    block = stats.block_length(CONFIG["exits"]["cap"])
    for kind, frame, entry in study.exit_entries():
        s = ExitStudy(study.o, study.line, study.pool, entry.t, entry.i, frame)
        for name in EXITS:
            hold = s.hold[name]
            gain, e1 = s.at(hold)
            after = s.after(hold)
            for sample in SAMPLES:
                use = study.periods.ok(sample, CONFIG["exits"]["cap"])[s.t]
                if not use.any():
                    continue
                same = np.full(len(hold), int(round(hold[use].mean())))
                timed, _ = s.at(np.minimum(same, CONFIG["exits"]["cap"]))
                month = f.month[s.t]
                stop = study.periods.stop[sample]
                inside = use & (s.t + 1 + hold + CONFIG["exits"]["after"] <= stop[s.t])
                row = {"cell": f"X_{kind}_{frame}_{name}", "sample": sample,
                       "events": int(use.sum()), "hold_median": float(np.median(hold[use])),
                       "hold_mean": float(hold[use].mean()),
                       "exit_seen": float(s.seen[name][use].mean()),
                       "share_kept": float(gain[use].sum() / s.best[use].sum()),
                       "gain_per_21": float(gain[use].mean() / hold[use].mean() * 21),
                       "e1_per_21": float(e1[use].mean() / hold[use].mean() * 21),
                       "best_gain": float(s.best[use].mean())}
                for label, value, which in (("gain", gain, use), ("e1", e1, use),
                                            ("after_63", after, inside),
                                            ("minus_time_exit", gain - timed, use)):
                    _, series = stats.month_means(value[which], month[which])
                    got = stats.estimate(series, block)
                    row |= {label: got["mean"], f"{label}_low": got["low"],
                            f"{label}_high": got["high"]}
                rows.append(row)
    return pd.DataFrame(rows)


def winner_table(study: Study) -> pd.DataFrame:
    """Precision, recall and lift per cell and sample (section 8, forward view)."""
    rows = []
    fifth = study.f.fifth[study.month_rows]
    for cell in study.cells:
        flag = study.recent_flag(cell)
        for sample in SAMPLES:
            ok = study.periods.ok(sample, CONFIG["winners"]["horizon"])[study.month_rows]
            use, win = flag[ok], study.win[ok]
            known, group = study.win_known[ok], fifth[ok]
            if not use.any():
                continue
            base = win.sum() / known.sum()
            expected = 0.0
            for g in range(CONFIG["momentum"]["groups"]):
                own = known & (group == g)
                n = own.sum(axis=1)
                rate = np.where(n > 0, (win & own).sum(axis=1) / np.maximum(n, 1), 0.0)
                expected += ((use & own).sum(axis=1) * rate).sum()
            rows.append({"cell": cell.name, "sample": sample, "flagged": int(use.sum()),
                         "precision": float((use & win).sum() / use.sum()),
                         "recall": float((use & win).sum() / win.sum()),
                         "unconditional": float(base),
                         "lift": float((use & win).sum() / use.sum() / base),
                         "same_momentum_fifth": float(expected / use.sum())})
    return pd.DataFrame(rows)


def carry_over(study: Study, events: list[Cell]) -> float:
    """Test 3 of section 7: mean over 2009 to 2017 of the rank correlation across the cells between
    e2 known by the end of the year before and e2 of the year's signals."""
    from scipy.stats import spearmanr

    h, f = CONTRAST, study.f
    table = study.o.e2[h]
    known_by = f.year[np.minimum(np.arange(len(f.year)) + 1 + h, len(f.year) - 1)]
    complete = study.periods.ok("all", h)
    got = []
    for year in range(2009, CONFIG["last_year"]):
        before, inside = complete & (known_by < year), complete & (f.year == year)
        a, b = [], []
        for cell in events:
            value = table[cell.t, cell.i]
            for ok, out in ((before, a), (inside, b)):
                _, series = _monthly(study, value, cell.t, ok)
                out.append(series.mean() if len(series) else np.nan)
        a, b = np.array(a), np.array(b)
        good = np.isfinite(a) & np.isfinite(b)
        if good.sum() > 5:
            got.append(float(spearmanr(a[good], b[good]).statistic))
    return float(np.mean(got)) if got else float("nan")


def build_map(data: Data, cutoff=None, *, draws: int = stats.DRAWS, full: bool = True) -> dict:
    """Every table of the map from the rows up to ``cutoff``. ``full=False``: the tests only."""
    from . import anatomy, durations, frequency

    data = data.cut(cutoff if cutoff is not None else data.days[-1])
    study = Study(data)
    out = {"tests": judged(evaluate(study, study.cells)),
           "carry_over": carry_over(study, study.cells)}
    if not full:
        return out
    out |= {"curves": curves(study), "payoff": payoffs(study, draws),
            "exits": exit_table(study), "winners": winner_table(study),
            **durations.tables(study, draws), **anatomy.tables(study), **frequency.tables(study)}
    return out


__all__ = ["Study", "build_map", "carry_over", "evaluate", "judged", "placebo_events",
           "rolling_sum"]
