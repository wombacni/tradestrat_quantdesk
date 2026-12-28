"""crypto_engine2_models computed again with own code, and doubts about what was found.

    export QUANTDESK_STORE=<main checkout>/data/store
    RUN=scripts/nl/tests_crypto_engine2_models/recheck/recompute.py
    python $RUN forecasts   # forecasts.csv, tenths.csv: the nine claims and three leads
    python $RUN outcomes    # outcomes.csv: what the price did first, and the usual share
    python $RUN eye         # eye.csv, eye_by_origin.csv: R1 and R2
    python $RUN early       # early.csv: R5 and R6, with a chance level
    python $RUN made_up     # made_up.csv: the same gaps on the noise check's markets without effect

**Reused from the run:** the stored forecasts and events (``run/forecasts.parquet``,
``run/cases.parquet``); the finished networks, simple recognisers and their limits; the checklist's
word at the bars of coins nobody learned from (``sheets/held_out``); for the marks the stage's own
gated reader (``owner.round_two``), the cut of a chart at its last bar and the pass through the
networks (``owner.tape_to``, ``owner.last_bars``, ``Recogniser.tell``). No model is fitted here.
**Own:** log losses, every mean, error and p, the drawing of months and coins, what he meant by a
mark, what a recogniser says at its limits, the paired test, the pairs of R2, first calls, breaks
found and calls that came true, the outcome of "way" and "goes_on" from the bars, the usual share.
``judge3`` is not imported, but it was read, as were ``owner`` and ``compare``.

Nothing after 2024-12-31 is read. Only statistics are written, to the results folder, ``recheck/``;
no line speaks of a single chart.
"""

from __future__ import annotations

import json
import pickle
import sys
from math import comb
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
ROOT = NL.parents[1]
sys.path[:0] = [str(NL), str(NL / "data"), str(ROOT)]
RESULT = ROOT / "docs/research/next-level/results/crypto_engine2_models"
OUT = RESULT / "recheck"
MODELS, KINDS = ("regression", "trees", "network"), ("complete", "way", "goes_on")
AGAINST = ("base", "shape", "bare", "pause", "both")
DRAWS, LAST = 20000, pd.Timestamp("2025-01-01")  # the bar that ends 2024 carries this stamp


def shelf() -> Path:
    from quantdesk import store

    return store.root() / "nl_results/crypto_engine2/models"


def stored(name: str) -> pd.DataFrame:
    return pd.read_parquet(shelf() / "run" / f"{name}.parquet")


def write(rows, name: str) -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    f = pd.DataFrame(rows)
    f.to_csv(OUT / f"{name}.csv", index=False, float_format="%.6g")
    print(f.to_string(float_format=lambda v: f"{v:.5f}"))


# ------------------------------------------------------------------------------------- forecasts
def lost(p, y):
    """Log loss of one event; probabilities are cut at 0.00001, as in the run."""
    p = np.clip(np.asarray(p, float), 1e-5, 1 - 1e-5)
    return -np.where(y == 1, np.log(p), np.log1p(-p))


def redrawn(d, group, seed=77):
    """Mean of ``d`` and its error when whole groups (months, coins) are drawn again."""
    sums = pd.DataFrame({"d": d, "g": group}).groupby("g")["d"].agg(["sum", "size"]).to_numpy(float)
    rng, n = np.random.default_rng(seed), len(sums)
    out = []
    for _ in range(DRAWS // 1000):
        w = rng.multinomial(n, np.full(n, 1 / n), size=1000)
        out.append((w @ sums[:, 0]) / (w @ sums[:, 1]))
    x = np.concatenate(out)
    return float(np.mean(d)), x


def one_sided(d, group) -> tuple[float, float, float]:
    """(mean, error, p for "above zero"): how often a redrawn mean, moved to zero, reaches it."""
    m, x = redrawn(d, group)
    return m, float(x.std()), float((1 + (x - x.mean() >= m).sum()) / (1 + len(x)))


def by_student(d, month) -> float:
    """p from the sums of the months alone (a ratio's linear error), Student's t."""
    from scipy.stats import t as student

    g = pd.DataFrame({"d": d - np.mean(d), "m": month}).groupby("m")["d"].sum().to_numpy()
    n = len(g)
    e = np.sqrt((g**2).sum() * n / (n - 1)) / len(d)
    return float(student.sf(np.mean(d) / e, n - 1))


def forecasts() -> None:
    f, run = stored("forecasts"), pd.read_csv(RESULT / "tests.csv").set_index("test")
    rows, tenths = [], []
    for kind in KINDS:
        g = f[f["kind"] == kind]
        y, month = g["y"].to_numpy(), g["month"].to_numpy()
        loss = {c: lost(g[c], y) for c in g if c.startswith("p ")}
        for model in MODELS:
            name, own = f"{kind}: {model}", loss[f"p {model} own"]
            for k in AGAINST:
                d = loss["p base" if k == "base" else f"p {model} {k}"] - own
                m, e, p = one_sided(d, month)
                _, e2, p2 = one_sided(d, g["i"].to_numpy())
                there = run.loc[name]
                rows.append({"test": name, "against": k, "events": len(g), "run": there[
                    f"over {k}: gap"], "own": m, "difference": m - there[f"over {k}: gap"],
                    "error_months": e, "error_coins": e2, "p_run": there[f"over {k}: p"],
                    "p_months": p, "p_student": by_student(d, month), "p_coins": p2})
            q = g[f"p {model} own"].to_numpy()
            order = np.argsort(q, kind="stable")
            for j, part in enumerate(np.array_split(order, 10)):
                tenths.append({"test": name, "tenth": j + 1, "events": len(part), "said": q[
                    part].mean(), "came": y[part].mean(), "shape_said": g[
                        f"p {model} shape"].to_numpy()[part].mean()})
        # the leads: smaller loss, and more gained beyond its own bare shape
        name = f"{kind}: network over the simple ones"
        for k in ("regression", "trees"):
            a = loss[f"p {k} own"] - loss["p network own"]
            b = (loss["p network bare"] - loss["p network own"]) - (
                loss[f"p {k} bare"] - loss[f"p {k} own"])
            for word, d in ((f"over {k}", a), (f"over {k}, beyond the shape", b)):
                m, e, p = one_sided(d, month)
                _, e2, p2 = one_sided(d, g["i"].to_numpy())
                rows.append({"test": name, "against": word, "events": len(g), "run": run.loc[
                    name, f"{word}: gap"], "own": m, "difference": m - run.loc[
                        name, f"{word}: gap"], "error_months": e, "error_coins": e2,
                    "p_run": run.loc[name, f"{word}: p"], "p_months": p,
                    "p_student": by_student(d, month), "p_coins": p2})
    r = pd.DataFrame(rows)
    write(r, "forecasts")
    write(tenths, "tenths")
    print("largest difference of a gap", r["difference"].abs().max(), "of a p",
          (r["p_run"] - r["p_months"]).abs().max())
    # own false-discovery set: the largest p of every claim, the money tests as the run has them
    top = r.groupby("test")["p_months"].max()
    p = np.sort(np.r_[top.to_numpy(), run.loc[["P1", "P2", "P3"], "p"].to_numpy(float)])
    print("smallest p of 15:", p[:3], "needed for the first place", 0.1 / 15,
          "in the set:", int((p <= 0.1 * np.arange(1, 16) / 15).sum()))


# -------------------------------------------------------------------------------------- outcomes
def outcomes() -> None:
    """"way" and "goes_on" read from the bars, and the usual share of the learning years."""
    from crypto_base import tables
    from tests_crypto_engine2 import panel

    p = panel.of_world(tables.load("2024-12-31", fine=False))
    if p.days.max() > LAST:
        raise SystemExit("a bar of the locked years")
    c, f, rows = stored("cases"), stored("forecasts"), []
    high, low, close = (np.asarray(p.logs[k], dtype=float) for k in ("high", "low", "close"))
    for kind in ("way", "goes_on"):
        g = c[c["kind"] == kind].reset_index(drop=True)
        got = np.full(len(g), np.nan)
        for i, part in g.groupby("i"):
            i, h, lo, cl = int(i), high[:, int(i)], low[:, int(i)], close[:, int(i)]
            unit = pd.Series(h - lo).rolling(60).median().shift(1).to_numpy()
            for k, t, o in zip(part.index, part["a"] + part["t"], part["o"], strict=True):
                up = h[t + 1: t + 21] >= cl[t] + 2 * unit[t]
                down = lo[t + 1: t + 21] <= cl[t] - 2 * unit[t]
                a, b = (int(x.argmax()) if x.any() else 99 for x in (up, down))
                got[k] = np.nan if a == b else float((a < b) == (o > 0))
        y = g["y"].to_numpy(float)
        both = np.isfinite(y) & np.isfinite(got)
        rows.append({"question": kind, "events": len(g), "both_decided": int(both.sum()),
                     "same": int((y[both] == got[both]).sum()),
                     "only_the_run": int((np.isfinite(y) & ~np.isfinite(got)).sum()),
                     "only_here": int((~np.isfinite(y) & np.isfinite(got)).sum())})
    # the usual share: known events more than 144 bars before the test year, without the stretch
    # of 144 bars between the two parts and without held-back windows the recogniser learned from
    for kind in KINDS:
        g = c[(c["kind"] == kind) & c["y"].notna()]
        row = (g["a"] + g["t"]).to_numpy()
        for year in (2022, 2023, 2024):
            first = int(p.days.searchsorted(pd.Timestamp(f"{year}-01-01"), side="right"))
            known = row < first - 144
            cut = np.sort(row[known])[int(0.85 * known.sum())]
            use = known & ((row < cut - 144) | ((row >= cut) & ~g["learned"].to_numpy(bool)))
            q = f[(f["kind"] == kind) & (f["year"] == year)]
            rows.append({"question": f"usual share, {kind} {year}", "events": int(use.sum()),
                         "own": g["y"].to_numpy()[use].mean(), "run": q["p base"].mean()})
    write(rows, "outcomes")


# ------------------------------------------------------------------------------------------- eye
def recognisers() -> tuple:
    """(the two networks as one recogniser, the simple ones) from the shelf, with the limits the
    run used. Read, not made."""
    from tests_crypto_engine2_models import compare as cm
    from tests_crypto_engine2_models import recognise as rc
    from tests_crypto_engine2_models import settings as st

    rule = st.rule_state()[:12]
    limits = json.loads((rc.folder() / f"picture_limits_{rule}.json").read_text())
    fits = [rc.load(f"picture_s{k}")[:2] for k in limits["seeds"]]
    with open(rc.folder() / f"simple_{rule}.pickle", "rb") as g:
        simple = pickle.load(g)
    return cm.Recogniser("picture", fits, limits["speak"], limits["early"]), simple


def grouped(p: np.ndarray) -> np.ndarray:
    """Eighteen names and "nothing" -> ten families and "nothing"."""
    from tests_crypto_engine2_models import settings as st

    out = np.zeros((len(p), 11))
    for k, name in enumerate(st.NAMES):
        out[:, st.FAMILY_OF[name]] += p[:, k]
    out[:, 10] = p[:, -1]
    return out


def spoken(p: np.ndarray, limit) -> np.ndarray:
    """The family furthest above its own limit, or 10; with one limit, the likeliest family if the
    chance of any pattern reaches it."""
    if isinstance(limit, float):
        return np.where(1 - p[:, 10] >= limit, p[:, :10].argmax(1), 10)
    over = p[:, :10] / np.asarray(limit)
    return np.where((over >= 1).any(1), over.argmax(1), 10)


def exact(more: int, less: int) -> float:
    """Chance of at least ``more`` heads in ``more + less`` throws."""
    n = more + less
    return sum(comb(n, k) for k in range(more, n + 1)) / 2**n if n else 1.0


def eye() -> None:
    from tests_crypto_engine2_models import owner as ow
    from tests_crypto_engine2_models import settings as st

    marks, key = ow.round_two()                                # refuses unless both are frozen
    run = json.loads((RESULT / "recognition.json").read_text())["eye"]["round two"]
    charts = []
    for m in marks["marks"]:
        h = key["charts"][m["id"]]
        if h["again"] or "mark" not in m:
            continue
        name = m.get("name") or h.get("name")
        name = "flag" if name == "pennant" else name
        his = {"not": 10, "borderline": -1, "real": st.FAMILY_OF.get(name, -2)}[m["mark"]]
        charts.append({"size": h["size"], "i": h["i"], "t": h["t"], "his": his, "word": m["mark"],
                       "origin": h["source"], "own_name": bool(m.get("name"))})
    f = pd.DataFrame(charts)
    end = [ow.ck.panel(s).days[t] for s, t in zip(f["size"], f["t"], strict=True)]
    if max(end) > LAST:
        raise SystemExit("a chart of the locked years")
    learned = (f["i"] % 2 == 0) & (pd.DatetimeIndex(end) <= pd.Timestamp("2022-01-01"))
    f = f[~learned.to_numpy()].reset_index(drop=True)
    net, simple = recognisers()
    seen, figures, tracks, at = ow.last_bars([ow.tape_to(r.size, r.i, r.t)
                                              for r in f.itertuples()])
    family = np.array([*(st.FAMILY_OF[n] for n in st.NAMES), 10])
    p = {"network": grouped(net.tell(tracks, at)["kind"])} | {
        m.name: m.tell(figures)["kind"] for m in simple}
    says = {"checklist": np.where(seen["verdict"] == 3, family[seen["name"]], 10),
            "network": spoken(p["network"], net.speak)} | {
        m.name: spoken(p[m.name], m.speak) for m in simple}
    his = f["his"].to_numpy()
    ok = his >= 0
    right = {k: (v == his)[ok] for k, v in says.items()}
    rows = []
    for k, v in right.items():
        more, less = int((v & ~right["checklist"]).sum()), int((right["checklist"] & ~v).sum())
        there = run["agreement"]["picture" if k == "network" else k]
        r = {"claim": "R1", "who": k, "charts": int(ok.sum()), "right": int(v.sum()),
             "share": v.mean(), "run": there, "difference": v.mean() - there}
        if k != "checklist":
            r |= {"only_it": more, "only_the_checklist": less, "gap": (more - less) / ok.sum(),
                  "run_gap": run["R1"]["picture" if k == "network" else k]["difference"],
                  "p": exact(more, less)}
        rows.append(r)
    # the limits as they stood before random walks were added to them (08:47 on 28 December), and
    # no limit at all but the choice of the likeliest of ten families or nothing
    old = json.loads((shelf() / "fits/98ac6264bf93/picture_limits_32b0be87c277.json").read_text())
    for k, v in (("network, limits before their last change", spoken(p["network"], old["speak"])),
                 ("network, no limits", p["network"].argmax(1))):
        v = (v == his)[ok]
        rows.append({"claim": "R1", "who": k, "charts": int(ok.sum()), "right": int(v.sum()),
                     "share": v.mean()})
    quiet = says["checklist"] == 10
    good, bad = (np.flatnonzero(quiet & (f["word"] == w).to_numpy()) for w in ("real", "not"))
    rng, areas = np.random.default_rng(3), {}
    a, b = (rng.integers(0, len(x), (DRAWS, len(x))) for x in (good, bad))
    for k, q in p.items():
        s = 1 - q[:, 10]
        win = (s[good][:, None] > s[bad][None]) + 0.5 * (s[good][:, None] == s[bad][None])
        areas[k] = np.array([win[np.ix_(x, y)].mean() for x, y in zip(a, b, strict=True)])
        there = run["R2"]["picture" if k == "network" else k]
        luck = np.array([rng.permutation(np.r_[s[good], s[bad]]) for _ in range(DRAWS)])
        rank = luck.argsort(1).argsort(1)[:, : len(good)].sum(1)
        best = np.r_[s[good], s[bad]].argsort().argsort()[: len(good)].sum()
        rows.append({"claim": "R2", "who": k, "charts": len(good) + len(bad), "right": len(good),
                     "share": win.mean(), "run": there["area"], "difference": win.mean() - there[
                         "area"], "low": np.quantile(areas[k], 0.025), "high": np.quantile(
                             areas[k], 0.975), "p": (1 + (rank >= best).sum()) / (1 + DRAWS)})
    d = areas["network"] - areas["regression"]
    rows.append({"claim": "R2", "who": "network less regression", "share": d.mean(),
                 "low": np.quantile(d, 0.025), "high": np.quantile(d, 0.975)})
    write(rows, "eye")

    # where the charts came from. On all but those without a call he saw a name and its lines first
    rows = []
    first = p["network"][:, :10].argmax(1)
    groups = {"the checklist's own calls": f["origin"] == "v2", "forming": f["origin"] ==
              "v2 forming", "rejected signals of the first engine": f["origin"] == "v1",
              "nothing called": f["origin"] == "none",
              "all but the checklist's own calls": f["origin"] != "v2", "all": f["origin"] != ""}
    for name, g in groups.items():
        k = g.to_numpy() & ok
        real = k & (his != 10)
        n = says["network"]
        one, two = ((says[w] == his) & k for w in ("network", "checklist"))
        rows.append({"charts_from": name, "judged": int(k.sum()), "a_pattern_to_him": int(
            real.sum()), **{f"right_{w}": int((v == his)[k].sum()) for w, v in says.items()},
            "only_the_network": int((one & ~two).sum()), "only_the_checklist": int(
                (two & ~one).sum()), "always_nothing": int((his == 10)[k].sum()),
            "network_silent_on_his_patterns": int((real & (n == 10)).sum()),
            "network_other_name": int((real & (n != 10) & (n != his)).sum()),
            "network_first_guess_right": int((real & (first == his)).sum()),
            "he_wrote_a_name_himself": int((k & f["own_name"].to_numpy()).sum())})
    write(rows, "eye_by_origin")
    

# ----------------------------------------------------------------------------------------- early
def first_bars(says: np.ndarray, piece: np.ndarray, t: np.ndarray) -> list[tuple]:
    """(stretch, family, bar) where a family is named and was not in the ten bars before."""
    out = []
    order = np.lexsort((t, says, piece))
    before = None
    for k in order:
        if says[k] == 10:
            continue
        here = (piece[k], says[k], t[k])
        if before is None or before[:2] != here[:2] or here[2] - before[2] > 10:
            out.append(here)
        before = here
    return out


def early() -> None:
    from tests_crypto_engine2 import coins as ck

    from tests_crypto_engine2_models import settings as st
    from tests_crypto_engine2_models.labels import EACH
    from tests_crypto_engine2_models.tracks import Tracks

    with open(shelf() / "sheets" / f"held_out_{st.label_state()[:12]}.pickle", "rb") as g:
        s = pickle.load(g)
    f = s.rows
    if f["day"].max() > LAST or f["day"].min() < pd.Timestamp("2022-01-01") or (
            f["i"] % 2 == 0).any() or f["dealt"].any():
        raise SystemExit("bars that do not belong here")
    run = json.loads((RESULT / "recognition.json").read_text())["early"]
    net, simple = recognisers()
    family = np.array([*(st.FAMILY_OF[n] for n in st.NAMES), 10])
    chances = {"picture": grouped(net.tell(Tracks.of(s.tapes), f["at"].to_numpy(int))["next"])} | {
        m.name: m.tell(s.figures)["next"] for m in simple}
    limit = {"checklist": 1.0, "picture": net.early} | {m.name: m.early for m in simple}
    # the family a recogniser would name at every bar, and how sure it is that anything comes
    guess = {k: p[:, :10].argmax(1) for k, p in chances.items()}
    sure = {k: 1 - p[:, 10] for k, p in chances.items()}
    clean = (f["verdict"] == 3).to_numpy()
    guess["checklist"], sure["checklist"] = np.where(clean, family[f["name"]], 10), clean * 1.0
    says = {k: np.where(sure[k] >= limit[k], guess[k], 10) for k in limit}
    piece, t = f["piece"].to_numpy(int), f["t"].to_numpy(int)
    n_pieces = np.arange(len(s.tapes))
    begin, stop = np.searchsorted(piece, n_pieces), np.searchsorted(piece, n_pieces, side="right")
    grade = s.figures.reshape(len(f), 10, len(EACH))[..., EACH.index("grade")]
    rng, breaks, chance, later = np.random.default_rng(5), [], [], {}
    for k, done in enumerate(s.done):
        x = t[begin[k]: stop[k]]
        if not len(x):
            continue
        bars = {}
        for bar, name, *_ in done:
            if x[0] < bar <= x[-1] + 1:
                bars.setdefault(family[name], []).append(bar)
        for g, at in bars.items():
            later[k, g], at = at, np.array(at)
            # bars of the same stretch without a break of this family near: what is "found" there
            free = x[(np.abs(x[:, None] - at[None]).min(1) > 60) & (x > x[0] + 60)]
            for bar in at:
                if ((x >= bar - 60) & (x < bar)).any():
                    if len(free):
                        chance += [(len(breaks), k, g, int(b)) for b in rng.choice(free, 5)]
                    breaks.append((len(breaks), k, g, bar))

    def surest(who, rows):
        """How sure ``who`` was at most of that family, five to sixty bars before."""
        out = np.zeros(len(rows))
        for n, (_, k, g, bar) in enumerate(rows):
            a, b = begin[k] + np.searchsorted(t[begin[k]: stop[k]], [bar - 60, bar - 4])
            here = guess[who][a:b] == g
            out[n] = sure[who][a:b][here].max(initial=0)
        return out
    top = {(who, w): surest(who, r) for who in limit for w, r in (("break", breaks),
                                                                  ("chance", chance))}
    found = {who: top[who, "break"] >= limit[who] for who in limit}
    luck = {who: float((top[who, "chance"] >= limit[who]).mean()) for who in limit}
    # had the checklist a candidate of that family on its table by then?
    table = np.zeros(len(breaks))
    for n, k, g, bar in breaks:
        a, b = begin[k] + np.searchsorted(t[begin[k]: stop[k]], [bar - 60, bar - 4])
        table[n] = grade[a:b, g].max(initial=0)
    coin = np.array([s.meta[k]["i"] for _, k, *_ in breaks])
    year = pd.DatetimeIndex([ck.panel(s.meta[k]["size"]).days[s.meta[k]["row"] + bar]
                             for _, k, _, bar in breaks]).year.to_numpy()
    ends, rows = np.array([len(x.s) for x in s.tapes]), []
    for who, w in says.items():
        calls = [c for c in first_bars(w, piece, t) if c[2] + 40 < ends[c[0]]]
        came = [any(x < b <= x + 40 for b in later.get((k, g), [])) for k, g, x in calls]
        r = {"who": who, "breaks": len(breaks), "found": found[who].mean(),
             "run_found": run[who]["found"], "first_calls": len(calls), "run_calls": run[who][
                 "calls"], "came_true": np.mean(came), "run_came_true": run[who]["precision"],
             "bars_named": (w != 10).mean(), "found_by_chance": luck[who]}
        if who != "checklist":
            d = found[who].astype(float) - found["checklist"]
            m, e, p = one_sided(d, coin)
            new = found[who] & ~found["checklist"]
            # as quiet as the checklist where nothing comes: the limit at which it "finds" as
            # often by chance. What is left is seeing earlier
            even = np.quantile(top[who, "chance"], 1 - luck["checklist"])
            level = top[who, "break"] >= even
            m2, e2, p2 = one_sided(level.astype(float) - found["checklist"], coin)
            r |= {"more": m, "run_more": run[who]["more_found"], "error": e, "p": p,
                  **{f"more_{y}": d[year == y].mean() for y in (2022, 2023, 2024)},
                  "more_by_chance": luck[who] - luck["checklist"],
                  "new_finds": int(new.sum()),
                  "lost_finds": int((found["checklist"] & ~found[who]).sum()),
                  "of_new_on_the_checklists_table": (table[new] > 0).mean(),
                  "of_new_borderline_or_clean_there": (table[new] > 1).mean(),
                  "even_limit": even, "found_when_even": level.mean(), "chance_when_even": (
                      top[who, "chance"] >= even).mean(), "more_when_even": m2,
                  "error_when_even": e2, "p_when_even": p2}
        rows.append(r)
    d = found["picture"].astype(float) - found["trees"]
    m, e, _ = one_sided(d, coin)
    rows.append({"who": "network less trees", "more": m, "error": e})
    write(pd.DataFrame(rows).set_index("who").T.reset_index(names="figure"), "early")


# --------------------------------------------------------------------------------------- made up
def made_up() -> None:
    """The noise check's own tables, 20 markets in which nothing leads to anything."""
    from tests_crypto_engine2_models import settings as st

    where = shelf() / "calibration" / st.code_state()[:12] / "full"
    f = pd.concat([pd.read_csv(q) for q in sorted(where.glob("noise_*.csv"))])
    f = f[f["kind"] == "noise"]
    run, rows = pd.read_csv(RESULT / "tests.csv").set_index("test"), []
    for test, g in f[f["tier"] != "money"].groupby("test", sort=False):
        for c in (c for c in f if c.endswith(": gap") and np.isfinite(run.loc[test, c])):
            rows.append({"test": test, "against": c[:-5], "markets": len(g), "made_up_mean": g[
                c].mean(), "made_up_least": g[c].min(), "made_up_most": g[c].max(),
                "real_coins": run.loc[test, c]})
    write(rows, "made_up")


if __name__ == "__main__":
    {"forecasts": forecasts, "outcomes": outcomes, "eye": eye, "early": early,
     "made_up": made_up}[sys.argv[1]]()
