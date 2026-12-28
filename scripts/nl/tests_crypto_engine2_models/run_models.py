"""The model stage of the second chart engine (plan: prereg/crypto_engine2_models.md).

    export QUANTDESK_STORE=<main checkout>/data/store
    PY=<python>; RUN=scripts/nl/tests_crypto_engine2_models/run_models.py
    $PY $RUN --stage check                    # tiny made-up markets through every path
    $PY $RUN --stage labels                   # what the checklist says, even coins to 2021
    $PY $RUN --stage fit [--only picture:1]   # the recognition network, training years only
    $PY $RUN --stage develop                  # the forecast path on 2020 and 2021 alone
    $PY $RUN --stage calibrate                # the noise check; can be stopped, goes on
    $PY $RUN --stage recognition              # frozen plans only: his marks, coins never seen
    $PY $RUN --stage run                      # frozen plans only: forecasts and money, once

Statistics go to docs/research/next-level/results/crypto_engine2_models/; weights, labels and cases
to the store, nl_results/crypto_engine2/models/. No bar after 2024-12-31 is read, and before the
freeze none after 2021-12-31.
"""

from __future__ import annotations

import argparse
import json
import pickle
import resource
import sys
import tempfile
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tests_crypto_engine2_models import settings as st  # noqa: E402, I001  (sets the threads)

import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
from tests_crypto_engine2 import books2, markets, panel, round2, stage2  # noqa: E402
from tests_crypto_engine2_models import compare as cm  # noqa: E402
from tests_crypto_engine2_models import events as ev  # noqa: E402
from tests_crypto_engine2_models import judge3 as jg3  # noqa: E402
from tests_crypto_engine2_models import labels as lb  # noqa: E402
from tests_crypto_engine2_models import models as md  # noqa: E402
from tests_crypto_engine2_models import noise3  # noqa: E402
from tests_crypto_engine2_models import owner as ow  # noqa: E402
from tests_crypto_engine2_models import recognise as rc  # noqa: E402
from tests_crypto_engine2_models.settings import CONFIG, ID, SEED, R  # noqa: E402

plain = noise3.plain
FILES = {"tests.csv", "reliability.csv", "fits.csv", "books.csv", "chosen.json"}
KINDS = ("picture",)                                           # the recogniser that is judged


def say(text: str) -> None:
    print(time.strftime("%H:%M:%S"), text, flush=True)


def write(path: Path, obj) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(plain(obj), indent=1, allow_nan=False) + "\n")


def results() -> Path:
    from bench import registry

    return registry.research_dir() / "results" / ID


# ------------------------------------------------------------------------------ labels and fits
def even(i: int) -> bool:
    return i % 2 == 0


def odd(i: int) -> bool:
    return i % 2 == 1


def kept_sheet(name: str, make) -> lb.Sheet:
    path = st.private() / "sheets" / f"{name}_{st.label_state()[:12]}.pickle"
    if path.exists():
        with open(path, "rb") as f:
            return pickle.load(f)
    s = make()
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path.with_suffix(".part"), "wb") as f:
        pickle.dump(s, f, protocol=4)
    path.with_suffix(".part").replace(path)
    return s


def training_sheet(processes: int) -> lb.Sheet:
    parts = [kept_sheet("train", lambda: lb.sheet(even, dealt=(0, 1), processes=processes,
                                                  say=say))]
    for d in range(2, 2 + CONFIG["labels"]["more_draws"]):
        parts.append(kept_sheet(f"dealt{d}", lambda d=d: lb.sheet(
            even, dealt=(d,), processes=processes, say=say)))
    c = CONFIG["labels"]["thin"]
    for d in range(c["first"], c["first"] + c["draws"]):
        parts.append(kept_sheet(f"thin{d}", lambda d=d: lb.sheet(
            even, dealt=(d,), processes=processes, step=c["step"], some=c["some"], say=say)))
    s = lb.together(parts)
    if s.rows["day"].max() > st.TRAIN_END + pd.Timedelta(days=1) or (s.rows["i"] % 2).any():
        raise SystemExit("the labels hold a bar that may not be learned from")
    return s


def training(processes: int) -> tuple:
    s = training_sheet(processes)
    _, key = ow.round_one()                                    # places of the charts, no mark
    return s, rc.split(s.rows, ow.away(key)), rc.Tracks.of(s.tapes)


def fit(only: str | None, processes: int) -> dict:
    s, sp, tracks = training(processes)
    say(f"{len(sp.fit)} rows to learn from, {len(sp.check)} held back, {sp.notes}")
    if only:                                                   # also one of the first forms
        kind, seed = only.split(":")
        rc.fit_one(kind, int(seed), tracks, s, sp, say)
        return {"fitted": only}
    for k in KINDS:
        for seed in R["seeds"]:
            rc.fit_one(k, seed, tracks, s, sp, say)
    return on_training_years(s, sp, tracks)


def walk_sheet() -> lb.Sheet:
    """What the checklist says on random walks, to set the limits. R4 is read on others."""
    def make():
        tapes = [t for _, _, t, _ in noise3.walks(CONFIG["random_charts"]["walks"], CONFIG[
            "random_charts"]["bars"], 70_000)]
        rows, n = [], 0
        for k, t in enumerate(tapes):
            f = lb.rows_of(t.s, np.ones(len(t.s), bool), CONFIG["random_charts"]["step"],
                           some=len(t.s))
            rows.append(f.assign(piece=k, at=n + f["t"]))
            n += len(t.s)
        f = pd.concat(rows, ignore_index=True)
        return lb.Sheet(f, np.stack(f.pop("figures").to_numpy()), tapes, [], [])
    return kept_sheet("walks", make)


def recognisers(s=None, sp=None, tracks=None) -> tuple[list, list]:
    """(networks, simple models) with their limits; the one that is judged stands first."""
    if s is None:
        s, sp, tracks = training(3)
    walks = walk_sheet()
    nets = [cm.assemble(n, tracks, s, sp, walks) for n in KINDS]
    if any(len(r.fits) != len(R["seeds"]) for r in nets):
        raise SystemExit("a network is missing: run --stage fit")
    path, simple = rc.folder() / f"simple_{st.rule_state()[:12]}.pickle", []
    if path.exists():
        with open(path, "rb") as f:
            return nets, pickle.load(f)
    for which in ("regression", "trees"):
        m = cm.simple(which, s, sp)
        m.speak, m.early = cm.settle(lambda rows, m=m: m.tell(s.figures[rows]), s, sp, (
            m.tell(walks.figures)["kind"], cm.of_checklist(walks.rows)))
        simple.append(m)
        say(f"  {which} on the checklist's figures fitted")
    with open(path, "wb") as f:
        pickle.dump(simple, f)
    return nets, simple


def on_training_years(s, sp, tracks) -> dict:
    """Diagnostics on the held-back part of the training time. No mark, no test year."""
    nets, simple = recognisers(s, sp, tracks)
    f, ends, out = s.rows.iloc[sp.check], cm.ends_of(s), {"held_back_from": sp.notes["cut"]}
    y, at = rc.targets(f), f["at"].to_numpy(int)
    own, real = cm.of_checklist(f), ~f["dealt"].to_numpy(bool)
    done = cm.only(s.done, f[real])

    def tell(m):
        if isinstance(m, cm.Recogniser):
            p = m.tell(tracks, at)
            return {k: rc.families(p[k]) for k in ("kind", "next")}
        return m.tell(s.figures[sp.check])
    base = np.bincount(own, minlength=rc.SILENT + 1) / len(own)
    out["checklist"] = {"speaks": float((own != rc.SILENT).mean()), "speaks_on_dealt": float(
        (own[~real] != rc.SILENT).mean()), "early": brief(cm.early(f[real], own[real], done, ends))}
    out["usual"] = {"log_loss": float(-(base * np.log(np.maximum(base, 1e-9))).sum())}
    for m in (*nets, *simple):
        p = tell(m)
        says, there = cm.said(p["kind"], m.speak), 1 - p["kind"][:, rc.SILENT]
        later = p["next"]
        sure = p["kind"].max(1)
        right = p["kind"].argmax(1) == own
        k = np.minimum((sure * 10).astype(int), 9)
        coming = np.where(f["next"] == st.NOTHING, rc.SILENT, rc.OF_FAMILY[np.minimum(
            f["next"].to_numpy(int), st.NOTHING - 1)])
        ok = f["next"].to_numpy(int) >= 0
        out[m.name] = {
            "speak": m.speak, "early_limit": m.early,
            "log_loss_kind": float(-np.log(np.maximum(p["kind"][np.arange(len(own)), own], 1e-9)
                                           ).mean()),
            "log_loss_next": float(-np.log(np.maximum(later[ok][np.arange(ok.sum()), coming[ok]],
                                                      1e-9)).mean()),
            "same_as_checklist": float((says == own).mean()),
            "same_where_it_speaks": float((says == own)[own != rc.SILENT].mean()),
            "speaks_on_dealt": float((says[~real] != rc.SILENT).mean()),
            "area_pattern_or_none": rc_area(there, own != rc.SILENT),
            "calibration": {f"{j / 10:.1f}": [int((k == j).sum()), float(sure[k == j].mean()),
                                              float(right[k == j].mean())]
                            for j in range(10) if (k == j).sum() >= 50},
            "early": brief(cm.early(f[real], cm.said(later[real], m.early), done, ends))}
        if isinstance(m, cm.Recogniser):
            out[m.name] |= {"weights": m.log[0]["weights"], "temperature": [t for _, t in m.fits],
                            "held_back_loss": [i["loss"] for i in m.log],
                            "minutes": [i["log"][-1]["seconds"] / 60 for i in m.log],
                            "epochs": [len(i["log"]) for i in m.log]}
    del y
    write(st.private() / "dev" / f"recognition_{st.fit_state()[:12]}.json", out)
    return out


def brief(e: dict) -> dict:
    return {k: e[k] for k in ("calls", "precision", "breaks", "found", "lead")}


def rc_area(x: np.ndarray, good: np.ndarray) -> float:
    from sklearn.metrics import roc_auc_score

    return float(roc_auc_score(good, x)) if 0 < good.sum() < len(good) else np.nan


def random_charts(processes: int = 3) -> dict:
    """Fresh walks, and dealt charts of coins nobody learned from (training years)."""
    c = CONFIG["random_charts"]
    nets, simple = recognisers()
    walks = [t for _, _, t, _ in noise3.walks(c["walks"], c["bars"], 90_000)]
    dealt = []
    for i in np.flatnonzero(lb.ck.panel("h4").get("use").any(axis=0)):
        if odd(int(i)) and len(dealt) < c["walks"]:
            dealt += [t for _, t, _ in lb.tapes_to("h4", int(i), st.TRAIN_END, True)][:1]
    return {k: ow.random_share(nets, simple, [short(t, c["bars"]) for t in v], c["step"])
            for k, v in (("random walks", walks), ("dealt charts", dealt))}


def short(t, n: int):
    return lb.cx.first(t, min(n, len(t.s)))


def taught_on(p: panel.Panel4):
    """Windows of the real panel that the recogniser learned from or was stopped on: its coins (even
    numbers in the list of the recognition), to the end of 2021. A coin that list does not hold
    counts as learned."""
    number = {str(n): k for k, n in enumerate(lb.ck.panel("h4").world["names"])}
    even_ = np.array([number.get(str(n), 0) % 2 == 0 for n in p.bars.names])
    old = np.asarray(p.days <= st.TRAIN_END + pd.Timedelta(days=1))
    return lambda i, row: even_[i] & old[row]


def the_trunk() -> md.Trunk:
    """The finished recognisers; the forecasts read what they see and do not change them."""
    return md.Trunk(KINDS[0], [rc.load(f"{KINDS[0]}_s{s}")[0] for s in R["seeds"]])


# ------------------------------------------------------------------------------ recognition, frozen
def recognition(path: Path | None, processes: int) -> dict:
    """R1 to R6. The chosen network is judged (R6: trees); the others are described."""
    marks, key = ow.round_two(path)                            # refuses unless both are frozen
    nets, simple = recognisers()
    main, out = nets[0].name, {"network": nets[0].name}
    two = ow.truth(marks, key)
    seen = ow.seen_in_training(two)
    out["round_two_left_out"] = int(seen.sum())
    marks1, key1 = ow.round_one()
    one, half = ow.truth(marks1, key1), ow.halves(key1)
    b = one["id"].map(half) == "B"
    tuned = ow.tuned(nets[0], one[~b], say)
    say("his marks are read")
    sets = {"round two": two[~seen], "round one, half B": one[b]}
    out["eye"] = {k: ow.against_his_eye(f.reset_index(drop=True), [*nets, tuned], simple)
                  for k, f in sets.items()}
    far = held_out(processes)
    say(f"{len(far.rows)} bars of coins nobody learned from")
    out["same"] = ow.sameness(far, nets, simple)
    out["early"] = ow.earliness(far, nets, simple)
    out["random"] = noise_check()["charts"]
    out["claims"] = recognition_claims(out, main)
    return out


def held_out(processes: int) -> lb.Sheet:
    """What the checklist says on coins and in years nobody learned from."""
    s = kept_sheet("held_out", lambda: lb.sheet(odd, end=CONFIG["dev_end"], processes=processes,
                                                begin="2022-01-01", say=say))
    if s.rows["day"].min() < pd.Timestamp("2022-01-01") or s.rows["day"].max() > pd.Timestamp(
            CONFIG["dev_end"]) + pd.Timedelta(days=1) or not (s.rows["i"] % 2 == 1).all():
        raise SystemExit("bars that were learned from, or of the locked years")
    return s


def sooner(e: dict, c: dict) -> dict:
    """More breaks called five bars ahead than by the checklist, and calls right about as often."""
    return {"p": e.get("p", 1.0), "figure": e.get("more_found", np.nan),
            "precision_against": e.get("precision_against", np.nan),
            "holds": e.get("more_found", -1) >= c["points"]
            and e.get("precision_against", -1) >= -c["precision"]}


def recognition_claims(out: dict, main: str) -> dict:
    """One set over the five that have a p; R4 is a bar without one."""
    from crypto_base import stats

    c, eye = CONFIG["claims"], out["eye"]["round two"]
    simple = max((v["area"] for k, v in eye["R2"].items() if k in ("regression", "trees")),
                 default=np.nan)
    same = {k: v[main]["test"] for k, v in out["same"].items()}
    r = {
        "R1": {"p": eye["R1"][main]["p"], "figure": eye["R1"][main]["difference"],
               "holds": eye["R1"][main]["difference"] >= c["R1"]["points"]},
        "R2": {"p": eye["R2"][main]["p"], "figure": eye["R2"][main]["area"],
               "best_simple": simple, "holds": eye["R2"][main]["area"] >= c["R2"]["area"]
               and not eye["R2"][main]["area"] <= simple},
        "R3": {"p": max(v["p"] for v in same.values()),
               "figure": min(v["difference"] for v in same.values()),
               "holds": min(v["difference"] for v in same.values()) >= 0 and np.mean(
                   [v["difference"] for v in same.values()]) >= c["R3"]["points"]},
        "R5": sooner(out["early"][main], c["R5"]),
        "R6": sooner(out["early"][c["R6"]["model"]], c["R6"])}
    p = np.array([v["p"] for v in r.values()])
    for v, k in zip(r.values(), stats.benjamini_hochberg(p, CONFIG["fdr"]), strict=True):
        v["in_set"], v["won"] = bool(k), bool(k and v["holds"])
    r["R4"] = {"won": all(v[main] <= v["checklist"] for v in out["random"].values()),
               "figure": {k: [v[main], v["checklist"]] for k, v in out["random"].items()}}
    # a network that sees patterns on random charts more often than the checklist wins nothing here
    r["the_network_recognises_better"] = bool(r["R4"]["won"] and r["R1"]["won"])
    return r


# ------------------------------------------------------------------------- forecasts and money
def books(t: pd.DataFrame, p: panel.Panel4, trades: dict, w, draws: int, every: bool = False,
          keep=None) -> pd.DataFrame:
    """A money test that holds has to pay as a long-only book, by the walker of the map."""
    shim, out = SimpleNamespace(money=trades), []
    word = t.set_index("test")["verdict"]
    four = None
    for name in CONFIG["money"]["tests"]:
        if not every and word[name] != "to the book":
            continue
        x = books2.paths(p, shim, name)
        if x is None:
            out.append({"test": name, "pays": False, "adds": False, "passes": False})
            continue
        four = four or books2.mb.four_books(w, "spot", books2.LEVEL)
        got = books2.mb.judge(books2.Cell(name, "M", books2.LEVEL, CONFIG["money"]["hold"],
                                          ("eb",)), x, four, draws)
        net, twice = x.net(), x.gross - 2 * x.cost()
        got |= {"return_a_year": float(net.mean() * 365), "return_a_year_at_double_costs": float(
            twice.mean() * 365), "account_lost": books2.dead(net)}
        got["passes"] = bool(got["pays"] and got["adds"] and not got["account_lost"])
        out.append({"test": name, **got})
        if keep is not None:
            keep(name, x)
    return pd.DataFrame(out) if out else pd.DataFrame(columns=books2.COLUMNS)


def through_bench(path, name: str, bench_panel, team: str, usdt=None) -> None:
    """The daily path of a book as a run of the bench under this plan's id, in dollars."""
    from bench import engine, series

    a, b = engine.eval_window(bench_panel.prices.index, bench_panel.eval_start,
                              bench_panel.eval_end)
    days = bench_panel.prices.index[a: b + 1]

    def on(x):
        return pd.Series(x, index=path.days).reindex(days).fillna(0.0)
    info = engine.RunInfo(team=team, candidate=ID, hypothesis_id="books", purpose="dev", params={
        "test": name, "book": "long only", "code": st.code_state()[:10]})
    gross = on(path.gross)
    if usdt is not None:
        gross = (1 + gross) * (1 + usdt.reindex(days).ffill().pct_change().fillna(0.0)) - 1
    try:
        series.run_series(bench_panel, gross, info=info, cost=on(path.cost()),
                          exposure=on(path.exposure), lag=1, cash="zero", basis="total",
                          note=f"{ID} {name}", register=True)
    except engine.Ruin:
        return                                                 # the judge has seen it: it fails


def judged(w, p: panel.Panel4, fc: md.Forecasts, folder: Path, draws: int, every: bool = False,
           keep=None) -> dict:
    """From the forecasts to the last file."""
    folder.mkdir(parents=True, exist_ok=True)
    trades = jg3.money(p, fc.f)
    t = jg3.table(fc, trades, p.weeks, draws)
    held = books(t, p, trades, w, draws, every, keep)
    held.to_csv(folder / "books.csv", index=False)
    good = set(held.loc[held["passes"].astype(bool), "test"]) if len(held) else set()
    at = t["verdict"] == "to the book"
    t.loc[at, "verdict"] = ["passes" if n in good else "a ranking without a tradable gain"
                            for n in t.loc[at, "test"]]
    t.to_csv(folder / "tests.csv", index=False)
    jg3.reliability(fc.f).to_csv(folder / "reliability.csv", index=False)
    pd.DataFrame(fc.fits).to_csv(folder / "fits.csv", index=False)
    kept = jg3.engine_model(t) if "log_loss" in t else dict.fromkeys(ev.KINDS, "none")
    write(folder / "chosen.json", {"by_held_back_loss": fc.chosen, "engine_keeps": kept})
    return {"tests": len(t), "verdicts": dict(zip(t["test"], t["verdict"], strict=True)),
            "in_set": t.loc[t["in_set"], "test"].tolist(), "engine_keeps": kept,
            "outcome": outcome(t)}


def outcome(t: pd.DataFrame) -> str:
    v = dict(zip(t["test"], t["verdict"], strict=True))
    if "passes" in v.values():
        return "a money test passes: the owner decides on one read of 2025 and 2026"
    if any(v[n] == "won" for n in jg3.LEADS):
        return "the network stays: it foresees more than the simple models"
    if any(v[n] == "won" for n in jg3.FORECASTS):
        return "a forecast holds; a simple model is the engine's model, the network goes"
    return "no model foretells more than the shape: no percentage of a direction is shown"


def develop_eye() -> dict:
    """His charts of half A that end before 2022: does the path to his marks run? Too few to say
    more. Half B, later charts and the second round are not touched."""
    marks, key = ow.round_one()
    f, half = ow.truth(marks, key), ow.halves(key)
    f = f[(f["id"].map(half) == "A").to_numpy() & (
        ow.last_day(f) <= st.TRAIN_END + pd.Timedelta(days=1))]
    nets, simple = recognisers()
    out = ow.against_his_eye(f.reset_index(drop=True), nets, simple)
    write(st.private() / "dev" / f"eye_{st.fit_state()[:12]}.json", out)
    return out


def develop_unseen(processes: int) -> dict:
    """Coins nobody learned from, last quarter of 2021: changed charts and earliness."""
    s = kept_sheet("odd_2021", lambda: lb.sheet(lambda i: i % 6 == 1, begin="2021-10-01",
                                                processes=processes, say=say))
    nets, simple = recognisers()
    out = {"rows": len(s.rows), "same": ow.sameness(s, nets, simple),
           "early": ow.earliness(s, nets, simple)}
    write(st.private() / "dev" / f"unseen_{st.fit_state()[:12]}.json", out)
    return out


def develop(processes: int) -> dict:
    """The forecast path on training years alone: no bar after 2021 is handed over; learned to June
    2021, looked at on the second half of 2021. For building; nothing is decided by it."""
    from crypto_base import tables

    p = panel.of_world(tables.load(CONFIG["dev_end"], fine=False))
    out = {"checks": panel.check(p)}
    a, b = (int(p.days.searchsorted(pd.Timestamp(d), side="right")) for d in (
        "2021-07-01", st.TRAIN_END + pd.Timedelta(days=1)))
    found = noise3.find(p, processes=processes, say=say, until=b)
    real, fc, bad = noise3.predict(p, *found, the_trunk(), CONFIG["calibration"]["seeds"], say,
                                   when={2021: (a, b)}, learned=taught_on(p))
    f, rows = fc.f, []
    if (p.days[f["row"].to_numpy(int)] > st.TRAIN_END + pd.Timedelta(days=1)).any() or (
            real.cases["a"] + real.cases["t"]).max() >= b:
        raise SystemExit("a bar after the training years")
    for k in ev.KINDS:
        g = f[(f["kind"] == k) & ~f["learned"].to_numpy(bool)]     # the recogniser knows the others
        y = g["y"].to_numpy(float)
        rows.append({"kind": k, "events": len(g), "share": float(y.mean()), "base": float(
            md.log_loss(g["p base"].to_numpy(float), y).mean()), **{
                f"{m} {r}": float(md.log_loss(g[f"p {m} {r}"].to_numpy(float), y).mean())
                for m in md.NAMES for r in md.ROLES}})
    c = real.cases
    out |= {"leaks": bad, "log_loss": rows, "chosen": fc.chosen, "fits": fc.fits,
            "events": c.groupby("kind").size().to_dict(),
            "neither_or_unknown": c.groupby("kind")["y"].apply(lambda x: x.isna().mean()).to_dict()}
    write(st.private() / "dev" / f"forecast_{st.code_state()[:12]}.json", out)
    return out


# ------------------------------------------------------------------------------------- check
def check(folder: Path | None = None) -> dict:
    """Every path on tiny made-up markets, with tiny networks: a full result, one without a find,
    one without a case, books of all money tests, a small noise check, and the gates."""
    began, out = time.time(), {}
    folder = folder or Path(tempfile.mkdtemp(prefix=f"{ID}_"))
    small = md.small_trunk()
    with np.errstate(all="ignore"):
        w, p = markets.made(11, "noise", 44, "2021-01-01", "2022-12-31")
        panel.check(p)
        real, fc, bad = noise3.predict(p, *noise3.find(p, n_walks=2, say=say), small, [1], say)
        if any(bad.values()):
            raise SystemExit(f"cases that may not be there: {bad}")
        rng = np.random.default_rng(1)
        out["no_find"] = judged(w, p, fc, folder / "no_find", 200)
        # the same with a network that knows the answer, spread over three years and all months
        f = fc.f.copy()
        n = np.arange(len(f))
        f["year"], f["month"], f["cls"] = 2022 + n % 3, n % 36, n % 3
        f["p network own"] = np.clip(0.5 + (f["y"] - 0.5) * 0.7 + rng.normal(0, 0.1, len(f)),
                                     0.02, 0.98)
        out["find"] = judged(w, p, replace(fc, f=f), folder / "find", 200, every=True)
        none = md.Forecasts(fc.f.iloc[:0], [], [])
        out["no_case"] = judged(w, p, none, folder / "no_case", 200, every=True)
    for name in ("no_find", "find", "no_case"):
        have = {x.name for x in (folder / name).iterdir()}
        if have != FILES or len(pd.read_csv(folder / name / "tests.csv")) != len(jg3.TESTS):
            raise SystemExit(f"{name}: {sorted(have ^ FILES)}")
    if set(out["find"]["engine_keeps"].values()) != {"network"}:
        raise SystemExit(f"a network that knows the answer is not kept: {out['find']}")
    if set(out["no_case"]["verdicts"].values()) != {"too few cases"}:
        raise SystemExit("a test without a case has a verdict")
    noise = noise3.run(folder / "noise", small, None, dict.fromkeys(noise3.KINDS, 1), 16,
                       "2021-06-01", "2022-12-31", 100, 1, say)
    if noise["passed"] or noise["complete"]:
        raise SystemExit("a small noise check opens the gate")
    out["small_noise_check"] = {"passed": noise["passed"], "reasons": noise["reasons"]}
    return out | {"events": len(real.cases), "folder": str(folder),
                  "seconds": round(time.time() - began)}


# -------------------------------------------------------------------------------------- gates
def noise_check(folder: Path | None = None) -> dict:
    path = (folder or st.private() / "calibration") / "calibration.json"
    if not path.exists():
        raise SystemExit("run --stage calibrate first")
    got = json.loads(path.read_text())
    if got.get("code_state") != st.code_state():
        raise SystemExit("the noise check belongs to other code or settings: run it again")
    if got.get("full") is not True or got.get("complete") is not True:
        raise SystemExit("the noise check was not run in full")
    if got.get("passed") is not True or got.get("reasons") != []:
        raise SystemExit(f"the noise check failed, nothing is run: {got.get('reasons')}")
    for k in ("noise", "spreads", "momentum", "planted", "charts"):
        if not got.get(k):
            raise SystemExit(f"the noise check says nothing about {k}")
    return got


def gate() -> tuple:
    """Refuses before any data is opened."""
    from bench import prereg

    pre, frozen = prereg.require_frozen(ID)
    prereg.require_frozen(stage2.ID)
    noise = noise_check()
    if st.fit_state()[:16] not in pre.path.read_text():
        raise SystemExit("the plan names other networks than those on the shelf")
    folder = results()
    if folder.exists() and any(folder.iterdir()):
        raise SystemExit(f"{folder} is not empty")
    return pre, frozen, noise, folder


def stage_run(args) -> None:
    from bench import engine, guard, registry
    from crypto_base import tables

    pre, frozen, noise, folder = gate()
    if pd.Timestamp(args.end) != pd.Timestamp(CONFIG["dev_end"]):
        raise SystemExit("a run reads the whole development period: leave --end out")
    if not st.BASE["data_version"] or tables.version() != st.BASE["data_version"]:
        raise SystemExit("the development tables are not those of the plan's data version")
    path = st.private() / "recognition.json"
    if not path.exists():
        raise SystemExit("run --stage recognition first")
    seen = json.loads(path.read_text())
    if seen.get("code_state") != st.code_state():
        raise SystemExit("the recognition result belongs to other code: run it again")
    kept = round2.read(args.marks or round2.newest(ow.TWO))
    meta = {"id": ID, "exploratory": True, "tier": None, "calibration": noise,
            "data_version": st.BASE["data_version"], "code_state": st.code_state(),
            "fit_state": st.fit_state(), "frozen_commit": frozen["commit"]}
    write(folder / "recognition.json", seen)
    if not kept["go_on"]:
        write(folder / "result.json", meta | {
            "outcome": "his second round does not accept the engine's patterns: no forecast is "
                       "asked", "reasons": kept["reasons"], "tests": 0})
        return say("the patterns are not accepted: no forecast was made")
    from tests_crypto_map.run_map import fetch

    bench_panel = guard.dev_panel(ID, fetch)
    w = tables.load(args.end, fine=False)
    say("tables loaded")
    p = panel.of_world(w)
    checks = panel.check(p)
    found = noise3.find(p, processes=args.processes, say=say)
    real, fc, bad = noise3.predict(p, *found, the_trunk(), CONFIG["models"]["network"]["seeds"],
                                   say, tuple(kept["dropped"]), kept["drop_new_sorts"],
                                   learned=taught_on(p))
    if any(bad.values()):
        raise SystemExit(f"cases that may not be there: {bad}")
    where = st.private() / "run"
    where.mkdir(parents=True, exist_ok=True)
    real.cases.to_parquet(where / "cases.parquet", index=False)
    fc.f.to_parquet(where / "forecasts.parquet", index=False)
    got = judged(w, p, fc, folder, CONFIG["draws"], keep=lambda name, x: through_bench(
        x, name, bench_panel, args.team, w.usdt))
    t = pd.read_csv(folder / "tests.csv")
    period = f"{pre.dev_start}:{pre.dev_end}"
    rows = [(engine.RunInfo(team=args.team, candidate=ID, hypothesis_id=r.test, purpose="dev",
                            params={"test": r.test, "code": st.code_state()[:10]}), pre.dataset,
             period, None, f"estimate {r.estimate:.6f}, p {r.p:.4f}; {r.verdict}")
            for r in t.itertuples()]
    rows += [(engine.RunInfo(team=args.team, candidate=ID, hypothesis_id=n, purpose="dev",
                             params={"test": n, "code": st.code_state()[:10]}), pre.dataset,
              period, None, f"figure {v['figure']}, p {v['p']}; {'won' if v['won'] else 'no'}")
             for n, v in seen["claims"].items() if isinstance(v, dict) and "p" in v]
    registry.record_many(rows)
    write(folder / "result.json", meta | got | {"checks": checks | bad,
                                                "registry_rows": len(rows)})
    say(f"written: {folder}")


def stage_recognition(args) -> dict:
    gate()
    out = recognition(args.marks, args.processes) | {"code_state": st.code_state()}
    write(st.private() / "recognition.json", out)
    return out["claims"]


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--stage", required=True, choices=(
        "check", "labels", "fit", "develop", "calibrate", "recognition", "run"))
    parser.add_argument("--only", help="fit: one network, for instance picture:1")
    parser.add_argument("--end", default=CONFIG["dev_end"],
                        help="last day of data; later than 2024-12-31 is refused")
    parser.add_argument("--processes", type=int, default=3, choices=range(1, 9))
    parser.add_argument("--marks", type=Path, help="recognition, run: this file of marks")
    parser.add_argument("--folder", type=Path, help="check, calibrate: write here instead")
    parser.add_argument("--team", default="crypto_engine2_models runner")
    args = parser.parse_args(argv)
    st.refuse_locked(args.end)
    if args.stage == "check":
        out = check(args.folder)
    elif args.stage == "labels":
        s = training_sheet(args.processes)
        out = {"rows": len(s.rows), "stretches": len(s.tapes), "last": str(s.rows["day"].max())}
    elif args.stage == "fit":
        out = fit(args.only, args.processes)
    elif args.stage == "develop":
        out = {"eye": develop_eye(), "unseen": develop_unseen(args.processes),
               "forecast": develop(args.processes)}
    elif args.stage == "calibrate":
        out = noise3.run(args.folder or st.private() / "calibration", the_trunk(), random_charts,
                         processes=args.processes, say=say)
    elif args.stage == "recognition":
        out = stage_recognition(args)
    else:
        return stage_run(args)
    print(json.dumps(plain(out), indent=1))
    peak = max(resource.getrusage(k).ru_maxrss for k in (resource.RUSAGE_SELF,
                                                         resource.RUSAGE_CHILDREN)) / 1e9
    say(f"largest memory of one process: {peak:.1f} GB")


if __name__ == "__main__":
    main()


__all__ = ["SEED", "main"]
