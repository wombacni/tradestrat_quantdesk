"""Contrasts, placebo runs and verdicts of the filters (plan, sections 4 to 6)."""

from __future__ import annotations

import numpy as np
import pandas as pd
from tests_x_rs_onset_map import stats

from .measures import DAILY, INTRADAY, Measures, answers
from .panel import CONFIG, SAMPLES, Study

KEYS = ["family", "cell", "reading"]
READINGS = (("e2_126", 126, 1), ("e2_252", 252, 1), ("best", 252, 2))
INTRADAY_READINGS = (("e2_126", 126, 3), ("best", 252, 3))
LEAST = CONFIG["least_months"]


def contrast(flag, value, month, unpaired: bool = False) -> np.ndarray:
    """Monthly mean of "yes" minus mean of "no", for the months with both. ``unpaired`` (MARKET):
    a single number, the mean of the monthly means of "yes" minus that of "no"."""
    ok = np.isfinite(flag) & np.isfinite(value)
    if not ok.any():
        return np.zeros(0)
    f, v, m = flag[ok], value[ok], month[ok] - month[ok].min()
    n = np.bincount(m).astype(float)
    n1 = np.bincount(m, weights=f)
    s, s1 = np.bincount(m, weights=v), np.bincount(m, weights=f * v)
    n0, s0 = n - n1, s - s1
    if unpaired:
        yes, no = n1 > 0.5, n0 > 0.5
        if yes.sum() < LEAST or no.sum() < LEAST:
            return np.zeros(0)
        return np.array([(s1[yes] / n1[yes]).mean() - (s0[no] / n0[no]).mean()])
    both = (n1 > 0.5) & (n0 > 0.5)
    return s1[both] / n1[both] - s0[both] / n0[both]


def mean_or_nan(series: np.ndarray, unpaired: bool) -> float:
    return float(series.mean()) if len(series) >= (1 if unpaired else LEAST) else np.nan


class Base:
    """The events of one base with their outcomes, answers and what a placebo run needs."""

    def __init__(self, study: Study, m: Measures, name: str, intraday: bool):
        e = study.bases[name]
        given = {k: ("daily", v) for k, v in answers(m, e, DAILY).items()}
        if intraday:
            given |= {k: ("intraday", v) for k, v in answers(m, e, INTRADAY).items()}
        first = CONFIG["first_year"]
        keep = study.f.year[e.t] >= first
        self.name = name
        self.t, self.i = e.t[keep], e.i[keep]
        self.kind = {k: v[0] for k, v in given.items()}
        self.answer = {k: v[1][keep] for k, v in given.items()}
        self.value = {k: v[keep] for k, v in study.values(e).items()}
        self.month = study.f.month[self.t]
        self.year = study.f.year[self.t]
        self.ok = {(s, h): study.periods.ok(s, h)[self.t]
                   for s in (*SAMPLES, "intraday") for h in CONFIG["horizons"]}
        self.sector = study.panel.data.sector[self.t, self.i]
        # the sector line's sign per day and sector (whole sector), for the SECTOR placebo
        f = study.f
        step = np.log1p(f.sector_mean) - np.log1p(f.r_spy)[:, None]
        line = np.cumsum(np.where(np.isfinite(step), step, 0.0), axis=0)
        w = 63
        u = np.arange(w, dtype=float)[::-1] - (w - 1) / 2
        slope = sum(u[j] * np.vstack([np.zeros((j, line.shape[1])), line[:len(line) - j]])
                    for j in range(w))
        self.codes = np.array(f.codes)
        self.sector_up = (slope > 0)[self.t]                 # event x sector
        market = m.market_distance()
        self.market_up = np.where(np.isfinite(market), market > 0, np.nan)

    # ------------------------------------------------------------------------------- placebo
    def shuffled(self, rng: np.random.Generator) -> dict[str, np.ndarray]:
        """Every filter's answers taken from another stock (SECTOR: another sector; MARKET: the
        state series shifted in a circle)."""
        out = {}
        years = np.unique(self.year)
        size = int(self.i.max()) + 1
        partner = np.empty(len(self.i), dtype=int)
        other = np.empty(len(self.i), dtype=int)
        for y in years:
            own = self.year == y
            stocks, at = np.unique(self.i[own], return_inverse=True)
            partner[own] = rng.permutation(stocks)[at]
            place = rng.permutation(len(self.codes))
            other[own] = place[np.searchsorted(self.codes, self.sector[own])]
        span = int(self.t.max()) + 1
        base = (self.year - years[0]).astype(np.int64) * size
        want = (base + partner) * span + self.t
        for name, answer in self.answer.items():
            have = np.isfinite(answer)
            if name == "SECTOR":
                out[name] = np.where(have, self.sector_up[np.arange(len(other)), other], np.nan)
                continue
            if name == "MARKET":
                n = len(self.market_up)
                k = int(rng.integers(252, n - 252))
                out[name] = self.market_up[(self.t - k) % n]
                continue
            key = (base[have] + self.i[have]) * span + self.t[have]
            order = np.argsort(key)
            key, given = key[order], answer[have][order]
            out[name] = np.full(len(answer), np.nan)
            if not len(key):
                continue
            after = np.searchsorted(key, want)
            a, b = np.maximum(after - 1, 0), np.minimum(after, len(key) - 1)
            group = want // span
            good_a, good_b = key[a] // span == group, key[b] // span == group
            gap_a = np.where(good_a, np.abs(want - key[a]), np.iinfo(np.int64).max)
            gap_b = np.where(good_b, np.abs(key[b] - want), np.iinfo(np.int64).max)
            pick = np.where(gap_a <= gap_b, a, b)
            out[name] = np.where(have & (good_a | good_b), given[pick], np.nan)
        return out


def tests_of(kind: str):
    return READINGS if kind == "daily" else INTRADAY_READINGS


def means(base: Base, given: dict[str, np.ndarray]) -> dict:
    """(family, cell, reading, sample) -> estimate."""
    out = {}
    for name, flag in given.items():
        kind = base.kind[name]
        samples = ("search", "held") if kind == "daily" else ("intraday",)
        for reading, h, family in tests_of(kind):
            for sample in samples:
                ok = base.ok[sample, h]
                series = contrast(flag[ok], base.value[reading][ok], base.month[ok],
                                  name == "MARKET")
                out[family, f"{base.name}:{name}", reading, sample] = \
                    mean_or_nan(series, name == "MARKET")
    return out


def table_of(study: Study, bases: list[Base]) -> pd.DataFrame:
    """One row per test: every sample's estimate, interval, months; and the tails beside it."""
    rows = []
    for base in bases:
        for name, flag in base.answer.items():
            kind, unpaired = base.kind[name], name == "MARKET"
            for reading, h, family in tests_of(kind):
                row = {"family": family, "cell": f"{base.name}:{name}", "reading": reading,
                       "horizon": h}
                for sample in (SAMPLES if kind == "daily" else ("intraday",)):
                    ok = base.ok[sample, h]
                    args = (flag[ok], base.month[ok])
                    series = contrast(args[0], base.value[reading][ok], args[1], unpaired)
                    got = stats.estimate(series, stats.block_length(h))
                    if unpaired:
                        got = {**got, "low": np.nan, "high": np.nan}
                    row |= {f"mean_{sample}": mean_or_nan(series, unpaired),
                            f"low_{sample}": got["low"], f"high_{sample}": got["high"],
                            f"months_{sample}": len(series)}
                    good = np.isfinite(args[0]) & np.isfinite(base.value[reading][ok])
                    row[f"events_{sample}"] = int(good.sum())
                    row[f"yes_{sample}"] = float(args[0][good].mean()) if good.any() else np.nan
                    if reading == "best":
                        tail = base.value["best"][ok] - base.value["worst"][ok]
                        row[f"best_minus_worst_{sample}"] = mean_or_nan(
                            contrast(args[0], tail, args[1], unpaired), unpaired)
                rows.append(row)
    return pd.DataFrame(rows)


def placebo_p(real: float, runs: np.ndarray) -> tuple[float, float]:
    """(two-sided p around the runs' mean, one-sided p in the direction of the estimate's sign,
    counted from zero)."""
    x = runs[np.isfinite(runs)]
    if not np.isfinite(real) or not len(x):
        return 1.0, 1.0
    mid, side = x.mean(), 1.0 if real >= 0 else -1.0
    return (float((1 + (np.abs(x - mid) >= abs(real - mid) - 1e-12).sum()) / (1 + len(x))),
            float((1 + (side * x >= side * real - 1e-12).sum()) / (1 + len(x))))


def judge(table: pd.DataFrame, runs: pd.DataFrame) -> pd.DataFrame:
    """p-values from the placebo runs (``runs``: one column per (family, cell, reading, sample)) and
    the verdicts: families 1, 2 and 4 with halves, family 3 on the whole block."""
    out = table.copy()
    for col in ("p", "p_held"):
        out[col] = 1.0
    for k, row in out.iterrows():
        key = (row["family"], row["cell"], row["reading"])
        sample = "intraday" if row["family"] == 3 else "search"
        if (*key, sample) in runs:
            out.loc[k, "p"] = placebo_p(row[f"mean_{sample}"], runs[(*key, sample)].to_numpy())[0]
        if (*key, "held") in runs:
            out.loc[k, "p_held"] = placebo_p(row["mean_held"], runs[(*key, "held")].to_numpy())[1]
    out["passes"], out["verdict"] = False, "noise"
    for family, own in out.groupby("family"):
        good = stats.benjamini_hochberg(own["p"].to_numpy(), CONFIG["false_discovery"])
        out.loc[own.index, "passes"] = good
        if family == 3:
            out.loc[own.index[good], "verdict"] = "to confirm"
            continue
        same = (np.sign(own["mean_search"]) == np.sign(own["mean_held"])).to_numpy()
        held = (own["p_held"] <= CONFIG["held_p"]).to_numpy()
        best = "hint" if family == 4 else "holds"
        out.loc[own.index[good & same & held], "verdict"] = best
        out.loc[own.index[good & same & ~held], "verdict"] = "hint"
    main = out["family"] != 3
    out["for_its_reason"] = np.where(main, out.get("mean_search", np.nan),
                                     out.get("mean_intraday", np.nan)) > 0
    separates = (out["reading"] == "best") & (out["verdict"] == "holds") & out["for_its_reason"]
    if "best_minus_worst_search" in out:
        separates &= (out["best_minus_worst_search"] > 0) & (out["best_minus_worst_held"] > 0)
    out["separates_winners"] = separates
    return out


def pair_cells(judged: pd.DataFrame, bases: list[Base]) -> list[tuple[Base, str, str]]:
    """At most ten pairs of filters that hold in the direction of their reason, within a base."""
    good = judged[(judged["verdict"] == "holds") & judged["for_its_reason"]
                  & judged["family"].isin([1, 2])]
    best = good.groupby("cell")["p"].min()
    found = []
    for base in bases:
        own = [(c.split(":")[1], p) for c, p in best.items() if c.split(":")[0] == base.name]
        found += [(pa + pb, base.name, a, b) for k, (a, pa) in enumerate(own)
                  for b, pb in own[k + 1:]]
    by = {b.name: b for b in bases}
    return [(by[n], a, b) for _, n, a, b in sorted(found)[:CONFIG["pairs"]]]


def pair_answer(given: dict, a: str, b: str) -> np.ndarray:
    x, y = given[a], given[b]
    return np.where(np.isfinite(x) & np.isfinite(y), (x > 0.5) & (y > 0.5), np.nan)


def payoffs(bases: list[Base], draws: int = stats.DRAWS) -> pd.DataFrame:
    """Payoff shape of both sides of every filter (f^M and e1), whole period and from 2011."""
    rows = []
    for base in bases:
        for name, flag in base.answer.items():
            samples = ("all", "late") if base.kind[name] == "daily" else ("intraday",)
            for h in CONFIG["horizons"]:
                for sample in samples:
                    for side, want in (("yes", 1.0), ("no", 0.0)):
                        use = base.ok[sample, h] & (flag == want)
                        for value in ("fM", "e1"):
                            got = stats.payoff(base.value[f"{value}_{h}"][use], base.month[use],
                                               stats.block_length(h), draws)
                            rows.append({"cell": f"{base.name}:{name}", "side": side, "horizon": h,
                                         "sample": sample, "value": value, **got})
    return pd.DataFrame(rows)


def winners(bases: list[Base]) -> pd.DataFrame:
    """Precision, recall inside the base, lift and the worst tail per side."""
    rows = []
    for base in bases:
        for name, flag in base.answer.items():
            for sample in ("all", "late") if base.kind[name] == "daily" else ("intraday",):
                ok = base.ok[sample, 252] & np.isfinite(base.value["best"]) & np.isfinite(flag)
                best, worst = base.value["best"][ok], base.value["worst"][ok]
                yes = flag[ok] > 0.5
                for side, own in (("yes", yes), ("no", ~yes)):
                    if own.any():
                        rows.append({"cell": f"{base.name}:{name}", "side": side, "sample": sample,
                                     "events": int(own.sum()), "precision": best[own].mean(),
                                     "worst_share": worst[own].mean(),
                                     "recall": best[own].sum() / max(best.sum(), 1),
                                     "lift_over_base": best[own].mean() / max(best.mean(), 1e-12)})
    return pd.DataFrame(rows)
