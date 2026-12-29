"""``python -m quantdesk.coin_rank.run --folder coin_rank --tables tables [--no-pull]``

The daily run of the depot "Coins ranked a week ahead" (docs/COIN_RANK_DEPOT.md). ``folder`` lies in
the owner's PRIVATE repository, ``tables`` holds the day files (release assets there). It

    1  takes the days that are missing from the archive, and true funding of ended months
    2  makes the decisions that are missing, oldest first, with the models of their year
    3  keeps the prices of the coins held, works the depot out anew, writes ``book.json``

Safe to start as often as one likes: without a new day it changes nothing. Everything it did not
get to is made up later with the same result. The log names counts only.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import logging
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

from ..coin_demand.fetch import Archive, Stop, Web
from ..coin_demand.run import jdump, load, now_utc
from . import book, decide, frozen, months, pull, window
from . import day as dy

log = logging.getLogger(__name__)
CFG, H, DAY = pull.CFG, dy.H, dy.DAY


# -------------------------------------------------------------------- day files and their sums
def sums(folder: Path) -> dict[str, str]:
    """date -> sha256 of the day files, from ``tables.csv`` in git: written once like them."""
    with open(folder / "tables.csv", newline="", encoding="utf-8") as f:
        return {r["day"]: r["sha256"] for r in csv.DictReader(f)}


def sign(folder: Path, files: list[Path]) -> None:
    out = folder / "tables.csv"
    new = not out.exists()
    with open(out, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f, lineterminator="\n")
        if new:
            w.writerow(["day", "sha256", "bytes"])
        for x in files:
            w.writerow([x.stem, hashlib.sha256(x.read_bytes()).hexdigest(), x.stat().st_size])


def trusted(folder: Path, tables: Path) -> None:
    """Every day file must be the one whose sum stands in git. One without a sum was left by a run
    that broke off before its commit: it is made again. A wrong or missing one stops the run."""
    want, there = sums(folder), {f.stem: f for f in tables.glob("????-??-??.npz")}
    for day, f in there.items():
        if day not in want:
            log.info("the file of %s has no sum: made again", day)
            f.unlink()
        elif hashlib.sha256(f.read_bytes()).hexdigest() != want[day]:
            raise SystemExit(f"the day file {day} is not the one whose sum stands in tables.csv")
    first = f"{needed(folder, pd.Timestamp(max(want))):%Y-%m-%d}"
    gone = sorted(d for d in want if d >= first and d not in there)
    if gone:
        raise SystemExit(f"{len(gone)} day files are missing, first {gone[0]}: docs/"
                         "COIN_RANK_DEPOT.md, \"When something is lost\"")


# ------------------------------------------------------------------------------- the decisions
def table_day(t: pd.Timestamp) -> pd.Timestamp:
    """The day whose table a decision reads to the end or to its hour."""
    return (t - H).normalize()


def pending(folder: Path, last: pd.Timestamp) -> list[pd.Timestamp]:
    """Decisions that the tables to ``last`` allow and that are not made yet."""
    there = folder / "decisions"
    return [t for t in decide.times(decide.first_decision(), last + DAY)
            if not decide.file_of(there, t).exists()]


def make_decisions(folder: Path, tables: Path, last: pd.Timestamp, made_up: bool = False
                   ) -> str | None:
    """The decisions that are missing, day by day; why it stopped before the end, or None."""
    models, file = decide.Models(folder / "models", made_up), folder / "market.csv"
    todo = pending(folder, last)
    for d in sorted({table_day(t) for t in todo}):
        began, mine = time.time(), [t for t in todo if table_day(t) == d]
        try:
            models.of(mine[0])
        except decide.NoModel as exc:
            return str(exc)
        true = months.usable(folder / "funding", d)
        p = window.inputs(window.Window(tables, folder / "funding", d, true=true),
                          window.read_market(file, true))
        market = window.read_market(file)
        if market.index[-1] == d:                              # the year goes on by a day
            window.write_market(file, pd.concat([market, p.market]))
        then = None
        for t in mine:
            try:
                s = models.of(t)
                if s is not then:
                    z, then = decide.forecasts(p, s), s
            except decide.NoModel as exc:
                return str(exc)
            note = {"models": s.header["year"], "models_known_until": s.header["known_until"][:10],
                    "models_sum": s.sum[:16], "tables_to": f"{d:%Y-%m-%d}",
                    "true_funding_to": true[-1] if true else "",
                    "made": book.iso(now_utc())}
            one = decide.choose(p, z, [t], note)[0]
            if one.rows:
                one.note = note | {"ranked": sum(r["side"] != "" for r in one.rows)}
            decide.write(folder / "decisions", one)
        log.info("decisions of %s: %d, %.0f s", f"{d:%Y-%m-%d}", len(mine), time.time() - began)
    return None


# ---------------------------------------------------------------------------------- the prices
def keep_prices(folder: Path, tables: Path, last: pd.Timestamp) -> int:
    """Prices of the coins held or ordered, for every day whose decisions are all made."""
    there, days = folder / "decisions", book.dy_files(folder / "prices")
    first, n = decide.first_decision(), 0
    for d in pd.date_range(days[-1] + DAY if days else first.normalize(), last):
        # before the start: of all coins of the first purchase, which must be decided
        z = max(d + 20 * H, book.START)
        if not all(decide.file_of(there, t).exists() for t in decide.times(first, z)):
            break
        t = dy.read(tables, d)
        book.write_prices(folder / "prices", t, book.wanted(
            there, max(first, d - book.KEEP), z, t.names["um"]), dy.read(tables, d - DAY))
        n += 1
    return n


# --------------------------------------------------------------------------------- the depot
def same_past(state: dict, d: book.Depot, known: list[str]) -> None:
    """Stops when the positions of an earlier day come out differently: a rule that is being
    watched may not change behind. New true funding moves the size of later parts a little."""
    names, times, old = d.p.m.names, d.p.m.times, state.get("check")
    if d.provisional:
        return
    if old:
        now = pd.Series(d.again(int(times.get_loc(pd.Timestamp(old["at"]))) + 1).ledger.units[0],
                        names)
        then = pd.Series(old["units"], dtype=float).reindex(names).fillna(0.0)
        size = np.maximum(now.abs(), then.abs())
        gap = float(((now - then).abs() / size.where(size > 0, 1.0)).max())
        if old["true_funding"] == known and not gap < 1e-6:
            raise SystemExit("the positions of an earlier day came out differently: a file or the "
                             "rule has changed. Nothing was written.")
        if not gap < 0.02:
            log.warning("::warning::true funding changed a position of an earlier day by more than "
                        "2%")
    units = d.c.ledger.units[0]
    state["check"] = {"at": str(times[-1]), "true_funding": known, "units": {
        n: float(u) for n, u in zip(names, units, strict=True) if u}}


def holes(folder: Path, tables: Path) -> list[str]:
    """Hours since the start in which 20 or more contracts were silent at once, by the day files
    that are here. They are named, not filled (docs/COIN_RANK_DEPOT.md)."""
    old, days = load(folder / "state.json"), dy.days_there(tables)
    found = set(old.get("silent_hours", []))
    seen = pd.Timestamp(old.get("silent_hours_to", f"{book.START - DAY:%Y-%m-%d}"))
    least = frozen.v2.config()["read"]["hole"]["least_contracts"]
    for d in (d for d in days if d > seen and d - DAY in days):
        new = dy.holes(dy.read(tables, d), dy.read(tables, d - DAY), least)
        if new:
            log.warning("::warning::%d hours with %d or more silent contracts", len(new), least)
        found |= set(new)
    return sorted(found)


def compute(folder: Path, now: pd.Timestamp, stopped: str | None, silent: tuple = ()) -> dict:
    state = load(folder / "state.json")
    if silent:
        state["silent_hours"], state["silent_hours_to"] = silent
    if state.get("start") != str(CFG["start"]):
        raise SystemExit("the start in the settings is not the one the depot was laid out for")
    d = book.work_out(folder)
    if d is not None:
        same_past(state, d, months.there(folder / "funding"))
        state["not_bought_at_the_start"] = d.left_out
        state["provisional"] = d.provisional
        state["parts_scaled"] = len(d.c.scaled)
        # step 8 of the plan: more than five cases, or one of more than 1%, must be said
        low = [x for _, x in d.c.uncovered]
        state["free_money_below_zero"] = {
            "cases": len(low), "largest_share": max(-min(low, default=0.0), 0.0),
            "must_be_said": len(low) > 5 or min(low, default=0.0) < -0.01}
    state["stopped"] = stopped
    shown, old = book.view(folder, d, stopped is not None, now), load(folder / "book.json")
    if {**old, "generated": 0} != {**shown, "generated": 0}:     # nothing new, nothing to commit
        jdump(folder / "book.json", shown)
    jdump(folder / "state.json", state)
    return shown


def true_funding(folder: Path, tables: Path, archive: Archive, now: pd.Timestamp) -> None:
    """Months that ended since the first table that rests on an estimate, once the tables reach
    their last day. Their market column is worked out again and kept beside the old one."""
    have, out = months.there(folder / "funding"), folder / "market_true.csv"
    first = str(pd.Period(have[-1], "M") + 1) if have else f"{decide.first_decision():%Y-%m}"
    last = dy.days_there(tables)[-1]
    if pd.Timestamp(first) + pd.offsets.MonthBegin(1) <= last + DAY:
        known = dy.read(tables, last).known
        pull.ended_months(folder / "funding", first, last, known, archive, now)
    done = out.read_text() if out.exists() else "time,market_funding\n"
    for m in months.noted(folder / "funding"):
        if f"\n{m}-" not in done:
            s = window.funding_again(tables, folder / "funding", m)
            done += "".join(f"{t:%Y-%m-%dT%H:%M},{float(v)!r}\n" for t, v in s.items())
            out.write_text(done)


def needed(folder: Path, last: pd.Timestamp) -> pd.Timestamp:
    """The oldest day file that a run may read when the tables end on ``last``."""
    todo = pending(folder, last)
    first = min([table_day(t) for t in todo] + [last])
    return min(first - (CFG["tables"]["window_days"] - 1) * DAY,
               now_utc().normalize().replace(day=1) - (window.MONTH_DAYS + 1) * DAY)


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="python -m quantdesk.coin_rank.run",
                                 description=__doc__.split("\n")[0])
    ap.add_argument("--folder", required=True, type=Path, help="coin_rank/ of the private clone")
    ap.add_argument("--tables", type=Path, help="the day files, outside of git")
    ap.add_argument("--no-pull", action="store_true", help="fetch nothing")
    ap.add_argument("--needed", metavar="LAST", help="say which day files a run needs, then end")
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    if a.needed:
        print(f"{needed(a.folder, pd.Timestamp(a.needed)):%Y-%m-%d}")
        return 0
    for f in (a.folder, a.tables):
        if f.resolve().is_relative_to(frozen.ROOT):
            raise SystemExit("this folder lies in the public repository: the tables may not go "
                             "there")
    np.seterr(invalid="ignore", divide="ignore", over="ignore")
    frozen.check()
    began, now = time.time(), now_utc()
    trusted(a.folder, a.tables)
    old = set(dy.days_there(a.tables))
    if not a.no_pull:
        archive = Archive(CFG["fetch"], Web(CFG["fetch"]["archive_per_second"]))

        def ended():
            try:
                true_funding(a.folder, a.tables, archive, now)
            except (Stop, RuntimeError, OSError) as exc:
                log.warning("::warning::true funding not taken: %s", exc)
        n = pull.missing_days(a.tables, archive, a.folder / "funding", now, ended)
        print(f"days taken: {n}, {time.time() - began:.0f} s")
        new = [a.tables / f"{d:%Y-%m-%d}.npz" for d in dy.days_there(a.tables) if d not in old]
        sign(a.folder, new)
        (a.tables / "new.txt").write_text("".join(f"{f}\n" for f in new))    # to be uploaded
    last = dy.days_there(a.tables)[-1]
    stopped = make_decisions(a.folder, a.tables, last)
    if stopped:
        print(f"::warning::no further decisions: {stopped}")
    print(f"days with prices kept: {keep_prices(a.folder, a.tables, last)}")
    b = compute(a.folder, now, stopped, (holes(a.folder, a.tables), f"{last:%Y-%m-%d}"))
    print(f"depot: {b['status']}" + (f", through {b['through']}, {len(b['positions'])} positions"
                                     if b["status"] == "running" else "")
          + f", {time.time() - began:.0f} s")
    return 0


if __name__ == "__main__":
    sys.exit(main())
