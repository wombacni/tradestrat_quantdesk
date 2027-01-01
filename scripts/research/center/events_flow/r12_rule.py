# ruff: noqa: E501
"""events_flow-r12: the score of the rule, "a coin that rose without its circle falls back, one that lags its circle does not".

For each window the coin's own move (freed of mean and beta, cut at 5 x 1.48 x the middle size) and its circle's rises (mean of the
OTHER coins' own moves above zero, weighted by the tie) become places on a bell curve; score = circle less own. With several ties
the circle's place is the mean over the ties the coin has; with several windows the score is the mean over the windows there are.
The book is r12_second.book."""
import sys
from functools import cache
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_maps as maps  # noqa: E402
import r12_second as second  # noqa: E402

HOUR, DAY = second.HOUR, second.DAY


@cache
def weights(last: pd.Timestamp, kind: str) -> pd.DataFrame:
    w = maps.maps(last)[kind].clip(lower=0)
    v = (w**2 if kind == "price" else w).to_numpy(copy=True)
    np.fill_diagonal(v, 0)
    return pd.DataFrame(v, w.index, w.columns)


def moments(door, mapped: bool = True) -> list[tuple]:
    """(t, last, names); a coin needs a bar at t and 24 hours before."""
    here = door.hours("close").notna()
    listed, out = door.listed(), []
    for t in here.index[here.index.hour.isin(second.CLOCK)]:
        last = second.last_of(t)
        day = (t - second.SEC).normalize() - DAY
        if last < second.FIRST_MAP or t - DAY not in here.index or day not in listed.index:
            continue
        row = listed.loc[day]
        names = weights(last, "price").index.intersection(row.index[row])
        if mapped:
            names = weights(last, "owners").index.intersection(names)
        names = names[(here.loc[t, names] & here.loc[t - DAY, names]).to_numpy()]
        if len(names) >= second.LEAST:
            out.append((t, last, list(names)))
    return out


def mean_of(rows: list[np.ndarray]) -> np.ndarray:
    """Mean over what there is, coin by coin."""
    g = np.array(rows)
    n = np.isfinite(g).sum(axis=0)
    return np.where(n > 0, np.nansum(g, axis=0) / np.maximum(n, 1), np.nan)


def circle_place(w: np.ndarray, moves: np.ndarray) -> np.ndarray:
    total = w.sum(axis=1)
    ok = total > 0
    out = np.full(len(moves), np.nan)
    if ok.sum() > 1:
        out[ok] = second.place((w[ok] @ moves) / total[ok])
    return out


def scores(door, ties=("owners",), windows=(24,), mapped=True, parts=("circle", "own"), rises=True, lot=None, older=0, when=None) -> dict:
    close = door.hours("close")
    at, row = {n: k for k, n in enumerate(close.columns)}, {t: k for k, t in enumerate(close.index)}
    px, out = close.to_numpy(), {}
    for t, last, names in when or moments(door, mapped):
        src = last - pd.Timedelta(days=older)
        if src < second.FIRST_MAP:
            continue
        j = [at[n] for n in names]
        beta = door.beta(last).reindex(names).to_numpy()
        W = []
        for k in ties:
            w = weights(src, k)
            w = w if lot is None else second.swap(w, last, lot)
            W.append(w.reindex(index=names, columns=names).fillna(0).to_numpy())
        tied = np.any([w.sum(axis=1) > 0 for w in W], axis=0)
        got = []
        for h in windows:
            s = t - h * HOUR
            if s not in row:
                continue
            move = np.log(px[row[t], j] / px[row[s], j])
            ok = np.isfinite(move) & tied
            if ok.sum() < second.LEAST:
                continue
            own = second.own_move(move[ok], beta[ok], False)
            v = np.full(len(names), np.nan)
            v[ok] = -second.place(own) if "own" in parts else 0.0
            if "circle" in parts:
                v[ok] += mean_of([circle_place(w[np.ix_(ok, ok)], np.maximum(own, 0) if rises else own) for w in W])
            got.append(v)
        if got:
            v = mean_of(got)
            ok = np.isfinite(v)
            if ok.sum() >= second.LEAST:
                out[t] = pd.Series(v[ok], np.array(names)[ok])
    return out
