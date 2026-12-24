"""Version codes of the local datasets (quantdesk/data_version.py).

    python scripts/data_version.py show [dataset ...]           # state of the store now
    python scripts/data_version.py record <dataset> --note "..." # list it in data_versions.csv
    python scripts/data_version.py check <code>                 # is this state still there?
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from quantdesk import data_version as dv  # noqa: E402


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["show", "record", "check"])
    ap.add_argument("names", nargs="*", help="datasets, or codes for `check`")
    ap.add_argument("--note", default="")
    ap.add_argument("--store", default=None)
    a = ap.parse_args(argv)
    if a.command == "check":
        for code in a.names:
            try:
                dv.require(code, a.store)
                print(f"{code}: unchanged")
            except dv.DataChanged as exc:
                print(f"{code}: CHANGED, {exc}")
                return 1
        return 0
    if a.command == "record" and not a.names:
        ap.error("name the datasets to record")
    listed = {r["code"] for r in dv.recorded()}
    for name in a.names or dv.datasets():
        try:
            v = dv.record(name, a.note, a.store) if a.command == "record" \
                else dv.current(name, a.store)
        except FileNotFoundError as exc:
            print(f"{name}: {exc}")
            continue
        known = a.command == "record" or v.code in listed
        print(f"{v.code}  {v.files:,} files, {v.bytes / 1e6:,.0f} MB"
              + ("" if known else "  (not recorded)"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
