"""The noise check and the power table, on made-up markets of the real size (plan, section 7).

    cheap      M0 and M1 with all schedules, and the whole search with its judging years
    networks   M0 to M3, one seed, the monthly update as headline, and the clusters
    power      the same models with one planted effect; networks where the settings name it

One made-up market is one job. Its readings are stored as soon as it is ready, under the hash of
code and settings, so the check can be stopped and started again and a later edit voids it. The fits
of a network job are kept until the job is done.
"""

from __future__ import annotations

import json
import shutil
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_base import readings as rd
from scipy.stats import t as student

from . import evaluate as ev
from . import made_up, pipeline
from . import walk as wk
from .search import correlation
from .settings import CONFIG, HOURS, code_state

CAL = CONFIG["calibration"]
KEEP = ("name", "test", "kind", "model", "feature", "horizon", "p", "estimate", "low", "high", "t",
        "p_e1", "p_eb", "in_set", "steady", "enough", "direction", "found", "confirmed",
        "beside_neutral")


def jobs(cheap: int, networks: int, power: int | dict) -> list[dict]:
    """``power``: panels for each size of a planted effect, one number or one by effect. The seeds
    from 3000 on were looked at before the rulings: the check uses others."""
    out = [{"kind": "cheap", "name": "none", "seed": 3100 + k} for k in range(cheap)]
    out += [{"kind": "networks", "name": "none", "seed": 4000 + k} for k in range(networks)]
    for i, (name, sizes) in enumerate(CAL["effects"].items()):
        out += [{"kind": "power", "name": name, "size": x, "seed": 6000 + 1000 * i + 100 * j + k}
                for j, x in enumerate(sizes)
                for k in range(power[name] if isinstance(power, dict) else power)]
    return out


def job_name(j: dict) -> str:
    return "_".join(str(j[k]) for k in ("kind", "name", "size", "seed") if k in j)


def _rows(t: pd.DataFrame) -> list[dict]:
    return t[[c for c in KEEP if c in t]].to_dict("records")


def one_job(args: tuple) -> str:
    """``args``: job, folder, size of the market, draws, device."""
    job, folder, market, draws, device = args
    path = Path(folder) / f"{job_name(job)}.json"
    if path.exists():
        return path.name
    began, kind = time.time(), job["kind"]
    shelf = Path(folder) / "fits" / job_name(job)
    with np.errstate(all="ignore"):
        effects = {job["name"]: job["size"]} if kind == "power" else None
        w = made_up.world(job["seed"], 60 if kind == "power" else 5, effects, **market)
        cheap = kind == "cheap" or (kind == "power" and job["name"] not in CAL["power_networks"])
        which = ("M0", "M1") if cheap else ("M0", "M1", "M2")
        schedules = tuple(CONFIG["walk"]["schedules"]) if kind == "cheap" else ("yearly",) \
            if cheap else tuple(CAL["network_schedules"])
        fits = pipeline.fit(w, wk.Shelf(None if kind == "cheap" else shelf, "made_up"), which=which,
                            schedules=schedules, seeds=1, device=device, talk=False,
                            importance=False)
        tests = ev.family(fits.g, fits.judges, draws)
        out = {**job, "tests": _rows(tests), "beside": _beside(fits)}
        if kind != "power":                                 # there the question is the models
            found = pipeline.discover(w, fits.g, draws, fits if kind != "cheap" else None)
            out |= {"screen": _rows(found.screen), "judged": _rows(found.judged)}
    out |= {"rows": len(fits.t.m), "seconds": time.time() - began,
            "fit_seconds": sum(x["seconds"] for x in fits.f.log)}
    part = path.with_suffix(".part")
    part.write_text(json.dumps(plain(out)))
    part.replace(path)
    shutil.rmtree(shelf, ignore_errors=True)
    return path.name


def _beside(fits: pipeline.Fits) -> list[dict]:
    """Readings whose null is looked at although nothing is tested on them. "By construction": the
    forecast against what the coins earn on average in this made-up market."""
    j, g = fits.judges.get(CONFIG["walk"]["headline"]) or fits.judges["yearly"], fits.g
    out = []
    for h in HOURS:
        k = j.k[h]
        use, f = g.use[k], made_up.expected(g, h)[k]
        sure = {"e1": rd.e1(f, use, g.cls[k]), "eb": rd.eb(f, use, g.beta[k])}
        for m in j.z:
            b, z = j.book(m, h), j.forecast(m, h)
            for name, x in (
                    ("spread, by construction", ev.spread(g, k, j.flat[m, h], sure["eb"]).x),
                    ("book, e1 by construction", ev.mean_of(sure["e1"], b.held)),
                    ("book, eb by construction", ev.mean_of(sure["eb"], b.held)),
                    ("rank correlation, neutral", correlation(j.flat[m, h], g.eb[h][k], use)),
                    ("book before costs, e1", b.gross["e1"].x),
                    ("book before costs, eb", b.gross["eb"].x),
                    ("forecast with volatility", correlation(z, g.vol[k], use)),
                    ("forecast with beta", correlation(z, g.beta[k], use))):
                out.append({"name": f"{name}, {m} {h}h", "estimate": float(np.nanmean(x))
                            if np.isfinite(x).any() else np.nan})
    return out


# -------------------------------------------------------------------------------------- summary
def table(done: list[dict], part: str) -> pd.DataFrame:
    return pd.DataFrame([{**r, "job": d["kind"], "effect": d["name"], "size": d.get("size", 0.0),
                          "seed": d["seed"]} for d in done for r in d.get(part, [])])


def over_panels(t: pd.DataFrame, by: str = "name") -> pd.DataFrame:
    """Mean estimate of every reading over the markets and its t."""
    out = []
    if not len(t):
        return pd.DataFrame(columns=["name", "panels", "mean", "error", "t"])
    for name, g in t.groupby(by, sort=False):
        x = g["estimate"].astype(float).dropna()
        if len(x) >= 3 and x.std() > 0:
            out.append({"name": name, "panels": len(x), "mean": float(x.mean()),
                        "error": float(x.std() / np.sqrt(len(x))),
                        "t": float(x.mean() / x.std() * np.sqrt(len(x)))})
    return pd.DataFrame(out, columns=["name", "panels", "mean", "error", "t"])


def rounded_up(x: float) -> float:
    """To two digits, away from zero."""
    if not x > 0:
        return 0.0
    unit = 10.0 ** (np.floor(np.log10(x)) - 1)
    return float(f"{np.ceil(x / unit) * unit:.3g}")


def leaning(parts: list[tuple]) -> pd.DataFrame:
    """``parts``: (group, table of :func:`over_panels`, sides of the test). Fails: the mean, less
    the margin in force, has a t above what a clean set of so many looks exceeds in 5% of cases (the
    limit of the map). A one-sided test can only fail on its good side."""
    t = pd.concat([x.assign(group=g, sides=n) for g, x, n in parts if len(x)] or [
        pd.DataFrame(columns=["name"])], ignore_index=True)
    if not len(t):
        return t
    size = t["mean"].abs().where(t["sides"] == 2, t["mean"])
    t["margin_in_force"] = t["name"].map(CONFIG["margins"]).astype(float).fillna(0.0)
    t["t_after_margin"] = (size - t["margin_in_force"]) / t["error"]
    t["limit"] = student.ppf(1 - 0.05 / 2 / len(t), t["panels"] - 1)
    t["fails"] = t["t_after_margin"] > t["limit"]
    t["margin_by_the_rule"] = [rounded_up(m + 2 * e) if f else 0.0 for m, e, f in zip(
        size, t["error"], t["fails"], strict=True)]
    return t


def summary(done: list[dict]) -> dict:
    tests, looks, judged, beside = (table(done, k) for k in ("tests", "screen", "judged", "beside"))
    out: dict = {"panels": pd.Series([d["kind"] for d in done]).value_counts().to_dict(),
                 "minutes_a_panel": {k: float(np.mean([d["seconds"] for d in done
                                                       if d["kind"] == k]) / 60)
                                     for k in {d["kind"] for d in done}}, "reasons": []}
    # cheap learners and the search
    c = tests[(tests["job"] == "cheap") & tests["enough"].astype(bool)] if len(tests) else tests
    if len(c):
        s, d = looks[looks["job"] == "cheap"], judged[(judged["job"] == "cheap")
                                                      & (judged["kind"] == "feature")]
        every = pd.concat([c["p"], s["p"], d["p"]]) if len(d) else pd.concat([c["p"], s["p"]])
        books = c[c["test"].isin(["book", "beats ridge", "refit"])]
        hit = books.groupby("seed")["in_set"].any()
        hit2 = (d.groupby("seed")["confirmed"].any() if len(d) else hit * False).reindex(
            hit.index).fillna(False).astype(bool)
        got = {"share_p_below_0.05": float((every < 0.05).mean()),
               "by_group": {**{k: float((g["p"] < 0.05).mean()) for k, g in c.groupby("test")},
                            "search": float((s["p"] < 0.05).mean()),
                            "judging years": float((d["p"] < 0.05).mean()) if len(d) else None},
               "by_test": {k: float((g["p"] < 0.05).mean()) for k, g in c.groupby("name")},
               "panels_with_a_find_on_books": float(hit.mean()),
               "panels_with_a_confirmed_feature": float(hit2.mean()),
               "panels_with_any": float((hit | hit2).mean()),
               "panels_with_a_find_on_spreads": float(c[c["test"] == "spread"].groupby("seed")[
                   "in_set"].any().mean()),
               "features_judged_a_panel": float(len(d) / max(s["seed"].nunique(), 1))}
        out["cheap"] = got
        if got["share_p_below_0.05"] > CAL["limit_p"]:
            out["reasons"].append("cheap learners: more small p-values than allowed")
        if got["panels_with_any"] > CAL["limit_panels"]:
            out["reasons"].append("cheap learners: a pass in too many panels")
    # networks
    n = tests[(tests["job"] == "networks") & (tests["model"].isin(["M2", "M3"])
                                              | (tests["test"] == "refit"))
              & tests["enough"].astype(bool)] if len(tests) else tests
    own = judged[(judged["job"] == "networks") & (judged["kind"] == "cluster")] if len(
        judged) else judged
    if len(n):
        seen = n[(n["model"] == "M2") & (n["test"] == "spread")]
        low = {k: float((g["p"] < 0.05).mean()) for k, g in seen.groupby("name")}
        out["networks"] = {"share_p_below_0.05": float((n["p"] < 0.05).mean()),
                           "clusters_p_below_0.05": float((own["p"] < 0.05).mean()) if len(own)
                           else None, "panels_with_p_below_0.05": low}
        out["reasons"] += [f"networks: {k} has p below 0.05 in too many panels" for k, v in
                           low.items() if v >= CAL["m2_fails_from"] - 1e-9]
    # the mean of every confirmatory reading over the markets, one limit for all looks together
    t = leaning([("ridge and trees", over_panels(c), 1), ("networks", over_panels(n), 1),
                 ("networks", over_panels(own), 2)])
    if len(t):
        out["lean"] = {"looks": len(t), "table": t.to_dict("records")}
        out["reasons"] += [f"{r.group}: {r.name_}" for r in t.rename(columns={
            "name": "name_"}).itertuples() if r.fails]
    if len(beside):
        out["beside"] = {k: over_panels(x).to_dict("records") for k, x in beside[
            beside["job"] != "power"].groupby("job")}
    p = tests[tests["job"] == "power"] if len(tests) else tests
    if len(p):
        out["power"] = {f"{k} {x:g}": {
            name: {"alone": float((g["p"] < 0.05).mean()), "in_the_set": float(g["in_set"].mean()),
                   "estimate": float(g["estimate"].astype(float).mean())}
            for name, g in own.groupby("name", sort=False) if g["enough"].any()}
            for (k, x), own in p.groupby(["effect", "size"])}
    out["passed"] = bool("cheap" in out and "networks" in out and not out["reasons"])
    return out


# ------------------------------------------------------------------------------------------ run
def run(folder: Path, cheap=None, networks=None, power=None, coins=None, start=None, end=None,
        draws=None, processes: int = 2, device=None, only: str | None = None, say=wk.say) -> dict:
    """All jobs that are not stored yet, then the summary. ``full`` in it: the plan's sizes."""
    state = code_state()
    plan = {"cheap": CAL["cheap"], "networks": CAL["networks"], "power": CAL["power"],
            "coins": CAL["coins"], "start": CAL["start"], "end": CAL["end"],
            "draws": CAL["bootstrap_draws"]}
    asked = {"cheap": cheap, "networks": networks, "power": power, "coins": coins, "start": start,
             "end": end, "draws": draws}
    size = {k: plan[k] if v is None else v for k, v in asked.items()}
    full = size == plan and only is None
    tag = "_".join(str(size[k]) for k in ("coins", "start", "end", "draws"))
    where = Path(folder) / state[:12] / tag                 # jobs of the plan's size are shared
    where.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(size["cheap"], size["networks"], size["power"])
            if only is None or only in job_name(j)]
    market = {k: size[k] for k in ("coins", "start", "end")}
    args = [(j, str(where), market, size["draws"], device) for j in todo
            if not (where / f"{job_name(j)}.json").exists()]
    say(f"{len(todo)} made-up markets, {len(args)} left; {where}")
    began = time.time()
    light = [a for a in args if a[0]["kind"] == "cheap"]
    if light:
        with ProcessPoolExecutor(processes) as pool:
            for i, name in enumerate(pool.map(one_job, light), 1):
                say(f"  {i}/{len(light)} {name}, {(time.time() - began) / 60:.0f} minutes")
    for a in args:                                          # one at a time on the graphics chip
        if a[0]["kind"] != "cheap":
            say(f"  {one_job(a)}, {(time.time() - began) / 60:.0f} minutes")
    if code_state() != state:
        raise SystemExit("the code changed while the check ran: no summary written")
    done = [json.loads((where / f"{job_name(j)}.json").read_text()) for j in todo]
    out = {"code_state": state, "full": full, **size, "minutes": (time.time() - began) / 60,
           **summary(done)}
    (where / "summary.json").write_text(json.dumps(plain(out), indent=1) + "\n")
    if full:
        (Path(folder) / "calibration.json").write_text(json.dumps(plain(out), indent=1) + "\n")
    return out


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return float(f"{float(x):.6g}") if np.isfinite(x) else None
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x
