"""The four reruns of wave 2 (docs/research/next-level/prereg/reruns_wave2.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reruns_wave2/run.py --check       # everything on made-up prices
    <python> scripts/nl/tests_reruns_wave2/run.py --coverage    # real data, counts only, no rule
    <python> scripts/nl/tests_reruns_wave2/run.py --probe       # look-ahead probe on real data
    <python> scripts/nl/tests_reruns_wave2/run.py [--only ID,ID]   # the run; needs the frozen file

Paths: A the record as saved; B the old data executed again today; C the new data, with the three
delisting tables. The two earnings books have one more, S: the old data with every reused ticker cut
where the first company ended, nothing else changed. S minus B is the fault alone.

Statistics, reading and holdings counts are wave 1's functions. Daily paths, holdings and
``summary.json`` go to ``<store>/nl_results/reruns_wave2/`` (never in git); ``result.json``
(statistics and counts only) to ``docs/research/next-level/results/``.
"""

from __future__ import annotations

import argparse
import dataclasses
import gc
import glob
import hashlib
import json
import sys
import time
from collections.abc import Callable
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT / "scripts", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import pandas as pd  # noqa: E402
from bench import (  # noqa: E402
    engine,
    guard,
    prereg,
    probes,
    reader,
    registry,
    rehearse,
    series,
)
from bench import events as bench_events  # noqa: E402
from tests_earn_reaction import data as base  # noqa: E402
from tests_earn_reaction import rule as earn_rule  # noqa: E402
from tests_pre_announce import rule as pre_rule  # noqa: E402
from tests_reruns_wave1 import data as wave1  # noqa: E402
from tests_reruns_wave1 import rules as wave1_rules  # noqa: E402
from tests_reruns_wave1 import run as wave1_run  # noqa: E402

from quantdesk import data_version, store, us_panel  # noqa: E402
from quantdesk.validation import json_safe  # noqa: E402
from tests_reruns_wave2 import events, sectors, toy  # noqa: E402

ID = "reruns_wave2"
CONFIG = sectors.CONFIG
RERUNS = CONFIG["reruns"]
HEADLINE = wave1_run.HEADLINE
C_PATHS = wave1_run.C_PATHS
CODE = ("scripts/nl/tests_reruns_wave2", "config/research/reruns_wave2.yaml",
        "scripts/nl/tests_reruns_wave1", "config/research/reruns_wave1.yaml",
        "scripts/research_sector_relative.py", "scripts/corrections/sector_relative.py",
        "scripts/research_meanrev.py", "config/research/sector_relative.yaml",
        "config/strategies.yaml", "scripts/nl/tests_earn_reaction", "scripts/nl/tests_pre_announce",
        "config/research/earn_reaction.yaml", "config/research/pre_announce.yaml",
        "scripts/nl/bench", "quantdesk", "config/us_panel.yaml",
        "history/snapshots/local-2026-12-22/sector_rel_resid_mom",
        "history/snapshots/local-2026-12-22/sector_rel_high_leaders")
LISTS = ["label", "ticker", "date", "known_from", "cik", "sector", "sector_basis"]


@dataclasses.dataclass
class World:
    """What is read besides the parents' own data: wave 1's sources, the quarterly lists and the
    parents' records. ``sector_inputs(end)`` gives ``(old dict, pieces, sector names)``."""

    src: wave1.Sources
    lists: pd.DataFrame
    sector_inputs: Callable
    record: Callable                      # (rid, name of the reading) -> path A
    market: str = "SPY"


def load_world() -> World:
    src = wave1.load_sources()
    c = wave1.CONFIG["panel"]
    opens = us_panel.load(c["universes"], c["start"], CONFIG["end"], 0, fields=("open",),
                          verify=False)
    src = dataclasses.replace(src, panel=dataclasses.replace(src.panel, more=opens.more))
    lists = pd.read_parquet(store.root() / "ext" / "us_smid_universe" / "clean"
                            / "membership.parquet", columns=LISTS)

    def sector_inputs(end):
        return (sectors.old_dict(end), wave1_rules.pieces_as_resolved(src.raw["sp500"]),
                sectors.store_sectors()[0])

    return World(src, lists, sector_inputs, saved_record)


def saved_record(rid: str, cell) -> pd.DataFrame:
    """Path A. Sector rules: the committed daily file. Earnings books: the saved locked paths."""
    one = RERUNS[rid]
    if one["kind"] == "sector":
        return sectors.record_daily(one["parent"])
    saved = pd.read_parquet(store.root() / "nl_results" / one["parent"]
                            / "locked_cells_daily.parquet")
    return saved[cell_name(one["kind"], cell)]


def cell_name(kind: str, cell) -> str:
    key = "hold" if kind == "earn_reaction" else "conc_years"
    return "average" if cell == "average" else engine.combo_key({key: cell})


def parents() -> dict:
    """The frozen files of the two bench parents (grid, costs, cash)."""
    return {name: prereg.load(name) for name in ("earn_reaction", "pre_announce")}


def register_info(rid: str, team: str, path: str, table: str, **more) -> engine.RunInfo:
    return engine.RunInfo(
        team=team, candidate=ID, hypothesis_id=rid, purpose="robustness",
        params={"parent": RERUNS[rid]["parent"], "path": path, "delisting": table, **more})


# ------------------------------------------------------------------------- the sector-relative two
def sector_combine(world: World, end) -> dict:
    """Old and new dict, the added names and the counts: wave 1's steps for the S&P 500."""
    old, pieces, names = world.sector_inputs(end)
    days = world.src.panel.price.index
    closes = old["prices"][old["extra"]["member"].columns].reindex(days)
    gaps = wave1.find_gaps(world.src.raw["sp500"], pieces, closes)
    table = wave1.identify(gaps, world.src, "sp500")
    new, added = sectors.add_companies(old, table, world.src, world.lists, names)
    return {"old": old, "new": new, "names": added, "table": table, "sector_names": names,
            "coverage": {**wave1.coverage(gaps, table, world.src, days),
                         "sectors": sectors.sector_counts(new, added, names) if added else {}}}


def run_sector(rid: str, world: World, open_panel: Callable, team: str, keep=None,
               again: bool = True) -> dict:
    """A, B and C of one sector rule. ``again``: also what the yearly choice would be if it were
    made again on each panel, by the parent's own walk-forward."""
    one, start = RERUNS[rid], pd.Timestamp(RERUNS[rid]["first_return_day"])
    code, cand, sid = sectors.parent(), one["candidate"], one["parent"]
    spec = code.CFG["candidates"][cand]
    made = sector_combine(world, CONFIG["end"])
    choices = sectors.record_choices(sid)
    costs = engine.Costs(bps=float(code.CFG["cost_bps"]),
                         borrow_bps=float(code.CFG["borrow_bps_year"]))
    switch = float(code.CFG["validation"]["switch_cost_bps"])
    panels = {k: open_panel(k, made[k]) for k in ("old", "new")}
    orders: dict = {}

    def run(side: str, path: str, table: str, delisting: dict, picks: list):
        panel = panels[side]
        used = {sectors.key_of(p): p for a, b, p in picks
                if b >= panel.eval_start and a <= panel.eval_end}
        results = {}
        for key, p in used.items():
            if (side, key) not in orders:
                orders[side, key] = sectors.weights(panel, cand, {**spec["fixed"], **p},
                                                    world.market)
            results[key] = engine.run_weights(
                panel, orders[side, key], costs, cash="tbill", lag=1, missing="hold",
                delisting=delisting, info=register_info(rid, team, path, table, **p))
        out = sectors.stitch(results, picks, switch)
        if keep is not None:
            keep(path, out)
        return out

    done = {"B": run("old", "B", "parent", {"*": 0.0}, choices)}
    held = {}
    for path, table in C_PATHS.items():
        ends, why = wave1.delistings(made["new"], made["names"], world.src, table, 0.0)
        done[path] = run("new", path, table, ends, choices)
        held[path] = wave1_run.new_names(done[path], made["names"], why,
                                         wave1.accepted(made["table"]), set(), start)
    yearly = {}
    if again:
        for side, panel in panels.items():
            now = sectors.choices_again(panel, cand, sid, world.market)
            picks = [(a, b, now.get(a.year, p)) for a, b, p in choices[:-1]] + [choices[-1]]
            yearly[side] = [{"year": a.year, "record": p, "now": q} for (a, _, p), (_, _, q)
                            in zip(choices, picks, strict=True) if p != q]
        if any(x["year"] >= start.year for x in yearly["new"]):      # picks: those of "new"
            ends, _ = wave1.delistings(made["new"], made["names"], world.src, HEADLINE, 0.0)
            done["C_chosen_again"] = run("new", "C_chosen_again", HEADLINE, ends, picks)
    old = panels["old"]
    paths = {k: v.daily.loc[start:] for k, v in done.items()}
    paths["A"] = world.record(rid, None).loc[start:old.eval_end]
    same_days(rid, paths)
    bench = old.prices[world.market].pct_change(fill_method=None)
    drift, gap = wave1_run.paired(paths["B"], paths["A"]), wave1_run.paired(paths["C"], paths["B"])
    return {"parent": sid, "window": [str(start.date()), str(old.eval_end.date())],
            "coverage": made["coverage"],
            "paths": {k: wave1_run.figures(v, bench) for k, v in paths.items()},
            "code_and_correction_drift": drift, "data_effect": gap,
            "data_effect_other_delisting": {
                k: wave1_run.paired(paths[k], paths["B"]) for k in paths
                if k not in ("A", "B", "C")},
            "yearly_choices_that_change": yearly, "new_names": held,
            "reading": wave1_run.reading(gap, held["C"]["added_names"]["names"],
                                         drift["points_a_year"]["difference"])}


def same_days(rid: str, paths: dict) -> None:
    first = next(iter(paths.values())).index
    if not all(p.index.equals(first) for p in paths.values()):
        raise ValueError(f"{rid}: the paths cover different days")


# --------------------------------------------------------------------------- the two earnings books
def event_combine(rid: str, world: World) -> dict:
    """The dicts of B and C, the mapping and its counts. No rule is run."""
    one = RERUNS[rid]
    old = events.without_factors(base.build(one["history"], one["end"]))
    gaps = events.reused(old)
    pairs, labels = events.identify(old["extra"]["events"], old, world.src, world.lists)
    new = events.with_panel(old, labels, world.src, HEADLINE, CONFIG["events"]["keep_from"])
    return {"old": old, "new": new, "gaps": gaps, "pairs": pairs, "labels": labels,
            "coverage": events.coverage(old, labels, pairs, gaps, new, world.src,
                                        one["first_return_day"])}


def split_dict(rid: str, gaps: pd.DataFrame) -> dict:
    """The dict of path S (built apart, so that it need not be in memory with the two others)."""
    one = RERUNS[rid]
    return events.without_factors(events.build_split(one["history"], one["end"], gaps))


class EventBook:
    """One parent's book on one panel. The decisions do not depend on the delisting table, so they
    are made once."""

    def __init__(self, rid: str, panel, pre, team: str):
        self.rid, self.kind, self.panel, self.pre, self.team = (
            rid, RERUNS[rid]["kind"], panel, pre, team)
        self.costs = engine.Costs(**pre.costs)
        if self.kind == "earn_reaction":
            self.table = earn_rule.qualify(earn_rule.features(panel))
        else:
            self.table = pre_rule.schedule(panel)

    def run(self, path: str, table: str, delisting: dict) -> dict:
        """The cells and their average, as the parent's ``report.run_books`` runs them."""
        panel, pre = self.panel, self.pre
        cells, results = [], []
        for cell in pre.grid["hold" if self.kind == "earn_reaction" else "conc_years"]:
            if self.kind == "earn_reaction":
                info = register_info(self.rid, self.team, path, table, hold=cell)
                offered = earn_rule.orders(self.table, panel.prices.index, cell)
                taken, _ = earn_rule.take(panel, offered, self.costs, cash=pre.cash,
                                          delisting=delisting)
                ohlc = dict.fromkeys(("open", "high", "low", "close"), panel.prices)
                got = bench_events.run_events(
                    panel, taken, self.costs, cash=pre.cash, ohlc=ohlc,
                    max_positions=earn_rule.SLOTS,
                    max_gross=earn_rule.CONFIG["book"]["max_gross"], missing="hold",
                    delisting=delisting, info=info)
                cells.append({"hold": cell})
            else:
                info = register_info(self.rid, self.team, path, table, conc_years=cell)
                frame = pre_rule.weights(self.table, panel.prices.index, cell)
                got = engine.run_weights(panel, frame, self.costs, cash=pre.cash, lag=1,
                                         missing="hold", delisting=delisting, info=info)
                cells.append({"conc_years": cell})
            got.held = got.held.loc[:, (got.held != 0).any()]
            results.append(got)
        daily = sum(r.daily for r in results) / len(results)
        daily["rf"] = results[0].daily["rf"]
        out = {engine.combo_key(c): r for c, r in zip(cells, results, strict=True)}
        return {**out, "average": average_of(results, daily)}

    def baseline(self, path: str, table: str, books: dict, delisting: dict) -> dict:
        """The parent's decisive comparison: equal weight of its members at each cell's
        exposure, no cost. One registry row per cell."""
        if self.kind == "earn_reaction":
            ret = earn_rule.universe(self.panel, "mid", delisting)["ret"]
        else:
            ret = pre_rule.baseline(self.panel, self.table, delisting)["ret"]
        out = {}
        for name, got in books.items():
            if name == "average":
                continue
            daily = earn_rule.at_exposure(ret, got.daily["exposure"], self.panel.rf)
            out[name] = series.run_series(
                self.panel, daily, exposure=got.daily["exposure"], lag=1, cash=self.pre.cash,
                basis="total", info=register_info(self.rid, self.team, path, table,
                                                  book="equal weight at the book's exposure",
                                                  **json.loads(name)),
                note="no cost charged").daily["net"]
        return {**out, "average": sum(out.values()) / len(out)}


def sum_frames(frames: list[pd.DataFrame]) -> pd.DataFrame:
    columns = sorted(set().union(*(f.columns for f in frames)))
    return sum(f.reindex(columns=columns, fill_value=0.0) for f in frames)


def average_of(results: list, daily: pd.DataFrame) -> engine.Result:
    """N equal sub-accounts (the engine's own average, on frames without the unused columns)."""
    r = results[0]
    return engine.Result(daily=daily, held=sum_frames([x.held for x in results]) / len(results),
                         contributions=r.contributions, diagnostics=r.diagnostics, info=r.info,
                         dataset=r.dataset, ppy=r.ppy)


def run_event_book(rid: str, world: World, open_panel: Callable, pres: dict, team: str,
                   keep=None) -> dict:
    """A, B, S and C of one earnings book, its readings and the count of faulty positions."""
    one, pre = RERUNS[rid], pres[RERUNS[rid]["kind"]]
    made = event_combine(rid, world)
    start = pd.Timestamp(one["first_return_day"])
    done, equal, touched, added = {}, {}, {}, {}
    for path, side in (("B", "old"), ("C", "new"), ("S", "split")):
        values = split_dict(rid, made["gaps"]) if side == "split" else made.pop(side)
        panel = open_panel(side, values)
        book = EventBook(rid, panel, pre, team)
        rules = earn_rule.delisting_map(values["extra"]["delisting"])
        table = HEADLINE if path == "C" else "parent"
        done[path] = book.run(path, table, rules)
        equal[path] = book.baseline(path, table, done[path], rules)
        touched[path] = {cell: events.faulty(
            got, values, made["gaps"], None if path == "S" else made["labels"], world.src, start)
            for cell, got in done[path].items() if cell != "average"}
        if path == "C":
            for name, table in C_PATHS.items():
                if name == "C":
                    continue
                paid = world.src.panel.delisting(table)
                other = {c: float(paid[c[:-len(events.SUFFIX)]]) if c.endswith(events.SUFFIX)
                         else v for c, v in rules.items()}
                done[name] = book.run(name, table, other)
            columns = [c for c in values["prices"].columns if c.endswith(events.SUFFIX)]
            added = {cell: wave1_rules.held_names(got.held.loc[start:], columns)
                     for cell, got in done["C"].items()}
            bench = panel.prices[earn_rule.INDEX].pct_change(fill_method=None)
            last = panel.eval_end
        del panel, book, values
        gc.collect()
    if keep is not None:
        for path, books in done.items():
            keep(path, books["average"])
    out = {"parent": one["parent"], "window": [str(start.date()), str(last.date())],
           "coverage": made["coverage"], "faulty_positions": touched, "readings": {}}
    for r in one["readings"]:
        a, name = pd.Timestamp(r["start"]), cell_name(one["kind"], r["cell"])
        paths = {k: v[name].daily.loc[a:] for k, v in done.items()}
        paths["A"] = world.record(rid, r["cell"]).loc[a:last]
        same_days(rid, paths)
        drift = wave1_run.paired(paths["B"], paths["A"])
        gap, fault = (wave1_run.paired(paths[k], paths["B"]) for k in ("C", "S"))
        words = wave1_run.reading(gap, added[name]["names"], drift["points_a_year"]["difference"])
        words.pop("claim_missing_names_flattered")
        moved = abs(fault["points_a_year"]["difference"])
        out["readings"][r["name"]] = {
            "cell": name, "start": r["start"],
            "paths": {k: wave1_run.figures(v, bench) for k, v in paths.items()},
            "lead_over_equal_weight_a_year": {
                k: float((paths[k]["net"] - equal[k][name].loc[a:]).mean() * 252)
                for k in equal},
            "code_and_correction_drift": drift, "data_effect": gap, "fault_alone": fault,
            "data_effect_other_delisting": {k: wave1_run.paired(paths[k], paths["B"])
                                            for k in C_PATHS if k != "C"},
            "panel_series_held": added[name],
            "reading": {**words, "fault_at_most_half_a_point":
                        bool(moved <= CONFIG["events"]["fault_limit"])}}
    return out


# ---------------------------------------------------------------------------------- one rerun
def run_rerun(rid: str, world: World, open_panel: Callable, pres: dict, team: str, keep=None,
              again: bool = True) -> dict:
    if RERUNS[rid]["kind"] == "sector":
        return run_sector(rid, world, open_panel, team, keep, again)
    return run_event_book(rid, world, open_panel, pres, team, keep)


def headline(one: dict) -> dict:
    return one if "reading" in one else next(iter(one["readings"].values()))


def check(only: list[str], again: bool = True) -> tuple[dict, pd.DataFrame]:
    """The whole run on made-up prices under the real rules of a side read; rows go to a throw-away
    folder. Reads the pre-registration, the parents' rule files and the committed yearly choices,
    no price, no store."""
    pre, pres = prereg.load(ID), parents()
    sides = {s.name: s for s in pre.side_reads}
    out = {}
    with rehearse._throw_away_root(ID):
        for rid in only:
            def open_panel(side, values, rid=rid):
                s = sides[f"{rid}_{side}"]
                return guard._build(pre, values, kind="side", dataset=s.dataset, start=s.start,
                                    end=s.end, ppy=s.ppy)

            with toy.world(rid) as world:
                out[rid] = run_rerun(rid, world, open_panel, pres, "rehearsal", again=again)
        rows = registry.read()
    if set(rows["purpose"]) != {"robustness"} or set(rows["candidate"]) != {ID}:
        raise RuntimeError("the rehearsal wrote rows with a wrong purpose or id")
    return out, rows


# ---------------------------------------------------------------------------------- the probe
def signals(rid: str, pres: dict, market: str) -> list[tuple[str, Callable, dict]]:
    """(name, function, parameters) of every decision of a rerun, for the probe."""
    one = RERUNS[rid]
    if one["kind"] == "sector":
        fixed = sectors.parent().CFG["candidates"][one["candidate"]]["fixed"]
        start = pd.Timestamp(one["first_return_day"])
        used = {sectors.key_of(p): p for _, b, p in sectors.record_choices(one["parent"])
                if b >= start}
        return [(k, sectors.weights, {"cand": one["candidate"], "params": {**fixed, **p},
                                      "market": market}) for k, p in used.items()]
    if one["kind"] == "earn_reaction":
        return [("qualified", earn_rule.signal, {"what": "qualified"})]
    return [("schedule and books", pre_rule.signal, {})]


def probe_panel(panel, rid: str, pres: dict, market: str, cuts: int) -> list[dict]:
    """Change everything after a day and see whether earlier decisions move. Weights only."""
    out = []
    for name, signal, params in signals(rid, pres, market):
        got = probes.lookahead(signal, panel, params, cuts=cuts, seed=0)
        out.append({"rerun": rid, "signal": name, "ok": got.ok, "message": got.message()})
    return out


def new_dict(rid: str, world: World) -> dict:
    if RERUNS[rid]["kind"] == "sector":
        return sector_combine(world, CONFIG["end"])["new"]
    return event_combine(rid, world)["new"]


# ----------------------------------------------------------------------------------- the store
def file_digest(pattern: str) -> str:
    """First 16 digits of the SHA-256 of a file of the store, or of names and digests of several."""
    if "*" not in pattern:
        with (store.root() / pattern).open("rb") as f:
            return hashlib.file_digest(f, "sha256").hexdigest()[:16]
    whole = hashlib.sha256()
    for path in sorted(glob.glob(str(store.root() / pattern))):
        with open(path, "rb") as f:
            whole.update(f"{Path(path).name}\0{hashlib.file_digest(f, 'sha256').hexdigest()}\n"
                         .encode())
    return whole.hexdigest()[:16]


def require_data() -> dict:
    """Stop unless the store holds exactly the versions and files of the config."""
    out = {n: data_version.require(code).code for n, code in CONFIG["data_versions"].items()}
    for pattern, want in CONFIG["pinned_files"].items():
        got = file_digest(pattern)
        if got != want:
            raise data_version.DataChanged(f"{pattern}: {got}, the config names {want}")
        out[pattern] = got
    return out


def codes_missing(pre) -> list[str]:
    """Versions and digests of the config that the dataset texts of the side reads do not name."""
    text = " ".join(s.dataset for s in pre.side_reads)
    return [c for c in (*CONFIG["data_versions"].values(), *CONFIG["pinned_files"].values())
            if c not in text]


def private_dir() -> Path:
    return store.root() / "nl_results" / ID


def saver(rid: str) -> Callable:
    folder = private_dir() / rid
    folder.mkdir(parents=True, exist_ok=True)

    def keep(path, result):
        result.daily.to_parquet(folder / f"{path}_daily.parquet")
        used = result.held.columns[(result.held != 0).any()]
        result.held[used].astype("float32").to_parquet(folder / f"{path}_held.parquet")

    return keep


def coverage_report(only: list[str]) -> dict:
    """Counts on the real data. No order, no return, no cut-off of a signal."""
    world, out = load_world(), {}
    combined = None
    for rid in only:
        if RERUNS[rid]["kind"] == "sector":
            if combined is None:
                made = sector_combine(world, CONFIG["end"])
                combined = {**made["coverage"],
                            "eligibility_as_the_parents_loader": sectors.same_as_parent(
                                made["old"]),
                            "sector_schemes": sectors.scheme_agreement(
                                made["old"], world.src, world.lists, made["sector_names"]),
                            "twins": wave1.twins(made["new"], made["names"])}
            out[rid] = combined
            continue
        made = event_combine(rid, world)
        start = RERUNS[rid]["first_return_day"]
        counts = events.eligible_counts({k: made.pop(k) for k in ("old", "new")}, start)
        counts |= events.eligible_counts({"split": split_dict(rid, made["gaps"])}, start)
        out[rid] = {**made["coverage"], "eligible_releases": counts}
    return out


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up prices, end to end")
    parser.add_argument("--coverage", action="store_true", help="real data, counts only")
    parser.add_argument("--probe", action="store_true", help="look-ahead probe on real data")
    parser.add_argument("--only", default=",".join(RERUNS), help="comma list of rerun ids")
    parser.add_argument("--team", default=ID)
    parser.add_argument("--cuts", type=int, default=6)
    parser.add_argument("--overwrite", action="store_true", help="replace an earlier result")
    a = parser.parse_args(argv)
    only = a.only.split(",")
    if set(only) - set(RERUNS):
        parser.error(f"--only takes {', '.join(RERUNS)}")
    began = time.time()
    if a.check:
        out, rows = check(only)
        for rid, one in out.items():
            print(f"{rid}: {headline(one)['reading']['reading']} (made-up prices)")
        print(f"--check ok: {len(rows)} registry rows in the rehearsal, "
              f"{time.time() - began:.0f} s")
        return out
    versions = require_data()
    if a.coverage:
        out = coverage_report(only)
        print(json.dumps(json_safe(out), indent=1, default=str))
        return out

    pre, frozen = prereg.require_frozen(ID)
    target = registry.research_dir() / "results" / ID / "result.json"
    state = reader.code_state(CODE)
    problems = [f"uncommitted code: {', '.join(state['uncommitted'])}"] * bool(state["uncommitted"])
    problems += [f"the pre-registration does not name {c}" for c in codes_missing(pre)]
    if target.exists() and not a.overwrite and not a.probe:
        problems.append("result.json exists (--overwrite replaces it and adds registry rows)")
    if problems:
        raise SystemExit("nothing was run:\n  " + "\n  ".join(problems))
    check(only)
    print(f"rehearsal ok ({time.time() - began:.0f} s)")

    pres, world, results = parents(), load_world(), {}
    for rid in only:
        def open_panel(side, values, rid=rid):
            return guard.side_panel(ID, f"{rid}_{side}", lambda start, end: values)

        if a.probe:
            panel = open_panel("new", new_dict(rid, world))
            results[rid] = probe_panel(panel, rid, pres, world.market, a.cuts)
            print("\n".join(f"{p['rerun']} {p['signal']}: {p['message']}" for p in results[rid]))
            continue
        results[rid] = run_rerun(rid, world, open_panel, pres, a.team, saver(rid))
        partial = {"id": ID, "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"],
                   "code": state, "data_versions": versions, "reruns": results}
        reader.write_json(private_dir() / "summary.json", json_safe(partial))
        print(f"{rid}: {headline(results[rid])['reading']['reading']} "
              f"({time.time() - began:.0f} s)")
    if not a.probe:
        reader.write_json(target, json_safe(partial))
        print(f"numbers: {target}\ndaily paths: {private_dir()}")
    return results


if __name__ == "__main__":
    main()
