"""Proof that the depot "Coins ranked a week ahead" does what the read did: its own path, fed day by
day from the raw files, against the research code (docs/COIN_RANK_DEPOT.md, "The proof").

    python scripts/coin_rank_proof.py research WORK        the read's picks and stakes, once more
    python scripts/coin_rank_proof.py engine WORK          the depot's engine on them, all days
    python scripts/coin_rank_proof.py inputs WORK TABLES   the 61 inputs of November 2026
    python scripts/coin_rank_proof.py picks WORK TABLES    fifths, positions, daily returns
    python scripts/coin_rank_proof.py purchase WORK        the first purchase on 9 November
    python scripts/coin_rank_proof.py forecasts WORK TABLES STATES         kept models, both sides
    python scripts/coin_rank_proof.py estimate WORK TABLES STATES OTHER    the same with OTHER, that
                                                           holds the estimated funding of November

WORK and TABLES lie outside this repository. Days and tables are those the read has opened. It says
whether two ways agree and never how the rule did.
"""

from __future__ import annotations

import os
import pickle
import sys
import time
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from quantdesk.coin_rank import book, decide, engine, frozen, window  # noqa: E402
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank.frozen import ev, ft, instead, unlocked, ve, vt, we  # noqa: E402

STORE = Path(os.environ["QUANTDESK_STORE"])
HOME = STORE / "nl_results/center/ml_coin_week_rank_v2"
FIRST, LAST = pd.Timestamp("2026-11-01"), pd.Timestamp("2026-11-30")
H, DAY = dy.H, dy.DAY


# ------------------------------------------------------------------------------ the read's side
def research(work: Path) -> None:
    """Steps 1 to 5 and the form ``stakes`` by the programs of the read on its tables and stored
    forecasts; its daily returns must be the stored ones."""
    import v2_books as vb

    cfg = frozen.v2.config()
    j = vt.load(HOME / "read/tables", vt.v2.st.LAST - vb.RUN_UP)
    um = j.filled()
    s = vb.steps(j, um, HOME / "read/forecasts.npz")
    print(f"steps: {len(s.times)} decisions", flush=True)
    m = vb.market(j, um, vt.v2.st.LAST - DAY + H)
    final = s.score(s.mix("yearly"))
    o = vb.orders(s, final, m, cfg)
    b = ve.run(m, o, frozen.rules())
    net = b.frame()["net"]
    old = pd.read_parquet(HOME / "daily_check_and_read.parquet")
    old = old[(old["form"] == "stakes") & (old["date"] >= vt.v2.st.LAST)].set_index("date")["net"]
    both = net.index.intersection(old.index)
    print(f"daily returns of the read once more: {len(both)} days, largest difference "
          f"{(net[both] - old[both]).abs().max():.1e}")
    k = np.flatnonzero(s.times >= FIRST)
    with open(work / "research.pkl", "wb") as f:
        pickle.dump({"m": m, "orders": o, "net": net, "lost": b.forced, "times": s.times,
                     "names": s.names, "score": final[k], "use": s.use[k], "shape": s.use.shape,
                     "k": k}, f, protocol=5)


def load(work: Path) -> dict:
    with open(work / "research.pkl", "rb") as f:                # written above, by this program
        return pickle.load(f)


def engines(work: Path) -> None:
    """The depot's engine against the frozen one on the picks of the read, all 700 days."""
    r = load(work)
    m, o = r["m"], r["orders"]
    last = m.last
    began = time.time()
    # ``last + 1``: the read knew from its tables that a coin would not trade again
    c = engine.run(m, o, frozen.rules(), o[0].row, over=np.where(
        last < len(m.times) - 1, last + 1, engine.NEVER))
    e = np.r_[1.0, c.equity[24::24]]
    net = pd.Series(e[1:] / e[:-1] - 1, r["net"].index[1:])
    print(f"engine: {len(net)} days in {time.time() - began:.0f} s, largest difference of a daily "
          f"return {(net - r['net'].iloc[1:]).abs().max():.1e}")
    a = [(k, j) for k, j, _ in c.lost]
    print(f"stakes lost: {len(a)} and {len(r['lost'])}, the same hours and coins: "
          f"{sorted(a) == sorted((x[0], x[1]) for x in r['lost'])}")
    d = engine.run(m, o, frozen.rules(), o[0].row, over=book.endings(m.names, m.traded))
    n = pd.Series(np.r_[1.0, d.equity[24::24]]).pct_change().iloc[1:].to_numpy()
    gap = np.abs(n - net.to_numpy())
    print(f"an end known only after five days: {(gap > 1e-9).sum()} days differ, largest "
          f"{gap.max():.1e}, sum of differences {np.sum(n - net.to_numpy()):.1e}")


# --------------------------------------------------------------------------------- the inputs
def read_world():
    """The tables of the read as the world its inputs were made from, 22 months of run-up."""
    j = vt.load(HOME / "read/tables", vt.v2.st.LAST)
    names = [str(n) for n in np.load(HOME / "read/forecasts.npz")["names"]]
    _, um = vt.kept(vt.load(HOME / "read/tables", vt.v2.st.LAST - pd.DateOffset(months=19)), [
        str(n) for n in np.load(STORE / frozen.v2.config()["first"]["forecasts"])["names"]])
    return j, names, vt.world(j, names, um)


def research_inputs(work: Path) -> None:
    """Inputs of November 2026 by the read's way, and the raw market series behind them."""
    (j, names, w), raw, scale = read_world(), {}, ft._own_year

    def keep(x):
        raw[window.YEARLY[len(raw)]] = x
        return scale(x)
    with unlocked(j.limit):
        g = ft.make_grid(w, start=FIRST, end=LAST)
        with instead(ft, "_own_year", keep):
            t = ft.build(g)
    market = pd.DataFrame(raw, index=w.spot.times[np.arange(3, len(w.spot.times), 4)])
    window.write_market(work / "market.csv", market.loc["2025-06-01":])
    with open(work / "inputs.pkl", "wb") as f:
        pickle.dump({"times": g.times, "names": names, "m": t.m, "i": t.i, "x": t.x, "columns":
                     t.names}, f, protocol=5)


def own_inputs(work: Path, tables: Path, d: pd.Timestamp, funding: Path | None = None):
    win = window.Window(tables, funding or work / "nothing", d)
    return window.inputs(win, window.read_market(work / "market.csv"))


def inputs(work: Path, tables: Path) -> None:
    if not (work / "inputs.pkl").exists():
        research_inputs(work)
        print("inputs of the read's side made", flush=True)
    with open(work / "inputs.pkl", "rb") as f:
        r = pickle.load(f)
    key = pd.MultiIndex.from_arrays([r["times"][r["m"]], np.array(r["names"])[r["i"]]])
    theirs = pd.DataFrame(r["x"], key, r["columns"])
    gaps, only, rows, seconds = [], [0, 0], 0, []
    for d in pd.date_range(FIRST - DAY, LAST):
        began = time.time()
        p = own_inputs(work, tables, d)
        seconds.append(time.time() - began)
        mine = pd.DataFrame(p.t.x, pd.MultiIndex.from_arrays(
            [p.g.times[p.t.m], np.array(p.g.b.names)[p.t.i]]), p.t.names)
        mine = mine[mine.index.get_level_values(0).isin(r["times"])]
        t = theirs[(theirs.index.get_level_values(0) > d)
                   & (theirs.index.get_level_values(0) <= d + DAY)]
        both = t.index.intersection(mine.index)
        only[0], only[1] = only[0] + len(t) - len(both), only[1] + len(mine) - len(both)
        gaps.append((mine.loc[both, r["columns"]] - t.loc[both]).abs().max())
        rows += len(both)
    g = pd.concat(gaps, axis=1).max(axis=1)
    print(f"inputs: {rows} rows of {len(g)} columns; rows on one side only: read {only[0]}, depot "
          f"{only[1]}; columns equal to the last bit: {(g == 0).sum()}; {np.mean(seconds):.1f} s "
          "a day")
    print("largest difference of the others:", {k: float(f"{v:.1e}") for k, v in g[g > 0].items()})


# ------------------------------------------------------------------------------ the kept models
def models_of(file: Path):
    s = frozen.states.load(file, made_up=True)
    if s.header["made_up"]:
        print("MADE-UP MODELS: this shows the way, not the forecasts")
    return s


def table_of(p, z: dict) -> pd.DataFrame:
    return pd.DataFrame(z, pd.MultiIndex.from_arrays(
        [p.g.times[p.t.m], np.array(p.g.b.names)[p.t.i]]))


def forecasts(work: Path, tables: Path, file: Path) -> None:
    """The same models over the inputs and raw bars of the read's tables and over the depot's."""
    from types import SimpleNamespace

    s, days = models_of(file), pd.date_range(LAST - 7 * DAY, LAST)
    j, _, w = read_world()
    with unlocked(j.limit):
        g = ft.make_grid(w, start=days[0] + DAY, end=LAST)
        r = SimpleNamespace(g=g, t=ft.build(g))
    theirs = table_of(r, decide.forecasts(r, s))
    print("the read's side made", flush=True)
    mine = pd.concat([table_of(p, decide.forecasts(p, s)) for p in (
        own_inputs(work, tables, d) for d in days)])
    both = theirs.index.intersection(mine.index)
    gap = (mine.loc[both] - theirs.loc[both]).abs().max()
    print(f"forecasts: {len(both)} rows of {len(theirs)}; largest difference "
          f"{ {k: float(f'{v:.1e}') for k, v in gap.items()} }; spread of the forecasts "
          f"{ {k: float(f'{v:.1e}') for k, v in theirs.std().items()} }")
    mine.to_pickle(work / "forecasts.pkl")


def estimate(work: Path, tables: Path, file: Path, other: Path) -> None:
    """How far the estimated funding of a running month moves forecasts, scores and fifths."""
    s, rows, moved, sets = models_of(file), [], [], ([], [])
    m = load(work)["m"]
    at = {n: i for i, n in enumerate(m.names)}
    for d in pd.date_range("2026-11-10", LAST):
        got = []
        for t in (tables, other):
            p = own_inputs(work, t, d)
            z = decide.forecasts(p, s)
            got.append((table_of(p, z), decide.choose(p, z, list(p.g.times), {})))
        (a, one), (b, two) = got
        rows.append(pd.concat([(a - b).abs().max(), a.std(), pd.Series({k: a[k].corr(
            b[k], method="spearman") for k in a})], axis=1, keys=["gap", "spread", "rank"]))
        for x, y in zip(one, two, strict=True):
            v = [{(r["perpetual"], r["side"]) for r in q.rows if r["side"]} for q in (x, y)]
            moved.append((len(v[0]), len(v[0] - v[1])))
            for q, own in ((x, sets[0]), (y, sets[1])):
                own.append(we.Order(int(m.times.get_loc(q.time)), *(np.array(
                    [at[r["perpetual"]] for r in q.rows if r["side"] == k], dtype=int)
                    for k in (1, -1))))
    f, n = pd.concat(rows), np.array(moved)
    print(f"funding estimated instead of true, {len(n)} decisions: largest move of a forecast "
          f"{f['gap'].groupby(level=0).max().round(4).to_dict()}, spread of the forecasts "
          f"{f['spread'].groupby(level=0).mean().round(4).to_dict()}, mean rank correlation "
          f"{f['rank'].groupby(level=0).mean().round(5).to_dict()}; {n[:, 1].sum()} of "
          f"{n[:, 0].sum()} places in the fifths change, in {(n[:, 1] > 0).sum()} decisions")
    a, b = (pd.Series(engine.run(m, [o for o in own if o.row < len(m.times) - 1], frozen.rules(),
                                 own[0].row).equity[20::24]).pct_change() for own in sets)
    print(f"a day's return with the picks of either, same prices and true funding: largest "
          f"difference {1e4 * (a - b).abs().max():.1f} bp, mean {1e4 * (a - b).abs().mean():.1f}; "
          f"{len(a) - 1} days")


# ----------------------------------------------------------------------- picks, positions, returns
def picks(work: Path, tables: Path) -> None:
    """The depot from its own files with the forecasts of the read, once with the read's drawing of
    equal scores and once with its own."""
    r, f = load(work), np.load(HOME / "read/forecasts.npz")
    names, times = [str(n) for n in f["names"]], pd.DatetimeIndex(f["times"])
    stored = {m: pd.Series(f[m], pd.MultiIndex.from_arrays([times[f["m"]], np.array(names)[f[
        "i"]]])) for m in decide.MODELS}
    noise = np.random.default_rng([ev.BASE["seed"], 77, 0]).random(r["shape"])
    cols, now, plain = {n: i for i, n in enumerate(names)}, {}, decide.score

    def as_read(z, use, vol, beta, time):
        """The final score with the read's own random order of equal scores."""
        own = np.array([noise[times.get_loc(time), cols[n]] if n in cols else 0.5
                        for n in now["names"]])[None]
        with instead(ev, "ordered", lambda z, use: ft.ranks(z, use) + 1e-5 * (own - 0.5)):
            mix = np.mean([ft.ranks(z[m], use) for m in decide.MODELS], axis=0)
            v = ft.ranks(vol, use)
            return ev.neutral(mix, use, [v, v * v, ft.ranks(beta, use)]).astype(np.float32)
    done = {}
    for how, score in (("read's order of equal scores", as_read), ("own order", plain)):
        folder = work / ("decisions_read" if score is as_read else "decisions_own")
        differ = sides = other = far = n = 0
        for d in pd.date_range(FIRST - DAY, LAST):
            p = own_inputs(work, tables, d)
            now["names"] = p.g.b.names
            key = pd.MultiIndex.from_arrays([p.g.times[p.t.m], np.array(p.g.b.names)[p.t.i]])
            z = {m: stored[m].reindex(key).to_numpy(np.float32) for m in decide.MODELS}
            with instead(decide, "score", score):
                got = decide.choose(p, z, [t for t in p.g.times if FIRST <= t <= LAST + 20 * H],
                                    {})
            for one in got:
                if not decide.file_of(folder, one.time).exists():
                    decide.write(folder, one)
                o = r["orders"][times.get_loc(one.time)]
                want = [{r["m"].names[i] for i in x} for x in (o.long, o.short)]
                have = [{x["perpetual"] for x in one.rows if x["side"] == s} for s in (1, -1)]
                n, sides = n + 1, sides + len(want[0]) + len(want[1])
                other += sum(len(a - b) for a, b in zip(want, have, strict=True))
                differ += want != have
                k = int(np.flatnonzero(r["k"] == times.get_loc(one.time))[0])
                s = {names[i]: r["score"][k, i] for i in np.flatnonzero(r["use"][k])}
                far = max([far, *(abs(s[x["coin"]] - x["score"]) for x in one.rows)])
        print(f"{how}: {n} decisions, {differ} with another fifth; {other} of {sides} places "
              f"differ; largest difference of a final score {far:.1e}", flush=True)
        done[how] = returns(work, tables, folder, r)
    a, b = done.values()
    print(f"own order against the read's: largest difference of a daily return "
          f"{(a - b).abs().max():.1e}, mean {(a - b).abs().mean():.1e}")


def returns(work: Path, tables: Path, folder: Path, r: dict) -> pd.Series:
    """The depot's book on its own prices from 1 November, empty at the start, against the frozen
    engine on the read's tables and picks from the same day."""
    prices, all_times = work / f"prices_{folder.name}", decide.times(FIRST, LAST + 20 * H)
    if not prices.exists():
        for d in pd.date_range(FIRST - DAY, LAST):
            t = dy.read(tables, d)
            book.write_prices(prices, t, book.wanted(folder, FIRST, min(
                d + 2 * DAY, all_times[-1]), t.names["um"]))
    p = book.read_prices(prices, work / "nothing", [])
    at, mine = {n: i for i, n in enumerate(p.m.names)}, []
    for t in all_times:
        rows = decide.read(folder, t).rows
        mine.append(we.Order(int(p.m.times.get_loc(t)), *(np.array([at[x["perpetual"]] for x in rows
                    if x["side"] == s], dtype=int) for s in (1, -1))))
    c = engine.run(p.m, mine, frozen.rules(), mine[0].row, over=p.over)
    m, days = r["m"], pd.date_range(FIRST, LAST)
    own = [o for o, t in zip(r["orders"], r["times"], strict=True) if t >= FIRST]
    b = ve.run(m, own, frozen.rules())
    net = b.frame()["net"].reindex(days)
    got = pd.Series(c.equity[24::24] / np.r_[1.0, c.equity[24:-24:24]] - 1, days)
    now = b.deals[b.deals["why"] == "open"].groupby("coin")["units"].sum()
    theirs = pd.Series({m.names[int(i)]: u * float(m.mark[-1, int(i)]) for i, u in now.items()})
    ours = pd.Series(c.ledger.units[0] * p.m.mark[-1], p.m.names)
    ours = ours[ours != 0]
    print(f"  {len(days)} days: largest difference of a daily return {(got - net).abs().max():.1e};"
          f" positions at the end: {len(theirs)} and {len(ours)}, the same coins "
          f"{set(theirs.index) == set(ours.index)}, largest difference "
          f"{ours.sub(theirs, fill_value=0).abs().max():.1e} of the money", flush=True)
    return got


def purchase(work: Path) -> None:
    """The first purchase as if the depot had started on 9 November 2026: from its own decisions
    and prices, against the parts that live in the frozen engine at that hour, each worth E/84 a
    side at the price of the fill."""
    start, r, rules = pd.Timestamp("2026-11-09"), load(work), frozen.rules()
    folder = work / "decisions_read"
    p = book.read_prices(work / f"prices_{folder.name}", work / "nothing", [])
    at, mine = {n: i for i, n in enumerate(p.m.names)}, []
    for t in decide.times(start - 7 * DAY + 4 * H, start):
        rows = decide.read(folder, t).rows
        mine.append(we.Order(int(p.m.times.get_loc(t)), *(np.array([at[x["perpetual"]] for x in rows
                    if x["side"] == s], dtype=int) for s in (1, -1))))
    row = mine[-1].row
    first = engine.survivors(p.m, mine, rules, row + rules.wait)
    c = engine.run(p.m, mine, rules, row, row + rules.wait + 1, p.over, first)
    ours = pd.Series(c.ledger.units[0], p.m.names)
    m = r["m"]
    fill = int(m.times.get_loc(start)) + rules.wait
    own = [o for o, t in zip(r["orders"], r["times"], strict=True) if t >= FIRST]
    d = ve.run(m, own, rules).deals
    d = d[(d["entry"] <= fill) & (d["exit"] > fill)]
    side = np.array([len(own[n].long if u > 0 else own[n].short) for n, u in zip(
        d["part"].astype(int), d["units"], strict=True)])
    j = d["coin"].astype(int).to_numpy()
    units = np.sign(d["units"]) / 84 / side / m.open[fill, j]
    theirs = units.groupby([m.names[i] for i in j]).sum()
    scale = c.scaled[0][1] if c.scaled else 1.0
    price = pd.Series(p.m.open[row + rules.wait], p.m.names)
    gap = ours[ours != 0].sub(theirs * scale, fill_value=0) * price
    never = sum(int((~k).sum()) for _, k in first)
    print(f"first purchase on {start.date()}: {d['part'].nunique()} living parts, {len(d)} places "
          f"in the frozen engine, {sum(int(k.sum()) for _, k in first)} here ({never} not held any "
          f"more); net positions {len(theirs[theirs.abs() > 0])} and {(ours != 0).sum()}, largest "
          f"difference {gap.abs().max():.1e} of the money; bought {scale:.6f} of the size, cost "
          f"{1e4 * c.cost.sum():.1f} bp of the money, gross "
          f"{(ours.abs() * price).sum():.3f}")


def main() -> None:
    what, work = sys.argv[1], Path(sys.argv[2]).resolve()
    if work.is_relative_to(ROOT):
        raise SystemExit("the work folder may not lie in this repository")
    work.mkdir(parents=True, exist_ok=True)
    np.seterr(invalid="ignore", divide="ignore", over="ignore")
    more = [Path(x).resolve() for x in sys.argv[3:]]
    {"research": research, "engine": engines, "inputs": inputs, "picks": picks,
     "purchase": purchase, "forecasts": forecasts, "estimate": estimate}[what](work, *more)


if __name__ == "__main__":
    main()
