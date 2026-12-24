"""The descriptive part (plan, section 6): the first map's cells, exits, durations, winners and the
question how often to re-estimate, on the new panel. Nothing here has a verdict. An estimate is
marked ``beyond_noise`` if it lies further from zero than 1.96 times the larger of two error
measures (placebo runs, month blocks); how often that happens without any effect is measured on
made-up panels and printed beside the count.
"""

from __future__ import annotations

import copy

import numpy as np
import pandas as pd
from tests_x_rs_filter_map.panel import tails
from tests_x_rs_onset_map import anatomy, build, core, durations, frequency
from tests_x_rs_onset_map import stats as first
from tests_x_rs_onset_map.outcomes import ExitStudy, Line

from . import measures
from .data import Panel
from .outcomes import Outcomes
from .settings import CONFIG
from .stats import Answers

SPEC = CONFIG["describe"]
READINGS = ("e1", "e2", "e_vol", "e2_vol", "fM")


class Study(build.Study):
    """The first map's study with the outcomes of this map. In exit studies a series that ends is
    sold on the day after its last close, so that the delisting return is in the result."""

    def __init__(self, panel: Panel):
        self.panel = panel
        self.f = f = measures.features(panel)
        self.cells = measures.all_cells(f)
        self.shown = core.shown(f)
        f.max_cache.clear()
        self.o = Outcomes(f, panel.pay[CONFIG["delisting"]["headline"]], SPEC["horizons"], True)
        self.periods = build.Periods(panel.data.days)
        gone = (f.last >= 0) & (f.last < len(f.year) - 1)
        self.line = Line(f.x["Z"], f.s["Z"], f.last + gone)
        self.pool = self.o.pool_path()
        self.month_rows = np.flatnonzero(f.month_end & (f.year >= core.CONFIG["first_year"]))
        self._winners()
        _, _, worst = tails(self.o, core.CONFIG["winners"]["horizon"])
        self.lose = worst[self.month_rows]


# --------------------------------------------------------------------------------------- cells
def _mean(study, table, t, i, ok) -> float:
    _, x = build._monthly(study, table[t, i], t, ok)
    return float(x.mean()) if len(x) >= first.LEAST else np.nan


def _lift(study, cell, side: np.ndarray, ok: np.ndarray) -> np.ndarray:
    """Monthly share of the flagged stocks in ``side`` minus the share of all stocks."""
    flag = study.recent_flag(cell)
    use = ok & flag.any(axis=1)
    share = (flag & side).sum(axis=1)[use] / flag.sum(axis=1)[use]
    return share - side.sum(axis=1)[use] / study.win_known.sum(axis=1)[use]


def noise(study: Study, runs: int) -> pd.DataFrame:
    """Placebo runs over all cells: e1 and e2 at the two horizons and the winner lift; the
    contrasts with exchanged answers."""
    by = {c.name: c for c in study.cells}
    rising = [c for c in study.cells if c.base]
    given = {}
    n = study.f.eligible.shape[1]
    for base in sorted({c.base for c in rising}):
        b = by[base]
        keys = b.t.astype(np.int64) * n + b.i
        given[base] = Answers(study.f, b, {
            c.name: np.isin(keys, c.t.astype(np.int64) * n + c.i).astype(float)
            for c in rising if c.base == base})
    ok = {h: study.periods.ok("all", h) for h in (*SPEC["tested"], 252)}
    rows = []
    for k in range(runs):
        rng = np.random.default_rng([CONFIG["seed"], 2, k])
        out = {}
        for c in build.placebo_events(study, rng):
            for h in SPEC["tested"]:
                for r in ("e1", "e2"):
                    out[c.name, r, h] = _mean(study, study.o.table(r, h), c.t, c.i, ok[h])
            x = _lift(study, c, study.win, ok[252][study.month_rows])
            out[c.name, "lift", 252] = float(x.mean()) if len(x) >= first.LEAST else np.nan
        for base, a in given.items():
            moved = a.shuffled(rng)
            for name, flag in moved.items():
                x = contrast(study, by[base], flag, "e2", 126)
                out[name, "contrast", 126] = float(x.mean()) if len(x) >= first.LEAST else np.nan
        rows.append(out)
    table = pd.DataFrame(rows)
    table.columns = pd.MultiIndex.from_tuples(table.columns)
    return table


def contrast(study, base, flag, reading: str, h: int) -> np.ndarray:
    ok = study.periods.ok("all", h)
    value = study.o.table(reading, h)[base.t, base.i]
    yes, no = flag > 0.5, flag < 0.5
    a, x = build._monthly(study, value[yes], base.t[yes], ok)
    b, y = build._monthly(study, value[no], base.t[no], ok)
    _, ia, ib = np.intersect1d(a, b, return_indices=True)
    return x[ia] - y[ib]


def marked(row: dict, drawn) -> dict:
    """``noise_sd`` and ``beyond_noise`` for an estimate with its interval."""
    boot = (row["high"] - row["low"]) / 3.92
    sd = float(np.nanstd(drawn)) if drawn is not None and np.isfinite(drawn).any() else np.nan
    if not np.isfinite(boot):
        return row | {"noise_sd": np.nan, "beyond_noise": None}
    worst = np.nanmax([boot, sd])
    return row | {"noise_sd": worst, "beyond_noise": bool(abs(row["mean"]) > 1.96 * worst)}


def cell_table(study: Study, drawn: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for h in SPEC["horizons"]:
        ok = study.periods.ok("all", h)
        for cell in [*study.cells, *study.shown]:
            use = ok[cell.t]
            for r in READINGS:
                value = study.o.table(r, h)[cell.t, cell.i]
                _, x = build._monthly(study, value, cell.t, ok)
                got = first.estimate(x, first.block_length(h))
                row = {"cell": cell.name, "block": cell.block, "horizon": h, "reading": r,
                       **{k: got[k] for k in ("mean", "low", "high", "months")},
                       "events": int((use & np.isfinite(value)).sum())}
                key = (cell.name, r, h)
                rows.append(marked(row, drawn[key].to_numpy()) if key in drawn else row)
    return pd.DataFrame(rows)


def contrast_table(study: Study, drawn: pd.DataFrame) -> pd.DataFrame:
    by, rows, n = {c.name: c for c in study.cells}, [], study.f.eligible.shape[1]
    for cell in study.cells:
        if not cell.base:
            continue
        base = by[cell.base]
        flag = np.isin(base.t.astype(np.int64) * n + base.i,
                       cell.t.astype(np.int64) * n + cell.i).astype(float)
        for r in ("e2", "e2_vol"):
            got = first.estimate(contrast(study, base, flag, r, 126), first.block_length(126))
            row = {"cell": cell.name, "kind": cell.kind, "reading": r, "horizon": 126,
                   **{k: got[k] for k in ("mean", "low", "high", "months")}}
            rows.append(marked(row, drawn[cell.name, "contrast", 126].to_numpy()
                               if r == "e2" else None))
    return pd.DataFrame(rows)


def winner_table(study: Study, drawn: pd.DataFrame) -> pd.DataFrame:
    """Forward view: of the stocks with the pattern, the share among the later best 5% and worst
    5% (252 sessions), beside all stocks and stocks of the same volatility fifth."""
    ok = study.periods.ok("all", 252)[study.month_rows]
    known = study.win_known[ok]
    group = study.f.vol_fifth[study.month_rows][ok]
    rows = []
    first_view = build.winner_table(study)
    first_view = first_view[first_view["sample"] == "all"].set_index("cell")
    for cell in study.cells:
        if cell.name not in first_view.index:
            continue
        flag = study.recent_flag(cell)[ok]
        same = {}
        for side, label in ((study.win, "best"), (study.lose, "worst")):
            total = 0.0
            for q in range(CONFIG["volatility"]["groups"]):
                own = known & (group == q)
                rate = (side[ok] & own).sum(axis=1) / np.maximum(own.sum(axis=1), 1)
                total += ((flag & own).sum(axis=1) * rate).sum()
            same[label] = total / flag.sum()
        got = first.estimate(_lift(study, cell, study.win, ok), first.block_length(252))
        row = {"cell": cell.name, **{k: got[k] for k in ("mean", "low", "high", "months")}}
        row = marked(row, drawn[cell.name, "lift", 252].to_numpy())
        v = first_view.loc[cell.name]
        rows.append({**row, "stocks_flagged": int(flag.sum()), "best_5": v["precision"],
                     "worst_5": float((flag & study.lose[ok]).sum() / flag.sum()),
                     "recall": v["recall"], "all_stocks": v["unconditional"], "lift": v["lift"],
                     "best_same_volatility": same["best"], "worst_same_volatility": same["worst"],
                     "best_same_momentum": v["same_momentum_fifth"]})
    return pd.DataFrame(rows).rename(columns={"mean": "best_minus_all"})


# ------------------------------------------------------------------------------- exits, durations
def cost_of(study: Study, t, i) -> np.ndarray:
    """Round trip per event as a share, by the median dollar volume known at the signal."""
    c = CONFIG["costs"]
    return 2e-4 * np.where(study.panel.dv[t, i] < c["thin_below"], c["bps_thin"], c["bps"])


def exit_table(study: Study) -> pd.DataFrame:
    """The first map's readings per exit, with costs (nothing is charged to the random member)."""
    out = build.exit_table(study)
    out = out[out["sample"] == "all"].drop(columns="sample").reset_index(drop=True)
    cost = {}
    for kind, frame, entry in study.exit_entries():
        s = ExitStudy(study.o, study.line, study.pool, entry.t, entry.i, frame)
        cost[f"X_{kind}_{frame}_"] = float(cost_of(study, s.t, s.i).mean()) if len(s.t) else np.nan
    out["cost"] = [next(v for k, v in cost.items() if c.startswith(k)) for c in out["cell"]]
    out["e1_after_cost"] = out["e1"] - out["cost"]
    out["e1_after_double_cost"] = out["e1"] - 2 * out["cost"]
    return out


def duration_tables(study: Study, draws: int) -> dict:
    names = CONFIG["sectors"]
    got = durations.tables(study, draws)

    def named(t):
        return t.assign(sector=[s if isinstance(s, str) else names[int(s)] for s in t["sector"]])

    e = durations.episode_days(study)
    by_year = pd.DataFrame([{"year": int(y), "episodes": int((e["year"] == y).sum()),
                             "median_sessions": float(np.median(e["d"][e["year"] == y])),
                             "mean_sessions": float(e["d"][e["year"] == y].mean())}
                            for y in np.unique(e["year"])])
    test = got["sector_test"]
    return {"durations": named(got["durations"]), "sector_lines": named(got["sector_lines"]),
            "durations_by_year": by_year,
            "sector_gap": {"p_shuffled_names": test["p"], "statistic": test["statistic"]}}


def winner_anatomy(study: Study) -> dict:
    """The first map's backward view. A stock that ended inside the year stays in, at the value of
    what its holder got (the first map needed a close on the last day)."""
    f = copy.copy(study.f)
    f.level = study.o.v
    f.has = np.isfinite(study.o.v)
    view = copy.copy(study)
    view.f = f
    return anatomy.tables(view)


# ----------------------------------------------------------------------- how often to re-estimate
def walk_forward(study: Study) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Each setting chosen again yearly, quarterly or monthly from complete windows only, against
    the fixed value of the plan, on the same later signal months."""
    c = CONFIG["adapt"]
    s = frequency.MonthlySeries(study)
    start = pd.Timestamp(c["first_signals"])
    start = start.year * 12 + start.month
    rows, choices = [], []
    for name, options in frequency.CHOICES.items():
        cols = []
        for value in options:
            at = [j for j, k in enumerate(s.names) if k == (name, value)]
            x = _row_mean(s.table[:, at])
            if name == "fall":                      # gain per 21 sessions held
                held = [j for j, k in enumerate(s.names) if k == ("hold", value)]
                x = 21 * x / _row_mean(s.table[:, held])
            cols.append(x)
        x = np.column_stack(cols)
        wait = 253 if name == "fall" else core.CONFIG["contrast_horizon"] + 1
        fixed = list(options).index(c["fixed"][name])
        picked = {}
        for label, every in c["every"].items():
            pick = np.full(len(s.months), -1)
            for k, month in enumerate(s.months):
                cutoff = (month - 1) // every * every
                if cutoff < s.months[0]:
                    continue
                use = s.known(cutoff, wait, 0) & np.isfinite(x).all(axis=1)
                if use.sum() >= c["least_months"]:
                    pick[k] = int(x[use].mean(axis=0).argmax())
            picked[label] = pick
        good = (s.months >= start) & np.isfinite(x).all(axis=1) \
            & np.all([p >= 0 for p in picked.values()], axis=0)
        at = np.flatnonzero(good)
        if len(at) < 2:
            continue
        block = first.block_length(wait - 1)
        base = x[at, fixed]
        rows.append({"setting": name, "form": "fixed", "value": options[fixed], "months": len(at),
                     "mean": float(base.mean())})
        rows.append({"setting": name, "form": "average of all values", "months": len(at),
                     "mean": float(x[at].mean())} | _gap(x[at].mean(axis=1) - base, block))
        rows.append({"setting": name, "form": "best value in hindsight", "months": len(at),
                     "value": options[int(x[at].mean(axis=0).argmax())],
                     "mean": float(x[at].mean(axis=0).max())})
        for label, pick in picked.items():
            own = x[at, pick[at]]
            rows.append({"setting": name, "form": label, "months": len(at),
                         "mean": float(own.mean()),
                         "changes": int((np.diff(pick[at]) != 0).sum())} | _gap(own - base, block))
            choices += [{"setting": name, "form": label, "month": f"{(m - 1) // 12}-"
                         f"{(m - 1) % 12 + 1:02d}", "value": options[p]}
                        for m, p in zip(s.months[at], pick[at], strict=True)]
    return pd.DataFrame(rows), pd.DataFrame(choices)


def _row_mean(a: np.ndarray) -> np.ndarray:
    n = np.isfinite(a).sum(axis=1)
    return np.where(n > 0, np.nansum(a, axis=1) / np.maximum(n, 1), np.nan)


def _gap(x: np.ndarray, block: int) -> dict:
    got = first.estimate(x, block)
    return {"minus_fixed": got["mean"], "minus_fixed_low": got["low"],
            "minus_fixed_high": got["high"]}


def tables(study: Study, runs: int, draws: int) -> dict:
    drawn = noise(study, runs)
    forms, choices = walk_forward(study)
    pay = build.payoffs(study, draws)
    return {"cells": cell_table(study, drawn), "contrasts": contrast_table(study, drawn),
            "winners": winner_table(study, drawn), "exits": exit_table(study),
            **duration_tables(study, draws), **winner_anatomy(study), "adapt": forms,
            "adapt_choices": choices, "payoff": pay}


def beyond(tables_: dict) -> dict:
    """How many estimates lie beyond the noise range, per table."""
    out = {}
    for name in ("cells", "contrasts", "winners"):
        flag = tables_[name]["beyond_noise"].dropna().astype(bool)
        out[name] = {"estimates": len(flag), "beyond_noise": int(flag.sum())}
    return out
