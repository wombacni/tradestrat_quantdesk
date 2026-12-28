# ruff: noqa: E501
"""Shared parts of `ef_gap_auction`: settings, folders, the end of the years, the check for the freeze, the log.

The rule of the plan that matters most stands here: no price after a real opening meets an auction before the head has frozen the plan.
Every function that joins or reads such prices calls :func:`guard`. Made-up markets carry labels that begin with "MU." and need no freeze.
"""

from __future__ import annotations

import csv
import datetime as dt
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
sys.path[:0] = [p for p in (str(ROOT), str(ROOT / "scripts/nl")) if p not in sys.path]
ID = "ef_gap_auction"
CONFIGS = [ROOT / f"config/research/{ID}.yaml", ROOT / f"config/research/{ID}_build.yaml"]
CFG, BLD = (yaml.safe_load(p.read_text()) for p in CONFIGS)
START, END = (pd.Timestamp(x) for x in CFG["periods"]["dev"])
LIM = END + pd.Timedelta(days=1)                 # nothing at or after this moment is read or kept
RUNGS = CFG["signal"]["rungs_atr"]
SEEN = CFG["signal"]["seen_share_of_first_rung"] * RUNGS[0]
LISTS = {1: "S&P 500 and Nasdaq-100", 2: "S&P 400", 3: "S&P 600"}
BP, EPS = 1e4, 1e-6
LONG, SHORT = 1, -1


class NotFrozen(RuntimeError):
    """The head has not frozen the plan (or the plan, the settings or the code changed after the freeze)."""


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def out() -> Path:
    """Tables with prices or real cases; never in git."""
    p = store() / "nl_results/center" / ID
    p.mkdir(parents=True, exist_ok=True)
    return p


def before_end(x) -> None:
    """Every reader asserts it: nothing from 2022 on."""
    m = x.max() if len(x) else None
    assert m is None or pd.isna(m) or pd.Timestamp(m) < LIM, "a row from 2022 on"


def minute(text: str) -> int:
    h, m = text.split(":")
    return int(h) * 60 + int(m)


# ------------------------------------------------------------------ the freeze

def frozen_files() -> list[Path]:
    return [*CONFIGS, *sorted(p for p in HERE.glob("gap_*.py") if p.name not in ("gap_test.py", "gap_made.py", "gap_false.py"))]


PASSED: list[dict] = []                          # the check is made once a process


def require_freeze() -> dict:
    """The head's freeze record of the plan, else NotFrozen. Settings and code must be those of the frozen commit."""
    if PASSED:
        return PASSED[0]
    from bench import prereg

    try:
        _, row = prereg.require_frozen(ID)
    except prereg.PreregError as exc:
        raise NotFrozen(f"{ID}: no return of a real stock before the head's freeze ({exc})") from exc
    for p in frozen_files():
        name = p.relative_to(ROOT).as_posix()
        r = subprocess.run(["git", "show", f"{row['commit']}:{name}"], cwd=ROOT, capture_output=True, check=False)
        if r.returncode or hashlib.sha256(r.stdout).digest() != hashlib.sha256(p.read_bytes()).digest():
            raise NotFrozen(f"{name} is not the file of the frozen commit {row['commit'][:10]}")
    PASSED.append(row)
    return row


def guard(labels) -> str:
    """'made' if every label is made up (an empty table holds nothing to protect), 'real' after a check of the freeze, else NotFrozen."""
    names = labels.cat.categories if isinstance(labels, pd.Series) and isinstance(labels.dtype, pd.CategoricalDtype) else pd.unique(pd.Series(labels))
    if all(str(v).startswith(BLD["made_prefix"]) for v in names):
        return "made"
    require_freeze()
    return "real"


# ------------------------------------------------------------------ cost and log

def cost_bp(place_usd, turnover):
    """Cost of a filled case there and back, bp: the larger of the floor and fees + 37.5 root(q) + 12.5 root(q), q = whole place in % of turnover."""
    c = CFG["costs"]
    i = c["impact_bp_at_1pct_turnover"]
    q = np.asarray(place_usd, float) / np.asarray(turnover, float) * 100
    return np.maximum(c["floor_bp_round_trip"], c["fees_bp"] + (i["open"] + i["close"]) * np.sqrt(q))


def log(rows, purpose: str, member: str = "quant", path: Path | None = None, period: str = "2017-02 to 2021-12",
        dataset: str = "ext/alpaca_auctions, ext/alpaca_minutes, ext/alpaca_daily, ext/us_panel, ext/databento") -> None:
    """One row a look: rows of (params, result, note)."""
    p = path or HERE / "trials.csv"
    new = not p.exists()
    with open(p, "a", newline="") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["timestamp", "round", "member", "idea", "params", "dataset", "period", "purpose", "result", "note"])
        t = dt.datetime.now(dt.UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
        for params, result, note in rows:
            w.writerow([t, "events_flow-r01", member, ID, params, dataset, period, purpose, result, note])
