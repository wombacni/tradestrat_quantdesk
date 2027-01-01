"""masters-r12, after the check: the links again on the clean learning years (2002 on) only.

Written down before it ran: this changes no verdict and no rule. It tells which of the sentences
about the links still stand once the years with an assumed day of print are out, and looks once at
the source's own claim (hedgers' change among goods with much hedging), in learning cells only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd

sys.path.insert(0, str(Path(__file__).parent))
import r12_lab as lab
from r12_w2 import XS, add, panel_slope, show
from r12_w3 import COST


def main() -> None:
    p = add(lab.prepared(lab.panel()))
    p["thin"] = p.good.map(COST.thin) == 1
    for name, d in (("2002 on", p[p.index.year >= 2002]), ("before 2000", p[p.index.year < 2000])):
        print(f"\n== {name}: {d.index.year.nunique()} years, {len(d)} rows")
        print("change alone     ", show(panel_slope(d, "d1_10_s", ["q_s"])))
        print("past price alone ", show(panel_slope(d, "d1_10_s", ["past_s"])))
        print("change, past held", show(panel_slope(d, "d1_10_s", XS)))
        other = ["past_s", "q_s", "past2_s", "since_s"]
        print("past, change held", show(panel_slope(d, "d1_10_s", other)))
        for c in ("need", "run", "near", "loss", "thin"):
            a, b = (panel_slope(d[d[c] == v], "d1_10_s", XS) for v in (True, False))
            print(f"{c:5s} with {show(a)} | without {show(b)}")
        print("source's own sort by the raw change, top less bottom quarter, per cent before cost")
        for label, e in (("all", d), ("much hedging", d[d.need]), ("little", d[~d.need])):
            t = lab.sorts(e, "q", ["d1_5", "d1_10", "d1_15"], lags=3)[["mean", "t"]].round(2)
            print(
                f"  {label:13s}",
                "; ".join(f"{k} {r['mean']:+.2f} (t {r.t:+.1f})" for k, r in t.T.items()),
            )
    d = p[(p.index.year >= 2002) & p.need]
    print("\nwho are the goods with much hedging, 2002 on? share of rows, per cent")
    print((100 * d.good.value_counts(normalize=True)).round(0).astype(int).to_dict())
    print(
        f"thin among them {100 * d.thin.mean():.0f}, among the others "
        f"{100 * p[(p.index.year >= 2002) & ~p.need].thin.mean():.0f} of 100"
    )
    e = p[(p.index.year >= 2002) & ~p.thin].copy()
    e["need"] = e.groupby(level=0).hp52.rank(pct=True) > 0.5
    print("without the thin goods, halves by hedging drawn anew, same sort")
    for label, f in (("much hedging", e[e.need]), ("little", e[~e.need])):
        t = lab.sorts(f, "q", ["d1_5", "d1_10", "d1_15"], lags=3)[["mean", "t"]].round(2)
        print(
            f"  {label:13s}",
            "; ".join(f"{k} {r['mean']:+.2f} (t {r.t:+.1f})" for k, r in t.T.items()),
        )


if __name__ == "__main__":
    with pd.option_context("display.width", 200):
        main()
