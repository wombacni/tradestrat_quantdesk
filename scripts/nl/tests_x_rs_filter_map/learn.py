"""Learned models (plan, section 7): features, walk-forward, readings, explanation.

Readings of points the plan leaves open, fixed before any real result: ties in a score are broken by
a fixed random number per row; a stock without a partner's outcome in a shuffled run is left out;
importance and ablation use the chosen settings; the per-feature importance that picks the ten
features of the partial dependence is that of the trees (5 shuffles each).
"""

from __future__ import annotations

import os
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from itertools import product
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import minimize
from scipy.stats import rankdata
from tests_x_rs_onset_map import core, stats
from tests_x_rs_onset_map.core import lag, rolling_sum

from .measures import SPEC, Measures
from .panel import CONFIG, Study

C = CONFIG["learn"]
TARGETS = ("winner", "return")
MODELS = ("baseline", "linear", "trees", "net", "sequence")
FAMILIES = {
    "A momentum": ["ret_5", "ret_21", "ret_63", "ret_126", "ret_252", "mom_12_1", "old_mom"],
    "B level": [f"z_{leg}_{n}" for leg in "MS" for n in (21, 63, 126, 252)]
    + ["age_63", "age_126", "since_onset"],
    "C rise": [f"slope_{leg}_{w}" for leg in "MS" for w in (10, 21, 63, 126)] + ["raw", "quad"],
    "D path": ["smooth_63", "smooth_126", "posdays_63", "posdays_126"],
    "E volatility": ["own_vol", "vol_ratio", "max_day", "beta"],
    "F volume": ["volume_ratio", "up_volume", "median_dv"],
    "G highs": ["high_52", "since_high"],
    "H earnings": ["since_results", "reaction"],
    "I sector market": ["sector_slope", "sector_z", "market_mean", "market_vol"],
    "J filings": ["sales_growth", "sales_change", "insider", "breadth"],
}
FEATURES = [x for own in FAMILIES.values() for x in own]
MARKET = ("market_mean", "market_vol")
MISSING = {"no_results": ("H earnings", "reaction"), "no_sales": ("J filings", "sales_change"),
           "no_insider": ("J filings", "insider"), "no_breadth": ("J filings", "breadth")}
COLUMNS = FEATURES + list(MISSING)


@dataclass
class Sample:
    """One row per month end and eligible stock."""

    x: np.ndarray                 # rows x COLUMNS
    paths: np.ndarray | None      # rows x days x 3
    month: np.ndarray             # running month number
    year: np.ndarray
    row: np.ndarray               # session of the signal
    stock: np.ndarray
    outcome: dict                 # best, worst, fM_252, e2_126, e2_252
    first_of_year: dict           # year -> its first session
    noise: np.ndarray             # for ties

    def ready(self, target: str) -> np.ndarray:
        return np.isfinite(self.outcome["best" if target == "winner" else "e2_126"])


def ranked(value: np.ndarray, month: np.ndarray) -> np.ndarray:
    """Rank within the month to -1..1, ties shared; missing = 0."""
    out = np.zeros(len(value), dtype=np.float32)
    good = np.flatnonzero(np.isfinite(value))
    for own in np.split(good, np.flatnonzero(np.diff(month[good])) + 1):
        if len(own) > 1:
            out[own] = 2 * (rankdata(value[own]) - 0.5) / len(own) - 1
    return out


def feature_values(study: Study, m: Measures, t: np.ndarray, i: np.ndarray) -> dict:
    """The raw value of every feature at the rows; None where the panel lacks the data."""
    f, p = study.f, study.panel
    out: dict[str, np.ndarray | None] = {}

    def put(name, table):
        out[name] = None if table is None else np.asarray(table[t, i], dtype=float)

    for n in (5, 21, 63, 126, 252):
        put(f"ret_{n}", m.excess(n, 0))
    put("mom_12_1", f.mom)
    put("old_mom", m.excess(*SPEC["old"]))
    for leg in "MS":
        for n in (21, 63, 126, 252):
            put(f"z_{leg}_{n}", f.z(leg, n))
        for w in (10, 21, 63, 126):
            put(f"slope_{leg}_{w}", m.slope(f.x[leg], w) / f.s[leg])
    for n in (63, 126):
        put(f"age_{n}", f.age(f.joint("R", n)))
    put("since_onset", m.since(f.onset(f.joint("R", 63), core.CONFIG["quiet"]["default"]), 252))
    for name in ("RAW", "QUAD"):
        put(name.lower(), (f.acceleration(name, "M") + f.acceleration(name, "S")) / 2)
    for n in (63, 126):
        out[f"smooth_{n}"] = m.smooth_at(t, i, n, absolute=True)
        put(f"posdays_{n}", m.positive_days(n))
    beta, own_vol = m.beta()
    put("own_vol", own_vol)
    put("beta", beta)
    frame = pd.DataFrame(f.r)
    put("vol_ratio", (frame.rolling(21, min_periods=18).std()
                      / frame.rolling(252, min_periods=239).std()).to_numpy())
    put("max_day", m.max_day())
    put("volume_ratio", m.volume_ratio())
    put("up_volume", m.up_volume())
    put("median_dv", m.median_dv())
    put("high_52", m.high())
    put("since_high", m.since(m.new_high(), 252))
    put("since_results", m.since_results(63))
    since = m.since_results()
    put("reaction", None if since is None else np.where(
        since < SPEC["results"]["size_window"], m.reaction(), np.nan))
    line = m.sector_line()
    step = np.diff(line, axis=0, prepend=0.0)
    n = 252
    sd = np.sqrt(np.maximum(rolling_sum(step * step, n) / n - (rolling_sum(step, n) / n) ** 2, 0))
    put("sector_slope", m.slope(line, 63))
    with np.errstate(invalid="ignore", divide="ignore"):
        put("sector_z", (line - lag(line, 126)) / np.where(sd > 1e-9, sd, np.nan))
    out["market_mean"] = m.market_distance()[t]
    out["market_vol"] = pd.Series(f.r_spy).rolling(63).std().to_numpy()[t]
    for name in ("sales_growth", "sales_change", "insider", "breadth"):
        put(name, getattr(p, name))
    return out


def past_standard(value: np.ndarray, month: np.ndarray, history: np.ndarray) -> np.ndarray:
    """A market value standardised on its own month ends so far (at least 24). ``history``: the
    value at every month end, by running month number from the first."""
    s = pd.Series(history)
    z = (s - s.expanding(24).mean()) / s.expanding(24).std()
    return np.nan_to_num(z.to_numpy()[month]).clip(-5, 5).astype(np.float32)


def sample(study: Study, m: Measures, paths: bool = True) -> Sample:
    f, o = study.f, study.o
    ends = f.month_end & (f.year >= CONFIG["first_year"])
    t, i = np.nonzero(f.eligible & ends[:, None])
    rows = np.flatnonzero(f.month_end)
    number = np.full(len(f.year), -1)
    number[rows] = np.arange(len(rows))
    month = number[t]
    raw = feature_values(study, m, t, i)
    x = np.zeros((len(t), len(COLUMNS)), dtype=np.float32)
    market = {"market_mean": m.market_distance()[rows],
              "market_vol": pd.Series(f.r_spy).rolling(63).std().to_numpy()[rows]}
    for k, name in enumerate(FEATURES):
        value = raw[name]
        if value is None:
            continue
        x[:, k] = past_standard(value, month, market[name]) if name in MARKET \
            else ranked(value, month)
    for k, (_, source) in enumerate(MISSING.values()):
        value = raw[source]
        x[:, len(FEATURES) + k] = 1.0 if value is None else ~np.isfinite(value)
    path = None
    if paths:
        s = C["sequence"]
        path = np.zeros((len(t), s["days"], 3), dtype=np.float32)
        dv = study.panel.dv
        if dv is not None:
            dv = np.where(dv > 0, dv, np.nan)
            middle = pd.DataFrame(dv).rolling(252, min_periods=200).median().to_numpy()[t, i]
        for lo in range(0, len(t), 5000):
            part = slice(lo, lo + 5000)
            at = t[part, None] - np.arange(s["days"])[::-1][None, :]
            j = i[part, None]
            for k, leg in enumerate("MS"):
                path[part, :, k] = f.d[leg][at, j] / f.s[leg][t[part], i[part]][:, None]
            if dv is not None:
                path[part, :, 2] = np.log(dv[at, j] / middle[part][:, None])
        np.nan_to_num(path, copy=False)
        np.clip(path, -s["cut"], s["cut"], out=path)
    known = study.known[t, i]
    outcome = {"best": np.where(known, study.best[t, i], np.nan),
               "worst": np.where(known, study.worst[t, i], np.nan),
               "fM_252": np.where(known, o.fm[252][t, i], np.nan).astype(float),
               "e2_126": o.e2[126][t, i].astype(float), "e2_252": o.e2[252][t, i].astype(float)}
    first = {int(y): int(np.flatnonzero(f.year == y)[0]) for y in np.unique(f.year)}
    first[int(f.year.max()) + 1] = len(f.year)
    return Sample(x, path, month, f.year[t], t, i, outcome, first,
                  np.random.default_rng(CONFIG["seed"]).random(len(t)))


# ------------------------------------------------------------------------------------ models
def fit_linear(x, y, penalty: float, logistic: bool):
    """Mean loss + penalty x sum of squared weights (the constant is free)."""
    x = x.astype(float)
    n, k = x.shape
    if not logistic:
        mx, my = x.mean(axis=0), y.mean()
        a = (x - mx).T @ (x - mx) / n + penalty * np.eye(k)
        w = np.linalg.lstsq(a, (x - mx).T @ (y - my) / n, rcond=None)[0]
        return lambda z: z.astype(float) @ w + my - mx @ w

    def loss(v):
        eta = x @ v[:-1] + v[-1]
        p = 1 / (1 + np.exp(-np.clip(eta, -35, 35)))
        value = np.mean(np.logaddexp(0, eta) - y * eta) + penalty * (v[:-1] ** 2).sum()
        gap = (p - y) / n
        return value, np.r_[x.T @ gap + 2 * penalty * v[:-1], gap.sum()]

    rate = np.clip(y.mean(), 1e-4, 1 - 1e-4)
    start = np.r_[np.zeros(k), np.log(rate / (1 - rate))]
    v = minimize(loss, start, jac=True, method="L-BFGS-B", options={"maxiter": 500}).x
    return lambda z: z.astype(float) @ v[:-1] + v[-1]


def fit_trees(x, y, leaves: int, rounds: int, logistic: bool):
    from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor

    kind = HistGradientBoostingClassifier if logistic else HistGradientBoostingRegressor
    c = C["trees"]
    model = kind(learning_rate=c["rate"], max_leaf_nodes=leaves, max_iter=rounds,
                 min_samples_leaf=c["rows_a_leaf"], early_stopping=False,
                 random_state=CONFIG["seed"]).fit(x, y)
    return (lambda z: model.decision_function(z)) if logistic else model.predict


def fit_net(x, y, sequence: bool, decay: float, seed: int, logistic: bool):
    import torch
    from torch import nn

    torch.set_num_threads(1)
    torch.manual_seed(CONFIG["seed"] + seed)
    c = C["sequence" if sequence else "net"]
    if sequence:
        k = c["channels"]
        layers, before = [], x.shape[2]
        for _ in range(3):
            layers += [nn.Conv1d(before, k, c["width"], stride=c["step"]), nn.ReLU()]
            before = k

        class Net(nn.Module):
            def __init__(self):
                super().__init__()
                self.conv = nn.Sequential(*layers)
                self.head = nn.Sequential(nn.Linear(k, c["dense"]), nn.ReLU(),
                                          nn.Linear(c["dense"], 1))

            def forward(self, z):
                return self.head(self.conv(z.transpose(1, 2)).mean(dim=2))[:, 0]

        net = Net()
    else:
        a, b = c["layers"]
        net = nn.Sequential(nn.Linear(x.shape[1], a), nn.ReLU(), nn.Dropout(c["dropout"]),
                            nn.Linear(a, b), nn.ReLU(), nn.Dropout(c["dropout"]),
                            nn.Linear(b, 1), nn.Flatten(0))
    loss = nn.BCEWithLogitsLoss() if logistic else nn.MSELoss()
    step = torch.optim.Adam(net.parameters(), lr=c["rate"], weight_decay=decay)
    xs, ys = torch.from_numpy(x), torch.from_numpy(y.astype(np.float32))
    order = torch.Generator().manual_seed(CONFIG["seed"] + seed)
    net.train()
    for _ in range(c["passes"]):
        for part in torch.randperm(len(xs), generator=order).split(c["batch"]):
            step.zero_grad()
            loss(net(xs[part]), ys[part]).backward()
            step.step()
    net.eval()

    def score(z):
        with torch.no_grad():
            z = torch.from_numpy(z)
            return np.concatenate([net(z[a:a + 8192]).numpy() for a in range(0, len(z), 8192)]) \
                .astype(float) if len(z) else np.zeros(0)

    return score


def settings(model: str) -> list[dict]:
    if model == "linear":
        return [{"penalty": p} for p in C["ridge"]]
    if model == "trees":
        return [{"leaves": a, "rounds": b} for a, b in product(C["trees"]["leaves"],
                                                               C["trees"]["rounds"])]
    if model == "net":
        return [{"decay": d} for d in C["net"]["decay"]]
    return [{}]


def fit(model: str, setting: dict, s: Sample, rows, y, target: str, seeds: int | None = None,
        columns=None):
    """A function of row numbers that gives the score (mean over seeds)."""
    logistic = target == "winner"
    if model == "sequence":
        seeds = seeds or C["sequence"]["seeds"]
        parts = [fit_net(s.paths[rows], y, True, C["sequence"]["decay"], k, logistic)
                 for k in range(seeds)]
        return lambda r, x=None: np.mean([p(s.paths[r]) for p in parts], axis=0)
    if model == "baseline":
        columns = [COLUMNS.index("mom_12_1")]
    pick = slice(None) if columns is None else columns
    x = s.x[rows][:, pick]
    if model in ("baseline", "linear"):
        parts = [fit_linear(x, y, setting.get("penalty", 0.0), logistic)]
    elif model == "trees":
        parts = [fit_trees(x, y, setting["leaves"], setting["rounds"], logistic)]
    else:
        parts = [fit_net(x, y, False, setting["decay"], k, logistic)
                 for k in range(seeds or C["net"]["seeds"])]
    return lambda r, x=None: np.mean([p((s.x[r] if x is None else x)[:, pick]) for p in parts],
                                     axis=0)


# -------------------------------------------------------------------------------- walk-forward
def test_years(target: str) -> range:
    a, b = C["test_years"][target]
    return range(a, b + 1)


def training_rows(s: Sample, target: str, before_row: int) -> np.ndarray:
    """Rows whose outcome window ended before session ``before_row``."""
    return np.flatnonzero(s.ready(target) & (s.row + 1 + C["horizon"][target] < before_row))


def labels(s: Sample, target: str) -> np.ndarray:
    """What is trained on: the winner flag, or the month's rank of e2."""
    if target == "winner":
        return s.outcome["best"]
    y = ranked(s.outcome["e2_126"], s.month).astype(float)
    return np.where(np.isfinite(s.outcome["e2_126"]), y, np.nan)


def top(score: np.ndarray, noise: np.ndarray, month: np.ndarray) -> np.ndarray:
    """True for the best 5% of scores (rounded up) of each month; ``month`` in order."""
    out = np.zeros(len(score), dtype=bool)
    for own in np.split(np.arange(len(score)), np.flatnonzero(np.diff(month)) + 1):
        k = int(np.ceil(CONFIG["tail"] * len(own) - 1e-9))
        out[own[np.lexsort((noise[own], -score[own]))[:k]]] = True
    return out


def monthly(score: np.ndarray, rows: np.ndarray, s: Sample, target: str) -> pd.DataFrame:
    """The readings per month on rows with the target's outcome."""
    good = s.ready(target)[rows]
    rows, score = rows[good], score[good]
    if not len(rows):
        return pd.DataFrame()
    month = s.month[rows]
    pick = top(score, s.noise[rows], month)
    frame = pd.DataFrame({k: v[rows] for k, v in s.outcome.items()})
    frame["month"], frame["year"] = month, s.year[rows]
    chosen = frame[pick].groupby("month").agg(
        precision=("best", "mean"), worst_share=("worst", "mean"), top_e2_126=("e2_126", "mean"),
        top_e2_252=("e2_252", "mean"), year=("year", "first"))
    truth = frame["fM_252" if target == "winner" else "e2_126"].to_numpy()
    rank = {}
    for own in np.split(np.arange(len(rows)), np.flatnonzero(np.diff(month)) + 1):
        a, b = rankdata(score[own]), rankdata(truth[own])
        flat = a.std() < 1e-12 or b.std() < 1e-12
        rank[month[own[0]]] = 0.0 if flat else float(np.corrcoef(a, b)[0, 1])
    chosen["rank_correlation"] = pd.Series(rank)
    chosen["base_rate"] = frame.groupby("month")["best"].mean()
    return chosen.reset_index()


def judge_setting(score, rows, s, target) -> float:
    got = monthly(score, rows, s, target)
    return float(got["precision" if target == "winner" else "rank_correlation"].mean())


def choose(model: str, s: Sample, rows: np.ndarray, y: np.ndarray, target: str) -> dict:
    """The setting that does best on the last 24 months of the training rows, fitted on rows whose
    windows ended before those months."""
    options = settings(model)
    if len(options) == 1:
        return options[0]
    months = np.unique(s.month[rows])
    first = months[-min(C["inner_months"], len(months) - 1)]
    late = rows[s.month[rows] >= first]
    begin = s.row[late].min()
    early = rows[s.row[rows] + 1 + C["horizon"][target] < begin]
    got = [judge_setting(fit(model, o, s, early, y[early], target)(late), late, s, target)
           for o in options]
    return options[int(np.nanargmax(got))]


def fold(model: str, s: Sample, target: str, year: int, *, setting: dict | None = None,
         without: str | None = None, seeds: int | None = None, y: np.ndarray | None = None):
    """(test rows, their scores, setting, the fitted scorer) of one test year."""
    y = labels(s, target) if y is None else y
    rows = training_rows(s, target, s.first_of_year[year])
    rows = rows[np.isfinite(y[rows])]
    test = np.flatnonzero((s.year == year) & s.ready(target))
    setting = choose(model, s, rows, y, target) if setting is None else setting
    columns = None
    if without:
        gone = {*FAMILIES[without], *(k for k, (fam, _) in MISSING.items() if fam == without)}
        columns = [k for k, name in enumerate(COLUMNS) if name not in gone]
    scorer = fit(model, setting, s, rows, y[rows], target, seeds, columns)
    return test, scorer(test), setting, scorer


def shuffled_outcomes(s: Sample, rng: np.random.Generator) -> Sample:
    """Each year every stock gets the outcomes of a random partner of that year, month by month."""
    take = np.full(len(s.month), -1)
    size = int(s.stock.max()) + 1
    key = s.month.astype(np.int64) * size + s.stock
    order = np.argsort(key)
    for y in np.unique(s.year):
        own = np.flatnonzero(s.year == y)
        stocks, at = np.unique(s.stock[own], return_inverse=True)
        want = s.month[own].astype(np.int64) * size + rng.permutation(stocks)[at]
        pos = np.minimum(np.searchsorted(key[order], want), len(key) - 1)
        hit = key[order][pos] == want
        take[own] = np.where(hit, order[pos], -1)
    moved = {k: np.where(take >= 0, v[np.maximum(take, 0)], np.nan) for k, v in s.outcome.items()}
    return Sample(s.x, s.paths, s.month, s.year, s.row, s.stock, moved, s.first_of_year, s.noise)


# --------------------------------------------------------------------------------- explanation
def family_importance(scorer, rows, s: Sample, target: str, seed: int) -> dict[str, float]:
    """Drop of the main reading when a family's columns are exchanged among a month's stocks."""
    rng = np.random.default_rng([CONFIG["seed"], 3, seed])
    column = "precision" if target == "winner" else "top_e2_126"
    real = monthly(scorer(rows), rows, s, target)[column].mean()
    out = {}
    for name, members in FAMILIES.items():
        at = [k for k, c in enumerate(COLUMNS) if c in members
              or (c in MISSING and MISSING[c][0] == name)]
        drops = []
        for _ in range(C["importance_draws"]):
            x = s.x[rows].copy()
            for own in np.split(np.arange(len(rows)),
                                np.flatnonzero(np.diff(s.month[rows])) + 1):
                x[np.ix_(own, at)] = x[np.ix_(rng.permutation(own), at)]
            if name.startswith("I"):              # the market is the same for a whole month
                swap = rng.permutation(len(rows))
                both = [COLUMNS.index(c) for c in MARKET]
                x[:, both] = x[np.ix_(swap, both)]
            drops.append(real - monthly(scorer(rows, x), rows, s, target)[column].mean())
        out[name] = float(np.mean(drops))
    return out


def feature_importance(scorer, rows, s, target, seed: int, draws: int = 5) -> np.ndarray:
    rng = np.random.default_rng([CONFIG["seed"], 4, seed])
    column = "precision" if target == "winner" else "top_e2_126"
    real = monthly(scorer(rows), rows, s, target)[column].mean()
    out = np.zeros(len(COLUMNS))
    blocks = np.split(np.arange(len(rows)), np.flatnonzero(np.diff(s.month[rows])) + 1)
    for k, name in enumerate(COLUMNS):
        for _ in range(draws):
            x = s.x[rows].copy()
            if name in MARKET:
                x[:, k] = rng.permutation(x[:, k])
            else:
                for own in blocks:
                    x[own, k] = x[rng.permutation(own), k]
            out[k] += (real - monthly(scorer(rows, x), rows, s, target)[column].mean()) / draws
    return out


def partial_dependence(scorer, rows, s: Sample) -> np.ndarray:
    """COLUMNS x 9: mean score, in units of its spread, with the column set to -0.8 .. 0.8."""
    pick = rows[:: max(1, len(rows) // 2000)]
    spread = max(scorer(pick).std(), 1e-12)
    grid = np.linspace(-0.8, 0.8, 9)
    out = np.zeros((len(COLUMNS), len(grid)))
    centre = scorer(pick).mean()
    for k in range(len(COLUMNS)):
        x = s.x[pick].copy()
        for j, v in enumerate(grid):
            x[:, k] = v
            out[k, j] = (scorer(pick, x).mean() - centre) / spread
    return out


# -------------------------------------------------------------------------- tests over the years
def sign_flip(yearly: np.ndarray) -> float:
    """Exact one-sided p of a mean above zero when every year's sign is a coin toss."""
    d = np.asarray(yearly, dtype=float)
    d = d[np.isfinite(d)]
    if not len(d):
        return 1.0
    signs = 1 - 2 * ((np.arange(2 ** len(d))[:, None] >> np.arange(len(d))) & 1)
    return float(((signs @ d) >= d.sum() - 1e-12).mean())


def compare(a: pd.DataFrame, b: pd.DataFrame, column: str, horizon: int) -> dict:
    """Reading ``column`` of a minus b, month by month."""
    x, y = a.set_index("month"), b.set_index("month")
    gap = (x[column] - y[column]).dropna()
    year = x["year"].reindex(gap.index)
    yearly = gap.groupby(year).mean()
    got = stats.estimate(gap.to_numpy(), stats.block_length(horizon))
    split = C["split_year"]
    return {"difference": got["mean"], "low": got["low"], "high": got["high"],
            "months": got["months"], "p": sign_flip(yearly.to_numpy()),
            "early": float(gap[year < split].mean()), "late": float(gap[year >= split].mean()),
            "years_above_zero": int((yearly > 0).sum()), "years": len(yearly)}


COMPARED = {"winner": ("precision", "rank_correlation"),
            "return": ("top_e2_126", "rank_correlation")}


def family_five(read: dict) -> pd.DataFrame:
    """``read``: (model, target) -> monthly readings. The 16 comparisons with the baseline."""
    rows = []
    for target in TARGETS:
        for model in MODELS[1:]:
            if (model, target) not in read:
                continue
            for column in COMPARED[target]:
                rows.append({"family": 5, "model": model, "target": target, "reading": column,
                             **compare(read[model, target], read["baseline", target], column,
                                       C["horizon"][target])})
    out = pd.DataFrame(rows)
    good = stats.benjamini_hochberg(out["p"].to_numpy(), CONFIG["false_discovery"])
    out["passes"] = good
    out["verdict"] = np.where(good & (out["early"] > 0) & (out["late"] > 0), "holds", "noise")
    return out


def family_six(full: dict, less: dict) -> pd.DataFrame:
    """``less``: (family, target) -> readings of the trees without the family."""
    rows = [{"family": 6, "without": name, "target": target,
             "reading": COMPARED[target][0],
             **compare(full["trees", target], got, COMPARED[target][0], C["horizon"][target])}
            for (name, target), got in less.items()]
    out = pd.DataFrame(rows)
    out["passes"] = stats.benjamini_hochberg(out["p"].to_numpy(), CONFIG["false_discovery"])
    out["matters"] = out["passes"] & (out["low"] > 0)
    return out


# ------------------------------------------------------------------------------------ the stage
_SAMPLE: Sample | None = None


def _load(path: str) -> None:
    global _SAMPLE
    for k in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS"):
        os.environ[k] = "1"
    _SAMPLE = pd.read_pickle(path)
    paths = Path(path).with_suffix(".npy")
    if paths.exists():
        _SAMPLE.paths = np.load(paths, mmap_mode="r")


def _job(job: tuple) -> dict:
    """One unit of work: ("real", model, target, year), ("less", family, target, year, setting) or
    ("shuffled", model, run, {(target, year): setting})."""
    s = _SAMPLE
    if job[0] == "real":
        _, model, target, year = job
        rows, score, setting, scorer = fold(model, s, target, year)
        out = {"rows": rows, "score": score, "setting": setting}
        if model in ("linear", "trees", "net"):
            out["importance"] = family_importance(scorer, rows, s, target, year)
        if model == "trees":
            out["features"] = feature_importance(scorer, rows, s, target, year)
            out["dependence"] = partial_dependence(scorer, rows, s)
        return out
    if job[0] == "less":
        _, name, target, year, setting = job
        rows, score, *_ = fold("trees", s, target, year, setting=setting, without=name)
        return {"rows": rows, "score": score}
    _, model, run, chosen = job
    moved = shuffled_outcomes(s, np.random.default_rng([CONFIG["seed"], 5, run]))
    out = {}
    for target in TARGETS:
        parts = {"baseline": [], model: []}
        for year in test_years(target):
            for one in parts:
                rows, score, *_ = fold(one, moved, target, year, seeds=1,
                                       setting=chosen[target, year] if one == model else {})
                parts[one].append((rows, score))
        got = {one: monthly(np.concatenate([b for _, b in p]), np.concatenate([a for a, _ in p]),
                            moved, target) for one, p in parts.items()}
        for column in COMPARED[target]:
            out[target, column] = compare(got[model], got["baseline"], column,
                                          C["horizon"][target])
    return {"model": model, "run": run, "tests": out}


def save_sample(s: Sample, path: Path) -> None:
    paths, s.paths = s.paths, None
    pd.to_pickle(s, path)
    if paths is not None:
        np.save(path.with_suffix(".npy"), paths)
    s.paths = paths


def beyond_tables(scores: dict, s: Sample, target: str) -> tuple[pd.DataFrame, np.ndarray]:
    """The sequence net after the scores of the other learned models are taken out, by month."""
    rows, last = scores["sequence", target]
    others = [scores[m, target][1] for m in ("linear", "trees", "net")]
    left = np.zeros(len(rows))
    for own in np.split(np.arange(len(rows)), np.flatnonzero(np.diff(s.month[rows])) + 1):
        x = np.column_stack([np.ones(len(own))] + [rankdata(o[own]) for o in others])
        y = rankdata(last[own])
        left[own] = y - x @ np.linalg.lstsq(x, y, rcond=None)[0]
    return monthly(left, rows, s, target), left


def run(s: Sample, folder: Path, processes: int = 2, say=print, shuffled: dict | None = None,
        models=MODELS) -> dict:
    """The whole stage. ``folder``: private, for the sample and the scores by stock."""
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "learn_sample.pkl"
    save_sample(s, path)
    shuffled = C["shuffled"] if shuffled is None else shuffled
    read, scores, chosen, importance, features, dependence = {}, {}, {}, [], [], []
    with ProcessPoolExecutor(processes, initializer=_load, initargs=(str(path),)) as pool:
        for model in models:
            jobs = [("real", model, target, y) for target in TARGETS for y in test_years(target)]
            for job, got in zip(jobs, pool.map(_job, jobs), strict=True):
                _, _, target, year = job
                scores.setdefault((model, target), []).append((got["rows"], got["score"]))
                chosen[model, target, year] = got["setting"]
                for name, drop in got.get("importance", {}).items():
                    importance.append({"model": model, "target": target, "year": year,
                                       "family": name, "drop": drop})
                if "features" in got:
                    features.append(pd.DataFrame({"target": target, "year": year,
                                                  "feature": COLUMNS, "drop": got["features"]}))
                    dependence.append((target, year, got["dependence"]))
            for target in TARGETS:
                parts = scores[model, target]
                scores[model, target] = (np.concatenate([a for a, _ in parts]),
                                         np.concatenate([b for _, b in parts]))
                read[model, target] = monthly(scores[model, target][1], scores[model, target][0],
                                              s, target)
            say(f"model {model} done")
        less = {}
        if "trees" in models:
            jobs = [("less", name, target, y, chosen["trees", target, y]) for name in FAMILIES
                    for target in TARGETS for y in test_years(target)]
            parts: dict = {}
            for job, got in zip(jobs, pool.map(_job, jobs), strict=True):
                parts.setdefault((job[1], job[2]), []).append((got["rows"], got["score"]))
            less = {k: monthly(np.concatenate([b for _, b in p]),
                               np.concatenate([a for a, _ in p]), s, k[1])
                    for k, p in parts.items()}
            say("fits without a family done")
        floor = []
        for model in models[1:]:
            pick = {(t, y): chosen[model, t, y] for t in TARGETS for y in test_years(t)}
            jobs = [("shuffled", model, k, pick) for k in range(shuffled[model])]
            for got in pool.map(_job, jobs):
                floor += [{"model": model, "run": got["run"], "target": t, "reading": c, **v}
                          for (t, c), v in got["tests"].items()]
            say(f"shuffled runs of {model} done")
    path.unlink()
    path.with_suffix(".npy").unlink(missing_ok=True)
    out = {"readings": readings(read), "family_5": family_five(read),
           "settings": pd.DataFrame([{"model": m, "target": t, "year": y, **v}
                                     for (m, t, y), v in chosen.items()]),
           "shuffled": pd.DataFrame(floor), "importance": pd.DataFrame(importance)}
    if less:
        out["family_6"] = family_six(read, less)
        table = pd.concat(features, ignore_index=True)
        out["feature_importance"] = table.groupby(["target", "feature"])["drop"].agg(
            ["mean", "min", "max", lambda x: (x > 0).mean()]).rename(
                columns={"<lambda_0>": "share_of_years_above_zero"}).reset_index()
        out["dependence"] = dependence_table(out["feature_importance"], dependence)
        out["stability"] = stability(out["importance"])
    if set(MODELS) <= set(models):
        out |= sequence_tables(scores, s)
    keep = [pd.DataFrame({"model": m, "target": t, "session": s.row[r], "stock": s.stock[r],
                          "score": v}) for (m, t), (r, v) in scores.items()]
    pd.concat(keep, ignore_index=True).to_parquet(folder / "scores.parquet")
    return out


def readings(read: dict) -> pd.DataFrame:
    """Every model's own figures on the test years, whole and from 2016, with intervals."""
    rows = []
    for (model, target), got in read.items():
        h = C["horizon"][target]
        for part, own in (("all", got), ("from_2016", got[got["year"] >= C["split_year"]])):
            row = {"model": model, "target": target, "years": part, "months": len(own)}
            for column in ("precision", "worst_share", "top_e2_126", "top_e2_252",
                           "rank_correlation", "base_rate"):
                one = stats.estimate(own[column].dropna().to_numpy(), stats.block_length(h))
                row |= {column: one["mean"], f"{column}_low": one["low"],
                        f"{column}_high": one["high"]}
            row["lift"] = row["precision"] / row["base_rate"] if row["base_rate"] else np.nan
            rows.append(row)
    return pd.DataFrame(rows)


def stability(importance: pd.DataFrame) -> pd.DataFrame:
    """Mean rank correlation of the families' importance between pairs of test years."""
    rows = []
    for (model, target), own in importance.groupby(["model", "target"]):
        wide = own.pivot(index="family", columns="year", values="drop")
        c = wide.corr(method="spearman").to_numpy()
        rows.append({"model": model, "target": target,
                     "between_years": float(np.nanmean(c[np.triu_indices(len(c), 1)]))})
    return pd.DataFrame(rows)


def dependence_table(ranking: pd.DataFrame, parts: list) -> pd.DataFrame:
    rows, grid = [], np.linspace(-0.8, 0.8, 9)
    for target, own in ranking.groupby("target"):
        best = own.nlargest(10, "mean")["feature"]
        stack = np.array([d for t, _, d in parts if t == target])
        for name in best:
            y = stack[:, COLUMNS.index(name)]
            rows += [{"target": target, "feature": name, "value": g, "mean": y[:, j].mean(),
                      "lowest_year": y[:, j].min(), "highest_year": y[:, j].max()}
                     for j, g in enumerate(grid)]
    return pd.DataFrame(rows)


def sequence_tables(scores: dict, s: Sample) -> dict:
    """What the sequence net sees beyond the listed features, and the average input paths."""
    rows, paths = [], []
    for target in TARGETS:
        got, _ = beyond_tables(scores, s, target)
        one = stats.estimate(got["rank_correlation"].to_numpy(),
                             stats.block_length(C["horizon"][target]))
        rows.append({"target": target, "rank_correlation": one["mean"], "low": one["low"],
                     "high": one["high"], "months": one["months"]})
        r, score = scores["sequence", target]
        for side, sign in (("top", 1), ("bottom", -1), ("all", 0)):
            use = r if sign == 0 else r[top(sign * score, s.noise[r], s.month[r])]
            total = np.zeros(s.paths.shape[1:])
            for lo in range(0, len(use), 5000):
                total += s.paths[np.sort(use[lo:lo + 5000])].sum(axis=0)
            mean = total / max(len(use), 1)
            paths.append(pd.DataFrame({
                "target": target, "side": side, "session": np.arange(len(mean)) - len(mean) + 1,
                "line_M": np.cumsum(mean[:, 0]), "line_S": np.cumsum(mean[:, 1]),
                "volume": mean[:, 2]}))
    return {"sequence_beyond": pd.DataFrame(rows),
            "sequence_paths": pd.concat(paths, ignore_index=True)}
