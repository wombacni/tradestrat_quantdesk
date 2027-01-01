"""models-r12: how coins that pay lockers differ from coins that pay nobody. No funding, no price.

Trade of the quarter before, age of the perpetual and tags of CoinPaprika (of today), for the
learning quarters. ``rated`` = payers with a rate in the store or expected there.
"""

from __future__ import annotations

import json
import os
from pathlib import Path

import numpy as np
import pandas as pd
import r12_classes as classes
import r12_door as door

RATED = "ADA XTZ ATOM NEAR KAVA AVAX ETH SOL POL APT ALGO FTM S TRX TIA ICP INJ".split()
THEMES = ("defi", "gaming", "meme", "payments", "proof-of-work", "layer-1-l1", "smart-contracts")


def rows() -> pd.DataFrame:
    listed, usual, p = door.listed(), door.usual("um"), door.pairs()
    n = listed.groupby(door.pd.PeriodIndex(listed.index, freq="Q")).sum()
    first = (door._usd("um") > 0).idxmax()
    out = []
    for q in door.learning():
        for name in p.index[n.loc[q] >= 45]:
            before = usual.loc[(q - 1).start_time : (q - 1).end_time, name].median()
            before = (
                before if before > 0 else usual.loc[: q.start_time + 31 * door.DAY, name].median()
            )
            kind = classes.kind(p.asset[name], str(q))
            age = (q.start_time - first[name]).days
            out.append((str(q), p.asset[name], kind, before / 1e6, max(age, 0)))
    return pd.DataFrame(out, columns=["quarter", "asset", "kind", "trade", "age"])


if __name__ == "__main__":
    r = rows()
    r.loc[r.asset.isin(RATED) & (r.kind == "pays"), "kind"] = "pays, rated"
    print(r.pivot_table(index="kind", columns="quarter", values="asset", aggfunc="count"))
    g = r.groupby("kind")
    print(g[["trade", "age"]].quantile([0.25, 0.5, 0.75]).unstack().round(0))
    tags = json.loads(
        (Path(os.environ["QUANTDESK_STORE"]) / "ext/ef_coin_themes/tags.json").read_text()
    )
    coins = json.loads(
        (Path(os.environ["QUANTDESK_STORE"]) / "ext/ef_coin_themes/coins.json").read_text()
    )
    symbol = {c["id"]: c["symbol"] for c in coins if c.get("rank", 0)}
    has = {t["id"]: {symbol.get(c) for c in t.get("coins") or []} for t in tags}
    for kind, x in g:
        names = set(x.asset)
        share = {
            t: round(float(np.mean([a in has.get(t, set()) for a in names])), 2) for t in THEMES
        }
        print(f"{kind}: {len(names)} coins, tags {share}")
