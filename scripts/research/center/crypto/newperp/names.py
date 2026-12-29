# ruff: noqa: E501
"""The list of new perpetuals for cr_new_perp_short, from names and first months alone. No price file is opened.

    python names.py        writes names.csv beside this file and prints the counts

A name is in when all hold: kept by the archive's own exclusion list of 25 December 2026 (plan/universe.csv, written before this idea existed), no index, basket or
stable coin (crypto_base.yaml, not_a_coin), no copy of an ended contract (SETTLED), the first perpetual under that name once 1000, 1000000 and 1M are cut off, and no
new name of a coin that had a perpetual before (list below, from memory, unchecked; in doubt a name is out).
"""

from __future__ import annotations

import hashlib
import os
from pathlib import Path

import pandas as pd
import yaml

ROOT = Path(__file__).resolve().parents[5]
PLAN = Path(os.environ["QUANTDESK_STORE"]) / "ext/crypto_archive/plan"
NEW_NAMES = {"VIC": "TOMO", "FORM": "BNX", "FRAX": "FXS", "MANTRA": "OM", "KAIA": "KLAY", "SKY": "MKR", "POL": "MATIC", "A": "EOS", "S": "FTM", "G": "GAL", "RENDER": "RNDR",
             "COMBO": "COCOS", "HEI": "LIT", "SELF": "FRONT", "LUNC": "LUNA", "BTTC": "BTT", "BSV": "BCHSV", "ELIZAOS": "AI16Z", "RONIN": "RON", "PUMPBTC": "PUMP", "DODOX": "DODO", "RAYSOL": "RAY", "D": "DAR", "GRAM": "in doubt"}


def plain(name: str) -> str:
    for p in ("1000000", "1000", "1M"):
        if name.startswith(p) and len(name) > len(p):
            return name[len(p):]
    return name


def main() -> None:
    f = PLAN / "universe.csv"
    u = pd.read_csv(f, keep_default_na=False)
    u = u[u["base"] != ""].assign(coin=lambda d: d["base"].map(plain))
    out = set(yaml.safe_load((ROOT / "config/research/crypto_base.yaml").read_text())["identity"]["not_a_coin"])
    m = u[u.market == "um"].sort_values(["first", "symbol"])
    spot = u[(u.market == "spot") & (u["first"] != "") & (u.excluded == "")].groupby("coin")["first"].min()
    rows, seen = [], set()
    for r in m.itertuples():
        why = r.excluded or ("copy of an ended contract" if "SETTLED" in r.symbol else "index, basket or stable" if r.coin in out else "")
        if not why:
            why = "not the first perpetual under this name" if r.coin in seen else f"new name of {NEW_NAMES[r.coin]}" if r.coin in NEW_NAMES else "before 2021" if r.first < "2021-01" else ""
            seen.add(r.coin)
        rows.append((r.symbol, r.coin, r.first, spot.get(r.coin, ""), "" if why else "in", why))
    d = pd.DataFrame(rows, columns=["symbol", "coin", "first_month", "spot_first_month", "in", "why_not"])
    d.to_csv(Path(__file__).with_name("names.csv"), index=False)
    k = d[d["in"] == "in"]
    print("universe.csv sha256", hashlib.sha256(f.read_bytes()).hexdigest()[:16], "| in, by first year", k.first_month.str[:4].value_counts().sort_index().to_dict())
    print("with an earlier spot month", k[(k.spot_first_month != "") & (k.spot_first_month < k.first_month)].first_month.str[:4].value_counts().sort_index().to_dict(), "| never a spot pair", k[k.spot_first_month == ""].first_month.str[:4].value_counts().sort_index().to_dict())
    print("by half-year", k[k.first_month >= "2025"].first_month.map(lambda x: x[:4] + ("a" if x[5:] < "07" else "b")).value_counts().sort_index().to_dict(), "| after 2026-11-22 possible:", (k.first_month >= "2026-11").sum())
    print(d.why_not.where(~d.why_not.str.startswith("new name"), "new name").value_counts().to_dict())


if __name__ == "__main__":
    main()
