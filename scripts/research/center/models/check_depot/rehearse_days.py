"""The depot's own book code run day by day, as the private job would, on November decisions and day
files (read only) in a scratch folder. No return is judged: looked at are crashes, false stops,
changes of closed days, residue positions, what the site's door says, and one coin by hand."""

import json
import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(
    0, "/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review"
)
from quantdesk.coin_demand import publish  # noqa: E402, I001
from quantdesk.coin_rank import book, decide, pull, run  # noqa: E402
from quantdesk.coin_rank import day as dy  # noqa: E402

np.seterr(invalid="ignore", divide="ignore")
S = Path(
    "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center/coin_rank_depot"
)
start = pd.Timestamp(sys.argv[1])
last = pd.Timestamp(sys.argv[2])
base = Path("/private/tmp/claude-501/s/348917095205/scratchpad/reh_" + f"{start:%m%d}")
shutil.rmtree(base, ignore_errors=True)
(base / "decisions").mkdir(parents=True)
pull.CFG["start"] = str(start.date())
book.START = start
(base / "state.json").write_text(json.dumps({"start": pull.CFG["start"]}))
src = S / "proof/decisions_own"
H, DAY = dy.H, dy.DAY
prev = None


def loose(path, data):
    """as jdump, but NaN is written and counted: the real one raises and the run fails"""
    path.write_text(json.dumps(data))
    bad = [
        p["symbol"]
        for p in data.get("positions", [])
        if any(isinstance(v, float) and v != v for v in p.values())
    ]
    if bad and path.name == "book.json":
        print("   REAL RUN WOULD FAIL here: NaN in book.json for", len(bad), "positions", bad[:4])


run.jdump = loose
for upto in pd.date_range(start - DAY, last):
    for t in decide.times(decide.first_decision(), upto + DAY):
        f = decide.file_of(base / "decisions", t)
        if not f.exists():
            body = (
                decide.file_of(src, t).read_text().split("\n", 1)[1]
            )  # the proof files carry an empty note
            f.write_text('# {"ranked": 1, "models_known_until": "2025-12-31"}\n' + body)
    run.keep_prices(base, S / "tables", upto)
    try:
        b = run.compute(base, pd.Timestamp("2026-12-01"), None)
    except BaseException as e:
        print("STOP on run with tables to", upto.date(), type(e).__name__, e)
        raise SystemExit from e
    d = book.work_out(base)
    u = d.c.ledger.units[0] * 10000
    px = d.p.m.mark[-1]
    val = np.abs(u * px)
    residue = int(((u != 0) & (val < 1e-6)).sum())
    small = int(((u != 0) & (val < 5) & (val >= 1e-6)).sum())
    w = publish.problem(b, "coin_rank")
    changed = []
    if prev is not None and not prev["prov"]:
        for k in ("daily",):
            a = dict(prev["b"][k])
            c = dict(b[k])
            changed = [x for x in a if abs(a[x] - c.get(x, 9e9)) > 0.011]
    print(
        f"{upto.date()} through {b['through']} prov={d.provisional} pos={len(b['positions'])} "
        f"residue={residue} under5usd={small} scaled={len(d.c.scaled)} "
        f"uncovered={len(d.c.uncovered)} lost={len(d.c.lost)} left_out={len(d.left_out)} "
        f"door={w} closed_days_changed={len(changed)}"
    )
    if d.provisional or upto == start:
        zero = [p for p in b["positions"] if abs(p["value"]) < 0.01]
        print(
            "   positions shown with value 0.00:",
            len(zero),
            " filled",
            b["filled"],
            "asof",
            b["asof"],
            "gross %.0f" % (b["long"] - b["short_"]),
            "trades listed",
            len(b["trades"]),
            "n_trades",
            b["n_trades"],
        )
        prov_book = b
    prev = {"b": b, "prov": d.provisional}
