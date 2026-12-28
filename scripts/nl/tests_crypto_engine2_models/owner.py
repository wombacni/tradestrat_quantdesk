"""Recognition against the owner's eye, and on charts nobody has marked.

His first round (240 charts, 27 December 2026) was dealt into halves A and B by seed before any rule
was touched (``mark/held_out.py``). The same halves serve here. Half A: development, and only its
charts from before 2022; the tuned variant may learn from it. Half B: judged, never learned from.
His second round is opened by ``round_two`` alone, which refuses while this plan or that of stage 2
is not frozen. No price after a chart's last bar is read here, and nothing here goes into a
forecast.
"""

from __future__ import annotations

import copy
import json
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from scipy.stats import binom, mannwhitneyu
from tests_crypto_engine2 import coins as ck
from tests_crypto_engine2 import context as cx
from tests_crypto_engine2 import detect2 as d2

from . import compare as cm
from . import labels as lb
from . import recognise as rc
from .nets import look
from .settings import FAMILY_OF, ID, NAMES, SEED, TRAIN_END, R, private
from .tracks import Tracks, coarser

ONE = private().parent / "mark"
TWO = private().parent / "mark2"
FIRST = "marks_2026-12-27.json"
SILENT = rc.SILENT
BORDER, UNNAMED = -1, -2


def round_one() -> tuple[dict, dict]:
    return (json.loads((ONE / FIRST).read_text()), json.loads((ONE / "key.json").read_text()))


def round_two(path: Path | None = None) -> tuple[dict, dict]:
    """Only with both plans frozen."""
    from bench import prereg
    from tests_crypto_engine2 import round2, stage2

    prereg.require_frozen(ID)
    prereg.require_frozen(stage2.ID)
    path = path or round2.newest(TWO)
    return json.loads(path.read_text()), json.loads((path.parent / "key.json").read_text())


def halves(key: dict) -> dict:
    from tests_crypto_engine2.mark.held_out import halves as dealt

    return dealt(key["charts"])


def family(name: str) -> int:
    """He was shown "pennant" in the first round and calls it a flag; so does the engine now."""
    return FAMILY_OF["flag" if name == "pennant" else name]


def truth(marks: dict, key: dict) -> pd.DataFrame:
    """One row a chart: ``his``: number of the family, SILENT for "not a pattern", BORDER, or
    UNNAMED for a pattern without a name. Charts shown again are left out."""
    rows = []
    for m in marks["marks"]:
        h = key["charts"][m["id"]]
        if "mark" not in m or h.get("again"):
            continue
        name = m.get("name") or h.get("name")
        his = {"not": SILENT, "borderline": BORDER}.get(m["mark"])
        if his is None:
            his = UNNAMED if not name else family(name)
        rows.append({"id": m["id"], "source": h["source"], "size": h["size"], "i": h["i"],
                     "t": h["t"], "his": his, "real": m["mark"] == "real",
                     "no": m["mark"] == "not"})
    return pd.DataFrame(rows)


def away(key: dict) -> list[tuple]:
    """(coin, first moment, last moment) around the charts of the first round, for the split."""
    out = []
    for h in key["charts"].values():
        hours = {"h4": 4, "d1": 24}[h["size"]] * R["keep_away"]
        day = ck.panel(h["size"]).days[h["t"]]
        out.append((h["i"], day - pd.Timedelta(hours=hours), day + pd.Timedelta(hours=hours)))
    return out


def seen_in_training(f: pd.DataFrame) -> np.ndarray:
    """Charts that lie on a coin and in the time the networks learned from: not held out. For the
    second round, whose places are unknown until both plans are frozen."""
    return (f["i"].to_numpy() % 2 == 0) & (last_day(f) <= TRAIN_END + pd.Timedelta(days=1))


def last_day(f: pd.DataFrame) -> pd.DatetimeIndex:
    """End of the last bar of every chart."""
    return pd.DatetimeIndex([ck.panel(s).days[t] for s, t in zip(f["size"], f["t"], strict=True)])


# ----------------------------------------------------------------------- the charts, cut at t
def tape_to(size: str, i: int, t: int) -> cx.Tape:
    """The stretch up to and with bar ``t``. What came later is not in it."""
    p = ck.panel(size)
    a, s = ck.piece_at(size, i, t)
    w, n = slice(a, t + 1), t + 1 - a
    quote, buy, late = (np.nan_to_num(p.get(k)[w, i].astype(float))
                        for k in ("quote", "buy", "late"))
    return cx.Tape(d2.Series.of(*(x[:n] for x in (s.open, s.high, s.low, s.close, s.volume)),
                                logs=True), quote, buy, late)


def last_bars(tapes: list[cx.Tape]) -> tuple[pd.DataFrame, np.ndarray, Tracks, np.ndarray]:
    """What the checklist says at the last bar of each tape, its figures, and the bars."""
    tracks, out, figures = Tracks.of(tapes), [], []
    for k, t in enumerate(tapes):
        n = len(t.s) - 1
        r = lb.read_bar(lb.sides_of(t.s), n)
        out.append({"piece": k, "t": n, "name": r.name, "stage": r.stage, "quality": r.quality,
                    "verdict": r.verdict, "at": tracks.offset[k] + n})
        figures.append(r.figures)
    f = pd.DataFrame(out)
    return f, np.stack(figures), tracks, f["at"].to_numpy(int)


def answers(tapes: list, networks: list, simple: list) -> tuple[pd.DataFrame, dict]:
    """(says <name> for every recogniser, how sure each is that there is a pattern at all)."""
    f, x, tracks, at = last_bars(tapes)
    out, sure = {"checklist": cm.of_checklist(f)}, {}
    for r in networks:
        p = r.tell(tracks, at)
        out[r.name], sure[r.name] = r.says(p), 1 - rc.families(p["kind"])[:, SILENT]
    for r in simple:
        p = r.tell(x)["kind"]
        out[r.name], sure[r.name] = cm.said(p, r.speak), 1 - p[:, SILENT]
    return pd.DataFrame(out), sure


# ------------------------------------------------------------------------------------- claims
def mcnemar(a: np.ndarray, b: np.ndarray) -> dict:
    """Is ``a`` right more often than ``b`` on the same charts? Exact, one-sided."""
    a, b = np.asarray(a, bool), np.asarray(b, bool)
    more, less, n = int((a & ~b).sum()), int((b & ~a).sum()), len(a)
    d = (more - less) / n if n else np.nan
    error = np.sqrt(max(more + less - (more - less) ** 2 / n, 0)) / n if n else np.nan
    return {"charts": n, "only_first_right": more, "only_second_right": less, "difference": d,
            "low": d - 1.96 * error, "high": d + 1.96 * error,
            "p": float(binom.sf(more - 1, more + less, 0.5)) if more + less else 1.0}


def area(x: np.ndarray, good: np.ndarray, bad: np.ndarray) -> dict:
    """How often a chart he calls real gets more than one he calls none (50%: guessing)."""
    a, b = x[good], x[bad]
    if len(a) < 5 or len(b) < 5:
        return {"real": len(a), "none": len(b), "area": np.nan, "p": 1.0}
    u = mannwhitneyu(a, b, alternative="greater")
    return {"real": len(a), "none": len(b), "area": float(u.statistic / len(a) / len(b)),
            "p": float(u.pvalue)}


def against_his_eye(f: pd.DataFrame, networks: list, simple: list) -> dict:
    """R1 and R2 on the charts of ``f`` (from ``truth``)."""
    tapes = [tape_to(r.size, r.i, r.t) for r in f.itertuples()]
    says, sure = answers(tapes, networks, simple)
    his = f["his"].to_numpy(int)
    judged = his >= 0
    ok = {k: (says[k].to_numpy(int) == his)[judged] for k in says}
    quiet = says["checklist"].to_numpy(int) == SILENT
    out = {"charts": len(f), "judged": int(judged.sum()),
           "agreement": {k: float(v.mean()) for k, v in ok.items()},
           "R1": {k: mcnemar(ok[k], ok["checklist"]) for k in ok if k != "checklist"},
           "R2": {k: area(v, quiet & f["real"].to_numpy(bool), quiet & f["no"].to_numpy(bool))
                  for k, v in sure.items()}}
    kinds = pd.DataFrame(ok).groupby(his[judged]).agg("mean")
    kinds.index = [([*rc.FAMILY, "nothing"])[k] for k in kinds.index]
    out["by_family"] = kinds.assign(charts=np.unique(his[judged], return_counts=True)[1]
                                    ).round(3).to_dict("index")
    named = quiet & (his >= 0) & (his != SILENT)
    out["missed_by_the_checklist"] = {"charts": int(named.sum()), **{
        k: int((says[k].to_numpy(int) == his)[named].sum()) for k in says if k != "checklist"}}
    return out


# ------------------------------------------------------------------- the same chart, changed
def changed(t: cx.Tape, how: str, rng) -> cx.Tape:
    """``noise``: every price moved by a tenth of a usual range; ``earlier``: seen one bar before;
    ``coarser``: two bars put together, the last one ending at the same moment."""
    c, s = R["same"], t.s
    if how == "earlier":
        return cx.first(t, len(s) - c["shift"])
    if how == "coarser":
        return coarser(t, c["coarser"])
    e = c["noise"] * np.nan_to_num(s.unit)[:, None] * rng.normal(size=(len(s), 4))
    o, h, lo, cl = (x + e[:, k] for k, x in enumerate((s.open, s.high, s.low, s.close)))
    return cx.Tape(d2.Series.of(o, np.maximum(h, np.maximum(o, cl)), np.minimum(
        lo, np.minimum(o, cl)), cl, s.volume, logs=True), t.quote, t.buy, t.late)


CHANGES = ("noise", "earlier", "coarser")


def sameness(s: lb.Sheet, networks: list, simple: list, seed: int = 5) -> dict:
    """Of windows in which a recogniser names a pattern: how often does it give the same family
    after a change? Each on its own calls, and beside it on those all of them share with the
    checklist."""
    rng = np.random.default_rng([SEED, seed])
    f = s.rows[~s.rows["dealt"].to_numpy(bool)]
    f = f[f["t"] >= 2 * d2.K["warm"] + 10]
    f = f.iloc[np.sort(rng.permutation(len(f))[: R["same"]["windows"]])]
    tapes = [cx.first(s.tapes[r.piece], int(r.t) + 1) for r in f.itertuples()]
    before, _ = answers(tapes, networks, simple)
    out = {}
    for how in CHANGES:
        now, _ = answers([changed(t, how, rng) for t in tapes], networks, simple)
        own = {}
        for k in before:
            called = before[k].to_numpy(int) != SILENT
            both = called & (before["checklist"] == before[k]).to_numpy()
            same = (before[k] == now[k]).to_numpy()
            own[k] = {"calls": int(called.sum()), "same": float(same[called].mean())
                      if called.any() else np.nan, "shared": int(both.sum()),
                      "same_of_shared": float(same[both].mean()) if both.any() else np.nan,
                      "checklist_same_of_shared": float(
                          (before["checklist"] == now["checklist"]).to_numpy()[both].mean())
                      if both.any() else np.nan}
            if k != "checklist":
                own[k]["test"] = mcnemar(same[both], (before["checklist"] == now["checklist"]
                                                      ).to_numpy()[both])
        out[how] = own
    return out


# ------------------------------------------------------------------------------ how early
def earliness(s: lb.Sheet, networks: list, simple: list, draws: int = 2000) -> dict:
    """R5 on the bars of a sheet: found five bars ahead, and how often first calls are right."""
    keep = ~s.rows["dealt"].to_numpy(bool)
    f, ends = s.rows[keep].reset_index(drop=True), cm.ends_of(s)
    done, tracks = cm.only(s.done, f), Tracks.of(s.tapes)
    says = {"checklist": cm.of_checklist(f)}
    for r in networks:
        says[r.name] = r.foresees(r.tell(tracks, f["at"].to_numpy(int)))
    for r in simple:
        says[r.name] = cm.said(r.tell(s.figures[keep])["next"], r.early)
    got = {k: cm.early(f, v, done, ends) for k, v in says.items()}
    own, out = got["checklist"], {}
    coin = np.array([s.meta[p]["i"] for p, _, _ in own["at"]], dtype=int)
    rng = np.random.default_rng([SEED, 6])
    who, k = np.unique(coin, return_inverse=True) if len(coin) else (np.zeros(0, int), coin)
    for name, g in got.items():
        r = {a: g[a] for a in ("calls", "precision", "breaks", "found", "lead")}
        if name != "checklist" and len(coin):
            least = R["early"]["least_lead"]
            d = (g["leads"] >= least).astype(float) - (own["leads"] >= least)
            a, n = np.bincount(k, weights=d), np.bincount(k)
            pick = rng.integers(0, len(who), (draws, len(who)))
            x = a[pick].sum(1) / n[pick].sum(1)
            r |= {"more_found": float(d.mean()), "low": float(np.quantile(x, 0.025)),
                  "high": float(np.quantile(x, 0.975)),
                  "p": (1 + int((x <= 0).sum())) / (1 + draws),
                  "precision_against": g["precision"] - own["precision"]}
        out[name] = r
    return out


# ------------------------------------------------------------------------- the tuned variant
def tuned(r: cm.Recogniser, f: pd.DataFrame, say=print) -> cm.Recogniser:
    """The labelled variant: the same networks shown the charts of half A with his own word for
    them. Length and pace are fixed beforehand; nothing is chosen on his marks. Charts of all years
    may teach the eye: no price after them is read and no forecast uses the tuned network."""
    c, where = R["tuned"], rc.chip()
    f = f[f["his"] >= 0]
    tapes = [tape_to(q.size, q.i, q.t) for q in f.itertuples()]
    _, _, tracks, at = last_bars(tapes)
    his = torch.as_tensor(f["his"].to_numpy(int), device=where)
    group = torch.zeros((SILENT + 1, len(NAMES) + 1), device=where)
    for k, n in enumerate(NAMES):
        group[FAMILY_OF[n], k] = 1
    group[SILENT, len(NAMES)] = 1
    fits = []
    for k, (net, t) in enumerate(r.fits):
        net, luck = copy.deepcopy(net), np.random.default_rng([SEED, 8, k])
        torch.manual_seed(SEED + 800 + k)
        opt = torch.optim.AdamW(net.parameters(), lr=c["rate"], weight_decay=0.05)
        for _ in range(c["epochs"]):
            net.train()
            for part in np.array_split(luck.permutation(len(at)), max(1, len(at) // 32)):
                bowl = f["his"].to_numpy(int)[part] == FAMILY_OF["cup"]       # has no mirror image
                flip = np.where((luck.random(len(part)) < 0.5) & ~bowl, -1.0, 1.0)
                p = net(*look(net.kind, tracks, at[part], where, flip))[0].float()
                p = (p / t["kind"]).softmax(1) @ group.T
                y = his[torch.as_tensor(part, device=where)]
                loss = -torch.log(p[torch.arange(len(part), device=where), y] + 1e-6).mean()
                opt.zero_grad(set_to_none=True)
                loss.backward()
                torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                opt.step()
        fits.append((net.eval(), t))
        say(f"  tuned {k + 1}: {len(at)} charts, last loss {float(loss.detach()):.3f}")
    return cm.Recogniser(f"{r.name}, shown half A", fits, r.speak, r.early)


# ------------------------------------------------------------------------------ random charts
def random_share(networks: list, simple: list, tapes: list, step: int) -> dict:
    """Share of the bars at which each recogniser sees a pattern where there is none meant."""
    tracks, rows, figures = Tracks.of(tapes), [], []
    for k, t in enumerate(tapes):
        sides = lb.sides_of(t.s)
        for n in range(d2.K["warm"], len(t.s), step):
            r = lb.read_bar(sides, n)
            rows.append((tracks.offset[k] + n, r.name, r.verdict))
            figures.append(r.figures)
    f = pd.DataFrame(rows, columns=["at", "name", "verdict"])
    x, at = np.stack(figures), f["at"].to_numpy(int)
    out = {"bars": len(f), "checklist": float((cm.of_checklist(f) != SILENT).mean())}
    for r in networks:
        out[r.name] = float((r.says(r.tell(tracks, at)) != SILENT).mean())
    for r in simple:
        out[r.name] = float((cm.said(r.tell(x)["kind"], r.speak) != SILENT).mean())
    return out
