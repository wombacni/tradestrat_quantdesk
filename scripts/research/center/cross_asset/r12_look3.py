# ruff: noqa: E501
"""Round cross_asset-r12, look 3: the cases of look 1, papers likely taken by the index funds (more than 2 million dollars
traded in session 0) less the others, within the index day.

    python r12_look3.py <scratch>        (after look 1; taken once)
"""
from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import pandas as pd


def split(m: pd.DataFrame, by: pd.Series) -> str:
    g = m.assign(x=by.to_numpy()).groupby(["day", "x"]).lead.agg(["mean", "size"]).unstack()
    both = g[g["size"].notna().all(axis=1)]
    d = both["mean"][True] - both["mean"][False]
    return (f"{100 * d.mean():+.2f}% (error {100 * d.std(ddof=1) / np.sqrt(len(d)):.2f}, {len(d)} days with both groups, above zero {(d > 0).sum()}); papers {int(both['size'][True].sum())} and {int(both['size'][False].sum())}; "
            f"lead of the first {100 * both['mean'][True].mean():+.2f}%, of the others {100 * both['mean'][False].mean():+.2f}%")


def main(out: Path) -> None:
    done = out / "look3.done"
    if done.exists():
        raise SystemExit("look 3 has been taken")
    m = pd.read_parquet(out / "look1.parquet")
    d = pd.read_parquet(out / "days.parquet", columns=["ticker", "date", "close", "volume"], filters=[("ticker", "in", m.ticker.tolist())]).sort_values(["ticker", "date"])
    zero = d.groupby("ticker").first()
    usd = (zero.close * zero.volume).reindex(m.ticker)
    print("LOOK 3. ICE years, learning half, within the index day, before cost")
    print("HEADLINE, likely taken less likely not:", split(m, usd > 2e6))
    p = pd.read_parquet(out / "papers.parquet").set_index("ticker").cusips.str.split().explode().str.strip(",")
    h = pd.read_parquet(out / "fund_holdings.parquet")
    held = set(p.index[p.isin(h.cusip[h.fund == "PFF"])])
    ok = m.day < "2021-11-01"     # later ones may not show in the last report date before 2022
    print("with hindsight, held by PFF at a later report date less never held:", split(m[ok], pd.Series(m.ticker[ok].isin(held))))
    done.touch()


if __name__ == "__main__":
    main(Path(sys.argv[1]))
