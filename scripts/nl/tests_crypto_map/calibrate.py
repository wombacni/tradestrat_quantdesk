"""The noise check and the power table, on made-up markets only (plan, section 7).

One made-up panel is one job; its table of p-values is stored as soon as it is ready, under the hash
of code and settings, so the check can be stopped and started again and a later edit voids it.

    noise   every trap on, nothing linked to later returns; beside them one look that is no test:
            calm minus volatile coins, net of the market (the gate on beta)
    trap    one trap alone: the mean estimate of no family of cells may stand out
    power   one planted effect: how often do the cells it belongs to end inside the set? (before
            the confirmation by drawn deals, which would take hours where many cells find it)
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import pandas as pd
from crypto_base import fake, stats
from crypto_base import world as wd
from crypto_base.settings import CONFIG as BASE
from scipy.stats import t as student

from . import geometry, middle_long, pairs, short, trend, verdicts
from . import measure as ms
from .middle_long import BTC_MONTHS
from .settings import CONFIG, Cell, all_cells, code_state, geometry_cells

CAL = CONFIG["calibration"]
PLANTED = {"strength": ["T2_L_n28d_H7d", "T3_L_n28d_H7d"], "imbalance": ["B1_M_n24h_H24h"],
           "rebound": ["B3_M_selling_H24h"], "pull": ["P2_M_twin_H24h", "P2_M_twin_H72h"],
           "delay": ["K1_S_H1h", "K1b_S_H1h"]}


def no_bitcoin(b: wd.Bars, code: int) -> np.ndarray:
    """Rows x coins that leave the cells on volume: Bitcoin in its zero-fee months."""
    out = np.zeros((len(b.times), b.n), dtype=bool)
    j = b.col(code)
    if j >= 0:
        out[(b.times >= BTC_MONTHS[0]) & (b.times < BTC_MONTHS[1] + pd.Timedelta(days=1)), j] = True
    return out


def scans(w: wd.World, levels=("short", "middle"), flagged=False) -> dict:
    """The profile cases of each form: hourly on spot, 5 minutes on the perpetuals."""
    out, u = {}, wd.universe(w, flagged)
    code = w.code(BASE["bitcoin"])
    if "middle" in levels and w.spot is not None:
        from crypto_base.readings import first_broad_month

        out["middle"] = geometry.scan(w.spot, u["spot"], "middle",
                                      first_broad_month(w.days_of(w.spot), u["spot"]),
                                      without=no_bitcoin(w.spot, code))
    if "short" in levels and w.short is not None:
        out["short"] = geometry.scan(w.um, u["um"], "short", BASE["levels"]["short"]["start"],
                                     fine=w.short, without=no_bitcoin(w.um, code))
    return out


def everything(w: wd.World, draws: int, seed: int, say=None, keep=False, full=False) -> tuple:
    """(results, risk, cases, short run): every cell that this world has tables for."""
    cells = all_cells()
    found = scans(w)
    if say:
        say("volume at price done")
    results: dict = {}
    if w.spot is not None:
        results |= middle_long.run(w, cells, found["middle"], keep=keep)
        results |= trend.run(w, cells) | pairs.run(w, cells, keep=keep)
        u = wd.universe(w)["spot"]
        results |= geometry.tests(w.spot, found["middle"], [
            c for c in geometry_cells() if c.level == "middle"], u.cls)
        if say:
            say("middle and long level done")
    got, run = short.walk(w, cells, found.get("short"), say, keep=keep)
    results |= got
    if w.short is not None:
        results |= geometry.tests(w.um, found["short"], [
            c for c in geometry_cells() if c.level == "short"],
            wd.universe(w)["um"].cls)
    risk = trend.overlays(w, cells, draws, seed, full=full) if w.spot is not None else {}
    return results, risk, found, run


def confirm(w: wd.World, t: pd.DataFrame, found: dict, draws: int, seed: int, say=None
            ) -> pd.DataFrame:
    """Cells near the set are computed again with 20,000 deals really drawn, before it is formed."""
    cells = verdicts.to_confirm(t, all_cells())
    again: dict = {}
    if cells:
        if say:
            say(f"  confirming {len(cells)} cells with drawn deals")
        with stats.dealing(BASE["stats"]["confirm_deals"]):
            if w.spot is not None:
                again |= middle_long.run(w, cells, found.get("middle")) | pairs.run(w, cells)
                again |= trend.run(w, [c for c in cells if c.family == "D"])
            again |= short.run(w, cells, found.get("short"))
    return verdicts.confirmed(t, again, draws, seed)


def described(results: dict, draws: int, seed: int) -> pd.DataFrame:
    """The geometry cells: numbers without a verdict."""
    return pd.DataFrame([verdicts.row(results[c.name], draws, seed) for c in geometry_cells()
                         if c.name in results])


def calm_look(w: wd.World) -> ms.Result:
    """The calmest fifth of the coins minus the most volatile, net of the market, over 24 hours. In
    a rising market without any effect it shows how much beta the reading leaves."""
    b = middle_long.Bench(w, "spot", "middle")
    c = Cell("CALM_M_H24h", "CALM", "middle", 24, ("eb",), "gate")
    return middle_long.by_signal(b, c, -b.u.sigma[b.v.day])


# ------------------------------------------------------------------------------------ jobs
def jobs(panels: tuple[int, int], traps: tuple[int, int], power: int) -> list[dict]:
    """(middle and long, short) numbers of panels."""
    out = []
    for level, n, m in (("middle_long", panels[0], traps[0]), ("short", panels[1], traps[1])):
        out += [{"kind": "noise", "level": level, "name": "all", "seed": 1000 + k}
                for k in range(n)]
        for i, trap in enumerate(fake.TRAPS):
            out += [{"kind": "trap", "level": level, "name": trap, "seed": 2000 + 100 * i + k}
                    for k in range(m)]
    for i, (name, sizes) in enumerate(CAL["effects"].items()):
        level = "short" if name == "delay" else "middle_long"
        for j, x in enumerate(sizes):
            out += [{"kind": "power", "level": level, "name": name, "size": x,
                     "seed": 5000 + 1000 * i + 100 * j + k} for k in range(power)]
    return out


def job_name(j: dict) -> str:
    return "_".join(str(j[k]) for k in ("kind", "level", "name", "size", "seed") if k in j)


def one_panel(args: tuple) -> str:
    job, folder, coins, draws, years = args
    path = Path(folder) / f"{job_name(job)}.csv"
    if path.exists():
        return path.name
    began, c = time.time(), CAL[job["level"]]
    start = c["start"] if years is None else f"{pd.Timestamp(c['end']).year - years + 1}-01-01"
    traps = (job["name"],) if job["kind"] == "trap" else fake.TRAPS
    effects = {job["name"]: job["size"]} if job["kind"] == "power" else None
    with np.errstate(all="ignore"):
        w = fake.world(job["seed"], 60 if job["level"] == "middle_long" else 5, coins=coins,
                       start=start, end=c["end"], traps=traps, effects=effects)
        results, risk, found, _ = everything(w, draws, job["seed"])
        t = verdicts.table(results, risk, all_cells(), draws, job["seed"])
        if job["kind"] != "power":           # a planted effect fills the set: hours of deals
            t = confirm(w, t, found, draws, job["seed"])
        more = [described(results, draws, job["seed"])]
        if w.spot is not None and job["kind"] == "noise":
            more.append(pd.DataFrame([verdicts.row(calm_look(w), draws, job["seed"])]))
        t = pd.concat([t, *more], ignore_index=True)
    t = t.assign(**{k: job.get(k) for k in ("kind", "name", "size", "seed")}, made=job["level"],
                 seconds=time.time() - began)
    part = path.with_suffix(".part")
    t.to_csv(part, index=False)
    part.replace(path)
    return path.name


# --------------------------------------------------------------------------------- summary
def own_levels(t: pd.DataFrame) -> pd.DataFrame:
    """The rows a panel could compute."""
    return t[(t["level"] == "short") == (t["made"] == "short")]


def finds(p: pd.Series) -> bool:
    return bool(stats.benjamini_hochberg(p.to_numpy(float)).any())


def noise(t: pd.DataFrame) -> dict:
    beside, t = t, t[t["control"].isin(["price", "risk"])]
    mine = own_levels(t[t["cell"].isin([c.name for c in all_cells() if not c.beside])])
    price = t[t["control"] == "price"]
    out = {"tests_seen": len(mine), "share_p_below_0.05": float((mine["p"] < 0.05).mean()),
           "by_family": {k: float((g["p"] < 0.05).mean()) for k, g in mine.groupby("family")},
           "short_before_costs_p_below_0.05": None, "panels_with_a_find": {}}
    s = mine[(mine["level"] == "short") & (mine["control"] == "price")]
    if len(s):
        out["short_before_costs_p_below_0.05"] = float((s["p_before_costs"] < 0.05).mean())
    by = {(m, k): g.set_index("cell")["p"] for (m, k), g in price.groupby(["made", "seed"])}
    for m in ("middle_long", "short"):
        got = [finds(p) for (a, _), p in by.items() if a == m]
        if got:
            out["panels_with_a_find"][m] = float(np.mean(got))
    # the k-th panel of each kind together: the whole family of 154 on one made-up history
    a, b = ([p for (m, _), p in sorted(by.items(), key=lambda x: x[0][1]) if m == k]
            for k in ("middle_long", "short"))
    both = [finds(np.minimum(x, y.reindex(x.index))) for x, y in zip(a, b, strict=False)]
    if both:
        out["panels_with_a_find"]["paired"] = float(np.mean(both))
    g = mine[mine["control"] == "risk"].groupby(["made", "seed"])["p"].apply(finds)
    out["panels_with_a_risk_find"] = float(g.mean()) if len(g) else None
    x = own_levels(beside[beside["control"] == "described"])
    out["described_geometry_p_below_0.05"] = {k: float((v["p"] < 0.05).mean())
                                              for k, v in x.groupby("cell")}
    x = beside.loc[beside["control"] == "gate", "estimate"].astype(float).dropna()
    if len(x) > 2:
        out["calm"] = {"panels": len(x), "mean_bp_a_day": float(x.mean() * 1e4),
                       "t": float(x.mean() / x.std() * np.sqrt(len(x)))}
    return out


def common_limit(panels: np.ndarray, looks: int) -> np.ndarray:
    """|t| that one look may show if all looks of a clean set together exceed it 5% of the time."""
    each = 1 - (1 - CAL["trap_share"]) ** (1 / looks)
    return student.ppf(1 - each / 2, np.asarray(panels) - 1)


def trap_table(t: pd.DataFrame) -> pd.DataFrame:
    """Per trap and family of cells: the mean estimate over the panels against its scatter. Short
    cells before costs, since a cost would hide a bias."""
    mine = own_levels(t[t["control"] == "price"]).copy()
    x = mine["estimate"].astype(float)
    if "before_costs" in mine:
        x = x.where(mine["level"] != "short", mine["before_costs"].fillna(x))
    mine["x"] = x / mine["error"].where(mine["error"] > 0)
    each = mine.groupby(["name", "made", "family", "level", "seed"])["x"].mean().dropna()
    out = []
    for key, g in each.groupby(level=[0, 1, 2, 3]):
        if len(g) >= 3 and g.std() > 0:
            out.append({**dict(zip(("trap", "made", "family", "level"), key, strict=True)),
                        "panels": len(g), "mean": float(g.mean()),
                        "t": float(g.mean() / g.std() * np.sqrt(len(g)))})
    return pd.DataFrame(out)


def summary(folder: Path, meta: dict) -> dict:
    files = sorted(Path(folder).glob("*.csv"))
    t = pd.concat([pd.read_csv(f) for f in files], ignore_index=True)
    out = {**meta, "panels": len(files), "seconds_a_panel": {
        k: float(g.groupby(["kind", "name", "seed"])["seconds"].first().mean())
        for k, g in t.groupby("made")}}
    n = t[t["kind"] == "noise"]
    out["noise"] = noise(n) if len(n) else {}
    traps = trap_table(t[t["kind"] == "trap"]) if (t["kind"] == "trap").any() else pd.DataFrame()
    fails: list = []
    if len(traps):
        looks = len(traps)
        traps["limit"] = common_limit(traps["panels"], looks)
        traps["fails"] = traps["t"].abs() > traps["limit"]
        fails = traps[traps["fails"]].to_dict("records")
        out["traps"] = {"looks": looks, "limits": {
                            f"{int(n)} panels": float(common_limit(n, looks))
                            for n in sorted(traps["panels"].unique())},
                        "largest_t": {f"{int(n)} panels": float(g["t"].abs().max())
                                      for n, g in traps.groupby("panels")},
                        "largest": traps.reindex(traps["t"].abs().sort_values(
                            ascending=False).index).head(12).to_dict("records"), "fails": fails}
    power = t[t["kind"] == "power"]
    out["power"] = {}
    for (name, size), g in power.groupby(["name", "size"]):
        price = g[g["control"] == "price"]
        out["power"][f"{name} {size:g}"] = {
            "inside_the_set": {c: float(price.loc[price["cell"] == c, "in_set"].mean())
                               for c in PLANTED[name]},
            "alone": {c: float((price.loc[price["cell"] == c, "p"] < 0.05).mean())
                      for c in PLANTED[name]},
            "any_of_the_set": float(price.groupby("seed")["in_set"].any().mean())}
    if out["noise"]:
        q = out["noise"]
        reasons = []
        if q["share_p_below_0.05"] > CAL["limit_p"]:
            reasons.append("more small p-values than allowed")
        if (q["short_before_costs_p_below_0.05"] or 0) > CAL["limit_p"]:
            reasons.append("short level before costs: more small p-values than allowed")
        reasons += [f"finds in too many panels: {k}" for k, v in q["panels_with_a_find"].items()
                    if v > CAL["limit_panels"]]
        if (q["panels_with_a_risk_find"] or 0) > CAL["limit_panels"]:
            reasons.append("finds in too many panels: risk")
        calm = q.get("calm", {"panels": 0, "mean_bp_a_day": np.nan})
        if calm["panels"] < CAL["calm"]["panels"]:
            reasons.append(f"calm-coin sort on {calm['panels']} panels only")
        elif not abs(calm["mean_bp_a_day"]) <= CAL["calm"]["most_bp"]:
            reasons.append(f"calm-coin sort: {calm['mean_bp_a_day']:.1f} bp a day")
        reasons += [f"trap {f['trap']}: {f['family']} ({f['level']})" for f in fails]
        out["reasons"], out["passed"] = reasons, not reasons
    return out


def run(folder: Path, panels=None, traps=None, power=None, coins=None, years=None, draws=None,
        processes: int = 2, say=print, only: str | None = None) -> dict:
    """All jobs that are not stored yet, then the summary. ``full`` in it: the plan's sizes."""
    state = code_state()
    plan = {"panels": (CAL["middle_long"]["panels"], CAL["short"]["panels"]),
            "traps": (CAL["trap_panels"]["middle_long"], CAL["trap_panels"]["short"]),
            "power": CAL["power_panels"], "coins": CAL["coins"], "years": None,
            "draws": CAL["bootstrap_draws"]}
    asked = {"panels": panels, "traps": traps, "power": power, "coins": coins, "years": years,
             "draws": draws}
    size = {k: plan[k] if v is None else v for k, v in asked.items()}
    full = size == plan and only is None
    where = Path(folder) / state[:12] / ("full" if full else
                                         f"c{size['coins']}_y{size['years']}_d{size['draws']}")
    where.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(size["panels"], size["traps"], size["power"])
            if only is None or only in job_name(j)]
    args = [(j, str(where), size["coins"], size["draws"], size["years"]) for j in todo]
    left = [a for a in args if not (where / f"{job_name(a[0])}.csv").exists()]
    say(f"{len(todo)} made-up panels, {len(left)} left; {where}")
    began = time.time()
    with ProcessPoolExecutor(processes) as pool:
        for i, _ in enumerate(pool.map(one_panel, left), 1):
            if i % 5 == 0 or i == len(left):
                say(f"  {i}/{len(left)} panels, {(time.time() - began) / 60:.0f} minutes")
    if code_state() != state:
        raise SystemExit("the code changed while the check ran: no summary written")
    out = summary(where, {"code_state": state, "full": full, **{k: size[k] for k in (
        "coins", "years", "draws")}, "minutes": (time.time() - began) / 60})
    (where / "summary.json").write_text(json.dumps(plain(out), indent=1) + "\n")
    if full:
        (Path(folder) / "calibration.json").write_text(json.dumps(plain(out), indent=1) + "\n")
    return out


def plain(x):
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [plain(v) for v in x]
    if isinstance(x, (np.floating, float)):
        return float(f"{float(x):.6g}") if np.isfinite(x) else None
    if isinstance(x, (np.integer, np.bool_)):
        return x.item()
    return x
