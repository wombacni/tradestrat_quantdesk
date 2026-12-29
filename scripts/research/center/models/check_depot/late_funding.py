"""Inputs of a day with the estimate (as live) against the same day made up after the month file.
Spoil everything after one hour h of a stored day and see whether anything that a decision at h
(or before) reads changes: inputs, eligibility, volatility, beta, perpetual, half-spread, market.
Stored day files, read only; the window is rebuilt with the last day spoiled in a scratch folder."""

import shutil
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path("/Users/wombacni/Documents/tradestrat_quantdesk/.claude/worktrees/coin-rank-review")
sys.path.insert(0, str(ROOT))
from quantdesk.coin_rank import day as dy  # noqa: E402
from quantdesk.coin_rank import frozen, window  # noqa: E402

np.seterr(invalid="ignore", divide="ignore", over="ignore")
S = Path(
    "/Users/wombacni/Documents/tradestrat_quantdesk/data/store/nl_results/center/coin_rank_depot"
)
SC = Path("/private/tmp/claude-501/s/348917095205/scratchpad/spoil")
FUND = S / "private/coin_rank/funding"
market = window.read_market(S / "proof/market.csv")


def inputs_of(folder, day):
    w = window.Window(folder, FUND_UPTO, day)
    p = window.inputs(w, market)
    pick = np.where(p.g.use, frozen.wi.picked(p.w, p.g.rows), -1)
    hs = frozen.wi.at_pick(p.w.um.hs.T, pick, p.g.rows)
    names = np.array(p.g.b.names)
    um = np.array(p.w.um.names)
    out = {}
    for d, t in enumerate(p.g.times):
        use = p.g.use[d]
        rows = np.flatnonzero(p.t.m == d)
        out[t] = dict(
            coins=list(names[use]),
            x=p.t.x[rows],
            vol=p.g.vol[d][use],
            beta=p.g.beta[d][use],
            perp=[um[k] if k >= 0 else "" for k in pick[d][use]],
            hs=hs[d][use],
        )
    return out, p.market


def same(a, b):
    bad = []
    if a["coins"] != b["coins"]:
        return ["coins"]
    for k in ("x", "vol", "beta", "hs"):
        if not np.array_equal(a[k], b[k], equal_nan=True):
            bad.append(k)
    if a["perp"] != b["perp"]:
        bad.append("perp")
    return bad


E = S / "tables_estimated"
print("estimated days there:", sorted(f.stem for f in E.glob("*.npz")))
for day in ("2026-11-08", "2026-11-15", "2026-11-28"):
    day = pd.Timestamp(day)
    folder = SC / "late"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for d in pd.date_range(day - 170 * dy.DAY, day):
        f = E / f"{d:%Y-%m-%d}.npz"
        if not (f.exists() and f"{d:%Y-%m}" == f"{day:%Y-%m}"):
            f = S / "tables" / f"{d:%Y-%m-%d}.npz"
        if f.exists():
            (folder / f.name).symlink_to(f)
    got = {}
    for d_, upto in (("live", "2026-10"), ("after", "2026-11")):
        FUND_UPTO = SC / ("f_" + upto)
        FUND_UPTO.mkdir(parents=True, exist_ok=True)
        for f in FUND.glob("????-??.npz"):
            if f.stem <= upto:
                shutil.copy(f, FUND_UPTO / f.name)
        got[d_] = inputs_of(folder, day)[0]
    live, after = got["live"], got["after"]
    for tm in live:
        if live[tm]["coins"] == after[tm]["coins"]:
            diff = (live[tm]["x"] != after[tm]["x"]) & ~(
                np.isnan(live[tm]["x"]) & np.isnan(after[tm]["x"])
            )
            print(
                f"   {tm:%d.%m %H:%M} rows with another input {diff.any(1).sum()} of "
                f"{len(diff)}, inputs {np.flatnonzero(diff.any(0)).tolist()}"
            )
        else:
            print("   coins differ", tm)
