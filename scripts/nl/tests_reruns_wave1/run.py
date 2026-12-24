"""The four reruns of wave 1 (docs/research/next-level/prereg/reruns_wave1.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    <python> scripts/nl/tests_reruns_wave1/run.py --check       # everything on made-up prices
    <python> scripts/nl/tests_reruns_wave1/run.py --coverage    # real data, counts only, no rule
    <python> scripts/nl/tests_reruns_wave1/run.py --probe       # look-ahead probe on real data
    <python> scripts/nl/tests_reruns_wave1/run.py [--only ID,ID]   # the run; needs the frozen file

Paths: A the record as saved; B the old data executed again today; C the old data plus the members
that only us_panel prices, with the three delisting tables. ``ndx_leaders_d1`` has one more, B0: B
from the parent's own first day, which is what A is compared with. B, B0 and C go through the bench
engine and write registry rows; so does the old simulator's path A of the two rotation books.

Daily paths, holdings and ``summary.json`` go to ``<store>/nl_results/reruns_wave1/`` (never in
git); ``result.json`` (statistics and counts only) to ``docs/research/next-level/results/``.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from bench import engine, guard, prereg, probes, reader, registry, rehearse, stats  # noqa: E402

from quantdesk import data_version, store  # noqa: E402
from quantdesk.validation import json_safe  # noqa: E402
from tests_reruns_wave1 import data, rules, toy  # noqa: E402

ID = "reruns_wave1"
CONFIG = data.CONFIG
RERUNS = CONFIG["reruns"]
READING = CONFIG["reading"]
HEADLINE = CONFIG["delisting"]["headline"]
C_PATHS = {"C": HEADLINE} | {f"C_{t}": t for t in CONFIG["delisting"]["beside"]}
CODE = ("scripts/nl/tests_reruns_wave1", "config/research/reruns_wave1.yaml",
        "config/research/mom_div.yaml", "config/research/ndx_leaders.yaml",
        "config/research/momentum_rotation.yaml", "scripts/nl/bench", "scripts/nl/tests_mom_div",
        "scripts/nl/tests_ndx_leaders", "scripts/corrections/rotation.py",
        "scripts/research_momentum_rotation.py", "quantdesk", "config/us_panel.yaml")


@dataclass
class Inputs:
    """One rerun's data. ``base``: ``old`` without what the new path replaces. ``record``: gives
    path A and a note. ``known``: labels that ``old`` priced from another set than the store."""

    old: dict
    base: dict
    pieces: pd.DataFrame
    record: Callable[[], tuple[pd.DataFrame, dict]]
    bench: str
    drop_labels: tuple = ()
    known: set = field(default_factory=set)


# --------------------------------------------------------------------------------- the inputs
def load_inputs(rid: str, src: data.Sources, end=CONFIG["end"]) -> Inputs:
    """The parent's own loader, unchanged. Runs no rule."""
    one = RERUNS[rid]
    index, kind, bench = one["index"], one["kind"], one["benchmark"]
    if kind == "rotation":
        old = rules.rotation_dict(one["parent"], end)
        return Inputs(old, old, rules.pieces_as_resolved(src.raw[index]), lambda:
                      rules.rotation_record(one["parent"], end, CONFIG["old_corrections_commit"]),
                      bench)
    from tests_ndx_leaders import stock_join

    pieces = stock_join.interval_pieces(index)
    if kind == "mom_div":
        from tests_mom_div import stockpanel

        old = stockpanel.fetch(None, end)
        return Inputs(old, old, pieces, lambda: (rules.saved_daily(kind), {}), bench)
    from tests_ndx_leaders import data as ndx

    old = ndx.fetch_ndx(None, end)
    replaced = [c for c in old["prices"].columns if stock_join.SUFFIX in c]
    table = stock_join.identity_table(index)
    known = {r.label for r in src.raw[index].itertuples()
             if f"{stock_join.symbol_for(table, r.label, r.start, r.end)}{stock_join.SUFFIX}"
             in replaced}
    return Inputs(old, data.without_columns(old, replaced), pieces,
                  lambda: (rules.saved_daily(kind), {}), bench, tuple(ndx.SECOND_CLASSES), known)


def combine(rid: str, got: Inputs, src: data.Sources) -> dict:
    """The new data dict, its added names, the identity table and the counts."""
    index = RERUNS[rid]["index"]
    days = src.panel.price.index
    closes = got.base["prices"][got.base["extra"]["member"].columns].reindex(days)
    gaps = data.find_gaps(src.raw[index], got.pieces, closes, got.drop_labels)
    table = data.identify(gaps, src, index)
    new, names = data.add_names(got.base, table, src)
    return {"new": new, "names": names, "table": table,
            "coverage": data.coverage(gaps, table, src, days)}


# ----------------------------------------------------------------------------------- the rules
def parents() -> dict:
    """The frozen files of the two bench parents (grid, costs, cash)."""
    return {name: prereg.load(name) for name in ("mom_div", "ndx_leaders")}


def signals(rid: str, bench: str, pres: dict) -> list[tuple[str, Callable, dict]]:
    """(name, function, parameters) of every weights function of a rerun, for the probe."""
    one = RERUNS[rid]
    if one["kind"] == "rotation":
        return [("book", rules.rotation_weights, {"parent": one["parent"], "benchmark": bench})]
    if one["kind"] == "mom_div":
        from bench import validate
        from tests_mom_div import books, mom_signal

        return [*((f"cell {c}", mom_signal.mom_weights, c)
                  for c in validate.grid_cells(pres["mom_div"].grid)),
                ("equal weight", books.ew_weights, {})]
    from tests_ndx_leaders import rule

    return [(f"session {s}", rule.signal, {"session": s, "first_fill": one["first_fill"],
                                           "bench": bench}) for s in rule.FORMS["four_tranche"]]


class Books:
    """Runs one rerun's headline book on a panel. Orders do not depend on the delisting table, so
    they are computed once per panel."""

    def __init__(self, rid: str, bench: str, pres: dict, team: str):
        self.rid, self.one, self.bench = rid, RERUNS[rid], bench
        self.pres, self.team, self._orders = pres, team, []

    def info(self, path: str, table: str, **more) -> engine.RunInfo:
        note = more.pop("note", "")
        return engine.RunInfo(
            team=self.team, candidate=ID, hypothesis_id=self.rid, purpose="robustness",
            params={"parent": self.one["parent"], "path": path, "delisting": table, **more},
            note=note)

    def orders(self, panel, key, make):
        for seen, name, orders in self._orders:
            if seen is panel and name == key:
                return orders
        self._orders.append((panel, key, make()))
        return self._orders[-1][2]

    def run(self, panel, path: str, table: str, delisting: dict, first_fill=None):
        info = None if panel.kind == "synthetic" else self.info(path, table)
        kind = self.one["kind"]
        run = dict(cash="tbill", lag=1, missing="hold", delisting=delisting)
        if kind == "rotation":
            cfg = rules.rotation_rule(self.one["parent"])[0]
            weights = self.orders(panel, "book", lambda: rules.rotation_weights(
                panel, self.one["parent"], self.bench))
            return engine.run_weights(panel, weights, engine.Costs(bps=float(cfg["cost_bps"])),
                                      info=info, **run)
        pre = self.pres[kind]
        if kind == "mom_div":
            from tests_mom_div import mom_signal

            def cell(panel, signal, n):
                return self.orders(panel, (signal, n),
                                   lambda: mom_signal.mom_weights(panel, signal, n))

            return engine.run_grid(panel, cell, pre.grid, engine.Costs(**pre.costs), info=info,
                                   **{**run, "cash": pre.cash}).average
        from tests_ndx_leaders import report, rule

        spec = report.Spec(self.rid, self.bench, first_fill or self.one["first_fill"])

        def make_info(hypothesis, params, purpose, note=""):
            return None if info is None else self.info(path, table, book=hypothesis, **params,
                                                       note=note)

        return report.run_forms(
            panel, rule.market_of(panel, self.bench), spec, kind="board",
            costs=report.costs_of(pre.costs, spec), cash=pre.cash, make_info=make_info,
            purpose="robustness", delisting=delisting).average

    def equal_weight(self, panel, path: str, table: str, delisting: dict):
        """mom_div's other benchmark: all eligible names, no cost, as the parent ran it."""
        from tests_mom_div import books

        info = None if panel.kind == "synthetic" else self.info(path, table, book="equal_weight")
        return engine.run_weights(panel, books.ew_weights(panel), engine.Costs(bps=0.0),
                                  cash="tbill", info=info, missing="hold", delisting=delisting)


# --------------------------------------------------------------------------------- statistics
def figures(daily: pd.DataFrame, bench: pd.Series) -> dict:
    """One path on its window: net of costs, against T-bills and against the benchmark fund."""
    net, excess = daily["net"], daily["excess"]
    b = bench.reindex(net.index)
    if b.isna().any() or net.isna().any():
        raise ValueError("a day of the window has no return")
    boot = dict(n_boot=READING["sharpe_boot"], seed=READING["seed"])
    s, ir = stats.bootstrap_sharpe(excess, **boot), stats.bootstrap_sharpe(net - b, **boot)

    def growth(x):
        return float(np.prod(1 + x.to_numpy()) ** (252 / len(x)) - 1)

    return {"first": str(net.index[0].date()), "last": str(net.index[-1].date()), "days": len(net),
            "return_a_year": growth(net), "mean_a_year": float(net.mean() * 252),
            "excess_sharpe": s["sharpe"], "excess_sharpe_interval": [s["lo"], s["hi"]],
            "volatility": float(excess.std(ddof=1) * np.sqrt(252)),
            "max_drawdown": stats.drawdown(net)["depth"],
            "benchmark_return_a_year": growth(b),
            "lead_a_year": float((net - b).mean() * 252),
            "information_ratio": ir["sharpe"], "information_ratio_interval": [ir["lo"], ir["hi"]],
            **({"turnover_a_year": float(daily["turnover"].mean() * 252)}
               if "turnover" in daily else {})}


def paired(new: pd.DataFrame, old: pd.DataFrame) -> dict:
    """``new`` minus ``old`` on the same days. Whole calendar months are drawn with replacement,
    the same months for both paths: 95% percentile interval of the yearly difference of the mean
    net return and of the excess Sharpe ratio."""
    if not new.index.equals(old.index):
        raise ValueError("the two paths cover different days")
    month = new.index.to_period("M")
    x, y = new["excess"], old["excess"]
    t = pd.DataFrame({"n": 1.0, "d": new["net"] - old["net"], "x": x, "xx": x**2, "y": y,
                      "yy": y**2}).groupby(month).sum().to_numpy()

    def of(sums):
        n, d, sx, sxx, sy, syy = np.moveaxis(sums, -1, 0)

        def sharpe(s, ss):
            var = (ss - s * s / n) / (n - 1)
            return s / n / np.sqrt(var) * np.sqrt(252)

        with np.errstate(invalid="ignore", divide="ignore"):
            return d / n * 252, sharpe(sx, sxx) - sharpe(sy, syy)

    rng = np.random.default_rng(READING["seed"])
    draws = of(np.stack([t[rng.integers(0, len(t), len(t))].sum(axis=0)
                         for _ in range(READING["n_boot"])]))
    differ = (new["net"] - old["net"]).abs() > 1e-12
    out = {"months": len(t), "days_that_differ": int(differ.sum())}
    for name, point, all_ in zip(("points_a_year", "sharpe"), of(t.sum(axis=0)), draws,
                                 strict=True):
        lo, hi = np.nanquantile(all_, [0.025, 0.975])
        out[name] = {"difference": float(point), "lo": float(lo), "hi": float(hi)}
    return out


def reading(gap: dict, names_held: int, drift: float | None) -> dict:
    """The words fixed in the pre-registration for C minus B."""
    p, s = gap["points_a_year"], gap["sharpe"]["difference"]
    limit = READING["points_a_year"]
    if not names_held:
        word = "not tested: no added name was ever held"
    elif p["difference"] <= -limit and s <= -READING["sharpe"]:
        word = "flattered"
    elif p["difference"] >= limit and s >= READING["sharpe"]:
        word = "better"
    else:
        word = "unchanged"
    shown = p["hi"] < 0 if word == "flattered" else p["lo"] > 0 if word == "better" else None
    claim = ("supported" if shown else "not shown, only consistent") if word == "flattered" \
        else "not tested" if not names_held else "falsified for this record"
    return {"reading": word, "beyond_chance": shown, "claim_missing_names_flattered": claim,
            "drift_to_explain_first": drift is not None
            and not abs(drift) <= READING["drift_points_a_year"]}


def in_window(rid: str, result) -> pd.DataFrame:
    return result.daily.loc[pd.Timestamp(RERUNS[rid]["first_return_day"]):]


def new_names(result, names: dict, why: dict, table: pd.DataFrame, known: set, start) -> dict:
    """How far the added companies reached the book: names, spells, ends while held."""
    held = result.held.loc[start:]
    label = dict(zip(table["panel_label"], table["label"], strict=True))
    lacked = [c for c, k in names.items() if label.get(k) not in known]
    ended = {(d["date"], d["instrument"]) for d in result.diagnostics["delistings"]
             if pd.Timestamp(d["date"]) >= start}
    reasons = pd.Series([why.get(i, "store series") for _, i in ended], dtype=object)
    return {"added_names": rules.held_names(held, list(names)),
            "of_these_without_any_old_price": rules.held_names(held, lacked),
            "ends_while_held": len(ended),
            "of_these_added_names": sum(i in names for _, i in ended),
            "ends_by_reason": {str(k): int(v) for k, v in reasons.value_counts().items()}}


# ---------------------------------------------------------------------------------- one rerun
def run_rerun(rid: str, got: Inputs, src: data.Sources, open_panel: Callable, pres: dict,
              team: str, keep: Callable | None = None) -> dict:
    """All paths of one rerun. ``open_panel(side, dict)`` gives the bench panel of the "old" or
    the "new" data; ``keep(path, result)`` saves a path as soon as it exists."""
    one, start = RERUNS[rid], pd.Timestamp(RERUNS[rid]["first_return_day"])
    made = combine(rid, got, src)
    old, new = open_panel("old", got.old), open_panel("new", made["new"])
    books = Books(rid, got.bench, pres, team)
    default = {"*": float(one["stopped_store_series"])}
    paths, held = {}, {}

    def add(path, result):
        paths[path] = in_window(rid, result)
        if keep is not None:
            keep(path, result)
        return result

    leaders = one["kind"] == "ndx_leaders"
    if leaders:
        from tests_ndx_leaders import data as ndx

        add("B0", books.run(old, "B0", "parent", default,
                            first_fill=ndx.SETS["ndx"]["first_fill"]))
    add("B", books.run(old, "B", "parent", default))
    for path, table in C_PATHS.items():
        ends, why = data.delistings(made["new"], made["names"], src, table, default["*"])
        result = add(path, books.run(new, path, table, ends))
        held[path] = new_names(result, made["names"], why, data.accepted(made["table"]),
                               got.known, start)
        if one["kind"] == "mom_div" and path == "C":
            add("EW_B", books.equal_weight(old, "B", "parent", default))
            add("EW_C", books.equal_weight(new, "C", table, ends))
    record, note = got.record()
    paths["A"] = record.loc[start : pd.Timestamp(old.eval_end)]
    if one["kind"] == "rotation" and old.kind != "synthetic":      # a new run of the old code
        engine.register_run(books.info("A", "none", note="old simulator, corrections and ticker "
                                       f"map of commit {CONFIG['old_corrections_commit']}"),
                            old.dataset, paths["A"].index, paths["A"]["excess"].to_numpy(), old.ppy)
    if not paths["A"].index.equals(paths["B"].index):
        raise ValueError(f"{rid}: the saved record and the re-execution cover different days")
    bench = old.prices[got.bench].pct_change(fill_method=None)
    drift = paired(paths["B"], paths["A"]) if not leaders else paired(paths["B0"], paths["A"])
    gap = paired(paths["C"], paths["B"])
    out = {"parent": one["parent"], "window": [str(start.date()), str(old.eval_end.date())],
           "coverage": made["coverage"],
           "paths": {k: figures(v, bench) for k, v in paths.items()},
           "record_check": note, "code_and_correction_drift": drift, "data_effect": gap,
           "data_effect_other_delisting": {
               k: paired(paths[k], paths["B"]) for k in C_PATHS if k != "C"},
           "new_names": held,
           "reading": reading(gap, held["C"]["added_names"]["names"],
                              drift["points_a_year"]["difference"])}
    if one["kind"] == "mom_div":
        out["lead_over_equal_weight_a_year"] = {
            k: float((paths[k]["net"] - paths[f"EW_{k}"]["net"]).mean() * 252) for k in ("B", "C")}
    return out


# ------------------------------------------------------------------------------ made-up prices
def toy_inputs(rid: str, made: dict) -> Inputs:
    old = made["old"]
    record = pd.DataFrame({"net": 0.0004, "excess": 0.00035, "rf": 0.00005},
                          index=old["prices"].index)
    record["net"] += np.random.default_rng(1).normal(0, 0.01, len(record))
    record["excess"] = record["net"] - record["rf"]
    return Inputs(old, old, made["pieces"], lambda: (record, {}), toy.BENCH)


def check(only: list[str], made: dict | None = None) -> tuple[dict, pd.DataFrame]:
    """The whole run on made-up prices under the real rules of a side read: same dates, purposes and
    registry checks; rows go to a throw-away folder. Reads the pre-registration and the parents'
    rule files, no price, no store. Returns the results and the rows."""
    pre, pres = prereg.load(ID), parents()
    made = made or toy.world(end=CONFIG["end"])
    sides = {s.name: s for s in pre.side_reads}
    out = {}
    with rehearse._throw_away_root(ID):
        for rid in only:
            def open_panel(side, values, rid=rid):
                s = sides[f"{rid}_{side}"]
                return guard._build(pre, values, kind="side", dataset=s.dataset, start=s.start,
                                    end=s.end, ppy=s.ppy)

            out[rid] = run_rerun(rid, toy_inputs(rid, made), made["sources"], open_panel, pres,
                                 "rehearsal")
        rows = registry.read()
    if set(rows["purpose"]) != {"robustness"} or set(rows["candidate"]) != {ID}:
        raise RuntimeError("the rehearsal wrote rows with a wrong purpose or id")
    return out, rows


def probe_panel(panel, rid: str, bench: str, pres: dict, cuts: int) -> list[dict]:
    """Change everything after a day and see whether earlier orders move. Weights only."""
    out = []
    for name, signal, params in signals(rid, bench, pres):
        got = probes.lookahead(signal, panel, params, cuts=cuts, seed=0)
        out.append({"rerun": rid, "signal": name, "ok": got.ok, "message": got.message()})
    return out


# ----------------------------------------------------------------------------------- the store
def require_data() -> dict:
    """Stop unless the store holds exactly the versions of the config."""
    return {n: data_version.require(code).code for n, code in CONFIG["data_versions"].items()}


def codes_missing(pre) -> list[str]:
    """Version codes of the config that the dataset texts of the side reads do not name."""
    text = " ".join(s.dataset for s in pre.side_reads)
    return [c for c in CONFIG["data_versions"].values() if c not in text]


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
    """Counts of the identity check on the real data. Runs no rule."""
    src, out = data.load_sources(), {}
    for rid in only:
        got = load_inputs(rid, src)
        made = combine(rid, got, src)
        ends, why = data.delistings(made["new"], made["names"], src, HEADLINE, 0.0)
        out[rid] = {**made["coverage"], "columns_old": got.old["prices"].shape[1],
                    "columns_new": made["new"]["prices"].shape[1],
                    "labels_the_old_data_priced_elsewhere": len(
                        got.known & set(data.accepted(made["table"])["label"])),
                    "marked_closes_masked": int(sum(
                        src.panel.close[k].notna().sum()
                        - data.usable_close(src.panel, k).notna().sum()
                        for k in made["names"].values())),
                    "ends_added_names": pd.Series(
                        [why[c] for c in made["names"] if c in why], dtype=object)
                    .value_counts().to_dict(),
                    "twins": data.twins(made["new"], made["names"]),
                    "store_series_with_a_reason": sorted(set(why) - set(made["names"])),
                    "lowest_share_of_agreeing_days": float(
                        data.accepted(made["table"])["agree"].min())}
    return out


def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up prices, end to end")
    parser.add_argument("--coverage", action="store_true", help="real data, counts only")
    parser.add_argument("--probe", action="store_true", help="look-ahead probe on real data")
    parser.add_argument("--only", default=",".join(RERUNS), help="comma list of rerun ids")
    parser.add_argument("--team", default="reruns_wave1")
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
            print(f"{rid}: {one['reading']['reading']}, added names held "
                  f"{one['new_names']['C']['added_names']['names']}, ends while held "
                  f"{one['new_names']['C']['of_these_added_names']} (made-up prices)")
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

    pres, src, results = parents(), data.load_sources(), {}
    for rid in only:
        got = load_inputs(rid, src)

        def open_panel(side, values, rid=rid):
            return guard.side_panel(ID, f"{rid}_{side}", lambda start, end: values)

        if a.probe:
            panel = open_panel("new", combine(rid, got, src)["new"])
            results[rid] = probe_panel(panel, rid, got.bench, pres, a.cuts)
            print("\n".join(f"{p['rerun']} {p['signal']}: {p['message']}" for p in results[rid]))
            continue
        results[rid] = run_rerun(rid, got, src, open_panel, pres, a.team, saver(rid))
        partial = {"id": ID, "prereg_sha256": pre.sha256, "frozen_commit": frozen["commit"],
                   "code": state, "data_versions": versions, "reruns": results}
        reader.write_json(private_dir() / "summary.json", json_safe(partial))
        one = results[rid]
        print(f"{rid}: {one['reading']['reading']} ({time.time() - began:.0f} s)")
    if not a.probe:
        reader.write_json(target, json_safe(partial))
        print(f"numbers: {target}\ndaily paths: {private_dir()}")
    return results


if __name__ == "__main__":
    main()
