"""The confirmatory part: five tests, their placebo runs and verdicts (plan, sections 4 and 5)."""

from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
from tests_x_rs_filter_map import evaluate
from tests_x_rs_filter_map.panel import tails
from tests_x_rs_onset_map import build, core
from tests_x_rs_onset_map import stats as first

from . import measures
from .data import Panel
from .outcomes import Outcomes
from .settings import CONFIG

SPEC = CONFIG["confirm"]
TESTS = SPEC["tests"]
H = SPEC["horizon"]
MATCHED = {"e1": "e_vol", "e2": "e2_vol"}


class Answers(evaluate.Base):
    """The second map's exchange of answers between the stocks of a base (its ``shuffled``), fed
    with this map's events."""

    def __init__(self, f: core.Features, cell: core.Cell, given: dict):
        self.name, self.t, self.i, self.answer = cell.name, cell.t, cell.i, given
        self.year = f.year[cell.t]
        self.codes = np.array(f.codes)
        self.sector = f.data.sector[cell.t, cell.i]


class Confirm:
    """Events, answers and values of the five tests on one panel."""

    def __init__(self, panel: Panel, pay: str | None = None, horizon: int = H, f=None,
                 cells=None, outcomes=None):
        self.f = f = f or measures.features(panel)
        self.cells = {c.name: c for c in (cells or measures.base_cells(f))}
        kind = pay or CONFIG["delisting"]["headline"]
        self.h = horizon
        self.o = outcomes or Outcomes(f, panel.pay[kind], [horizon])
        self.ok = np.arange(len(f.year)) + 1 + horizon <= len(f.year) - 1
        self.answers = {}
        for spec in TESTS.values():
            if spec.get("answer"):
                cell = self.cells[spec["cell"]]
                self.answers[spec["answer"]] = Answers(f, cell, {spec["answer"]: measures.answer(
                    spec["answer"], panel, f, cell.t, cell.i)})
        self.slim = SimpleNamespace(f=f, cells=[self.cells[k] for k in sorted(
            {s["cell"] for s in TESTS.values() if not s.get("answer")})])

    # ------------------------------------------------------------------------------ one test
    def series(self, name: str, table: np.ndarray, flag=None, cell=None, keep=None):
        """(months, monthly values): mean of the events, or mean of "yes" minus mean of "no"."""
        spec = TESTS[name]
        cell = cell or self.cells[spec["cell"]]
        value = table[cell.t, cell.i].astype(float)
        use = self.ok[cell.t] & np.isfinite(value)
        if keep is not None:
            use &= keep
        month = self.f.month[cell.t]
        if not spec.get("answer"):
            return first.month_means(value[use], month[use])
        if flag is None:
            flag = self.answers[spec["answer"]].answer[spec["answer"]]
        use &= np.isfinite(flag)
        a, yes = first.month_means(value[use & (flag > 0.5)], month[use & (flag > 0.5)])
        b, no = first.month_means(value[use & (flag < 0.5)], month[use & (flag < 0.5)])
        both, ia, ib = np.intersect1d(a, b, return_indices=True)
        return both, yes[ia] - no[ib]

    def mean(self, name: str, table: np.ndarray, **more) -> float:
        _, x = self.series(name, table, **more)
        return float(x.mean()) if len(x) >= first.LEAST else np.nan

    def placebo(self, k: int) -> dict[str, float]:
        """One run: the contrasts keep their events and take other stocks' answers; the other
        tests give each stock's events to a random stock of its sector and year."""
        rng = np.random.default_rng([CONFIG["seed"], 1, k])
        given = {a: x.shuffled(rng)[a] for a, x in self.answers.items()}
        moved = {c.name: c for c in build.placebo_events(self.slim, rng)}
        out = {}
        for name, spec in TESTS.items():
            table = self.o.table(spec["reading"], self.h)
            a = spec.get("answer")
            out[name] = self.mean(name, table, flag=given[a]) if a else self.mean(
                name, table, cell=moved[spec["cell"]])
        return out


# ------------------------------------------------------------------------------------ verdicts
def one_sided(real: float, runs: np.ndarray) -> float:
    """p in the direction of the plan (above zero): the second map's one-sided p, 1 if the
    estimate is not above zero."""
    return evaluate.placebo_p(real, runs)[1] if real > 0 else 1.0


def table_of(c: Confirm, runs: pd.DataFrame) -> pd.DataFrame:
    """One row per test: estimate, both intervals, p, what decides and what is shown beside. p is
    the larger of the placebo p and the p of the month blocks: on made-up panels whose recent
    winners move strongly together the placebo p alone was too small (plan, section 5)."""
    rows = []
    for name, spec in TESTS.items():
        table = c.o.table(spec["reading"], c.h)
        months, x = c.series(name, table)
        got = first.estimate(x, first.block_length(c.h))
        drawn = runs[name].to_numpy(dtype=float)
        drawn = drawn[np.isfinite(drawn)]
        spread = float(drawn.std()) if len(drawn) else np.nan
        boot = (got["high"] - got["low"]) / 3.92
        wide = 1.96 * np.nanmax([spread, boot]) if len(x) >= first.LEAST else np.nan
        placebo = one_sided(got["mean"], drawn)
        p = max(placebo, got["p_one"] if got["mean"] > 0 else 1.0)
        year = (months - 1) // 12
        by_year = {int(y): float(x[year == y].mean()) for y in np.unique(year)}
        rest = [float(x[year != y].mean()) for y in by_year if (year != y).any()]
        same = c.mean(name, c.o.table(MATCHED[spec["reading"]], c.h))
        below = max(one_sided(-got["mean"], -drawn), got["p_one"] if got["mean"] < 0 else 1.0)
        rows.append({
            "test": name, "cell": spec["cell"], "reading": spec["reading"],
            "answer": spec.get("answer", ""), "horizon": c.h, "mean": got["mean"],
            "low": got["low"], "high": got["high"], "wide_low": got["mean"] - wide,
            "wide_high": got["mean"] + wide, "p": p, "p_placebo": placebo,
            "p_bootstrap": got["p_one"] if got["mean"] > 0 else 1.0,
            "p_two_sided": evaluate.placebo_p(got["mean"], drawn)[0], "p_below": below,
            "placebo_mean": float(drawn.mean()) if len(drawn) else np.nan, "placebo_sd": spread,
            "months": len(x), "events": counted(c, name)[0], "events_yes": counted(c, name)[1],
            "without_best_year": min(rest) if rest else np.nan, "same_volatility": same,
            **{f"year_{y}": v for y, v in by_year.items()}})
    return judge(pd.DataFrame(rows))


def counted(c: Confirm, name: str) -> tuple[int, int | None]:
    """(events with a complete window and an answer, those with "yes"): counts only."""
    spec = TESTS[name]
    cell = c.cells[spec["cell"]]
    use = c.ok[cell.t] & c.o.pool[cell.t, cell.i]
    if not spec.get("answer"):
        return int(use.sum()), None
    flag = c.answers[spec["answer"]].answer[spec["answer"]]
    return int((use & np.isfinite(flag)).sum()), int((use & (flag > 0.5)).sum())


def judge(t: pd.DataFrame) -> pd.DataFrame:
    """confirmed: passes Benjamini-Hochberg over the family, at least the threshold, above zero
    without its best year and against stocks of the same volatility; refuted: the wide interval
    ends below the threshold; contradicted: below zero with p of at most 0.05; open: the rest."""
    limit = SPEC["threshold"]
    good = first.benjamini_hochberg(t["p"].to_numpy(), SPEC["false_discovery"])
    solid = good & (t["mean"] >= limit) & (t["without_best_year"] > 0) & (t["same_volatility"] > 0)
    against = (t["mean"] < 0) & (t["p_below"] <= SPEC["contradicted_p"])
    word = np.select([solid, against, t["wide_high"] < limit],
                     ["confirmed", "contradicted", "refuted"], "open")
    return t.assign(passes=good, verdict=word)


# ------------------------------------------------------------------------ beside the five tests
def by_volatility(c: Confirm) -> pd.DataFrame:
    """Every test inside each fifth of own volatility (0 calmest)."""
    rows = []
    for name, spec in TESTS.items():
        cell = c.cells[spec["cell"]]
        group = c.f.vol_fifth[cell.t, cell.i]
        for q in range(CONFIG["volatility"]["groups"]):
            for reading in (spec["reading"], MATCHED[spec["reading"]]):
                _, x = c.series(name, c.o.table(reading, c.h), keep=group == q)
                got = first.estimate(x, first.block_length(c.h))
                rows.append({"test": name, "volatility_fifth": q, "reading": reading,
                             **{k: got[k] for k in ("mean", "low", "high", "months")},
                             "events": int((c.ok[cell.t] & (group == q)).sum())})
    return pd.DataFrame(rows)


def both_ends(c: Confirm) -> pd.DataFrame:
    """Share of the events that end among the best and among the worst 5% of the day's stocks."""
    known, best, worst = tails(c.o, c.h)
    rows = []
    for name, spec in TESTS.items():
        cell = c.cells[spec["cell"]]
        use = c.ok[cell.t] & known[cell.t, cell.i]
        sides = {"all": use}
        if spec.get("answer"):
            flag = c.answers[spec["answer"]].answer[spec["answer"]]
            sides = {"yes": use & (flag > 0.5), "no": use & (flag < 0.5)}
        for side, own in sides.items():
            if own.any():
                rows.append({"test": name, "side": side, "horizon": c.h, "events": int(own.sum()),
                             "best_5": float(best[cell.t, cell.i][own].mean()),
                             "worst_5": float(worst[cell.t, cell.i][own].mean())})
    return pd.DataFrame(rows)


def beside(panel: Panel, variants: dict[str, Panel], mid: np.ndarray | None = None) -> pd.DataFrame:
    """The five estimates under other assumptions, with intervals and without a p-value."""
    rows = []

    def add(label: str, c: Confirm, keep=None):
        for name, spec in TESTS.items():
            cell = c.cells[spec["cell"]]
            own = None if keep is None else keep[cell.t, cell.i]
            _, x = c.series(name, c.o.table(spec["reading"], c.h), keep=own)
            got = first.estimate(x, first.block_length(c.h))
            rows.append({"variant": label, "test": name, "horizon": c.h,
                         **{k: got[k] for k in ("mean", "low", "high", "months")}})

    f = measures.features(panel)
    cells = measures.base_cells(f)
    f.max_cache.clear()
    for kind in CONFIG["delisting"]["beside"]:
        add(f"delisting {kind}", Confirm(panel, kind, f=f, cells=cells))
    for h in (63, 252):
        add(f"{h} sessions", Confirm(panel, horizon=h, f=f, cells=cells))
    if mid is not None:
        c = Confirm(panel, f=f, cells=cells)
        add("events in the S&P 400", c, mid)
        add("events in the S&P 600", c, ~mid)
    for label, other in variants.items():
        add(label, Confirm(other))
    return pd.DataFrame(rows)


def power(c: Confirm, runs: pd.DataFrame, effects) -> pd.DataFrame:
    """Would a true effect of a given size have been confirmed on this made-up panel? The effect
    is added to every monthly value of one test; the other four stay noise."""
    plain, rows = table_of(c, runs), []
    for name, spec in TESTS.items():
        _, x = c.series(name, c.o.table(spec["reading"], c.h))
        at = plain.index[plain["test"] == name][0]
        for size in effects:
            t = plain.copy()
            got = first.estimate(x + size, first.block_length(c.h))
            up = got["mean"] > 0
            t.loc[at, ["mean", "without_best_year", "same_volatility"]] += size
            t.loc[at, "p"] = max(one_sided(got["mean"], runs[name].to_numpy(dtype=float)),
                                 got["p_one"] if up else 1.0)
            t.loc[at, "p_below"] = 1.0 if up else t.loc[at, "p_below"]
            t.loc[at, "wide_high"] += size
            word = judge(t.drop(columns=["passes", "verdict"])).loc[at, "verdict"]
            rows.append({"test": name, "effect": size, "verdict": word})
    return pd.DataFrame(rows)


__all__ = ["Confirm", "beside", "both_ends", "by_volatility", "counted", "judge", "one_sided",
           "power", "table_of"]
