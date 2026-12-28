"""Split the test files over several machines: ``python scripts/ci_shard.py tests 1/3``.

Prints the files of one part. Every file is in exactly one part, a new one by itself, so no test can
be left out (tests/test_ci_shard.py). The weights only balance the parts: seconds of the few slow
files, everything else counts as one.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SLOW = {"test_crypto_engine2.py": 73, "test_crypto_engine2_stage2.py": 36, "test_compare.py": 33,
        "test_crypto_engine2_context.py": 25, "test_coin_demand.py": 24, "test_site_records.py": 23,
        "test_trend_toolkit.py": 22, "test_radar.py": 12, "test_feeds_planner.py": 9,
        "test_europe_smallcap_filter.py": 9, "test_fetch_e2e.py": 8, "test_private_overlay.py": 7,
        "test_cache_identity.py": 7}


def parts(folder: str, n: int, root: Path = ROOT) -> list[list[str]]:
    """The heaviest file first, each to the part that is lightest so far."""
    files = sorted((f.relative_to(root).as_posix() for f in (root / folder).rglob("test_*.py")),
                   key=lambda f: (-SLOW.get(Path(f).name, 1), f))
    out, load = [[] for _ in range(n)], [0] * n
    for f in files:
        i = load.index(min(load))
        out[i].append(f)
        load[i] += SLOW.get(Path(f).name, 1)
    return [sorted(p) for p in out]


def main(folder: str, part: str) -> None:
    i, n = map(int, part.split("/"))
    files = parts(folder, n)[i - 1]
    if not files:
        raise SystemExit(f"no test files in part {part} of {folder}")
    print(" ".join(files))


if __name__ == "__main__":
    main(*sys.argv[1:])
