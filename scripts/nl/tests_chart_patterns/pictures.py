"""What the networks look at: chart pictures drawn on the device, and the scaled series.

``Tape`` holds the day x stock tables as tensors. Every sample (t, i) gathers sessions up to t and
is scaled by figures of its own window, so a picture of day t cannot hold or use a later price.

The picture follows Jiang, Kelly and Xiu 2023 (from memory, not opened for this plan): three pixels
a day (open tick on the left, high-low bar in the middle, close tick on the right), a moving average
as long as the picture, drawn as a line, the vertical axis stretched to the window's lowest and
highest value, volume bars below scaled to the window's largest volume.
"""

from __future__ import annotations

import struct
import zlib
from pathlib import Path

import numpy as np
import pandas as pd
import torch

from .data import Bars, K
from .settings import CONFIG

S, H = CONFIG["sequence"], CONFIG["half_hours"]


def device() -> torch.device:
    return torch.device("mps" if torch.backends.mps.is_available() else "cpu")


def filled(x: np.ndarray) -> np.ndarray:
    return pd.DataFrame(x).ffill().to_numpy()


def rolling_mean(x: np.ndarray, n: int) -> np.ndarray:
    return pd.DataFrame(x).rolling(n, min_periods=n * 2 // 3).mean().to_numpy()


def draw(o, h, lo, c, average, volume, spec: dict) -> torch.Tensor:
    """n x 1 x rows x 3*days, ones on zeros. Inputs n x days; a day with a missing high has no bar
    and no volume; a missing average leaves a gap in the line."""
    rows, vrows, gap = spec["price_rows"], spec["volume_rows"], spec["gap"]
    n, days = c.shape
    there = torch.isfinite(h) & torch.isfinite(lo) & torch.isfinite(c)
    inf = torch.tensor(float("inf"), device=c.device)
    top = torch.maximum(torch.where(there, h, -inf).amax(1),
                        torch.where(torch.isfinite(average), average, -inf).amax(1))
    low = torch.minimum(torch.where(there, lo, inf).amin(1),
                        torch.where(torch.isfinite(average), average, inf).amin(1))
    span = torch.clamp(top - low, min=1e-12)

    def row_of(x):                                          # 0 = top row; -9: nothing to draw
        r = torch.round((top[:, None] - x) / span[:, None] * (rows - 1))
        return torch.where(torch.isfinite(r), r, torch.full_like(r, -9.0))

    grid = torch.arange(rows, device=c.device, dtype=c.dtype)[None, :, None]
    hide = torch.full_like(c, -9.0)
    r_h, r_l = (torch.where(there, row_of(x), hide)[:, None, :] for x in (h, lo))
    r_o, r_c = (torch.where(there, row_of(x), hide)[:, None, :] for x in (o, c))
    picture = torch.zeros((n, rows + gap + vrows, days, 3), device=c.device)
    picture[:, :rows, :, 1] = ((grid >= r_h) & (grid <= r_l)).to(picture.dtype)
    picture[:, :rows, :, 0] = (grid == r_o).to(picture.dtype)
    picture[:, :rows, :, 2] = (grid == r_c).to(picture.dtype)
    follow = torch.cat([average[:, 1:], average[:, -1:]], 1)
    lead = torch.cat([average[:, :1], average[:, :-1]], 1)
    for col, line in ((1, average), (2, average * 2 / 3 + follow / 3),
                      (0, average * 2 / 3 + lead / 3)):
        hit = grid == row_of(line)[:, None, :]
        picture[:, :rows, :, col] = torch.maximum(picture[:, :rows, :, col],
                                                  hit.to(picture.dtype))
    v = torch.where(there & torch.isfinite(volume), volume, torch.zeros_like(volume))
    height = torch.round(v / torch.clamp(v.amax(1, keepdim=True), min=1e-12) * vrows)
    floor = torch.arange(vrows, 0, -1, device=c.device, dtype=c.dtype)[None, :, None]
    picture[:, rows + gap:, :, 1] = (height[:, None, :] >= floor).to(picture.dtype)
    return picture.reshape(n, 1, rows + gap + vrows, days * 3)


class Tape:
    """The tables on the device. ``zones`` (a ``levels.Zones``) and ``volume_at`` (the profile)
    feed the versions with price levels; ``span``: median daily range."""

    def __init__(self, b: Bars, zones=None, volume_at=None, span=None, numbers=None, where=None,
                 balances=None, band=None, more=None):
        self.where = where or device()

        def put(x):
            return torch.as_tensor(np.asarray(x, dtype=np.float32), device=self.where)

        there = np.isfinite(b.close)
        self.c = put(np.where(there, b.close, np.nan))
        self.h, self.lo, self.o = (put(np.where(there, x, np.nan)) for x in (b.high, b.low, b.open))
        self.full = put(filled(b.close))
        self.v = put(np.where(there, b.volume, 0.0))
        self.usual = put(rolling_mean(np.where(there, b.volume, np.nan), S["usual_volume"]))
        self.averages = {p["days"]: put(rolling_mean(b.close, p["days"]))
                         for p in CONFIG["picture"].values()}
        if b.h_close is not None:
            ok = b.covered[:, :, None]
            self.half = [put(np.where(ok, x, np.nan)) for x in (b.h_high, b.h_low, b.h_close)]
            self.half_volume = put(np.where(ok, b.h_volume, 0.0))
        else:                                               # a set without minute bars
            self.half_volume = torch.zeros((*b.close.shape, K), device=self.where)
            self.half = [self.half_volume * float("nan")] * 3
        self.numbers = None if numbers is None else put(numbers)
        self.more = None if more is None else put(more)     # the numbers E0 adds
        self.span = None if span is None else put(span)
        self.zones = None
        if zones is not None:
            self.zones = [put(np.log(b.close)[:, :, None] * 0 + z) for z in (zones.low, zones.high)]
        self.volume_at = None if volume_at is None else put(volume_at)
        self.balances = None if balances is None else [put(x) for x in balances.values()]
        self.band = None if band is None else [put(x) for x in (band.top, band.bottom,
                                                                band.length)]

    def window(self, x, t, i, n):
        back = torch.arange(-n + 1, 1, device=self.where)
        return x[t[:, None] + back[None, :], i[:, None]]

    # ---------------------------------------------------------------------------- the inputs
    def picture(self, t, i, spec: dict):
        n, now = spec["days"], self.c[t, i][:, None]
        o, h, lo, c, a = (self.window(x, t, i, n) / now
                          for x in (self.o, self.h, self.lo, self.c, self.averages[n]))
        return draw(o, h, lo, c, a, self.window(self.v, t, i, n), spec)

    def _volume(self, v, usual):
        x = torch.log(v / usual)
        x = torch.where(torch.isfinite(x), x, torch.full_like(x, -S["volume_clip"]))
        return torch.clamp(x, -S["volume_clip"], S["volume_clip"])

    def daily(self, t, i, levels: bool):
        """n x channels x days: log open, high, low, close against the close of t, log volume
        against the mean of the 60 sessions to t, a mark for days with a bar."""
        n, now = S["days"], self.c[t, i][:, None]
        full = self.window(self.full, t, i, n)
        full = torch.where(torch.isfinite(full), full, now)
        there = torch.isfinite(self.window(self.c, t, i, n))
        out = []
        for x in (self.o, self.h, self.lo, self.c):
            w = self.window(x, t, i, n)
            out.append(S["price_factor"] * torch.log(torch.where(there, w, full) / now))
        out.append(self._volume(self.window(self.v, t, i, n), self.usual[t, i][:, None]))
        out.append(there.to(full.dtype))
        if levels:
            out.append(self.distance(torch.log(full), t, i))
        return torch.stack(out, 1)

    def half_hour(self, t, i, levels: bool):
        """n x channels x (13 x 10): the half-hours of the last 10 sessions: log high, low, close
        against the close of t, log volume against a thirteenth of the usual day, a mark, the
        time of day."""
        now = self.c[t, i][:, None, None]
        back = torch.arange(-H["sessions"] + 1, 1, device=self.where)
        rows = t[:, None] + back[None, :]
        parts = [x[rows, i[:, None]] for x in self.half]
        there = torch.isfinite(parts[2])
        out = [S["price_factor"] * torch.log(torch.where(there, x, now.expand_as(x)) / now)
               for x in parts]
        out.append(self._volume(self.half_volume[rows, i[:, None]],
                                self.usual[t, i][:, None, None] / K))
        out.append(there.to(now.dtype))
        clock = torch.linspace(-1, 1, K, device=self.where)
        out.append(clock.expand_as(there).to(now.dtype))
        if levels:
            price = torch.log(torch.where(there, parts[2], now.expand_as(there)))
            out.append(self.distance(price.flatten(1), t, i).reshape(there.shape))
        return torch.stack(out, 1).flatten(2)

    def engine(self, t, i):
        """(daily series with levels, the place of every close in the band frozen at t and the
        three balances; the half-hours with levels; profile, band and the plain numbers of E0)."""
        days = S["days"]
        daily = self.daily(t, i, True)
        top, bottom, length = (x[t, i] for x in self.band)
        full = self.window(self.full, t, i, days)
        width = torch.clamp(torch.log(top / bottom), min=1e-4)
        place = torch.log(full / bottom[:, None]) / width[:, None]
        place = torch.where(torch.isfinite(place), place, torch.zeros_like(place))
        more = [torch.clamp(place, -2, 3)] + [self.window(x, t, i, days) for x in self.balances]
        daily = torch.cat([daily, torch.stack(more, 1)], 1)
        w = torch.clamp(torch.nan_to_num(width / self.span[t, i]), 0, 10) / 5
        extra = torch.cat([self.profile(t, i),
                           torch.stack([length / 40, w, (length > 0).to(w.dtype)], 1),
                           self.numbers[t, i], self.more[t, i]], 1)
        return daily, self.half_hour(t, i, True), extra

    def distance(self, log_price, t, i):
        """Signed distance of each price to the nearest zone known at the close of t, in median
        daily ranges: 0 inside, clipped at 5; 5 where the stock has no zone."""
        clip = CONFIG["levels"]["clip"]
        low, high = (z[t, i][:, None, :] for z in self.zones)
        p = log_price[:, :, None]
        d = torch.where(p > high, p - high, torch.where(p < low, p - low, torch.zeros_like(p)))
        d = d / self.span[t, i][:, None, None]
        d = torch.where(torch.isfinite(d), d, torch.full_like(d, clip))
        k = d.abs().argmin(dim=2, keepdim=True)
        return torch.clamp(torch.gather(d, 2, k)[:, :, 0], -clip, clip)

    def profile(self, t, i):
        x = self.volume_at[t, i]
        return torch.where(torch.isfinite(x), x, torch.zeros_like(x)) * x.shape[1]


def write_png(path: Path, grey: np.ndarray, scale: int = 4) -> None:
    """A grey picture (0 to 1, 1 = ink) as PNG; no plotting library is installed."""
    x = np.kron(np.clip(1 - grey, 0, 1), np.ones((scale, scale)))
    x = (x * 255).astype(np.uint8)
    raw = b"".join(b"\0" + r.tobytes() for r in x)

    def part(kind, body):
        return (struct.pack(">I", len(body)) + kind + body
                + struct.pack(">I", zlib.crc32(kind + body)))
    head = struct.pack(">IIBBBBB", x.shape[1], x.shape[0], 8, 0, 0, 0, 0)
    path.write_bytes(b"\x89PNG\r\n\x1a\n" + part(b"IHDR", head)
                     + part(b"IDAT", zlib.compress(raw)) + part(b"IEND", b""))
