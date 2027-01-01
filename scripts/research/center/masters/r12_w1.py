"""masters-r12, link 1: do position changes say more than last week's price turned round?"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_lab as lab

LATER = ["early", "d1_5", "d6_10", "d11_15", "d1_10", "d1_15"]


def main() -> None:
    p = lab.prepared(lab.panel())
    print("who chases: past week's price on the hedgers' change and the other way, same week")
    print(p[["q_s", "past_s", "past2_s", "since_s"]].corr(method="spearman").round(2).to_string())
    for xs in (["q_s"], ["past_s"], ["q_s", "past_s"], ["q_s", "past_s", "past2_s", "since_s"]):
        rows = {y: lab.slopes(p, y + "_s", xs, lags=3)[["slope", "t"]].stack() for y in LATER}
        print("\nslopes, in usual weeks, on", xs)
        print(pd.DataFrame(rows).T.round(3).to_string())
    for by in ("q_s", "q", "past_s"):
        print(f"\ntop quarter less bottom quarter by {by}, per cent")
        print(lab.sorts(p, by, ["past2", "past", "since", *LATER], lags=3).round(2).T.to_string())


if __name__ == "__main__":
    main()
