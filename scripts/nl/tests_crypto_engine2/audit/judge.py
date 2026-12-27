"""Step 4: the two judgements side by side.

    python scripts/nl/tests_crypto_engine2/audit/judge.py eye        # tallies of the eye alone
    python scripts/nl/tests_crypto_engine2/audit/judge.py compare A  # checklist against eye, half A

``eye/<rule>.txt`` holds what was written down while looking at the sheets, one mark a chart: place,
V valid, B borderline, N not a pattern, and what is wrong:
  T no move before it, or the wrong one   P a swing ignored or the wrong one used   S legs unlike
  Z no bigger than the coin's noise       L lines not touched, no swinging between them
  C another shape than it is called       K rests on a single spike    O price long gone, too late
  V a V or no real bottom                 W too wide, loose            D slopes, not sideways
  E close barely beyond the level         F flag
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd

NL = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(NL), str(NL / "data"), str(NL.parents[1])]
from tests_crypto_engine2.audit import checklist as cl  # noqa: E402
from tests_crypto_engine2.audit.data import FOLDER, Panel  # noqa: E402

WORD = {"V": "valid", "B": "borderline", "N": "not"}
MARK = re.compile(r"(\d+)([VBN])(?::([A-Z]+))?")


def by_eye(folder: Path = FOLDER / "eye") -> pd.DataFrame:
    rows = []
    for f in sorted(folder.glob("*.txt")):
        for n, v, why in MARK.findall(f.read_text()):
            rows.append({"rule": f.stem, "place": int(n), "eye": WORD[v], "why": why})
    return pd.DataFrame(rows)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% interval of a share."""
    if not n:
        return np.nan, np.nan
    p, d = k / n, 1 + z * z / n
    m, w = (p + z * z / (2 * n)) / d, z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return m - w, m + w


def by_code(sample: pd.DataFrame, panels: dict) -> pd.DataFrame:
    out = []
    for r in sample.itertuples():
        with np.errstate(all="ignore"):
            items = cl.read(panels[r.size], r)
        miss = [x for x in items if x.needed and not x.met]
        out.append({"code": cl.verdict(items), "score": cl.score(items),
                    "missed": "; ".join(f"{x.key} ({x.margin:.2f})" for x in miss)})
    return pd.concat([sample.reset_index(drop=True), pd.DataFrame(out)], axis=1)


def joined(half: str | None = None) -> pd.DataFrame:
    f = pd.read_parquet(FOLDER / "sample.parquet")
    if half:
        f = f[f["half"] == half]
    f = by_code(f, {s: Panel(s) for s in ("h4", "d1")})
    return f.merge(by_eye(), on=["rule", "place"], how="left")


if __name__ == "__main__":
    if sys.argv[1] == "eye":
        e = by_eye()
        t = e.groupby("rule")["eye"].value_counts().unstack(fill_value=0)
        t["n"] = t.sum(axis=1)
        t["precision"] = (t["valid"] / t["n"]).round(2)
        t["with borderline"] = ((t["valid"] + t["borderline"]) / t["n"]).round(2)
        print(t.sort_values("precision").to_string())
    else:
        g = joined(sys.argv[2]).dropna(subset=["eye"])
        for name, own in g.groupby("rule", sort=False):
            print(name, pd.crosstab(own["eye"], own["code"]).to_dict("index"))
            for r in own.itertuples():
                if (r.eye == "valid") != (r.code == "valid") and len(sys.argv) > 3:
                    print("   ", r.place, r.eye, r.why, "| code", r.code, r.missed)
