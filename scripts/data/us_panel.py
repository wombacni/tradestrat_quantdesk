"""The checked daily panel of US stocks (quantdesk/us_panel.py). No network.

    python scripts/data/us_panel.py build            # after a new pull or a new correction
    python scripts/data/us_panel.py report           # what was decided, for the data sheet
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from quantdesk import us_panel  # noqa: E402


def report(store_root=None) -> str:
    out = us_panel.folder(store_root)
    d = pd.read_parquet(out / "decisions.parquet")
    e = pd.read_parquet(out / "ends.parquet")
    changed = d[(d["used"] - d["vendor"]).abs() > 0.01]
    return "\n\n".join([
        (out / "state.json").read_text(),
        f"stock-days on which the return used differs from the vendor's by more than 1%: "
        f"{len(changed)} in {changed['label'].nunique()} names",
        changed.groupby(["why", "source"]).size().to_string(),
        e.groupby("reason").agg(n=("label", "size"), paid_known=("paid", "count"),
                                paid_median=("paid", "median")).to_string(),
        e.groupby([e["last"].dt.year, "reason"]).size().unstack(fill_value=0).to_string()])


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=["build", "report"])
    ap.add_argument("--store", default=None)
    a = ap.parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s")
    print(json.dumps(us_panel.build(a.store), indent=1) if a.command == "build"
          else report(a.store))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
