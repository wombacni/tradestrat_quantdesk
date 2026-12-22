"""Shared test setup: import paths, and a temporary project root for every test.

The registry, the locked-read log and the pre-registrations are looked up under
``QUANTDESK_NL_ROOT``; the autouse fixture points it at a temporary folder, so no test can touch
the real files.
"""

import subprocess
import sys
from datetime import date
from pathlib import Path

import pytest
import yaml

_WORKTREE = Path(__file__).resolve().parents[4]
for _p in (str(_WORKTREE / "scripts" / "nl"), str(_WORKTREE)):
    if _p not in sys.path:
        sys.path.insert(0, _p)


@pytest.fixture(autouse=True)
def nl_root(tmp_path, monkeypatch):
    """A throw-away project root with the empty research folders."""
    root = tmp_path / "nlroot"
    (root / "docs" / "research" / "next-level" / "prereg").mkdir(parents=True)
    monkeypatch.setenv("QUANTDESK_NL_ROOT", str(root))
    return root


def git(root, *args):
    """Run git in ``root`` with a test identity; returns stdout."""
    cmd = ["git", "-C", str(root), "-c", "user.name=t", "-c", "user.email=t@example.invalid",
           "-c", "commit.gpgsign=false", "-c", "core.hooksPath=/dev/null", *args]
    return subprocess.run(cmd, check=True, capture_output=True, text=True).stdout.strip()


@pytest.fixture
def git_root(nl_root):
    """``nl_root`` as a git repository with one commit (freezing a pre-registration needs git)."""
    git(nl_root, "init", "-q")
    (nl_root / "code.py").write_text("x = 1\n")
    git(nl_root, "add", "code.py")
    git(nl_root, "commit", "-q", "-m", "code")
    return nl_root


def front_matter(prereg_id="demo", **changes) -> dict:
    """A valid pre-registration; ``changes`` replace keys, a value of ``...`` drops the key."""
    data = {
        "id": prereg_id, "title": "Demo rule", "team": "3B",
        "published_evidence": ["Author (1993), Journal"], "role": "alpha",
        "universe": "made-up ETFs", "dataset": "demo_ds",
        "dev_start": date(2012, 1, 1), "dev_end": date(2017, 12, 31),
        "locked_start": date(2018, 1, 1), "locked_end": date(2019, 12, 31),
        "replication": [{"name": "early", "dataset": "old_ds", "start": date(2001, 1, 1),
                         "end": date(2005, 12, 31), "reason": "never loaded in this project"}],
        "benchmark": "SPY", "factors": [], "headline": "grid_average",
        "grid": {"lookback": [63, 126], "top": [1, 2]}, "costs": {"bps": 2.0},
        "cash": "tbill", "sizing": "equal weight", "falsified_if": "locked Sharpe below zero",
    }
    data.update(changes)
    return {k: v for k, v in data.items() if v is not ...}


@pytest.fixture
def make_prereg(git_root):
    """``make_prereg(id, frozen=True, **changes)``: write, commit and freeze; returns the hash."""
    from bench import prereg

    def make(prereg_id="demo", *, frozen=True, commit=True, **changes):
        path = prereg.path_of(prereg_id)
        text = yaml.safe_dump(front_matter(prereg_id, **changes), sort_keys=False)
        path.write_text(f"---\n{text}---\n\nWhy it should work.\n")
        if commit:
            git(git_root, "add", "-A")
            git(git_root, "commit", "-q", "--allow-empty", "-m", "prereg")
        if frozen:
            prereg.freeze(prereg_id, "HEAD", amendment=changes.get("title"))
        return prereg.load(prereg_id).sha256

    return make
