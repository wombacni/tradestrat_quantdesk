"""The networks.

``Picture`` a small residual network over drawn charts, the same weights for all three pictures. It
           is the recogniser. The two that follow were the first form (28 December 2026) and learn
           more slowly from bare numbers; they stay for the record and for comparison.
``Tcn``    one stack of dilated convolutions reads each of the three scales with the same weights.
``Patch``  the bars of each scale are cut into patches of four; a small transformer reads the 72
           patches of all scales together.
``Heads``  name (or nothing), stage, and the pattern that will be complete within 20 bars; in
           training also the checklist's grade and quality for each of the ten families.
"""

from __future__ import annotations

import torch
from torch import nn

from .settings import FAMILY, NAMES, STAGES, P, R, W
from .tracks import CHANNELS, pictures

SCALES, STEPS = len(W["scales"]), W["steps"]


class Dilated(nn.Module):
    def __init__(self, width: int, kernel: int, dilation: int, dropout: float):
        super().__init__()
        pad = dilation * (kernel - 1)
        self.pad = nn.ConstantPad1d((pad, 0), 0.0)             # nothing from the right
        self.net = nn.Sequential(
            nn.GroupNorm(8, width), nn.GELU(), self.pad,
            nn.Conv1d(width, width, kernel, dilation=dilation), nn.GroupNorm(8, width), nn.GELU(),
            nn.Dropout(dropout), nn.Conv1d(width, width, 1))

    def forward(self, x):
        return x + self.net(x)


class Tcn(nn.Module):
    def __init__(self, spec: dict):
        super().__init__()
        w = spec["width"]
        self.first = nn.Conv1d(CHANNELS, w, 1)
        self.scale = nn.Parameter(torch.zeros(SCALES, w, 1))
        self.body = nn.Sequential(*[Dilated(w, spec["kernel"], d, spec["dropout"])
                                    for d in spec["dilations"]])
        self.out = nn.Sequential(nn.LayerNorm(3 * w * SCALES),
                                 nn.Linear(3 * w * SCALES, spec["embedding"]), nn.GELU())
        self.size = spec["embedding"]

    def forward(self, x):
        n = len(x)
        z = self.first(x.flatten(0, 1)).unflatten(0, (n, SCALES)) + self.scale
        z = self.body(z.flatten(0, 1))
        z = torch.cat([z[:, :, -1], z.mean(2), z.amax(2)], 1)
        return self.out(z.unflatten(0, (n, SCALES)).flatten(1))


class Attention(nn.Module):
    def __init__(self, width: int, heads: int, dropout: float):
        super().__init__()
        self.heads, self.dropout = heads, dropout
        self.one, self.two = nn.LayerNorm(width), nn.LayerNorm(width)
        self.qkv, self.back = nn.Linear(width, 3 * width), nn.Linear(width, width)
        self.more = nn.Sequential(nn.Linear(width, 2 * width), nn.GELU(), nn.Dropout(dropout),
                                  nn.Linear(2 * width, width))

    def forward(self, x):
        n, t, w = x.shape
        q, k, v = self.qkv(self.one(x)).view(n, t, 3, self.heads, w // self.heads).permute(
            2, 0, 3, 1, 4)
        a = (q @ k.transpose(-1, -2)) * (w // self.heads) ** -0.5
        x = x + self.back((a.softmax(-1) @ v).transpose(1, 2).reshape(n, t, w))
        return x + self.more(self.two(x))


class Patch(nn.Module):
    def __init__(self, spec: dict):
        super().__init__()
        w, self.patch = spec["width"], spec["patch"]
        self.first = nn.Linear(CHANNELS * self.patch, w)
        self.place = nn.Parameter(0.02 * torch.randn(1, SCALES * STEPS // self.patch, w))
        self.last = nn.Parameter(torch.zeros(1, 1, w))
        self.body = nn.Sequential(*[Attention(w, spec["heads"], spec["dropout"])
                                    for _ in range(spec["layers"])])
        self.out = nn.Sequential(nn.LayerNorm(2 * w), nn.Linear(2 * w, spec["embedding"]),
                                 nn.GELU())
        self.size = spec["embedding"]

    def forward(self, x):
        n = len(x)
        z = x.reshape(n, SCALES, CHANNELS, STEPS // self.patch, self.patch)
        z = self.first(z.permute(0, 1, 3, 2, 4).flatten(3).flatten(1, 2)) + self.place
        z = self.body(torch.cat([z, self.last.expand(n, -1, -1)], 1))
        return self.out(torch.cat([z[:, -1], z[:, :-1].mean(1)], 1))


class Residual(nn.Module):
    def __init__(self, a: int, b: int, stride: int = 1):
        super().__init__()
        self.net = nn.Sequential(
            nn.Conv2d(a, b, 3, stride, 1, bias=False), nn.BatchNorm2d(b), nn.GELU(),
            nn.Conv2d(b, b, 3, 1, 1, bias=False), nn.BatchNorm2d(b))
        self.past = nn.Identity() if a == b and stride == 1 else nn.Sequential(
            nn.Conv2d(a, b, 1, stride, bias=False), nn.BatchNorm2d(b))

    def forward(self, x):
        return nn.functional.gelu(self.net(x) + self.past(x))


class Picture(nn.Module):
    """The place in the picture goes in as two more layers: a line at the top is not one at the
    bottom."""

    def __init__(self, spec: dict):
        super().__init__()
        rows, wide, many, size = P["rows"], P["columns"], len(P["bars"]), spec["embedding"]
        place = torch.stack([torch.linspace(-1, 1, rows)[:, None].expand(-1, wide),
                             torch.linspace(-1, 1, wide)[None].expand(rows, -1)])
        self.place = nn.Parameter(place[None].clone())
        a = spec["stem"]
        parts = [nn.Conv2d(5, a, 5, 2, 2, bias=False), nn.BatchNorm2d(a), nn.GELU()]
        for k, b in enumerate(spec["width"]):
            parts += [Residual(a, b, 2 if k else 1), *(Residual(b, b) for _ in range(
                spec["more"]))]
            a = b
        self.body = nn.Sequential(*parts)
        less = 2 ** len(spec["width"])
        self.each = nn.Sequential(nn.Flatten(), nn.Dropout(spec["dropout"]), nn.Linear(
            a * (rows // less) * (wide // less), size), nn.GELU())
        self.out = nn.Sequential(nn.LayerNorm((size + 2) * many), nn.Linear(
            (size + 2) * many, size), nn.GELU())
        self.size = size

    def forward(self, drawn, beside):
        n = len(drawn)
        x = drawn.flatten(0, 1)
        x = self.each(self.body(torch.cat([x, self.place.expand(len(x), -1, -1, -1)], 1)))
        return self.out(torch.cat([x.view(n, -1), beside], 1))


TRUNK = {"picture": Picture, "tcn": Tcn, "patch": Patch}


def look(kind: str, tracks, at, where: str, flip=None, price_only: bool = False) -> tuple:
    """What a trunk of this kind is shown."""
    if kind == "picture":
        return pictures(tracks, at, where, flip, price_only)
    return (tracks.windows(at, where, flip, price_only=price_only),)


class Heads(nn.Module):
    """A recogniser: trunk and answers."""

    def __init__(self, kind: str, spec: dict):
        super().__init__()
        self.kind, self.trunk = kind, TRUNK[kind](spec)
        self.drop = nn.Dropout(spec["dropout"])
        self.name = nn.Linear(self.trunk.size, len(NAMES) + 1)
        self.stage = nn.Linear(self.trunk.size, len(STAGES))
        self.next = nn.Linear(self.trunk.size, len(NAMES) + 1)
        self.grade = nn.Linear(self.trunk.size, 4 * len(FAMILY))
        self.quality = nn.Linear(self.trunk.size, len(FAMILY))

    def forward(self, *x):
        z = self.drop(self.trunk(*x))
        return (self.name(z), self.stage(z), self.next(z),
                self.grade(z).unflatten(1, (len(FAMILY), 4)), self.quality(z))


def recogniser(kind: str, spec: dict | None = None) -> Heads:
    return Heads(kind, spec or R["nets"][kind])


def size_of(net: nn.Module) -> int:
    return sum(p.numel() for p in net.parameters())
