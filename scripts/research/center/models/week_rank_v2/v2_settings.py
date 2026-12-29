"""ml_coin_week_rank_v2: settings and refusals.

Plan: docs/research/next-level/prereg/ml_coin_week_rank_v2.md, settings in
config/research/ml_coin_week_rank_v2.yaml; what is not named there is the parent's.

``require_go``    the check: the plan frozen as it stands, settings and code of that commit
``require_read``  the read: that, and an entered read of this plan in locked_reads.csv
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "week_rank"
for _p in (HERE, PARENT):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
import wr_settings as st  # noqa: E402

ID, ROOT = "ml_coin_week_rank_v2", st.ROOT
CONFIG = ROOT / "config" / "research" / f"{ID}.yaml"
READ = ("scripts/data/crypto_archive.py", "scripts/data/crypto_swaps.py",
        "config/crypto_archive.yaml", "config/token_swaps.yaml",
        "scripts/nl/tests_chart_patterns/models.py")


class NoRead(st.NotFrozen):
    """The read of 2025 and 2026 was not ordered and entered."""


def config() -> dict:
    """The settings of this version; the parent's under "first"."""
    return yaml.safe_load(CONFIG.read_text()) | {"first": st.config()}


def paths() -> list[str]:
    return [p.relative_to(ROOT).as_posix() for p in (CONFIG, HERE)] + [*st.own_paths(), *READ]


def require_go() -> dict:
    """The row of the freeze; refuses if the plan, a setting or a line of code is not of it."""
    from bench import prereg

    try:
        _, row = prereg.require_frozen(ID)
    except prereg.PreregError as exc:
        raise st.NotFrozen(str(exc)) from exc
    git = ["git", "-C", str(ROOT)]
    if subprocess.run([*git, "diff", "--quiet", row["commit"], "--", *paths()],
                      capture_output=True).returncode:
        raise st.NotFrozen(f"settings or code differ from the frozen commit {row['commit'][:10]}")
    new = subprocess.run([*git, "ls-files", "--others", "--exclude-standard", "--", *paths()],
                         capture_output=True, text=True).stdout.split()
    if new:
        raise st.NotFrozen(f"files that are not in the frozen commit: {new}")
    return row


def require_read() -> dict:
    """The row of the entered read. Asked before any file dated 2025 or later is opened."""
    from bench import prereg

    row = require_go()
    rows = [r for r in prereg.locked_reads(ID) if r["kind"] == "locked"
            and r["hash"] == row["sha256"]]
    if not rows:
        raise NoRead(f"no read of {ID} is entered in locked_reads.csv for the frozen plan")
    return rows[-1] | {"sha256": row["sha256"], "commit": row["commit"]}
