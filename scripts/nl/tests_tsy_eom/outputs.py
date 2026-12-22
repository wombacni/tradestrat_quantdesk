"""Where results go and how they are written. The root is the bench's (``QUANTDESK_NL_ROOT``
redirects it, so tests never write into the worktree)."""

from __future__ import annotations

import hashlib
import json
import subprocess
from pathlib import Path

import pandas as pd
from bench import registry

from quantdesk.validation import json_safe
from tests_tsy_eom import CANDIDATE

CODE = Path(__file__).resolve().parent


def results_dir() -> Path:
    return registry.research_dir() / "results" / CANDIDATE


def prepare(folder: Path | None) -> Path:
    """The output folder, made and tried for writing. Call it BEFORE a one-time read."""
    out = Path(folder) if folder is not None else results_dir()
    out.mkdir(parents=True, exist_ok=True)
    probe = out / ".writable"
    probe.write_text("")
    probe.unlink()
    return out


def write_json(path: Path, content: dict) -> None:
    path.write_text(json.dumps(json_safe(content), indent=1, allow_nan=False) + "\n")


def write_csv(path: Path, frame: pd.DataFrame) -> None:
    frame.to_csv(path, float_format="%.10g", lineterminator="\n")


def file_hash(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def _git(*args: str) -> str | None:
    done = subprocess.run(["git", "-C", str(CODE), *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def code_state() -> dict:
    """Commit of the code and whether this candidate's folder differs from it."""
    changed = _git("status", "--porcelain", "--", ".")
    return {"commit": _git("rev-parse", "HEAD"), "code_uncommitted": bool(changed)}
