# ruff: noqa: E501
"""events_flow-r12, workshop: looks A to F (notes/events_flow-r12_last_looks.md). Learning quarters only.

    r12_w6.py <scratch>"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import r12_door as door  # noqa: E402
import r12_maps as maps  # noqa: E402
import r12_rule as rule  # noqa: E402
import r12_second as second  # noqa: E402

THREE, DAYS = ("owners", "theme", "price"), (24, 48, 72)


def against_all(close: pd.DataFrame, s: dict) -> pd.DataFrame:
    """Short the lowest fifth, long every coin of the ranking in equal stakes."""
    plain, asked = second.top, []

    def top(x, share):
        asked.append(1)  # the book asks for the long side first, then for the short one
        return np.full(len(x), 1 / len(x)) if len(asked) % 2 else plain(x, share)

    second.top = top
    try:
        return second.book(close, s)
    finally:
        second.top = plain


def wild(b: pd.DataFrame, name: str) -> None:
    b = second.counted(b)
    d = b.after.groupby((b.index - second.SEC).normalize()).sum()
    move = door._daily()[0]
    market = move.where(door.listed().reindex(move.index, fill_value=False)).mean(axis=1)
    wide = market.rolling(30).std().shift(1).reindex(d.index)
    cut = wide > wide.median()
    f = lambda q: f"{36500 * q.mean():.1f}% a year, ratio {q.mean() / q.std() * 365**0.5:.2f}"  # noqa: E731
    print(f"F {name}: wild days {f(d[cut])}; calm days {f(d[~cut])}")


if __name__ == "__main__":
    maps.SCRATCH = Path(sys.argv[1])
    x = door.hours("close")
    forms = {
        "plain, as before": {},
        "A three ties": {"ties": THREE},
        "B three ties, all coins": {"ties": THREE, "mapped": False},
        "C owners, 1 to 3 days": {"windows": DAYS},
        "D three ties, 1 to 3 days": {"ties": THREE, "windows": DAYS},
        "own move alone, 1 to 3 days (yardstick)": {"ties": THREE, "windows": DAYS, "parts": ("own",)},
    }
    books = {k: second.book(x, rule.scores(door, **kw)) for k, kw in forms.items()}
    books["E rose alone, short, against all"] = against_all(x, rule.scores(door))
    second.show(books)
    for name in ("plain, as before", "D three ties, 1 to 3 days"):
        wild(books[name], name)
