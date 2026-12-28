"""Recognisers side by side: what each says, how early, and at which limit it may speak.

A network is several fits with their temperatures; the simple models read the checklist's own
figures. Everybody gets, for every family, the limit at which it says that name on dealt charts of
the held-back time, and on random walks, nine tenths as often as the checklist does: at the same
rate it spoke a little too often on fresh ones, and with one limit for all the common names
silenced the rare ones.
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

from .labels import Sheet
from .recognise import (
    HEADS,
    OF_FAMILY,
    SILENT,
    TURN,
    Split,
    chip,
    families,
    fitted,
    folder,
    load,
    predict,
    soft,
    targets,
)
from .settings import NAMES, NOTHING, SEED, M, R, rule_state, twin
from .tracks import Tracks

LONE = [k for k, n in enumerate(NAMES) if twin(n) == NOTHING]


@dataclass
class Recogniser:
    """Several fits of one kind. ``speak``: for every family the probability from which on it is
    named; ``early``: one limit for "a pattern will be complete within 20 bars"."""

    name: str
    fits: list                                                 # (network, temperatures)
    speak: list | float = 0.5
    early: float = 0.5
    log: list = field(default_factory=list)

    def tell(self, tracks: Tracks, at) -> dict:
        """Probabilities by name: mean over the fits, and over the chart and its mirror image."""
        total: dict = {k: 0.0 for k in HEADS}
        for net, t in self.fits:
            one, two = (predict(net, tracks, at, chip(), flip=f) for f in (None, -1.0))
            for k in HEADS:
                p, q = soft(one[k], t[k]), soft(two[k], t[k])[:, TURN[k]]
                if k != "stage":                               # a bowl has no mirror image
                    q[:, LONE] = p[:, LONE]
                total[k] = total[k] + (p + q) / (2 * len(self.fits))
        return {k: p / p.sum(1, keepdims=True) for k, p in total.items()}

    def says(self, p: dict) -> np.ndarray:
        return said(families(p["kind"]), self.speak)

    def foresees(self, p: dict) -> np.ndarray:
        return said(families(p["next"]), self.early)


def said(p: np.ndarray, least) -> np.ndarray:
    """Number of the family, or SILENT. ``least``: a limit for "there is a pattern", or one for each
    family; then the family furthest above its own limit is named."""
    if np.ndim(least) == 0:
        return np.where(1 - p[:, SILENT] >= least, p[:, :SILENT].argmax(1), SILENT)
    over = p[:, :SILENT] / np.maximum(np.asarray(least, dtype=float), 1e-9)
    return np.where(over.max(1) >= 1, over.argmax(1), SILENT)


def of_checklist(f: pd.DataFrame) -> np.ndarray:
    name = f["name"].to_numpy(int)
    clean = f["verdict"].to_numpy(int) == 3
    return np.where(clean, OF_FAMILY[np.minimum(name, NOTHING - 1)], SILENT)


def operating_point(there: np.ndarray, checklist_share: float) -> float:
    """The smallest limit at which not more than the checklist's share of the rows is called."""
    if not len(there):
        return 1.01
    k = int(np.floor(checklist_share * len(there)))
    v = np.sort(there)[::-1]
    return float(np.nextafter(v[k], 2.0)) if k < len(v) else 0.0


def family_limits(p: np.ndarray, checklist: np.ndarray, margin: float) -> list[float]:
    """For every family the limit at which its name is said ``margin`` times as often as by the
    checklist, if it stood alone; where two are above theirs only one is named, so it is less."""
    return [operating_point(p[:, k], margin * float((checklist == k).mean()) if len(p) else 0.0)
            for k in range(SILENT)]


# ------------------------------------------------------------------- how early, and how often right
def first_calls(f: pd.DataFrame, says: np.ndarray, quiet: int) -> pd.DataFrame:
    """The first bar of every stretch in which a family is called: none in the bars before."""
    g = f[["piece", "t"]].assign(says=says)
    g = g[g["says"] != SILENT].sort_values(["piece", "says", "t"])
    gap = g.groupby(["piece", "says"])["t"].diff()
    return g[gap.isna() | (gap > quiet)]


def early(f: pd.DataFrame, says: np.ndarray, done: list, ends: np.ndarray) -> dict:
    """``precision``: of the first calls, how many are followed by a clean break of that family
    within 40 bars (calls too near the end of a stretch are not counted). ``found``: of the breaks,
    how many were called at least five bars before; ``lead``: median bars ahead."""
    c = R["early"]
    broke = {(p, OF_FAMILY[n]): [] for p, d in enumerate(done) for _, n, _, _ in d}
    for p, d in enumerate(done):
        for t, n, _, _ in d:
            broke[p, OF_FAMILY[n]].append(t)
    calls = first_calls(f, says, c["quiet"])
    calls = calls[calls["t"].to_numpy() + c["comes_within"] < ends[calls["piece"].to_numpy(int)]]

    def follows(p, g, t):
        x = np.asarray(broke.get((p, g), []), dtype=int)
        return bool(((x > t) & (x <= t + c["comes_within"])).any())
    right = [follows(p, g, t) for p, t, g in calls.itertuples(index=False)]
    at = {k: v["t"].to_numpy() for k, v in f.assign(says=says).groupby(["piece", "says"])}
    seen = {k: v["t"].to_numpy() for k, v in f.groupby("piece")}
    lead, first = [], []
    for (p, g), bars in broke.items():
        x, all_ = at.get((p, g), np.zeros(0, int)), seen.get(p, np.zeros(0, int))
        for t in bars:
            if not ((all_ >= t - c["look_back"]) & (all_ < t)).any():
                continue                                       # nobody looked before this break
            k = x[(x >= t - c["look_back"]) & (x < t)]
            lead.append(t - k.min() if len(k) else 0)
            first.append((p, t, g))
    lead = np.array(lead)
    return {"calls": len(calls), "precision": float(np.mean(right)) if right else np.nan,
            "breaks": len(lead), "found": float((lead >= c["least_lead"]).mean())
            if len(lead) else np.nan,
            "lead": float(np.median(lead[lead > 0])) if (lead > 0).any() else np.nan,
            "right": np.array(right, dtype=float), "pieces": calls["piece"].to_numpy(int),
            "leads": lead, "at": first}


def early_point(f, p: np.ndarray, done, ends, precision: float) -> float:
    """The smallest limit at which first calls are right as often as the checklist's."""
    there = 1 - p[:, SILENT]
    grid = np.unique(np.quantile(there, np.linspace(0.3, 0.995, 40))) if len(there) else [1.01]
    for v in grid:
        got = early(f, said(p, v), done, ends)
        if got["calls"] >= 20 and got["precision"] >= precision:
            return float(v)
    return float(grid[-1])


# -------------------------------------------------------------------------------- simple models
@dataclass
class Simple:
    """Regression or trees on the checklist's own figures, asked the same two questions."""

    name: str
    models: dict
    speak: list | float = 0.5
    early: float = 0.5

    def tell(self, figures: np.ndarray) -> dict:
        """By family; the last column is "nothing"."""
        out = {}
        for k, m in self.models.items():
            p = np.zeros((len(figures), SILENT + 1))
            p[:, m.classes_.astype(int)] = m.predict_proba(figures)
            out[k] = p
        return out


def simple(which: str, s: Sheet, sp: Split, most: int = 60000) -> Simple:
    from sklearn.ensemble import HistGradientBoostingClassifier as Trees
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    c, f, out = R["simple"], s.rows, {}
    y = {"kind": of_checklist(f), "next": np.where(
        f["next"] < 0, -1, np.where(f["next"] == NOTHING, SILENT, OF_FAMILY[np.minimum(
            f["next"].to_numpy(int), NOTHING - 1)]))}
    w = targets(f)["weight"]
    luck = np.random.default_rng([SEED, 7])
    fit = luck.permutation(sp.fit)[:most]
    for k, v in y.items():
        a, b = fit[v[fit] >= 0], sp.check[v[sp.check] >= 0]
        made = [make_pipeline(StandardScaler(), LogisticRegression(alpha=1 / q, max_iter=300))
                for q in c["strengths"]] if which == "regression" else [
            Trees(max_iter=n, learning_rate=c["rate"], max_leaf_nodes=c["leaves"],
                  min_samples_leaf=c["least_leaf"], l2_regularization=M["trees"]["ridge"],
                  early_stopping=False, random_state=SEED)
            for n in c["trees"]]
        tried = []
        for m in made:
            extra = {"logisticregression__sample_weight": w[a]} if which == "regression" else {
                "sample_weight": w[a]}
            m.fit(s.figures[a], v[a], **extra)
            p = np.full((len(b), SILENT + 1), 1e-9)
            p[:, m.classes_.astype(int)] = m.predict_proba(s.figures[b])
            tried.append((float(-np.log(p[np.arange(len(b)), v[b]] + 1e-9).mean()), len(tried), m))
        out[k] = min(tried, key=lambda q: q[:2])[2]
    return Simple(which, out)


# ---------------------------------------------------------------------------------- whole stage
def ends_of(s: Sheet) -> np.ndarray:
    return np.array([len(t.s) for t in s.tapes])


def settle(tell, s: Sheet, sp: Split, walks: tuple) -> tuple[list, float]:
    """(limits for speaking, limit for foreseeing) from the held-back rows. ``tell``: rows -> the
    two tables by family. ``walks``: (the first table on random walks, the checklist's answers
    there); of the limits on dealt charts and on walks the higher counts."""
    f = s.rows.iloc[sp.check]
    p = tell(sp.check)
    dealt = f["dealt"].to_numpy(bool)
    speak = np.maximum(family_limits(p["kind"][dealt], of_checklist(f)[dealt], R["margin"]),
                       family_limits(*walks, R["margin"])).tolist()
    real = ~dealt
    g, ends = f[real], ends_of(s)
    own = early(g, of_checklist(g), only(s.done, g), ends)
    return speak, early_point(g, p["next"][real], only(s.done, g), ends, own["precision"])


def only(done: list, f: pd.DataFrame) -> list:
    """The breaks of the stretches and the time that ``f`` covers."""
    span = f.groupby("piece")["t"].agg(["min", "max"])
    return [[d for d in x if span.loc[p, "min"] < d[0] <= span.loc[p, "max"] + 1]
            if p in span.index else [] for p, x in enumerate(done)]


def assemble(name: str, tracks: Tracks, s: Sheet, sp: Split, walks: Sheet) -> Recogniser:
    """The fits of a kind as one recogniser, with its two limits (made once, then read)."""
    seeds = [k for k in R["seeds"] if fitted(f"{name}_s{k}")]
    got = [load(f"{name}_s{k}") for k in seeds]
    r = Recogniser(name, [(net, t) for net, t, _ in got], log=[i for *_, i in got])
    path = folder() / f"{name}_limits_{rule_state()[:12]}.json"
    if path.exists():
        d = json.loads(path.read_text())
        if d["seeds"] == seeds:
            r.speak, r.early = d["speak"], d["early"]
            return r
    at = s.rows["at"].to_numpy(int)

    def tell(rows):
        p = r.tell(tracks, at[rows])
        return {k: families(p[k]) for k in ("kind", "next")}
    on_walks = families(r.tell(Tracks.of(walks.tapes), walks.rows["at"].to_numpy(int))["kind"])
    r.speak, r.early = settle(tell, s, sp, (on_walks, of_checklist(walks.rows)))
    path.write_text(json.dumps({"seeds": seeds, "speak": r.speak, "early": r.early}))
    return r
