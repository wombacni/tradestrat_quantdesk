# ruff: noqa: E501
"""events_flow-r12, workshop, links 2 and 3: does a tie bind on the same day, and is anything left for later? Learning quarters only.

    r12_w1.py <scratch> link2 | link3"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import r12_door as door  # noqa: E402
import r12_lab as lab  # noqa: E402
import r12_maps as maps  # noqa: E402

THREE = ["owners", "theme", "price"]


def twins(x, band: str, kinds: list[str], n: int = 6, **kw) -> None:
    """Shuffled twins of each map, alone: middle and spread of the sum from hour 1 on."""
    got = []
    for s in range(n):
        tb = lab.run(x, band, kinds, lot=s + 1, **kw)
        got.append([np.nanmean(tb.b[:, j, 1:].sum(axis=1)) for j in range(len(kinds))])
    got = np.array(got)
    print(f"   {n} shuffled twins:", {k: f"{got[:, j].mean():.1f} (width {got[:, j].std(ddof=1):.1f})" for j, k in enumerate(kinds)}, flush=True)


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x = door.hours()
    if sys.argv[2] == "link2":
        lab.run(x, "days", THREE, same=True).show("LINK 2, same day, each tie alone")
        lab.run(x, "days", THREE, same=True, joint=True).show("LINK 2, same day, all at once")
        twins(x, "days", THREE, same=True)
    else:
        for band in ("hours", "days", "weeks"):
            lab.run(x, band, THREE).show(f"LINK 3, {band}, each tie alone, coins with an owners' map")
            lab.run(x, band, THREE, joint=True).show(f"LINK 3, {band}, all at once")
            twins(x, band, THREE, n=6 if band != "hours" else 3)
            lab.run(x, band, THREE[1:], only_mapped=False, joint=True).show(f"LINK 3, {band}, all coins, theme and price at once")
