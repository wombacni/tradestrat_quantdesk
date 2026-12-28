"""Bars of many stretches in one table, and the windows a network sees, cut on the chip.

A window ends with the decision bar and holds nothing after it. Every scale puts 1, 2 or 4 bars
together, so 96 steps reach back 96, 192 or 384 bars. Prices are measured from the last close in
the coin's own usual bar range, volume against the 50 bars before the last one. What lies before the
beginning of a stretch is empty and marked so.

Channels: open, high, low, close; body and height of the bar; volume; bought less sold; "there".

``pictures`` draws the same bars as a reader sees them: the last 32, 64 and 128 bars, each filling
the height of its own picture. Three layers: high to low, open to close, volume. A cell of the grid
holds the share of it that is covered, so nothing finer than a cell is lost. Beside each picture go
two numbers it cannot show: its height in usual ranges, and where the last close stands in it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import torch
from tests_crypto_engine2 import context as cx
from tests_crypto_engine2 import detect2 as d2

from .settings import P, W

CHANNELS = 9
TRADED = (6, 7)                                                # volume and who traded
LONGEST = W["steps"] * max(W["scales"])
ORDER = ("open", "high", "low", "close")


@dataclass
class Tracks:
    """``x``: open, high, low, close (log), volume, bought less sold over all; ``unit``: usual
    range; ``begin``: number of the first bar of the stretch each bar belongs to."""

    x: np.ndarray
    unit: np.ndarray
    begin: np.ndarray
    offset: list
    _on: dict | None = None

    @classmethod
    def of(cls, tapes: list[cx.Tape]) -> Tracks:
        rows, unit, begin, offset, n = [], [], [], [], 0
        for t in tapes:
            s = t.s
            q = np.asarray(t.quote, dtype=float)
            share = np.where(q > 0, t.net / np.where(q > 0, q, 1.0), 0.0)
            rows.append(np.column_stack([s.open, s.high, s.low, s.close, s.volume, share]))
            unit.append(s.unit)
            begin.append(np.full(len(s), n))
            offset.append(n)
            n += len(s)
        return cls(np.concatenate(rows).astype(np.float32),
                   np.concatenate(unit).astype(np.float32), np.concatenate(begin), offset)

    def on(self, where: str) -> dict:
        if self._on is None or self._on["where"] != where:
            self._on = {"where": where, "x": torch.as_tensor(self.x, device=where),
                        "unit": torch.as_tensor(self.unit, device=where),
                        "begin": torch.as_tensor(self.begin, device=where)}
        return self._on

    def windows(self, at, where: str = "cpu", flip=None, change: dict | None = None, rng=None,
                price_only: bool = False) -> torch.Tensor:
        """Batch x scales x channels x steps for the bars ``at``. ``flip``: -1 turns a window
        upside down. ``change``: noise, warp, volume, blind (training and robustness only)."""
        t = self.on(where)
        at = torch.as_tensor(np.array(at, dtype=np.int64), device=where)
        n, c, off = len(at), change or {}, torch.arange(LONGEST - 1, -1, -1, device=where)

        def normal(*size):
            return torch.randn(*size, generator=rng, device=where)

        def uniform(*size):
            return torch.rand(*size, generator=rng, device=where)
        off = off[None].expand(n, -1)
        if c.get("warp"):
            stretch = 1 + c["warp"] * (2 * uniform(n, 1) - 1)
            fixed = c.get("steady", 5)
            off = torch.where(off < fixed, off, fixed + torch.round((off - fixed) * stretch).long())
        k = at[:, None] - off
        there = k >= t["begin"][at][:, None]
        k = torch.maximum(k, t["begin"][at][:, None])
        x, u = t["x"][k], t["unit"][at][:, None]
        now = x[:, -1:, 3]
        o, h, lo, cl = (x[..., j] - now for j in range(4))
        if c.get("noise"):
            e = c["noise"] * u[..., None] * normal(n, LONGEST, 4)
            o, h, lo, cl = o + e[..., 0], h + e[..., 1], lo + e[..., 2], cl + e[..., 3]
            h = torch.maximum(h, torch.maximum(o, cl))
            lo = torch.minimum(lo, torch.minimum(o, cl))
        v, share = x[..., 4], x[..., 5]
        if c.get("volume"):
            v = v * torch.exp(c["volume"] * normal(n, LONGEST))
        seen = there[:, -1 - W["usual_volume"]: -1].float()
        usual = (v[:, -1 - W["usual_volume"]: -1] * seen).sum(1) / seen.sum(1).clamp(min=1)
        if flip is not None:
            s = torch.as_tensor(np.asarray(flip, dtype=np.float32), device=where)[:, None]
            up = s > 0
            o, cl, share = s * o, s * cl, s * share
            h, lo = torch.where(up, h, -lo), torch.where(up, lo, -h)
        out = []
        for size in W["scales"]:
            def cut(z, size=size):
                return z[:, LONGEST - W["steps"] * size:].reshape(n, W["steps"], size)
            ok = cut(there).all(2).float()
            vol = cut(v)
            total = vol.sum(2)
            a, b = cut(o)[..., 0], cut(cl)[..., -1]
            top, low = cut(h).amax(2), cut(lo).amin(2)
            far, near = W["unit"] * u, u * size ** 0.5
            heavy = torch.log((total / size + 1e-12) / (usual[:, None] + 1e-12)).clamp(-4, 4) / 2
            who = (5 * (cut(share) * vol).sum(2) / (total + 1e-12)).clamp(-3, 3)
            z = [(p / far).clamp(-W["clip"], W["clip"]) for p in (a, top, low, b)]
            z += [((b - a) / near).clamp(-6, 6) / 2, ((top - low) / near).clamp(0, 8) / 2]
            out.append(torch.stack([*(q * ok for q in z), heavy * ok, who * ok, ok], 1))
        w = torch.stack(out, 1)
        if price_only:
            w[:, :, list(TRADED)] = 0
        elif c.get("blind"):
            blind = (uniform(n) < c["blind"]).nonzero()[:, 0]
            for j in TRADED:
                w[blind, :, j] = 0
        return w


def pictures(self: Tracks, at, where: str = "cpu", flip=None, price_only: bool = False
             ) -> tuple[torch.Tensor, torch.Tensor]:
    """(batch x pictures x layers x rows x columns, batch x two numbers a picture) of the windows
    that end with the bars ``at``."""
    t, wide, tall = self.on(where), P["columns"], P["rows"]
    at = torch.as_tensor(np.array(at, dtype=np.int64), device=where)
    n, most = len(at), max(P["bars"])
    k = at[:, None] - torch.arange(most - 1, -1, -1, device=where)
    there = k >= t["begin"][at][:, None]
    k = torch.maximum(k, t["begin"][at][:, None])
    x, u = t["x"][k], t["unit"][at]
    o, h, lo, c = (x[..., j] - x[:, -1:, 3] for j in range(4))
    v = x[..., 4] * there
    if flip is not None:
        s = torch.as_tensor(np.asarray(flip, dtype=np.float32), device=where)[:, None]
        o, c = s * o, s * c
        h, lo = torch.where(s > 0, h, -lo), torch.where(s > 0, lo, -h)
    row = torch.arange(tall, device=where)[None, :, None] / tall
    drawn, beside = [], []
    for bars in P["bars"]:
        a = [z[:, -bars:] for z in (o, h, lo, c, v, there.float())]
        top, bottom = a[1].amax(1, keepdim=True), a[2].amin(1, keepdim=True)
        height = (top - bottom).clamp(min=1e-6)
        beside += [torch.log(height[:, 0] / u) / 2 - 1, -2 * bottom[:, 0] / height[:, 0] - 1]
        if bars > wide:
            a = [z.reshape(n, wide, bars // wide) for z in a]
            a = [a[0][..., 0], a[1].amax(2), a[2].amin(2), a[3][..., -1], a[4].mean(2),
                 a[5].amin(2)]
        elif bars < wide:
            a = [z.repeat_interleave(wide // bars, 1) for z in a]
        oo, hh, ll, cc, vv, ok = a
        body = torch.minimum(oo, cc), torch.maximum(oo, cc)

        def cover(low, high, ok=ok, bottom=bottom, height=height):
            low, high = (((z - bottom) / height)[:, None] for z in (low, high))
            part = torch.minimum(high, row + 1 / tall) - torch.maximum(low, row)
            return part.clamp(min=0) * tall * ok[:, None]
        heavy = (vv / vv.mean(1, keepdim=True).clamp(min=1e-12)).clamp(0, 4) / 2 - 0.5
        heavy = heavy * (not price_only)
        drawn.append(torch.stack([cover(ll, hh), cover(body[0] - 0.004 * height,
                                                       body[1] + 0.004 * height),
                                  heavy[:, None].expand(-1, tall, -1)], 1))
    return torch.stack(drawn, 1), torch.stack(beside, 1)


def coarser(t: cx.Tape, size: int) -> cx.Tape:
    """The same stretch in bars of ``size`` old ones, cut so that the last bar ends with it."""
    s = t.s
    a = len(s) % size

    def cut(x):
        return np.asarray(x, dtype=float)[a:].reshape(-1, size)
    q, late = cut(t.quote), None if t.late is None else cut(t.late)[:, -1]
    return cx.Tape(d2.Series.of(cut(s.open)[:, 0], cut(s.high).max(1), cut(s.low).min(1),
                                cut(s.close)[:, -1], cut(s.volume).sum(1), logs=True),
                   q.sum(1), cut(t.buy).sum(1), late)
