"""What a passing rule or model would earn as a long-only book, through the bench engine and the
sister map's book functions. Every day is development data. Fill at the close of t+1 (lag 1).

Models: the top tenth of every fifth session, in H/5 slices. Rules: every session's events enter as
one of H daily slices; a slice without events is cash. The comparison book holds all eligible
stocks of the same liquidity thirds with the same weights, cash included.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from bench import engine
from tests_x_rs_short_map import books as sister
from tests_x_rs_short_map.run_map import write

from . import evaluate as pe
from .settings import CONFIG, ID
from .study import Study
from .walk import CHECK_FILES, code_key, test_rows

STEP = CONFIG["walk"]["step"]


class Runner(sister.Runner):
    """The sister's runner under this test's own id in the register."""

    def run(self, split, rows, cell, book) -> engine.Result:
        names = self.panel.names
        frame = pd.DataFrame(split.sum(axis=1), index=self.panel.days[rows], columns=names)
        info = None if not self.register else engine.RunInfo(
            team=self.team, candidate=ID, hypothesis_id="books", purpose="dev",
            params={"cell": cell, "book": book, "code": code_key(CHECK_FILES)})
        return engine.run_weights(self.bench, frame,
                                  engine.Costs(bps=sister.cost_table(names, split)),
                                  cash="tbill", info=info, lag=1, missing="hold",
                                  delisting=self.delisting, register=self.register)


def one_book(runner: Runner, s: Study, name: str, mask: np.ndarray, rows: np.ndarray,
             slices: int, draws: int) -> dict:
    split = sister.weights(s.panel, mask, rows, slices)[1]
    book = runner.run(split, rows, name, "book")
    like = runner.run(sister.like_thirds(s.panel, split, rows), rows, name, "same thirds")
    out = {"what": name, **sister.summary(book)}
    out |= {f"thirds_{k}": v for k, v in sister.summary(like).items()}
    for word, k in (("before_costs", 0), ("after_costs", 1), ("double_costs", 2)):
        out |= {f"minus_thirds_{word}_{b}": v for b, v in sister.gap(book, like, k, draws).items()}
    out["survives"] = bool(out["minus_thirds_after_costs_low"] > 0)
    return out


def once(folder: Path | None, name: str, make) -> dict:
    """A finished book is kept in the private folder: a stopped run that goes on neither computes it
    again nor writes its register rows a second time. The file's name holds the code."""
    path = None if folder is None else folder / f"{name}_{code_key(CHECK_FILES)}.json"
    if path is not None and path.exists():
        return json.loads(path.read_text())
    got = make()
    if path is not None:
        write(path.with_suffix(".part"), got)
        path.with_suffix(".part").replace(path)
    return got


def run(s: Study, table: pd.DataFrame, picks: dict, draws: int, team: str | None,
        register: bool, keep: Path | None = None) -> list[dict]:
    """``picks``: name -> (mask of the top tenth, horizon) of the models that passed. Rejections
    are a reason not to buy and contrasts no book: both are left out."""
    chosen = set(table.loc[table["passes"], "test"])
    out, runner = [], None
    for r in pe.rules(s):
        if r.name in chosen and r.other is None and r.sided > 0:
            runner = runner or Runner(s.panel, team, register)
            rows = np.arange(s.first, len(s.panel.days))
            out.append(once(keep, r.name, lambda r=r, rows=rows, go=runner: one_book(
                go, s, r.name, r.pick, rows, r.horizon, draws)))
    for name, (mask, horizon) in picks.items():
        runner = runner or Runner(s.panel, team, register)
        out.append(once(keep, name, lambda name=name, mask=mask, h=horizon, go=runner: one_book(
            go, s, name, mask, test_rows(s.panel.days), sister.slices_of(h), draws)))
    return out
