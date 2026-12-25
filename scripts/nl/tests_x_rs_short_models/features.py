"""One row per event day and eligible stock: what the models read, and the outcomes.

Everything a model reads on row t is known at the close of t. The lines, blocks, volatility and
outcomes are the parent's own tables (``evaluate.prepare``); nothing is computed a second way.
Values become ranks within the day (-1 to 1), a missing value is 0 with a flag beside it.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy.stats import rankdata
from tests_x_rs_short_map import evaluate as ev
from tests_x_rs_short_map import measures as ms
from tests_x_rs_short_map.data import K, Panel

from .settings import CONFIG, PARENT

F, S = CONFIG["features"], CONFIG["sequence"]
WINDOWS = PARENT["lines"]["windows"]
BLOCK_WINDOWS = PARENT["blocks"]["windows"]
BLOCKS = list(PARENT["blocks"]["expected"])
YES_NO = ("news", "strong_sector")
HORIZONS = tuple(CONFIG["horizons"].values())
TOKEN = 2 * K + 2                       # returns, volume shares, the night before, "measured"


def names() -> tuple[list[str], list[str]]:
    """(ranked features, features with a flag "not measurable")."""
    ranked = [f"{k}_{w}" for w in WINDOWS for k in ("own", "xs", "sm")]
    ranked += [f"{k}_{w}" for w in BLOCK_WINDOWS for k in BLOCKS] + ["vol", "liquidity", "high"]
    flags = ["xs_21", "high"] + [f"{k}_{w}" for w in BLOCK_WINDOWS
                                 for k in ("one_jump", "traded", "steady_h")]
    return ranked, flags


@dataclass
class Sample:
    """Rows in order of day, then stock. ``row``: session of the signal. ``x``: ranks, flags and
    one column per sector; ``sector`` the code itself (trees). ``half``: rows x sessions x TOKEN,
    ``daily``: rows x days. ``f``, ``e1``, ``e_vol``: per horizon the parent's readings; ``y``:
    the day's rank of f. ``vol``: rank of own volatility, ``fifth`` its fifth."""

    row: np.ndarray
    stock: np.ndarray
    x: np.ndarray
    columns: list
    sector: np.ndarray
    half: np.ndarray
    daily: np.ndarray
    f: dict
    e1: dict
    e_vol: dict
    y: dict
    vol: np.ndarray
    fifth: np.ndarray
    third: np.ndarray
    simple: dict                  # the two one-number rules
    noise: np.ndarray             # orders equal forecasts
    days: pd.DatetimeIndex
    stocks: int

    def __len__(self) -> int:
        return len(self.row)


def day_parts(row: np.ndarray) -> list[np.ndarray]:
    """Positions of each day's rows; ``row`` in ascending order."""
    return np.split(np.arange(len(row)), np.flatnonzero(np.diff(row)) + 1) if len(row) else []


def day_rank(value: np.ndarray, row: np.ndarray, missing: float = 0.0) -> np.ndarray:
    """Rank within the day to -1..1, ties shared; ``missing`` where the value is not finite."""
    out = np.full(len(value), missing, dtype=np.float32)
    for part in day_parts(row):
        own = part[np.isfinite(value[part])]
        if len(own) > 1:
            out[own] = 2 * (rankdata(value[own]) - 0.5) / len(own) - 1
    return out


def scaled(x: np.ndarray, by: np.ndarray) -> np.ndarray:
    with np.errstate(invalid="ignore", divide="ignore"):
        out = np.where(by > 0, x / by, np.nan)
    return np.clip(np.nan_to_num(out, nan=0.0, posinf=0.0, neginf=0.0), -S["cut"], S["cut"])


def sequences(panel: Panel, b: ms.Base, t: np.ndarray, i: np.ndarray):
    """(half-hours: rows x sessions x TOKEN, daily: rows x days), oldest first. Returns are divided
    by the stock's own volatility at t, so the network sees the shape and not the size."""
    n, d = S["sessions"], S["daily"]
    half = np.zeros((len(t), n, TOKEN), dtype=np.float16)
    daily = np.zeros((len(t), d), dtype=np.float16)
    low_out = "lowest third" in panel.notes             # the parent: too few minute bars there
    for lo in range(0, len(t), 20000):
        p = slice(lo, lo + 20000)
        tt, ii = t[p, None], i[p, None]
        vol = b.vol[t[p], i[p]]
        at = tt - np.arange(d)[::-1][None, :]
        daily[p] = scaled(np.where(at >= 0, b.rel[np.maximum(at, 0), ii], np.nan), vol[:, None])
        if b.hrel is None:
            continue
        at = np.maximum(tt - np.arange(n)[::-1][None, :], 0)
        seen = (b.covered[at, ii] & panel.eligible[at, ii]).astype(float)
        if low_out:
            seen[panel.third[t[p], i[p]] == 0] = 0.0
        volume = panel.hv[at, ii].astype(float)
        with np.errstate(invalid="ignore", divide="ignore"):
            share = volume / volume.sum(axis=2, keepdims=True) * K - 1
        token = np.concatenate([
            scaled(b.hrel[at, ii], vol[:, None, None] / np.sqrt(K)),
            np.clip(np.nan_to_num(share), -S["cut"], S["cut"]),
            scaled(b.nrel[at, ii], vol[:, None])[:, :, None], np.ones((*at.shape, 1))], axis=2)
        half[p] = token * seen[:, :, None]
    return half, daily


def build(panel: Panel, prepared: ev.Prepared | None = None) -> Sample:
    p = ev.prepare(panel) if prepared is None else prepared
    rows = p.days
    t, i = np.nonzero(panel.eligible[rows])
    t = rows[t]
    b, h = p.base, F["high"]
    raw = {f"{k}_{w}": getattr(p.lines[w], k)[t, i] for w in WINDOWS for k in ("own", "xs", "sm")}
    for w in BLOCK_WINDOWS:
        for k in BLOCKS:
            table = p.blocks[w].get(k)                  # minute blocks: absent without bars
            raw[f"{k}_{w}"] = np.full(len(t), np.nan) if table is None else table[t, i]
    top = pd.DataFrame(panel.close).rolling(h["sessions"], min_periods=h["least"]).max().to_numpy()
    usual = PARENT["floor"]
    middle = pd.DataFrame(panel.dollars).rolling(usual["sessions"],
                                                 min_periods=usual["least"]).median().to_numpy()
    with np.errstate(invalid="ignore", divide="ignore"):
        raw["high"] = (panel.close / top - 1)[t, i]
        raw["liquidity"] = np.log(middle)[t, i]
    raw["vol"] = b.vol[t, i]
    ranked, flags = names()
    sector = panel.sector[t, i]
    codes = np.arange(max(int(panel.sector.max()) + 1, 1))
    x = np.column_stack(
        [np.nan_to_num(2 * raw[k] - 1) if k.rsplit("_", 1)[0] in YES_NO else day_rank(raw[k], t)
         for k in ranked]
        + [~np.isfinite(raw[k]) for k in flags] + [sector == c for c in codes]).astype(np.float32)
    columns = ranked + [f"no_{k}" for k in flags] + [f"sector_{c}" for c in codes]
    half, daily = sequences(panel, b, t, i)
    out = {k: {z: p.readings[k, 0, z][t, i] for z in HORIZONS} for k in ("f", "e1", "e_vol")}
    y = {z: day_rank(out["f"][z], t, np.nan) for z in HORIZONS}
    simple = {"reversal": -np.nan_to_num(day_rank(raw[f"own_{F['simple']}"], t)),
              "lead": day_rank(raw[f"xs_{F['simple']}"], t)}
    fifth = ms.groups_of(b.vol, panel.eligible, PARENT["volatility"]["groups"])[t, i]
    # one number per day and stock, whatever other days or stocks the sample holds
    noise = np.random.default_rng(CONFIG["seed"]).random(panel.close.shape)[t, i]
    return Sample(t, i, x, columns, sector, half, daily, out["f"], out["e1"], out["e_vol"], y,
                  day_rank(raw["vol"], t), fifth, panel.third[t, i], simple, noise, panel.days,
                  len(panel.names))
