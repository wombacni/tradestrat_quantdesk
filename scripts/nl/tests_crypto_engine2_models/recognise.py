"""Recognition: networks on the bare bars and simple models on the checklist's figures learn what
the checklist says, and are compared with it on the owner's eye, on random charts, on changed
charts, and on how early they speak.

Learning uses coins with an even number up to the end of 2021. The last part of that time, behind a
gap, decides when to stop, the temperature of the probabilities and the operating point: a
recogniser may speak on dealt charts (the coins' own bars drawn again) no more often than the
checklist does. No mark of the owner enters here.
"""

from __future__ import annotations

import copy
import math
import time
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import torch
from torch.nn import functional as F

from . import nets
from .labels import EACH, Sheet
from .settings import (
    FAMILIES,
    FAMILY,
    FAMILY_OF,
    NAMES,
    NOTHING,
    SEED,
    STAGES,
    L,
    R,
    fit_state,
    private,
    twin,
)
from .tracks import Tracks

HEADS = ("kind", "stage", "next")
SIZES = {"kind": NOTHING + 1, "stage": len(STAGES), "next": NOTHING + 1}
TURN = {"kind": [*(twin(n) for n in NAMES), NOTHING], "stage": [0, 1, 2, 4, 3]}
TURN["next"] = TURN["kind"]
OF_FAMILY = np.array([FAMILY_OF[n] for n in NAMES])
SILENT = len(FAMILY)                                           # "nothing" among the families
TURNS = [float(any(twin(n) != NOTHING for n in v)) for v in FAMILIES.values()]


def chip() -> str:
    return "mps" if torch.backends.mps.is_available() else "cpu"


# ---------------------------------------------------------------------------------- the samples
def targets(f: pd.DataFrame) -> dict:
    """Soft labels and weights of the labelled bars."""
    n, rows = len(f), np.arange(len(f))
    name, stage, second, verdict, coming = (f[k].to_numpy(int) for k in (
        "name", "stage", "second", "verdict", "next"))
    kind, step, ahead = (np.zeros((n, SIZES[k]), dtype=np.float32) for k in HEADS)
    share = np.where(verdict == 3, 1.0, np.where(verdict == 2, L["narrow"], 1.0))
    other = np.where((verdict == 3) & (second != NOTHING), L["second"], 0.0)
    np.add.at(kind, (rows, name), share - other)
    np.add.at(kind, (rows, second), other)
    np.add.at(kind, (rows, np.full(n, NOTHING)), 1 - share)
    np.add.at(step, (rows, stage), share)
    np.add.at(step, (rows, np.zeros(n, int)), 1 - share)
    known = coming >= 0
    ahead[rows[known], coming[known]] = 1.0
    weight = np.where(verdict == 3, f["quality"].to_numpy(float) / 100,
                      np.where(verdict == 1, L["rejected"], 1.0))
    weight = np.where(f["poke"].to_numpy(bool), L["poke"], 1.0) * weight
    return {"kind": kind, "stage": step, "next": ahead, "weight": weight.astype(np.float32)}


def plain_word(f: pd.DataFrame) -> dict:
    """What the checklist says outright: a clean shape by its name, or nothing. The probabilities
    are made honest against this, not against the soft labels of the training."""
    n, clean = len(f), f["verdict"].to_numpy(int) == 3
    out = {"next": targets(f)["next"]}
    for head, none in (("kind", NOTHING), ("stage", 0)):
        k = np.where(clean, f["name" if head == "kind" else "stage"].to_numpy(int), none)
        out[head] = np.eye(SIZES[head], dtype=np.float32)[k]
    return out | {"weight": np.ones(n)}


@dataclass
class Split:
    fit: np.ndarray
    check: np.ndarray
    notes: dict = field(default_factory=dict)


def split(f: pd.DataFrame, away: list[tuple] = ()) -> Split:
    """(rows to learn from, rows held back). ``away``: (coin, first day, last day) of the charts he
    has marked; no row of the coin inside that time is used at all."""
    day = f["day"].to_numpy("datetime64[s]")
    real = ~f["dealt"].to_numpy(bool)
    cut = np.sort(day[real])[int((1 - R["held_back"]) * real.sum())]
    hours = f["size"].map({"h4": 4, "d1": 24}).to_numpy()
    before = day + (R["gap"] * hours).astype("timedelta64[h]") < cut
    ok = np.ones(len(f), dtype=bool)
    for i, a, b in away:
        ok &= ~((f["i"].to_numpy() == i) & (day >= np.datetime64(a)) & (day <= np.datetime64(b)))
    first = f["draw"].to_numpy(int) < 2 if "draw" in f else ok      # further draws only teach
    return Split(np.flatnonzero(before & ok), np.flatnonzero((day >= cut) & ok & first),
                 {"cut": str(cut), "rows": len(f), "kept_away": int((~ok).sum())})


# ------------------------------------------------------------------------------------- learning
def loss_of(out: tuple, y: dict, w: torch.Tensor) -> torch.Tensor:
    total = 0.0
    for z, head in zip(out, HEADS, strict=False):
        known = y[head].sum(1)
        each = -(y[head] * F.log_softmax(z, 1)).sum(1) * w * known
        total = total + R["heads"][head] * each.sum() / (w * known).sum().clamp(min=1e-6)
    return total


def loss_of_grades(out: tuple, y: dict) -> torch.Tensor:
    """What the checklist thinks of the best candidate of EVERY family (none, rejected, borderline,
    clean, and its quality): ten answers from a window where the name is one. Targets only; nobody
    who uses the network needs them."""
    c, grade, keep = R["grades"], y["grade"], y["keep"]
    each = F.cross_entropy(out[3].flatten(0, 1), grade.flatten(), reduction="none")
    some = keep * (grade >= 2)
    return c["grade"] * (each.view_as(keep) * keep).sum() / keep.sum().clamp(min=1) + c[
        "quality"] * ((out[4] - y["quality"]) ** 2 * some).sum() / some.sum().clamp(min=1)


class Data:
    """Rows of a sheet on the chip. ``figures``: the checklist's, for the grades."""

    def __init__(self, tracks: Tracks, f: pd.DataFrame, where: str, kind: str, figures=None):
        self.tracks, self.where, self.kind = tracks, where, kind
        self.at, y = f["at"].to_numpy(int), targets(f)
        self.y = {k: torch.as_tensor(y[k], device=where) for k in HEADS}
        self.w = torch.as_tensor(y["weight"], device=where)
        self.turn = {k: torch.as_tensor(TURN[k], device=where) for k in HEADS}
        if figures is not None:
            x = figures.reshape(len(f), SILENT, -1)
            self.y["grade"] = torch.as_tensor(x[..., EACH.index("grade")].astype(np.int64),
                                              device=where)
            self.y["quality"] = torch.as_tensor(5 * x[..., EACH.index("quality")] - 3.5,
                                                device=where)

    def batch(self, rows: np.ndarray, luck=None) -> tuple:
        """``luck``: numpy's generator for the mirror image; None: the window as it is."""
        k = torch.as_tensor(rows, device=self.where)
        y = {h: v[k] for h, v in self.y.items()}
        if luck is None:
            return nets.look(self.kind, self.tracks, self.at[rows], self.where), y, self.w[k]
        flip = np.where(luck.random(len(rows)) < 0.5, -1.0, 1.0)
        up = torch.as_tensor(flip > 0, device=self.where)[:, None]
        for h in HEADS:
            y[h] = torch.where(up, y[h], mirrored(y[h], self.turn[h]))
        if "grade" in y:                                       # a bowl has no mirror image
            y["keep"] = torch.where(up, 1.0, torch.as_tensor(TURNS, device=self.where)[None])
        return nets.look(self.kind, self.tracks, self.at[rows], self.where, flip), y, self.w[k]


def mirrored(y: torch.Tensor, turn: torch.Tensor) -> torch.Tensor:
    """Labels of the window upside down; names without a twin go to "nothing"."""
    return torch.zeros_like(y).index_add_(1, turn, y)


def predict(net, tracks: Tracks, at, where: str, batch: int = 512, **how) -> dict:
    """Raw outputs of the three heads. ``flip`` in ``how``: one number for all windows."""
    net.eval()
    if how.get("flip") is not None:
        how = how | {"flip": np.full(batch, how["flip"], dtype=np.float32)}
    out: dict = {k: [] for k in HEADS}
    with torch.no_grad():
        for a in range(0, len(at), batch):
            k = np.asarray(at[a: a + batch])
            one = {n: v[: len(k)] if isinstance(v, np.ndarray) else v for n, v in how.items()}
            got = net(*nets.look(net.kind, tracks, k, where, **one))
            for k, z in zip(HEADS, got, strict=False):
                out[k].append(z.float().cpu().numpy())
    return {k: np.concatenate(v) if v else np.zeros((0, SIZES[k])) for k, v in out.items()}


def held_loss(net, data: Data, rows: np.ndarray) -> dict:
    z = predict(net, data.tracks, data.at[rows], data.where)
    w, out, total = data.w[rows].cpu().numpy(), {}, 0.0
    for k in HEADS:
        y = data.y[k][rows].cpu().numpy()
        known = y.sum(1)
        p = z[k] - np.logaddexp.reduce(z[k], axis=1, keepdims=True)
        out[k] = float((-(y * p).sum(1) * w * known).sum() / max((w * known).sum(), 1e-9))
        total += R["heads"][k] * out[k]
    return out | {"all": total}


def train(kind: str, tracks: Tracks, f: pd.DataFrame, figures: np.ndarray, s: Split, seed: int,
          spec: dict | None = None, fit: dict | None = None, say=None) -> tuple:
    """One network; the state with the smallest held-back loss is kept."""
    c, where = R["fit"] | (fit or {}), chip()
    torch.manual_seed(SEED + seed)
    luck = np.random.default_rng([SEED, seed])
    net = nets.recogniser(kind, spec).to(where)
    data = Data(tracks, f, where, kind, figures)
    opt = torch.optim.AdamW(net.parameters(), lr=c["rate"], weight_decay=c["weight_decay"])
    steps = max(1, c["epochs"] * math.ceil(len(s.fit) / c["batch"]))
    warm = min(c["warm"], steps // 5 + 1)
    plan = torch.optim.lr_scheduler.LambdaLR(opt, lambda k: min(1.0, (k + 1) / warm) * (
        0.01 + 0.99 * 0.5 * (1 + math.cos(math.pi * min(k / steps, 1)))))
    best, kept, log, began = math.inf, None, [], time.time()
    for epoch in range(c["epochs"]):
        net.train()
        order, total, n = luck.permutation(s.fit), 0.0, 0
        for a in range(0, len(order) - 1, c["batch"]):
            x, y, w = data.batch(order[a: a + c["batch"]], luck)
            with torch.autocast(where, torch.float16, enabled=where == "mps"):
                out = net(*x)
            out = tuple(z.float() for z in out)
            one = loss_of(out, y, w)
            opt.zero_grad(set_to_none=True)
            (one + loss_of_grades(out, y)).backward()
            torch.nn.utils.clip_grad_norm_(net.parameters(), 1.0)
            opt.step()
            plan.step()
            if n % 20 == 0:
                total += float(one.detach())
            n += 1
        now = held_loss(net, data, s.check)
        log.append({"epoch": epoch + 1, "fit": total / max(1, math.ceil(n / 20)),
                    "seconds": round(time.time() - began), **{f"held_{k}": v
                                                              for k, v in now.items()}})
        if say:
            say(f"    {kind} seed {seed}: " + ", ".join(
                f"{k} {v:.3f}" if isinstance(v, float) else f"{k} {v}"
                for k, v in log[-1].items()))
        if now["all"] < best:
            best, kept = now["all"], copy.deepcopy(net.state_dict())
    net.load_state_dict(kept)
    return net, {"kind": kind, "seed": seed, "weights": nets.size_of(net), "loss": best,
                 "log": log}


def temperature(z: np.ndarray, y: np.ndarray, w: np.ndarray) -> float:
    """The one number by which raw outputs are divided so that the probabilities are honest."""
    known = y.sum(1) > 0
    z, y, w = z[known], y[known], w[known]
    if not len(z):
        return 1.0

    def loss(t):
        p = z / t
        p = p - np.logaddexp.reduce(p, axis=1, keepdims=True)
        return float((-(y * p).sum(1) * w).sum() / w.sum())
    grid = np.exp(np.linspace(np.log(0.4), np.log(4), 47))
    return float(grid[int(np.argmin([loss(t) for t in grid]))])


def soft(z: np.ndarray, t: float = 1.0) -> np.ndarray:
    p = z / t
    return np.exp(p - np.logaddexp.reduce(p, axis=1, keepdims=True))


def families(p: np.ndarray) -> np.ndarray:
    """Probabilities of the names put together by family; the last column is "nothing"."""
    out = np.zeros((len(p), SILENT + 1))
    np.add.at(out.T, OF_FAMILY, p[:, :NOTHING].T)
    out[:, SILENT] = p[:, NOTHING]
    return out


# ---------------------------------------------------------------------------------- on the shelf
def folder() -> Path:
    return private() / "fits" / fit_state()[:12]


def save(net, info: dict, t: dict, name: str) -> None:
    folder().mkdir(parents=True, exist_ok=True)
    part = folder() / f"{name}.part"
    torch.save({"state": {k: v.cpu() for k, v in net.state_dict().items()}, "temperature": t,
                "info": info}, part)
    part.replace(folder() / f"{name}.pt")


def load(name: str) -> tuple:
    d = torch.load(folder() / f"{name}.pt", map_location="cpu", weights_only=True)
    net = nets.recogniser(d["info"]["kind"])
    net.load_state_dict(d["state"])
    return net.to(chip()), d["temperature"], d["info"]


def fitted(name: str) -> bool:
    return (folder() / f"{name}.pt").exists()


def fit_one(kind: str, seed: int, tracks: Tracks, s: Sheet, sp: Split, say) -> None:
    name = f"{kind}_s{seed}"
    if fitted(name):
        return
    net, info = train(kind, tracks, s.rows, s.figures, sp, seed, say=say)
    f = s.rows.iloc[sp.check]
    z, y = predict(net, tracks, f["at"].to_numpy(int), chip()), plain_word(f)
    t = {k: temperature(z[k], y[k], y["weight"]) for k in HEADS}
    save(net, info, t, name)
    say(f"  {name}: {info['weights']:,} weights, {len(info['log'])} epochs, "
        f"{info['log'][-1]['seconds']} s, held-back loss {info['loss']:.3f}, temperatures "
        + ", ".join(f"{k} {v:.2f}" for k, v in t.items()))
