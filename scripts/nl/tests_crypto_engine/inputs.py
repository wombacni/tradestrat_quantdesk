"""What the engine is given and asked on coins.

Known at the close of t: the parent's inputs (``pictures.Tape``) with the true side of the trades in
the place of the guessed one. Asked: the parent's targets (``targets``), stored for the used
coin-bars only. Every answer is built from prices that are known on its last bar: a coin that is
silent there is valued at its last trade, as anyone could have done then. The readings use the
base's outcomes with the cost of getting out; the fits never see those.
"""

from __future__ import annotations

import numpy as np
import torch
from crypto_base import readings as rd
from tests_chart_patterns import pictures, walk
from tests_chart_patterns import targets as tg
from tests_chart_patterns.patterns import cooled, lagged

from .charts import Chart
from .settings import CONFIG

S = pictures.S
SIGNED_NUMBERS = slice(5, 11)             # of ``targets.range_numbers``: the three balances
IDLE = [k for k, n in enumerate(tg.FORMED) if n.rsplit("_", 1)[0] in CONFIG["dropped"]]
FIRST_FORMED = len(tg.COLUMNS) - len(tg.FORMED)


# ------------------------------------------------------------------------------------- cells
class Cells:
    """Values of the used coin-bars only: rows x coins x columns without the empty ones. Read like
    the dense table it stands for: ``x[t, i]``; ``column(k)`` gives one dense table."""

    def __init__(self, use: np.ndarray, columns: int, dtype=np.float32):
        self.shape = (*use.shape, columns)
        self.t, self.i = np.nonzero(use)
        self.place = np.full(use.shape, -1, dtype=np.int32)
        self.place[self.t, self.i] = np.arange(len(self.t))
        self.data = np.full((len(self.t), columns), np.nan, dtype=dtype)

    def put(self, k: int, table: np.ndarray) -> None:
        self.data[:, k] = table[self.t, self.i]

    def fill(self, t, i, values: np.ndarray) -> None:
        self.data[self.place[t, i]] = values

    def __getitem__(self, key) -> np.ndarray:
        t, i = key
        at = self.place[t, i]
        if (at < 0).any():
            raise KeyError("a coin-bar that is not used")
        return self.data[at].astype(np.float32)

    def column(self, k: int) -> np.ndarray:
        out = np.full(self.shape[:2], np.nan, dtype=np.float32)
        out[self.t, self.i] = self.data[:, k]
        return out


# ------------------------------------------------------------------------------------ balance
def since(x: np.ndarray, length: np.ndarray) -> np.ndarray:
    """Sum of the last ``length`` rows, another length in every cell (at most what there is)."""
    c = np.vstack([np.zeros((1, x.shape[1])), np.cumsum(x, axis=0, dtype=np.float64)])
    row = np.arange(len(x))[:, None]
    first = np.maximum(row + 1 - length, 0)
    return c[1:] - np.take_along_axis(c, first, axis=0)


def balances(c: Chart, r: tg.Range) -> dict[str, np.ndarray]:
    """Bought minus sold by takers over all volume: of the bar, of its last quarter, and of the
    range so far (of the last 10 bars where the coin is in none)."""
    n = np.where(r.length > 0, r.length, 10)
    whole = since(c.quote, n)
    with np.errstate(invalid="ignore", divide="ignore"):
        inside = np.where(whole > 0, since(c.net, n) / whole, 0.0)
    return {"bar": 2 * c.share.astype(float) - 1, "late": c.late.astype(float), "range": inside}


# ----------------------------------------------------------------------------------- the tape
class Tape(pictures.Tape):
    """The parent's tape with the side of the trades. ``half_hour`` there is "fine bars" here."""

    def __init__(self, c: Chart, zones, volume_at, span, numbers, more, band, bal: dict,
                 where=None):
        super().__init__(c, zones, volume_at, span, numbers, where, bal, band, more)
        self.k = c.spec.k

        def put(x):
            return torch.as_tensor(np.asarray(x, dtype=np.float32), device=self.where)
        self.h_share = put(c.h_share)
        self.net, self.quote = put(c.net), put(c.quote)
        self.averages = {}                                      # of the pictures: not drawn here

    def fine(self, t, i, signed: bool):
        """n x 8 x (10 k): the parent's seven channels of ``half_hour`` and the share bought by
        takers, scaled to -1 .. 1 (0 for the engine without signed volume)."""
        now = self.c[t, i][:, None, None]
        back = torch.arange(-pictures.H["sessions"] + 1, 1, device=self.where)
        rows = t[:, None] + back[None, :]
        parts = [x[rows, i[:, None]] for x in self.half]
        there = torch.isfinite(parts[2])
        out = [S["price_factor"] * torch.log(torch.where(there, x, now.expand_as(x)) / now)
               for x in parts]
        out.append(self._volume(self.half_volume[rows, i[:, None]],
                                self.usual[t, i][:, None, None] / self.k))
        out.append(there.to(now.dtype))
        out.append(torch.linspace(-1, 1, self.k, device=self.where).expand_as(there).to(now.dtype))
        price = torch.log(torch.where(there, parts[2], now.expand_as(there)))
        out.append(self.distance(price.flatten(1), t, i).reshape(there.shape))
        share = 2 * self.h_share[rows, i[:, None]] - 1
        out.append(share if signed else torch.zeros_like(share))
        return torch.stack(out, 1).flatten(2)

    def running(self, t, i, length):
        """n x 60: bought minus sold from the first bar of the range (of the last 10 bars without
        one) up to each bar, over all volume of those bars; 0 before them."""
        n = S["days"]
        length = torch.where(length > 0, length, torch.full_like(length, 10))
        inside = torch.arange(n, device=self.where)[None, :] >= n - length[:, None]
        net, quote = (torch.nan_to_num(self.window(x, t, i, n)) * inside
                      for x in (self.net, self.quote))
        return net.cumsum(1) / quote.sum(1, keepdim=True).clamp(min=1e-12)

    def engine(self, t, i, signed: bool = True):
        """The parent's three inputs. Bars: its eight channels without the guessed balances, then
        the balance of each bar (the share bought by takers, once), of its last quarter, and the
        running sum inside the range."""
        days = S["days"]
        daily = self.daily(t, i, True)
        top, bottom, length = (x[t, i] for x in self.band)
        full = self.window(self.full, t, i, days)
        width = torch.clamp(torch.log(top / bottom), min=1e-4)
        place = torch.log(full / bottom[:, None]) / width[:, None]
        place = torch.clamp(torch.where(torch.isfinite(place), place, torch.zeros_like(place)),
                            -2, 3)
        bar, late, _ = self.balances
        side = [torch.nan_to_num(self.window(x, t, i, days)) for x in (bar, late)]
        side.append(self.running(t, i, length))
        if not signed:
            side = [torch.zeros_like(x) for x in side]
        daily = torch.cat([daily, torch.stack([place, *side], 1)], 1)
        w = torch.clamp(torch.nan_to_num(width / self.span[t, i]), 0, 10) / 5
        more = self.more[t, i]
        if not signed:
            more = more.clone()
            more[:, SIGNED_NUMBERS] = 0
        extra = torch.cat([self.profile(t, i),
                           torch.stack([length / 40, w, (length > 0).to(w.dtype)], 1),
                           self.numbers[t, i], more], 1)
        return daily, self.fine(t, i, signed), extra


# --------------------------------------------------------------------------------- the answers
def known_returns(c: Chart, use: np.ndarray, cls: np.ndarray, h: int) -> np.ndarray:
    """Return from the close of t+1 over h bars against the other coins of the size class, on
    prices known at t+1+h: the last trade where the coin is silent."""
    level, n = c.bar.level, len(c.days) - 1 - h
    out = np.full(level.shape, np.nan, dtype=np.float32)
    with np.errstate(invalid="ignore", divide="ignore"):
        out[:n] = level[1 + h:] / np.where(c.bar.traded[1: n + 1], c.close[1: n + 1], np.nan) - 1
    return rd.e1(out, use, cls)


def exits(c: Chart, r: tg.Range) -> tuple[np.ndarray, np.ndarray]:
    """The parent's exits. "Stopped trading inside the band" is known on the last of the 21 bars
    only as "no trade in it": then there is no answer."""
    kind, when = tg.exits(c.bar.level, r)
    cap = tg.E["cap"]
    silent = np.zeros(kind.shape, dtype=bool)
    silent[: len(kind) - cap] = ~c.bar.traded[cap:]
    return np.where((when == 0) & silent, np.nan, kind), when


def answers(c: Chart, use: np.ndarray, cls: np.ndarray, r: tg.Range, hits: dict,
            dtype=np.float16) -> Cells:
    """``targets.asked`` for the used coin-bars. The columns of the dropped gap patterns stay
    empty: the parent's network keeps its shape and learns nothing for them."""
    out = Cells(use, len(tg.COLUMNS), dtype)
    put = {n: k for k, n in enumerate(tg.COLUMNS)}
    for h in tg.HORIZONS:
        out.put(put[f"return_{h}"], tg.ranked(known_returns(c, use, cls, h), use))
    kind, when = exits(c, r)
    out.put(put["exit"], kind)
    for h in tg.E["after"]:
        out.put(put[f"move_{h}"], tg.ranked(tg.after_exit(c.bar.level, when, kind, h), use))
    inside = r.length > 0
    for w in tg.FORM["windows"]:
        for p, hit in hits.items():
            if p in tg.SHAPES:
                out.put(put[f"{p}_{w}"], tg.formed(hit, w))
        out.put(put[f"in_range_{w}"], np.where(inside, np.nan, tg.formed(inside, w)))
    return out


__all__ = ["Cells", "Tape", "answers", "balances", "cooled", "lagged", "walk"]
