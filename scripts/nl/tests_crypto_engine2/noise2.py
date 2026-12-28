"""The noise check of stage 2, on made-up markets only (plan, section 6).

    noise      nothing in it leads to anything; the traps of ``markets.py`` are in every market
    spreads    the money tests of the same markets again with dear and jumping spreads
    momentum   prices go on by themselves, patterns add nothing
    go_on, zone, pressure, money, support    an effect planted into the prices while the market is
             read, each in markets of its own
    curves     effects of many sizes planted into the outcomes of the markets without one: what the
               tests can see. Prices are not made again for them, only cases turned from "no" to
               "yes", so they say nothing about whether the reading itself finds a planted effect;
               the markets above do

One market is one file under the hash of code and settings: a stopped check goes on, an edit voids
it. ``summary`` fails when a market, a p-value or a planted effect is missing or was not read.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ProcessPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd

from . import judge2 as jg
from . import markets, panel, seeing
from .stage2 import CAL, MONEY, TESTS, code_state

KINDS = tuple(CAL["markets"])
AIM = {"go_on": "D1", "zone": "Z", "pressure": "P", "money": ("M1", "M2"), "support": "M4"}
# a push at a zone would move the break of a pattern seen before it: these are read apart
ZONES_ONLY = ("zone", "support")
CURVE = {"go_on": ("D1", "D2", "D3", "D4"), "go_on_down": ("D1", "D2", "D3", "D4"),
         "triangle_down": ("D4",), "zone": ("Z",), "pressure": ("P",), "money": MONEY}


def plain(x):
    """numpy values and dates as JSON knows them; what is no number becomes null."""
    if isinstance(x, dict):
        return {str(k): plain(v) for k, v in x.items()}
    if isinstance(x, list | tuple):
        return [plain(v) for v in x]
    if isinstance(x, np.floating | float):
        return float(f"{float(x):.6g}") if np.isfinite(x) else None
    if isinstance(x, np.integer | np.bool_):
        return x.item()
    return x


# ------------------------------------------------------------------------------------ the jobs
def jobs(counts: dict) -> list[dict]:
    """The markets that can fail the check for a reason of design come first."""
    order = ["momentum", *(k for k in KINDS if k in CAL["planted"]), "noise"]
    return [{"kind": k, "size": CAL["planted"].get(k, 0.0), "seed": 1000 * (KINDS.index(k) + 1) + j}
            for k in order for j in range(counts.get(k, 0))]


def job_name(j: dict) -> str:
    return f"{j['kind']}_{j['seed']}"


def dear(p: panel.Panel4, seed: int) -> panel.Panel4:
    """The same market with other spreads: half of the coins at 60 bp, every coin four times as dear
    in the day after a wide bar, which is when plain breaks come."""
    rng, hs = np.random.default_rng([seed, 78]), p.bars.hs.copy()
    some = rng.permutation(hs.shape[1])[: hs.shape[1] // 2]
    hs[:, some] = np.where(np.isfinite(hs[:, some]), 0.0060, np.nan)
    width = pd.DataFrame(p.logs["high"] - p.logs["low"])
    wide = (width > 2 * width.rolling(60, min_periods=20).median().shift(1)).to_numpy()
    near = pd.DataFrame(wide).rolling(6, min_periods=1).max().to_numpy() > 0
    return replace(p, bars=replace(p.bars, hs=np.where(near, 4 * hs, hs).astype(np.float32),
                                   _cache={}), _view=None)


# ------------------------------------------------------------- effects planted into the outcomes
def lifted(y: np.ndarray, k: np.ndarray, size: float, rng, to: float = 1.0) -> np.ndarray:
    """``y`` with cases of ``k`` turned to ``to`` at random: their mean moves by ``size``."""
    y, ok = y.copy(), k & np.isfinite(y)
    room = np.abs(to - y[ok]).mean() if ok.any() else 0.0
    if room > 0:
        y[ok & (rng.random(len(y)) < size / room)] = to
    return y


def planted(c: jg.Cases, effect: str, size: float, rng) -> jg.Cases:
    if effect in ("go_on", "go_on_down", "triangle_down"):
        k = jg.cell(c, c.events, {"go_on": "D1", "go_on_down": "D2", "triangle_down": "D4"}[effect])
        return replace(c, events=c.events.assign(
            **{"with": lifted(c.events["with"].to_numpy(float), k, size, rng)}))
    if effect == "zone":
        t = c.seen.touches
        y = lifted(t["turned"].to_numpy(float), t["real"].to_numpy(bool), size, rng)
        return replace(c, seen=replace(c.seen, touches=t.assign(turned=y)))
    if effect == "pressure":
        up, down = jg.thirds(c.events["gauge"].to_numpy(float))
        y = lifted(c.events["first"].to_numpy(float), up, size / 2, rng)
        return replace(c, events=c.events.assign(first=lifted(y, down, size / 2, rng, 0.0)))
    out = {n: (replace(a, value={k: v + size for k, v in a.value.items()}, vol=a.vol + size), b)
           for n, (a, b) in ((n, c.money[n]) for n in MONEY)}
    x = c.money[jg.MATCHED]
    out[jg.MATCHED] = x | {k: (x[k][0] + size, x[k][1]) for k in jg.READINGS}
    return replace(c, money=out)


def curves(c: jg.Cases, f: pd.DataFrame, seed: int, draws: int, sizes: dict, repeats: int
           ) -> pd.DataFrame:
    """Every size of every effect: is the test in the set, is it won? One effect at a time, the
    other tests as they are."""
    rows, base = [], f.set_index("test", drop=False)
    for e, (effect, grid) in enumerate(sizes.items()):
        for s, size in enumerate(grid):
            for r in range(1 if effect == "money" else repeats):      # a shift needs no luck
                rng = np.random.default_rng([seed, e, s, r])
                c2 = planted(c, effect, size, rng)
                groups = [(t,) for t in CURVE[effect]] if effect == "money" else [CURVE[effect]]
                for own in groups:
                    now = base.copy()
                    for t in own:
                        x = pd.Series(jg.row(c2, t, draws))
                        now.loc[t, x.index] = x
                    now = jg.verdicts(jg.form_sets(now.reset_index(drop=True))).set_index("test")
                    rows += [{"effect": effect, "size": size, "repeat": r, "test": t,
                              "p": now.loc[t, "p"], "in_set": bool(now.loc[t, "in_set"]),
                              "won": now.loc[t, "verdict"] in ("won", "to the book"),
                              "cases": now.loc[t, "cases"], "error": now.loc[t, "largest_error"],
                              "gap": now.loc[t, "estimate"] - base.loc[t, "estimate"]}
                             for t in own]
    return pd.DataFrame(rows)


# ---------------------------------------------------------------------------------- one market
def read(job: dict, coins=None, start=None, share: float | None = None, end=None):
    """(world, panel, seen, cases) of a made-up market."""
    kind = job["kind"]
    w, p = markets.made(job["seed"], kind, coins, start, end)
    before = panel.check(p)
    effect = (kind, job["size"]) if kind in CAL["planted"] else None
    seen = seeing.look(p, effect, 1 if kind in ("noise", "momentum", "go_on") else 0,
                       CAL["dealt_share"] if share is None else share, limits=CAL["impulse"],
                       parts=("zones",) if kind in ZONES_ONLY else ("patterns", "zones"))
    seen.notes |= before | leaks(p, seen)
    return w, p, seen, jg.cases(p, seen)


def leaks(p: panel.Panel4, seen: seeing.Seen) -> dict:
    """Cases at coins without a spread, or whose window reaches over a halt. Both have to be zero:
    the traps are in every market."""
    at = np.maximum(panel.wd.day_of(np.arange(len(p.days)), 60 * panel.HOURS), 0)
    bad = over = 0
    dead = np.vstack([np.zeros((1, p.pool.shape[1])),
                      np.cumsum(~np.isfinite(p.logs["close"]), axis=0)])
    for f, back in ((seen.events, "n"), (seen.pauses, "n"), (seen.touches, None)):
        if len(f):
            t, i = f["row"].to_numpy(int), f["i"].to_numpy(int)
            bad += int((~p.u.priced[at[t], i]).sum())
            n = f[back].to_numpy(int) if back else np.full(len(f), 100)
            over += int((dead[t + 1, i] - dead[np.maximum(t - n, 0), i] > 0).sum())
    return {"cases_without_a_spread": bad, "cases_over_a_halt": over}


def one_market(args: tuple) -> str:
    job, folder, coins, start, draws, sizes, repeats = args
    path = Path(folder) / f"{job_name(job)}.csv"
    if path.exists():
        return path.name
    began = time.time()
    with np.errstate(all="ignore"):
        _, p, seen, c = read(job, coins, start)
        f = jg.table(c, draws)
        f = f.assign(kind=job["kind"])
        if job["kind"] == "noise":
            curve = curves(c, f, job["seed"], draws, sizes, repeats)
            curve.assign(seed=job["seed"]).to_csv(path.with_name(f"curve_{job['seed']}.csv"),
                                                  index=False)
            dear_ = replace(c, money=jg.money(dear(p, job["seed"]), c))
            parts = [f, jg.table(dear_, draws).assign(kind="spreads")]
            f = pd.concat(parts, ignore_index=True)
    f = f.assign(seed=job["seed"], planted=job["size"], seconds=time.time() - began,
                 **{f"note_{k}": v for k, v in seen.notes.items() if np.isscalar(v)})
    part = path.with_suffix(".part")
    f.to_csv(part, index=False)
    part.replace(path)
    return path.name


# --------------------------------------------------------------------------------- the summary
def rates(f: pd.DataFrame) -> dict:
    """What a group of markets without an effect found."""
    g = f[f["cases"] > 0]
    ok = g[g["unread"].isna() | (g["unread"] == "")]
    hit = f.groupby("seed")["in_set"].any()
    z = (ok["smallest_gap"] / ok["largest_error"]).groupby(ok["test"])
    return {"markets": int(f["seed"].nunique()), "p_values": len(ok),
            "p_below_0.05": float((ok["p"] < 0.05).mean()) if len(ok) else None,
            "p_below_0.05_by_test": (ok["p"] < 0.05).groupby(ok["test"]).mean().to_dict(),
            "markets_with_a_find": float(hit.mean()) if len(hit) else None,
            "finds": f.loc[f["in_set"], ["seed", "test", "estimate", "p"]].to_dict("records"),
            "won_or_to_the_book": f.loc[f["verdict"].isin(["won", "to the book"]),
                                        ["seed", "test"]].to_dict("records"),
            "mean_gap": ok.groupby("test")["estimate"].mean().to_dict(),
            "mean_gap_t": z.agg(lambda x: x.mean() / x.std() * np.sqrt(len(x))
                                if len(x) > 2 and x.std() > 0 else np.nan).to_dict(),
            "error": ok.groupby("test")["error"].mean().to_dict(),
            "largest_error": ok.groupby("test")["largest_error"].mean().to_dict(),
            "cases": f.groupby("test")["cases"].mean().to_dict(),
            "unread": g.loc[~g.index.isin(ok.index)].groupby("test").size().to_dict()}


def smallest(curve: pd.DataFrame, share: float = 0.8) -> dict:
    """For every effect and test: found (in the set) by size, and the smallest size found in 80%."""
    out: dict = {}
    for (e, t), g in curve.groupby(["effect", "test"]):
        by = g.groupby("size")[["in_set", "won"]].mean()
        out[f"{e} {t}"] = {
            "in_the_set": by["in_set"].round(3).to_dict(), "won": by["won"].round(3).to_dict(),
            "cases": float(g["cases"].mean()), "error": float(g["error"].mean()),
            "found_with_80": first_at(by["in_set"], share),
            "won_with_80": first_at(by["won"], share)}
    return out


def first_at(x: pd.Series, share: float) -> float | None:
    """Between two sizes on a straight line; None: not even with the largest."""
    size, y = x.index.to_numpy(float), np.maximum.accumulate(x.to_numpy(float))
    if not len(y) or y[-1] < share:
        return None
    k = int(np.argmax(y >= share))
    if k == 0:
        return float(size[0])
    return float(size[k - 1] + (share - y[k - 1]) / (y[k] - y[k - 1]) * (size[k] - size[k - 1]))


def summary(folder: Path, meta: dict, counts: dict) -> dict:
    """Every rule of the plan. What could not be read is a reason to fail, not a zero."""
    want = {job_name(j) for j in jobs(counts)}
    have = {p.stem: p for p in folder.glob("*.csv") if p.stem in want}
    reasons, missing = [], sorted(want - set(have))
    if missing:
        reasons.append(f"{len(missing)} of {len(want)} markets are missing")
    if not have:
        return {**meta, "complete": False, "passed": False, "reasons": ["no market was read"]}
    f = pd.concat([pd.read_csv(p) for p in have.values()], ignore_index=True)
    out = {**meta, "markets": len(have), "missing": missing,
           "minutes_a_market": (f.groupby(["kind", "seed"])["seconds"].first().groupby("kind")
                                .mean() / 60).to_dict()}
    if f["p"].isna().any() or (f.groupby(["kind", "seed"])["test"].nunique() != len(TESTS)).any():
        reasons.append("a p-value is missing")
    for k in ("cases_without_a_spread", "cases_over_a_halt"):
        out[k] = int(f.groupby(["kind", "seed"])[f"note_{k}"].first().sum())
        if out[k]:
            reasons.append(f"{out[k]} {k.replace('_', ' ')}")
    for kind in ("noise", "momentum", "spreads"):
        g = f[f["kind"] == kind]
        if kind == "spreads":                                  # spreads touch nothing else
            g = g[g["test"].isin(MONEY)]
        if not len(g):
            reasons.append(f"no market of the kind {kind}")
            continue
        out[kind] = r = rates(g)
        if kind == "momentum":
            hits = g[g["in_set"]]["seed"].nunique()
            r["markets_with_any_find"] = int(hits)
            d = g[g["test"] == "D1"]
            r["against_the_usual"], r["against_the_pauses"] = (
                float(d[f"{k}: gap"].mean(skipna=False)) for k in ("usual", "pause"))
            if hits > CAL["limit_momentum"]:
                reasons.append(f"momentum alone passes for something in {hits} markets")
            if not r["against_the_usual"] > 0.02:
                reasons.append("the planted momentum cannot be seen, so the check of it is empty")
            elif not r["against_the_pauses"] < CAL["limit_lean"] * r["against_the_usual"]:
                reasons.append(f"of {r['against_the_usual']:.1%} of momentum "
                               f"{r['against_the_pauses']:.1%} is left against the pauses")
            continue
        if r["p_below_0.05"] is None or r["markets_with_a_find"] is None:
            reasons.append(f"{kind}: nothing was read")
            continue
        if r["p_below_0.05"] > CAL["limit_p"]:
            reasons.append(f"{kind}: {r['p_below_0.05']:.1%} of p-values below 0.05")
        if r["markets_with_a_find"] > CAL["limit_markets"]:
            reasons.append(f"{kind}: {r['markets_with_a_find']:.0%} of markets with a find")
        never = [t for t in TESTS if t not in r["p_below_0.05_by_test"] and t != "D4"]
        if never and kind == "noise":
            reasons.append(f"never enough cases on made-up markets: {', '.join(never)}")
    out["planted"] = {}
    for kind, aim in AIM.items():
        g = f[f["kind"] == kind]
        if not len(g):
            reasons.append(f"the planted effect {kind} was not looked for")
            continue
        aims = aim if isinstance(aim, tuple) else (aim,)
        got = {t: {"found": int(q["in_set"].sum()), "of": int(q["seed"].nunique()),
                   "estimate": float(q["estimate"].mean()),
                   "won": int(q["verdict"].isin(["won", "to the book"]).sum())}
               for t, q in g[g["test"].isin(aims)].groupby("test")}
        out["planted"][kind] = {"size": float(g["planted"].iloc[0]), "tests": got}
        if kind in ("go_on", "zone") and got[aim]["found"] < CAL["least_found"]:
            reasons.append(f"{aim}: the planted effect was found in {got[aim]['found']} of "
                           f"{got[aim]['of']} markets")
    files = [folder / f"curve_{p.stem.split('_')[-1]}.csv" for n, p in have.items()
             if n.startswith("noise")]
    if not files or not all(p.exists() for p in files):
        reasons.append("the curves of power are missing")
    else:
        out["power"] = smallest(pd.concat([pd.read_csv(p) for p in files], ignore_index=True))
    out["complete"] = bool(meta["full"]) and not missing
    out["passed"], out["reasons"] = out["complete"] and not reasons, reasons
    return out


def run(folder: Path, counts: dict | None = None, coins: int | None = None, start=None,
        draws: int | None = None, sizes: dict | None = None, processes: int = 8, say=print) -> dict:
    """The whole check, or with any argument a smaller one that opens no gate."""
    state = code_state()
    full = all(x is None for x in (counts, coins, start, draws, sizes))
    counts = counts or CAL["markets"]
    where = Path(folder) / state[:12] / ("full" if full else "small")
    where.mkdir(parents=True, exist_ok=True)
    todo = [j for j in jobs(counts) if not (where / f"{job_name(j)}.csv").exists()]
    say(f"{len(todo)} made-up markets to go; {where}")
    began = time.time()
    args = [(j, str(where), coins, start, draws or CAL["draws"], sizes or CAL["curve"],
             CAL["repeats"] if full else 1) for j in todo]
    if processes > 1:
        with ProcessPoolExecutor(processes) as pool:
            for n, name in enumerate(pool.map(one_market, args), 1):
                say(f"  {n}/{len(todo)} {name}, {(time.time() - began) / 60:.0f} minutes")
    else:
        for n, a in enumerate(args, 1):
            say(f"  {n}/{len(todo)} {one_market(a)}, {(time.time() - began) / 60:.0f} minutes")
    if code_state() != state:
        raise SystemExit("the code changed while the check ran: no summary written")
    out = plain(summary(where, {"code_state": state, "full": full,
                                "draws": draws or CAL["draws"]}, counts))
    (where / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    if full:
        (Path(folder) / "calibration.json").write_text(json.dumps(out, indent=1) + "\n")
    return out

