"""Plan `ma_gmx_follow`, the commands in their order:

python run.py loads          opens the files up to 2024 and prints counts only (rows, coins,
                             months, memory); no gain, no score; needs no freeze
python run.py step a         once; needs the frozen plan, and plan, settings, program as frozen
python run.py step b         once; needs step a passed under the same freeze
python run.py order "<reader>; order: <file and line of the head's order>"
                             enters the one read in locked_reads.csv; loads nothing
python run.py read           once; needs step b passed and the row above
python run.py dress FOLDER   the same commands on made-up files in a small copy of the
                             repository in FOLDER, see dress.py
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import lock  # noqa: E402


def loads() -> None:
    import resource

    import load
    from rules import dev

    ch = load.load_changes(dev())
    print(ch.counts)
    mk = load.load_market(dev())
    print(mk.counts, "days", mk.cal.days, "T-bill days", len(load.load_bills(dev())))
    print("most memory", round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2), "GB")


def main(argv: list[str]) -> None:
    if argv == ["loads"]:
        loads()
    elif argv in (["step", "a"], ["step", "b"], ["read"]):
        import report

        report.step("read" if argv == ["read"] else f"step_{argv[1]}")
    elif len(argv) == 2 and argv[0] == "order":
        print(lock.enter(argv[1]))
    elif len(argv) >= 2 and argv[0] == "dress":
        import dress

        dress.main(argv[1:])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except lock.Locked as e:
        raise SystemExit(f"REFUSED: {e}") from None
