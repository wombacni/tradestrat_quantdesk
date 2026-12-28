"""Tier (i): what the owner's second round of marks decides. Recognition only.

It can close the engine, or drop kinds of patterns from everything that follows. It can add nothing
and it moves no limit. His view on the direction is not read here, and nothing here is used for a
forecast or for money.
"""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd

from .mark import marks_report as mr
from .stage2 import CONFIG, FAMILY, FOUR

R = CONFIG["recognition"]


def newest(folder: Path) -> Path:
    found = sorted(folder.glob("marks*_*.json"), key=lambda q: q.stat().st_mtime)
    if not found:
        raise SystemExit(f"no marks of the second round in {folder}")
    return found[-1]


def read(path: Path) -> dict:
    return judge(json.loads(path.read_text()), json.loads((path.parent / "key.json").read_text()))


def judge(marks: dict, key: dict) -> dict:
    """Every rule of the plan's section 2. A chart without a mark is not counted as right: the
    shares are of the charts shown, so an unfinished round cannot pass."""
    f = mr.joined(marks, key)
    if not len(f):
        raise SystemExit("the file holds no mark")
    again = {k for k, h in key["charts"].items() if h.get("again")}
    f = f[~f["id"].isin(again)]
    shown = pd.DataFrame([{"id": k, **{a: h.get(a) for a in ("source", "sort", "name")}}
                          for k, h in key["charts"].items() if k not in again])
    f = shown.merge(f[["id", "mark", "right"]], on="id", how="left")
    f["right"] = f["right"].eq(True)
    own = f[f["source"] == "v2"]
    least, total = R["right"]
    if len(own) != total:
        raise SystemExit(f"{len(own)} calls of the engine in the key, the plan speaks of {total}")
    missing = int(own["mark"].isna().sum())
    kinds, dropped = {}, []
    usual = own[~own["sort"].isin(R["sorts"])]
    for kind, names in R["kinds"].items():
        q = usual[usual["name"].isin(names)]
        need = -(-R["of_twelve"] * len(q) // 12)
        good = int(q["right"].sum())
        kinds[kind] = {"charts": len(q), "right": good, "needed": need,
                       "stays": len(q) > 0 and good >= need}
        if not kinds[kind]["stays"]:
            dropped += names
    q = own[own["sort"].isin(R["sorts"])]
    sorts = {"charts": len(q), "right": int(q["right"].sum()), "needed": R["of_twelve"]}
    sorts["stay"] = sorts["right"] >= sorts["needed"]
    twice = mr.steadiness(marks, key)
    steady = twice["same mark"] >= R["steady"][0]
    right, no = int(own["right"].sum()), int((own["mark"] == "not").sum())
    r1 = right >= least and no <= R["not_a_pattern"] and not missing
    kept = [k for k, v in kinds.items() if v["stays"]]
    if not steady:
        # his marks are too rough to throw out single kinds: all stay, as "open"
        dropped = []
    reasons = []
    if not r1:
        reasons.append(f"R1: {right} right (needed {least}), {no} no pattern (at most "
                       f"{R['not_a_pattern']}), {missing} without a mark")
    if steady and len(kept) < R["least_kinds"]:
        reasons.append(f"only {len(kept)} kinds hold")
    if not any(FAMILY.get(n) in FOUR and n not in dropped for n in FAMILY):
        reasons.append("no continuation pattern is left")
    return {"R1": {"passes": r1, "right": right, "shown": total, "not_a_pattern": no,
                   "without_a_mark": missing},
            "R2": kinds, "R3": sorts, "R4": {**{k: twice[k] for k in ("twice", "same mark")},
                                             "steady": steady},
            "dropped": sorted(dropped), "drop_new_sorts": bool(steady and not sorts["stay"]),
            "go_on": not reasons, "reasons": reasons}


def everything_kept() -> dict:
    """For made-up markets."""
    return {"dropped": [], "drop_new_sorts": False, "go_on": True, "reasons": [], "made_up": True}
