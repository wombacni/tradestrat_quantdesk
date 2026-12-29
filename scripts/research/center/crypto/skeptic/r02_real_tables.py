# ruff: noqa: E402, E501
"""Skeptic, crypto-r02: does Run refuse the real tables of 2021 to 2024 before the freeze? `find` and the first step of a case are cut out first, so nothing can be computed even if the lock fails."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "newperp"))
import book
import build
import report


def cut(*_a, **_k):
    raise SystemExit("THE LOCK DID NOT HOLD; stopped before anything was computed")


assert not build.frozen_rows(), "the plan is frozen: this try is for the time before"
report.find = report.outcome = book.silent = cut
M = build.read_tables("dev")
print("marked as", repr(M.real))
for nm, f in (("Run", lambda: report.Run(M, build.period("dev"))), ("outcome", lambda: book.outcome(M, None))):
    try:
        f()
        print(nm, "NOT refused")
    except (build.Locked, PermissionError) as e:
        print(nm, "refused:", str(e)[:120])
