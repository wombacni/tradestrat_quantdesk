"""ml_coin_week_rank_v2: the check on 2022 to 2024, and the doors of the read.

    P="python scripts/research_center.py run -- <python>"
    R=scripts/research/center/models/week_rank_v2/v2_run.py
    $P $R --made-up <new folder> [--edge 0.004]    # the check on a made-up store, the same path
    $P $R --check [--again "<fault that was mended>"]
    $P $R --enter-read "<reader>" --order "<where the head's order stands>"
    $P $R --read forecasts                         # inputs, fits, forecasts; no outcome joined
    $P $R --read books                             # only then the books

--check stops unless the plan is frozen as it stands and settings and code are those of the frozen
commit; it runs once. A row "check started" goes into trials.csv before anything is computed, the
rows of the four forms before a figure is printed or saved; a repeat needs a reason, and the files
of the run before are set aside. --read asks in addition for an entered read (v2_read.py).
"""

from __future__ import annotations

import argparse
import csv
import json
import time
from collections import Counter
from pathlib import Path

import numpy as np
import pandas as pd
import v2_engine as ve
import v2_settings as v2
import wr_engine as we
import wr_figures as wf
import wr_inputs as wi
import wr_madeup as mu
import wr_run as wr
import wr_settings as st
from crypto_base import tables

RESULTS = st.ROOT / "docs" / "research" / "next-level" / "results" / v2.ID
FEW = 5                                      # "more than a few" in step 8: this many are a few
STORE = f"nl_results/center/{v2.ID}"
WHAT = {"stakes": "one position a coin, fully paid, E / 84 a side: the form of this test",
        "stress": "the same, maintenance margin 10%",
        "cap": "the same, no new short beyond 4% of the equity net",
        "dearer way": "every part with its own stakes, nothing netted"}


# ------------------------------------------------------------------------------------ the forms
def rules(cfg: dict, form: str) -> ve.Rules:
    """The rules of a form; fee, spread, holding time and fill are the parent's."""
    r, s = wr.rules(cfg["first"]), cfg["stake"]
    own = {"parts": s["parts_a_side"], "hold": r.hold, "wait": r.wait, "fee": r.fee,
           "no_spread": r.no_spread, "end_times": r.end_times, "maintenance": s["maintenance"],
           "backing": s["backing"], "netting": s["netting"]}
    own |= {"stress": {"maintenance": s["maintenance_stress"]},
            "cap": {"cap": cfg["cap_of_equity"]},
            "dearer way": {"netting": False}}.get(form, {})
    lever = cfg["leverage"]
    own |= {"at 10 bp": {"fee": cfg["read"]["watch"]["fee_bp"] / 1e4},
            "leverage own margin": {"parts": lever["parts_a_side"], "backing": lever["backing"],
                                    "maintenance": lever["maintenance"]},
            "leverage shared margin": {"parts": lever["parts_a_side"], "maintenance": None,
                                       "limited": False}}.get(form, {})
    return ve.Rules(**own)


def kept(b: ve.Book) -> bool:
    """Whether "nothing borrowed" was kept: free money below zero in no more than a few cases (five)
    and never by more than 1% of the equity."""
    return len(b.uncovered) <= FEW and all(x >= -0.01 for _, x, _ in b.uncovered)


def lost_positions(b: ve.Book) -> pd.DataFrame:
    """Every closed position: coin, hour, side (for the second person), its worth at the last mark
    over the equity at the start of the day, and whether its last new part alone would have been
    closed too."""
    at = {d: i for i, d in enumerate(b.days)}
    t = pd.DataFrame([{"coin": b.names[c], "hour": b.times[k], "side": "short" if u < 0 else
                          "long", "day": b.when[k], "share": worth / b.equity[at[b.when[k]]],
                          "also": also} for k, c, worth, also, u in b.forced],
                     columns=["coin", "hour", "side", "day", "share", "also"])
    return t.astype({"hour": "datetime64[ns]", "day": "datetime64[ns]", "share": float})


def stakes(b: ve.Book, f: dict, start, end) -> dict:
    """What is said about the stakes, for the judged days."""
    on = np.asarray((b.days >= pd.Timestamp(start)) & (b.days <= pd.Timestamp(end)))
    rows = {d: i for i, d in enumerate(b.days)}
    t = lost_positions(b)
    t = t[t["day"].between(pd.Timestamp(start), pd.Timestamp(end))]
    mean, years = float(b.margins[on, 0].mean()), t["day"].dt.year.value_counts()
    scaled = {d for d in b.scaled if on[rows[d]]}
    return {"lost": len(t), "positions_begun": b.opened, "lost_share": len(t) / max(b.opened, 1),
            "money_lost": float(t["share"].sum()),
            "money_lost_a_year": float(t["share"].sum() * 365 / on.sum()),
            "lost_by_year": {int(y): int(n) for y, n in years.sort_index().items()},
            "owed_to_an_old_entry_price": int((~t["also"].astype(bool)).sum()),
            "days_scaled": len(scaled), "least_share_of_a_part": min(b.shares, default=1.0),
            "left_out_by_scaling": sum(1 - s for s in b.shares) / max(b.counts["orders"], 1),
            "uncovered": len(b.uncovered), "uncovered_worst": min(
                (x for _, x, _ in b.uncovered), default=0.0),
            "uncovered_why": dict(Counter(w for *_, w in b.uncovered)),
            "nothing_borrowed": kept(b),
            "stakes_mean": mean, "stakes_largest": float(b.margins[on, 1].max()),
            "return_on_money_at_stake": f["return"] / mean, "least_free_money": b.least_free,
            "largest_gap_of_the_ledger": b.gap, "largest_loss_of_a_stake": b.largest_loss,
            "counts": b.counts}


def same_as_parent(m: we.Market, orders: list, cfg: dict) -> float:
    """Largest difference of a daily return between this engine without closing, without a limit on
    free money and at the parent's size, and the parent's own engine."""
    r = wr.rules(cfg["first"])
    own = ve.run(m, orders, ve.Rules(**{k: getattr(r, k) for k in (
        "parts", "hold", "wait", "fee", "spread_times", "no_spread", "end_times")},
        maintenance=None, limited=False))
    return float(np.abs(own.frame()["net"] - we.run(m, orders, r).frame()["net"]).max())


def one_form(b: ve.Book, m: we.Market, start, end) -> tuple[dict, dict]:
    b.times, b.when = m.times, (m.times - wi.HOUR).normalize()
    f = wf.figures(b.frame(), start, end)
    return f, stakes(b, f, start, end)


# ------------------------------------------------------------------------------------ the check
def gate() -> dict | None:
    """Returns exist only on a made-up store or under the frozen plan."""
    return None if mu.is_made_up() else v2.require_go()


def check(cfg: dict, say=print, again: str | None = None) -> tuple[dict, dict]:
    """(result, daily table by form), 2022 to 2024."""
    row = gate()
    if row is not None:
        started(row, "check", again)
    a, z = cfg["check"]["start"], cfg["check"]["end"]
    um = wi.filled(cfg["first"])
    s = wi.steps(cfg["first"], um)
    m = wi.market(um, pd.Timestamp("2021-12-31 01:00"))
    final = s.score(s.mix(cfg["first"]["fits"]["main"]))
    orders = wi.orders(s, *wi.fifths(final, s.step4, cfg["first"]), m, cfg["first"]["hours"])
    say("steps 0 to 5")
    res, frames, lost = {"forms": {}, "stakes": {}}, {}, {}
    res["difference_to_the_parent"] = same_as_parent(m, orders, cfg)
    say("the engine against the parent's")
    for form in cfg["forms_check"]:
        b = ve.run(m, orders, rules(cfg, form))
        frames[form] = b.frame()
        res["forms"][form], res["stakes"][form] = one_form(b, m, a, z)
        lost[form] = lost_positions(b).assign(form=form)
        if form == "stakes":
            n = frames[form].loc[a:z, "net"]
            res["months"] = {str(k): float(v) for k, v in n.groupby(
                n.index.to_period("M")).sum().items()}
            res["interval"] = wf.interval(n, cfg["first"])
        say(form)
    res |= judged(res, cfg)
    frames["lost"] = pd.concat(lost.values(), ignore_index=True)
    return res, frames


def judged(res: dict, cfg: dict) -> dict:
    """The two things the check decides."""
    x = res["stakes"].values()
    faults = [w for w, bad in (
        ("another daily return than the parent", not res["difference_to_the_parent"] <= 1e-9),
        ("the ledger does not add up", any(not y["largest_gap_of_the_ledger"] <= 1e-9 for y in x)),
        ("free money below zero without a named case", any(
            not y["least_free_money"] >= -1e-12 and not y["uncovered"] for y in x)),
        ("a loss beyond the stake", any(not y["largest_loss_of_a_stake"] <= 1 + 1e-9 for y in x)))
        if bad]
    enough = bool(res["forms"]["stakes"]["return"] >= cfg["check"]["least_return"])
    said = "FAULT: no read" if faults else (
        "no fault; the stakes form makes the least return" if enough else
        "no fault; below the least return: the head decides")
    return {"faults": faults, "least_return_made": enough, "said": said}


# ------------------------------------------------------------------------------ what is written
def started(row: dict, what: str, again: str | None) -> None:
    """A run on real data leaves its row before it computes anything, also if it dies later."""
    mark = f"{what} started: {v2.ID}"
    with wr.TRIALS.open(newline="") as f:
        before = sum(x["params"] == mark for x in csv.DictReader(f))
    if before and not again:
        raise SystemExit(f"{before} run(s) started before (--again <reason> to repeat)")
    first, last = (x[:10] for x in v2.config()["read"]["decisions"])
    line(mark, "2022-01-01 to 2024-12-31" if what == "check" else f"{first} to {last}",
         "none", f"code {row['commit'][:10]}; run {before + 1}; {again or 'first run'}",
         "dev" if what == "check" else "locked")


def line(params: str, period: str, result: str, note: str, purpose: str, data: str = wr.DATASET
         ) -> None:
    now = pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")
    with wr.TRIALS.open("a", newline="") as f:
        csv.writer(f, lineterminator="\n").writerow(
            [now, wr.ROUND, "quant", v2.ID, params, data, period, purpose, result, note])


def register(res: dict, cfg: dict, row: dict) -> None:
    from bench import registry
    from bench.engine import RunInfo

    span = cfg["check"]["start"], cfg["check"]["end"]
    own = {"code": row["commit"][:10], "plan": row["sha256"][:10]}
    if res.get("again"):
        own["again"] = res["again"]
    rows = []
    for form, x in res["forms"].items():
        note = (f"check: {WHAT[form]}; return {x['return']:.4f} a year, largest loss "
                f"{x['largest_loss']:.4f}, stakes lost {res['stakes'][form]['lost']}"
                + (f"; again: {res['again']}" if res.get("again") else ""))
        rows.append((RunInfo(wr.TEAM, v2.ID, f"check: {form}", "dev", {"form": form, **own}),
                     res["dataset"], span, x["sharpe"], note))
    registry.record_many(rows)
    for (info, data, _, x, note) in rows:
        line(info.hypothesis_id, f"{span[0]} to {span[1]}", f"{x:.3f}", note, "dev", data)


def daily(frames: dict, start, end) -> pd.DataFrame:
    """For the strategy record: net, at double cost, T-bill rate, exposure. Idle money earns nothing
    in ``net``."""
    rf = tables.bills("2024-12-31")
    return pd.concat([pd.DataFrame({
        "date": f.index, "form": name, "net": f["net"], "net_2x": f["net"] - f["cost"],
        "gross": f["net"] + f["cost"], "rf": rf.reindex(f.index), "exposure": f["exposure"]})
        for name, f in ((k, v.loc[start:end]) for k, v in frames.items() if k != "lost")],
        ignore_index=True)


def save(res: dict, frames: dict, cfg: dict, out: Path, series: Path) -> None:
    for folder in (out, series):
        wr.set_aside(folder)
        folder.mkdir(parents=True, exist_ok=True)
    (out / "result.json").write_text(json.dumps(wr.plain(res), indent=1, allow_nan=False) + "\n")
    t = pd.DataFrame(res["forms"]).T.rename_axis("form").reset_index()
    t.to_csv(out / "forms.csv", index=False, float_format="%.6f")
    flat = {k: {a: b for a, b in v.items() if not isinstance(b, dict)} for k, v in
            res["stakes"].items()}
    pd.DataFrame(flat).T.rename_axis("form").reset_index().to_csv(out / "stakes.csv", index=False,
                                                                  float_format="%.6f")
    daily(frames, cfg["check"]["start"], cfg["check"]["end"]).to_parquet(
        series / "daily.parquet", index=False)
    frames["lost"].to_csv(series / "lost.csv", index=False)


def tell(res: dict) -> None:
    print(f"{res['data']} | {res['said']}" + "".join(f" | {x}" for x in res["faults"]))
    print(f"engine against the parent's: {res['difference_to_the_parent']:.1e} a day at most")
    for form, x in res["forms"].items():
        s = res["stakes"][form]
        years = ", ".join(f"{y} {x[f'return_{y}']:.1%}" for y in wf.YEARS)
        print(f"  {form}: {x['return']:.1%} a year, largest loss {x['largest_loss']:.1%}, Sharpe "
              f"ratio {x['sharpe']:.2f}, volatility {x['volatility']:.1%} ({years}); cost "
              f"{x['cost']:.1%}, funding {x['funding']:.1%}")
        print(f"    stakes lost {s['lost']} ({s['lost_share']:.2%} of positions), "
              f"{s['money_lost_a_year']:.1%} of the equity a year, "
              f"{s['owed_to_an_old_entry_price']} owed to an old entry price; scaled on "
              f"{s['days_scaled']} days "
              f"({s['left_out_by_scaling']:.1%} of the new parts left out); free money below zero "
              f"{s['uncovered']} times, worst {s['uncovered_worst']:.2%}"
              f"{'' if s['nothing_borrowed'] else ' (NOTHING BORROWED WAS NOT KEPT)'}; stakes "
              f"{s['stakes_mean']:.0%} of the equity, at most {s['stakes_largest']:.0%}; "
              f"{s['return_on_money_at_stake']:.1%} a year on the money at stake")


# ------------------------------------------------------------------------------- command line
def main(argv: list[str] | None = None) -> dict | None:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    what = ap.add_mutually_exclusive_group(required=True)
    what.add_argument("--check", action="store_true")
    what.add_argument("--read", choices=("forecasts", "books"))
    what.add_argument("--enter-read", metavar="READER")
    what.add_argument("--made-up", type=Path, metavar="FOLDER")
    ap.add_argument("--order", default="", help="read: where the head's written order stands")
    ap.add_argument("--edge", type=float, default=0.004, help="made up: drift a day of the score")
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--again", help="the fault that was mended; all rows are kept")
    a = ap.parse_args(argv)
    st.quiet()
    began, cfg, row, files = time.time(), v2.config(), None, {}

    def say(text):
        now, most = st.memory()
        print(f"{time.time() - began:5.0f} s  {now:.1f} GB (most {most:.1f})  {text}", flush=True)
    if a.enter_read:
        import v2_read

        return v2_read.enter(a.enter_read, a.order)
    if a.read:
        v2.require_read()                                     # before anything else
        import v2_read

        return v2_read.run(a.read, cfg, say, a.again)
    if a.check:
        row = v2.require_go()
        if mu.is_made_up():
            raise SystemExit("this store is made up")
        out, series = RESULTS / "check", st.store() / STORE / "check"
        if (out / "result.json").exists() and not a.again:
            raise SystemExit(f"{out} holds a result (--again <reason> to repeat)")
        files = wr.files_read(cfg["first"])
        say("the plan is frozen, the tables are those of the forecasts")
    else:
        mu.write(a.made_up, edge=a.edge, seed=a.seed)
        out, series = a.made_up / "results", a.made_up / "series"
        say("made-up store written")
    res, frames = check(cfg, say, a.again)
    res |= {"id": v2.ID, "data": "real, 2022 to 2024" if a.check else "MADE UP", "files": files,
            "dataset": f"{wr.DATASET} [{files.get('tables', 'made up')}]", "again": a.again,
            "seconds": time.time() - began, "memory_gb": st.memory()[1]}
    if row is not None:
        res["frozen"] = {k: row[k] for k in ("sha256", "commit", "time") if k in row}
        register(res, cfg, row)
    save(res, frames, cfg, out, series)
    tell(res)
    return res


if __name__ == "__main__":
    st.give_memory_back()
    main()
