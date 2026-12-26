"""Run crypto_map (plan: docs/research/next-level/prereg/crypto_map.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_crypto_map/run_map.py
    $PY $RUN --check                      # made-up markets, every step, into a temporary folder
    $PY $RUN --stage tables --step bars   # real data: cut the tables (then fine, metrics, drawn)
    $PY $RUN --stage coverage             # real data: counts only, no return is computed
    $PY $RUN --stage spreads              # real data: the spread estimate against two others
    $PY $RUN --stage calibrate            # made-up data: noise and power; can be stopped, goes on
    $PY $RUN --stage run                  # frozen plan only

Statistics: docs/research/next-level/results/crypto_map/; everything by coin: the store, under
nl_results/crypto_map/ (never committed). Files dated 2025 or later are refused before they are
opened (``crypto_base.tables.check_name``).
"""

from __future__ import annotations

import argparse
import json
import os
import pickle
import resource
import sys
import tempfile
import time
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "1")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from crypto_base import costs, fake, tables  # noqa: E402
from crypto_base import world as wd  # noqa: E402
from crypto_base.settings import CONFIG as BASE  # noqa: E402
from crypto_base.settings import refuse_locked  # noqa: E402

from tests_crypto_map import calibrate, describe, pairs, verdicts  # noqa: E402
from tests_crypto_map.calibrate import plain  # noqa: E402
from tests_crypto_map.settings import (  # noqa: E402
    CONFIG,
    ID,
    all_cells,
    code_state,
    open_points,
)

CAL, STATS = CONFIG["calibration"], BASE["stats"]


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1) + "\n")


def private() -> Path:
    from quantdesk import store

    return store.root() / "nl_results" / ID


# ------------------------------------------------------------------------------------ coverage
def coverage(w: wd.World) -> dict:
    """Counts and dates only: nothing here is a return of a coin or a rule."""
    out: dict = {"markets": {}, "problems": [], "to_the_lead": []}
    u = wd.universe(w)
    names = BASE["classes"]["names"]
    for b in w.markets():
        d, x = w.days_of(b), u[b.market]
        year = (d.times - pd.Timedelta(days=1)).year.to_numpy()
        life = np.where(b.last >= 0, (b.last - b.first + 1) / 24, 0)
        hole = np.array([(~b.traded[a: z + 1, i]).mean() if z >= a else 0.0
                         for i, (a, z) in enumerate(zip(b.first, b.last, strict=True))])
        rows = {}
        for y in np.unique(year):
            k = year == y
            rows[int(y)] = {"trading_a_day": float(d.traded[k].sum(axis=1).mean()),
                            "above_the_floor": float(x.before_flags[k].sum(axis=1).mean()),
                            "flagged_share": float(x.flagged[k].sum()
                                                   / max(x.before_flags[k].sum(), 1)),
                            "eligible": float(x.eligible[k].sum(axis=1).mean()),
                            "least_on_a_day": int(x.eligible[k].sum(axis=1).min()),
                            **{n: float((x.eligible & (x.cls == g))[k].sum(axis=1).mean())
                               for g, n in enumerate(names)}}
            rows[int(y)]["small_measurable"] = rows[int(y)]["small"] >= BASE["small_measurable"]
        flagged = float(x.flagged.sum() / max(x.before_flags.sum(), 1))
        ever = x.eligible.any(axis=0)
        out["markets"][b.market] = {
            "coins": b.n, "ever_eligible": int(ever.sum()), "ended": int(b.ended.sum()),
            "ended_after_being_eligible": int((b.ended & ever).sum()), "years": rows,
            "history_days_of_eligible": {q: float(np.quantile(life[ever], p)) for q, p in (
                ("lower_quarter", .25), ("median", .5), ("upper_quarter", .75))} if ever.any()
            else {},
            "hours_without_trade_share_of_eligible": float(np.mean(hole[ever])) if ever.any()
            else None,
            "outage_hours": None if b.outage is None else int(b.outage.sum()),
            "flagged_share": flagged}
        if flagged > BASE["suspicious"]["report_above"]:
            out["to_the_lead"].append(f"{b.market}: the volume filters flag {flagged:.1%} of the "
                                      "coin-days above the floor")
        if x.eligible.sum(axis=1).max() < BASE["groups"]["least"]:
            out["problems"].append(f"{b.market}: never {BASE['groups']['least']} eligible coins")
    if w.spot is not None:
        from tests_crypto_map.middle_long import Bench, listings

        b = Bench(w, "spot", "long")
        out["first_broad_month_spot"] = str(b.start.date())
        out["listings"] = {str(k): len(listings(b, w.um, k)[0]) for k in (1, 7, 0)}
        out["quiet_market"] = pairs.coverage(w)
    par = None if w.usdt is None else (w.usdt - 1).abs() > BASE["quote_usd"]["off_par"]
    if par is not None:
        out["days_usdt_off_par"] = {int(y): int(v) for y, v in par.groupby(par.index.year).sum(
        ).items() if v}
    return out


def spreads(w: wd.World, most: int = 400) -> dict:
    """The half-spread charged against two estimates from highs and lows, and the order size against
    what rests within 0.2% of the price (from 2023). Random coin-days of eligible coins, medians by
    size class, in basis points. No return is computed."""
    out: dict = {}
    for b, fine in ((b, w.short if b.market == "um" else w.fine_spot) for b in w.markets()):
        if fine is None:
            continue
        x, rng = wd.universe(w)[b.market], np.random.default_rng(BASE["seed"])
        day, col = np.nonzero(x.eligible[:-1][:, fine.cols])
        pick = rng.choice(len(day), min(most, len(day)), replace=False)
        rows = []
        for d, j in zip(day[pick], col[pick], strict=True):
            t = fine.load((d + 1) * 288, (d + 2) * 288)
            o, h, lo, c = (t[k][:, j] for k in ("open", "high", "low", "close"))
            if np.isfinite(c).sum() > 100:
                i = fine.cols[j]
                rows.append((x.cls[d, i], costs.day_value(t["gap"][:, j], o, h, lo, c) * 1e4,
                             costs.abdi_ranaldo_mean(h, lo, c) * 1e4,
                             costs.corwin_schultz(h, lo) * 1e4))
        t = pd.DataFrame(rows, columns=["class", "charged", "abdi_ranaldo", "corwin_schultz"])
        out[b.market] = {BASE["classes"]["names"][int(k)]: {**g.median().to_dict(), "days": len(g)}
                         for k, g in t.groupby("class")}
        near = b.more.get("near")
        if near is not None:
            share = x.order / near[23::24]
            ok = x.eligible & np.isfinite(share)
            out[b.market]["order_over_depth_within_0.2%"] = {
                n: float(np.median(share[ok & (x.cls == g)])) for g, n in enumerate(
                    BASE["classes"]["names"]) if (ok & (x.cls == g)).any()}
    return out


# ------------------------------------------------------------------------------------ the parts
def parts(w: wd.World, folder: Path, store: Path, draws: int, panel=None, team=None,
          register=False, every=False) -> dict:
    """Everything after the data check. A run that was stopped computes the tests again (minutes),
    but no book twice: each is stored, and registered, once."""
    folder.mkdir(parents=True, exist_ok=True)
    store.mkdir(parents=True, exist_ok=True)
    cells, state = all_cells(), code_state()
    results, risk, found, run = calibrate.everything(w, draws, BASE["seed"], say, keep=True,
                                                     full=True)
    t = verdicts.table(results, risk, cells, draws, BASE["seed"])
    t = calibrate.confirm(w, t, found, draws, BASE["seed"], say)
    calibrate.described(results, draws, BASE["seed"]).to_csv(folder / "geometry.csv", index=False)
    t.to_csv(folder / "tests.csv", index=False)
    with (store / "samples.pickle").open("wb") as f:
        pickle.dump({"state": state, "samples": {k: r.samples for k, r in results.items()}}, f)
    say("tests stored")
    risk_pass = verdicts.risk_passes(t, risk)
    risk_pass.to_csv(folder / "overlays.csv", index=False)
    write(folder / "risk.json", risk)
    known = describe.yardstick(w, risk) if w.spot is not None else []
    for r in known:
        say(f"  {r['cell']}, the yardstick: {r['return_rule']:.1%} a year, largest loss "
            f"{r['largest_loss_rule']:.1%}; holding {r['return_holding']:.1%}, "
            f"{r['largest_loss_holding']:.1%}; the owner's measure is "
            f"{'' if r['reaches_the_owners_measure'] else 'not '}reached")
    held = describe.passing(w, t, results, run, draws, panel, team, register, say, every,
                            store / f"books_{state[:12]}.json")
    held.to_csv(folder / "books.csv", index=False)
    t = describe.verdict_words(t, held)
    t.to_csv(folder / "tests.csv", index=False)
    again = describe.chosen_again(w, draws) if w.spot is not None else {}
    describe.market_states(w, results).to_csv(folder / "market_states.csv", index=False)
    describe.fees(results).to_csv(folder / "fees.csv", index=False)
    describe.after_events(results).to_csv(folder / "after_events.csv", index=False)
    say("books and paths done")
    describe.variants(w, cells, found, say).to_csv(folder / "variants.csv", index=False)
    describe.five_minutes(w, found).to_csv(folder / "five_minutes.csv", index=False)
    if w.spot is not None:
        write(folder / "pairs_beside.json", pairs.beside(w))
    price = t[t["control"] == "price"]
    out = {"tests": len(t), "price_tests": len(price),
           "in_set": price.loc[price["in_set"], "cell"].tolist(),
           "verdicts": price["verdict"].value_counts().to_dict(),
           "passes": price.loc[price["verdict"] == "passes", "cell"].tolist(),
           "overlays_that_pass": risk_pass.loc[risk_pass["passes"], "overlay"].tolist()
           if len(risk_pass) else [], "yardstick": known,
           "chosen_again": again, "falsifiers": describe.falsifiers(t, risk_pass, risk, again)}
    honest(t, held)
    return out


def honest(t: pd.DataFrame, held: pd.DataFrame) -> None:
    """For every cell inside its set: how much hangs on one month and on few events."""
    for r in t[t["in_set"] & (t["control"] != "risk")].itertuples():
        events = getattr(r, "tail_from_best_events", np.nan)
        few = np.isfinite(events) and events > STATS["few_events_share"]
        say(f"  {r.cell}: {r.estimate * 1e4:.1f} bp, p {r.p:.4f}; best month "
            f"{getattr(r, 'from_best_month', np.nan):.0%} of it, best 1% of events "
            f"{events:.0%}{', RESTS ON FEW EVENTS' if few else ''}")
    if "from_best_month" in held:
        for r in held.dropna(subset=["from_best_month"]).itertuples():
            say(f"  book of {r.cell}: best month {r.from_best_month:.0%} of its gain, best 1% of "
                f"days {r.from_best_days:.0%}")


# ---------------------------------------------------------------------------------------- stages
def stage_tables(args) -> dict:
    out: dict = {}
    tables.REQUIRE_ALL = not args.allow_missing
    for step in [args.step] if args.step else list(tables.STEPS):
        out[step] = tables.STEPS[step](say, args.processes)
    out["data_version"] = tables.version()
    say(f"write this into config/research/crypto_base.yaml and the plan: {out['data_version']}")
    return out


def stage_coverage(args) -> dict:
    fine = (tables.folder() / "um_5" / "done.json").exists() and (
        tables.folder() / "spot_60" / "hs.npy").exists()
    got = coverage(tables.load(args.end, fine=fine, trim=False)) | {"with_5_minute_tables": fine}
    write(private() / "coverage.json", got)
    return got


def need_rulings() -> None:
    left = open_points()
    if left:
        raise SystemExit("the lead has not ruled on: " + ", ".join(left)
                         + " (open_points in config/research/crypto_map.yaml)")


def noise_check() -> dict:
    path = private() / "calibration" / "calibration.json"
    if not path.exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads(path.read_text())
    if noise["code_state"] != code_state():
        raise SystemExit("the noise check belongs to other code or settings: run it again")
    if not noise.get("full"):
        raise SystemExit("the noise check was not run at the plan's size")
    if not noise.get("passed"):
        raise SystemExit(f"the noise check failed, nothing is run: {noise.get('reasons')}")
    return noise


def fetch(start, end) -> dict:
    """What ``bench.guard.dev_panel`` asks for: a calendar of days with Bitcoin's close, bills."""
    end = refuse_locked(end)
    w = tables.load(end, fine=False)
    d = w.days_of(w.spot)
    j = d.col(w.code(BASE["bitcoin"]))
    days = (d.times - pd.Timedelta(days=1)).rename("date")
    price = pd.DataFrame({"BTC": d.level[:, j].astype(float)}, index=days).dropna()
    return {"prices": price, "rf": w.rf.reindex(price.index)}


def stage_run(args) -> None:
    from bench import engine, guard, prereg, registry

    pre, _ = prereg.require_frozen(ID)                     # refuses before any data is opened
    need_rulings()
    noise = noise_check()
    if not BASE["data_version"]:
        raise SystemExit("data_version is not set: amend the plan and the config first")
    if tables.version() != BASE["data_version"]:
        raise SystemExit("the development tables are not those of the plan's data version")
    folder = registry.research_dir() / "results" / ID
    if (folder / "result.json").exists():
        raise SystemExit(f"{folder} holds a result")
    panel = guard.dev_panel(ID, fetch)
    w = tables.load(args.end)
    seen = coverage(w)
    if seen["problems"]:
        raise SystemExit(f"data check failed, nothing run: {seen['problems']}")
    say("data check ok")
    got = parts(w, folder, private() / "run", STATS["bootstrap_draws"], panel, args.team, True)
    t = pd.read_csv(folder / "tests.csv")
    period = f"{pre.dev_start}:{pre.dev_end}"
    rows = registry.record_many([
        (engine.RunInfo(team=args.team, candidate=ID, hypothesis_id=r.family, purpose="dev",
                        params={"cell": r.cell}), pre.dataset, period, None,
         f"estimate {r.estimate:.6f}, p {r.p:.4f}; {r.verdict}") for r in t.itertuples()])
    write(folder / "result.json", {"id": ID, "exploratory": True, "tier": None, "coverage": seen,
                                   "calibration": noise, "data_version": BASE["data_version"],
                                   **got, "registry_rows": len(rows)})
    say(f"written: {folder}")


def check(folder: Path | None = None) -> dict:
    """Every step on small made-up markets: hourly tables, 5-minute tables, the noise check."""
    folder = folder or Path(tempfile.mkdtemp(prefix=f"{ID}_"))
    out: dict = {"folder": str(folder)}
    with np.errstate(all="ignore"):
        for name, w in (
                ("middle_long", fake.world(11, coins=130, start="2020-07-01", end="2022-06-30")),
                ("short", fake.world(12, 5, coins=130, start="2020-11-01", end="2021-06-30"))):
            seen = coverage(w)
            got = parts(w, folder / name, folder / name / "store", 200, None, every=True)
            out[name] = {"spreads": spreads(w, 20), "problems": seen["problems"],
                         "tests": got["tests"],
                         "in_set": got["in_set"], "files": sorted(
                             p.name for p in (folder / name).iterdir())}
        say("noise check, tiny")
        got = calibrate.run(folder / "calibration", panels=(2, 1), traps=(0, 0), power=0,
                            coins=70, years=1, draws=200, say=say)
        out["calibration"] = {k: got[k] for k in ("panels", "full", "noise")}
    return out


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up markets, temporary folder")
    parser.add_argument("--stage", choices=("tables", "coverage", "spreads", "calibrate", "run"))
    parser.add_argument("--step", choices=tuple(tables.STEPS), help="tables: only this step")
    parser.add_argument("--allow-missing", action="store_true",
                        help="tables: build although planned files are not on the disk")
    parser.add_argument("--end", default=BASE["dev_end"],
                        help="last day of data; later than 2024-12-31 is refused")
    parser.add_argument("--processes", type=int, default=2, choices=(1, 2, 3, 4))
    parser.add_argument("--folder", type=Path, help="check, calibrate: write here instead")
    parser.add_argument("--team", default="crypto_map runner")
    parser.add_argument("--panels", type=int, nargs=2, metavar=("MIDDLE_LONG", "SHORT"))
    parser.add_argument("--traps", type=int, nargs=2, metavar=("MIDDLE_LONG", "SHORT"))
    parser.add_argument("--power", type=int, help="calibrate: panels for each planted effect")
    parser.add_argument("--coins", type=int)
    parser.add_argument("--years", type=int)
    parser.add_argument("--only", help="calibrate: only panels with this text in their name")
    args = parser.parse_args(argv)
    if args.check == bool(args.stage):
        parser.error("give either --check or --stage")
    refuse_locked(args.end)
    if args.check:
        out = check(args.folder)
    elif args.stage == "tables":
        out = stage_tables(args)
    elif args.stage == "coverage":
        out = stage_coverage(args)
    elif args.stage == "spreads":
        out = spreads(tables.load(args.end))
    elif args.stage == "calibrate":
        small = any(x is not None for x in (args.panels, args.traps, args.power, args.coins,
                                            args.years, args.only))
        if not small:
            need_rulings()
        out = calibrate.run(args.folder or private() / "calibration", args.panels, args.traps,
                            args.power, args.coins, args.years, None, args.processes, say,
                            args.only)
    else:
        return stage_run(args)
    print(json.dumps(plain(out), indent=1))
    peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9
    kids = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1e9
    say(f"largest memory of one process: {max(peak, kids):.1f} GB")


if __name__ == "__main__":
    main()
