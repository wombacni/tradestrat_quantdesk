"""ml_coin_week_rank: where things are, the settings, and the two refusals.

Plan: docs/research/next-level/prereg/ml_coin_week_rank.md; every number comes from
config/research/ml_coin_week_rank.yaml.
``require_go``: no real run without a plan that is frozen as it stands. ``refuse_late``: no row of
any table after the end of development.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[5]
HERE = Path(__file__).resolve().parent
ID = "ml_coin_week_rank"
CONFIG = ROOT / "config" / "research" / f"{ID}.yaml"
for _p in (ROOT / "scripts" / "nl", ROOT / "scripts" / "research" / "neutral", ROOT, HERE):
    if str(_p) not in sys.path:
        sys.path.append(str(_p))

LAST = pd.Timestamp("2025-01-01")            # the bar that ends here is the last of development
IMPORTED = ("scripts/nl/tests_crypto_models", "scripts/nl/crypto_base", "scripts/nl/bench/stats.py",
            "scripts/research/neutral", "scripts/nl/tests_crypto_map",
            "config/research/crypto_base.yaml", "config/research/crypto_models.yaml",
            "config/research/neutral.yaml")


class NotFrozen(RuntimeError):
    """The plan does not allow the real run yet."""


class LateRow(RuntimeError):
    """A table holds a row after the end of development."""


def config() -> dict:
    return yaml.safe_load(CONFIG.read_text())


def store() -> Path:
    return Path(os.environ["QUANTDESK_STORE"])


def refuse_late(times, what: str) -> pd.DatetimeIndex:
    """``times``: ends of bars, moments of decisions, or days (a day is its midnight)."""
    t = pd.DatetimeIndex(times)
    if len(t) and t.max() > LAST:
        raise LateRow(f"{what}: a row of {t.max()}, after the end of development")
    return t


def own_paths() -> list[str]:
    return [CONFIG.relative_to(ROOT).as_posix(), HERE.relative_to(ROOT).as_posix(), *IMPORTED]


def require_go() -> dict:
    """The plan is frozen with its present text; settings and code are those of that commit."""
    from bench import prereg

    try:
        _, row = prereg.require_frozen(ID)
    except prereg.PreregError as exc:
        raise NotFrozen(str(exc)) from exc
    git = ["git", "-C", str(ROOT)]
    if subprocess.run([*git, "diff", "--quiet", row["commit"], "--", *own_paths()],
                      capture_output=True).returncode:
        raise NotFrozen(f"settings or code differ from the frozen commit {row['commit'][:10]}")
    new = subprocess.run([*git, "ls-files", "--others", "--exclude-standard", "--", *own_paths()],
                         capture_output=True, text=True).stdout.split()
    if new:
        raise NotFrozen(f"files that are not in the frozen commit: {new}")
    return row


def stop_if_done(out: Path) -> None:
    """The run happens once; a repeat after a mended fault says so with --again."""
    from bench import registry

    if (out / "result.json").exists() or registry.count_trials(ID):
        raise SystemExit(f"{ID} has a result or register rows already (--again <reason> to repeat)")


def quiet() -> None:
    np.seterr(invalid="ignore", divide="ignore", over="ignore")


def memory() -> tuple[float, float]:
    """(own memory now, its largest value so far) in GB, without the pages of mapped files. macOS;
    elsewhere the resident size stands in for both."""
    import ctypes
    import resource

    try:
        buf = (ctypes.c_uint64 * 64)()
        if ctypes.CDLL(None).proc_pid_rusage(os.getpid(), 4, ctypes.byref(buf)) == 0:
            return buf[9] / 1e9, buf[30] / 1e9
    except (AttributeError, OSError):
        pass
    x = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss * 1024 / 1e9
    return x, x


def give_memory_back() -> None:
    """Start the program once more with an allocator that returns freed blocks at once; macOS keeps
    up to several GB of them otherwise. Called first thing by the programs, never by a test."""
    if sys.platform == "darwin" and os.environ.get("MallocLargeCache") != "0":
        os.execve(sys.executable, [sys.executable, *sys.orig_argv[1:]],
                  os.environ | {"MallocLargeCache": "0"})
