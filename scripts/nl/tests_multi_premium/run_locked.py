"""The locked period and the futures replication of multi_premium, for the READER only. The
developer never runs this on real data.

    export QUANTDESK_STORE=<main checkout>/data/store
    run_locked.py --check-only [--frozen-hash HASH]                    (before; logs nothing)
    run_locked.py --reader NAME --frozen-hash HASH [--passed a,b]      (the one locked read)
    run_locked.py --stats-only
    run_locked.py --replication --check-only [--frozen-hash HASH]
    run_locked.py --replication --reader NAME --frozen-hash HASH       (the one replication read)
    run_locked.py --replication --stats-only

``--check-only`` looks at the saved files of the sleeve teams (hash, columns, dates; no value of
them) and, for the locked period, rebuilds the DEVELOPMENT paths of the sleeves (nothing dated
after 2018-12-31 leaves a loader) as a test that the loaders work here. It loads nothing else.

The locked read: ``guard.locked_panel`` (logged before anything is loaded), the sleeves through
locked_end with the adapters of the development run, their inputs saved first; then every sleeve's
net against its team's saved development AND locked paths. A gap above 1e-9 stops the run before
anything of the book is computed. Then the grid, the extras (without whole shares: prices as
traded exist for the development period only), the statistics, and falsifier 1.

The replication: inside one ``guard.replication_panel`` read, K1 in its three-asset futures form
with rb_core's code and K2 on set 1 with xa_trend's code, both through locked end of the set;
saved first, checked against the teams' replication paths to 1e-9, combined (0 and 5 bp on share
changes), 60/40 with rb_core's benchmark code, falsifier 2.

Results and inputs: ``<store>/nl_results/multi_premium/{locked,replication}/``. A failure after
the files are written is repaired with ``--stats-only``, which reads them and no data.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
import time
from collections.abc import Callable, Mapping
from pathlib import Path
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
if sys.path and Path(sys.path[0]).resolve() == HERE:
    sys.path.pop(0)  # or this folder's modules would shadow other names
sys.path[:0] = [str(ROOT), str(ROOT / "scripts" / "nl"), str(ROOT / "scripts" / "nl" / "data")]

import pandas as pd  # noqa: E402
import pyarrow.parquet as pq  # noqa: E402
from bench import engine, futures, guard, prereg, series, validate  # noqa: E402
from tests_rb_core import load as rb_load  # noqa: E402
from tests_rb_core import rule as rb_rule  # noqa: E402
from tests_rb_core import simulate as rb_simulate  # noqa: E402
from tests_rb_core import stages as rb_stages  # noqa: E402
from tests_xa_trend import load as xa_load  # noqa: E402
from tests_xa_trend import settings as xa_settings  # noqa: E402
from tests_xa_trend import stages as xa_stages  # noqa: E402

from quantdesk.validation import json_safe  # noqa: E402
from tests_multi_premium import (  # noqa: E402
    CANDIDATE,
    HYPOTHESIS,
    PARAMS,
    TEAM,
    adapters,
    checks,
    combine,
    inputs,
    report,
    rule,
    run_dev,
    saved,
    variants,
)

REPLICATION = "core_and_trend_before_etfs"
K1_SET, K2_SET = "us_before_etfs", "futures_before_etfs"
AVERAGE = "average"
COLUMNS = ["net", "net_2x", "excess", "excess_2x"]
NO_POSITIONS = ("turnover", "exposure_mean", "exposure_max", "debit_days")


def folder_of(part: str) -> Path:
    return saved.store_results() / CANDIDATE / part


def _write_json(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(json_safe(obj), indent=1) + "\n")


# -------------------------------------------------------------- the saved files, no value read
def saved_files(replication: bool) -> list[tuple[str, str, Path]]:
    """``(sleeve, period, path)`` of every saved file a read compares with."""
    if replication:
        root = saved.store_results()
        return [("k1", "replication", root / "rb_core" / f"{K1_SET}_daily.parquet"),
                ("k2", "replication", root / "xa_trend" / f"replication_{K2_SET}_daily.parquet")]
    return [(name, period, path) for name in checks.SLEEVES for period in saved.PERIODS
            for path in saved.locate(name, period)]


def describe(path: Path) -> dict:
    """Hash, column names, first and last date and the row labels of a saved file. Of the table
    itself only the date and label columns are loaded."""
    wanted = ("date", "book", "cell", "series", "path")
    if path.suffix == ".csv":
        names = list(pd.read_csv(path, nrows=0).columns)
        table = pd.read_csv(path, usecols=[c for c in wanted if c in names])
    else:
        names = pq.read_schema(path).names
        table = pq.read_table(path, columns=[c for c in wanted if c in names]).to_pandas()
        if "date" not in table.columns:
            table = table.reset_index()
    out = {"path": str(path), "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
           "columns": names,
           "labels": {c: sorted(table[c].astype(str).unique()) for c in table.columns
                      if c != "date"}}
    if "date" in table.columns and len(table):
        days = pd.to_datetime(table["date"])
        out |= {"first": str(days.min().date()), "last": str(days.max().date())}
    return out


def expected(name: str, period: str) -> tuple[set[str], dict[str, set[str]]]:
    """``(columns, row labels)`` that the readers of :mod:`saved` need in a file."""
    if period == "replication":
        one = _replication_set("rb_core", K1_SET) if name == "k1" \
            else _replication_set("xa_trend", K2_SET)
        keys = [engine.combo_key(c) for c in validate.grid_cells(one.grid)]
        if name == "k1":
            return ({"date", "book", "cell", "net", "net_2x"},
                    {"book": {"rule"}, "cell": {*keys, AVERAGE}})
        return ({"date", "series", "net", "net_2x"},
                {"series": {*(f"cell:{k}" for k in keys), AVERAGE}})
    keys = saved.cell_keys(name)
    if name in ("rb_core", "rb_core_no_gold"):
        book = "no_gold" if name == "rb_core_no_gold" else "rule"
        return {"date", "book", "cell", "net"}, {"book": {book}, "cell": {*keys, AVERAGE}}
    if name == "xa_trend":
        return ({"date", "series", "net"},
                {"series": {*(f"cell:{k}" for k in keys), AVERAGE}})
    if name == "mom_div":
        return {"date", "net"}, {}
    if name == "crypto_trend":
        return {"date", *(str((k, "net")) for k in (*keys, AVERAGE))}, {}
    if period == "dev":
        return {"date", *keys, AVERAGE}, {}
    if name == "tsy_eom":
        return {"date", "net"}, {}
    return {"date", "path", "net"}, {"path": {*keys, "grid_average"}}


def file_report(replication: bool) -> tuple[list[dict], list[str]]:
    """Every saved file described, and what is wrong with any."""
    files, problems = [], []
    book_end = pd.Timestamp(prereg.load(CANDIDATE).locked_end)
    for name, period, path in saved_files(replication):
        if not path.exists():
            problems.append(f"{name} {period}: missing {path}")
            continue
        info = describe(path)
        columns, labels = expected(name, period)
        lacking = sorted(columns - set(info["columns"]))
        lacking += [f"{column}={value}" for column, values in labels.items()
                    for value in sorted(values - set(info["labels"].get(column, [])))]
        if lacking:
            problems.append(f"{name} {period}: {path.name} lacks {lacking}")
        if period == "locked" and info.get("last", "") < str(book_end.date()):
            info["note"] = f"ends before the book does ({book_end.date()})"
        del info["labels"]
        files.append({"sleeve": name, "period": period, **info})
    return files, problems


def reads_so_far() -> list[dict]:
    path = prereg.locked_reads_path()
    if not path.exists():
        return []
    table = pd.read_csv(path, dtype=str)
    return table[table["id"] == CANDIDATE].to_dict("records")


def development_gaps(sleeves: adapters.Sleeves, say: Callable) -> dict[str, float]:
    """The sleeves' development paths, rebuilt through multi_premium's dev_end."""
    end = pd.Timestamp(prereg.load(CANDIDATE).dev_end)
    out = {}
    for name in checks.SLEEVES:
        out[name], _ = saved.gaps(checks.our_net(sleeves, name, end),
                                  saved.net(name, "dev", end))
        say(f"{name}: development gap {out[name]:.2e}")
    return out


def futures_ready() -> None:
    """The data of the replication: the files exist and the cost terms load. No price is read."""
    rb_load.ready_replication()
    settings = xa_settings.load_settings()
    xa_load.futures_specs(settings.universes[K2_SET].markets, xa_load.carver_config(),
                          settings.ticks_per_side)


def check_only(replication: bool, frozen_hash: str | None = None,
               sleeves: adapters.Sleeves | None = None, ready: Callable = futures_ready,
               say: Callable = print) -> dict:
    pre, _ = prereg.require_frozen(CANDIDATE)
    out: dict = {"frozen_hash": pre.sha256, "reads_so_far": reads_so_far()}
    out["files"], problems = file_report(replication)
    if frozen_hash and frozen_hash != pre.sha256:
        problems.append("--frozen-hash is not the frozen pre-registration's hash")
    kind = "replication" if replication else "locked"
    if any(r["kind"] == kind for r in out["reads_so_far"]):
        problems.append(f"the {kind} data was read already (locked_reads.csv)")
    if list(folder_of(kind).glob("daily_*.parquet")):
        problems.append(f"result files exist in {folder_of(kind)} (--stats-only)")
    if replication:
        try:
            ready()
        except Exception as exc:
            problems.append(f"replication data: {type(exc).__name__}: {exc}")
    else:
        dev = folder_of("dev")
        problems += [f"development run: missing {dev / name}" for name in
                     ("meta.json", "stats.json", "orders_grid.parquet")
                     if not (dev / name).exists()]
        if not problems:
            out["development_gaps"] = development_gaps(sleeves or adapters.Sleeves(), say)
            problems += [f"{n}: development gap {g:.2e}"
                         for n, g in out["development_gaps"].items() if not g <= checks.TOL_NET]
    out["problems"] = problems
    return out


def make_ready(part: str, frozen_hash: str) -> None:
    """Everything that could fail for a reason known before the read is logged."""
    pre, _ = prereg.require_frozen(CANDIDATE)
    if frozen_hash != pre.sha256:
        raise SystemExit("that is not the frozen pre-registration's hash")
    replication = part == "replication"
    for candidate in ("rb_core", "xa_trend", "mom_div", "crypto_trend", "tsy_eom",
                      "muni_cef_january"):
        prereg.require_frozen(candidate)
    _, problems = file_report(replication)
    if not replication:
        dev = folder_of("dev")
        problems += [f"missing {dev / name}" for name in
                     ("meta.json", "stats.json", "orders_grid.parquet")
                     if not (dev / name).exists()]
    if list(folder_of(part).glob("daily_*.parquet")):
        problems.append(f"result files exist in {folder_of(part)}: the period was read")
    if problems:
        raise SystemExit("not ready, nothing was read:\n  " + "\n  ".join(problems))


def save_inputs(data: Mapping, folder: Path) -> None:
    """What the guard's fetch returns, as files, before anything is computed from it."""
    folder.mkdir(parents=True, exist_ok=True)
    data["prices"].rename_axis("date").to_parquet(folder / "prices.parquet")
    data["rf"].rename("rf").rename_axis("date").to_frame().to_parquet(folder / "rf.parquet")
    for key, value in data["extra"].items():
        frame = value.to_frame("value") if isinstance(value, pd.Series) else value
        frame.to_parquet(folder / f"{key.replace('|', '__')}.parquet")


# ------------------------------------------------------------------------------ locked period
def saving(adapter: Callable, folder: Path) -> Callable:
    """``adapter`` that writes its sleeve to ``folder`` as soon as it is built, so that a failure
    further on leaves the sleeves built so far."""
    def build(end):
        one = adapter(end)
        folder.mkdir(parents=True, exist_ok=True)
        one.prices.rename_axis("date").to_parquet(folder / "prices.parquet")
        pd.DataFrame({"net": one.net, "net_2x": one.net_2x}).rename_axis("date").to_parquet(
            folder / "net.parquet")
        for k, (orders, held) in enumerate(zip(one.orders, one.held, strict=True)):
            orders.rename_axis("date").to_parquet(folder / f"orders_{k}.parquet")
            held.rename_axis("date").to_parquet(folder / f"held_after_close_{k}.parquet")
        return one

    return build


def check_sleeves(sleeves: adapters.Sleeves, end) -> dict:
    """Every sleeve's rebuilt net against its team's development and locked paths, on every saved
    day. ``unchecked_days``: rebuilt days after the last saved one."""
    out: dict = {}
    for name in checks.SLEEVES:
        pre = prereg.load(saved.candidate_of(name))
        ours = checks.our_net(sleeves, name, end)
        out[name] = {}
        for period, start, last in (
                ("dev", None, pd.Timestamp(pre.dev_end)),
                ("locked", pre.locked_start, min(pd.Timestamp(end), pd.Timestamp(pre.locked_end)))):
            try:
                theirs = saved.net(name, period, last)
                gap, days = saved.gaps(ours, theirs, start=start)
            except (ValueError, KeyError, OSError) as exc:
                out[name][period] = {"error": f"{type(exc).__name__}: {exc}"}
                continue
            reached = max(s.index.max() for s in theirs.values())
            mine = ours[AVERAGE].index
            out[name][period] = {
                "gap": gap, "days": days, "saved_to": str(reached.date()),
                "unchecked_days": int(((mine > reached) & (mine <= last)).sum())}
    return out


def deviations(found: Mapping) -> list[str]:
    out = []
    for name, periods in found.items():
        for period, one in periods.items():
            if "error" in one:
                out.append(f"{name} {period}: {one['error']}")
            elif not one["gap"] <= checks.TOL_NET:
                out.append(f"{name} {period}: net differs by {one['gap']:.2e}")
    return out


def dev_orders(panel, dev_folder: Path) -> dict:
    """For information: the book's order rows up to multi_premium's dev_end on this panel
    against those of the development run. No result is computed."""
    pre = prereg.load(CANDIDATE)
    table = pd.read_parquet(dev_folder / "orders_grid.parquet")
    out = {}
    for cell in validate.grid_cells(pre.grid):
        key = engine.combo_key(cell)
        theirs = table[table["cell"] == key].drop(columns="cell").set_index("date")
        theirs.index = pd.DatetimeIndex(theirs.index).as_unit("ns")
        ours = rule.signal(panel, **cell).loc[:pd.Timestamp(pre.dev_end)]
        ours.index = ours.index.as_unit("ns")
        apart = len(ours.index.symmetric_difference(theirs.index))
        out[key] = {"order_days_differ": apart} if apart else {
            "gap": checks.weight_gap(ours, theirs)}
    return out


def falsifier_1(dev_folder: Path, locked_folder: Path) -> dict:
    """C17.7: the book's excess Sharpe strictly above rb_core alone in the development AND in the
    locked period (point values; the paired interval beside them)."""
    out: dict = {}
    for period, folder in (("development", dev_folder), ("locked", locked_folder)):
        found = json.loads((folder / "stats.json").read_text())
        out[period] = {**found["falsifier_1_this_period"],
                       "difference": found["against"]["k1_alone"]["difference"]}
    out["met"] = not (out["development"]["above"] and out["locked"]["above"])
    _write_json(locked_folder / "falsifier_1.json", out)
    return out


def locked_statistics(folder: Path) -> dict:
    report.stats_of(folder)
    return falsifier_1(folder_of("dev"), folder)


def locked_run(reader: str, frozen_hash: str, *, sleeves: adapters.Sleeves | None = None,
               passed: set[str] = frozenset(), say: Callable = print) -> dict:
    """The one read of the locked period. Returns falsifier 1."""
    folder, dev = folder_of("locked"), folder_of("dev")
    variants.passed_only(set(passed))  # a wrong name stops here
    make_ready("locked", frozen_hash)
    sleeves = sleeves or adapters.Sleeves()

    def fetch(start, last):
        builders = {name: saving(adapter, folder / "inputs" / name)
                    for name, adapter in sleeves.adapters().items()}
        data = inputs.fetch_of(builders, sleeves.rf)(start, last)
        save_inputs(data, folder / "inputs")
        say("inputs saved")
        return data

    panel = guard.locked_panel(CANDIDATE, frozen_hash, fetch, reader)
    end = pd.Timestamp(prereg.load(CANDIDATE).locked_end)
    found = check_sleeves(sleeves, end)
    _write_json(folder / "sleeve_checks.json", found)
    bad = deviations(found)
    if bad:
        raise SystemExit("a sleeve differs from its saved path; NOTHING of the book was computed. "
                         f"Inputs and sleeve_checks.json are in {folder}. Report:\n  "
                         + "\n  ".join(bad))
    say("every sleeve equals its saved paths")
    try:  # for information only: it must not end the one read
        rows = dev_orders(panel, dev)
    except Exception as exc:
        rows = {"error": f"{type(exc).__name__}: {exc}"}
    _write_json(folder / "dev_orders.json", rows)
    say(f"order rows up to the development end against the development run: {rows}")
    run_dev.execute(panel, folder, factors=lambda: run_dev.load_factors(end), passed=passed,
                    say=say, probe_first=False, whole=False,
                    note={"reader": reader, "sleeve_checks": found, "dev_orders": rows})
    return locked_statistics(folder)


# -------------------------------------------------------------------------------- replication
def _replication_set(candidate: str, name: str):
    return {r.name: r for r in prereg.load(candidate).replication}[name]


def k1_data(end) -> dict:
    """rb_core's frozen loader of its replication set, cut at ``end``."""
    return adapters.cut(rb_load.fetch_us_before_etfs(None, end), end)


def k2_data(end) -> dict:
    """xa_trend's frozen loader of futures set 1, up to ``end``: signal levels, rf = 0, the
    contracts, the held contract and the cost terms (as its run_replication.py)."""
    settings = xa_settings.load_settings()
    markets = settings.universes[K2_SET].markets
    calendar = xa_load.calendar_until(settings.calendar_market, end, xa_load.read_market)
    contracts, held = xa_load.contract_frames(markets, calendar, xa_load.read_market)
    data = xa_load.futures_fetch(markets, settings.calendar_market, xa_load.read_market)(None, end)
    specs = xa_load.futures_specs(markets, xa_load.carver_config(), settings.ticks_per_side)
    return {**data, "contracts": contracts, "held": held, "specs": specs}


SOURCES: dict[str, Callable] = {"k1": k1_data, "k2": k2_data}


def _average(paths: dict[str, pd.DataFrame]) -> dict[str, pd.DataFrame]:
    return {**paths, AVERAGE: sum(paths.values()) / len(paths)}


def k1_paths(data: Mapping) -> dict[str, pd.DataFrame]:
    """rb_core's three-asset book on its replication data: ``{cell or "average": daily}``, its
    own signal and its own simulation, from its own start. No registry row: the frozen
    configuration ran and was registered when the team read the set."""
    one = _replication_set("rb_core", K1_SET)
    view = SimpleNamespace(prices=data["prices"], rf=data["rf"], extra=data["extra"])
    signal = rb_rule.risk_signal(rb_rule.US_BEFORE_ETFS, one.start, rb_rule.ASSET_SETS)
    out = {}
    for cell in validate.grid_cells(one.grid):
        book = rb_simulate.simulate(
            view.prices, signal(view, **cell), view.extra, rf=view.rf, cash=one.cash, lag=1,
            start=pd.Timestamp(one.start), end=view.prices.index[-1], sizing=rb_stages.SIZING)
        out[engine.combo_key(cell)] = book.daily[COLUMNS]
    return _average(out)


def futures_daily(data: Mapping, targets: pd.DataFrame, names: list[str], *, capital: float,
                  start: int, end: int) -> pd.DataFrame:
    """``bench.futures.run_futures`` (fractional contracts, no cash interest, missing "hold",
    lag 1) without its registry row and on any calendar window. It calls the bench's own parts in
    the bench's order; the check against the saved path to 1e-9 shows that it is the same."""
    calendar = data["prices"].index
    curves = [futures._curve(m, data["contracts"][m], data["held"][m], data["specs"][m], calendar)
              for m in names]
    rates = data["rf"].reindex(calendar).to_numpy(dtype=float)[: end + 1]
    rows, values = engine.read_targets(targets, calendar, names, "targets")
    target, ordered, _ = engine.schedule(rows, values, 1, end, calendar)
    account = futures._Account(curves, calendar, "hold", False, 1)
    cols = futures._walk(account, target, ordered, rates, False, start, capital)[0]
    return pd.DataFrame(engine.finish_columns(cols), index=calendar[start : end + 1])


def k2_paths(data: Mapping) -> dict[str, pd.DataFrame]:
    """xa_trend's long-or-flat book on futures set 1: ``{cell or "average": daily}``. No
    registry row (see :func:`k1_paths`)."""
    one = _replication_set("xa_trend", K2_SET)
    settings = xa_settings.load_settings()
    view = SimpleNamespace(prices=data["prices"], rf=data["rf"])
    names = settings.universes[K2_SET].markets
    calendar = data["prices"].index
    start, end = engine.eval_window(calendar, pd.Timestamp(one.start), calendar[-1])
    out = {}
    for cell in validate.grid_cells(one.grid):
        targets = xa_stages.futures_orders(view, settings, K2_SET, "long", **cell)
        daily = futures_daily(data, targets, names, capital=settings.capital, start=start, end=end)
        out[engine.combo_key(cell)] = daily[COLUMNS]
    return _average(out)


def replication_panel_data(legs: Mapping, k1: Mapping, k2: Mapping) -> dict:
    """What the guard's fetch returns: the two average paths (``extra``), their levels as prices
    on the French dates, rf = 0 (all returns are excess returns)."""
    core, trend = k1[AVERAGE][["net", "net_2x"]], k2[AVERAGE][["net", "net_2x"]]
    days = legs["prices"].index
    returns = pd.DataFrame({"K1": core["net"],
                            "K2": combine.onto_dates(trend["net"], core.index)}).reindex(days)
    return {"prices": series.levels(returns), "rf": pd.Series(0.0, index=days),
            "extra": {"k1": core, "k2": trend}}


def replication_saved(end) -> dict[str, dict[str, pd.DataFrame]]:
    """The teams' replication paths up to ``end``."""
    paths = {name: path for name, _, path in saved_files(True)}
    one = saved._parquet(paths["k1"], end)
    one = one[one["book"] == "rule"]
    two = saved._parquet(paths["k2"], end)
    keys1 = validate.grid_cells(_replication_set("rb_core", K1_SET).grid)
    keys2 = validate.grid_cells(_replication_set("xa_trend", K2_SET).grid)
    return {
        "k1": {k: one.loc[one["cell"] == k, ["net", "net_2x"]]
               for k in [*map(engine.combo_key, keys1), AVERAGE]},
        "k2": {k: two.loc[two["series"] == (k if k == AVERAGE else f"cell:{k}"),
                          ["net", "net_2x"]]
               for k in [*map(engine.combo_key, keys2), AVERAGE]}}


def check_overlap(ours: Mapping, theirs: Mapping) -> dict:
    out: dict = {}
    for name, paths in theirs.items():
        worst, days = 0.0, 0
        try:
            for column in ("net", "net_2x"):
                gap, n = saved.gaps({k: v[column] for k, v in ours[name].items()},
                                    {k: v[column] for k, v in paths.items()})
                worst, days = max(worst, gap), max(days, n)
        except ValueError as exc:
            out[name] = {"error": str(exc)}
            continue
        reached = max(v.index.max() for v in paths.values())
        out[name] = {"gap": worst, "days": days, "saved_to": str(reached.date()),
                     "unchecked_days": int((ours[name][AVERAGE].index > reached).sum())}
    return out


def _info(run: str) -> engine.RunInfo:
    grid = dict(_replication_set(CANDIDATE, REPLICATION).grid)
    if run == "book":
        return engine.RunInfo(TEAM, CANDIDATE, HYPOTHESIS, "replication", {}, "")
    return engine.RunInfo(TEAM, CANDIDATE, run_dev.EXTRA_HYPOTHESIS, "replication",
                          {"extra": run, "grid": grid}, "")


def replication_book(panel, legs: Mapping, folder: Path, say: Callable) -> None:
    """The combination, its cost variant and the three comparison lines, saved."""
    one = _replication_set(CANDIDATE, REPLICATION)
    core, trend = panel.extra["k1"], panel.extra["k2"]
    days = panel.prices.index[panel.prices.index >= panel.eval_start]

    def write(run: str, parts: Mapping[str, pd.DataFrame]) -> None:
        run_dev._long(dict(parts)).to_parquet(folder / f"daily_{run}.parquet", index=False)
        say(f"saved {run}")

    meta: dict = {"first": str(days[0].date()), "last": str(days[-1].date()), "shares": {}}
    bps = float(PARAMS["replication"]["share_cost_bps"])
    for run, cost in (("book", 0.0), ("share_cost", bps)):
        grid = combine.run_combination(panel, core, trend, info=_info(run), cost_bps=cost)
        keys = [engine.combo_key(c) for c in grid.cells]
        write(run, {**{k: r.daily for k, r in zip(keys, grid.results, strict=True)},
                    AVERAGE: grid.average.daily})
    for vol in PARAMS["vol_windows"]:
        shares = combine.combine(core, trend, vol).reindex(days)
        meta["shares"][vol] = {c.removeprefix("share_"): float(shares[c].mean())
                               for c in shares.columns if c.startswith("share_")}

    view = SimpleNamespace(prices=legs["prices"], rf=legs["rf"], extra=legs["extra"])
    rows = rb_rule.fixed_signal(rb_rule.US_BEFORE_ETFS, one.start, rb_rule.BENCH_60_40)(view)
    mix = rb_simulate.simulate(view.prices, rows, view.extra, rf=view.rf, cash="zero", lag=1,
                               start=days[0], end=days[-1], sizing=rb_stages.SIZING).daily
    out = series.run_series(panel, mix["pre"] - mix["rf"], cost=mix["cost"],
                            exposure=mix["exposure"], info=_info("sixty_forty"), lag=1,
                            cash="zero", basis="excess",
                            note="rb_core's 60/40 of French market and Treasury futures")
    write("sixty_forty", {AVERAGE: out.daily})

    alone = {"k1_alone": core,
             "k2_alone": pd.DataFrame({c: combine.onto_dates(trend[c], core.index)
                                       for c in ("net", "net_2x")})}
    for run, path in alone.items():
        path = path.reindex(days)
        if path.isna().to_numpy().any():
            raise ValueError(f"{run} has no return on every day of the set")
        out = series.run_series(panel, path["net"], info=_info(run), lag=1, cash="zero",
                                basis="excess", note=f"{run} on the French dates")
        daily = out.daily.copy()
        daily["net_2x"], daily["excess_2x"] = path["net_2x"], path["net_2x"]
        write(run, {AVERAGE: daily})
    both = pd.DataFrame({r: alone[r]["net"].reindex(days) for r in alone})
    meta["correlation_k1_k2"] = float(both.corr().iat[0, 1])
    _write_json(folder / "meta.json", meta)


def replication_stats(folder: Path) -> dict:
    """Statistics and falsifier 2 from the saved files."""
    runs = {run: report.read_daily(folder, run) for run in report.runs_in(folder)}
    out: dict = {"paths": {}}
    for run, paths in runs.items():
        out["paths"][run] = {cell: {**report.path_stats(daily), **dict.fromkeys(NO_POSITIONS)}
                             for cell, daily in paths.items()}  # paths of returns, no positions
    book = runs["book"][AVERAGE]["excess"]
    mix = runs["sixty_forty"][AVERAGE]["excess"]
    out["against"] = {
        "sixty_forty": report.against(book, mix),
        "k1_alone": report.against(book, runs["k1_alone"][AVERAGE]["excess"], mix=False)}
    cells = [k for k in out["paths"]["book"] if k != AVERAGE]
    out["plateau_share"] = validate.plateau_share(
        [out["paths"]["book"][k]["sharpe"]["sharpe"] for k in cells])
    ours = out["paths"]["book"][AVERAGE]["sharpe"]["sharpe"]
    theirs = out["paths"]["sixty_forty"][AVERAGE]["sharpe"]["sharpe"]
    out["falsifier_2"] = {"book": ours, "sixty_forty": theirs, "above": bool(ours > theirs),
                          "met": not ours > theirs}
    out |= {k: v for k, v in json.loads((folder / "meta.json").read_text()).items()}
    _write_json(folder / "stats.json", out)
    return out


def replication_run(reader: str, frozen_hash: str, *,
                    sources: Mapping[str, Callable] | None = None, say: Callable = print) -> dict:
    """The one read of the replication set. Returns falsifier 2."""
    folder = folder_of("replication")
    make_ready("replication", frozen_hash)
    sources = {**SOURCES, **(sources or {})}
    kept: dict = {}

    def fetch(start, last):
        legs, contracts = sources["k1"](last), sources["k2"](last)
        kept.update(legs=legs, k1=k1_paths(legs), k2=k2_paths(contracts))
        data = replication_panel_data(legs, kept["k1"], kept["k2"])
        save_inputs(data, folder / "inputs")
        for name in ("k1", "k2"):
            run_dev._long(kept[name]).to_parquet(folder / "inputs" / f"{name}_cells.parquet",
                                                 index=False)
        say("inputs saved")
        return data

    panel = guard.replication_panel(CANDIDATE, frozen_hash, REPLICATION, fetch, reader)
    one = _replication_set(CANDIDATE, REPLICATION)
    found = check_overlap(kept, replication_saved(pd.Timestamp(one.end)))
    _write_json(folder / "overlap_checks.json", found)
    bad = [f"{n}: " + (v["error"] if "error" in v else f"net differs by {v['gap']:.2e}")
           for n, v in found.items() if "error" in v or not v["gap"] <= checks.TOL_NET]
    if bad:
        raise SystemExit("a rebuilt series differs from its saved replication path; NOTHING of "
                         f"the combination was computed. Files are in {folder}. Report:\n  "
                         + "\n  ".join(bad))
    say("K1 and K2 equal their saved replication paths")
    replication_book(panel, kept["legs"], folder, say)
    return replication_stats(folder)["falsifier_2"]


# -------------------------------------------------------------------------------------- main
def main(argv: list[str] | None = None) -> dict:
    parser = argparse.ArgumentParser(description="multi_premium: the reader's two reads")
    parser.add_argument("--check-only", action="store_true")
    parser.add_argument("--replication", action="store_true")
    parser.add_argument("--stats-only", action="store_true")
    parser.add_argument("--reader")
    parser.add_argument("--frozen-hash")
    parser.add_argument("--passed", default="", help="comma separated sleeves of 'passed only'")
    args = parser.parse_args(argv)
    began = time.time()

    def say(text):
        print(f"[{time.time() - began:6.0f}s] {text}", flush=True)

    part = "replication" if args.replication else "locked"
    if args.check_only:
        out = check_only(args.replication, args.frozen_hash, say=say)
        print(json.dumps(json_safe(out), indent=1))
        if out["problems"]:
            raise SystemExit("problems, do not start the read")
        return out
    if args.stats_only:
        out = replication_stats(folder_of(part))["falsifier_2"] if args.replication \
            else locked_statistics(folder_of(part))
    else:
        if not (args.reader and args.frozen_hash):
            parser.error("--reader and --frozen-hash are needed")
        if args.replication:
            out = replication_run(args.reader, args.frozen_hash, say=say)
        else:
            out = locked_run(args.reader, args.frozen_hash,
                             passed={p for p in args.passed.split(",") if p}, say=say)
    say(f"falsifier: {json.dumps(json_safe(out))}")
    say(f"files in {folder_of(part)}")
    return out


if __name__ == "__main__":
    main()
