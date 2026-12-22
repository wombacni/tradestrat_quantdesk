"""Proof that ``vecstats`` gives the numbers of statsmodels, and three facts about the tests.

    QUANTDESK_STORE=<store> <python> scripts/nl/tests_pairs_vecm/verify_stats.py

Compares on real windows (random development months, sectors and pairs; log adjusted closes,
read through ``guard.dev_panel``) and on made-up ones. Also: how often the VAR order is 1 on real
pairs, how often the literal and the textbook Johansen test decide differently there, the
rejection rate of the trace test on independent random walks, and the run time. **No return and
no performance number is computed anywhere here.** Result:
``docs/research/next-level/results/pairs_vecm/checks/verify_stats.json``.

The statsmodels calls (the references) are in this file only.
"""

from __future__ import annotations

import json
import sys
import time
import warnings
from collections import Counter
from pathlib import Path

import numpy as np
import statsmodels
from statsmodels.tsa.stattools import adfuller
from statsmodels.tsa.vector_ar.var_model import VAR
from statsmodels.tsa.vector_ar.vecm import VECM, _endog_matrices, _sij, coint_johansen

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from tests_pairs_vecm import ROOT, data, rule, select_pairs, vecstats  # noqa: E402

SEED = 20261222
TOLERANCE = 1e-6
REAL_GROUPS, PAIRS_PER_GROUP = 75, 20          # 1,500 real pairs
WALK_DRAWS = 20000
OUT = ROOT / "docs/research/next-level/results/pairs_vecm/checks/verify_stats.json"


class Tally:
    """Largest differences of numbers and number of differing decisions."""

    def __init__(self):
        self.values: dict[str, dict] = {}
        self.decisions: dict[str, dict] = {}
        self.adf_lags: dict[str, Counter] = {}      # which lag lengths the proof went through

    def value(self, name: str, ours, reference, relative: bool = False) -> None:
        """``relative``: the tolerance applies to |ours - ref| / |ref| (quantities of other
        scale than a test statistic or a probability), else to |ours - ref|."""
        ours = np.atleast_1d(np.asarray(ours, dtype=float))
        ref = np.atleast_1d(np.real(np.asarray(reference))).astype(float)
        diff = np.abs(ours - ref)
        rel = diff / np.maximum(np.abs(ref), 1e-12)
        over = ~((rel if relative else diff) <= TOLERANCE)      # a NaN counts as a difference
        row = self.values.setdefault(name, {"compared": 0, "max_abs": 0.0, "max_rel": 0.0,
                                            "over_tolerance": 0,
                                            "rule": "relative" if relative else "absolute"})
        row["compared"] += ref.size
        row["max_abs"] = float(max(row["max_abs"], np.nanmax(diff, initial=0.0)))
        row["max_rel"] = float(max(row["max_rel"], np.nanmax(rel, initial=0.0)))
        row["over_tolerance"] += int(over.sum())

    def decision(self, name: str, ours, reference) -> None:
        ours, ref = np.atleast_1d(ours), np.atleast_1d(reference)
        row = self.decisions.setdefault(name, {"compared": 0, "differ": 0})
        row["compared"] += ref.size
        row["differ"] += int((ours != ref).sum())

    def differences(self) -> int:
        return sum(r["differ"] for r in self.decisions.values())


# ------------------------------------------------------------------ the references
def sm_adf(x: np.ndarray, maxlag: int | None) -> tuple:
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", FutureWarning)
        out = adfuller(x, maxlag=maxlag, regression="c", autolag="BIC")
    return out[0], out[1], out[2]


def sm_trace_eig(xy: np.ndarray, k: int) -> np.ndarray:
    """Trace statistics from the eigenvalues inside statsmodels' VECM (textbook form)."""
    _, change, level, rest = _endog_matrices(xy.T, None, None, k, "co")
    eig = np.real(_sij(rest, change, level)[5])
    obs = change.shape[1]
    return np.array([-obs * np.log(1 - eig).sum(), -obs * np.log(1 - eig[1])])


def sm_johansen(xy: np.ndarray, k: int) -> tuple[np.ndarray, float]:
    """(trace statistics, largest imaginary part of the eigenvalues). numpy's ``eig`` returns a
    complex type and statsmodels casts it to real with a warning; the second number shows that
    nothing is lost."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore", np.exceptions.ComplexWarning)
        out = coint_johansen(xy, det_order=0, k_ar_diff=k)
    return out.lr1, float(np.abs(np.imag(out.eig)).max())


def sm_vecm(xy: np.ndarray, k: int, deterministic: str) -> dict:
    r = VECM(xy, k_ar_diff=k, coint_rank=1, deterministic=deterministic).fit()
    return {"beta2": np.real(r.beta[1, 0]), "se_beta2": np.real(r.stderr_beta[1, 0]),
            "p_beta2": np.real(r.pvalues_beta[1, 0]), "alpha": np.real(r.alpha[:, 0]),
            "se_alpha": np.real(r.stderr_alpha[:, 0]),
            "p_alpha": np.real(r.pvalues_alpha[:, 0])}


RELATIVE = ("beta2", "se_beta2", "alpha", "se_alpha")


def compare_window(values: np.ndarray, pairs: np.ndarray, tally: Tally,
                   rng: np.random.Generator, orders: Counter) -> None:
    """Every number of ``vecstats`` on one window against statsmodels, and the decisions."""
    used = np.unique(pairs)
    for maxlag, tag in ((rule.RULE["adf_maxlag"], "adf10"), (None, "adf_default")):
        ours = vecstats.adf(values, maxlag)
        ref = np.array([sm_adf(values[:, j], maxlag) for j in used])
        tally.value(f"{tag}_statistic", ours["statistic"][used], ref[:, 0])
        tally.value(f"{tag}_p", ours["pvalue"][used], ref[:, 1])
        tally.decision(f"{tag}_lag", ours["lag"][used], ref[:, 2].astype(int))
        tally.adf_lags.setdefault(tag, Counter()).update(ref[:, 2].astype(int).tolist())
        tally.decision(f"{tag}_p>0.05", ours["pvalue"][used] > rule.RULE["adf_level"],
                       ref[:, 1] > rule.RULE["adf_level"])
        tally.decision(f"{tag}_p_rounded>0.05", np.round(ours["pvalue"][used], 3) > 0.05,
                       np.round(ref[:, 1], 3) > 0.05)

    xy = [values[:, pair] for pair in pairs]
    bic = vecstats.var_bic(values, pairs, rule.RULE["var_max_order"])
    ours_1 = vecstats.var_order(bic, 1)       # the rule: 1 to 10
    ours_0 = vecstats.var_order(bic, 0)       # select_order(...).bic: 0 to 10
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        chosen = [VAR(one).select_order(maxlags=10) for one in xy]
    ref_bic = np.array([c.ics["bic"] for c in chosen])
    tally.value("var_bic", bic, ref_bic)
    tally.decision("var_order_1_to_10", ours_1, ref_bic[:, 1:].argmin(axis=1) + 1)
    tally.decision("var_order_0_to_10", ours_0, [c.bic for c in chosen])
    orders.update(ours_1.tolist())

    lag_sets = {"k=p-1": ours_1 - 1, "k=p(printed)": ours_0,
                "k=random": rng.integers(0, 11, len(pairs))}
    for lags in lag_sets.values():
        textbook = vecstats.johansen_trace(values, pairs, lags)
        literal = vecstats.johansen_trace(values, pairs, lags, literal=True)
        lit = [sm_johansen(one, int(k)) for one, k in zip(xy, lags, strict=True)]
        ref_lit = np.array([trace for trace, _ in lit])
        ref_text = np.array([sm_trace_eig(one, 0) if k == 0 else trace
                             for one, k, (trace, _) in zip(xy, lags, lit, strict=True)])
        imag = np.array([part for _, part in lit])
        tally.value("reference_eig_imaginary_part", np.zeros(len(imag)), imag)
        for name, mine, ref in (("textbook", textbook, ref_text), ("literal", literal, ref_lit)):
            tally.value(f"trace_{name}", mine, ref)
            tally.decision(f"{name}_rank_exactly_one", rule.rank_exactly_one(mine),
                           rule.rank_exactly_one(ref))
            tally.decision(f"{name}_rank_counted", rule.rank_counted(mine), rule.rank_counted(ref))
        for det, constant in (("co", True), ("n", False)):
            mine = vecstats.reduced_rank(values, pairs, lags, constant=constant)
            refs = [sm_vecm(one, int(k), det) for one, k in zip(xy, lags, strict=True)]
            ref = {name: np.array([r[name] for r in refs]) for name in refs[0]}
            for name in ref:
                tally.value(f"{det}_{name}", mine[name], ref[name], relative=name in RELATIVE)
            a = rule.vecm_filters(mine["beta2"], mine["alpha"], mine["p_alpha"])
            b = rule.vecm_filters(ref["beta2"], ref["alpha"], ref["p_alpha"])
            for flag in ("beta_ok", "correcting", "not_wrong", "half_life_ok", "keep"):
                tally.decision(f"{det}_{flag}", a[flag], b[flag])
            tally.decision(f"{det}_printed_filter",
                           rule.printed_filter(mine["alpha"], mine["p_alpha"]),
                           rule.printed_filter(ref["alpha"], ref["p_alpha"]))


# ------------------------------------------------------------------ made-up windows
def _vecm_path(rng, n: int, alpha, beta: float, noise: float, start) -> np.ndarray:
    """x, y following dz = alpha (x - beta y - c) + noise: an error-correction model."""
    z = np.zeros((n, 2))
    z[0] = start
    c = start[0] - beta * start[1]
    shocks = rng.normal(0, noise, (n, 2))
    for t in range(1, n):
        gap = z[t - 1, 0] - beta * z[t - 1, 1] - c
        z[t] = z[t - 1] + np.asarray(alpha) * gap + shocks[t]
    return z


def _ar_diff(rng, n: int, lag: int, weight: float, noise: float, start: float) -> np.ndarray:
    """A level whose changes follow d_t = weight d_{t-lag} + e."""
    burn = 100
    d = rng.normal(0, noise, n + burn)
    for t in range(lag, len(d)):
        d[t] += weight * d[t - lag]
    return start + np.cumsum(d[burn:])


def made_up(rng: np.random.Generator, per_family: dict | None = None):
    """Yields (family, window, pairs): 800 pairs by default, in windows of up to 25 pairs."""
    per_family = per_family or {"walks": 150, "cointegrated": 200, "near_i2": 100,
                                "autocorrelated": 250, "scales": 100}

    def one(family: str, i: int, n: int) -> np.ndarray:
        level = rng.uniform(1.0, 7.0, 2)
        noise = rng.uniform(0.005, 0.04, 2)
        if family == "walks":
            drift = rng.normal(0, 0.001, 2)
            return level + np.cumsum(drift + rng.normal(0, noise, (n, 2)), axis=0)
        if family == "cointegrated":
            a, b = rng.uniform(0.01, 0.3, 2)
            alpha = [(-a, 0), (0, b), (-a, b), (a * 0.05, 0), (0, -b * 0.05), (-a, -b * 0.2)][i % 6]
            return _vecm_path(rng, n, alpha, rng.uniform(0.3, 2.5), noise[0], level)
        if family == "near_i2":
            phi = rng.uniform(0.9, 0.995, 2)
            return np.column_stack([_ar_diff(rng, n, 1, phi[j], noise[j] / 10, level[j])
                                    for j in range(2)])
        if family == "autocorrelated":
            order = i % 10 + 1                  # VAR in levels of this order: lag p-1 of changes
            lag = max(order - 1, 1)
            weight = (0.0 if order == 1 else rng.uniform(0.45, 0.75)) * rng.choice([-1, 1])
            return np.column_stack([_ar_diff(rng, n, lag, weight, noise[j], level[j])
                                    for j in range(2)])
        scale = 10.0 ** rng.uniform(-3, 3, 2)
        base = (_vecm_path(rng, n, (-0.1, 0.05), 1.0, 0.02, level) if i % 2
                else level + np.cumsum(rng.normal(0, 0.02, (n, 2)), axis=0))
        return base * scale + rng.uniform(-3, 3, 2) * scale

    for family, count in per_family.items():
        for first in range(0, count, 25):
            n = int(rng.choice([249, 250, 251, 252, 253])) if family == "cointegrated" else 252
            block = [one(family, i, n) for i in range(first, min(first + 25, count))]
            values = np.concatenate(block, axis=1)
            pairs = np.arange(values.shape[1]).reshape(-1, 2)
            flip = rng.random(len(pairs)) < 0.3       # either series may come first
            pairs[flip] = pairs[flip, ::-1]
            yield family, values, pairs


# ------------------------------------------------------------------ real windows
def development_stocks() -> tuple:
    from bench import guard

    panel = guard.dev_panel("pairs_vecm", data.fetch_stocks)
    s = select_pairs.stocks_of(panel)
    rows = select_pairs.refresh_rows(s.days)
    first_cohort = np.datetime64("2004-08-01")          # Q7
    return s, rows[s.days.to_numpy()[rows] >= first_cohort]


def real_sample(s, rows, rng):
    """Yields (label, window, pairs): random refresh days, sectors and pairs."""
    groups = []
    for f in rows:
        for sector, cols in select_pairs.sector_groups(s, select_pairs.eligible(s, f)).items():
            groups.append((f, sector, cols))
    for at in rng.choice(len(groups), REAL_GROUPS, replace=False):
        f, sector, cols = groups[at]
        pairs = select_pairs.all_pairs(len(cols))
        keep = rng.choice(len(pairs), min(PAIRS_PER_GROUP, len(pairs)), replace=False)
        yield f"{s.days[f].date()} {sector}", select_pairs.log_window(s, f, cols), pairs[keep]


def survey_real(s, rows) -> dict:
    """Counts over **all** eligible pairs of every development refresh day."""
    count: Counter = Counter()
    orders: Counter = Counter()
    for f in rows:
        for cols in select_pairs.sector_groups(s, select_pairs.eligible(s, f)).values():
            window = select_pairs.log_window(s, f, cols)
            pairs = select_pairs.all_pairs(len(cols))
            stationary = vecstats.adf(window, rule.RULE["adf_maxlag"])["pvalue"]
            unit = (stationary[pairs] > rule.RULE["adf_level"]).all(axis=1)
            order = vecstats.var_order(vecstats.var_bic(window, pairs), 1)
            textbook = rule.rank_exactly_one(vecstats.johansen_trace(window, pairs, order - 1))
            literal = rule.rank_exactly_one(
                vecstats.johansen_trace(window, pairs, order - 1, literal=True))
            orders.update(order[unit].tolist())
            count["pairs"] += len(pairs)
            count["order_1"] += int((order == 1).sum())
            count["adf_pass"] += int(unit.sum())
            count["adf_pass_order_1"] += int((order[unit] == 1).sum())
            count["textbook_rank_1"] += int(textbook[unit].sum())
            count["literal_rank_1"] += int(literal[unit].sum())
            count["textbook_only"] += int((textbook & ~literal)[unit].sum())
            count["literal_only"] += int((literal & ~textbook)[unit].sum())
    return {"refresh_days": len(rows), **count,
            "share_order_1_all_pairs": count["order_1"] / count["pairs"],
            "share_order_1_adf_pass": count["adf_pass_order_1"] / count["adf_pass"],
            "orders_adf_pass": {str(k): v for k, v in sorted(orders.items())},
            "decisions_differ_share_adf_pass":
                (count["textbook_only"] + count["literal_only"]) / count["adf_pass"]}


# ------------------------------------------------------------------ size of the test
def random_walks(rng, draws: int = WALK_DRAWS, days: int = 252) -> dict:
    """Rejection of "no cointegration" on independent driftless random walks."""
    count: Counter = Counter()
    for first in range(0, draws, 100):
        size = min(100, draws - first)
        values = np.cumsum(rng.standard_normal((days, 2 * size)), axis=0)
        pairs = np.arange(2 * size).reshape(-1, 2)
        order = vecstats.var_order(vecstats.var_bic(values, pairs), 1)
        count["order_1"] += int((order == 1).sum())
        for lag_tag, lags in (("k0", np.zeros(size, int)), ("kbic", order - 1)):
            seen = {}
            for name, literal in (("textbook", False), ("literal", True)):
                trace = vecstats.johansen_trace(values, pairs, lags, literal=literal)
                count[f"{lag_tag}_{name}_trace0_above"] += int(
                    (trace[:, 0] > rule.RULE["trace_crit"][0]).sum())
                seen[name] = rule.rank_exactly_one(trace)
                count[f"{lag_tag}_{name}_rank_exactly_one"] += int(seen[name].sum())
            count[f"{lag_tag}_forms_differ_rank_exactly_one"] += int(
                (seen["textbook"] != seen["literal"]).sum())
    return {"draws": draws, "days": days,
            **{f"share_{k}": v / draws for k, v in count.items()}}


# ------------------------------------------------------------------ time
def all_statistics(window: np.ndarray, pairs: np.ndarray) -> None:
    """What the selection computes for one group."""
    vecstats.adf(window, rule.RULE["adf_maxlag"])
    order = vecstats.var_order(vecstats.var_bic(window, pairs), 1)
    vecstats.reduced_rank(window, pairs, order - 1)


def timing(rng, s=None, rows=None) -> dict:
    values = np.cumsum(rng.standard_normal((252, 142)) * 0.01, axis=0) + 4.0
    pairs = select_pairs.all_pairs(142)
    start = time.perf_counter()
    all_statistics(values, pairs)
    out = {"made_up_pairs": len(pairs), "made_up_seconds": time.perf_counter() - start}
    if s is not None:
        f = rows[-1]
        groups = list(select_pairs.sector_groups(s, select_pairs.eligible(s, f)).values())
        start = time.perf_counter()
        total = 0
        for cols in groups:
            pairs = select_pairs.all_pairs(len(cols))
            total += len(pairs)
            all_statistics(select_pairs.log_window(s, f, cols), pairs)
        out |= {"real_day": str(s.days[f].date()), "real_pairs": total,
                "real_seconds": time.perf_counter() - start}
    return out


def main() -> None:
    started = time.perf_counter()
    rng = np.random.default_rng(SEED)
    tallies = {"real": Tally(), "made_up": Tally()}
    orders = {"real": Counter(), "made_up": Counter()}
    pairs_done: Counter = Counter()

    for family, values, pairs in made_up(rng):
        compare_window(values, pairs, tallies["made_up"], rng, orders["made_up"])
        pairs_done[family] += len(pairs)
    print(f"made-up done, {time.perf_counter() - started:.0f} s", flush=True)

    s, rows = development_stocks()
    for _, values, pairs in real_sample(s, rows, rng):
        compare_window(values, pairs, tallies["real"], rng, orders["real"])
        pairs_done["real"] += len(pairs)
    print(f"real done, {time.perf_counter() - started:.0f} s", flush=True)

    result = {
        "seed": SEED, "tolerance": TOLERANCE,
        "versions": {"numpy": np.__version__, "statsmodels": statsmodels.__version__},
        "pairs_compared": {"real": pairs_done.pop("real"),
                           "made_up": sum(pairs_done.values()), "families": dict(pairs_done)},
        "decision_differences": {k: t.differences() for k, t in tallies.items()},
        "values_over_tolerance": {k: sum(r["over_tolerance"] for r in t.values.values())
                                  for k, t in tallies.items()},
        "orders_in_proof": {k: {str(p): n for p, n in sorted(c.items())}
                            for k, c in orders.items()},
        "adf_lags_in_proof": {k: {tag: {str(i): n for i, n in sorted(c.items())}
                                  for tag, c in t.adf_lags.items()}
                              for k, t in tallies.items()},
        "values": {k: t.values for k, t in tallies.items()},
        "decisions": {k: t.decisions for k, t in tallies.items()},
        "real_pairs_survey": survey_real(s, rows),
        "random_walks": random_walks(np.random.default_rng(SEED + 1)),
        "timing": timing(np.random.default_rng(SEED + 2), s, rows),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(result, indent=1) + "\n")

    for source, tally in tallies.items():
        print(f"\n{source}: {result['pairs_compared'][source]} pairs, "
              f"{tally.differences()} decision differences")
        for name, row in tally.values.items():
            print(f"  {name:24s} n={row['compared']:6d} max_abs={row['max_abs']:.2e} "
                  f"max_rel={row['max_rel']:.2e} over={row['over_tolerance']}")
        differ = {k: v for k, v in tally.decisions.items() if v["differ"]}
        print(f"  decisions compared: {sum(v['compared'] for v in tally.decisions.values())}, "
              f"differing: {differ or 'none'}")
    for key in ("orders_in_proof", "adf_lags_in_proof", "real_pairs_survey", "random_walks",
                "timing"):
        print(key, json.dumps(result[key]))
    print(f"total {time.perf_counter() - started:.0f} s; written {OUT}")


if __name__ == "__main__":
    main()
