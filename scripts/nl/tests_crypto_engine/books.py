"""What a passing test earns as a long-only book, by the map's walker and the map's judge.

Rules and early purchases: the live events share the account equally, a twentieth each at most. The
engine's picks: overlapping slices. Fill at the close of the next bar, 10 bp and the half-spread a
side, compared with the equal weight of the same size classes.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, replace
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_base import world as wd
from tests_crypto_map import books as mb
from tests_crypto_map.calibrate import plain
from tests_crypto_map.settings import Cell

from .evaluate import Result
from .learn import test_rows
from .settings import ID, MAP, code_state
from .study import Study


@dataclass
class Seat:
    """The fields of the map's ``Bench`` that ``bench_path`` reads, on this chart."""

    b: object
    u: object
    level: str = "long"                                     # fill at the close of the next bar
    early: bool = False
    end: str = "last_close"


def path_of(r: Result, s: Study, end: str = "last_close") -> mb.Path:
    events = r.test.family not in ("E2", "E3", "S")
    rows = np.arange(np.flatnonzero(s.use.any(axis=1))[0], len(s.days)) if r.test.family in (
        "R1", "R2", "V", "G") else test_rows(s.days)
    return mb.bench_path(Seat(s.chart.bar, s.market.u, end=end), rows, r.picks[rows], r.hold,
                         events)


def judged(r: Result, s: Study, path: mb.Path, four: dict, draws: int) -> dict:
    cell = Cell(r.test.name, r.test.family, s.spec.level, r.hold, ("eb",))
    return mb.judge(cell, path, four, draws)


def through_bench(path: mb.Path, r: Result, panel, team, register: bool, usdt=None):
    """The daily path as a run of the bench under this test's own id: in dollars, one row in the
    register."""
    from bench import engine, series

    if panel is None:
        return None
    start, end = engine.eval_window(panel.prices.index, panel.eval_start, panel.eval_end)
    days = panel.prices.index[start: end + 1]

    def on(x):
        return pd.Series(x, index=path.days).reindex(days).fillna(0.0)
    info = None if not register else engine.RunInfo(
        team=team, candidate=ID, hypothesis_id="books", purpose="dev",
        params={"test": r.test.name, "book": "long only"})
    gross = on(path.gross)
    if usdt is not None:
        change = usdt.reindex(days).ffill().pct_change().fillna(0.0)
        gross = (1 + gross) * (1 + change) - 1
    return series.run_series(panel, gross, info=info, cost=on(path.cost()),
                             exposure=on(path.exposure), lag=1, cash="zero", basis="total",
                             note=f"{ID} {r.test.name}", register=register)


def booked(path: mb.Path, r: Result, panel, team, register: bool, usdt) -> dict:
    """The register row of a book. The bench stops at an account that is lost: that fails the book
    and not the run."""
    from bench.engine import Ruin

    try:
        through_bench(path, r, panel, team, register, usdt)
    except Ruin as e:
        return {"ruin": str(e)}
    return {"ruin": ""}


def shelf_name(data: str = "") -> str:
    """Finished books belong to one state of the code and one version of the data, as fits do."""
    return f"books_{code_state()[:12]}{'_' + data.split('@')[-1] if data else ''}.json"


def chances(got: dict) -> dict:
    """The owner's condition for a proposal, in round trips. It decides no verdict."""
    o = MAP["owner"]
    return {"often_enough": bool(got["round_trips_a_year"] >= o["round_trips"]),
            "never_long_flat": bool(got["longest_flat_days"] <= o["flat_days"])}


def waiting(r: Result, s: Study, w) -> dict:
    """The same purchases with a limit order, by the map's order model on 5-minute bars. It waits
    one bar of the map's level after the signal: for 4-hour bars three hours are added."""
    if w.fine_spot is None or len(w.fine_spot.times) != 12 * len(w.spot.times):
        return {}                                           # made-up markets have half-hours only
    t, i = np.nonzero(r.picks & s.frame.use)
    five = w.fine_spot.times.get_indexer(s.days)[t] + (36 if s.spec.name == "h4" else 0)
    return mb.waiting(w.fine_spot, w.spot, wd.universe(w)["spot"], s.spec.level, five,
                      s.market.cols[i], r.hold * s.spec.minutes)


def of_passing(f: pd.DataFrame, results: dict, studies: dict, w, draws: int, panel=None, team=None,
               register=False, shelf: Path | None = None, every: bool = False) -> pd.DataFrame:
    """Points 4 and 5 for every price test that holds points 1 to 3 and names something to buy: a
    signal followed by a higher return, whatever it is called. ``shelf``: a finished book is neither
    computed nor registered twice."""
    ok = (f["control"] == "price") & f["test"].isin(results) & buyable(f)
    ok &= (f["in_set"] & f["steady"]) | every
    done = json.loads(shelf.read_text()) if shelf is not None and shelf.exists() else {}
    four, out = {}, []
    for name, way in f.loc[ok, ["test", "direction"]].itertuples(index=False):
        r = results[name]
        if way < 0:                                         # R2: the breaks with the opposite mark
            r = replace(r, picks=r.other, other=r.picks)
        s = studies[r.test.size]
        if name not in done:
            if s.spec.level not in four:
                four[s.spec.level] = mb.four_books(w, "spot", s.spec.level)
            path = path_of(r, s)
            if not path.entries:
                continue
            got = {"test": name, "held": "opposite mark" if way < 0 else "signal",
                   **judged(r, s, path, four[s.spec.level], draws)}
            got["harsh_end_a_day"] = float((path_of(r, s, "half_lost").net() - path.compare).mean())
            got |= {f"waiting_{k}": v for k, v in waiting(r, s, w).items()}
            hold = four[s.spec.level]["all_coins"]          # the owner's measure: against holding
            hold = pd.Series(hold.net(), index=hold.days).reindex(path.days).fillna(0.0).to_numpy()
            own = mb.owner_measure(path.net(), hold, draws)
            got |= {f"owner_{k}": v for k, v in own.items()}
            got |= chances(got) | booked(path, r, panel, team, register, w.usdt)
            done[name] = plain(got)
            if shelf is not None:
                shelf.write_text(json.dumps(done))
        out.append(done[name])
    return pd.DataFrame(out, columns=None if out else ["test", "pays", "adds"])


def buyable(f: pd.DataFrame) -> pd.Series:
    """The sign of the return that follows decides, not the pattern's name. A contrast (R2) always
    has a better arm; a single signal followed by a lower return is a warning."""
    return (f["direction"] > 0) | (f["family"] == "R2") & (f["direction"] < 0)


def words(f: pd.DataFrame, held: pd.DataFrame) -> pd.DataFrame:
    """The plan's words. E2 and E3 pass together on a bar size; a group with its early test and an
    early book that itself pays; a signal followed by a lower return is a warning."""
    good_ = (held["pays"] & held["adds"]) if len(held) else []
    if "ruin" in held:
        good_ = good_ & (held["ruin"].fillna("") == "")
    pays = dict(zip(held.get("test", []), good_, strict=True))
    out = []
    inside = dict(zip(f["test"], f["in_set"] & f["steady"], strict=True))
    for r, can_buy in zip(f.itertuples(), buyable(f), strict=True):
        if r.control == "geometry":
            out.append("described")
        elif not (r.in_set and r.steady):
            out.append("open")
        elif not can_buy:
            out.append("warning")
        else:
            good = bool(pays.get(r.test, False))
            if r.family in ("E2", "E3"):
                good = all(inside.get(f"{k}_{r.size}", False) for k in ("E2", "E3")) and bool(
                    pays.get(f"E2_{r.size}", False))
            out.append("passes" if good else "pattern without a tradable gain")
    return f.assign(verdict=out)
