"""models-r10: draw twelve of the rejected cards by lot. No price is read.

The seed is the id of the commit that first holds the urn, so nobody can choose it. Each card gets
the SHA-256 of "<commit id>:<card id>"; the smallest twelve are drawn, the rest wait in order.

    python scripts/research/center/models/r10_draw.py            draw (needs the committed urn)
    python scripts/research/center/models/r10_draw.py --try      order for a made-up commit id
"""

import csv
import hashlib
import io
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
URN = "docs/research/center/departments/models/notes/models-r10_urn.csv"
DRAWN = 12


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, capture_output=True, text=True
    ).stdout


def order(ids: list[str], commit: str) -> list[tuple[str, str]]:
    keys = [(hashlib.sha256(f"{commit}:{i}".encode()).hexdigest(), i) for i in ids]
    return sorted(keys)


def urn(text: str) -> list[str]:
    ids = [r["id"] for r in csv.DictReader(io.StringIO(text)) if r["urn"] == "in"]
    assert len(ids) == len(set(ids)), "a card stands twice in the urn"
    return ids


def main() -> None:
    if "--try" in sys.argv:
        commit, text = "0" * 40, (ROOT / URN).read_text()
        print("REHEARSAL with a made-up commit id, not the draw")
    else:
        added = git("log", "--diff-filter=A", "--format=%H", "--", URN).split()
        if not added:
            sys.exit("the urn is not committed yet: no draw")
        commit = added[-1]  # the first commit that holds the file
        text = git("show", f"{commit}:{URN}")
        if text != (ROOT / URN).read_text():
            print("NOTE: the urn on disk differs from the committed one; the committed one counts")
    ids = urn(text)
    print(f"commit {commit}, {len(ids)} cards in the urn")
    for n, (key, card) in enumerate(order(ids, commit), 1):
        print(f"{'drawn  ' if n <= DRAWN else 'reserve'} {n:2d} {card:28s} {key[:12]}")


if __name__ == "__main__":
    main()
