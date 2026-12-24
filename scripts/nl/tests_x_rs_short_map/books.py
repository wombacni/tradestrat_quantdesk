"""Part 3 of the fourth map (plan, section 8): what a passing cell earns as a long-only book after
costs, and whether choosing the window and the horizon again helps. Development data only.

A book: on every event day (each fifth session) the cell's stocks of that day enter as one slice,
equally weighted; the last H/5 slices share the account equally and are set back to equal weights on
every event day (H = 21: four slices, 20 sessions). Signal at the close of t, fill at the close of
t+1 (the engine's lag 1). A stock whose series ended stays out: its delisting proceeds are cash
until the next event day, then the slice's weight for it is cash until the slice leaves.
"""

from __future__ import annotations

from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine
from bench.panel import synthetic_panel

from . import evaluate as ev
from .describe import interval
from .settings import CONFIG, ID

COSTS, ADAPT, STEP = CONFIG["costs"], CONFIG["adapt"], CONFIG["lines"]["step"]


# -------------------------------------------------------------------------------------- books
def side_of(p: ev.Prepared, c: ev.Cell, mean: float) -> tuple[np.ndarray, str]:
    """The stocks a long-only book of a passing cell holds: the better group of a contrast; the
    events; the day's laggards where leaders reverse (only family A1 can pass that way)."""
    if c.kind == "contrast":
        return (c.pick, "first group") if mean > 0 else (c.other, "second group")
    if mean > 0:
        return c.pick, "events"
    if c.family != "A1":
        raise ValueError(f"{c.name} is one-sided and cannot pass below zero")
    return p.lines[c.window].laggard, "laggards (mirror of the leaders)"


def slices_of(horizon: int) -> int:
    return max(1, int(round(horizon / STEP)))


def weights(panel, mask: np.ndarray, rows: np.ndarray, slices: int):
    """(event day x stock targets, the same split by the liquidity third of the pick day)."""
    split = np.zeros((len(rows), 3, len(panel.names)))
    for j, t in enumerate(rows):
        live = rows[max(0, j - slices + 1): j + 1]
        for s in live:
            cols = np.flatnonzero(mask[s] & (panel.third[s] >= 0))
            keep = cols[panel.end_row[cols] >= t]
            split[j, panel.third[s, keep], keep] += 1.0 / len(live) / max(len(cols), 1)
    return split.sum(axis=1), split


def like_thirds(panel, split: np.ndarray, rows: np.ndarray) -> np.ndarray:
    """The book's weight in each liquidity third, spread over all eligible stocks of that third."""
    out = np.zeros((len(rows), 3, len(panel.names)))
    for j, t in enumerate(rows):
        for g in range(3):
            cols = np.flatnonzero(panel.eligible[t] & (panel.third[t] == g))
            if len(cols):
                out[j, g, cols] = split[j, g].sum() / len(cols)
    return out


def cost_table(names: list, split: np.ndarray) -> dict:
    """Basis points a side per stock. The engine takes one figure per stock, so a stock that was
    held both inside and outside the lowest third pays the average, weighted by its targets."""
    low, whole = split[:, 0].sum(axis=0), split.sum(axis=(0, 1))
    share = np.divide(low, whole, out=np.zeros(len(names)), where=whole > 0)
    each = COSTS["close"] * (1 + share * (COSTS["lowest_third_factor"] - 1))
    return dict(zip(names, each.tolist(), strict=True))


class Runner:
    """The bench engine on the bench's own panel (made-up data: a synthetic one)."""

    def __init__(self, panel, team: str | None, register: bool):
        self.panel, self.team, self.register = panel, team, register
        self.bench = panel.bench
        if self.bench is None:
            if register:
                raise ValueError("a real run needs the panel of bench.guard (panel.bench)")
            prices = pd.DataFrame(panel.close, index=panel.days, columns=panel.names)
            self.bench = synthetic_panel(prices, eval_start=CONFIG["first_signal"])
        gone = np.flatnonzero(panel.end_row < len(panel.days))
        pay = panel.pay[CONFIG["delisting"]["headline"]]
        self.delisting = {panel.names[i]: float(pay[i]) for i in gone}

    def run(self, split: np.ndarray, rows: np.ndarray, cell: str, book: str) -> engine.Result:
        names = self.panel.names
        frame = pd.DataFrame(split.sum(axis=1), index=self.panel.days[rows], columns=names)
        info = None if not self.register else engine.RunInfo(
            team=self.team, candidate=ID, hypothesis_id="books", purpose="dev",
            params={"cell": cell, "book": book})
        return engine.run_weights(self.bench, frame, engine.Costs(bps=cost_table(names, split)),
                                  cash="tbill", info=info, lag=1, missing="hold",
                                  delisting=self.delisting, register=self.register)


def yearly(x: pd.Series) -> float:
    return float((1 + x).prod() ** (252 / len(x)) - 1)


def by_month(x: pd.Series) -> pd.Series:
    return (1 + x).groupby([x.index.year, x.index.month]).prod() - 1


def summary(r: engine.Result) -> dict:
    d = r.daily
    return {"return_before_costs": yearly(r.at_cost(0)), "return": yearly(d["net"]),
            "return_double_costs": yearly(d["net_2x"]),
            "excess_sharpe": engine.excess_sharpe(d["excess"].to_numpy(), 252),
            "turnover": float(d["turnover"].sum() * 252 / len(d)),
            "exposure": float(d["exposure"].mean()), "positions": float(d["n_pos"].mean())}


def gap(a: engine.Result, b: engine.Result, costs: float, draws: int) -> dict:
    """Difference of the monthly returns times twelve, with its wide interval."""
    x = by_month(a.at_cost(costs)) - by_month(b.at_cost(costs))
    got = interval(12 * x.to_numpy(), draws)
    return {"mean": got["mean"], "low": got["low"], "high": got["high"]}


COLUMNS = ["cell", "direction", "book", "survives"]


def run_books(p: ev.Prepared, table: pd.DataFrame, draws: int, team, register) -> pd.DataFrame:
    chosen = table[table["verdict"] == "passes"]
    if chosen.empty:
        return pd.DataFrame(columns=COLUMNS)
    panel, by, rows = p.panel, {c.name: c for c in ev.cells(p)}, p.days
    runner = Runner(panel, team, register)
    whole = runner.run(weights(panel, panel.eligible, rows, 1)[1], rows, "all",
                       "equal weight of all eligible")
    out = []
    for one in chosen.itertuples():
        c = by[one.cell]
        mask, text = side_of(p, c, one.mean)
        row = {"cell": c.name, "direction": one.direction, "book": text}
        split = weights(panel, mask, rows, slices_of(c.horizon))[1]
        book = runner.run(split, rows, c.name, text)
        like = runner.run(like_thirds(panel, split, rows), rows, c.name,
                          "equal weight, same thirds")
        row |= summary(book)
        for name, other in (("universe", whole), ("thirds", like)):
            row |= {f"{name}_{k}": v for k, v in summary(other).items()}
            for word, k in (("before_costs", 0), ("after_costs", 1), ("double_costs", 2)):
                row |= {f"minus_{name}_{word}_{b}": v
                        for b, v in gap(book, other, k, draws).items()}
        row["survives"] = bool(row["minus_universe_after_costs_low"] > 0
                               and row["minus_thirds_after_costs_low"] > 0)
        out.append(row)
    return pd.DataFrame(out)


# ----------------------------------------------------------------------- updating the settings
def cell_months(p: ev.Prepared, c: ev.Cell) -> pd.DataFrame:
    """Per signal month: the reading per five sessions in the expected direction, and the row on
    which the last outcome of the month was complete."""
    total, count = ev.day_values(c, ev.reading(p, c.reading, c.window, c.horizon), p.days)
    months, x = ev.monthly(total, count, p.month[p.days])
    done = pd.Series(p.days + 1 + c.horizon).groupby(p.month[p.days]).max()
    return pd.DataFrame({"x": x * (c.sided or 1) * STEP / c.horizon,
                         "done": done.reindex(months).to_numpy()}, index=months)


def targets(p: ev.Prepared) -> dict:
    """What is updated: name -> {signed block or "" -> {(window, horizon): monthly table}}."""
    out: dict = {"A2 e1": {"": {}}, "A2 e2": {"": {}}, "B best block": {}}
    for c in ev.cells(p):
        key = (c.window, c.horizon)
        if c.family == "A2":
            out[f"A2 {c.reading}"][""][key] = cell_months(p, c)
        elif c.family == "B":
            out["B best block"].setdefault(f"{c.block} {c.sided:+d}", {})[key] = cell_months(p, c)
    return out


def walk(p: ev.Prepared, blocks: dict, every: int) -> pd.DataFrame:
    """Per month from the config's start: the reading of the setting chosen at the last choice date
    and of the fixed setting (the same block). A choice sees only months whose every outcome was
    complete before the first session of the month of the choice."""
    fixed = (ADAPT["fixed"]["window"], ADAPT["fixed"]["horizon"])
    keys = [(b, k) for b, t in blocks.items() for k in t]
    x = pd.concat({k: blocks[k[0]][k[1]]["x"] for k in keys}, axis=1)
    done = pd.concat({k: blocks[k[0]][k[1]]["done"] for k in keys}, axis=1).max(axis=1)
    x.columns = at = range(len(keys))
    whole = x.notna().all(axis=1)
    start = pd.Timestamp(ADAPT["first_signals"])
    out = []
    for m in x.index[(x.index >= start.year * 12 + start.month) & whole]:
        chosen_in = (m - 1) // every * every + 1
        first_row = int(np.searchsorted(p.month, chosen_in))
        past = x[whole & (done < first_row)]
        if len(past) < ADAPT["least_months"]:
            continue
        mean = past.mean()
        rank = {b: np.mean([mean[j] for j in at if keys[j][0] == b]) for b in blocks}
        block = max(rank, key=rank.get)
        own = [j for j in at if keys[j][0] == block]
        best = max(own, key=lambda j: mean[j])
        out.append({"month": m, "block": block, "window": keys[best][1][0],
                    "horizon": keys[best][1][1], "chosen": x.at[m, best],
                    "fixed": x.at[m, keys.index((block, fixed))]})
    return pd.DataFrame(out, columns=["month", "block", "window", "horizon", "chosen", "fixed"])


def adapt(p: ev.Prepared, draws: int) -> pd.DataFrame:
    """One row per target and frequency, described only, and the one test: the row "A2 average",
    updated minus fixed averaged over the three frequencies and both readings of family A2."""
    rows, gaps = [], []
    for name, blocks in targets(p).items():
        if not blocks:
            continue
        for label, every in ADAPT["every"].items():
            w = walk(p, blocks, every)
            gap_ = (w["chosen"] - w["fixed"]).astype(float)
            got = interval(gap_.to_numpy(), draws)
            if name.startswith("A2"):
                gaps.append(gap_.set_axis(w["month"]))
            setting = w[["block", "window", "horizon"]]
            changed = (setting != setting.shift()).any(axis=1).iloc[1:]
            rows.append({"what": name, "updated": label, "months": len(w),
                         "chosen": float(w["chosen"].mean()), "fixed": float(w["fixed"].mean()),
                         "minus_fixed": got["mean"], "low": got["low"], "high": got["high"],
                         "changes": int(changed.sum()),
                         "settings_used": int(len(setting.drop_duplicates()))})
    got = interval(pd.concat(gaps, axis=1).dropna().mean(axis=1).to_numpy(), draws)
    rows.append({"what": "A2 average", "updated": "all three", "months": got["months"],
                 "minus_fixed": got["mean"], "low": got["low"], "high": got["high"]})
    return pd.DataFrame(rows)


def run(prepared: ev.Prepared, table: pd.DataFrame, folder: Path, draws: int, team: str | None,
        register: bool) -> dict:
    books = run_books(prepared, table, draws, team, register)
    books.to_csv(folder / "books.csv", index=False)
    updated = adapt(prepared, draws)
    updated.to_csv(folder / "adapt.csv", index=False)
    return {"books": books.to_dict("records"),
            "note": "no cell passes: no book was run" if books.empty else "",
            "updating_beats_fixed": bool(
                (updated.loc[updated["what"] == "A2 average", "low"] > 0).any()),
            "updating": updated.to_dict("records")}
