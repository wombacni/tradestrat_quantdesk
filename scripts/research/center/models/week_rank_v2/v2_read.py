"""The read of 2025 and 2026: two programs, run by somebody who wrote neither (plan, section 5).

    P="python scripts/research_center.py run -- <python>"
    R=scripts/research/center/models/week_rank_v2/v2_run.py
    $P $R --enter-read "<reader>" --order "<where the head's order stands>"
    $P $R --read forecasts      # tables, comparison, inputs, fits, forecasts, their hash
    $P $R --read books          # forms, words, files

The first shows counts, rows, times and hashes, never a loss of a fit or anything else that speaks
of outcomes. It can be stopped and started again (--again "<reason>"): what is finished stays. Once
its hash stands in trials.csv it does not run again. The second asks for that hash.
"""

from __future__ import annotations

import csv
import io
import json
import shutil
import time
import zipfile
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np
import pandas as pd
import v2_books as vb
import v2_fits as vf
import v2_raw as raw
import v2_run as vr
import v2_settings as v2
import v2_tables as vt
import v2_verdict as vv
import wr_figures as wf
import wr_run as wr
import wr_settings as st

FREE_GB = 34                                 # 30 stay free, 4 are written at the peak
HASH = f"forecasts complete: {v2.ID}"
BOOKS = f"books done: {v2.ID}"


@dataclass
class Place:
    """Where the read finds and leaves its things. The tests take a smaller one."""

    folder: Path
    panel: Path
    split: pd.Timestamp = st.LAST
    seeds: int = 5
    processes: int = 2
    device: object = None
    limits: dict = field(default_factory=dict)

    @property
    def forecasts(self) -> Path:
        return self.folder / "forecasts.npz"


def place() -> Place:
    return Place(st.store() / vr.STORE / "read", st.store() / "nl_results" / "coin_neutral"
                 / "panel" / "h00")


def limit_of(cfg: dict) -> pd.Timestamp:
    """Midnight after the last day. The funding stamp of that instant is in no file and counts zero.
    """
    return pd.Timestamp(cfg["read"]["end"]) + vt.DAY


def rows_with(mark: str) -> list[dict]:
    with wr.TRIALS.open(newline="") as f:
        return [r for r in csv.DictReader(f) if r["params"] == mark]


# ------------------------------------------------------------------------------- entering the read
def enter(reader: str, order: str) -> None:
    """The row in locked_reads.csv, before any file is opened. Once."""
    from bench import guard, prereg, registry

    row = v2.require_go()
    pre, _ = prereg.require_frozen(v2.ID)
    if not reader.strip() or not order.strip():
        raise SystemExit("name the reader, and where the head's written order stands")
    if guard._same_team(reader, pre.team):
        raise SystemExit("the reader must be somebody who did not build the test")
    with registry.locked_csv(prereg.locked_reads_path(), prereg.LOCKED_HEADER) as table:
        old = table.rows()
        if any(r["id"] == v2.ID and r["kind"] == "locked" for r in old):
            raise SystemExit("the read is entered already: it happens once")
        table.append([{
            "timestamp": registry.utc_now(), "id": v2.ID, "kind": "locked", "dataset": pre.dataset,
            "period": registry.period_text((pre.locked_start, pre.locked_end)), "hash": pre.sha256,
            "commit": row["commit"], "reader": f"{reader.strip()}; order: {order.strip()}",
            "earlier_reads_by_others": sum(r["dataset"] == pre.dataset and r["id"] != v2.ID
                                           for r in old)}])
    print("the read is entered in locked_reads.csv; commit it, then: --read forecasts")


# ------------------------------------------------------------------------------- the first program
def stamps_agree() -> bool:
    """A spot bar with stamps in microseconds is read as the same bar in milliseconds."""
    got = []
    for unit in (1, 1000):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w") as z:
            start = 1735689600000 * unit                      # 1 January 2025, 00:00
            z.writestr("x.csv", f"{start},1,2,0.5,1.5,10,{start},15,3,4,6,0\n")
        got.append(raw.ca.read_klines(b.getvalue(), "1h"))
    return got[0].equals(got[1]) and got[0]["bar_end"][0] == pd.Timestamp("2025-01-01 01:00")


def old_code(p: Place, commit: str, say) -> None:
    """What another state of the code left is set aside whole: tables and fits are found again by
    name alone, and a mended loader must not go on with the old ones."""
    mark = p.folder / "commit.txt"
    if p.folder.exists() and (not mark.exists() or mark.read_text().strip() != commit):
        n = 1 + len(list(p.folder.parent.glob(f"{p.folder.name}_set_aside_*")))
        p.folder.rename(p.folder.with_name(f"{p.folder.name}_set_aside_{n}"))
        say(f"tables and fits of another state of the code are set aside ({n})")


def missing(span: raw.Span, note: Path, say) -> None:
    """Stops once if planned files are not on the disk. Started again on the head's word it goes on
    without them; their list stays."""
    gone, known = raw.absent(span), pd.read_csv(note)["file"].tolist() if note.exists() else []
    pd.Series(gone, name="file", dtype=str).to_csv(note, index=False)
    say(f"planned files that are not on the disk: {len(gone)}")
    if set(gone) - set(known):
        raise SystemExit(f"STOP: {len(gone)} planned files are missing, listed in {note}. Report "
                         "to the head; on his word: the same command with --again \"<his word>\"")


def read_panel(p: Place) -> dict[str, pd.DataFrame]:
    """Closes and funding of the sister's panel, which holds days of 2025 and 2026."""
    v2.require_read()
    return {k: pd.read_parquet(p.panel / f"{k}.parquet") for k in ("close", "funding_day")}


def forecasts(cfg: dict, say, again: str | None, p: Place) -> dict:
    """Tables, comparison, inputs, fits, forecasts. Everything it says is a count, a time or a
    hash."""
    v2.require_read()
    done = rows_with(HASH)
    if done:
        raise SystemExit(f"the first complete set of forecasts counts: {done[-1]['note']}")
    row = v2.require_go()
    vr.started(row, "read, forecasts", again)
    limit, cut = limit_of(cfg), p.folder / "tables"
    old_code(p, row["commit"], say)
    if shutil.disk_usage(st.store()).free / 1e9 < FREE_GB:
        raise SystemExit(f"less than {FREE_GB} GB are free on the disk")
    p.folder.mkdir(parents=True, exist_ok=True)
    (p.folder / "commit.txt").write_text(row["commit"] + "\n")

    # 1 ------------------------------------------------- before a file of 2025 is opened
    if not (cut / "done.json").exists():
        if not stamps_agree():
            raise SystemExit("STOP: stamps in microseconds are not read rightly")
        t = raw.prove(p.processes, say)
        bad = int(t["different"].sum() + t["coins_not_stored"].sum())
        say(f"rebuild of the last three months to 2024: {len(t)} columns, {bad} cells differ")
        if bad:
            raise SystemExit("STOP: the loader does not give the stored tables. Report to the head")
        missing(raw.Span(p.split, limit), p.folder / "missing.csv", say)
        vt.cut_new(cfg, p.split, limit, cut, p.processes, p.split - vf.RUN_UP, say)
    j = vt.load(cut, p.split - vf.RUN_UP)
    say(f"tables to {j.limit}: {len(j.coins['spot'])} spot coins, {len(j.coins['um'])} perpetuals")

    # 2 ---------------------------------------------------- the comparison, before the fits
    x = vt.compare_panel(j, read_panel(p), cfg)
    x.pop("others").to_csv(p.folder / "panel_differences.csv", index=False)
    (p.folder / "panel.json").write_text(json.dumps(x, indent=1) + "\n")
    say(f"against the panel of coin_neutral: {x['share']:.4%} of the coin-days in both are equal; "
        f"{x['counts']}")
    if not x["passed"]:
        raise SystemExit("STOP below the agreement of the plan: no fit, no figure. Report to the "
                         f"head; the days stand in {p.folder / 'panel_differences.csv'}")

    # 3 ----------------------------------------------------------- inputs, fits, forecasts
    old = [str(n) for n in np.load(st.store() / cfg["first"]["forecasts"])["names"]]
    names, um_rows = vt.kept(j, old)
    say(f"coins of the forecast file: {len(old)} as before, {len(names) - len(old)} new; "
        f"{len(um_rows)} perpetuals")
    q = vt.quality(j, names, um_rows, cfg)
    (p.folder / "quality.json").write_text(json.dumps(q, indent=1) + "\n")
    say(f"what the comparison does not see: {len(q['over'])} counts over their limit "
        f"{q['over'] or ''}")
    if not q["passed"]:
        raise SystemExit("STOP: the new tables are worse than the plan allows: no fit, no figure. "
                         f"Report to the head; the counts stand in {p.folder / 'quality.json'}")
    tape, first, last = p.folder / "bars.npy", p.split, pd.Timestamp(cfg["read"]["decisions"][1])
    try:
        with vf.unlocked(limit) as lock:
            data, days = vf.inputs(j, old, names, um_rows, last, tape, say)
        shelf = vf.Shelf(p.folder / "fits")
        years = list(range(first.year, last.year + 1))
        z = vf.january(data, days, tape, years, shelf, say, p.seeds, p.device)
    finally:
        tape.unlink(missing_ok=True)
        pd.DataFrame(shelf.log if "shelf" in locals() else []).to_csv(p.folder / "fits.csv",
                                                                      index=False)
    got = vf.store(data, z, p.split, p.forecasts)
    got |= {"locks_moved": [lock], "panel": x, "inputs_checked": data.checked,
            "time": pd.Timestamp.now().strftime("%Y-%m-%d %H:%M:%S")}
    (p.folder / "forecasts.json").write_text(json.dumps(got, indent=1) + "\n")
    if data.checked["not_equal"]:
        say("REPORT TO THE HEAD before the books: inputs of the last days to 2024 differ")
    # 4 ------------------------------------- the first complete set counts from here on
    vr.line(HASH, f"{first.date()} to {last.date()}", "none", f"sha256 {got['sha256']}; "
            f"{got['decisions']} decisions, {got['rows']} rows, {got['coins']} coins", "locked")
    say(f"forecasts complete: {got['decisions']} decisions, {got['rows']} rows, {got['coins']} "
        f"coins, sha256 {got['sha256']}")
    return got


# ------------------------------------------------------------------------------ the second program
def the_forecasts(p: Place) -> str:
    """The hash that was entered; refuses another file."""
    rows = rows_with(HASH)
    if not rows:
        raise SystemExit("no complete set of forecasts is entered: --read forecasts first")
    entered = rows[0]["note"].split("sha256 ")[1].split(";")[0]
    if vf.digest(p.forecasts) != entered:
        raise SystemExit("STOP: the forecast file is not the one whose hash was entered. Report to "
                         "the head")
    return entered


def before(cfg: dict) -> dict:
    """What the read is measured against: the check of 2022 to 2024 and the first version."""
    check = json.loads((vr.RESULTS / "check" / "result.json").read_text())
    if check["faults"]:
        raise SystemExit("the check found a fault: no read")
    first = json.loads((wr.OUT / "result.json").read_text())
    return {"check": check["forms"]["stakes"]["sharpe"], "first": first["forms"]["main"]["sharpe"]}


def bills(end: pd.Timestamp) -> pd.Series:
    """T-bill return a day, from the rates to ``end`` alone."""
    from quantdesk.strategies.momentum_rotation import tbill_daily

    rows = {}
    with (st.store() / "meta" / "rates.csv").open(newline="") as f:
        for r in csv.DictReader(f):
            if pd.Timestamp(r["date"]) > end:
                break
            if r["dtb3"]:
                rows[pd.Timestamp(r["date"])] = float(r["dtb3"])
    return tbill_daily(pd.Series(rows), pd.date_range("2024-01-01", end))


def beside(s, j: vt.Joined, a, z) -> dict:
    """Bitcoin (spot), the sister's trend book, SPY: over the same days, where they are stored."""
    from quantdesk import store

    w, out = s.grid.w, {}
    at = pd.Series(w.spot.level[:, w.spot.col(w.code("BTC"))], w.spot.times)
    series = {"Bitcoin": (at[at.index.hour == 0].pct_change().shift(-1).dropna(), 365)}
    path = st.store() / "nl_results" / "coin_neutral" / "books.parquet"
    if path.exists():
        series["coin trend"] = pd.read_parquet(path)["trend"], 365
    spy = pd.read_parquet(store.daily_path("SPY"), columns=["close"], filters=[
        ("date", "<=", pd.Timestamp(z))])["close"].sort_index().pct_change().dropna()
    series["SPY"] = spy, 252
    for name, (x, n) in series.items():
        x = x.loc[a:z]
        out[name] = {"days": len(x), "return": float(x.mean() * n), "sharpe": float(
            x.mean() / x.std() * n**0.5), "largest_loss": wf.largest_loss(x)}
    return out


def books(cfg: dict, say, again: str | None, p: Place, sharpe: dict | None = None
          ) -> tuple[dict, pd.DataFrame]:
    """(result, daily table of every form and run)."""
    v2.require_read()
    sha = the_forecasts(p)
    sharpe = sharpe or before(cfg)
    vr.started(v2.require_go(), "read, books", again)
    limit, a, z = limit_of(cfg), cfg["read"]["start"], cfg["read"]["end"]
    j = vt.load(p.folder / "tables", p.split - vb.RUN_UP)
    um = j.filled()
    s = vb.steps(j, um, p.forecasts)
    say(f"steps 1 to 4: {len(s.times)} decisions, {int(s.step4.sum())} coins of step 4")
    m = vb.market(j, um, p.split - vt.DAY + vt.HOUR)
    score = vb.scores(j, um, s, cfg)
    say("scores and the eight signals")
    runs = {"main": vb.run_forms(m, s, score, cfg, say)}
    again_, held = vb.second_run(m, j, runs["main"], lambda x: vb.run_forms(x, s, score, cfg, say))
    if again_ is not None:
        runs["held jumps booked"] = again_
        say(f"{len(held)} jumps were held through: every form once more")
    assets = j.coins["um"]["asset"].to_numpy()
    res = {"runs": {}, "forecasts_sha256": sha, "held_jumps": [
        {k: x[k] for k in ("coin", "into", "back", "hours_without_trade")} for x in held],
        "jumps": {f"{x['market']} {'new coin' if x['new_coin'] else 'booked'}": sum(
            (y["market"], y["new_coin"]) == (x["market"], x["new_coin"]) for y in j.jumps)
            for x in j.jumps},
        "holes": {"hours": int(j.holes["hour"].nunique()),
                  "contracts": int(j.holes["contract"].nunique())}}
    daily, rf = [], bills(pd.Timestamp(z))
    for name, own in runs.items():
        res["runs"][name] = vb.words(own, assets, sharpe["check"], cfg) | {
            "forms": {k: vb.figures(b, m, a, z) for k, b in own.items()}}
        for form, b in own.items():
            f = b.frame().loc[a:z]
            daily.append(pd.DataFrame({
                "date": f.index, "run": name, "form": form, "net": f["net"].to_numpy(),
                "net_2x": (f["net"] - f["cost"]).to_numpy(), "gross": (f["net"] + f["cost"])
                .to_numpy(), "rf": rf.reindex(f.index).to_numpy(),
                "exposure": f["exposure"].to_numpy()}))
    verdicts = [x["word"] for x in res["runs"].values()]
    main = res["runs"]["main"]["figures"]["sharpe"]
    res |= {"verdict": vv.worse(*verdicts), "rank_correlation_by_quarter": vb.by_quarter(
        s, score["final"], vt.kept(j, s.names)[1], len(assets)), "beside": beside(s, j, a, z),
        "sharpe_left_of_the_check": main / sharpe["check"], "sharpe_of_the_check": sharpe["check"],
        "first_version_main_form": {"2022 to 2024": sharpe["first"], "read": res["runs"]["main"][
            "forms"]["leverage shared margin"]["sharpe"]},
        "nothing_borrowed": res["runs"]["main"]["forms"]["stakes"]["stakes"]["nothing_borrowed"],
        "locks_moved": [f"crypto_base.readings.LOCKED_FROM: 2025-01-01 -> {limit.date()}"],
        "judged": [str(a), str(z)]}
    say("done")
    return res, pd.concat(daily, ignore_index=True)


# ------------------------------------------------------------------------------- what is written
def register(res: dict, row: dict) -> None:
    """A row for every form and run in the bench's register and in trials.csv."""
    from bench import registry
    from bench.engine import RunInfo

    rows, span = [], tuple(res["judged"])
    own = {"code": row["commit"][:10], "plan": row["sha256"][:10],
           "forecasts": res["forecasts_sha256"][:10]}
    if res.get("again"):
        own["again"] = res["again"]
    for run, x in res["runs"].items():
        for form, f in x["forms"].items():
            note = (f"read, {run}: return {f['return']:.4f} a year, largest loss "
                    f"{f['largest_loss']:.4f}" + (f"; {x['word']}" if form == "stakes" else "")
                    + (f"; again: {res['again']}" if res.get("again") else ""))
            rows.append((RunInfo("reader of the research center", v2.ID, f"read: {form}", "locked",
                                 {"form": form, "run": run, **own}), wr.DATASET, span,
                         f["sharpe"], note))
    registry.record_many(rows)
    for info, data, _, x, note in rows:
        vr.line(info.hypothesis_id, f"{span[0]} to {span[1]}", f"{x:.3f}", note, "locked", data)


def earlier(out: Path) -> list[str]:
    """Verdicts of runs before this one: a fault mended after figures were seen does not wipe out
    the first. Also of a run that died between its rows and its files. Asked before the rows of the
    present run are written."""
    files = [*sorted(out.glob("run_*/result.json")), *out.glob("result.json")]
    words = [json.loads(f.read_text())["verdict"] for f in files]
    entered = [w for r in rows_with("read: stakes") for w in vv.WORST_FIRST
               if w in r["note"].split("; ")]
    return words + [w for w in entered if w not in words]


def save(res: dict, daily: pd.DataFrame, out: Path, series: Path, was: list[str]) -> None:
    for folder in (out, series):
        wr.set_aside(folder)
        folder.mkdir(parents=True, exist_ok=True)
    if was:
        res["verdict_of_runs_before"] = was
        res["verdict"] = vv.worse(res["verdict"], *was)
    (out / "result.json").write_text(json.dumps(wr.plain(res), indent=1, allow_nan=False) + "\n")
    rows = [{"run": run, "form": form, **{k: v for k, v in f.items() if not isinstance(v, dict)},
             **{f"return_{y}": v["return"] for y, v in f["years"].items()},
             "stakes_lost": f["stakes"]["lost"], "stakes_mean": f["stakes"]["stakes_mean"]}
            for run, x in res["runs"].items() for form, f in x["forms"].items()]
    pd.DataFrame(rows).to_csv(out / "forms.csv", index=False, float_format="%.6f")
    daily.to_parquet(series / "daily.parquet", index=False)


def tell(res: dict) -> None:
    main = res["runs"]["main"]
    if main["known_signals"]:
        print(main["known_signals"])
    print(f"{res['data']} | VERDICT {res['verdict']}")
    if not res["nothing_borrowed"]:
        print('"Nothing borrowed" was not kept: see uncovered in result.json')
    for run, x in res["runs"].items():
        print(f"{run}: {x['said']}")
        for form, f in x["forms"].items():
            years = ", ".join(f"{y} {v['return']:.1%}" for y, v in f["years"].items())
            print(f"  {form}: {f['return']:.1%} a year, largest loss {f['largest_loss']:.1%}, "
                  f"Sharpe ratio {f['sharpe']:.2f} ({years}), stakes lost {f['stakes']['lost']}")


# ------------------------------------------------------------------------------------- the doors
def run(step: str, cfg: dict, say, again: str | None = None, p: Place | None = None,
        sharpe: dict | None = None, out: Path | None = None) -> dict:
    row, p, began = v2.require_read(), p or place(), time.time()
    if step == "forecasts":
        return forecasts(cfg, say, again, p)
    out = out or vr.RESULTS / "read"
    if (out / "result.json").exists() and not again:
        raise SystemExit(f"{out} holds a result (--again <fault that was mended>)")
    res, daily = books(cfg, say, again, p, sharpe)
    res |= {"id": v2.ID, "data": "2025 and 2026, read once" if not vr.mu.is_made_up() else
            "MADE UP", "again": again, "frozen": {k: row[k] for k in ("sha256", "commit")},
            "seconds": time.time() - began, "memory_gb": st.memory()[1]}
    was = earlier(out)
    register(res, row)
    save(res, daily, out, p.folder / "series", was)
    tell(res)
    return res


