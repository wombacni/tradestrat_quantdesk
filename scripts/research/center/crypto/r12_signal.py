# ruff: noqa: E402, E501
"""crypto-r12: in whose hours was last week's gain made? The signal, as the round page fixes it.

Everything here is known at 00:00 UTC of its day; no function looks at a later hour. Tables: the
desk's perpetuals to 31 December 2024, holes of 2022 filled from spot (models/r10_coins.load_hours).
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
sys.path[:0] = [str(ROOT / "scripts/research/neutral"), str(ROOT / "scripts/research/center/models")]
import crypto_signals as eight

PANEL = Path(os.environ.get("QUANTDESK_STORE", "")) / "nl_results/center/crypto/r12/panel"
LEAST_USD, LEAST_DAYS, LEAST_HOURS, WEEK, CUT = 5e6, 60, 160, 168, 5.0
OPEN, LONG = 9, 8  # America: eight hours from 9:00 in New York


def new_york(hours: pd.DatetimeIndex) -> np.ndarray:
    return hours.tz_localize("UTC").tz_convert("America/New_York").hour.to_numpy()


def window(hours: pd.DatetimeIndex, start: int = OPEN) -> np.ndarray:
    """True for the eight hours from `start` o'clock in New York."""
    return (new_york(hours) - start) % 24 < LONG


def week_sums(x: np.ndarray) -> np.ndarray:
    """Coins x hours -> sum of the 168 hours before each midnight; column d is the midnight that
    begins day d. NaN in the first week."""
    c = np.concatenate([np.zeros((len(x), 1)), np.cumsum(x, axis=1)], axis=1)[:, ::24]
    out = np.full(c.shape, np.nan)
    out[:, 7:] = c[:, 7:] - c[:, :-7]
    return out


def hourly(close: np.ndarray) -> np.ndarray:
    """Log gain of each hour; an hour without a trade gains nothing."""
    p = pd.DataFrame(np.log(close).T).ffill().to_numpy().T
    return np.nan_to_num(np.diff(p, axis=1, prepend=np.nan))


def left_over(a, w, beta, sd) -> np.ndarray:
    """What is left of A, one day's coins: A on one, beta and W, in units of the coin's weekly swing."""
    s = sd * 7**0.5
    y, x = np.clip(a / s, -CUT, CUT), np.clip(w / s, -CUT, CUT)
    m = np.column_stack([1 / s, beta / s, x])
    m /= m.std(axis=0)
    return y - m @ np.linalg.lstsq(m, y, rcond=None)[0]


def by_day(a, w, beta, sd, ok) -> np.ndarray:
    """Days x coins; NaN where the coin has no reading. Fewer than 25 coins: no reading at all."""
    out = np.full(a.shape, np.nan)
    good = ok & np.isfinite(a) & np.isfinite(w) & np.isfinite(beta) & np.isfinite(sd) & (sd > 0)
    for d in np.flatnonzero(good.sum(axis=1) >= 25):
        g = good[d]
        out[d, g] = left_over(a[d, g], w[d, g], beta[d, g], sd[d, g])
    return out


class World:
    """Days x coins, every table on the midnights from 2 January 2020 on."""

    def __init__(self, hours, close, quote, panel: dict):
        self.P = panel
        days = panel["close"].index
        cut = slice(1, 1 + len(days))  # week_sums has the first midnight of the table in front
        eight.U.update(top=10**6, least_usd_day=LEAST_USD, least_days=LEAST_DAYS)
        self.known, self.old_ok, vol, beta, _ = eight.signals(panel)
        self.days, self.coins = days, panel["close"].columns
        self.hours, self.gain, self.quote = hours, hourly(close), np.nan_to_num(quote)
        self.cut = cut
        self.sd, self.beta = vol.to_numpy(), beta.to_numpy()
        self.whole = self.week(self.gain)
        self.traded = self.week(np.isfinite(close).astype(float))
        self.ok = self.old_ok.to_numpy() & (self.traded >= LEAST_HOURS)

    def week(self, x) -> np.ndarray:
        return week_sums(x).T[self.cut]

    def signal(self, start: int = OPEN) -> np.ndarray:
        a = self.week(self.gain * window(self.hours, start))
        return by_day(a, self.whole, self.beta, self.sd, self.ok)

    def share(self, start: int = OPEN) -> np.ndarray:
        """Log of the share of a week's dollars traded in the window."""
        part = self.week(self.quote * window(self.hours, start))
        with np.errstate(divide="ignore", invalid="ignore"):
            return np.log(part / self.week(self.quote))


def load() -> World:
    import r10_coins

    h, _ = r10_coins.load_hours()
    panel = eight.load(PANEL, "2025-01-01")  # the last midnight ends 31 December 2024
    coins = pd.read_csv(PANEL.parents[3] / "crypto_base/dev/coins.csv").query("market == 'um'")
    assert (coins.symbol.to_numpy(str) == h.symbol).all()
    panel = {k: v.reindex(columns=coins.coin) for k, v in panel.items()}
    return World(h.hours, h.close, h.quote, panel)
