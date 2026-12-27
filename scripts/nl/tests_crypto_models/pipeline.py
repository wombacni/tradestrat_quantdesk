"""From a world to results: the fits and their readings, the search and its judging years, and the
files a run leaves behind. The noise check and the run go through the same functions."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from crypto_base.world import World

from . import describe, search
from . import evaluate as ev
from . import features as ft
from . import library as lb
from . import models as md
from . import walk as wk
from .settings import CONFIG, HOURS, MODELS

S, HEAD = CONFIG["search"], CONFIG["walk"]["headline"]


# ---------------------------------------------------------------------------------------- models
@dataclass
class Fits:
    """The walk of one world and the readings of its forecasts, by schedule."""

    g: ft.Grid
    t: ft.Table
    walk: wk.Walk
    f: wk.Forecasts
    judges: dict
    fair: ev.Judge | None


def wide(g: ft.Grid, t: ft.Table, z: np.ndarray) -> np.ndarray:
    """decisions x coins x holding times."""
    return np.stack([t.spread(z[:, c], g.use.shape).astype(np.float32)
                     for c in range(len(HOURS))], axis=2)


def fit(w: World, shelf: wk.Shelf, **more) -> Fits:
    g = ft.make_grid(w)
    t = ft.build(g)
    walk = wk.Walk(g, t, shelf, **more)
    f = walk.run()
    judges = {}
    for name in walk.schedules if "yearly" in walk.schedules else ("yearly", *walk.schedules):
        own = {m: wide(g, t, z) for m, z in f.z[name].items() if m not in ("MF",)}
        judges[name] = ev.Judge(g, ev.with_mix(own))
    fair = None
    two = wk.same_seeds(f, "M2", CONFIG["seeds_quarterly"])
    if two is not None and "quarterly" in judges:
        own = {m: judges["yearly"].z[m] for m in ("M0", "M1") if m in judges["yearly"].z}
        fair = ev.Judge(g, ev.with_mix(own | {"M2": wide(g, t, two)}))
    return Fits(g, t, walk, f, judges, fair)


# ------------------------------------------------------------------------------------ the search
@dataclass
class Found:
    screen: pd.DataFrame
    judged: pd.DataFrame                       # finds and clusters, with ``confirmed``
    features: dict                             # the library on all years, at midnight
    clusters: search.Clusters | None = None


def screen(w: World, draws: int) -> pd.DataFrame:
    """The search. It works on a world that was cut off at the end of the search years."""
    past = lb.until(w, S["end"])
    g = ft.make_grid(past, S["start"], S["end"])
    return search.screen(g, lb.build(g), draws)


def discover(w: World, g: ft.Grid, draws: int, fits: Fits | None = None) -> Found:
    looked = screen(w, draws)
    features = lb.build(g)
    judged = search.judge(g, features, looked[looked["found"]], draws)
    clusters = told = None
    state = None if fits is None else fits.f.states.get(("M2", CONFIG["search"]["clusters"][
        "net_of"][:7]))
    if state is not None:
        net = md.make_net("M2", fits.walk.tape.columns).to(fits.walk.tape.where)
        net.load_state_dict(state)
        clusters = search.make_clusters(g, fits.t, lambda rows: md.predict(
            "M2", net, fits.walk.tape, rows, embed=True))
        told = search.judge_clusters(g, fits.t, clusters, draws)
    return Found(looked, search.confirm(judged, told), features, clusters)


# ------------------------------------------------------------------------------- for the owner
def cluster_charts(fits: Fits, c: search.Clusters) -> dict:
    """The average window of every cluster in the judging years, its most typical coins and days."""
    tape, out, g, t = fits.walk.tape, {}, fits.g, fits.t
    n = CONFIG["search"]["clusters"]
    names = g.b.names
    for k in range(n["number"]):
        own = c.rows[c.label == k]
        if not len(own):
            continue
        total = None
        for a in range(0, len(own), 4096):
            got = tape.windows(torch.from_numpy(own[a:a + 4096]).to(tape.where))
            part = [x.sum(0).cpu().numpy() for x in got]
            total = part if total is None else [x + y for x, y in zip(total, part, strict=True)]
        near = own[np.argsort(c.distance[c.label == k], kind="stable")[: n["typical"]]]
        out[k] = {"windows": len(own), "hours": total[0] / len(own), "days": total[1] / len(own),
                  "typical": [f"{names[t.i[r]]} {g.times[t.m[r]]:%Y-%m-%d}" for r in near]}
    return out


# ------------------------------------------------------------------------------------- all of it
def everything(w: World, folder: Path, store: Path, data: str, draws: int, seeds=None,
               device=None, every: bool = False, say=wk.say) -> dict:
    """The whole run. ``every``: books and waiting orders for all, whatever passes (made-up)."""
    folder.mkdir(parents=True, exist_ok=True)
    store.mkdir(parents=True, exist_ok=True)
    dense = ("MF",) if CONFIG["dense"]["run"] else ()
    fits = fit(w, wk.Shelf(store / "fits", data), which=("M0", "M1", "M2", *dense), seeds=seeds,
               device=device)
    g, t, f, head = fits.g, fits.t, fits.f, fits.judges[HEAD]
    say(f"fits: {fits.walk.shelf.made} made, {fits.walk.shelf.found} found on the shelf")
    log = pd.DataFrame(f.log)
    log.to_csv(folder / "fits.csv", index=False)
    describe.changes(log).to_csv(folder / "choices.csv", index=False)
    tests = ev.family(g, fits.judges, draws, fair=fits.fair)
    tests.to_csv(folder / "tests.csv", index=False)
    say("the 35 tests are stored")

    found = discover(w, g, draws, fits)
    found.screen.to_csv(folder / "screen.csv", index=False)
    say(f"search: {int(found.screen['found'].sum())} finds of {len(found.screen)} looks, "
        f"{int(found.judged['confirmed'].sum())} confirmed")

    shop, rows, adds = describe.Shop(w, draws=draws), [], {}
    paths = {}
    for h in HOURS:
        for m in head.z:
            held = head.book(m, h).held
            paths[f"{m} {h}h"] = path = shop.path(g, h, head.k[h], held)
            row = shop.judge(h, path)
            adds[m, h] = row["adds"]
            rows.append({"rule": f"{m} {h}h", "kind": "model", "model": m, "horizon": h, **row})
    passes = ev.models_that_pass(tests, adds)
    passes.to_csv(folder / "passes.csv", index=False)
    judged = found.judged.copy()
    good = judged[judged["confirmed"] | every]
    names = features_among(good)
    alike = search.known(g, found.features, names) if names else {}
    judged["goes_with"] = [alike.get(n, ("", np.nan))[0] for n in judged.get(
        "feature", pd.Series(index=judged.index, dtype=object))]
    judged["correlation"] = [alike.get(n, ("", np.nan))[1] for n in judged.get(
        "feature", pd.Series(index=judged.index, dtype=object))]
    judged["origin"] = np.where(judged["kind"] == "cluster", "the network's own", np.where(
        judged["correlation"].abs() > S["known_above"], "known", "found by the search"))
    judged.to_csv(folder / "discoveries.csv", index=False)
    held_of = {f"{m} {h}h": (head.k[h], head.book(m, h).held) for h in HOURS for m in head.z}
    k = g.moments(24)
    keep = search.between(g, k, S["clusters"]["net_of"], S["judge_end"])
    k = k[keep]
    for r in good.itertuples():
        row = {"rule": r.name, "kind": r.kind, "horizon": r.horizon}
        if r.kind == "feature":
            z = found.features[r.feature][keep] * int(r.direction)
            held = ev.held_coins(z, g.use[k] & np.isfinite(z), CONFIG["slices"][r.horizon],
                                 g.day[k])
        elif found.clusters is not None and r.direction > 0:
            held = search.held_by(g, t, found.clusters, int(r.cluster), k)
        else:                                               # long only: what falls is a warning
            rows.append(row | NO_BOOK)
            continue
        if not held.any():
            rows.append(row | NO_BOOK)
            continue
        held_of[r.name] = k, held
        paths[r.name] = path = shop.path(g, r.horizon, k, held)
        rows.append(row | {"warning_only": False} | ev.find_book(g, r.horizon, k, held, draws)
                    | shop.judge(r.horizon, path))
    books = pd.DataFrame(rows)
    winners = [f"{r.model} {r.horizon}h" for r in passes[passes["passes"]].itertuples()]
    winners += [] if every else finds_that_pass(books)
    extra = []
    for r in books.itertuples():
        if r.rule in winners or (every and r.kind == "model"):
            k, held = held_of[r.rule]
            harsh = shop.path(g, r.horizon, k, held, "half_lost")
            extra.append({"rule": r.rule, "half_lost_a_year": float(harsh.net().mean() * 365),
                          "extra_cost_5000_usd": shop.larger_orders(g, k, held),
                          **describe.waiting(w, g, r.horizon, k, held)})
    if extra:
        books = books.merge(pd.DataFrame(extra), on="rule", how="left")
    books["qualifies"] = books["rule"].isin(winners) & books["owners_measure"]
    books.to_csv(folder / "books.csv", index=False)
    say("books done")

    beside = describe.Beside(g)
    if "MF" in f.z.get("yearly", {}):                          # beside the plan's models
        dense_judge = ev.Judge(g, {"MF": wide(g, t, f.z["yearly"]["MF"])})
        shown = {"yearly, dense": dense_judge}
    else:
        shown = {}
    if fits.fair is not None:
        shown["yearly, two seeds"] = fits.fair
    pd.concat([describe.overview(j, beside, name, draws) for name, j in (
        fits.judges | shown).items()]).to_csv(folder / "models.csv", index=False)
    describe.uses(head).to_csv(folder / "uses.csv", index=False)
    describe.importance(g, t, f, fits.judges["yearly"]).to_csv(folder / "importance.csv",
                                                                index=False)
    np.savez_compressed(store / "forecasts.npz", times=g.times.to_numpy(), names=np.array(
        g.b.names, dtype=str), m=t.m, i=t.i, **{f"{s} {m}": z for s, own in f.z.items()
                                                for m, z in own.items()})
    if found.clusters is not None:
        charts = cluster_charts(fits, found.clusters)
        np.savez_compressed(store / "clusters.npz", centre=found.clusters.centre, **{
            f"{n}_{k}": v[n] for k, v in charts.items() for n in ("hours", "days")})
        pd.DataFrame([{"cluster": k, "windows": v["windows"], "typical": "; ".join(v["typical"])}
                      for k, v in charts.items()]).to_csv(store / "clusters.csv", index=False)
    say("description done")
    fair = refit_beside(g, fits, draws)
    return {"tests": len(tests), "judged": len(judged), "looks": len(found.screen),
            "in_set": tests.loc[tests["in_set"], "name"].tolist(),
            "models_that_pass": passes.loc[passes["passes"], ["model", "horizon"]].to_dict(
                "records"),
            "finds": int(found.screen["found"].sum()),
            "confirmed": judged.loc[judged["confirmed"], "name"].tolist(),
            "rules_that_pass": winners,
            "candidates_with_the_owners_measure": in_order(books.loc[books["qualifies"], "rule"]),
            "falsifiers": falsifiers(tests, passes, judged), "refits_with_equal_seeds": fair,
            "fit_hours": float(log["seconds"].sum() / 3600), "paths": paths}


def features_among(finds: pd.DataFrame) -> list[str]:
    """Features of the library among the finds; a search without any leaves no such column."""
    if "feature" not in finds:
        return []
    return sorted(set(finds.loc[finds["kind"] == "feature", "feature"]))


NO_BOOK = {"warning_only": True, "book_holds": False, "pays": False, "adds": False,
           "owners_measure": False}


def finds_that_pass(books: pd.DataFrame) -> list[str]:
    """Confirmed features and clusters whose book meets what is asked of a model's book (both
    readings, best year, size classes, equally volatile coins), beats its classes and adds alpha.
    Where nothing was confirmed the table holds models alone and none of a find's columns."""
    if "book_holds" not in books:
        return []
    own = books[books["kind"].isin(["feature", "cluster"])]
    return own.loc[own[["book_holds", "pays", "adds"]].eq(True).all(axis=1), "rule"].tolist()


def in_order(rules) -> list[str]:
    """The plan's order: a feature before any model, the simplest model first, a cluster straight
    after the network it is made of, at equal place the longer holding time. Nothing is proposed
    here."""
    def place(name):
        model, _, hours = name.rpartition(" ")
        h = int(hours[:-1]) if hours.endswith("h") and hours[:-1].isdigit() else 0
        at = MODELS.index("M2") + 1.5 if model.startswith("cluster ") else (
            MODELS.index(model) + 1 if model in MODELS else 0)
        return (at, -h, name)
    return sorted(rules, key=place)


def refit_beside(g, fits: Fits, draws: int) -> dict:
    """Quarterly less yearly with the same two seeds in both (N3)."""
    if fits.fair is None:
        return {}
    s = ev.refit_series(g, fits.judges["quarterly"], fits.fair, "e1")
    r = ev.read(g, s, CONFIG["refit"]["unit"], draws)
    return {k: r[k] for k in ("estimate", "low", "high", "p")}


def falsifiers(t: pd.DataFrame, passes: pd.DataFrame, judged: pd.DataFrame) -> dict:
    """True: not shown with these data and tools."""
    by = t.groupby("test")["in_set"].any()
    refit = t[t["test"] == "refit"]
    raw = t[(t["test"] == "beats ridge") & (t["model"] == "M2")]
    return {"something_to_learn": not bool(by["spread"]),
            "adds_to_ridge": not bool(by["beats ridge"]), "ranking_pays": not bool(by["book"]),
            "raw_bars_hold_more": not bool(raw["in_set"].any()),
            "monthly_helps": not bool(refit["in_set"].any()),
            "finds_signals_of_its_own": not bool(judged["confirmed"].any()),
            "any_model_passes": bool(passes["passes"].any())}
