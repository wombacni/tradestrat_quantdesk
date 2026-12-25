"""The readings of a forecast, the confirmatory family of 12 tests, and what is shown beside.

A reading is a weekly series, one value per event day. Its estimate is the mean over the event
days; its p is the larger of a Newey-West t-test and a bootstrap over blocks of three months.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np
import pandas as pd
from scipy import stats
from scipy.stats import rankdata
from tests_x_rs_short_map.evaluate import benjamini_hochberg

from .features import Sample, day_parts, day_rank
from .settings import CONFIG, PARENT

R, COSTS = CONFIG["read"], PARENT["costs"]
STEP = PARENT["lines"]["step"]
LEARNED = ("M1", "M2", "M3", "M3+")
SIMPLE = ("reversal", "lead")
GROUPS = PARENT["volatility"]["groups"]


# --------------------------------------------------------------------------------- one series
def newey_west_t(x: np.ndarray, lags: int) -> float:
    n = len(x)
    if n < lags + 3:
        return np.nan
    d = x - x.mean()
    var = (d @ d) / n
    for k in range(1, lags + 1):
        var += 2 * (1 - k / (lags + 1)) * (d[k:] @ d[:-k]) / n
    return float(x.mean() / np.sqrt(var / n)) if var > 0 else np.nan


def month_bootstrap(x: np.ndarray, month: np.ndarray, draws: int, seed: int) -> np.ndarray:
    """Means of the series when blocks of three months are drawn with replacement."""
    keys = np.unique(month)
    n, length = len(keys), R["block_months"]
    if n < 2 * length:
        return np.full(draws, np.nan)
    at = np.searchsorted(keys, month)
    total, count = np.bincount(at, weights=x), np.bincount(at)
    rng = np.random.default_rng(seed)
    starts = rng.integers(0, n - length + 1, size=(draws, int(np.ceil(n / length))))
    idx = (starts[:, :, None] + np.arange(length)).reshape(draws, -1)[:, :n]
    return total[idx].sum(axis=1) / count[idx].sum(axis=1)


def summarise(series: pd.Series, draws: int | None = None) -> dict:
    """``series``: weekly values, index = date. One-sided p for "above zero" (1 below it)."""
    s = series.dropna()
    x = s.to_numpy(dtype=float)
    if len(x) < 12:
        return {"mean": np.nan, "t": np.nan, "p": np.nan, "low": np.nan, "high": np.nan,
                "weeks": len(x)}
    month = (s.index.year * 12 + s.index.month).to_numpy()
    boot = month_bootstrap(x, month, draws or R["bootstrap_draws"], CONFIG["seed"])
    t = newey_west_t(x, R["newey_west_lags"])
    if x.mean() <= 0:
        p = 1.0
    else:
        p = max(float(stats.t.sf(t, len(x) - 1)), (1 + (boot <= 0).sum()) / (1 + len(boot)))
    return {"mean": float(x.mean()), "t": t, "p": p, "low": float(np.quantile(boot, 0.025)),
            "high": float(np.quantile(boot, 0.975)), "weeks": len(x)}


# ------------------------------------------------------------------------- readings of one day
def rank_correlation(a: np.ndarray, b: np.ndarray, least: int = 10) -> float:
    ok = np.isfinite(a) & np.isfinite(b)
    if ok.sum() < least:
        return np.nan
    x, y = rankdata(a[ok]), rankdata(b[ok])
    if x.std() < 1e-12 or y.std() < 1e-12:
        return 0.0                                      # no order at all: no skill
    return float(np.corrcoef(x, y)[0, 1])


def neutral(score: np.ndarray, s: Sample, rows: np.ndarray, month: bool = False) -> np.ndarray:
    """The forecast's rank by day after own volatility (its rank and the square) is taken out by a
    regression of that day. ``month``: the past month's return as well, a described figure only."""
    rank, out = day_rank(score, s.row[rows]), np.zeros(len(rows))
    for part in day_parts(s.row[rows]):
        v = s.vol[rows[part]].astype(float)
        a = [np.ones(len(v)), v, v * v]
        if month:
            r = s.simple["reversal"][rows[part]].astype(float)
            a += [r, r * r, v * r]
        a = np.column_stack(a)
        out[part] = rank[part] - a @ np.linalg.lstsq(a, rank[part], rcond=None)[0]
    return out


def tops(score: np.ndarray, s: Sample, rows: np.ndarray) -> np.ndarray:
    """True for the top tenth by forecast of each day, chosen among all eligible stocks."""
    out = np.zeros(len(rows), dtype=bool)
    for part in day_parts(s.row[rows]):
        order = part[np.lexsort((s.noise[rows[part]], score[part]))]
        out[order[-max(1, int(np.floor(R["top"] * len(part)))):]] = True
    return out


@dataclass
class Read:
    """``weekly``: event days x readings. ``top``: the top tenth, by row."""

    weekly: pd.DataFrame
    top: np.ndarray


def side_costs(third: np.ndarray) -> np.ndarray:
    """The parent's cost a side at the close, twice that in the lowest liquidity third."""
    c = COSTS["close"] / 1e4
    return np.where(third == 0, c * COSTS["lowest_third_factor"], c)


def read(score: np.ndarray, s: Sample, rows: np.ndarray, h: int) -> Read:
    """All readings of one forecast. ``score`` belongs to ``rows`` (whole days). A top tenth held
    H sessions is set against the one it replaces, H / 5 event days before."""
    f, e1, ev = s.f[h][rows], s.e1[h][rows], s.e_vol[h][rows]
    pick, slices = tops(score, s, rows), max(1, h // STEP)
    held: list[tuple[np.ndarray, np.ndarray]] = []       # per day (weight, cost a side) by stock
    out = {}
    for part in day_parts(s.row[rows]):
        r = rows[part]
        own, good = pick[part], np.isfinite(f[part])
        mine = part[own]
        w, cost = np.zeros(s.stocks), np.zeros(s.stocks)
        w[s.stock[rows[mine]]] = 1.0 / len(mine)
        cost[s.stock[rows[mine]]] = side_costs(s.third[rows[mine]])
        w0, c0 = held[-slices] if len(held) >= slices else (np.zeros(s.stocks), cost)
        held.append((w, cost))
        change = w - w0
        paid = float((np.where(change > 0, cost, c0) * np.abs(change)).sum())
        if not good.any():
            continue                                    # the outcome lies outside the period
        value = np.full(len(part), np.nan)
        value[good] = 2 * (rankdata(f[part][good]) - 0.5) / good.sum()        # 0 to 2
        top_good = own & good
        one = {"ic": rank_correlation(score[part], f[part]),
               "top_e1": np.nanmean(e1[mine]) if np.isfinite(e1[mine]).any() else np.nan,
               "top_vol": np.nanmean(ev[mine]) if np.isfinite(ev[mine]).any() else np.nan,
               "turnover": float(np.abs(change).sum()) / 2, "cost": paid,
               "best_tenth": float((value[top_good] > 1.8).mean()) if top_good.any() else np.nan,
               "worst_tenth": float((value[top_good] < 0.2).mean()) if top_good.any() else np.nan,
               "with_volatility": rank_correlation(score[part], s.vol[r]),
               "with_reversal": rank_correlation(score[part], s.simple["reversal"][r]),
               "with_lead": rank_correlation(score[part], s.simple["lead"][r])}
        one["top_net"], one["top_vol_net"] = one["top_e1"] - paid, one["top_vol"] - paid
        inside = [rank_correlation(score[part][s.fifth[r] == g], f[part][s.fifth[r] == g])
                  for g in range(GROUPS)]
        one |= {f"ic_vol{g}": v for g, v in enumerate(inside)}
        one["ic_same_vol"] = np.nanmean(inside) if np.isfinite(inside).any() else np.nan
        sides = np.abs(change).sum()
        for g in range(3):
            q = s.third[r] == g
            one[f"ic_third{g}"] = rank_correlation(score[part][q], f[part][q])
            own_e = e1[part][q & own]
            # the week's trading, priced at the cost of this third
            one[f"net_third{g}"] = (np.nanmean(own_e) - sides * side_costs(np.array([g]))[0]
                                    if np.isfinite(own_e).any() else np.nan)
        out[s.days[s.row[r[0]]]] = one
    return Read(pd.DataFrame.from_dict(out, orient="index"), pick)


# ------------------------------------------------------------------------ the 12 tests, verdicts
CHECKS = {"ic": ("ic_same_vol", [f"ic_third{g}" for g in range(3)]),
          "top_net": ("top_vol_net", [f"net_third{g}" for g in range(3)])}


def test_row(name: str, model: str, column: str, a: pd.DataFrame,
             b: pd.DataFrame | None = None, draws: int | None = None, margin: float = 0.0) -> dict:
    """One test: a weekly reading of a forecast, or its paired difference to another forecast, is
    above ``margin``. ``mean`` to ``high`` are after the margin, ``plain_`` before it. The checks
    of the verdict (year, thirds, volatility fifth) stay against zero."""
    def series(k):
        return a[k] if b is None else a[k] - b[k]
    x = series(column).dropna()
    same_vol, thirds = CHECKS[column]
    years = x.groupby(x.index.year).sum()
    rest = x[x.index.year != years.idxmax()] if len(years) else x
    return {"test": name, "model": model, "reading": column, **summarise(x - margin, draws),
            "margin": margin, **{f"plain_{k}": v for k, v in summarise(x, draws).items()
                                 if k in ("mean", "t", "p")},
            "without_best_year": float(rest.mean()) if len(rest) else np.nan,
            "same_volatility": float(series(same_vol).mean()),
            **{f"third_{k}": float(series(c).mean())
               for k, c in zip(("low", "mid", "high"), thirds, strict=True)},
            **{f"year_{y}": float(v.mean()) for y, v in x.groupby(x.index.year)}}


def family(reads: dict[str, Read], flat: dict[str, Read],
           draws: int | None = None) -> pd.DataFrame:
    """The confirmatory family: three tests for each learned model, Benjamini-Hochberg over all.
    ``flat``: the readings of the forecasts made neutral to volatility. Tests of a rank correlation
    use those: volatile stocks have a lower median return at the same mean, so preferring calm
    stocks earns a rank correlation and no money. The forecast as made stands beside (``raw_``).
    M3 and M3+ must exceed a margin, because their noise panels did not rule out a small bias."""
    out = []
    for m in LEARNED:
        if m not in reads:
            continue
        w, z, z0 = reads[m].weekly, flat[m].weekly, flat["M0"].weekly
        for name, own, x, base in (("rank correlation above zero", z, w["ic"], None),
                                   ("better than ridge", z, w["ic"] - reads["M0"].weekly["ic"],
                                    z0)):
            raw = summarise(x, draws)
            out.append(test_row(f"{m} {name}", m, "ic", own, base, draws, R["margins"][m])
                       | {"raw_mean": raw["mean"], "raw_t": raw["t"], "raw_p": raw["p"]})
        out.insert(-1, test_row(f"{m} top tenth after costs above zero", m, "top_net", w, None,
                                draws))
    t = pd.DataFrame(out)
    t["in_set"] = benjamini_hochberg(t["p"].to_numpy(dtype=float), R["false_discovery"])
    thirds = (t[["third_low", "third_mid", "third_high"]] > 0).sum(axis=1)
    t["passes"] = (t["in_set"] & (t["without_best_year"] > 0) & (thirds >= 2)
                   & (t["same_volatility"] > 0))
    t["verdict"] = np.where(t["passes"], "passes", "open")
    return t


def overview(reads: dict[str, Read], draws: int | None = None) -> pd.DataFrame:
    """One line per forecast with every reading of the plan."""
    out = []
    for m, r in reads.items():
        w, line = r.weekly, {"model": m}
        for k in ("ic", "ic_same_vol", "ic_both", "top_e1", "top_net", "top_vol_net"):
            if k not in w:                              # only on the models' own forecasts
                continue
            got = summarise(w[k], draws)
            line |= {k: got["mean"], f"{k}_t": got["t"], f"{k}_low": got["low"],
                     f"{k}_high": got["high"]}
        for k in ("turnover", "cost", "best_tenth", "worst_tenth", "with_volatility",
                  "with_reversal", "with_lead", *(f"ic_vol{g}" for g in range(GROUPS)),
                  *(f"ic_third{g}" for g in range(3)), *(f"net_third{g}" for g in range(3))):
            line[k] = float(w[k].mean())
        for y, own in w.groupby(w.index.year):
            line |= {f"ic_{y}": float(own["ic"].mean()), f"top_net_{y}":
                     float(own["top_net"].mean())}
        out.append(line)
    return pd.DataFrame(out)


def versus(reads: dict[str, Read], pairs, draws: int | None = None) -> pd.DataFrame:
    """Paired weekly differences ``a`` minus ``b`` of the rank correlation and of the top tenth."""
    out = []
    for a, b in pairs:
        if a in reads and b in reads:
            for k in ("ic", "top_e1", "top_net"):
                x = reads[a].weekly[k] - reads[b].weekly[k]
                out.append({"a": a, "b": b, "reading": k, **summarise(x, draws)})
    return pd.DataFrame(out, columns=["a", "b", "reading", "mean", "t", "p", "low", "high",
                                      "weeks"])
