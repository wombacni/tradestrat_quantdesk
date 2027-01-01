# ruff: noqa: E501
"""events_flow-r12, workshop, link 7: does the tie pay? Learning quarters only.

    r12_w3.py <scratch>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import r12_book as b  # noqa: E402
import r12_door as door  # noqa: E402
import r12_maps as maps  # noqa: E402

if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x = door.hours()
    o = b.scores(x, b.tie("owners"))
    b.table([b.book(x, o, h).show(f"owners' ties, held {h} days") for h in (1, 2, 3, 5, 7)])
    print()
    rows = [b.book(x, b.scores(x, m), 3).show(n) for n, m in (("theme, 3 days", b.tie("theme")), ("price, 3 days", b.tie("price")), ("own move, 3 days", b.own))]
    tw = [b.book(x, b.scores(x, b.tie("owners", lot=k)), 3).show(f"twin {k}, 3 days") for k in range(1, 6)]
    b.table(rows + tw)
