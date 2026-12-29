"""Second round (commit d6b28860): the job's own ``run.main``, one run a day over November 2026,
with the kept models of 2026, estimated funding in the November day files and the true funding of
November published on 1 December. Only the fetch is replaced: a day file is linked in where the job
would have cut it, and the archive's month file is served from the one already laid out.

    rehearse_second.py OUT daily     one run a day
    rehearse_second.py OUT once      the same month in one run
    rehearse_second.py OUT careless  in one run, every true month used on every day (the old fault)
    rehearse_second.py OUT compare

No return is judged."""

import contextlib
import hashlib
import io
import json
import logging
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
CODE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review")
sys.path.insert(0, str(CODE))
STORE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center")
S = STORE / "coin_rank_depot"
MODELS = STORE / "ml_coin_week_rank_v2/models/2026/states.npz"
OUT, WHAT = Path(sys.argv[1]), sys.argv[2]
START, END = pd.Timestamp("2026-11-01"), pd.Timestamp("2026-11-30")
DAY = pd.Timedelta(days=1)


def table_of(d):
    """November as a live run would have had it: the estimate in the day file."""
    folder = "tables_estimated" if d >= START else "tables"
    return S / folder / f"{d:%Y-%m-%d}.npz"


def true_november(month, names, archive, late):
    assert month == "2026-11", month
    with np.load(S / "private/coin_rank/funding/2026-11.npz") as f:
        symbols, every, at, of, rate = (f[k] for k in ("symbols", "every", "at", "of", "rate"))
    hours = pd.date_range("2026-11-01", "2026-12-01", freq="h", inclusive="left")
    out = {}
    for i, s in enumerate(symbols):
        out[str(s)] = (int(every[i]), pd.Series(rate[of == i], hours[at[of == i]]))
    return out


def run_job(base):
    from quantdesk.coin_rank import book, decide, months, pull, run, window
    from quantdesk.coin_rank.frozen import states

    np.seterr(invalid="ignore", divide="ignore", over="ignore")
    pull.CFG["start"] = str(START.date())
    book.START = START
    pull.cd.true_funding = true_november
    pull.published = lambda archive, month: pd.Timestamp("2026-12-01 08:30")
    if WHAT == "careless":
        months.usable = lambda folder, day: months.there(folder)
    shutil.rmtree(base, ignore_errors=True)
    folder, tables = base / "coin_rank", base / "tables"
    folder.mkdir(parents=True)
    tables.mkdir()
    (folder / "funding").mkdir()
    shutil.copy(S / "private/coin_rank/funding/2026-10.npz", folder / "funding")
    (folder / "models/2026").mkdir(parents=True)
    shutil.copy(MODELS, folder / "models/2026/states.npz")
    (folder / "models/2026/sum.txt").write_text(states.file_sum(MODELS) + "\n")

    def link(d):
        f = tables / f"{d:%Y-%m-%d}.npz"
        if not f.exists():
            f.symlink_to(table_of(d))
        return f

    # what coin_rank_seed.lay does
    first = decide.first_decision().normalize()
    for d in pd.date_range(first - 170 * DAY, first - DAY):
        link(d)
    m = window.read_market(S / "proof/market.csv")[: first - 2 * DAY]
    for d in pd.date_range(m.index[-1], first - DAY):
        m = pd.concat([m, window.inputs(window.Window(tables, folder / "funding", d), m).market])
    window.write_market(folder / "market.csv", m)
    run.sign(folder, sorted(tables.glob("*.npz")))
    run.jdump(folder / "state.json", {"start": str(START.date())})
    for d in pd.date_range(first, START - 2 * DAY):
        run.sign(folder, [link(d)])

    def fetch(upto):
        def missing_days(where, archive, funding, now, after=lambda: None):
            after()
            n = 0
            have = max(f.stem for f in where.glob("????-??-??.npz"))
            for d in pd.date_range(pd.Timestamp(have) + DAY, upto):
                link(d)
                n += 1
                after()
            return n

        return missing_days

    if WHAT == "daily":
        days = pd.date_range(START - DAY, END)
    else:
        days = [END]
    before, kept = None, {}
    for d in days:
        pull.missing_days = fetch(d)
        run.now_utc = lambda d=d: d + DAY + pd.Timedelta("12h11min")
        said = io.StringIO()
        try:
            with contextlib.redirect_stdout(said):
                run.main(["--folder", str(folder), "--tables", str(tables)])
        except BaseException as e:
            print("FAILED in the run for", d.date(), type(e).__name__, e)
            raise
        b = json.loads((folder / "book.json").read_text())
        now = {
            str(f.relative_to(folder)): hashlib.sha256(f.read_bytes()).hexdigest()
            for sub in ("decisions", "prices", "funding")
            for f in sorted((folder / sub).glob("*"))
        }
        rewritten = [k for k in kept if now.get(k) != kept[k] and k != "funding/from.csv"]
        changed = []
        if before is not None and before["status"] == "running" and len(before["daily"]) > 1:
            new = dict(b["daily"])
            # the first day shown may rest on the price of 00:00, and is named provisional
            changed = [x for x, v in before["daily"] if new.get(x) != v]
        print(
            f"{d.date()} {b['status']} through {b.get('through')} "
            f"positions {len(b.get('positions', []))} files rewritten {len(rewritten)} "
            f"closed days changed {len(changed)} "
            f"| {said.getvalue().strip().splitlines()[-1]}"
        )
        before, kept = b, now


def compare():
    a, b, c = (OUT / n / "coin_rank" for n in ("daily", "once", "careless"))

    def rows(f):
        head, body = f.read_text().split("\n", 1)
        note = json.loads(head[1:])
        note.pop("made", None)
        return note, body

    names = sorted(f.name for f in (a / "decisions").glob("*.csv"))
    other = sorted(f.name for f in (b / "decisions").glob("*.csv"))
    print("decisions", len(names), "and", len(other), "same names", names == other)
    print(
        "rows differ",
        sum(rows(a / "decisions" / f)[1] != rows(b / "decisions" / f)[1] for f in names),
        "| notes differ",
        sum(rows(a / "decisions" / f)[0] != rows(b / "decisions" / f)[0] for f in names),
    )
    used = pd.Series({f[:-4]: rows(b / "decisions" / f)[0].get("true_funding_to") for f in names})
    print("true funding used, by decisions:", used.value_counts().to_dict())
    print("first that used November:", used[used == "2026-11"].index.min())
    files = ["market.csv", "market_true.csv", "state.json", "tables.csv"]
    files += [
        str(f.relative_to(a)) for sub in ("prices", "funding") for f in sorted((a / sub).glob("*"))
    ]
    diff = [f for f in files if (a / f).read_bytes() != (b / f).read_bytes()]
    print("other files compared", len(files), "differ", diff)
    x, y = (json.loads((p / "book.json").read_text()) for p in (a, b))
    print("book.json differs in", [k for k in x if k != "generated" and x[k] != y[k]])
    from quantdesk.coin_demand import publish

    print("door:", publish.problem(x, "coin_rank"))
    sides = total = 0
    for f in names:
        u, v = (rows(p / "decisions" / f)[1].splitlines()[1:] for p in (a, c))
        u = {r.split(",")[0]: r.split(",")[-1] for r in u}
        v = {r.split(",")[0]: r.split(",")[-1] for r in v}
        total += len(u)
        sides += sum(u[k] != v.get(k) for k in u)
    print(f"control, the old fault: {sides} of {total} places would differ")


logging.disable(logging.INFO)
if WHAT == "compare":
    compare()
else:
    run_job(OUT / WHAT)
