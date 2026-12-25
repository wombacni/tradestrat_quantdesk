"""The top tenth as a long-only book after costs, through the bench engine: the condition for what
follows (plan, section 8). Weights, benchmark and cost table are the parent's (its ``books.py``)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from bench import engine
from tests_x_rs_short_map import books as parent

from .evaluate import summarise
from .features import Sample
from .settings import ID


class Runner(parent.Runner):
    """The parent's runner with this test's name in the register."""

    def run(self, split: np.ndarray, rows: np.ndarray, cell: str, book: str) -> engine.Result:
        names = self.panel.names
        frame = pd.DataFrame(split.sum(axis=1), index=self.panel.days[rows], columns=names)
        info = None if not self.register else engine.RunInfo(
            team=self.team, candidate=ID, hypothesis_id="books", purpose="dev",
            params={"model": cell, "book": book})
        return engine.run_weights(self.bench, frame,
                                  engine.Costs(bps=parent.cost_table(names, split)), cash="tbill",
                                  info=info, lag=1, missing="hold", delisting=self.delisting,
                                  register=self.register)


def run(panel, s: Sample, rows: np.ndarray, picks: dict[str, np.ndarray], h: int,
        team: str | None, register: bool, draws: int | None = None) -> pd.DataFrame:
    """One line per model: the book, the equal weight of its stocks' own liquidity thirds, the
    equal weight of all eligible stocks, and the monthly differences times twelve."""
    days = np.unique(s.row[rows])
    begin = panel.days[days[0]]
    runner = Runner(panel, team, register)
    whole = runner.run(parent.weights(panel, panel.eligible, days, 1)[1], days, "all",
                       "equal weight of all eligible")

    def net(r, mult):
        return r.at_cost(mult).loc[lambda v: v.index > begin]

    out = []
    for name, pick in picks.items():
        mask = np.zeros(panel.eligible.shape, dtype=bool)
        mask[s.row[rows[pick]], s.stock[rows[pick]]] = True
        split = parent.weights(panel, mask, days, parent.slices_of(h))[1]
        own = runner.run(split, days, name, "top tenth")
        like = runner.run(parent.like_thirds(panel, split, days), days, name,
                          "equal weight, same thirds")
        line = {"model": name, "return": parent.yearly(net(own, 1)),
                "return_before_costs": parent.yearly(net(own, 0)),
                "return_thirds": parent.yearly(net(like, 1)),
                "return_universe": parent.yearly(net(whole, 1))}
        for word, other in (("thirds", like), ("universe", whole)):
            for tag, mult in (("", 1), ("_double_costs", 2)):
                gap = 12 * (parent.by_month(net(own, mult)) - parent.by_month(net(other, mult)))
                gap.index = pd.to_datetime([f"{y}-{m:02d}-01" for y, m in gap.index])
                got = summarise(gap, draws)
                line |= {f"minus_{word}{tag}": got["mean"], f"minus_{word}{tag}_low": got["low"],
                         f"minus_{word}{tag}_high": got["high"]}
        line["beats_its_thirds"] = bool(line["minus_thirds_low"] > 0)
        out.append(line)
    return pd.DataFrame(out)


