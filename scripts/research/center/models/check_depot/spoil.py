"""Spoil everything after one hour h of a stored day and see whether anything that a decision at h
(or before) reads changes: inputs, eligibility, volatility, beta, perpetual, half-spread, market.
Stored day files, read only; the window is rebuilt with the last day spoiled in a scratch folder."""

import json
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


rng = np.random.default_rng(1)
for day, h in (("2026-11-15", 8), ("2026-10-28", 12), ("2026-11-30", 4)):
    day = pd.Timestamp(day)
    FUND_UPTO = SC / f"fund_{day:%m%d}"  # as a live run: no file of the running month
    FUND_UPTO.mkdir(parents=True, exist_ok=True)
    for f in FUND.glob("????-??.npz"):
        if f.stem < f"{day:%Y-%m}":
            shutil.copy(f, FUND_UPTO / f.name)
    folder = SC / f"{day:%m%d}"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    for d in pd.date_range(day - 170 * dy.DAY, day - dy.DAY):
        f = S / "tables" / f"{d:%Y-%m-%d}.npz"
        if f.exists():
            (folder / f.name).symlink_to(f)
    shutil.copy(S / "tables" / f"{day:%Y-%m-%d}.npz", folder)
    clean, mk = inputs_of(folder, day)
    t = dy.read(folder, day)
    for m in dy.FIELDS:
        x = t.x[m].copy()
        late = x[:, :, h:]
        k = {f: i for i, f in enumerate(dy.FIELDS[m])}
        spoiled = (
            np.nan_to_num(late, nan=1.0) * rng.uniform(0.2, 5, late.shape).astype(np.float32) + 1e-4
        )
        drop = rng.random(late.shape[1:]) < 0.3  # coins that vanish after h
        for f in ("trades", "quote"):
            spoiled[k[f]][drop] = 0
        x[:, :, h:] = spoiled
        t.x[m] = x
        t.hs_day[m] = t.hs_day[m] * rng.uniform(0.2, 5, t.hs_day[m].shape).astype(np.float32)
        for v in t.known[m].values():
            if v.get("close"):
                v["close"] = v["close"] * float(rng.uniform(0.2, 5))
    t.still[h:] = rng.random(24 - h) < 0.5
    (folder / f"{day:%Y-%m-%d}.npz").unlink()
    dy.write(folder, t)
    dirty, mk2 = inputs_of(folder, day)
    print(f"--- day {day.date()}, spoiled after {h:02d}:00")
    for tm in clean:
        bad = same(clean[tm], dirty[tm]) if tm in dirty else ["decision gone"]
        side = "at or before h" if tm <= day + h * dy.H else "after h      "
        print(
            f"   decision {tm:%d.%m %H:%M}  {side}  changed: {bad or 'nothing'}"
            f"  coins {len(clean[tm]['coins'])}"
        )
    print(
        "   market rows to h equal:",
        bool(
            np.array_equal(
                mk[mk.index <= day + h * dy.H], mk2[mk2.index <= day + h * dy.H], equal_nan=True
            )
        ),
    )

# true funding of the running month, known only afterwards: how far does a day made up later differ?
day = pd.Timestamp("2026-11-15")
folder = SC / "late"
shutil.rmtree(folder, ignore_errors=True)
folder.mkdir(parents=True)
for d in pd.date_range(day - 170 * dy.DAY, day):
    f = S / "tables" / f"{d:%Y-%m-%d}.npz"
    if f.exists():
        (folder / f.name).symlink_to(f)
FUND_UPTO = SC / "fund_1115"
a, _ = inputs_of(folder, day)
FUND_UPTO = FUND
b, _ = inputs_of(folder, day)
for tm in a:
    if a[tm]["coins"] == b[tm]["coins"]:
        diff = (a[tm]["x"] != b[tm]["x"]) & ~(np.isnan(a[tm]["x"]) & np.isnan(b[tm]["x"]))
        print(
            f"   made up after the month file: {tm:%d.%m %H:%M} rows with another input "
            f"{diff.any(1).sum()} of {len(diff)}, inputs {np.flatnonzero(diff.any(0)).tolist()}"
        )
names = json.loads((frozen.MODELS / "week_rank_states/inputs.json").read_text())
print(len(names))
