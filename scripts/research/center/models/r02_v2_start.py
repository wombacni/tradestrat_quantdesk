"""Starts a program of the read of ml_coin_week_rank_v2 with another allowance of memory for the
graphics chip. Word of the head of research, 29 December 2026, 01:43 UTC, in the department's
journal: the first run broke off because the frozen code allows the chip 3.3 GB
(``v2_fits.CHIP_GB``). The frozen files stay as they are.

One number is set, in memory only. It says how much memory may be used, not what is computed:
on random numbers of the size of the read, 8 and 12 GB gave the same result to the last bit
(r02_v2_chip.py). Nothing else is changed; the arguments go to ``v2_run.main`` as they are.

    python scripts/research_center.py run -- <python> .../r02_v2_start.py --read forecasts \\
        --again "<reason>"
"""

from __future__ import annotations

import sys
from pathlib import Path

ALLOWED_GB = 8.0                            # needed: about 3.4 for choosing, 2.2 for a pass

sys.path.insert(0, str(Path(__file__).resolve().parent / "week_rank_v2"))
import v2_fits  # noqa: E402
import v2_read  # noqa: E402
import v2_run  # noqa: E402
import wr_settings as st  # noqa: E402


def allow(gigabytes: float) -> None:
    before, v2_fits.CHIP_GB = v2_fits.CHIP_GB, gigabytes
    if v2_read.vf.CHIP_GB != gigabytes:
        raise SystemExit("the program of the read uses another module: nothing is started")
    print(f"memory allowed to the graphics chip: {before} GB in the frozen code, {gigabytes} GB "
          "for this start", flush=True)


if __name__ == "__main__":
    st.give_memory_back()
    allow(ALLOWED_GB)
    v2_run.main()
