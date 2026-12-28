# ruff: noqa: E501
"""models-r01: writes the table of chances of the final code into the plan text (from persistence/chances.csv)."""
import sys

import pandas as pd

t = pd.read_csv(sys.argv[1]).fillna({"only": ""})
t = t[(t["shape"] == "smooth") & (t["only"] == "") & (t["fixed"].fillna(0).eq(0) | t["fixed"].isna())]
COLS = [("constant, own", 0, False), ("constant, one for all", 0, True), ("new every 20 years, own", 20, False),
        ("new every 10 years, own", 10, False), ("new every 10 years, one for all", 10, True),
        ("new every 5 years, own", 5, False)]


def cell(level, length, shared, spread):
    r = t[(t.level == level) & (t.length == length) & (t.shared == shared) & (t.spread == spread)]
    return r.iloc[0] if len(r) else None


def verdicts(r):
    if r is None:
        return ""
    return " / ".join(f"{100 * r[k]:.0f}" for k in ("pays", "average", "undecided"))


print("| Spread between settings | " + " | ".join(c[0] for c in COLS) + " |")
print("|---" * 7 + "|")
for s in (0, .05, .1, .15, .2, .3):
    print(f"| {s:.2f} | " + " | ".join(verdicts(cell(.3, c[1], c[2], s)) for c in COLS) + " |")
for name, k, f in (("*true D at 0.10, 0.20, 0.30*", "D_true", "{:+.2f}"), ("*F shown, %, same*", "F_shown", "{:.0%}"),
                   ("*true F, same*", "F_true", "{:+.2f}")):
    print(f"| {name} | " + " | ".join(", ".join(f.format(cell(.3, c[1], c[2], s)[k]).replace("%", "")
                                                for s in (.1, .2, .3)) for c in COLS) + " |")
print()
print("| Sharpe ratio of the rule | -0.30 | -0.15 | 0 | 0.10 | 0.30 | 0.50 |")
print("|---" * 7 + "|")
for s in (0, .1, .2):
    print(f"| constant, own, spread {s:.2f} | "
          + " | ".join(verdicts(cell(b, 0, False, s)) for b in (-.3, -.15, 0, .1, .3, .5)) + " |")
