"""The starter of the read: its number reaches the chip, and nothing else changes. On the made-up
store and the made-up raw files of the read's own tests.

    python -m pytest -q scripts/research/center/models/test_r02_v2_start.py
"""

from __future__ import annotations

import inspect
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "week_rank_v2")]
import r02_v2_start as start  # noqa: E402
import torch  # noqa: E402
from test_v2_read import read  # noqa: E402, F401  (the first program, from its first command on)

ASKED = []


@pytest.fixture(scope="module", autouse=True)
def allowed():
    """Set before the first program runs, as the starter does; what the chip is told is kept."""
    if not torch.backends.mps.is_available():
        pytest.skip("no graphics chip here")
    frozen, own = start.v2_fits.CHIP_GB, torch.mps.set_per_process_memory_fraction
    torch.mps.set_per_process_memory_fraction = lambda x: (ASKED.append(x), own(x))[1]
    start.allow(start.ALLOWED_GB)
    yield frozen
    start.v2_fits.CHIP_GB, torch.mps.set_per_process_memory_fraction = frozen, own


def test_the_first_program_runs_through_with_the_new_allowance(allowed, read):  # noqa: F811
    assert allowed == 3.3 and start.ALLOWED_GB <= 12
    gb = {round(x * torch.mps.recommended_max_memory() / 1e9, 6) for x in ASKED}
    assert gb == {start.ALLOWED_GB}
    assert read["got"]["decisions"] == 396 * 6 and len(read["got"]["sha256"]) == 64


def test_it_sets_one_number_and_touches_no_frozen_file():
    lines = inspect.getsource(start).split('"""')[2]
    assert lines.count("v2_fits.") == 2 and "setattr" not in lines      # read, set, and no more
    changed = subprocess.run(["git", "-C", str(HERE), "diff", "--stat", "a37442ddc27b", "--",
                              "week_rank_v2", "week_rank"], capture_output=True, text=True)
    assert changed.returncode == 0 and not changed.stdout
