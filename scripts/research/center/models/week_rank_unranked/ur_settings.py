"""ml_coin_week_rank_unranked: settings, refusals, and the hashes of the tables of the read.

Plan: docs/research/next-level/prereg/ml_coin_week_rank_unranked.md, settings in
config/research/ml_coin_week_rank_unranked.yaml; what is not named there is the parent's
(``v2_settings``) and, below it, the first version's.

``require_go``    step 1: the own plan frozen as it stands; own settings and code, the hashes of the
                  tables and every path of the parent are those of that commit
``require_read``  the read: that, and an entered read of this plan in locked_reads.csv
``check_hashes``  the files of the read are those whose hashes were written before the freeze
"""

from __future__ import annotations

import hashlib
import json
import subprocess
import sys
from pathlib import Path

import yaml

HERE = Path(__file__).resolve().parent
for _p in (HERE, HERE.parent / "week_rank_v2", HERE.parent / "week_rank"):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))
import v2_settings as v2  # noqa: E402
import wr_settings as st  # noqa: E402

ID, ROOT = "ml_coin_week_rank_unranked", st.ROOT
CONFIG = ROOT / "config" / "research" / f"{ID}.yaml"
RESULTS = ROOT / "docs" / "research" / "next-level" / "results" / ID
HASHES = HERE / "tables_sha256.json"      # beside the program, so the freeze covers it
STORE = f"nl_results/center/{ID}"
READ = "nl_results/center/ml_coin_week_rank_v2/read"          # of the parent, in the store


class NoRead(st.NotFrozen):
    """The read of 2025 and 2026 was not ordered and entered."""


def config() -> dict:
    """The own settings; the parent's under "v2", the first version's under "v2" -> "first".
    Refuses if a number that stands in both plans differs."""
    c = yaml.safe_load(CONFIG.read_text()) | {"v2": v2.config()}
    a, b = c["read"], c["v2"]["read"]
    for k in ("decisions", "start", "end", "p", "newey_west_days", "left_out"):
        if a[k] != b[k]:
            raise ValueError(f"read, {k}: {a[k]} here, {b[k]} in the parent's settings")
    own, first = c["step1"], c["v2"]["check"]
    if (own["start"], own["end"]) != (first["start"], first["end"]):
        raise ValueError("step 1 is not judged on the days of the parent's check")
    if c["half_spread_missing_bp"] != c["v2"]["first"]["half_spread_missing_bp"]:
        raise ValueError("another charge for a missing half-spread than the parent's")
    return c


def paths() -> list[str]:
    """Everything that must be as in the frozen commit."""
    return [p.relative_to(ROOT).as_posix() for p in (CONFIG, HERE)] + v2.paths()


def require_go() -> dict:
    """The row of the freeze; refuses if the plan, a setting or a line of code is not of it."""
    from bench import prereg

    try:
        _, row = prereg.require_frozen(ID)
    except prereg.PreregError as exc:
        raise st.NotFrozen(str(exc)) from exc
    if not HASHES.exists():
        raise st.NotFrozen(f"{HASHES.name} is missing: --hashes before the freeze")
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


# ------------------------------------------------------------------------------------- hashes
def digest(path: Path) -> str:
    """sha256 of a file, opened as bytes only."""
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def files_of(store: Path, folder: Path | None = None) -> dict[str, Path]:
    """name -> file: the tables of the parent's read and the two forecast files. The names say where
    a file lies in the store. ``folder``: another read than the parent's (made-up markets)."""
    folder = folder or store / READ
    out = {f"{READ}/tables/{p.name}": p for p in sorted((folder / "tables").iterdir())}
    out[f"{READ}/forecasts.npz"] = folder / "forecasts.npz"
    first = v2.config()["first"]["forecasts"]
    return out | {first: store / first}


def write_hashes(store: Path, to: Path = HASHES, folder: Path | None = None) -> dict:
    """Once, before the freeze. An existing list is never written over."""
    if to.exists():
        raise SystemExit(f"{to} exists: the hashes are written once")
    files = files_of(store, folder)
    x = {"what": "sha256 of the files that the read opens, taken as bytes before the freeze",
         "files": {k: {"sha256": digest(p), "bytes": p.stat().st_size} for k, p in files.items()}}
    to.parent.mkdir(parents=True, exist_ok=True)
    to.write_text(json.dumps(x, indent=1) + "\n")
    return x


def check_hashes(store: Path, listed: Path = HASHES, folder: Path | None = None,
                 only: str | None = None) -> int:
    """Number of files that agree. A missing, further or changed file is a STOP. ``only``: this one
    file, for step 1, which opens no table of the read."""
    want = json.loads(listed.read_text())["files"]
    if only is None:
        files = files_of(store, folder)
        if set(files) != set(want):
            raise SystemExit("STOP: other files than those of the list: "
                             f"{sorted(set(files) ^ set(want))}. Report to the head")
    else:
        files = {only: store / only}
    bad = [k for k, p in files.items() if digest(p) != want[k]["sha256"]]
    if bad:
        raise SystemExit(f"STOP: the hash of {bad} is not that of the list. Report to the head")
    return len(files)
