"""Skeptic, models-r12: who stands in the comparison group, quarter by quarter (counts, trade, age
only), and what is left of the error with the seven rates that have a source or with coins of an own
chain as the only comparison. Invented funding in the second part."""

from __future__ import annotations

import numpy as np
from r12_groups import EXACT, panel
from r12_words import LEVEL, line, run

CHAIN = set("BCH BSV BTC DGB DOGE ETC ETHW KAS KDA LTC RVN SC XLM XMR XRP XVG ZEC AR".split())
JOKE = set("BABYDOGE BOME BONK BRETT DOGS HMSTR MEME MEW MYRO NEIRO NEIROETH NOT ORDI PEOPLE PEPE "
           "POPCAT RATS SATS SHIB TURBO WIF".split())
DOUBT = set("BTTC SAND SHIB BONK MEME LRC BABYDOGE CYBER MASK JTO GMT BICO SLP".split())

if __name__ == "__main__":
    a = panel()
    a = a[(a.kind == "zero") | a.asset.isin(EXACT)].copy()
    a["sort"] = np.select([a.asset.isin(EXACT), a.asset.isin(CHAIN), a.asset.isin(JOKE)],
                          ["nine payers", "own chain", "joke"], "application")
    print(a.groupby(["quarter", "sort"]).size().unstack().fillna(0).astype(int))
    print(a.groupby("sort").agg(coins=("asset", "nunique"), usd=("usd_m", "median"),
                                age=("age", "median")).round(0))
    a["symbol"] = a.perp.str.split("/").str[0]
    doubt = a[a.kind == "zero"].asset.isin(DOUBT).mean()
    print(f"doubtful zeros among the zero rows: {doubt:.2f}")
    a["r"] = a.asset.map(LEVEL).fillna(0.0)
    a = a[~((a.asset == "ETH") & (a.quarter < "2022Q4"))]
    a = a[~((a.asset == "KAVA") & (a.quarter < "2022Q1"))]
    rng = np.random.default_rng(5)
    for b in (0.0, 0.5, 1.0):
        line("seven payers, all zeros", run(a[~a.asset.isin(["DOT", "KSM"])], b, rng), b)
        line("nine payers, own-chain zeros only", run(a[a["sort"].isin(
            ["nine payers", "own chain"])], b, rng), b)
