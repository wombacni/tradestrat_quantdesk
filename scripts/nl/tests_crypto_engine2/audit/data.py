"""The audit's folder, names and the tables of one bar size."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import numpy as np
import pandas as pd

STORE = Path(os.environ.get("QUANTDESK_STORE", "data/store"))
FOLDER = STORE / "nl_results" / "crypto_engine2" / "audit"
WARM, LAST = pd.Timestamp("2019-03-01"), pd.Timestamp("2025-01-01")     # end of the last bar
HOURS = {"h4": 4, "d1": 24}
CLASSES = ("large", "middle", "small")
SEED = 20261227

BANDS = ("rectangle", "symmetrical_triangle", "falling_wedge", "rising_wedge", "channel_down",
         "channel_up")
LOWS = ("double_bottom", "double_top", "triple_bottom", "triple_top", "inverse_head_shoulders",
        "head_shoulders")
FLAGS = ("flag", "bear_flag", "pennant")
# shapes that need many bars: judged by eye one by one
CHART = ("base", *FLAGS, "cup", "rounding_bottom", "triangle", "descending_triangle", *LOWS, *BANDS)
CANDLES = ("hammer", "shooting_star", "engulfing", "bearish_engulfing", "morning_star",
           "evening_star", "three_soldiers", "selling_climax", "buying_climax", "quiet_surge")
NEUTRAL = ("doji", "inside_bar", "outside_bar", "narrow_seven")
SHAPES = (*CHART, *CANDLES, *NEUTRAL)
LEVELS = ("break", "break_down", "rejection", "bounce", "leave_zone", "air_above")
# the bullish rule read on the inverted chart
TWIN = {"head_shoulders": "inverse_head_shoulders", "double_top": "double_bottom",
        "triple_top": "triple_bottom", "descending_triangle": "triangle", "bear_flag": "flag",
        "rising_wedge": "falling_wedge", "channel_up": "channel_down",
        "evening_star": "morning_star", "shooting_star": "hammer",
        "bearish_engulfing": "engulfing", "buying_climax": "selling_climax",
        "break_down": "break", "rejection": "bounce"}


def cooled(hit: np.ndarray, quiet: int = 10) -> np.ndarray:
    """The run's rule: silent for ten bars after a counted signal of the same coin."""
    out, last = np.zeros(hit.shape, dtype=bool), np.full(hit.shape[1], -quiet - 1)
    for t in np.flatnonzero(hit.any(axis=1)):
        ok = hit[t] & (t - last > quiet)
        out[t], last[ok] = ok, t
    return out


@dataclass
class Panel:
    size: str
    kind: str = ""                      # "shuffled": the same bars in random order
    _kept: dict = field(default_factory=dict)

    @property
    def folder(self) -> Path:
        return FOLDER / "inputs" / (f"{self.size}_{self.kind}" if self.kind else self.size)

    def get(self, name: str) -> np.ndarray:
        if name not in self._kept:
            self._kept[name] = np.load(self.folder / f"{name}.npy")
        return self._kept[name]

    @cached_property
    def world(self) -> dict:
        d = np.load(self.folder / "world.npz")
        return {k: d[k] for k in d.files}

    @cached_property
    def days(self) -> pd.DatetimeIndex:
        n = len(self.get("use"))
        return WARM + pd.to_timedelta(HOURS[self.size] * np.arange(1, n + 1), "h")

    @cached_property
    def year(self) -> np.ndarray:
        """Year of a bar by its beginning: the last bar of a year ends at midnight."""
        return (self.days - pd.Timedelta(hours=1)).year.to_numpy()

    def hit(self, name: str) -> np.ndarray:
        with np.load(self.folder / "hits.npz") as d:
            return d[name]

    def events(self, name: str) -> np.ndarray:
        """The signals that counted in the run."""
        use = self.get("use")
        if name in ("break", "break_down", "leave_zone", "air_above"):
            use = use & ~self.get("no_btc")
        return cooled(self.hit(name) & use)

    @cached_property
    def forecasts(self) -> tuple[np.ndarray, np.ndarray, np.ndarray, list]:
        d = np.load(self.folder / "forecasts.npz")
        return d["t"], d["i"], d["p"], d["names"].tolist()

    def forecast(self, name: str) -> np.ndarray:
        """Dense table of one output; ``<pattern>_10``: fires within ten bars. NaN before 2022."""
        t, i, p, names = self.forecasts
        out = np.full(self.get("use").shape, np.nan, dtype=np.float32)
        out[t, i] = p[:, names.index(name)]
        return out

    @cached_property
    def logs(self) -> tuple[np.ndarray, ...]:
        """open, high, low, close as logarithms."""
        with np.errstate(invalid="ignore", divide="ignore"):
            return tuple(np.log(self.get(k).astype(float)) for k in ("open", "high", "low",
                                                                      "close"))

    def coin(self, i: int) -> str:
        parts = str(self.world["names"][i]).split("/")
        return parts[0] if len(parts) < 3 or parts[2] == "0" else f"{parts[0]}-{parts[2]}"
