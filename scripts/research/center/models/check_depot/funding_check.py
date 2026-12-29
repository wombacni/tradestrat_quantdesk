"""Second round: the funding estimate by the minute. Does a payment use a later minute or a later
month, do the day files hold what ``pull.estimated`` gives from the months known before them, and do
the day files fit their sums? Stored files, read only."""

import hashlib
import shutil
import sys
import zipfile
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
CODE = Path("/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review")
sys.path.insert(0, str(CODE))
from quantdesk.coin_demand import fetch as cd  # noqa: E402, I001
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank import months, pull, run  # noqa: E402

S = Path(
    "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center/coin_rank_depot"
)
SC = Path("/private/tmp/claude-501/s/348917095205/scratchpad/fundcheck")
K, ON = dy.FIELDS["um"].index("funding"), dy.FIELDS["um"].index("trades")


def known_months(name, which):
    folder = SC / name
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for m in which:
        shutil.copy(S / f"private/coin_rank/funding/{m}.npz", folder)
    return months.terms(folder)


def bars_of(day, symbol, cache):
    f = S / f"premium/{day:%Y-%m-%d}/{symbol}.zip"
    if f.exists():
        return cd.bars(f.read_bytes(), 1, traded=False)
    f = S / f"premium/{day:%Y-%m}/{symbol}.zip"
    if not f.exists():
        return None
    if symbol not in cache:
        cache[symbol] = cd.bars(f.read_bytes(), 1, traded=False)[["open", "close"]].astype(float)
    return cache[symbol]


rng = np.random.default_rng(4)
for folder, days, which in (
    ("tables_estimated", ("2026-11-02", "2026-11-16", "2026-11-30"), ["2026-10"]),
    ("tables", ("2026-12-01", "2026-12-12", "2026-12-24", "2026-12-27"), ["2026-10", "2026-11"]),
):
    terms, cache = known_months(folder, which), {}
    for d in map(pd.Timestamp, days):
        t = dy.read(S / folder, d)
        cells = differ = spoiled = late = 0
        for i, name in enumerate(t.names["um"]):
            symbol = name.split("/")[0]
            try:
                f = bars_of(d, symbol, cache)
            except zipfile.BadZipFile:
                continue
            want = np.zeros(24, np.float32)
            how = terms.get(symbol, pull.NEW)
            got = pull.estimated(f, d, how) if f is not None else {}
            for h, r in got.items():
                want[h - 1] = r
            life = t.known["um"].get(symbol, {})
            if life.get("name") == name and pd.Timestamp(life["first"]) > d:
                want[: int(np.argmax(t.x["um"][ON, i] > 0))] = 0
            cells += 24
            differ += int((want != t.x["um"][K, i]).sum())
            if got and i % 10 == 0:
                for h in (4, 8, 16):
                    g = f.astype({"open": float, "close": float})
                    after = g.index > d + h * dy.H
                    g.loc[after, ["open", "close"]] = rng.normal(0, 0.02, (int(after.sum()), 2))
                    other = pull.estimated(g, d, how)
                    spoiled += 1
                    late += {k: v for k, v in got.items() if k <= h} != {
                        k: v for k, v in other.items() if k <= h
                    }
        print(
            f"{d.date()} {folder}: funding cells {cells}, differ from the estimate {differ}; "
            f"minutes after h spoiled {spoiled} times, an earlier payment changed {late}"
        )

want = run.sums(S / "private/coin_rank")
bad = [
    d
    for d, s in want.items()
    if hashlib.sha256((S / f"tables/{d}.npz").read_bytes()).hexdigest() != s
]
print("day files with a sum:", len(want), min(want), "to", max(want), "wrong:", len(bad), bad[:3])
