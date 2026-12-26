"""The noise check and the power table, on made-up markets of the real size (plan, section 7).

    cheap      M0 and M1 with all schedules, and the whole search with its judging years
    networks   M0 to M3, one seed, the monthly update as headline, and the clusters
    power      the same models with one planted effect; networks where the settings name it

They run in this order. Once all cheap panels are there the margins are derived from them, by the
rule of the plan, and written to ``margins.json``; the dear panels start only if the cheap ones hold
their limits. The panels themselves know no margins, so a margin never voids one, and the shares of
small p-values are read without margins, which is the stricter way.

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
from scipy.stats import binom
from scipy.stats import t as student

from . import evaluate as ev
from . import made_up, pipeline
from . import walk as wk
from .library import NAMES
from .search import correlation
from .settings import CONFIG, HOURS, code_state

CAL = CONFIG["calibration"]
KEEP = ("name", "test", "kind", "model", "feature", "horizon", "p", "estimate", "low", "high", "t",
        "p_e1", "p_eb", "in_set", "steady", "enough", "direction", "found", "confirmed",
        "beside_neutral", "net_of_beta", "same_volatility")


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


LOOKS = len(NAMES) * len(CONFIG["search"]["horizons"])


def must_be_read(kind: str) -> list[str]:
    """The tests that every panel of this kind has to answer: a gate on a test that was not
    computed would pass by itself."""
    own = ("M0", "M1") if kind == "cheap" else ("M2", "M3")
    schedules = CONFIG["walk"]["schedules"] if kind == "cheap" else CAL["network_schedules"]
    return [f"{test} {m} {h}h" for h in HOURS for m in own for test in (
        "spread", "book", "beats ridge") if (test, m) != ("beats ridge", "M0")] + [
        f"{s} minus yearly" for s in schedules if s != "yearly"]


def not_read(tests: pd.DataFrame, done: list[dict]) -> list[str]:
    """Tests that some panel left without enough events or without a p-value."""
    out = []
    for kind in ("cheap", "networks"):
        panels = sum(d["kind"] == kind for d in done)
        if not panels:
            continue
        t = tests[tests["job"] == kind] if len(tests) else tests
        good = t[t["enough"].astype(bool) & np.isfinite(t["p"].astype(float))] if len(t) else t
        count = good["name"].value_counts() if len(good) else {}
        out += [f"{kind}: {name} was read in {count.get(name, 0)} of {panels} panels"
                for name in must_be_read(kind) if count.get(name, 0) < panels]
        part, want = ("screen", LOOKS) if kind == "cheap" else ("judged", clusters_a_panel())
        short = sum(sum(np.isfinite(r["p"] if r["p"] is not None else np.nan) for r in d.get(
            part, []) if part == "screen" or r["kind"] == "cluster") < want
            for d in done if d["kind"] == kind)
        if short:
            out.append(f"{kind}: {short} of {panels} panels lack looks of the search" if part ==
                       "screen" else f"{kind}: {short} of {panels} panels lack cluster tests")
    return out


def clusters_a_panel() -> int:
    return CONFIG["search"]["clusters"]["number"] * len(CONFIG["search"]["horizons"])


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
        tests = ev.family(fits.g, fits.judges, draws, margins={})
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


def lean_limit(panels) -> np.ndarray:
    """The t that a clean set of all looks of the plan exceeds somewhere in 5% of checks. Every look
    is one-sided: a reading that leans to the bad side cannot fake a pass."""
    looks = len(must_be_read("cheap")) + len(must_be_read("networks"))
    return student.ppf(1 - 0.05 / looks, np.asarray(panels) - 1)


def leaning(tests: pd.DataFrame, group: str, margins: dict) -> pd.DataFrame:
    """The mean of every confirmatory reading over the panels. A test on books counts the larger p
    of e1 and eb, so it leans only if both do: the reading with the smaller t decides. ``margin``:
    mean plus two standard errors of that reading, rounded up, where it fails without a margin."""
    out = []
    for name, g in tests.groupby("name", sort=False):
        got = {}
        for reading, column in ((("eb", "estimate"),) if g["test"].iloc[0] == "spread" else (
                ("e1", "estimate"), ("eb", "net_of_beta"))):
            x = g[column].astype(float).dropna()
            if len(x) >= 3 and x.std() > 0:
                got[reading] = (float(x.mean()), float(x.std() / np.sqrt(len(x))), len(x))
        if not got:
            continue
        way = min(got, key=lambda r: got[r][0] / got[r][1])
        mean, error, panels = got[way]
        limit, held = float(lean_limit(panels)), margins.get(name, 0.0)
        # with a margin another reading may be the milder one
        after = min((m - held) / e for m, e, _ in got.values())
        out.append({"name": name, "group": group, "panels": panels, "decides": way, "mean": mean,
                    "error": error, "t": mean / error, "limit": limit, "margin_in_force": held,
                    "t_after_margin": after, "fails": after > limit,
                    "margin_by_the_rule": rounded_up(mean + 2 * error) if mean / error > limit
                    else 0.0,
                    **{f"{n}_{r}": v for r, (m, e, _) in got.items() for n, v in (
                        ("mean", m), ("t", m / e))}})
    return pd.DataFrame(out)


def answered(tests: pd.DataFrame, kind: str) -> pd.DataFrame:
    """The confirmatory tests of one kind of panel that had enough events."""
    if not len(tests):
        return tests
    return tests[(tests["job"] == kind) & tests["name"].isin(must_be_read(kind))
                 & tests["enough"].astype(bool)]


def derive_margins(done: list[dict]) -> dict[str, float]:
    """Test -> margin, from the cheap panels without an effect alone."""
    c = answered(table(done, "tests"), "cheap")
    t = leaning(c, "ridge and trees", {}) if len(c) else c
    return {r.name_: r.margin_by_the_rule for r in t.rename(columns={"name": "name_"}).itertuples()
            if r.margin_by_the_rule > 0} if len(t) else {}


def chance_over(limit: float, tests: int, alike: float) -> float:
    """How often a clean check has more than ``limit`` of its p-values below 0.05, by the binomial.
    ``alike``: so many tests of a panel count as one, since they share coins and days."""
    n = max(int(round(tests / alike)), 1)
    return float(binom.sf(np.floor(limit * n + 1e-9), n, 0.05))


def tests_of_the_plan() -> dict[str, int]:
    """Number of p-values of each group in the full check."""
    return {"models": len(must_be_read("cheap")) * CAL["cheap"],
            "networks": len(must_be_read("networks")) * CAL["networks"],
            "search": LOOKS * CAL["cheap"], "clusters": clusters_a_panel() * CAL["networks"]}


SHARE = {"models": "ridge and trees", "networks": "networks", "search": "the search",
         "clusters": "clusters"}


def shares(groups: dict[str, pd.Series]) -> dict[str, dict]:
    """Share of small p-values of each group that was run, with its own limit and the chance that a
    clean check of the plan's size breaks it."""
    out = {}
    for k, p in groups.items():
        if len(p):
            limit = CAL["limit_p"][k]
            share = float((p.astype(float) < 0.05).mean())
            out[k] = {"tests": len(p), "share_p_below_0.05": share, "limit": limit,
                      "chance_alone": chance_over(limit, tests_of_the_plan()[k], CAL["alike"][k]),
                      "fails": share > limit}
    return out


BETA = ("e1 rewards beta in a rising market and ridge learns beta. What the held coins earn by "
        "construction on e1 (beta times the drift) shows it without the luck of one history; "
        "eb takes beta out, and a pass needs both")


def beta_lean(tests: pd.DataFrame, beside: pd.DataFrame) -> dict:
    """Ridge's book of seven days, described: why it leans on e1 and not on eb. Bp in seven days."""
    name, h = f"M0 {HOURS[-1]}h", {"cause": BETA}
    own = tests[(tests["job"] == "cheap") & (tests["name"] == f"book {name}")]
    for k, x in (("e1_after_costs", own["estimate"]), ("eb_after_costs", own["net_of_beta"]), *(
            (f"{r}_{word}", beside.loc[(beside["job"] == "cheap") & (beside["name"] == label),
                                       "estimate"]) for r in ("e1", "eb") for word, label in (
                ("before_costs", f"book before costs, {r}, {name}"),
                ("by_construction", f"book, {r} by construction, {name}")) if len(beside))):
        x = x.astype(float).dropna()
        if len(x) >= 3 and x.std() > 0:
            h[k] = {"mean_bp": float(x.mean() * 1e4),
                    "t": float(x.mean() / x.std() * np.sqrt(len(x)))}
    return h


def summary(done: list[dict], margins: dict | None = None) -> dict:
    """Every gate that the finished panels allow to read, and what is described beside them.
    ``margins``: of :func:`derive_margins`; None: derived here."""
    margins = derive_margins(done) if margins is None else margins
    tests, looks, judged, beside = (table(done, k) for k in ("tests", "screen", "judged", "beside"))
    kinds = pd.Series([d["kind"] for d in done], dtype=object)
    out: dict = {"panels": kinds.value_counts().to_dict(), "margins": margins,
                 "minutes_a_panel": {k: float(np.mean([d["seconds"] for d in done
                                                       if d["kind"] == k]) / 60)
                                     for k in {d["kind"] for d in done}},
                 "reasons": not_read(tests, done)}
    c, n = (answered(tests, k) for k in ("cheap", "networks"))
    s = looks[looks["job"] == "cheap"] if len(looks) else looks
    d = judged[(judged["job"] == "cheap") & (judged["kind"] == "feature")] if len(
        judged) else judged
    own = judged[(judged["job"] == "networks") & (judged["kind"] == "cluster")] if len(
        judged) else judged

    def p(*parts):
        return pd.concat([x["p"].astype(float) for x in parts if len(x)] or [
            pd.Series(dtype=float)])
    # each group of tests has a limit of its own: the many looks would hide the few models
    out["shares"] = shares({"models": p(c), "networks": p(n), "search": p(s, d),
                            "clusters": p(own)})
    out["reasons"] += [f"{SHARE[k]}: more small p-values than allowed" for k, v in
                       out["shares"].items() if v["fails"]]
    if len(c):
        books = c[c["test"].isin(["book", "beats ridge", "refit"])]
        hit = books.groupby("seed")["in_set"].any()
        hit2 = (d.groupby("seed")["confirmed"].any() if len(d) else hit * False).reindex(
            hit.index).fillna(False).astype(bool)
        out["cheap"] = {
            "by_test": {k: float((g["p"] < 0.05).mean()) for k, g in c.groupby("name")},
            "panels_with_a_find_on_books": float(hit.mean()),
            "panels_with_a_confirmed_feature": float(hit2.mean()),
            "panels_with_any": float((hit | hit2).mean()),
            "panels_with_a_find_on_spreads": float(c[c["test"] == "spread"].groupby("seed")[
                "in_set"].any().mean()),
            "features_judged_a_panel": float(len(d) / max(s["seed"].nunique(), 1)) if len(s)
            else 0.0}
        if out["cheap"]["panels_with_any"] > CAL["limit_panels"]:
            out["reasons"].append("ridge and trees: a pass in too many panels")
        out["ridge_book_of_seven_days"] = beta_lean(tests, beside)
    if len(n):
        seen = n[(n["model"] == "M2") & (n["test"] == "spread")]
        low = {k: float((g["p"] < 0.05).mean()) for k, g in seen.groupby("name")}
        out["networks"] = {"panels_with_p_below_0.05": low}
        out["reasons"] += [f"networks: {k} has p below 0.05 in too many panels" for k, v in
                           low.items() if v >= CAL["m2_fails_from"] - 1e-9]
    # the mean of every confirmatory reading over the markets, one limit for all looks together
    parts = [leaning(x, g, margins) for x, g in ((c, "ridge and trees"), (n, "networks")) if len(x)]
    t = pd.concat(parts, ignore_index=True) if parts else pd.DataFrame()
    if len(t):
        out["lean"] = {"looks": len(t), "table": t.to_dict("records")}
        out["reasons"] += [f"{g}: {name} leans" for g, name, bad in zip(
            t["group"], t["name"], t["fails"], strict=True) if bad]
    if len(beside):
        out["beside"] = {k: over_panels(x).to_dict("records") for k, x in beside[
            beside["job"] != "power"].groupby("job")}
    q = tests[tests["job"] == "power"] if len(tests) else tests
    if len(q):
        out["power"] = {f"{k} {x:g}": {
            name: {"alone": float((g["p"] < 0.05).mean()), "in_the_set": float(g["in_set"].mean()),
                   "estimate": float(g["estimate"].astype(float).mean())}
            for name, g in mine.groupby("name", sort=False) if g["enough"].any()}
            for (k, x), mine in q.groupby(["effect", "size"])}
    return out


# ------------------------------------------------------------------------------------------ run
def run(folder: Path, cheap=None, networks=None, power=None, coins=None, start=None, end=None,
        draws=None, processes: int = 2, device=None, only: str | None = None, say=wk.say) -> dict:
    """All jobs that are not stored yet, cheap ones first, then the summary over every finished
    panel of this size. ``only``: a part of the jobs. ``full``: the plan's sizes and nothing left.
    ``passed``: True or False for a full check, else None, with the reason in ``verdict``."""
    state = code_state()
    plan = {"cheap": CAL["cheap"], "networks": CAL["networks"], "power": CAL["power"],
            "coins": CAL["coins"], "start": CAL["start"], "end": CAL["end"],
            "draws": CAL["bootstrap_draws"]}
    asked = {"cheap": cheap, "networks": networks, "power": power, "coins": coins, "start": start,
             "end": end, "draws": draws}
    size = {k: plan[k] if v is None else v for k, v in asked.items()}
    real = size == plan
    tag = "_".join(str(size[k]) for k in ("coins", "start", "end", "draws"))
    where = Path(folder) / state[:12] / tag                 # jobs of the plan's size are shared
    where.mkdir(parents=True, exist_ok=True)
    every = jobs(size["cheap"], size["networks"], size["power"])
    todo = [j for j in every if only is None or only in job_name(j)]

    def finished(kind=None):
        return [json.loads((where / f"{job_name(j)}.json").read_text()) for j in every
                if kind in (None, j["kind"]) and (where / f"{job_name(j)}.json").exists()]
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
    first = finished("cheap")
    margins = None
    if first and len(first) == size["cheap"]:
        margins = derive_margins(first)
        (where / "margins.json").write_text(json.dumps(plain(margins), indent=1) + "\n")
        say(f"margins from {len(first)} cheap panels: {margins or 'none'}")
    dear = [a for a in args if a[0]["kind"] != "cheap"]
    if dear and real:
        if margins is None:
            raise SystemExit("the cheap panels come first: --stage calibrate --only cheap_none")
        broken = summary(first, margins)["reasons"]
        if broken:
            say(f"the dear panels are not started: {broken}")
            dear = []
    if dear:                                                # one at a time on the graphics chip
        for a in dear:
            say(f"  {one_job(a)}, {(time.time() - began) / 60:.0f} minutes")
    if code_state() != state:
        raise SystemExit("the code changed while the check ran: no summary written")
    done = finished()
    full = real and len(done) == len(every)
    out = {"code_state": state, "full": full, **size, "minutes": (time.time() - began) / 60,
           **summary(done, margins)}
    out |= verdict(out, real, len(done), len(every))
    (where / "summary.json").write_text(json.dumps(plain(out), indent=1) + "\n")
    if full:
        (Path(folder) / "calibration.json").write_text(json.dumps(plain(out), indent=1) + "\n")
    return out


def verdict(out: dict, real: bool, done: int, every: int) -> dict:
    """What the check says. A check that is smaller than the plan's says nothing about the gates,
    whether they hold or not: ``passed`` is None there, and never False or True."""
    if not real:
        return {"passed": None, "verdict": "too small to judge: a trial of the steps, whose gates "
                                           "mean nothing at this size"}
    if done < every:
        word = "broken so far" if out["reasons"] else "none broken so far"
        return {"passed": None, "verdict": f"not finished: {done} of {every} panels, {word}"}
    ok = not out["reasons"]
    return {"passed": ok, "verdict": "passed" if ok else "failed"}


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
