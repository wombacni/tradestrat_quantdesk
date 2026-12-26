"""The noise check on made-up markets only (plan, section 5): three parts, power, times.

    rules      the 40 rules on markets of the real width, without an effect and with planted ones
    real_size  every test of the engine at the real width, boosted trees in the networks' place
    networks   the whole engine with small networks, without an effect and with the planted balance

One market is one file under the hash of code and settings: a stopped check goes on, an edit voids
it.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_base import stats
from tests_chart_patterns.pictures import device
from tests_crypto_map.calibrate import plain

from . import evaluate as ev
from . import fake, learn, nets, study
from .charts import market
from .settings import (
    CONFIG,
    SIZES,
    code_state,
    engine_tests,
    geometry_tests,
    rule_tests,
    spec,
)

CAL = CONFIG["calibration"]
PARTS = ("rules", "real_size", "networks")
# what a planted effect should make true
TARGETS = {"base": ["R1_h4_base", "R1_d1_base", "G_h4_range", "G_d1_range"],
           "accumulation": ["R2_h4_accumulation", "R2_d1_accumulation"],
           "forced": ["G_h4_reversal", "G_d1_reversal"],
           "balance": ["E2_h4", "E3_h4", "S_h4", "E2_d1", "E3_d1", "S_d1"]}


def quiet(*_) -> None:
    return None


# ------------------------------------------------------------------------------------ the jobs
def jobs(sizes: dict) -> list[dict]:
    """``sizes``: part -> (panels without an effect, panels for each planted size)."""
    out = []
    for k, part in enumerate(PARTS):
        if part not in sizes:
            continue
        n, power = sizes[part]
        out += [{"part": part, "effect": "", "size": 0.0, "seed": 1000 * (k + 1) + j}
                for j in range(n)]
        if part == "rules":
            planted = [(e, x) for e, xs in CAL["effects"].items() for x in xs]
        else:
            planted = [("balance", CAL["balance"])] if part == "networks" else []
        out += [{"part": part, "effect": e, "size": x, "seed": 10000 * (k + 1) + 100 * a + j}
                for a, (e, x) in enumerate(planted) for j in range(power)]
    return out


def job_name(j: dict) -> str:
    return "_".join(str(x) for x in (j["part"], j["effect"], j["size"] or "", j["seed"]) if x)


def made(job: dict, coins: int, start: str, um: bool = False):
    effects = {job["effect"]: job["size"]} if job["effect"] else None
    return fake.world(job["seed"], coins, start, CAL["end"], CAL["fine_minutes"], effects, um)


def studies_of(w, learn_: bool, where=None, processes: int = 1) -> dict:
    m = market(w)
    return {n: study.prepare(m, spec(n, CAL["fine_minutes"]), learn_, where=where,
                             processes=processes) for n in SIZES}


def cheap(s: study.Study) -> tuple[dict, list]:
    """The forecasts of the engine's tests with trees on the numbers of E0 in the networks' place.
    They know what a chart shows, so a reading that calls them right on made-up prices has the
    wrong null."""
    rare = learn.rare(s.world)
    buys = sorted({learn.tg.FORMED.index(n) for g in CONFIG["early"]["groups"]
                   for n in ev.members(g, rare)})
    z = learn.plain(s.world, True, buys, trees=True)
    e0 = learn.plain(s.world, True, [])
    return {"engine": learn.Forecast(z, z, [], []),
            "minus": learn.Forecast(learn.plain(s.world, False, [], trees=True), None, [], []),
            "E0": e0, "E0_minus": learn.plain(s.world, False, [], narrow=True)}, rare


def begun(w, small: dict | None, shelf=None, say=quiet) -> dict:
    """The pre-training of both engines, before any other chart is cut: the 1-hour charts are the
    largest tables of the run and are gone when this returns. ``small`` None: the plan's sizes."""
    stop, c = f"{CONFIG['walk']['test_years'][-1]}-01-01", small or CONFIG["walk"]

    def charts_():
        m = market(w, stop=stop)
        return study.prepare(m, spec("h1", _fine(m)), rules=False, stop=stop).world
    return learn.pretrain([(nets.ENGINE, c["seeds"]), (nets.MINUS, c["seeds_minus"])], charts_,
                          device(), shelf, small, say)


def small_networks(first: dict, studies: dict, small: dict | None, shelf=None, say=quiet
                   ) -> tuple[dict, dict]:
    """(bar size -> forecasts, bar size -> patterns too rare to learn) with networks of ``small``
    sizes that start from ``first`` (:func:`begun`); ``small`` None: the plan's sizes."""
    worlds, c = {k: s.world for k, s in studies.items()}, small or CONFIG["walk"]
    engine, minus = (learn.networks(r, first[r.name], worlds, c[k], shelf, small, say)
                     for r, k in ((nets.ENGINE, "seeds"), (nets.MINUS, "seeds_minus")))
    out, rare = {}, {}
    for k, x in worlds.items():
        rare[k] = learn.rare(x)
        out[k] = {"engine": engine[k], "minus": minus[k], "E0": learn.plain(x, True),
                  "E0_minus": learn.plain(x, False, [], narrow=True)}
        say(f"  plain numbers {k}: done")
    return out, rare


def _fine(m) -> int:
    return int((m.source.times[1] - m.source.times[0]).total_seconds() // 60)


def one_panel(args: tuple) -> str:
    """One made-up market, start to p-values. The network part uses the graphics chip."""
    job, folder, coins, draws, start = args
    path = Path(folder) / f"{job_name(job)}.csv"
    if path.exists():
        return path.name
    began, part = time.time(), job["part"]
    with np.errstate(all="ignore"):
        w = made(job, coins, start)
        if part == "rules":
            studies = studies_of(w, False)
            results = ev.all_rules(studies)
            tests = [t for s in SIZES for t in rule_tests(s)]
        else:
            import torch

            first = begun(w, CAL["networks"]) if part == "networks" else None
            studies = studies_of(w, True, torch.device("cpu") if part == "real_size" else None)
            results = {}
            if part == "real_size":
                torch.set_num_threads(2)
                got, rare = {}, {}
                for k, s in studies.items():
                    got[k], rare[k] = cheap(s)
            else:
                got, rare = small_networks(first, studies, CAL["networks"])
            for k, s in studies.items():
                results |= ev.engine_results(s, got[k], rare[k])
            tests = [t for s in SIZES for t in (*engine_tests(s), *geometry_tests(s))]
        t = ev.table(results, studies, tests, draws, job["seed"])
        t = ev.confirm(t, studies, {} if part == "rules" else got, {} if part == "rules" else rare,
                       draws, job["seed"])
        if part == "rules" and job["effect"] == "forced":   # O12: the climax alone, described
            for k, s in studies.items():
                r = ev.Result(rule_tests(k)[0], [ev.event_sample(
                    s, s.events["selling_climax"], None, s.frame.eb(ev.H))], None)
                t = pd.concat([t, pd.DataFrame([ev.row(r, s, draws, 1) | {
                    "test": f"beside_{k}_selling_climax", "control": "beside"}])])
    t = t.assign(**{f"job_{k}": v for k, v in job.items()}, seconds=time.time() - began)
    part_file = path.with_suffix(".part")
    t.to_csv(part_file, index=False)
    part_file.replace(path)
    return path.name


# --------------------------------------------------------------------------------- the summary
def finds(p: pd.Series) -> bool:
    return bool(stats.benjamini_hochberg(p.to_numpy(float)).any())


def planned() -> list[str]:
    """The markets of the whole check at the plan's size, by name."""
    return [job_name(j) for j in jobs({p: (CAL[p]["panels"], CAL[p].get("power_panels", 0))
                                       for p in PARTS})]


def summary(folder: Path, meta: dict) -> dict:
    """Every limit has to be evaluated: a part without a p-value, a p that is no number or a planted
    effect that was not looked for is a reason to fail. ``complete``: every planned market is
    there, not only one of each part."""
    files = sorted(folder.glob("*.csv"))
    f = pd.concat([pd.read_csv(x) for x in files], ignore_index=True)
    f["job_effect"] = f["job_effect"].fillna("")
    out, reasons = {**meta, "panels": len(files)}, []
    for part, g in f.groupby("job_part"):
        none, price = g[g["job_effect"] == ""], g["control"] == "price"
        p = none[price & none["enough"].astype(bool)]
        one: dict = {"panels": int(none["job_seed"].nunique()),
                     "seconds_a_panel": float(g.groupby(["job_effect", "job_size", "job_seed"])[
                         "seconds"].first().mean())}
        if price.any() and none.loc[price.reindex(none.index), "p"].isna().any():
            reasons.append(f"{part}: a p-value is no number")
        if not len(p):
            reasons.append(f"{part}: no test had enough events on markets without an effect")
        else:
            one["never_enough_events"] = sorted(set(none.loc[price.reindex(none.index), "test"])
                                                - set(p["test"]))
            hit = none[price].groupby("job_seed")["p"].apply(finds)
            one |= {"p_below_0.05": float((p["p"] < 0.05).mean()),
                    "by_test": (p["p"] < 0.05).groupby(p["test"]).mean().round(3).to_dict(),
                    "panels_with_a_find": float(hit.mean())}
            z = (p["estimate"] / p["error"]).groupby(p["test"]).agg(["mean", "std", "count"])
            lean = z["mean"] / z["std"] * np.sqrt(z["count"])
            one["largest_lean_t"] = lean.reindex(lean.abs().sort_values(ascending=False).index
                                                 ).head(5).round(2).to_dict()
            if one["p_below_0.05"] > CAL["limit_p"]:
                reasons.append(f"{part}: {one['p_below_0.05']:.1%} of p-values below 0.05")
            if one["panels_with_a_find"] > CAL["limit_panels"]:
                reasons.append(f"{part}: {one['panels_with_a_find']:.0%} of panels with a find")
        geometry = none[none["control"] == "geometry"]
        if len(geometry):                                   # true without any effect on prices
            one["geometry_found_without_an_effect"] = geometry.groupby("test")["in_set"].mean(
            ).round(2).to_dict()
        one["planted"] = {}
        for (e, x), q in g[g["job_effect"] != ""].groupby(["job_effect", "job_size"]):
            q = q[q["test"].isin(TARGETS[e]) | (q["control"] == "beside")]
            one["planted"][f"{e} {x:g}"] = {k: {
                "found": float((v["in_set"] if v["control"].iloc[0] == "price" else v["p"] < 0.05
                                ).mean()), "alone": float((v["p"] < 0.05).mean()),
                "estimate": float(v["estimate"].mean()), "events": float(v["events"].mean()),
                "found_with_80": float(v["found_with_80"].mean())}
                for k, v in q.groupby("test")}
        out[part] = one
    out["balance_found"] = balance_found(f)
    if out["balance_found"] is None:
        reasons.append("the planted balance was not looked for")
    elif out["balance_found"] < CAL["networks"]["least_found"]:
        reasons.append(f"the planted balance was found in {out['balance_found']} panels only")
    out["missing"] = len(set(planned()) - {x.stem for x in files})
    out["complete"] = bool(meta["full"]) and not out["missing"]
    out["passed"], out["reasons"] = out["complete"] and not reasons, reasons
    return out


def balance_found(f: pd.DataFrame) -> int | None:
    """Panels in which E2 and E3 both find the planted balance on one bar size, as a pass asks."""
    q = f[(f["job_part"] == "networks") & (f["job_effect"] == "balance")]
    got = [q.loc[q["test"].isin([f"E2_{k}", f"E3_{k}"])].groupby("job_seed")["in_set"].agg(
        lambda x: len(x) == 2 and bool(x.all())) for k in SIZES]
    return int(pd.concat(got, axis=1).any(axis=1).sum()) if len(q) else None


def run(folder: Path, parts=PARTS, panels: int | None = None, power: int | None = None,
        coins: int | None = None, start: str | None = None, draws: int | None = None,
        processes: int = 2, say=print) -> dict:
    state, full = code_state(), all(x is None for x in (panels, power, coins, start, draws))
    sizes = {p: (CAL[p]["panels"] if panels is None else panels,
                 CAL[p].get("power_panels", 0) if power is None else power) for p in parts}
    where = Path(folder) / state[:12] / ("full" if full else
                                         f"c{coins}_{start}_{draws or CAL['draws']}")
    where.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(sizes) if not (where / f"{job_name(j)}.csv").exists()]
    say(f"{len(todo)} made-up markets to go; {where}")
    began = time.time()

    def args(j):
        return (j, str(where), coins or CAL[j["part"]]["coins"], draws or CAL["draws"],
                start or CAL["start"])
    chip = [j for j in todo if j["part"] == "networks"]     # one at a time: they share one chip
    rest = [j for j in todo if j["part"] != "networks"]
    done = 0
    if rest:
        with ProcessPoolExecutor(processes) as pool:
            for _ in pool.map(one_panel, [args(j) for j in rest]):
                done += 1
                say(f"  {done}/{len(todo)}, {(time.time() - began) / 60:.0f} minutes")
    for j in chip:
        one_panel(args(j))
        done += 1
        say(f"  {done}/{len(todo)}, {(time.time() - began) / 60:.0f} minutes")
    if code_state() != state:
        raise SystemExit("the code changed while the check ran: no summary written")
    out = plain(summary(where, {"code_state": state, "full": full,
                                "draws": draws or CAL["draws"]}))
    (where / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    if full:
        (Path(folder) / "calibration.json").write_text(json.dumps(out, indent=1) + "\n")
    return out
