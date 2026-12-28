"""The noise check of the model stage, on made-up markets and random charts only.

    noise       nothing leads to anything. The maker's traps are in every market: a token swap in
                the middle of a coin's life, coins that never had or lose their spread. The money
                tests are read a second time with dear and jumping spreads, where whoever trades
                less looks better
    momentum    prices go on by themselves, pattern or not: no model may win on that
    figures     after a pattern the price goes the way of the buyers' gauge: a figure all have
    completes   patterns are completed more often if the buyers' gauge goes with the impulse, less
                often if it goes against it: a figure all have (put into the outcomes; the other
                effects are pushed into the prices)
    bars        the price goes the way told by the ORDER of volume in the last eight bars. No figure
                holds it, so only the network can find it: this is its reason to exist
    charts      fresh random walks and dealt charts: no recogniser may see more than the checklist

One market is one file under the hash of code and settings; a stopped check goes on.
"""

from __future__ import annotations

import json
import time
from concurrent.futures import ThreadPoolExecutor
from dataclasses import replace
from pathlib import Path

import numpy as np
import pandas as pd
from tests_crypto_engine2 import context as cx
from tests_crypto_engine2 import made_up as mu
from tests_crypto_engine2 import markets, noise2, panel

from . import events as ev
from . import judge3 as jg3
from . import models as md
from .settings import CAL, CONFIG, YEARS, E, code_state

KINDS = tuple(CAL["markets"])
MONEY = tuple(CONFIG["money"]["tests"])
AIM = {"figures": "way", "bars": "way", "completes": "complete"}


def plain(x):
    return noise2.plain(x)


# ------------------------------------------------------------------------------- from the panel
def stretches(p: panel.Panel4, share: float = 1.0, until: int | None = None) -> list:
    """``until``: no bar from this row on is handed over."""
    keep, out = np.arange(p.use.shape[1]) % 10 < 10 * share, []
    for i, a, b in p.pieces():
        b = b if until is None else min(b, until)
        if keep[i] and b - a > ev.d2.K["warm"] and p.use[a:b, i].any():
            out.append((i, a, p.tape(i, a, b), p.use[a:b, i]))
    return out


def walks(n: int, bars: int = 2000, first_seed: int = 5000) -> list:
    """Random walks, half of them with wild and calm spells. Their rows lie before all others."""
    out = []
    for k in range(n):
        s = mu.walk(bars, first_seed + k, bool(k % 2))
        q = s.volume * np.exp(s.close)
        out.append((-1 - k, -100_000, cx.Tape(s, q, q / 2, np.zeros(bars)), np.ones(bars, bool)))
    return out


def dated(p: panel.Panel4, f: pd.DataFrame) -> pd.DataFrame:
    """Month, week and size class of every event of the panel."""
    if not len(f):
        return f.assign(month=[], week=[], cls=[])
    row, i = f["row"].to_numpy(int), f["i"].to_numpy(int)
    day = p.days - pd.Timedelta(hours=1)
    return f.assign(month=(12 * day.year + day.month).to_numpy()[row], week=p.week[row],
                    cls=p.cls[row, i])


def begins(p: panel.Panel4) -> dict:
    out = {}
    for y in YEARS:
        k = np.flatnonzero(p.year == y)
        if len(k):
            out[y] = (int(k[0]), int(k[-1]) + 1)
    return out


def leaks(p: panel.Panel4, f: pd.DataFrame) -> dict:
    """Events of coins without a spread; windows that reach over a halt. Both must be zero."""
    g = f[f["row"] >= 0].drop_duplicates(["row", "i"])
    none = g.iloc[:0].assign(n=0)
    return noise2.leaks(p, noise2.seeing.Seen(g.assign(n=np.minimum(384, g["t"])), none, none,
                                              none))


def without(found: ev.Found, dropped: tuple, no_long_flags: bool) -> ev.Found:
    """Kinds his second round has thrown out leave, from learning and from judging."""
    c = found.cases
    if not len(c):
        return found
    out = c["name"].isin(list(dropped))
    if no_long_flags:
        out |= c["name"].isin(["flag", "bear_flag"]) & (c["n"] > 21)
    return replace(found, cases=c[~out].reset_index(drop=True))


def find(p: panel.Panel4, effect=None, dealt_share: float = 1.0, processes: int = 1,
         n_walks: int = E["walks"], say=None, until: int | None = None) -> tuple:
    """(events and pauses of the panel, [the same on dealt bars and random walks])."""
    real = ev.look(stretches(p, until=until), effect, processes=processes, say=say)
    if effect is not None:                                     # planted prices go into the panel
        for (i, a, b), t in zip(p.pieces(), list(real.tapes), strict=True):
            if b - a == len(t.s):
                p.put(i, a, t)
    chance = [ev.look(stretches(p, dealt_share, until), dealt=d, pauses=False, processes=processes)
              for d in range(E["dealt_draws"])]
    chance.append(ev.look(walks(n_walks), pauses=False, processes=processes))
    if say:
        say(f"  events: {real.cases.groupby('kind').size().to_dict()}, pauses "
            f"{real.pauses.groupby('kind').size().to_dict()}, on dealt bars and walks "
            f"{[len(c.cases) for c in chance]}")
    return real, chance


def predict(p: panel.Panel4, real: ev.Found, chance: list, trunk: md.Trunk, seeds: list,
            say=None, dropped: tuple = (), no_long_flags: bool = False, when: dict | None = None,
            learned=None) -> tuple:
    """(what was found and kept, forecasts of the test years, leaks). ``learned``: (coins, rows) ->
    which windows the recogniser was taught on; none on made-up markets."""
    real, *chance = (without(x, dropped, no_long_flags) for x in (real, *chance))
    if learned is not None:
        for t in (real.cases, real.pauses):
            t["learned"] = learned(t["i"].to_numpy(int), (t["a"] + t["t"]).to_numpy(int))
    fc = md.walk(real, chance, when or begins(p), trunk, seeds, CONFIG["money"]["top"], say=say)
    fc.f = dated(p, fc.f)
    return real, fc, leaks(p, fc.f) if len(fc.f) else {}


# ------------------------------------------------------------------------------------ one market
def jobs(counts: dict) -> list[dict]:
    order = ("figures", "bars", "completes", "momentum", "noise")
    return [{"kind": k, "size": CAL["planted"].get(k, 0.0),
             "seed": 1000 * (KINDS.index(k) + 41) + j} for k in order for j in range(counts.get(
                 k, 0))]


def job_name(j: dict) -> str:
    return f"{j['kind']}_{j['seed']}"


def read_market(j: dict, coins: int, start, end, processes: int, n_walks: int = E["walks"]
                ) -> tuple:
    began = time.time()
    with np.errstate(all="ignore"):
        _, p = markets.made(j["seed"], "momentum" if j["kind"] == "momentum" else "noise", coins,
                            start, end)
        panel.check(p)
        effect = (j["kind"], j["size"]) if j["kind"] in CAL["planted"] else None
        return p, *find(p, effect, 0.5, processes, n_walks), time.time() - began


def one_market(j: dict, read: tuple, where: Path, trunk: md.Trunk, draws: int, seeds: list) -> None:
    p, real, chance, reading = read
    began = time.time()
    with np.errstate(all="ignore"):
        real, fc, bad = predict(p, real, chance, trunk, seeds)
        t = jg3.table(fc, jg3.money(p, fc.f), p.weeks, draws).assign(kind=j["kind"])
        if j["kind"] == "noise":
            dear = jg3.money(noise2.dear(p, j["seed"]), fc.f)
            t = pd.concat([t, jg3.table(fc, dear, p.weeks, draws).assign(kind="spreads")],
                          ignore_index=True)
    t = t.assign(seed=j["seed"], planted=j["size"], seconds=time.time() - began, reading=reading,
                 **{f"note_{k}": v for k, v in (bad | real.notes).items()})
    part = where / f"{job_name(j)}.part"
    t.to_csv(part, index=False)
    part.replace(where / f"{job_name(j)}.csv")
    fc.f.filter(regex="^(kind|year|y|month|p .*)$").to_parquet(where / f"{job_name(j)}.parquet")


# ---------------------------------------------------------------------------------- the summary
def summary(where: Path, counts: dict, charts: dict | None, meta: dict) -> dict:
    """The rules of the plan. What is missing is a reason to fail."""
    want, reasons = [job_name(j) for j in jobs(counts)], []
    have = [where / f"{n}.csv" for n in want if (where / f"{n}.csv").exists()]
    if len(have) < len(want):
        reasons.append(f"{len(want) - len(have)} of {len(want)} markets are missing")
    if not have:
        return meta | {"complete": False, "passed": False, "reasons": reasons}
    f, out = pd.concat([pd.read_csv(p) for p in have], ignore_index=True), dict(meta)
    if f["p"].isna().any() or (f.groupby(["kind", "seed"])["test"].nunique()
                               != len(jg3.TESTS)).any():
        reasons.append("a p-value is missing")
    out["minutes_a_market"] = float(f.groupby(["kind", "seed"])["seconds"].first().mean() / 60)
    for k in ("cases_without_a_spread", "cases_over_a_halt"):
        out[k] = int(f.groupby(["kind", "seed"])[f"note_{k}"].first().sum()) if (
            f"note_{k}" in f) else 0
        if out[k]:
            reasons.append(f"{out[k]} {k.replace('_', ' ')}")
    for kind in ("noise", "spreads", "momentum"):
        g = f[f["kind"] == kind]
        if kind == "spreads":
            g = g[g["test"].isin(MONEY)]
        if not len(g):
            reasons.append(f"no market of the kind {kind}")
            continue
        ok, hit = g[g["enough"]], g.groupby("seed")["in_set"].any()
        out[kind] = {
            "markets": int(g["seed"].nunique()), "p_values": len(ok),
            "p_below_0.05": float((ok["p"] < 0.05).mean()) if len(ok) else None,
            "p_below_0.05_by_test": (ok["p"] < 0.05).groupby(ok["test"]).mean().to_dict(),
            "markets_with_a_find": float(hit.mean()),
            "won": g[g["verdict"].isin(["won", "to the book"])].groupby("test").size().to_dict(),
            "mean_gap": ok.groupby("test")["estimate"].mean().to_dict(),
            "mean_error": ok.groupby("test")["error"].mean().to_dict(),
            "cases": g.groupby("test")["cases"].mean().to_dict()}
        if not len(ok):
            reasons.append(f"{kind}: nothing could be read")
        elif out[kind]["p_below_0.05"] > CAL["limit_p"]:
            reasons.append(f"{kind}: {out[kind]['p_below_0.05']:.1%} of p-values below 0.05")
        most = CAL["limit_markets"] if kind != "momentum" else 1 / max(counts["momentum"], 1)
        won = g.assign(w=g["verdict"].isin(["won", "to the book"])).groupby("seed")["w"].any()
        if (won if kind == "momentum" else hit).mean() > most:
            reasons.append(f"{kind}: finds in {hit.mean():.0%} of markets")
    out["planted"] = {}
    for kind, asked in AIM.items():
        g = f[(f["kind"] == kind) & f["test"].isin([f"{asked}: {n}" for n in md.NAMES]
                                                   + [f"{asked}: network over the simple ones"])]
        if not len(g):
            reasons.append(f"the planted effect {kind} was not looked for")
            continue
        got = {t: {"found": int(q["in_set"].sum()), "of": len(q),
                   "won": int((q["verdict"] == "won").sum()),
                   "estimate": float(q["estimate"].mean())}
               for t, q in g.groupby("test")}
        out["planted"][kind] = {"size": CAL["planted"][kind], "tests": got}
        for n in ("regression", "trees") if kind != "bars" else ():
            if got[f"{asked}: {n}"]["found"] < CAL["least_found"]:
                reasons.append(f"{kind}: {n} found it in {got[f'{asked}: {n}']['found']} of "
                               f"{got[f'{asked}: {n}']['of']} markets")
    b = out["planted"].get("bars", {}).get("tests", {}).get("way: network")
    # no reason to stop, but the report has to say it: a network that cannot see this sees nothing
    # that the figures do not hold
    out["network_sees_what_no_figure_holds"] = bool(b and b["found"] >= CAL["least_found"])
    if charts is None:
        reasons.append("the random charts were not read")
    else:
        out["charts"] = charts
        for name, c in charts.items():
            for who, v in c.items():
                if who not in ("bars", "checklist") and v > c["checklist"]:
                    out.setdefault("speaks_too_often", []).append(f"{who} on {name}")
    out["complete"] = bool(meta["full"]) and len(have) == len(want) and charts is not None
    out["passed"], out["reasons"] = out["complete"] and not reasons, reasons
    return out


def run(folder: Path, trunk: md.Trunk, charts=None, counts: dict | None = None,
        coins: int | None = None, start=None, end=None, draws: int | None = None,
        processes: int = 8, say=print) -> dict:
    """``charts``: function that reads the random charts. Any argument that makes the check smaller
    opens no gate."""
    state = code_state()
    full = all(x is None for x in (counts, coins, start, end, draws)) and trunk.real
    counts = counts or CAL["markets"]
    where = Path(folder) / state[:12] / ("full" if full else "small")
    where.mkdir(parents=True, exist_ok=True)
    seen, path = None, where / "charts.json"
    if charts is not None:
        if not path.exists():
            path.write_text(json.dumps(plain(charts()), indent=1))
        seen = json.loads(path.read_text())
        say(f"random charts: {seen}")
    todo = [j for j in jobs(counts) if not (where / f"{job_name(j)}.csv").exists()]
    began = time.time()
    say(f"{len(todo)} made-up markets to go; {where}")
    size = (coins or CAL["coins"], start or CAL["start"], end or CAL["end"], processes,
            E["walks"] if full else 2)
    with ThreadPoolExecutor(1) as ahead:                       # the next market is read meanwhile
        coming = ahead.submit(read_market, todo[0], *size) if todo else None
        for n, j in enumerate(todo, 1):
            read = coming.result()
            coming = ahead.submit(read_market, todo[n], *size) if n < len(todo) else None
            one_market(j, read, where, trunk, draws or CAL["draws"], CAL["seeds"])
            del read
            say(f"  {n}/{len(todo)} {job_name(j)}, {(time.time() - began) / 60:.0f} minutes")
    if code_state() != state:
        raise SystemExit("the code changed while the check ran: no summary written")
    out = plain(summary(where, counts, seen, {"code_state": state, "full": full}))
    (where / "summary.json").write_text(json.dumps(out, indent=1) + "\n")
    if full:
        (Path(folder) / "calibration.json").write_text(json.dumps(out, indent=1) + "\n")
    return out
