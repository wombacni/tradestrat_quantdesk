"""ml_coin_week_rank_unranked: hashes, proof, step 1 on 2022 to 2024, and the doors of the read.

    export QUANTDESK_STORE=<the main checkout's store>
    P="python scripts/research_center.py run -- <python>"
    R=scripts/research/center/models/week_rank_unranked/ur_run.py
    <python> $R --hashes                    # once, before the freeze: files as bytes only
    $P $R --prove                           # the parent's published figure again, 2022 to 2024
    $P $R --made-up <new folder> [--edge 0.01]     # step 1 on a made-up store, the same path
    $P $R --step1 [--again "<reason>"]
    $P $R --enter-read "<reader>" --order "<where the head's order stands>"
    $P $R --read [--again "<reason>"]

--step1 stops unless the plan is frozen as it stands and settings and code are those of the frozen
commit; it runs once. A row "step 1 started" goes into trials.csv before anything is computed, the
rows of the forms before a figure is printed or saved; a repeat needs a reason, and the files of the
run before are set aside. First of all the program must give the parent's published known part; else
it stops and nothing of the new list is computed. --read asks in addition for an entered read, for
the hashes of the tables, and for a step 1 that ended with GO (ur_read.py).
"""

from __future__ import annotations

import argparse
import csv
import json
import shutil
import time
from pathlib import Path

import numpy as np
import pandas as pd
import ur_books as ub
import ur_list as ul
import ur_settings as ur
import v2_books as vb
import v2_engine as ve
import v2_run as vr
import wr_engine as we
import wr_figures as wf
import wr_inputs as wi
import wr_madeup as mu
import wr_run as wr
import wr_settings as st
import wr_sister as ws
from crypto_base import tables

TEAM, ROUND = "research center, models (quant)", "models-r04"
DATASET = ("ext/crypto_archive: Binance USD-margined perpetuals (hourly and 5-minute bars, "
           "funding, positioning), as cut by the parent")
START = pd.Timestamp("2021-12-31 01:00")     # of the market, as in the parent's check
WHAT = {"stakes": "one position a coin, fully paid, E / 84 a side: the form of this test",
        ub.TWICE: "the same at 10 bp and twice the half-spread",
        "stress": "the same, maintenance margin 10%",
        "leverage own margin": "twice the size, each position on its own margin at 50%",
        "leverage shared margin": "twice the size, one shared margin, no forced closing"}


# ------------------------------------------------------------------------------- rows and files
def gate() -> dict | None:
    """Returns exist only on a made-up store or under the frozen plan."""
    return None if mu.is_made_up() else ur.require_go()


def line(params: str, period: str, result: str, note: str, purpose: str, data: str = DATASET
         ) -> None:
    now = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
    with wr.TRIALS.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(
            [now, ROUND, "quant", ur.ID, params, data, period, purpose, result, note])


def rows_with(mark: str) -> list[dict]:
    """Rows of this test alone: the parent's forms have the same names."""
    with wr.TRIALS.open(newline="") as f:
        return [r for r in csv.DictReader(f) if (r["idea"], r["params"]) == (ur.ID, mark)]


def started(row: dict, what: str, period: str, purpose: str, again: str | None) -> None:
    """A run on real data leaves its row before it computes anything, also if it dies later."""
    mark = f"{what} started: {ur.ID}"
    before = len(rows_with(mark))
    if before and not again:
        raise SystemExit(f"{before} run(s) started before (--again <reason> to repeat)")
    line(mark, period, "none", f"code {row['commit'][:10]}; run {before + 1}; "
         f"{again or 'first run'}", purpose)


def register(runs: dict, what: str, span: tuple, purpose: str, team: str, row: dict, words: dict,
             again: str | None, data: str = DATASET) -> None:
    """A row for every form and run in the bench's register and in trials.csv. ``runs``: run ->
    form -> figures; ``words``: run -> word, noted at the form of the test."""
    from bench import registry
    from bench.engine import RunInfo

    rows, own = [], {"code": row["commit"][:10], "plan": row["sha256"][:10]}
    if again:
        own["again"] = again
    for run, forms in runs.items():
        for form, f in forms.items():
            note = (f"{what}, {run}: {WHAT[form]}; return {f['return']:.4f} a year, largest loss "
                    f"{f['largest_loss']:.4f}, stakes lost {f['stakes']['lost']}"
                    + (f"; {words[run]}" if form == "stakes" else "")
                    + (f"; again: {again}" if again else ""))
            rows.append((RunInfo(team, ur.ID, f"{what}: {form}", purpose,
                                 {"form": form, "run": run, **own}), data, span, f["sharpe"], note))
    registry.record_many(rows)
    for info, data_, _, x, note in rows:
        line(info.hypothesis_id, f"{span[0]} to {span[1]}", f"{x:.3f}", note, purpose, data_)


def lists(x: ul.Listed, scores: np.ndarray) -> pd.DataFrame:
    """Every coin on the list with its score, for a second person. No price, no return."""
    d, i = np.nonzero(x.steps.step4)
    return pd.DataFrame({"time": x.steps.times[d], "coin": pd.Categorical.from_codes(
        i, x.steps.names), "score": scores[d, i]})


def save(res: dict, tables_: dict[str, pd.DataFrame], out: Path, series: Path) -> None:
    for folder in (out, series):
        wr.set_aside(folder)
        folder.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(wr.plain(res), indent=1, allow_nan=False) + "\n")
    rows = [{"run": run, "form": form, **{k: v for k, v in f.items() if not isinstance(v, dict)},
             **{f"return_{y}": v["return"] for y, v in f["years"].items()},
             "stakes_lost": f["stakes"]["lost"], "stakes_mean": f["stakes"]["stakes_mean"]}
            for run, forms in res["forms"].items() for form, f in forms.items()]
    pd.DataFrame(rows).to_csv(out / "forms.csv", index=False, float_format="%.6f")
    for name, t in tables_.items():
        t.to_parquet(series / f"{name}.parquet", index=False)


# ---------------------------------------------------------------------------- proof, 2022 to 2024
def parents_steps(cfg: dict) -> tuple[dict, wi.Steps, we.Market]:
    """Her tables with the two holes filled, her steps 0 to 4, her market."""
    um = wi.filled(cfg["v2"]["first"])
    return um, wi.steps(cfg["v2"]["first"], um), wi.market(um, START)


def known_orders(s: wi.Steps, m: we.Market, eight: dict, cfg: dict) -> list[we.Order]:
    """Her known part: the mean rank of the eight signals over her step 4, made neutral there."""
    first = cfg["v2"]["first"]
    ranks = [ul.ft.ranks(x, s.step4) for x in eight.values()]
    known = np.where(s.step4, np.mean([np.nan_to_num(x) for x in ranks], axis=0), np.nan)
    top, low = wi.fifths(s.score(known, s.step4), s.step4, first)
    return wi.orders(s, top, low, m, first["hours"])


def prove(s: wi.Steps, m: we.Market, panels, cfg: dict, want: float | None, say
          ) -> tuple[dict, pd.Series]:
    """(proof, daily net returns of her known part in the form of stakes). Stops if the first
    version's engine does not give her published figure."""
    first, c = cfg["v2"]["first"], cfg["step1"]
    orders = known_orders(s, m, ws.eight(panels, s, first["hours"]), cfg)
    got = ub.a_year(we.run(m, orders, wr.rules(first)), c["start"], c["end"])
    proof = ub.agrees(got, want, cfg, "2022 to 2024", say)
    return proof, ve.run(m, orders, vr.rules(cfg["v2"], "stakes")).frame()["net"]


def scratch() -> Path:
    """A new folder in the store for her daily panels; one of a run that died is cleared."""
    work = st.store() / ur.STORE / "work"
    shutil.rmtree(work, ignore_errors=True)
    return work


# ------------------------------------------------------------------------------------ step 1
def step1(cfg: dict, say=print, again: str | None = None, want: float | None = None
          ) -> tuple[dict, dict]:
    """(result, tables for the store). ``want``: the published figure; None on made-up data."""
    row = gate()
    if row is not None:
        if want is None:
            raise ValueError("a real run needs the published figure")
        started(row, "step 1", "2022-01-01 to 2024-12-31", "dev", again)
    first, c = cfg["v2"]["first"], cfg["step1"]
    a, z = c["start"], c["end"]
    um, s, m = parents_steps(cfg)
    born = pd.DataFrame(np.nan_to_num(um["trades"]) > 0).idxmax(axis=1).to_numpy()
    say("the parent's steps 0 to 4")
    panels = ws.Panels(um, scratch())
    del um
    try:
        proof, known = prove(s, m, panels, cfg, want, say)
        rows = np.arange(len(m.names))
        eight, hers = ul.signals(panels, s.times, rows, first["hours"])
    finally:
        panels.close()
    path = st.store() / first["forecasts"]
    own = ul.rows_of(path, s.times[0])
    if not own[0].equals(s.times) or not np.array_equal(own[2], s.use):
        raise RuntimeError("the rows of the forecast file are not the parent's step 1")
    before = ul.ranked([ul.file_before(st.store(), s.times[0]), own], s.grid.w.assets)
    x = ul.the_list(s, rows, before, eight, hers, cfg, st.LAST)
    del s, eight, hers
    scores, counts = ul.score(x), ul.counts(x)
    say(f"the list: {counts['different_contracts']} contracts, middle day by quarter "
        f"{list(counts['middle_day_by_quarter'].values())}")
    orders = vb.orders(x.steps, scores, m, cfg["v2"])
    books = ub.run_forms(m, orders, cfg, say)
    rf = tables.bills("2024-12-31")
    parent = pd.read_parquet(st.store() / vr.STORE / "check" / "daily.parquet")
    parent = parent[parent["form"] == "stakes"].set_index("date")["net"]
    net = books["stakes"].frame().loc[a:z, "net"]
    new = cfg["beside"]["new_from"]["step1"]
    contracts = pd.DataFrame({
        "asset": wi.coins("um")["asset"], "spot": wi.coins("um")["asset"].isin(
            set(wi.coins("spot")["asset"])),
        "new": born >= tables.grid("um", 60).searchsorted(pd.Timestamp(new), side="right"),
        "late": False})
    res = {"conditions": ub.conditions(net, cfg), "proof": proof, "coins": counts,
           "forms": {"main": {k: ub.figures(b, m, a, z, rf, ub.rules(cfg, k).fee)
                              for k, b in books.items()}},
           "interval": wf.interval(net, first), "faults": ub.faults(books)}
    res["word"] = "FAULT" if res["faults"] else res["conditions"]["word"]
    res["beside"] = ub.beside(books, x, scores, contracts, parent, known.loc[a:z], cfg, a, z)
    say("what stands beside")
    lost = pd.concat([vr.lost_positions(b).assign(form=k) for k, b in books.items()],
                     ignore_index=True)
    return res, {"daily": ub.daily(books, rf, a, z), "list": lists(x, scores), "lost": lost}


def tell(res: dict) -> None:
    print(f"{res['data']} | {res['word']}" + "".join(f" | FAULT {x}" for x in res["faults"]))
    print(ub.FIRST_LINE)
    c = res.get("conditions")
    if c:
        print(f"(a) {c['a_return']:.1%} a year after costs, (b) without 2022 "
              f"{c['b_return_without_2022']:.1%}")
    for run, forms in res["forms"].items():
        for form, f in forms.items():
            years = ", ".join(f"{y} {v['return']:.1%}" for y, v in f["years"].items())
            s = f["stakes"]
            print(f"  {run}, {form}: {f['return']:.1%} a year, largest loss "
                  f"{f['largest_loss']:.1%}, Sharpe ratio {f['sharpe']:.2f} (above T-bills "
                  f"{f['sharpe_above_bills']:.2f}), volatility {f['volatility']:.1%} ({years}); "
                  f"cost {f['cost']:.1%}, funding {f['funding']:.1%}; stakes lost {s['lost']}"
                  + ("" if s["nothing_borrowed"] or "leverage" in form
                     else '; "NOTHING BORROWED" WAS NOT KEPT'))
    o = res["beside"]["overlaps"]
    n = res["beside"]["never_on_either_list_before"]
    print(f"never on either list before: {n['coins_a_day']:.1f} coins a day, "
          f"{n['gain_a_year']:.1%} a year of the gain")
    print(f"in both lists at once: {o['coin_days_in_both_lists']} of {o['coin_days_held']} "
          f"coin-days, {o['gain_in_them_a_year']:.1%} a year of the gain")


# --------------------------------------------------------------------------------- command line
def main(argv: list[str] | None = None) -> dict | None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    for k in ("--hashes", "--prove", "--step1", "--read"):
        what.add_argument(k, action="store_true")
    what.add_argument("--enter-read", metavar="READER")
    what.add_argument("--made-up", type=Path, metavar="FOLDER")
    ap.add_argument("--order", default="", help="read: where the head's written order stands")
    ap.add_argument("--edge", type=float, default=0.0, help="made up: drift a day of the score")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--again", help="the reason of a repeat; all rows are kept")
    a = ap.parse_args(argv)
    st.quiet()
    began, cfg = time.time(), ur.config()

    def say(text):
        now, most = st.memory()
        print(f"{time.time() - began:5.0f} s  {now:.1f} GB (most {most:.1f})  {text}", flush=True)
    if a.enter_read:
        import ur_read

        return ur_read.enter(a.enter_read, a.order)
    if a.read:
        ur.require_read()                                     # before anything else
        import ur_read

        return ur_read.run(cfg, say, a.again)
    if a.hashes:
        import v2_read

        v2_read.the_forecasts(v2_read.place())                # still the file the parent entered
        x = ur.write_hashes(st.store())
        print(f"{len(x['files'])} files, hashes in {ur.HASHES}")
        return x
    if a.prove:
        return only_the_proof(cfg, say)
    row, files, want = None, {}, None
    if a.step1:
        row = ur.require_go()
        if mu.is_made_up():
            raise SystemExit("this store is made up")
        out, series = ur.RESULTS / "step1", st.store() / ur.STORE / "step1"
        if (out / "result.json").exists() and not a.again:
            raise SystemExit(f"{out} holds a result (--again <reason> to repeat)")
        files, want = wr.files_read(cfg["v2"]["first"]), cfg["prove"]["known_part_2022_2024"]
        ur.check_hashes(st.store(), only=cfg["v2"]["first"]["forecasts"])
        say("the plan is frozen, the tables are those of the forecasts")
    else:
        import ur_madeup

        ur_madeup.write(a.made_up, edge=a.edge, seed=a.seed)
        out, series = a.made_up / "results", a.made_up / "series"
        say("made-up store written")
    res, tables_ = step1(cfg, say, a.again, want)
    data = f"{DATASET} [{files.get('tables', 'made up')}]"
    res |= {"id": ur.ID, "data": "real, 2022 to 2024" if row else "MADE UP", "files": files,
            "dataset": data, "again": a.again, "judged": [cfg["step1"]["start"],
                                                          cfg["step1"]["end"]],
            "seconds": time.time() - began, "memory_gb": st.memory()[1]}
    if row is not None:
        res["frozen"] = {k: row[k] for k in ("sha256", "commit", "time") if k in row}
        register(res["forms"], "step 1", tuple(res["judged"]), "dev", TEAM, row,
                 {"main": "; ".join(dict.fromkeys((res["word"], res["conditions"]["word"])))},
                 a.again, data)
    save(res, tables_, out, series)
    tell(res)
    return res


def only_the_proof(cfg: dict, say) -> dict:
    """The parent's published known part of 2022 to 2024 from this program. No list is made."""
    if mu.is_made_up():
        raise SystemExit("this store is made up")
    files = wr.files_read(cfg["v2"]["first"])
    line(f"proof of the program: {ur.ID}", "2022-01-01 to 2024-12-31", "none",
         "the parent's known part again, a published figure; nothing of the new list", "dev")
    um, s, m = parents_steps(cfg)
    say("the parent's steps 0 to 4")
    panels = ws.Panels(um, scratch())
    try:
        proof, _ = prove(s, m, panels, cfg, cfg["prove"]["known_part_2022_2024"], say)
    finally:
        panels.close()
    own = ul.rows_of(st.store() / cfg["v2"]["first"]["forecasts"], s.times[0])
    same = own[0].equals(s.times) and np.array_equal(own[2], s.use)
    say(f"rows of the forecast file are the parent's step 1: {same}")
    return proof | {"files": files, "rows_are_step_1": same, "memory_gb": st.memory()[1]}


if __name__ == "__main__":
    st.give_memory_back()
    main()
