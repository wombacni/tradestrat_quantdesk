# ruff: noqa: E501
"""Plan `cr_new_perp_short`, the commands in their order:

    python run.py compare       2021 to 2024 against the desk's tables; prints counts only, keeps nothing; needs no freeze
    python run.py build dev     tables of 2021 to 2024; no outcome, needs no freeze
    python run.py dry FOLDER    the whole way of step 1 with made-up prices on those tables; writes to FOLDER, outside store and repository
    python run.py step1         once; needs the frozen plan, and plan, settings, names and program as frozen
    python run.py build read    tables of 2025 and 2026; needs step 1 passed and the row in locked_reads.csv
    python run.py step2         once; the same
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build  # noqa: E402


def main(argv: list[str]) -> None:
    if argv == ["compare"]:
        import compare
        compare.main()
    elif len(argv) == 2 and argv[0] == "dry":
        import dry
        dry.main(argv[1])
    elif argv in (["build", "dev"], ["build", "read"]):
        build.build(argv[1])
    elif argv in (["step1"], ["step2"]):
        import report
        report.step(argv[0])
    else:
        raise SystemExit(__doc__)


if __name__ == "__main__":
    try:
        main(sys.argv[1:])
    except build.Locked as e:
        raise SystemExit(f"REFUSED: {e}") from None
