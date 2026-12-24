"""Run the map x_rs_filter_map (plan: docs/research/next-level/prereg/x_rs_filter_map.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_x_rs_filter_map/run_map.py
    $PY $RUN --stage check                 # real data, counts and dates only
    $PY $RUN --stage calibrate             # made-up data: small p-values without an effect
    $PY $RUN --stage confirm               # frozen plan: block 0, stored, then stop
    $PY $RUN --stage run                   # filters, pairs, minute bars, data reading
    $PY $RUN --stage learn                 # learned models

``confirm`` needs the calibration (and stops if noise gives more than 8%), ``run`` needs
block0.json, ``learn`` needs result.json. Statistics: docs/research/next-level/results/<id>/;
everything by stock: data/store/nl_results/<id>/ (never committed). At most two processes.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_onset_map import core, stats  # noqa: E402

from tests_x_rs_filter_map import confirm, evaluate, fake, learn  # noqa: E402
from tests_x_rs_filter_map.measures import Measures, answers  # noqa: E402
from tests_x_rs_filter_map.panel import CONFIG, TABLES, Panel, Study  # noqa: E402

ID = "x_rs_filter_map"
LIMIT = 0.08
_BASES: list | None = None


def private_dir() -> Path:
    from tests_ndx_leaders import data as ndx_data

    return Path(ndx_data.store_dir()) / "nl_results" / ID


def results_dir() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


def plain(value):
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [plain(v) for v in value]
    if isinstance(value, np.generic):
        value = value.item()
    return None if isinstance(value, float) and not np.isfinite(value) else value


def say(text: str) -> None:
    print(f"{time.strftime('%H:%M:%S')} {text}", flush=True)


def write(path: Path, value) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(value, pd.DataFrame):
        value.to_csv(path, index=False, float_format="%.8g")
    else:
        path.write_text(json.dumps(plain(value), indent=1) + "\n")


# --------------------------------------------------------------------------------- look-ahead
def probe(panel: Panel, cuts: int = 3) -> dict:
    """Prices, volumes, members, filings and bars after a cut are changed: no base event, answer,
    threshold, feature or momentum fifth up to the cut may move."""
    rng = np.random.default_rng(CONFIG["seed"])
    n, bad = len(panel.data.days), []

    def view(p: Panel, k: int | None = None):
        study = Study(p)
        m = Measures(p, study.f)
        names = (*evaluate.DAILY, *evaluate.INTRADAY) if p.minutes is not None else evaluate.DAILY
        out = {}
        for name, e in study.bases.items():
            given = answers(m, e, names)
            out[name] = (e.t, e.i, given)
        s = learn.sample(study, m, paths=False)
        return out, s, study.f.fifth

    real, features, fifth = view(panel)
    for share in np.linspace(0.6, 0.95, cuts):
        k = int(share * n)
        shock = np.exp(rng.normal(0, 0.05, panel.data.close.shape).cumsum(axis=0))
        shock[:k] = 1.0
        d = panel.data
        moved = core.Data(d.days, d.names, d.close * shock, d.seen * shock, d.member.copy(),
                          d.sector, d.spy * shock[:, 0])
        moved.member[k:] = rng.random(moved.member[k:].shape) < 0.5
        tables = {}
        for name in TABLES:
            table = getattr(panel, name)
            if table is None:
                continue
            table = table.copy()
            table[k:] = table[k:][:, rng.permutation(table.shape[1])]
            tables[name] = table
        minutes = None if panel.minutes is None else {
            q: np.vstack([v[:k], v[k:] * rng.uniform(0.5, 1.5, v[k:].shape)])
            for q, v in panel.minutes.items()}
        other, changed, after = view(Panel(moved, minutes=minutes, **tables))
        if not np.array_equal(fifth[:k], after[:k]):
            bad.append(f"{share:.2f}: momentum fifth")
        for name, (t, i, given) in real.items():
            t2, i2, given2 = other[name]
            a, b = t < k, t2 < k
            if not (np.array_equal(t[a], t2[b]) and np.array_equal(i[a], i2[b])):
                bad.append(f"{share:.2f}: events of {name}")
                continue
            bad += [f"{share:.2f}: {name} {q}" for q in given
                    if not np.array_equal(given[q][a], given2[q][b], equal_nan=True)]
        a, b = features.row < k, changed.row < k
        if not np.allclose(features.x[a], changed.x[b], atol=1e-6):
            worst = np.abs(features.x[a] - changed.x[b]).max(axis=0)
            bad.append(f"{share:.2f}: features "
                       + ", ".join(np.array(learn.COLUMNS)[worst > 1e-6]))
    return {"ok": not bad, "cuts": cuts, "moved": bad}


# ------------------------------------------------------------------------------------ placebo
def _load(path: str) -> None:
    global _BASES
    _BASES = pd.read_pickle(path)


def one_run(k: int, bases=None, pairs=()) -> dict:
    out = {}
    for b, base in enumerate(bases or _BASES):
        rng = np.random.default_rng([CONFIG["seed"], 2, k, b])
        given = base.shuffled(rng)
        out |= evaluate.means(base, given)
        for name, x, y in pairs:
            if name == base.name:
                out |= pair_means(base, evaluate.pair_answer(given, x, y), f"{x}+{y}")
    return out


def pair_means(base, flag, label: str) -> dict:
    out = {}
    for reading, h, _ in evaluate.READINGS:
        for sample in ("search", "held"):
            ok = base.ok[sample, h]
            series = evaluate.contrast(flag[ok], base.value[reading][ok], base.month[ok])
            out[4, f"{base.name}:{label}", reading, sample] = evaluate.mean_or_nan(series, False)
    return out


def _pair_run(job) -> dict:
    k, pairs = job
    return {key: v for key, v in one_run(k, pairs=pairs).items() if key[0] == 4}


def placebos(path: Path, runs: int, processes: int, pairs=None) -> pd.DataFrame:
    with ProcessPoolExecutor(processes, initializer=_load, initargs=(str(path),)) as pool:
        got = list(pool.map(one_run, range(runs), chunksize=10) if pairs is None
                   else pool.map(_pair_run, [(k, pairs) for k in range(runs)], chunksize=10))
    out = pd.DataFrame(got)
    out.columns = pd.MultiIndex.from_tuples(out.columns)
    return out


# ---------------------------------------------------------------------------------- made-up data
def one_made_up(job: tuple) -> pd.DataFrame:
    seed, runs, even, stocks = job
    study = Study(fake.panel(seed, stocks, even=even))
    m = Measures(study.panel, study.f)
    bases = [evaluate.Base(study, m, name, True) for name in study.bases]
    table = evaluate.table_of(study, bases)
    del study, m
    drawn = pd.DataFrame([one_run(k, bases) for k in range(runs)])
    drawn.columns = pd.MultiIndex.from_tuples(drawn.columns)
    keep = ["family", "cell", "reading", "p", "p_held", "verdict"]
    return evaluate.judge(table, drawn)[keep].assign(seed=seed, even=even)


def calibrate(out: Path, panels: int, runs: int, processes: int, stocks: int = 560) -> dict:
    """The share of p-values below 0.05 on panels where no filter carries anything. The figure the
    plan limits comes from panels in which every stock has the same volatility; with unequal
    volatility some filters pick the tails, which is an effect and not an error."""
    jobs = [(k + 1, runs, even, stocks) for even in (True, False) for k in range(panels)]
    got = []
    with ProcessPoolExecutor(processes) as pool:
        for one in pool.map(one_made_up, jobs):
            got.append(one)
            say(f"made-up panel {len(got)} of {len(jobs)}")
    table = pd.concat(got, ignore_index=True)
    write(out / "calibration_tests.csv", table)

    def share(own):
        return float((own["p"] < 0.05).mean())

    even, uneven = table[table["even"]], table[~table["even"]]
    summary = {"panels": panels, "placebo_runs": runs, "limit": LIMIT,
               "share_p_below_0.05": share(even),
               "by_family": {k: share(v) for k, v in even.groupby("family")},
               "held_half_p_below_0.10": float((even["p_held"] < 0.10).mean()),
               "holds_per_panel": float((even["verdict"] == "holds").sum() / panels),
               "to_confirm_per_panel": float((even["verdict"] == "to confirm").sum() / panels),
               "unequal_volatility": {"share_p_below_0.05": share(uneven),
                                      "by_family": {k: share(v)
                                                    for k, v in uneven.groupby("family")}}}
    write(out / "calibration.json", summary)
    return summary


# ---------------------------------------------------------------------------------------- stages
def real_panel(guarded: bool, minutes: bool) -> tuple[Panel, dict]:
    from tests_x_rs_filter_map import data as real

    if guarded:
        from bench import guard

        got = guard.dev_panel(ID, real.fetch)
        prices, extra = got.prices, got.extra
    else:
        raw = real.fetch(None, f"{CONFIG['last_year']}-12-31")
        prices, extra = raw["prices"], raw["extra"]
    panel = real.from_panel(prices, extra)
    if minutes:
        panel.minutes = real.minute_tables(panel.data.names, real.LAST["sources"],
                                           panel.data.days, private_dir() / "minutes", say)
    return panel, real.LAST


def register(rows: list[tuple[str, dict, str]], team: str) -> int:
    """(block, params, note) per row; the result is a reading, not a Sharpe ratio."""
    from bench import engine, prereg, registry

    pre = prereg.load(ID)
    period = f"{pre.dev_start}:{pre.dev_end}"
    built = [(engine.RunInfo(team=team, candidate=ID, hypothesis_id=block, purpose="dev",
                             params=params), pre.dataset, period, None, f"exploratory map; {note}")
             for block, params, note in rows]
    return len(registry.record_many(built))


def fresh(path: Path, overwrite: bool) -> None:
    if path.exists() and not overwrite:
        raise SystemExit(f"{path.name} exists: nothing run (--overwrite for a rerun)")


def stage_confirm(args) -> None:
    folder, private = results_dir(), private_dir()
    fresh(folder / "block0.json", args.overwrite)
    noise = private / "calibration.json"
    if not noise.exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads(noise.read_text())
    if noise["share_p_below_0.05"] > LIMIT:
        raise SystemExit(f"noise gives {noise['share_p_below_0.05']:.1%} of p-values below 0.05: "
                         "nothing run, the lead rules")
    panel, _ = real_panel(guarded=True, minutes=False)
    got = confirm.run(panel, args.placebos)
    write(folder / "block0.json", got)
    register([("0", {"cell": name, "years": "2019-2021"},
               f"e2 after 126 sessions: {v['mean']:.4f}, p {v['p']:.4f}; {v['verdict']}")
              for name, v in got["tests"].items()], args.team)
    say(json.dumps(plain(got["tests"])))


def execution(study: Study, panel: Panel) -> dict:
    """Basis points from an earlier price of t+1 to its last regular price, minus SPY."""
    m, f, out = panel.minutes, study.f, {}
    late = panel.data.days >= pd.Timestamp(CONFIG["intraday"]["first"])
    for name, e in study.bases.items():
        use = late[e.t] & (e.t + 1 < len(late))
        t, i = e.t[use] + 1, e.i[use]
        for label, key in (("first_trade", "first"), ("first_half_hour", "vwap")):
            with np.errstate(invalid="ignore", divide="ignore"):
                step = np.log(m["last"] / m[key])
            gap = 1e4 * (step[t, i] - step[t, -1])
            _, series = stats.month_means(gap, f.month[t - 1])
            got = stats.estimate(series, 1)
            out[f"{name}:{label}"] = {k: got[k] for k in ("mean", "low", "high", "months")} | {
                "events": int(np.isfinite(gap).sum())}
    return out


def better_data(panel: Panel, last: dict, judged: pd.DataFrame) -> dict:
    """The base events and every contrast that holds, before and after the archive's closes."""
    from tests_x_rs_filter_map import data as real

    days = panel.data.days
    start = int(days.searchsorted(pd.Timestamp(CONFIG["data_reading"]["from"])))

    def figures(one: Study, name: str) -> tuple[set, dict]:
        e = one.bases[name]
        late = e.t >= start
        value = one.values(e)
        row = {"events": int(late.sum())}
        for key in ("e1_126", "e2_126", "best"):
            _, series = stats.month_means(value[key][late], one.f.month[e.t[late]])
            got = stats.estimate(series, stats.block_length(126 if key != "best" else 252))
            row[key] = {k: got[k] for k in ("mean", "low", "high", "months")}
        names = np.array(one.panel.data.names)
        return set(zip(e.t[late].tolist(), names[e.i[late]].tolist(), strict=True)), row

    study = Study(panel)                    # one study at a time: memory
    old = {name: figures(study, name) for name in study.bases}
    del study
    new, notes = real.better_panel(panel, last["sources"], last["missing"])
    other = Study(new)
    out = {**notes, "bases": {}}
    for name, (a, before) in old.items():
        b, after = figures(other, name)
        out["bases"][name] = {"before": before, "after": after, "events_added": len(b - a),
                              "events_lost": len(a - b)}
    held = judged[judged["verdict"].isin(["holds"])]
    out["contrasts_that_hold"] = []
    if len(held):
        m = Measures(new, other.f)
        bases = [evaluate.Base(other, m, name, False) for name in other.bases]
        table = evaluate.table_of(other, bases).set_index(["family", "cell", "reading"])
        for r in held.itertuples():
            if (r.family, r.cell, r.reading) in table.index:
                now = table.loc[(r.family, r.cell, r.reading)]
                out["contrasts_that_hold"].append({
                    "cell": r.cell, "reading": r.reading, "before": r.mean_all,
                    "after": now["mean_all"], "after_low": now["low_all"],
                    "after_high": now["high_all"]})
    return out


def stage_run(args, panel: Panel | None = None, last: dict | None = None) -> None:
    folder, private = results_dir(), private_dir()
    if not (folder / "block0.json").exists():
        raise SystemExit("block0.json is missing: --stage confirm comes first")
    fresh(folder / "result.json", args.overwrite)
    private.mkdir(parents=True, exist_ok=True)
    if panel is None:
        panel, last = real_panel(guarded=True, minutes=True)
        from tests_x_rs_filter_map import data as real

        checked = real.check(panel)
        if checked["problems"]:
            raise SystemExit(f"data check failed, nothing run: {checked['problems']}")
    else:
        checked = {"made_up": True}
    say("data check ok")
    looked = probe(panel, args.cuts)
    if not looked["ok"]:
        raise SystemExit(f"look-ahead probe failed, nothing run: {looked['moved'][:8]}")
    say("look-ahead probe ok")
    study = Study(panel)
    m = Measures(panel, study.f)
    bases = [evaluate.Base(study, m, name, panel.minutes is not None) for name in study.bases]
    del m
    table = evaluate.table_of(study, bases)
    path = private / "bases.pkl"
    pd.to_pickle(bases, path)
    traded = execution(study, panel) if panel.minutes is not None else {}
    del study
    panel.minutes = None                    # read; the rest of the stage needs the memory
    drawn = placebos(path, args.placebos, args.processes)
    say("placebo runs done")
    judged = evaluate.judge(table, drawn)
    pairs = [(b.name, x, y) for b, x, y in evaluate.pair_cells(judged, bases)]
    if pairs:
        rows, by = [], {b.name: b for b in bases}
        for name, x, y in pairs:
            base = by[name]
            flag = evaluate.pair_answer(base.answer, x, y)
            base.answer = {**base.answer, f"{x}+{y}": flag}
            base.kind[f"{x}+{y}"] = "daily"
            one = evaluate.table_of(None, [base])
            rows.append(one[one["cell"] == f"{name}:{x}+{y}"].assign(family=4))
        both = pd.concat(rows, ignore_index=True)
        judged = pd.concat([judged, evaluate.judge(both, placebos(
            path, args.placebos, args.processes, pairs))], ignore_index=True)
        say(f"{len(pairs)} pairs done")
    path.unlink()
    drawn.columns = ["|".join(map(str, c)) for c in drawn.columns]
    drawn.to_parquet(private / "placebo.parquet")
    write(folder / "tests.csv", judged)
    write(folder / "payoff.csv", evaluate.payoffs(bases, args.draws))
    write(folder / "winners.csv", evaluate.winners(bases))
    say("tables done")
    rerun = {}
    if last is not None:
        rerun = better_data(panel, last, judged)
    result = {"id": ID, "exploratory": True, "tier": None, "data_check": checked, "probe": looked,
              "placebo_runs": args.placebos,
              "verdicts": judged.groupby(["family", "verdict"]).size().unstack(fill_value=0)
              .to_dict("index"),
              "holds": judged[judged["verdict"] == "holds"][
                  ["family", "cell", "reading", "mean_all", "for_its_reason",
                   "separates_winners"]].to_dict("records"),
              "pairs": [list(p) for p in pairs], "execution_bp": traded, "better_data": rerun}
    head = judged[(judged["reading"] == "e2_126")]
    rows = [("intraday" if r.family == 3 else "pair" if r.family == 4 else "filter",
             {"cell": r.cell}, f"e2 after 126 sessions, yes minus no: "
             f"{(r.mean_intraday if r.family == 3 else r.mean_all):.4f}; {r.verdict}")
            for r in head.itertuples()]
    result["registry_rows"] = register(rows, args.team)
    write(folder / "result.json", result)
    say(f"written: {folder}")


def stage_learn(args, panel: Panel | None = None) -> None:
    folder, private = results_dir(), private_dir()
    if not (folder / "result.json").exists():
        raise SystemExit("result.json is missing: --stage run comes first")
    fresh(folder / "learn.json", args.overwrite)
    if panel is None:
        panel, _ = real_panel(guarded=True, minutes=False)
    study = Study(panel)
    s = learn.sample(study, Measures(panel, study.f))
    del study, panel
    say(f"sample: {s.x.shape[0]} rows, {s.x.shape[1]} inputs")
    got = learn.run(s, private, args.processes, say, args.shuffled)
    for name, table in got.items():
        write(folder / f"learn_{name}.csv", table)
    five, six = got["family_5"], got["family_6"]
    floor = got["shuffled"]
    result = {"rows": int(s.x.shape[0]), "features": len(learn.FEATURES),
              "family_5_holds": five[five["verdict"] == "holds"].to_dict("records"),
              "family_6_matters": six[six["matters"]].to_dict("records"),
              "shuffled_p_below_0.05": floor.groupby("model")["p"].apply(
                  lambda x: float((x < 0.05).mean())).to_dict() if len(floor) else {}}
    rows = [("model", {"model": m, "target": t}, "walk-forward 2011-2021; " + "; ".join(
        f"{r.reading} minus baseline {r.difference:.4f}, {r.verdict}"
        for r in five[(five["model"] == m) & (five["target"] == t)].itertuples()) or "baseline")
        for m in learn.MODELS for t in learn.TARGETS]
    rows += [("setting", {"model": m, "target": t, **o}, "tried inside the training years")
             for m in learn.MODELS for t in learn.TARGETS for o in learn.settings(m)]
    rows += [("without a family", {"without": r.without, "target": r.target},
              f"trees; {r.reading} lost {r.difference:.4f}; matters: {r.matters}")
             for r in six.itertuples()]
    result["registry_rows"] = register(rows, args.team)
    write(folder / "learn.json", result)
    say(f"written: {folder}")


def main(argv=None, **made_up) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True,
                        choices=("check", "calibrate", "confirm", "run", "learn"))
    parser.add_argument("--panels", type=int, default=20, help="calibrate: panels of each kind")
    parser.add_argument("--placebos", type=int, default=None)
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2))
    parser.add_argument("--cuts", type=int, default=3)
    parser.add_argument("--draws", type=int, default=stats.DRAWS)
    parser.add_argument("--team", default="x_rs_filter_map developer")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    args.shuffled = made_up.get("shuffled")
    if args.placebos is None:
        args.placebos = 200 if args.stage == "calibrate" else CONFIG["placebo_runs"]
    if args.stage == "check":
        from tests_x_rs_filter_map import data as real

        print(json.dumps(plain(real.check(real_panel(False, False)[0])), indent=1))
    elif args.stage == "calibrate":
        print(json.dumps(plain(calibrate(private_dir(), args.panels, args.placebos,
                                         args.processes)), indent=1))
    elif args.stage == "confirm":
        stage_confirm(args)
    elif args.stage == "run":
        stage_run(args, made_up.get("panel"))
    else:
        stage_learn(args, made_up.get("panel"))


if __name__ == "__main__":
    main()
