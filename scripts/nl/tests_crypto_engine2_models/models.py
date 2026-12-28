"""Three kinds of model on the same events: a regression, boosted trees, and a network that sees the
bare bars beside the same figures. Walk-forward: for each test year everything is learned from the
years before it, behind a gap; the end of the training window chooses settings and calibrates.

Every kind of model is fitted four times:

    own        on the patterns of the training years, all figures (the network: and the window)
    geometry   on patterns found in dealt bars and random walks, the shape alone (the network: a
               window of prices without volume). What a chart without meaning would say. It stands
               beside every probability. For the claims its level is set on patterns ("shape")
    bare       on the patterns of the training years, the shape alone. What dealt bars get wrong
               about real shapes must not count as knowledge
    both       no fit of its own: bare and pause put together by plain addition
    pause      on the same impulses followed by a pause without a pattern, everything that can be
               said without one; its level is then set on the patterns of the training years
"""

from __future__ import annotations

import copy
from dataclasses import dataclass, field

import numpy as np
import pandas as pd
import torch
from torch import nn

from . import nets
from .events import FIGURES, KINDS, PAUSE, SHAPE, Found
from .recognise import chip
from .settings import SEED, E, M
from .tracks import CHANNELS, Tracks

ROLES = {"own": FIGURES, "geometry": SHAPE, "bare": SHAPE, "pause": PAUSE}
PRICES = ("geometry", "bare")                                  # the network sees no volume here
NAMES = tuple(M["names"])


@dataclass
class Table:
    """Events of one kind with their windows: figures, outcome, bar (row of the panel), number of
    the last bar in ``tracks`` and the side that is turned upward."""

    f: pd.DataFrame
    tracks: Tracks

    @classmethod
    def of(cls, f: pd.DataFrame, tracks: Tracks) -> Table:
        at = np.asarray(tracks.offset)[f["piece"].to_numpy(int)] + f["t"].to_numpy(int)
        return cls(f.assign(at=at, row=f["a"].astype(int) + f["t"].astype(int)), tracks)

    def part(self, keep: np.ndarray) -> Table:
        return Table(self.f[keep].reset_index(drop=True), self.tracks)

    def x(self, role: str) -> np.ndarray:
        return self.f[list(ROLES[role])].to_numpy(np.float32)

    @property
    def y(self) -> np.ndarray:
        return self.f["y"].to_numpy(float)


def windows_of(rows: np.ndarray, begin: int) -> tuple[np.ndarray, np.ndarray]:
    """(rows to fit on, rows held back) for a test year that begins at row ``begin``: a gap before
    the test year and one between the two parts, both longer than a pattern and its outcome."""
    known = rows < begin - E["gap"]
    if not known.any():
        return known, known
    cut = np.sort(rows[known])[int((1 - E["held_back"]) * known.sum())]
    return known & (rows < cut - E["gap"]), known & (rows >= cut)


# --------------------------------------------------------------------------------- probabilities
def logit(p: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-5, 1 - 1e-5)
    return np.log(p / (1 - p))


def squash(z: np.ndarray) -> np.ndarray:
    return 1 / (1 + np.exp(-np.clip(z, -30, 30)))


def log_loss(p: np.ndarray, y: np.ndarray) -> np.ndarray:
    p = np.clip(p, 1e-5, 1 - 1e-5)
    return -(y * np.log(p) + (1 - y) * np.log(1 - p))


@dataclass
class Honest:
    """Level and slope that make the raw output of a model honest on the held-back rows. A slope
    is pulled towards 1 as twenty rows would do; ``level_only`` moves the level alone."""

    a: float = 0.0
    b: float = 1.0

    @classmethod
    def of(cls, z: np.ndarray, y: np.ndarray, level_only: bool = False) -> Honest:
        ok = np.isfinite(y)
        z, y, w = z[ok], y[ok], np.array([0.0, 1.0])
        if len(y) < 20:
            return cls()
        x = np.column_stack([np.ones(len(z)), z])
        pull = np.diag([1e-3, 5.0])
        for _ in range(50):
            p = squash(x @ w)
            g = x.T @ (p - y) + pull @ (w - [0.0, 1.0])
            h = (x * (p * (1 - p))[:, None]).T @ x + pull
            if level_only:
                step = np.array([g[0] / h[0, 0], 0.0])
            else:
                step = np.linalg.solve(h, g)
            w = w - np.clip(step, -2, 2)
            if np.abs(step).max() < 1e-9:
                break
        return cls(float(w[0]), float(max(w[1], 0.0)))

    def __call__(self, z: np.ndarray) -> np.ndarray:
        return squash(self.a + self.b * z)


def added(z: np.ndarray, y: np.ndarray, base: float) -> np.ndarray:
    """(level, weight, weight) with which two raw outputs together are honest on the held-back rows.
    Pulled towards plain addition: what the shape says and what the impulse says, each beside the
    usual share, with no word about how the two go together."""
    x, start = np.column_stack([np.ones(len(z)), z]), np.array([-base, 1.0, 1.0])
    ok, w, pull = np.isfinite(y), start.copy(), np.diag([1e-3, 5.0, 5.0])
    if ok.sum() < 20:
        return start
    x, y = x[ok], y[ok]
    for _ in range(50):
        p = squash(x @ w)
        step = np.linalg.solve((x * (p * (1 - p))[:, None]).T @ x + pull,
                               x.T @ (p - y) + pull @ (w - start))
        w = w - np.clip(step, -2, 2)
        if np.abs(step).max() < 1e-9:
            break
    return w


# ----------------------------------------------------------------------------------- the models
class Constant:
    def __init__(self, y):
        y = y[np.isfinite(y)]
        self.z = float(logit(np.array([y.mean() if len(y) else 0.5]))[0])

    def raw(self, t: Table, role: str) -> np.ndarray:
        return np.full(len(t.f), self.z)


class Sk:
    """Regression or trees; settings chosen on the held-back rows."""

    def __init__(self, which: str, role: str, fit: Table, held: Table):
        from sklearn.ensemble import HistGradientBoostingClassifier as Trees
        from sklearn.linear_model import LogisticRegression

        x, y = fit.x(role), fit.y
        self.mean, self.sd = x.mean(0), np.maximum(x.std(0), 1e-6)
        c = M[which]
        if which == "regression":
            made = [LogisticRegression(alpha=1 / q, max_iter=500) for q in c["strengths"]]
        else:
            made = [Trees(max_iter=n, max_leaf_nodes=k, learning_rate=c["rate"],
                          min_samples_leaf=c["least_leaf"], l2_regularization=c["ridge"],
                          early_stopping=False, random_state=SEED)
                    for n in c["counts"] for k in c["leaves"]]
        tried = []
        for k, m in enumerate(made):
            m.fit(self.scaled(x), y.astype(int))
            p = m.predict_proba(self.scaled(held.x(role)))[:, 1]
            tried.append((float(log_loss(p, held.y).mean()), k, m))
        self.loss, self.choice, self.model = min(tried, key=lambda q: q[:2])

    def scaled(self, x: np.ndarray) -> np.ndarray:
        return np.clip((x - self.mean) / self.sd, -5, 5)

    def raw(self, t: Table, role: str) -> np.ndarray:
        if not len(t.f):
            return np.zeros(0)
        return logit(self.model.predict_proba(self.scaled(t.x(role)))[:, 1])


@dataclass
class Trunk:
    """Finished recognisers whose reading of a window the forecasts use. ``nets``: one a seed."""

    kind: str
    nets: list
    real: bool = True

    def read(self, t: Table, k: int, price_only: bool) -> torch.Tensor:
        """What recogniser ``k`` holds in front of its answers, for every row of the table."""
        net, where, out = self.nets[k % len(self.nets)], chip(), []
        net = net.to(where).eval()
        at, o = t.f["at"].to_numpy(int), t.f["o"].to_numpy()
        with torch.no_grad():
            for a in range(0, len(at), 512):
                w = slice(a, a + 512)
                out.append(net.trunk(*nets.look(self.kind, t.tracks, at[w], where, o[w],
                                                price_only)).float())
        return torch.cat(out) if out else torch.zeros((0, net.trunk.size), device=where)


def small_trunk() -> Trunk:
    """A tiny one that has learned nothing, for the checks of the path."""
    torch.manual_seed(SEED)
    spec = {"stem": 4, "width": [4, 4, 4, 4], "more": 0, "dropout": 0.0, "embedding": 16}
    return Trunk("picture", [nets.recogniser("picture", spec)], False)


class Two(nn.Module):
    """``seen``: the numbers a finished recogniser holds in front of its answers, when it looks at
    the window; it does not learn on. The last 32 bars themselves are read by a small fresh branch.
    (Tried on a made-up market: without that branch an effect in the order of the last bars' volume
    was not found at all.)"""

    def __init__(self, seen: int, figures: int):
        super().__init__()
        m = M["network"]
        w, drop, k, self.last = m["width"], m["dropout"], m["near"], m["near_bars"]
        self.window = nn.Sequential(nn.LayerNorm(seen), nn.Dropout(drop), nn.Linear(seen, w),
                                    nn.GELU())
        self.figures = nn.Sequential(nn.Linear(figures, w), nn.GELU(), nn.Dropout(drop),
                                     nn.Linear(w, w), nn.GELU())
        self.near = nn.Sequential(
            nn.Conv1d(CHANNELS, k, 3, padding=1), nn.GELU(), nn.Conv1d(k, k, 3, padding=1),
            nn.GELU(), nn.Flatten(), nn.Dropout(drop), nn.Linear(k * self.last, w), nn.GELU())
        self.join = nn.Sequential(nn.Dropout(drop), nn.Linear(3 * w, 1))
        with torch.no_grad():
            self.join[1].weight.mul_(0.1)
            self.join[1].bias.zero_()

    def forward(self, seen, bars, f):
        return self.join(torch.cat([self.window(seen), self.figures(f), self.near(
            bars[:, 0, :, -self.last:])], 1))[:, 0]


class Net:
    """The network with three branches, mean over several seeds. What the recogniser saw is worked
    out once; only the last bars, the figures and what follows are learned here."""

    def __init__(self, role: str, fit: Table, held: Table, trunk: Trunk, seeds: list):
        c, self.role, self.where, self.trunk = M["network"], role, chip(), trunk
        x = fit.x(role)
        self.mean, self.sd = x.mean(0), np.maximum(x.std(0), 1e-6)
        self.nets, self.log, self.seeds = [], [], seeds
        base = float(logit(np.array([fit.y.mean()]))[0])
        y = torch.as_tensor(fit.y.astype(np.float32), device=self.where)
        for seed in seeds:
            torch.manual_seed(SEED + 100 * seed)
            luck = np.random.default_rng([SEED, 100, seed])
            rng = torch.Generator(device=self.where)
            rng.manual_seed(SEED + 100 * seed)
            data, check = (self.pack(t, seed) for t in (fit, held))
            net = Two(data[0].shape[1], x.shape[1])
            with torch.no_grad():
                net.join[1].bias.fill_(base)
            net = net.to(self.where)
            opt = torch.optim.AdamW(net.parameters(), lr=c["rate"], weight_decay=c["weight_decay"])
            best, bad, log = (self.loss(net, check, held.y), copy.deepcopy(net.state_dict())), 0, []
            for _ in range(c["epochs"]):
                net.train()
                order = luck.permutation(len(y))
                for a in range(0, len(order) - 1, c["batch"]):
                    k = order[a: a + c["batch"]]
                    kk = torch.as_tensor(k, device=self.where)
                    bars = self.window(fit, k, c["augment"], rng)
                    opt.zero_grad(set_to_none=True)
                    nn.functional.binary_cross_entropy_with_logits(
                        net(data[0][kk], bars, data[2][kk]), y[kk]).backward()
                    nn.utils.clip_grad_norm_(net.parameters(), 1.0)
                    opt.step()
                log.append(self.loss(net, check, held.y))
                if log[-1] < best[0]:
                    best, bad = (log[-1], copy.deepcopy(net.state_dict())), 0
                else:
                    bad += 1
                    if bad >= c["patience"]:
                        break
            net.load_state_dict(best[1])
            self.nets.append(net.eval())
            self.log.append(log)

    def pack(self, t: Table, seed: int) -> tuple:
        """(reading of the recogniser, last bars, figures) of all rows."""
        x = np.clip((t.x(self.role) - self.mean) / self.sd, -5, 5)
        return (self.trunk.read(t, seed - 1, self.role in PRICES), self.window(t, slice(None)),
                torch.as_tensor(x.astype(np.float32), device=self.where))

    def window(self, t: Table, k, change=None, rng=None) -> torch.Tensor:
        at, o = t.f["at"].to_numpy(int)[k], t.f["o"].to_numpy()[k]
        parts = [t.tracks.windows(at[a: a + 1024], self.where, o[a: a + 1024], change, rng,
                                  self.role in PRICES)[:, :1, :, -M["network"]["near_bars"]:]
                 for a in range(0, len(at), 1024)]
        return torch.cat(parts) if parts else torch.zeros((0, 1, 9, 32), device=self.where)

    def of(self, net, data: tuple) -> np.ndarray:
        net.eval()
        with torch.no_grad():
            return net(*data).float().cpu().numpy() if len(data[0]) else np.zeros(0)

    def loss(self, net, data, y) -> float:
        return float(log_loss(squash(self.of(net, data).astype(float)), y).mean())

    def raw(self, t: Table, role: str) -> np.ndarray:
        return np.mean([self.of(n, self.pack(t, seed)) for n, seed in zip(
            self.nets, self.seeds, strict=True)], axis=0).astype(float)


def make(which: str, role: str, fit: Table, held: Table, trunk: Trunk, seeds: list):
    if len(fit.f) < 200 or len(held.f) < 40 or len(np.unique(fit.y)) < 2 or len(
            np.unique(held.y)) < 2:
        return Constant(fit.y)
    if which == "network":
        return Net(role, fit, held, trunk, seeds)
    return Sk(which, role, fit, held)


# --------------------------------------------------------------------------------- walk-forward
@dataclass
class Forecasts:
    """``f``: every event of the test years with ``p <model> <role>``, ``p base`` and, for the
    money tests, ``top`` and ``low``: in the highest or lowest tenth of the best model by the limits
    of the training window."""

    f: pd.DataFrame
    chosen: list = field(default_factory=list)
    fits: list = field(default_factory=list)


def known(f: pd.DataFrame, kind: str) -> pd.DataFrame:
    return f[(f["kind"] == kind) & np.isfinite(f["y"].to_numpy(float))]


def walk(real: Found, dealt: list[Found], begins: dict, trunk: Trunk, seeds: list,
         top: float, kinds=KINDS, names=NAMES, say=None) -> Forecasts:
    """``begins``: test year -> (first row, row after the last). ``dealt``: patterns of charts
    without meaning; those of random walks have rows below zero and are always known."""
    tracks = Tracks.of(real.tapes)
    others = [Tracks.of(d.tapes) for d in dealt]
    out, chosen, fits = [], [], []
    for kind in kinds:
        own = Table.of(known(real.cases, kind), tracks)
        quiet = Table.of(known(real.pauses, kind), tracks)
        chance = [Table.of(known(d.cases, kind), t) for d, t in zip(dealt, others, strict=True)]
        for year, (a, b) in begins.items():
            test = own.part((own.f["row"].to_numpy() >= a) & (own.f["row"].to_numpy() < b))
            if not len(test.f):
                continue
            fit, held = halves(own, a)
            parts = {"own": (fit, held), "bare": (fit, held), "pause": halves(quiet, a),
                     "geometry": halves(join(chance), a)}
            base = Constant(np.r_[fit.y, held.y])
            f = test.f.assign(year=year, **{"p base": squash(base.raw(test, "own"))})
            losses, limits, plain = {}, {}, {}
            for which in names:
                raw = {}
                for role, (one, two) in parts.items():
                    m = make(which, role, one, two, trunk, seeds)
                    if role in ("bare", "pause"):
                        raw[role] = m.raw(held, role), m.raw(test, role)
                    if role in ("own", "bare"):
                        h = Honest.of(m.raw(held, role), held.y)
                    elif role == "geometry":                   # honest on charts without meaning
                        h = Honest.of(m.raw(two, role), two.y) if len(two.f) else Honest()
                    else:                                      # the level of patterns, not pauses
                        h = Honest.of(m.raw(held, role), held.y, level_only=True)
                    f[f"p {which} {role}"] = h(m.raw(test, role))
                    if role == "geometry":                     # its level set on patterns
                        level = Honest.of(m.raw(held, role), held.y, level_only=True)
                        f[f"p {which} shape"] = level(m.raw(test, role))
                    if role == "own":
                        p = h(m.raw(held, role))
                        losses[which] = float(log_loss(p, held.y).mean())
                        limits[which] = tenths(p, top)
                    fits.append({"kind": kind, "year": year, "model": which, "role": role,
                                 "rows": len(one.f), "held": len(two.f), "level": h.a,
                                 "slope": h.b, "fitted": not isinstance(m, Constant)})
                    del m
                old, new = (np.column_stack([raw[r][k] for r in raw]) for k in (0, 1))
                w = added(old, held.y, base.z)
                f[f"p {which} both"] = squash(w[0] + new @ w[1:])
                plain[which] = tenths(squash(w[0] + old @ w[1:]), top)
            best = min(losses, key=lambda k: (losses[k], NAMES.index(k)))
            f["p best"] = f[f"p {best} own"]
            f["low"], f["top"] = f["p best"] <= limits[best][0], f["p best"] >= limits[best][1]
            both = f[f"p {best} both"]                         # what shape and impulse alone pick
            f["plain low"], f["plain top"] = both <= plain[best][0], both >= plain[best][1]
            chosen.append({"kind": kind, "year": year, "best": best, "limits": limits[best],
                           "held_base": float(log_loss(squash(base.raw(held, "own")),
                                                       held.y).mean()), **losses})
            out.append(f)
            if say:
                say(f"  {kind} {year}: {len(fit.f)} + {len(held.f)} events learned, {len(f)} "
                    f"forecast")
    return Forecasts(pd.concat(out, ignore_index=True) if out else pd.DataFrame(), chosen, fits)


def tenths(p: np.ndarray, share: float) -> tuple[float, float]:
    """(limit of the lowest, limit of the highest ``share``). One that says the same everywhere is
    sure of nothing."""
    if not len(p) or np.ptp(p) <= 1e-9:
        return -1.0, 2.0
    return float(np.quantile(p, share)), float(np.quantile(p, 1 - share))


def halves(t: Table, begin: int) -> tuple[Table, Table]:
    """The held-back part decides on stopping, honesty and which model trades. So it holds no event
    whose window the recogniser has learned from (column ``learned``): it has been taught there what
    was complete 20 bars later. Those events may be learned from again, not judged on."""
    a, b = windows_of(t.f["row"].to_numpy(), begin)
    if "learned" in t.f:
        b = b & ~t.f["learned"].to_numpy(bool)
    return t.part(a), t.part(b)


def join(tables: list[Table]) -> Table:
    """Several tables over one set of bars."""
    x, unit, begin, offset, rows, n, m = [], [], [], [], [], 0, 0
    for t in tables:
        k = t.tracks
        x.append(k.x)
        unit.append(k.unit)
        begin.append(k.begin + n)
        offset += [o + n for o in k.offset]
        rows.append(t.f.assign(at=t.f["at"] + n, piece=t.f["piece"] + m))
        n, m = n + len(k.x), m + len(k.offset)
    return Table(pd.concat(rows, ignore_index=True), Tracks(
        np.concatenate(x), np.concatenate(unit), np.concatenate(begin), offset))


