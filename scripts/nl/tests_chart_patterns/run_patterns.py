"""Run chart_patterns (plan: docs/research/next-level/prereg/chart_patterns.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_chart_patterns/run_patterns.py
    $PY $RUN --check               # made-up data, every step at small sizes, temporary folder
    $PY $RUN --stage coverage      # real data: counts and dates of bars only
    $PY $RUN --stage half_hours    # real data: cut the minute bars once (no outcome)
    $PY $RUN --stage calibrate     # made-up data: noise rate and power, stored for the run
                                   # (--part rules, real_size or readers: one part of it)
    $PY $RUN --stage run           # frozen plan only; finished fits are kept, a stopped run goes on

Statistics: docs/research/next-level/results/chart_patterns/; forecasts, networks and explanation
records: the store, nl_results/chart_patterns/ (never committed). The loaders refuse small and mid
caps after 2021 and the S&P 500 after 2016.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

for _k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS"):
    os.environ.setdefault(_k, "2")

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

ROOT = Path(__file__).resolve().parents[3]
for _p in (ROOT / "scripts" / "nl" / "data", ROOT / "scripts" / "nl", ROOT):
    if str(_p) not in sys.path:
        sys.path.insert(0, str(_p))

from tests_x_rs_short_map import data as sister  # noqa: E402
from tests_x_rs_short_map.run_map import plain, say, write  # noqa: E402

from tests_chart_patterns import data, describe, explain, fake, study, walk  # noqa: E402
from tests_chart_patterns import evaluate as pe  # noqa: E402
from tests_chart_patterns.models import Reader  # noqa: E402
from tests_chart_patterns.settings import CONFIG, ID  # noqa: E402

CAL, FIT, STATS = CONFIG["calibration"], CONFIG["fit"], CONFIG["stats"]
MAIN = [Reader("picture_small", "picture_small", pretrained=True),
        Reader("picture_large", "picture_large", pretrained=True),
        Reader("daily", "daily", pretrained=True),
        Reader("half_hour", "half_hour"),
        Reader("daily_levels", "daily", levels=True, pretrained=True),
        Reader("half_hour_levels", "half_hour", levels=True),
        Reader("curved", "curved")]
ENGINE = Reader("engine", "engine")
HALF_HOURS = ("L3", "half_hour_levels", "engine")           # read and compared where they have bars
BUYS = [f"{k}_{CONFIG['formation']['headline']}" for g, own in CONFIG["groups"].items()
        if g != CONFIG["bearish_group"] for k in own if k != "in_range"]
HEADLINE = [f"{k}_{CONFIG['formation']['headline']}" for k in (*pe.tg.SHAPES, "in_range")]


def results_dir() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


# ----------------------------------------------------------------------------------- learning
def learn_all(w: walk.World, large: walk.World | None, shelf: walk.Shelf, small: dict | None,
              beside: bool, tell=say) -> dict:
    """Every forecast: name -> Forecast. ``beside``: also the versions that are only described."""
    seeds = small["seeds"] if small else FIT["seeds"]
    kw = {"shelf": shelf, "small": small, "say": tell}
    out = {"L0": walk.linear(w, 12), "E0": walk.engine_baseline(w, 12)}
    for r in MAIN:
        starts = None
        if r.pretrained and large is not None:
            starts, _ = walk.shelved_nets(
                shelf, f"start_{r.name}", r, seeds, w.tape.where, small,
                lambda r=r: (walk.pretrain(r, large, seeds, tell, small, shelf,
                                          f"start_{r.name}"), []))
        out[r.name] = walk.learn(r, w, 12, seeds, starts=starts, **kw)
        few = seeds[: len(FIT["seeds_beside"])]
        if beside and starts and not r.levels:
            out[f"{r.name}_alone"] = walk.learn(r, w, 12, few, tag="_alone", **kw)
        if beside and r.name in CONFIG["walk"]["quarterly_for"]:
            out[f"{r.name}_quarterly"] = walk.learn(r, w, 3, few, starts=starts, tag="_q", **kw)
    if beside:
        out["L0_quarterly"] = walk.linear(w, 3)
        out["E0_curved"] = walk.curved_baseline(w, 12, HEADLINE)
    out["engine"] = walk.learn(ENGINE, w, 12, seeds, **kw)
    return out


def named(s: study.Study, got: dict) -> dict:
    """The forecasts as day x stock x horizon, under the names of the plan."""
    use, n = s.world.use, len(CONFIG["horizons"])
    z = {k: f.z[:, :, :n] for k, f in got.items() if not k.startswith("E0")}
    pairs = {"L1": ("picture_small", "picture_large"),
             "L1_alone": ("picture_small_alone", "picture_large_alone")}
    for k, parts in pairs.items():
        if all(p in z for p in parts):
            z[k] = np.stack([pe.combined([z[p][:, :, h] for p in parts], use)
                             for h in range(n)], axis=2)
    return {{"daily": "L2", "half_hour": "L3"}.get(k, k): v for k, v in z.items()}


def read_all(s: study.Study, got: dict, draws: int, full: bool = True,
             excluded: bool = False) -> dict:
    """All readings of parts L and E and their 18 tests."""
    rng = np.random.default_rng(CONFIG["seed"])
    z, head = named(s, got), CONFIG["horizons"].index(CONFIG["headline_horizon"])
    readings = {}
    for k, v in z.items():
        readings[k] = pe.read_forecast(s, v[:, :, head], z["L0"][:, :, head], 5, draws, rng, full,
                                         k in HALF_HOURS)
        if full:
            readings[k]["other_horizons"] = {
                h: pe.read_forecast(s, v[:, :, j], z["L0"][:, :, j], h, draws, rng, False,
                                    k in HALF_HOURS)
                for j, h in enumerate(CONFIG["horizons"]) if j != head}
    adds = {a: pe.difference(s, z[b][:, :, head], z[a][:, :, head], 5, draws, rng)
            for a, b in (("L2", "daily_levels"), ("L3", "half_hour_levels")) if b in z}
    # described: the word "shape" is used only for a reader that also beats the small network on
    # the plain numbers (its own random draws, so that no test changes)
    beside = np.random.default_rng([CONFIG["seed"], 1])
    curved = {k: pe.difference(s, z[k][:, :, head], z["curved"][:, :, head], 5, draws, beside)
              for k in ("L1", "L2", "L3") if k in z and "curved" in z}
    rates = walk.base_rates(s.world)
    rare = sorted({n for r in rates for n in r["not_learnable"]})
    exit_ = formation = None
    if "engine" in got:
        zz, z0 = got["engine"].z, got["E0"].z
        z1 = got["E0_curved"].z if "E0_curved" in got else None
        exit_ = pe.read_exit(s, s.world, zz, z0, draws, rng, z1)
        formation = pe.read_formation(s, s.world, zz, z0, rare, draws, rng, z1)
    return {"family": pe.family(readings, adds, exit_, formation, excluded), "readings": readings,
            "levels_add": adds, "minus_small_network": curved, "exit": exit_,
            "formation": formation, "base_rates": rates}


def falsifiers(rules: pd.DataFrame, got: dict) -> dict:
    """True: the claim is falsified (plan, front matter)."""
    t = got["family"].set_index("test")
    passed = ("L1", "L2", "L3")
    r = rules.set_index("test")

    def none(prefix):
        return not bool(r.loc[r.index.str.startswith(prefix), "passes"].any())

    return {"no_pattern_beats_a_random_stock": none("R1") and none("R2") and none("R3"),
            "volume_confirmation_adds_nothing": none("R4_volume"),
            "price_levels_say_nothing": none("V_break") and none("V_bounce") and none(
                "V_rejection") and none("V_leave") and none("V_air"),
            "learned_reader_adds_nothing": not any(t.loc[f"{k}_minus_L0", "in_set"]
                                                   for k in passed),
            "pattern_groups_say_nothing": none("G_"),
            "engine_reads_the_break_no_better_than_plain_numbers": not bool(
                t.loc["E_brier_better_than_E0", "in_set"]),
            "forecasting_the_break_does_not_pay": not bool(t.loc["E_top_after_costs",
                                                                 "part_passes"]),
            "formation_not_predictable": not any(t.loc[f"F_{g}_predictable", "in_set"]
                                                 for g in CONFIG["groups"]),
            "early_does_not_beat_waiting": not any(t.loc[f"F_{g}_early_beats_waiting", "in_set"]
                                                   for g in CONFIG["groups"]
                                                   if g != CONFIG["bearish_group"])}


def run_study(s: study.Study, large: walk.World | None, folder: Path, private: Path, runs: int,
              draws: int, small: dict | None, team: str | None, register: bool,
              version: str = "") -> dict:
    from tests_chart_patterns import books

    folder.mkdir(parents=True, exist_ok=True)
    cover = study.coverage_by_life(s)                       # before any outcome is read
    write(folder / "coverage.json", cover)
    say(f"half-hour coverage, ended against living series: largest gap {cover['largest_gap']:.3f}"
        + (": survivorship not excluded, L3 and the engine take no part" if cover["excluded"]
           else ""))
    rules = pe.rule_table(s, runs, draws)
    rules.to_csv(folder / "rules.csv", index=False)
    say(f"part R stored: {int(rules['passes'].sum())} of {len(rules)} pass")
    shelf = walk.Shelf(private / "fits", version)
    got = learn_all(s.world, large, shelf, small, beside=True)
    say("all fits done")
    read = read_all(s, got, draws, excluded=cover["excluded"])
    read["family"].to_csv(folder / "learned.csv", index=False)
    write(folder / "readings.json", {k: v for k, v in read.items() if k != "family"})
    write(folder / "fits.json", {k: f.log for k, f in got.items()})
    say("parts L and E stored")

    head = CONFIG["horizons"].index(CONFIG["headline_horizon"])
    z, rows = named(s, got), walk.test_rows(s.world.days)
    best = max(("L1", "L2", "L3"), key=lambda k: read["readings"][k]["minus_L0"]["t"])
    seen = describe.highest_ranked(s, s.world, best, z[best][:, :, head], folder)
    write(folder / "seen.json", seen)
    a, _, nets = got["engine"].nets[0]
    t, i = np.nonzero(walk.seen_by("engine", s.world)[rows])
    t = rows[t]
    x = describe.embed(ENGINE, next(iter(nets.values())), s.world, t, i)
    told = describe.clusters(s, s.world, x, t, i, draws)
    told.pop("label")
    write(folder / "clusters.json", told)
    readers = {r.name: (r, got[r.name]) for r in MAIN if r.kind != "curved"}
    shown = explain.write(s, s.world, private / "explain", readers, (ENGINE, got["engine"]),
                          (x, t, i))
    say(f"explanation records: {shown['records']}")

    fam, picks = read["family"], {}
    for k in ("L1", "L2", "L3"):
        if fam.loc[fam["part"] == k, "in_set"].all():
            picks[k] = (pe.top_mask(z[k][:, :, head], rows, s.world.use, CONFIG["readings"]["top"]),
                        CONFIG["headline_horizon"])
    if fam.loc[fam["part"] == "E", "in_set"].all():
        inside = s.world.use & s.world.half & (s.range.length > 0)
        p = got["engine"].z[:, :, pe.AT["exit_up"]]
        picks["E"] = (pe.top_mask(p, rows, inside, CONFIG["readings"]["top"]),
                      CONFIG["engine"]["hold"])
    made = books.run(s, rules, picks, draws, team, register, private / "books")
    write(folder / "books.json", made)
    return {"rules": {"tests": len(rules), "passes": rules.loc[rules["passes"], "test"].tolist(),
                      "too_few_events": rules.loc[rules["few"], "test"].tolist()},
            "learned": {"tests": len(fam), "in_set": fam.loc[fam["in_set"], "test"].tolist(),
                        "parts_that_pass": sorted(set(fam.loc[fam["part_passes"], "part"]))},
            "group_members": {g: {k: int(s.events[k][s.first:].sum()) for k in own if k in s.events}
                              for g, own in CONFIG["groups"].items()},
            "coverage": cover, "best_reader": best, "falsified": falsifiers(rules, read),
            "books": made,
            "explain": {"records": shown["records"]}}


# ---------------------------------------------------------------------------------- calibrate
def rules_panel(job) -> dict:
    seed, stocks, runs, effect = job
    g = fake.make(seed, stocks=stocks, pattern=effect)
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    s = study.prepare(p, g["extra"], g["minutes"], learn=False)
    t = pe.rule_table(s, runs, STATS["bootstrap_draws"], seed)
    b = t[t["test"].str.startswith("R1_base")]
    return {"seed": seed, "effect": effect, "tested": int((~t["few"]).sum()),
            "p_below": float((t.loc[~t["few"], "p"] < 0.05).mean()),
            "any_pass": bool(t["passes"].any()), "found": bool(b["passes"].any())}


def readers_panel(seed: int, effect: str, size: float, small: dict, stocks: int) -> dict:
    """The whole of parts L and E with small networks on one made-up panel."""
    g = fake.make(seed, stocks=stocks, **({effect: size} if effect else {}))
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    s = study.prepare(p, g["extra"], g["minutes"])
    got = learn_all(s.world, None, walk.Shelf(None), small, beside=False, tell=lambda *_: None)
    fam = read_all(s, got, STATS["bootstrap_draws"], full=False)["family"]
    price = fam[~fam["mechanical"]]                         # the rest is true on random prices too
    out = {"seed": seed, "effect": effect, "p_below": float((price["p"] < 0.05).mean()),
           "any_in_set": bool(price["in_set"].any()),
           "any_pass": bool(fam["part_passes"].any())}
    return out | {f"in_{r.test}": bool(r.in_set) for r in fam.itertuples()} | {
        f"mean_{r.test}": r.mean for r in fam.itertuples()}


def real_size_panel(job) -> dict:
    """Every confirmatory reading on a no-effect panel of the real width, with learners that cost
    little in the place of the networks: L1 the small network on the six numbers, L2 boosted trees
    on them, L2 with levels boosted trees on all of E0's numbers, L3 both where there are
    half-hours, the engine the curved E0 (exit and the patterns that give a buy signal).
    They know the same numbers a chart shows, so a reading that calls one of them right on random
    prices has the wrong null."""
    import torch

    seed, stocks = job
    torch.set_num_threads(2)
    g = fake.make(seed, stocks=stocks)
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    s = study.prepare(p, g["extra"], g["minutes"], where=torch.device("cpu"))
    w, quiet = s.world, lambda *_: None
    every = np.concatenate([w.x, w.more], axis=2)
    got = {"L0": walk.linear(w, 12), "E0": walk.engine_baseline(w, 12),
           "curved": walk.learn(MAIN[-1], w, 12, [1], walk.Shelf(None), say=quiet),
           "daily": walk.boosted_forecast(w, 12, w.x),
           "daily_levels": walk.boosted_forecast(w, 12, every),
           "half_hour": walk.boosted_forecast(w, 12, w.x, "half_hour"),
           "half_hour_levels": walk.boosted_forecast(w, 12, every, "half_hour"),
           "engine": walk.curved_baseline(w, 12, BUYS)}
    got["L1"] = got["curved"]
    read = read_all(s, got, STATS["bootstrap_draws"], full=False)
    fam = read["family"]
    price = fam[~fam["mechanical"]]
    raw = {f"described_{k}_{n}": read["readings"][k][n]["p"] for k in ("L0", "L1", "L2", "L3")
           for n in ("correlation", "raw_correlation", "raw_minus_L0", "top_before_costs")}
    return {"seed": seed, "any_in_set": bool(price["in_set"].any()),
            **{f"p_{r.test}": r.p for r in fam.itertuples()}, **raw}


def power_of_readings(panels: int, truths: list, stocks: int = 900, weeks: int = 151) -> dict:
    """Without networks: weekly correlations around a true value, with the spread that a common
    factor in returns gives. The spread is an assumption, printed with the result."""
    rng, out = np.random.default_rng(CONFIG["seed"]), {}
    month = np.repeat(np.arange(36), 5)[:weeks]
    spread = {"narrow": 0.05, "wide": 0.10}
    for word, sd in spread.items():
        sd = float(np.hypot(sd, 1 / np.sqrt(stocks)))
        out[word] = {"weekly_spread": sd, **{str(c): float(np.mean([
            pe.series_test(rng.normal(c, sd, weeks), month, 5, 500, rng)["p"] < 0.05
            for _ in range(panels)])) for c in [0.0, *truths]}}
    return out


def calibrate(folder: Path, processes: int, part: str = "all") -> dict:
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "calibration.json"
    old = json.loads(path.read_text()) if path.exists() else {}
    stamp = walk.code_key(walk.CHECK_FILES)
    out = old if old.get("code") == stamp else {"code": stamp}
    if part in ("all", "rules"):
        c = CAL["rules"]
        jobs = [(1000 + k, c["stocks"], STATS["placebo_runs"], 0.0) for k in range(c["panels"])]
        jobs += [(5000 + k, c["stocks"], STATS["placebo_runs"], e) for e in c["effects"]
                 for k in range(c["power_panels"])]
        with ProcessPoolExecutor(processes) as pool:
            t = pd.DataFrame(list(pool.map(rules_panel, jobs)))
        t.to_csv(folder / "calibration_rules.csv", index=False)
        none = t[t["effect"] == 0]
        out["rules"] = {"panels": len(none), "p_below_0.05": float(none["p_below"].mean()),
                        "panels_with_a_pass": float(none["any_pass"].mean()),
                        "power_base": {str(e): float(g["found"].mean())
                                       for e, g in t[t["effect"] > 0].groupby("effect")}}
    if part in ("all", "real_size"):
        c = CAL["real_size"]
        with ProcessPoolExecutor(processes) as pool:
            t = pd.DataFrame(list(pool.map(real_size_panel, [(3000 + k, c["stocks"])
                                                             for k in range(c["panels"])])))
        t.to_csv(folder / "calibration_real_size.csv", index=False)
        out["real_size"] = {"panels": len(t), "stocks": c["stocks"],
                            "panels_with_a_test_in_the_set": float(t["any_in_set"].mean()),
                            "share_of_p_below_0.05": {k: float((t[k] < 0.05).mean()) for k in t
                                                      if k.startswith(("p_", "described_"))}}
        write(path, out)
    if part in ("all", "readers"):
        c = CAL["readers"]
        jobs = [(2000 + k, "", 0.0) for k in range(c["panels"])]
        jobs += [(6000 + k, *e) for e in c["effects"].items() for k in range(c["power_panels"])]
        rows = []
        for job in jobs:
            rows.append(readers_panel(*job, c, c["stocks"]))
            say(f"  readers panel {len(rows)}/{len(jobs)}")
        t = pd.DataFrame(rows)
        t.to_csv(folder / "calibration_readers.csv", index=False)
        none = t[t["effect"] == ""]
        out["readers"] = {"panels": len(none), "p_below_0.05": float(none["p_below"].mean()),
                          "panels_with_a_test_in_the_set": float(none["any_in_set"].mean()),
                          "panels_with_a_pass": float(none["any_pass"].mean()),
                          "forming_predictable_without_an_effect": {
                              g: float(none[f"in_F_{g}_predictable"].mean())
                              for g in CONFIG["groups"]},
                          "planted": {e: {k[3:]: float(g[k].mean()) for k in g
                                          if k.startswith("in_")}
                                      for e, g in t[t["effect"] != ""].groupby("effect")}}
        out["power_of_readings"] = power_of_readings(CAL["readings_only"]["panels"],
                                                     CAL["readings_only"]["correlations"])
    parts = [out.get("rules"), out.get("readers"), out.get("real_size")]
    out["passed"] = all(parts) and out["rules"]["panels_with_a_pass"] <= CAL["panel_limit"] \
        and out["readers"]["panels_with_a_test_in_the_set"] <= CAL["panel_limit"] \
        and out["real_size"]["panels_with_a_test_in_the_set"] <= CAL["panel_limit"]
    write(path, out)
    return out


# ------------------------------------------------------------------------------------- stages
def coverage(end) -> dict:
    """Counts and dates of bars; no signal, no outcome."""
    from quantdesk import minute_store

    got = data.fetch(None, end)
    p = sister.from_panel(got["prices"], got["extra"])
    have = set(minute_store.tickers(source="alpaca"))
    with_minutes = np.array([n in have for n in p.names])
    years, out = p.days.year.to_numpy(), {"series": len(p.names),
                                          "with_a_minute_file": int(with_minutes.sum())}
    full = np.logical_and.reduce([np.isfinite(got["extra"][k][p.names].to_numpy(dtype=float))
                                  for k in data.OHLV])
    for y in np.unique(years):
        e = p.eligible[years == y]
        n = max(int(e.sum()), 1)
        out[str(y)] = {"stock_days": int(e.sum()), "a_day": float(e.sum(1).mean()),
                       "without_open_high_low": int((e & ~full[years == y]).sum()),
                       "share_with_minute_file": float((e & with_minutes).sum() / n)}
    large = data.fetch_large(None, CONFIG["pretrain"]["end"])
    b, use = data.large_of(large["prices"], large["extra"])
    out["pre_training"] = {str(y): int(use[b.days.year == y].sum()) for y in range(2005, 2017)}
    return out


def stage_run(args) -> None:
    from bench import guard

    from quantdesk import data_version

    private = data.cache_dir()
    if not (private / "calibration.json").exists():
        raise SystemExit("run --stage calibrate first")
    noise = json.loads((private / "calibration.json").read_text())
    if not noise.get("passed") or noise.get("code") != walk.code_key(walk.CHECK_FILES):
        raise SystemExit("the noise check did not pass, or not with this code: nothing run")
    if not CONFIG["minute_version"]:
        raise SystemExit("minute_version is not set: amend the plan and the config first")
    data_version.require(CONFIG["minute_version"])
    folder = results_dir()
    if (folder / "result.json").exists() and not args.overwrite:
        raise SystemExit(f"{folder} holds a result")
    got = guard.dev_panel(ID, data.fetch)                   # refuses a plan that is not frozen
    minutes = data.half_hours(args.end)
    panel = sister.from_panel(got.prices, got.extra)
    panel.bench = got
    s = study.prepare(panel, got.extra, minutes)
    first = guard.side_panel(ID, "sp500_pre_training", data.fetch_large)
    large = study.prepare_large(first.prices, first.extra)
    say("data ready")
    result = run_study(s, large, folder, private, STATS["placebo_runs"], STATS["bootstrap_draws"],
                       None, args.team, True, json.dumps(CONFIG["data_versions"])
                       + CONFIG["minute_version"])
    result = {"id": ID, "tier": None, "calibration": noise, **result,
              "registry_rows": register(folder, args.team)}
    write(folder / "result.json", result)
    say(f"written: {folder}")


def register(folder: Path, team: str) -> int:
    """One row per test. Rows this code has written before (a run that was stopped after them) are
    not written again. Returns the number of rows this code has in the register."""
    from bench import engine, prereg, registry

    code = walk.code_key(walk.CHECK_FILES)
    old = registry.read()
    done = set(old.loc[old["candidate"] == ID, "params"])
    pre = prereg.load(ID)
    period = f"{pre.dev_start}:{pre.dev_end}"
    rules, learned = (pd.read_csv(folder / f"{k}.csv") for k in ("rules", "learned"))
    rows = [(r.family, r.test, getattr(r, "e1", np.nan), r.p, r.passes) for r in rules.itertuples()]
    rows += [(r.part, r.test, r.mean, r.p, r.part_passes) for r in learned.itertuples()]
    new = [(engine.RunInfo(team=team, candidate=ID, hypothesis_id=str(a), purpose="dev",
                           params={"test": b, "code": code}), pre.dataset, period, None,
            f"{c:.5f}, p {d:.4f}; {'passes' if e else 'open'}") for a, b, c, d, e in rows]
    new = [r for r in new if registry.params_json(r[0].params) not in done]
    registry.record_many(new)
    return len(rows)


def check(folder: Path | None = None, stocks: int = 150) -> dict:
    """Every step on small made-up data. The planted effects are not meant to be found."""
    began = time.time()
    folder = folder or Path(tempfile.mkdtemp(prefix="chart_patterns_"))
    small = {**CAL["readers"], "most_epochs": 1, "seeds": [1], "rates": [0.001]}
    g = fake.make(11, stocks=stocks, pattern=0.02, shape=0.004)
    p = sister.from_panel(g["prices"], g["extra"], g["minutes"])
    s = study.prepare(p, g["extra"], g["minutes"])
    large = study.prepare_large(*fake.make_large(12, 60))
    got = run_study(s, large, folder / "results", folder / "private", 100, 200, small, None, False)
    return {"folder": str(folder), "seconds": round(time.time() - began),
            "files": sorted(str(f.relative_to(folder)) for f in folder.rglob("*")
                            if f.is_file() and f.suffix != ".pt" and "records/" not in str(f)
                            and "later/" not in str(f)), **got}


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="made-up data, temporary folder")
    parser.add_argument("--stage", choices=("coverage", "half_hours", "calibrate", "run"))
    parser.add_argument("--part", choices=("all", "rules", "real_size", "readers"), default="all",
                        help="of the noise check")
    parser.add_argument("--end", default=CONFIG["dev_end"],
                        help="last day of data; later than 2021-12-31 is refused")
    parser.add_argument("--processes", type=int, default=3, choices=(1, 2, 3, 4, 5, 6))
    parser.add_argument("--team", default="chart_patterns runner")
    parser.add_argument("--overwrite", action="store_true")
    args = parser.parse_args(argv)
    if args.check == bool(args.stage):
        parser.error("give either --check or --stage")
    data.refuse_locked(args.end)
    if args.check:
        print(json.dumps(plain(check()), indent=1))
    elif args.stage == "coverage":
        print(json.dumps(plain(coverage(args.end)), indent=1))
    elif args.stage == "half_hours":
        from quantdesk import data_version

        if CONFIG["minute_version"]:
            data_version.require(CONFIG["minute_version"])
        got = data.fetch(None, args.end)
        p = sister.from_panel(got["prices"], got["extra"])
        data.build_half_hours(p.names, p.days, args.end, say)
    elif args.stage == "calibrate":
        print(json.dumps(plain(calibrate(data.cache_dir(), args.processes, args.part)), indent=1))
    else:
        stage_run(args)


if __name__ == "__main__":
    main()
