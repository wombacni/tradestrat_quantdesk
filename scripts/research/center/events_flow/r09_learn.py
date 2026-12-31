"""events_flow-r09, the one fit: can the state of the holders be read from public series on coins
not seen?

    python scripts/research/center/events_flow/r09_learn.py --run      # once; refuses a second time

The learner and all settings are fixed on the round page. Every score is for a coin that was not in
the fit. The last
five months (days after SPLIT) can enter no fit: ``train`` raises if they do.
"""

from __future__ import annotations

import argparse
import json

import numpy as np
import pandas as pd
import r09_state as s
from r09_inputs import PATH, TRAITS
from sklearn.ensemble import HistGradientBoostingRegressor

SPLIT = pd.Timestamp("2024-08-01")
RET = list(s.RETURNS)
TREES = dict(
    learning_rate=0.05,
    max_iter=200,
    max_leaf_nodes=8,
    min_samples_leaf=100,
    l2_regularization=10.0,
    max_features=0.3,
    early_stopping=False,
)
SEEDS = 5
SHRINK = 0.3
TRAIN_BUYERS, TRAIN_COINS = 20, 4
LINES = {"fit months": 0.5, "last months": 0.4}
STATE_LINE = 0.3


class HeldOut(RuntimeError):
    """A day of the last five months was handed to a fit."""


# ------------------------------------------------------------------ learners
class Line:
    """Ridge on centred inputs in units of their own spread."""

    def fit(self, x, y, w):
        self.m, self.b = np.average(x, 0, w), np.average(y, weights=w)
        z = x - self.m
        self.sd = np.sqrt(np.average(z**2, 0, w))
        self.sd[self.sd < 1e-9] = 1.0
        z = z / self.sd
        self.c = np.linalg.solve(
            (z * w[:, None]).T @ z + SHRINK * w.sum() * np.eye(z.shape[1]),
            (z * w[:, None]).T @ (y - self.b),
        )
        return self

    def predict(self, x):
        return self.b + ((x - self.m) / self.sd) @ self.c


class Trees:
    def fit(self, x, y, w):
        self.m = [
            HistGradientBoostingRegressor(random_state=k, **TREES).fit(x, y, sample_weight=w)
            for k in range(SEEDS)
        ]
        return self

    def predict(self, x):
        return np.mean([m.predict(x) for m in self.m], 0)


# ------------------------------------------------------------------ fit
def lesson(c: pd.DataFrame) -> pd.DataFrame:
    """What is learned: the share under water less the day's mean, less one straight line on the
    ranks of the three
    returns (the same line for all days). Only the rows handed in are used, so nothing of a coin
    left out is in it."""
    if (c.d > SPLIT).any():
        raise HeldOut(str(c.d.max()))
    c = c[c.n >= TRAIN_BUYERS]
    c = c[c.groupby("d").uw.transform("size") >= TRAIN_COINS].copy()
    w = np.sqrt((c.n / (c.n + 30)).to_numpy())
    z = c[["uw", *RET]] - c.groupby("d")[["uw", *RET]].transform("mean")
    b = np.linalg.lstsq(z[RET].to_numpy() * w[:, None], z.uw.to_numpy() * w, rcond=None)[0]
    return c.assign(y=z.uw - z[RET].to_numpy() @ b, w=w**2)


def train(c: pd.DataFrame, use: list[str], kind) -> object:
    t = lesson(c)
    return kind().fit(t[use].to_numpy(float), t.y.to_numpy(), t.w.to_numpy())


def unseen(
    c: pd.DataFrame, use: list[str], kind, folds: list[list[str]] | None = None
) -> np.ndarray:
    """For each row the guess of a model that saw neither this coin nor a day after SPLIT."""
    out, old = np.full(len(c), np.nan), (c.d <= SPLIT).to_numpy()
    seen = set(c.coin[old])
    folds = folds or [[x] for x in sorted(seen)]
    folds = folds + [sorted(set(c.coin) - {x for f in folds for x in f})]
    for f in folds:
        here = c.coin.isin(f).to_numpy()
        if here.any():
            out[here] = train(c[old & ~here], use, kind).predict(c.loc[here, use].to_numpy(float))
    return out


# ------------------------------------------------------------------ measure
def score(
    true: np.ndarray,
    guess: np.ndarray,
    c: pd.DataFrame,
    w: np.ndarray,
    level_out: bool = False,
    least: int = s.LEAST_COINS,
) -> pd.Series:
    """Daily correlation of the rest of the true share with the rest of the guess, on the rows w.

    ``level_out``: from share and guess the coin's own mean over these rows is taken off BEFORE the
    returns are
    taken out. Afterwards would be wrong: the rest of a constant moves from day to day with the
    returns, alike in
    both, and a dull trait would look like a state (found by the test with a planted trait)."""
    a, b, coin, d = true[w], guess[w], c.coin.to_numpy()[w], c.d.to_numpy()[w]
    if level_out:
        a = s.level_off(s.log_odds(a, c.n.to_numpy()[w]), coin)
        b = s.level_off(b, coin)
    r = c.loc[w, RET].to_numpy(float)
    return s.by_day(s.rest(a, r, d, least), s.rest(b, r, d, least), d, least)


def errors(true, guess, c, w, level_out=False, block=28, draws=2000, seed=9) -> dict:
    """Error of the mean of the days: days drawn in blocks of four weeks; coins left out of the
    score one by one."""
    day = score(true, guess, c, w, level_out).dropna()  # a day without any rest says nothing
    x, rng = day.to_numpy(), np.random.default_rng(seed)
    k = int(np.ceil(len(x) / block))
    at = (rng.integers(0, len(x), (draws, k))[:, :, None] + np.arange(block)).reshape(draws, -1)[
        :, : len(x)
    ] % len(x)
    by_time = x[at].mean(1).std()
    coins = sorted(set(c.coin[w]))
    drop = []
    for m in coins:
        v = w & (c.coin != m).to_numpy()
        drop.append(score(true, guess, c, v, level_out, s.LEAST_COINS - 1).mean())
    drop = np.array(drop)[np.isfinite(drop)]
    n = len(drop)
    if not n:
        return {"mean": np.nan, "error": np.nan, "days": 0}
    by_coin = np.sqrt((n - 1) / n * ((drop - drop.mean()) ** 2).sum())
    return {
        "mean": x.mean(),
        "error_days": by_time,
        "error_coins": by_coin,
        "error": float(np.hypot(by_time, by_coin)),
        "lowest_without_one_coin": drop.min(),
        "highest_without_one_coin": drop.max(),
        "days": len(x),
    }


def own_level(c: pd.DataFrame, true: np.ndarray) -> np.ndarray:
    """A seen coin's own mean rest over the fit months; coins not seen have none."""
    old = (c.d <= SPLIT).to_numpy()
    return c.coin.map(pd.Series(true[old]).groupby(c.coin.to_numpy()[old]).mean()).to_numpy(float)


def reached(x: float, line: float) -> bool:
    return bool(np.isfinite(x) and x >= line)


def verdict(
    first: float,
    last: float,
    state_first: float,
    state_last: float,
    trait_first: float,
    trait_last: float,
) -> str:
    if not (reached(first, LINES["fit months"]) and reached(last, LINES["last months"])):
        return "DEAD: a line is missed, no price is asked"
    state = reached(state_first, STATE_LINE) and reached(state_last, STATE_LINE)
    if not state or trait_first > first - 0.05 or trait_last > last - 0.05:
        return "TRAIT: lines hold, but it is a fixed trait of the coin; no price is asked"
    return "STATE: both lines hold; draft the page for one look at prices"


# ------------------------------------------------------------------ the run
def frame(state: pd.DataFrame, inputs: pd.DataFrame) -> pd.DataFrame:
    x = state[["uw", "n", "uw0", "n0", "uw1", "n1"]].join(inputs, how="inner").reset_index()
    return x[x.n >= TRAIN_BUYERS].sort_values(["d", "coin"], ignore_index=True)


def study(
    c: pd.DataFrame, use: list[str], everything: pd.DataFrame | None = None, shuffles: int = 20
) -> dict:
    """All scores of the page. Rows with 20 to 39 buyers teach, only rows with 40 and more are
    scored."""
    judged = ((c.n >= s.LEAST) & (c.n0 >= s.LEAST_HALF) & (c.n1 >= s.LEAST_HALF)).to_numpy().copy()
    judged &= (
        c[judged].groupby("d").uw.transform("size").reindex(c.index).fillna(0) >= s.LEAST_COINS
    ).to_numpy()
    old = (c.d <= SPLIT).to_numpy()
    when = {"fit months": judged & old, "last months": judged & ~old}
    true = c.uw.to_numpy(float)
    guess = {
        "learner (trees)": unseen(c, use, Trees),
        "plain line": unseen(c, use, Line),
        "crude 5": c.crude5.to_numpy(float),
        "crude 20": c.crude20.to_numpy(float),
        "crude 60": c.crude60.to_numpy(float),
        "returns of nine spans, line": unseen(c, PATH, Line),
        "age and size, line": unseen(c, TRAITS, Line),
    }
    names = sorted(set(c.coin[old]))
    rng, parts = np.random.default_rng(5), []
    for _ in range(5):
        p = list(rng.permutation(names))
        parts.append(unseen(c, use, Trees, [p[k::5] for k in range(5)]))
    out: dict = {"score": {}, "state": {}}
    for k, g in guess.items():
        out["score"][k] = {m: errors(true, g, c, w) for m, w in when.items()}
        out["state"][k] = {m: errors(true, g, c, w, True) for m, w in when.items()}
    out["five coins at a time left out"] = {
        m: [score(true, g, c, w).mean() for g in parts] for m, w in when.items()
    }
    # seen coins: own level against the learner that knows them, last months only
    left = np.full(len(c), np.nan)
    left[judged] = s.rest(true[judged], c.loc[judged, RET].to_numpy(float), c.d.to_numpy()[judged])
    lvl = own_level(c, left)
    w = when["last months"] & np.isfinite(lvl)
    all_in = train(c[old], use, Trees).predict(c[use].to_numpy(float))
    out["last months, seen coins only"] = {
        "own mean of the fit months": score(true, lvl, c, w).mean(),
        "learner, coin left out": score(true, guess["learner (trees)"], c, w).mean(),
        "learner, coin in the fit": score(true, all_in, c, w).mean(),
        "days": int(score(true, lvl, c, w).size),
    }
    # the learner's lead over each comparison, day by day
    a = "learner (trees)"
    out["lead"] = {}
    for k in guess:
        if k != a:
            for m, v in when.items():
                z = (score(true, guess[a], c, v) - score(true, guess[k], c, v)).dropna().to_numpy()
                b = np.array([z[i : i + 28].mean() for i in range(0, len(z), 28)])
                out["lead"][f"{k}, {m}"] = {
                    "mean": z.mean(),
                    "error": b.std(ddof=1) / np.sqrt(len(b)),
                }
    # chance: whole histories of inputs handed to the wrong coin, the three returns stay right
    other = [u for u in use if u not in RET]
    rng, chance = np.random.default_rng(11), {m: [] for m in when}
    coins = sorted(set(c.coin))
    pool = (
        {u: everything[u].unstack("coin").reindex(columns=coins) for u in other} if shuffles else {}
    )
    for _ in range(shuffles):
        ring = list(rng.permutation(coins))
        m = {x: ring[(i + 1) % len(ring)] for i, x in enumerate(ring)}
        z = c.copy()
        for u in other:
            tab = pool[u]
            z[u] = np.nan_to_num(
                tab.to_numpy()[tab.index.get_indexer(c.d), tab.columns.get_indexer(c.coin.map(m))]
            )
        g = unseen(z, use, Trees)
        for q, v in when.items():
            chance[q].append(score(true, g, z, v).mean())
    out["chance"] = chance
    g = {
        m: (
            out["score"][a][m]["mean"],
            out["state"][a][m]["mean"],
            out["score"]["age and size, line"][m]["mean"],
        )
        for m in when
    }
    f, el = g["fit months"], g["last months"]
    out["verdict"] = verdict(f[0], el[0], f[1], el[1], f[2], el[2])
    out["rows"] = {
        m: {
            "coin_days": int(v.sum()),
            "days": int(c.d[v].nunique()),
            "coins": int(c.coin[v].nunique()),
        }
        for m, v in when.items()
    }
    return out


def main() -> None:
    a = argparse.ArgumentParser()
    a.add_argument("--run", action="store_true")
    if not a.parse_args().run:
        raise SystemExit("nothing done: --run makes the one fit")
    mark = s.OUT / "learn.json"
    if mark.exists():
        raise SystemExit(f"{mark} exists: the run was made once and is not repeated")
    x = pd.read_parquet(s.OUT / "inputs.parquet")
    c = frame(pd.read_parquet(s.OUT / "state.parquet"), x)
    out = study(c, [k for k in x.columns if k not in TRAITS], x)
    mark.write_text(json.dumps(out, indent=1, default=float))
    print(json.dumps(out, indent=1, default=float))


if __name__ == "__main__":
    main()
