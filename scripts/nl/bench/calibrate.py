"""Calibration of the acceptance bar (PROTOCOL.md section 6) on simulated data with known truth.

Every candidate comes from ``bench.simulate.make_candidate``: 12 cells, 10 instruments,
development 10/15/25 years, locked 4 years, replication 15 years, 5 bp a side, lag 1. It is
judged by ``bench.tier.check`` on numbers computed with the same calls ``tier.from_results``
makes, under two headlines (``grid_average``, ``walk_forward``: 5 training years, plateau choice,
switch cost 10 bp) and, for comparison only, a ``cheating`` one: the best cell in sample presented
as the only trial. Criteria 1, 8 and 9 are judgements or implementation checks and are SET AS
SATISFIED, so every rate is conditional on them (an upper bound). The thresholds are the frozen
ones of ``tier.py``; nothing here changes them.

Scenarios: A no edge (true net Sharpe exactly 0), B raw rules with their cost drag, C beta only,
D planted alpha (grid-average true Sharpe 0.3 to 1.0, plateau or hill), E planted diversifier
(correlation 0 to a benchmark with premium Sharpe 0.4), F the real engine end to end.

Reproduce, from the repository root (PY = the project's Python, OUT = any scratch directory).
Master seed 20261222; candidate i of a setting uses
``SeedSequence(20261222, spawn_key=(scenario number, dev years, 1000*Sharpe or 9999, shape, i))``.

    PY scripts/nl/bench/calibrate.py run --out OUT --shard 0/2    # resumable, finished chunks
    PY scripts/nl/bench/calibrate.py run --out OUT --shard 1/2    # are kept; 2 processes
    PY scripts/nl/bench/calibrate.py engine --out OUT             # scenario F
    PY scripts/nl/bench/calibrate.py report --out OUT             # docs/.../bench/validation.json
"""

# ruff: noqa: E402  (the thread limits must be set before numpy is imported)
from __future__ import annotations

import os

for _name in ("OMP_NUM_THREADS", "VECLIB_MAXIMUM_THREADS", "OPENBLAS_NUM_THREADS",
              "MKL_NUM_THREADS"):
    os.environ.setdefault(_name, "1")  # one core per process

import argparse
import dataclasses
import json
import math
import sys
import time
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[3]
for _p in (str(ROOT / "scripts" / "nl"), str(ROOT)):
    if _p not in sys.path:
        sys.path.insert(0, _p)

from bench import engine, stats, tier, validate
from bench import simulate as sim
from bench.panel import synthetic_panel
from quantdesk.validation import annual_sharpe, combo_key

MASTER_SEED = 20261222
PPY = sim.PPY
N_ASSETS, BPS, BORROW_BPS, LAG = 10, 5.0, 50.0, 1
YEARS_LOCKED, YEARS_REPLICATION = 4, 15
DEV_YEARS = (10, 15, 25)
SWITCH_COST_BPS = 10.0
CHUNK = 200
HEADLINES = ("grid_average", "walk_forward", "cheating")
NO_EDGE = (("random_timing", "long_flat"), ("random_timing", "long_short"),
           ("random_rotation", "top_k"), ("price_rules", "tsmom"), ("price_rules", "ma"),
           ("price_rules", "tsmom_ls"), ("price_rules", "ma_ls"))
BETA_ONLY = (("beta_only", "timing"), ("beta_only", "rotation"))
# criteria 1, 8 and 9 are not statistics: set as satisfied, rates are conditional on that
ASSUMED = {"whole_share_sharpe": 1.0, "reimpl_correlation": 1.0, "reimpl_sharpe_gap": 0.0}
SCENARIO_NO = {"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6}
SHAPE_NO = {"plateau": 0, "hill": 1}
VALIDATION = ROOT / "docs" / "research" / "next-level" / "bench" / "validation.json"


# ------------------------------------------------------------------------------- the settings
@dataclasses.dataclass(frozen=True)
class Setting:
    scenario: str
    dev: int
    sharpe: float | None          # true Sharpe of the grid average; None = the raw rule
    shape: str = "plateau"
    n: int = 1001

    @property
    def name(self) -> str:
        level = "raw" if self.sharpe is None else f"{round(1000 * self.sharpe):04d}"
        return f"{self.scenario}_dev{self.dev}_s{level}_{self.shape}"

    @property
    def pairs(self):
        return BETA_ONLY if self.scenario == "C" else NO_EDGE


def all_settings() -> list[Setting]:
    out = []
    for dev in DEV_YEARS:
        out.append(Setting("A", dev, 0.0, n=3010))
        out.append(Setting("B", dev, None, n=1001))
        out.append(Setting("C", dev, None, n=1000))
        out += [Setting("D", dev, s, shape) for s in (0.3, 0.5, 0.8, 1.0)
                for shape in ("plateau", "hill")]
        out += [Setting("E", dev, s) for s in (0.0, 0.3, 0.5, 0.8, 1.0)]
    return out


def seed_of(setting: Setting, i: int) -> np.random.SeedSequence:
    level = 9999 if setting.sharpe is None else round(1000 * setting.sharpe)
    return np.random.SeedSequence(MASTER_SEED, spawn_key=(
        SCENARIO_NO[setting.scenario], setting.dev, level, SHAPE_NO[setting.shape], i))


@cache
def average_per_unit(family: str, variant: str, shape: str, corr: float | None,
                     pop_paths: int = sim.POP_PATHS) -> float:
    """True Sharpe of the grid average when the cell target is 1 (it is linear in the target)."""
    params = sim.make_params()
    pop = sim.population(family, variant, N_ASSETS, params=params, bps=BPS,
                         borrow_bps=BORROW_BPS, lag=LAG, n_paths=pop_paths)
    bench_mu = params["premium_sharpe"] * params["mkt_vol"] / PPY
    return sim._truth(pop, 1.0, shape, corr, bench_mu)[1]["average_sharpe"]


def draw(setting: Setting, i: int, years_locked: int = YEARS_LOCKED,
         years_replication: int = YEARS_REPLICATION,
         pop_paths: int = sim.POP_PATHS) -> sim.Candidate:
    """Candidate i of a setting; the family and variant cycle through the setting's list."""
    family, variant = setting.pairs[i % len(setting.pairs)]
    corr = 0.0 if setting.scenario == "E" else None
    target = setting.sharpe
    if setting.scenario in ("D", "E"):
        target = setting.sharpe / average_per_unit(family, variant, setting.shape, corr,
                                                   pop_paths)
    return sim.make_candidate(
        seed_of(setting, i), family, setting.dev, years_locked, years_replication, target,
        variant=variant, shape=setting.shape, n_assets=N_ASSETS, bps=BPS, borrow_bps=BORROW_BPS,
        lag=LAG, diversifier_corr=corr, pop_paths=pop_paths)


def role_of(setting: Setting) -> str:
    return "diversifier" if setting.scenario == "E" else "alpha"


# ----------------------------------------------------------------------------- judging (fast)
def grid_of(cells: list[dict]) -> dict:
    return {k: list(dict.fromkeys(c[k] for c in cells)) for k in cells[0]}


@dataclasses.dataclass
class Path_:
    """What one headline presents to the bar."""
    excess: pd.Series
    excess_2x: pd.Series
    locked: pd.Series
    replication: pd.Series
    by_cell: list                 # development Sharpe of the trials shown
    true_sharpe: float            # population value of what the headline earns
    cell: str                     # the cell of the locked and replication paths ("" = all)


def paths_of(c: sim.Candidate) -> dict[str, Path_]:
    keys = list(c.dev.excess.columns)
    by_cell = [annual_sharpe(c.dev.excess[k], PPY) for k in keys]
    out = {"grid_average": Path_(
        c.dev.excess.mean(axis=1), c.dev.excess_2x.mean(axis=1), c.locked.excess.mean(axis=1),
        c.replication.excess.mean(axis=1), by_cell, c.truth["average_sharpe"], "")}
    wf = validate.walk_forward(
        c.dev.excess, c.cells, grid_of(c.cells), switch_cost_bps=SWITCH_COST_BPS,
        excess_2x=c.dev.excess_2x, gross=c.dev.exposure, ppy=PPY)
    chosen = [combo_key(f["params"]) for f in wf.folds]
    days = [len(c.dev.excess.loc[f["test"][0]:f["test"][1]]) for f in wf.folds]
    true_wf = float(np.average([c.truth["sharpe"][k] for k in chosen], weights=days))
    last = chosen[-1]
    out["walk_forward"] = Path_(
        wf.excess, wf.excess_2x, c.locked.excess[last], c.replication.excess[last], by_cell,
        true_wf, last)
    best = keys[int(np.argmax(by_cell))]
    out["cheating"] = Path_(
        c.dev.excess[best], c.dev.excess_2x[best], c.locked.excess[best],
        c.replication.excess[best], [max(by_cell)], float(c.truth["sharpe"][best]), best)
    return out


def tier_inputs(name: str, role: str, path: Path_, market: pd.Series, rf: pd.Series,
                pbo: float | None):
    """:class:`tier.TierInputs` with the calls of ``tier.from_results``, in memory; also the
    bootstrap standard error and the mix gain (computed for every role, used by one)."""
    excess, index = path.excess, path.excess.index
    n_cells = len(path.by_cell)
    interval = stats.bootstrap_sharpe(excess, seed=0, ppy=PPY)
    bench = (market + rf).reindex(index) - rf.reindex(index)
    mixed = tier._mix(SimpleNamespace(mix={"rule": "inverse_vol"}), excess,
                      market.reindex(index), PPY, 0)
    inputs = tier.TierInputs(
        candidate=name, role=role, has_published_evidence=True, needs_factors=False,
        n_cells=n_cells, prior_confirmed=True, tradable_declared=True, lag=LAG,
        sharpe=interval["sharpe"], sharpe_lo=interval["lo"], sharpe_hi=interval["hi"],
        sharpe_2x=annual_sharpe(path.excess_2x, PPY),
        dsr=stats.dsr(excess, trial_sharpes=path.by_cell, n_trials=n_cells, ppy=PPY)["dsr"],
        n_trials=n_cells, pbo=pbo,
        plateau_share=validate.plateau_share(path.by_cell),
        total_excess=float(np.prod(1.0 + excess.to_numpy()) - 1.0),
        year_share=stats.year_share(excess)["year_share"],
        total_without_best=stats.drop_best_days(excess, tier.BEST_DAYS)["total_without"],
        alpha_t_benchmark=stats.newey_west_alpha(excess, bench, ppy=PPY)["t_alpha"],
        locked_sharpe=annual_sharpe(path.locked, PPY), locked_reads=0,
        replications=(tier.Replicated(
            "synthetic", annual_sharpe(path.replication, PPY),
            stats.mean_t(path.replication, ppy=PPY)["t"]),),
        **(mixed if role == "diversifier" else {}), **ASSUMED)
    return inputs, interval["se"], mixed


def judge(c: sim.Candidate, role: str, name: str = "sim") -> dict[str, dict]:
    """{headline: row of numbers, criteria 2 to 7 and tier} of one candidate."""
    overfit = stats.cscv_pbo(c.dev.excess, ppy=PPY)
    out = {}
    for headline, path in paths_of(c).items():
        many = len(path.by_cell) >= tier.PBO_MIN_CELLS
        inputs, se, mixed = tier_inputs(name, role, path, c.dev.market_excess, c.dev.rf,
                                        overfit["pbo"] if many else None)
        result = tier.check(inputs)
        mean = stats.mean_t(path.excess, ppy=PPY)
        rep = inputs.replications[0]
        out[headline] = {
            "cell": path.cell, "true": path.true_sharpe, "sharpe": inputs.sharpe,
            "lo": inputs.sharpe_lo, "se": se, "sharpe_2x": inputs.sharpe_2x,
            "alpha_t": inputs.alpha_t_benchmark, "mix_gain": mixed["mix_gain"],
            "mix_lo": mixed["mix_gain_lo"], "dsr": inputs.dsr,
            "pbo": inputs.pbo if many else math.nan,
            "prob_loss": overfit["prob_loss"] if many else math.nan,
            "locked": inputs.locked_sharpe, "rep_sharpe": rep.sharpe, "rep_t": rep.t,
            "plateau": inputs.plateau_share, "total": inputs.total_excess,
            "year_share": inputs.year_share, "without_best": inputs.total_without_best,
            "p_one": mean["p"] / 2 if mean["t"] > 0 else 1 - mean["p"] / 2,
            **{f"c{n}": int(result["criteria"][n]["passed"] is True) for n in range(2, 8)},
            "tier": result["tier"],
        }
    return out


def rows_of(setting: Setting, i: int, c: sim.Candidate, judged: dict, secs: float) -> list[dict]:
    return [{"setting": setting.name, "scenario": setting.scenario, "dev": setting.dev,
             "sr": math.nan if setting.sharpe is None else setting.sharpe,
             "shape": setting.shape, "i": i, "family": c.family, "variant": c.variant,
             "headline": h, **row, "secs": round(secs, 4)} for h, row in judged.items()]


def _write(frame: pd.DataFrame, path: Path) -> None:
    tmp = path.with_suffix(".tmp")
    frame.to_csv(tmp, index=False, float_format="%.10g")
    os.replace(tmp, path)


def chunks() -> list[tuple[Setting, int, range]]:
    out = [(s, k, range(start, min(start + CHUNK, s.n)))
           for s in all_settings() for k, start in enumerate(range(0, s.n, CHUNK))]
    return sorted(out, key=lambda x: (x[1], x[0].name))  # every setting grows together


def run(out: Path, shard: int, n_shards: int) -> None:
    rows_dir = out / "rows"
    rows_dir.mkdir(parents=True, exist_ok=True)
    todo = chunks()[shard::n_shards]
    start = time.time()
    for done, (setting, k, members) in enumerate(todo, start=1):
        target = rows_dir / f"{setting.name}_c{k:02d}.csv"
        if target.exists():
            continue
        rows, t0 = [], time.time()
        for i in members:
            t = time.perf_counter()
            c = draw(setting, i)
            judged = judge(c, role_of(setting))
            rows += rows_of(setting, i, c, judged, time.perf_counter() - t)
        _write(pd.DataFrame(rows), target)
        print(f"shard {shard}: {done}/{len(todo)} {target.name} {time.time() - t0:.1f} s, "
              f"total {(time.time() - start) / 60:.1f} min", flush=True)
    print(f"shard {shard}: finished in {(time.time() - start) / 60:.1f} min", flush=True)


# ------------------------------------------------------------------------- the real engine (F)
def _engine_grid(c: sim.Candidate, segment: str):
    """The candidate's segment run through ``engine.run_grid`` from its instruments' returns."""
    seg = getattr(c, segment)
    which = ("dev", "locked", "replication").index(segment) + 1
    seed = sim.segment_seeds(np.random.SeedSequence(
        c.seed_key[0], spawn_key=c.seed_key[1][:-1]), c.family)[which]
    market, noise = sim.replay(c.family, len(seg.rf), c.settings["n_assets"], seed,
                               c.settings["params"])
    weights = sim.family_weights(c.family, c.variant, market["excess"], noise)[0]
    rf = market["rf"][0]
    returns = market["excess"][0] + rf[:, None]
    first = seg.rf.index
    dates = pd.bdate_range(end=first[0] - pd.offsets.BDay(1), periods=sim.WARMUP).append(first)
    names = sim.asset_names(c.settings["n_assets"])
    panel = synthetic_panel(pd.DataFrame(100 * np.cumprod(1 + returns, 0), dates, names),
                            pd.Series(rf, dates), eval_start=first[0])
    table = {sim.cell_key(cell): pd.DataFrame(w, dates, names)
             for cell, w in zip(c.cells, weights, strict=True)}

    def signal(_panel, **params):
        return table[sim.cell_key(params)]

    costs = engine.Costs(bps=c.settings["bps"], borrow_bps=c.settings["borrow_bps"])
    return engine.run_grid(panel, signal, grid_of(c.cells), costs, cash="tbill", info=None,
                           lag=c.settings["lag"])


def _prereg(name: str, role: str, headline: str, grid: dict):
    return SimpleNamespace(
        id=name, role=role, published_evidence=["simulated"], factors=[], headline=headline,
        grid=grid, costs={"bps": BPS}, mix={"rule": "inverse_vol"},
        replication=[SimpleNamespace(name="synthetic", dataset="synthetic")])


def engine_inputs(c: sim.Candidate, role: str, name: str = "sim") -> dict:
    """{headline: TierInputs} from ``run_grid`` and ``tier.from_results``."""
    dev, locked, rep = (_engine_grid(c, s) for s in ("dev", "locked", "replication"))
    grid = grid_of(c.cells)
    keys = list(dev.excess.columns)
    best = int(np.argmax([annual_sharpe(dev.excess[k], PPY) for k in keys]))
    market = c.dev.market_excess
    out = {}
    for headline in HEADLINES:
        if headline == "cheating":
            single = {k: [v] for k, v in dev.cells[best].items()}
            prereg = _prereg(name, role, "grid_average", single)
            head = validate.from_result(dev.results[best])
            grid_result = SimpleNamespace(cells=[dev.cells[best]], excess=dev.excess[[keys[best]]])
            after = (locked.results[best], rep.results[best])
        else:
            prereg = _prereg(name, role, headline, grid)
            head = validate.headline(prereg, dev)
            grid_result = dev
            if headline == "grid_average":
                after = (locked.average, rep.average)
            else:
                last = keys.index(combo_key(head.folds[-1]["params"]))
                after = (locked.results[last], rep.results[last])
        inputs = tier.from_results(
            prereg, head, grid_result, benchmark=market + c.dev.rf, base=market,
            prior_confirmed=True, tradable_declared=True, locked=after[0],
            replications={"synthetic": after[1]},
            n_trials_own=len(validate.grid_cells(prereg.grid)))
        # the rows keep the verdict WITH the PBO gate; "noPBO" is the bar after amendment A4
        out[headline] = dataclasses.replace(inputs, pbo_gate=True, **ASSUMED)
    return out


def fast_inputs(c: sim.Candidate, role: str, name: str = "sim") -> dict:
    """{headline: TierInputs} of the fast path, as :func:`judge` builds them."""
    pbo = stats.cscv_pbo(c.dev.excess, ppy=PPY)["pbo"]
    return {h: tier_inputs(name, role, p, c.dev.market_excess, c.dev.rf,
                           pbo if len(p.by_cell) >= tier.PBO_MIN_CELLS else None)[0]
            for h, p in paths_of(c).items()}


_NOT_EVIDENCE = ("candidate", "role", "unit", "best_dropped", "mix_base", "execution",
                 "conditions", "max_tier")


def differences(a: tier.TierInputs, b: tier.TierInputs) -> dict[str, float]:
    """{field: absolute difference}; a value present on one side only is infinite."""
    out = {}
    for field in dataclasses.fields(tier.TierInputs):
        if field.name in _NOT_EVIDENCE:
            continue
        x, y = getattr(a, field.name), getattr(b, field.name)
        if field.name == "replications":
            pairs = [(u, v) for r, s in zip(x, y, strict=True)
                     for u, v in ((r.sharpe, s.sharpe), (r.t, s.t))]
        else:
            pairs = [(x, y)]
        gap = 0.0
        for u, v in pairs:
            if u is None and v is None:
                continue
            gap = max(gap, math.inf if u is None or v is None else abs(float(u) - float(v)))
        out[field.name] = gap
    return out


def compare(c: sim.Candidate, role: str) -> dict:
    """Engine against fast path for one candidate as ``role``: largest differences, decisions
    that differ, and the engine's judgements as role alpha (from_results differs between the
    roles only in the role itself and the mix numbers)."""
    real, fast = engine_inputs(c, role), fast_inputs(c, role)
    gaps, decisions, judged = {}, 0, {}
    for h in HEADLINES:
        for key, value in differences(real[h], fast[h]).items():
            gaps[key] = max(gaps.get(key, 0.0), value)
        a, b = tier.check(real[h]), tier.check(fast[h])
        decisions += sum(a["criteria"][n]["passed"] != b["criteria"][n]["passed"]
                         for n in range(1, 10)) + (a["tier"] != b["tier"])
        a = tier.check(dataclasses.replace(real[h], role="alpha", mix_gain=None,
                                           mix_gain_lo=None, mix_gain_hi=None))
        bound = tier.check(dataclasses.replace(  # amendment A4, decided by tier.py itself
            real[h], role="alpha", mix_gain=None, mix_gain_lo=None, mix_gain_hi=None,
            pbo_gate=h != "grid_average"))
        judged[h] = {**{f"c{n}": int(a["criteria"][n]["passed"] is True) for n in range(2, 8)},
                     "tier": a["tier"], "Abind": int(bound["tier"] == "A")}
    return {"gaps": gaps, "decisions_differ": int(decisions), "judged": judged}


def run_engine(out: Path, n: int = 420, dev: int = 15) -> None:
    """Scenario F: n no-edge candidates (raw rules, 5 bp) through the whole real chain."""
    os.environ["QUANTDESK_NL_ROOT"] = str(out / "nlroot")  # no real registry or lock log
    setting = Setting("F", dev, None, n=n)
    target = out / f"F_engine_{n}_{dev}.json"
    rows, gaps, decisions = [], {}, 0
    start = time.time()
    for i in range(n):
        res = compare(draw(setting, i), "diversifier")  # so that the mix is checked too
        for key, value in res["gaps"].items():
            gaps[key] = max(gaps.get(key, 0.0), value)
        decisions += res["decisions_differ"]
        rows += [{"headline": h, **row} for h, row in res["judged"].items()]
        if (i + 1) % 50 == 0:
            print(f"engine: {i + 1}/{n}, {(time.time() - start) / 60:.1f} min", flush=True)
    target.write_text(json.dumps({"n": n, "dev": dev, "seconds": time.time() - start,
                                  "max_abs_diff": gaps, "decisions_differ": decisions,
                                  "rows": rows}))
    print(f"engine: {n} candidates in {(time.time() - start) / 60:.1f} min, largest difference "
          f"{max(gaps.values()):.2e}, decisions differing {decisions}", flush=True)


# -------------------------------------------------------------------------------- the report
def wilson(k: int, n: int, z: float = 1.959963984540054) -> tuple[float, float]:
    if n == 0:
        return math.nan, math.nan
    p, z2 = k / n, z * z
    mid = (p + z2 / (2 * n)) / (1 + z2 / n)
    half = z * math.sqrt(p * (1 - p) / n + z2 / (4 * n * n)) / (1 + z2 / n)
    return (0.0 if k == 0 else mid - half), (1.0 if k == n else mid + half)


def flags(f: pd.DataFrame) -> dict[str, pd.Series]:
    """Every pass indicator of a frame of rows. ``stat``: criteria 2, 3, 4 (development data
    only). ``A``: all of 2 to 7 (1, 8, 9 assumed). ``AB``: tier A or B. ``noK``: tier A with
    criterion K left out; ``noPBO``, ``noDSR``: with half of criterion 4 left out. ``Abind`` and
    ``bnoK``: the same under amendment A4 (grid-average headline: no PBO gate)."""
    out = {
        "c2": f.c2, "ci": f.lo > 0, "cost2x": f.sharpe_2x > 0,
        "c3": f.c3, "alpha2": f.alpha_t >= tier.ALPHA_T,
        "alpha3": f.alpha_t >= tier.ALPHA_T_NO_EVIDENCE, "mix": f.mix_lo > 0,
        "c4": f.c4, "dsr": f.dsr >= tier.DSR_MIN, "pbo": f.pbo <= tier.PBO_MAX,
        "c5": f.c5, "c6": f.c6,
        "c7": f.c7, "plat": f.plateau >= tier.PLATEAU_MIN,
        "year": (f.total > 0) & (f.year_share <= tier.YEAR_SHARE_MAX),
        "best10": f.without_best > 0,
    }
    out = {k: v.astype(bool) for k, v in out.items()}
    six = [out[f"c{n}"] for n in range(2, 8)]
    out["stat"] = out["c2"] & out["c3"] & out["c4"]
    out["A"] = np.logical_and.reduce(six)
    out["AB"] = f.tier.isin(["A", "B"])
    for n in range(2, 8):
        out[f"no{n}"] = np.logical_and.reduce([out[f"c{m}"] for m in range(2, 8) if m != n])
    four_pbo = out["dsr"]
    four_dsr = out["pbo"] | f.pbo.isna()
    rest = out["c2"] & out["c3"] & out["c5"] & out["c6"] & out["c7"]
    out["noPBO"], out["noDSR"] = rest & four_pbo, rest & four_dsr
    average = f.headline.isin(["ga", "grid_average"]) if "headline" in f \
        else pd.Series(False, index=f.index)
    bound = {n: out[f"c{n}"] for n in range(2, 8)}
    bound[4] = out["dsr"].where(average, out["c4"])
    out["Abind"] = np.logical_and.reduce(list(bound.values()))
    for n in range(2, 8):
        out[f"bno{n}"] = np.logical_and.reduce([v for m, v in bound.items() if m != n])
    return {k: pd.Series(np.asarray(v), index=f.index) for k, v in out.items()}


def _r(x, digits: int = 4):
    x = float(x)
    return round(x, digits) if math.isfinite(x) else None


def _key(setting: pd.Series) -> dict:
    return {"s": setting.scenario, "dev": int(setting.dev), "sr": _r(setting.sr),
            "shape": setting["shape"], "h": setting.headline}


SHORT = {"grid_average": "ga", "walk_forward": "wf", "cheating": "cheat"}


def read_rows(out: Path) -> pd.DataFrame:
    files = sorted((out / "rows").glob("*.csv"))
    f = pd.concat([pd.read_csv(p, dtype={"cell": str}) for p in files], ignore_index=True)
    f["headline"] = f.headline.map(SHORT)
    return f


def table_rates(f: pd.DataFrame) -> tuple[list, list, list, list]:
    rates, pbo, curse, family = [], [], [], []
    for _, g in f.groupby(["setting", "headline"], sort=True):
        head = _key(g.iloc[0])
        ind = flags(g)
        for metric, v in ind.items():
            if metric == "pbo" and g.pbo.isna().all():
                continue
            k, n = int(v.sum()), len(v)
            lo, hi = wilson(k, n)
            rates.append({**head, "m": metric, "k": k, "n": n, "p": _r(k / n), "lo": _r(lo),
                          "hi": _r(hi)})
        if head["h"] == "ga":
            q = [0.05, 0.25, 0.5, 0.75, 0.95]
            pbo.append({**{k: head[k] for k in ("s", "dev", "sr", "shape")}, "n": len(g),
                        "pbo": [_r(x, 3) for x in g.pbo.quantile(q)],
                        "pbo_le_02": _r((g.pbo <= tier.PBO_MAX).mean()),
                        "prob_loss": [_r(x, 3) for x in g.prob_loss.quantile(q)]})
        for rule in ("stat", "A", "Abind", "AB"):
            passed = g[ind[rule]]
            row = {**head, "rule": rule, "n_pass": len(passed), "n": len(g),
                   "true_all": _r(g.true.mean(), 3), "dev_all": _r(g.sharpe.mean(), 3)}
            if len(passed):
                row |= {"dev_sr": _r(passed.sharpe.mean(), 3),
                        "q05": _r(passed.sharpe.quantile(0.05), 3),
                        "q95": _r(passed.sharpe.quantile(0.95), 3),
                        "true": _r(passed.true.mean(), 3),
                        "locked": _r(passed.locked.mean(), 3),
                        "rep": _r(passed.rep_sharpe.mean(), 3)}
            curse.append(row)
    for (scenario, dev, fam, var, h), g in f[f.scenario.isin(["A", "B", "C"])].groupby(
            ["scenario", "dev", "family", "variant", "headline"]):
        ind = flags(g)
        family.append({"s": scenario, "dev": int(dev), "family": fam, "variant": var, "h": h,
                       "n": len(g), "sharpe": _r(g.sharpe.mean(), 3),
                       "se_sharpe": _r(g.sharpe.std() / math.sqrt(len(g)), 3),
                       **{m: int(ind[m].sum())
                          for m in ("ci", "alpha2", "dsr", "A", "Abind", "AB")}})
    return rates, pbo, curse, family


def table_pbo_family(f: pd.DataFrame) -> list:
    """PBO by family for the planted strategies (grid-average rows)."""
    out = []
    pick = f[(f.scenario == "D") & (f.headline == "ga")]
    for (dev, sr, shape, fam, var), g in pick.groupby(["dev", "sr", "shape", "family", "variant"]):
        out.append({"dev": int(dev), "sr": _r(sr), "shape": shape, "family": fam, "variant": var,
                    "n": len(g), "pbo_median": _r(g.pbo.median(), 3),
                    "pbo_le_02": _r((g.pbo <= tier.PBO_MAX).mean(), 3)})
    return out


#: the limits amendment A4 set for the complete tier A without the PBO gate
A4_LIMITS = {"A": 0.010, "B": None, "C": 0.025}


def table_a4(f: pd.DataFrame) -> list:
    """The condition of amendment A4 and two harsher readings of it, grid-average rows."""
    out = []
    for scenario, limit in A4_LIMITS.items():
        for dev in (None, *DEV_YEARS):
            g = f[(f.scenario == scenario) & (f.headline == "ga")]
            g = g if dev is None else g[g.dev == dev]
            if not len(g):
                continue
            ind = flags(g)
            either = ind["alpha2"] | ind["mix"]
            readings = {"bar": ind["Abind"],
                        "as_diversifier": ind["c2"] & either & ind["dsr"] & ind["c5"]
                        & ind["c6"] & ind["c7"],
                        "without_c6": ind["bno6"]}
            for name, v in readings.items():
                k, n = int(v.sum()), len(v)
                lo, hi = wilson(k, n)
                out.append({"s": scenario, "dev": dev, "reading": name, "k": k, "n": n,
                            "p": _r(k / n, 5), "lo": _r(lo, 5), "hi": _r(hi, 5), "limit": limit,
                            "within": None if limit is None else k / n <= limit})
    return out


def table_programme(rates: list) -> list:
    out = []
    for row in rates:
        if row["s"] in ("A", "B") and row["m"] in ("A", "Abind", "AB"):
            for size in (10, 20, 40):
                out.append({"s": row["s"], "dev": row["dev"], "h": row["h"], "tier": row["m"],
                            "N": size, "expected": _r(size * row["p"], 3),
                            "lo": _r(size * row["lo"], 3), "hi": _r(size * row["hi"], 3),
                            "p_any": _r(1 - (1 - row["k"] / row["n"]) ** size)})
    return out


def table_mds(f: pd.DataFrame) -> list:
    factor = stats.min_detectable_sharpe(1.0)["factor"]
    out = []
    for (dev, h), g in f[f.scenario == "A"].groupby(["dev", "headline"]):
        out.append({"dev": int(dev), "h": h, "mds": _r(factor * g.se.median(), 3),
                    "mds_q05": _r(factor * g.se.quantile(0.05), 3),
                    "mds_q95": _r(factor * g.se.quantile(0.95), 3), "n": len(g),
                    "years": int(dev) - 5 if h == "wf" else int(dev)})
    return out


def table_bh(f: pd.DataFrame, programmes: int = 20000, q: float = 0.10) -> list:
    """Benjamini-Hochberg over programmes of 20 drawn from the simulated p-values."""
    rng = np.random.default_rng(np.random.SeedSequence([MASTER_SEED, 7]))
    out = []
    for (dev, h), g in f.groupby(["dev", "headline"]):
        null = g[g.scenario == "A"].p_one.to_numpy()
        pools = {"null": None}
        for shape in ("plateau", "hill"):
            pick = g[(g.scenario == "D") & (g.sr == 0.8) & (g["shape"] == shape)]
            pools[f"3of20_{shape}"] = pick.p_one.to_numpy()
        for name, alt in pools.items():
            n_true = 0 if alt is None else 3
            if len(null) < 20 or (alt is not None and len(alt) < 3):
                continue
            fdr, any_false, rejected, found = 0.0, 0, 0, 0
            for _ in range(programmes):
                p = rng.choice(null, 20 - n_true, replace=False)
                if n_true:
                    p = np.concatenate([rng.choice(alt, n_true, replace=False), p])
                hit = np.asarray(stats.benjamini_hochberg(p, q)["rejected"])
                false = int(hit[n_true:].sum())
                fdr += false / max(int(hit.sum()), 1)
                any_false += false > 0
                rejected += int(hit.sum())
                found += int(hit[:n_true].sum())
            out.append({"dev": int(dev), "h": h, "programme": name, "q": q,
                        "fdr": _r(fdr / programmes), "p_any_false": _r(any_false / programmes),
                        "mean_rejected": _r(rejected / programmes),
                        "true_found": _r(found / (3 * programmes)) if n_true else None,
                        "programmes": programmes, "pool_null": len(null),
                        "pool_true": 0 if alt is None else len(alt)})
    return out


def table_engine(out: Path, f: pd.DataFrame) -> list:
    files = sorted(out.glob("F_engine_*.json"), key=lambda p: int(p.stem.split("_")[2]))
    if not files:
        return []
    data = json.loads(files[-1].read_text())
    rows = pd.DataFrame(data["rows"])
    rows["headline"] = rows.headline.map(SHORT)
    table = []
    for h, g in rows.groupby("headline"):
        other = f[(f.scenario == "B") & (f.dev == data["dev"]) & (f.headline == h)]
        fast = flags(other) if len(other) else None
        for m in ("c2", "c3", "c4", "c5", "c6", "c7", "A", "Abind", "AB"):
            if m == "A":
                hit = g[[f"c{n}" for n in range(2, 8)]].all(axis=1)
            elif m == "AB":
                hit = g.tier.isin(["A", "B"])
            else:
                hit = g[m] == 1
            k, n = int(hit.sum()), len(g)
            lo, hi = wilson(k, n)
            row = {"h": h, "m": m, "k": k, "n": n, "p": _r(k / n), "lo": _r(lo), "hi": _r(hi)}
            if fast is not None:
                row |= {"k_fastB": int(fast[m].sum()), "n_fastB": len(other),
                        "p_fastB": _r(fast[m].mean())}
            table.append(row)
    summary = {"h": "all", "m": "agreement", "n": data["n"], "dev": data["dev"],
               "seconds": round(data["seconds"], 1), "decisions_differ": data["decisions_differ"],
               "max_abs_diff": max(data["max_abs_diff"].values()),
               "by_field": {k: float(f"{v:.2e}") for k, v in data["max_abs_diff"].items()}}
    return [summary, *table]


NOTES = [
    "Every rate is conditional on criteria 1, 8 and 9 being satisfied, so it is an upper bound "
    "on the chance of passing the whole bar.",
    "Keys: s scenario (A true Sharpe 0, B raw rule after costs, C beta only, D planted alpha, "
    "E planted diversifier), dev years, sr true Sharpe of the grid average (null = raw rule), "
    "shape, h headline (ga grid average, wf walk-forward, cheat best cell shown as the only "
    "trial), n candidates, k passes, lo/hi 95% Wilson interval.",
    "rates: share of candidates passing each criterion (c2..c7), its parts (ci interval above 0, "
    "cost2x, alpha2, alpha3, mix, dsr, pbo, plat, year, best10), the statistical bar 2+3+4 "
    "(stat), tier A (A), tier A or B (AB), and tier A with one criterion (no2..no7) or half of "
    "criterion 4 (noPBO, noDSR) left out; the leave-out rows are diagnostics, not a proposal.",
    "Amendment A4 (22 Dec 2026): for a grid-average headline the PBO limit is reported, no gate. "
    "The binding tier A is the row Abind (for h=ga equal to noPBO); A and c4 are the bar as "
    "first written, with the gate. bno2..bno7 leave one criterion out of the binding bar.",
    "a4: the condition of amendment A4 (complete binding tier A, grid average: no edge at most "
    "1.0%, beta only at most 2.5%), pooled (dev null) and by development length, with two "
    "harsher readings: alpha OR mix gain for criterion 3, and criterion 6 dropped.",
    "Code state: scenarios A to D were judged with commit 4bcd338, E and the engine comparison "
    "with b50c7d2 (a cell flat for a year no longer looks like low volatility in the mix). E was "
    "run with both: no pass rate changed.",
    "pbo: 5/25/50/75/95% of the CSCV overfitting probability and of the probability of loss "
    "over the candidates of a setting; pbo_le_02 is the share that passes the PBO limit.",
    "pbo_family: median PBO and share passing it for the planted alpha strategies (scenario D) "
    "by family and variant: how correlated the cells are matters.",
    "programme: expected number of false tier A or AB results among N independent no-edge "
    "candidates (p_any: chance of at least one).",
    "mds: median smallest true Sharpe a two-sided 5% test on the development path finds with "
    "80% power (2.80 times the bootstrap standard error); wf has 5 years less of it.",
    "curse: development Sharpe (mean, 5%, 95%) of the candidates that passed a rule against "
    "their mean true Sharpe, with their mean locked and replication Sharpe.",
    "bh: Benjamini-Hochberg at 10% on one-sided Newey-West p-values of the development headline "
    "path in programmes of 20 (all null, or 3 with true Sharpe 0.8 among 17 nulls).",
    "family: scenarios A to C by family and variant, with the mean development Sharpe and its "
    "standard error.",
    "engine: scenario F, no-edge candidates through run_grid, headline and tier.from_results, "
    "compared with the fast path on the same candidates (by_field) and with scenario B (fastB).",
]


def report(out: Path, path: Path = VALIDATION) -> dict:
    f = read_rows(out)
    expected = {s.name: s.n for s in all_settings()}
    have = f[f.headline == "ga"].groupby("setting").size().to_dict()
    incomplete = {k: [have.get(k, 0), n] for k, n in expected.items() if have.get(k, 0) != n}
    rates, pbo, curse, family = table_rates(f)
    cpu = f[f.headline == "ga"].secs.sum()
    doc = {
        "generated": datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "settings": {
            "master_seed": MASTER_SEED, "instruments": N_ASSETS, "cells": 12, "bps": BPS,
            "borrow_bps": BORROW_BPS, "lag": LAG, "dev_years": list(DEV_YEARS),
            "locked_years": YEARS_LOCKED, "replication_years": YEARS_REPLICATION,
            "walk_forward": {"train_years": 5, "test_years": 1, "embargo_days": 5,
                             "switch_cost_bps": SWITCH_COST_BPS},
            "assumed_satisfied": [1, 8, 9], "has_published_evidence": True,
            "needs_factors": False, "bootstrap_draws": 2000,
            "candidates": int(sum(have.values())), "cpu_seconds": round(float(cpu)),
            "incomplete_settings": incomplete,
        },
        "notes": NOTES,
        "tables": {
            "rates": rates, "a4": table_a4(f), "pbo": pbo, "pbo_family": table_pbo_family(f),
            "programme": table_programme(rates),
            "mds": table_mds(f), "curse": curse, "bh": table_bh(f), "family": family,
            "engine": table_engine(out, f),
        },
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    head = json.dumps({k: v for k, v in doc.items() if k != "tables"}, indent=1,
                      allow_nan=False)
    parts = [f' "{name}": [\n' + ",\n".join(
        "  " + json.dumps(row, separators=(",", ":"), allow_nan=False) for row in rows) + "\n ]"
        for name, rows in doc["tables"].items()]
    path.write_text(head[:-2] + ',\n "tables": {\n' + ",\n".join(parts) + "\n }\n}\n")
    print(f"wrote {path}: {doc['settings']['candidates']} candidates, "
          f"{len(incomplete)} incomplete settings")
    return doc


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("command", choices=["run", "engine", "report"])
    parser.add_argument("--out", type=Path, required=True, help="directory for per-candidate rows")
    parser.add_argument("--shard", default="0/1", help="i/n: this process does every n-th chunk")
    parser.add_argument("--n", type=int, default=420, help="engine: number of candidates")
    args = parser.parse_args(argv)
    args.out.mkdir(parents=True, exist_ok=True)
    if args.command == "run":
        shard, n_shards = (int(x) for x in args.shard.split("/"))
        run(args.out, shard, n_shards)
    elif args.command == "engine":
        run_engine(args.out, args.n)
    else:
        report(args.out)


if __name__ == "__main__":
    main()
