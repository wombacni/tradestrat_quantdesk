"""The discovery part: a library screened on 2020 to 2022 and judged on 2023 and 2024, and the
clusters of the network.

``screen`` gets a world that ends with 2022 (``library.until``) and returns the finds with the
direction expected of them. ``judge`` reads those finds alone on the later years. One control of
false discoveries runs over the finds and the 24 tests on clusters together.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np
import pandas as pd
from crypto_base import stats
from crypto_base.settings import CONFIG as BASE

from . import evaluate as ev
from . import library as lb
from .features import Grid, ranks
from .settings import CONFIG

S = CONFIG["search"]
HOLD, CLUSTERS = tuple(S["horizons"]), S["clusters"]


def between(g: Grid, k: np.ndarray, first, last) -> np.ndarray:
    """Marks the decisions ``k`` from the start of day ``first`` to the end of day ``last``."""
    t = g.times[k]
    return np.asarray((t >= pd.Timestamp(first)) & (t < pd.Timestamp(last) + pd.Timedelta(days=1)))


def reading(g: Grid, k: np.ndarray, x: np.ndarray, h: int, name: str = "eb") -> ev.Series:
    """eb of the best less the worst fifth of a feature made neutral to volatility and beta."""
    use = g.use[k] & np.isfinite(x)
    n = ev.neutral(x, use, ev.usual_takes(g, k, g.use[k]))
    return ev.spread(g, k, n, getattr(g, name)[h][k], use)


# -------------------------------------------------------------------------------------- A. library
def screen(g: Grid, features: dict[str, np.ndarray], draws: int) -> pd.DataFrame:
    """All looks, two-sided; ``found``: inside the set of all looks and among the smallest p.
    ``g`` must be the grid of a world that ends with the search years."""
    end = pd.Timestamp(S["end"]) + pd.Timedelta(days=1)
    if g.b.times[-1] > end:
        raise ValueError("the search was given a world that goes on after its end")
    k, out = g.moments(24), []
    keep = between(g, k, S["start"], S["end"])
    for name, x in features.items():
        for h in HOLD:
            s = reading(g, k[keep], x[keep], h)
            r = ev.read(g, s, CONFIG["unit"][h], draws, 0)
            out.append({"feature": name, "horizon": h, **r})
    t = pd.DataFrame(out)
    t["in_set"] = stats.benjamini_hochberg(t["p"].to_numpy(float))
    order = t[t["in_set"]].sort_values("p", kind="stable").index[: S["most"]]
    t["found"] = t.index.isin(order)
    return t


def judge(g: Grid, features: dict[str, np.ndarray], finds: pd.DataFrame, draws: int
          ) -> pd.DataFrame:
    """The same reading in the expected direction, in the judging years."""
    k, out = g.moments(24), []
    keep = between(g, k, CLUSTERS["net_of"], S["judge_end"])
    for r in finds.itertuples():
        s = reading(g, k[keep], features[r.feature][keep], r.horizon)
        got = ev.read(g, s, CONFIG["unit"][r.horizon], draws, int(r.direction))
        calm = reading(g, k[keep], features[r.feature][keep], r.horizon, "e_vol")
        out.append({"name": f"{r.feature} {r.horizon}h", "kind": "feature", "feature": r.feature,
                    "horizon": r.horizon, "searched": r.estimate, **got,
                    "same_volatility": ev.sample_of(g, calm, CONFIG["unit"][r.horizon]).estimate()})
    return pd.DataFrame(out)


def known(g: Grid, features: dict[str, np.ndarray], names: list) -> dict[str, tuple[str, float]]:
    """feature -> (signal of the map whose ranks go with it most closely, mean correlation) in the
    judging years."""
    k = g.moments(24)
    keep = between(g, k, CLUSTERS["net_of"], S["judge_end"])
    use, out = g.use[k][keep], {}
    simple = {n: x[keep] for n, x in lb.map_signals(g).items()} if len(names) else {}
    for name in names:
        each = {n: correlation(features[name][keep], x, use) for n, x in simple.items()}
        mean = {n: float(np.nanmean(c)) for n, c in each.items() if np.isfinite(c).any()}
        best = max(mean, key=lambda n: abs(mean[n]), default="")
        out[name] = (best, mean.get(best, np.nan))
    return out


def correlation(a: np.ndarray, b: np.ndarray, use: np.ndarray) -> np.ndarray:
    """Rank correlation of two tables at every moment (NaN under ten common coins)."""
    ok = use & np.isfinite(a) & np.isfinite(b)
    x, y = (np.nan_to_num(ranks(v, ok)) for v in (a, b))
    n = ok.sum(axis=1)
    x, y = (np.where(ok, v - (v.sum(axis=1) / np.maximum(n, 1))[:, None], 0.0) for v in (x, y))
    with np.errstate(invalid="ignore", divide="ignore"):
        c = (x * y).sum(axis=1) / np.sqrt((x * x).sum(axis=1) * (y * y).sum(axis=1))
    return np.where(n >= 10, c, np.nan)


# ------------------------------------------------------------------------------------- B. clusters
@dataclass
class Clusters:
    centre: np.ndarray
    mean: np.ndarray
    sd: np.ndarray
    rows: np.ndarray = field(default_factory=lambda: np.zeros(0, int))      # judged windows
    label: np.ndarray = field(default_factory=lambda: np.zeros(0, int))
    distance: np.ndarray = field(default_factory=lambda: np.zeros(0))

    def nearest(self, x: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
        z = (x - self.mean) / self.sd
        d = ((z[:, None, :] - self.centre[None]) ** 2).sum(axis=2)
        return d.argmin(axis=1), d.min(axis=1)


def make_clusters(g: Grid, t, embed) -> Clusters:
    """``embed(rows)``: the network's inner numbers of table rows. The clusters come from windows
    that end with 2022; every window at midnight of the judging years goes to the nearest one."""
    from sklearn.cluster import KMeans

    rng = np.random.default_rng([BASE["seed"], 5])
    past = np.flatnonzero(between(g, t.m, S["start"], S["end"]))
    pick = np.sort(rng.choice(past, min(CLUSTERS["windows"], len(past)), replace=False))
    x = embed(pick).astype(float)
    mean, sd = x.mean(axis=0), np.maximum(x.std(axis=0), 1e-6)
    model = KMeans(CLUSTERS["number"], n_init=4, random_state=BASE["seed"]).fit((x - mean) / sd)
    out = Clusters(model.cluster_centers_, mean, sd)
    out.rows = np.flatnonzero(g.midnight[t.m] & between(g, t.m, CLUSTERS["net_of"],
                                                         S["judge_end"]))
    parts = [out.nearest(embed(out.rows[a:a + 20000]).astype(float))
             for a in range(0, len(out.rows), 20000)]
    out.label, out.distance = (np.concatenate(p) for p in zip(*parts, strict=True))
    return out


def held_by(g: Grid, t, c: Clusters, number: int, k: np.ndarray) -> np.ndarray:
    """The coins of one cluster at the decisions ``k``."""
    out = np.zeros(g.use.shape, dtype=bool)
    mine = c.rows[c.label == number]
    out[t.m[mine], t.i[mine]] = True
    return out[k] & g.use[k]


def judge_clusters(g: Grid, t, c: Clusters, draws: int) -> pd.DataFrame:
    """Mean eb of the coins of each cluster, two-sided. ``beside_neutral``: the same after a
    regression of eb on the ranks of volatility, its square and beta (no test)."""
    k = g.moments(24)
    k = k[between(g, k, CLUSTERS["net_of"], S["judge_end"])]
    label = np.full(g.use.shape, -1)
    label[t.m[c.rows], t.i[c.rows]] = c.label
    out = []
    for h in HOLD:
        e, use = g.eb[h][k], g.use[k]
        left = residual(e, use, ev.usual_takes(g, k, use))
        for n in range(CLUSTERS["number"]):
            mine = label[k] == n
            r = event_read(g, k, e, mine, h, draws)
            r["beside_neutral"] = event_read(g, k, left, mine, h, 100)["estimate"]
            out.append({"name": f"cluster {n} {h}h", "kind": "cluster", "cluster": n, "horizon": h,
                        "coins_a_day": float(mine.sum(axis=1).mean()), **r})
    return pd.DataFrame(out)


def residual(e: np.ndarray, use: np.ndarray, takes: list) -> np.ndarray:
    ok = use & np.isfinite(e)
    a = np.stack([np.ones(e.shape), *(np.nan_to_num(x) for x in takes)], axis=2) * ok[:, :, None]
    y = np.where(ok, e, 0.0).astype(float)
    w = np.linalg.solve(np.einsum("mck,mcl->mkl", a, a) + 1e-8 * np.eye(a.shape[2]),
                        np.einsum("mck,mc->mk", a, y)[:, :, None])[:, :, 0]
    return np.where(ok, y - np.einsum("mck,mk->mc", a, w), np.nan)


def event_read(g: Grid, k: np.ndarray, e: np.ndarray, mine: np.ndarray, h: int, draws: int
               ) -> dict:
    """Two-sided reading of a group of coins that may be empty on many days."""
    cls = g.cls[k]
    parts = np.stack([ev.mean_of(e, mine & (cls == c)) for c in range(3)], axis=1)
    return ev.read(g, ev.Series(k, ev.mean_of(e, mine), parts), CONFIG["unit"][h], draws, 0)


# ----------------------------------------------------------------------------------- the verdict
def confirm(judged: pd.DataFrame, clusters: pd.DataFrame | None) -> pd.DataFrame:
    """The judged finds and the clusters in one false-discovery set. Without a network the 24 tests
    on clusters still count, with p = 1."""
    if clusters is None:
        clusters = pd.DataFrame([{"name": f"cluster {n} {h}h", "kind": "cluster", "cluster": n,
                                  "horizon": h, "p": 1.0, "direction": 0, "estimate": np.nan}
                                 for h in HOLD for n in range(CLUSTERS["number"])])
    t = pd.concat([x for x in (judged, clusters) if len(x)], ignore_index=True)
    t["confirmed"] = stats.benjamini_hochberg(t["p"].to_numpy(float))
    return t
