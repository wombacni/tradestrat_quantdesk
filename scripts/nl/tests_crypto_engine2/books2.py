"""What a money test that holds earns as a long-only book, by the walker and the judge of the map.

M1, M2, M4: the live signals share the account equally, a twentieth each at most; compared with the
equal weight of the same size classes. M3: all eligible coins but those that are left out, in
twenty overlapping slices, compared with the same book of all coins, both after costs. Only a book
says what is earned in money: the tests speak about coins against their class.
"""

from __future__ import annotations

from dataclasses import dataclass, replace

import numpy as np
import pandas as pd

from .judge2 import Cases
from .panel import Panel4
from .stage2 import BASE, CONFIG, ID, MONEY, code_state

from crypto_base import world as wd  # isort: skip
from tests_crypto_map import books as mb  # isort: skip
from tests_crypto_map.settings import Cell  # isort: skip

M, LEVEL = CONFIG["money"], "middle"
COLUMNS = ["test", "pays", "adds", "passes"]


@dataclass
class Seat:
    """The fields of the map's bench that its walker reads."""

    b: object
    u: object
    level: str = "long"                                        # fill at the close of the next bar
    early: bool = False
    end: str = "last_close"


def paths(p: Panel4, c: Cases, name: str) -> mb.Path | None:
    """None without a single signal."""
    t = c.money[name][0]
    if not len(t.row):
        return None
    hit = np.zeros(p.pool.shape, dtype=bool)
    hit[t.row, t.i] = True
    rows = np.arange(int(np.flatnonzero(p.pool.any(axis=1))[0]), len(p.days))
    seat = Seat(p.view.b, p.u)
    if name != "M3":
        x = mb.bench_path(seat, rows, hit[rows], M["hold"], True)
        return x if x.entries else None
    out = np.zeros_like(hit)
    for k in range(M["out"]):
        out[k:] |= hit[: len(hit) - k]
    mine, all_ = (mb.bench_path(seat, rows, (p.pool & keep)[rows], M["out"], False)
                  for keep in (~out, np.ones_like(out)))
    return replace(mine, compare=all_.net())


def dead(net: np.ndarray) -> bool:
    return bool((np.cumprod(1 + net) <= 0.01).any())


def of_tests(f: pd.DataFrame, p: Panel4, c: Cases, w: wd.World, draws: int, every: bool = False,
             keep=None) -> pd.DataFrame:
    """One row for each money test that asks for a book. ``keep``: takes (name, path) of each, for
    the bench and the register."""
    names = [t for t in MONEY if every or f.set_index("test").loc[t, "verdict"] == "to the book"]
    out, four = [], None
    for name in names:
        x = paths(p, c, name)
        if x is None:
            out.append({"test": name, "pays": False, "adds": False, "passes": False,
                        "note": "no signal to hold"})
            continue
        four = four or mb.four_books(w, "spot", LEVEL)
        hold = M["out"] if name == "M3" else M["hold"]
        got = mb.judge(Cell(name, "M", LEVEL, hold, ("eb",)), x, four, draws)
        net, twice = x.net(), x.gross - 2 * x.cost()
        got |= {"return_a_year": float(net.mean() * 365), "return_a_year_at_double_costs": float(
            twice.mean() * 365), "account_lost": dead(net)}
        got["passes"] = bool(got["pays"] and got["adds"] and not got["account_lost"])
        out.append({"test": name, **got})
        if keep is not None:
            keep(name, x)
    return pd.DataFrame(out) if out else pd.DataFrame(columns=COLUMNS)


def through_bench(path: mb.Path, name: str, panel, team: str, usdt=None) -> None:
    """The daily path as a run of the bench under this test's id, in dollars: one register row."""
    from bench import engine, series

    start, end = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days = panel.prices.index[start: end + 1]

    def on(x):
        return pd.Series(x, index=path.days).reindex(days).fillna(0.0)
    info = engine.RunInfo(team=team, candidate=ID, hypothesis_id="books", purpose="dev",
                          params={"test": name, "book": "long only", "code": code_state()[:10]})
    gross = on(path.gross)
    if usdt is not None:
        change = usdt.reindex(days).ffill().pct_change().fillna(0.0)
        gross = (1 + gross) * (1 + change) - 1
    try:
        series.run_series(panel, gross, info=info, cost=on(path.cost()),
                          exposure=on(path.exposure), lag=1, cash="zero", basis="total",
                          note=f"{ID} {name}", register=True)
    except engine.Ruin:
        return                                                 # the judge has seen it: it fails


def final(f: pd.DataFrame, held: pd.DataFrame) -> pd.DataFrame:
    good = set(held.loc[held["passes"].astype(bool), "test"]) if len(held) else set()
    f = f.copy()
    at = f["verdict"] == "to the book"
    f.loc[at, "verdict"] = ["passes" if t in good else "pattern without a tradable gain"
                            for t in f.loc[at, "test"]]
    return f


__all__ = ["BASE", "final", "of_tests", "paths", "through_bench"]
