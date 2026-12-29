"""The depot's engine on exactly my prices and my picks, against my own ledger: where do they part?
Then both against the read's daily returns, with other starting days of my book."""

import importlib
import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.dont_write_bytecode = True
# my_proof reads its two arguments while it loads
sys.argv = ["x", "/private/tmp/claude-501/s/348917095205/scratchpad/proof", "2026-10-01"]
sys.path.insert(0, str(Path(__file__).parent))
sys.path.insert(
    0, "/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review"
)
mp = importlib.import_module("my_proof")
from quantdesk.coin_rank import engine, frozen  # noqa: E402

we = frozen.we
d = pd.read_parquet(mp.READ / "daily_check_and_read.parquet")
read = d[(d["part"] == "read") & (d["form"] == "stakes")].set_index("date")["net"]
made = {}


def orders_from(first):
    out = {}
    for t in pd.date_range(first, "2026-11-30 20:00", freq="4h"):
        if t not in made:
            made[t] = mp.decide(t)
        sd, long, short = made[t]
        if sd:
            out[int(mp.T.get_loc(t))] = (long, short)
    return out


ends = [int(mp.T.get_loc(x)) for x in pd.date_range("2026-11-01", "2026-12-01", freq="D")]
idx = pd.date_range("2026-11-01", "2026-11-30")


def to(eq):
    return pd.Series(eq[ends[1:]] / eq[ends[:-1]] - 1, index=idx)


for first in ("2026-08-01", "2026-09-01", "2026-10-01", "2026-10-25"):
    o = orders_from(first)
    start = int(mp.T.get_loc(pd.Timestamp(first)))
    eq = mp.run(o, start, len(mp.T))[0]
    mine = to(eq)
    m = we.Market(
        mp.T,
        mp.unames,
        *(x.astype(np.float32) for x in (mp.OPEN, mp.HIGH, mp.LOW)),
        mp.MARK.astype(np.float32),
        mp.ON,
        mp.HS.astype(np.float32),
        mp.FUND.astype(np.float32),
    )
    ol = [we.Order(k, np.array(long, int), np.array(short, int)) for k, (long, short) in o.items()]
    c = engine.run(m, ol, frozen.rules(), start, over=mp.END)
    eq2 = np.ones(len(mp.T))
    eq2[start:] = c.equity
    theirs = to(eq2)
    r = read.reindex(idx)
    print(
        first,
        f"mine-read max {(mine - r).abs().max():.2e} corr {np.corrcoef(mine, r)[0, 1]:.7f} "
        f"| their engine-read max {(theirs - r).abs().max():.2e} "
        f"| mine-their engine max {(mine - theirs).abs().max():.2e} "
        f"| sum ret mine {mine.sum():.5f} read {r.sum():.5f}",
    )
r = read.reindex(idx)
for nm, x in (("mine(10-25)", mine), ("read", r)):
    eqc = (1 + x).cumprod()
    print(
        nm,
        f"month return {100 * (eqc.iloc[-1] - 1):.4f}% "
        f"maxdd {100 * (1 - eqc / np.maximum(eqc.cummax(), 1)).max():.4f}% "
        f"sharpe {x.mean() / x.std() * np.sqrt(365):.3f}",
    )
