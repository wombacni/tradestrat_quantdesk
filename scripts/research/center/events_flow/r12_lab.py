# ruff: noqa: E501, E741
"""events_flow-r12: the bench of the workshop. One tie along one ladder of times, in one set of coins, under one condition = one look.

At every moment t each listed coin gets a score: what its ties did in the window that just ended, each tie's move freed
of the market (mean and beta over the coins of the set), weighted by the map known eight days before the week began. The
next moves, step by step, are regressed on the score across coins, the coin's own move in the window and its beta beside
it. Figures are basis points for a score one width above the mean; the spread between the highest and the lowest fifth
is about 2.8 times that. Errors by calendar week, neighbouring weeks allowed to hang together. The first hour is shown,
never summed: the last price stands in the past and in the next move.

`bars` is a table of hourly closes: r12_door.hours() or invented ones (r12_invented.py). This module opens nothing."""
from dataclasses import dataclass
from functools import cache

import numpy as np
import pandas as pd
import r12_door as door
import r12_maps as maps
from scipy.special import ndtri

HOUR, DAY = pd.Timedelta(hours=1), pd.Timedelta(days=1)
BANDS = {  # window of the move (hours), steps (hours after the moment), how often a moment, weeks that hang together
    "hours": (1, [0, 1, 2, 3, 4, 6, 8, 12, 18, 24], 1, 1),
    "days": (24, [0, 1, 24, 48, 72, 96, 120, 144, 168], 6, 2),
    "weeks": (168, [0, 1, 24, 168, 336, 504, 672], 24, 5),
}
LEAST = 20


def rows_to_one(w: np.ndarray) -> np.ndarray:
    s = w.sum(axis=1, keepdims=True)
    return np.divide(w, s, out=np.zeros_like(w), where=s > 0)


@cache
def ties(last: pd.Timestamp) -> dict[str, pd.DataFrame]:
    """Weights of the other coins; a coin without a tie has an empty row. Like movement counts by its square."""
    out = {}
    for k, v in maps.maps(last).items():
        w = np.maximum(v.to_numpy(), 0) ** (2 if k == "price" else 1)
        np.fill_diagonal(w, 0)
        out[k] = pd.DataFrame(w, v.index, v.columns)
    return out


def twin(w: np.ndarray, names: list[str], size: np.ndarray, seed: int) -> np.ndarray:
    """The same map with names exchanged by lot within thirds of size; a coin keeps its lots as long as the map lasts."""
    import zlib
    k = lambda s: np.array([zlib.crc32(f"{seed}{s}{n}".encode()) for n in names])  # noqa: E731
    k1, k2 = k("a"), k("b")
    third = (pd.Series(size).rank(method="first", pct=True).to_numpy() * 2.999).astype(int)
    p = np.arange(len(names))
    for a in range(3):
        g = np.flatnonzero(third == a)
        p[g[np.argsort(k1[g])]] = g[np.argsort(k2[g])]
    return w[np.ix_(p, p)]


def known_before(t: pd.Timestamp) -> pd.Timestamp:
    day = (t - HOUR).normalize()
    return day - pd.Timedelta(days=int(day.dayofweek)) - 8 * DAY


def score(x: np.ndarray) -> np.ndarray:
    """Ranks as a bell curve, equal values share the place; column by column."""
    r = pd.DataFrame(x).rank()
    return ndtri(((r - .5) / r.notna().sum()).to_numpy())


@dataclass
class Table:
    """One row a moment: slopes (score x step) in basis points."""
    t: pd.DatetimeIndex
    b: np.ndarray
    names: list
    steps: list
    n: np.ndarray
    hang: int

    def weekly(self, x: np.ndarray) -> tuple[float, float]:
        """Mean and error from weekly means, `hang` neighbours counted."""
        w = pd.Series(x, self.t).dropna()
        g = w.groupby(w.index.to_period("W-SUN"))
        m = g.mean()[g.size() >= .25 * g.size().max()]
        e = (m - m.mean()).reindex(pd.period_range(m.index.min(), m.index.max(), freq="W-SUN")).fillna(0).to_numpy()
        v = e @ e
        for h in range(1, self.hang + 1):
            v += 2 * (1 - h / (self.hang + 1)) * (e[h:] @ e[:-h])
        return float(m.mean()), float(np.sqrt(max(v, 1e-12)) / len(m))

    def total(self, j: int) -> np.ndarray:
        return self.b[:, j, 1:].sum(axis=1)

    def quarters(self, j: int) -> pd.Series:
        s = pd.Series(self.total(j), self.t).dropna()
        return s.groupby((s.index - HOUR).to_period("Q")).mean().round(1)

    def show(self, title: str) -> None:
        rows = []
        for j, nm in enumerate(self.names):
            row = {"tie": nm if isinstance(nm, str) else f"{nm[0]}, {nm[1].__name__}"}
            for s in range(len(self.steps) - 1):
                m, e = self.weekly(self.b[:, j, s])
                row[f"{self.steps[s]}-{self.steps[s + 1]}h"] = f"{m:.1f} ({m / e:.1f})"
            m, e = self.weekly(self.total(j))
            rows.append(row | {"from hour 1 on": f"{m:.1f} ({m / e:.1f})"} | {str(q): v for q, v in self.quarters(j).items()})
        days = (self.t - HOUR).normalize().nunique()
        print(f"\n{title} | {days} days, {len(self.t)} moments, {self.n.mean():.0f} coins; bp for a score one width high (t)\n{pd.DataFrame(rows).to_string(index=False)}", flush=True)


def run(bars: pd.DataFrame, band: str, kinds: list[str], only_mapped: bool = True, joint: bool = False, same: bool = False, lot: int | None = None, window: int | None = None, keep=None, source=None, when=None, also=None) -> Table:
    """kinds: alone one after the other, or all at once (joint); (tie, turn) uses turn(u, names, t) as the ties' moves. only_mapped: coins on the owners' map.
    same: the move of the SAME window is explained (link 2). lot: seed of a shuffled twin.
    keep(t, names) -> mask of the coins judged; source(u, names, t) -> the ties' moves as used (falls only, large coins only);
    when(t) -> whether the moment counts; also(t, names) -> further columns held equal."""
    w, steps, every, hang = BANDS[band]
    w = window or w
    steps = [0, 1] if same else steps
    full = pd.date_range(bars.index.min(), bars.index.max(), freq="h")
    P = np.log(bars.reindex(full).to_numpy(float))
    col = {c: i for i, c in enumerate(bars.columns)}
    listed, usual = door.listed(), door.usual()
    out_t, out_b, out_n = [], [], []
    at = np.arange(w, len(full) - 1)
    at = at[(full.hour.to_numpy()[at] % every) == 0]
    there = np.isfinite(P).sum(axis=1) >= LEAST
    for i in at[there[at] & there[at - w]]:
        t = full[i]
        last = known_before(t)
        if last < pd.Timestamp("2021-01-25") or (when is not None and not when(t)):
            continue
        W, day = ties(last), (t - HOUR).normalize() - DAY
        ok = listed.loc[day] if day in listed.index else None
        if ok is None:
            continue
        names = [c for c in (W["owners"] if only_mapped else W["price"]).index if c in W["price"].index and c in col and ok.get(c, False) and np.isfinite(P[i, col[c]]) and np.isfinite(P[i - w, col[c]])]
        if len(names) < LEAST:
            continue
        c = np.array([col[x] for x in names])
        r = P[i, c] - P[i - w, c]
        b = door.beta(last).reindex(names).to_numpy()
        q, _ = np.linalg.qr(np.column_stack([np.ones(len(c)), b]))
        u = r - q @ (q.T @ r)
        edge = 5 * 1.48 * np.median(np.abs(u))
        u = np.clip(u, -edge, edge)
        src = u if source is None else source(u, names, t)
        S = np.full((len(c), len(kinds)), np.nan)
        for j, k in enumerate(kinds):
            k, turn = k if isinstance(k, tuple) else (k, None)
            M = W[k].reindex(index=names, columns=names).fillna(0).to_numpy()
            if lot is not None:
                M = twin(M, names, usual.loc[day].reindex(names).to_numpy(), lot)
            has = M.sum(axis=1) > 0
            S[has, j] = (rows_to_one(M) @ (src if turn is None else turn(src, names, t)))[has]
        m = np.ones(len(c), bool) if keep is None else keep(t, names)
        if m.sum() < LEAST:
            continue
        if same:
            Y = r[m][:, None]
        else:
            ends = [i + s for s in steps]
            Y = np.column_stack([P[ends[s + 1], c] - P[ends[s], c] if ends[s + 1] < len(full) else np.full(len(c), np.nan) for s in range(len(steps) - 1)])[m]
        good = np.isfinite(Y).sum(axis=0) >= LEAST
        Y = np.where(np.isfinite(Y), Y, np.where(good, np.nansum(Y, axis=0) / np.maximum(np.isfinite(Y).sum(axis=0), 1), 0))
        held = [np.ones(m.sum()), b[m]] + ([] if same else [score(r[m][:, None])[:, 0]])
        if also is not None:
            held += list(also(t, names)[m].T)
        Z = np.nan_to_num(score(S[m]))
        row = np.full((len(kinds), Y.shape[1]), np.nan)
        for g in ([list(range(len(kinds)))] if joint else [[j] for j in range(len(kinds))]):
            row[g] = np.linalg.lstsq(np.column_stack([*held, Z[:, g]]), Y, rcond=None)[0][len(held):]
        row[:, ~good] = np.nan
        out_t.append(t)
        out_b.append(row * 1e4)
        out_n.append(m.sum())
    b = np.array(out_b)
    return Table(pd.DatetimeIndex(out_t), np.concatenate([np.zeros_like(b), b], axis=2) if same else b, list(kinds), [0, 0, w] if same else steps, np.array(out_n), hang)


def note(look: str, n: int, result: str, what: str = "") -> None:
    """One row of the log for `n` looks."""
    import csv
    import datetime as dt
    from pathlib import Path
    f = Path(__file__).with_name("trials.csv")
    now = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    with f.open("a", newline="") as h:
        csv.writer(h, lineterminator="\n").writerow([now, "events_flow-r12", "lead", "ef_linked_coins", look, "crypto_base perpetuals, map of owners, themes", "learning quarters of 2021 to 2024", f"workshop, {n} looks", result, what])
