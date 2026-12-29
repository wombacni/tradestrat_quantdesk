"""The job's path as GitHub would have it: only quantdesk, config, scripts and pyproject of the
commit, no data store, scikit-learn not installed; the depot's own laying-out, decisions through
torch on real December day files with RANDOM models (no return means anything), book, door. Start
moved to 24 December."""

import json
import resource
import shutil
import sys
import time
import traceback
from pathlib import Path

sys.modules["sklearn"] = None
CODE = Path(sys.argv[1])
sys.path.insert(0, str(CODE))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

np.seterr(invalid="ignore", divide="ignore", over="ignore")
from quantdesk.coin_demand import publish  # noqa: E402, I001
from quantdesk.coin_rank import book, decide, frozen, pull, run, window  # noqa: E402
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank.frozen import states  # noqa: E402

S = Path(
    "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center/coin_rank_depot"
)
B = Path("/private/tmp/claude-501/s/348917095205/scratchpad/job")
shutil.rmtree(B, ignore_errors=True)
folder, tables = B / "coin_rank", B / "tables"
folder.mkdir(parents=True)
tables.mkdir()
shutil.copytree(S / "private/coin_rank/funding", folder / "funding")
start = pd.Timestamp("2026-12-24")
pull.CFG["start"] = str(start.date())
book.START = start
frozen.check()
all_files = sorted((S / "tables").glob("*.npz"))


def upto(d):
    for f in all_files:
        if f.stem <= str(d.date()) and not (tables / f.name).exists():
            (tables / f.name).symlink_to(f)


# market columns up to the first decision, as coin_rank_seed.lay does it
first = decide.first_decision().normalize()
upto(first - dy.DAY)
m = window.read_market(S / "proof/market.csv")[: first - 2 * dy.DAY]
for d in pd.date_range(m.index[-1], first - dy.DAY):
    m = pd.concat([m, window.inputs(window.Window(tables, folder / "funding", d), m).market])
window.write_market(folder / "market.csv", m)
run.sign(folder, sorted(tables.glob("*.npz")))
run.jdump(folder / "state.json", {"start": pull.CFG["start"]})
names = json.loads((frozen.MODELS / "week_rank_states/inputs.json").read_text())
(folder / "models/2026").mkdir(parents=True)
states.made_up = states.made_up
# made_up() itself needs scikit-learn (trees): take the read's made-up file
mu = Path(
    "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center/ml_coin_week_rank_v2/models/made_up/states.npz"
)
shutil.copy(mu, folder / "models/2026/states.npz")
(folder / "models/2026/sum.txt").write_text(
    states.file_sum(folder / "models/2026/states.npz") + "\n"
)


def loose(path, data):
    path.write_text(json.dumps(data))
    bad = [
        p["symbol"]
        for p in data.get("positions", [])
        if any(isinstance(v, float) and v != v for v in p.values())
    ]
    if bad and path.name == "book.json":
        print("   REAL RUN WOULD FAIL: NaN in", bad[:4])


run.jdump = loose
for d in pd.date_range(start - dy.DAY, "2026-12-27"):
    upto(d)
    t0 = time.time()
    new = [f for f in sorted(tables.glob("*.npz")) if f.stem not in run.sums(folder)]
    run.sign(folder, new)
    try:
        run.trusted(folder, tables)
        stopped = run.make_decisions(folder, tables, d, made_up=True)
        run.keep_prices(folder, tables, d)
        b = run.compute(
            folder,
            pd.Timestamp("2026-12-28"),
            stopped,
            (run.holes(folder, tables), f"{d:%Y-%m-%d}"),
        )
    except BaseException:
        traceback.print_exc()
        break
    print(
        f"tables to {d.date()}: stopped={stopped} status={b['status']} "
        f"through={b.get('through')} positions={len(b.get('positions', []))} "
        f"door={publish.problem(b, 'coin_rank')} coins={b.get('coins_ranked')} "
        f"trades={b.get('n_trades')} models={b.get('models')} {time.time() - t0:.0f}s"
    )
print("peak memory GB", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2))
print(
    "state",
    {
        k: (v if k != "check" else "...")
        for k, v in json.loads((folder / "state.json").read_text()).items()
    },
)
