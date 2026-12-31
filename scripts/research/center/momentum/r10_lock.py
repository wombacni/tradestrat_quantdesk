# ruff: noqa: E501
"""momentum-r10: the lock on every price after an opening of 2022 and later, as far as these programs load it. It does not guard the store.

It opens only when ALL hold: the plan is frozen as it stands (bench.prereg), the head has released a commit in the committed released.csv, that commit is on this
branch, every file of the run equals it, and the read is entered in the committed locked_reads.csv with the plan's sum and the released commit. No switch, no environment variable, no other way."""

import csv
import subprocess
import sys
from pathlib import Path

ID = "mo_results_auction_short_later"
ROOT = Path(__file__).resolve().parents[4]
BOOK = "docs/research/next-level/prereg/released.csv"
READS = "docs/research/next-level/locked_reads.csv"
CODE = [f"scripts/research/center/momentum/{n}.py" for n in ("r08_build", "r08_cases", "r08_prices", "r08_frame", "r08_look", "r10_lock", "r10_build", "r10_read")] + [
    "scripts/research/search/intraday_stocks/lib.py", "scripts/nl/bench", f"config/research/{ID}.yaml", f"docs/research/next-level/prereg/{ID}.md", "quantdesk"]


class Locked(SystemExit):
    """2022 and later is closed."""


def git(*a):
    return subprocess.run(["git", "-C", str(ROOT), *a], capture_output=True, text=True)


def full(c):
    x = git("rev-parse", "--verify", "--quiet", f"{c}^{{commit}}")
    return x.stdout.strip() if len(c or "") >= 7 and x.returncode == 0 else ""


def frozen():
    sys.path[:0] = [str(ROOT / "scripts/nl")] * (str(ROOT / "scripts/nl") not in sys.path)
    from bench import prereg

    return prereg.require_frozen(ID)[0].sha256


def why_not(word):
    """The first reason why the later years stay closed; empty if they are open."""
    want = full(word)
    if not want or git("merge-base", "--is-ancestor", want, "HEAD").returncode:
        return "no released commit was named, or it is not on this branch"
    try:
        plan = frozen()
    except Exception as e:                                                   # any doubt about the plan keeps the years closed
        return f"the plan is not frozen: {e}"
    rows = [r for r in csv.DictReader(git("show", f"HEAD:{BOOK}").stdout.splitlines()) if r.get("id") == ID]
    if not rows or not (rows[-1].get("by") or "").strip() or full(rows[-1].get("commit") or "") != want:
        return "the head has not released this commit"
    gone = [f for f in CODE if git("cat-file", "-e", f"{want}:{f}").returncode]
    if gone:
        return f"the released commit does not hold: {gone}"
    d, u = git("diff", "--name-only", want, "--", *CODE), git("status", "--porcelain", "--untracked-files=all", "--", *CODE)
    if d.returncode or u.returncode or d.stdout.strip() or u.stdout.strip():
        return f"these files are not the released ones: {(d.stdout + u.stdout).split()}"
    reads = [r for r in csv.DictReader(git("show", f"HEAD:{READS}").stdout.splitlines()) if r.get("id") == ID and r.get("kind") == "locked"]
    if not reads or reads[-1].get("hash") != plan or full(reads[-1].get("commit") or "") != want:
        return "the read is not entered in locked_reads.csv with this plan and this commit"
    return ""


def allowed(word):
    return bool(word) and not why_not(word)


def require(word):
    r = why_not(word)
    if r:
        raise Locked(f"REFUSED, 2022 and later is closed: {r}")
