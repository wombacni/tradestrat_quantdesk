"""The read of 2025 and 2026: one program, run by somebody who did not build it (plan, section 4).

    P="python scripts/research_center.py run -- <python>"
    R=scripts/research/center/models/week_rank_unranked/ur_run.py
    $P $R --enter-read "<reader>" --order "<where the head's order stands>"
    $P $R --read

Order: the doors; the hashes of the tables, taken before one of them is opened; the parent's known
part; the list; the six quality counts for its perpetuals; only then the books. Each of these stops
the run before a figure of the new list exists. Nothing is cut or loaded anew.
"""

from __future__ import annotations

import json
import time
from dataclasses import dataclass
from pathlib import Path

import numpy as np
import pandas as pd
import ur_books as ub
import ur_list as ul
import ur_run as ur1
import ur_settings as ur
import v2_books as vb
import v2_engine as ve
import v2_read as rd
import v2_run as vr
import v2_tables as vt
import v2_verdict as vv
import wr_figures as wf
import wr_madeup as mu
import wr_settings as st


@dataclass
class Place:
    """Where the read finds the parent's things and leaves its own. The tests take another."""

    parent: Path                        # tables, forecasts and series of the parent's read
    out: Path
    series: Path
    hashes: Path = ur.HASHES
    split: pd.Timestamp = st.LAST

    @property
    def forecasts(self) -> Path:
        return self.parent / "forecasts.npz"


def place() -> Place:
    return Place(st.store() / ur.READ, ur.RESULTS / "read", st.store() / ur.STORE / "read")


# ------------------------------------------------------------------------------ entering the read
def enter(reader: str, order: str) -> None:
    """The row in locked_reads.csv, before any file is opened. Once."""
    from bench import guard, prereg, registry

    row = ur.require_go()
    pre, _ = prereg.require_frozen(ur.ID)
    if not reader.strip() or not order.strip():
        raise SystemExit("name the reader, and where the head's written order stands")
    if guard._same_team(reader, pre.team):
        raise SystemExit("the reader must be somebody who did not build the test")
    after_step1(ur.RESULTS / "step1")
    with registry.locked_csv(prereg.locked_reads_path(), prereg.LOCKED_HEADER) as table:
        old = table.rows()
        if any(r["id"] == ur.ID and r["kind"] == "locked" for r in old):
            raise SystemExit("the read is entered already: it happens once")
        table.append([{
            "timestamp": registry.utc_now(), "id": ur.ID, "kind": "locked", "dataset": pre.dataset,
            "period": registry.period_text((pre.locked_start, pre.locked_end)), "hash": pre.sha256,
            "commit": row["commit"], "reader": f"{reader.strip()}; order: {order.strip()}",
            "earlier_reads_by_others": sum(r["dataset"] == pre.dataset and r["id"] != ur.ID
                                           for r in old)}])
    print("the read is entered in locked_reads.csv; commit it, then: --read")


def after_step1(folder: Path) -> dict:
    """The result of step 1; the read exists only after its GO, and not if any run of step 1 ended
    with STOPPED: of two outcomes the worse one counts, also of a run whose files are gone."""
    path = folder / "result.json"
    if not path.exists():
        raise SystemExit("step 1 has no result: no read")
    x = json.loads(path.read_text())
    if x["word"] != "GO":
        raise SystemExit(f"step 1 ended with {x['word']}: the read is not made")
    old = [json.loads(f.read_text()) for f in sorted(folder.glob("run_*/result.json"))]
    words = {w for y in old for w in (y["word"], y.get("conditions", {}).get("word"))}
    words |= {w for r in ur1.rows_with("step 1: stakes") for w in r["note"].split("; ")}
    if "STOPPED" in words:
        raise SystemExit("an earlier run of step 1 ended with STOPPED, and the worse outcome "
                         "counts: the read is not made")
    return x


# ------------------------------------------------------------------------ the quality of the data
def quality(j: vt.Joined, um_rows: np.ndarray, cfg: dict) -> dict:
    """The parent's six counts for the perpetuals of the list. Her function counts two of them, bars
    that do not hold and far opens, on spot and perpetuals and takes the worse one; asked here are
    the perpetuals, so for these two they stand in the place of spot. The spot coins of the list are
    read only where both markets are compared."""
    um = j.coins["um"]
    mates = j.coins["spot"].loc[j.coins["spot"]["asset"].isin(um["asset"].iloc[um_rows]), "coin"]
    both = vt.quality(j, list(mates), um_rows, cfg["v2"])
    alone = vt.quality(vt.Joined(j.new | {"spot": j.new["um"]}, j.coins | {"spot": um}, j.split,
                                 j.limit, j.start), list(um["coin"].iloc[um_rows]), um_rows,
                       cfg["v2"])
    own = ("bars_that_do_not_hold_open_and_close", "opens_far_from_the_last_close")
    out = {h: {n: (alone if n in own else both)["by_half_year"][h][n] for n in v}
           for h, v in both["by_half_year"].items()}
    limits = both["limits"]
    over = [f"{h}: {n}" for h, v in out.items() for n, y in v.items() if not y <= limits[n]]
    return {"by_half_year": out, "limits": limits, "over": over, "passed": not over,
            "contracts": len(um_rows), "contracts_not_compared_with_spot": int((~um["asset"].iloc[
                um_rows].isin(j.coins["spot"]["asset"])).sum())}


# ---------------------------------------------------------------------------------- the program
def measure(cfg: dict, say, p: Place, want: float | None) -> tuple[dict, dict]:
    """(result, tables for the store). ``want``: the parent's published known part."""
    ur.require_read()
    say(f"{ur.check_hashes(st.store(), p.hashes, p.parent)} files are those of the list")
    if want is None and not mu.is_made_up():
        raise ValueError("a real run needs the published figure")
    c, first = cfg["read"], cfg["v2"]["first"]
    a, z, limit = c["start"], c["end"], rd.limit_of(cfg)

    # 1 --------------------------------------------- the parent's program and her known part
    j = vt.load(p.parent / "tables", p.split - vb.RUN_UP)
    um = j.filled()
    s = vb.steps(j, um, p.forecasts)
    if [str(s.times[0]), str(s.times[-1])] != [str(pd.Timestamp(x)) for x in c["decisions"]]:
        raise SystemExit("STOP: the forecast file holds other decisions than the plan")
    m = vb.market(j, um, p.split - vt.DAY + vt.HOUR)
    say(f"the parent's steps 1 to 4: {len(s.times)} decisions")
    theirs = vb.orders(s, vb.scores(j, um, s, cfg["v2"])["known part"], m, cfg["v2"])
    known = ve.run(m, theirs, vr.rules(cfg["v2"], "known part"))
    proof = ub.agrees(ub.a_year(known, a, z), want, cfg, "2025 and 2026", say)
    known = known.frame()["net"]

    # 2 ---------------------------------------------------- the list and the quality of its data
    names = [str(x) for x in s.names]
    um_rows = vt.kept(j, names)[1]
    if len(um_rows) != s.grid.w.um.n:
        raise RuntimeError("the parent's world holds other perpetuals than her tables keep")
    eight, hers = ul.signals(vb.Panels(j, um), s.times, um_rows, first["hours"])
    del um
    own = ul.rows_of(p.forecasts)
    if not own[0].equals(s.times) or not np.array_equal(own[2], s.use):
        raise RuntimeError("the rows of the forecast file are not the parent's step 1")
    before = ul.ranked([ul.file_before(st.store(), s.times[0]), own], s.grid.w.assets)
    x = ul.the_list(s, um_rows, before, eight, hers, cfg, j.limit)
    del s, eight, hers
    counts = ul.counts(x)
    say(f"the list: {counts['different_contracts']} contracts, middle day by quarter "
        f"{list(counts['middle_day_by_quarter'].values())}")
    q = quality(j, um_rows[x.steps.step4.any(axis=0)], cfg)
    p.series.mkdir(parents=True, exist_ok=True)
    (p.series / "quality.json").write_text(json.dumps(q, indent=1) + "\n")
    say(f"quality of the data: {len(q['over'])} counts over their limit {q['over'] or ''}")
    if not q["passed"]:
        raise SystemExit("STOP: the data of the listed perpetuals are worse than the plan allows: "
                         f"no figure. Report to the head; the counts: {p.series / 'quality.json'}")

    # 3 ------------------------------------------------------------------------ only now the books
    scores = ul.score(x)
    orders = vb.orders(x.steps, scores, m, cfg["v2"])
    runs = {"main": ub.run_forms(m, orders, cfg, say)}
    again, held = vb.second_run(m, j, runs["main"], lambda n: ub.run_forms(n, orders, cfg, say))
    if again is not None:
        runs["held jumps booked"] = again
        say(f"{len(held)} jumps were held through: every form once more")
    rf, assets = rd.bills(pd.Timestamp(z)), j.coins["um"]["asset"].to_numpy()
    res = {"proof": proof, "coins": counts, "quality": q, "verdicts": {}, "forms": {
        run: {k: ub.figures(b, m, a, z, rf, ub.rules(cfg, k).fee) for k, b in b_.items()}
        for run, b_ in runs.items()},
        "held_jumps": [{k: h[k] for k in ("coin", "into", "back", "hours_without_trade")}
                       for h in held], "limit": str(limit.date()),
        "faults": [f"{run}, {f}" for run, b_ in runs.items() for f in ub.faults(b_)]}
    for run, b_ in runs.items():
        f = ub.verdict_figures(b_, assets, cfg)
        res["verdicts"][run] = {"word": ub.word_of_the_read(f, cfg), "figures": f}
    res["word"] = vv.worse(*(v["word"] for v in res["verdicts"].values()))
    net = runs["main"]["stakes"].frame().loc[a:z, "net"]
    res["interval"] = wf.interval(net, first)
    parent = pd.read_parquet(p.parent / "series" / "daily.parquet")
    parent = parent[(parent["run"] == "main") & (parent["form"] == "stakes")].set_index("date")
    new = pd.Timestamp(cfg["beside"]["new_from"]["read"])
    contracts = pd.DataFrame({
        "asset": assets, "spot": np.isin(assets, j.coins["spot"]["asset"].to_numpy()),
        "new": j.first_trade("um") >= j.times.searchsorted(new, side="right")})
    named = j.times.searchsorted(pd.Timestamp(cfg["beside"]["named_late_from"]), side="right")
    contracts["late"] = ~contracts["spot"] & (j.first_trade("um") >= named)
    res["beside"] = ub.beside(runs["main"], x, scores, contracts, parent["net"], known.loc[a:z],
                              cfg, a, z)
    say("what stands beside")
    daily = pd.concat([ub.daily(b_, rf, a, z, run) for run, b_ in runs.items()], ignore_index=True)
    lost = pd.concat([vr.lost_positions(b).assign(form=k, run=run) for run, b_ in runs.items()
                      for k, b in b_.items()], ignore_index=True)
    return res, {"daily": daily, "list": ur1.lists(x, scores), "lost": lost}


def earlier(out: Path) -> list[str]:
    """Words of runs before this one: a fault mended after figures were seen does not wipe out the
    first. Also of a run that died between its rows and its files."""
    files = [*sorted(out.glob("run_*/result.json")), *out.glob("result.json")]
    words = [json.loads(f.read_text())["word"] for f in files]
    entered = [w for r in ur1.rows_with("read: stakes") for w in vv.WORST_FIRST
               if w in r["note"].split("; ")]
    return words + [w for w in entered if w not in words]


def said(res: dict) -> str:
    f = res["verdicts"]["main"]["figures"]
    return (f"{res['word']}: {f['return']:.1%} a year after costs, p {f['p']:.3f}; without 10 and "
            f"11 October 2025 {f['without_the_two_days']:.1%}, without the three best coins "
            f"{f['without_three_best_coins']:.1%}, at twice the costs "
            f"{f['return_at_twice_the_costs']:.1%}")


def run(cfg: dict, say, again: str | None = None, p: Place | None = None,
        want: float | None = None, go: Path | None = None) -> dict:
    row, own, p, began = ur.require_read(), p is None, p or place(), time.time()
    if own:
        want = cfg["prove"]["known_part_read"]
    after_step1(go or ur.RESULTS / "step1")
    if (p.out / "result.json").exists() and not again:
        raise SystemExit(f"{p.out} holds a result (--again <reason> to repeat)")
    span = tuple(x[:10] for x in cfg["read"]["decisions"])
    ur1.started(row, "read", f"{span[0]} to {span[1]}", "locked", again)
    was = earlier(p.out)
    res, tables_ = measure(cfg, say, p, want)
    res |= {"id": ur.ID, "data": "MADE UP" if mu.is_made_up() else "2025 and 2026, read once",
            "dataset": ur1.DATASET, "again": again, "frozen": {k: row[k] for k in (
                "sha256", "commit")}, "judged": [cfg["read"]["start"], cfg["read"]["end"]],
            "seconds": time.time() - began, "memory_gb": st.memory()[1]}
    ur1.register(res["forms"], "read", tuple(res["judged"]), "locked",
                 "reader of the research center", row,
                 {k: v["word"] for k, v in res["verdicts"].items()}, again)
    late = res["beside"]["named_late"]
    if res["word"] == "CONFIRMED":
        res["first_lines"] = [ub.FIRST_LINE, "Without the contracts that only the list of names of "
                              "25 December 2026 lets in: "
                              f"{late['all others']['return']:.1%} a year."]
    if was:
        res["words_of_runs_before"] = was
        res["word"] = vv.worse(res["word"], *was)
    quality_ = p.series / "quality.json"
    kept = quality_.read_text()
    quality_.unlink()                                         # it belongs to this run
    ur1.save(res, tables_, p.out, p.series)
    quality_.write_text(kept)
    ur1.tell(res)
    for text in res.get("first_lines", [])[1:]:               # the first stands in ``tell``
        print(text)
    print(said(res))
    return res


