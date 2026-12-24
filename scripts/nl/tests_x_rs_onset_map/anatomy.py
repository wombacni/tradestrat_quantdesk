"""Winner anatomy, the backward view (plan, section 8). It describes the past with hindsight."""

from __future__ import annotations

import numpy as np
import pandas as pd

from .core import ACCELERATIONS, CONDITIONS, CONFIG

SPEC = CONFIG["winners"]
QUARTILES = (25, 50, 75)


def runs(study) -> pd.DataFrame:
    """One row per stock and calendar year: winner or not, start, half-way and peak rows, gain."""
    f, rows = study.f, []
    x, level, spy = f.x["M"], f.level, f.data.spy
    for year in range(CONFIG["first_year"], CONFIG["last_year"] + 1):
        inside = np.flatnonzero(f.year == year)
        before = np.flatnonzero(f.year == year - 1)
        if not len(inside) or not len(before) or inside[-1] < before[-1] + 200:
            continue
        d0, d1 = before[-1], inside[-1]
        cols = np.flatnonzero(f.eligible[d0] & f.has[d1])
        if not len(cols):
            continue
        gain = level[d1, cols] / level[d0, cols] - spy[d1] / spy[d0]
        k = int(np.ceil(SPEC["share"] * len(cols) - 1e-9))
        best = set(cols[np.argsort(-gain, kind="stable")[:k]].tolist())
        for j, g in zip(cols, gain, strict=True):
            peak = d0 + int(np.argmax(x[d0:d1 + 1, j]))
            low = max(d0 - SPEC["before"], f.first[j])
            start = low + int(np.argmin(x[low:peak + 1, j]))
            run = x[peak, j] - x[start, j]
            if run <= 0:
                half = peak
            else:
                half = start + int(np.argmax(x[start:peak + 1, j] >= x[start, j] + run / 2))
            rows.append((year, j, j in best, g, start, half, peak, run))
    return pd.DataFrame(rows, columns=["year", "i", "winner", "gain", "start", "half", "peak",
                                       "run"])


def paths(study, table: pd.DataFrame) -> pd.DataFrame:
    """Quartiles of both lines from 252 sessions before the start to 252 after, in units of one
    month of the stock's own noise at the start."""
    f, out = study.f, []
    k = np.arange(-SPEC["path"], SPEC["path"] + 1)
    for winner, part in table.groupby("winner"):
        start, i = part["start"].to_numpy(), part["i"].to_numpy()
        rows = start[:, None] + k[None, :]
        good = (rows >= f.first[i][:, None]) & (rows <= f.last[i][:, None])
        rows = np.clip(rows, 0, len(f.year) - 1)
        for leg in ("M", "S"):
            unit = f.s[leg][start, i][:, None] * np.sqrt(21)
            y = np.where(good, (f.x[leg][rows, i[:, None]] - f.x[leg][start, i][:, None]) / unit,
                         np.nan)
            q = np.nanpercentile(y, QUARTILES, axis=0)
            for j, name in enumerate(QUARTILES):
                out.append(pd.DataFrame({"winner": winner, "line": leg, "quartile": name,
                                         "session": k, "value": q[j]}))
    return pd.concat(out, ignore_index=True) if out else pd.DataFrame()


def firsts(study, table: pd.DataFrame) -> pd.DataFrame:
    """Per onset cell and condition: the first firing between start and peak."""
    f, x, rows = study.f, study.f.x["M"], []
    shape = f.eligible.shape
    masks = []
    for cell in study.cells:
        if cell.block in "ABCDT":
            mask = np.zeros(shape, dtype=bool)
            mask[cell.t, cell.i] = True
            masks.append((cell.name, "onset", mask))
    masks += [(name, "condition", f.conditions[name]) for name in CONDITIONS + ACCELERATIONS]
    # the next firing at or after each row, so that one lookup per run is enough
    n = shape[0]
    start, half = table["start"].to_numpy(), table["half"].to_numpy()
    peak, i = table["peak"].to_numpy(), table["i"].to_numpy()
    run, winner = table["run"].to_numpy(), table["winner"].to_numpy(dtype=bool)
    for name, what, mask in masks:
        at = np.where(mask, np.arange(n)[:, None], n)
        following = np.minimum.accumulate(at[::-1], axis=0)[::-1][start, i]
        count = np.vstack([np.zeros((1, shape[1])), np.cumsum(mask, axis=0)])
        true_days = (count[peak + 1, i] - count[start, i]) / (peak - start + 1)
        fired = following <= peak
        early = following <= half
        fill = np.minimum(following + 1, f.last[i])
        with np.errstate(invalid="ignore", divide="ignore"):
            ahead = np.where(fired, (x[peak, i] - x[np.minimum(fill, n - 1), i]) / run, np.nan)
        for label, own in (("winner", winner), ("other", ~winner)):
            hit = own & fired
            row = {"what": what, "name": name, "stocks": label, "runs": int(own.sum()),
                   "recall_before_half": float(early[own].mean()) if own.any() else np.nan,
                   "fired_before_peak": float(fired[own].mean()) if own.any() else np.nan,
                   "share_of_days_true": float(true_days[own].mean()) if own.any() else np.nan}
            if hit.any():
                q = np.percentile(ahead[hit][np.isfinite(ahead[hit])], QUARTILES) \
                    if np.isfinite(ahead[hit]).any() else [np.nan] * 3
                row |= {"sessions_after_start": float(np.median((following - start)[hit])),
                        "sessions_before_half": float(np.median((half - following)[hit])),
                        "run_ahead_q1": float(q[0]), "run_ahead_median": float(q[1]),
                        "run_ahead_q3": float(q[2])}
            rows.append(row)
    return pd.DataFrame(rows)


def tables(study) -> dict:
    table = runs(study)
    if not len(table):
        return {}
    shown = table.assign(ticker=[study.f.data.names[i] for i in table["i"]])
    return {"winner_runs": shown[shown["winner"]], "winner_paths": paths(study, table),
            "winner_firsts": firsts(study, table)}
