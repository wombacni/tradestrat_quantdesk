# ruff: noqa: E501
"""Shared by the literature screens: imports of the portfolio area's code (read only) and this area's trials.csv."""

import csv
import sys
from datetime import date
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "portfolio"))


def log(rows):
    """rows of (idea, variant, book, period, figure)."""
    p = HERE / "trials.csv"
    cols = ["idea", "variant", "book", "period", "figure", "date"]
    old = list(csv.DictReader(p.open())) if p.exists() else []
    seen = {tuple(r[c] for c in cols[:4]) for r in old}
    with p.open("a", newline="") as f:
        w = csv.writer(f)
        if not old:
            w.writerow(cols)
        for r in rows:
            if tuple(map(str, r[:4])) not in seen:
                w.writerow([*r, str(date.today())])
