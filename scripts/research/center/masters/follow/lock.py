"""The locks: what may be opened when, and what has to be there first.

Development (steps a and b): the plan is frozen, and plan, settings and program are as frozen.
The read: in addition steps a and b saved as passed under the same freeze, and the read entered in
locked_reads.csv BEFORE any row is loaded (`enter`, on the head's written order). Every file is
opened through `may_open`, which looks at the month in its name; every table goes through
`refuse_late`, which looks at its rows. December 2026 is never opened.
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from rules import DEV_END, PLAN, PROGRAM, READ_END, READ_FROM, ROOT, results, series

sys.path[:0] = [str(ROOT / "scripts/nl")]
WATCHED = (PROGRAM, f"config/research/{PLAN}.yaml")
MENDABLE = (f"{PROGRAM}/load.py", f"{PROGRAM}/pages.py")  # loading and writing out, no rule
REPAIR = "docs/research/center/departments/masters/notes/masters-r02_follow_repair.md"
STEPS = ("step_a", "step_b", "read")
TEAM = "center/masters"


class Locked(RuntimeError):
    """Something is asked for that nobody may open or run now."""


def bench():
    from bench import guard, prereg, registry

    return prereg, registry, guard


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", *args], cwd=ROOT, capture_output=True, text=True)


def last_freeze() -> dict[str, str] | None:
    """Sum of the plan and commit of the program in the last frozen row, if the plan is that one."""
    prereg, _, _ = bench()
    try:
        _, row = prereg.require_frozen(PLAN)
    except Exception:  # whatever is wrong with the freeze, the answer is no
        return None
    return {k: row[k] for k in ("sha256", "commit")}


def changed() -> list[str]:
    """What of program and settings is not as in the frozen commit."""
    now = last_freeze()
    if now is None:
        return ["the plan is not frozen"]
    commit = now["commit"]
    for path in WATCHED:
        if git("cat-file", "-e", f"{commit}:{path}").returncode:
            return [f"{path} is not in the frozen commit {commit[:12]}"]
    differs = git("diff", "--name-only", commit, "--", *WATCHED)
    new = git("ls-files", "--others", "--exclude-standard", "--", *WATCHED)
    if differs.returncode or new.returncode:
        return ["git does not answer"]
    return sorted({*differs.stdout.split(), *new.stdout.split()})


def sum_of(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def mended() -> dict[str, str]:
    """Mended files and their sums, if plan section 6 allows it: nothing but loading and writing
    out, no figure of the read is out, all is committed and the committed note names every sum.
    Else {}. That no rule was touched is for the reader of the note to say."""
    what = changed()
    if not what or not set(what) <= set(MENDABLE) or traces("read"):
        return {}
    note = git("show", f"HEAD:{REPAIR}")
    if note.returncode or git("diff", "--quiet", "HEAD", "--", REPAIR, *what).returncode:
        return {}
    sums = {path: sum_of(ROOT / path) for path in what}
    return sums if all(x in note.stdout for x in sums.values()) else {}


def passed(step: str) -> bool:
    """Saved as passed, on real data, under the freeze that holds now."""
    path = results() / f"{step}.json"
    if not path.exists():
        return False
    j = json.loads(path.read_text())
    return j.get("passed") is True and j.get("frozen") is not None and j["frozen"] == last_freeze()


def traces(step: str) -> list[str]:
    """What a step leaves behind: its files and its rows in the register."""
    _, registry, _ = bench()
    files = [results() / f"{step}.json", results() / f"{step}.md", series() / f"{step}_daily.csv"]
    out = [str(f) for f in files if f.exists()]
    rows = registry.read_csv_rows(registry.registry_path(), registry.HEADER)
    if any(r["candidate"] == PLAN and r["note"].startswith(f"{step};") for r in rows):
        out.append("registry.csv")
    return out


def entered() -> bool:
    """A row of the read that names the sum and the commit of the last frozen row."""
    prereg, _, _ = bench()
    now = last_freeze()
    return now is not None and any(
        r["kind"] == "locked" and (r["hash"], r["commit"]) == (now["sha256"], now["commit"])
        for r in prereg.locked_reads(PLAN)
    )


def gate(step: str) -> None:
    """Refuses before a file is opened."""
    if step not in STEPS:
        raise Locked(f"one of {STEPS}")
    if last_freeze() is None:
        raise Locked(f"{PLAN} is not frozen: only tests and `dress` on made-up rows")
    what = changed()
    if what and not (step == "read" and mended()):
        raise Locked(f"not as frozen: {', '.join(what)}")
    if step != "step_a" and not passed("step_a"):
        raise Locked("step a is not saved as passed under the freeze that holds now")
    if step == "read":
        if not passed("step_b"):
            raise Locked("step b is not saved as passed under the freeze that holds now")
        if not entered():
            raise Locked("the read is not entered in locked_reads.csv: run.py order ...")


def once(step: str) -> None:
    if had := traces(step):
        raise Locked(f"{step} has been run and runs once. It has left: {', '.join(had)}")


def enter(reader: str) -> dict:
    """The row of the one read, written before anything is loaded, on the head's written order.
    The refusals of `bench.guard.locked_panel`: once, by the checker and not the team, no twin."""
    prereg, registry, guard = bench()
    if not passed("step_a") or not passed("step_b"):
        raise Locked("steps a and b are not both saved as passed under the freeze that holds now")
    if what := changed():
        raise Locked(f"not as frozen: {', '.join(what)}")
    pre, frozen = prereg.require_frozen(PLAN)
    who = reader.strip()
    if not who.startswith("rc-checker") or "; order: " not in who:  # somebody else than the team
        raise Locked('say who reads and where the order stands: "rc-checker ...; order: <file>"')
    with registry.locked_csv(prereg.locked_reads_path(), prereg.LOCKED_HEADER) as table:
        rows = table.rows()
        if done := [r for r in rows if r["id"] == PLAN and r["kind"] == "locked"]:
            raise Locked(f"the read was entered on {done[0]['timestamp']}; there is only one")
        if twin := guard._twin(pre, rows):
            raise Locked(f"the same rule as {twin}, whose locked data has been read")
        row = {
            "timestamp": registry.utc_now(),
            "id": PLAN,
            "kind": "locked",
            "dataset": pre.dataset,
            "period": registry.period_text((pre.locked_start, pre.locked_end)),
            "hash": pre.sha256,
            "commit": frozen["commit"],
            "reader": who,
            "earlier_reads_by_others": sum(
                r["dataset"] == pre.dataset and r["id"] != PLAN for r in rows
            ),
        }
        table.append([row])
    return row


# ------------------------------------------------------------------ files and rows

_OPEN = False


def last_day(step: str) -> pd.Timestamp:
    return READ_END if step == "read" else DEV_END


def may_open(path: Path) -> Path:
    """The path itself, if the month in its name allows it. 2025 or later asks the gate."""
    global _OPEN
    found = re.search(r"(\d{4}-\d{2})\.(zip|parquet)$", path.name)
    if not found:
        raise Locked(f"{path.name} carries no month in its name: not opened")
    month = found[1]
    if month > f"{READ_END:%Y-%m}":
        raise Locked(f"{path.name} lies after the last month of the plan: not opened")
    if month >= f"{READ_FROM:%Y-%m}" and not _OPEN:
        gate("read")
        _OPEN = True
    return path


def refuse_late(seconds, path: Path) -> None:
    """Every row must lie in the month of its file's name."""
    month = pd.Period(re.search(r"(\d{4}-\d{2})\.(zip|parquet)$", path.name)[1], "M")
    lo, hi = month.start_time.timestamp(), (month + 1).start_time.timestamp()
    s = np.asarray(seconds, float)
    # stamps of funding carry a few milliseconds before or after the full hour
    if len(s) and (not np.isfinite(s).all() or s.min() < lo - 1 or s.max() >= hi):
        raise Locked(f"{path.name} holds rows outside its month")
