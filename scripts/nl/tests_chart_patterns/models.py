"""The networks, the ridge and one fit: training with early stopping on the end of the window."""

from __future__ import annotations

import copy
import math
from dataclasses import dataclass

import numpy as np
import torch
from torch import nn

from .settings import CONFIG
from .targets import COLUMNS, FORMED, MORE, MOVES, NUMBERS, RETURNS

M, FIT = CONFIG["models"], CONFIG["fit"]
HEADS = len(CONFIG["horizons"])
OUTPUTS = [*RETURNS, "exit_up", "exit_down", "exit_none", *MOVES, *FORMED]     # of the engine


class PictureNet(nn.Module):
    """Blocks of a 5 x 3 convolution, batch normalisation, leaky ReLU and 2 x 1 pooling; the first
    convolution steps 3 rows at a time over every second row. One linear layer at the end."""

    def __init__(self, spec: dict, channels: list, dropout: float):
        super().__init__()
        parts, last = [], 1
        for k, width in enumerate(channels):
            first = {"stride": (3, 1), "dilation": (2, 1), "padding": (4, 1)} if k == 0 \
                else {"padding": (2, 1)}
            parts += [nn.Conv2d(last, width, (5, 3), bias=False, **first), nn.BatchNorm2d(width),
                      nn.LeakyReLU(0.01), nn.MaxPool2d((2, 1), ceil_mode=True)]
            last = width
        self.body = nn.Sequential(*parts)
        rows = spec["price_rows"] + spec["gap"] + spec["volume_rows"]
        with torch.no_grad():
            size = self.body(torch.zeros(2, 1, rows, 3 * spec["days"])).flatten(1).shape[1]
        self.head = nn.Sequential(nn.Dropout(dropout), nn.Linear(size, HEADS))

    def forward(self, x):
        return self.head(self.body(x).flatten(1))


class Block(nn.Module):
    def __init__(self, width: int, kernel: int, dilation: int, dropout: float):
        super().__init__()
        pad = dilation * (kernel - 1) // 2
        self.net = nn.Sequential(
            nn.BatchNorm1d(width), nn.GELU(),
            nn.Conv1d(width, width, kernel, padding=pad, dilation=dilation, bias=False),
            nn.BatchNorm1d(width), nn.GELU(), nn.Dropout(dropout),
            nn.Conv1d(width, width, kernel, padding=pad, dilation=dilation, bias=False))

    def forward(self, x):
        return x + self.net(x)


class SeriesNet(nn.Module):
    """Residual 1D convolutions with dilations 1, 2, 4, 8 in turn; mean and last step of the
    window go to the final layers, together with the volume-by-price profile if there is one."""

    def __init__(self, inputs: int, width: int, blocks: int, kernel: int, dropout: float,
                 extra: int = 0, stride: int = 1):
        super().__init__()
        self.first = nn.Conv1d(inputs, width, kernel, padding=kernel // 2, stride=stride)
        self.body = nn.Sequential(*[Block(width, kernel, 2 ** (k % 4), dropout)
                                    for k in range(blocks)])
        self.head = nn.Sequential(nn.Linear(2 * width + extra, width), nn.GELU(),
                                  nn.Dropout(dropout), nn.Linear(width, HEADS))

    def trunk(self, x):
        z = self.body(self.first(x))
        return torch.cat([z.mean(2), z[:, :, -1]], 1)

    def forward(self, x, extra=None):
        z = self.trunk(x)
        return self.head(z if extra is None else torch.cat([z, extra], 1))


class Engine(nn.Module):
    """The breakout engine: one trunk for the days, one for the half-hours, joined with the
    profile, the band and the plain numbers of E0 into an embedding, then one linear layer for all
    heads."""

    def __init__(self, spec: dict):
        super().__init__()
        w, extra = spec["width"], CONFIG["profile"]["buckets"] + 3 + NUMBERS + MORE
        self.days = SeriesNet(11, w, spec["blocks"], spec["kernel"], spec["dropout"])
        self.hours = SeriesNet(7, w, spec["half_blocks"], spec["kernel"], spec["dropout"],
                              stride=spec["stride"])
        self.days.head, self.hours.head = nn.Identity(), nn.Identity()
        self.join = nn.Sequential(nn.Linear(4 * w + extra, spec["embedding"]), nn.GELU())
        self.heads = nn.Sequential(nn.Dropout(spec["dropout"]),
                                   nn.Linear(spec["embedding"], len(OUTPUTS)))

    def embed(self, days, half, extra):
        return self.join(torch.cat([self.days.trunk(days), self.hours.trunk(half), extra], 1))

    def forward(self, days, half, extra):
        return self.heads(self.embed(days, half, extra))

    def start_at(self, y: np.ndarray) -> None:
        """Bias of the heads at the base rates of the training rows, so that rare patterns need
        not be learned from zero and the probabilities stay calibrated."""
        bias = np.zeros(len(OUTPUTS), dtype=np.float32)
        e = y[:, COLUMNS.index("exit")]
        for k in range(3):
            bias[HEADS + k] = np.log(max((e == k).sum(), 1) / max(np.isfinite(e).sum(), 1))
        p = rates(y)
        bias[-len(FORMED):] = np.log(p / (1 - p))
        with torch.no_grad():
            self.heads[1].weight.mul_(0.1)
            self.heads[1].bias.copy_(torch.as_tensor(bias))


def rates(y: np.ndarray) -> np.ndarray:
    """Base rate of every formation column, kept off 0 and 1."""
    x = y[:, -len(FORMED):]
    n = np.isfinite(x).sum(0)
    return np.clip(np.nansum(x, 0) / np.maximum(n, 1), 1e-4, 1 - 1e-4)

class NumbersNet(nn.Module):
    """A small network on the plain numbers: curved, but blind to the chart."""

    def __init__(self, inputs: int, width: int, blocks: int, dropout: float):
        super().__init__()
        parts, last = [], inputs
        for _ in range(blocks):
            parts += [nn.Linear(last, width), nn.GELU(), nn.Dropout(dropout)]
            last = width
        self.net = nn.Sequential(*parts, nn.Linear(last, HEADS))

    def forward(self, x):
        return self.net(x)


@dataclass(frozen=True)
class Reader:
    """``kind``: picture_small, picture_large, daily, half_hour or curved."""

    name: str
    kind: str
    levels: bool = False
    pretrained: bool = False

    def net(self, small: dict | None = None) -> nn.Module:
        """``small``: the reduced sizes of the noise check."""
        spec = dict(M[self.kind])
        extra = CONFIG["profile"]["buckets"] if self.levels else 0
        if self.kind == "curved":
            return NumbersNet(NUMBERS, spec["width"], spec["blocks"], spec["dropout"])
        if self.kind.startswith("picture"):
            channels = small["channels"] if small else spec["channels"]
            return PictureNet(CONFIG["picture"][self.kind.split("_")[1]], channels,
                              spec["dropout"])
        if small:
            spec |= {"width": small["width"], "blocks": small["blocks"]}
        if self.kind == "engine":
            return Engine(spec | ({"half_blocks": small["blocks"], "embedding": small["width"]}
                                  if small else {}))
        return SeriesNet(6 + self.levels, spec["width"], spec["blocks"], spec["kernel"],
                         spec["dropout"], extra, spec["stride"])

    def inputs(self, tape, t, i) -> tuple:
        if self.kind == "curved":
            return (tape.numbers[t, i],)
        if self.kind == "engine":
            return tape.engine(t, i)
        if self.kind.startswith("picture"):
            return (tape.picture(t, i, CONFIG["picture"][self.kind.split("_")[1]]),)
        x = (tape.daily if self.kind == "daily" else tape.half_hour)(t, i, self.levels)
        return (x, tape.profile(t, i)) if self.levels else (x,)

    @property
    def outputs(self) -> int:
        return len(OUTPUTS) if self.kind == "engine" else HEADS

    def losses(self, out, y, scale=None):
        """Mean loss. Engine: the sum over its heads of squared error (returns, moves), cross
        entropy over its no-skill value (exit) and binary cross entropy over the entropy of the
        base rate, averaged over the patterns, so that a rare pattern weighs as much as a common
        one without distorting its probabilities."""
        if self.kind != "engine":
            return squared(out, y[:, :HEADS])
        e = y[:, HEADS]
        known = torch.isfinite(e)
        kind = torch.where(known, e, torch.zeros_like(e)).long()
        ce = nn.functional.cross_entropy(out[:, HEADS:HEADS + 3], kind, reduction="none")
        ce = (ce * known).sum() / known.sum().clamp(min=1) / math.log(3)
        m = HEADS + 3 + len(MOVES)
        z, q = out[:, m:], y[:, HEADS + 1 + len(MOVES):]
        ok = torch.isfinite(q)
        bce = nn.functional.binary_cross_entropy_with_logits(
            z, torch.where(ok, q, torch.zeros_like(q)), reduction="none")
        bce = (bce * ok).sum(0) / ok.sum(0).clamp(min=1) / scale
        return (squared(out[:, :HEADS], y[:, :HEADS]) + ce
                + squared(out[:, HEADS + 3:m], y[:, HEADS + 1:HEADS + 1 + len(MOVES)])
                + bce.mean())


def size_of(net: nn.Module) -> int:
    return sum(p.numel() for p in net.parameters())


def squared(out, y):
    ok = torch.isfinite(y)
    return ((out - torch.where(ok, y, torch.zeros_like(y))) ** 2 * ok).sum() / ok.sum().clamp(min=1)


@dataclass
class Rows:
    """Samples of a fit: session, stock and target (rows x columns, NaN: not usable here)."""

    t: np.ndarray
    i: np.ndarray
    y: np.ndarray


def predict(reader: Reader, net, tape, t, i, batch: int = 2048) -> np.ndarray:
    net.eval()
    out = np.empty((len(t), reader.outputs), dtype=np.float32)
    tt, ii = (torch.as_tensor(x, device=tape.where) for x in (t, i))
    with torch.no_grad():
        for a in range(0, len(t), batch):
            s = slice(a, a + batch)
            out[s] = net(*reader.inputs(tape, tt[s], ii[s])).float().cpu().numpy()
    return out


def to_probabilities(z: np.ndarray) -> np.ndarray:
    """The engine's raw outputs with the exit classes and the formation heads as probabilities."""
    z = z.astype(float).copy()
    e = np.exp(z[:, HEADS:HEADS + 3] - z[:, HEADS:HEADS + 3].max(1, keepdims=True))
    z[:, HEADS:HEADS + 3] = e / e.sum(1, keepdims=True)
    z[:, -len(FORMED):] = 1 / (1 + np.exp(-z[:, -len(FORMED):]))
    return z


def validation_loss(reader, net, tape, rows: Rows, scale=None) -> float:
    z = torch.as_tensor(predict(reader, net, tape, rows.t, rows.i))
    return float(reader.losses(z, torch.as_tensor(rows.y.astype(np.float32)),
                               None if scale is None else scale.cpu()))


def train(reader: Reader, tape, fit: Rows, check: Rows, rate: float, seed: int, start=None,
          small: dict | None = None, most_epochs: int | None = None) -> tuple[nn.Module, dict]:
    """One network. Epoch e sees the training sessions with number e modulo 5; training stops when
    the loss on ``check`` has not fallen for two epochs; the best state is kept."""
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    net, scale = reader.net(small) if start is None else copy.deepcopy(start), None
    if reader.kind == "engine":
        net.start_at(fit.y)
        p = rates(fit.y)
        scale = torch.as_tensor((-p * np.log(p) - (1 - p) * np.log(1 - p)).astype(np.float32),
                                device=tape.where)
    net = net.to(tape.where)
    best = validation_loss(reader, net, tape, check, scale) if start is not None else math.inf
    kept, log = copy.deepcopy(net.state_dict()), []
    opt = torch.optim.AdamW(net.parameters(), lr=rate, weight_decay=FIT["weight_decay"])
    tt, ii = (torch.as_tensor(x, device=tape.where) for x in (fit.t, fit.i))
    y = torch.as_tensor(fit.y.astype(np.float32), device=tape.where)
    bad = 0
    for epoch in range(most_epochs or FIT["most_epochs"]):
        own = np.flatnonzero(fit.t % FIT["stride"] == (epoch + seed) % FIT["stride"])
        own = torch.as_tensor(rng.permutation(own), device=tape.where)
        net.train()
        for a in range(0, len(own) - 1, FIT["batch"]):
            k = own[a: a + FIT["batch"]]
            if len(k) < 2:
                continue
            opt.zero_grad(set_to_none=True)
            reader.losses(net(*reader.inputs(tape, tt[k], ii[k])), y[k], scale).backward()
            opt.step()
        now = validation_loss(reader, net, tape, check, scale)
        log.append(now)
        if now < best:
            best, bad, kept = now, 0, copy.deepcopy(net.state_dict())
        else:
            bad += 1
            if bad >= FIT["patience"]:
                break
    net.load_state_dict(kept)
    return net, {"rate": rate, "seed": seed, "epochs": len(log), "loss": best, "losses": log}


# --------------------------------------------------------------------------- linear baselines
def split_x(x, fit: Rows, check: Rows):
    return x[fit.t, fit.i].astype(float), x[check.t, check.i].astype(float)


def ridge(x: np.ndarray, fit: Rows, check: Rows, columns: list) -> tuple[np.ndarray, dict]:
    """Weights (features + 1) x columns of ``fit.y``; the penalty is chosen on ``check``."""
    a, b = (np.column_stack([z, np.ones(len(z))]) for z in split_x(x, fit, check))
    out, chosen = np.zeros((a.shape[1], len(columns))), {}
    for j, h in enumerate(columns):
        ok, ok2 = np.isfinite(fit.y[:, h]), np.isfinite(check.y[:, h])
        if not ok.any() or not ok2.any():
            continue
        xx, xy = a[ok].T @ a[ok], a[ok].T @ fit.y[ok, h]
        eye = np.eye(len(xx))
        eye[-1, -1] = 0
        found = []
        for p in FIT["ridge_penalties"]:
            w = np.linalg.solve(xx + p * ok.sum() / 1000 * eye, xy)
            found.append((float(((b[ok2] @ w - check.y[ok2, h]) ** 2).mean()), p, w))
        loss, p, out[:, j] = min(found, key=lambda f: f[0])
        chosen[COLUMNS[h]] = {"penalty": p, "loss": loss}
    return out, chosen


def boosted(x: np.ndarray, fit: Rows, check: Rows, column: int, classes: list):
    """Boosted trees for one column (more than one number of trees: chosen on ``check``)."""
    from sklearn.ensemble import HistGradientBoostingClassifier as Trees

    c = CONFIG["boosted"]
    return choose_model(x, fit, check, column, classes, [
        Trees(max_iter=n, learning_rate=c["rate"], max_leaf_nodes=c["leaves"],
              min_samples_leaf=c["least_leaf"], l2_regularization=c["ridge"],
              early_stopping=False, random_state=CONFIG["seed"]) for n in c["trees"]])


def boosted_returns(x: np.ndarray, fit: Rows, check: Rows, columns: list):
    """Boosted trees for ranks of returns, the number of trees chosen on ``check`` (for the noise
    check only). Returns a function from features to rows x columns."""
    from sklearn.ensemble import HistGradientBoostingRegressor as Trees

    c, (a, b), made = CONFIG["boosted"], split_x(x, fit, check), []
    for j in columns:
        ok, ok2, tried = np.isfinite(fit.y[:, j]), np.isfinite(check.y[:, j]), []
        for n in c["trees"]:
            f = Trees(max_iter=n, learning_rate=c["rate"], max_leaf_nodes=c["leaves"],
                      min_samples_leaf=c["least_leaf"], l2_regularization=c["ridge"],
                      early_stopping=False, random_state=CONFIG["seed"]).fit(a[ok], fit.y[ok, j])
            tried.append((float(((f.predict(b[ok2]) - check.y[ok2, j]) ** 2).mean()), n, f))
        made.append(min(tried, key=lambda v: v[:2])[2])
    return lambda z: np.column_stack([f.predict(z) for f in made])


def logistic(x: np.ndarray, fit: Rows, check: Rows, column: int, classes: list):
    """Logistic regression of one column; its strength is chosen on ``check``."""
    from sklearn.linear_model import LogisticRegression

    return choose_model(x, fit, check, column, classes, [
        LogisticRegression(C=c, max_iter=500) for c in CONFIG["logistic"]["strengths"]])


def choose_model(x: np.ndarray, fit: Rows, check: Rows, column: int, classes: list, models: list):
    """The model with the smallest log loss on ``check``, as a function from features to
    probabilities of ``classes`` (a class unseen in the fit gets 0)."""
    a, b = split_x(x, fit, check)
    ok, ok2 = np.isfinite(fit.y[:, column]), np.isfinite(check.y[:, column])
    y, y2 = fit.y[ok, column].astype(int), check.y[ok2, column].astype(int)
    seen = np.unique(y)
    if len(seen) < 2:
        return lambda z: np.tile([float(len(seen) and c == seen[0]) for c in classes], (len(z), 1))

    def tell(model):
        def of(z):
            out, p = np.zeros((len(z), len(classes))), model.predict_proba(z)
            for k, c in enumerate(model.classes_):
                out[:, classes.index(c)] = p[:, k]
            return out
        return of

    best = (math.inf, None)
    for model in models:
        f = tell(model.fit(a[ok], y))
        p = f(b[ok2])[np.arange(len(y2)), [classes.index(v) for v in y2]] if len(y2) else [1.0]
        loss = float(-np.log(np.maximum(p, 1e-9)).mean())
        if loss < best[0]:
            best = (loss, f)
    return best[1]
